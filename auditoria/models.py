"""
Auditoria que só cresce (seção 12 do requisitos.md e regras 3 e 4 do CLAUDE.md).

Aqui ficam:
- a base dos registros que "só crescem": nascem e nunca mais mudam nem somem;
- o registro de auditoria: quem fez o quê, quando, de onde e sobre o quê.

Para gravar um registro de auditoria, use auditoria.registro.registrar().
"""

from django.conf import settings
from django.db import models
from django.db.models import Q

from cadastros.perfis import Perfil


class AlteracaoProibida(Exception):
    """Tentativa de alterar ou apagar um registro que só pode crescer."""


class SoCresceQuerySet(models.QuerySet):
    """Bloqueia as alterações e exclusões feitas em grupo."""

    def update(self, **kwargs):
        raise AlteracaoProibida("Este tipo de registro não pode ser alterado.")

    def delete(self):
        raise AlteracaoProibida("Este tipo de registro não pode ser apagado.")


class SoCresce(models.Model):
    """
    Base para registros que só crescem.

    Um registro assim pode ser criado, mas nunca alterado nem apagado.
    Correções entram como um registro novo (por exemplo, um adendo).
    """

    objects = SoCresceQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AlteracaoProibida("Este tipo de registro não pode ser alterado.")
        # Sempre grava como registro novo: nunca escreve por cima de outro.
        kwargs["force_insert"] = True
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AlteracaoProibida("Este tipo de registro não pode ser apagado.")


class Acao(models.TextChoices):
    """O que aconteceu. Cada módulo novo acrescenta aqui as suas ações."""

    ENTRADA = "entrada", "Entrada no sistema"
    SAIDA = "saida", "Saída do sistema"
    ENTRADA_RECUSADA = "entrada_recusada", "Entrada recusada"
    BLOQUEIO = "bloqueio", "Bloqueio da entrada"
    DESBLOQUEIO = "desbloqueio", "Desbloqueio da entrada"
    ACESSO_NEGADO = "acesso_negado", "Acesso negado"
    CRIACAO = "criacao", "Criação"
    ALTERACAO = "alteracao", "Alteração"
    EXCLUSAO = "exclusao", "Exclusão"
    MUDANCA_DE_FASE = "mudanca_de_fase", "Mudança de fase"
    # Plantão (seção 4.1).
    ABERTURA_DE_PLANTAO = "abertura_de_plantao", "Abertura de plantão"
    INCONSISTENCIA = "inconsistencia", "Registro de inconsistência"
    CIENCIA = "ciencia", "Ciência da direção"
    # Passagem (seção 4.2).
    PASSAGEM_SALVA = "passagem_salva", "Passagem salva"
    PASSO = "passo", "Passo (quem passa confirma)"
    RECEBO = "recebo", "Recebo (quem recebe confirma)"
    ADENDO = "adendo", "Adendo à passagem"
    CONFIRMACAO_RECUSADA = "confirmacao_recusada", "Confirmação com senha recusada"


class RegistroDeAuditoria(SoCresce):
    """
    Um fato auditado: quem, o quê, quando, de onde (IP) e sobre o quê.

    Guarda só referências, nunca conteúdo (seção 12): o objeto aparece pelo
    tipo, pelo número e por uma descrição curta escolhida por cada cadastro.
    Ninguém edita nem apaga (regra 4).
    """

    data_hora = models.DateTimeField("data e hora", auto_now_add=True, db_index=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="quem",
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
        help_text="Em branco quando a pessoa ainda não tinha entrado no sistema.",
    )
    perfil = models.CharField(
        "perfil na hora", max_length=20, choices=Perfil.choices, blank=True
    )
    acao = models.CharField("ação", max_length=30, choices=Acao.choices)
    objeto_tipo = models.CharField("tipo do objeto", max_length=60, blank=True)
    objeto_id = models.CharField("número do objeto", max_length=40, blank=True)
    objeto_descricao = models.CharField("objeto", max_length=200, blank=True)
    unidade = models.ForeignKey(
        "cadastros.Unidade",
        verbose_name="unidade",
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
        help_text="A unidade a que o fato se refere. É ela que define o que a direção vê.",
    )
    detalhe = models.TextField("detalhe", blank=True)
    ip = models.GenericIPAddressField("endereço de rede (IP)", null=True, blank=True)

    class Meta:
        verbose_name = "registro de auditoria"
        verbose_name_plural = "registros de auditoria"
        ordering = ["-data_hora", "-id"]
        indexes = [
            models.Index(fields=["unidade", "-data_hora"], name="auditoria_unidade_data"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(acao__in=Acao.values), name="auditoria_acao_valida"),
        ]

    def __str__(self):
        return f"{self.get_acao_display()} (registro nº {self.pk})"
