from django.urls import path

from . import views

app_name = "eventos"

urlpatterns = [
    path("", views.home, name="home"),
    path("nodos/", views.nodos, name="nodos"),
    path("deportes/", views.DeporteListView.as_view(), name="lista_deportes"),
    path("deportes/crear/", views.DeporteCreateView.as_view(), name="crear_deporte"),
    path("deportes/<int:pk>/", views.DeporteDetailView.as_view(), name="detalle_deporte"),
    path("deportes/<int:pk>/editar/", views.DeporteUpdateView.as_view(), name="editar_deporte"),
    path("deportes/<int:pk>/eliminar/", views.DeporteDeleteView.as_view(), name="eliminar_deporte"),
    path("participantes/", views.ParticipanteListView.as_view(), name="lista_participantes"),
    path("participantes/crear/", views.ParticipanteCreateView.as_view(), name="crear_participante"),
    path("participantes/<int:pk>/", views.ParticipanteDetailView.as_view(), name="detalle_participante"),
    path("participantes/<int:pk>/editar/", views.ParticipanteUpdateView.as_view(), name="editar_participante"),
    path("participantes/<int:pk>/eliminar/", views.ParticipanteDeleteView.as_view(), name="eliminar_participante"),
    path("sedes/", views.SedeListView.as_view(), name="lista_sedes"),
    path("sedes/crear/", views.SedeCreateView.as_view(), name="crear_sede"),
    path("sedes/<int:pk>/", views.SedeDetailView.as_view(), name="detalle_sede"),
    path("sedes/<int:pk>/editar/", views.SedeUpdateView.as_view(), name="editar_sede"),
    path("sedes/<int:pk>/eliminar/", views.SedeDeleteView.as_view(), name="eliminar_sede"),
    path("eventos/", views.EventoListView.as_view(), name="lista_eventos"),
    path("eventos/crear/", views.EventoCreateView.as_view(), name="crear_evento"),
    path("eventos/<int:pk>/", views.EventoDetailView.as_view(), name="detalle_evento"),
    path("eventos/<int:pk>/editar/", views.EventoUpdateView.as_view(), name="editar_evento"),
    path("eventos/<int:pk>/eliminar/", views.EventoDeleteView.as_view(), name="eliminar_evento"),
    path(
        "eventos/<int:evento_pk>/categorias/crear/", views.CategoriaCreateView.as_view(), name="crear_categoria"
    ),
    path(
        "eventos/<int:evento_pk>/categorias/<int:pk>/editar/",
        views.CategoriaUpdateView.as_view(),
        name="editar_categoria",
    ),
    path(
        "eventos/<int:evento_pk>/categorias/<int:pk>/eliminar/",
        views.CategoriaDeleteView.as_view(),
        name="eliminar_categoria",
    ),
    path("eventos/<int:pk>/inscribir/", views.InscribirEnEventoView.as_view(), name="inscribir_en_evento"),
    path("inscripciones/", views.InscripcionListView.as_view(), name="lista_inscripciones"),
    path("inscripciones/crear/", views.InscripcionCreateView.as_view(), name="crear_inscripcion"),
    path("inscripciones/<int:pk>/anular/", views.AnularInscripcionView.as_view(), name="anular_inscripcion"),
    path(
        "eventos/<int:pk>/inscribir-equipo/",
        views.InscribirEquipoEnEventoView.as_view(),
        name="inscribir_equipo_en_evento",
    ),
    path(
        "inscripciones-equipos/<int:pk>/anular/",
        views.AnularInscripcionEquipoView.as_view(),
        name="anular_inscripcion_equipo",
    ),
    path("equipos/", views.EquipoListView.as_view(), name="lista_equipos"),
    path("equipos/crear/", views.EquipoCreateView.as_view(), name="crear_equipo"),
    path("equipos/<int:pk>/", views.EquipoDetailView.as_view(), name="detalle_equipo"),
    path("equipos/<int:pk>/editar/", views.EquipoUpdateView.as_view(), name="editar_equipo"),
    path("equipos/<int:pk>/eliminar/", views.EquipoDeleteView.as_view(), name="eliminar_equipo"),
    path("arbitros/", views.ArbitroListView.as_view(), name="lista_arbitros"),
    path("arbitros/crear/", views.ArbitroCreateView.as_view(), name="crear_arbitro"),
    path("arbitros/<int:pk>/", views.ArbitroDetailView.as_view(), name="detalle_arbitro"),
    path("arbitros/<int:pk>/editar/", views.ArbitroUpdateView.as_view(), name="editar_arbitro"),
    path("arbitros/<int:pk>/eliminar/", views.ArbitroDeleteView.as_view(), name="eliminar_arbitro"),
    path("arbitros/asignaciones/", views.AsignacionArbitroListView.as_view(), name="lista_asignaciones_arbitros"),
    path("arbitros/asignaciones/crear/", views.AsignacionArbitroCreateView.as_view(), name="crear_asignacion_arbitro"),
    path(
        "arbitros/asignaciones/<int:pk>/anular/",
        views.AnularAsignacionArbitroView.as_view(),
        name="anular_asignacion_arbitro",
    ),
]
