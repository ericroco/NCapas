from typing import Any

from .models import Categoria, Deporte, Evento, EventoParticipante, Participante, Arbitro, AsignacionArbitro, Equipo


def serializar_deporte(deporte: Deporte) -> dict[str, Any]:
    return {
        "id": deporte.id,
        "nombre": deporte.nombre,
        "descripcion": deporte.descripcion,
        "fecha_creacion": deporte.fecha_creacion,
    }


def serializar_participante(participante: Participante) -> dict[str, Any]:
    return {
        "id": participante.id,
        "nombre": participante.nombre,
        "apellido": participante.apellido,
        "nombre_completo": participante.nombre_completo,
        "email": participante.email,
        "telefono": participante.telefono,
        "fecha_creacion": participante.fecha_creacion,
    }


def serializar_evento(evento: Evento) -> dict[str, Any]:
    return {
        "id": evento.id,
        "nombre": evento.nombre,
        "deporte_id": evento.deporte_id,
        "deporte": {"id": evento.deporte.id, "nombre": evento.deporte.nombre},
        "fecha": evento.fecha,
        "lugar": evento.lugar,
        "descripcion": evento.descripcion,
        "cupo_maximo": evento.cupo_maximo,
        "total_inscritos": evento.total_inscritos,
        "fecha_creacion": evento.fecha_creacion,
    }


def serializar_inscripcion(inscripcion: EventoParticipante) -> dict[str, Any]:
    evento = inscripcion.evento
    participante = inscripcion.participante
    return {
        "id": inscripcion.id,
        "evento_id": evento.id,
        "participante_id": participante.id,
        "evento": {
            "id": evento.id,
            "nombre": evento.nombre,
            "fecha": evento.fecha,
            "deporte": {"id": evento.deporte.id, "nombre": evento.deporte.nombre},
        },
        "participante": {
            "id": participante.id,
            "nombre_completo": participante.nombre_completo,
            "email": participante.email,
        },
        "numero_inscripcion": inscripcion.numero_inscripcion,
        "fecha_inscripcion": inscripcion.fecha_inscripcion,
    }


def serializar_categoria(categoria: Categoria) -> dict[str, Any]:
    return {
        "id": categoria.id,
        "evento_id": categoria.evento_id,
        "evento": {"id": categoria.evento.id, "nombre": categoria.evento.nombre},
        "nombre": categoria.nombre,
        "descripcion": categoria.descripcion,
        "cupo_maximo": categoria.cupo_maximo,
        "fecha_creacion": categoria.fecha_creacion,
    }


def serializar_equipo(equipo: Equipo) -> dict[str, Any]:
    return {
        "id": equipo.id,
        "nombre": equipo.nombre,
        "deporte_id": equipo.deporte_id,
        "deporte": {"id": equipo.deporte.id, "nombre": equipo.deporte.nombre},
        "ciudad": equipo.ciudad,
        "fecha_fundacion": equipo.fecha_fundacion,
        "fecha_creacion": equipo.fecha_creacion,
    }


def serializar_arbitro(arbitro: Arbitro) -> dict[str, Any]:
    return {
        "id": arbitro.id,
        "nombre": arbitro.nombre,
        "apellido": arbitro.apellido,
        "nombre_completo": arbitro.nombre_completo,
        "documento": arbitro.documento,
        "deporte_id": arbitro.deporte_id,
        "deporte": {"id": arbitro.deporte.id, "nombre": arbitro.deporte.nombre},
        "nivel": arbitro.nivel,
        "nivel_nombre": arbitro.get_nivel_display(),
        "fecha_creacion": arbitro.fecha_creacion,
    }


def serializar_asignacion_arbitro(asignacion: AsignacionArbitro) -> dict[str, Any]:
    evento = asignacion.evento
    arbitro = asignacion.arbitro
    return {
        "id": asignacion.id,
        "evento_id": evento.id,
        "arbitro_id": arbitro.id,
        "evento": {
            "id": evento.id,
            "nombre": evento.nombre,
            "fecha": evento.fecha,
            "lugar": evento.lugar,
            "deporte": {"id": evento.deporte.id, "nombre": evento.deporte.nombre},
        },
        "arbitro": {
            "id": arbitro.id,
            "nombre_completo": arbitro.nombre_completo,
            "documento": arbitro.documento,
        },
        "fecha_asignacion": asignacion.fecha_asignacion,
    }
