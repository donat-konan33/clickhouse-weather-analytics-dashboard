"""
Energy Consumption Advisor
Predicts appliance usage autonomy based on available solar energy
"""
import streamlit as st
st.set_page_config(page_title="Weather Dashboard",
                 layout="wide",
                 page_icon="⚡")

import sys
sys.path.append("/app")

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from functions.queries import WeatherQueries
from functions.state import WeatherState
from functions.constants import WeatherConstants
from functions.energy import calculate_required_panel_count
from views.html_theme import apply_html_theme


class EnergyConsumptionAdvisor:
    """Calculate energy consumption autonomy based on solar energy availability"""

    APPLIANCES = {
        "💡 LED Bulb (5 W)": {"power_w": 5, "daily_hours": 5},
        "❄️ Refrigerator": {"power_w": 150, "daily_hours": 24},
        "📺 Television": {"power_w": 100, "daily_hours": 4},
        "💻 Laptop": {"power_w": 65, "daily_hours": 8},
        "🧺 Washing Machine": {"power_w": 2000, "daily_hours": 1.5},
        "🔥 Microwave": {"power_w": 1000, "daily_hours": 0.5},
        "🍽️ Dishwasher": {"power_w": 1800, "daily_hours": 1.5},
        "🌬️ Cooker Hood": {"power_w": 100, "daily_hours": 2},
        "♨️ Air-to-water Heat Pump": {"power_w": 1500, "daily_hours": 8},
    }

    PROFILES = {
        "Minimal": ["💡 LED Bulb (5 W)", "❄️ Refrigerator", "💻 Laptop"],
        "Standard": [
            "💡 LED Bulb (5 W)", "❄️ Refrigerator", "📺 Television",
            "💻 Laptop", "🧺 Washing Machine", "🔥 Microwave",
        ],
        "Tout électrique": [
            "💡 LED Bulb (5 W)", "❄️ Refrigerator", "📺 Television",
            "💻 Laptop", "🧺 Washing Machine", "🔥 Microwave",
            "🍽️ Dishwasher", "🌬️ Cooker Hood", "♨️ Air-to-water Heat Pump",
        ],
    }

    def __init__(self):
        self.state = WeatherState()
        self.queries = WeatherQueries()
        self.constants = WeatherConstants()

    def get_appliance_daily_consumption(self, appliance_name):
        """Calculate daily consumption in kWh for an appliance"""
        appliance = self.APPLIANCES[appliance_name]
        return (appliance["power_w"] * appliance["daily_hours"]) / 1000

    def scale_energy_for_panel_area(self, reference_energy_kwh, panel_area_m2):
        """Adjust API estimates that use the reference panel area."""
        return (
            reference_energy_kwh
            * panel_area_m2
            / self.queries.REFERENCE_PANEL_AREA_M2
        )

    def scale_energy_for_panel_configuration(
        self,
        reference_energy_kwh,
        panel_area_m2,
        panel_efficiency_percent,
    ):
        """Adjust API production estimates to the entered area and efficiency."""
        return (
            self.scale_energy_for_panel_area(reference_energy_kwh, panel_area_m2)
            * panel_efficiency_percent
            / self.queries.REFERENCE_PANEL_EFFICIENCY_PERCENT
        )

    def calculate_autonomy(self, available_energy_kwh, selected_appliances):
        """Calculate how many hours the selected appliances can run"""
        results = []
        total_daily_consumption = 0

        for appliance, quantity in selected_appliances.items():
            daily_kwh = self.get_appliance_daily_consumption(appliance) * quantity
            total_daily_consumption += daily_kwh

            appliance_config = self.APPLIANCES[appliance]
            autonomy_hours = (available_energy_kwh / daily_kwh) * appliance_config["daily_hours"] if daily_kwh > 0 else 0

            results.append({
                "Appliance": appliance,
                "Quantity": quantity,
                "Daily Consumption (kWh)": round(daily_kwh, 3),
                "Autonomy Hours": round(autonomy_hours, 2),
                "Autonomy Days": round(autonomy_hours / 24, 2) if autonomy_hours > 0 else 0
            })

        return pd.DataFrame(results), round(total_daily_consumption, 3)

    def energy_prediction(self):
        """Main interface for energy consumption prediction"""
        apply_html_theme(
            "⚡ Planificateur énergie domestique",
            "Dimensionnez une installation solaire et mesurez l’autonomie de vos appareils.",
            "ENERGY PLANNER · ÉVOLUTIF",
        )
        st.markdown(
            """
<style>
@media (min-width: 900px) {
    div[data-testid="stVerticalBlockBorderWrapper"]:has(
        [class*="st-key-home_energy_live_results"]
    ) {
        position: sticky;
        top: 1rem;
        align-self: flex-start;
        z-index: 10;
    }
}
</style>
""",
            unsafe_allow_html=True,
        )

        departments = self.constants.department()
        self.state.apply_location_default(
            self.queries.get_location(),
            departments,
            "home_energy_department",
        )

        st.markdown("#### ⚙️ Solar panel configuration")
        with st.container(border=True):
            config_cols = st.columns([2, 1, 1, 1])
            with config_cols[0]:
                selected_dept = st.selectbox(
                    "Department",
                    departments,
                    key="home_energy_department",
                    help="Choose your location to get local solar energy data",
                )
            with config_cols[1]:
                panel_count = st.number_input(
                    "Number of panels",
                    min_value=1,
                    max_value=500,
                    value=1,
                    step=1,
                    help="Choose how many panels to include in this estimate.",
                )
            with config_cols[2]:
                panel_area_m2 = st.number_input(
                    "Area per panel (m²)",
                    min_value=0.1,
                    max_value=10.0,
                    value=self.queries.REFERENCE_PANEL_AREA_M2,
                    step=0.1,
                    help="The API reference module has a surface area of 2.7 m².",
                )
            with config_cols[3]:
                panel_efficiency_percent = st.number_input(
                    "Module efficiency (%)",
                    min_value=1.0,
                    max_value=100.0,
                    value=self.queries.REFERENCE_PANEL_EFFICIENCY_PERCENT,
                    step=0.1,
                    help=(
                        "The Trina Vertex TSM-DE19R module has a maximum efficiency "
                        "of 21.7% (2023 datasheet). Adjust this value to match your module."
                    ),
                )
            total_panel_area_m2 = panel_count * panel_area_m2
            st.caption(
                "The cited Trina datasheet lists a maximum efficiency of 21.7% "
                "for the TSM-DE19R module. The API reference uses 2.7 m² and 21.7% "
                f"per module. Your configuration: {panel_count} panel(s), "
                f"{total_panel_area_m2:.1f} m² total surface."
            )

        try:
            energy_data = self.state.get_query_result(
                "get_solarenergy_agg_pday",
                selected_dept,
            )

            if energy_data and len(energy_data) > 0:
                reference_energy = energy_data[0]["real_production_kwhpday"]
                available_energy = self.scale_energy_for_panel_configuration(
                    reference_energy,
                    total_panel_area_m2,
                    panel_efficiency_percent,
                )
                daily_production_per_panel = self.scale_energy_for_panel_configuration(
                    reference_energy,
                    panel_area_m2,
                    panel_efficiency_percent,
                )
                energy_density = energy_data[0]["solarenergy_kwhpm2"]
                reference_capacity = energy_data[0].get(
                    "available_solarenergy_kwhc",
                    0,
                )
                available_capacity = self.scale_energy_for_panel_area(
                    reference_capacity,
                    total_panel_area_m2,
                )

            else:
                st.error("No energy data available for this department")
                return

        except Exception as e:
            st.error(f"Error loading energy data: {e}")
            return

        st.markdown("#### 🏠 Personnalisez vos équipements")
        st.caption(
            "Choisissez un profil de départ, puis ajoutez ou retirez les appareils "
            "et réglez leur quantité."
        )
        profile_col, selection_col = st.columns([1, 2], gap="medium")
        with profile_col:
            profile = st.selectbox(
                "Profil de départ",
                list(self.PROFILES),
                index=1,
                key="home_energy_profile",
            )
        if (
            st.session_state.get("home_energy_profile_applied") != profile
            or "home_energy_selected_appliances" not in st.session_state
        ):
            st.session_state["home_energy_selected_appliances"] = list(
                self.PROFILES[profile]
            )
            st.session_state["home_energy_profile_applied"] = profile

        with selection_col:
            appliance_names = st.multiselect(
                "Équipements à inclure",
                options=list(self.APPLIANCES),
                key="home_energy_selected_appliances",
                help="Les profils sont des raccourcis : vous pouvez modifier cette sélection.",
            )

        selected_appliances = {}
        if appliance_names:
            st.markdown("##### Quantité par équipement")
            for start in range(0, len(appliance_names), 6):
                quantity_cols = st.columns(6, gap="small")
                for col, appliance in zip(
                    quantity_cols,
                    appliance_names[start:start + 6],
                ):
                    config = self.APPLIANCES[appliance]
                    daily_kwh = self.get_appliance_daily_consumption(appliance)
                    with col:
                        with st.container(border=True):
                            st.markdown(f"**{appliance}**")
                            st.caption(
                                f"{config['power_w']} W · {config['daily_hours']} h/jour "
                                f"· {daily_kwh:.2f} kWh/j"
                            )
                            selected_appliances[appliance] = st.number_input(
                                "Quantité",
                                min_value=1,
                                max_value=100,
                                value=1,
                                step=1,
                                key=f"home_energy_quantity_{appliance}",
                            )
        else:
            st.info("Sélectionnez au moins un équipement pour calculer son autonomie.")

        results_df, total_consumption = self.calculate_autonomy(
            available_energy,
            selected_appliances,
        )
        coverage_days = (
            available_energy / total_consumption if total_consumption > 0 else 0
        )

        results_col, chart_col = st.columns([2, 3], gap="large")
        with results_col:
            with st.container(border=True, key="home_energy_live_results"):
                st.markdown("#### 📊 Autonomie en direct")
                st.markdown(f"**📍 {energy_data[0]['department']}**")

                production_cols = st.columns(2)
                production_cols[0].metric(
                    "Production solaire",
                    f"{available_energy:.2f} kWh/j",
                )
                production_cols[1].metric(
                    "Énergie solaire",
                    f"{energy_density:.2f} kWh/m²",
                )

                if selected_appliances:
                    balance_cols = st.columns(2)
                    balance_cols[0].metric(
                        "Consommation sélectionnée",
                        f"{total_consumption:.2f} kWh/j",
                    )
                    balance_cols[1].metric(
                        "Couverture quotidienne",
                        f"{coverage_days * 100:.0f}%",
                        delta="Suffisante" if coverage_days >= 1 else "Insuffisante",
                    )
                    st.caption(
                        f"Puissance de pointe estimée : {available_capacity:.2f} kWh"
                    )
                    st.dataframe(
                        results_df,
                        use_container_width=True,
                        hide_index=True,
                        height=280,
                    )

                    if total_consumption > available_energy:
                        required_panel_count = calculate_required_panel_count(
                            total_consumption,
                            daily_production_per_panel,
                        )
                        if required_panel_count is None:
                            st.warning(
                                "Aucune production solaire quotidienne n’est disponible "
                                "pour calculer le nombre de panneaux recommandé."
                            )
                        else:
                            additional_panels = max(
                                0,
                                required_panel_count - panel_count,
                            )
                            st.warning(
                                f"Production insuffisante : {required_panel_count} panneaux "
                                f"estimés au total ({additional_panels} de plus) pour couvrir "
                                f"{total_consumption:.2f} kWh/j."
                            )
                else:
                    st.info("Ajoutez des équipements pour voir leur autonomie.")

        with chart_col:
            st.markdown("#### 📈 Autonomie par équipement")
            if selected_appliances:
                fig = px.bar(
                    results_df,
                    x="Appliance",
                    y="Autonomy Days",
                    color="Autonomy Days",
                    labels={"Autonomy Days": "Days of Autonomy"},
                    title="Autonomy Duration by Appliance",
                    color_continuous_scale="RdYlGn",
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Le graphique apparaîtra après la sélection d’équipements.")


if __name__ == '__main__':
    advisor = EnergyConsumptionAdvisor()
    advisor.energy_prediction()
