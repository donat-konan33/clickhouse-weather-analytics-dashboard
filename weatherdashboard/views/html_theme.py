"""Shared HTML/CSS presentation layer for the operational dashboard pages."""
import streamlit as st


def apply_html_theme(title: str, subtitle: str, badge: str) -> None:
    st.markdown(
        f"""
<style>
.stApp {{ background:radial-gradient(900px 550px at 3% 0%,#273469 0%,transparent 65%),radial-gradient(850px 600px at 100% 10%,#164e63 0%,transparent 62%),linear-gradient(135deg,#111827,#1e1b4b 52%,#0f3b4c); color:#e7edff; }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stMetric"] {{ background:linear-gradient(145deg,rgba(49,46,129,.68),rgba(30,64,175,.42)); border:1px solid #a5b4fc55; border-radius:16px; padding:15px; box-shadow:0 12px 28px #02061755; }}
[data-testid="stMetricLabel"] {{ color:#c7d2fe; font-weight:700; }}
[data-testid="stMetricValue"] {{ color:#fff; }}
[data-testid="stTabs"] [data-baseweb="tab-list"] {{ gap:8px; border-bottom:0; }}
[data-testid="stTabs"] button {{ background:#1e293bcc; color:#dbeafe; border:1px solid #64748b77; border-radius:10px; padding:8px 14px; }}
[data-testid="stTabs"] button[aria-selected="true"] {{ background:#312e81; color:#fff; border-color:#312e81; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:18px; border-color:#64748b77; box-shadow:0 12px 28px #02061744; background:rgba(30,41,59,.72); }}
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"] {{ color:#e2e8f0; }}
[data-testid="stSelectbox"] label, [data-testid="stNumberInput"] label, [data-testid="stMultiSelect"] label {{ color:#c7d2fe !important; }}
[data-baseweb="select"] > div, [data-baseweb="input"] {{ background:#0f172acc !important; border-color:#64748b !important; color:#f8fafc !important; }}
[data-testid="stDownloadButton"] button, [data-testid="stButton"] button {{ border-radius:10px; font-weight:700; }}
</style>
<section style="padding:25px 28px;border-radius:22px;margin:0 0 18px;background:linear-gradient(115deg,#312e81,#2563eb 55%,#06b6d4);color:white;box-shadow:0 16px 34px rgba(37,99,235,.22)">
  <span style="display:inline-block;padding:4px 10px;border:1px solid #ffffff66;border-radius:999px;font-size:12px;font-weight:700">{badge}</span>
  <h1 style="margin:10px 0 5px;font-size:31px">{title}</h1>
  <p style="margin:0;color:#e0f2fe;font-size:15px">{subtitle}</p>
</section>
""",
        unsafe_allow_html=True,
    )
