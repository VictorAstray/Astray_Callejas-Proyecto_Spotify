"""
Configuración interactiva de credenciales MySQL — Spotify Data Warehouse
Solicita al usuario los datos de conexión y los guarda en etl_config.py.
"""
import os


def setup_credentials():
    print("=" * 60)
    print("  Configuración de credenciales MySQL — Spotify DW")
    print("=" * 60)
    print()

    host     = input("Host MySQL [localhost]: ").strip() or "localhost"
    port_str = input("Puerto MySQL [3307]: ").strip() or "3307"
    database = input("Base de datos [spotify_dw]: ").strip() or "spotify_dw"
    user     = input("Usuario MySQL [root]: ").strip() or "root"
    password = input("Contraseña MySQL: ").strip()
    charset  = "utf8mb4"

    try:
        port = int(port_str)
    except ValueError:
        print(f"⚠️  Puerto inválido '{port_str}', usando 3307 por defecto.")
        port = 3307

    config_content = f'''"""
Configuración del ETL — Spotify Data Warehouse
Editado automáticamente por setup_credentials.py
"""
import os

# Configuración de la base de datos MySQL
DB_CONFIG = {{
    'host':       '{host}',
    'port':       {port},
    'database':   '{database}',
    'user':       '{user}',
    'password':   '{password}',
    'charset':    '{charset}',
    'use_unicode': True
}}

# Rutas de archivos (relativas al directorio raíz del proyecto)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
CSV_FILE = os.path.join(DATA_DIR, 'tracks_features.csv')
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'etl_execution.log')

# Configuración de carga
CHUNK_SIZE = 10000    # Registros por lote para la tabla de hechos
BATCH_SIZE = 1000     # Registros por lote para dimensiones
'''

    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'etl_config.py')
    with open(config_path, 'w', encoding='utf-8') as f:
        f.write(config_content)

    print()
    print(f"✅ Credenciales guardadas en: {config_path}")
    print()
    print("Resumen de configuración:")
    print(f"  Host:     {host}:{port}")
    print(f"  Base de datos: {database}")
    print(f"  Usuario:  {user}")
    print(f"  Contraseña: {'*' * len(password)}")
    print()
    print("Ahora puedes ejecutar: python etl_main.py")


if __name__ == "__main__":
    setup_credentials()
