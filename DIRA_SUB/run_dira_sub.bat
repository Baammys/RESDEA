@echo off
title DIRA_SUB - Health Facility MSF & DPT Summarizer
echo ========================================================
echo               DIRA_SUB REPORTING PORTAL                 
echo       Health Facility MSF & DPT Summarizer & PDF        
echo ========================================================
echo.

cd /d "%~dp0"

:: If run from the outer directory, check if files are in DIRA_SUB subfolder
if not exist "DIRA_SUB.exe" if exist "DIRA_SUB\DIRA_SUB.exe" (
    cd /d "%~dp0DIRA_SUB"
)

:: If standalone portable executable is present, run it (no Python required!)
if exist "DIRA_SUB.exe" (
    echo Starting standalone DIRA_SUB portal (no Python required)...
    start "" "DIRA_SUB.exe"
    exit /b 0
)

:: Otherwise fallback to Python
set "PY_CMD="
if exist "%LOCALAPPDATA%\Python\bin\python.exe" (
    set "PY_CMD=%LOCALAPPDATA%\Python\bin\python.exe"
) else (
    py -3 --version >nul 2>nul
    if not errorlevel 1 (
        set "PY_CMD=py -3"
    ) else (
        python --version >nul 2>nul
        if not errorlevel 1 (
            set "PY_CMD=python"
        )
    )
)

if "%PY_CMD%"=="" (
    echo [ERROR] Neither DIRA_SUB.exe nor Python was found on your system!
    echo Please run DIRA_SUB.exe directly or install Python.
    echo.
    pause
    exit /b 1
)

echo Starting local reporting server...
start "" http://127.0.0.1:8765
%PY_CMD% server.py
pause
