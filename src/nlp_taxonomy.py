from pathlib import Path
import json
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)


def classify_area(career: str) -> str:
    c = career.upper()
    if any(k in c for k in ["MEDICINA", "ODONTOLOGIA", "BACTERIOLOGIA", "ENFERMERIA", "PSICOLOGIA", "HOSPITALARIA"]):
        return "Ciencias de la Salud"
    if any(k in c for k in ["INGENIERIA", "INGENIERO", "ARQUITECTURA"]):
        return "Ingeniería y Arquitectura"
    if any(k in c for k in ["SEGURIDAD Y SALUD", "HIGIENE"]):
        return "Seguridad y Salud en el Trabajo"
    if any(k in c for k in ["ADMINISTRACION", "CONTADURIA", "MERCADEO"]):
        return "Ciencias Económicas y Administrativas"
    if any(k in c for k in ["DERECHO", "CIENCIAS POLITICAS", "TRABAJO SOCIAL", "COMUNICACION", "DISEÑO"]):
        return "Ciencias Sociales, Jurídicas y Humanas"
    if any(k in c for k in ["LICENCIADO", "EDUCACION", "IDIOMAS"]):
        return "Educación y Ciencias Básicas"
    return "Otras Áreas"


def main() -> None:
    dim = pd.read_csv(PROC_DIR / "dim_carreras.csv")
    fact = pd.read_csv(PROC_DIR / "fact_convocatorias.csv")

    dim["area_conocimiento"] = dim["carrera"].apply(classify_area)
    dim.to_csv(PROC_DIR / "dim_carreras.csv", index=False)

    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    tfidf = vec.fit_transform(dim["carrera"])
    sim_matrix = cosine_similarity(tfidf)

    candidatos = []
    n = len(dim)
    for i in range(n):
        for j in range(i + 1, n):
            score = float(sim_matrix[i, j])
            if score >= 0.45:
                candidatos.append(
                    {
                        "carrera_a": dim.loc[i, "carrera"],
                        "carrera_b": dim.loc[j, "carrera"],
                        "similitud_coseno": round(score, 3),
                        "area_a": dim.loc[i, "area_conocimiento"],
                        "area_b": dim.loc[j, "area_conocimiento"],
                    }
                )

    df_sim = pd.DataFrame(candidatos).sort_values("similitud_coseno", ascending=False)
    df_sim.to_csv(PROC_DIR / "posibles_solapes_carreras.csv", index=False)

    merged = fact.merge(dim[["carrera_id", "area_conocimiento"]], on="carrera_id", how="left")
    resumen_area = (
        merged.groupby(["area_conocimiento", "vigencia", "se_convoco"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    resumen_area.to_csv(PROC_DIR / "resumen_por_area.csv", index=False)

    output = {
        "total_areas": int(dim["area_conocimiento"].nunique()),
        "distribucion_areas": dim["area_conocimiento"].value_counts().to_dict(),
        "pares_similares_detectados": int(len(df_sim)),
        "top_pares_similares": df_sim.head(5).to_dict(orient="records"),
    }
    (PROC_DIR / "nlp_taxonomy_audit.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
