from typing import Any
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from .servicios_remotos import DeporteService, EventoService, SedeService
from .tests import mensajes, un_deporte, un_evento


def una_sede(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 2,
        "nombre": "Estadio Olímpico",
        "direccion": "Av. Principal",
        "ciudad": "Guayaquil",
        "capacidad": 500,
        "total_eventos": 1,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def datos_formulario(**cambios: str) -> dict[str, str]:
    return {"nombre": "Coliseo", "direccion": "Calle 1", "ciudad": "Quito", "capacidad": "800", **cambios}


class SedeVistasTests(SimpleTestCase):
    @patch.object(SedeService, "obtener_todos", return_value=[una_sede(), una_sede(id=3, nombre="Coliseo")])
    def test_lista_muestra_sedes(self, _listar: MagicMock) -> None:
        respuesta = self.client.get("/sedes/")

        self.assertContains(respuesta, "Coliseo")
        self.assertContains(respuesta, "/sedes/3/editar/")

    @patch.object(SedeService, "crear", return_value=una_sede())
    def test_crear_envia_los_datos_y_redirige(self, crear: MagicMock) -> None:
        respuesta = self.client.post("/sedes/crear/", datos_formulario())

        crear.assert_called_once_with(nombre="Coliseo", direccion="Calle 1", ciudad="Quito", capacidad=800)
        self.assertRedirects(respuesta, "/sedes/", fetch_redirect_response=False)
        self.assertIn('Sede "Coliseo" creada exitosamente.', mensajes(respuesta))

    @patch.object(SedeService, "crear", side_effect=ValidationError("Ya existe una sede con el nombre 'Coliseo'"))
    def test_crear_muestra_el_error_de_negocio(self, _crear: MagicMock) -> None:
        self.assertContains(self.client.post("/sedes/crear/", datos_formulario()), "Ya existe una sede con el nombre")

    @patch.object(SedeService, "crear")
    def test_capacidad_invalida_no_llama_al_servicio(self, crear: MagicMock) -> None:
        respuesta = self.client.post("/sedes/crear/", datos_formulario(capacidad="0"))

        self.assertEqual(respuesta.status_code, 200)
        crear.assert_not_called()

    @patch.object(SedeService, "actualizar", return_value=una_sede())
    @patch.object(SedeService, "obtener_por_id", return_value=una_sede())
    def test_editar_precarga_y_actualiza(self, _obtener: MagicMock, actualizar: MagicMock) -> None:
        self.assertContains(self.client.get("/sedes/2/editar/"), 'value="Estadio Olímpico"')

        self.client.post("/sedes/2/editar/", datos_formulario(capacidad="900"))

        actualizar.assert_called_once_with(2, nombre="Coliseo", direccion="Calle 1", ciudad="Quito", capacidad=900)

    @patch.object(EventoService, "obtener_todos", return_value=[un_evento()])
    @patch.object(SedeService, "obtener_por_id", return_value=una_sede())
    def test_detalle_muestra_los_eventos_de_la_sede(self, _obtener: MagicMock, eventos: MagicMock) -> None:
        self.assertContains(self.client.get("/sedes/2/"), "Final")
        eventos.assert_called_once_with(sede=2)

    @patch.object(SedeService, "eliminar", return_value=True)
    @patch.object(SedeService, "obtener_por_id", return_value=una_sede())
    def test_eliminar_pasa_por_la_capa_de_negocio(self, _obtener: MagicMock, eliminar: MagicMock) -> None:
        respuesta = self.client.post("/sedes/2/eliminar/")

        eliminar.assert_called_once_with(2)
        self.assertRedirects(respuesta, "/sedes/", fetch_redirect_response=False)

    @patch.object(SedeService, "eliminar", side_effect=ValidationError("porque tiene 1 evento(s) asociado(s)"))
    @patch.object(SedeService, "obtener_por_id", return_value=una_sede())
    def test_eliminar_muestra_la_regla_de_negocio(self, *_simulados: MagicMock) -> None:
        self.assertIn("porque tiene 1 evento(s) asociado(s)", mensajes(self.client.post("/sedes/2/eliminar/")))


@patch.object(SedeService, "obtener_todos", return_value=[una_sede(), una_sede(id=3, nombre="Coliseo")])
@patch.object(DeporteService, "obtener_todos", return_value=[un_deporte()])
class EventoConSedeTests(SimpleTestCase):
    def test_formulario_de_evento_ofrece_las_sedes(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/eventos/crear/")

        self.assertContains(respuesta, '<option value="3">Coliseo</option>', html=True)
        self.assertNotContains(respuesta, 'name="lugar"')

    @patch.object(EventoService, "crear", return_value=un_evento())
    def test_crear_evento_envia_la_sede(self, crear: MagicMock, *_simulados: MagicMock) -> None:
        self.client.post(
            "/eventos/crear/",
            {"nombre": "Final", "deporte_id": "1", "sede_id": "3", "fecha": "2030-05-10T18:30"},
        )

        self.assertEqual(crear.call_args.kwargs["sede_id"], 3)

    @patch.object(EventoService, "obtener_todos", return_value=[un_evento()])
    def test_lista_de_eventos_enlaza_la_sede(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/eventos/")

        self.assertContains(respuesta, 'href="/sedes/2/"')
        self.assertContains(respuesta, "Estadio Olímpico")
