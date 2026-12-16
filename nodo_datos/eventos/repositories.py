from typing import Any, Optional

from django.db.models import Count, Model, QuerySet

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


class RepositorioBase:
    modelo: type[Model]

    @classmethod
    def consulta(cls) -> QuerySet:
        return cls.modelo.objects.all()

    @classmethod
    def get_all(cls, **filtros: Any) -> QuerySet:
        return cls.consulta().filter(**filtros)

    @classmethod
    def get_by_id(cls, objeto_id: int) -> Optional[Model]:
        return cls.consulta().filter(pk=objeto_id).first()

    @classmethod
    def create(cls, **datos: Any) -> Model:
        return cls.modelo.objects.create(**datos)

    @classmethod
    def update(cls, objeto: Model, **cambios: Any) -> Model:
        for campo, valor in cambios.items():
            setattr(objeto, campo, valor)
        objeto.save()
        return objeto

    @classmethod
    def delete(cls, objeto_id: int) -> bool:
        eliminados, _ = cls.modelo.objects.filter(pk=objeto_id).delete()
        return eliminados > 0


class DeporteRepository(RepositorioBase):
    modelo = Deporte


class ParticipanteRepository(RepositorioBase):
    modelo = Participante


class SedeRepository(RepositorioBase):
    modelo = Sede

    @classmethod
    def consulta(cls) -> QuerySet:
        return Sede.objects.annotate(total_eventos=Count("eventos"))


class EventoRepository(RepositorioBase):
    modelo = Evento

    @classmethod
    def consulta(cls) -> QuerySet:
        return Evento.objects.select_related("deporte", "sede").annotate(total_inscritos=Count("participantes"))


class InscripcionRepository(RepositorioBase):
    modelo = EventoParticipante

    @classmethod
    def consulta(cls) -> QuerySet:
        return EventoParticipante.objects.select_related("evento", "evento__deporte", "participante")


class CategoriaRepository(RepositorioBase):
    modelo = Categoria

    @classmethod
    def consulta(cls) -> QuerySet:
        return Categoria.objects.select_related("evento")


class EquipoRepository(RepositorioBase):
    modelo = Equipo

    @classmethod
    def consulta(cls) -> QuerySet:
        return Equipo.objects.select_related("deporte")


class ArbitroRepository(RepositorioBase):
    modelo = Arbitro

    @classmethod
    def consulta(cls) -> QuerySet:
        return Arbitro.objects.select_related("deporte")


class AsignacionArbitroRepository(RepositorioBase):
    modelo = AsignacionArbitro

    @classmethod
    def consulta(cls) -> QuerySet:
        return AsignacionArbitro.objects.select_related("evento", "evento__deporte", "evento__sede", "arbitro")


class InscripcionEquipoRepository(RepositorioBase):
    modelo = InscripcionEquipo

    @classmethod
    def consulta(cls) -> QuerySet:
        return InscripcionEquipo.objects.select_related("evento", "evento__deporte", "equipo", "categoria")
