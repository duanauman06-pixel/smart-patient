"""Vital-sign threshold checks, status helpers, and trend calculations."""

from typing import Any
import pandas as pd

from config import VITAL_DEFINITIONS


def evaluate_vitals(
    hr: int,
    spo2: int,
    temp: float,
    sbp: int,
    dbp: int,
    rr: int,
    glucose: int,
) -> list[dict[str, str]]:
    """
    Check vital signs against demonstration threshold limits.

    Preserves the exact threshold checks from the original app.py while
    attaching structured metadata for the improved alert interface.
    """
    checks = [
        (
            hr < 50 or hr > 120,
            "Heart Rate",
            "Heart rate outside demo limits",
            "High" if (hr < 40 or hr > 140) else "Moderate",
        ),
        (
            spo2 < 92,
            "SpO2",
            "Low SpO2 reading",
            "High" if spo2 < 88 else "Moderate",
        ),
        (
            temp >= 38.0,
            "Temperature",
            "High temperature reading",
            "High" if temp >= 39.5 else "Moderate",
        ),
        (
            sbp < 90 or sbp >= 180,
            "Systolic BP",
            "Systolic BP outside demo limits",
            "High" if (sbp < 80 or sbp >= 200) else "Moderate",
        ),
        (
            rr < 10 or rr > 24,
            "Respiratory Rate",
            "Respiratory rate outside demo limits",
            "High" if (rr < 8 or rr > 30) else "Moderate",
        ),
        (
            glucose < 70 or glucose > 250,
            "Blood Glucose",
            "Blood glucose outside demo limits",
            "High" if (glucose < 55 or glucose > 350) else "Moderate",
        ),
    ]

    alerts: list[dict[str, str]] = []
    for triggered, vital_name, reason, severity in checks:
        if triggered:
            alerts.append(
                {
                    "vital_name": vital_name,
                    "reason": reason,
                    "severity": severity,
                }
            )
    return alerts


def is_vital_flagged(vital_key: str, value: float) -> bool:
    """Return True if a single vital value crosses its demonstration threshold."""
    if vital_key == "heart_rate":
        return value < 50 or value > 120
    if vital_key == "spo2":
        return value < 92
    if vital_key == "temperature":
        return value >= 38.0
    if vital_key == "systolic_bp":
        return value < 90 or value >= 180
    if vital_key == "diastolic_bp":
        # Diastolic BP is recorded and graphed; demo alerts use Systolic BP as in app.py
        return value < 50 or value > 110
    if vital_key == "respiratory_rate":
        return value < 10 or value > 24
    if vital_key == "blood_glucose":
        return value < 70 or value > 250
    return False


def get_vital_card_status(vital_key: str, value: float) -> tuple[str, str]:
    """Return (display_status, css_tone) for a vital-sign card."""
    if is_vital_flagged(vital_key, value):
        return ("Needs Review", "alert")
    return ("Within Demo Range", "normal")


def compute_vital_deltas(df_chrono: pd.DataFrame) -> dict[str, str]:
    """
    Compute readable change strings between the latest and previous reading.

    Expects df_chrono sorted oldest -> newest.
    """
    if df_chrono.empty or len(df_chrono) < 2:
        return {}

    latest = df_chrono.iloc[-1]
    prev = df_chrono.iloc[-2]
    deltas: dict[str, str] = {}

    column_map = {
        "heart_rate": ("Heart Rate", "BPM", 0),
        "spo2": ("SpO2", "%", 0),
        "temperature": ("Temperature", "°C", 1),
        "systolic_bp": ("Systolic BP", "mmHg", 0),
        "diastolic_bp": ("Diastolic BP", "mmHg", 0),
        "respiratory_rate": ("Respiratory Rate", "br/min", 0),
        "blood_glucose": ("Blood Glucose", "mg/dL", 0),
    }

    for key, (col, unit, decimals) in column_map.items():
        if col in latest and col in prev:
            diff = float(latest[col]) - float(prev[col])
            if abs(diff) < 1e-9:
                deltas[key] = f"No change ({unit})"
            else:
                sign = "+" if diff > 0 else ""
                formatted = f"{diff:.{decimals}f}"
                deltas[key] = f"{sign}{formatted} {unit} vs prev"
    return deltas


def summarize_trends(df_chrono: pd.DataFrame) -> list[dict[str, Any]]:
    """
    Summarize historical min, max, latest, and overall direction for each vital.

    Expects df_chrono sorted oldest -> newest.
    """
    if df_chrono.empty:
        return []

    metric_columns = [
        ("heart_rate", "Heart Rate", "BPM"),
        ("spo2", "SpO2", "%"),
        ("temperature", "Temperature", "°C"),
        ("systolic_bp", "Systolic BP", "mmHg"),
        ("diastolic_bp", "Diastolic BP", "mmHg"),
        ("respiratory_rate", "Respiratory Rate", "breaths/min"),
        ("blood_glucose", "Blood Glucose", "mg/dL"),
    ]

    summary: list[dict[str, Any]] = []
    for key, col_name, unit in metric_columns:
        if col_name not in df_chrono.columns:
            continue
        series = pd.to_numeric(df_chrono[col_name], errors="coerce").dropna()
        if series.empty:
            continue

        first_val = float(series.iloc[0])
        latest_val = float(series.iloc[-1])
        change = latest_val - first_val
        if len(series) == 1:
            direction = "Single reading"
        elif abs(change) <= (0.2 if key == "temperature" else 2):
            direction = "Steady"
        elif change > 0:
            direction = "Increasing"
        else:
            direction = "Decreasing"

        summary.append(
            {
                "key": key,
                "vital": col_name,
                "unit": unit,
                "latest": round(latest_val, 1),
                "min": round(float(series.min()), 1),
                "max": round(float(series.max()), 1),
                "average": round(float(series.mean()), 1),
                "change_from_first": round(change, 1),
                "direction": direction,
                "demo_range": VITAL_DEFINITIONS[key]["demo_range_text"],
            }
        )
    return summary
