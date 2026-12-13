"""Formulários dos cadastros e da tela de entrar."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError

from . import entrada
from .models import Unidade, Usuario


class FormularioEntrar(AuthenticationForm):
    """
    Tela de entrar: identificação funcional e senha.

    Depois de 5 senhas erradas seguidas, a entrada fica bloqueada por 15
    minutos (cadastros/entrada.py). As mensagens são as mesmas para uma
    identificação que existe e para uma que não existe.
    """

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Identificação funcional ou senha incorreta. Confira e tente de novo. "
        "Depois de 5 senhas erradas seguidas, a entrada fica bloqueada por 15 minutos.",
        "inactive": "Este acesso está desativado. Procure a TI.",
        "bloqueada": "Entrada bloqueada até %(hora)s, depois de 5 senhas erradas seguidas. "
        "Tente de novo depois desse horário ou procure a TI.",
    }

    def _erro_de_bloqueio(self, bloqueada_ate):
        return ValidationError(
            self.error_messages["bloqueada"],
            code="bloqueada",
            params={"hora": entrada.hora_do_bloqueio(bloqueada_ate)},
        )

    def clean(self):
        identificacao = self.cleaned_data.get("username")
        senha = self.cleaned_data.get("password")
        if identificacao is None or not senha:
            return self.cleaned_data

        ate = entrada.bloqueada_ate(identificacao)
        if ate is not None:
            # Durante o bloqueio, nem a senha certa entra: a senha nem é conferida.
            entrada.recusar_durante_o_bloqueio(self.request, identificacao)
            raise self._erro_de_bloqueio(ate)

        try:
            dados = super().clean()
        except ValidationError:
            situacao = entrada.registrar_senha_errada(self.request, identificacao)
            if situacao.acabou_de_bloquear:
                raise self._erro_de_bloqueio(situacao.bloqueada_ate) from None
            raise

        entrada.registrar_entrada_certa(identificacao)
        return dados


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
        fields = ["nome", "tipo", "capacidade", "ativa", "fase", "escala_horas", "escala_regime"]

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
        fields = ("identificacao_funcional", "nome", "cargo", "perfil", "unidade")


class UsuarioAlteracaoForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = (
            "identificacao_funcional",
            "password",
            "nome",
            "cargo",
            "perfil",
            "unidade",
            "is_active",
        )
