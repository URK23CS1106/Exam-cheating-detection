@echo off
setlocal

REM Navigate to the project root directory.
cd /d "%~dp0"

REM Launch the backend Flask server in a new terminal window.
start "AI Exam Backend" cmd /k "cd /d "%~dp0" && python -m backend.app"

REM Give the backend a moment to start, then open the dashboard in the default browser.
timeout /t 2 > nul
start "" "http://127.0.0.1:5000"

endlocal
