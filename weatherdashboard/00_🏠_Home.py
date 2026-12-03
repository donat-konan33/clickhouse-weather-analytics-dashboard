import json
from pathlib import Path
import textwrap

import numpy as np
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Solar Energy Dashboard",
                   layout="wide",
                   page_icon="☀️")
import sys
sys.path.append("/app")

from functions.queries import WeatherQueries
from functions.state import WeatherState
from functions.constants import WeatherConstants
from functions.api_client import APIClient

API_URL = st.secrets.get("api").get("BASE_URL", "http://localhost:8005")
API_KEY = st.secrets.get("api").get("API_KEY")

api_client = APIClient(base_url=API_URL, api_key=API_KEY)

# Chemins des pages, relatifs au fichier principal lancé avec Streamlit.
PAGES = {
    "stats":    "pages/01_🌦️_Weather_Intelligence.py",
    "trends":   "pages/02_☀️_Solar_Intelligence.py",
    "reporting": "pages/03_🗂️_Weather_Reporting.py",
    "conso":    "pages/04_⚡_Home_Energy_Planner.py",
    "forecast": "pages/99_🔮_Forecasting.py",
}

FEATURES = [
    ("stats",    "📊", "Global Statistics",
     "Tendances de température sur la semaine et météo par département."),
    ("trends",   "☀️", "Solar Trends",
     "Visualisations interactives, comparaisons régionales et rayonnement quotidien."),
    ("reporting", "🗂️", "Weather Reporting",
     "Explorez et exportez les rapports météo par département et par région."),
    ("conso",    "⚡", "Smart Consumption",
     "Calculez l'autonomie de 6 appareils courants avec vos panneaux."),
    ("forecast", "🔮", "Time Series Forecasting",
     "Prévisions ML de la production solaire sur 15 jours."),
]


# ──────────────────────────────────────────────────────────────
#  Maison 3D réaliste (Three.js) + carte météo en verre dépoli
#  Les données sont injectées à la place de __DATA__
# ──────────────────────────────────────────────────────────────
HOUSE_HTML = (
    Path(__file__).resolve().parent
    / "assets"
    / "templates"
    / "home_house.html"
).read_text(encoding="utf-8")


# ──────────────────────────────────────────────────────────────
#  CSS + texte de la colonne gauche
#  (pas d'indentation dans le HTML : Markdown la prendrait pour du code)
# ──────────────────────────────────────────────────────────────
HOME_CSS = textwrap.dedent("""
<style>
.block-container { padding-top: 2rem; }
.hero-title {
    font-size: clamp(40px, 5.5vw, 78px); font-weight: 900; line-height: 1.05; margin: 0;
    background: linear-gradient(135deg, #f7971e 0%, #ff5e62 45%, #764ba2 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}
.hero-sub { font-size: 22px; color: #7a7a8c; font-weight: 500; margin: 10px 0 20px; }
.hero-text { font-size: 16.5px; line-height: 1.65; color: #555; margin-bottom: 22px; }

/* Les liens natifs servent eux-mêmes de cartes : aucun calque absolu ne se chevauche. */
[data-testid="stPageLink"] { margin-bottom: 12px; }
[data-testid="stPageLink-NavLink"] {
    display: flex; align-items: flex-start; justify-content: flex-start;
    width: 100%; min-height: 150px; padding: 18px 20px;
    border-radius: 18px; background: rgba(255,255,255,.75);
    border: 1px solid rgba(120,120,160,.15);
    box-shadow: 0 6px 20px rgba(80,60,120,.08);
    color: #2b2b3c; text-decoration: none;
}
[data-testid="stPageLink-NavLink"]:hover {
    border-color: rgba(247,151,30,.55); box-shadow: 0 14px 30px rgba(80,60,120,.18);
}
[data-testid="stPageLink-NavLink"] p {
    margin: 0; color: #6b6b7b; font-size: 14px; line-height: 1.45;
}
[data-testid="stPageLink-NavLink"] strong {
    display: inline-block; margin-bottom: 8px; color: #2b2b3c; font-size: 17px;
}
</style>
""")

HOME_HERO = textwrap.dedent("""
<h1 class="hero-title">☀️ Solar Energy Forecast</h1>
<p class="hero-sub">Empower Your Renewable Energy Decisions</p>
<p class="hero-text">Bienvenue sur votre conseiller solaire personnel. Ce tableau de bord vous aide à comprendre
la météo et le rayonnement solaire pour optimiser vos panneaux photovoltaïques et votre consommation d'énergie.
<b>Cliquez sur une carte pour ouvrir la page correspondante.</b></p>
""")


def feature_card(key, icon, title, desc):
    """Affiche une carte cliquable qui mène directement à sa page."""
    st.page_link(
        PAGES[key],
        label=f"**{icon} {title}**  \n{desc}",
        use_container_width=True,
    )


class SolarEnergyDashboard:
    def __init__(self) -> None:
        self.state = WeatherState()
        self.department = WeatherQueries().get_location()
        self.constants = WeatherConstants().department()

        if not self.department:
            st.info("📍 Enable location access for personalized data")

    def get_data(self, department):
        """
        Get common data for department
        """
        data = self.state.get_query_result("get_temp_data", department)

        info_dict = dict(
            weekdayname=data.loc[0, "weekday_name"],
            descriptions=data.loc[0, "descriptions"],
            temperature=data.loc[0, "temp"],
            feelslike=data.loc[0, "feelslike"],
            tempmin=data.loc[0, "tempmin"],
            tempmax=data.loc[0, "tempmax"],
            department=data.loc[0, "department"],
        )

        return info_dict

    def display_house(self, info_dict):
        """Maison 3D + température extérieure du département"""
        payload = json.dumps(info_dict, default=str, ensure_ascii=False)
        components.html(HOUSE_HTML.replace("__DATA__", payload), height=660)

    def introduction_page(self):
        """Display attractive introduction page"""
        st.markdown(HOME_CSS, unsafe_allow_html=True)

        col1, col2 = st.columns([3, 2], gap="large")

        with col1:
            st.markdown(HOME_HERO, unsafe_allow_html=True)
            for start in range(0, len(FEATURES), 2):
                c1, c2 = st.columns(2, gap="medium")
                for col, (key, icon, title, desc) in zip(
                    (c1, c2), FEATURES[start:start + 2]
                ):
                    with col:
                        feature_card(key, icon, title, desc)

        with col2:
            try:
                if self.department:
                    info_dict = self.get_data(self.department)
                else:
                    place = np.random.choice(self.constants) if len(self.constants) else "Paris"
                    info_dict = self.get_data(place)

                self.display_house(info_dict)

            except Exception:
                st.warning("⚠️ Weather data currently unavailable")


if __name__ == "__main__":
    try:
        api_client.health_check()
    except requests.exceptions.RequestException:
        st.error("🔌 Unable to connect to API.")
        st.stop()

    dashboard = SolarEnergyDashboard()
    dashboard.introduction_page()
