from typing import Any

from .models import Deporte, Evento, EventoParticipante, Participante, Sede


def serializar_deporte(deporte: Deporte) -> dict[str, Any]:
    return {
        "id": deporte.id,
        "nombre": deporte.nombre,
        "descripcion": deporte.descripcion,
        "fecha_creacion": deporte.fecha_creacion,
    }


def serializar_sede(sede: Sede) -> dict[str, Any]:
    return {
        "id": sede.id,
        "nombre": sede.nombre,
        "direccion": sede.direccion,
        "ciudad": sede.ciudad,
        "capacidad": sede.capacidad,
        "total_eventos": getattr(sede, "total_eventos", None),
        "fecha_creacion": sede.fecha_creacion,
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
        "sede_id": evento.sede_id,
        "sede": {
            "id": evento.sede.id,
            "nombre": evento.sede.nombre,
            "ciudad": evento.sede.ciudad,
            "capacidad": evento.sede.capacidad,
        },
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
