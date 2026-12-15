from typing import Callable, Optional

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from .comunicacion import NodoNoDisponible


class NodoNoDisponibleMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        return self.get_response(request)

    def process_exception(self, request: HttpRequest, exception: Exception) -> Optional[HttpResponse]:
        if not isinstance(exception, NodoNoDisponible):
            return None
        return render(request, "eventos/nodo_no_disponible.html", {"error": str(exception)}, status=503)
