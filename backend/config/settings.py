"""
Django settings for MediCare Hospital Management System.
"""

import os
import sys
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(env_path):
    """Load simple KEY=VALUE pairs from .env if present (without extra packages)."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv(BASE_DIR / '.env')


FRONTEND_DIR = Path(os.environ.get('MEDICARE_FRONTEND_DIR', BASE_DIR.parent / 'frontend'))


IS_TESTING = 'test' in sys.argv
IS_PRODUCTION = bool(
    os.environ.get('PYTHONANYWHERE_DOMAIN')
    or os.environ.get('PYTHONANYWHERE_SITE')
    or os.environ.get('MEDICARE_ENV', '').lower() == 'production'
)

DEBUG = os.environ.get('DJANGO_DEBUG', os.environ.get('MEDICARE_DEBUG', 'False')).lower() in (
    '1', 'true', 'yes', 'on'
)
if IS_PRODUCTION:
    DEBUG = os.environ.get('DJANGO_DEBUG', 'False').lower() in ('1', 'true', 'yes', 'on')

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY') or os.environ.get('MEDICARE_SECRET_KEY')
if not SECRET_KEY:
    if IS_PRODUCTION and not DEBUG and not IS_TESTING:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY (or MEDICARE_SECRET_KEY) environment variable must be set in production.'
        )
    SECRET_KEY = 'dev-only-insecure-medicare-key-change-in-production'

_raw_hosts = os.environ.get('MEDICARE_ALLOWED_HOSTS', '').strip()
if _raw_hosts:
    ALLOWED_HOSTS = [h.strip() for h in _raw_hosts.split(',') if h.strip() and h.strip() != '*']
else:
    ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

_pa_domain = os.environ.get('PYTHONANYWHERE_DOMAIN', '').strip()
if _pa_domain and _pa_domain not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_pa_domain)




INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'accounts',
    'hospital',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'config.cors.SimpleCorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'




DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': Path(os.environ.get('MEDICARE_DB_FILE', BASE_DIR.parent / 'database' / 'medicare.db')),
    }
}




AUTHENTICATION_BACKENDS = [
    'accounts.backends.EmailBackend',
    'django.contrib.auth.backends.ModelBackend',
]

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
    {
        'NAME': 'accounts.validators.ComplexPasswordValidator',
    },
]




LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Karachi'
USE_I18N = True
USE_TZ = True




STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'




EMAIL_HOST = os.environ.get('DJANGO_EMAIL_HOST', '').strip()
EMAIL_PORT = int(os.environ.get('DJANGO_EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('DJANGO_EMAIL_HOST_USER', '').strip()
_raw_email_password = os.environ.get('DJANGO_EMAIL_HOST_PASSWORD', '').strip()
EMAIL_HOST_PASSWORD = (
    _raw_email_password.replace(' ', '')
    if EMAIL_HOST.lower() == 'smtp.gmail.com'
    else _raw_email_password
)
EMAIL_USE_SSL = os.environ.get('DJANGO_EMAIL_USE_SSL', 'False').lower() in ('1', 'true', 'yes', 'on')
EMAIL_USE_TLS = (
    False if EMAIL_USE_SSL
    else os.environ.get('DJANGO_EMAIL_USE_TLS', 'True').lower() in ('1', 'true', 'yes', 'on')
)
EMAIL_TIMEOUT = int(os.environ.get('DJANGO_EMAIL_TIMEOUT', '15'))
DEFAULT_FROM_EMAIL = os.environ.get('DJANGO_DEFAULT_FROM_EMAIL', '').strip() or EMAIL_HOST_USER or 'webmaster@localhost'
_smtp_configured = bool(EMAIL_HOST and EMAIL_HOST_USER and EMAIL_HOST_PASSWORD)
EMAIL_BACKEND = os.environ.get(
    'DJANGO_EMAIL_BACKEND',
    'django.core.mail.backends.smtp.EmailBackend' if _smtp_configured else 'django.core.mail.backends.console.EmailBackend',
)
PASSWORD_RESET_TIMEOUT = int(os.environ.get('DJANGO_PASSWORD_RESET_TIMEOUT', '3600'))




REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
}




_dev_ports = [5500, 5501, 5502, 3000, 5173, 8000, 8080, 8081, 8001, 9000]
_dev_hosts = ['127.0.0.1', 'localhost']

CORS_ALLOWED_ORIGINS = [
    o.strip() for o in os.environ.get('MEDICARE_CORS_ORIGINS', '').split(',') if o.strip()
]
if DEBUG:
    for h in _dev_hosts:
        for p in _dev_ports:
            origin = f'http://{h}:{p}'
            if origin not in CORS_ALLOWED_ORIGINS:
                CORS_ALLOWED_ORIGINS.append(origin)

CORS_ALLOW_ALL_ORIGINS = DEBUG and os.environ.get('MEDICARE_CORS_ALLOW_ALL', '0') == '1'
CORS_ALLOW_NULL_ORIGIN = DEBUG

CORS_ALLOWED_ORIGIN_REGEXES = [
    r'^http://(192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?$',
] if DEBUG else []

CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get('MEDICARE_CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()
]
for host in ALLOWED_HOSTS:
    if host not in ('127.0.0.1', 'localhost'):
        https_origin = f'https://{host.lstrip(".")}'
        if https_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(https_origin)
if DEBUG:
    for origin in ('http://127.0.0.1:8000', 'http://localhost:8000', 'http://127.0.0.1:5500', 'http://localhost:5500'):
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)


if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_REFERRER_POLICY = 'same-origin'
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_HTTPONLY = True
    SECURE_SSL_REDIRECT = os.environ.get('MEDICARE_SECURE_SSL', '0') == '1'
    SESSION_COOKIE_SECURE = os.environ.get('MEDICARE_SECURE_COOKIES', '0') == '1'
    CSRF_COOKIE_SECURE = os.environ.get('MEDICARE_SECURE_COOKIES', '0') == '1'
    SECURE_HSTS_SECONDS = int(os.environ.get('MEDICARE_SECURE_HSTS_SECONDS', '0'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = SECURE_HSTS_SECONDS > 0
    SECURE_HSTS_PRELOAD = False


LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'INFO'},
}
