from datetime import date, datetime
from itertools import count
from typing import Any, Optional

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils import timezone

from .repositorios_remotos import (
    DeporteRepository,
    EventoRepository,
    InscripcionRepository,
    ParticipanteRepository,
    RepositorioRemoto,
    SedeRepository,
)

Registro = dict[str, Any]
FORMATO_NUMERO_INSCRIPCION = "EV{evento:03d}-{secuencia:04d}"
LONGITUD_MAXIMA_NUMERO_INSCRIPCION = 50
CANTIDAD_EVENTOS_PROXIMOS = 5


def texto_obligatorio(valor: Optional[str], mensaje: str) -> str:
    limpio = (valor or "").strip()
    if not limpio:
        raise ValidationError(mensaje)
    return limpio


def texto_opcional(valor: Optional[str]) -> Optional[str]:
    limpio = (valor or "").strip()
    return limpio or None


def registro_existente(repositorio: type[RepositorioRemoto], objeto_id: Any, entidad: str) -> Registro:
    registro = repositorio.get_by_id(objeto_id) if objeto_id else None
    if registro is None:
        raise ValidationError(f"No se encontró {entidad} con ID {objeto_id}")
    return registro


def fecha_valida(fecha: Any) -> datetime:
    if not isinstance(fecha, datetime):
        raise ValidationError("La fecha del evento es obligatoria y debe tener un formato válido")
    return fecha


def cupo_valido(cupo_maximo: Any) -> Optional[int]:
    if cupo_maximo in (None, ""):
        return None
    if isinstance(cupo_maximo, bool) or not isinstance(cupo_maximo, int) or cupo_maximo < 1:
        raise ValidationError("El cupo máximo debe ser un número entero mayor que cero")
    return cupo_maximo


def capacidad_valida(capacidad: Any) -> int:
    if isinstance(capacidad, bool) or not isinstance(capacidad, int) or capacidad < 1:
        raise ValidationError("La capacidad de la sede debe ser un número entero mayor que cero")
    return capacidad


def franja_horaria(fecha: datetime) -> tuple[date, int]:
    """Día y hora de reloj del evento en la zona horaria local (settings.TIME_ZONE)."""
    local = timezone.localtime(fecha)
    return local.date(), local.hour


def validar_horario_de_sede(sede_id: int, fecha: datetime, excluir_id: Optional[int] = None) -> None:
    """Regla: no puede haber dos eventos en la misma sede a la misma hora.

    Dos eventos chocan si están en la misma sede, el mismo día y la misma hora de reloj
    en la zona horaria local (America/Guayaquil): 10:00 y 10:45 chocan, 10:00 y 11:00 no.
    Al actualizar se excluye el propio evento (excluir_id).
    """
    franja = franja_horaria(fecha)
    for otro in EventoRepository.get_by_sede(sede_id):
        if otro["id"] != excluir_id and franja_horaria(otro["fecha"]) == franja:
            dia, hora = franja
            raise ValidationError(
                f"La sede '{otro['sede']['nombre']}' ya tiene el evento '{otro['nombre']}' "
                f"programado el {dia:%d/%m/%Y} a las {hora:02d}:00"
            )


def validar_cupo_en_sede(cupo_maximo: Optional[int], sede: Registro) -> None:
    if cupo_maximo is not None and cupo_maximo > sede["capacidad"]:
        raise ValidationError(
            f"El cupo máximo ({cupo_maximo}) no puede superar la capacidad de la sede "
            f"'{sede['nombre']}' ({sede['capacidad']})"
        )


def mismo_minuto(primera: datetime, segunda: datetime) -> bool:
    return primera.replace(second=0, microsecond=0) == segunda.replace(second=0, microsecond=0)


def esta_abierto_a_inscripcion(evento: Registro) -> bool:
    cupo = evento["cupo_maximo"]
    return evento["fecha"] >= timezone.now() and (cupo is None or evento["total_inscritos"] < cupo)


def con_estado_inscripcion(evento: Optional[Registro]) -> Optional[Registro]:
    if evento is None:
        return None
    return {**evento, "inscripcion_abierta": esta_abierto_a_inscripcion(evento)}


class DeporteService:
    @staticmethod
    def obtener_todos() -> list[Registro]:
        return DeporteRepository.get_all()

    @staticmethod
    def obtener_por_id(deporte_id: int) -> Optional[Registro]:
        return DeporteRepository.get_by_id(deporte_id)

    @staticmethod
    def crear(nombre: Optional[str] = None, descripcion: Optional[str] = None) -> Registro:
        nombre_limpio = texto_obligatorio(nombre, "El nombre del deporte es obligatorio")
        DeporteService.validar_nombre_unico(nombre_limpio)
        return DeporteRepository.create(nombre=nombre_limpio, descripcion=texto_opcional(descripcion))

    @staticmethod
    def actualizar(deporte_id: int, nombre: Optional[str] = None, descripcion: Optional[str] = None) -> Registro:
        deporte = registro_existente(DeporteRepository, deporte_id, "el deporte")
        nombre_limpio = texto_obligatorio(nombre, "El nombre del deporte no puede estar vacío")
        DeporteService.validar_nombre_unico(nombre_limpio, excluir_id=deporte["id"])
        return DeporteRepository.update(deporte, nombre=nombre_limpio, descripcion=texto_opcional(descripcion))

    @staticmethod
    def eliminar(deporte_id: int) -> bool:
        deporte = registro_existente(DeporteRepository, deporte_id, "el deporte")
        if EventoRepository.get_by_deporte(deporte_id):
            raise ValidationError(
                f"No se puede eliminar el deporte '{deporte['nombre']}' porque tiene eventos asociados"
            )
        return DeporteRepository.delete(deporte_id)

    @staticmethod
    def validar_nombre_unico(nombre: str, excluir_id: Optional[int] = None) -> None:
        existente = DeporteRepository.get_by_nombre(nombre)
        if existente and existente["id"] != excluir_id:
            raise ValidationError(f"Ya existe un deporte con el nombre '{nombre}'")


class SedeService:
    @staticmethod
    def obtener_todos() -> list[Registro]:
        return SedeRepository.get_all()

    @staticmethod
    def obtener_por_id(sede_id: int) -> Optional[Registro]:
        return SedeRepository.get_by_id(sede_id)

    @staticmethod
    def crear(
        nombre: Optional[str] = None,
        direccion: Optional[str] = None,
        ciudad: Optional[str] = None,
        capacidad: Any = None,
    ) -> Registro:
        datos = SedeService.datos_validados(nombre, direccion, ciudad, capacidad)
        SedeService.validar_nombre_unico(datos["nombre"])
        return SedeRepository.create(**datos)

    @staticmethod
    def actualizar(
        sede_id: int,
        nombre: Optional[str] = None,
        direccion: Optional[str] = None,
        ciudad: Optional[str] = None,
        capacidad: Any = None,
    ) -> Registro:
        sede = registro_existente(SedeRepository, sede_id, "la sede")
        datos = SedeService.datos_validados(nombre, direccion, ciudad, capacidad)
        SedeService.validar_nombre_unico(datos["nombre"], excluir_id=sede["id"])
        return SedeRepository.update(sede, **datos)

    @staticmethod
    def eliminar(sede_id: int) -> bool:
        sede = registro_existente(SedeRepository, sede_id, "la sede")
        eventos = EventoRepository.get_by_sede(sede_id)
        if eventos:
            raise ValidationError(
                f"No se puede eliminar la sede '{sede['nombre']}' porque tiene {len(eventos)} evento(s) asociado(s)"
            )
        return SedeRepository.delete(sede_id)

    @staticmethod
    def datos_validados(
        nombre: Optional[str], direccion: Optional[str], ciudad: Optional[str], capacidad: Any
    ) -> Registro:
        return {
            "nombre": texto_obligatorio(nombre, "El nombre de la sede es obligatorio"),
            "direccion": texto_obligatorio(direccion, "La dirección de la sede es obligatoria"),
            "ciudad": texto_obligatorio(ciudad, "La ciudad de la sede es obligatoria"),
            "capacidad": capacidad_valida(capacidad),
        }

    @staticmethod
    def validar_nombre_unico(nombre: str, excluir_id: Optional[int] = None) -> None:
        existente = SedeRepository.get_by_nombre(nombre)
        if existente and existente["id"] != excluir_id:
            raise ValidationError(f"Ya existe una sede con el nombre '{nombre}'")


class ParticipanteService:
    @staticmethod
    def obtener_todos() -> list[Registro]:
        return ParticipanteRepository.get_all()

    @staticmethod
    def obtener_por_id(participante_id: int) -> Optional[Registro]:
        return ParticipanteRepository.get_by_id(participante_id)

    @staticmethod
    def crear(
        nombre: Optional[str] = None,
        apellido: Optional[str] = None,
        email: Optional[str] = None,
        telefono: Optional[str] = None,
    ) -> Registro:
        datos = ParticipanteService.datos_validados(nombre, apellido, email, telefono)
        ParticipanteService.validar_email_unico(datos["email"])
        return ParticipanteRepository.create(**datos)

    @staticmethod
    def actualizar(
        participante_id: int,
        nombre: Optional[str] = None,
        apellido: Optional[str] = None,
        email: Optional[str] = None,
        telefono: Optional[str] = None,
    ) -> Registro:
        participante = registro_existente(ParticipanteRepository, participante_id, "el participante")
        datos = ParticipanteService.datos_validados(nombre, apellido, email, telefono)
        ParticipanteService.validar_email_unico(datos["email"], excluir_id=participante["id"])
        return ParticipanteRepository.update(participante, **datos)

    @staticmethod
    def eliminar(participante_id: int) -> bool:
        participante = registro_existente(ParticipanteRepository, participante_id, "el participante")
        ahora = timezone.now()
        vigentes = [
            inscripcion
            for inscripcion in InscripcionRepository.get_by_participante(participante_id)
            if inscripcion["evento"]["fecha"] >= ahora
        ]
        if vigentes:
            raise ValidationError(
                f"No se puede eliminar a '{participante['nombre_completo']}' porque está inscrito en "
                f"{len(vigentes)} evento(s) próximo(s). Anule primero esas inscripciones"
            )
        return ParticipanteRepository.delete(participante_id)

    @staticmethod
    def datos_validados(
        nombre: Optional[str], apellido: Optional[str], email: Optional[str], telefono: Optional[str]
    ) -> Registro:
        datos = {
            "nombre": texto_obligatorio(nombre, "El nombre es obligatorio"),
            "apellido": texto_obligatorio(apellido, "El apellido es obligatorio"),
            "email": texto_obligatorio(email, "El email es obligatorio").lower(),
            "telefono": texto_opcional(telefono),
        }
        try:
            validate_email(datos["email"])
        except ValidationError as error:
            raise ValidationError("El email no tiene un formato válido") from error
        return datos

    @staticmethod
    def validar_email_unico(email: str, excluir_id: Optional[int] = None) -> None:
        existente = ParticipanteRepository.get_by_email(email)
        if existente and existente["id"] != excluir_id:
            raise ValidationError(f"Ya existe un participante con el email '{email}'")


class EventoService:
    @staticmethod
    def obtener_todos(deporte: Optional[str] = None, sede: Optional[str] = None) -> list[Registro]:
        filtros = {"deporte": deporte, "sede": sede}
        eventos = EventoRepository.get_all(**{clave: valor for clave, valor in filtros.items() if valor})
        return [con_estado_inscripcion(evento) for evento in eventos]

    @staticmethod
    def obtener_por_id(evento_id: int) -> Optional[Registro]:
        return con_estado_inscripcion(EventoRepository.get_by_id(evento_id))

    @staticmethod
    def obtener_proximos(limite: Optional[int] = CANTIDAD_EVENTOS_PROXIMOS) -> list[Registro]:
        proximos = sorted(EventoRepository.get_futuros(), key=lambda evento: evento["fecha"])[:limite]
        return [con_estado_inscripcion(evento) for evento in proximos]

    @staticmethod
    def obtener_abiertos_a_inscripcion() -> list[Registro]:
        return [evento for evento in EventoService.obtener_proximos(limite=None) if evento["inscripcion_abierta"]]

    @staticmethod
    def crear(
        nombre: Optional[str] = None,
        deporte_id: Optional[int] = None,
        fecha: Any = None,
        sede_id: Optional[int] = None,
        descripcion: Optional[str] = None,
        cupo_maximo: Any = None,
    ) -> Registro:
        datos = EventoService.datos_validados(nombre, deporte_id, sede_id, descripcion, cupo_maximo)
        fecha_evento = fecha_valida(fecha)
        if fecha_evento < timezone.now():
            raise ValidationError("No se pueden crear eventos en el pasado")
        validar_horario_de_sede(datos["sede_id"], fecha_evento)
        return EventoRepository.create(fecha=fecha_evento, **datos)

    @staticmethod
    def actualizar(
        evento_id: int,
        nombre: Optional[str] = None,
        deporte_id: Optional[int] = None,
        fecha: Any = None,
        sede_id: Optional[int] = None,
        descripcion: Optional[str] = None,
        cupo_maximo: Any = None,
    ) -> Registro:
        evento = registro_existente(EventoRepository, evento_id, "el evento")
        datos = EventoService.datos_validados(nombre, deporte_id, sede_id, descripcion, cupo_maximo)
        fecha_evento = fecha_valida(fecha)
        if not mismo_minuto(fecha_evento, evento["fecha"]) and fecha_evento < timezone.now():
            raise ValidationError("No se puede cambiar la fecha del evento al pasado")
        if datos["cupo_maximo"] is not None and datos["cupo_maximo"] < evento["total_inscritos"]:
            raise ValidationError(
                f"El cupo máximo no puede ser menor que los {evento['total_inscritos']} participantes ya inscritos"
            )
        validar_horario_de_sede(datos["sede_id"], fecha_evento, excluir_id=evento["id"])
        return EventoRepository.update(evento, fecha=fecha_evento, **datos)

    @staticmethod
    def eliminar(evento_id: int) -> bool:
        registro_existente(EventoRepository, evento_id, "el evento")
        return EventoRepository.delete(evento_id)

    @staticmethod
    def datos_validados(
        nombre: Optional[str],
        deporte_id: Optional[int],
        sede_id: Optional[int],
        descripcion: Optional[str],
        cupo_maximo: Any,
    ) -> Registro:
        sede = registro_existente(SedeRepository, sede_id, "la sede")
        datos = {
            "nombre": texto_obligatorio(nombre, "El nombre del evento es obligatorio"),
            "deporte_id": registro_existente(DeporteRepository, deporte_id, "el deporte")["id"],
            "sede_id": sede["id"],
            "descripcion": texto_opcional(descripcion),
            "cupo_maximo": cupo_valido(cupo_maximo),
        }
        validar_cupo_en_sede(datos["cupo_maximo"], sede)
        return datos


class InscripcionService:
    @staticmethod
    def obtener_todos(evento: Optional[str] = None, participante: Optional[str] = None) -> list[Registro]:
        filtros = {"evento": evento, "participante": participante}
        return InscripcionRepository.get_all(**{clave: valor for clave, valor in filtros.items() if valor})

    @staticmethod
    def obtener_por_id(inscripcion_id: int) -> Optional[Registro]:
        return InscripcionRepository.get_by_id(inscripcion_id)

    @staticmethod
    def crear(
        evento_id: Optional[int] = None,
        participante_id: Optional[int] = None,
        numero_inscripcion: Optional[str] = None,
    ) -> Registro:
        evento = registro_existente(EventoRepository, evento_id, "el evento")
        participante = registro_existente(ParticipanteRepository, participante_id, "el participante")
        if evento["fecha"] < timezone.now():
            raise ValidationError("No se pueden inscribir participantes a eventos pasados")
        inscripciones = InscripcionRepository.get_by_evento(evento["id"])
        if any(inscripcion["participante_id"] == participante["id"] for inscripcion in inscripciones):
            raise ValidationError(
                f"El participante '{participante['nombre_completo']}' ya está inscrito en este evento"
            )
        cupo = evento["cupo_maximo"]
        if cupo is not None and len(inscripciones) >= cupo:
            raise ValidationError(f"El evento '{evento['nombre']}' alcanzó su cupo máximo de {cupo} participantes")
        return InscripcionRepository.create(
            evento_id=evento["id"],
            participante_id=participante["id"],
            numero_inscripcion=InscripcionService.numero_para(evento["id"], numero_inscripcion, inscripciones),
        )

    @staticmethod
    def eliminar(inscripcion_id: int) -> bool:
        inscripcion = registro_existente(InscripcionRepository, inscripcion_id, "la inscripción")
        if inscripcion["evento"]["fecha"] < timezone.now():
            raise ValidationError("No se puede anular la inscripción de un evento que ya se realizó")
        return InscripcionRepository.delete(inscripcion_id)

    @staticmethod
    def numero_para(evento_id: int, numero_solicitado: Optional[str], inscripciones: list[Registro]) -> str:
        usados = {inscripcion["numero_inscripcion"] for inscripcion in inscripciones}
        numero_limpio = texto_opcional(numero_solicitado)
        if numero_limpio:
            if len(numero_limpio) > LONGITUD_MAXIMA_NUMERO_INSCRIPCION:
                raise ValidationError(
                    f"El número de inscripción no puede superar {LONGITUD_MAXIMA_NUMERO_INSCRIPCION} caracteres"
                )
            if numero_limpio in usados:
                raise ValidationError(f"El número de inscripción '{numero_limpio}' ya está asignado en este evento")
            return numero_limpio
        for secuencia in count(len(inscripciones) + 1):
            candidato = FORMATO_NUMERO_INSCRIPCION.format(evento=evento_id, secuencia=secuencia)
            if candidato not in usados:
                return candidato
        raise ValidationError("No se pudo generar un número de inscripción")
