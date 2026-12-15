"""Convierte el texto libre de Evento.lugar en registros de Sede."""
from django.db import migrations

LONGITUD_NOMBRE_SEDE = 150
NOMBRE_SIN_SEDE = "Sin sede"
VALOR_POR_DEFINIR = "Por definir"
CAPACIDAD_INICIAL = 1


def nombre_de_sede(lugar):
    limpio = (lugar or "").strip()[:LONGITUD_NOMBRE_SEDE].strip()
    return limpio or NOMBRE_SIN_SEDE


def lugares_a_sedes(apps, schema_editor):
    Sede = apps.get_model("eventos", "Sede")
    Evento = apps.get_model("eventos", "Evento")
    for evento in Evento.objects.all():
        sede, _ = Sede.objects.get_or_create(
            nombre=nombre_de_sede(evento.lugar),
            defaults={
                "direccion": VALOR_POR_DEFINIR,
                "ciudad": VALOR_POR_DEFINIR,
                "capacidad": CAPACIDAD_INICIAL,
            },
        )
        evento.sede = sede
        evento.save(update_fields=["sede"])


def sedes_a_lugares(apps, schema_editor):
    Evento = apps.get_model("eventos", "Evento")
    for evento in Evento.objects.select_related("sede"):
        evento.lugar = evento.sede.nombre if evento.sede else ""
        evento.save(update_fields=["lugar"])


class Migration(migrations.Migration):

    dependencies = [
        ('eventos', '0006_sede'),
    ]

    operations = [
        migrations.RunPython(lugares_a_sedes, sedes_a_lugares),
    ]
