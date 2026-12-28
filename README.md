
## Tablero interactivo

[![Abrir en Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://convocatorias-oficiales-app-bi-azqitl9fop5jr3wrkxrmvt.streamlit.app/)

- Enlace directo: [https://convocatorias-oficiales-app-bi-azqitl9fop5jr3wrkxrmvt.streamlit.app/](https://convocatorias-oficiales-app-bi-azqitl9fop5jr3wrkxrmvt.streamlit.app/)


# Convocatorias Oficiales Administrativos (OCA-52 vs. OCA-53) — BI, Gobernanza de Datos y Simulación

Proyecto de portafolio enfocado en **ingeniería de datos (ETL)**, **gobernanza/NLP aplicado a catálogos**, **modelado SQL**, **análisis de brechas de costos** y **simulación de escenarios presupuestales** sobre el dataset de carreras profesionales convocadas (vigencias 2025 y 2026).

## Decisión metodológica (por qué no hay ML supervisado)
Con **64 registros** (32 carreras × 2 vigencias) y un cambio estructural entre cortes, entrenar un modelo predictivo supervisado introduciría fuga de datos y sobreajuste severo. El valor analítico del repositorio está en:
- Trazabilidad y limpieza reproducible del catálogo fuente.
- Detección de solapes taxonómicos mediante TF-IDF + similitud coseno.
- Modelo dimensional y vistas SQL (`SQLite`).
- Validación de tarifas y simulación Monte Carlo para planeación.

## Hallazgos clave
- **Contracción de oferta:** las carreras convocadas pasan de **18** en OCA-52 (2025) a **6** en OCA-53 (2026), una variación de **-12** carreras (**-66,7 %**).
- **Rotación total en el corte:** **18** carreras salen (`SI->NO`), **6** entran (`NO->SI`) y **8** permanecen sin convocar.
- **Taxonomía y solapes (NLP):** 32 carreras agrupadas en **6 áreas**; se detectaron **7 pares candidatos a solape** (similitud coseno ≥ 0,45), encabezados por el cruce entre `INGENIERIA CONTROL Y AUTOMATIZACION O AFINES` y `INGENIERIA MECATRONICA, CONTROL Y AUTOMATIZACION O AFINES` (0,833).
- **Estructura de costos y brecha por género:** cuando aplica incorporación, el total reportado es **$1.935.662 COP** (hombres) y **$1.996.975 COP** (mujeres), una brecha de **$61.313 COP** (**3,17 %**), explicada principalmente por exámenes psicofísicos. *(Nota de auditoría: en `v_brecha_costos` se detectó una anomalía en OCA-53 con diferencia en psicofísicos igual a 0 que requiere revisión con el área fuente).*
- **Simulación de planeación (10.000 corridas, supuesto 20–120 cupos y 30 %–70 % mujeres):** costo mediano (P50) de **$136.319.763 COP** (P5–P95: $49,0M–$226,6M) e impacto mediano de la brecha de **$2.023.329 COP**.

## Arquitectura del repositorio
- `data/raw/`: CSV original sin modificar.
- `data/processed/`: `dim_carreras.csv`, `fact_convocatorias.csv`, `convocatorias.db`, `kpis_summary.json`, `nlp_taxonomy_audit.json`, `stats_simulation_report.json`, `posibles_solapes_carreras.csv` y `resumen_por_area.csv`.
- `src/`:
  - `clean_convocatorias.py`: normalización de encabezados, encoding, tipado numérico y `etl_audit.json`.
  - `analyze_kpi.py`: KPIs de transición, brechas y gráficos.
  - `nlp_taxonomy.py`: clasificación en 6 áreas y detección de solapes.
  - `stats_simulation.py`: validación de rubros y simulación Monte Carlo.
  - `build_sqlite_db.py`: carga de tablas y vistas SQL (`v_transicion_carreras`, `v_resumen_area_vigencia`, `v_brecha_costos`).
- `reports/figures/`: visualizaciones exportadas.

## Reproducibilidad
```bash
VENV_PY=".venv/bin/python"
$VENV_PY src/clean_convocatorias.py
$VENV_PY src/analyze_kpi.py
$VENV_PY src/nlp_taxonomy.py
$VENV_PY src/stats_simulation.py
$VENV_PY src/build_sqlite_db.py