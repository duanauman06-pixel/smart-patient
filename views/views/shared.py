"""Shared UI components reused across Patient and Healthcare Professional views."""

from typing import Optional
import pandas as pd
import streamlit as st

from ai_assistant import is_gemini_configured, run_ai_task
from config import VITAL_DEFINITIONS
from database import save_reading_with_alerts
from monitoring import get_vital_card_status, is_vital_flagged
from ui_styles import render_vital_card

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False


def render_vital_cards_grid(
    latest_row: pd.Series,
    deltas: Optional[dict[str, str]] = None,
) -> None:
    """Display the 6 vital signs as modern blue-and-white cards in a responsive grid."""
    deltas = deltas or {}

    hr_val = int(latest_row["Heart Rate"])
    spo2_val = int(latest_row["SpO2"])
    temp_val = float(latest_row["Temperature"])
    sbp_val = int(latest_row["Systolic BP"])
    dbp_val = int(latest_row["Diastolic BP"])
    rr_val = int(latest_row["Respiratory Rate"])
    gluc_val = int(latest_row["Blood Glucose"])

    # Row 1: Heart Rate, SpO2, Blood Pressure
    r1_c1, r1_c2, r1_c3 = st.columns(3)
    with r1_c1:
        status, tone = get_vital_card_status("heart_rate", hr_val)
        render_vital_card(
            "Heart Rate",
            f"{hr_val} BPM",
            VITAL_DEFINITIONS["heart_rate"]["demo_range_text"],
            status,
            tone,
            deltas.get("heart_rate", ""),
        )
    with r1_c2:
        status, tone = get_vital_card_status("spo2", spo2_val)
        render_vital_card(
            "SpO2 (Oxygen Saturation)",
            f"{spo2_val}%",
            VITAL_DEFINITIONS["spo2"]["demo_range_text"],
            status,
            tone,
            deltas.get("spo2", ""),
        )
    with r1_c3:
        bp_flagged = is_vital_flagged("systolic_bp", sbp_val)
        bp_status = "Needs Review" if bp_flagged else "Within Demo Range"
        bp_tone = "alert" if bp_flagged else "normal"
        render_vital_card(
            "Blood Pressure",
            f"{sbp_val}/{dbp_val} mmHg",
            VITAL_DEFINITIONS["systolic_bp"]["demo_range_text"],
            bp_status,
            bp_tone,
            deltas.get("systolic_bp", ""),
        )

    # Row 2: Temperature, Respiratory Rate, Blood Glucose
    r2_c1, r2_c2, r2_c3 = st.columns(3)
    with r2_c1:
        status, tone = get_vital_card_status("temperature", temp_val)
        render_vital_card(
            "Temperature",
            f"{temp_val:.1f} °C",
            VITAL_DEFINITIONS["temperature"]["demo_range_text"],
            status,
            tone,
            deltas.get("temperature", ""),
        )
    with r2_c2:
        status, tone = get_vital_card_status("respiratory_rate", rr_val)
        render_vital_card(
            "Respiratory Rate",
            f"{rr_val} br/min",
            VITAL_DEFINITIONS["respiratory_rate"]["demo_range_text"],
            status,
            tone,
            deltas.get("respiratory_rate", ""),
        )
    with r2_c3:
        status, tone = get_vital_card_status("blood_glucose", gluc_val)
        render_vital_card(
            "Blood Glucose",
            f"{gluc_val} mg/dL",
            VITAL_DEFINITIONS["blood_glucose"]["demo_range_text"],
            status,
            tone,
            deltas.get("blood_glucose", ""),
        )


def render_vitals_entry_form(
    default_patient_id: str = "",
    form_key: str = "vitals_form",
    helper_text: str = "",
) -> None:
    """Render the 6-vital-sign entry form and save readings into SQLite."""
    if helper_text:
        st.info(helper_text)

    with st.form(form_key, clear_on_submit=False):
        id_col, name_col = st.columns([1, 1])
        with id_col:
            patient_id = st.text_input(
                "Patient ID *",
                value=default_patient_id,
                placeholder="e.g., DEMO-101 or PAT-204",
                help="Enter an existing Patient ID or create a new fictional demo ID.",
            )
        with name_col:
            full_name = st.text_input(
                "Patient Label / Name (optional)",
                placeholder="e.g., Jordan Lee (Demo)",
                help="Used when registering a new Patient ID.",
            )

        st.markdown("##### Enter Six Vital Signs")
        c1, c2, c3 = st.columns(3)

        with c1:
            hr = st.number_input(
                "Heart Rate (BPM)",
                min_value=VITAL_DEFINITIONS["heart_rate"]["min_input"],
                max_value=VITAL_DEFINITIONS["heart_rate"]["max_input"],
                value=VITAL_DEFINITIONS["heart_rate"]["default"],
                help=f"Demo reference: {VITAL_DEFINITIONS['heart_rate']['demo_range_text']}",
            )
            spo2 = st.number_input(
                "SpO2 (%)",
                min_value=VITAL_DEFINITIONS["spo2"]["min_input"],
                max_value=VITAL_DEFINITIONS["spo2"]["max_input"],
                value=VITAL_DEFINITIONS["spo2"]["default"],
                help=f"Demo reference: {VITAL_DEFINITIONS['spo2']['demo_range_text']}",
            )

        with c2:
            sbp = st.number_input(
                "Systolic BP (mmHg)",
                min_value=VITAL_DEFINITIONS["systolic_bp"]["min_input"],
                max_value=VITAL_DEFINITIONS["systolic_bp"]["max_input"],
                value=VITAL_DEFINITIONS["systolic_bp"]["default"],
                help=f"Demo reference: {VITAL_DEFINITIONS['systolic_bp']['demo_range_text']}",
            )
            dbp = st.number_input(
                "Diastolic BP (mmHg)",
                min_value=VITAL_DEFINITIONS["diastolic_bp"]["min_input"],
                max_value=VITAL_DEFINITIONS["diastolic_bp"]["max_input"],
                value=VITAL_DEFINITIONS["diastolic_bp"]["default"],
                help=f"Demo reference: {VITAL_DEFINITIONS['diastolic_bp']['demo_range_text']}",
            )

        with c3:
            temp = st.number_input(
                "Temperature (°C)",
                min_value=VITAL_DEFINITIONS["temperature"]["min_input"],
                max_value=VITAL_DEFINITIONS["temperature"]["max_input"],
                value=VITAL_DEFINITIONS["temperature"]["default"],
                step=VITAL_DEFINITIONS["temperature"]["step"],
                help=f"Demo reference: {VITAL_DEFINITIONS['temperature']['demo_range_text']}",
            )
            rr = st.number_input(
                "Respiratory Rate (breaths/min)",
                min_value=VITAL_DEFINITIONS["respiratory_rate"]["min_input"],
                max_value=VITAL_DEFINITIONS["respiratory_rate"]["max_input"],
                value=VITAL_DEFINITIONS["respiratory_rate"]["default"],
                help=f"Demo reference: {VITAL_DEFINITIONS['respiratory_rate']['demo_range_text']}",
            )

        glucose = st.number_input(
            "Blood Glucose (mg/dL)",
            min_value=VITAL_DEFINITIONS["blood_glucose"]["min_input"],
            max_value=VITAL_DEFINITIONS["blood_glucose"]["max_input"],
            value=VITAL_DEFINITIONS["blood_glucose"]["default"],
            help=f"Demo reference: {VITAL_DEFINITIONS['blood_glucose']['demo_range_text']}",
        )

        notes = st.text_input(
            "Reading Notes (optional)",
            placeholder="e.g., Resting morning check, after walking, feeling tired",
        )

        submitted = st.form_submit_button("Save Patient Reading", type="primary", use_container_width=True)

        if submitted:
            if not patient_id.strip():
                st.error("Please enter a Patient ID before saving.")
                return

            reading_id, new_alerts = save_reading_with_alerts(
                patient_id=patient_id,
                hr=int(hr),
                spo2=int(spo2),
                temp=float(temp),
                sbp=int(sbp),
                dbp=int(dbp),
                rr=int(rr),
                glucose=int(glucose),
                notes=notes,
                full_name=full_name,
            )

            st.success(f"Patient reading #{reading_id} saved permanently to SQLite for **{patient_id.strip()}**!")
            if new_alerts:
                reasons = ", ".join(a["reason"] for a in new_alerts)
                st.warning(
                    f"Demonstration alerts triggered ({len(new_alerts)}): {reasons}. "
                    "A qualified healthcare professional should review these readings."
                )
            else:
                st.info("No demo threshold alerts detected for this reading.")


def _plot_single_vital_chart(
    df_chrono: pd.DataFrame,
    y_col: str,
    title: str,
    unit: str,
    low_line: Optional[float] = None,
    high_line: Optional[float] = None,
) -> None:
    """Render a clean blue medical line chart with optional demo threshold lines."""
    if not PLOTLY_AVAILABLE:
        st.subheader(title)
        st.line_chart(df_chrono.set_index("Date")[y_col])
        return

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_chrono["Date"],
            y=df_chrono[y_col],
            mode="lines+markers",
            name=y_col,
            line={"color": "#0F5EA8", "width": 3},
            marker={"size": 7, "color": "#1673C2"},
        )
    )
    if low_line is not None:
        fig.add_hline(
            y=low_line,
            line_dash="dot",
            line_color="#D9534F",
            annotation_text=f"Demo Low ({low_line})",
            annotation_position="bottom right",
        )
    if high_line is not None:
        fig.add_hline(
            y=high_line,
            line_dash="dot",
            line_color="#D9534F",
            annotation_text=f"Demo High ({high_line})",
            annotation_position="top right",
        )

    fig.update_layout(
        title=title,
        xaxis_title="Recorded Time",
        yaxis_title=unit,
        height=300,
        margin={"l": 20, "r": 20, "t": 45, "b": 20},
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FBFF",
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)


def render_vital_charts(df_chrono: pd.DataFrame) -> None:
    """Render clear historical graphs for all 6 vital signs."""
    if df_chrono.empty:
        st.info("No readings yet to graph.")
        return

    c1, c2 = st.columns(2)
    with c1:
        _plot_single_vital_chart(df_chrono, "Heart Rate", "Heart Rate Trend", "BPM", low_line=50, high_line=120)
    with c2:
        _plot_single_vital_chart(df_chrono, "SpO2", "SpO2 Trend", "%", low_line=92)

    c3, c4 = st.columns(2)
    with c3:
        if PLOTLY_AVAILABLE:
            fig_bp = go.Figure()
            fig_bp.add_trace(
                go.Scatter(
                    x=df_chrono["Date"],
                    y=df_chrono["Systolic BP"],
                    mode="lines+markers",
                    name="Systolic BP",
                    line={"color": "#0B4F8A", "width": 3},
                )
            )
            fig_bp.add_trace(
                go.Scatter(
                    x=df_chrono["Date"],
                    y=df_chrono["Diastolic BP"],
                    mode="lines+markers",
                    name="Diastolic BP",
                    line={"color": "#5CA4E6", "width": 2.5},
                )
            )
            fig_bp.add_hline(y=180, line_dash="dot", line_color="#D9534F", annotation_text="Systolic High (180)")
            fig_bp.add_hline(y=90, line_dash="dot", line_color="#D9534F", annotation_text="Systolic Low (90)")
            fig_bp.update_layout(
                title="Blood Pressure Trend (Systolic & Diastolic)",
                xaxis_title="Recorded Time",
                yaxis_title="mmHg",
                height=300,
                margin={"l": 20, "r": 20, "t": 45, "b": 20},
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#F8FBFF",
                hovermode="x unified",
            )
            st.plotly_chart(fig_bp, use_container_width=True)
        else:
            st.subheader("Blood Pressure Trend")
            st.line_chart(df_chrono.set_index("Date")[["Systolic BP", "Diastolic BP"]])

    with c4:
        _plot_single_vital_chart(df_chrono, "Temperature", "Temperature Trend", "°C", high_line=38.0)

    c5, c6 = st.columns(2)
    with c5:
        _plot_single_vital_chart(
            df_chrono, "Respiratory Rate", "Respiratory Rate Trend", "breaths/min", low_line=10, high_line=24
        )
    with c6:
        _plot_single_vital_chart(
            df_chrono, "Blood Glucose", "Blood Glucose Trend", "mg/dL", low_line=70, high_line=250
        )


def render_ai_assistant_panel(
    patient_id: str,
    readings_df: pd.DataFrame,
    alerts_df: pd.DataFrame,
    audience: str = "patient",
    key_prefix: str = "ai",
) -> None:
    """Render the interactive Google Gemini AI monitoring assistant panel."""
    st.subheader("🤖 SmartPatient AI Monitoring Assistant")

    if is_gemini_configured():
        st.caption("Connected to **Google Gemini** via `GEMINI_API_KEY` environment variable.")
    else:
        st.caption(
            "Running in **Offline Preview Mode**. Set `GEMINI_API_KEY` in your environment "
            "(or `.env` file) to enable live Google Gemini explanations."
        )

    b1, b2, b3 = st.columns(3)
    result_state_key = f"{key_prefix}_last_result"

    if b1.button("Explain Flagged Readings", key=f"{key_prefix}_btn_flags", use_container_width=True):
        with st.spinner("Reviewing flagged readings..."):
            st.session_state[result_state_key] = run_ai_task(
                "explain_flags", patient_id, readings_df, alerts_df, audience=audience
            )

    if b2.button("Generate Monitoring Summary", key=f"{key_prefix}_btn_summary", use_container_width=True):
        with st.spinner("Generating monitoring summary..."):
            st.session_state[result_state_key] = run_ai_task(
                "summary", patient_id, readings_df, alerts_df, audience=audience
            )

    if b3.button("Identify Historical Changes", key=f"{key_prefix}_btn_trends", use_container_width=True):
        with st.spinner("Analyzing historical trends..."):
            st.session_state[result_state_key] = run_ai_task(
                "trends", patient_id, readings_df, alerts_df, audience=audience
            )

    with st.form(f"{key_prefix}_custom_form"):
        question = st.text_input(
            "Ask a question about these readings (non-diagnostic)",
            placeholder="e.g., What changed in SpO2 or blood glucose over the last few readings?",
        )
        ask = st.form_submit_button("Ask AI Assistant")
        if ask and question.strip():
            with st.spinner("Preparing safe monitoring response..."):
                st.session_state[result_state_key] = run_ai_task(
                    "custom",
                    patient_id,
                    readings_df,
                    alerts_df,
                    audience=audience,
                    custom_question=question,
                )

    result = st.session_state.get(result_state_key)
    if result:
        st.markdown(f"**Source:** `{result['source']}`")
        if result.get("error"):
            st.warning(f"Gemini fallback notice: {result['error']}")
        st.markdown(result["text"])
