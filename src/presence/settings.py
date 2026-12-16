"""
Django settings for presence project.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/5.2/ref/settings/
"""

# Build paths inside the project like this: BASE_DIR / "subdir"
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from hlcs.gates import HpccExternal, HpccInternal

BASE_DIR = Path(__file__).resolve().parent.parent


# Configurazione da variabili d'ambiente, con default sicuri per la produzione.
# In sviluppo basta DEBUG=1: usa una chiave fissa e accetta solo localhost.
# https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/


def _env_list(name, default=""):
    return [x.strip() for x in os.environ.get(name, default).split(",") if x.strip()]


DEBUG = os.environ.get("DEBUG") == "1"

SECRET_KEY = os.environ.get("SECRET_KEY") or ("dev-insecure-key" if DEBUG else "")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY mancante: impostala o usa DEBUG=1 in sviluppo"
    )

# es. ALLOWED_HOSTS=presence.example.org,10.87.1.4
ALLOWED_HOSTS = _env_list("ALLOWED_HOSTS")

# Rete e hardware della sede; i default sono quelli attuali di HLCS.
# Proxy da scartare dall'X-Forwarded-For per trovare il client reale:
#   10.87.1.1 = gateway, 10.87.1.4 = moria (proxy davanti al backend).
# Non lasciarla vuota: il gateway verrebbe preso per il client e, essendo
# nella LAN, chiunque risulterebbe "locale".
TRUSTED_PROXIES = _env_list("TRUSTED_PROXIES", "10.87.1.1,10.87.1.4")
# IP da cui si puo' aprire la porta interna
IP_PATTERN = os.environ.get("IP_PATTERN", r"^10\.87\.1\.\d{1,3}$")
# UART sui GPIO del Raspberry; /dev/ttyUSB0 con l'adattatore USB
MODEM_PORT = os.environ.get("MODEM_PORT", "/dev/serial0")


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "compressor",
    "rest_framework",
    "gatecontrol",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    )
}

ROOT_URLCONF = "presence.urls"

WSGI_APPLICATION = "presence.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

# MySQL se c'e' DB_NAME (serve l'extra prod, mysqlclient), altrimenti SQLite
if os.environ.get("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ["DB_NAME"],
            "USER": os.environ.get("DB_USER", ""),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", ""),
            "PORT": os.environ.get("DB_PORT", ""),
            "ATOMIC_REQUESTS": True,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
            "ATOMIC_REQUESTS": True,
        }
    }

# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = "it-it"

TIME_ZONE = "Europe/Rome"

USE_I18N = True

# il db di produzione contiene datetime in ora locale
# (Europe/Rome) e l'app è mono-timezone; passare a True richiede una
# migrazione delle date già presenti
USE_TZ = False

# di default ora viene settato 'BigAutoField' (64 bit) però si deve cambiare pure nel db
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"


# Autenticazione
# https://docs.djangoproject.com/en/5.2/ref/settings/#login-redirect-url

# senza questi Django redirige al default /accounts/profile/ (non routato → 404)
# e il logout renderizza il template logged_out dell'admin
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = "/static/"

STATICFILES_DIRS = [BASE_DIR / "static"]

# destinazione di collectstatic in produzione (non è la sorgente static/)
STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
    "compressor.finders.CompressorFinder",
]

# minifica/bundla i blocchi {% compress %} dei template al momento del
# deploy; in dev (DEBUG=True) COMPRESS_ENABLED resta a False di default e
# i blocchi passano invariati. In produzione va lanciato "manage.py compress"
# dopo "collectstatic".
COMPRESS_OFFLINE = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "file": {
            "level": "DEBUG",
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "presence.log",
            "formatter": "verbose",
        },
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s %(thread)d %(message)s"
        },
        "simple": {"format": "%(levelname)s %(message)s"},
    },
    "loggers": {
        "gatecontrol": {
            "handlers": ["file", "console"],
            "level": "DEBUG",
            "propagate": True,
        },
        "hlcs": {
            "handlers": ["file", "console"],
            "level": "DEBUG",
            "propagate": True,
        },
    },
}


GATES = {
    "internal": HpccInternal(),
    "external": HpccExternal(),
}
