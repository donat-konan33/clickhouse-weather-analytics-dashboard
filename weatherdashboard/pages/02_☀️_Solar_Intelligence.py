"""Professional solar-energy overview with operational and geographic views."""
import sys
sys.path.append("/app")

import streamlit as st
from streamlit_folium import folium_static
import plotly.express as px

from functions.queries import WeatherQueries
from views.dash_weather_kpi import WeatherTrend
from views.html_theme import apply_html_theme

st.set_page_config(page_title="Solar Intelligence", page_icon="☀️", layout="wide")
apply_html_theme(
    "☀️ Solaire & production",
    "Potentiel territorial, cartes et distribution de la production solaire.",
    "SOLAR INTELLIGENCE",
)

queries = WeatherQueries()
dates = queries.get_date()
if not dates:
    st.info("Aucune date solaire n’est disponible pour le moment.")
    st.stop()

with st.container(border=True):
    date = st.selectbox("Date d’analyse", dates, key="solar_intelligence_date")
trend = WeatherTrend(date=date)
data = trend.geo_data
if data.empty:
    st.info("Aucune donnée solaire n’est disponible pour cette date.")
    st.stop()

metrics = st.columns(4)
metrics[0].metric("Énergie moyenne", f"{data['solarenergy_kwhpm2'].mean():.2f} kWh/m²")
metrics[1].metric("Maximum", f"{data['solarenergy_kwhpm2'].max():.2f} kWh/m²")
metrics[2].metric("Minimum", f"{data['solarenergy_kwhpm2'].min():.2f} kWh/m²")
metrics[3].metric("Territoires", f"{data['department'].nunique()}")

maps, distributions, data_tab = st.tabs(["Cartes", "Distributions", "Données"])
with maps:
    left, right = st.columns(2)
    with left:
        st.subheader("Départements")
        folium_static(trend.france_dep_map(), width=700, height=500)
    with right:
        st.subheader("Régions")
        folium_static(trend.france_reg_map(), width=700, height=500)
with distributions:
    left, right = st.columns(2)
    with left:
        chart = trend.violin_plot()
        chart.update_layout(height=430)
        st.plotly_chart(chart, use_container_width=True)
    with right:
        chart = trend.violin_plot_by_region()
        chart.update_layout(height=430)
        st.plotly_chart(chart, use_container_width=True)
with data_tab:
    st.download_button("Télécharger les données visibles", data.to_csv(index=False).encode("utf-8"), "solar_energy.csv", "text/csv")
    ranking = data[["department", "solarenergy_kwhpm2"]].sort_values("solarenergy_kwhpm2")
    left, right = st.columns(2)
    with left:
        st.subheader("Potentiel le plus élevé")
        chart = px.bar(ranking.tail(10), x="solarenergy_kwhpm2", y="department", orientation="h", color="solarenergy_kwhpm2", color_continuous_scale="YlOrRd")
        chart.update_layout(height=430, coloraxis_showscale=False, yaxis_title=None, xaxis_title="kWh/m²")
        st.plotly_chart(chart, use_container_width=True)
    with right:
        st.subheader("Potentiel à surveiller")
        chart = px.bar(ranking.head(10), x="solarenergy_kwhpm2", y="department", orientation="h", color="solarenergy_kwhpm2", color_continuous_scale="Blues")
        chart.update_layout(height=430, coloraxis_showscale=False, yaxis_title=None, xaxis_title="kWh/m²")
        st.plotly_chart(chart, use_container_width=True)
