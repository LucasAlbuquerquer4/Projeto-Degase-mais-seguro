"""
Plantão (seção 4.1 do requisitos.md).

- O coordenador abre (assume) o plantão da sua unidade. Só pode haver um
  plantão aberto por unidade, e o banco de dados garante isso.
- Ao assumir, ele marca "li o Livro de Ocorrências e a passagem anterior"
  (POSS, art. 16, I). O sistema guarda a hora.
- Se encontrar inconsistência, ele a registra, e a direção recebe um aviso
  até dar ciência (POSS, art. 16, II).

Plantão, inconsistência e ciência só crescem: nada se altera nem se apaga
(regra 3 do CLAUDE.md). A passagem (seção 4.2) entra no próximo passo; é ela
que vai encerrar o plantão.

As contas ficam em plantao/regras.py; as ações (abrir, registrar, dar
ciência), em plantao/acoes.py.
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from auditoria.models import SoCresce
from cadastros.models import ESCALA_MAXIMA_HORAS, ESCALA_MINIMA_HORAS, Unidade, descrever_escala

from . import regras

TAMANHO_MAXIMO_DA_INCONSISTENCIA = 1000
# Nenhum plantão tem mil agentes: o limite pega erro de digitação.
LIMITE_DO_EFETIVO = 999


def _data_e_hora(momento):
    """Data e hora no horário de Brasília, como 13/12/2026 07:00."""
    return timezone.localtime(momento).strftime("%d/%m/%Y %H:%M")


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
    assumido_em = models.DateTimeField(
        "data e hora de assunção", default=timezone.now, editable=False
    )
    passado_em = models.DateTimeField(
        "data e hora de passagem",
        null=True,
        blank=True,
        editable=False,
        help_text="Preenchida na passagem do plantão. Em branco enquanto o plantão está aberto.",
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
            models.UniqueConstraint(
                fields=["unidade"],
                condition=Q(passado_em__isnull=True),
                name="plantao_um_aberto_por_unidade",
                violation_error_message="Já existe um plantão aberto nesta unidade.",
            ),
            models.CheckConstraint(
                condition=Q(efetivo_previsto__gte=1), name="plantao_efetivo_previsto_valido"
            ),
            models.CheckConstraint(
                condition=Q(escala_horas__gte=ESCALA_MINIMA_HORAS)
                & Q(escala_horas__lte=ESCALA_MAXIMA_HORAS),
                name="plantao_escala_valida",
            ),
            models.CheckConstraint(
                condition=Q(passado_em__isnull=True) | Q(passado_em__gt=F("assumido_em")),
                name="plantao_passagem_depois_da_assuncao",
            ),
        ]

    def __str__(self):
        return f"Plantão de {_data_e_hora(self.assumido_em)}"

    def descricao_para_auditoria(self):
        return f"Plantão nº {self.pk}, assumido em {_data_e_hora(self.assumido_em)}"

    def get_absolute_url(self):
        return reverse("plantao:detalhe", args=[self.pk])

    @property
    def aberto(self):
        """O plantão está aberto enquanto a passagem não foi feita."""
        return self.passado_em is None

    @property
    def passagem_prevista(self):
        return regras.hora_prevista_da_passagem(self.assumido_em, self.escala_horas)

    def descricao_da_escala(self):
        return descrever_escala(self.escala_horas, self.escala_regime)


class Inconsistencia(SoCresce):
    """
    Inconsistência que o coordenador encontrou ao assumir o plantão
    (POSS, art. 16, II). Não se altera nem se apaga.
    """

    plantao = models.ForeignKey(
        Plantao, verbose_name="plantão", on_delete=models.PROTECT, related_name="inconsistencias"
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
        ]

    def __str__(self):
        return f"Inconsistência nº {self.pk}"

    def descricao_para_auditoria(self):
        # Nunca o texto: a auditoria guarda só referências (seção 12).
        return f"Inconsistência nº {self.pk} do plantão nº {self.plantao_id}"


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
