import json
from datetime import timedelta
from typing import Any, Optional

from django.http import HttpResponse
from django.test import TestCase
from django.utils import timezone

from .models import Categoria, Deporte, Evento, Sede


class CategoriasApiTests(TestCase):
    def setUp(self) -> None:
        self.deporte = Deporte.objects.create(nombre="Fútbol")
        self.evento = self.crear_evento("Final")
        self.otro_evento = self.crear_evento("Semifinal")

    def crear_evento(self, nombre: str) -> Evento:
        return Evento.objects.create(
            nombre=nombre,
            deporte=self.deporte,
            fecha=timezone.now() + timedelta(days=5),
            sede=Sede.objects.get_or_create(
                nombre="Estadio", defaults={"direccion": "Av. Principal", "ciudad": "Loja", "capacidad": 500}
            )[0],
        )

    def enviar(self, metodo: str, ruta: str, datos: Optional[dict[str, Any]] = None) -> HttpResponse:
        return getattr(self.client, metodo)(ruta, data=json.dumps(datos or {}), content_type="application/json")

    def test_crear_categoria_devuelve_201_con_el_evento(self) -> None:
        respuesta = self.enviar(
            "post", "/api/categorias/", {"evento_id": self.evento.id, "nombre": "Sub-17", "cupo_maximo": 20}
        )

        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos["nombre"], "Sub-17")
        self.assertEqual(datos["cupo_maximo"], 20)
        self.assertEqual(datos["evento_id"], self.evento.id)
        self.assertEqual(datos["evento"], {"id": self.evento.id, "nombre": "Final"})

    def test_filtro_por_evento(self) -> None:
        Categoria.objects.create(evento=self.evento, nombre="Libre")
        Categoria.objects.create(evento=self.otro_evento, nombre="Femenino")

        respuesta = self.client.get("/api/categorias/", {"evento": self.evento.id})

        self.assertEqual([categoria["nombre"] for categoria in respuesta.json()], ["Libre"])

    def test_nombre_duplicado_en_el_mismo_evento_devuelve_400(self) -> None:
        Categoria.objects.create(evento=self.evento, nombre="Libre")

        respuesta = self.enviar("post", "/api/categorias/", {"evento_id": self.evento.id, "nombre": "Libre"})

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(Categoria.objects.filter(evento=self.evento).count(), 1)

    def test_mismo_nombre_en_otro_evento_se_permite(self) -> None:
        Categoria.objects.create(evento=self.evento, nombre="Libre")

        respuesta = self.enviar("post", "/api/categorias/", {"evento_id": self.otro_evento.id, "nombre": "Libre"})

        self.assertEqual(respuesta.status_code, 201)

    def test_borrar_el_evento_borra_sus_categorias(self) -> None:
        Categoria.objects.create(evento=self.evento, nombre="Libre")

        respuesta = self.client.delete(f"/api/eventos/{self.evento.id}/")

        self.assertEqual(respuesta.status_code, 204)
        self.assertFalse(Categoria.objects.exists())
