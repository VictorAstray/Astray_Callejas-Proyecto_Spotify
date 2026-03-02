-- ============================================================
-- CONSULTAS OLAP — Spotify Data Warehouse
-- 10 análisis analíticos sobre fact_track_features
-- Autores: Víctor Astray Roma y Jesús Callejas Soto
-- ============================================================

USE spotify_dw;

-- ============================================================
-- Q1. Conteo de registros por tabla
-- ============================================================
SELECT 'dim_time'            AS tabla, COUNT(*) AS registros FROM dim_time
UNION ALL
SELECT 'dim_artist',                   COUNT(*) FROM dim_artist
UNION ALL
SELECT 'dim_album',                    COUNT(*) FROM dim_album
UNION ALL
SELECT 'dim_track',                    COUNT(*) FROM dim_track
UNION ALL
SELECT 'fact_track_features',          COUNT(*) FROM fact_track_features;


-- ============================================================
-- Q2. Top artistas con más canciones (configurable: LIMIT N)
-- ============================================================
SELECT
    da.artist_name,
    COUNT(*)                    AS total_canciones,
    ROUND(AVG(f.danceability), 3) AS avg_danceability,
    ROUND(AVG(f.energy), 3)       AS avg_energy,
    ROUND(AVG(f.valence), 3)      AS avg_valence
FROM fact_track_features f
JOIN dim_artist da ON f.artist_id = da.artist_id
GROUP BY da.artist_id, da.artist_name
ORDER BY total_canciones DESC
LIMIT 20;


-- ============================================================
-- Q3. Evolución de características de audio por década
-- ============================================================
SELECT
    dt.decade,
    COUNT(*)                         AS total_canciones,
    ROUND(AVG(f.danceability), 3)    AS avg_danceability,
    ROUND(AVG(f.energy), 3)          AS avg_energy,
    ROUND(AVG(f.valence), 3)         AS avg_valence,
    ROUND(AVG(f.tempo), 1)           AS avg_tempo,
    ROUND(AVG(f.loudness), 2)        AS avg_loudness,
    ROUND(AVG(f.acousticness), 3)    AS avg_acousticness
FROM fact_track_features f
JOIN dim_time dt ON f.time_id = dt.time_id
GROUP BY dt.decade
ORDER BY dt.decade;


-- ============================================================
-- Q4. Canciones más bailables (configurable: LIMIT N)
-- ============================================================
SELECT
    dtr.track_name,
    da.artist_name,
    dal.album_name,
    dt.year,
    f.danceability,
    f.energy,
    f.valence
FROM fact_track_features f
JOIN dim_track  dtr ON f.track_id   = dtr.track_id
JOIN dim_artist da  ON f.artist_id  = da.artist_id
JOIN dim_album  dal ON f.album_id   = dal.album_id
JOIN dim_time   dt  ON f.time_id    = dt.time_id
ORDER BY f.danceability DESC
LIMIT 20;


-- ============================================================
-- Q5. Distribución por tonalidad (key) y modo mayor/menor
-- ============================================================
SELECT
    f.key_val,
    CASE f.key_val
        WHEN 0  THEN 'C'
        WHEN 1  THEN 'C#/Db'
        WHEN 2  THEN 'D'
        WHEN 3  THEN 'D#/Eb'
        WHEN 4  THEN 'E'
        WHEN 5  THEN 'F'
        WHEN 6  THEN 'F#/Gb'
        WHEN 7  THEN 'G'
        WHEN 8  THEN 'G#/Ab'
        WHEN 9  THEN 'A'
        WHEN 10 THEN 'A#/Bb'
        WHEN 11 THEN 'B'
        ELSE 'Desconocido'
    END                              AS tonalidad,
    CASE f.mode_val
        WHEN 1 THEN 'Mayor'
        WHEN 0 THEN 'Menor'
        ELSE 'Otro'
    END                              AS modo,
    COUNT(*)                         AS total_canciones,
    ROUND(AVG(f.valence), 3)         AS avg_valence
FROM fact_track_features f
WHERE f.key_val IS NOT NULL AND f.mode_val IS NOT NULL
GROUP BY f.key_val, f.mode_val
ORDER BY total_canciones DESC;


-- ============================================================
-- Q6. Artistas más energéticos (configurable: umbral energy)
-- ============================================================
SELECT
    da.artist_name,
    COUNT(*)                    AS total_canciones,
    ROUND(AVG(f.energy), 3)    AS avg_energy,
    ROUND(AVG(f.loudness), 2)  AS avg_loudness,
    ROUND(AVG(f.tempo), 1)     AS avg_tempo
FROM fact_track_features f
JOIN dim_artist da ON f.artist_id = da.artist_id
WHERE f.energy >= 0.8
GROUP BY da.artist_id, da.artist_name
HAVING total_canciones >= 10
ORDER BY avg_energy DESC
LIMIT 20;


-- ============================================================
-- Q7. Evolución del contenido explícito por año
--     (configurable: rango de años)
-- ============================================================
SELECT
    dt.year,
    COUNT(*)                                                       AS total_canciones,
    SUM(CASE WHEN dtr.explicit = 1 THEN 1 ELSE 0 END)             AS canciones_explicitas,
    ROUND(
        100.0 * SUM(CASE WHEN dtr.explicit = 1 THEN 1 ELSE 0 END) / COUNT(*),
        2
    )                                                              AS pct_explicito
FROM fact_track_features f
JOIN dim_time  dt  ON f.time_id  = dt.time_id
JOIN dim_track dtr ON f.track_id = dtr.track_id
WHERE dt.year BETWEEN 1990 AND 2021
GROUP BY dt.year
ORDER BY dt.year;


-- ============================================================
-- Q8. Álbumes con mayor duración total (configurable: LIMIT N)
-- ============================================================
SELECT
    dal.album_name,
    COUNT(*)                                AS total_canciones,
    ROUND(SUM(dtr.duration_ms) / 60000, 1) AS duracion_total_min,
    ROUND(AVG(dtr.duration_ms) / 60000, 2) AS duracion_media_min
FROM fact_track_features f
JOIN dim_album dal ON f.album_id  = dal.album_id
JOIN dim_track dtr ON f.track_id  = dtr.track_id
GROUP BY dal.album_id, dal.album_name
HAVING total_canciones >= 5
ORDER BY duracion_total_min DESC
LIMIT 20;


-- ============================================================
-- Q9. Positividad (valence) vs bailabilidad por año
--     (configurable: rango de años)
-- ============================================================
SELECT
    dt.year,
    ROUND(AVG(f.valence), 3)       AS avg_valence,
    ROUND(AVG(f.danceability), 3)  AS avg_danceability,
    ROUND(AVG(f.energy), 3)        AS avg_energy,
    COUNT(*)                        AS total_canciones
FROM fact_track_features f
JOIN dim_time dt ON f.time_id = dt.time_id
WHERE dt.year BETWEEN 2000 AND 2021
GROUP BY dt.year
ORDER BY dt.year;


-- ============================================================
-- Q10. Búsqueda de canciones por nombre (configurable: texto)
-- ============================================================
SELECT
    dtr.track_name,
    da.artist_name,
    dal.album_name,
    dt.year,
    f.danceability,
    f.energy,
    f.valence,
    ROUND(dtr.duration_ms / 60000.0, 2) AS duracion_min
FROM fact_track_features f
JOIN dim_track  dtr ON f.track_id  = dtr.track_id
JOIN dim_artist da  ON f.artist_id = da.artist_id
JOIN dim_album  dal ON f.album_id  = dal.album_id
JOIN dim_time   dt  ON f.time_id   = dt.time_id
WHERE dtr.track_name LIKE '%love%'   -- ← cambia "love" por lo que quieras
ORDER BY dt.year DESC
LIMIT 20;
