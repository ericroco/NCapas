from typing import Any, Optional

from django.conf import settings
from django.utils import timezone

from .comunicacion import ClienteHttp, NodoNoDisponible

Registro = dict[str, Any]


def cliente_datos() -> ClienteHttp:
    return ClienteHttp(settings.URL_NODO_DATOS, "Capa de Datos", settings.TIEMPO_ESPERA_SEGUNDOS)


def estado_capa_datos() -> Registro:
    try:
        estado = cliente_datos().obtener("/api/salud/") or {}
    except NodoNoDisponible as error:
        estado = {"nodo": "Capa de Datos", "estado": "caído", "error": str(error)}
    return {**estado, "url": settings.URL_NODO_DATOS}


class RepositorioRemoto:
    recurso: str = ""

    @classmethod
    def ruta(cls, objeto_id: Optional[int] = None) -> str:
        if objeto_id is None:
            return f"/api/{cls.recurso}/"
        return f"/api/{cls.recurso}/{objeto_id}/"

    @classmethod
    def get_all(cls, **filtros: Any) -> list[Registro]:
        return cliente_datos().obtener(cls.ruta(), filtros) or []

    @classmethod
    def get_by_id(cls, objeto_id: int) -> Optional[Registro]:
        return cliente_datos().obtener(cls.ruta(objeto_id))

    @classmethod
    def get_first(cls, **filtros: Any) -> Optional[Registro]:
        encontrados = cls.get_all(**filtros)
        return encontrados[0] if encontrados else None

    @classmethod
    def create(cls, **datos: Any) -> Registro:
        return cliente_datos().crear(cls.ruta(), datos)

    @classmethod
    def update(cls, objeto: Registro, **cambios: Any) -> Registro:
        return cliente_datos().modificar(cls.ruta(objeto["id"]), cambios)

    @classmethod
    def delete(cls, objeto_id: int) -> bool:
        return cliente_datos().eliminar(cls.ruta(objeto_id))


class DeporteRepository(RepositorioRemoto):
    recurso = "deportes"

    @classmethod
    def get_by_nombre(cls, nombre: str) -> Optional[Registro]:
        return cls.get_first(nombre=nombre)


class ParticipanteRepository(RepositorioRemoto):
    recurso = "participantes"

    @classmethod
    def get_by_email(cls, email: str) -> Optional[Registro]:
        return cls.get_first(email=email)


class SedeRepository(RepositorioRemoto):
    recurso = "sedes"

    @classmethod
    def get_by_nombre(cls, nombre: str) -> Optional[Registro]:
        return cls.get_first(nombre=nombre)


class EventoRepository(RepositorioRemoto):
    recurso = "eventos"

    @classmethod
    def get_by_deporte(cls, deporte_id: int) -> list[Registro]:
        return cls.get_all(deporte=deporte_id)

    @classmethod
    def get_by_sede(cls, sede_id: int) -> list[Registro]:
        return cls.get_all(sede=sede_id)

    @classmethod
    def get_futuros(cls) -> list[Registro]:
        return cls.get_all(desde=timezone.now().isoformat())


class InscripcionRepository(RepositorioRemoto):
    recurso = "inscripciones"

    @classmethod
    def get_by_evento(cls, evento_id: int) -> list[Registro]:
        return cls.get_all(evento=evento_id)

    @classmethod
    def get_by_participante(cls, participante_id: int) -> list[Registro]:
        return cls.get_all(participante=participante_id)


class CategoriaRepository(RepositorioRemoto):
    recurso = "categorias"

    @classmethod
    def get_by_evento(cls, evento_id: int) -> list[Registro]:
        return cls.get_all(evento=evento_id)


class EquipoRepository(RepositorioRemoto):
    recurso = "equipos"

    @classmethod
    def get_by_nombre(cls, nombre: str) -> Optional[Registro]:
        return cls.get_first(nombre=nombre)

    @classmethod
    def get_by_deporte(cls, deporte_id: int) -> list[Registro]:
        return cls.get_all(deporte=deporte_id)


class ArbitroRepository(RepositorioRemoto):
    recurso = "arbitros"

    @classmethod
    def get_by_documento(cls, documento: str) -> Optional[Registro]:
        return cls.get_first(documento=documento)

    @classmethod
    def get_by_deporte(cls, deporte_id: int) -> list[Registro]:
        return cls.get_all(deporte=deporte_id)


class AsignacionArbitroRepository(RepositorioRemoto):
    recurso = "asignaciones-arbitros"

    @classmethod
    def get_by_evento(cls, evento_id: int) -> list[Registro]:
        return cls.get_all(evento=evento_id)

    @classmethod
    def get_by_arbitro(cls, arbitro_id: int) -> list[Registro]:
        return cls.get_all(arbitro=arbitro_id)


class InscripcionEquipoRepository(RepositorioRemoto):
    recurso = "inscripciones-equipos"

    @classmethod
    def get_by_evento(cls, evento_id: int) -> list[Registro]:
        return cls.get_all(evento=evento_id)

    @classmethod
    def get_by_equipo(cls, equipo_id: int) -> list[Registro]:
        return cls.get_all(equipo=equipo_id)

    @classmethod
    def get_by_categoria(cls, categoria_id: int) -> list[Registro]:
        return cls.get_all(categoria=categoria_id)
