"""Formulários do plantão e da passagem (seções 4.1 e 4.2)."""

from django import forms

from cadastros.texto_livre import campo_de_texto_livre

from .models import (
    LIMITE_DE_ADOLESCENTES,
    LIMITE_DO_EFETIVO,
    LIMITE_POR_ALOJAMENTO,
    TAMANHO_MAXIMO_DA_INCONSISTENCIA,
    TAMANHO_MAXIMO_DA_OBSERVACAO,
    TAMANHO_MAXIMO_DAS_PENDENCIAS,
    TAMANHO_MAXIMO_DO_ADENDO,
    MomentoDoConfere,
)

ROTULO_DA_INCONSISTENCIA = "Inconsistência encontrada"
ROTULO_DA_RESSALVA = "Recebo com ressalva (se houver)"
ROTULO_DO_MOTIVO_SEM_PASSO = "Motivo de receber sem o passo"
ROTULO_DAS_PENDENCIAS = "Pendências e orientações da coordenação"

SIM = "sim"
NAO = "nao"


# Peças usadas por mais de um formulário ----------------------------------------


def _campo_de_senha():
    """A senha digitada de novo, como uma assinatura. O navegador não a preenche sozinho."""
    return forms.CharField(
        label="Sua senha",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        help_text="A mesma senha de entrar no sistema. Ela vale como a sua confirmação digital.",
    )


def _campo_li_o_livro(para):
    return forms.BooleanField(
        label="Li o Livro de Ocorrências e a passagem anterior",
        error_messages={
            "required": f"Para {para}, marque que leu o Livro de Ocorrências e a passagem anterior."
        },
    )


def _campo_de_quantidade(label, *, limite=LIMITE_DE_ADOLESCENTES, help_text=""):
    return forms.IntegerField(label=label, min_value=0, max_value=limite, help_text=help_text)


def _campo_fora_da_unidade():
    return _campo_de_quantidade(
        "Adolescentes fora da unidade",
        help_text="Em hospital, audiência ou outro lugar fora da unidade.",
    )


# Assunção: abrir o primeiro plantão ou receber o plantão aberto ---------------------


class AssuncaoForm(forms.Form):
    """O efetivo de agentes que o coordenador informa ao assumir."""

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


class AbrirPlantaoForm(AssuncaoForm):
    li_o_livro = _campo_li_o_livro("abrir o plantão")
    inconsistencia = campo_de_texto_livre(
        f"{ROTULO_DA_INCONSISTENCIA} (se houver)",
        max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA,
        required=False,
    )


class ReceberForm(AssuncaoForm):
    """
    O "recebo": quem chega confere a passagem, informa o efetivo de agentes
    do seu plantão e confirma com a senha (docs/decisoes.md).

    Sem o passo de quem saiu, o motivo é obrigatório. Com o passo, o campo do
    motivo nem aparece.
    """

    li_o_livro = _campo_li_o_livro("receber o plantão")
    motivo_sem_passo = campo_de_texto_livre(
        ROTULO_DO_MOTIVO_SEM_PASSO, max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA, linhas=3
    )
    ressalva = campo_de_texto_livre(
        ROTULO_DA_RESSALVA, max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA, required=False, linhas=3
    )
    senha = _campo_de_senha()

    def __init__(self, *args, com_passo, **kwargs):
        super().__init__(*args, **kwargs)
        if com_passo:
            del self.fields["motivo_sem_passo"]

    @property
    def pede_motivo(self):
        return "motivo_sem_passo" in self.fields


class InconsistenciaForm(forms.Form):
    texto = campo_de_texto_livre(
        ROTULO_DA_INCONSISTENCIA, max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA
    )


# Tópicos da passagem ------------------------------------------------------------------


class EfetivoForm(forms.Form):
    """Tópico 2: efetivo de adolescentes na assunção, incluindo os que estão fora da unidade."""

    na_unidade = _campo_de_quantidade("Adolescentes na unidade")
    fora_da_unidade = _campo_fora_da_unidade()


def _nome_do_campo(alojamento):
    return f"alojamento_{alojamento.pk}"


class ConfereForm(forms.Form):
    """
    Tópicos 3 e 12: quantos adolescentes há em cada alojamento da unidade.
    O confere noturno conta também quem está em hospital.

    Os campos são criados na hora, um por alojamento cadastrado.
    """

    def __init__(self, *args, alojamentos, noturno, **kwargs):
        super().__init__(*args, **kwargs)
        self.alojamentos = list(alojamentos)
        self.noturno = noturno
        for alojamento in self.alojamentos:
            self.fields[_nome_do_campo(alojamento)] = _campo_de_quantidade(
                f"Alojamento {alojamento.identificacao}", limite=LIMITE_POR_ALOJAMENTO
            )
        if noturno:
            self.fields["em_hospital"] = _campo_de_quantidade(
                "Adolescentes em hospital",
                help_text="Quem dorme fora da unidade por estar internado em hospital.",
            )

    def grupos(self):
        """Os campos agrupados por ala, na ordem do cadastro: [(nome da ala, [campos])]."""
        grupos = {}
        for alojamento in self.alojamentos:
            grupos.setdefault(alojamento.ala.nome, []).append(self[_nome_do_campo(alojamento)])
        return list(grupos.items())

    def quantidades(self):
        """Depois de validar: {número (id) do alojamento: quantidade}."""
        return {
            alojamento.pk: self.cleaned_data[_nome_do_campo(alojamento)]
            for alojamento in self.alojamentos
        }

    @staticmethod
    def valores_iniciais(confere):
        """Os valores de um confere já salvo, para começar o formulário a partir dele."""
        iniciais = {
            f"alojamento_{contagem.alojamento_id}": contagem.quantidade
            for contagem in confere.contagens.all()
        }
        if confere.momento == MomentoDoConfere.NOTURNO:
            iniciais["em_hospital"] = confere.em_hospital
        return iniciais


class ConferenciaForm(forms.Form):
    """
    Tópico 17: conferência conjunta de adolescentes na passagem (Protocolo
    Operacional Padrão do DEGASE). Só números e a conferência da integridade
    física: nenhum nome.
    """

    na_unidade = _campo_de_quantidade("Adolescentes na unidade (conferidos)")
    fora_da_unidade = _campo_fora_da_unidade()
    integridade_conferida = forms.TypedChoiceField(
        label="Integridade física conferida",
        choices=[(SIM, "Sim"), (NAO, "Não")],
        coerce=lambda valor: valor == SIM,
        widget=forms.RadioSelect,
        error_messages={"required": "Marque se a integridade física foi conferida."},
    )
    observacao = campo_de_texto_livre(
        "Observação", max_length=TAMANHO_MAXIMO_DA_OBSERVACAO, required=False, linhas=3
    )

    def clean(self):
        dados = super().clean()
        sem_observacao = "observacao" in dados and not dados["observacao"].strip()
        if dados.get("integridade_conferida") is False and sem_observacao:
            self.add_error(
                "observacao", "Explique na observação por que a integridade física não foi conferida."
            )
        return dados

    @staticmethod
    def valores_iniciais(conferencia):
        return {
            "na_unidade": conferencia.na_unidade,
            "fora_da_unidade": conferencia.fora_da_unidade,
            "integridade_conferida": SIM if conferencia.integridade_conferida else NAO,
            "observacao": conferencia.observacao,
        }


class PendenciasForm(forms.Form):
    """Tópico 17: pendências e orientações da coordenação para o plantão seguinte."""

    texto = campo_de_texto_livre(
        ROTULO_DAS_PENDENCIAS, max_length=TAMANHO_MAXIMO_DAS_PENDENCIAS, required=False, linhas=6
    )


# Confirmações e correções ----------------------------------------------------------------


class PassoForm(forms.Form):
    senha = _campo_de_senha()


class AdendoForm(forms.Form):
    texto = campo_de_texto_livre("Adendo", max_length=TAMANHO_MAXIMO_DO_ADENDO)


class PassoAtrasadoForm(forms.Form):
    observacao = campo_de_texto_livre(
        "Observação (se houver)", max_length=TAMANHO_MAXIMO_DO_ADENDO, required=False, linhas=3
    )
    senha = _campo_de_senha()
