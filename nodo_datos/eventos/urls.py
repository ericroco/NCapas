from typing import Any, Callable, Optional

from django.urls import URLPattern, path

from . import api
from .repositories import (
    ArbitroRepository,
    AsignacionArbitroRepository,
    CategoriaRepository,
    DeporteRepository,
    EquipoRepository,
    EventoRepository,
    InscripcionEquipoRepository,
    InscripcionRepository,
    ParticipanteRepository,
    SedeRepository,
)
from .serializers import (
    serializar_arbitro,
    serializar_asignacion_arbitro,
    serializar_categoria,
    serializar_deporte,
    serializar_equipo,
    serializar_evento,
    serializar_inscripcion,
    serializar_inscripcion_equipo,
    serializar_participante,
    serializar_sede,
)


def rutas_recurso(
    nombre: str,
    repositorio: type,
    serializador: Callable[[Any], dict[str, Any]],
    campos: tuple[str, ...],
    filtros: Optional[dict[str, str]] = None,
) -> list[URLPattern]:
    configuracion = {
        "repositorio": repositorio,
        "serializador": serializador,
        "campos": campos,
        "filtros": filtros or {},
    }
    return [
        path(f"api/{nombre}/", api.ColeccionApiView.as_view(**configuracion), name=f"{nombre}-coleccion"),
        path(f"api/{nombre}/<int:pk>/", api.ElementoApiView.as_view(**configuracion), name=f"{nombre}-elemento"),
    ]


urlpatterns = [
    path("api/salud/", api.salud, name="salud"),
    *rutas_recurso(
        "deportes",
        DeporteRepository,
        serializar_deporte,
        ("nombre", "descripcion"),
        {"nombre": "nombre__iexact"},
    ),
    *rutas_recurso(
        "participantes",
        ParticipanteRepository,
        serializar_participante,
        ("nombre", "apellido", "email", "telefono"),
        {"email": "email__iexact"},
    ),
    *rutas_recurso(
        "sedes",
        SedeRepository,
        serializar_sede,
        ("nombre", "direccion", "ciudad", "capacidad"),
        {"nombre": "nombre__iexact"},
    ),
    *rutas_recurso(
        "eventos",
        EventoRepository,
        serializar_evento,
        ("nombre", "deporte_id", "fecha", "sede_id", "descripcion", "cupo_maximo"),
        {"deporte": "deporte_id", "sede": "sede_id", "desde": "fecha__gte"},
    ),
    *rutas_recurso(
        "inscripciones",
        InscripcionRepository,
        serializar_inscripcion,
        ("evento_id", "participante_id", "numero_inscripcion"),
        {"evento": "evento_id", "participante": "participante_id"},
    ),
    *rutas_recurso(
        "categorias",
        CategoriaRepository,
        serializar_categoria,
        ("evento_id", "nombre", "descripcion", "cupo_maximo"),
        {"evento": "evento_id", "nombre": "nombre__iexact"},
    ),
    *rutas_recurso(
        "equipos",
        EquipoRepository,
        serializar_equipo,
        ("nombre", "deporte_id", "ciudad", "fecha_fundacion"),
        {"nombre": "nombre__iexact", "deporte": "deporte_id"},
    ),
    *rutas_recurso(
        "arbitros",
        ArbitroRepository,
        serializar_arbitro,
        ("nombre", "apellido", "documento", "deporte_id", "nivel"),
        {"documento": "documento__iexact", "deporte": "deporte_id"},
    ),
    *rutas_recurso(
        "asignaciones-arbitros",
        AsignacionArbitroRepository,
        serializar_asignacion_arbitro,
        ("evento_id", "arbitro_id"),
        {"evento": "evento_id", "arbitro": "arbitro_id"},
    ),
    *rutas_recurso(
        "inscripciones-equipos",
        InscripcionEquipoRepository,
        serializar_inscripcion_equipo,
        ("evento_id", "equipo_id", "categoria_id", "numero_inscripcion"),
        {"evento": "evento_id", "equipo": "equipo_id", "categoria": "categoria_id"},
    ),
]
