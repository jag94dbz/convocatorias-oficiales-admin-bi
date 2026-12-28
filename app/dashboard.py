import json
import sqlite3
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Observatorio OCA · Convocatorias Administrativas",
    page_icon="🏛️",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
DB_PATH = PROC_DIR / "convocatorias.db"

st.markdown(
    """
    <style>
        .hero-banner {
            background: linear-gradient(120deg, #102A43 0%, #1B365D 60%, #2C5282 100%);
            color: #F8FAFC;
            padding: 1.35rem 1.6rem;
            border-radius: 12px;
            border-left: 6px solid #D97706;
            margin-bottom: 1rem;
        }
        .hero-banner h1 {
            margin: 0;
            font-size: 1.65rem;
            font-weight: 700;
            letter-spacing: -0.01em;
        }
        .hero-banner p {
            margin: 0.35rem 0 0 0;
            color: #CBD5E1;
            font-size: 0.92rem;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #DCE3EC;
            border-top: 4px solid #1B365D;
            border-radius: 10px;
            padding: 0.85rem 1rem;
        }
        .kpi-card.alert {
            border-top-color: #B45309;
        }
        .kpi-label {
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #486581;
            font-weight: 600;
        }
        .kpi-value {
            font-size: 1.5rem;
            font-weight: 700;
            color: #102A43;
            margin-top: 0.15rem;
        }
        .kpi-sub {
            font-size: 0.82rem;
            color: #627D98;
            margin-top: 0.15rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    conn = sqlite3.connect(DB_PATH)
    trans = pd.read_sql_query("SELECT * FROM v_transicion_carreras", conn)
    resumen_area = pd.read_sql_query("SELECT * FROM v_resumen_area_vigencia", conn)
    brecha = pd.read_sql_query("SELECT * FROM v_brecha_costos", conn)
    fact = pd.read_sql_query("SELECT * FROM fact_convocatorias", conn)
    conn.close()
    solapes = pd.read_csv(PROC_DIR / "posibles_solapes_carreras.csv")
    kpis = json.loads((PROC_DIR / "kpis_summary.json").read_text(encoding="utf-8"))
    return trans, resumen_area, brecha, fact, solapes, kpis


trans, resumen_area, brecha, fact, solapes, kpis = load_data()

# Sidebar con contexto operativo
with st.sidebar:
    st.markdown("### 🧭 Gobernanza del Observatorio")
    st.markdown("**Cortes auditados:** OCA-52 (2025) → OCA-53 (2026)")
    st.markdown("**Motor analítico:** SQLite + TF-IDF + Monte Carlo")
    st.divider()
    st.caption(
        "Nota de control: la brecha de $61.313 COP (3,17%) se asocia a "
        "exámenes psicofísicos; se recomienda verificar filas atípicas en OCA-53."
    )

# Encabezado temático
st.markdown(
    """
    <div class="hero-banner">
        <h1>Observatorio de Convocatorias Oficiales Administrativas</h1>
        <p>Vigencias 2025 (OCA-52) vs. 2026 (OCA-53) · Continuidad de perfiles, gobernanza NLP y estructura de costos</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Tarjetas KPI
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Catálogo base</div>
            <div class="kpi-value">{kpis["total_carreras_unicas"]} carreras</div>
            <div class="kpi-sub">6 áreas de conocimiento</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Oferta OCA-52 (2025)</div>
            <div class="kpi-value">{kpis["convocadas_2025"]}</div>
            <div class="kpi-sub">Carreras convocadas</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f"""<div class="kpi-card alert">
            <div class="kpi-label">Oferta OCA-53 (2026)</div>
            <div class="kpi-value">{kpis["convocadas_2026"]}</div>
            <div class="kpi-sub">Variación: {kpis["variacion_abs_convocadas"]} (-66,7%)</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f"""<div class="kpi-card alert">
            <div class="kpi-label">Brecha de incorporación</div>
            <div class="kpi-value">${kpis["brecha_genero_cop"]:,.0f}</div>
            <div class="kpi-sub">+{kpis["brecha_genero_pct"]}% COP (Mujer vs. Hombre)</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.write("")

tab1, tab2, tab3 = st.tabs(
    ["🏛️ Continuidad y Áreas", "🧬 Gobernanza y Solapes NLP", "💼 Tarifario y Simulación"]
)

with tab1:
    col_f1, col_f2 = st.columns([1, 2])
    areas = ["Todas"] + sorted(trans["area_conocimiento"].dropna().unique().tolist())
    sel_area = col_f1.selectbox("Área de conocimiento", areas)
    estados = sorted(trans["estado_transicion"].dropna().unique().tolist())
    sel_estados = col_f2.multiselect("Estados de transición", estados, default=estados)

    df_view = trans.copy()
    if sel_area != "Todas":
        df_view = df_view[df_view["area_conocimiento"] == sel_area]
    if sel_estados:
        df_view = df_view[df_view["estado_transicion"].isin(sel_estados)]

    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.markdown("#### Distribución de transición")
        st.bar_chart(df_view["estado_transicion"].value_counts(), color="#1B365D")
        st.markdown("#### Oferta por área y vigencia")
        st.dataframe(resumen_area, use_container_width=True, hide_index=True)
    with col_b:
        st.markdown("#### Matriz de carreras")
        st.dataframe(df_view, use_container_width=True, hide_index=True)

with tab2:
    st.markdown("#### Resolución de entidades y solapes (TF-IDF n-gramas + Coseno)")
    umbral = st.slider("Umbral mínimo de similitud", 0.45, 0.90, 0.50, 0.05)
    filtrado = solapes[solapes["similitud_coseno"] >= umbral]
    st.caption(f"Pares detectados sobre el umbral: {len(filtrado)}")
    st.dataframe(filtrado, use_container_width=True, hide_index=True)

with tab3:
    st.markdown("#### Simulador de cohorte presupuestal (supuesto de planeación)")
    st.info("Ejercicio de sensibilidad sobre tarifas vigentes; no sustituye un padrón oficial de aspirantes.")

    col1, col2 = st.columns(2)
    cupos = col1.slider("Cupos hipotéticos de la cohorte", 20, 200, 60, 5)
    prop_mujeres = col2.slider("Participación femenina (%)", 10, 90, 50, 5) / 100.0

    costo_h = kpis["total_costo_hombre_cop"]
    costo_m = kpis["total_costo_mujer_cop"]
    n_mujeres = int(round(cupos * prop_mujeres))
    n_hombres = cupos - n_mujeres
    total_cohorte = n_hombres * costo_h + n_mujeres * costo_m
    impacto_brecha = n_mujeres * (costo_m - costo_h)

    m1, m2, m3 = st.columns(3)
    m1.metric("Composición (H / M)", f"{n_hombres} / {n_mujeres}")
    m2.metric("Costo estimado cohorte (COP)", f"${total_cohorte:,.0f}")
    m3.metric("Impacto diferencial (COP)", f"${impacto_brecha:,.0f}")

    conv_costos = fact[fact["total_costo_hombre"] > 0]
    if not conv_costos.empty:
        r = conv_costos.iloc[0]
        rubros = pd.DataFrame(
            {
                "Hombres": [
                    r["costo_inscripcion"],
                    r["costo_psicofisicos_hombres"],
                    r["valor_prueba_fisica"],
                    r["valor_estudio_seguridad"],
                ],
                "Mujeres": [
                    r["costo_inscripcion"],
                    r["costo_psicofisicos_mujeres"],
                    r["valor_prueba_fisica"],
                    r["valor_estudio_seguridad"],
                ],
            },
            index=["Inscripción", "Psicofísicos", "Prueba física", "Estudio seguridad"],
        )
        st.markdown("#### Comparativo de rubros (COP)")
        st.bar_chart(rubros, color=["#1B365D", "#D97706"])

    st.markdown("#### Auditoría SQL (`v_brecha_costos`)")
    st.dataframe(brecha, use_container_width=True, hide_index=True)
