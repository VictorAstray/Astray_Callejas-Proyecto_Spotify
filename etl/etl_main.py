"""
ETL Principal — Spotify Data Warehouse
Orquestador que ejecuta todas las etapas del pipeline en orden.
"""
import logging
import time
import sys
import os

# Configurar logging
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'etl_execution.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s — %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('etl_main')


def banner():
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║        SPOTIFY DATA WAREHOUSE — ETL PIPELINE             ║")
    print("║  Autores: Víctor Astray Roma y Jesús Callejas Soto       ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()


def run_step(name: str, fn, step_num: int, total_steps: int):
    print(f"[{step_num}/{total_steps}] {name}")
    logger.info(f"=== PASO {step_num}/{total_steps}: {name} ===")
    t0 = time.time()
    try:
        result = fn()
        elapsed = time.time() - t0
        logger.info(f"    Completado en {elapsed:.1f}s — {result:,} registros")
        print(f"      Tiempo: {elapsed:.1f}s")
        return result
    except Exception as e:
        elapsed = time.time() - t0
        logger.error(f"    FALLO en {elapsed:.1f}s: {e}")
        raise


def main():
    banner()
    t_global = time.time()

    # Verificar conexión antes de empezar
    from db_connection import test_connection
    if not test_connection():
        print()
        print("❌ No se puede conectar a MySQL. Verifica etl_config.py y que MySQL esté corriendo.")
        sys.exit(1)

    print()
    print("  Iniciando pipeline ETL...")
    print()

    from load_dim_time           import load_dim_time
    from load_dim_artist         import load_dim_artist
    from load_dim_album          import load_dim_album
    from load_dim_track          import load_dim_track
    from load_fact_track_features import load_fact_track_features

    steps = [
        ("Cargando dim_time",              load_dim_time),
        ("Cargando dim_artist",            load_dim_artist),
        ("Cargando dim_album",             load_dim_album),
        ("Cargando dim_track",             load_dim_track),
        ("Cargando fact_track_features",   load_fact_track_features),
    ]

    results = {}
    for i, (name, fn) in enumerate(steps, start=1):
        try:
            results[name] = run_step(name, fn, i, len(steps))
        except Exception as e:
            print()
            print(f"❌ Pipeline detenido en paso {i}: {name}")
            print(f"   Error: {e}")
            logger.critical(f"Pipeline detenido en paso {i}: {e}")
            sys.exit(1)
        print()

    total_time = time.time() - t_global

    print("═" * 60)
    print("🎉 ETL PIPELINE COMPLETED SUCCESSFULLY!")
    print("═" * 60)
    print()
    print("  Resumen de carga:")
    print(f"    dim_time              : {results.get('Cargando dim_time', 0):>10,} registros")
    print(f"    dim_artist            : {results.get('Cargando dim_artist', 0):>10,} registros")
    print(f"    dim_album             : {results.get('Cargando dim_album', 0):>10,} registros")
    print(f"    dim_track             : {results.get('Cargando dim_track', 0):>10,} registros")
    print(f"    fact_track_features   : {results.get('Cargando fact_track_features', 0):>10,} registros")
    print()
    print(f"  ⏱  Tiempo total: {total_time / 60:.1f} minutos")
    print()
    print("  Para validar los datos:")
    print("    python validar_datos.py")
    print()
    print("  Para ejecutar consultas OLAP:")
    print("    python ejecutar_olap.py")
    print()

    logger.info(f"ETL completado en {total_time:.1f}s")


if __name__ == "__main__":
    main()
