"""Endereços do plantão e da passagem."""

from django.urls import path

from . import views

app_name = "plantao"

urlpatterns = [
    path("abrir/", views.abrir, name="abrir"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/inconsistencia/", views.registrar_inconsistencia, name="registrar_inconsistencia"),
    path("<int:pk>/passagem/<slug:topico>/", views.preencher, name="preencher"),
    path("<int:pk>/passo/", views.passo, name="passo"),
    path("<int:pk>/receber/", views.receber, name="receber"),
    path("<int:pk>/adendo/", views.adendo, name="adendo"),
    path("<int:pk>/passo-atrasado/", views.passo_atrasado, name="passo_atrasado"),
    path("inconsistencia/<int:pk>/ciencia/", views.ciencia, name="ciencia"),
]
