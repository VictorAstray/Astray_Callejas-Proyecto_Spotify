"""
Carga de dim_artist — Spotify Data Warehouse
Lee los artistas únicos del CSV y los inserta en dim_artist.
"""
import logging
import pandas as pd
from sqlalchemy import text
from db_connection import get_engine
from etl_config import CSV_FILE, BATCH_SIZE

logger = logging.getLogger(__name__)


def load_dim_artist() -> int:
    """Carga la dimensión artistas. Devuelve el número de registros insertados."""
    logger.info("Iniciando carga de dim_artist...")
    print("  ⏳ Cargando dim_artist...")

    try:
        df = pd.read_csv(CSV_FILE, usecols=['artists'], dtype=str)
        df = df.dropna(subset=['artists'])

        # Extraer artistas únicos
        artistas = set()
        for val in df['artists']:
            val = val.strip()
            # El campo puede ser una lista de Python como ['Artist1', 'Artist2']
            if val.startswith('['):
                import ast
                try:
                    lista = ast.literal_eval(val)
                    for a in lista:
                        name = str(a).strip()
                        if name:
                            artistas.add(name[:499])
                except Exception:
                    name = val.strip("[]'\"")
                    if name:
                        artistas.add(name[:499])
            else:
                if val:
                    artistas.add(val[:499])

        artistas_list = sorted(artistas)
        total = len(artistas_list)
        logger.info(f"Artistas únicos encontrados: {total}")
        print(f"  📊 {total} artistas únicos encontrados. Insertando...")

        engine = get_engine()
        with engine.begin() as conn:
            conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            conn.execute(text("TRUNCATE TABLE dim_artist"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

            for i in range(0, total, BATCH_SIZE):
                batch = artistas_list[i:i + BATCH_SIZE]
                records = [{'artist_name': name} for name in batch]
                conn.execute(
                    text("INSERT IGNORE INTO dim_artist (artist_name) VALUES (:artist_name)"),
                    records
                )
                if (i // BATCH_SIZE) % 20 == 0:
                    pct = min(100, int((i + len(batch)) / total * 100))
                    print(f"    → {i + len(batch):,}/{total:,} ({pct}%)", end='\r')

        print()
        logger.info(f"dim_artist cargada: {total} registros.")
        print(f"  ✅ dim_artist: {total} registros insertados.")
        return total

    except Exception as e:
        logger.error(f"Error cargando dim_artist: {e}")
        print(f"  ❌ Error en dim_artist: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_dim_artist()
