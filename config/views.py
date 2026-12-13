"""Telas gerais do sistema."""

from django.shortcuts import render

from auditoria.views import lista as lista_da_auditoria
from cadastros.perfis import TODOS_OS_PERFIS, Perfil, descricao_do_alcance
from cadastros.permissoes import perfis_permitidos, pode_usar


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
            # O botão aparece para quem a própria tela da auditoria aceita.
            "pode_ver_auditoria": pode_usar(usuario, lista_da_auditoria.perfis_permitidos),
        },
    )
