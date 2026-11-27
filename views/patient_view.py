"""Patient-facing dashboard view for SmartPatient."""

import streamlit as st

from config import DISCLAIMER_TEXT
from database import get_alerts, get_readings, list_patients
from monitoring import compute_vital_deltas
from ui_styles import render_disclaimer
from views.shared import (
    render_ai_assistant_panel,
    render_vital_cards_grid,
    render_vital_charts,
    render_vitals_entry_form,
)


def render_patient_view(page: str) -> None:
    """Render the simplified, patient-friendly monitoring experience."""
    patients = list_patients()
    patient_ids = [p["patient_id"] for p in patients]

    if patient_ids:
        selected_patient = st.sidebar.selectbox(
            "Your Patient Profile (Demo)",
            patient_ids,
            key="patient_view_selector",
        )
    else:
        selected_patient = "DEMO-101"

    readings_desc = get_readings(patient_id=selected_patient, ascending=False)
    readings_chrono = get_readings(patient_id=selected_patient, ascending=True)
    alerts_df = get_alerts(patient_id=selected_patient)
    open_alerts = (
        alerts_df[alerts_df["Status"] == "Needs review"] if not alerts_df.empty else alerts_df
    )

    if page == "Dashboard":
        st.header(f"My Health Snapshot — {selected_patient}")

        c1, c2, c3 = st.columns(3)
        c1.metric("My Saved Readings", len(readings_desc))
        c2.metric("Alerts Needing Review", len(open_alerts))
        c3.metric(
            "Latest Check-In",
            readings_desc.iloc[0]["Date"] if not readings_desc.empty else "No entries yet",
        )

        if not open_alerts.empty:
            st.warning(
                f"You have **{len(open_alerts)}** flagged reading(s) waiting for review. "
                "Please share these readings with a qualified healthcare professional."
            )

        if not readings_desc.empty:
            st.subheader("Latest Vital Signs")
            deltas = compute_vital_deltas(readings_chrono)
            render_vital_cards_grid(readings_desc.iloc[0], deltas=deltas)

            st.divider()
            render_ai_assistant_panel(
                selected_patient,
                readings_desc,
                alerts_df,
                audience="patient",
                key_prefix="patient_dash_ai",
            )
        else:
            st.info("No readings saved yet for this ID. Open **Enter Vital Signs** to log your first reading.")

        render_disclaimer(DISCLAIMER_TEXT)

    elif page == "Enter Vital Signs":
        st.header("Enter My Vital Signs")
        render_vitals_entry_form(
            default_patient_id=selected_patient,
            form_key="patient_vitals_form",
            helper_text=(
                "Log your six vital signs below. Hover over the (?) icons to see the demonstration reference limits."
            ),
        )
        render_disclaimer(DISCLAIMER_TEXT)

    elif page == "Patient History":
        st.header(f"My Reading History & Trends — {selected_patient}")
        if not readings_chrono.empty:
            render_vital_charts(readings_chrono)

            st.subheader("My Saved Records")
            st.dataframe(readings_desc, use_container_width=True, hide_index=True)

            st.download_button(
                "Download My Records (CSV)",
                readings_desc.to_csv(index=False),
                file_name=f"{selected_patient}_records.csv",
                mime="text/csv",
            )
        else:
            st.info("No patient readings available yet.")

    elif page == "Patient Alerts":
        st.header(f"My Alerts & AI Explanations — {selected_patient}")

        if not alerts_df.empty:
            st.dataframe(
                alerts_df[["Time", "Vital Sign", "Alert", "Severity", "Status", "Reviewer Note"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("No alerts currently recorded for this patient.")

        st.divider()
        render_ai_assistant_panel(
            selected_patient,
            readings_desc,
            alerts_df,
            audience="patient",
            key_prefix="patient_alerts_ai",
        )
        render_disclaimer(DISCLAIMER_TEXT)
