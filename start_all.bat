@echo off
cd /d "%~dp0"
start "MediCare BACKEND" cmd /k "%~dp0backend\start_backend.bat"
echo Waiting for backend to come up...
timeout /t 8 /nobreak >nul
start "MediCare FRONTEND" cmd /k "%~dp0frontend\start_frontend.bat"
