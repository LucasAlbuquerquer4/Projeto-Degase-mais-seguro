"""
Auditoria que só cresce (seção 12 do requisitos.md).

Por enquanto este módulo tem só a base dos registros que "só crescem":
nascem e nunca mais mudam nem somem (regras 3 e 4 do CLAUDE.md).
O registro de auditoria propriamente dito entra no passo 3.
"""

from django.db import models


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
