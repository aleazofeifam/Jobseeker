"""Panel opcional en Streamlit.

Uso:
    pip install streamlit
    streamlit run scripts/streamlit_app.py

Lee data/jobs.sqlite generado por `python -m job_search run`.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

DB = Path("data/jobs.sqlite")

st.set_page_config(page_title="Búsqueda de empleo · CR", layout="wide")
st.title("Oportunidades laborales · base Tres Ríos, Costa Rica")

if not DB.exists():
    st.warning("No existe data/jobs.sqlite. Ejecuta primero: python -m job_search run")
    st.stop()

df = pd.read_sql("SELECT * FROM job_postings", f"sqlite:///{DB}")

col1, col2, col3, col4 = st.columns(4)
active = df[df["status"] == "active"]
col1.metric("Activas", len(active))
col2.metric("Score ≥ 75", int((active["match_score"] >= 75).sum()))
col3.metric("Remotas elegibles CR", int(((active["workplace_type"] == "remote")
                                         & (active["costa_rica_eligible"] == "yes")).sum()))
col4.metric("Cerca de Tres Ríos",
            int(active["estimated_commute_category"].isin(["muy cerca", "cerca"]).sum()))

st.sidebar.header("Filtros")
status = st.sidebar.multiselect("Estado", sorted(df["status"].dropna().unique()),
                                default=["active"])
modalidad = st.sidebar.multiselect("Modalidad", sorted(df["workplace_type"].dropna().unique()))
elegible = st.sidebar.multiselect("Elegible CR", ["yes", "review", "no"])
min_score = st.sidebar.slider("Score mínimo", 0, 100, 0)
texto = st.sidebar.text_input("Buscar en título/empresa")

f = df[df["status"].isin(status)] if status else df
if modalidad:
    f = f[f["workplace_type"].isin(modalidad)]
if elegible:
    f = f[f["costa_rica_eligible"].isin(elegible)]
f = f[f["match_score"] >= min_score]
if texto:
    t = texto.lower()
    f = f[f["title"].str.lower().str.contains(t, na=False)
          | f["employer_name"].str.lower().str.contains(t, na=False)]

st.dataframe(
    f.sort_values("match_score", ascending=False)[
        ["match_score", "title", "employer_name", "location_text", "workplace_type",
         "costa_rica_eligible", "estimated_commute_category", "posted_date",
         "source", "application_url"]
    ],
    use_container_width=True, hide_index=True,
    column_config={"application_url": st.column_config.LinkColumn("Aplicar")},
)

st.caption("Los enlaces abren el portal original. Datos: data/jobs.sqlite.")
