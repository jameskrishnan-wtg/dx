@echo off
REM Simple startup script for the DX transformer on Windows.
REM Usage: double-click start.bat or run "start.bat" from a command prompt.

setlocal

REM Move to the directory this script lives in (project root).
cd /d "%~dp0"

REM Configurable host/port (override by setting HOST/PORT before running).
if "%HOST%"=="" set HOST=0.0.0.0
if "%PORT%"=="" set PORT=8090

REM Create the virtual environment on first run.
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate the virtual environment.
call ".venv\Scripts\activate.bat"

REM Install/refresh dependencies.
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Start the transformer.
REM --reload is handy for development; remove it for production use.
echo Starting DX on %HOST%:%PORT% ...
uvicorn app.main:app --host %HOST% --port %PORT% --reload

endlocal
