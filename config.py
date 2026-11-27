"""Configuration, demonstration thresholds, and environment settings for SmartPatient."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv is optional; standard OS environment variables still work.
    pass

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "smartpatient.db"

APP_TITLE = "SmartPatient"
APP_SUBTITLE = "AI-Powered Multi-Vital Patient Monitoring System"

DISCLAIMER_TEXT = (
    "Demonstration & Educational Prototype Only: This application is not clinically "
    "validated and does not provide medical diagnoses, treatment plans, or medication "
    "prescriptions. Any flagged readings or AI explanations must be reviewed by a "
    "qualified healthcare professional."
)

ALERT_STATUSES = ["Needs review", "Acknowledged", "Reviewed"]

# Demonstration vital-sign bounds and threshold rules.
# Existing thresholds from the original app.py are preserved here.
VITAL_DEFINITIONS = {
    "heart_rate": {
        "label": "Heart Rate",
        "unit": "BPM",
        "min_input": 0,
        "max_input": 250,
        "default": 75,
        "step": 1,
        "demo_low": 50,
        "demo_high": 120,
        "demo_range_text": "50 - 120 BPM",
    },
    "spo2": {
        "label": "SpO2",
        "unit": "%",
        "min_input": 0,
        "max_input": 100,
        "default": 98,
        "step": 1,
        "demo_low": 92,
        "demo_high": 100,
        "demo_range_text": "92 - 100 %",
    },
    "temperature": {
        "label": "Temperature",
        "unit": "°C",
        "min_input": 25.0,
        "max_input": 45.0,
        "default": 37.0,
        "step": 0.1,
        "demo_low": 35.0,
        "demo_high": 37.9,
        "demo_range_text": "< 38.0 °C",
    },
    "systolic_bp": {
        "label": "Systolic BP",
        "unit": "mmHg",
        "min_input": 0,
        "max_input": 300,
        "default": 120,
        "step": 1,
        "demo_low": 90,
        "demo_high": 179,
        "demo_range_text": "90 - 179 mmHg",
    },
    "diastolic_bp": {
        "label": "Diastolic BP",
        "unit": "mmHg",
        "min_input": 0,
        "max_input": 200,
        "default": 80,
        "step": 1,
        "demo_low": 60,
        "demo_high": 110,
        "demo_range_text": "60 - 110 mmHg (reference)",
    },
    "respiratory_rate": {
        "label": "Respiratory Rate",
        "unit": "breaths/min",
        "min_input": 0,
        "max_input": 80,
        "default": 16,
        "step": 1,
        "demo_low": 10,
        "demo_high": 24,
        "demo_range_text": "10 - 24 breaths/min",
    },
    "blood_glucose": {
        "label": "Blood Glucose",
        "unit": "mg/dL",
        "min_input": 0,
        "max_input": 600,
        "default": 100,
        "step": 1,
        "demo_low": 70,
        "demo_high": 250,
        "demo_range_text": "70 - 250 mg/dL",
    },
}


def _get_setting(name: str, default: str = "") -> str:
    """Read a setting from environment variables, falling back to Streamlit Secrets."""
    val = os.getenv(name, "").strip()
    if val:
        return val
    try:
        import streamlit as st

        secret_val = str(st.secrets.get(name, "")).strip()
        if secret_val:
            return secret_val
    except Exception:
        pass
    return default


def get_gemini_api_key() -> str:
    """Return the Google Gemini API key from env vars or Streamlit Secrets."""
    return _get_setting("GEMINI_API_KEY", "")


def get_gemini_model() -> str:
    """Return the configured Gemini model name."""
    return _get_setting("GEMINI_MODEL", "gemini-2.5-flash") or "gemini-2.5-flash"
