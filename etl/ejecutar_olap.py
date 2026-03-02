"""
Ejecutor interactivo de consultas OLAP — Spotify Data Warehouse
Menú de 10 consultas analíticas con parámetros configurables.
Guarda los resultados automáticamente en un fichero .txt

Autores: Víctor Astray Roma y Jesús Callejas Soto
"""
import os
import sys
from datetime import datetime
from sqlalchemy import text
from db_connection import get_engine

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
HAS_TIME_ID = False   # se determina al arrancar


# ─────────────────────────────────────────────────────────────────────────────
# Detección de esquema
# ─────────────────────────────────────────────────────────────────────────────

def detect_schema(engine):
    global HAS_TIME_ID
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("DESCRIBE fact_track_features")).fetchall()
            cols = [r[0].lower() for r in rows]
            HAS_TIME_ID = 'id_time' in cols
    except Exception:
        HAS_TIME_ID = False


# ─────────────────────────────────────────────────────────────────────────────
# Utilidades de presentación
# ─────────────────────────────────────────────────────────────────────────────

BOX = 80   # ancho total del recuadro del menú

def box_line(text_inner="", fill="═", left="║", right="║"):
    """Línea dentro del recuadro, rellena con espacios hasta BOX-2 caracteres."""
    inner_w = BOX - 2                      # espacio entre los dos ║
    content = f" {text_inner}"
    return f"{left}{content:<{inner_w}}{right}"

def box_sep(left="╠", mid="═", right="╣"):
    return f"{left}" + mid * (BOX - 2) + f"{right}"

def box_top():
    return "╔" + "═" * (BOX - 2) + "╗"

def box_bot():
    return "╚" + "═" * (BOX - 2) + "╝"


def fmt_table(rows, cols):
    """Formatea filas como tabla de texto alineada."""
    if not rows:
        return "    (sin resultados)\n"
    col_w = [len(str(c)) for c in cols]
    for row in rows:
        for i, v in enumerate(row):
            col_w[i] = max(col_w[i], len(str(v)))
    sep    = "  +" + "+".join("-" * (w + 2) for w in col_w) + "+"
    header = "  |" + "|".join(f" {str(c):<{w}} " for c, w in zip(cols, col_w)) + "|"
    lines  = [sep, header, sep]
    for row in rows:
        lines.append("  |" + "|".join(f" {str(v):<{w}} " for v, w in zip(row, col_w)) + "|")
    lines.append(sep)
    return "\n".join(lines) + "\n"


def ask_int(prompt, default):
    try:
        return int(input(f"  {prompt} [{default}]: ").strip())
    except ValueError:
        return default


def ask_float(prompt, default):
    try:
        return float(input(f"  {prompt} [{default}]: ").strip())
    except ValueError:
        return default


def ask_str(prompt, default=""):
    val = input(f"  {prompt} [{default}]: ").strip()
    return val if val else default


def run_query(engine, sql, params=None):
    with engine.connect() as conn:
        result = conn.execute(text(sql), params or {})
        return list(result.keys()), result.fetchall()


# ─────────────────────────────────────────────────────────────────────────────
# Consultas OLAP
# ─────────────────────────────────────────────────────────────────────────────

def q1_conteo(engine):
    """Q1 — Conteo de registros por tabla."""
    sql = """
        SELECT 'dim_time'            AS tabla, COUNT(*) AS registros FROM dim_time
        UNION ALL SELECT 'dim_artist',          COUNT(*) FROM dim_artist
        UNION ALL SELECT 'dim_album',           COUNT(*) FROM dim_album
        UNION ALL SELECT 'dim_track',           COUNT(*) FROM dim_track
        UNION ALL SELECT 'fact_track_features', COUNT(*) FROM fact_track_features
    """
    return run_query(engine, sql)


def q2_top_artistas(engine, limit=20):
    """Q2 — Top artistas con más canciones."""
    sql = """
        SELECT da.artist_name,
               COUNT(*)                      AS total_canciones,
               ROUND(AVG(f.danceability), 3) AS avg_danceability,
               ROUND(AVG(f.energy), 3)       AS avg_energy,
               ROUND(AVG(f.valence), 3)      AS avg_valence
        FROM fact_track_features f
        JOIN dim_artist da ON f.id_artist = da.id_artist
        GROUP BY da.id_artist, da.artist_name
        ORDER BY total_canciones DESC
        LIMIT :limit
    """
    return run_query(engine, sql, {'limit': limit})


def q3_evolucion_decadas(engine):
    """Q3 — Evolución de características por década."""
    if HAS_TIME_ID:
        sql = """
            SELECT CONCAT(FLOOR(dt.year / 10) * 10, 's') AS decada,
                   COUNT(*)                       AS total_canciones,
                   ROUND(AVG(f.danceability), 3)  AS avg_danceability,
                   ROUND(AVG(f.energy), 3)         AS avg_energy,
                   ROUND(AVG(f.valence), 3)        AS avg_valence,
                   ROUND(AVG(f.tempo), 1)          AS avg_tempo,
                   ROUND(AVG(f.acousticness), 3)   AS avg_acousticness
            FROM fact_track_features f
            JOIN dim_time dt ON f.id_time = dt.id_time
            GROUP BY decada
            ORDER BY decada
        """
    else:
        sql = """
            SELECT
                CASE
                    WHEN f.acousticness >= 0.7 THEN 'Alta acousticness  (>=0.7)'
                    WHEN f.acousticness >= 0.4 THEN 'Media acousticness (0.4-0.7)'
                    ELSE                            'Baja acousticness  (<0.4)'
                END AS grupo,
                COUNT(*)                       AS total_canciones,
                ROUND(AVG(f.danceability), 3)  AS avg_danceability,
                ROUND(AVG(f.energy), 3)         AS avg_energy,
                ROUND(AVG(f.valence), 3)        AS avg_valence,
                ROUND(AVG(f.tempo), 1)          AS avg_tempo
            FROM fact_track_features f
            GROUP BY grupo
            ORDER BY avg_acousticness DESC
        """
    return run_query(engine, sql)


def q4_mas_bailables(engine, limit=20):
    """Q4 — Canciones más bailables."""
    if HAS_TIME_ID:
        sql = """
            SELECT dtr.track_name, da.artist_name, dal.album_name,
                   dt.year, f.danceability, f.energy, f.valence
            FROM fact_track_features f
            JOIN dim_track  dtr ON f.id_track  = dtr.id_track
            JOIN dim_artist da  ON f.id_artist = da.id_artist
            JOIN dim_album  dal ON f.id_album  = dal.id_album
            JOIN dim_time   dt  ON f.id_time   = dt.id_time
            ORDER BY f.danceability DESC
            LIMIT :limit
        """
    else:
        sql = """
            SELECT dtr.track_name, da.artist_name, dal.album_name,
                   f.danceability, f.energy, f.valence
            FROM fact_track_features f
            JOIN dim_track  dtr ON f.id_track  = dtr.id_track
            JOIN dim_artist da  ON f.id_artist = da.id_artist
            JOIN dim_album  dal ON f.id_album  = dal.id_album
            ORDER BY f.danceability DESC
            LIMIT :limit
        """
    return run_query(engine, sql, {'limit': limit})


def q5_tonalidad_modo(engine):
    """Q5 — Distribución por tonalidad y modo musical."""
    sql = """
        SELECT
            CASE f.key_val
                WHEN 0 THEN 'C'     WHEN 1 THEN 'C#/Db' WHEN 2  THEN 'D'
                WHEN 3 THEN 'D#/Eb' WHEN 4 THEN 'E'      WHEN 5  THEN 'F'
                WHEN 6 THEN 'F#/Gb' WHEN 7 THEN 'G'      WHEN 8  THEN 'G#/Ab'
                WHEN 9 THEN 'A'     WHEN 10 THEN 'A#/Bb' WHEN 11 THEN 'B'
                ELSE 'N/A'
            END AS tonalidad,
            CASE f.mode_val
                WHEN 1 THEN 'Mayor' WHEN 0 THEN 'Menor' ELSE 'Otro'
            END AS modo,
            COUNT(*) AS total,
            ROUND(AVG(f.valence), 3) AS avg_valence
        FROM fact_track_features f
        WHERE f.key_val IS NOT NULL
          AND f.mode_val IS NOT NULL
        GROUP BY f.key_val, f.mode_val
        ORDER BY total DESC
    """
    return run_query(engine, sql)


def q6_artistas_energeticos(engine, umbral=0.8, min_canciones=10):
    """Q6 — Artistas más energéticos."""
    sql = """
        SELECT da.artist_name,
               COUNT(*)                   AS total_canciones,
               ROUND(AVG(f.energy), 3)    AS avg_energy,
               ROUND(AVG(f.loudness), 2)  AS avg_loudness,
               ROUND(AVG(f.tempo), 1)     AS avg_tempo
        FROM fact_track_features f
        JOIN dim_artist da ON f.id_artist = da.id_artist
        WHERE f.energy >= :umbral
        GROUP BY da.id_artist, da.artist_name
        HAVING total_canciones >= :min_canciones
        ORDER BY avg_energy DESC
        LIMIT 20
    """
    return run_query(engine, sql, {'umbral': umbral, 'min_canciones': min_canciones})


def q7_contenido_explicito(engine, anio_ini=1990, anio_fin=2021):
    """Q7 — Evolución del contenido explícito."""
    if HAS_TIME_ID:
        sql = """
            SELECT dt.year,
                   COUNT(*) AS total_canciones,
                   SUM(CASE WHEN dtr.explicit = 1 THEN 1 ELSE 0 END) AS explicitas,
                   ROUND(
                       100.0 * SUM(CASE WHEN dtr.explicit = 1 THEN 1 ELSE 0 END) / COUNT(*),
                   2) AS pct_explicito
            FROM fact_track_features f
            JOIN dim_time  dt  ON f.id_time  = dt.id_time
            JOIN dim_track dtr ON f.id_track = dtr.id_track
            WHERE dt.year BETWEEN :anio_ini AND :anio_fin
            GROUP BY dt.year
            ORDER BY dt.year
        """
        return run_query(engine, sql, {'anio_ini': anio_ini, 'anio_fin': anio_fin})
    else:
        sql = """
            SELECT da.artist_name,
                   COUNT(*) AS total_canciones,
                   SUM(CASE WHEN dtr.explicit = 1 THEN 1 ELSE 0 END) AS explicitas,
                   ROUND(
                       100.0 * SUM(CASE WHEN dtr.explicit = 1 THEN 1 ELSE 0 END) / COUNT(*),
                   2) AS pct_explicito
            FROM fact_track_features f
            JOIN dim_track  dtr ON f.id_track  = dtr.id_track
            JOIN dim_artist da  ON f.id_artist = da.id_artist
            GROUP BY da.id_artist, da.artist_name
            HAVING total_canciones >= 20
            ORDER BY pct_explicito DESC
            LIMIT 20
        """
        return run_query(engine, sql)


def q8_albums_duracion(engine, limit=20):
    """Q8 — Álbumes con mayor duración total."""
    sql = """
        SELECT dal.album_name,
               COUNT(*)                                  AS total_canciones,
               ROUND(SUM(dtr.duration_ms) / 60000, 1)   AS duracion_total_min,
               ROUND(AVG(dtr.duration_ms) / 60000, 2)   AS duracion_media_min
        FROM fact_track_features f
        JOIN dim_album dal ON f.id_album = dal.id_album
        JOIN dim_track dtr ON f.id_track = dtr.id_track
        GROUP BY dal.id_album, dal.album_name
        HAVING total_canciones >= 5
        ORDER BY duracion_total_min DESC
        LIMIT :limit
    """
    return run_query(engine, sql, {'limit': limit})


def q9_valence_vs_dance(engine, anio_ini=2000, anio_fin=2021):
    """Q9 — Positividad vs bailabilidad por año."""
    if HAS_TIME_ID:
        sql = """
            SELECT dt.year,
                   ROUND(AVG(f.valence), 3)      AS avg_valence,
                   ROUND(AVG(f.danceability), 3) AS avg_danceability,
                   ROUND(AVG(f.energy), 3)       AS avg_energy,
                   COUNT(*)                      AS total
            FROM fact_track_features f
            JOIN dim_time dt ON f.id_time = dt.id_time
            WHERE dt.year BETWEEN :anio_ini AND :anio_fin
            GROUP BY dt.year
            ORDER BY dt.year
        """
        return run_query(engine, sql, {'anio_ini': anio_ini, 'anio_fin': anio_fin})
    else:
        sql = """
            SELECT
                CASE
                    WHEN f.danceability >= 0.8 THEN 'Muy bailable  (>= 0.8)'
                    WHEN f.danceability >= 0.6 THEN 'Bailable      (0.6 - 0.8)'
                    WHEN f.danceability >= 0.4 THEN 'Moderado      (0.4 - 0.6)'
                    ELSE                            'Poco bailable (< 0.4)'
                END AS segmento,
                COUNT(*)                      AS total,
                ROUND(AVG(f.valence), 3)      AS avg_valence,
                ROUND(AVG(f.danceability), 3) AS avg_danceability,
                ROUND(AVG(f.energy), 3)       AS avg_energy
            FROM fact_track_features f
            GROUP BY segmento
            ORDER BY avg_danceability DESC
        """
        return run_query(engine, sql)


def q10_buscar_canciones(engine, termino="love", limit=20):
    """Q10 — Búsqueda de canciones por nombre."""
    sql = """
        SELECT dtr.track_name, da.artist_name, dal.album_name,
               f.danceability, f.energy, f.valence,
               ROUND(dtr.duration_ms / 60000.0, 2) AS duracion_min
        FROM fact_track_features f
        JOIN dim_track  dtr ON f.id_track  = dtr.id_track
        JOIN dim_artist da  ON f.id_artist = da.id_artist
        JOIN dim_album  dal ON f.id_album  = dal.id_album
        WHERE dtr.track_name LIKE :patron
        ORDER BY f.danceability DESC
        LIMIT :limit
    """
    return run_query(engine, sql, {'patron': f'%{termino}%', 'limit': limit})


# Función pública para uso externo
def buscar_canciones(termino, limit=20):
    engine = get_engine()
    cols, rows = q10_buscar_canciones(engine, termino, limit)
    return fmt_table(rows, cols)


# ─────────────────────────────────────────────────────────────────────────────
# Menú interactivo
# ─────────────────────────────────────────────────────────────────────────────

QUERIES = {
    1:  ("Conteo de registros por tabla",               None),
    2:  ("Top artistas con más canciones",               "nº artistas"),
    3:  ("Evolución de características por década",      None),
    4:  ("Canciones más bailables",                      "nº canciones"),
    5:  ("Distribución por tonalidad y modo musical",    None),
    6:  ("Artistas más energéticos",                     "umbral energy + mín. canciones"),
    7:  ("Evolución del contenido explícito por año",   "rango de años"),
    8:  ("Álbumes con mayor duración total",             "nº álbumes"),
    9:  ("Positividad vs bailabilidad por año",          "rango de años"),
    10: ("Búsqueda de canciones por nombre",             "término + nº resultados"),
}

INNER = BOX - 4   # espacio disponible entre ║  y  ║


def print_menu():
    print()
    print(box_top())
    print(box_line("  SPOTIFY DATA WAREHOUSE  ·  CONSULTAS OLAP", fill=" "))
    print(box_sep())
    for num, (desc, param) in QUERIES.items():
        label = f"{num:2d}.  {desc}"
        if param:
            label += f"  [{param}]"
        print(box_line(f" {label}"))
    print(box_sep())
    print(box_line(" 11.  Ejecutar TODAS las consultas  (parámetros por defecto)"))
    print(box_line("  0.  Salir"))
    print(box_bot())
    print()


def execute_query(engine, num, defaults=False):
    """Ejecuta la consulta num y devuelve (descripción, cols, rows)."""
    desc = QUERIES[num][0]

    if num == 1:
        cols, rows = q1_conteo(engine)
    elif num == 2:
        lim = 20 if defaults else ask_int("Número de artistas a mostrar", 20)
        cols, rows = q2_top_artistas(engine, lim)
    elif num == 3:
        cols, rows = q3_evolucion_decadas(engine)
    elif num == 4:
        lim = 20 if defaults else ask_int("Número de canciones a mostrar", 20)
        cols, rows = q4_mas_bailables(engine, lim)
    elif num == 5:
        cols, rows = q5_tonalidad_modo(engine)
    elif num == 6:
        if defaults:
            umbral, min_c = 0.8, 10
        else:
            umbral = ask_float("Umbral mínimo de energy (0-1)", 0.8)
            min_c  = ask_int("Mínimo de canciones por artista", 10)
        cols, rows = q6_artistas_energeticos(engine, umbral, min_c)
    elif num == 7:
        if defaults:
            ai, af = 1990, 2021
        else:
            ai = ask_int("Año de inicio", 1990)
            af = ask_int("Año de fin",    2021)
        cols, rows = q7_contenido_explicito(engine, ai, af)
    elif num == 8:
        lim = 20 if defaults else ask_int("Número de álbumes a mostrar", 20)
        cols, rows = q8_albums_duracion(engine, lim)
    elif num == 9:
        if defaults:
            ai, af = 2000, 2021
        else:
            ai = ask_int("Año de inicio", 2000)
            af = ask_int("Año de fin",    2021)
        cols, rows = q9_valence_vs_dance(engine, ai, af)
    elif num == 10:
        if defaults:
            term, lim = "love", 20
        else:
            term = ask_str("Término de búsqueda", "love")
            lim  = ask_int("Número de resultados", 20)
        cols, rows = q10_buscar_canciones(engine, term, lim)
    else:
        return None, None, None

    return desc, cols, rows


def save_results(blocks):
    """Guarda bloques de resultados en un fichero .txt con marca de tiempo."""
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(OUTPUT_DIR, f"resultados_olap_{ts}.txt")
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write("SPOTIFY DATA WAREHOUSE — RESULTADOS OLAP\n")
        fh.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        for title, tbl in blocks:
            fh.write("\n" + "=" * 70 + "\n")
            fh.write(f"  {title}\n")
            fh.write("=" * 70 + "\n")
            fh.write(tbl + "\n")
    return path


# ─────────────────────────────────────────────────────────────────────────────
# Punto de entrada
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print()
    print("  Conectando a MySQL…", end="", flush=True)
    engine = get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        print(f"\n  ✗ No se puede conectar a MySQL: {e}")
        print("    Comprueba etl_config.py y que el servidor esté activo.")
        sys.exit(1)

    detect_schema(engine)
    modo = "con" if HAS_TIME_ID else "sin"
    print(f" OK  (modo: {modo} dimensión tiempo)")

    while True:
        print_menu()
        choice = input("  Elige una opción: ").strip()
        print()

        if choice == '0':
            print("  ¡Hasta pronto!\n")
            break

        # ── Ejecutar todas ────────────────────────────────────────────────
        if choice == '11':
            print("  Ejecutando todas las consultas con parámetros por defecto…\n")
            blocks = []
            ok = err = 0
            for num in QUERIES:
                title = QUERIES[num][0]
                print(f"  ▸ Q{num:02d}  {title}")
                try:
                    desc, cols, rows = execute_query(engine, num, defaults=True)
                    tbl = fmt_table(rows, cols)
                    print(tbl)
                    blocks.append((f"Q{num:02d}. {desc}", tbl))
                    ok += 1
                except Exception as e:
                    msg = f"    ✗ Error: {e}\n"
                    print(msg)
                    blocks.append((f"Q{num:02d}. {title}", msg))
                    err += 1

            path = save_results(blocks)
            print(f"  {'─' * 60}")
            print(f"  Resumen: {ok} correctas  /  {err} con error")
            print(f"  Guardado en: {os.path.basename(path)}")
            print(f"  {'─' * 60}\n")
            continue

        # ── Consulta individual ───────────────────────────────────────────
        try:
            num = int(choice)
        except ValueError:
            print("  ✗ Opción no válida. Introduce un número del menú.\n")
            continue

        if num not in QUERIES:
            print("  ✗ Opción fuera de rango.\n")
            continue

        print(f"  {'─' * 60}")
        print(f"  Q{num:02d}  {QUERIES[num][0]}")
        print(f"  {'─' * 60}\n")

        try:
            desc, cols, rows = execute_query(engine, num)
            tbl = fmt_table(rows, cols)
            print(tbl)
            path = save_results([(f"Q{num:02d}. {desc}", tbl)])
            print(f"  ✓ Resultado guardado: {os.path.basename(path)}\n")
        except Exception as e:
            print(f"  ✗ Error ejecutando la consulta: {e}\n")


if __name__ == "__main__":
    main()
