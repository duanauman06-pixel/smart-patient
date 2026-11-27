# SmartPatient – AI-Powered Multi-Vital Patient Monitoring System

A beginner-friendly **Python + Streamlit** biomedical monitoring prototype built for the **Google Developers Buildathon 2026**.

> **Important Disclaimer:** SmartPatient uses fictional demo patient data and demonstration thresholds only. It is **not clinically validated** and does **not** provide medical diagnoses or medication prescriptions. Any flagged readings or AI explanations must be reviewed by a qualified healthcare professional.

---

## Features

- **Separate Dashboard Views:**
  - **Patient View:** Personal vital-sign cards, guided vital entry form, personal graphs, alerts, and plain-language AI explanations.
  - **Healthcare Professional View:** Multi-patient roster overview, all-vital trend charts, statistical summaries, alert status management (`Needs review`, `Acknowledged`, `Reviewed`), and CSV export.
- **Six Vital Signs Tracked:**
  1. Heart Rate (BPM)
  2. SpO2 (%)
  3. Blood Pressure — Systolic & Diastolic (mmHg)
  4. Temperature (°C)
  5. Respiratory Rate (breaths/min)
  6. Blood Glucose (mg/dL)
- **Permanent Local Storage:** Uses SQLite (`smartpatient.db`) so readings, patients, and alert reviews persist across restarts.
- **Google Gemini AI Assistant:** Explains flagged readings, generates monitoring summaries, identifies historical changes, and recommends professional review when appropriate (with an automatic Offline Preview mode when no API key is set).

---

## Project Structure

- `app.py` — Main Streamlit entry point and view routing
- `config.py` — Demonstration thresholds, vital limits, and environment variable settings
- `database.py` — SQLite tables (`patients`, `readings`, `alerts`) and fictional demo seed data
- `monitoring.py` — Threshold checks, card statuses, and trend calculations
- `ai_assistant.py` — Google Gemini integration with non-diagnostic safety guardrails
- `ui_styles.py` — Blue-and-white healthcare theme CSS and reusable cards
- `views/patient_view.py` — Patient-facing pages
- `views/clinician_view.py` — Healthcare Professional pages
- `views/shared.py` — Shared vital cards, entry form, Plotly charts, and AI panel

---

## Running Locally on Windows

### 1. Open PowerShell in the project folder
```powershell
cd C:\Users\User\Desktop\buildathon
```

### 2. Create and activate a virtual environment (recommended)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```
*(If `python` opens the Microsoft Store on Windows, install Python 3.11+ from https://www.python.org/downloads/ and check **"Add Python to PATH"** during installation.)*

### 3. Install dependencies
```powershell
pip install -r requirements.txt
```

### 4. (Optional) Configure your Google Gemini API key
Never put your API key inside Python code. Set it as an environment variable in PowerShell before running the app:
```powershell
$env:GEMINI_API_KEY="your_actual_gemini_api_key_here"
```
Or copy `.env.example` to `.env` and fill in `GEMINI_API_KEY`.

### 5. Launch SmartPatient
```powershell
streamlit run app.py
```
Your browser will open automatically at `http://localhost:8501`.

---

## Running in Google Colab

Because SmartPatient uses standard cross-platform Python (`pathlib` and `sqlite3`), the exact same files run in Google Colab without code changes.

### 1. Upload the project folder to Colab
Zip your `buildathon` folder on Windows, open [Google Colab](https://colab.research.google.com/), upload the zip file using the **Files** sidebar, and unzip it in a code cell:
```python
!unzip -q buildathon.zip -d /content/
%cd /content/buildathon
```
*(Note: In Colab, `smartpatient.db` will reset when the Colab runtime disconnects unless you store or copy it to Google Drive.)*

### 2. Install dependencies
```python
!pip install -q -r requirements.txt
```

### 3. (Optional) Set your Gemini API key safely
Use **Colab Secrets** (the key icon in the left sidebar, named `GEMINI_API_KEY`) or enter it securely with `getpass`—never paste your key directly into code:
```python
import os
from getpass import getpass

try:
    from google.colab import userdata
    os.environ["GEMINI_API_KEY"] = userdata.get("GEMINI_API_KEY") or ""
except Exception:
    pass

if not os.environ.get("GEMINI_API_KEY"):
    os.environ["GEMINI_API_KEY"] = getpass("Enter GEMINI_API_KEY (or press Enter to skip): ")
```

### 4. Start Streamlit and open the Colab preview link
Colab does not expose `localhost:8501` directly, so start Streamlit and open it with Colab's built-in port viewer:
```python
import subprocess, time
from google.colab import output

subprocess.Popen(
    [
        "streamlit", "run", "app.py",
        "--server.port", "8501",
        "--server.headless", "true",
        "--server.enableCORS", "false",
        "--server.enableXsrfProtection", "false",
    ],
    stdout=open("streamlit.log", "w"),
    stderr=subprocess.STDOUT,
)
time.sleep(4)

output.serve_kernel_port_as_window(8501)
```

