"""Telas gerais do sistema."""

from django.shortcuts import render

from auditoria.views import lista as lista_da_auditoria
from cadastros.perfis import TODOS_OS_PERFIS, Perfil, descricao_do_alcance
from cadastros.permissoes import perfis_permitidos, pode_usar
from plantao import acoes as acoes_do_plantao
from plantao import views as telas_do_plantao
from plantao.consultas import inconsistencias_aguardando_ciencia, plantao_aberto


@perfis_permitidos(*TODOS_OS_PERFIS)
def inicio(request):
    """
    Página inicial: mostra o perfil e a unidade (ou o alcance) de quem entrou.

    Cada botão ou quadro aparece só para quem a tela de destino aceita.
    """
    usuario = request.user
    contexto = {
        "alcance": descricao_do_alcance(usuario.perfil),
        "pode_administrar": usuario.perfil == Perfil.ADMINISTRADOR,
        "pode_ver_auditoria": pode_usar(usuario, lista_da_auditoria.perfis_permitidos),
    }
    if pode_usar(usuario, telas_do_plantao.detalhe.perfis_permitidos):
        aberto = plantao_aberto(usuario.unidade_id)
        # Sem passo, o Django avisa com um erro do tipo AttributeError.
        passo = getattr(aberto, "passo", None)
        contexto["mostra_plantao"] = True
        contexto["plantao_aberto"] = aberto
        contexto["passo_do_plantao_aberto"] = passo
        contexto["pode_abrir_plantao"] = aberto is None and pode_usar(
            usuario, telas_do_plantao.abrir.perfis_permitidos
        )
        contexto["pode_receber_plantao"] = (
            aberto is not None
            and pode_usar(usuario, telas_do_plantao.receber.perfis_permitidos)
            and acoes_do_plantao.pode_receber(
                usuario, aberto, tem_passo=passo is not None, recebido=False
            )
        )
    if pode_usar(usuario, telas_do_plantao.ciencia.perfis_permitidos):
        # Aviso para a direção (POSS, art. 16, II). Quando o painel da
        # unidade (seção 9) existir, este aviso passa para lá.
        contexto["avisos_de_inconsistencia"] = list(
            inconsistencias_aguardando_ciencia(usuario.unidade_id)
        )
    return render(request, "inicio.html", contexto)
