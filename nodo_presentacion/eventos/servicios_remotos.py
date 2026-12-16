from typing import Any, Optional

from django.conf import settings

from .comunicacion import ClienteHttp, NodoNoDisponible

Registro = dict[str, Any]


def cliente_negocio() -> ClienteHttp:
    return ClienteHttp(settings.URL_NODO_NEGOCIO, "Capa de Lógica de Negocio", settings.TIEMPO_ESPERA_SEGUNDOS)


def estado_capa_negocio() -> Registro:
    try:
        estado = cliente_negocio().obtener("/api/salud/") or {}
    except NodoNoDisponible as error:
        estado = {"nodo": "Capa de Lógica de Negocio", "estado": "caído", "error": str(error)}
    return {**estado, "url": settings.URL_NODO_NEGOCIO}


class ServicioRemoto:
    recurso: str = ""

    @classmethod
    def ruta(cls, objeto_id: Optional[int] = None) -> str:
        if objeto_id is None:
            return f"/api/{cls.recurso}/"
        return f"/api/{cls.recurso}/{objeto_id}/"

    @classmethod
    def obtener_todos(cls, **filtros: Any) -> list[Registro]:
        return cliente_negocio().obtener(cls.ruta(), filtros) or []

    @classmethod
    def obtener_por_id(cls, objeto_id: int) -> Optional[Registro]:
        return cliente_negocio().obtener(cls.ruta(objeto_id))

    @classmethod
    def crear(cls, **datos: Any) -> Registro:
        return cliente_negocio().crear(cls.ruta(), datos)

    @classmethod
    def actualizar(cls, objeto_id: int, **datos: Any) -> Registro:
        return cliente_negocio().reemplazar(cls.ruta(objeto_id), datos)

    @classmethod
    def eliminar(cls, objeto_id: int) -> bool:
        return cliente_negocio().eliminar(cls.ruta(objeto_id))


class DeporteService(ServicioRemoto):
    recurso = "deportes"


class ParticipanteService(ServicioRemoto):
    recurso = "participantes"


class SedeService(ServicioRemoto):
    recurso = "sedes"


class EventoService(ServicioRemoto):
    recurso = "eventos"

    @classmethod
    def obtener_por_deporte(cls, deporte_id: int) -> list[Registro]:
        return cls.obtener_todos(deporte=deporte_id)

    @classmethod
    def obtener_por_sede(cls, sede_id: int) -> list[Registro]:
        return cls.obtener_todos(sede=sede_id)

    @classmethod
    def obtener_proximos(cls) -> list[Registro]:
        return cliente_negocio().obtener("/api/eventos/proximos/") or []

    @classmethod
    def obtener_abiertos_a_inscripcion(cls) -> list[Registro]:
        return cliente_negocio().obtener("/api/eventos/abiertos/") or []


class InscripcionService(ServicioRemoto):
    recurso = "inscripciones"

    @classmethod
    def obtener_por_evento(cls, evento_id: int) -> list[Registro]:
        return cls.obtener_todos(evento=evento_id)

    @classmethod
    def obtener_por_participante(cls, participante_id: int) -> list[Registro]:
        return cls.obtener_todos(participante=participante_id)


class CategoriaService(ServicioRemoto):
    recurso = "categorias"

    @classmethod
    def obtener_por_evento(cls, evento_id: int) -> list[Registro]:
        return cls.obtener_todos(evento=evento_id)


class EquipoService(ServicioRemoto):
    recurso = "equipos"

    @classmethod
    def obtener_por_deporte(cls, deporte_id: int) -> list[Registro]:
        return cls.obtener_todos(deporte=deporte_id)


class ArbitroService(ServicioRemoto):
    recurso = "arbitros"


class AsignacionArbitroService(ServicioRemoto):
    recurso = "asignaciones-arbitros"

    @classmethod
    def obtener_por_evento(cls, evento_id: int) -> list[Registro]:
        return cls.obtener_todos(evento=evento_id)

    @classmethod
    def obtener_por_arbitro(cls, arbitro_id: int) -> list[Registro]:
        return cls.obtener_todos(arbitro=arbitro_id)


class InscripcionEquipoService(ServicioRemoto):
    recurso = "inscripciones-equipos"

    @classmethod
    def obtener_por_evento(cls, evento_id: int) -> list[Registro]:
        return cls.obtener_todos(evento=evento_id)

    @classmethod
    def obtener_por_equipo(cls, equipo_id: int) -> list[Registro]:
        return cls.obtener_todos(equipo=equipo_id)
