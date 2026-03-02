"""
Carga de fact_track_features — Spotify Data Warehouse
Une todas las dimensiones y carga la tabla de hechos por lotes.
"""
import logging
import ast
import pandas as pd
from sqlalchemy import text
from db_connection import get_engine
from etl_config import CSV_FILE, CHUNK_SIZE

logger = logging.getLogger(__name__)


def _get_dim_maps(engine):
    """Carga los mapas de claves para artistas, álbumes, pistas y tiempo."""
    maps = {}
    with engine.connect() as conn:
        # artist_name → artist_id
        rows = conn.execute(text("SELECT artist_id, artist_name FROM dim_artist")).fetchall()
        maps['artist'] = {row[1]: row[0] for row in rows}
        logger.info(f"  Artistas en mapa: {len(maps['artist'])}")

        # album_name → album_id
        rows = conn.execute(text("SELECT album_id, album_name FROM dim_album")).fetchall()
        maps['album'] = {row[1]: row[0] for row in rows}
        logger.info(f"  Álbumes en mapa: {len(maps['album'])}")

        # spotify_id → track_id
        rows = conn.execute(text("SELECT track_id, spotify_id FROM dim_track")).fetchall()
        maps['track'] = {row[1]: row[0] for row in rows}
        logger.info(f"  Tracks en mapa: {len(maps['track'])}")

        # year → time_id
        rows = conn.execute(text("SELECT time_id, year FROM dim_time")).fetchall()
        maps['time'] = {row[1]: row[0] for row in rows}
        logger.info(f"  Años en mapa: {len(maps['time'])}")

    return maps


def _first_artist(val: str) -> str:
    """Extrae el primer artista de un campo que puede ser lista o string."""
    val = str(val).strip()
    if val.startswith('['):
        try:
            lista = ast.literal_eval(val)
            return str(lista[0]).strip()[:499] if lista else ''
        except Exception:
            return val.strip("[]'\"")[:499]
    return val[:499]


def load_fact_track_features() -> int:
    """Carga la tabla de hechos. Devuelve el número de filas insertadas."""
    logger.info("Iniciando carga de fact_track_features...")
    print("  ⏳ Cargando fact_track_features (puede tardar varios minutos)...")

    cols = [
        'id', 'artists', 'album', 'release_date',
        'danceability', 'energy', 'loudness', 'speechiness',
        'acousticness', 'instrumentalness', 'liveness', 'valence',
        'tempo', 'key', 'mode', 'time_signature'
    ]

    engine = get_engine()
    maps = _get_dim_maps(engine)

    inserted_total = 0
    skipped_total  = 0
    chunk_num      = 0

    try:
        # Limpiar tabla de hechos primero
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            conn.execute(text("TRUNCATE TABLE fact_track_features"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

        reader = pd.read_csv(CSV_FILE, usecols=cols, dtype=str, chunksize=CHUNK_SIZE)

        for chunk in reader:
            chunk_num += 1
            records = []

            for _, row in chunk.iterrows():
                spotify_id = str(row.get('id', '')).strip()
                track_id   = maps['track'].get(spotify_id)
                if track_id is None:
                    skipped_total += 1
                    continue

                artist_raw = str(row.get('artists', '')).strip()
                artist_name = _first_artist(artist_raw)
                artist_id   = maps['artist'].get(artist_name)
                if artist_id is None:
                    # Intentar búsqueda sin distinción de mayúsculas
                    for k, v in maps['artist'].items():
                        if k.lower() == artist_name.lower():
                            artist_id = v
                            break
                if artist_id is None:
                    skipped_total += 1
                    continue

                album_name = str(row.get('album', '')).strip()[:499]
                album_id   = maps['album'].get(album_name)
                if album_id is None:
                    skipped_total += 1
                    continue

                release_date = str(row.get('release_date', '')).strip()
                year_str     = release_date[:4] if release_date else ''
                try:
                    year    = int(year_str)
                    time_id = maps['time'].get(year)
                except (ValueError, TypeError):
                    time_id = None
                if time_id is None:
                    skipped_total += 1
                    continue

                def safe_float(v):
                    try:
                        return float(v)
                    except (ValueError, TypeError):
                        return None

                def safe_int(v):
                    try:
                        return int(float(v))
                    except (ValueError, TypeError):
                        return None

                records.append({
                    'track_id':           track_id,
                    'artist_id':          artist_id,
                    'album_id':           album_id,
                    'time_id':            time_id,
                    'danceability':       safe_float(row.get('danceability')),
                    'energy':             safe_float(row.get('energy')),
                    'loudness':           safe_float(row.get('loudness')),
                    'speechiness':        safe_float(row.get('speechiness')),
                    'acousticness':       safe_float(row.get('acousticness')),
                    'instrumentalness':   safe_float(row.get('instrumentalness')),
                    'liveness':           safe_float(row.get('liveness')),
                    'valence':            safe_float(row.get('valence')),
                    'tempo':              safe_float(row.get('tempo')),
                    'key_val':            safe_int(row.get('key')),
                    'mode_val':           safe_int(row.get('mode')),
                    'time_signature':     safe_int(row.get('time_signature')),
                })

            if records:
                with engine.begin() as conn:
                    conn.execute(
                        text("""
                            INSERT INTO fact_track_features
                                (track_id, artist_id, album_id, time_id,
                                 danceability, energy, loudness, speechiness,
                                 acousticness, instrumentalness, liveness, valence,
                                 tempo, key_val, mode_val, time_signature)
                            VALUES
                                (:track_id, :artist_id, :album_id, :time_id,
                                 :danceability, :energy, :loudness, :speechiness,
                                 :acousticness, :instrumentalness, :liveness, :valence,
                                 :tempo, :key_val, :mode_val, :time_signature)
                        """),
                        records
                    )
                inserted_total += len(records)

            print(f"    → Lote {chunk_num}: +{len(records)} insertados | Total: {inserted_total:,} | Omitidos: {skipped_total:,}", end='\r')

        print()
        logger.info(f"fact_track_features cargada: {inserted_total:,} registros. Omitidos: {skipped_total:,}")
        print(f"  ✅ fact_track_features: {inserted_total:,} registros insertados.")
        if skipped_total > 0:
            print(f"  ⚠️  {skipped_total:,} filas omitidas (sin FK encontrada).")
        return inserted_total

    except Exception as e:
        logger.error(f"Error cargando fact_track_features: {e}")
        print(f"  ❌ Error en fact_track_features: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_fact_track_features()
