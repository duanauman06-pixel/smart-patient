"""Main Streamlit entry point for SmartPatient."""

import streamlit as st

from ai_assistant import is_gemini_configured
from config import APP_SUBTITLE, APP_TITLE
from database import init_db, seed_demo_data
from ui_styles import inject_medical_theme, render_hero_banner
from views.clinician_view import render_clinician_view
from views.patient_view import render_patient_view

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize local SQLite database and load fictional demo patients on first run.
init_db()
seed_demo_data(if_empty_only=True)

# Apply blue-and-white healthcare theme.
inject_medical_theme()

# Sidebar controls
st.sidebar.title("🏥 SmartPatient")
view_mode = st.sidebar.radio(
    "Dashboard View",
    ["Patient View", "Healthcare Professional View"],
    help="Switch between the simplified Patient experience and the Healthcare Professional view.",
)

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Enter Vital Signs", "Patient History", "Patient Alerts"],
)

# Render top header banner
role_badge = (
    "Patient View • Personal Monitoring"
    if view_mode == "Patient View"
    else "Healthcare Professional View • Multi-Patient Monitoring"
)
render_hero_banner(f"🏥 {APP_TITLE}", APP_SUBTITLE, role_badge)

# Route to the active role view
if view_mode == "Patient View":
    render_patient_view(page)
else:
    render_clinician_view(page)

# Sidebar status & demo utilities
st.sidebar.divider()
if is_gemini_configured():
    st.sidebar.success("Gemini AI: Connected")
else:
    st.sidebar.info("Gemini AI: Offline Preview (no API key)")

if st.sidebar.button("Load Fictional Demo Data", use_container_width=True):
    seed_demo_data(if_empty_only=False)
    st.sidebar.success("Fictional demo patients and readings added.")
    st.rerun()

st.sidebar.caption(
    "Prototype for demonstration only. Not clinically validated. "
    "No medical diagnosis or prescriptions."
)
