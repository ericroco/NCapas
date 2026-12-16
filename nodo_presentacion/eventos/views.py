import logging
from functools import cached_property
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from .forms import (
    ArbitroForm,
    AsignacionArbitroForm,
    CategoriaForm,
    DeporteForm,
    EquipoForm,
    EventoForm,
    InscripcionEnEventoForm,
    InscripcionEquipoEnEventoForm,
    InscripcionForm,
    ParticipanteForm,
    SedeForm,
)
from .comunicacion import NodoNoDisponible
from .servicios_remotos import (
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
    estado_capa_negocio,
)
from .vistas_base import CrearView, DetalleView, EditarView, EliminarView, ListaView, ObjetoMixin, mensaje_de

logger = logging.getLogger(__name__)

DESTINOS_DESPUES_DE_ANULAR = {
    "evento": ("eventos:detalle_evento", "evento_id"),
    "participante": ("eventos:detalle_participante", "participante_id"),
}


class DeporteListView(ListaView):
    template_name = "eventos/lista_deportes.html"
    servicio = DeporteService
    nombre_lista = "deportes"


class DeporteCreateView(CrearView):
    template_name = "eventos/crear_deporte.html"
    form_class = DeporteForm
    servicio = DeporteService
    url_exito = "eventos:lista_deportes"
    mensaje_exito = 'Deporte "{nombre}" creado exitosamente.'


class DeporteDetailView(DetalleView):
    template_name = "eventos/detalle_deporte.html"
    servicio = DeporteService
    nombre_objeto = "deporte"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        eventos = EventoService.obtener_por_deporte(self.objeto["id"])
        return {**super().get_context_data(**kwargs), "eventos": eventos}


class DeporteUpdateView(EditarView):
    template_name = "eventos/crear_deporte.html"
    form_class = DeporteForm
    servicio = DeporteService
    url_exito = "eventos:lista_deportes"
    mensaje_exito = 'Deporte "{nombre}" actualizado exitosamente.'


class DeporteDeleteView(EliminarView):
    template_name = "eventos/eliminar_deporte.html"
    servicio = DeporteService
    nombre_objeto = "deporte"
    url_exito = "eventos:lista_deportes"
    mensaje_exito = "Deporte eliminado exitosamente."


class ParticipanteListView(ListaView):
    template_name = "eventos/lista_participantes.html"
    servicio = ParticipanteService
    nombre_lista = "participantes"


class ParticipanteCreateView(CrearView):
    template_name = "eventos/crear_participante.html"
    form_class = ParticipanteForm
    servicio = ParticipanteService
    url_exito = "eventos:lista_participantes"
    mensaje_exito = 'Participante "{nombre} {apellido}" creado exitosamente.'


class ParticipanteDetailView(DetalleView):
    template_name = "eventos/detalle_participante.html"
    servicio = ParticipanteService
    nombre_objeto = "participante"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        inscripciones = InscripcionService.obtener_por_participante(self.objeto["id"])
        return {**super().get_context_data(**kwargs), "inscripciones": inscripciones}


class ParticipanteUpdateView(EditarView):
    template_name = "eventos/crear_participante.html"
    form_class = ParticipanteForm
    servicio = ParticipanteService
    url_exito = "eventos:lista_participantes"
    mensaje_exito = 'Participante "{nombre} {apellido}" actualizado exitosamente.'


class ParticipanteDeleteView(EliminarView):
    template_name = "eventos/eliminar_participante.html"
    servicio = ParticipanteService
    nombre_objeto = "participante"
    url_exito = "eventos:lista_participantes"
    mensaje_exito = "Participante eliminado exitosamente."


class SedeListView(ListaView):
    template_name = "eventos/lista_sedes.html"
    servicio = SedeService
    nombre_lista = "sedes"


class SedeCreateView(CrearView):
    template_name = "eventos/crear_sede.html"
    form_class = SedeForm
    servicio = SedeService
    url_exito = "eventos:lista_sedes"
    mensaje_exito = 'Sede "{nombre}" creada exitosamente.'


class SedeDetailView(DetalleView):
    template_name = "eventos/detalle_sede.html"
    servicio = SedeService
    nombre_objeto = "sede"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        eventos = EventoService.obtener_por_sede(self.objeto["id"])
        return {**super().get_context_data(**kwargs), "eventos": eventos}


class SedeUpdateView(EditarView):
    template_name = "eventos/crear_sede.html"
    form_class = SedeForm
    servicio = SedeService
    url_exito = "eventos:lista_sedes"
    mensaje_exito = 'Sede "{nombre}" actualizada exitosamente.'


class SedeDeleteView(EliminarView):
    template_name = "eventos/eliminar_sede.html"
    servicio = SedeService
    nombre_objeto = "sede"
    url_exito = "eventos:lista_sedes"
    mensaje_exito = "Sede eliminada exitosamente."


class EventoListView(ListaView):
    template_name = "eventos/lista_eventos.html"
    servicio = EventoService
    nombre_lista = "eventos"


class EventoCreateView(CrearView):
    template_name = "eventos/crear_evento.html"
    form_class = EventoForm
    servicio = EventoService
    url_exito = "eventos:lista_eventos"
    mensaje_exito = 'Evento "{nombre}" creado exitosamente.'


class EventoDetailView(DetalleView):
    template_name = "eventos/detalle_evento.html"
    servicio = EventoService
    nombre_objeto = "evento"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        inscripciones = InscripcionService.obtener_por_evento(self.objeto["id"])
        return {
            **super().get_context_data(**kwargs),
            **self.contexto_categorias(),
            **self.contexto_equipos(),
            "inscripciones": inscripciones,
            "participantes_disponibles": self.participantes_disponibles(inscripciones),
        }

    def contexto_categorias(self) -> dict[str, Any]:
        try:
            return {"categorias": CategoriaService.obtener_por_evento(self.objeto["id"])}
        except NodoNoDisponible as error:
            logger.warning("No se pudieron cargar las categorías del evento %s: %s", self.objeto["id"], error)
            return {"categorias": [], "error_categorias": str(error)}

    def contexto_equipos(self) -> dict[str, Any]:
        inscritos = InscripcionEquipoService.obtener_por_evento(self.objeto["id"])
        return {"equipos_inscritos": inscritos, "equipos_disponibles": self.equipos_disponibles(inscritos)}

    def equipos_disponibles(self, inscritos: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if self.objeto["fecha"] < timezone.now():
            return []
        ya_inscritos = {inscripcion["equipo_id"] for inscripcion in inscritos}
        return [
            equipo
            for equipo in EquipoService.obtener_por_deporte(self.objeto["deporte_id"])
            if equipo["id"] not in ya_inscritos
        ]

    def participantes_disponibles(self, inscripciones: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not self.objeto.get("inscripcion_abierta"):
            return []
        inscritos = {inscripcion["participante_id"] for inscripcion in inscripciones}
        return [
            participante
            for participante in ParticipanteService.obtener_todos()
            if participante["id"] not in inscritos
        ]


class EventoUpdateView(EditarView):
    template_name = "eventos/crear_evento.html"
    form_class = EventoForm
    servicio = EventoService
    url_exito = "eventos:lista_eventos"
    mensaje_exito = 'Evento "{nombre}" actualizado exitosamente.'


class EventoDeleteView(EliminarView):
    template_name = "eventos/eliminar_evento.html"
    servicio = EventoService
    nombre_objeto = "evento"
    url_exito = "eventos:lista_eventos"
    mensaje_exito = "Evento eliminado exitosamente."


class CategoriaDeEventoMixin:
    """Vistas de categorías anidadas en /eventos/<evento_pk>/categorias/."""
    servicio = CategoriaService
    nombre_objeto = "categoria"
    kwargs: dict[str, Any]

    @cached_property
    def evento(self) -> dict[str, Any]:
        encontrado = EventoService.obtener_por_id(self.kwargs["evento_pk"])
        if encontrado is None:
            raise Http404("El evento solicitado no existe")
        return encontrado

    @cached_property
    def objeto(self) -> dict[str, Any]:
        categoria = ObjetoMixin.objeto.func(self)
        if categoria["evento_id"] != self.evento["id"]:
            raise Http404("La categoría no pertenece a este evento")
        return categoria

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if "pk" in self.kwargs:
            self.objeto
        else:
            self.evento
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {**super().get_context_data(**kwargs), "evento": self.evento}

    def guardar(self, datos: dict[str, Any]) -> dict[str, Any]:
        return super().guardar({**datos, "evento_id": self.evento["id"]})

    def redirigir_exito(self) -> HttpResponse:
        return redirect("eventos:detalle_evento", pk=self.evento["id"])


class CategoriaCreateView(CategoriaDeEventoMixin, CrearView):
    template_name = "eventos/crear_categoria.html"
    form_class = CategoriaForm
    mensaje_exito = 'Categoría "{nombre}" creada exitosamente.'


class CategoriaUpdateView(CategoriaDeEventoMixin, EditarView):
    template_name = "eventos/crear_categoria.html"
    form_class = CategoriaForm
    mensaje_exito = 'Categoría "{nombre}" actualizada exitosamente.'


class CategoriaDeleteView(CategoriaDeEventoMixin, EliminarView):
    template_name = "eventos/eliminar_categoria.html"
    mensaje_exito = "Categoría eliminada exitosamente."


class InscripcionListView(ListaView):
    template_name = "eventos/lista_inscripciones.html"
    servicio = InscripcionService
    nombre_lista = "inscripciones"

    def filtros(self) -> dict[str, str]:
        evento = self.request.GET.get("evento", "")
        return {"evento": evento} if evento.isdigit() else {}

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {
            **super().get_context_data(**kwargs),
            "eventos": EventoService.obtener_todos(),
            "evento_seleccionado": self.filtros().get("evento", ""),
        }


class InscripcionCreateView(CrearView):
    template_name = "eventos/crear_inscripcion.html"
    form_class = InscripcionForm
    servicio = InscripcionService
    url_exito = "eventos:lista_inscripciones"
    mensaje_exito = "Inscripción registrada exitosamente."

    def get_initial(self) -> dict[str, Any]:
        evento = self.request.GET.get("evento", "")
        return {"evento_id": int(evento)} if evento.isdigit() else {}


class InscribirEnEventoView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        formulario = InscripcionEnEventoForm(request.POST)
        if not formulario.is_valid():
            messages.error(request, "Seleccione un participante para inscribir.")
            return redirect("eventos:detalle_evento", pk=pk)
        try:
            inscripcion = InscripcionService.crear(evento_id=pk, **formulario.cleaned_data)
        except ValidationError as error:
            messages.error(request, mensaje_de(error))
        else:
            messages.success(
                request,
                f"Inscripción {inscripcion['numero_inscripcion']} registrada para "
                f"{inscripcion['participante']['nombre_completo']}.",
            )
        return redirect("eventos:detalle_evento", pk=pk)


class AnularInscripcionView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        inscripcion = InscripcionService.obtener_por_id(pk)
        if inscripcion is None:
            raise Http404("La inscripción no existe")
        try:
            InscripcionService.eliminar(pk)
        except ValidationError as error:
            messages.error(request, mensaje_de(error))
        else:
            messages.success(
                request,
                f"Inscripción de {inscripcion['participante']['nombre_completo']} en "
                f"\"{inscripcion['evento']['nombre']}\" anulada.",
            )
        return redirigir_despues_de_anular(request.POST.get("volver_a", ""), inscripcion)


class EquipoListView(ListaView):
    template_name = "eventos/lista_equipos.html"
    servicio = EquipoService
    nombre_lista = "equipos"


class EquipoCreateView(CrearView):
    template_name = "eventos/crear_equipo.html"
    form_class = EquipoForm
    servicio = EquipoService
    url_exito = "eventos:lista_equipos"
    mensaje_exito = 'Equipo "{nombre}" creado exitosamente.'


class EquipoDetailView(DetalleView):
    template_name = "eventos/detalle_equipo.html"
    servicio = EquipoService
    nombre_objeto = "equipo"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        inscripciones = InscripcionEquipoService.obtener_por_equipo(self.objeto["id"])
        return {**super().get_context_data(**kwargs), "inscripciones": inscripciones}


class EquipoUpdateView(EditarView):
    template_name = "eventos/crear_equipo.html"
    form_class = EquipoForm
    servicio = EquipoService
    url_exito = "eventos:lista_equipos"
    mensaje_exito = 'Equipo "{nombre}" actualizado exitosamente.'


class EquipoDeleteView(EliminarView):
    template_name = "eventos/eliminar_equipo.html"
    servicio = EquipoService
    nombre_objeto = "equipo"
    url_exito = "eventos:lista_equipos"
    mensaje_exito = "Equipo eliminado exitosamente."


class ArbitroListView(ListaView):
    template_name = "eventos/lista_arbitros.html"
    servicio = ArbitroService
    nombre_lista = "arbitros"


class ArbitroCreateView(CrearView):
    template_name = "eventos/crear_arbitro.html"
    form_class = ArbitroForm
    servicio = ArbitroService
    url_exito = "eventos:lista_arbitros"
    mensaje_exito = 'Árbitro "{nombre} {apellido}" creado exitosamente.'


class ArbitroDetailView(DetalleView):
    template_name = "eventos/detalle_arbitro.html"
    servicio = ArbitroService
    nombre_objeto = "arbitro"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        asignaciones = AsignacionArbitroService.obtener_por_arbitro(self.objeto["id"])
        return {**super().get_context_data(**kwargs), "asignaciones": asignaciones}


class ArbitroUpdateView(EditarView):
    template_name = "eventos/crear_arbitro.html"
    form_class = ArbitroForm
    servicio = ArbitroService
    url_exito = "eventos:lista_arbitros"
    mensaje_exito = 'Árbitro "{nombre} {apellido}" actualizado exitosamente.'


class ArbitroDeleteView(EliminarView):
    template_name = "eventos/eliminar_arbitro.html"
    servicio = ArbitroService
    nombre_objeto = "arbitro"
    url_exito = "eventos:lista_arbitros"
    mensaje_exito = "Árbitro eliminado exitosamente."


class AsignacionArbitroListView(ListaView):
    template_name = "eventos/lista_asignaciones_arbitros.html"
    servicio = AsignacionArbitroService
    nombre_lista = "asignaciones"

    def filtros(self) -> dict[str, str]:
        evento = self.request.GET.get("evento", "")
        return {"evento": evento} if evento.isdigit() else {}

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {
            **super().get_context_data(**kwargs),
            "eventos": EventoService.obtener_todos(),
            "evento_seleccionado": self.filtros().get("evento", ""),
        }


class AsignacionArbitroCreateView(CrearView):
    template_name = "eventos/crear_asignacion_arbitro.html"
    form_class = AsignacionArbitroForm
    servicio = AsignacionArbitroService
    url_exito = "eventos:lista_asignaciones_arbitros"
    mensaje_exito = "Árbitro asignado exitosamente."

    def get_initial(self) -> dict[str, Any]:
        return {
            campo: int(self.request.GET[parametro])
            for parametro, campo in (("evento", "evento_id"), ("arbitro", "arbitro_id"))
            if self.request.GET.get(parametro, "").isdigit()
        }


class AnularAsignacionArbitroView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        asignacion = AsignacionArbitroService.obtener_por_id(pk)
        if asignacion is None:
            raise Http404("La asignación no existe")
        try:
            AsignacionArbitroService.eliminar(pk)
        except ValidationError as error:
            messages.error(request, mensaje_de(error))
        else:
            messages.success(
                request,
                f"Asignación de {asignacion['arbitro']['nombre_completo']} en "
                f"\"{asignacion['evento']['nombre']}\" anulada.",
            )
        if request.POST.get("volver_a") == "arbitro":
            return redirect("eventos:detalle_arbitro", pk=asignacion["arbitro_id"])
        return redirect("eventos:lista_asignaciones_arbitros")


def redirigir_despues_de_anular(volver_a: str, inscripcion: dict[str, Any]) -> HttpResponse:
    if volver_a in DESTINOS_DESPUES_DE_ANULAR:
        nombre_ruta, campo = DESTINOS_DESPUES_DE_ANULAR[volver_a]
        return redirect(nombre_ruta, pk=inscripcion[campo])
    return redirect("eventos:lista_inscripciones")


def home(request: HttpRequest) -> HttpResponse:
    contexto = {
        "total_deportes": len(DeporteService.obtener_todos()),
        "total_eventos": len(EventoService.obtener_todos()),
        "total_participantes": len(ParticipanteService.obtener_todos()),
        "total_inscripciones": len(InscripcionService.obtener_todos()),
        "eventos_futuros": EventoService.obtener_proximos(),
    }
    return render(request, "eventos/home.html", contexto)


def nodos(request: HttpRequest) -> HttpResponse:
    negocio = estado_capa_negocio()
    contexto = {
        "presentacion": {
            "nodo": settings.NOMBRE_NODO,
            "responsable": settings.RESPONSABLE_NODO,
            "estado": "ok",
            "url": request.build_absolute_uri("/"),
        },
        "negocio": negocio,
        "datos": negocio.get("capa_datos"),
    }
    return render(request, "eventos/nodos.html", contexto)


def mensaje_equipo_inscrito(inscripcion: dict[str, Any]) -> str:
    categoria = inscripcion.get("categoria")
    en_categoria = f" en {categoria['nombre']}" if categoria else ""
    return (
        f"Equipo {inscripcion['equipo']['nombre']} inscrito{en_categoria} "
        f"con el número {inscripcion['numero_inscripcion']}."
    )


class InscribirEquipoEnEventoView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        formulario = InscripcionEquipoEnEventoForm(request.POST)
        if not formulario.is_valid():
            messages.error(request, "Seleccione un equipo para inscribir.")
            return redirect("eventos:detalle_evento", pk=pk)
        try:
            inscripcion = InscripcionEquipoService.crear(evento_id=pk, **formulario.cleaned_data)
        except ValidationError as error:
            messages.error(request, mensaje_de(error))
        else:
            messages.success(request, mensaje_equipo_inscrito(inscripcion))
        return redirect("eventos:detalle_evento", pk=pk)


class AnularInscripcionEquipoView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        inscripcion = InscripcionEquipoService.obtener_por_id(pk)
        if inscripcion is None:
            raise Http404("La inscripción del equipo no existe")
        try:
            InscripcionEquipoService.eliminar(pk)
        except ValidationError as error:
            messages.error(request, mensaje_de(error))
        else:
            messages.success(
                request,
                f"Inscripción de {inscripcion['equipo']['nombre']} en \"{inscripcion['evento']['nombre']}\" anulada.",
            )
        if request.POST.get("volver_a") == "equipo":
            return redirect("eventos:detalle_equipo", pk=inscripcion["equipo_id"])
        return redirect("eventos:detalle_evento", pk=inscripcion["evento_id"])
