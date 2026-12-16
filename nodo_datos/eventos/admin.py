from django.contrib import admin
from .models import (
    Arbitro,
    AsignacionArbitro,
    Categoria,
    Deporte,
    Equipo,
    Evento,
    EventoParticipante,
    InscripcionEquipo,
    Participante,
    Sede,
)


@admin.register(Deporte)
class DeporteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('nombre', 'descripcion')
    ordering = ('nombre',)


@admin.register(Participante)
class ParticipanteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'apellido', 'email', 'telefono', 'fecha_creacion')
    list_filter = ('fecha_creacion',)
    search_fields = ('nombre', 'apellido', 'email')
    ordering = ('apellido', 'nombre')


@admin.register(Sede)
class SedeAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'ciudad', 'direccion', 'capacidad', 'fecha_creacion')
    list_filter = ('ciudad',)
    search_fields = ('nombre', 'direccion', 'ciudad')
    ordering = ('nombre',)


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'deporte', 'fecha', 'sede', 'fecha_creacion')
    list_filter = ('deporte', 'sede', 'fecha', 'fecha_creacion')
    search_fields = ('nombre', 'sede__nombre', 'descripcion')
    ordering = ('-fecha',)
    filter_horizontal = ('participantes',)
    date_hierarchy = 'fecha'


@admin.register(EventoParticipante)
class EventoParticipanteAdmin(admin.ModelAdmin):
    list_display = ('id', 'evento', 'participante', 'fecha_inscripcion', 'numero_inscripcion')
    list_filter = ('fecha_inscripcion', 'evento')
    search_fields = ('evento__nombre', 'participante__nombre', 'participante__apellido', 'numero_inscripcion')
    ordering = ('-fecha_inscripcion',)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'evento', 'cupo_maximo', 'fecha_creacion')
    list_filter = ('evento',)
    search_fields = ('nombre', 'descripcion', 'evento__nombre')
    ordering = ('evento', 'nombre')


@admin.register(Equipo)
class EquipoAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'deporte', 'ciudad', 'fecha_fundacion', 'fecha_creacion')
    list_filter = ('deporte', 'ciudad', 'fecha_creacion')
    search_fields = ('nombre', 'ciudad')
    ordering = ('nombre',)


@admin.register(Arbitro)
class ArbitroAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'apellido', 'documento', 'deporte', 'nivel', 'fecha_creacion')
    list_filter = ('deporte', 'nivel')
    search_fields = ('nombre', 'apellido', 'documento')
    ordering = ('apellido', 'nombre')


@admin.register(AsignacionArbitro)
class AsignacionArbitroAdmin(admin.ModelAdmin):
    list_display = ('id', 'evento', 'arbitro', 'fecha_asignacion')
    list_filter = ('evento',)
    search_fields = ('evento__nombre', 'arbitro__nombre', 'arbitro__apellido', 'arbitro__documento')
    ordering = ('-fecha_asignacion',)


@admin.register(InscripcionEquipo)
class InscripcionEquipoAdmin(admin.ModelAdmin):
    list_display = ('id', 'evento', 'equipo', 'categoria', 'numero_inscripcion', 'fecha_inscripcion')
    list_filter = ('evento',)
    search_fields = ('evento__nombre', 'equipo__nombre', 'numero_inscripcion')
    ordering = ('-fecha_inscripcion',)
