"""Formulários dos cadastros e da tela de entrar."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm, UserChangeForm

from .models import Unidade, Usuario


class FormularioEntrar(AuthenticationForm):
    """Tela de entrar: identificação funcional e senha."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Identificação funcional ou senha incorreta. Confira e tente de novo.",
        "inactive": "Este acesso está desativado. Procure a TI.",
    }


class UnidadeForm(forms.ModelForm):
    """Cadastro da unidade, com o processo SEI que autoriza a fase."""

    processo_sei = forms.CharField(
        label="Processo SEI que autoriza a fase",
        max_length=40,
        required=False,
        help_text="Obrigatório ao cadastrar a unidade e sempre que a fase mudar. "
        "Exemplo: SEI-000000/000000/0000.",
    )

    class Meta:
        model = Unidade
        fields = ["nome", "tipo", "capacidade", "ativa", "fase"]

    def fase_vai_mudar(self):
        return self.instance._state.adding or "fase" in self.changed_data

    def clean(self):
        dados = super().clean()
        if self.fase_vai_mudar() and not (dados.get("processo_sei") or "").strip():
            self.add_error(
                "processo_sei", "Informe o número do processo SEI que autorizou esta fase."
            )
        return dados


class UsuarioCriacaoForm(BaseUserCreationForm):
    class Meta:
        model = Usuario
        fields = ("identificacao_funcional", "nome", "perfil", "unidade")


class UsuarioAlteracaoForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = ("identificacao_funcional", "password", "nome", "perfil", "unidade", "is_active")
