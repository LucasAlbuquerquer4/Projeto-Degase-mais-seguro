"""Integrações fictícias: Central de Vagas, SIIAD, Hórus e INMET (seção 11 do requisitos.md)."""

from django.apps import AppConfig


class IntegracoesConfig(AppConfig):
    name = "integracoes"
    verbose_name = "Integrações"
