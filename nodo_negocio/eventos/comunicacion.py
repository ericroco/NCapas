import json
import logging
from datetime import date, datetime
from typing import Any, Optional

import requests
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

logger = logging.getLogger(__name__)

PREFIJO_CAMPOS_FECHA = "fecha"
CABECERAS_JSON = {"Content-Type": "application/json", "Accept": "application/json"}


class NodoNoDisponible(Exception):
    pass


def convertir_fechas(datos: Any) -> Any:
    if isinstance(datos, list):
        return [convertir_fechas(elemento) for elemento in datos]
    if isinstance(datos, dict):
        return {clave: convertir_valor(clave, valor) for clave, valor in datos.items()}
    return datos


def convertir_valor(clave: str, valor: Any) -> Any:
    if isinstance(valor, (dict, list)):
        return convertir_fechas(valor)
    if clave.startswith(PREFIJO_CAMPOS_FECHA) and isinstance(valor, str):
        return interpretar_fecha(valor)
    return valor


def interpretar_fecha(texto: str) -> Any:
    try:
        fecha: Optional[date] = parse_date(texto) or parse_datetime(texto)
    except ValueError:
        return texto
    if isinstance(fecha, datetime) and timezone.is_naive(fecha):
        return timezone.make_aware(fecha)
    return fecha or texto


class ClienteHttp:
    def __init__(self, url_base: str, nombre_nodo: str, tiempo_espera: float) -> None:
        self.url_base = url_base.rstrip("/")
        self.nombre_nodo = nombre_nodo
        self.tiempo_espera = tiempo_espera

    def obtener(self, ruta: str, parametros: Optional[dict[str, Any]] = None) -> Any:
        return self.enviar("GET", ruta, params=parametros)

    def crear(self, ruta: str, datos: dict[str, Any]) -> Any:
        return self.enviar("POST", ruta, data=self.codificar(datos))

    def modificar(self, ruta: str, datos: dict[str, Any]) -> Any:
        return self.enviar("PATCH", ruta, data=self.codificar(datos))

    def reemplazar(self, ruta: str, datos: dict[str, Any]) -> Any:
        return self.enviar("PUT", ruta, data=self.codificar(datos))

    def eliminar(self, ruta: str) -> bool:
        return self.enviar("DELETE", ruta) is True

    def enviar(self, metodo: str, ruta: str, **opciones: Any) -> Any:
        url = f"{self.url_base}{ruta}"
        try:
            respuesta = requests.request(
                metodo, url, headers=CABECERAS_JSON, timeout=self.tiempo_espera, **opciones
            )
        except requests.RequestException as error:
            logger.error("Sin conexión con la %s en %s: %s", self.nombre_nodo, url, error)
            raise NodoNoDisponible(
                f"No se pudo conectar con la {self.nombre_nodo} ({self.url_base})"
            ) from error
        return self.interpretar(respuesta)

    def interpretar(self, respuesta: requests.Response) -> Any:
        if respuesta.status_code == 404:
            return None
        if respuesta.status_code == 204:
            return True
        if respuesta.status_code == 400:
            raise ValidationError(self.mensaje_error(respuesta))
        if respuesta.status_code >= 400:
            logger.error("La %s respondió %s: %s", self.nombre_nodo, respuesta.status_code, respuesta.text[:300])
            raise NodoNoDisponible(self.mensaje_error(respuesta))
        try:
            return convertir_fechas(respuesta.json())
        except ValueError as error:
            raise NodoNoDisponible(
                f"La {self.nombre_nodo} ({self.url_base}) devolvió una respuesta que no es JSON"
            ) from error

    def mensaje_error(self, respuesta: requests.Response) -> str:
        por_defecto = f"La {self.nombre_nodo} respondió con el error {respuesta.status_code}"
        try:
            return respuesta.json().get("error") or por_defecto
        except (ValueError, AttributeError):
            return por_defecto

    @staticmethod
    def codificar(datos: dict[str, Any]) -> str:
        return json.dumps(datos, cls=DjangoJSONEncoder)
