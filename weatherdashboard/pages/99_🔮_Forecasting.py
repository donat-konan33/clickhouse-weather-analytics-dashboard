import streamlit as st

st.set_page_config(page_title="Weather Forecasting",
                 layout="wide",
                 page_icon="🔮")

import sys
sys.path.append("/app")

st.markdown("# 🔮 Time Series Forecasting")

st.info(
    """
    #### 🚀 Coming Soon: Advanced Forecasting Models

    This page will provide predictive analytics for weather and energy data:
    - **Solar Energy Forecasts**: production predictions and efficiency trends
    - **Multi-department forecasts**: compare temperature, precipitation and solar potential across several departments
    - **Seasonal Analysis**: Long-term energy patterns

    #### 📍 Explore Other Pages
    In the meantime, check out the available dashboards:
    - **🌦️ Météo & territoires**: detailed local trends and territorial comparisons
    - **☀️ Solaire & production**: interactive maps and solar-energy distributions
    - **🗂️ Weather Reporting**: the HTML report powered by current CSV exports
    - **⚡ Home Energy Planner**: Calculate energy autonomy from solar availability
    """
)
