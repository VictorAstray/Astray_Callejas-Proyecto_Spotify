"""
Validación de datos post-carga — Spotify Data Warehouse
Comprueba integridad referencial, conteos y estadísticas.
"""
import logging
import sys
import os
from datetime import datetime
from sqlalchemy import text
from db_connection import get_engine

logger = logging.getLogger(__name__)
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def run_validation():
    engine = get_engine()
    lines = []

    def h(title):
        lines.append("")
        lines.append("=" * 70)
        lines.append(f"  {title}")
        lines.append("=" * 70)

    def q(label, sql, params=None):
        with engine.connect() as conn:
            rows = conn.execute(text(sql), params or {}).fetchall()
        lines.append(f"\n  {label}")
        if not rows:
            lines.append("    (sin resultados)")
        for row in rows:
            lines.append("    " + " | ".join(str(v) for v in row))
        return rows

    print()
    print("╔══════════════════════════════════════════╗")
    print("║   SPOTIFY DW — VALIDACIÓN DE DATOS       ║")
    print("╚══════════════════════════════════════════╝")
    print()

    lines.append("SPOTIFY DATA WAREHOUSE — INFORME DE VALIDACIÓN")
    lines.append(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 1. Conteo de registros
    h("1. CONTEO DE REGISTROS POR TABLA")
    tablas = ['dim_time', 'dim_artist', 'dim_album', 'dim_track', 'fact_track_features']
    for tabla in tablas:
        rows = q(f"COUNT({tabla})", f"SELECT COUNT(*) FROM {tabla}")
        count = rows[0][0] if rows else 0
        print(f"  {tabla:<30} {count:>12,} registros")

    # 2. Integridad referencial
    h("2. INTEGRIDAD REFERENCIAL (FKs nulas en fact_track_features)")
    q("FKs nulas (track_id)",  "SELECT COUNT(*) FROM fact_track_features WHERE track_id IS NULL")
    q("FKs nulas (artist_id)", "SELECT COUNT(*) FROM fact_track_features WHERE artist_id IS NULL")
    q("FKs nulas (album_id)",  "SELECT COUNT(*) FROM fact_track_features WHERE album_id IS NULL")
    q("FKs nulas (time_id)",   "SELECT COUNT(*) FROM fact_track_features WHERE time_id IS NULL")

    # 3. Top artistas
    h("3. TOP 10 ARTISTAS CON MÁS CANCIONES")
    q("Top 10 artistas", """
        SELECT da.artist_name, COUNT(*) AS total
        FROM fact_track_features f
        JOIN dim_artist da ON f.artist_id = da.artist_id
        GROUP BY da.artist_id
        ORDER BY total DESC
        LIMIT 10
    """)

    # 4. Distribución por año
    h("4. DISTRIBUCIÓN POR DÉCADA")
    q("Canciones por década", """
        SELECT dt.decade, COUNT(*) AS total
        FROM fact_track_features f
        JOIN dim_time dt ON f.time_id = dt.time_id
        GROUP BY dt.decade
        ORDER BY dt.decade
    """)

    # 5. Estadísticas de audio
    h("5. ESTADÍSTICAS DE CARACTERÍSTICAS DE AUDIO")
    q("Promedios globales", """
        SELECT
            ROUND(AVG(danceability), 4)   AS avg_danceability,
            ROUND(AVG(energy), 4)          AS avg_energy,
            ROUND(AVG(valence), 4)         AS avg_valence,
            ROUND(AVG(tempo), 2)           AS avg_tempo,
            ROUND(AVG(loudness), 2)        AS avg_loudness
        FROM fact_track_features
    """)

    # 6. Top canciones más bailables
    h("6. TOP 10 CANCIONES MÁS BAILABLES")
    q("Top danceability", """
        SELECT dt.track_name, da.artist_name, f.danceability
        FROM fact_track_features f
        JOIN dim_track dt  ON f.track_id  = dt.track_id
        JOIN dim_artist da ON f.artist_id = da.artist_id
        ORDER BY f.danceability DESC
        LIMIT 10
    """)

    # 7. Top álbumes por canciones
    h("7. TOP 10 ÁLBUMES CON MÁS CANCIONES")
    q("Top álbumes", """
        SELECT dal.album_name, COUNT(*) AS total
        FROM fact_track_features f
        JOIN dim_album dal ON f.album_id = dal.album_id
        GROUP BY dal.album_id
        ORDER BY total DESC
        LIMIT 10
    """)

    # Guardar resultado
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(OUTPUT_DIR, f"resultados_validacion_{ts}.txt")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))

    print()
    print(f"  ✅ Resultado guardado en: {out_path}")
    print()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    run_validation()
