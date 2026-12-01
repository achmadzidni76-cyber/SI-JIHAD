"""
Django settings for SI JIHAD (Pondok Pesantren Al-Hikmah 2 Brebes)
Optimized for Local Development & Render Production Deployment
"""
import os
from pathlib import Path
from dotenv import load_dotenv
import dj_database_url

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env if it exists
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Secret Key & Debug
DEBUG = os.environ.get("DEBUG", "False") == "True"
SECRET_KEY = os.environ.get("SECRET_KEY", "development-only-key-sijihad-alhikmah2-2026")

ALLOWED_HOSTS = [
    ".onrender.com",
    "localhost",
    "127.0.0.1",
] + [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]

CSRF_TRUSTED_ORIGINS = [
    "https://*.onrender.com",
    "http://127.0.0.1",
    "http://localhost",
] + [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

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

# Database Configuration:
# 1. If DATABASE_URL is set (Render PostgreSQL), use dj_database_url
# 2. Otherwise check DB_ENGINE for local MySQL (XAMPP) or SQLite fallback
DATABASE_URL = os.environ.get('DATABASE_URL')
if DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=600,
            ssl_require=True if ('postgres' in DATABASE_URL or 'render' in DATABASE_URL) else False,
        )
    }
else:
    DB_ENGINE = os.getenv('DB_ENGINE', 'mysql')
    DB_NAME = os.getenv('DB_NAME', 'sijihad_db')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_HOST = os.getenv('DB_HOST', '127.0.0.1')
    DB_PORT = os.getenv('DB_PORT', '3306')

    if DB_ENGINE == 'mysql':
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': DB_NAME,
                'USER': DB_USER,
                'PASSWORD': DB_PASSWORD,
                'HOST': DB_HOST,
                'PORT': DB_PORT,
                'OPTIONS': {
                    'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
                    'charset': 'utf8mb4',
                }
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
TIME_ZONE = os.getenv('TIME_ZONE', 'Asia/Jakarta')
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# WhiteNoise Static Storage
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
WHITENOISE_MANIFEST_STRICT = False

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Auth Redirects
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard_redirect'
LOGOUT_REDIRECT_URL = 'landing_home'
CSRF_FAILURE_VIEW = 'apps.landing.views.csrf_failure_view'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Pesantren Identity Constants
PESANTREN_NAME = os.getenv('PESANTREN_NAME', 'Pondok Pesantren Al-Hikmah 2 Brebes')
SYSTEM_NAME = os.getenv('SYSTEM_NAME', 'SI JIHAD')
SYSTEM_TAGLINE = os.getenv('SYSTEM_TAGLINE', 'Mengintegrasikan Presensi, Administrasi, dan Monitoring Santri')
