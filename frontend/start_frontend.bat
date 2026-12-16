@echo off
setlocal
title MediCare FRONTEND - keep this window open
cd /d "%~dp0"
set PORT=5500
echo Frontend: http://127.0.0.1:%PORT%/   (backend must be running on port 8000)
start "" "http://127.0.0.1:%PORT%/pages/login.html"
py -3 -m http.server %PORT% --bind 127.0.0.1 2>nul || python -m http.server %PORT% --bind 127.0.0.1
pause
