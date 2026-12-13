"""Auditoria que só cresce (seção 12 do requisitos.md)."""

from django.apps import AppConfig


class AuditoriaConfig(AppConfig):
    name = "auditoria"
    verbose_name = "Auditoria"

    def ready(self):
        # Liga a auditoria aos avisos de entrada e saída do sistema.
        from . import sinais  # noqa: F401
