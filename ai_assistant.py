"""Google Gemini AI monitoring assistant with strict non-diagnostic safety guardrails."""

from typing import Any
import pandas as pd

from config import get_gemini_api_key, get_gemini_model
from monitoring import evaluate_vitals, summarize_trends

SYSTEM_INSTRUCTION = """You are SmartPatient AI Assistant, a supportive health-monitoring helper for an educational prototype.

STRICT SAFETY RULES:
1. NEVER provide a medical diagnosis, name a specific disease as a conclusion, or claim clinical validation.
2. NEVER recommend, adjust, or prescribe medications, supplements, or medical treatments.
3. Explain vital readings in clear, calm, plain language using ONLY the demonstration thresholds provided.
4. Highlight historical changes (increasing, decreasing, or steady patterns) objectively from the numbers.
5. Clearly recommend review by a qualified healthcare professional whenever readings are flagged, changing noticeably, or the user has symptoms.
6. Keep responses structured, concise, and beginner-friendly.
"""


def is_gemini_configured() -> bool:
    """Return True when a non-placeholder GEMINI_API_KEY is available."""
    key = get_gemini_api_key()
    return bool(key and key != "your_gemini_api_key_here")


def build_patient_context(
    patient_id: str,
    readings_df: pd.DataFrame,
    alerts_df: pd.DataFrame,
    audience: str = "patient",
) -> str:
    """Format recent readings, trends, and alerts into a clean prompt context."""
    if readings_df.empty:
        return f"Patient ID: {patient_id}\nNo vital readings recorded yet."

    chrono = readings_df.sort_values(by=["Date", "Reading ID"], ascending=[True, True])
    recent = chrono.tail(8)
    trends = summarize_trends(chrono)

    latest = chrono.iloc[-1]
    latest_flags = evaluate_vitals(
        int(latest["Heart Rate"]),
        int(latest["SpO2"]),
        float(latest["Temperature"]),
        int(latest["Systolic BP"]),
        int(latest["Diastolic BP"]),
        int(latest["Respiratory Rate"]),
        int(latest["Blood Glucose"]),
    )

    lines = [
        f"Target Audience: {'Patient (use simple, reassuring everyday language)' if audience == 'patient' else 'Healthcare Professional (use concise, structured review language)'}",
        f"Patient ID: {patient_id}",
        f"Total Stored Readings: {len(chrono)}",
        "",
        "Latest Reading:",
        (
            f"- Time: {latest['Date']} | HR: {latest['Heart Rate']} BPM | SpO2: {latest['SpO2']}% | "
            f"Temp: {latest['Temperature']} °C | BP: {latest['Systolic BP']}/{latest['Diastolic BP']} mmHg | "
            f"RR: {latest['Respiratory Rate']} breaths/min | Glucose: {latest['Blood Glucose']} mg/dL"
        ),
        f"- Patient/Reading Notes: {latest['Notes'] or 'None'}",
        "",
        "Latest Demonstration Threshold Flags:",
    ]

    if latest_flags:
        for flag in latest_flags:
            lines.append(f"- {flag['vital_name']}: {flag['reason']} (Demo severity: {flag['severity']})")
    else:
        lines.append("- None (all latest readings are within demonstration limits).")

    lines.append("")
    lines.append("Historical Trend Metrics:")
    for t in trends:
        lines.append(
            f"- {t['vital']}: latest {t['latest']} {t['unit']}, min {t['min']}, max {t['max']}, "
            f"avg {t['average']} | direction: {t['direction']} | demo range: {t['demo_range']}"
        )

    lines.append("")
    lines.append("Recent Readings (oldest to newest, up to 8):")
    for _, row in recent.iterrows():
        lines.append(
            f"- {row['Date']}: HR={row['Heart Rate']}, SpO2={row['SpO2']}%, Temp={row['Temperature']}°C, "
            f"BP={row['Systolic BP']}/{row['Diastolic BP']}, RR={row['Respiratory Rate']}, Glucose={row['Blood Glucose']}"
        )

    if not alerts_df.empty:
        open_alerts = alerts_df[alerts_df["Status"] == "Needs review"]
        lines.append("")
        lines.append(f"Total Alerts: {len(alerts_df)} (Needs review: {len(open_alerts)})")
        for _, alert in alerts_df.head(6).iterrows():
            lines.append(
                f"- [{alert['Status']}] {alert['Time']} | {alert['Vital Sign']}: {alert['Alert']}"
            )

    return "\n".join(lines)


def _call_gemini(prompt_text: str) -> tuple[str | None, str | None]:
    """Call Google Gemini via google-genai SDK. Returns (response_text, error_message)."""
    if not is_gemini_configured():
        return None, "GEMINI_API_KEY is not configured in environment variables."

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return None, "The 'google-genai' package is not installed yet."

    try:
        client = genai.Client(api_key=get_gemini_api_key())
        response = client.models.generate_content(
            model=get_gemini_model(),
            contents=prompt_text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.3,
            ),
        )
        text = getattr(response, "text", None)
        if text:
            return text.strip(), None
        return None, "Gemini returned an empty response."
    except Exception as exc:  # noqa: BLE001 - show friendly error in beginner UI
        return None, f"Could not reach Gemini API: {exc}"


def _build_offline_preview(
    task_type: str,
    patient_id: str,
    readings_df: pd.DataFrame,
    alerts_df: pd.DataFrame,
    audience: str,
    custom_question: str = "",
) -> str:
    """
    Generate a helpful rule-based preview when Gemini API key is not set.

    Never diagnoses or prescribes; explains demo thresholds and trends clearly.
    """
    if readings_df.empty:
        return (
            f"No readings are stored yet for **{patient_id}**. "
            "Add a vital reading first so the assistant can summarize and explain it."
        )

    chrono = readings_df.sort_values(by=["Date", "Reading ID"], ascending=[True, True])
    latest = chrono.iloc[-1]
    trends = summarize_trends(chrono)
    flags = evaluate_vitals(
        int(latest["Heart Rate"]),
        int(latest["SpO2"]),
        float(latest["Temperature"]),
        int(latest["Systolic BP"]),
        int(latest["Diastolic BP"]),
        int(latest["Respiratory Rate"]),
        int(latest["Blood Glucose"]),
    )

    open_count = int((alerts_df["Status"] == "Needs review").sum()) if not alerts_df.empty else 0

    sections: list[str] = []
    if task_type == "explain_flags":
        sections.append(f"### Flagged Reading Explanation ({patient_id})")
        if flags:
            for item in flags:
                sections.append(
                    f"- **{item['vital_name']}** ({item['reason']}): This reading crossed the "
                    f"demonstration monitoring threshold (severity: **{item['severity']}**)."
                )
            sections.append(
                "\n**Recommended Next Step:** Because one or more demonstration thresholds were crossed, "
                "a **qualified healthcare professional should review** these readings—especially if the "
                "person feels unwell, dizzy, feverish, or short of breath."
            )
        else:
            sections.append(
                "All vital signs in the latest entry are currently within SmartPatient's demonstration limits. "
                "Continue routine tracking and consult a clinician if any symptoms appear."
            )

    elif task_type == "trends":
        sections.append(f"### Historical Changes & Trend Overview ({patient_id})")
        if len(chrono) < 2:
            sections.append("Only 1 reading is recorded so far. Add at least 2 readings to compare changes over time.")
        else:
            notable = [t for t in trends if t["direction"] in ("Increasing", "Decreasing")]
            for t in trends:
                sections.append(
                    f"- **{t['vital']}**: {t['direction']} "
                    f"(latest: **{t['latest']} {t['unit']}**, range: {t['min']}–{t['max']}, demo target: {t['demo_range']})"
                )
            if notable or flags:
                sections.append(
                    "\n**Review Guidance:** Noticeable shifts across readings or flagged values are worth "
                    "sharing with a healthcare professional for proper interpretation."
                )

    else:
        sections.append(f"### Patient Monitoring Summary ({patient_id})")
        sections.append(
            f"- **Readings Analyzed:** {len(chrono)} (latest at `{latest['Date']}`)\n"
            f"- **Latest Snapshot:** HR `{latest['Heart Rate']} BPM`, SpO2 `{latest['SpO2']}%`, "
            f"Temp `{latest['Temperature']} °C`, BP `{latest['Systolic BP']}/{latest['Diastolic BP']} mmHg`, "
            f"RR `{latest['Respiratory Rate']} breaths/min`, Glucose `{latest['Blood Glucose']} mg/dL`\n"
            f"- **Alerts Needing Review:** {open_count}"
        )
        if flags:
            flag_names = ", ".join(f["vital_name"] for f in flags)
            sections.append(
                f"- **Attention Needed:** Latest entry flagged **{flag_names}** outside demonstration limits. "
                "Recommend prompt review by a qualified healthcare professional."
            )
        else:
            sections.append(
                "- **Status:** Latest reading is within demonstration limits. Keep monitoring trends over time."
            )

    if custom_question.strip():
        sections.append(
            f"\n**Your Question:** *\"{custom_question.strip()}\"*\n"
            "To get custom conversational answers powered by Google Gemini, set your `GEMINI_API_KEY` "
            "environment variable and restart Streamlit."
        )

    return "\n\n".join(sections)


def run_ai_task(
    task_type: str,
    patient_id: str,
    readings_df: pd.DataFrame,
    alerts_df: pd.DataFrame,
    audience: str = "patient",
    custom_question: str = "",
) -> dict[str, Any]:
    """
    Execute an AI monitoring task using Google Gemini or safe offline preview.

    task_type: 'explain_flags' | 'summary' | 'trends' | 'custom'
    """
    if readings_df.empty:
        return {
            "source": "Offline Preview",
            "text": _build_offline_preview(task_type, patient_id, readings_df, alerts_df, audience),
            "error": None,
        }

    context = build_patient_context(patient_id, readings_df, alerts_df, audience=audience)

    task_instructions = {
        "explain_flags": (
            "Explain any flagged or out-of-range readings in the latest entry and open alerts. "
            "If nothing is flagged, reassure the user clearly. End with whether professional review is recommended."
        ),
        "summary": (
            "Write a concise patient monitoring summary covering the latest vital signs, alert status, "
            "and whether a healthcare professional should review the record."
        ),
        "trends": (
            "Identify key changes and trends across the patient's historical readings (what increased, "
            "decreased, or stayed steady), and note if any trend warrants healthcare professional review."
        ),
        "custom": (
            f"Answer the user's question safely without diagnosing or prescribing:\nQuestion: {custom_question.strip()}"
        ),
    }

    prompt = (
        f"{task_instructions.get(task_type, task_instructions['summary'])}\n\n"
        f"PATIENT MONITORING DATA:\n{context}\n\n"
        "Remember: Never diagnose or prescribe medication. Mention that thresholds are for demonstration only."
    )

    if is_gemini_configured():
        gemini_text, err = _call_gemini(prompt)
        if gemini_text:
            return {
                "source": f"Google Gemini ({get_gemini_model()})",
                "text": gemini_text,
                "error": None,
            }
        # Fall back gracefully while showing what went wrong
        return {
            "source": "Offline Preview (Gemini Fallback)",
            "text": _build_offline_preview(
                task_type, patient_id, readings_df, alerts_df, audience, custom_question
            ),
            "error": err,
        }

    return {
        "source": "Offline Preview (Set GEMINI_API_KEY for live Gemini)",
        "text": _build_offline_preview(
            task_type, patient_id, readings_df, alerts_df, audience, custom_question
        ),
        "error": None,
    }
