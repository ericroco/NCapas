from datetime import datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.test import SimpleTestCase
from django.utils import timezone

from .comunicacion import NodoNoDisponible
from .servicios_remotos import (
    CategoriaService,
    EquipoService,
    EventoService,
    InscripcionEquipoService,
    InscripcionService,
)


def en_dias(dias: int) -> datetime:
    return timezone.now() + timedelta(days=dias)


def un_evento(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 4,
        "nombre": "Final",
        "deporte_id": 1,
        "deporte": {"id": 1, "nombre": "Fútbol"},
        "fecha": en_dias(3),
        "sede_id": 2,
        "sede": {"id": 2, "nombre": "Estadio", "ciudad": "Loja", "capacidad": 500},
        "descripcion": None,
        "cupo_maximo": 10,
        "total_inscritos": 0,
        "inscripcion_abierta": False,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def una_categoria(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 5,
        "evento_id": 4,
        "evento": {"id": 4, "nombre": "Final"},
        "nombre": "Sub-17",
        "descripcion": None,
        "cupo_maximo": None,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def mensajes(respuesta: HttpResponse) -> list[str]:
    return [str(mensaje) for mensaje in get_messages(respuesta.wsgi_request)]


@patch.object(InscripcionEquipoService, "obtener_todos", new=MagicMock(return_value=[]))
@patch.object(EquipoService, "obtener_todos", new=MagicMock(return_value=[]))
@patch.object(EventoService, "obtener_por_id", return_value=un_evento())
class CategoriaVistasTests(SimpleTestCase):
    @patch.object(CategoriaService, "crear", return_value=una_categoria())
    def test_crear_inyecta_el_evento_y_vuelve_al_detalle(self, crear: MagicMock, _evento: MagicMock) -> None:
        respuesta = self.client.post(
            "/eventos/4/categorias/crear/", {"nombre": "Sub-17", "descripcion": "", "cupo_maximo": "8"}
        )

        crear.assert_called_once_with(nombre="Sub-17", descripcion="", cupo_maximo=8, evento_id=4)
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)
        self.assertIn('Categoría "Sub-17" creada exitosamente.', mensajes(respuesta))

    def test_formulario_de_crear_muestra_el_evento(self, _evento: MagicMock) -> None:
        respuesta = self.client.get("/eventos/4/categorias/crear/")

        self.assertContains(respuesta, "Final")
        self.assertContains(respuesta, 'href="/eventos/4/"')

    @patch.object(CategoriaService, "crear", side_effect=ValidationError("Ya existe una categoría con el nombre"))
    def test_crear_muestra_el_error_de_negocio(self, _crear: MagicMock, _evento: MagicMock) -> None:
        respuesta = self.client.post("/eventos/4/categorias/crear/", {"nombre": "Sub-17"})

        self.assertContains(respuesta, "Ya existe una categoría con el nombre")

    @patch.object(CategoriaService, "crear")
    def test_cupo_cero_no_llama_al_servicio(self, crear: MagicMock, _evento: MagicMock) -> None:
        respuesta = self.client.post("/eventos/4/categorias/crear/", {"nombre": "Sub-17", "cupo_maximo": "0"})

        self.assertEqual(respuesta.status_code, 200)
        crear.assert_not_called()

    def test_evento_inexistente_devuelve_404(self, evento: MagicMock) -> None:
        evento.return_value = None

        self.assertEqual(self.client.get("/eventos/9/categorias/crear/").status_code, 404)

    @patch.object(CategoriaService, "actualizar", return_value=una_categoria())
    @patch.object(CategoriaService, "obtener_por_id", return_value=una_categoria(cupo_maximo=6))
    def test_editar_precarga_y_actualiza(self, _obtener: MagicMock, actualizar: MagicMock, _evento: MagicMock) -> None:
        self.assertContains(self.client.get("/eventos/4/categorias/5/editar/"), 'value="Sub-17"')

        respuesta = self.client.post("/eventos/4/categorias/5/editar/", {"nombre": "Sub-18", "cupo_maximo": "6"})

        actualizar.assert_called_once_with(5, nombre="Sub-18", descripcion="", cupo_maximo=6, evento_id=4)
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)

    @patch.object(CategoriaService, "actualizar")
    @patch.object(CategoriaService, "obtener_por_id", return_value=una_categoria(evento_id=8))
    def test_categoria_de_otro_evento_devuelve_404(self, _obtener: MagicMock, actualizar: MagicMock,
                                                   _evento: MagicMock) -> None:
        self.assertEqual(self.client.get("/eventos/4/categorias/5/editar/").status_code, 404)
        self.assertEqual(self.client.post("/eventos/4/categorias/5/eliminar/").status_code, 404)
        actualizar.assert_not_called()

    @patch.object(CategoriaService, "eliminar", return_value=True)
    @patch.object(CategoriaService, "obtener_por_id", return_value=una_categoria())
    def test_eliminar_pasa_por_la_capa_de_negocio(self, _obtener: MagicMock, eliminar: MagicMock,
                                                  _evento: MagicMock) -> None:
        self.assertContains(self.client.get("/eventos/4/categorias/5/eliminar/"), "Sub-17")

        respuesta = self.client.post("/eventos/4/categorias/5/eliminar/")

        eliminar.assert_called_once_with(5)
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)

    @patch.object(InscripcionService, "obtener_todos", return_value=[])
    @patch.object(CategoriaService, "obtener_todos")
    def test_detalle_del_evento_muestra_sus_categorias(self, categorias: MagicMock, *_simulados: MagicMock) -> None:
        categorias.return_value = [una_categoria(), una_categoria(id=6, nombre="Femenino", cupo_maximo=12)]

        respuesta = self.client.get("/eventos/4/")

        categorias.assert_called_once_with(evento=4)
        self.assertContains(respuesta, "Categorías (2)")
        self.assertContains(respuesta, "Sin límite")
        self.assertContains(respuesta, "/eventos/4/categorias/6/editar/")
        self.assertContains(respuesta, "/eventos/4/categorias/crear/")

    @patch.object(InscripcionService, "obtener_todos", return_value=[])
    @patch.object(CategoriaService, "obtener_todos", side_effect=NodoNoDisponible("Capa de negocio caída"))
    def test_detalle_avisa_si_no_cargan_las_categorias(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/eventos/4/")

        self.assertContains(respuesta, "No se pudieron cargar las categorías: Capa de negocio caída")
