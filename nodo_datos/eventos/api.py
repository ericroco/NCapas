import json
import logging
from typing import Any, Callable, Optional

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DatabaseError, DataError, IntegrityError, connection, transaction
from django.db.models import Model, ProtectedError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)

MENSAJE_OPERACION_RECHAZADA = (
    "La capa de datos rechazó la operación: el registro está duplicado, "
    "tiene datos relacionados o contiene valores inválidos"
)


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
    return {campo: cuerpo[campo] for campo in campos if campo in cuerpo}


@method_decorator(csrf_exempt, name="dispatch")
class RecursoApiView(View):
    repositorio: Any = None
    serializador: Optional[Callable[[Model], dict[str, Any]]] = None
    campos: tuple[str, ...] = ()
    filtros: dict[str, str] = {}

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        try:
            return super().dispatch(request, *args, **kwargs)
        except CuerpoInvalido as error:
            return respuesta_error(str(error), 400)
        except (DataError, IntegrityError, ProtectedError, ValidationError, ValueError) as error:
            logger.warning("Operación rechazada en %s %s: %s", request.method, request.path, error)
            return respuesta_error(MENSAJE_OPERACION_RECHAZADA, 400)
        except DatabaseError as error:
            logger.error("Base de datos no disponible en %s %s: %s", request.method, request.path, error)
            return respuesta_error("La base de datos de la capa de datos no está disponible", 503)

    def respuesta_objeto(self, objeto_id: int, estado: int = 200) -> JsonResponse:
        return JsonResponse(self.serializador(self.repositorio.get_by_id(objeto_id)), status=estado)


class ColeccionApiView(RecursoApiView):
    def get(self, request: HttpRequest) -> JsonResponse:
        criterios = {
            consulta: request.GET[parametro]
            for parametro, consulta in self.filtros.items()
            if parametro in request.GET
        }
        objetos = self.repositorio.get_all(**criterios)
        return JsonResponse([self.serializador(objeto) for objeto in objetos], safe=False)

    def post(self, request: HttpRequest) -> JsonResponse:
        datos = leer_cuerpo(request, self.campos)
        with transaction.atomic():
            objeto = self.repositorio.create(**datos)
        return self.respuesta_objeto(objeto.pk, estado=201)


class ElementoApiView(RecursoApiView):
    def get(self, request: HttpRequest, pk: int) -> JsonResponse:
        objeto = self.repositorio.get_by_id(pk)
        if objeto is None:
            return respuesta_error(f"No existe el registro {pk}", 404)
        return JsonResponse(self.serializador(objeto))

    def patch(self, request: HttpRequest, pk: int) -> JsonResponse:
        objeto = self.repositorio.get_by_id(pk)
        if objeto is None:
            return respuesta_error(f"No existe el registro {pk}", 404)
        datos = leer_cuerpo(request, self.campos)
        with transaction.atomic():
            self.repositorio.update(objeto, **datos)
        return self.respuesta_objeto(pk)

    def delete(self, request: HttpRequest, pk: int) -> HttpResponse:
        with transaction.atomic():
            eliminado = self.repositorio.delete(pk)
        if not eliminado:
            return respuesta_error(f"No existe el registro {pk}", 404)
        return HttpResponse(status=204)


@require_GET
def salud(request: HttpRequest) -> JsonResponse:
    try:
        connection.ensure_connection()
        estado_base_datos = "ok"
    except DatabaseError as error:
        logger.error("Sin conexión con la base de datos: %s", error)
        estado_base_datos = "sin conexión"
    return JsonResponse(
        {
            "nodo": settings.NOMBRE_NODO,
            "responsable": settings.RESPONSABLE_NODO,
            "estado": "ok" if estado_base_datos == "ok" else "degradado",
            "base_de_datos": {"motor": connection.vendor, "estado": estado_base_datos},
        }
    )
