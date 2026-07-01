# CineSoul — Run & Setup

Quick instructions to set up and run the Streamlit app locally.

## Prerequisites
- Python 3.10+ (recommended)
- Git (optional)

## Setup (macOS / Linux)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run (macOS / Linux)
```bash
source .venv/bin/activate
streamlit run app.py --server.port 8501 --server.headless true
```

## Run (Windows)
Double-click `run.bat` or run from Command Prompt:
```bat
run.bat
```
To use a different port:
```bat
run.bat 8502
```

## Notes & Troubleshooting
- Visit `http://localhost:8501` (or the port you chose).
- If the left sidebar does not appear, hard-refresh the page (Cmd/Ctrl+Shift+R).
- The app includes a top dropdown navigation as a fallback if the sidebar is hidden.
- If you don't have a virtual environment, create one with `python -m venv .venv`.
- If you see errors about missing packages, run `pip install -r requirements.txt` inside the activated venv.

If you want, I can add a short troubleshooting guide for common browser issues or generate a Launch configuration for VS Code.
