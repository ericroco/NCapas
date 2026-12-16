from django.urls import URLPattern, path

from . import api
from .services import (
    ArbitroService,
    AsignacionArbitroService,
    CategoriaService,
    DeporteService,
    EquipoService,
    EventoService,
    InscripcionEquipoService,
    InscripcionService,
    ParticipanteService,
    SedeService,
)


def rutas_servicio(
    nombre: str, servicio: type, campos: tuple[str, ...], filtros: tuple[str, ...] = ()
) -> list[URLPattern]:
    configuracion = {"servicio": servicio, "campos": campos, "filtros": filtros}
    return [
        path(f"api/{nombre}/", api.ColeccionServicioView.as_view(**configuracion), name=f"{nombre}-coleccion"),
        path(f"api/{nombre}/<int:pk>/", api.ElementoServicioView.as_view(**configuracion), name=f"{nombre}-elemento"),
    ]


urlpatterns = [
    path("api/salud/", api.salud, name="salud"),
    path("api/eventos/proximos/", api.EventosProximosView.as_view(), name="eventos-proximos"),
    path("api/eventos/abiertos/", api.EventosAbiertosView.as_view(), name="eventos-abiertos"),
    *rutas_servicio("deportes", DeporteService, ("nombre", "descripcion")),
    *rutas_servicio("participantes", ParticipanteService, ("nombre", "apellido", "email", "telefono")),
    *rutas_servicio("sedes", SedeService, ("nombre", "direccion", "ciudad", "capacidad")),
    *rutas_servicio(
        "eventos",
        EventoService,
        ("nombre", "deporte_id", "fecha", "sede_id", "descripcion", "cupo_maximo"),
        ("deporte", "sede"),
    ),
    *rutas_servicio(
        "inscripciones",
        InscripcionService,
        ("evento_id", "participante_id", "numero_inscripcion"),
        ("evento", "participante"),
    ),
    *rutas_servicio(
        "categorias",
        CategoriaService,
        ("evento_id", "nombre", "descripcion", "cupo_maximo"),
        ("evento",),
    ),
    *rutas_servicio("equipos", EquipoService, ("nombre", "deporte_id", "ciudad", "fecha_fundacion"), ("deporte",)),
    *rutas_servicio(
        "arbitros", ArbitroService, ("nombre", "apellido", "documento", "deporte_id", "nivel"), ("deporte",)
    ),
    *rutas_servicio("asignaciones-arbitros", AsignacionArbitroService, ("evento_id", "arbitro_id"), ("evento", "arbitro")),
    *rutas_servicio(
        "inscripciones-equipos",
        InscripcionEquipoService,
        ("evento_id", "equipo_id", "categoria_id", "numero_inscripcion"),
        ("evento", "equipo", "categoria"),
    ),
]
