"""Auditoria que só cresce (seção 12 do requisitos.md)."""

from django.apps import AppConfig


class AuditoriaConfig(AppConfig):
    name = "auditoria"
    verbose_name = "Auditoria"
