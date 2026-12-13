"""
Telas de mentira, usadas só nos testes da trava de permissão.

Elas usam a trava exatamente como as telas de verdade vão usar.
"""

from django.http import HttpResponse
from django.urls import path

from cadastros.perfis import TODOS_OS_PERFIS, Perfil
from cadastros.permissoes import perfis_permitidos, unidade_visivel_ou_404
from config.urls import urlpatterns as urls_do_sistema


@perfis_permitidos(Perfil.COORDENADOR, Perfil.DIRECAO)
def tela_do_coordenador_e_da_direcao(request):
    return HttpResponse("aberta")


@perfis_permitidos(*TODOS_OS_PERFIS)
def tela_de_uma_unidade(request, unidade_id):
    unidade = unidade_visivel_ou_404(request.user, unidade_id)
    return HttpResponse(unidade.nome)


urlpatterns = [
    path("teste/restrita/", tela_do_coordenador_e_da_direcao, name="teste_restrita"),
    path("teste/unidade/<int:unidade_id>/", tela_de_uma_unidade, name="teste_unidade"),
    *urls_do_sistema,
]
