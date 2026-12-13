"""Formulários do plantão (seção 4.1)."""

from django import forms

from cadastros.texto_livre import campo_de_texto_livre

from .models import LIMITE_DO_EFETIVO, TAMANHO_MAXIMO_DA_INCONSISTENCIA

ROTULO_DA_INCONSISTENCIA = "Inconsistência encontrada"


class AbrirPlantaoForm(forms.Form):
    efetivo_previsto = forms.IntegerField(
        label="Efetivo de agentes previsto",
        min_value=1,
        max_value=LIMITE_DO_EFETIVO,
        help_text="Quantos agentes a escala prevê para este plantão.",
    )
    efetivo_presente = forms.IntegerField(
        label="Efetivo de agentes presente",
        min_value=0,
        max_value=LIMITE_DO_EFETIVO,
        help_text="Quantos agentes estão de fato no plantão agora.",
    )
    li_o_livro = forms.BooleanField(
        label="Li o Livro de Ocorrências e a passagem anterior",
        error_messages={
            "required": "Para abrir o plantão, marque que leu o Livro de Ocorrências "
            "e a passagem anterior."
        },
    )
    inconsistencia = campo_de_texto_livre(
        f"{ROTULO_DA_INCONSISTENCIA} (se houver)",
        max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA,
        required=False,
    )


class InconsistenciaForm(forms.Form):
    texto = campo_de_texto_livre(
        ROTULO_DA_INCONSISTENCIA, max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA
    )
