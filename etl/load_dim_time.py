"""
Carga de dim_time — Spotify Data Warehouse
Genera los registros de años desde el CSV y los inserta en dim_time.
"""
import logging
import pandas as pd
from sqlalchemy import text
from db_connection import get_engine
from etl_config import CSV_FILE

logger = logging.getLogger(__name__)


def get_era(year: int) -> str:
    if year < 1950:
        return "Pre-50s"
    elif year < 1980:
        return "50s-70s"
    elif year < 2000:
        return "80s-90s"
    else:
        return "2000s+"


def load_dim_time() -> int:
    """Carga la dimensión tiempo. Devuelve el número de registros insertados."""
    logger.info("Iniciando carga de dim_time...")
    print("  ⏳ Cargando dim_time...")

    try:
        # Leer sólo la columna release_date
        df = pd.read_csv(CSV_FILE, usecols=['release_date'], dtype=str)
        # Extraer el año (los 4 primeros caracteres)
        df['year'] = df['release_date'].str[:4]
        df['year'] = pd.to_numeric(df['year'], errors='coerce')
        df = df.dropna(subset=['year'])
        df['year'] = df['year'].astype(int)

        years = sorted(df['year'].unique())

        records = []
        for year in years:
            records.append({
                'year':   year,
                'decade': (year // 10) * 10,
                'era':    get_era(year)
            })

        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            conn.execute(text("TRUNCATE TABLE dim_time"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
            for rec in records:
                conn.execute(
                    text("INSERT IGNORE INTO dim_time (year, decade, era) VALUES (:year, :decade, :era)"),
                    rec
                )

        count = len(records)
        logger.info(f"dim_time cargada correctamente: {count} registros.")
        print(f"  ✅ dim_time: {count} registros insertados.")
        return count

    except Exception as e:
        logger.error(f"Error cargando dim_time: {e}")
        print(f"  ❌ Error en dim_time: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_dim_time()
