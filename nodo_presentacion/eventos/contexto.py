from typing import Any

from django.conf import settings
from django.http import HttpRequest


def nodo_actual(request: HttpRequest) -> dict[str, Any]:
    return {"nodo_actual": {"nombre": settings.NOMBRE_NODO, "responsable": settings.RESPONSABLE_NODO}}
