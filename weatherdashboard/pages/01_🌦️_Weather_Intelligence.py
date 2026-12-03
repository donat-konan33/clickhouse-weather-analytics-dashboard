"""Professional, consolidated weather trends and territorial analytics page."""
import sys
sys.path.append("/app")

import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import folium_static

from functions.constants import WeatherConstants
from functions.queries import WeatherQueries
from functions.state import WeatherState
from views.dash_weather_kpi import WeatherTrend, kpi
from views.html_theme import apply_html_theme

st.set_page_config(page_title="Weather Intelligence", page_icon="🌦️", layout="wide")
apply_html_theme(
    "🌦️ Météo & territoires",
    "Tendances locales, lecture territoriale et classements opérationnels.",
    "WEATHER INTELLIGENCE",
)

state, queries = WeatherState(), WeatherQueries()
departments = WeatherConstants.department()
state.apply_location_default(queries.get_location(), departments, "weather_intelligence_department")

with st.container(border=True):
    controls = st.columns([2, 1, 1, 1])
    with controls[0]:
        department = st.selectbox("Département", departments, key="weather_intelligence_department")
    with controls[1]:
        level_label = st.selectbox("Périmètre", ["Départements", "Régions"])
    with controls[2]:
        horizon_label = st.selectbox("Horizon", ["Aujourd’hui", "3 prochains jours"])
    with controls[3]:
        st.caption("Les classements Top 3 et Bottom 3 sont affichés pour chaque indicateur.")

local_tab, territory_tab = st.tabs(["Tendances locales", "Territoires"])
with local_tab:
    data = state.get_query_result("get_temp_data", department)
    features = state.get_query_result("get_tfptwgp", department)
    if data.empty or features.empty:
        st.info("Les données météo de ce département ne sont pas encore disponibles.")
    else:
        latest = data.iloc[0]
        cards = st.columns(4)
        cards[0].metric("Température", f"{latest['temp']:.1f} °C")
        cards[1].metric("Ressenti", f"{latest['feelslike']:.1f} °C")
        cards[2].metric("Minimum", f"{latest['tempmin']:.1f} °C")
        cards[3].metric("Maximum", f"{latest['tempmax']:.1f} °C")
        figure = go.Figure()
        for column, label, colour, dash in [("temp", "Température", "#2563eb", "solid"), ("feelslike", "Ressenti", "#8b5cf6", "solid"), ("tempmin", "Minimum", "#0ea5e9", "dash"), ("tempmax", "Maximum", "#ef4444", "dash")]:
            figure.add_scatter(x=data["dates"], y=data[column], name=label, mode="lines+markers", line={"color": colour, "dash": dash})
        figure.update_layout(title="Température et ressenti", height=410, yaxis_title="°C", legend={"orientation": "h", "y": -0.2})
        st.plotly_chart(figure, use_container_width=True)
        left, right = st.columns(2)
        with left:
            rain = go.Figure(go.Bar(x=features["dates"], y=features["precip"], marker_color="#0ea5e9"))
            rain.update_layout(title="Précipitations", yaxis_title="mm", height=330)
            st.plotly_chart(rain, use_container_width=True)
        with right:
            wind = go.Figure()
            wind.add_bar(x=features["dates"], y=features["windspeed"], name="Vent", marker_color="#f59e0b")
            wind.add_bar(x=features["dates"], y=features["windgust"], name="Rafales", marker_color="#f97316")
            wind.add_scatter(x=features["dates"], y=features["pressure"], name="Pression", yaxis="y2", line={"color": "#475569"})
            wind.update_layout(title="Vent, rafales et pression", barmode="group", height=330, yaxis_title="km/h", yaxis2={"overlaying": "y", "side": "right", "title": "hPa"})
            st.plotly_chart(wind, use_container_width=True)

with territory_tab:
    level = "department" if level_label == "Départements" else "region"
    period = "today" if horizon_label == "Aujourd’hui" else "next3days"
    top_ranked = kpi(level=level, period=period, top=True)
    bottom_ranked = kpi(level=level, period=period, top=False)
    if top_ranked.empty or bottom_ranked.empty:
        st.info("Aucun classement disponible pour ce filtre.")
    else:
        territory_column = top_ranked.columns[0]
        units = {
            "temperature": "°C", "humidity": "%", "solarenergy": "kWh/m²",
            "windspeed": "km/h", "pressure": "mb", "cloudcover": "%",
            "solarradiation": "W/m²",
        }
        labels = {
            "temperature": "🌡️ Température", "humidity": "💧 Humidité",
            "solarenergy": "☀️ Énergie solaire", "windspeed": "💨 Vent",
            "pressure": "🎚️ Pression", "cloudcover": "☁️ Couverture nuageuse",
            "solarradiation": "🔆 Rayonnement solaire",
        }
        st.subheader("Classements par indicateur")
        metric_tabs = st.tabs([labels.get(column, column.replace("_", " ").title()) for column in top_ranked.columns[1:]])
        for column, metric_tab in zip(top_ranked.columns[1:], metric_tabs):
            with metric_tab:
                high, low = st.columns(2)
                for container, frame, heading, accent in [
                    (high, top_ranked, "🏆 Top 3", "normal"),
                    (low, bottom_ranked, "🔻 Bottom 3", "inverse"),
                ]:
                    with container:
                        st.markdown(f"#### {heading}")
                        ranking = frame[[territory_column, column]].sort_values(column, ascending=heading.startswith("🔻")).head(3)
                        for rank, row in enumerate(ranking.itertuples(index=False), start=1):
                            name, value = row
                            with st.container(border=True):
                                st.metric(f"{['🥇', '🥈', '🥉'][rank - 1]} {name}", f"{value:.1f} {units.get(column, '')}", delta_color=accent)
    date_values = queries.get_date()
    if date_values:
        date = st.selectbox("Date de la carte", date_values, key="intelligence_map_date")
        trend = WeatherTrend(date=date)
        map_left, map_right = st.columns(2)
        with map_left:
            st.caption("Énergie solaire par département")
            folium_static(trend.france_dep_map(), width=700, height=440)
        with map_right:
            st.caption("Moyenne d’énergie solaire par région")
            folium_static(trend.france_reg_map(), width=700, height=440)
