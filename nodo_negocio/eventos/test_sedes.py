from datetime import datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from .repositorios_remotos import AsignacionArbitroRepository, DeporteRepository, EventoRepository, SedeRepository
from .services import EventoService, SedeService


def a_las(hora: int, minuto: int = 0, dias: int = 10) -> datetime:
    dia = timezone.localdate() + timedelta(days=dias)
    return timezone.make_aware(datetime(dia.year, dia.month, dia.day, hora, minuto))


def una_sede(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 1,
        "nombre": "Estadio Olímpico",
        "direccion": "Av. Principal",
        "ciudad": "Guayaquil",
        "capacidad": 500,
        "total_eventos": 0,
        **cambios,
    }


def un_evento_en_sede(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 9,
        "nombre": "Clásico",
        "deporte_id": 1,
        "sede_id": 1,
        "sede": {"id": 1, "nombre": "Estadio Olímpico", "ciudad": "Guayaquil", "capacidad": 500},
        "fecha": a_las(10),
        "descripcion": None,
        "cupo_maximo": None,
        "total_inscritos": 0,
        **cambios,
    }


def datos_sede(**cambios: Any) -> dict[str, Any]:
    return {"nombre": "Coliseo", "direccion": "Calle 1", "ciudad": "Quito", "capacidad": 800, **cambios}


class SedeServiceTests(SimpleTestCase):
    @patch.object(SedeRepository, "create", side_effect=lambda **datos: {"id": 1, **datos})
    @patch.object(SedeRepository, "get_by_nombre", return_value=None)
    def test_crear_limpia_espacios(self, _buscar: MagicMock, crear: MagicMock) -> None:
        SedeService.crear(**datos_sede(nombre="  Coliseo ", ciudad=" Quito "))

        crear.assert_called_once_with(nombre="Coliseo", direccion="Calle 1", ciudad="Quito", capacidad=800)

    def test_campos_de_texto_obligatorios(self) -> None:
        for campo, mensaje in (
            ("nombre", "El nombre de la sede es obligatorio"),
            ("direccion", "La dirección de la sede es obligatoria"),
            ("ciudad", "La ciudad de la sede es obligatoria"),
        ):
            with self.subTest(campo=campo), self.assertRaisesMessage(ValidationError, mensaje):
                SedeService.crear(**datos_sede(**{campo: "   "}))

    def test_capacidad_debe_ser_entero_positivo(self) -> None:
        for capacidad in (0, -5, None, "", "100", True, 2.5):
            with self.subTest(capacidad=capacidad), self.assertRaisesMessage(ValidationError, "La capacidad"):
                SedeService.crear(**datos_sede(capacidad=capacidad))

    @patch.object(SedeRepository, "get_by_nombre", return_value=una_sede(id=2, nombre="Coliseo"))
    def test_nombre_repetido_falla(self, _buscar: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe una sede con el nombre 'coliseo'"):
            SedeService.crear(**datos_sede(nombre="coliseo"))

    @patch.object(SedeRepository, "update", side_effect=lambda objeto, **cambios: {**objeto, **cambios})
    @patch.object(SedeRepository, "get_by_nombre", return_value=una_sede())
    @patch.object(SedeRepository, "get_by_id", return_value=una_sede())
    def test_actualizar_conservando_su_propio_nombre(self, *_simulados: MagicMock) -> None:
        actualizada = SedeService.actualizar(1, **datos_sede(nombre="Estadio Olímpico", capacidad=900))

        self.assertEqual(actualizada["capacidad"], 900)

    @patch.object(SedeRepository, "get_by_nombre", return_value=una_sede(id=2))
    @patch.object(SedeRepository, "get_by_id", return_value=una_sede())
    def test_actualizar_con_nombre_de_otra_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe una sede"):
            SedeService.actualizar(1, **datos_sede(nombre="Estadio Olímpico"))

    @patch.object(SedeRepository, "delete")
    @patch.object(EventoRepository, "get_by_sede", return_value=[un_evento_en_sede()])
    @patch.object(SedeRepository, "get_by_id", return_value=una_sede())
    def test_no_elimina_sede_con_eventos(self, _obtener: MagicMock, _eventos: MagicMock, borrar: MagicMock) -> None:
        with self.assertRaisesMessage(
            ValidationError, "No se puede eliminar la sede 'Estadio Olímpico' porque tiene 1 evento(s)"
        ):
            SedeService.eliminar(1)
        borrar.assert_not_called()

    @patch.object(SedeRepository, "delete", return_value=True)
    @patch.object(EventoRepository, "get_by_sede", return_value=[])
    @patch.object(SedeRepository, "get_by_id", return_value=una_sede())
    def test_elimina_sede_sin_eventos(self, *_simulados: MagicMock) -> None:
        self.assertTrue(SedeService.eliminar(1))

    @patch.object(SedeRepository, "get_by_id", return_value=None)
    def test_eliminar_inexistente_falla(self, _obtener: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se encontró la sede"):
            SedeService.eliminar(99)


@patch.object(EventoRepository, "create", side_effect=lambda **datos: {"id": 50, **datos})
@patch.object(EventoRepository, "get_by_sede", return_value=[un_evento_en_sede()])
@patch.object(SedeRepository, "get_by_id", side_effect=lambda sede_id: una_sede(id=sede_id))
@patch.object(DeporteRepository, "get_by_id", return_value={"id": 1, "nombre": "Fútbol"})
class ReglaHorarioSedeTests(SimpleTestCase):
    def crear(self, **cambios: Any) -> dict[str, Any]:
        datos = {"nombre": "Final", "deporte_id": 1, "sede_id": 1, "fecha": a_las(10), **cambios}
        return EventoService.crear(**datos)

    def test_misma_sede_y_misma_hora_choca(self, *_simulados: MagicMock) -> None:
        dia = timezone.localtime(a_las(10, 45)).strftime("%d/%m/%Y")
        with self.assertRaisesMessage(
            ValidationError,
            f"La sede 'Estadio Olímpico' ya tiene el evento 'Clásico' programado el {dia} a las 10:00",
        ):
            self.crear(fecha=a_las(10, 45))

    def test_otra_hora_en_la_misma_sede_no_choca(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.crear(fecha=a_las(11))["sede_id"], 1)

    def test_menos_de_una_hora_aunque_cambie_la_hora_de_reloj_choca(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "ya tiene el evento 'Clásico' programado"):
            self.crear(fecha=a_las(9, 30))

    def test_una_hora_exacta_antes_no_choca(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.crear(fecha=a_las(9))["sede_id"], 1)

    def test_otro_dia_a_la_misma_hora_no_choca(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.crear(fecha=a_las(10, dias=11))["nombre"], "Final")

    def test_otra_sede_a_la_misma_hora_no_choca(
        self, _deporte: MagicMock, _sede: MagicMock, eventos_de_sede: MagicMock, _crear: MagicMock
    ) -> None:
        eventos_de_sede.return_value = []

        self.assertEqual(self.crear(sede_id=2)["sede_id"], 2)
        eventos_de_sede.assert_called_once_with(2)

    def test_sede_inexistente_falla(self, _deporte: MagicMock, sede: MagicMock, *_simulados: MagicMock) -> None:
        sede.side_effect = None
        sede.return_value = None
        with self.assertRaisesMessage(ValidationError, "No se encontró la sede"):
            self.crear()

    def test_cupo_mayor_que_la_capacidad_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(
            ValidationError, "El cupo máximo (600) no puede superar la capacidad de la sede 'Estadio Olímpico' (500)"
        ):
            self.crear(fecha=a_las(15), cupo_maximo=600)

    def test_cupo_igual_a_la_capacidad_es_valido(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.crear(fecha=a_las(15), cupo_maximo=500)["cupo_maximo"], 500)


@patch.object(EventoRepository, "update", side_effect=lambda objeto, **cambios: {**objeto, **cambios})
@patch.object(SedeRepository, "get_by_id", side_effect=lambda sede_id: una_sede(id=sede_id))
@patch.object(DeporteRepository, "get_by_id", return_value={"id": 1, "nombre": "Fútbol"})
class ReglaHorarioAlActualizarTests(SimpleTestCase):
    def actualizar(self, **cambios: Any) -> dict[str, Any]:
        datos = {"nombre": "Clásico", "deporte_id": 1, "sede_id": 1, "fecha": a_las(10), **cambios}
        with patch.object(AsignacionArbitroRepository, "get_by_evento", return_value=[]):
            return EventoService.actualizar(9, **datos)

    @patch.object(EventoRepository, "get_by_sede", return_value=[un_evento_en_sede()])
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento_en_sede())
    def test_actualizar_el_propio_evento_no_choca_consigo_mismo(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.actualizar(fecha=a_las(10, 30), descripcion="Final")["descripcion"], "Final")

    @patch.object(
        EventoRepository,
        "get_by_sede",
        return_value=[un_evento_en_sede(id=12, nombre="Final de Copa", sede_id=2, sede={"id": 2, "nombre": "Coliseo"})],
    )
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento_en_sede())
    def test_mover_a_una_sede_ocupada_a_esa_hora_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "La sede 'Coliseo' ya tiene el evento 'Final de Copa'"):
            self.actualizar(sede_id=2)


class EventosPorSedeTests(SimpleTestCase):
    @patch.object(EventoRepository, "get_all", return_value=[un_evento_en_sede()])
    def test_listar_eventos_filtrando_por_sede(self, listar: MagicMock) -> None:
        eventos = EventoService.obtener_todos(sede="1")

        listar.assert_called_once_with(sede="1")
        self.assertIn("inscripcion_abierta", eventos[0])

    @patch.object(SedeService, "obtener_todos", return_value=[una_sede()])
    def test_api_lista_sedes(self, _listar: MagicMock) -> None:
        self.assertEqual(self.client.get("/api/sedes/").json()[0]["nombre"], "Estadio Olímpico")

    @patch.object(EventoService, "obtener_todos", return_value=[])
    def test_api_eventos_acepta_filtro_sede(self, listar: MagicMock) -> None:
        self.client.get("/api/eventos/", {"sede": "3"})

        listar.assert_called_once_with(sede="3")
