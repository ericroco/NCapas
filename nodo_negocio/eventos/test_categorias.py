from datetime import datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from .repositorios_remotos import CategoriaRepository, EventoRepository, InscripcionEquipoRepository
from .services import CategoriaService


def en_dias(dias: int) -> datetime:
    return timezone.now() + timedelta(days=dias)


def un_evento(**cambios: Any) -> dict[str, Any]:
    return {"id": 1, "nombre": "Final", "fecha": en_dias(3), "cupo_maximo": None, "total_inscritos": 0, **cambios}


def una_categoria(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 5,
        "evento_id": 1,
        "evento": {"id": 1, "nombre": "Final"},
        "nombre": "Sub-17",
        "descripcion": None,
        "cupo_maximo": None,
        **cambios,
    }


def crear_simulado(**datos: Any) -> dict[str, Any]:
    return {"id": 9, **datos}


def actualizar_simulado(objeto: dict[str, Any], **cambios: Any) -> dict[str, Any]:
    return {**objeto, **cambios}


@patch.object(CategoriaRepository, "create", side_effect=crear_simulado)
@patch.object(CategoriaRepository, "get_by_evento", return_value=[una_categoria(nombre="Ágil Libre")])
@patch.object(EventoRepository, "get_by_id", return_value=un_evento())
class CrearCategoriaTests(SimpleTestCase):
    def test_crear_limpia_y_envia_los_datos(self, _evento: MagicMock, _categorias: MagicMock, crear: MagicMock) -> None:
        CategoriaService.crear(evento_id=1, nombre="  Femenino ", descripcion="  ", cupo_maximo=12)

        crear.assert_called_once_with(evento_id=1, nombre="Femenino", descripcion=None, cupo_maximo=12)

    def test_nombre_repetido_con_otro_case_espacios_o_tildes_falla(self, *_simulados: MagicMock) -> None:
        for nombre in ("ágil libre", "  ÁGIL LIBRE  "):
            with self.subTest(nombre=nombre):
                with self.assertRaisesMessage(ValidationError, "Ya existe una categoría"):
                    CategoriaService.crear(evento_id=1, nombre=nombre)

    def test_mismo_nombre_en_otro_evento_se_permite(self, evento: MagicMock, categorias: MagicMock, crear: MagicMock) -> None:
        evento.return_value = un_evento(id=2)
        categorias.return_value = []

        CategoriaService.crear(evento_id=2, nombre="Ágil Libre")

        categorias.assert_called_once_with(2)
        crear.assert_called_once()

    def test_nombre_obligatorio(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "El nombre de la categoría es obligatorio"):
            CategoriaService.crear(evento_id=1, nombre="   ")

    def test_cupo_invalido_falla(self, *_simulados: MagicMock) -> None:
        for cupo in (0, -3, True):
            with self.subTest(cupo=cupo):
                with self.assertRaisesMessage(ValidationError, "El cupo máximo debe ser"):
                    CategoriaService.crear(evento_id=1, nombre="Sub-15", cupo_maximo=cupo)

    def test_cupo_vacio_es_sin_limite(self, _evento: MagicMock, _categorias: MagicMock, crear: MagicMock) -> None:
        CategoriaService.crear(evento_id=1, nombre="Sub-15", cupo_maximo=None)

        self.assertIsNone(crear.call_args.kwargs["cupo_maximo"])

    def test_cupo_mayor_que_el_del_evento_falla(self, evento: MagicMock, *_simulados: MagicMock) -> None:
        evento.return_value = un_evento(cupo_maximo=10)

        with self.assertRaisesMessage(ValidationError, "no puede superar el cupo del evento (10)"):
            CategoriaService.crear(evento_id=1, nombre="Sub-15", cupo_maximo=11)

    def test_evento_pasado_falla(self, evento: MagicMock, _categorias: MagicMock, crear: MagicMock) -> None:
        evento.return_value = un_evento(fecha=en_dias(-1))

        with self.assertRaisesMessage(ValidationError, "eventos que ya pasaron"):
            CategoriaService.crear(evento_id=1, nombre="Sub-15")
        crear.assert_not_called()

    def test_evento_inexistente_falla(self, evento: MagicMock, *_simulados: MagicMock) -> None:
        evento.return_value = None

        with self.assertRaisesMessage(ValidationError, "No se encontró el evento"):
            CategoriaService.crear(evento_id=99, nombre="Sub-15")


@patch.object(InscripcionEquipoRepository, "get_by_categoria", return_value=[])
@patch.object(CategoriaRepository, "update", side_effect=actualizar_simulado)
@patch.object(CategoriaRepository, "get_by_evento", return_value=[una_categoria(), una_categoria(id=6, nombre="Libre")])
@patch.object(CategoriaRepository, "get_by_id", return_value=una_categoria())
@patch.object(EventoRepository, "get_by_id", return_value=un_evento())
class ActualizarCategoriaTests(SimpleTestCase):
    def test_actualizar_conservando_su_nombre(self, *_simulados: MagicMock) -> None:
        resultado = CategoriaService.actualizar(5, evento_id=1, nombre="sub-17", descripcion="Juvenil", cupo_maximo=8)

        self.assertEqual(resultado["descripcion"], "Juvenil")
        self.assertEqual(resultado["cupo_maximo"], 8)

    def test_actualizar_sin_evento_usa_el_de_la_categoria(self, *_simulados: MagicMock) -> None:
        self.assertEqual(CategoriaService.actualizar(5, nombre="Sub-18")["nombre"], "Sub-18")

    def test_actualizar_al_nombre_de_otra_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "Ya existe una categoría"):
            CategoriaService.actualizar(5, evento_id=1, nombre=" LIBRE ")

    def test_cambiar_de_evento_falla(self, _evento: MagicMock, _categoria: MagicMock, _categorias: MagicMock,
                                     actualizar: MagicMock, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "no se puede cambiar de evento"):
            CategoriaService.actualizar(5, evento_id=2, nombre="Sub-17")
        actualizar.assert_not_called()

    def test_actualizar_inexistente_falla(self, _evento: MagicMock, categoria: MagicMock, *_simulados: MagicMock) -> None:
        categoria.return_value = None

        with self.assertRaisesMessage(ValidationError, "No se encontró la categoría"):
            CategoriaService.actualizar(99, nombre="Sub-17")


class EliminarCategoriaTests(SimpleTestCase):
    @patch.object(InscripcionEquipoRepository, "get_by_categoria", return_value=[])
    @patch.object(CategoriaRepository, "delete", return_value=True)
    @patch.object(CategoriaRepository, "get_by_id", return_value=una_categoria())
    def test_eliminar(self, _obtener: MagicMock, borrar: MagicMock, _equipos: MagicMock) -> None:
        self.assertTrue(CategoriaService.eliminar(5))
        borrar.assert_called_once_with(5)

    @patch.object(CategoriaRepository, "delete")
    @patch.object(CategoriaRepository, "get_by_id", return_value=None)
    def test_eliminar_inexistente_falla(self, _obtener: MagicMock, borrar: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se encontró la categoría"):
            CategoriaService.eliminar(99)
        borrar.assert_not_called()

    @patch.object(CategoriaRepository, "get_all", return_value=[una_categoria()])
    def test_obtener_todos_filtra_por_evento(self, listar: MagicMock) -> None:
        CategoriaService.obtener_todos(evento="1")

        listar.assert_called_once_with(evento="1")
