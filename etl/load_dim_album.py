"""
Carga de dim_album — Spotify Data Warehouse
Lee los álbumes únicos del CSV y los inserta en dim_album.
"""
import logging
import pandas as pd
from sqlalchemy import text
from db_connection import get_engine
from etl_config import CSV_FILE, BATCH_SIZE

logger = logging.getLogger(__name__)


def load_dim_album() -> int:
    """Carga la dimensión álbumes. Devuelve el número de registros insertados."""
    logger.info("Iniciando carga de dim_album...")
    print("  ⏳ Cargando dim_album...")

    try:
        df = pd.read_csv(CSV_FILE, usecols=['album'], dtype=str)
        df = df.dropna(subset=['album'])
        df['album'] = df['album'].str.strip().str[:499]
        df = df[df['album'] != '']

        albums_list = sorted(df['album'].unique().tolist())
        total = len(albums_list)
        logger.info(f"Álbumes únicos encontrados: {total}")
        print(f"  📊 {total} álbumes únicos encontrados. Insertando...")

        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            conn.execute(text("TRUNCATE TABLE dim_album"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

            for i in range(0, total, BATCH_SIZE):
                batch = albums_list[i:i + BATCH_SIZE]
                records = [{'album_name': name} for name in batch]
                conn.execute(
                    text("INSERT IGNORE INTO dim_album (album_name) VALUES (:album_name)"),
                    records
                )
                if (i // BATCH_SIZE) % 20 == 0:
                    pct = min(100, int((i + len(batch)) / total * 100))
                    print(f"    → {i + len(batch):,}/{total:,} ({pct}%)", end='\r')

        print()
        logger.info(f"dim_album cargada: {total} registros.")
        print(f"  ✅ dim_album: {total} registros insertados.")
        return total

    except Exception as e:
        logger.error(f"Error cargando dim_album: {e}")
        print(f"  ❌ Error en dim_album: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_dim_album()
