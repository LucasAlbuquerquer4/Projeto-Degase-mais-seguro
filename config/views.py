"""Telas gerais do sistema."""

from django.shortcuts import render


def inicio(request):
    """
    Página inicial, só para quem entrou no sistema.

    O login é exigido para todas as telas pela configuração
    (LoginRequiredMiddleware em config/settings/base.py).
    """
    return render(request, "inicio.html")
