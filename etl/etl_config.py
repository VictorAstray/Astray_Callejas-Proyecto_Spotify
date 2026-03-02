"""
Configuración del ETL — Spotify Data Warehouse
Edita DB_CONFIG con tus credenciales antes de ejecutar.
"""
import os

# Configuración de la base de datos MySQL
DB_CONFIG = {
    'host':       'localhost',
    'port':       3307,
    'database':   'spotify_dw',
    'user':       'root',
    'password':   'root',  # Cambia por tu contraseña
    'charset':    'utf8mb4',
    'use_unicode': True
}

# Rutas de archivos (relativas al directorio raíz del proyecto)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
CSV_FILE = os.path.join(DATA_DIR, 'tracks_features.csv')
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'etl_execution.log')

# Configuración de carga
CHUNK_SIZE = 10000    # Registros por lote para la tabla de hechos
BATCH_SIZE = 1000     # Registros por lote para dimensiones
