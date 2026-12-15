import json
from datetime import timedelta
from typing import Any, Optional
from unittest.mock import patch

from django.db import DataError, OperationalError
from django.http import HttpResponse
from django.test import TestCase
from django.utils import timezone

from .models import Deporte, Evento, EventoParticipante, Participante, Sede, Arbitro, AsignacionArbitro, Equipo
from .repositories import DeporteRepository


class ApiDatosTestCase(TestCase):
    def enviar(self, metodo: str, ruta: str, datos: Optional[dict[str, Any]] = None) -> HttpResponse:
        cuerpo = json.dumps(datos or {})
        return getattr(self.client, metodo)(ruta, data=cuerpo, content_type="application/json")

    def sede(self) -> Sede:
        sede, _ = Sede.objects.get_or_create(
            nombre="Estadio", defaults={"direccion": "Av. 1", "ciudad": "Guayaquil", "capacidad": 1000}
        )
        return sede

    def crear_evento(self, deporte: Deporte, dias: int = 5, **extra: Any) -> Evento:
        return Evento.objects.create(
            nombre=extra.pop("nombre", "Final"),
            deporte=deporte,
            fecha=timezone.now() + timedelta(days=dias),
            sede=self.sede(),
            **extra,
        )


class DeportesApiTests(ApiDatosTestCase):
    def test_crear_deporte_devuelve_201_y_el_registro(self) -> None:
        respuesta = self.enviar("post", "/api/deportes/", {"nombre": "Fútbol", "descripcion": "Once"})

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.json()["nombre"], "Fútbol")
        self.assertTrue(Deporte.objects.filter(nombre="Fútbol").exists())

    def test_campos_no_permitidos_se_ignoran(self) -> None:
        respuesta = self.enviar("post", "/api/deportes/", {"nombre": "Tenis", "id": 999})

        self.assertEqual(respuesta.status_code, 201)
        self.assertNotEqual(respuesta.json()["id"], 999)

    def test_filtro_por_nombre_no_distingue_mayusculas(self) -> None:
        Deporte.objects.create(nombre="Fútbol")
        Deporte.objects.create(nombre="Tenis")

        respuesta = self.client.get("/api/deportes/", {"nombre": "fútbol"})

        self.assertEqual([deporte["nombre"] for deporte in respuesta.json()], ["Fútbol"])

    def test_json_invalido_devuelve_400(self) -> None:
        respuesta = self.client.post("/api/deportes/", data="{no es json", content_type="application/json")

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("JSON", respuesta.json()["error"])

    def test_cuerpo_que_no_es_utf8_devuelve_400(self) -> None:
        cuerpo_windows_1252 = '{"nombre": "Fútbol"}'.encode("cp1252")

        respuesta = self.client.post("/api/deportes/", data=cuerpo_windows_1252, content_type="application/json")

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("JSON", respuesta.json()["error"])

    def test_deporte_duplicado_devuelve_400(self) -> None:
        Deporte.objects.create(nombre="Fútbol")

        respuesta = self.enviar("post", "/api/deportes/", {"nombre": "Fútbol"})

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(Deporte.objects.count(), 1)

    def test_obtener_inexistente_devuelve_404(self) -> None:
        self.assertEqual(self.client.get("/api/deportes/999/").status_code, 404)

    def test_actualizar_modifica_solo_los_campos_enviados(self) -> None:
        deporte = Deporte.objects.create(nombre="Fútbol", descripcion="Original")

        respuesta = self.enviar("patch", f"/api/deportes/{deporte.id}/", {"descripcion": "Nueva"})

        self.assertEqual(respuesta.status_code, 200)
        deporte.refresh_from_db()
        self.assertEqual((deporte.nombre, deporte.descripcion), ("Fútbol", "Nueva"))

    def test_actualizar_inexistente_devuelve_404(self) -> None:
        self.assertEqual(self.enviar("patch", "/api/deportes/999/", {"nombre": "X"}).status_code, 404)

    def test_eliminar_devuelve_204_y_despues_404(self) -> None:
        deporte = Deporte.objects.create(nombre="Fútbol")

        self.assertEqual(self.client.delete(f"/api/deportes/{deporte.id}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/deportes/{deporte.id}/").status_code, 404)


class EventosApiTests(ApiDatosTestCase):
    def test_evento_incluye_deporte_y_total_de_inscritos(self) -> None:
        deporte = Deporte.objects.create(nombre="Fútbol")
        evento = self.crear_evento(deporte, cupo_maximo=10)
        participante = Participante.objects.create(nombre="Ana", apellido="Paz", email="ana@correo.com")
        EventoParticipante.objects.create(evento=evento, participante=participante)

        datos = self.client.get(f"/api/eventos/{evento.id}/").json()

        self.assertEqual(datos["deporte"], {"id": deporte.id, "nombre": "Fútbol"})
        self.assertEqual((datos["total_inscritos"], datos["cupo_maximo"]), (1, 10))

    def test_filtra_por_deporte_y_por_fecha_desde(self) -> None:
        futbol = Deporte.objects.create(nombre="Fútbol")
        tenis = Deporte.objects.create(nombre="Tenis")
        self.crear_evento(futbol, dias=3, nombre="Próximo")
        self.crear_evento(futbol, dias=-3, nombre="Pasado")
        self.crear_evento(tenis, dias=3, nombre="Otro deporte")

        respuesta = self.client.get(
            "/api/eventos/", {"deporte": futbol.id, "desde": timezone.now().isoformat()}
        )

        self.assertEqual([evento["nombre"] for evento in respuesta.json()], ["Próximo"])

    def test_filtro_con_valor_invalido_devuelve_400(self) -> None:
        self.assertEqual(self.client.get("/api/eventos/", {"deporte": "abc"}).status_code, 400)

    def test_crear_evento_con_fecha_en_texto(self) -> None:
        deporte = Deporte.objects.create(nombre="Fútbol")
        fecha = (timezone.now() + timedelta(days=2)).isoformat()

        respuesta = self.enviar(
            "post",
            "/api/eventos/",
            {"nombre": "Final", "deporte_id": deporte.id, "fecha": fecha, "sede_id": self.sede().id},
        )

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.json()["total_inscritos"], 0)


class InscripcionesApiTests(ApiDatosTestCase):
    def setUp(self) -> None:
        deporte = Deporte.objects.create(nombre="Fútbol")
        self.evento = self.crear_evento(deporte)
        self.participante = Participante.objects.create(nombre="Ana", apellido="Paz", email="ana@correo.com")

    def inscribir(self) -> HttpResponse:
        return self.enviar(
            "post",
            "/api/inscripciones/",
            {
                "evento_id": self.evento.id,
                "participante_id": self.participante.id,
                "numero_inscripcion": "EV001-0001",
            },
        )

    def test_crear_inscripcion_y_filtrar_por_evento(self) -> None:
        self.assertEqual(self.inscribir().status_code, 201)

        datos = self.client.get("/api/inscripciones/", {"evento": self.evento.id}).json()

        self.assertEqual(len(datos), 1)
        self.assertEqual(datos[0]["participante"]["nombre_completo"], "Ana Paz")
        self.assertEqual(datos[0]["numero_inscripcion"], "EV001-0001")

    def test_inscripcion_duplicada_devuelve_400(self) -> None:
        self.inscribir()

        self.assertEqual(self.inscribir().status_code, 400)
        self.assertEqual(EventoParticipante.objects.count(), 1)


class SaludApiTests(TestCase):
    def test_salud_reporta_nodo_y_base_de_datos(self) -> None:
        datos = self.client.get("/api/salud/").json()

        self.assertEqual(datos["nodo"], "Capa de Datos")
        self.assertEqual(datos["base_de_datos"]["estado"], "ok")


class EquiposApiTests(ApiDatosTestCase):
    def setUp(self) -> None:
        self.futbol = Deporte.objects.create(nombre="Fútbol")

    def test_crear_equipo_con_fecha_en_texto_e_incluye_deporte(self) -> None:
        respuesta = self.enviar(
            "post",
            "/api/equipos/",
            {"nombre": "Leones", "deporte_id": self.futbol.id, "ciudad": "Quito", "fecha_fundacion": "2000-05-10"},
        )

        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos["deporte"], {"id": self.futbol.id, "nombre": "Fútbol"})
        self.assertEqual(datos["fecha_fundacion"], "2000-05-10")

    def test_filtra_por_nombre_sin_mayusculas_y_por_deporte(self) -> None:
        tenis = Deporte.objects.create(nombre="Tenis")
        Equipo.objects.create(nombre="Leones", deporte=self.futbol, ciudad="Quito")
        Equipo.objects.create(nombre="Raquetas", deporte=tenis, ciudad="Cuenca")

        por_nombre = self.client.get("/api/equipos/", {"nombre": "LEONES"}).json()
        por_deporte = self.client.get("/api/equipos/", {"deporte": tenis.id}).json()

        self.assertEqual([equipo["nombre"] for equipo in por_nombre], ["Leones"])
        self.assertEqual([equipo["nombre"] for equipo in por_deporte], ["Raquetas"])

    def test_actualizar_puede_borrar_la_fecha_de_fundacion(self) -> None:
        equipo = Equipo.objects.create(nombre="Leones", deporte=self.futbol, ciudad="Quito")
        self.enviar("patch", f"/api/equipos/{equipo.id}/", {"fecha_fundacion": "2001-01-01"})

        respuesta = self.enviar("patch", f"/api/equipos/{equipo.id}/", {"fecha_fundacion": None})

        self.assertEqual(respuesta.status_code, 200)
        self.assertIsNone(respuesta.json()["fecha_fundacion"])

    def test_nombre_duplicado_devuelve_400(self) -> None:
        Equipo.objects.create(nombre="Leones", deporte=self.futbol, ciudad="Quito")

        respuesta = self.enviar("post", "/api/equipos/", {"nombre": "Leones", "deporte_id": self.futbol.id, "ciudad": "X"})

        self.assertEqual(respuesta.status_code, 400)

    def test_no_se_borra_un_deporte_con_equipos(self) -> None:
        Equipo.objects.create(nombre="Leones", deporte=self.futbol, ciudad="Quito")

        self.assertEqual(self.client.delete(f"/api/deportes/{self.futbol.id}/").status_code, 400)
        self.assertTrue(Equipo.objects.exists())

    def test_eliminar_equipo(self) -> None:
        equipo = Equipo.objects.create(nombre="Leones", deporte=self.futbol, ciudad="Quito")

        self.assertEqual(self.client.delete(f"/api/equipos/{equipo.id}/").status_code, 204)
        self.assertFalse(Equipo.objects.exists())


class ArbitrosApiTests(ApiDatosTestCase):
    def setUp(self) -> None:
        self.futbol = Deporte.objects.create(nombre="Fútbol")

    def crear_arbitro(self, **extra: Any) -> Arbitro:
        datos = {"nombre": "Luis", "apellido": "Mora", "documento": "0102030405", "nivel": "nacional", **extra}
        return Arbitro.objects.create(deporte=self.futbol, **datos)

    def test_crear_arbitro_incluye_deporte_y_nombre_del_nivel(self) -> None:
        respuesta = self.enviar(
            "post",
            "/api/arbitros/",
            {"nombre": "Luis", "apellido": "Mora", "documento": "0102030405",
             "deporte_id": self.futbol.id, "nivel": "internacional"},
        )

        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos["nombre_completo"], "Luis Mora")
        self.assertEqual(datos["nivel_nombre"], "Internacional")
        self.assertEqual(datos["deporte"], {"id": self.futbol.id, "nombre": "Fútbol"})

    def test_filtra_por_documento_y_por_deporte(self) -> None:
        tenis = Deporte.objects.create(nombre="Tenis")
        self.crear_arbitro()
        Arbitro.objects.create(nombre="Ana", apellido="Paz", documento="0999999999", nivel="provincial", deporte=tenis)

        por_documento = self.client.get("/api/arbitros/", {"documento": "0102030405"}).json()
        por_deporte = self.client.get("/api/arbitros/", {"deporte": tenis.id}).json()

        self.assertEqual([a["nombre_completo"] for a in por_documento], ["Luis Mora"])
        self.assertEqual([a["nombre_completo"] for a in por_deporte], ["Ana Paz"])

    def test_documento_duplicado_devuelve_400(self) -> None:
        self.crear_arbitro()

        respuesta = self.enviar(
            "post",
            "/api/arbitros/",
            {"nombre": "Otro", "apellido": "X", "documento": "0102030405", "deporte_id": self.futbol.id, "nivel": "nacional"},
        )

        self.assertEqual(respuesta.status_code, 400)

    def test_asignacion_incluye_evento_y_arbitro_y_filtra(self) -> None:
        arbitro = self.crear_arbitro()
        evento = self.crear_evento(self.futbol)

        creada = self.enviar("post", "/api/asignaciones-arbitros/", {"evento_id": evento.id, "arbitro_id": arbitro.id})
        por_arbitro = self.client.get("/api/asignaciones-arbitros/", {"arbitro": arbitro.id}).json()

        self.assertEqual(creada.status_code, 201)
        self.assertEqual(por_arbitro[0]["evento"]["deporte"], {"id": self.futbol.id, "nombre": "Fútbol"})
        self.assertEqual(por_arbitro[0]["arbitro"]["nombre_completo"], "Luis Mora")

    def test_asignacion_duplicada_devuelve_400(self) -> None:
        arbitro = self.crear_arbitro()
        evento = self.crear_evento(self.futbol)
        AsignacionArbitro.objects.create(evento=evento, arbitro=arbitro)

        respuesta = self.enviar("post", "/api/asignaciones-arbitros/", {"evento_id": evento.id, "arbitro_id": arbitro.id})

        self.assertEqual(respuesta.status_code, 400)

    def test_no_se_borra_un_deporte_con_arbitros(self) -> None:
        self.crear_arbitro()

        self.assertEqual(self.client.delete(f"/api/deportes/{self.futbol.id}/").status_code, 400)


class ErroresDeBaseDeDatosTests(ApiDatosTestCase):
    @patch.object(DeporteRepository, "create", side_effect=DataError("value too long for type character varying(100)"))
    def test_valor_que_no_cabe_en_la_columna_devuelve_400(self, _crear: Any) -> None:
        respuesta = self.enviar("post", "/api/deportes/", {"nombre": "F" * 150})

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("valores inválidos", respuesta.json()["error"])

    @patch.object(DeporteRepository, "create", side_effect=OperationalError("connection refused"))
    def test_base_de_datos_caida_devuelve_503(self, _crear: Any) -> None:
        respuesta = self.enviar("post", "/api/deportes/", {"nombre": "Fútbol"})

        self.assertEqual(respuesta.status_code, 503)
