from datetime import date, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.test import SimpleTestCase
from django.utils import timezone

from .comunicacion import ClienteHttp, NodoNoDisponible
from .servicios_remotos import (
    ArbitroService,
    AsignacionArbitroService,
    CategoriaService,
    DeporteService,
    EquipoService,
    EventoService,
    InscripcionEquipoService,
    InscripcionService,
    ParticipanteService,
    SedeService,
)


def en_dias(dias: int) -> datetime:
    return timezone.now() + timedelta(days=dias)


def un_deporte(**cambios: Any) -> dict[str, Any]:
    return {"id": 1, "nombre": "Fútbol", "descripcion": None, "fecha_creacion": timezone.now(), **cambios}


def un_evento(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 4,
        "nombre": "Final",
        "deporte_id": 1,
        "deporte": {"id": 1, "nombre": "Fútbol"},
        "fecha": en_dias(3),
        "sede_id": 2,
        "sede": {"id": 2, "nombre": "Estadio Olímpico", "ciudad": "Guayaquil", "capacidad": 500},
        "descripcion": None,
        "cupo_maximo": 10,
        "total_inscritos": 1,
        "inscripcion_abierta": True,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def un_participante(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 7,
        "nombre": "Ana",
        "apellido": "Paz",
        "nombre_completo": "Ana Paz",
        "email": "ana@correo.com",
        "telefono": None,
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def una_inscripcion(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 3,
        "evento_id": 4,
        "participante_id": 7,
        "evento": {"id": 4, "nombre": "Final", "fecha": en_dias(3), "deporte": {"id": 1, "nombre": "Fútbol"}},
        "participante": {"id": 7, "nombre_completo": "Ana Paz", "email": "ana@correo.com"},
        "numero_inscripcion": "EV004-0001",
        "fecha_inscripcion": timezone.now(),
        **cambios,
    }


def mensajes(respuesta: HttpResponse) -> list[str]:
    return [str(mensaje) for mensaje in get_messages(respuesta.wsgi_request)]


@patch.object(InscripcionService, "obtener_todos", return_value=[una_inscripcion()])
@patch.object(ParticipanteService, "obtener_todos", return_value=[un_participante()])
@patch.object(EventoService, "obtener_proximos", return_value=[un_evento()])
@patch.object(EventoService, "obtener_todos", return_value=[un_evento(), un_evento(id=5)])
@patch.object(DeporteService, "obtener_todos", return_value=[un_deporte()])
class InicioTests(SimpleTestCase):
    def test_muestra_totales_y_proximos_eventos(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/")

        self.assertEqual(respuesta.context["total_eventos"], 2)
        self.assertEqual(respuesta.context["total_inscripciones"], 1)
        self.assertContains(respuesta, "Final")

    def test_capa_de_negocio_caida_muestra_pagina_503(self, deportes: MagicMock, *_simulados: MagicMock) -> None:
        deportes.side_effect = NodoNoDisponible("No se pudo conectar con la Capa de Lógica de Negocio")

        respuesta = self.client.get("/")

        self.assertContains(respuesta, "No se pudo conectar con la Capa de Lógica de Negocio", status_code=503)


class DeporteVistasTests(SimpleTestCase):
    @patch.object(DeporteService, "obtener_todos", return_value=[un_deporte(), un_deporte(id=2, nombre="Tenis")])
    def test_lista_muestra_deportes(self, _listar: MagicMock) -> None:
        respuesta = self.client.get("/deportes/")

        self.assertContains(respuesta, "Tenis")
        self.assertContains(respuesta, "/deportes/2/editar/")

    @patch.object(DeporteService, "crear", return_value=un_deporte())
    def test_crear_envia_los_datos_del_formulario_a_la_capa_de_negocio(self, crear: MagicMock) -> None:
        respuesta = self.client.post("/deportes/crear/", {"nombre": "Fútbol", "descripcion": ""})

        crear.assert_called_once_with(nombre="Fútbol", descripcion="")
        self.assertRedirects(respuesta, "/deportes/", fetch_redirect_response=False)
        self.assertIn('Deporte "Fútbol" creado exitosamente.', mensajes(respuesta))

    @patch.object(DeporteService, "crear", side_effect=ValidationError("Ya existe un deporte con el nombre 'Fútbol'"))
    def test_crear_muestra_el_error_de_negocio(self, _crear: MagicMock) -> None:
        respuesta = self.client.post("/deportes/crear/", {"nombre": "Fútbol"})

        self.assertContains(respuesta, "Ya existe un deporte con el nombre")

    @patch.object(DeporteService, "crear")
    def test_formulario_invalido_no_llama_al_servicio(self, crear: MagicMock) -> None:
        respuesta = self.client.post("/deportes/crear/", {"nombre": ""})

        self.assertEqual(respuesta.status_code, 200)
        crear.assert_not_called()

    @patch.object(DeporteService, "actualizar", return_value=un_deporte())
    @patch.object(DeporteService, "obtener_por_id", return_value=un_deporte(descripcion="Once"))
    def test_editar_precarga_y_actualiza(self, _obtener: MagicMock, actualizar: MagicMock) -> None:
        self.assertContains(self.client.get("/deportes/1/editar/"), 'value="Fútbol"')

        self.client.post("/deportes/1/editar/", {"nombre": "Fútbol 11", "descripcion": "Once"})

        actualizar.assert_called_once_with(1, nombre="Fútbol 11", descripcion="Once")

    @patch.object(DeporteService, "eliminar", return_value=True)
    @patch.object(DeporteService, "obtener_por_id", return_value=un_deporte())
    def test_eliminar_pasa_por_la_capa_de_negocio(self, _obtener: MagicMock, eliminar: MagicMock) -> None:
        respuesta = self.client.post("/deportes/1/eliminar/")

        eliminar.assert_called_once_with(1)
        self.assertRedirects(respuesta, "/deportes/", fetch_redirect_response=False)

    @patch.object(DeporteService, "eliminar", side_effect=ValidationError("tiene eventos asociados"))
    @patch.object(DeporteService, "obtener_por_id", return_value=un_deporte())
    def test_eliminar_muestra_la_regla_de_negocio(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/deportes/1/eliminar/")

        self.assertIn("tiene eventos asociados", mensajes(respuesta))

    @patch.object(DeporteService, "obtener_por_id", return_value=None)
    def test_detalle_inexistente_devuelve_404(self, _obtener: MagicMock) -> None:
        self.assertEqual(self.client.get("/deportes/9/").status_code, 404)

    @patch.object(EventoService, "obtener_todos", return_value=[un_evento()])
    @patch.object(DeporteService, "obtener_por_id", return_value=un_deporte())
    def test_detalle_muestra_eventos_del_deporte(self, _obtener: MagicMock, eventos: MagicMock) -> None:
        self.assertContains(self.client.get("/deportes/1/"), "Final")
        eventos.assert_called_once_with(deporte=1)


@patch.object(InscripcionEquipoService, "obtener_todos", new=MagicMock(return_value=[]))
@patch.object(EquipoService, "obtener_todos", new=MagicMock(return_value=[]))
@patch.object(CategoriaService, "obtener_por_evento", new=MagicMock(return_value=[]))
@patch.object(DeporteService, "obtener_todos", return_value=[un_deporte()])
class EventoVistasTests(SimpleTestCase):
    def setUp(self) -> None:
        sedes = patch.object(SedeService, "obtener_todos", return_value=[{"id": 2, "nombre": "Estadio Olímpico"}])
        sedes.start()
        self.addCleanup(sedes.stop)

    @patch.object(EventoService, "crear", return_value=un_evento())
    def test_crear_convierte_los_tipos_del_formulario(self, crear: MagicMock, _deportes: MagicMock) -> None:
        self.client.post(
            "/eventos/crear/",
            {
                "nombre": "Final",
                "deporte_id": "1",
                "fecha": "2030-05-10T18:30",
                "sede_id": "2",
                "descripcion": "",
                "cupo_maximo": "20",
            },
        )

        datos = crear.call_args.kwargs
        self.assertEqual((datos["deporte_id"], datos["sede_id"], datos["cupo_maximo"]), (1, 2, 20))
        self.assertTrue(timezone.is_aware(datos["fecha"]))

    @patch.object(EventoService, "obtener_por_id")
    def test_editar_muestra_la_fecha_en_formato_del_navegador(self, obtener: MagicMock, _deportes: MagicMock) -> None:
        fecha = timezone.make_aware(datetime(2030, 5, 10, 18, 30))
        obtener.return_value = un_evento(fecha=fecha)

        self.assertContains(self.client.get("/eventos/4/editar/"), 'value="2030-05-10T18:30"')

    @patch.object(ParticipanteService, "obtener_todos")
    @patch.object(InscripcionService, "obtener_todos", return_value=[una_inscripcion()])
    @patch.object(EventoService, "obtener_por_id", return_value=un_evento())
    def test_detalle_ofrece_solo_participantes_no_inscritos(
        self, _evento: MagicMock, _inscripciones: MagicMock, participantes: MagicMock, _deportes: MagicMock
    ) -> None:
        participantes.return_value = [un_participante(), un_participante(id=8, nombre_completo="Luis Mora")]

        respuesta = self.client.get("/eventos/4/")

        self.assertEqual([p["id"] for p in respuesta.context["participantes_disponibles"]], [8])
        self.assertContains(respuesta, "EV004-0001")

    @patch.object(ParticipanteService, "obtener_todos")
    @patch.object(InscripcionService, "obtener_todos", return_value=[])
    @patch.object(EventoService, "obtener_por_id", return_value=un_evento(inscripcion_abierta=False))
    def test_detalle_con_inscripcion_cerrada_no_ofrece_formulario(
        self, _evento: MagicMock, _inscripciones: MagicMock, participantes: MagicMock, _deportes: MagicMock
    ) -> None:
        respuesta = self.client.get("/eventos/4/")

        self.assertNotContains(respuesta, "/eventos/4/inscribir/")
        participantes.assert_not_called()


class InscripcionVistasTests(SimpleTestCase):
    @patch.object(InscripcionService, "crear", return_value=una_inscripcion())
    def test_inscribir_desde_el_evento(self, crear: MagicMock) -> None:
        respuesta = self.client.post("/eventos/4/inscribir/", {"participante_id": "7", "numero_inscripcion": ""})

        crear.assert_called_once_with(evento_id=4, participante_id=7, numero_inscripcion="")
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)
        self.assertIn("Inscripción EV004-0001 registrada para Ana Paz.", mensajes(respuesta))

    @patch.object(InscripcionService, "crear")
    def test_inscribir_sin_participante_no_llama_al_servicio(self, crear: MagicMock) -> None:
        respuesta = self.client.post("/eventos/4/inscribir/", {})

        crear.assert_not_called()
        self.assertIn("Seleccione un participante para inscribir.", mensajes(respuesta))

    @patch.object(InscripcionService, "crear", side_effect=ValidationError("alcanzó su cupo máximo de 10"))
    def test_inscribir_muestra_la_regla_de_negocio(self, _crear: MagicMock) -> None:
        respuesta = self.client.post("/eventos/4/inscribir/", {"participante_id": "7"})

        self.assertIn("alcanzó su cupo máximo de 10", mensajes(respuesta))

    @patch.object(InscripcionService, "eliminar", return_value=True)
    @patch.object(InscripcionService, "obtener_por_id", return_value=una_inscripcion())
    def test_anular_vuelve_al_evento(self, _obtener: MagicMock, eliminar: MagicMock) -> None:
        respuesta = self.client.post("/inscripciones/3/anular/", {"volver_a": "evento"})

        eliminar.assert_called_once_with(3)
        self.assertRedirects(respuesta, "/eventos/4/", fetch_redirect_response=False)

    @patch.object(InscripcionService, "eliminar", side_effect=ValidationError("ya se realizó"))
    @patch.object(InscripcionService, "obtener_por_id", return_value=una_inscripcion())
    def test_anular_con_destino_desconocido_vuelve_a_la_lista(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/inscripciones/3/anular/", {"volver_a": "https://otro-sitio.com"})

        self.assertRedirects(respuesta, "/inscripciones/", fetch_redirect_response=False)
        self.assertIn("ya se realizó", mensajes(respuesta))

    @patch.object(InscripcionService, "obtener_por_id", return_value=None)
    def test_anular_inexistente_devuelve_404(self, _obtener: MagicMock) -> None:
        self.assertEqual(self.client.post("/inscripciones/9/anular/").status_code, 404)

    @patch.object(EventoService, "obtener_todos", return_value=[un_evento()])
    @patch.object(InscripcionService, "obtener_todos", return_value=[una_inscripcion()])
    def test_lista_filtra_solo_con_identificadores_numericos(self, inscripciones: MagicMock, _eventos: MagicMock) -> None:
        self.client.get("/inscripciones/", {"evento": "4"})
        self.client.get("/inscripciones/", {"evento": "4 OR 1=1"})

        self.assertEqual(inscripciones.call_args_list[0].kwargs, {"evento": "4"})
        self.assertEqual(inscripciones.call_args_list[1].kwargs, {})

    @patch.object(InscripcionService, "crear", return_value=una_inscripcion())
    @patch.object(ParticipanteService, "obtener_todos", return_value=[un_participante()])
    @patch.object(EventoService, "obtener_abiertos_a_inscripcion", return_value=[un_evento()])
    def test_formulario_general_de_inscripcion(self, _eventos: MagicMock, _participantes: MagicMock, crear: MagicMock) -> None:
        self.assertContains(self.client.get("/inscripciones/crear/", {"evento": "4"}), 'value="4" selected')

        self.client.post("/inscripciones/crear/", {"evento_id": "4", "participante_id": "7"})

        crear.assert_called_once_with(evento_id=4, participante_id=7, numero_inscripcion="")


class ParticipanteVistasTests(SimpleTestCase):
    @patch.object(InscripcionService, "obtener_todos", return_value=[una_inscripcion()])
    @patch.object(ParticipanteService, "obtener_por_id", return_value=un_participante())
    def test_detalle_muestra_sus_inscripciones(self, _obtener: MagicMock, inscripciones: MagicMock) -> None:
        self.assertContains(self.client.get("/participantes/7/"), "EV004-0001")
        inscripciones.assert_called_once_with(participante=7)

    @patch.object(ParticipanteService, "crear", return_value=un_participante())
    def test_crear_participante(self, crear: MagicMock) -> None:
        self.client.post("/participantes/crear/", {"nombre": "Ana", "apellido": "Paz", "email": "ana@correo.com"})

        crear.assert_called_once_with(nombre="Ana", apellido="Paz", email="ana@correo.com", telefono="")


class NodosVistaTests(SimpleTestCase):
    @patch("eventos.views.estado_capa_negocio")
    def test_muestra_el_estado_de_las_tres_capas(self, estado: MagicMock) -> None:
        estado.return_value = {
            "estado": "ok",
            "responsable": "Daniel",
            "url": "http://192.168.1.20:8001",
            "capa_datos": {
                "estado": "ok",
                "responsable": "Ricardo",
                "url": "http://192.168.1.30:8002",
                "base_de_datos": {"motor": "postgresql", "estado": "ok"},
            },
        }

        respuesta = self.client.get("/nodos/")

        for texto in ("Daniel", "Ricardo", "postgresql", "http://192.168.1.20:8001"):
            self.assertContains(respuesta, texto)

    @patch.object(ClienteHttp, "obtener", side_effect=NodoNoDisponible("No se pudo conectar con la Capa de Lógica"))
    def test_capa_de_negocio_caida(self, _obtener: MagicMock) -> None:
        respuesta = self.client.get("/nodos/")

        self.assertContains(respuesta, "Caído")
        self.assertContains(respuesta, "la capa de negocio no responde")


class ServiciosRemotosTests(SimpleTestCase):
    @patch.object(ClienteHttp, "reemplazar", return_value=un_deporte())
    def test_actualizar_usa_put_sobre_el_recurso(self, reemplazar: MagicMock) -> None:
        DeporteService.actualizar(1, nombre="Fútbol")

        reemplazar.assert_called_once_with("/api/deportes/1/", {"nombre": "Fútbol"})

    @patch.object(ClienteHttp, "obtener", return_value=None)
    def test_listas_vacias_cuando_no_hay_respuesta(self, _obtener: MagicMock) -> None:
        self.assertEqual(EventoService.obtener_proximos(), [])
        self.assertEqual(EventoService.obtener_abiertos_a_inscripcion(), [])


def un_equipo(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 5,
        "nombre": "Leones",
        "deporte_id": 1,
        "deporte": {"id": 1, "nombre": "Fútbol"},
        "ciudad": "Quito",
        "fecha_fundacion": date(2000, 5, 10),
        "fecha_creacion": timezone.now(),
        **cambios,
    }


@patch.object(InscripcionEquipoService, "obtener_todos", new=MagicMock(return_value=[]))
@patch.object(DeporteService, "obtener_todos", return_value=[un_deporte()])
class EquipoVistasTests(SimpleTestCase):
    @patch.object(EquipoService, "obtener_todos", return_value=[un_equipo(), un_equipo(id=6, nombre="Tigres")])
    def test_lista_muestra_equipos(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/equipos/")

        self.assertContains(respuesta, "Tigres")
        self.assertContains(respuesta, "10/05/2000")
        self.assertContains(respuesta, "/equipos/6/editar/")

    @patch.object(EquipoService, "crear", return_value=un_equipo())
    def test_crear_envia_los_datos_a_la_capa_de_negocio(self, crear: MagicMock, _deportes: MagicMock) -> None:
        respuesta = self.client.post(
            "/equipos/crear/", {"nombre": "Leones", "deporte_id": "1", "ciudad": "Quito", "fecha_fundacion": "2000-05-10"}
        )

        crear.assert_called_once_with(nombre="Leones", deporte_id=1, ciudad="Quito", fecha_fundacion=date(2000, 5, 10))
        self.assertRedirects(respuesta, "/equipos/", fetch_redirect_response=False)
        self.assertIn('Equipo "Leones" creado exitosamente.', mensajes(respuesta))

    @patch.object(EquipoService, "crear", side_effect=ValidationError("Ya existe un equipo con el nombre 'Leones'"))
    def test_crear_muestra_el_error_de_negocio(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/equipos/crear/", {"nombre": "Leones", "deporte_id": "1", "ciudad": "Quito"})

        self.assertContains(respuesta, "Ya existe un equipo con el nombre")

    @patch.object(EquipoService, "crear")
    def test_deporte_no_listado_no_llama_al_servicio(self, crear: MagicMock, _deportes: MagicMock) -> None:
        respuesta = self.client.post("/equipos/crear/", {"nombre": "Leones", "deporte_id": "99", "ciudad": "Quito"})

        self.assertEqual(respuesta.status_code, 200)
        crear.assert_not_called()

    @patch.object(EquipoService, "actualizar", return_value=un_equipo())
    @patch.object(EquipoService, "obtener_por_id", return_value=un_equipo())
    def test_editar_precarga_y_actualiza(self, _obtener: MagicMock, actualizar: MagicMock, _deportes: MagicMock) -> None:
        formulario = self.client.get("/equipos/5/editar/")
        self.assertContains(formulario, 'value="Leones"')
        self.assertContains(formulario, 'value="2000-05-10"')

        self.client.post("/equipos/5/editar/", {"nombre": "Leones", "deporte_id": "1", "ciudad": "Cuenca"})

        actualizar.assert_called_once_with(5, nombre="Leones", deporte_id=1, ciudad="Cuenca", fecha_fundacion=None)

    @patch.object(EquipoService, "eliminar", return_value=True)
    @patch.object(EquipoService, "obtener_por_id", return_value=un_equipo())
    def test_eliminar_pasa_por_la_capa_de_negocio(self, _obtener: MagicMock, eliminar: MagicMock, _d: MagicMock) -> None:
        self.assertContains(self.client.get("/equipos/5/eliminar/"), "Leones")

        respuesta = self.client.post("/equipos/5/eliminar/")

        eliminar.assert_called_once_with(5)
        self.assertRedirects(respuesta, "/equipos/", fetch_redirect_response=False)

    @patch.object(EquipoService, "obtener_por_id", return_value=un_equipo())
    def test_detalle_muestra_el_equipo(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/equipos/5/")

        self.assertContains(respuesta, "Quito")
        self.assertContains(respuesta, "Fútbol")

    @patch.object(EquipoService, "obtener_por_id", return_value=None)
    def test_detalle_inexistente_devuelve_404(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.client.get("/equipos/9/").status_code, 404)


def un_arbitro(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 9,
        "nombre": "Luis",
        "apellido": "Mora",
        "nombre_completo": "Luis Mora",
        "documento": "0102030405",
        "deporte_id": 1,
        "deporte": {"id": 1, "nombre": "Fútbol"},
        "nivel": "nacional",
        "nivel_nombre": "Nacional",
        "fecha_creacion": timezone.now(),
        **cambios,
    }


def una_asignacion(**cambios: Any) -> dict[str, Any]:
    return {
        "id": 20,
        "evento_id": 4,
        "arbitro_id": 9,
        "evento": {"id": 4, "nombre": "Final", "fecha": en_dias(3), "sede": {"id": 2, "nombre": "Estadio"},
                   "deporte": {"id": 1, "nombre": "Fútbol"}},
        "arbitro": {"id": 9, "nombre_completo": "Luis Mora", "documento": "0102030405"},
        "fecha_asignacion": timezone.now(),
        **cambios,
    }


DATOS_ARBITRO = {"nombre": "Luis", "apellido": "Mora", "documento": "0102030405", "deporte_id": "1", "nivel": "nacional"}


@patch.object(DeporteService, "obtener_todos", return_value=[un_deporte()])
class ArbitroVistasTests(SimpleTestCase):
    @patch.object(ArbitroService, "obtener_todos", return_value=[un_arbitro(), un_arbitro(id=10, nombre_completo="Ana Paz")])
    def test_lista_muestra_arbitros_con_nivel(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/arbitros/")

        self.assertContains(respuesta, "Ana Paz")
        self.assertContains(respuesta, "Nacional")
        self.assertContains(respuesta, "/arbitros/10/editar/")

    @patch.object(ArbitroService, "crear", return_value=un_arbitro())
    def test_crear_envia_los_datos_a_la_capa_de_negocio(self, crear: MagicMock, _deportes: MagicMock) -> None:
        respuesta = self.client.post("/arbitros/crear/", DATOS_ARBITRO)

        crear.assert_called_once_with(nombre="Luis", apellido="Mora", documento="0102030405", deporte_id=1, nivel="nacional")
        self.assertRedirects(respuesta, "/arbitros/", fetch_redirect_response=False)
        self.assertIn('Árbitro "Luis Mora" creado exitosamente.', mensajes(respuesta))

    @patch.object(ArbitroService, "crear", side_effect=ValidationError("Ya existe un árbitro con el documento '0102030405'"))
    def test_crear_muestra_el_error_de_negocio(self, *_simulados: MagicMock) -> None:
        self.assertContains(self.client.post("/arbitros/crear/", DATOS_ARBITRO), "Ya existe un árbitro con el documento")

    @patch.object(ArbitroService, "crear")
    def test_nivel_invalido_no_llama_al_servicio(self, crear: MagicMock, _deportes: MagicMock) -> None:
        self.assertEqual(self.client.post("/arbitros/crear/", {**DATOS_ARBITRO, "nivel": "mundial"}).status_code, 200)
        crear.assert_not_called()

    @patch.object(ArbitroService, "actualizar", return_value=un_arbitro())
    @patch.object(ArbitroService, "obtener_por_id", return_value=un_arbitro())
    def test_editar_precarga_y_actualiza(self, _obtener: MagicMock, actualizar: MagicMock, _deportes: MagicMock) -> None:
        formulario = self.client.get("/arbitros/9/editar/")
        self.assertContains(formulario, 'value="0102030405"')
        self.assertContains(formulario, '<option value="nacional" selected>')

        self.client.post("/arbitros/9/editar/", {**DATOS_ARBITRO, "nivel": "internacional"})

        actualizar.assert_called_once_with(
            9, nombre="Luis", apellido="Mora", documento="0102030405", deporte_id=1, nivel="internacional"
        )

    @patch.object(AsignacionArbitroService, "obtener_todos", return_value=[una_asignacion()])
    @patch.object(ArbitroService, "obtener_por_id", return_value=un_arbitro())
    def test_detalle_muestra_eventos_asignados(self, _obtener: MagicMock, asignaciones: MagicMock, _d: MagicMock) -> None:
        respuesta = self.client.get("/arbitros/9/")

        self.assertContains(respuesta, "Final")
        self.assertContains(respuesta, "/arbitros/asignaciones/crear/?arbitro=9")
        asignaciones.assert_called_once_with(arbitro=9)

    @patch.object(ArbitroService, "eliminar", side_effect=ValidationError("tiene 1 evento(s) próximo(s) asignado(s)"))
    @patch.object(ArbitroService, "obtener_por_id", return_value=un_arbitro())
    def test_eliminar_muestra_la_regla_de_negocio(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/arbitros/9/eliminar/")

        self.assertIn("tiene 1 evento(s) próximo(s) asignado(s)", mensajes(respuesta))
        self.assertRedirects(respuesta, "/arbitros/", fetch_redirect_response=False)

    @patch.object(ArbitroService, "obtener_por_id", return_value=None)
    def test_detalle_inexistente_devuelve_404(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.client.get("/arbitros/99/").status_code, 404)


@patch.object(ArbitroService, "obtener_todos", return_value=[un_arbitro()])
@patch.object(EventoService, "obtener_todos", return_value=[un_evento(), un_evento(id=5, nombre="Pasado", fecha=en_dias(-2))])
class AsignacionArbitroVistasTests(SimpleTestCase):
    def test_formulario_solo_ofrece_eventos_proximos_y_precarga(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.get("/arbitros/asignaciones/crear/?evento=4&arbitro=9")

        self.assertContains(respuesta, '<option value="4" selected>')
        self.assertContains(respuesta, '<option value="9" selected>')
        self.assertNotContains(respuesta, "Pasado")

    @patch.object(AsignacionArbitroService, "crear", return_value=una_asignacion())
    def test_asignar_envia_a_la_capa_de_negocio(self, crear: MagicMock, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/arbitros/asignaciones/crear/", {"evento_id": "4", "arbitro_id": "9"})

        crear.assert_called_once_with(evento_id=4, arbitro_id=9)
        self.assertRedirects(respuesta, "/arbitros/asignaciones/", fetch_redirect_response=False)

    @patch.object(AsignacionArbitroService, "crear",
                  side_effect=ValidationError("'Luis Mora' ya tiene asignado el evento 'Semifinal' a la misma hora"))
    def test_asignar_muestra_la_regla_de_negocio(self, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/arbitros/asignaciones/crear/", {"evento_id": "4", "arbitro_id": "9"})

        self.assertContains(respuesta, "a la misma hora")

    @patch.object(AsignacionArbitroService, "obtener_todos", return_value=[una_asignacion()])
    def test_lista_filtra_por_evento(self, listar: MagicMock, *_simulados: MagicMock) -> None:
        self.assertContains(self.client.get("/arbitros/asignaciones/", {"evento": "4"}), "Luis Mora")
        listar.assert_called_once_with(evento="4")

    @patch.object(AsignacionArbitroService, "eliminar", return_value=True)
    @patch.object(AsignacionArbitroService, "obtener_por_id", return_value=una_asignacion())
    def test_anular_vuelve_al_arbitro(self, _obtener: MagicMock, eliminar: MagicMock, *_simulados: MagicMock) -> None:
        respuesta = self.client.post("/arbitros/asignaciones/20/anular/", {"volver_a": "arbitro"})

        eliminar.assert_called_once_with(20)
        self.assertRedirects(respuesta, "/arbitros/9/", fetch_redirect_response=False)

    @patch.object(AsignacionArbitroService, "obtener_por_id", return_value=None)
    def test_anular_inexistente_devuelve_404(self, *_simulados: MagicMock) -> None:
        self.assertEqual(self.client.post("/arbitros/asignaciones/99/anular/").status_code, 404)
