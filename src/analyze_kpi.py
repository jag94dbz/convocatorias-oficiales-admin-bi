import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
FIG_DIR = BASE_DIR / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    fact = pd.read_csv(PROC_DIR / "fact_convocatorias.csv")

    # 1. Resumen por vigencia y curso
    resumen_curso = (
        fact.groupby(["curso", "vigencia", "se_convoco"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    resumen_curso["tasa_convocatoria_pct"] = (
        resumen_curso["SI"] / (resumen_curso["SI"] + resumen_curso["NO"]) * 100
    ).round(2)

    # 2. Transición 2025 -> 2026 por carrera
    piv = fact.pivot(index="carrera", columns="vigencia", values="se_convoco").fillna("NO")
    piv["estado_transicion"] = "No convocada"
    piv.loc[(piv[2025] == "SI") & (piv[2026] == "SI"), "estado_transicion"] = "Mantiene (SI->SI)"
    piv.loc[(piv[2025] == "SI") & (piv[2026] == "NO"), "estado_transicion"] = "Sale en 2026 (SI->NO)"
    piv.loc[(piv[2025] == "NO") & (piv[2026] == "SI"), "estado_transicion"] = "Entra en 2026 (NO->SI)"

    # 3. Costos cuando aplica (total_costo_hombre > 0)
    conv_costos = fact[fact["total_costo_hombre"] > 0]
    brecha_cop = int(conv_costos["brecha_genero_cop"].iloc[0]) if not conv_costos.empty else 0
    costo_h = int(conv_costos["total_costo_hombre"].iloc[0]) if not conv_costos.empty else 0
    costo_m = int(conv_costos["total_costo_mujer"].iloc[0]) if not conv_costos.empty else 0

    kpis = {
        "total_carreras_unicas": int(fact["carrera"].nunique()),
        "convocadas_2025": int(((fact["vigencia"] == 2025) & (fact["se_convoco"] == "SI")).sum()),
        "convocadas_2026": int(((fact["vigencia"] == 2026) & (fact["se_convoco"] == "SI")).sum()),
        "variacion_abs_convocadas": int(
            ((fact["vigencia"] == 2026) & (fact["se_convoco"] == "SI")).sum()
            - ((fact["vigencia"] == 2025) & (fact["se_convoco"] == "SI")).sum()
        ),
        "conteo_transiciones": piv["estado_transicion"].value_counts().to_dict(),
        "total_costo_hombre_cop": costo_h,
        "total_costo_mujer_cop": costo_m,
        "brecha_genero_cop": brecha_cop,
        "brecha_genero_pct": round((brecha_cop / costo_h) * 100, 2) if costo_h else 0.0,
    }
    (PROC_DIR / "kpis_summary.json").write_text(
        json.dumps(kpis, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Gráfico 1: Convocadas vs no convocadas por curso
    ax = resumen_curso.set_index("curso")[["SI", "NO"]].plot(
        kind="bar", figsize=(7, 4), color=["#27ae60", "#c0392b"]
    )
    ax.set_title("Carreras convocadas (SI) vs. no convocadas (NO)")
    ax.set_xlabel("Curso")
    ax.set_ylabel("Cantidad de carreras")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "convocatorias_por_curso.png", dpi=150)
    plt.close()

    # Gráfico 2: Transición 2025 -> 2026
    trans_counts = piv["estado_transicion"].value_counts()
    ax2 = trans_counts.sort_values().plot(kind="barh", figsize=(8, 4), color="#2c3e50")
    ax2.set_title("Transición de carreras: OCA-52 (2025) -> OCA-53 (2026)")
    ax2.set_xlabel("Número de carreras")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "transicion_carreras_2025_2026.png", dpi=150)
    plt.close()

    # Gráfico 3: Desglose de costos por género (cuando aplica)
    if not conv_costos.empty:
        row = conv_costos.iloc[0]
        rubros = pd.DataFrame(
            {
                "Hombres": [
                    row["costo_inscripcion"],
                    row["costo_psicofisicos_hombres"],
                    row["valor_prueba_fisica"],
                    row["valor_estudio_seguridad"],
                ],
                "Mujeres": [
                    row["costo_inscripcion"],
                    row["costo_psicofisicos_mujeres"],
                    row["valor_prueba_fisica"],
                    row["valor_estudio_seguridad"],
                ],
            },
            index=["Inscripción", "Psicofísicos", "Prueba física", "Estudio seguridad"],
        )
        ax3 = rubros.plot(kind="bar", figsize=(8, 4.5), color=["#34495e", "#e67e22"])
        ax3.set_title("Estructura de costos de incorporación por género (COP)")
        ax3.set_ylabel("Pesos colombianos (COP)")
        plt.xticks(rotation=0)
        plt.tight_layout()
        plt.savefig(FIG_DIR / "costos_por_genero.png", dpi=150)
        plt.close()

    print("KPIs generados en data/processed/kpis_summary.json")
    print(json.dumps(kpis, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
