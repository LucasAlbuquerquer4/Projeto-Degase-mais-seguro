"""Endereços do plantão."""

from django.urls import path

from . import views

app_name = "plantao"

urlpatterns = [
    path("abrir/", views.abrir, name="abrir"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/inconsistencia/", views.registrar_inconsistencia, name="registrar_inconsistencia"),
    path("inconsistencia/<int:pk>/ciencia/", views.ciencia, name="ciencia"),
]
