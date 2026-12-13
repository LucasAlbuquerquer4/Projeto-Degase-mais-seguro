"""
Plantão e passagem padronizada (seções 4.1 e 4.2 do requisitos.md e
docs/decisoes.md).

Plantão (seção 4.1):
- O primeiro plantão de uma unidade é aberto pelo coordenador. Daí em diante,
  cada plantão começa pelo "recebo" do anterior: quem chega recebe a passagem
  e abre o seu plantão no mesmo instante. Os plantões de uma unidade formam
  uma corrente, e só o último fica aberto. O banco de dados garante isso.
- Ao assumir, o coordenador marca "li o Livro de Ocorrências e a passagem
  anterior" (POSS, art. 16, I). O sistema guarda a hora.
- Inconsistência, recebo com ressalva e recebo sem o "passo" viram aviso
  para a direção da unidade, até ela dar ciência (POSS, art. 16, II).

Passagem (seção 4.2):
- O coordenador preenche os tópicos durante o plantão. Cada vez que ele
  salva, o sistema guarda uma versão nova e mantém as anteriores.
- No "passo", quem sai confirma com a senha, e a passagem fica bloqueada:
  correção, só por adendo. O "passo" só é liberado com a conferência de
  adolescentes feita.
- No "recebo", quem chega confirma com a senha e abre o seu plantão.

Tudo aqui só cresce: nada se altera nem se apaga (regra 3 do CLAUDE.md).
As contas ficam em plantao/regras.py; as ações, em plantao/acoes.py.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from auditoria.models import SoCresce
from cadastros.models import (
    ESCALA_MAXIMA_HORAS,
    ESCALA_MINIMA_HORAS,
    Alojamento,
    Unidade,
    descrever_escala,
)

from . import regras

TAMANHO_MAXIMO_DA_INCONSISTENCIA = 1000
TAMANHO_MAXIMO_DA_OBSERVACAO = 1000
TAMANHO_MAXIMO_DAS_PENDENCIAS = 2000
TAMANHO_MAXIMO_DO_ADENDO = 2000
# Nenhum plantão tem mil agentes nem mil adolescentes, e nenhum alojamento tem
# cem: os limites pegam erro de digitação.
LIMITE_DO_EFETIVO = 999
LIMITE_DE_ADOLESCENTES = 999
LIMITE_POR_ALOJAMENTO = 99


def agora():
    """A hora atual. É uma função própria para os testes poderem parar o relógio."""
    return timezone.now()


def _data_e_hora(momento):
    """Data e hora no horário de Brasília, como 13/12/2026 07:00."""
    return timezone.localtime(momento).strftime("%d/%m/%Y %H:%M")


def _no_limite(nome, *campos, limite=LIMITE_DE_ADOLESCENTES):
    condicao = Q()
    for campo in campos:
        condicao &= Q(**{f"{campo}__lte": limite})
    return models.CheckConstraint(condition=condicao, name=nome)


# Plantão ------------------------------------------------------------------------


class Plantao(SoCresce):
    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="plantoes"
    )
    coordenador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="coordenador",
        on_delete=models.PROTECT,
        related_name="+",
    )
    # O cargo do coordenador no dia (tópico 2): se o cadastro mudar depois,
    # a passagem antiga continua igual.
    cargo_do_coordenador = models.CharField(
        "cargo do coordenador", max_length=80, blank=True, editable=False
    )
    anterior = models.OneToOneField(
        "self",
        verbose_name="plantão recebido",
        on_delete=models.PROTECT,
        related_name="seguinte",
        null=True,
        blank=True,
        editable=False,
        help_text="O plantão que o coordenador recebeu ao assumir. "
        "Em branco só no primeiro plantão da unidade.",
    )
    recebido_sem_passo = models.BooleanField(
        "plantão anterior recebido sem o passo",
        default=False,
        editable=False,
        help_text="Marcado quando quem saiu foi embora sem o passo e quem chegou recebeu "
        "mesmo assim, escrevendo o motivo.",
    )
    assumido_em = models.DateTimeField(
        "data e hora de assunção", default=timezone.now, editable=False
    )
    # A escala da unidade no momento em que o plantão foi aberto. Se a
    # escala da unidade mudar depois, este plantão não muda.
    escala_horas = models.PositiveSmallIntegerField(
        "duração do plantão (horas)",
        validators=[MinValueValidator(ESCALA_MINIMA_HORAS), MaxValueValidator(ESCALA_MAXIMA_HORAS)],
    )
    escala_regime = models.CharField("regime da escala", max_length=30, blank=True)
    efetivo_previsto = models.PositiveSmallIntegerField(
        "efetivo de agentes previsto",
        validators=[MinValueValidator(1), MaxValueValidator(LIMITE_DO_EFETIVO)],
        help_text="Quantos agentes a escala prevê para este plantão.",
    )
    efetivo_presente = models.PositiveSmallIntegerField(
        "efetivo de agentes presente",
        validators=[MaxValueValidator(LIMITE_DO_EFETIVO)],
        help_text="Quantos agentes estão de fato no plantão. Pode ser maior que o previsto, "
        "por exemplo num reforço.",
    )
    leu_o_livro_em = models.DateTimeField(
        "leitura do Livro de Ocorrências e da passagem anterior marcada em", editable=False
    )

    class Meta:
        verbose_name = "plantão"
        verbose_name_plural = "plantões"
        ordering = ["-assumido_em", "-id"]
        constraints = [
            # Só o primeiro plantão de cada unidade nasce sem ter recebido
            # outro. Como cada plantão só pode ser recebido uma vez (o campo
            # "anterior" não se repete), a unidade tem sempre um plantão aberto
            # só: o último da corrente.
            models.UniqueConstraint(
                fields=["unidade"],
                condition=Q(anterior__isnull=True),
                name="plantao_um_primeiro_por_unidade",
                violation_error_message="Esta unidade já tem plantão. O próximo plantão "
                "começa pelo recebo do plantão aberto.",
            ),
            models.CheckConstraint(
                condition=Q(recebido_sem_passo=False) | Q(anterior__isnull=False),
                name="plantao_sem_passo_so_no_recebo",
            ),
            models.CheckConstraint(
                condition=Q(efetivo_previsto__gte=1), name="plantao_efetivo_previsto_valido"
            ),
            models.CheckConstraint(
                condition=Q(escala_horas__gte=ESCALA_MINIMA_HORAS)
                & Q(escala_horas__lte=ESCALA_MAXIMA_HORAS),
                name="plantao_escala_valida",
            ),
        ]

    def __str__(self):
        return f"Plantão de {_data_e_hora(self.assumido_em)}"

    def descricao_para_auditoria(self):
        return f"Plantão nº {self.pk}, assumido em {_data_e_hora(self.assumido_em)}"

    def get_absolute_url(self):
        return reverse("plantao:detalhe", args=[self.pk])

    def clean(self):
        super().clean()
        anterior = self.anterior
        if anterior is None:
            return
        if anterior.unidade_id != self.unidade_id:
            raise ValidationError("O plantão recebido precisa ser da mesma unidade.")
        if self.assumido_em is not None and self.assumido_em <= anterior.assumido_em:
            raise ValidationError("A assunção precisa ser depois da assunção do plantão recebido.")

    @property
    def recebimento(self):
        """O plantão de quem recebeu este, ou None enquanto este está aberto."""
        # Sem plantão seguinte, o Django avisa com um erro do tipo
        # AttributeError, e getattr devolve None.
        return getattr(self, "seguinte", None)

    @property
    def aberto(self):
        """O plantão está aberto até alguém recebê-lo."""
        return self.recebimento is None

    @property
    def passado_em(self):
        """Data e hora da passagem: a hora do recebo, quando o plantão fecha."""
        recebimento = self.recebimento
        return None if recebimento is None else recebimento.assumido_em

    @property
    def passagem_prevista(self):
        return regras.hora_prevista_da_passagem(self.assumido_em, self.escala_horas)

    def descricao_da_escala(self):
        return descrever_escala(self.escala_horas, self.escala_regime)


# Avisos para a direção ------------------------------------------------------------


class TipoDeInconsistencia(models.TextChoices):
    INCONSISTENCIA = "inconsistencia", "Inconsistência"
    RESSALVA = "ressalva", "Recebo com ressalva"
    SEM_PASSO = "sem_passo", "Recebido sem o passo"


class Inconsistencia(SoCresce):
    """
    Algo que o coordenador encontrou ao assumir o plantão (POSS, art. 16, II):
    uma inconsistência, uma ressalva no recebo ou o recebo sem o "passo".
    A direção da unidade recebe um aviso de cada uma. Não se altera nem se apaga.
    """

    plantao = models.ForeignKey(
        Plantao, verbose_name="plantão", on_delete=models.PROTECT, related_name="inconsistencias"
    )
    tipo = models.CharField(
        "tipo",
        max_length=20,
        choices=TipoDeInconsistencia.choices,
        default=TipoDeInconsistencia.INCONSISTENCIA,
    )
    texto = models.CharField(
        "inconsistência encontrada", max_length=TAMANHO_MAXIMO_DA_INCONSISTENCIA
    )
    registrada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="registrada por",
        on_delete=models.PROTECT,
        related_name="+",
    )
    registrada_em = models.DateTimeField("registrada em", auto_now_add=True)

    class Meta:
        verbose_name = "inconsistência"
        verbose_name_plural = "inconsistências"
        ordering = ["registrada_em", "id"]
        constraints = [
            models.CheckConstraint(condition=~Q(texto=""), name="inconsistencia_com_texto"),
            models.CheckConstraint(
                condition=Q(tipo__in=TipoDeInconsistencia.values), name="inconsistencia_tipo_valido"
            ),
        ]

    def __str__(self):
        return f"Inconsistência nº {self.pk}"

    def descricao_para_auditoria(self):
        # Nunca o texto: a auditoria guarda só referências (seção 12).
        descricao = f"Inconsistência nº {self.pk} do plantão nº {self.plantao_id}"
        if self.tipo != TipoDeInconsistencia.INCONSISTENCIA:
            descricao += f" ({self.get_tipo_display().lower()})"
        return descricao


class CienciaDaDirecao(SoCresce):
    """
    A direção da unidade tomou ciência de uma inconsistência. Basta uma
    ciência por inconsistência; ela não se altera nem se apaga.
    """

    inconsistencia = models.OneToOneField(
        Inconsistencia,
        verbose_name="inconsistência",
        on_delete=models.PROTECT,
        related_name="ciencia",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="quem deu ciência",
        on_delete=models.PROTECT,
        related_name="+",
    )
    data_hora = models.DateTimeField("data e hora", auto_now_add=True)

    class Meta:
        verbose_name = "ciência da direção"
        verbose_name_plural = "ciências da direção"

    def __str__(self):
        return f"Ciência da inconsistência nº {self.inconsistencia_id}"


# Passagem: as partes que o coordenador preenche -------------------------------------


class VersaoDaPassagem(SoCresce):
    """
    Base das partes da passagem que o coordenador preenche.

    Cada vez que ele salva, nasce uma versão nova; as anteriores ficam
    guardadas. A passagem mostra a versão mais nova de cada parte.
    """

    NOME_NA_AUDITORIA = "Parte da passagem"

    plantao = models.ForeignKey(
        Plantao, verbose_name="plantão", on_delete=models.PROTECT, related_name="+"
    )
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="salvo por", on_delete=models.PROTECT, related_name="+"
    )
    salvo_em = models.DateTimeField("salvo em", default=agora, editable=False)

    class Meta:
        abstract = True
        ordering = ["salvo_em", "id"]

    def __str__(self):
        return f"{self.NOME_NA_AUDITORIA} nº {self.pk}"

    def descricao_para_auditoria(self):
        # Só a referência, nunca o que foi escrito (seção 12).
        return f"{self.NOME_NA_AUDITORIA} do plantão nº {self.plantao_id} (registro nº {self.pk})"


class EfetivoNaAssuncao(VersaoDaPassagem):
    """Tópico 2: efetivo de adolescentes na assunção, incluindo os que estão fora da unidade."""

    NOME_NA_AUDITORIA = "Efetivo de adolescentes na assunção"

    na_unidade = models.PositiveSmallIntegerField(
        "adolescentes na unidade", validators=[MaxValueValidator(LIMITE_DE_ADOLESCENTES)]
    )
    fora_da_unidade = models.PositiveSmallIntegerField(
        "adolescentes fora da unidade",
        validators=[MaxValueValidator(LIMITE_DE_ADOLESCENTES)],
        help_text="Em hospital, audiência ou outro lugar fora da unidade.",
    )

    class Meta(VersaoDaPassagem.Meta):
        verbose_name = "efetivo de adolescentes na assunção"
        verbose_name_plural = "efetivos de adolescentes na assunção"
        constraints = [
            _no_limite("efetivo_na_assuncao_no_limite", "na_unidade", "fora_da_unidade"),
        ]

    @property
    def total(self):
        return self.na_unidade + self.fora_da_unidade


class MomentoDoConfere(models.TextChoices):
    MATINAL = "matinal", "Confere matinal"
    NOTURNO = "noturno", "Confere noturno"


class Confere(VersaoDaPassagem):
    """
    Tópicos 3 (confere matinal) e 12 (confere noturno): quantos adolescentes
    há em cada alojamento. O noturno conta também quem está em hospital.
    """

    NOME_NA_AUDITORIA = "Confere"

    momento = models.CharField("momento", max_length=10, choices=MomentoDoConfere.choices)
    em_hospital = models.PositiveSmallIntegerField(
        "adolescentes em hospital",
        default=0,
        validators=[MaxValueValidator(LIMITE_DE_ADOLESCENTES)],
        help_text="Só no confere noturno.",
    )

    class Meta(VersaoDaPassagem.Meta):
        verbose_name = "confere"
        verbose_name_plural = "conferes"
        constraints = [
            models.CheckConstraint(
                condition=Q(momento__in=MomentoDoConfere.values), name="confere_momento_valido"
            ),
            models.CheckConstraint(
                condition=Q(momento=MomentoDoConfere.NOTURNO) | Q(em_hospital=0),
                name="confere_hospital_so_no_noturno",
            ),
            _no_limite("confere_hospital_no_limite", "em_hospital"),
        ]

    def descricao_para_auditoria(self):
        return (
            f"{self.get_momento_display()} do plantão nº {self.plantao_id} (registro nº {self.pk})"
        )


class ContagemNoAlojamento(SoCresce):
    """Quantos adolescentes havia num alojamento, num confere."""

    confere = models.ForeignKey(
        Confere, verbose_name="confere", on_delete=models.PROTECT, related_name="contagens"
    )
    alojamento = models.ForeignKey(
        Alojamento, verbose_name="alojamento", on_delete=models.PROTECT, related_name="+"
    )
    # Os nomes do dia da contagem: se a TI renomear a ala ou o alojamento
    # depois, a passagem antiga continua igual.
    nome_da_ala = models.CharField("ala", max_length=60)
    identificacao_do_alojamento = models.CharField("alojamento", max_length=30)
    quantidade = models.PositiveSmallIntegerField(
        "adolescentes no alojamento", validators=[MaxValueValidator(LIMITE_POR_ALOJAMENTO)]
    )

    class Meta:
        verbose_name = "contagem no alojamento"
        verbose_name_plural = "contagens nos alojamentos"
        ordering = ["nome_da_ala", "identificacao_do_alojamento", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["confere", "alojamento"], name="contagem_um_alojamento_por_confere"
            ),
            _no_limite("contagem_no_limite", "quantidade", limite=LIMITE_POR_ALOJAMENTO),
        ]

    def __str__(self):
        return f"Contagem nº {self.pk}"


class ConferenciaDeAdolescentes(VersaoDaPassagem):
    """
    Tópico 17: conferência conjunta de adolescentes na passagem (Protocolo
    Operacional Padrão do DEGASE). Quantos estão na unidade e fora dela e se a
    integridade física foi conferida. O "passo" só é liberado com ela feita.
    """

    NOME_NA_AUDITORIA = "Conferência de adolescentes"

    na_unidade = models.PositiveSmallIntegerField(
        "adolescentes na unidade (conferidos)",
        validators=[MaxValueValidator(LIMITE_DE_ADOLESCENTES)],
    )
    fora_da_unidade = models.PositiveSmallIntegerField(
        "adolescentes fora da unidade",
        validators=[MaxValueValidator(LIMITE_DE_ADOLESCENTES)],
        help_text="Em hospital, audiência ou outro lugar fora da unidade.",
    )
    integridade_conferida = models.BooleanField("integridade física conferida")
    observacao = models.CharField(
        "observação", max_length=TAMANHO_MAXIMO_DA_OBSERVACAO, blank=True
    )

    class Meta(VersaoDaPassagem.Meta):
        verbose_name = "conferência de adolescentes"
        verbose_name_plural = "conferências de adolescentes"
        constraints = [
            models.CheckConstraint(
                condition=Q(integridade_conferida=True) | ~Q(observacao=""),
                name="conferencia_explica_integridade_nao_conferida",
                violation_error_message="Explique na observação por que a integridade física "
                "não foi conferida.",
            ),
            _no_limite("conferencia_no_limite", "na_unidade", "fora_da_unidade"),
        ]

    @property
    def total(self):
        return self.na_unidade + self.fora_da_unidade


class PendenciasDaCoordenacao(VersaoDaPassagem):
    """Tópico 17: pendências e orientações da coordenação para o plantão seguinte."""

    NOME_NA_AUDITORIA = "Pendências e orientações da coordenação"

    texto = models.CharField(
        "pendências e orientações", max_length=TAMANHO_MAXIMO_DAS_PENDENCIAS, blank=True
    )

    class Meta(VersaoDaPassagem.Meta):
        verbose_name = "pendências e orientações da coordenação"
        verbose_name_plural = "pendências e orientações da coordenação"


# Passagem: confirmação e correção -------------------------------------------------


class Passo(SoCresce):
    """
    O "passo": quem passa confirma a passagem com a senha, como uma
    assinatura. Daí em diante a passagem fica bloqueada (docs/decisoes.md).
    A assinatura em papel no Livro de Ocorrências continua.
    """

    plantao = models.OneToOneField(
        Plantao, verbose_name="plantão", on_delete=models.PROTECT, related_name="passo"
    )
    coordenador = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="quem passou", on_delete=models.PROTECT, related_name="+"
    )
    confirmado_em = models.DateTimeField("confirmado em", default=agora, editable=False)

    class Meta:
        verbose_name = "passo"
        verbose_name_plural = "passos"

    def __str__(self):
        return f"Passo do plantão nº {self.plantao_id}"

    def descricao_para_auditoria(self):
        return f"Passo do plantão nº {self.plantao_id}"


class TipoDeAdendo(models.TextChoices):
    CORRECAO = "correcao", "Adendo"
    PASSO_ATRASADO = "passo_atrasado", "Passo atrasado"


class Adendo(SoCresce):
    """
    Correção da passagem depois do bloqueio, com autor, data e hora.

    O "passo" registrado depois do recebo também entra como adendo, marcado
    como atrasado (docs/decisoes.md).
    """

    plantao = models.ForeignKey(
        Plantao, verbose_name="plantão", on_delete=models.PROTECT, related_name="adendos"
    )
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="autor", on_delete=models.PROTECT, related_name="+"
    )
    tipo = models.CharField(
        "tipo", max_length=20, choices=TipoDeAdendo.choices, default=TipoDeAdendo.CORRECAO
    )
    texto = models.CharField("texto", max_length=TAMANHO_MAXIMO_DO_ADENDO, blank=True)
    criado_em = models.DateTimeField("data e hora", default=agora, editable=False)

    class Meta:
        verbose_name = "adendo"
        verbose_name_plural = "adendos"
        ordering = ["criado_em", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo__in=TipoDeAdendo.values), name="adendo_tipo_valido"
            ),
            models.CheckConstraint(
                condition=Q(tipo=TipoDeAdendo.PASSO_ATRASADO) | ~Q(texto=""),
                name="adendo_com_texto",
            ),
            models.UniqueConstraint(
                fields=["plantao"],
                condition=Q(tipo=TipoDeAdendo.PASSO_ATRASADO),
                name="adendo_um_passo_atrasado_por_plantao",
                violation_error_message="O passo atrasado deste plantão já foi registrado.",
            ),
        ]

    def __str__(self):
        return f"Adendo nº {self.pk}"

    @property
    def atrasado(self):
        return self.tipo == TipoDeAdendo.PASSO_ATRASADO

    def descricao_para_auditoria(self):
        descricao = f"Adendo nº {self.pk} da passagem do plantão nº {self.plantao_id}"
        return f"{descricao} (passo atrasado)" if self.atrasado else descricao
