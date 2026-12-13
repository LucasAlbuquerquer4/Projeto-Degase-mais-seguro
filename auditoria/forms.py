"""Filtros da tela de consulta da auditoria."""

from datetime import datetime, time, timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Acao


def _campo_de_data(rotulo):
    return forms.DateField(
        label=rotulo,
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )


def _inicio_do_dia(dia):
    """Meia-noite do dia, no horário de Brasília."""
    return timezone.make_aware(datetime.combine(dia, time.min))


class FiltroDaAuditoria(forms.Form):
    de = _campo_de_data("De")
    ate = _campo_de_data("Até")
    acao = forms.ChoiceField(label="Ação", required=False, choices=[("", "Todas"), *Acao.choices])

    def clean(self):
        dados = super().clean()
        de, ate = dados.get("de"), dados.get("ate")
        if de and ate and de > ate:
            raise ValidationError("A data inicial não pode ser depois da data final.")
        return dados

    def filtrar(self, registros):
        """Aplica os filtros. As datas valem no horário de Brasília."""
        dados = self.cleaned_data
        if dados.get("de"):
            registros = registros.filter(data_hora__gte=_inicio_do_dia(dados["de"]))
        if dados.get("ate"):
            registros = registros.filter(data_hora__lt=_inicio_do_dia(dados["ate"] + timedelta(days=1)))
        if dados.get("acao"):
            registros = registros.filter(acao=dados["acao"])
        return registros
