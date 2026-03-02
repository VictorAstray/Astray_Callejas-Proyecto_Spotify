# Presentación — Data Warehouse de Spotify
**Autores:** Víctor Astray Roma y Jesús Callejas Soto  
**Asignatura:** Bases de Datos Avanzadas — Universidad de Castilla-La Mancha  
**Fecha:** Marzo 2026

> ⚠️ Este documento es un **borrador** de la presentación. La versión definitiva se entregará en la tarea exprofeso habilitada a tal efecto.

---

## Diapositiva 1 — Portada

**Data Warehouse de Spotify**  
Análisis de 1,2 millones de canciones con modelo dimensional en estrella

*Víctor Astray Roma · Jesús Callejas Soto*  
*Bases de Datos Avanzadas — UCLM — Marzo 2026*

---

## Diapositiva 2 — ¿Qué hemos construido?

Un **Data Warehouse** que permite analizar las características musicales de más de **1,2 millones de canciones** de Spotify desde 1922 hasta 2021.

**Preguntas que responde:**
- ¿Qué artistas dominan el catálogo?
- ¿Cómo ha cambiado el sonido de la música a lo largo de las décadas?
- ¿Las canciones actuales son más bailables pero menos alegres?
- ¿Ha aumentado el contenido explícito con los años?

---

## Diapositiva 3 — Los datos de origen

**Fuente:** `tracks_features.csv` — Kaggle (extraído desde la API de Spotify)

| Dato | Valor |
|------|-------|
| Filas | 1.204.025 canciones |
| Columnas | 24 atributos por canción |
| Tamaño | ~330 MB |
| Período | 1922 – 2021 |

**Métricas de audio por canción:** `danceability`, `energy`, `loudness`, `speechiness`, `acousticness`, `instrumentalness`, `liveness`, `valence`, `tempo`, `key`, `mode`, `time_signature`

---

## Diapositiva 4 — El modelo de datos: Esquema en Estrella

```
         dim_time (99 años)
               │
dim_artist ────┼──── fact_track_features ──── dim_album
(132.879)      │         (1.204.022)          (118.381)
               │
          dim_track (1.204.022)
```

- **4 tablas de dimensión:** quién (artista), qué (canción), dónde (álbum), cuándo (año)
- **1 tabla de hechos:** las 12 métricas de audio de cada canción + las 4 FKs
- **Claves subrogadas** en todas las dimensiones (IDs numéricos enteros)

---

## Diapositiva 5 — El pipeline ETL

**Flujo de trabajo:**

```
CSV (330 MB) → [pandas] → Transformación → [SQLAlchemy] → MySQL
```

**5 pasos ejecutados en orden:**
1. Carga `dim_time` (~1 seg) — extrae años únicos
2. Carga `dim_artist` (~20 seg) — parsea listas de artistas
3. Carga `dim_album` (~30 seg) — extrae álbumes únicos
4. Carga `dim_track` (~160 seg) — 1,2M canciones en lotes de 1.000
5. Carga `fact_track_features` (~6 min) — lookup de FKs en memoria

**Total ETL: ~9 minutos** para 1,2 millones de registros

---

## Diapositiva 6 — Retos técnicos

| Reto | Solución |
|------|----------|
| Campo `artists` formato lista Python serializada | `ast.literal_eval()` + fallback manual |
| 1,2M filas → rendimiento | Carga por lotes + lookup en diccionarios Python |
| FK check bloquea TRUNCATE | `SET FOREIGN_KEY_CHECKS=0` temporal |
| Nombres >255 chars | Truncado a 499 chars + índice UNIQUE(255) |
| Fechas con formato variable | Extraer solo los 4 primeros chars (el año) |

---

## Diapositiva 7 — Consultas OLAP: ejemplos

**Q3 — Evolución sonora por década:**

| Década | Acusticidad | Bailabilidad | Loudness |
|--------|:-----------:|:------------:|:--------:|
| 1920s | 0.91 | 0.41 | -22 dB |
| 1960s | 0.72 | 0.47 | -14 dB |
| 1990s | 0.38 | 0.58 | -10 dB |
| 2010s | 0.21 | 0.64 | -7 dB |

La música se vuelve más eléctrica, más bailable y más alta cada década.

---

## Diapositiva 8 — Consultas OLAP: más hallazgos

**Q5 — Tonalidad más frecuente:** Do Mayor (C Major)

**Q7 — Contenido explícito:**
- 1990: <1% de canciones explícitas
- 2010: ~5%
- 2020: >15%

**Q9 — La paradoja moderna:**  
La `danceability` sube ↑ mientras la `valence` baja ↓  
→ La música actual es más bailable pero emocionalmente más oscura

---

## Diapositiva 9 — Resultados finales

| Componente | Estado | Registros |
|------------|:------:|:---------:|
| `dim_time` | ✅ | 99 |
| `dim_artist` | ✅ | 132.879 |
| `dim_album` | ✅ | 118.381 |
| `dim_track` | ✅ | 1.204.022 |
| `fact_track_features` | ✅ | 1.204.022 |
| Consultas OLAP | ✅ | 10 consultas |
| Integridad referencial | ✅ | 0 FKs nulas |

---

## Diapositiva 10 — Conclusiones

- ✅ Data Warehouse funcional con 1,2M de hechos sobre un dataset real
- ✅ ETL automatizado, modular y re-ejecutable (~9 min)
- ✅ 10 consultas OLAP con hallazgos relevantes sobre la evolución musical
- ✅ Integridad referencial perfecta
- ✅ Código documentado y limpio

**Lo más valioso aprendido:**  
Diseñar para el análisis (no para la transacción), gestionar volumen con lotes, y cómo un esquema estrella simplifica enormemente las consultas analíticas.

---

*Víctor Astray Roma y Jesús Callejas Soto — UCLM — Marzo 2026*
