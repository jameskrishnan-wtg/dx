@echo off
REM Stop script for the DX transformer on Windows.
REM Kills whatever process is listening on the configured port.
REM Usage: stop.bat   (or set PORT=9000 before running to target another port)

setlocal enabledelayedexpansion

REM Port to stop (defaults to 8090, matching start.bat).
if "%PORT%"=="" set PORT=8090

echo Stopping DX on port %PORT% ...

set FOUND=0
REM Find the PID(s) listening on the port and terminate them.
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":%PORT%" ^| findstr LISTENING') do (
    echo Killing PID %%p ...
    taskkill /PID %%p /F >nul 2>&1
    set FOUND=1
)

if "!FOUND!"=="0" (
    echo No process found listening on port %PORT%.
) else (
    echo Stopped.
)

endlocal
