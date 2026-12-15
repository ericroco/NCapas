from datetime import date, datetime, timedelta
from typing import Any, Optional
from unittest.mock import MagicMock, patch

import requests
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from .comunicacion import ClienteHttp, NodoNoDisponible, convertir_fechas


def en_dias(dias: int) -> datetime:
    return timezone.now() + timedelta(days=dias)


def respuesta_simulada(estado: int, cuerpo: Optional[Any] = None) -> MagicMock:
    respuesta = MagicMock(status_code=estado, text="")
    if cuerpo is None:
        respuesta.json.side_effect = ValueError("sin JSON")
    else:
        respuesta.json.return_value = cuerpo
    return respuesta


class ConvertirFechasTests(SimpleTestCase):
    def test_convierte_fechas_y_fechas_con_hora_anidadas(self) -> None:
        datos = convertir_fechas(
            {"fecha_fundacion": "2020-05-01", "evento": {"fecha": "2026-12-20T15:30:00Z"}, "nombre": "2020-05-01"}
        )

        self.assertEqual(datos["fecha_fundacion"], date(2020, 5, 1))
        self.assertIsInstance(datos["evento"]["fecha"], datetime)
        self.assertEqual(datos["nombre"], "2020-05-01")

    def test_fecha_sin_zona_horaria_queda_con_zona(self) -> None:
        self.assertTrue(timezone.is_aware(convertir_fechas({"fecha": "2026-12-20T15:30:00"})["fecha"]))

    def test_texto_que_no_es_fecha_se_conserva(self) -> None:
        self.assertEqual(convertir_fechas([{"fecha": "mañana"}]), [{"fecha": "mañana"}])


@patch("eventos.comunicacion.requests.request")
class ClienteHttpTests(SimpleTestCase):
    def setUp(self) -> None:
        self.cliente = ClienteHttp("http://datos:8002/", "Capa de Datos", 1)

    def test_respuesta_correcta_devuelve_json_con_fechas(self, enviar: MagicMock) -> None:
        enviar.return_value = respuesta_simulada(200, {"fecha": "2026-12-20T15:30:00Z"})

        self.assertIsInstance(self.cliente.obtener("/api/eventos/1/")["fecha"], datetime)
        self.assertEqual(enviar.call_args.args[1], "http://datos:8002/api/eventos/1/")

    def test_404_devuelve_none(self, enviar: MagicMock) -> None:
        enviar.return_value = respuesta_simulada(404, {"error": "No existe"})

        self.assertIsNone(self.cliente.obtener("/api/eventos/9/"))

    def test_eliminar_devuelve_true_con_204_y_false_con_404(self, enviar: MagicMock) -> None:
        enviar.side_effect = [respuesta_simulada(204), respuesta_simulada(404, {})]

        self.assertTrue(self.cliente.eliminar("/api/eventos/1/"))
        self.assertFalse(self.cliente.eliminar("/api/eventos/1/"))

    def test_400_lanza_validation_error_con_el_mensaje_del_nodo(self, enviar: MagicMock) -> None:
        enviar.return_value = respuesta_simulada(400, {"error": "Registro duplicado"})

        with self.assertRaisesMessage(ValidationError, "Registro duplicado"):
            self.cliente.crear("/api/deportes/", {"nombre": "Fútbol", "fecha": en_dias(1)})

    def test_error_del_servidor_lanza_nodo_no_disponible(self, enviar: MagicMock) -> None:
        enviar.return_value = respuesta_simulada(503, {"error": "La base de datos no está disponible"})

        with self.assertRaisesMessage(NodoNoDisponible, "La base de datos no está disponible"):
            self.cliente.obtener("/api/deportes/")

    def test_sin_conexion_lanza_nodo_no_disponible(self, enviar: MagicMock) -> None:
        enviar.side_effect = requests.ConnectionError("rechazada")

        with self.assertRaisesMessage(NodoNoDisponible, "No se pudo conectar con la Capa de Datos"):
            self.cliente.obtener("/api/deportes/")

    def test_respuesta_que_no_es_json_lanza_nodo_no_disponible(self, enviar: MagicMock) -> None:
        enviar.return_value = respuesta_simulada(200)

        with self.assertRaises(NodoNoDisponible):
            self.cliente.obtener("/api/deportes/")

    def test_codifica_fechas_al_enviar(self, enviar: MagicMock) -> None:
        enviar.return_value = respuesta_simulada(201, {"id": 1})

        self.cliente.crear("/api/eventos/", {"fecha": datetime(2026, 12, 20, 15, 30, tzinfo=timezone.utc)})

        self.assertIn("2026-12-20T15:30:00Z", enviar.call_args.kwargs["data"])
