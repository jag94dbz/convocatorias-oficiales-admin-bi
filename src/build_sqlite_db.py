from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
DB_PATH = PROC_DIR / "convocatorias.db"

SCHEMA_SQL = """
DROP VIEW IF EXISTS v_transicion_carreras;
DROP VIEW IF EXISTS v_resumen_area_vigencia;
DROP VIEW IF EXISTS v_brecha_costos;
DROP TABLE IF EXISTS fact_convocatorias;
DROP TABLE IF EXISTS dim_carreras;

CREATE TABLE dim_carreras (
    carrera_id INTEGER PRIMARY KEY,
    carrera_raw TEXT,
    carrera TEXT NOT NULL,
    area_conocimiento TEXT
);

CREATE TABLE fact_convocatorias (
    curso TEXT NOT NULL,
    vigencia INTEGER NOT NULL,
    carrera_id INTEGER NOT NULL REFERENCES dim_carreras(carrera_id),
    carrera TEXT NOT NULL,
    se_convoco TEXT NOT NULL,
    costo_inscripcion INTEGER,
    costo_psicofisicos_hombres INTEGER,
    costo_psicofisicos_mujeres INTEGER,
    valor_prueba_fisica INTEGER,
    valor_estudio_seguridad INTEGER,
    total_costo_hombre INTEGER,
    total_costo_mujer INTEGER,
    brecha_genero_cop INTEGER
);

CREATE VIEW v_transicion_carreras AS
SELECT
    d.carrera_id,
    d.carrera,
    d.area_conocimiento,
    MAX(CASE WHEN f.vigencia = 2025 THEN f.se_convoco END) AS conv_2025,
    MAX(CASE WHEN f.vigencia = 2026 THEN f.se_convoco END) AS conv_2026,
    CASE
        WHEN MAX(CASE WHEN f.vigencia = 2025 THEN f.se_convoco END) = 'SI'
         AND MAX(CASE WHEN f.vigencia = 2026 THEN f.se_convoco END) = 'SI' THEN 'Mantiene (SI->SI)'
        WHEN MAX(CASE WHEN f.vigencia = 2025 THEN f.se_convoco END) = 'SI'
         AND MAX(CASE WHEN f.vigencia = 2026 THEN f.se_convoco END) = 'NO' THEN 'Sale en 2026 (SI->NO)'
        WHEN MAX(CASE WHEN f.vigencia = 2025 THEN f.se_convoco END) = 'NO'
         AND MAX(CASE WHEN f.vigencia = 2026 THEN f.se_convoco END) = 'SI' THEN 'Entra en 2026 (NO->SI)'
        ELSE 'No convocada'
    END AS estado_transicion
FROM dim_carreras d
LEFT JOIN fact_convocatorias f ON d.carrera_id = f.carrera_id
GROUP BY d.carrera_id, d.carrera, d.area_conocimiento;

CREATE VIEW v_resumen_area_vigencia AS
SELECT
    d.area_conocimiento,
    f.vigencia,
    SUM(CASE WHEN f.se_convoco = 'SI' THEN 1 ELSE 0 END) AS convocadas_si,
    SUM(CASE WHEN f.se_convoco = 'NO' THEN 1 ELSE 0 END) AS no_convocadas_no,
    COUNT(*) AS total_registros
FROM fact_convocatorias f
JOIN dim_carreras d ON f.carrera_id = d.carrera_id
GROUP BY d.area_conocimiento, f.vigencia;

CREATE VIEW v_brecha_costos AS
SELECT DISTINCT
    curso,
    vigencia,
    total_costo_hombre,
    total_costo_mujer,
    brecha_genero_cop,
    (costo_psicofisicos_mujeres - costo_psicofisicos_hombres) AS diff_psicofisicos_cop
FROM fact_convocatorias
WHERE total_costo_hombre > 0;
"""


def main() -> None:
    dim = pd.read_csv(PROC_DIR / "dim_carreras.csv")
    fact = pd.read_csv(PROC_DIR / "fact_convocatorias.csv")

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA_SQL)
        dim.to_sql("dim_carreras", conn, if_exists="append", index=False)
        fact.to_sql("fact_convocatorias", conn, if_exists="append", index=False)

        print("Vistas creadas en:", DB_PATH)
        print("\nConteo por transición:")
        print(
            pd.read_sql_query(
                "SELECT estado_transicion, COUNT(*) AS n FROM v_transicion_carreras GROUP BY estado_transicion ORDER BY n DESC",
                conn,
            ).to_string(index=False)
        )
        print("\nBrecha de costos:")
        print(pd.read_sql_query("SELECT * FROM v_brecha_costos", conn).to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
