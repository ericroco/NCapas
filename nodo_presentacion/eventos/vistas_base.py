from functools import cached_property
from typing import Any

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.views.generic import FormView, TemplateView

Registro = dict[str, Any]


def mensaje_de(error: ValidationError) -> str:
    return " ".join(error.messages)


class ListaView(TemplateView):
    servicio: Any = None
    nombre_lista = "objetos"

    def filtros(self) -> dict[str, str]:
        return {}

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        objetos = self.servicio.obtener_todos(**self.filtros())
        return {**super().get_context_data(**kwargs), self.nombre_lista: objetos}


class ObjetoMixin:
    servicio: Any = None
    nombre_objeto = "objeto"
    kwargs: dict[str, Any]

    @cached_property
    def objeto(self) -> Registro:
        encontrado = self.servicio.obtener_por_id(self.kwargs["pk"])
        if encontrado is None:
            raise Http404("El registro solicitado no existe")
        return encontrado

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        contexto = super().get_context_data(**kwargs)
        return {**contexto, "objeto": self.objeto, self.nombre_objeto: self.objeto}


class DetalleView(ObjetoMixin, TemplateView):
    pass


class GuardarView(FormView):
    servicio: Any = None
    url_exito = ""
    mensaje_exito = ""

    def guardar(self, datos: dict[str, Any]) -> Registro:
        raise NotImplementedError

    def form_valid(self, form: forms.Form) -> HttpResponse:
        try:
            self.guardar(form.cleaned_data)
        except ValidationError as error:
            messages.error(self.request, mensaje_de(error))
            return self.form_invalid(form)
        messages.success(self.request, self.mensaje_exito.format(**form.cleaned_data))
        return self.redirigir_exito()

    def redirigir_exito(self) -> HttpResponse:
        return redirect(self.url_exito)


class CrearView(GuardarView):
    def guardar(self, datos: dict[str, Any]) -> Registro:
        return self.servicio.crear(**datos)


class EditarView(ObjetoMixin, GuardarView):
    def get_initial(self) -> dict[str, Any]:
        return {campo: self.objeto.get(campo) for campo in self.get_form_class().base_fields}

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {**super().get_context_data(**kwargs), "editando": True}

    def guardar(self, datos: dict[str, Any]) -> Registro:
        return self.servicio.actualizar(self.kwargs["pk"], **datos)


class EliminarView(ObjetoMixin, TemplateView):
    url_exito = ""
    mensaje_exito = ""

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        try:
            self.servicio.eliminar(self.kwargs["pk"])
        except ValidationError as error:
            messages.error(request, mensaje_de(error))
        else:
            messages.success(request, self.mensaje_exito)
        return self.redirigir_exito()

    def redirigir_exito(self) -> HttpResponse:
        return redirect(self.url_exito)
