"""
Carga de dim_track — Spotify Data Warehouse
Lee las canciones del CSV y las inserta en dim_track.
"""
import logging
import pandas as pd
from sqlalchemy import text
from db_connection import get_engine
from etl_config import CSV_FILE, BATCH_SIZE

logger = logging.getLogger(__name__)


def load_dim_track() -> int:
    """Carga la dimensión track. Devuelve el número de registros insertados."""
    logger.info("Iniciando carga de dim_track...")
    print("  ⏳ Cargando dim_track...")

    try:
        cols = ['id', 'name', 'duration_ms', 'explicit', 'disc_number', 'track_number']
        df = pd.read_csv(CSV_FILE, usecols=cols, dtype=str)
        df = df.dropna(subset=['id', 'name'])
        df = df.drop_duplicates(subset=['id'])

        df['name']         = df['name'].str.strip().str[:499]
        df['duration_ms']  = pd.to_numeric(df['duration_ms'],  errors='coerce').fillna(0).astype(int)
        df['explicit']     = pd.to_numeric(df['explicit'],      errors='coerce').fillna(0).astype(int)
        df['disc_number']  = pd.to_numeric(df['disc_number'],   errors='coerce').fillna(1).astype(int)
        df['track_number'] = pd.to_numeric(df['track_number'],  errors='coerce').fillna(1).astype(int)

        total = len(df)
        logger.info(f"Canciones únicas: {total}")
        print(f"  📊 {total:,} canciones únicas. Insertando...")

        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            conn.execute(text("TRUNCATE TABLE dim_track"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

        engine = get_engine()
        inserted = 0
        for i in range(0, total, BATCH_SIZE):
            chunk = df.iloc[i:i + BATCH_SIZE]
            records = []
            for _, row in chunk.iterrows():
                records.append({
                    'spotify_id':    row['id'],
                    'track_name':    row['name'],
                    'duration_ms':   int(row['duration_ms']),
                    'explicit':      int(row['explicit']),
                    'disc_number':   int(row['disc_number']),
                    'track_number':  int(row['track_number']),
                })
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        INSERT IGNORE INTO dim_track
                            (spotify_id, track_name, duration_ms, explicit, disc_number, track_number)
                        VALUES
                            (:spotify_id, :track_name, :duration_ms, :explicit, :disc_number, :track_number)
                    """),
                    records
                )
            inserted += len(records)
            if (i // BATCH_SIZE) % 50 == 0:
                pct = min(100, int(inserted / total * 100))
                print(f"    → {inserted:,}/{total:,} ({pct}%)", end='\r')

        print()
        logger.info(f"dim_track cargada: {inserted} registros.")
        print(f"  ✅ dim_track: {inserted:,} registros insertados.")
        return inserted

    except Exception as e:
        logger.error(f"Error cargando dim_track: {e}")
        print(f"  ❌ Error en dim_track: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_dim_track()
