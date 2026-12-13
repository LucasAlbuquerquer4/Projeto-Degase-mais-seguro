"""Tela de consulta da auditoria: só leitura (seção 12 e docs/decisoes.md)."""

from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.http import require_GET

from cadastros.perfis import Perfil
from cadastros.permissoes import perfis_permitidos

from .consultas import PERFIS_QUE_LEEM_A_AUDITORIA, registros_visiveis
from .forms import FiltroDaAuditoria

REGISTROS_POR_PAGINA = 50


@perfis_permitidos(*PERFIS_QUE_LEEM_A_AUDITORIA)
@require_GET
def lista(request):
    """
    Lista os registros de auditoria, do mais novo para o mais antigo.

    O Administrador (TI) vê todas as unidades; a direção, só a sua.
    Não há como alterar nem apagar nada por aqui.
    """
    registros = registros_visiveis(request.user).select_related("usuario", "unidade")
    filtro = FiltroDaAuditoria(request.GET)
    if filtro.is_valid():
        registros = filtro.filtrar(registros)
    else:
        registros = registros.none()
    pagina = Paginator(registros, REGISTROS_POR_PAGINA).get_page(request.GET.get("pagina"))
    return render(
        request,
        "auditoria/lista.html",
        {
            "filtro": filtro,
            "pagina": pagina,
            "todas_as_unidades": request.user.perfil == Perfil.ADMINISTRADOR,
        },
    )
