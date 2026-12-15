import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("SECRET_KEY") or get_random_secret_key()
DEBUG = os.environ.get("DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "*").split(",")

NOMBRE_NODO = "Capa de Lógica de Negocio"
RESPONSABLE_NODO = os.environ.get("RESPONSABLE_NODO", "")
URL_NODO_DATOS = os.environ.get("URL_NODO_DATOS", "http://localhost:8002")
TIEMPO_ESPERA_SEGUNDOS = float(os.environ.get("TIEMPO_ESPERA_SEGUNDOS", "5"))

INSTALLED_APPS = ["eventos"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "eventos_deportivos.urls"
TEMPLATES = []
WSGI_APPLICATION = "eventos_deportivos.wsgi.application"
DATABASES = {}

LANGUAGE_CODE = "es-es"
TIME_ZONE = "America/Guayaquil"
USE_I18N = True
USE_TZ = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "loggers": {"eventos": {"handlers": ["consola"], "level": "INFO"}},
}
