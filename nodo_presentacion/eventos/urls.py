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
]
