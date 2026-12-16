# MediCare — PythonAnywhere Deployment Guide

This guide explains how to deploy the updated **MediCare** project safely on PythonAnywhere while preserving your existing SQLite database (`database/medicare.db`).

---

## 1. Upload the Updated Project

1. Back up your existing production `database/medicare.db` on PythonAnywhere BEFORE uploading:
   ```bash
   cp ~/medicare_final/database/medicare.db ~/medicare.db.backup.$(date +%F)
   ```
2. Upload the updated `medicare_final` project (do **not** overwrite the live production `database/medicare.db` unless you intend to replace it with your backed-up/migrated copy; upload `backend/`, `frontend/`, and `database/sql/` + `database/docs/`).

---

## 2. Activate Virtual Environment & Install Dependencies

Open a PythonAnywhere **Bash console**:

```bash
cd ~/medicare_final/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```
*(If your PythonAnywhere Python version requires older Django/DRF packages, use `pip install -r requirements-fallback.txt`.)*

---

## 3. Configure Environment Variables (`.env`)

Create `~/medicare_final/backend/.env` (never commit or share this file in any ZIP):

```ini
MEDICARE_ENV=production
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<generate-a-long-random-50+-character-secret-key>
MEDICARE_ALLOWED_HOSTS=yourusername.pythonanywhere.com
MEDICARE_CORS_ORIGINS=https://yourusername.pythonanywhere.com
MEDICARE_CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
MEDICARE_CORS_ALLOW_ALL=0
MEDICARE_SECURE_COOKIES=1
DJANGO_EMAIL_HOST=smtp.your-provider.example
DJANGO_EMAIL_PORT=587
DJANGO_EMAIL_HOST_USER=<your-sending-address>
DJANGO_EMAIL_HOST_PASSWORD=<smtp-app-password>
DJANGO_EMAIL_USE_TLS=True
DJANGO_DEFAULT_FROM_EMAIL=<your-sending-address>
```

Password reset email uses Django's SMTP backend when `DJANGO_EMAIL_HOST` is configured. Keep the SMTP password only in this server-side `.env`; never put it in frontend files or source control.

Generate a strong secret key in Python:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

---

## 4. Run Database Integrity Check & Migrations

```bash
cd ~/medicare_final/backend
source venv/bin/activate
python manage.py check
python manage.py migrate --noinput
```

Verify existing database records and integrity:
```bash
python -c "import sqlite3; c=sqlite3.connect('../database/medicare.db'); print(c.execute('PRAGMA integrity_check').fetchall(), c.execute('PRAGMA foreign_key_check').fetchall())"
```

---

## 5. Collect Static Files

```bash
cd ~/medicare_final/backend
source venv/bin/activate
python manage.py collectstatic --noinput
```

This collects Django admin/DRF static assets into `~/medicare_final/backend/staticfiles`.

---

## 6. Configure PythonAnywhere Web Tab & Static Mappings

In the PythonAnywhere **Web** tab:

1. **Source code**: `/home/yourusername/medicare_final/backend`
2. **Working directory**: `/home/yourusername/medicare_final/backend`
3. **Virtualenv**: `/home/yourusername/medicare_final/backend/venv`
4. **Static files** mappings:
   | URL | Directory |
   |---|---|
   | `/static/` | `/home/yourusername/medicare_final/backend/staticfiles` |
   | `/css/` | `/home/yourusername/medicare_final/frontend/css` |
   | `/js/` | `/home/yourusername/medicare_final/frontend/js` |
   | `/images/` | `/home/yourusername/medicare_final/frontend/images` |

5. **WSGI configuration file** (replace `yourusername` with your PythonAnywhere username):
   ```python
   import os
   import sys

   path = '/home/yourusername/medicare_final/backend'
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

---

## 7. Reload & Verify the Live Website

1. Click **Reload** on the PythonAnywhere **Web** tab.
2. Verify endpoints and portals:
   - `https://yourusername.pythonanywhere.com/api/health/` -> `{"status": "ok"}`
   - `https://yourusername.pythonanywhere.com/` -> Public Home page
   - `https://yourusername.pythonanywhere.com/pages/login.html` -> Unified Email Login (Admin, Doctor, Patient)
   - `https://yourusername.pythonanywhere.com/pages/patient-register.html` -> Patient Self-Registration
   - `https://yourusername.pythonanywhere.com/pages/book-appointment.html` -> Real-Time Slot Booking
   - `https://yourusername.pythonanywhere.com/pages/contact.html` -> Contact Form
