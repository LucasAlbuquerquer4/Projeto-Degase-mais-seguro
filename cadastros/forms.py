"""Formulários dos cadastros e da tela de entrar."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from django.core.validators import DecimalValidator, MaxValueValidator, MinValueValidator
from django.db.models import Q

from . import entrada
from .models import (
    LIVRO_ALTURA_MAXIMA_CM,
    LIVRO_ALTURA_MINIMA_CM,
    LIVRO_LARGURA_MAXIMA_CM,
    LIVRO_LARGURA_MINIMA_CM,
    MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA,
    Turma,
    Unidade,
    Usuario,
)

MEDIDAS_DA_PAGINA_DO_LIVRO = {
    "livro_largura_cm": (LIVRO_LARGURA_MINIMA_CM, LIVRO_LARGURA_MAXIMA_CM),
    "livro_altura_cm": (LIVRO_ALTURA_MINIMA_CM, LIVRO_ALTURA_MAXIMA_CM),
}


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
        fields = [
            "nome",
            "municipio",
            "tipo",
            "capacidade",
            "ativa",
            "fase",
            "escala_horas",
            "escala_regime",
            "livro_largura_cm",
            "livro_altura_cm",
            "imprimir_relacao_nominal",
        ]
        # Medidas com vírgula, como se escreve no Brasil: 21,5.
        localized_fields = ["livro_largura_cm", "livro_altura_cm"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Uma medida fora do limite recebe uma mensagem sobre o limite em
        # centímetros, e não sobre a quantidade de dígitos.
        for nome, (minimo, maximo) in MEDIDAS_DA_PAGINA_DO_LIVRO.items():
            self.fields[nome].validators = [
                MinValueValidator(minimo),
                MaxValueValidator(maximo),
                DecimalValidator(max_digits=None, decimal_places=1),
            ]

    def fase_vai_mudar(self):
        return self.instance._state.adding or "fase" in self.changed_data

    def clean(self):
        dados = super().clean()
        if self.fase_vai_mudar() and not (dados.get("processo_sei") or "").strip():
            self.add_error(
                "processo_sei", "Informe o número do processo SEI que autorizou esta fase."
            )
        # A página do Livro leva as duas medidas ou nenhuma. Se uma delas já
        # está com erro, a pessoa vê só esse erro.
        if not set(MEDIDAS_DA_PAGINA_DO_LIVRO) & set(self.errors):
            largura, altura = dados.get("livro_largura_cm"), dados.get("livro_altura_cm")
            if (largura is None) != (altura is None):
                campo = "livro_largura_cm" if largura is None else "livro_altura_cm"
                self.add_error(campo, MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA)
        return dados


CAMPOS_DO_QUADRO = ("turma", "diarista", "horario_de_expediente")

MENSAGEM_SEM_ACESSO_SEM_SENHA = (
    "Quem está sem acesso ao sistema não tem senha. Deixe a senha em branco ou escolha um perfil."
)


class _EscolhaDeTurma:
    """Na lista de turmas, só as ativas (e a atual, se ela tiver sido desativada)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "turma" in self.fields:
            self.fields["turma"].queryset = Turma.objects.filter(
                Q(ativa=True) | Q(pk=self.instance.turma_id)
            ).select_related("unidade")


class UsuarioCriacaoForm(_EscolhaDeTurma, BaseUserCreationForm):
    """
    Cadastro de uma pessoa: usuário do sistema, servidor do quadro ou os dois.

    Com um perfil, a senha é obrigatória. Sem perfil ("Sem acesso ao sistema"),
    a pessoa entra só no quadro de servidores e fica sem senha.
    """

    class Meta:
        model = Usuario
        fields = ("identificacao_funcional", "nome", "cargo", "unidade", "perfil", *CAMPOS_DO_QUADRO)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nome in ("password1", "password2"):
            self.fields[nome].required = False

    def validate_passwords(self, password1_field_name="password1", password2_field_name="password2"):
        if "perfil" in self.errors:
            return
        senhas = {
            nome: self.cleaned_data.get(nome) for nome in (password1_field_name, password2_field_name)
        }
        if not self.cleaned_data.get("perfil"):
            if any(senhas.values()):
                self.add_error(password1_field_name, MENSAGEM_SEM_ACESSO_SEM_SENHA)
            return
        for nome, senha in senhas.items():
            if not senha and nome not in self.errors:
                self.add_error(
                    nome, ValidationError(self.fields[nome].error_messages["required"], code="required")
                )
        super().validate_passwords(password1_field_name, password2_field_name)

    def validate_password_for_user(self, user, **kwargs):
        if user.perfil:
            super().validate_password_for_user(user, **kwargs)

    def set_password_and_save(self, user, commit=True, **kwargs):
        if user.perfil:
            return super().set_password_and_save(user, commit=commit, **kwargs)
        user.set_unusable_password()
        if commit:
            user.save()
        return user


class UsuarioAlteracaoForm(_EscolhaDeTurma, UserChangeForm):
    class Meta:
        model = Usuario
        fields = (
            "identificacao_funcional",
            "password",
            "nome",
            "cargo",
            "unidade",
            "perfil",
            *CAMPOS_DO_QUADRO,
            "is_active",
        )
