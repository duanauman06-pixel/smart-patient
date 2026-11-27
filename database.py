"""SQLite persistence layer for SmartPatient (patients, readings, and alerts)."""

from datetime import datetime, timedelta
import sqlite3
from typing import Optional
import pandas as pd

from config import ALERT_STATUSES, DB_PATH
from monitoring import evaluate_vitals


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with row access and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create database tables if they do not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS patients (
                patient_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL DEFAULT '',
                age_group TEXT NOT NULL DEFAULT 'Adult',
                care_notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT NOT NULL,
                heart_rate INTEGER NOT NULL,
                spo2 INTEGER NOT NULL,
                temperature REAL NOT NULL,
                systolic_bp INTEGER NOT NULL,
                diastolic_bp INTEGER NOT NULL,
                respiratory_rate INTEGER NOT NULL,
                blood_glucose INTEGER NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                recorded_at TEXT NOT NULL,
                FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reading_id INTEGER NOT NULL,
                patient_id TEXT NOT NULL,
                vital_name TEXT NOT NULL,
                alert_message TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'Moderate',
                status TEXT NOT NULL DEFAULT 'Needs review',
                reviewer_note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (reading_id) REFERENCES readings(id) ON DELETE CASCADE,
                FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
            );
            """
        )
        conn.commit()


def ensure_patient(
    patient_id: str,
    full_name: str = "",
    age_group: str = "Adult",
    care_notes: str = "",
) -> None:
    """Insert a patient record if missing, or update optional profile fields."""
    clean_id = patient_id.strip()
    if not clean_id:
        return
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT patient_id, full_name FROM patients WHERE patient_id = ?",
            (clean_id,),
        ).fetchone()

        if existing is None:
            conn.execute(
                """
                INSERT INTO patients (patient_id, full_name, age_group, care_notes, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_id, full_name.strip() or f"Demo Patient ({clean_id})", age_group, care_notes, now_str),
            )
        elif full_name.strip():
            conn.execute(
                """
                UPDATE patients
                SET full_name = ?, age_group = ?, care_notes = ?
                WHERE patient_id = ?
                """,
                (full_name.strip(), age_group, care_notes, clean_id),
            )
        conn.commit()


def list_patients() -> list[dict[str, str]]:
    """Return all registered patients ordered by ID."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT patient_id, full_name, age_group, care_notes, created_at
            FROM patients
            ORDER BY patient_id ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def save_reading_with_alerts(
    patient_id: str,
    hr: int,
    spo2: int,
    temp: float,
    sbp: int,
    dbp: int,
    rr: int,
    glucose: int,
    notes: str = "",
    recorded_at: Optional[str] = None,
    full_name: str = "",
) -> tuple[int, list[dict[str, str]]]:
    """
    Save a vital reading to SQLite and automatically create threshold alerts.

    Returns (reading_id, triggered_alerts).
    """
    clean_id = patient_id.strip()
    timestamp = recorded_at or datetime.now().strftime("%Y-%m-%d %H:%M")
    ensure_patient(clean_id, full_name=full_name)

    triggered = evaluate_vitals(hr, spo2, temp, sbp, dbp, rr, glucose)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO readings (
                patient_id, heart_rate, spo2, temperature,
                systolic_bp, diastolic_bp, respiratory_rate,
                blood_glucose, notes, recorded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_id,
                int(hr),
                int(spo2),
                round(float(temp), 1),
                int(sbp),
                int(dbp),
                int(rr),
                int(glucose),
                notes.strip(),
                timestamp,
            ),
        )
        reading_id = int(cursor.lastrowid)

        for alert in triggered:
            conn.execute(
                """
                INSERT INTO alerts (
                    reading_id, patient_id, vital_name, alert_message,
                    severity, status, reviewer_note, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 'Needs review', '', ?, ?)
                """,
                (
                    reading_id,
                    clean_id,
                    alert["vital_name"],
                    alert["reason"],
                    alert["severity"],
                    timestamp,
                    timestamp,
                ),
            )
        conn.commit()

    return reading_id, triggered


def get_readings(
    patient_id: Optional[str] = None,
    ascending: bool = False,
) -> pd.DataFrame:
    """Fetch readings as a clean DataFrame with human-friendly column names."""
    order = "ASC" if ascending else "DESC"
    query = """
        SELECT
            id AS "Reading ID",
            patient_id AS "Patient ID",
            heart_rate AS "Heart Rate",
            spo2 AS "SpO2",
            temperature AS "Temperature",
            systolic_bp AS "Systolic BP",
            diastolic_bp AS "Diastolic BP",
            respiratory_rate AS "Respiratory Rate",
            blood_glucose AS "Blood Glucose",
            notes AS "Notes",
            recorded_at AS "Date"
        FROM readings
    """
    params: tuple = ()
    if patient_id and patient_id != "All Patients":
        query += " WHERE patient_id = ?"
        params = (patient_id,)
    query += f" ORDER BY recorded_at {order}, id {order}"

    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=params)


def get_alerts(
    patient_id: Optional[str] = None,
    status: Optional[str] = None,
) -> pd.DataFrame:
    """Fetch alerts as a DataFrame, optionally filtered by patient or status."""
    query = """
        SELECT
            id AS "Alert ID",
            reading_id AS "Reading ID",
            patient_id AS "Patient ID",
            vital_name AS "Vital Sign",
            alert_message AS "Alert",
            severity AS "Severity",
            created_at AS "Time",
            status AS "Status",
            reviewer_note AS "Reviewer Note",
            updated_at AS "Last Updated"
        FROM alerts
    """
    conditions: list[str] = []
    params: list[str] = []

    if patient_id and patient_id != "All Patients":
        conditions.append("patient_id = ?")
        params.append(patient_id)
    if status and status != "All":
        conditions.append("status = ?")
        params.append(status)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY created_at DESC, id DESC"

    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=tuple(params))


def update_alert_status(
    alert_id: int,
    new_status: str,
    reviewer_note: str = "",
) -> None:
    """Update the workflow status and optional reviewer note for an alert."""
    if new_status not in ALERT_STATUSES:
        raise ValueError(f"Unsupported alert status: {new_status}")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE alerts
            SET status = ?, reviewer_note = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_status, reviewer_note.strip(), now_str, int(alert_id)),
        )
        conn.commit()


def has_any_readings() -> bool:
    """Return True if at least one vital reading is stored in SQLite."""
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM readings").fetchone()
    return bool(row and row["cnt"] > 0)


def seed_demo_data(if_empty_only: bool = True) -> bool:
    """
    Populate fictional demo patients and multi-day readings.

    Returns True if demo records were inserted, False if skipped.
    """
    init_db()
    if if_empty_only and has_any_readings():
        return False

    demo_patients = [
        ("DEMO-101", "Maya Lin (Fictional Demo)", "Adult (42)", "Routine home vital tracking demo"),
        ("DEMO-102", "Carlos Vega (Fictional Demo)", "Older Adult (68)", "Post-checkup trend monitoring demo"),
        ("DEMO-103", "Amina Patel (Fictional Demo)", "Adult (54)", "Glucose and blood pressure tracking demo"),
    ]
    for pid, name, age_grp, care_notes in demo_patients:
        ensure_patient(pid, full_name=name, age_group=age_grp, care_notes=care_notes)

    now = datetime.now()
    # Fictional readings spaced across recent days to make trend charts clear.
    demo_series = [
        # DEMO-101: Generally steady, one mild elevated evening temp
        ("DEMO-101", 72, 98, 36.7, 118, 76, 15, 96, "Morning baseline check", 72),
        ("DEMO-101", 76, 98, 36.8, 122, 78, 16, 102, "After light walk", 48),
        ("DEMO-101", 84, 97, 37.3, 124, 80, 17, 108, "Evening check, mild fatigue noted", 24),
        ("DEMO-101", 92, 96, 38.2, 128, 82, 18, 114, "Felt warm at night (demo alert)", 6),
        # DEMO-102: Gradual drop in SpO2 + rising HR/RR for trend analysis demo
        ("DEMO-102", 78, 96, 36.9, 134, 84, 17, 118, "Day 1 resting vitals", 60),
        ("DEMO-102", 86, 94, 37.1, 138, 86, 19, 124, "Day 2 morning check", 36),
        ("DEMO-102", 98, 93, 37.4, 144, 88, 22, 129, "Short of breath on stairs", 18),
        ("DEMO-102", 124, 90, 37.8, 152, 92, 26, 135, "Resting after activity (demo alert)", 3),
        # DEMO-103: Elevated glucose & systolic BP demo
        ("DEMO-103", 74, 98, 36.6, 142, 88, 16, 168, "Before lunch check", 50),
        ("DEMO-103", 79, 98, 36.7, 158, 92, 16, 215, "Two hours after meal", 26),
        ("DEMO-103", 82, 97, 36.8, 182, 96, 18, 268, "Missed routine log earlier (demo alert)", 4),
    ]

    for pid, hr, spo2, temp, sbp, dbp, rr, glucose, notes, hours_ago in demo_series:
        ts = (now - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M")
        save_reading_with_alerts(
            patient_id=pid,
            hr=hr,
            spo2=spo2,
            temp=temp,
            sbp=sbp,
            dbp=dbp,
            rr=rr,
            glucose=glucose,
            notes=notes,
            recorded_at=ts,
        )
    return True
