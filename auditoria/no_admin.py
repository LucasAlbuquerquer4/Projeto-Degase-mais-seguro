"""
Tudo o que o Administrador cria, altera ou apaga na área de administração
vai para a auditoria (regra 4 do CLAUDE.md).

Toda tela da administração usa AuditadoNoAdmin. Um teste automático falha
se alguma ficar sem ela.
"""

from .models import Acao
from .registro import registrar


def _texto_da_mudanca(entrada):
    """O resumo da mudança que o Django já monta: só nomes de campos, nunca valores."""
    if hasattr(entrada, "get_change_message"):
        return entrada.get_change_message()
    return ""


class AuditadoNoAdmin:
    def log_addition(self, request, obj, message):
        entrada = super().log_addition(request, obj, message)
        registrar(Acao.CRIACAO, request=request, objeto=obj, detalhe=_texto_da_mudanca(entrada))
        return entrada

    def log_change(self, request, obj, message):
        entrada = super().log_change(request, obj, message)
        registrar(Acao.ALTERACAO, request=request, objeto=obj, detalhe=_texto_da_mudanca(entrada))
        return entrada

    def log_deletions(self, request, queryset):
        objetos = list(queryset)
        entradas = super().log_deletions(request, objetos)
        for objeto in objetos:
            registrar(Acao.EXCLUSAO, request=request, objeto=objeto)
        return entradas
