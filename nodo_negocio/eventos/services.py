from datetime import date, datetime
from itertools import count
from typing import Any, Optional

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils import timezone

from .repositorios_remotos import (
    ArbitroRepository,
    AsignacionArbitroRepository,
    CategoriaRepository,
    DeporteRepository,
    EquipoRepository,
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


def nombre_normalizado(nombre: str) -> str:
    return nombre.strip().casefold()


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
        if EquipoRepository.get_by_deporte(deporte_id):
            raise ValidationError(
                f"No se puede eliminar el deporte '{deporte['nombre']}' porque tiene equipos asociados"
            )
        if ArbitroRepository.get_by_deporte(deporte_id):
            raise ValidationError(
                f"No se puede eliminar el deporte '{deporte['nombre']}' porque tiene árbitros asociados"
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
        validar_cambio_de_evento_con_arbitros(evento, datos["deporte_id"], fecha_evento)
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


class CategoriaService:
    @staticmethod
    def obtener_todos(evento: Optional[str] = None) -> list[Registro]:
        return CategoriaRepository.get_all(evento=evento) if evento else CategoriaRepository.get_all()

    @staticmethod
    def obtener_por_id(categoria_id: int) -> Optional[Registro]:
        return CategoriaRepository.get_by_id(categoria_id)

    @staticmethod
    def crear(
        evento_id: Optional[int] = None,
        nombre: Optional[str] = None,
        descripcion: Optional[str] = None,
        cupo_maximo: Any = None,
    ) -> Registro:
        evento = registro_existente(EventoRepository, evento_id, "el evento")
        if evento["fecha"] < timezone.now():
            raise ValidationError("No se pueden crear categorías en eventos que ya pasaron")
        datos = CategoriaService.datos_validados(evento, nombre, descripcion, cupo_maximo)
        return CategoriaRepository.create(evento_id=evento["id"], **datos)

    @staticmethod
    def actualizar(
        categoria_id: int,
        evento_id: Optional[int] = None,
        nombre: Optional[str] = None,
        descripcion: Optional[str] = None,
        cupo_maximo: Any = None,
    ) -> Registro:
        categoria = registro_existente(CategoriaRepository, categoria_id, "la categoría")
        if evento_id not in (None, "") and evento_id != categoria["evento_id"]:
            raise ValidationError("Una categoría no se puede cambiar de evento")
        evento = registro_existente(EventoRepository, categoria["evento_id"], "el evento")
        datos = CategoriaService.datos_validados(evento, nombre, descripcion, cupo_maximo, excluir_id=categoria["id"])
        return CategoriaRepository.update(categoria, **datos)

    @staticmethod
    def eliminar(categoria_id: int) -> bool:
        registro_existente(CategoriaRepository, categoria_id, "la categoría")
        return CategoriaRepository.delete(categoria_id)

    @staticmethod
    def datos_validados(
        evento: Registro,
        nombre: Optional[str],
        descripcion: Optional[str],
        cupo_maximo: Any,
        excluir_id: Optional[int] = None,
    ) -> Registro:
        nombre_limpio = texto_obligatorio(nombre, "El nombre de la categoría es obligatorio")
        CategoriaService.validar_nombre_unico(evento["id"], nombre_limpio, excluir_id)
        cupo = cupo_valido(cupo_maximo)
        cupo_evento = evento.get("cupo_maximo")
        if cupo is not None and cupo_evento is not None and cupo > cupo_evento:
            raise ValidationError(f"El cupo de la categoría no puede superar el cupo del evento ({cupo_evento})")
        return {"nombre": nombre_limpio, "descripcion": texto_opcional(descripcion), "cupo_maximo": cupo}

    @staticmethod
    def validar_nombre_unico(evento_id: int, nombre: str, excluir_id: Optional[int] = None) -> None:
        buscado = nombre_normalizado(nombre)
        for categoria in CategoriaRepository.get_by_evento(evento_id):
            if categoria["id"] != excluir_id and nombre_normalizado(categoria["nombre"]) == buscado:
                raise ValidationError(f"Ya existe una categoría con el nombre '{nombre}' en este evento")


def fecha_fundacion_valida(fecha_fundacion: Any) -> Optional[date]:
    if fecha_fundacion in (None, ""):
        return None
    if isinstance(fecha_fundacion, datetime) or not isinstance(fecha_fundacion, date):
        raise ValidationError("La fecha de fundación debe tener un formato válido (AAAA-MM-DD)")
    if fecha_fundacion > timezone.localdate():
        raise ValidationError("La fecha de fundación no puede estar en el futuro")
    return fecha_fundacion


class EquipoService:
    @staticmethod
    def obtener_todos(deporte: Optional[str] = None) -> list[Registro]:
        return EquipoRepository.get_by_deporte(deporte) if deporte else EquipoRepository.get_all()

    @staticmethod
    def obtener_por_id(equipo_id: int) -> Optional[Registro]:
        return EquipoRepository.get_by_id(equipo_id)

    @staticmethod
    def crear(
        nombre: Optional[str] = None,
        deporte_id: Optional[int] = None,
        ciudad: Optional[str] = None,
        fecha_fundacion: Any = None,
    ) -> Registro:
        datos = EquipoService.datos_validados(nombre, deporte_id, ciudad, fecha_fundacion)
        EquipoService.validar_nombre_unico(datos["nombre"])
        return EquipoRepository.create(**datos)

    @staticmethod
    def actualizar(
        equipo_id: int,
        nombre: Optional[str] = None,
        deporte_id: Optional[int] = None,
        ciudad: Optional[str] = None,
        fecha_fundacion: Any = None,
    ) -> Registro:
        equipo = registro_existente(EquipoRepository, equipo_id, "el equipo")
        datos = EquipoService.datos_validados(nombre, deporte_id, ciudad, fecha_fundacion)
        EquipoService.validar_nombre_unico(datos["nombre"], excluir_id=equipo["id"])
        return EquipoRepository.update(equipo, **datos)

    @staticmethod
    def eliminar(equipo_id: int) -> bool:
        registro_existente(EquipoRepository, equipo_id, "el equipo")
        return EquipoRepository.delete(equipo_id)

    @staticmethod
    def datos_validados(
        nombre: Optional[str], deporte_id: Optional[int], ciudad: Optional[str], fecha_fundacion: Any
    ) -> Registro:
        return {
            "nombre": texto_obligatorio(nombre, "El nombre del equipo es obligatorio"),
            "deporte_id": registro_existente(DeporteRepository, deporte_id, "el deporte")["id"],
            "ciudad": texto_obligatorio(ciudad, "La ciudad del equipo es obligatoria"),
            "fecha_fundacion": fecha_fundacion_valida(fecha_fundacion),
        }

    @staticmethod
    def validar_nombre_unico(nombre: str, excluir_id: Optional[int] = None) -> None:
        existente = EquipoRepository.get_by_nombre(nombre)
        if existente and existente["id"] != excluir_id:
            raise ValidationError(f"Ya existe un equipo con el nombre '{nombre}'")


NIVELES_ARBITRO = {"provincial": "Provincial", "nacional": "Nacional", "internacional": "Internacional"}


def asignaciones_vigentes(arbitro_id: int) -> list[Registro]:
    ahora = timezone.now()
    return [
        asignacion
        for asignacion in AsignacionArbitroRepository.get_by_arbitro(arbitro_id)
        if asignacion["evento"]["fecha"] >= ahora
    ]


def evento_a_la_misma_hora(arbitro_id: int, fecha: datetime, excluir_evento_id: Optional[int] = None) -> Optional[Registro]:
    for asignacion in AsignacionArbitroRepository.get_by_arbitro(arbitro_id):
        evento = asignacion["evento"]
        if evento["id"] != excluir_evento_id and mismo_minuto(evento["fecha"], fecha):
            return evento
    return None


def validar_cambio_de_evento_con_arbitros(evento: Registro, deporte_id: int, fecha: datetime) -> None:
    cambia_deporte = deporte_id != evento["deporte_id"]
    cambia_fecha = not mismo_minuto(fecha, evento["fecha"])
    if not (cambia_deporte or cambia_fecha):
        return
    asignaciones = AsignacionArbitroRepository.get_by_evento(evento["id"])
    if not asignaciones:
        return
    if cambia_deporte:
        raise ValidationError(
            "No se puede cambiar el deporte de un evento con árbitros asignados. Anule primero esas asignaciones"
        )
    for asignacion in asignaciones:
        choque = evento_a_la_misma_hora(asignacion["arbitro_id"], fecha, excluir_evento_id=evento["id"])
        if choque:
            raise ValidationError(
                f"No se puede mover el evento: el árbitro '{asignacion['arbitro']['nombre_completo']}' "
                f"ya tiene asignado '{choque['nombre']}' a esa misma hora"
            )


class ArbitroService:
    @staticmethod
    def obtener_todos(deporte: Optional[str] = None) -> list[Registro]:
        return ArbitroRepository.get_by_deporte(deporte) if deporte else ArbitroRepository.get_all()

    @staticmethod
    def obtener_por_id(arbitro_id: int) -> Optional[Registro]:
        return ArbitroRepository.get_by_id(arbitro_id)

    @staticmethod
    def crear(
        nombre: Optional[str] = None,
        apellido: Optional[str] = None,
        documento: Optional[str] = None,
        deporte_id: Optional[int] = None,
        nivel: Optional[str] = None,
    ) -> Registro:
        datos = ArbitroService.datos_validados(nombre, apellido, documento, deporte_id, nivel)
        ArbitroService.validar_documento_unico(datos["documento"])
        return ArbitroRepository.create(**datos)

    @staticmethod
    def actualizar(
        arbitro_id: int,
        nombre: Optional[str] = None,
        apellido: Optional[str] = None,
        documento: Optional[str] = None,
        deporte_id: Optional[int] = None,
        nivel: Optional[str] = None,
    ) -> Registro:
        arbitro = registro_existente(ArbitroRepository, arbitro_id, "el árbitro")
        datos = ArbitroService.datos_validados(nombre, apellido, documento, deporte_id, nivel)
        ArbitroService.validar_documento_unico(datos["documento"], excluir_id=arbitro["id"])
        if datos["deporte_id"] != arbitro["deporte_id"] and asignaciones_vigentes(arbitro["id"]):
            raise ValidationError(
                f"No se puede cambiar el deporte de '{arbitro['nombre_completo']}' porque tiene eventos "
                "próximos asignados. Anule primero esas asignaciones"
            )
        return ArbitroRepository.update(arbitro, **datos)

    @staticmethod
    def eliminar(arbitro_id: int) -> bool:
        arbitro = registro_existente(ArbitroRepository, arbitro_id, "el árbitro")
        vigentes = asignaciones_vigentes(arbitro_id)
        if vigentes:
            raise ValidationError(
                f"No se puede eliminar a '{arbitro['nombre_completo']}' porque tiene "
                f"{len(vigentes)} evento(s) próximo(s) asignado(s). Anule primero esas asignaciones"
            )
        return ArbitroRepository.delete(arbitro_id)

    @staticmethod
    def datos_validados(
        nombre: Optional[str],
        apellido: Optional[str],
        documento: Optional[str],
        deporte_id: Optional[int],
        nivel: Optional[str],
    ) -> Registro:
        documento_limpio = texto_obligatorio(documento, "El documento del árbitro es obligatorio").upper()
        if not documento_limpio.isalnum():
            raise ValidationError("El documento solo puede contener letras y números")
        nivel_limpio = (nivel or "").strip().lower()
        if nivel_limpio not in NIVELES_ARBITRO:
            raise ValidationError(f"El nivel debe ser uno de: {', '.join(NIVELES_ARBITRO.values())}")
        return {
            "nombre": texto_obligatorio(nombre, "El nombre del árbitro es obligatorio"),
            "apellido": texto_obligatorio(apellido, "El apellido del árbitro es obligatorio"),
            "documento": documento_limpio,
            "deporte_id": registro_existente(DeporteRepository, deporte_id, "el deporte")["id"],
            "nivel": nivel_limpio,
        }

    @staticmethod
    def validar_documento_unico(documento: str, excluir_id: Optional[int] = None) -> None:
        existente = ArbitroRepository.get_by_documento(documento)
        if existente and existente["id"] != excluir_id:
            raise ValidationError(f"Ya existe un árbitro con el documento '{documento}'")


class AsignacionArbitroService:
    @staticmethod
    def obtener_todos(evento: Optional[str] = None, arbitro: Optional[str] = None) -> list[Registro]:
        filtros = {"evento": evento, "arbitro": arbitro}
        return AsignacionArbitroRepository.get_all(**{clave: valor for clave, valor in filtros.items() if valor})

    @staticmethod
    def obtener_por_id(asignacion_id: int) -> Optional[Registro]:
        return AsignacionArbitroRepository.get_by_id(asignacion_id)

    @staticmethod
    def crear(evento_id: Optional[int] = None, arbitro_id: Optional[int] = None) -> Registro:
        evento = registro_existente(EventoRepository, evento_id, "el evento")
        arbitro = registro_existente(ArbitroRepository, arbitro_id, "el árbitro")
        if evento["fecha"] < timezone.now():
            raise ValidationError("No se pueden asignar árbitros a eventos que ya se realizaron")
        if arbitro["deporte_id"] != evento["deporte_id"]:
            raise ValidationError(
                f"'{arbitro['nombre_completo']}' es árbitro de {arbitro['deporte']['nombre']} y solo puede "
                f"arbitrar eventos de su deporte; '{evento['nombre']}' es de {evento['deporte']['nombre']}"
            )
        asignados = AsignacionArbitroRepository.get_by_evento(evento["id"])
        if any(asignacion["arbitro_id"] == arbitro["id"] for asignacion in asignados):
            raise ValidationError(f"'{arbitro['nombre_completo']}' ya está asignado a este evento")
        choque = evento_a_la_misma_hora(arbitro["id"], evento["fecha"])
        if choque:
            raise ValidationError(
                f"'{arbitro['nombre_completo']}' ya tiene asignado el evento '{choque['nombre']}' a la misma hora"
            )
        return AsignacionArbitroRepository.create(evento_id=evento["id"], arbitro_id=arbitro["id"])

    @staticmethod
    def eliminar(asignacion_id: int) -> bool:
        asignacion = registro_existente(AsignacionArbitroRepository, asignacion_id, "la asignación")
        if asignacion["evento"]["fecha"] < timezone.now():
            raise ValidationError("No se puede anular la asignación de un evento que ya se realizó")
        return AsignacionArbitroRepository.delete(asignacion_id)
