"""Informações que todas as telas recebem."""

from django.conf import settings


def ambiente(request):
    """
    Nome do ambiente (desenvolvimento, teste ou producao).

    Fora da produção, as telas mostram uma faixa lembrando que ali só
    entram dados fictícios (regra 1 do CLAUDE.md).
    """
    return {"ambiente": settings.AMBIENTE}
