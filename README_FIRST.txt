MEDICARE - FOLDER LAYOUT
  backend\    Django API  (reads/writes the database)   -> backend\start_backend.bat
  database\   SQLite database + SQL files + ER diagram  -> see database\README.md
  frontend\   HTML / CSS / JS website                   -> frontend\start_frontend.bat
  start_all.bat   starts both (two black windows, keep BOTH open)

HOW THE PARTS CONNECT
  website (frontend)  ->  API (backend)  ->  database\medicare.db  (SQLite)

HOW TO RUN
  Easiest : double-click start_all.bat
            Website opens at http://127.0.0.1:5500/pages/login.html
  Or just : double-click backend\start_backend.bat and open http://127.0.0.1:8000/
            (backend also serves the ..\frontend folder, so one window is enough)

UNIFIED EMAIL LOGIN (pages/login.html)
  All users (Admin, Doctor, Patient) log in on the same login page using their EMAIL and password.
  The backend automatically detects the role and opens:
    - Admin   -> portal/dashboard.html
    - Doctor  -> doctor/dashboard.html
    - Patient -> patient/dashboard.html

SAMPLE LOGINS
  Admin  : noor@medicare.local / noor123   or   zainab@medicare.local / zainab12
  Doctor : imran@medicare.local | farah@medicare.local | bilal@medicare.local | sana@medicare.local | doctor1@medicare.local
           password: Doctor#12345
  Patient: Register at pages/patient-register.html or have Admin link an existing patient record.

Health check: http://127.0.0.1:8000/api/health/
