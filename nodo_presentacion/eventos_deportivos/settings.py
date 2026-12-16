import os
from pathlib import Path

from django.contrib.messages import constants as niveles_mensaje
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY") or get_random_secret_key()
DEBUG = os.environ.get("DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "*").split(",")

NOMBRE_NODO = "Capa de Presentación"
RESPONSABLE_NODO = os.environ.get("RESPONSABLE_NODO", "")
URL_NODO_NEGOCIO = os.environ.get("URL_NODO_NEGOCIO", "http://localhost:8001")
TIEMPO_ESPERA_SEGUNDOS = float(os.environ.get("TIEMPO_ESPERA_SEGUNDOS", "10"))

INSTALLED_APPS = [
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "eventos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "eventos.middleware.NodoNoDisponibleMiddleware",
]

ROOT_URLCONF = "eventos_deportivos.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.messages.context_processors.messages",
                "eventos.contexto.nodo_actual",
            ],
        },
    },
]

WSGI_APPLICATION = "eventos_deportivos.wsgi.application"
DATABASES = {}

MESSAGE_STORAGE = "django.contrib.messages.storage.cookie.CookieStorage"
MESSAGE_TAGS = {niveles_mensaje.ERROR: "danger"}

LANGUAGE_CODE = "es-es"
TIME_ZONE = "America/Guayaquil"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "loggers": {"eventos": {"handlers": ["consola"], "level": "INFO"}},
}
