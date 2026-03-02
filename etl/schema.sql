-- ============================================================
-- SCHEMA.SQL — Spotify Data Warehouse
-- Esquema en estrella para MySQL 8.0
-- Autores: Víctor Astray Roma y Jesús Callejas Soto
-- ============================================================

-- Usar la base de datos (créala antes si no existe)
CREATE DATABASE IF NOT EXISTS spotify_dw
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE spotify_dw;

-- ============================================================
-- DIMENSIONES
-- ============================================================

-- dim_time: años del dataset (1922–2021)
CREATE TABLE IF NOT EXISTS dim_time (
    time_id   INT          NOT NULL AUTO_INCREMENT,
    year      SMALLINT     NOT NULL,
    decade    SMALLINT     NOT NULL COMMENT 'Decade: 1920, 1930, ...',
    era       VARCHAR(20)  NOT NULL COMMENT 'Era: Pre-50s, 50s-70s, 80s-90s, 2000s+',
    PRIMARY KEY (time_id),
    UNIQUE KEY uq_year (year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- dim_artist: artistas únicos
CREATE TABLE IF NOT EXISTS dim_artist (
    artist_id     INT           NOT NULL AUTO_INCREMENT,
    artist_name   VARCHAR(500)  NOT NULL,
    PRIMARY KEY (artist_id),
    UNIQUE KEY uq_artist_name (artist_name(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- dim_album: álbumes únicos
CREATE TABLE IF NOT EXISTS dim_album (
    album_id    INT           NOT NULL AUTO_INCREMENT,
    album_name  VARCHAR(500)  NOT NULL,
    PRIMARY KEY (album_id),
    UNIQUE KEY uq_album_name (album_name(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- dim_track: canciones
CREATE TABLE IF NOT EXISTS dim_track (
    track_id      INT           NOT NULL AUTO_INCREMENT,
    spotify_id    VARCHAR(50)   NOT NULL,
    track_name    VARCHAR(500)  NOT NULL,
    duration_ms   INT           NOT NULL DEFAULT 0,
    explicit      TINYINT(1)    NOT NULL DEFAULT 0,
    disc_number   INT           NOT NULL DEFAULT 1,
    track_number  INT           NOT NULL DEFAULT 1,
    PRIMARY KEY (track_id),
    UNIQUE KEY uq_spotify_id (spotify_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA DE HECHOS
-- ============================================================

CREATE TABLE IF NOT EXISTS fact_track_features (
    fact_id              BIGINT        NOT NULL AUTO_INCREMENT,
    track_id             INT           NOT NULL,
    artist_id            INT           NOT NULL,
    album_id             INT           NOT NULL,
    time_id              INT           NOT NULL,
    -- Métricas de audio
    danceability         FLOAT,
    energy               FLOAT,
    loudness             FLOAT,
    speechiness          FLOAT,
    acousticness         FLOAT,
    instrumentalness     FLOAT,
    liveness             FLOAT,
    valence              FLOAT,
    tempo                FLOAT,
    key_val              TINYINT,
    mode_val             TINYINT,
    time_signature       TINYINT,
    PRIMARY KEY (fact_id),
    CONSTRAINT fk_fact_track   FOREIGN KEY (track_id)   REFERENCES dim_track(track_id),
    CONSTRAINT fk_fact_artist  FOREIGN KEY (artist_id)  REFERENCES dim_artist(artist_id),
    CONSTRAINT fk_fact_album   FOREIGN KEY (album_id)   REFERENCES dim_album(album_id),
    CONSTRAINT fk_fact_time    FOREIGN KEY (time_id)    REFERENCES dim_time(time_id),
    INDEX idx_artist  (artist_id),
    INDEX idx_album   (album_id),
    INDEX idx_time    (time_id),
    INDEX idx_track   (track_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
