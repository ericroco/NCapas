from datetime import datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.test import SimpleTestCase
from django.utils import timezone

from .servicios_remotos import (
    CategoriaService,
    EquipoService,
    EventoService,
    InscripcionEquipoService,
    InscripcionService,
    ParticipanteService,
)

FUTBOL = {"id": 1, "nombre": "Fútbol"}
SUB_17 = {"id": 2, "nombre": "Sub-17"}


def en_dias(dias: int) -> datetime:
    return timezone.now() + timedelta(days=dias)


def un_evento(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 4,
        "nombre": "Copa",
        "deporte_id": 1,
        "deporte": FUTBOL,
        "fecha": en_dias(5),
        "sede_id": 1,
        "sede": {"id": 1, "nombre": "Estadio", "ciudad": "Quito", "capacidad": 1000},
        "descripcion": None,
        "cupo_maximo": None,
        "total_inscritos": 0,
        "inscripcion_abierta": True,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def un_equipo(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 8,
        "nombre": "Barcelona",
        "deporte_id": 1,
        "deporte": FUTBOL,
        "ciudad": "Guayaquil",
        "fecha_fundacion": None,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def una_inscripcion_de_equipo(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 6,
        "evento_id": 4,
        "equipo_id": 8,
        "categoria_id": None,
        "evento": {"id": 4, "nombre": "Copa", "fecha": en_dias(5), "deporte": FUTBOL},
        "equipo": {"id": 8, "nombre": "Barcelona", "ciudad": "Guayaquil"},
        "categoria": None,
        "numero_inscripcion": "EQ004-001",
        "fecha_inscripcion": timezone.now(),
        **cambios,
    }


def mensajes(respuesta: HttpResponse) -> list[str]:
    return [str(mensaje) for mensaje in get_messages(respuesta.wsgi_request)]


@patch.object(ParticipanteService, "obtener_todos", return_value=[])
@patch.object(InscripcionService, "obtener_todos", return_value=[])
@patch.object(CategoriaService, "obtener_por_evento", return_value=[{**SUB_17, "evento_id": 4, "cupo_maximo": 2}])
@patch.object(InscripcionEquipoService, "obtener_todos", return_value=[una_inscripcion_de_equipo()])
@patch.object(EquipoService, "obtener_todos", return_value=[])
@patch.object(EventoService, "obtener_por_id", return_value=un_evento())
class DetalleEventoConEquiposTests(SimpleTestCase):
    def test_muestra_los_equipos_inscritos(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/eventos/4/")

        self.assertContains(respuesta, "EQ004-001")
        self.assertContains(respuesta, "/equipos/8/")

    def test_ofrece_solo_equipos_del_deporte_que_no_estan_inscritos(
        self, _evento: MagicMock, equipos: MagicMock, *_simulados: MagicMock
    ) -> None:
        equipos.return_value = [un_equipo(), un_equipo(id=9, nombre="Emelec")]

        respuesta = self.client.get("/eventos/4/")

        self.assertEqual([equipo["id"] for equipo in respuesta.context["equipos_disponibles"]], [9])
        equipos.assert_called_once_with(deporte=1)
        self.assertContains(respuesta, "/eventos/4/inscribir-equipo/")
        self.assertContains(respuesta, '<option value="2">Sub-17</option>', html=True)

    def test_evento_pasado_no_ofrece_inscribir_equipos(
        self, evento: MagicMock, equipos: MagicMock, *_simulados: MagicMock
    ) -> None:
        evento.return_value = un_evento(fecha=en_dias(-1), inscripcion_abierta=False)

        respuesta = self.client.get("/eventos/4/")

        self.assertNotContains(respuesta, "/eventos/4/inscribir-equipo/")
        equipos.assert_not_called()


class InscribirEquipoEnEventoTests(SimpleTestCase):
    RUTA = "/eventos/4/inscribir-equipo/"

    @patch.object(InscripcionEquipoService, "crear", return_value=una_inscripcion_de_equipo())
    def test_inscribe_al_equipo_y_vuelve_al_evento(self, crear: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA, {"equipo_id": "8", "categoria_id": "", "numero_inscripcion": ""})

        crear.assert_called_once_with(evento_id=4, equipo_id=8, categoria_id=None, numero_inscripcion="")
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)
        self.assertIn("Equipo Barcelona inscrito con el número EQ004-001.", mensajes(respuesta))

    @patch.object(
        InscripcionEquipoService, "crear", return_value=una_inscripcion_de_equipo(categoria_id=2, categoria=SUB_17)
    )
    def test_inscribe_en_una_categoria(self, crear: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA, {"equipo_id": "8", "categoria_id": "2"})

        self.assertEqual(crear.call_args.kwargs["categoria_id"], 2)
        self.assertIn("Equipo Barcelona inscrito en Sub-17 con el número EQ004-001.", mensajes(respuesta))

    @patch.object(InscripcionEquipoService, "crear")
    def test_sin_equipo_no_llama_al_servicio(self, crear: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA, {})

        crear.assert_not_called()
        self.assertIn("Seleccione un equipo para inscribir.", mensajes(respuesta))

    @patch.object(
        InscripcionEquipoService, "crear", side_effect=ValidationError("La categoría 'Sub-17' alcanzó su cupo máximo")
    )
    def test_muestra_la_regla_de_negocio(self, _crear: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA, {"equipo_id": "8", "categoria_id": "2"})

        self.assertIn("La categoría 'Sub-17' alcanzó su cupo máximo", mensajes(respuesta))

    def test_solo_acepta_post(self) -> None:
        self.assertEqual(self.client.get(self.RUTA).status_code, 405)


@patch.object(InscripcionEquipoService, "obtener_por_id", return_value=una_inscripcion_de_equipo())
class AnularInscripcionDeEquipoTests(SimpleTestCase):
    RUTA = "/inscripciones-equipos/6/anular/"

    @patch.object(InscripcionEquipoService, "eliminar", return_value=True)
    def test_anula_y_vuelve_al_evento(self, eliminar: MagicMock, _obtener: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA)

        eliminar.assert_called_once_with(6)
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)
        self.assertIn('Inscripción de Barcelona en "Copa" anulada.', mensajes(respuesta))

    @patch.object(InscripcionEquipoService, "eliminar", return_value=True)
    def test_puede_volver_al_equipo(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA, {"volver_a": "equipo"})

        self.assertRedirects(respuesta, "/equipos/8/", fetch_redirect_response=False)

    @patch.object(InscripcionEquipoService, "eliminar", side_effect=ValidationError("ya se realizó"))
    def test_destino_desconocido_vuelve_al_evento_con_el_error(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post(self.RUTA, {"volver_a": "https://otro-sitio.com"})

        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)
        self.assertIn("ya se realizó", mensajes(respuesta))

    def test_inscripcion_inexistente_devuelve_404(self, obtener: MagicMock) -> None:
        obtener.return_value = None

        self.assertEqual(self.client.post(self.RUTA).status_code, 404)


class DetalleEquipoConEventosTests(SimpleTestCase):
    @patch.object(
        InscripcionEquipoService,
        "obtener_todos",
        return_value=[una_inscripcion_de_equipo(categoria_id=2, categoria=SUB_17)],
    )
    @patch.object(EquipoService, "obtener_por_id", return_value=un_equipo())
    def test_muestra_los_eventos_del_equipo(self, _equipo: MagicMock, inscripciones: MagicMock) -> None:
        respuesta = self.client.get("/equipos/8/")

        inscripciones.assert_called_once_with(equipo=8)
        self.assertContains(respuesta, "EQ004-001")
        self.assertContains(respuesta, "Sub-17")
        self.assertContains(respuesta, "/eventos/4/")
