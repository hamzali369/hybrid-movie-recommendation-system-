@echo off
REM CineSoul — Start script (Windows)
REM Just double-click this file to launch CineSoul
setlocal

REM cd into the folder where this script lives
cd /d "%~dp0"

REM Optional first arg is port (defaults to 8501)
if not "%1"=="" (
	set PORT=%1
) else (
	set PORT=8501
)

echo ============================================
echo    CineSoul — Movie Recommender
echo ============================================
echo.

REM ── 1. Create virtual environment if it doesn't exist ──
if not exist ".venv\Scripts\activate.bat" (
	echo Creating virtual environment...
	python -m venv .venv
	if errorlevel 1 (
		echo ERROR: Could not create virtual environment.
		echo Make sure Python is installed and in your PATH.
		pause
		exit /b 1
	)
	echo    Virtual environment created.
	echo.
)

REM ── 2. Activate virtual environment ──
call ".venv\Scripts\activate.bat"

REM ── 3. Install / update dependencies ──
echo Installing dependencies (if needed)...
pip install -q -r requirements.txt
if errorlevel 1 (
	echo ERROR: Failed to install dependencies.
	pause
	exit /b 1
)
echo    Dependencies ready.
echo.

REM ── 4. Open browser after a short delay ──
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://localhost:%PORT%"

REM ── 5. Start Streamlit ──
echo Starting Streamlit on http://localhost:%PORT%
echo    Press Ctrl+C to stop.
echo.
streamlit run app.py --server.port %PORT% --server.headless true

endlocal
pause
