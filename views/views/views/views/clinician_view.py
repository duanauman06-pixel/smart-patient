"""Healthcare Professional dashboard view for SmartPatient."""

import pandas as pd
import streamlit as st

from config import ALERT_STATUSES, DISCLAIMER_TEXT
from database import get_alerts, get_readings, list_patients, update_alert_status
from monitoring import compute_vital_deltas, summarize_trends
from ui_styles import render_disclaimer
from views.shared import (
    render_ai_assistant_panel,
    render_vital_cards_grid,
    render_vital_charts,
    render_vitals_entry_form,
)


def render_clinician_view(page: str) -> None:
    """Render the multi-patient Healthcare Professional monitoring workspace."""
    patients = list_patients()
    patient_ids = [p["patient_id"] for p in patients]

    all_readings = get_readings(ascending=False)
    all_alerts = get_alerts()
    total_open_alerts = (
        int((all_alerts["Status"] == "Needs review").sum()) if not all_alerts.empty else 0
    )

    if patient_ids:
        selected_patient = st.sidebar.selectbox(
            "Focused Patient",
            patient_ids,
            key="clinician_patient_selector",
        )
    else:
        selected_patient = "DEMO-101"

    patient_desc = get_readings(patient_id=selected_patient, ascending=False)
    patient_chrono = get_readings(patient_id=selected_patient, ascending=True)
    patient_alerts = get_alerts(patient_id=selected_patient)

    if page == "Dashboard":
        st.header("Healthcare Professional Monitoring Overview")

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Monitored Patients", len(patients))
        k2.metric("Total Stored Readings", len(all_readings))
        k3.metric("Alerts Needing Review", total_open_alerts)
        k4.metric("System Status", "Active (SQLite)")

        if patients and not all_readings.empty:
            st.subheader("Patient Roster Snapshot")
            roster_rows = []
            for p in patients:
                pid = p["patient_id"]
                p_reads = all_readings[all_readings["Patient ID"] == pid]
                p_open = (
                    int(
                        (
                            (all_alerts["Patient ID"] == pid)
                            & (all_alerts["Status"] == "Needs review")
                        ).sum()
                    )
                    if not all_alerts.empty
                    else 0
                )
                if not p_reads.empty:
                    latest = p_reads.iloc[0]
                    roster_rows.append(
                        {
                            "Patient ID": pid,
                            "Name (Demo)": p["full_name"],
                            "Latest Check": latest["Date"],
                            "HR (BPM)": latest["Heart Rate"],
                            "SpO2 (%)": latest["SpO2"],
                            "BP (mmHg)": f"{latest['Systolic BP']}/{latest['Diastolic BP']}",
                            "Temp (°C)": latest["Temperature"],
                            "RR": latest["Respiratory Rate"],
                            "Glucose": latest["Blood Glucose"],
                            "Open Alerts": p_open,
                        }
                    )
            if roster_rows:
                st.dataframe(pd.DataFrame(roster_rows), use_container_width=True, hide_index=True)

        st.divider()
        st.subheader(f"Focused Patient Latest Vitals — {selected_patient}")
        if not patient_desc.empty:
            deltas = compute_vital_deltas(patient_chrono)
            render_vital_cards_grid(patient_desc.iloc[0], deltas=deltas)
            st.divider()
            render_ai_assistant_panel(
                selected_patient,
                patient_desc,
                patient_alerts,
                audience="clinician",
                key_prefix="clinician_dash_ai",
            )
        else:
            st.info("No readings stored for this patient yet.")

        render_disclaimer(DISCLAIMER_TEXT)

    elif page == "Enter Vital Signs":
        st.header("Log Patient Vital Signs")
        render_vitals_entry_form(
            default_patient_id=selected_patient,
            form_key="clinician_vitals_form",
            helper_text="Enter manual readings for an existing or new fictional patient ID.",
        )
        render_disclaimer(DISCLAIMER_TEXT)

    elif page == "Patient History":
        st.header(f"Historical Trends & Patient Records")

        scope = st.radio(
            "Record Scope",
            [f"Selected Patient ({selected_patient})", "All Patients"],
            horizontal=True,
        )

        if scope == "All Patients":
            export_df = all_readings
            st.info("Select a specific patient above to view single-patient multi-vital trend graphs.")
        else:
            export_df = patient_desc
            if not patient_chrono.empty:
                render_vital_charts(patient_chrono)

                trends = summarize_trends(patient_chrono)
                if trends:
                    st.subheader("Statistical Trend Summary")
                    st.dataframe(pd.DataFrame(trends), use_container_width=True, hide_index=True)
            else:
                st.info("No patient readings available for this patient.")

        st.subheader("Patient Reading Table")
        if not export_df.empty:
            st.dataframe(export_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download Records (CSV)",
                export_df.to_csv(index=False),
                file_name="patient_records.csv",
                mime="text/csv",
            )
        else:
            st.info("No patient readings available.")

    elif page == "Patient Alerts":
        st.header("🚨 Alert Status Management")

        f1, f2 = st.columns(2)
        with f1:
            filter_patient = st.selectbox(
                "Filter by Patient",
                ["All Patients"] + patient_ids,
                key="alert_filter_patient",
            )
        with f2:
            filter_status = st.selectbox(
                "Filter by Status",
                ["All"] + ALERT_STATUSES,
                key="alert_filter_status",
            )

        filtered_alerts = get_alerts(patient_id=filter_patient, status=filter_status)

        if not filtered_alerts.empty:
            st.dataframe(filtered_alerts, use_container_width=True, hide_index=True)

            st.subheader("Update Alert Status")
            with st.form("update_alert_form"):
                alert_options = {
                    f"#{row['Alert ID']} | {row['Patient ID']} | {row['Vital Sign']} ({row['Status']})": int(
                        row["Alert ID"]
                    )
                    for _, row in filtered_alerts.iterrows()
                }
                chosen_label = st.selectbox("Select Alert", list(alert_options.keys()))
                chosen_id = alert_options[chosen_label]

                c_status, c_note = st.columns([1, 2])
                with c_status:
                    new_status = st.selectbox("New Status", ALERT_STATUSES)
                with c_note:
                    reviewer_note = st.text_input(
                        "Reviewer Note (optional)",
                        placeholder="e.g., Contacted patient for repeat measurement",
                    )

                if st.form_submit_button("Update Alert Status", type="primary"):
                    update_alert_status(chosen_id, new_status, reviewer_note)
                    st.success(f"Alert #{chosen_id} updated to '{new_status}'.")
                    st.rerun()
        else:
            st.success("No alerts match the current filter.")

        st.divider()
        render_ai_assistant_panel(
            selected_patient,
            patient_desc,
            patient_alerts,
            audience="clinician",
            key_prefix="clinician_alerts_ai",
        )
        render_disclaimer(DISCLAIMER_TEXT)
