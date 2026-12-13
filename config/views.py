"""Telas gerais do sistema."""

from django.shortcuts import render

from cadastros.perfis import TODOS_OS_PERFIS, Perfil, descricao_do_alcance
from cadastros.permissoes import perfis_permitidos


@perfis_permitidos(*TODOS_OS_PERFIS)
def inicio(request):
    """Página inicial: mostra o perfil e a unidade (ou o alcance) de quem entrou."""
    usuario = request.user
    return render(
        request,
        "inicio.html",
        {
            "alcance": descricao_do_alcance(usuario.perfil),
            "pode_administrar": usuario.perfil == Perfil.ADMINISTRADOR,
        },
    )
