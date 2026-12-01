"""
Django settings for SI JIHAD (Pondok Pesantren Al-Hikmah 2 Brebes)
Configured for Local Development (XAMPP MySQL) & Vercel Serverless + Neon PostgreSQL
"""
import os
import tempfile
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv
import dj_database_url

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env if it exists (local development)
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Environment Detection
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))

# Security, Debug & Hosts
DEBUG = os.environ.get("DEBUG", "False") == "True"
SECRET_KEY = (
    os.environ.get("DJANGO_SECRET_KEY")
    or os.environ.get("SECRET_KEY")
    or "development-only-key-sijihad-alhikmah2-2026"
)

_vercel_hosts = [
    h.strip()
    for h in [
        os.environ.get("VERCEL_URL", ""),
        os.environ.get("VERCEL_BRANCH_URL", ""),
        os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", ""),
    ]
    if h.strip()
]
_env_hosts = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]

ALLOWED_HOSTS = list(dict.fromkeys([
    "sijihad.vercel.app",
    ".vercel.app",
    "localhost",
    "127.0.0.1",
] + _vercel_hosts + _env_hosts))

_vercel_origins = [f"https://{h}" for h in _vercel_hosts]
_env_csrf = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

CSRF_TRUSTED_ORIGINS = list(dict.fromkeys([
    "https://sijihad.vercel.app",
    "https://*.vercel.app",
    "http://127.0.0.1",
    "http://localhost",
] + _vercel_origins + _env_csrf))

# Reverse Proxy & Production HTTPS Security (Vercel)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

if not DEBUG and IS_VERCEL:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # SI JIHAD Modular Apps
    'apps.accounts.apps.AccountsConfig',
    'apps.master_data.apps.MasterDataConfig',
    'apps.santri.apps.SantriConfig',
    'apps.pengurus.apps.PengurusConfig',
    'apps.orang_tua.apps.OrangTuaConfig',
    'apps.kegiatan.apps.KegiatanConfig',
    'apps.presensi.apps.PresensiConfig',
    'apps.perizinan.apps.PerizinanConfig',
    'apps.pengumuman.apps.PengumumanConfig',
    'apps.notifikasi.apps.NotifikasiConfig',
    'apps.laporan.apps.LaporanConfig',
    'apps.dashboard.apps.DashboardConfig',
    'apps.landing.apps.LandingConfig',
]

AUTH_USER_MODEL = 'accounts.User'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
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
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.accounts.context_processors.sijihad_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ==========================================================================
# Database Configuration:
# 1. Production / Vercel (Neon PostgreSQL): WAJIB menggunakan DATABASE_URL
#    (mendukung alias POSTGRES_URL / NEON_DATABASE_URL dari integrasi Vercel).
#    Tidak ada silent fallback ke SQLite pada environment production/Vercel.
# 2. Local Development (DEBUG=True dan bukan Vercel): MySQL XAMPP (atau SQLite lokal).
# ==========================================================================
def _build_mysql_ssl_options():
    ca_pem = os.environ.get('DB_SSL_CA_PEM', '').strip()
    ca_path = os.environ.get('DB_SSL_CA', '').strip()
    db_ssl = os.environ.get('DB_SSL', 'False') == 'True'
    if ca_pem:
        pem_file = os.path.join(tempfile.gettempdir(), 'sijihad_mysql_ca.pem')
        with open(pem_file, 'w', encoding='utf-8') as fp:
            fp.write(ca_pem.replace('\\n', '\n'))
        return {'ca': pem_file}
    if ca_path and os.path.exists(ca_path):
        return {'ca': ca_path}
    if db_ssl:
        return {'verify_mode': False}
    return None


DATABASE_URL = (
    os.environ.get('DATABASE_URL')
    or os.environ.get('POSTGRES_URL')
    or os.environ.get('NEON_DATABASE_URL')
    or ''
).strip()

DB_ENGINE = os.environ.get('DB_ENGINE', 'mysql').strip().lower()
DB_NAME = os.environ.get('DB_NAME', 'sijihad_db')
DB_USER = os.environ.get('DB_USER', 'root')
DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
DB_PORT = os.environ.get('DB_PORT', '3306')

if DATABASE_URL:
    db_config = dj_database_url.config(
        default=DATABASE_URL,
        conn_max_age=0 if IS_VERCEL else 600,
        ssl_require=True,
    )
    if 'postgresql' in db_config.get('ENGINE', '') or 'postgis' in db_config.get('ENGINE', ''):
        opts = dict(db_config.get('OPTIONS') or {})
        db_host = db_config.get('HOST', '') or ''
        # Set PostgreSQL search_path to schema sijihad_db with public fallback
        # (omit startup -c option on PgBouncer -pooler endpoints)
        if '-pooler' not in db_host:
            existing_pg_opts = (opts.get('options') or '').strip()
            if 'search_path' not in existing_pg_opts:
                pg_schema_opt = '-c search_path=sijihad_db,public'
                opts['options'] = f"{existing_pg_opts} {pg_schema_opt}".strip()
        db_config['OPTIONS'] = opts
    DATABASES = {'default': db_config}
elif IS_VERCEL or not DEBUG:
    raise ImproperlyConfigured(
        "Konfigurasi database production tidak lengkap: environment variable DATABASE_URL "
        "(Neon PostgreSQL) belum diatur. Atur DATABASE_URL pada Vercel Settings -> Environment Variables "
        "dengan connection string Neon PostgreSQL (?sslmode=require)."
    )
elif DB_ENGINE == 'mysql':
    mysql_options = {
        'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        'charset': 'utf8mb4',
    }
    ssl_opts = _build_mysql_ssl_options()
    if ssl_opts:
        mysql_options['ssl'] = ssl_opts

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': DB_NAME,
            'USER': DB_USER,
            'PASSWORD': DB_PASSWORD,
            'HOST': DB_HOST,
            'PORT': DB_PORT,
            'OPTIONS': mysql_options,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 6,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization & Timezone
LANGUAGE_CODE = 'id'
TIME_ZONE = os.environ.get('TIME_ZONE', 'Asia/Jakarta')
USE_I18N = True
USE_TZ = True

# Static & Media Files Configuration (Django 6.1 STORAGES + WhiteNoise)
STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(tempfile.gettempdir(), 'media') if IS_VERCEL else os.path.join(BASE_DIR, 'media')

WHITENOISE_MANIFEST_STRICT = False
WHITENOISE_USE_FINDERS = True

# Storage Backends (Django 6.1+)
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# Auth Redirects & Custom Error View
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard_redirect'
LOGOUT_REDIRECT_URL = 'landing_home'
CSRF_FAILURE_VIEW = 'apps.landing.views.csrf_failure_view'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Pesantren Identity Constants
PESANTREN_NAME = os.environ.get('PESANTREN_NAME', 'Pondok Pesantren Al-Hikmah 2 Brebes')
SYSTEM_NAME = os.environ.get('SYSTEM_NAME', 'SI JIHAD')
SYSTEM_TAGLINE = os.environ.get('SYSTEM_TAGLINE', 'Mengintegrasikan Presensi, Administrasi, dan Monitoring Santri')
