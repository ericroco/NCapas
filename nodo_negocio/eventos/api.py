import json
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET

from .comunicacion import NodoNoDisponible, convertir_fechas
from .repositorios_remotos import estado_capa_datos
from .services import EventoService


class CuerpoInvalido(Exception):
    pass


def respuesta_error(mensaje: str, estado: int) -> JsonResponse:
    return JsonResponse({"error": mensaje}, status=estado)


def leer_cuerpo(request: HttpRequest, campos: tuple[str, ...]) -> dict[str, Any]:
    try:
        cuerpo = json.loads(request.body or b"{}")
    except ValueError as error:
        raise CuerpoInvalido("El cuerpo de la petición no es JSON válido") from error
    if not isinstance(cuerpo, dict):
        raise CuerpoInvalido("El cuerpo de la petición debe ser un objeto JSON")
    return convertir_fechas({campo: cuerpo.get(campo) for campo in campos})


@method_decorator(csrf_exempt, name="dispatch")
class ServicioApiView(View):
    servicio: Any = None
    campos: tuple[str, ...] = ()
    filtros: tuple[str, ...] = ()

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        try:
            return super().dispatch(request, *args, **kwargs)
        except CuerpoInvalido as error:
            return respuesta_error(str(error), 400)
        except ValidationError as error:
            return respuesta_error(" ".join(error.messages), 400)
        except NodoNoDisponible as error:
            return respuesta_error(str(error), 503)


class ColeccionServicioView(ServicioApiView):
    def get(self, request: HttpRequest) -> JsonResponse:
        criterios = {filtro: request.GET[filtro] for filtro in self.filtros if filtro in request.GET}
        return JsonResponse(self.servicio.obtener_todos(**criterios), safe=False)

    def post(self, request: HttpRequest) -> JsonResponse:
        return JsonResponse(self.servicio.crear(**leer_cuerpo(request, self.campos)), status=201)


class ElementoServicioView(ServicioApiView):
    def get(self, request: HttpRequest, pk: int) -> JsonResponse:
        objeto = self.servicio.obtener_por_id(pk)
        if objeto is None:
            return respuesta_error(f"No existe el registro {pk}", 404)
        return JsonResponse(objeto)

    def put(self, request: HttpRequest, pk: int) -> JsonResponse:
        if not hasattr(self.servicio, "actualizar"):
            return respuesta_error("Este recurso no se puede modificar", 405)
        return JsonResponse(self.servicio.actualizar(pk, **leer_cuerpo(request, self.campos)))

    def delete(self, request: HttpRequest, pk: int) -> HttpResponse:
        self.servicio.eliminar(pk)
        return HttpResponse(status=204)


class EventosProximosView(ServicioApiView):
    def get(self, request: HttpRequest) -> JsonResponse:
        return JsonResponse(EventoService.obtener_proximos(), safe=False)


class EventosAbiertosView(ServicioApiView):
    def get(self, request: HttpRequest) -> JsonResponse:
        return JsonResponse(EventoService.obtener_abiertos_a_inscripcion(), safe=False)


@require_GET
def salud(request: HttpRequest) -> JsonResponse:
    return JsonResponse(
        {
            "nodo": settings.NOMBRE_NODO,
            "responsable": settings.RESPONSABLE_NODO,
            "estado": "ok",
            "capa_datos": estado_capa_datos(),
        }
    )
