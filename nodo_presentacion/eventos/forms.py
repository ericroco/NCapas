from typing import Any, Iterable

from django import forms

from .servicios_remotos import DeporteService, EventoService, ParticipanteService, SedeService

FORMATO_FECHA_HORA = "%Y-%m-%dT%H:%M"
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
