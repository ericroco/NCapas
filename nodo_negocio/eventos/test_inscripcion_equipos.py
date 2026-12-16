import json
from datetime import datetime, timedelta
from typing import Any, Optional
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from .repositorios_remotos import (
    AsignacionArbitroRepository,
    CategoriaRepository,
    DeporteRepository,
    EquipoRepository,
    EventoRepository,
    InscripcionEquipoRepository,
    SedeRepository,
)
from .services import CategoriaService, EquipoService, EventoService, InscripcionEquipoService

FUTBOL = {"id": 1, "nombre": "Fútbol"}
BASQUET = {"id": 2, "nombre": "Básquet"}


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
        **cambios,
    }


def un_equipo(**cambios: Any) -> dict[str, Any]:
    return {"id": 8, "nombre": "Barcelona", "deporte_id": 1, "deporte": FUTBOL, "ciudad": "Guayaquil", **cambios}


def una_categoria(**cambios: Any) -> dict[str, Any]:
    return {"id": 2, "evento_id": 4, "nombre": "Sub-17", "descripcion": None, "cupo_maximo": 2, **cambios}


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
        **cambios,
    }


def equipos_en_categoria(categoria_id: int, cantidad: int) -> list[dict[str, Any]]:
    return [
        una_inscripcion_de_equipo(id=numero, equipo_id=numero, categoria_id=categoria_id, numero_inscripcion=f"X-{numero}")
        for numero in range(1, cantidad + 1)
    ]


@patch.object(EquipoRepository, "get_by_id", side_effect=lambda equipo_id: un_equipo(id=equipo_id))
@patch.object(EventoRepository, "get_by_id", return_value=un_evento())
class InscribirEquipoTests(SimpleTestCase):
    def inscribir(
        self, inscritos: Optional[list] = None, categoria: Optional[dict[str, Any]] = None, **datos: Any
    ) -> MagicMock:
        with patch.object(InscripcionEquipoRepository, "get_by_evento", return_value=inscritos or []), \
             patch.object(CategoriaRepository, "get_by_id", return_value=categoria or una_categoria()), \
             patch.object(InscripcionEquipoRepository, "create", side_effect=lambda **valores: valores) as crear:
            InscripcionEquipoService.crear(**{"evento_id": 4, "equipo_id": 8, **datos})
        return crear

    def test_inscribe_al_equipo_con_numero_automatico(self, *_simulados: MagicMock) -> None:
        crear = self.inscribir()

        crear.assert_called_once_with(evento_id=4, equipo_id=8, categoria_id=None, numero_inscripcion="EQ004-001")

    def test_el_numero_automatico_salta_los_ya_usados(self, *_simulados: MagicMock) -> None:
        crear = self.inscribir([una_inscripcion_de_equipo(equipo_id=9, numero_inscripcion="EQ004-002")])

        self.assertEqual(crear.call_args.kwargs["numero_inscripcion"], "EQ004-003")

    def test_respeta_el_numero_solicitado(self, *_simulados: MagicMock) -> None:
        crear = self.inscribir(numero_inscripcion=" BSC-1 ")

        self.assertEqual(crear.call_args.kwargs["numero_inscripcion"], "BSC-1")

    def test_inscribe_en_una_categoria_del_evento(self, *_simulados: MagicMock) -> None:
        crear = self.inscribir(categoria_id=2)

        self.assertEqual(crear.call_args.kwargs["categoria_id"], 2)

    def test_equipo_de_otro_deporte_falla(self, _evento: MagicMock, equipo: MagicMock) -> None:
        equipo.side_effect = lambda equipo_id: un_equipo(id=equipo_id, deporte_id=2, deporte=BASQUET)

        with self.assertRaisesMessage(ValidationError, "es de Básquet y el evento 'Copa' es de Fútbol"):
            self.inscribir()

    def test_evento_pasado_falla(self, evento: MagicMock, _equipo: MagicMock) -> None:
        evento.return_value = un_evento(fecha=en_dias(-1))

        with self.assertRaisesMessage(ValidationError, "eventos que ya se realizaron"):
            self.inscribir()

    def test_equipo_ya_inscrito_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "El equipo 'Barcelona' ya está inscrito en este evento"):
            self.inscribir([una_inscripcion_de_equipo()])

    def test_equipo_inexistente_falla(self, _evento: MagicMock, equipo: MagicMock) -> None:
        equipo.side_effect = None
        equipo.return_value = None

        with self.assertRaisesMessage(ValidationError, "No se encontró el equipo"):
            self.inscribir()

    def test_categoria_de_otro_evento_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "La categoría 'Sub-17' no pertenece al evento 'Copa'"):
            self.inscribir(categoria=una_categoria(evento_id=99), categoria_id=2)

    def test_categoria_llena_falla(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "La categoría 'Sub-17' alcanzó su cupo máximo de 2 equipos"):
            self.inscribir(equipos_en_categoria(2, 2), categoria_id=2)

    def test_equipos_de_otras_categorias_no_ocupan_el_cupo(self, *_simulados: MagicMock) -> None:
        crear = self.inscribir(equipos_en_categoria(3, 2), categoria_id=2)

        self.assertEqual(crear.call_args.kwargs["categoria_id"], 2)

    def test_categoria_sin_cupo_no_tiene_limite(self, *_simulados: MagicMock) -> None:
        crear = self.inscribir(equipos_en_categoria(2, 5), categoria=una_categoria(cupo_maximo=None), categoria_id=2)

        self.assertEqual(crear.call_args.kwargs["categoria_id"], 2)


class AnularInscripcionDeEquipoTests(SimpleTestCase):
    @patch.object(InscripcionEquipoRepository, "delete", return_value=True)
    @patch.object(InscripcionEquipoRepository, "get_by_id", return_value=una_inscripcion_de_equipo())
    def test_anula_la_inscripcion_de_un_evento_futuro(self, _obtener: MagicMock, borrar: MagicMock) -> None:
        self.assertTrue(InscripcionEquipoService.eliminar(6))
        borrar.assert_called_once_with(6)

    @patch.object(InscripcionEquipoRepository, "delete")
    @patch.object(InscripcionEquipoRepository, "get_by_id")
    def test_no_anula_si_el_evento_ya_se_realizo(self, obtener: MagicMock, borrar: MagicMock) -> None:
        obtener.return_value = una_inscripcion_de_equipo(evento={"id": 4, "nombre": "Copa", "fecha": en_dias(-2)})

        with self.assertRaisesMessage(ValidationError, "ya se realizó"):
            InscripcionEquipoService.eliminar(6)
        borrar.assert_not_called()


class EquipoConInscripcionesTests(SimpleTestCase):
    @patch.object(EquipoRepository, "delete")
    @patch.object(InscripcionEquipoRepository, "get_by_equipo", return_value=[una_inscripcion_de_equipo()])
    @patch.object(EquipoRepository, "get_by_id", return_value=un_equipo())
    def test_no_elimina_equipo_con_eventos_proximos(self, _obtener: MagicMock, _i: MagicMock, borrar: MagicMock) -> None:
        with self.assertRaisesMessage(
            ValidationError, "No se puede eliminar el equipo 'Barcelona' porque está inscrito en 1 evento(s) próximo(s)"
        ):
            EquipoService.eliminar(8)
        borrar.assert_not_called()

    @patch.object(EquipoRepository, "delete", return_value=True)
    @patch.object(
        InscripcionEquipoRepository,
        "get_by_equipo",
        return_value=[una_inscripcion_de_equipo(evento={"id": 4, "nombre": "Copa", "fecha": en_dias(-30)})],
    )
    @patch.object(EquipoRepository, "get_by_id", return_value=un_equipo())
    def test_elimina_equipo_con_inscripciones_solo_pasadas(self, *_simulados: MagicMock) -> None:
        self.assertTrue(EquipoService.eliminar(8))

    @patch.object(InscripcionEquipoRepository, "get_by_equipo", return_value=[una_inscripcion_de_equipo()])
    @patch.object(EquipoRepository, "get_by_nombre", return_value=un_equipo())
    @patch.object(DeporteRepository, "get_by_id", return_value=BASQUET)
    @patch.object(EquipoRepository, "get_by_id", return_value=un_equipo())
    def test_no_cambia_de_deporte_con_eventos_proximos(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se puede cambiar el deporte del equipo 'Barcelona'"):
            EquipoService.actualizar(8, nombre="Barcelona", deporte_id=2, ciudad="Guayaquil")


class CategoriaConEquiposTests(SimpleTestCase):
    @patch.object(CategoriaRepository, "delete")
    @patch.object(InscripcionEquipoRepository, "get_by_categoria", return_value=equipos_en_categoria(2, 1))
    @patch.object(CategoriaRepository, "get_by_id", return_value=una_categoria())
    def test_no_elimina_categoria_con_equipos(self, _obtener: MagicMock, _i: MagicMock, borrar: MagicMock) -> None:
        with self.assertRaisesMessage(
            ValidationError, "No se puede eliminar la categoría 'Sub-17' porque tiene 1 equipo(s) inscrito(s)"
        ):
            CategoriaService.eliminar(2)
        borrar.assert_not_called()

    @patch.object(CategoriaRepository, "delete", return_value=True)
    @patch.object(InscripcionEquipoRepository, "get_by_categoria", return_value=[])
    @patch.object(CategoriaRepository, "get_by_id", return_value=una_categoria())
    def test_elimina_categoria_sin_equipos(self, *_simulados: MagicMock) -> None:
        self.assertTrue(CategoriaService.eliminar(2))

    @patch.object(InscripcionEquipoRepository, "get_by_categoria", return_value=equipos_en_categoria(2, 2))
    @patch.object(CategoriaRepository, "get_by_evento", return_value=[una_categoria()])
    @patch.object(EventoRepository, "get_by_id", return_value=un_evento())
    @patch.object(CategoriaRepository, "get_by_id", return_value=una_categoria())
    def test_el_cupo_no_baja_de_los_equipos_inscritos(self, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "no puede ser menor que los 2 equipos ya inscritos"):
            CategoriaService.actualizar(2, nombre="Sub-17", cupo_maximo=1)


@patch.object(EventoRepository, "update", side_effect=lambda objeto, **cambios: {**objeto, **cambios})
@patch.object(AsignacionArbitroRepository, "get_by_evento", return_value=[])
@patch.object(EventoRepository, "get_by_sede", return_value=[])
@patch.object(SedeRepository, "get_by_id", return_value={"id": 1, "nombre": "Estadio", "capacidad": 1000})
@patch.object(InscripcionEquipoRepository, "get_by_evento", return_value=[una_inscripcion_de_equipo()])
@patch.object(EventoRepository, "get_by_id", return_value=un_evento())
class EventoConEquiposTests(SimpleTestCase):
    def actualizar(self, evento: MagicMock, deporte: dict[str, Any]) -> dict[str, Any]:
        with patch.object(DeporteRepository, "get_by_id", return_value=deporte):
            return EventoService.actualizar(
                4, nombre="Copa", deporte_id=deporte["id"], fecha=evento.return_value["fecha"], sede_id=1
            )

    def test_no_cambia_el_deporte_con_equipos_inscritos(self, evento: MagicMock, *_simulados: MagicMock) -> None:
        with self.assertRaisesMessage(ValidationError, "No se puede cambiar el deporte de un evento con equipos inscritos"):
            self.actualizar(evento, BASQUET)

    def test_con_el_mismo_deporte_se_actualiza(self, evento: MagicMock, *_simulados: MagicMock) -> None:
        self.assertEqual(self.actualizar(evento, FUTBOL)["deporte_id"], 1)


class ApiInscripcionesDeEquiposTests(SimpleTestCase):
    @patch.object(InscripcionEquipoService, "crear", return_value=una_inscripcion_de_equipo())
    def test_post_pasa_los_campos_permitidos_al_servicio(self, crear: MagicMock) -> None:
        respuesta = self.client.post(
            "/api/inscripciones-equipos/",
            data=json.dumps({"evento_id": 4, "equipo_id": 8, "categoria_id": 2, "id": 99}),
            content_type="application/json",
        )

        self.assertEqual(respuesta.status_code, 201)
        crear.assert_called_once_with(evento_id=4, equipo_id=8, categoria_id=2, numero_inscripcion=None)

    @patch.object(InscripcionEquipoService, "obtener_todos", return_value=[])
    def test_get_filtra_por_evento(self, obtener: MagicMock) -> None:
        self.client.get("/api/inscripciones-equipos/", {"evento": "4"})

        obtener.assert_called_once_with(evento="4")
