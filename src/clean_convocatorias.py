from pathlib import Path
import json
import re
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_FILE = BASE_DIR / "data" / "raw" / "CARRERAS_PROFESIONALES_CONVOCADAS_PARA_EL_CUERPO_DE_OFICALES_ADMINISTRATIVOS_20261227.csv"
PROC_DIR = BASE_DIR / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

COLUMN_MAP = {
    "Nombre_del _Curso": "curso",
    "Nombre_De_La_Carrera": "carrera_raw",
    "Vigencia": "vigencia",
    "Se_Convoco": "se_convoco",
    "Costo_Inscripcion": "costo_inscripcion",
    "Costo_Examenes _Psicoficos_Hombres": "costo_psicofisicos_hombres",
    "Costo_Examenes _Psicoficos_Mujeres": "costo_psicofisicos_mujeres",
    "Valor_Prueba_Fisica": "valor_prueba_fisica",
    "Valor_Estudio_Seguridad": "valor_estudio_seguridad",
    "Total_Costo_Inscripcion_Hombre": "total_costo_hombre",
    "Total_Costo_Inscripcion_Mujeres": "total_costo_mujer",
}

def clean_career_name(text: str) -> str:
    s = str(text).strip()
    # Correcciones de codificación y tipeo detectadas en auditoría
    s = s.replace("AUTOMATIZACIàN", "AUTOMATIZACION")
    s = s.replace("YSEGURIDAD", "Y SEGURIDAD")
    s = s.replace("ENSEGURIDAD", "EN SEGURIDAD")
    s = s.replace("A FINES", "AFINES")
    # Quitar comas repetidas o al final y espacios dobles
    s = re.sub(r",+", ",", s).strip(" ,")
    s = re.sub(r"\s+", " ", s)
    return s

def parse_money(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.strip()
        .replace({"No_aplica": "0", "nan": "0", "": "0"})
        .str.replace(",", "", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0).astype(int)

def main() -> None:
    df = pd.read_csv(RAW_FILE)
    raw_rows = len(df)

    # Renombrar columnas
    df = df.rename(columns=COLUMN_MAP)

    # Limpieza de texto y categóricas
    df["curso"] = df["curso"].astype(str).str.strip()
    df["carrera"] = df["carrera_raw"].apply(clean_career_name)
    df["vigencia"] = df["vigencia"].astype(str).str.replace(",", "", regex=False).astype(int)
    df["se_convoco"] = df["se_convoco"].astype(str).str.strip().str.upper()

    # Limpieza de columnas numéricas (costos)
    cost_cols = [
        "costo_inscripcion",
        "costo_psicofisicos_hombres",
        "costo_psicofisicos_mujeres",
        "valor_prueba_fisica",
        "valor_estudio_seguridad",
        "total_costo_hombre",
        "total_costo_mujer",
    ]
    for col in cost_cols:
        df[col] = parse_money(df[col])

    # Cálculo de brecha de costo por género
    df["brecha_genero_cop"] = df["total_costo_mujer"] - df["total_costo_hombre"]

    # Exportar tablas limpias
    dim_carreras = (
        df[["carrera_raw", "carrera"]]
        .drop_duplicates()
        .sort_values("carrera")
        .reset_index(drop=True)
    )
    dim_carreras.insert(0, "carrera_id", range(1, len(dim_carreras) + 1))

    fact_convocatorias = df.merge(dim_carreras[["carrera_id", "carrera"]], on="carrera", how="left")
    fact_convocatorias = fact_convocatorias[
        [
            "curso", "vigencia", "carrera_id", "carrera", "se_convoco",
            "costo_inscripcion", "costo_psicofisicos_hombres", "costo_psicofisicos_mujeres",
            "valor_prueba_fisica", "valor_estudio_seguridad",
            "total_costo_hombre", "total_costo_mujer", "brecha_genero_cop",
        ]
    ]

    dim_carreras.to_csv(PROC_DIR / "dim_carreras.csv", index=False)
    fact_convocatorias.to_csv(PROC_DIR / "fact_convocatorias.csv", index=False)

    audit = {
        "raw_rows": raw_rows,
        "processed_rows": int(len(fact_convocatorias)),
        "unique_careers_cleaned": int(dim_carreras["carrera"].nunique()),
        "careers_with_text_changes": int((dim_carreras["carrera_raw"] != dim_carreras["carrera"]).sum()),
        "convocadas_2025": int(((fact_convocatorias["vigencia"] == 2025) & (fact_convocatorias["se_convoco"] == "SI")).sum()),
        "convocadas_2026": int(((fact_convocatorias["vigencia"] == 2026) & (fact_convocatorias["se_convoco"] == "SI")).sum()),
    }
    (PROC_DIR / "etl_audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Limpieza completada.")
    print(json.dumps(audit, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
