"""
Gestor de conexiones a la base de datos — Spotify Data Warehouse
Usa SQLAlchemy con PyMySQL.
"""
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from etl_config import DB_CONFIG

logger = logging.getLogger(__name__)


def get_engine(pool_pre_ping=True):
    """Crea y devuelve un engine de SQLAlchemy para MySQL."""
    url = (
        f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}"
        f"@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
        f"?charset={DB_CONFIG['charset']}"
    )
    engine = create_engine(
        url,
        poolclass=NullPool,
        pool_pre_ping=pool_pre_ping,
        echo=False
    )
    return engine


def test_connection():
    """Verifica que la conexión a la base de datos funcione."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        logger.info("✅ Conexión a la base de datos establecida correctamente.")
        print("✅ Conexión a la base de datos establecida correctamente.")
        return True
    except Exception as e:
        logger.error(f"❌ Error de conexión: {e}")
        print(f"❌ Error de conexión: {e}")
        return False


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_connection()
