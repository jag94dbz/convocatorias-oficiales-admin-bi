from pathlib import Path
import json
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"


def main() -> None:
    fact = pd.read_csv(PROC_DIR / "fact_convocatorias.csv")

    # 1. Validaciones de consistencia de costos cuando aplica
    conv = fact[fact["total_costo_hombre"] > 0].copy()
    if conv.empty:
        raise ValueError("No hay registros con costos activos para validar.")

    row = conv.iloc[0]
    calc_h = (
        row["costo_inscripcion"]
        + row["costo_psicofisicos_hombres"]
        + row["valor_prueba_fisica"]
        + row["valor_estudio_seguridad"]
    )
    calc_m = (
        row["costo_inscripcion"]
        + row["costo_psicofisicos_mujeres"]
        + row["valor_prueba_fisica"]
        + row["valor_estudio_seguridad"]
    )
    diff_psico = int(row["costo_psicofisicos_mujeres"] - row["costo_psicofisicos_hombres"])
    brecha_total = int(row["total_costo_mujer"] - row["total_costo_hombre"])

    # 2. Simulación de escenarios presupuestales (supuesto de planeación)
    rng = np.random.default_rng(42)
    n_sims = 10_000
    cupos_sim = rng.integers(low=20, high=121, size=n_sims)          # aspirantes totales hipotéticos
    prop_mujeres = rng.uniform(low=0.30, high=0.70, size=n_sims)     # participación femenina hipotética

    mujeres_sim = np.round(cupos_sim * prop_mujeres)
    hombres_sim = cupos_sim - mujeres_sim
    costo_cohorte_cop = hombres_sim * row["total_costo_hombre"] + mujeres_sim * row["total_costo_mujer"]
    sobrecosto_genero_cop = mujeres_sim * brecha_total

    report = {
        "validacion_tarifario": {
            "total_hombre_reportado": int(row["total_costo_hombre"]),
            "total_hombre_calculado_rubros": int(calc_h),
            "total_mujer_reportado": int(row["total_costo_mujer"]),
            "total_mujer_calculado_rubros": int(calc_m),
            "diferencia_psicofisicos_cop": diff_psico,
            "brecha_total_cop": brecha_total,
            "explicado_100pct_por_psicofisicos": bool(diff_psico == brecha_total),
        },
        "simulacion_planeacion_supuesto": {
            "n_simulaciones": n_sims,
            "rango_cupos_hipoteticos": [20, 120],
            "rango_prop_mujeres_hipotetico": [0.30, 0.70],
            "costo_total_cohorte_cop": {
                "p05": int(np.percentile(costo_cohorte_cop, 5)),
                "p50": int(np.percentile(costo_cohorte_cop, 50)),
                "p95": int(np.percentile(costo_cohorte_cop, 95)),
            },
            "impacto_brecha_genero_cohorte_cop": {
                "p05": int(np.percentile(sobrecosto_genero_cop, 5)),
                "p50": int(np.percentile(sobrecosto_genero_cop, 50)),
                "p95": int(np.percentile(sobrecosto_genero_cop, 95)),
            },
        },
    }

    (PROC_DIR / "stats_simulation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
