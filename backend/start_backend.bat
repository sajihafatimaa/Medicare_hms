@echo off
setlocal
title MediCare BACKEND - keep this window open
cd /d "%~dp0"
set PORT=8000
set "PY=venv\Scripts\python.exe"
set DJANGO_DEBUG=1
set MEDICARE_CORS_ALLOW_ALL=1
set MEDICARE_ALLOWED_HOSTS=127.0.0.1,localhost

echo ============================================================
echo   MediCare BACKEND (Django API)  -  starting...
echo ============================================================

if exist "%PY%" (
    "%PY%" -c "import django, rest_framework" >nul 2>&1
    if errorlevel 1 (
        echo [setup] Environment is broken - rebuilding...
        rmdir /s /q venv
    )
)
if not exist "%PY%" (
    echo [setup] Creating Python environment ^(first time only, needs internet^)...
    py -3 -m venv venv >nul 2>&1
    if not exist "%PY%" python -m venv venv >nul 2>&1
    if not exist "%PY%" (
        echo.
        echo [ERROR] Python 3 was not found. Install it from https://www.python.org/downloads/
        echo         and TICK "Add python.exe to PATH" in the installer. Then run this file again.
        pause
        exit /b 1
    )
    "%PY%" -m pip install --upgrade pip >nul 2>&1
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [setup] Trying compatible versions for older Python...
        "%PY%" -m pip install -r requirements-fallback.txt
    )
    "%PY%" -c "import django, rest_framework" >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [ERROR] Could not install Django. Check your internet connection and run this file again.
        pause
        exit /b 1
    )
)

if not exist "..\database\medicare.db" (
    echo [setup] Creating the database ^(database\medicare.db^)...
    "%PY%" ..\database\setup_database.py
    if errorlevel 1 ( echo [ERROR] Database setup failed. & pause & exit /b 1 )
)

"%PY%" manage.py migrate --noinput
if errorlevel 1 ( echo [ERROR] Database setup failed. & pause & exit /b 1 )
"%PY%" manage.py repair_accounts >nul

echo.
echo ============================================================
echo   BACKEND READY :  http://127.0.0.1:%PORT%/api/health/
echo   Website (also served from here):  http://127.0.0.1:%PORT%/
echo   Login page  :  http://127.0.0.1:%PORT%/pages/login.html
echo   Keep this window open. Close it to stop the server.
echo ============================================================

:loop
"%PY%" manage.py runserver 0.0.0.0:%PORT% --noreload
echo.
echo [%time%] Server stopped. Restarting in 3 seconds... ^(close this window to quit^)
timeout /t 3 /nobreak >nul
goto loop
