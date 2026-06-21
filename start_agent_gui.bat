@echo off
chcp 65001 >nul
title pyVideoTrans Agent - Clean Start

echo ========================================================
echo   pyVideoTrans Agent - Clean Startup Script
echo ========================================================
echo.

:: Set working directory to where this script lives
pushd "%~dp0"

:: ── Step 1: Kill any existing server on port 8765 ──
echo [1/5] Killing stale processes on port 8765...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8765 ^| findstr LISTENING 2^>nul') do (
    echo   Killing PID %%a
    taskkill /F /PID %%a >nul 2>&1
)
timeout /t 1 /nobreak >nul

:: ── Step 2: Clean up old dated logs (>50MB each) ──
echo [2/5] Checking log sizes...
if not exist "logs" mkdir logs
for %%F in ("logs\*.log") do (
    if %%~zF GTR 52428800 (
        echo   Deleting old log: %%~nxF (%%~zF bytes^)
        del /f "%%F"
    )
)

:: ── Step 3: Ensure directories exist ──
echo [3/5] Ensuring directories...
if not exist "output" mkdir output
if not exist "tmp" mkdir tmp
if not exist "tmp\jobs" mkdir "tmp\jobs"

:: ── Step 4: Detect Python ──
echo [4/5] Detecting Python environment...
set "PYTHON="

:: Try .venv first (preferred)
if exist ".venv\Scripts\python.exe" (
    set "PYTHON=.venv\Scripts\python.exe"
    echo   Using: .venv\Scripts\python.exe
    goto :start_server
)

:: Try uv
where uv >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON=uv run python"
    echo   Using: uv run python
    goto :start_server
)

:: Try system python
where python >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON=python"
    echo   Using: system python
    goto :start_server
)

echo [ERROR] Python not found! Please install Python or run setup_video_agent.bat first.
pause
exit /b 1

:start_server
:: ── Step 5: Start API Server ──
echo [5/5] Starting Agent API Server on port 8765...
echo.
echo   Press Ctrl+C to stop the server.
echo ========================================================
echo.

:: Set environment variables for clean Unicode output
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

:: Run the server (foreground so we see output directly)
%PYTHON% run_api.py --reset-db

echo.
echo Server stopped.
popd
pause
