import json
from datetime import date, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from .comunicacion import NodoNoDisponible
from .repositorios_remotos import (
    ArbitroRepository,
    AsignacionArbitroRepository,
    DeporteRepository,
    EquipoRepository,
    EventoRepository,
    InscripcionRepository,
    ParticipanteRepository,
    SedeRepository,
)
from .services import (
    ArbitroService,
    AsignacionArbitroService,
    DeporteService,
    EquipoService,
    EventoService,
    InscripcionService,
    ParticipanteService,
)


def en_dias(dias: int) -> datetime:
    return timezone.now() + timedelta(days=dias)


def un_evento(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 1,
        "nombre": "Final",
        "deporte_id": 1,
        "fecha": en_dias(3),
        "sede_id": 1,
        "sede": {"id": 1, "nombre": "Estadio", "ciudad": "Guayaquil", "capacidad": 1000},
        "descripcion": None,
        "cupo_maximo": None,
        "total_inscritos": 0,
        **cambios,
    }


def un_participante(**cambios: Any) -> dict[str, Any]:
    return {"id": 7, "nombre": "Ana", "apellido": "Paz", "nombre_completo": "Ana Paz", "email": "ana@correo.com", **cambios}


def una_inscripcion(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 3,
        "evento_id": 1,
        "participante_id": 7,
        "numero_inscripcion": "EV001-0001",
        "evento": {"id": 1, "nombre": "Final", "fecha": en_dias(3)},
        **cambios,
    }


class DeporteServiceTests(SimpleTestCase):
    @patch.object(DeporteRepository, "create", side_effect=lambda **datos: {"id": 1, **datos})
    @patch.object(DeporteRepository, "get_by_nombre", return_value=None)
    def test_crear_limpia_espacios(self, _buscar: MagicMock, crear: MagicMock) -> None:
        DeporteService.crear(nombre="  Fútbol ", descripcion="   ")

        crear.assert_called_once_with(nombre="Fútbol", descripcion=None)

    def test_crear_sin_nombre_falla(self) -> None:
        with self.assertRaisesMessage(ValidationError, "El nombre del deporte es obligatorio"):
            DeporteService.crear(nombre="   ")

    @patch.object(DeporteRepository, "get_by_nombre", return_value={"id": 2, "nombre": "Fútbol"})
    def test_crear_con_nombre_repetido_falla(self, _buscar: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe un deporte"):
            DeporteService.crear(nombre="fútbol")

    @patch.object(DeporteRepository, "update", side_effect=lambda objeto, **cambios: {**objeto, **cambios})
    @patch.object(DeporteRepository, "get_by_nombre", return_value={"id": 1, "nombre": "Fútbol"})
    @patch.object(DeporteRepository, "get_by_id", return_value={"id": 1, "nombre": "Fútbol"})
    def test_actualizar_conservando_su_propio_nombre(self, *_simulados: MagicMock) -> None:
        self.assertEqual(DeporteService.actualizar(1, nombre="Fútbol", descripcion="Once")["descripcion"], "Once")

    @patch.object(DeporteRepository, "delete")
    @patch.object(EventoRepository, "get_by_deporte", return_value=[un_evento()])
    @patch.object(DeporteRepository, "get_by_id", return_value={"id": 1, "nombre": "Fútbol"})
    def test_no_elimina_deporte_con_eventos(self, _obtener: MagicMock, _eventos: MagicMock, borrar: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "tiene eventos asociados"):
            DeporteService.eliminar(1)
        borrar.assert_not_called()

    @patch.object(DeporteRepository, "get_by_id", return_value=None)
    def test_eliminar_inexistente_falla(self, _obtener: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se encontró el deporte"):
            DeporteService.eliminar(99)


class ParticipanteServiceTests(SimpleTestCase):
    @patch.object(ParticipanteRepository, "create", side_effect=lambda **datos: datos)
    @patch.object(ParticipanteRepository, "get_by_email", return_value=None)
    def test_crear_normaliza_email(self, _buscar: MagicMock, crear: MagicMock) -> None:
        ParticipanteService.crear(nombre="Ana", apellido="Paz", email=" ANA@Correo.com ")

        self.assertEqual(crear.call_args.kwargs["email"], "ana@correo.com")

    def test_email_invalido_falla(self) -> None:
        with self.assertRaisesMessage(ValidationError, "El email no tiene un formato válido"):
            ParticipanteService.crear(nombre="Ana", apellido="Paz", email="ana@")

    @patch.object(ParticipanteRepository, "get_by_email", return_value=un_participante(id=8))
    @patch.object(ParticipanteRepository, "get_by_id", return_value=un_participante())
    def test_actualizar_con_email_de_otro_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe un participante"):
            ParticipanteService.actualizar(7, nombre="Ana", apellido="Paz", email="ana@correo.com")

    @patch.object(ParticipanteRepository, "delete")
    @patch.object(InscripcionRepository, "get_by_participante", return_value=[una_inscripcion()])
    @patch.object(ParticipanteRepository, "get_by_id", return_value=un_participante())
    def test_no_elimina_participante_con_inscripciones_proximas(
        self, _obtener: MagicMock, _inscripciones: MagicMock, borrar: MagicMock
    ) -> None:
        with self.assertRaisesMessage(ValidationError, "Anule primero esas inscripciones"):
            ParticipanteService.eliminar(7)
        borrar.assert_not_called()

    @patch.object(ParticipanteRepository, "delete", return_value=True)
    @patch.object(
        InscripcionRepository,
        "get_by_participante",
        return_value=[una_inscripcion(evento={"id": 1, "nombre": "Final", "fecha": en_dias(-3)})],
    )
    @patch.object(ParticipanteRepository, "get_by_id", return_value=un_participante())
    def test_elimina_participante_con_solo_eventos_pasados(self, *_simulados: MagicMock) -> None:
        self.assertTrue(ParticipanteService.eliminar(7))


@patch.object(DeporteRepository, "get_by_id", return_value={"id": 1, "nombre": "Fútbol"})
class EventoServiceTests(SimpleTestCase):
    def setUp(self) -> None:
        sede = {"id": 1, "nombre": "Estadio", "capacidad": 1000}
        for simulado in (
            patch.object(SedeRepository, "get_by_id", return_value=sede),
            patch.object(EventoRepository, "get_by_sede", return_value=[]),
        ):
            simulado.start()
            self.addCleanup(simulado.stop)

    def datos_evento(self, **cambios: Any) -> dict[str, Any]:
        return {"nombre": "Final", "deporte_id": 1, "fecha": en_dias(3), "sede_id": 1, **cambios}

    @patch.object(EventoRepository, "create", side_effect=lambda **datos: datos)
    def test_crear_evento_valido(self, crear: MagicMock, _deporte: MagicMock) -> None:
        EventoService.crear(**self.datos_evento(cupo_maximo=20))

        self.assertEqual(crear.call_args.kwargs["cupo_maximo"], 20)

    def test_crear_en_el_pasado_falla(self, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se pueden crear eventos en el pasado"):
            EventoService.crear(**self.datos_evento(fecha=en_dias(-1)))

    def test_crear_sin_fecha_falla(self, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "La fecha del evento es obligatoria"):
            EventoService.crear(**self.datos_evento(fecha="no es fecha"))

    def test_cupo_invalido_falla(self, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "El cupo máximo debe ser"):
            EventoService.crear(**self.datos_evento(cupo_maximo=0))

    def test_deporte_inexistente_falla(self, deporte: MagicMock) -> None:
        deporte.return_value = None
        with self.assertRaisesMessage(ValidationError, "No se encontró el deporte"):
            EventoService.crear(**self.datos_evento())

    @patch.object(EventoRepository, "update", side_effect=lambda objeto, **cambios: {**objeto, **cambios})
    @patch.object(EventoRepository, "get_by_id")
    def test_editar_evento_pasado_sin_mover_la_fecha(
        self, obtener: MagicMock, _actualizar: MagicMock, _deporte: MagicMock
    ) -> None:
        fecha_pasada = en_dias(-10)
        obtener.return_value = un_evento(fecha=fecha_pasada)

        actualizado = EventoService.actualizar(1, **self.datos_evento(fecha=fecha_pasada, descripcion="Crónica"))

        self.assertEqual(actualizado["descripcion"], "Crónica")

    @patch.object(EventoRepository, "get_by_id", return_value=un_evento())
    def test_mover_evento_al_pasado_falla(self, _obtener: MagicMock, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se puede cambiar la fecha del evento al pasado"):
            EventoService.actualizar(1, **self.datos_evento(fecha=en_dias(-1)))

    @patch.object(EventoRepository, "get_by_id", return_value=un_evento(total_inscritos=5))
    def test_cupo_menor_que_inscritos_falla(self, _obtener: MagicMock, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "no puede ser menor que los 5"):
            EventoService.actualizar(1, **self.datos_evento(cupo_maximo=3))

    @patch.object(
        EventoRepository,
        "get_futuros",
        return_value=[un_evento(id=2, fecha=en_dias(9)), un_evento(id=3, fecha=en_dias(1))],
    )
    def test_proximos_ordenados_por_fecha(self, _futuros: MagicMock, _deporte: MagicMock) -> None:
        self.assertEqual([evento["id"] for evento in EventoService.obtener_proximos()], [3, 2])

    @patch.object(
        EventoRepository,
        "get_futuros",
        return_value=[
            un_evento(id=2, fecha=en_dias(1), cupo_maximo=2, total_inscritos=2),
            un_evento(id=3, fecha=en_dias(2), cupo_maximo=2, total_inscritos=1),
            un_evento(id=4, fecha=en_dias(3)),
        ],
    )
    def test_abiertos_a_inscripcion_excluye_eventos_llenos(self, _futuros: MagicMock, _deporte: MagicMock) -> None:
        self.assertEqual([evento["id"] for evento in EventoService.obtener_abiertos_a_inscripcion()], [3, 4])

    @patch.object(EventoRepository, "get_by_id", return_value=un_evento(fecha=en_dias(-1)))
    def test_evento_pasado_no_esta_abierto_a_inscripcion(self, _obtener: MagicMock, _deporte: MagicMock) -> None:
        self.assertFalse(EventoService.obtener_por_id(1)["inscripcion_abierta"])

    @patch.object(EventoRepository, "get_by_id", return_value=None)
    def test_evento_inexistente_devuelve_none(self, _obtener: MagicMock, _deporte: MagicMock) -> None:
        self.assertIsNone(EventoService.obtener_por_id(9))


@patch.object(ParticipanteRepository, "get_by_id", return_value=un_participante())
class InscripcionServiceTests(SimpleTestCase):
    @patch.object(InscripcionRepository, "create", side_effect=lambda **datos: datos)
    @patch.object(
        InscripcionRepository,
        "get_by_evento",
        return_value=[
            una_inscripcion(participante_id=1, numero_inscripcion="EV001-0001"),
            una_inscripcion(participante_id=2, numero_inscripcion="EV001-0003"),
        ],
    )
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento())
    def test_genera_numero_de_inscripcion_libre(self, *_simulados: MagicMock) -> None:
        inscripcion = InscripcionService.crear(evento_id=1, participante_id=7)

        self.assertEqual(inscripcion["numero_inscripcion"], "EV001-0004")

    @patch.object(InscripcionRepository, "create", side_effect=lambda **datos: datos)
    @patch.object(InscripcionRepository, "get_by_evento", return_value=[])
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento())
    def test_respeta_numero_solicitado(self, *_simulados: MagicMock) -> None:
        inscripcion = InscripcionService.crear(evento_id=1, participante_id=7, numero_inscripcion=" A-15 ")

        self.assertEqual(inscripcion["numero_inscripcion"], "A-15")

    @patch.object(InscripcionRepository, "get_by_evento", return_value=[una_inscripcion(participante_id=1)])
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento())
    def test_numero_solicitado_repetido_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "ya está asignado"):
            InscripcionService.crear(evento_id=1, participante_id=7, numero_inscripcion="EV001-0001")

    @patch.object(EventoRepository, "get_by_id", return_value=un_evento(fecha=en_dias(-1)))
    def test_evento_pasado_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "eventos pasados"):
            InscripcionService.crear(evento_id=1, participante_id=7)

    @patch.object(InscripcionRepository, "get_by_evento", return_value=[una_inscripcion()])
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento())
    def test_participante_ya_inscrito_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "ya está inscrito"):
            InscripcionService.crear(evento_id=1, participante_id=7)

    @patch.object(InscripcionRepository, "get_by_evento", return_value=[una_inscripcion(participante_id=1)])
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento(cupo_maximo=1))
    def test_cupo_lleno_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "alcanzó su cupo máximo de 1"):
            InscripcionService.crear(evento_id=1, participante_id=7)

    @patch.object(EventoRepository, "get_by_id", return_value=None)
    def test_evento_inexistente_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se encontró el evento"):
            InscripcionService.crear(evento_id=99, participante_id=7)

    @patch.object(InscripcionRepository, "delete", return_value=True)
    @patch.object(InscripcionRepository, "get_by_id", return_value=una_inscripcion())
    def test_anular_inscripcion_de_evento_proximo(self, *_simulados: MagicMock) -> None:
        self.assertTrue(InscripcionService.eliminar(3))

    @patch.object(
        InscripcionRepository,
        "get_by_id",
        return_value=una_inscripcion(evento={"id": 1, "nombre": "Final", "fecha": en_dias(-1)}),
    )
    def test_no_anula_inscripcion_de_evento_realizado(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "ya se realizó"):
            InscripcionService.eliminar(3)

    @patch.object(InscripcionRepository, "get_all", return_value=[])
    def test_listar_solo_envia_filtros_con_valor(self, listar: MagicMock, _participante: MagicMock) -> None:
        InscripcionService.obtener_todos(evento="1", participante=None)

        listar.assert_called_once_with(evento="1")


class ApiNegocioTests(SimpleTestCase):
    def enviar_json(self, metodo: str, ruta: str, datos: dict[str, Any]) -> Any:
        return getattr(self.client, metodo)(ruta, data=json.dumps(datos), content_type="application/json")

    @patch.object(DeporteService, "crear", side_effect=ValidationError("Ya existe un deporte con el nombre 'X'"))
    def test_regla_de_negocio_devuelve_400_con_mensaje(self, _crear: MagicMock) -> None:
        respuesta = self.enviar_json("post", "/api/deportes/", {"nombre": "X"})

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.json()["error"], "Ya existe un deporte con el nombre 'X'")

    @patch.object(DeporteService, "obtener_todos", side_effect=NodoNoDisponible("No se pudo conectar"))
    def test_capa_de_datos_caida_devuelve_503(self, _listar: MagicMock) -> None:
        self.assertEqual(self.client.get("/api/deportes/").status_code, 503)

    @patch.object(EventoService, "crear", side_effect=lambda **datos: {"id": 1, **datos})
    def test_post_completa_campos_faltantes_y_convierte_fechas(self, crear: MagicMock) -> None:
        respuesta = self.enviar_json("post", "/api/eventos/", {"nombre": "Final", "fecha": "2026-12-20T15:30:00Z"})

        self.assertEqual(respuesta.status_code, 201)
        self.assertIsNone(crear.call_args.kwargs["sede_id"])
        self.assertIsInstance(crear.call_args.kwargs["fecha"], datetime)

    def test_json_invalido_devuelve_400(self) -> None:
        respuesta = self.client.post("/api/deportes/", data="[1, 2", content_type="application/json")

        self.assertEqual(respuesta.status_code, 400)

    def test_cuerpo_que_no_es_utf8_devuelve_400(self) -> None:
        cuerpo_windows_1252 = '{"nombre": "Fútbol"}'.encode("cp1252")

        respuesta = self.client.post("/api/deportes/", data=cuerpo_windows_1252, content_type="application/json")

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("JSON", respuesta.json()["error"])

    @patch.object(EventoService, "obtener_por_id", return_value=None)
    def test_elemento_inexistente_devuelve_404(self, _obtener: MagicMock) -> None:
        self.assertEqual(self.client.get("/api/eventos/9/").status_code, 404)

    @patch.object(EventoService, "actualizar", side_effect=lambda pk, **datos: {"id": pk, **datos})
    def test_put_actualiza(self, _actualizar: MagicMock) -> None:
        respuesta = self.enviar_json("put", "/api/eventos/4/", {"nombre": "Semifinal"})

        self.assertEqual(respuesta.json()["nombre"], "Semifinal")

    def test_inscripciones_no_se_modifican(self) -> None:
        self.assertEqual(self.enviar_json("put", "/api/inscripciones/1/", {}).status_code, 405)

    @patch.object(InscripcionService, "eliminar", return_value=True)
    def test_delete_devuelve_204(self, eliminar: MagicMock) -> None:
        self.assertEqual(self.client.delete("/api/inscripciones/3/").status_code, 204)
        eliminar.assert_called_once_with(3)

    @patch.object(EventoService, "obtener_proximos", return_value=[])
    def test_eventos_proximos(self, _proximos: MagicMock) -> None:
        self.assertEqual(self.client.get("/api/eventos/proximos/").json(), [])

    @patch("eventos.repositorios_remotos.ClienteHttp.obtener", side_effect=NodoNoDisponible("sin conexión"))
    def test_salud_informa_capa_de_datos_caida(self, _obtener: MagicMock) -> None:
        datos = self.client.get("/api/salud/").json()

        self.assertEqual(datos["estado"], "ok")
        self.assertEqual(datos["capa_datos"]["estado"], "caído")

    @patch.object(EventoService, "obtener_abiertos_a_inscripcion", return_value=[{"id": 3}])
    def test_eventos_abiertos(self, _abiertos: MagicMock) -> None:
        self.assertEqual(self.client.get("/api/eventos/abiertos/").json(), [{"id": 3}])


FUTBOL = {"id": 1, "nombre": "Fútbol"}


def un_equipo(**cambios: Any) -> dict[str, Any]:
    return {"id": 5, "nombre": "Leones", "deporte_id": 1, "ciudad": "Quito", "fecha_fundacion": None, **cambios}


@patch.object(DeporteRepository, "get_by_id", return_value=FUTBOL)
class EquipoServiceTests(SimpleTestCase):
    @patch.object(EquipoRepository, "create", side_effect=lambda **datos: {"id": 5, **datos})
    @patch.object(EquipoRepository, "get_by_nombre", return_value=None)
    def test_crear_limpia_espacios(self, _buscar: MagicMock, crear: MagicMock, _deporte: MagicMock) -> None:
        EquipoService.crear(nombre="  Leones ", deporte_id=1, ciudad=" Quito ", fecha_fundacion=date(2000, 5, 10))

        crear.assert_called_once_with(
            nombre="Leones", deporte_id=1, ciudad="Quito", fecha_fundacion=date(2000, 5, 10)
        )

    def test_nombre_y_ciudad_son_obligatorios(self, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "El nombre del equipo es obligatorio"):
            EquipoService.crear(nombre="  ", deporte_id=1, ciudad="Quito")
        with self.assertRaisesMessage(ValidationError, "La ciudad del equipo es obligatoria"):
            EquipoService.crear(nombre="Leones", deporte_id=1, ciudad="")

    def test_deporte_inexistente_falla(self, deporte: MagicMock) -> None:
        deporte.return_value = None
        with self.assertRaisesMessage(ValidationError, "No se encontró el deporte"):
            EquipoService.crear(nombre="Leones", deporte_id=99, ciudad="Quito")

    @patch.object(EquipoRepository, "get_by_nombre", return_value=un_equipo(id=8))
    def test_nombre_repetido_falla(self, _buscar: MagicMock, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe un equipo con el nombre 'leones'"):
            EquipoService.crear(nombre="leones", deporte_id=1, ciudad="Quito")

    @patch.object(EquipoRepository, "get_by_nombre", return_value=None)
    def test_fecha_de_fundacion_futura_o_invalida_falla(self, _buscar: MagicMock, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "no puede estar en el futuro"):
            EquipoService.crear(
                nombre="Leones", deporte_id=1, ciudad="Quito", fecha_fundacion=timezone.localdate() + timedelta(days=1)
            )
        with self.assertRaisesMessage(ValidationError, "formato válido"):
            EquipoService.crear(nombre="Leones", deporte_id=1, ciudad="Quito", fecha_fundacion="ayer")

    @patch.object(EquipoRepository, "update", side_effect=lambda objeto, **cambios: {**objeto, **cambios})
    @patch.object(EquipoRepository, "get_by_nombre", return_value=un_equipo())
    @patch.object(EquipoRepository, "get_by_id", return_value=un_equipo(fecha_fundacion=date(2000, 1, 1)))
    def test_actualizar_conserva_su_nombre_y_puede_borrar_la_fecha(self, *_simulados: MagicMock) -> None:
        actualizado = EquipoService.actualizar(5, nombre="Leones", deporte_id=1, ciudad="Cuenca", fecha_fundacion=None)

        self.assertEqual(actualizado["ciudad"], "Cuenca")
        self.assertIsNone(actualizado["fecha_fundacion"])

    @patch.object(EquipoRepository, "get_by_nombre", return_value=un_equipo(id=8, nombre="Tigres"))
    @patch.object(EquipoRepository, "get_by_id", return_value=un_equipo())
    def test_actualizar_con_nombre_de_otro_equipo_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe un equipo"):
            EquipoService.actualizar(5, nombre="Tigres", deporte_id=1, ciudad="Quito")

    @patch.object(EquipoRepository, "get_by_id", return_value=None)
    def test_eliminar_inexistente_falla(self, _obtener: MagicMock, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se encontró el equipo"):
            EquipoService.eliminar(99)

    @patch.object(EquipoRepository, "get_by_deporte", return_value=[un_equipo()])
    @patch.object(EquipoRepository, "get_all")
    def test_listar_por_deporte(self, listar: MagicMock, por_deporte: MagicMock, _deporte: MagicMock) -> None:
        self.assertEqual(EquipoService.obtener_todos(deporte="1"), [un_equipo()])
        por_deporte.assert_called_once_with("1")
        listar.assert_not_called()


class DeporteConEquiposTests(SimpleTestCase):
    @patch.object(DeporteRepository, "delete")
    @patch.object(EquipoRepository, "get_by_deporte", return_value=[un_equipo()])
    @patch.object(EventoRepository, "get_by_deporte", return_value=[])
    @patch.object(DeporteRepository, "get_by_id", return_value=FUTBOL)
    def test_no_elimina_deporte_con_equipos(self, *simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "tiene equipos asociados"):
            DeporteService.eliminar(1)
        simulados[-1].assert_not_called()

    @patch.object(DeporteRepository, "delete", return_value=True)
    @patch.object(ArbitroRepository, "get_by_deporte", return_value=[])
    @patch.object(EquipoRepository, "get_by_deporte", return_value=[])
    @patch.object(EventoRepository, "get_by_deporte", return_value=[])
    @patch.object(DeporteRepository, "get_by_id", return_value=FUTBOL)
    def test_elimina_deporte_sin_eventos_ni_equipos(self, *_simulados: MagicMock) -> None:
        self.assertTrue(DeporteService.eliminar(1))


class ApiEquiposTests(SimpleTestCase):
    @patch.object(EquipoService, "crear", side_effect=lambda **datos: {"id": 5, **datos})
    def test_post_convierte_fecha_de_fundacion(self, crear: MagicMock) -> None:
        cuerpo = json.dumps({"nombre": "Leones", "deporte_id": 1, "ciudad": "Quito", "fecha_fundacion": "2000-05-10"})

        respuesta = self.client.post("/api/equipos/", data=cuerpo, content_type="application/json")

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(crear.call_args.kwargs["fecha_fundacion"], date(2000, 5, 10))

    @patch.object(EquipoService, "obtener_todos", return_value=[])
    def test_get_pasa_el_filtro_de_deporte(self, listar: MagicMock) -> None:
        self.client.get("/api/equipos/", {"deporte": "1"})

        listar.assert_called_once_with(deporte="1")


def un_arbitro(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 9,
        "nombre": "Luis",
        "apellido": "Mora",
        "nombre_completo": "Luis Mora",
        "documento": "0102030405",
        "deporte_id": 1,
        "deporte": FUTBOL,
        "nivel": "nacional",
        **cambios,
    }


def evento_de_futbol(**cambios: Any) -> dict[str, Any]:
    return un_evento(deporte={"id": 1, "nombre": "Fútbol"}, **cambios)


def una_asignacion(evento: dict[str, Any], **cambios: Any) -> dict[str, Any]:
    return {
        "id": 20,
        "evento_id": evento["id"],
        "arbitro_id": 9,
        "evento": evento,
        "arbitro": {"id": 9, "nombre_completo": "Luis Mora", "documento": "0102030405"},
        **cambios,
    }


DATOS_ARBITRO = {"nombre": " Luis ", "apellido": " Mora ", "documento": " ab123 ", "deporte_id": 1, "nivel": "Nacional"}


@patch.object(DeporteRepository, "get_by_id", return_value=FUTBOL)
class ArbitroServiceTests(SimpleTestCase):
    @patch.object(ArbitroRepository, "create", side_effect=lambda **datos: {"id": 9, **datos})
    @patch.object(ArbitroRepository, "get_by_documento", return_value=None)
    def test_crear_normaliza_los_datos(self, _buscar: MagicMock, crear: MagicMock, _deporte: MagicMock) -> None:
        ArbitroService.crear(**DATOS_ARBITRO)

        crear.assert_called_once_with(nombre="Luis", apellido="Mora", documento="AB123", deporte_id=1, nivel="nacional")

    def test_campos_obligatorios_y_nivel_valido(self, _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "El documento del árbitro es obligatorio"):
            ArbitroService.crear(**{**DATOS_ARBITRO, "documento": " "})
        with self.assertRaisesMessage(ValidationError, "solo puede contener letras y números"):
            ArbitroService.crear(**{**DATOS_ARBITRO, "documento": "01-02"})
        with self.assertRaisesMessage(ValidationError, "El nivel debe ser uno de"):
            ArbitroService.crear(**{**DATOS_ARBITRO, "nivel": "mundial"})
        with self.assertRaisesMessage(ValidationError, "El apellido del árbitro es obligatorio"):
            ArbitroService.crear(**{**DATOS_ARBITRO, "apellido": ""})

    @patch.object(ArbitroRepository, "get_by_documento", return_value=un_arbitro(id=3, documento="AB123"))
    def test_documento_repetido_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe un árbitro con el documento 'AB123'"):
            ArbitroService.crear(**DATOS_ARBITRO)

    @patch.object(AsignacionArbitroRepository, "get_by_arbitro", return_value=[una_asignacion(evento_de_futbol())])
    @patch.object(ArbitroRepository, "get_by_documento", return_value=None)
    @patch.object(ArbitroRepository, "get_by_id", return_value=un_arbitro())
    def test_no_cambia_de_deporte_con_eventos_proximos(self, *simulados: MagicMock) -> None:
        simulados[-1].return_value = {"id": 2, "nombre": "Tenis"}
        with self.assertRaisesMessage(ValidationError, "No se puede cambiar el deporte"):
            ArbitroService.actualizar(9, **{**DATOS_ARBITRO, "deporte_id": 2})

    @patch.object(ArbitroRepository, "delete")
    @patch.object(AsignacionArbitroRepository, "get_by_arbitro", return_value=[una_asignacion(evento_de_futbol())])
    @patch.object(ArbitroRepository, "get_by_id", return_value=un_arbitro())
    def test_no_elimina_con_eventos_proximos(self, _obtener: MagicMock, _asig: MagicMock, borrar: MagicMock,
                                             _deporte: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "tiene 1 evento(s) próximo(s) asignado(s)"):
            ArbitroService.eliminar(9)
        borrar.assert_not_called()

    @patch.object(ArbitroRepository, "delete", return_value=True)
    @patch.object(AsignacionArbitroRepository, "get_by_arbitro",
                  return_value=[una_asignacion(evento_de_futbol(fecha=en_dias(-2)))])
    @patch.object(ArbitroRepository, "get_by_id", return_value=un_arbitro())
    def test_elimina_si_solo_tiene_eventos_pasados(self, *_simulados: MagicMock) -> None:
        self.assertTrue(ArbitroService.eliminar(9))


@patch.object(ArbitroRepository, "get_by_id", return_value=un_arbitro())
class AsignacionArbitroServiceTests(SimpleTestCase):
    def asignar(self, evento: dict[str, Any], asignados: list, del_arbitro: list) -> MagicMock:
        with patch.object(EventoRepository, "get_by_id", return_value=evento), \
             patch.object(AsignacionArbitroRepository, "get_by_evento", return_value=asignados), \
             patch.object(AsignacionArbitroRepository, "get_by_arbitro", return_value=del_arbitro), \
             patch.object(AsignacionArbitroRepository, "create", side_effect=lambda **datos: datos) as crear:
            AsignacionArbitroService.crear(evento_id=evento["id"], arbitro_id=9)
        return crear

    def test_asigna_arbitro_del_mismo_deporte(self, _arbitro: MagicMock) -> None:
        crear = self.asignar(evento_de_futbol(), [], [])

        crear.assert_called_once_with(evento_id=1, arbitro_id=9)

    def test_solo_arbitra_eventos_de_su_deporte(self, _arbitro: MagicMock) -> None:
        evento_tenis = un_evento(deporte_id=2, deporte={"id": 2, "nombre": "Tenis"})
        with self.assertRaisesMessage(ValidationError, "solo puede arbitrar eventos de su deporte"):
            self.asignar(evento_tenis, [], [])

    def test_no_dos_eventos_a_la_misma_hora(self, _arbitro: MagicMock) -> None:
        fecha = en_dias(4)
        otro = evento_de_futbol(id=2, nombre="Semifinal", fecha=fecha.replace(second=30))
        with self.assertRaisesMessage(ValidationError, "ya tiene asignado el evento 'Semifinal' a la misma hora"):
            self.asignar(evento_de_futbol(fecha=fecha), [], [una_asignacion(otro)])

    def test_otra_hora_si_se_permite(self, _arbitro: MagicMock) -> None:
        otro = evento_de_futbol(id=2, fecha=en_dias(4) + timedelta(hours=3))
        self.assertTrue(self.asignar(evento_de_futbol(fecha=en_dias(4)), [], [una_asignacion(otro)]).called)

    def test_eventos_separados_por_menos_de_una_hora_chocan(self, _arbitro: MagicMock) -> None:
        fecha = en_dias(4)
        otro = evento_de_futbol(id=2, nombre="Semifinal", fecha=fecha + timedelta(minutes=30))
        with self.assertRaisesMessage(ValidationError, "ya tiene asignado el evento 'Semifinal' a la misma hora"):
            self.asignar(evento_de_futbol(fecha=fecha), [], [una_asignacion(otro)])

    def test_no_se_asigna_dos_veces(self, _arbitro: MagicMock) -> None:
        evento = evento_de_futbol()
        with self.assertRaisesMessage(ValidationError, "ya está asignado a este evento"):
            self.asignar(evento, [una_asignacion(evento)], [])

    def test_no_se_asigna_a_eventos_pasados(self, _arbitro: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "ya se realizaron"):
            self.asignar(evento_de_futbol(fecha=en_dias(-1)), [], [])

    @patch.object(AsignacionArbitroRepository, "get_by_id",
                  return_value=una_asignacion(evento_de_futbol(fecha=en_dias(-1))))
    def test_no_se_anula_asignacion_de_evento_realizado(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "ya se realizó"):
            AsignacionArbitroService.eliminar(20)


@patch.object(DeporteRepository, "get_by_id", return_value=FUTBOL)
class EventoConArbitrosTests(SimpleTestCase):
    def setUp(self) -> None:
        sede = {"id": 1, "nombre": "Estadio", "capacidad": 1000}
        for simulado in (
            patch.object(SedeRepository, "get_by_id", return_value=sede),
            patch.object(EventoRepository, "get_by_sede", return_value=[]),
        ):
            simulado.start()
            self.addCleanup(simulado.stop)

    def actualizar(self, evento: dict[str, Any], asignados: list, del_arbitro: list, **cambios: Any) -> None:
        datos = {"nombre": "Final", "deporte_id": 1, "fecha": evento["fecha"], "sede_id": 1, **cambios}
        with patch.object(EventoRepository, "get_by_id", return_value=evento), \
             patch.object(AsignacionArbitroRepository, "get_by_evento", return_value=asignados), \
             patch.object(AsignacionArbitroRepository, "get_by_arbitro", return_value=del_arbitro), \
             patch.object(EventoRepository, "update", side_effect=lambda objeto, **c: {**objeto, **c}):
            EventoService.actualizar(evento["id"], **datos)

    def test_no_cambia_deporte_si_tiene_arbitros(self, deporte: MagicMock) -> None:
        deporte.return_value = {"id": 2, "nombre": "Tenis"}
        evento = evento_de_futbol()
        with self.assertRaisesMessage(ValidationError, "No se puede cambiar el deporte de un evento con árbitros"):
            self.actualizar(evento, [una_asignacion(evento)], [], deporte_id=2)

    def test_no_mueve_el_evento_a_la_hora_de_otro_del_mismo_arbitro(self, _deporte: MagicMock) -> None:
        evento = evento_de_futbol()
        otro = evento_de_futbol(id=2, nombre="Semifinal", fecha=en_dias(6))
        with self.assertRaisesMessage(ValidationError, "ya tiene asignado 'Semifinal' a esa misma hora"):
            self.actualizar(evento, [una_asignacion(evento)], [una_asignacion(evento), una_asignacion(otro)],
                            fecha=otro["fecha"])

    def test_sin_cambios_de_fecha_ni_deporte_no_consulta_asignaciones(self, _deporte: MagicMock) -> None:
        evento = evento_de_futbol()
        with patch.object(AsignacionArbitroRepository, "get_by_evento") as consulta:
            self.actualizar(evento, [], [], descripcion="Cambio de descripción")
        consulta.assert_not_called()
