import json
from datetime import timedelta
from typing import Any, Optional

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.http import HttpResponse
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from .models import Deporte, Evento, Sede

ANTES_DE_SEDES = [("eventos", "0002_evento_cupo_maximo")]
CON_SEDES = [("eventos", "0005_remove_evento_lugar")]


def crear_sede(nombre: str = "Estadio Olímpico", **extra: Any) -> Sede:
    datos = {"direccion": "Av. Principal", "ciudad": "Guayaquil", "capacidad": 5000, **extra}
    return Sede.objects.create(nombre=nombre, **datos)


class SedesApiTests(TestCase):
    def enviar(self, metodo: str, ruta: str, datos: Optional[dict[str, Any]] = None) -> HttpResponse:
        return getattr(self.client, metodo)(ruta, data=json.dumps(datos or {}), content_type="application/json")

    def test_crear_sede_devuelve_201_y_el_registro(self) -> None:
        respuesta = self.enviar(
            "post",
            "/api/sedes/",
            {"nombre": "Coliseo", "direccion": "Calle 1", "ciudad": "Quito", "capacidad": 800},
        )

        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual((datos["nombre"], datos["capacidad"], datos["total_eventos"]), ("Coliseo", 800, 0))
        self.assertTrue(Sede.objects.filter(nombre="Coliseo").exists())

    def test_filtro_por_nombre_no_distingue_mayusculas(self) -> None:
        crear_sede("Coliseo Central")
        crear_sede("Estadio Norte")

        respuesta = self.client.get("/api/sedes/", {"nombre": "coliseo central"})

        self.assertEqual([sede["nombre"] for sede in respuesta.json()], ["Coliseo Central"])

    def test_sede_duplicada_devuelve_400(self) -> None:
        crear_sede("Coliseo")

        respuesta = self.enviar(
            "post", "/api/sedes/", {"nombre": "Coliseo", "direccion": "X", "ciudad": "Y", "capacidad": 1}
        )

        self.assertEqual(respuesta.status_code, 400)

    def test_eliminar_sede_con_eventos_devuelve_400(self) -> None:
        sede = crear_sede()
        Evento.objects.create(
            nombre="Final", deporte=Deporte.objects.create(nombre="Fútbol"), sede=sede, fecha=timezone.now()
        )

        respuesta = self.client.delete(f"/api/sedes/{sede.id}/")

        self.assertEqual(respuesta.status_code, 400)
        self.assertTrue(Sede.objects.filter(pk=sede.id).exists())

    def test_eliminar_sede_sin_eventos_devuelve_204(self) -> None:
        sede = crear_sede()

        self.assertEqual(self.client.delete(f"/api/sedes/{sede.id}/").status_code, 204)

    def test_total_eventos_cuenta_los_eventos_de_la_sede(self) -> None:
        sede = crear_sede()
        deporte = Deporte.objects.create(nombre="Fútbol")
        for dias in (1, 2):
            Evento.objects.create(nombre="Partido", deporte=deporte, sede=sede, fecha=timezone.now() + timedelta(dias))

        self.assertEqual(self.client.get(f"/api/sedes/{sede.id}/").json()["total_eventos"], 2)


class EventoConSedeApiTests(TestCase):
    def setUp(self) -> None:
        self.deporte = Deporte.objects.create(nombre="Fútbol")
        self.sede = crear_sede(capacidad=300)

    def test_evento_serializa_su_sede(self) -> None:
        evento = Evento.objects.create(nombre="Final", deporte=self.deporte, sede=self.sede, fecha=timezone.now())

        datos = self.client.get(f"/api/eventos/{evento.id}/").json()

        self.assertEqual(datos["sede_id"], self.sede.id)
        self.assertEqual(
            datos["sede"],
            {"id": self.sede.id, "nombre": "Estadio Olímpico", "ciudad": "Guayaquil", "capacidad": 300},
        )
        self.assertNotIn("lugar", datos)

    def test_crear_evento_con_sede(self) -> None:
        respuesta = self.client.post(
            "/api/eventos/",
            data=json.dumps(
                {"nombre": "Final", "deporte_id": self.deporte.id, "sede_id": self.sede.id,
                 "fecha": timezone.now().isoformat()}
            ),
            content_type="application/json",
        )

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.json()["sede"]["nombre"], "Estadio Olímpico")

    def test_filtra_eventos_por_sede(self) -> None:
        otra = crear_sede("Coliseo")
        Evento.objects.create(nombre="Aquí", deporte=self.deporte, sede=self.sede, fecha=timezone.now())
        Evento.objects.create(nombre="Allá", deporte=self.deporte, sede=otra, fecha=timezone.now())

        respuesta = self.client.get("/api/eventos/", {"sede": self.sede.id})

        self.assertEqual([evento["nombre"] for evento in respuesta.json()], ["Aquí"])


class MigracionSedesTests(TransactionTestCase):
    def migrar(self, destino: list[tuple[str, str]]) -> Any:
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(destino)
        return executor.loader.project_state(destino).apps

    def tearDown(self) -> None:
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def crear_eventos_con_lugar(self, apps: Any, lugares: list[str]) -> None:
        deporte = apps.get_model("eventos", "Deporte").objects.create(nombre="Fútbol")
        EventoHistorico = apps.get_model("eventos", "Evento")
        for indice, lugar in enumerate(lugares):
            EventoHistorico.objects.create(
                nombre=f"Evento {indice}", deporte=deporte, fecha=timezone.now(), lugar=lugar
            )

    def test_crea_una_sede_por_lugar_y_la_asigna(self) -> None:
        apps = self.migrar(ANTES_DE_SEDES)
        self.crear_eventos_con_lugar(apps, ["Estadio", "Estadio", "Coliseo", "", "X" * 200])

        apps = self.migrar(CON_SEDES)

        SedeHistorica = apps.get_model("eventos", "Sede")
        nombres = set(SedeHistorica.objects.values_list("nombre", flat=True))
        self.assertEqual(nombres, {"Estadio", "Coliseo", "Sin sede", "X" * 150})
        sede = SedeHistorica.objects.get(nombre="Estadio")
        self.assertEqual((sede.direccion, sede.ciudad, sede.capacidad), ("Por definir", "Por definir", 1))
        EventoHistorico = apps.get_model("eventos", "Evento")
        self.assertEqual(EventoHistorico.objects.filter(sede__nombre="Estadio").count(), 2)

    def test_reverso_copia_el_nombre_de_la_sede_a_lugar(self) -> None:
        apps = self.migrar(ANTES_DE_SEDES)
        self.crear_eventos_con_lugar(apps, ["Estadio", "Coliseo"])
        self.migrar(CON_SEDES)

        apps = self.migrar(ANTES_DE_SEDES)

        lugares = set(apps.get_model("eventos", "Evento").objects.values_list("lugar", flat=True))
        self.assertEqual(lugares, {"Estadio", "Coliseo"})
