from typing import Any

from django.http import HttpResponse

from .models import Categoria, Deporte, Equipo, InscripcionEquipo
from .tests import ApiDatosTestCase

RUTA = "/api/inscripciones-equipos/"


class InscripcionesEquiposApiTests(ApiDatosTestCase):
    def setUp(self) -> None:
        self.deporte = Deporte.objects.create(nombre="Fútbol")
        self.evento = self.crear_evento(self.deporte)
        self.equipo = Equipo.objects.create(nombre="Barcelona", deporte=self.deporte, ciudad="Guayaquil")
        self.categoria = Categoria.objects.create(evento=self.evento, nombre="Sub-17", cupo_maximo=4)

    def inscribir(self, **cambios: Any) -> HttpResponse:
        datos = {"evento_id": self.evento.id, "equipo_id": self.equipo.id, "numero_inscripcion": "EQ001-001", **cambios}
        return self.enviar("post", RUTA, datos)

    def equipos_filtrados(self, **filtros: Any) -> list[str]:
        return [inscripcion["equipo"]["nombre"] for inscripcion in self.client.get(RUTA, filtros).json()]

    def test_crear_devuelve_201_con_evento_equipo_y_categoria(self) -> None:
        respuesta = self.inscribir(categoria_id=self.categoria.id)

        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos["equipo"]["nombre"], "Barcelona")
        self.assertEqual(datos["categoria"], {"id": self.categoria.id, "nombre": "Sub-17"})
        self.assertEqual(datos["evento"]["deporte"]["nombre"], "Fútbol")
        self.assertEqual(datos["numero_inscripcion"], "EQ001-001")

    def test_sin_categoria_devuelve_categoria_nula(self) -> None:
        datos = self.inscribir().json()

        self.assertIsNone(datos["categoria_id"])
        self.assertIsNone(datos["categoria"])

    def test_el_mismo_equipo_no_se_inscribe_dos_veces_en_un_evento(self) -> None:
        self.inscribir()

        respuesta = self.inscribir(numero_inscripcion="EQ001-002")

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(InscripcionEquipo.objects.count(), 1)

    def test_filtra_por_evento_equipo_y_categoria(self) -> None:
        self.inscribir(categoria_id=self.categoria.id)
        otro = Equipo.objects.create(nombre="Emelec", deporte=self.deporte, ciudad="Guayaquil")
        self.inscribir(equipo_id=otro.id, numero_inscripcion="EQ001-002")
        otro_evento = self.crear_evento(self.deporte, dias=20, nombre="Copa")

        self.assertEqual(sorted(self.equipos_filtrados(evento=self.evento.id)), ["Barcelona", "Emelec"])
        self.assertEqual(self.equipos_filtrados(equipo=otro.id), ["Emelec"])
        self.assertEqual(self.equipos_filtrados(categoria=self.categoria.id), ["Barcelona"])
        self.assertEqual(self.equipos_filtrados(evento=otro_evento.id), [])

    def test_anular_devuelve_204(self) -> None:
        inscripcion_id = self.inscribir().json()["id"]

        self.assertEqual(self.enviar("delete", f"{RUTA}{inscripcion_id}/").status_code, 204)
        self.assertFalse(InscripcionEquipo.objects.exists())

    def test_eliminar_la_categoria_deja_al_equipo_inscrito_sin_categoria(self) -> None:
        self.inscribir(categoria_id=self.categoria.id)

        self.categoria.delete()

        self.assertIsNone(InscripcionEquipo.objects.get().categoria)

    def test_eliminar_el_evento_borra_sus_inscripciones_de_equipos(self) -> None:
        self.inscribir(categoria_id=self.categoria.id)

        self.evento.delete()

        self.assertFalse(InscripcionEquipo.objects.exists())
