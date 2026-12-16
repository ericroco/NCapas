from typing import Any, Iterable

from django import forms
from django.utils import timezone

from .servicios_remotos import DeporteService, EventoService, ParticipanteService, SedeService, ArbitroService

FORMATO_FECHA_HORA = "%Y-%m-%dT%H:%M"
FORMATO_FECHA = "%Y-%m-%d"
Registro = dict[str, Any]


def campo_texto(placeholder: str) -> forms.TextInput:
    return forms.TextInput(attrs={"class": "form-control", "placeholder": placeholder})


def area_texto(placeholder: str) -> forms.Textarea:
    return forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": placeholder})


def selector() -> forms.Select:
    return forms.Select(attrs={"class": "form-select"})


def opciones(registros: Iterable[Registro], etiqueta: str, texto_vacio: str) -> list[tuple[Any, str]]:
    return [("", texto_vacio), *[(registro["id"], registro[etiqueta]) for registro in registros]]


class DeporteForm(forms.Form):
    nombre = forms.CharField(
        label="Nombre del Deporte", max_length=100, widget=campo_texto("Ingrese el nombre del deporte")
    )
    descripcion = forms.CharField(
        label="Descripción", required=False, widget=area_texto("Ingrese una descripción del deporte (opcional)")
    )


class SedeForm(forms.Form):
    nombre = forms.CharField(label="Nombre de la Sede", max_length=150, widget=campo_texto("Ingrese el nombre de la sede"))
    direccion = forms.CharField(label="Dirección", max_length=255, widget=campo_texto("Ingrese la dirección"))
    ciudad = forms.CharField(label="Ciudad", max_length=100, widget=campo_texto("Ingrese la ciudad"))
    capacidad = forms.IntegerField(
        label="Capacidad",
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Número de personas"}),
    )


class ParticipanteForm(forms.Form):
    nombre = forms.CharField(label="Nombre", max_length=100, widget=campo_texto("Ingrese el nombre"))
    apellido = forms.CharField(label="Apellido", max_length=100, widget=campo_texto("Ingrese el apellido"))
    email = forms.EmailField(
        label="Email", widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "ejemplo@correo.com"})
    )
    telefono = forms.CharField(
        label="Teléfono", max_length=20, required=False, widget=campo_texto("Ingrese el teléfono (opcional)")
    )


class EventoForm(forms.Form):
    nombre = forms.CharField(
        label="Nombre del Evento", max_length=200, widget=campo_texto("Ingrese el nombre del evento")
    )
    deporte_id = forms.TypedChoiceField(label="Deporte", coerce=int, widget=selector())
    fecha = forms.DateTimeField(
        label="Fecha y Hora",
        widget=forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}, format=FORMATO_FECHA_HORA),
    )
    sede_id = forms.TypedChoiceField(label="Sede", coerce=int, widget=selector())
    descripcion = forms.CharField(
        label="Descripción", required=False, widget=area_texto("Ingrese una descripción del evento (opcional)")
    )
    cupo_maximo = forms.IntegerField(
        label="Cupo Máximo",
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Sin límite si se deja vacío"}),
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["deporte_id"].choices = opciones(DeporteService.obtener_todos(), "nombre", "Seleccione un deporte")
        self.fields["sede_id"].choices = opciones(SedeService.obtener_todos(), "nombre", "Seleccione una sede")


class InscripcionForm(forms.Form):
    evento_id = forms.TypedChoiceField(label="Evento", coerce=int, widget=selector())
    participante_id = forms.TypedChoiceField(label="Participante", coerce=int, widget=selector())
    numero_inscripcion = forms.CharField(
        label="Número de Inscripción",
        max_length=50,
        required=False,
        widget=campo_texto("Se genera automáticamente si se deja vacío"),
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["evento_id"].choices = opciones(
            EventoService.obtener_abiertos_a_inscripcion(), "nombre", "Seleccione un evento con cupo disponible"
        )
        self.fields["participante_id"].choices = opciones(
            ParticipanteService.obtener_todos(), "nombre_completo", "Seleccione un participante"
        )


class InscripcionEnEventoForm(forms.Form):
    participante_id = forms.IntegerField(min_value=1)
    numero_inscripcion = forms.CharField(max_length=50, required=False)


class InscripcionEquipoEnEventoForm(forms.Form):
    equipo_id = forms.IntegerField(min_value=1)
    categoria_id = forms.IntegerField(min_value=1, required=False)
    numero_inscripcion = forms.CharField(max_length=50, required=False)


class CategoriaForm(forms.Form):
    nombre = forms.CharField(
        label="Nombre de la Categoría", max_length=100, widget=campo_texto("Por ejemplo: Sub-17, Femenino, Libre")
    )
    descripcion = forms.CharField(
        label="Descripción", required=False, widget=area_texto("Ingrese una descripción de la categoría (opcional)")
    )
    cupo_maximo = forms.IntegerField(
        label="Cupo Máximo",
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Sin límite si se deja vacío"}),
    )


class EquipoForm(forms.Form):
    nombre = forms.CharField(
        label="Nombre del Equipo", max_length=100, widget=campo_texto("Ingrese el nombre del equipo")
    )
    deporte_id = forms.TypedChoiceField(label="Deporte", coerce=int, widget=selector())
    ciudad = forms.CharField(label="Ciudad", max_length=100, widget=campo_texto("Ingrese la ciudad"))
    fecha_fundacion = forms.DateField(
        label="Fecha de Fundación",
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}, format=FORMATO_FECHA),
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["deporte_id"].choices = opciones(DeporteService.obtener_todos(), "nombre", "Seleccione un deporte")


NIVELES_ARBITRO = [
    ("", "Seleccione un nivel"),
    ("provincial", "Provincial"),
    ("nacional", "Nacional"),
    ("internacional", "Internacional"),
]


class ArbitroForm(forms.Form):
    nombre = forms.CharField(label="Nombre", max_length=100, widget=campo_texto("Ingrese el nombre"))
    apellido = forms.CharField(label="Apellido", max_length=100, widget=campo_texto("Ingrese el apellido"))
    documento = forms.CharField(
        label="Documento de Identidad", max_length=20, widget=campo_texto("Cédula o pasaporte, sin guiones")
    )
    deporte_id = forms.TypedChoiceField(label="Deporte", coerce=int, widget=selector())
    nivel = forms.ChoiceField(label="Nivel / Certificación", choices=NIVELES_ARBITRO, widget=selector())

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["deporte_id"].choices = opciones(DeporteService.obtener_todos(), "nombre", "Seleccione un deporte")


def opciones_eventos_proximos(eventos: Iterable[Registro]) -> list[tuple[Any, str]]:
    ahora = timezone.now()
    proximos = sorted((evento for evento in eventos if evento["fecha"] >= ahora), key=lambda evento: evento["fecha"])
    return [
        ("", "Seleccione un evento próximo"),
        *[
            (
                evento["id"],
                f"{evento['nombre']} · {evento['deporte']['nombre']} · "
                f"{timezone.localtime(evento['fecha']):%d/%m/%Y %H:%M}",
            )
            for evento in proximos
        ],
    ]


class AsignacionArbitroForm(forms.Form):
    evento_id = forms.TypedChoiceField(label="Evento", coerce=int, widget=selector())
    arbitro_id = forms.TypedChoiceField(label="Árbitro", coerce=int, widget=selector())

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["evento_id"].choices = opciones_eventos_proximos(EventoService.obtener_todos())
        self.fields["arbitro_id"].choices = [
            ("", "Seleccione un árbitro"),
            *[
                (arbitro["id"], f"{arbitro['nombre_completo']} · {arbitro['deporte']['nombre']}")
                for arbitro in ArbitroService.obtener_todos()
            ],
        ]
