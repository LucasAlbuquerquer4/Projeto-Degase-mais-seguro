"""
Telas do plantão (seção 4.1).

Quem vê o plantão: agente, coordenador e direção da unidade (seção 2 e
docs/decisoes.md). A equipe técnica não vê. Os perfis sem unidade também
não: o Administrador (TI), por exemplo, não vê passagens.
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from cadastros.perfis import Perfil
from cadastros.permissoes import objeto_visivel_ou_404, perfis_permitidos, pode_usar

from . import acoes
from .consultas import plantao_aberto
from .forms import AbrirPlantaoForm, InconsistenciaForm
from .models import Inconsistencia, Plantao

PERFIS_QUE_VEEM_O_PLANTAO = (Perfil.AGENTE, Perfil.COORDENADOR, Perfil.DIRECAO)


@perfis_permitidos(Perfil.COORDENADOR)
@require_http_methods(["GET", "POST"])
def abrir(request):
    """O coordenador abre (assume) o plantão da sua unidade."""
    unidade = request.user.unidade
    aberto = plantao_aberto(unidade.pk)
    if aberto is not None:
        messages.info(request, "Já existe um plantão aberto nesta unidade.")
        return redirect(aberto)
    if not unidade.ativa:
        messages.error(request, "Esta unidade está desativada. Procure a TI.")
        return redirect("inicio")

    form = AbrirPlantaoForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        try:
            plantao = acoes.abrir_plantao(request, **form.cleaned_data)
        except acoes.PlantaoJaAberto as recusa:
            messages.info(request, str(recusa))
            return redirect(plantao_aberto(unidade.pk) or "inicio")
        except acoes.AcaoRecusada as recusa:
            form.add_error(None, str(recusa))
        else:
            messages.success(request, "Plantão aberto.")
            return redirect(plantao)
    return render(request, "plantao/abrir.html", {"form": form, "unidade": unidade})


def _pagina_do_plantao(request, plantao, form=None, status=200):
    pode_registrar = acoes.pode_registrar_inconsistencia(request.user, plantao)
    if pode_registrar and form is None:
        form = InconsistenciaForm()
    return render(
        request,
        "plantao/detalhe.html",
        {
            "plantao": plantao,
            "inconsistencias": plantao.inconsistencias.select_related(
                "registrada_por", "ciencia__usuario"
            ),
            "form": form if pode_registrar else None,
            # O botão aparece para quem a própria tela da ciência aceita.
            "pode_dar_ciencia": pode_usar(request.user, ciencia.perfis_permitidos),
        },
        status=status,
    )


@perfis_permitidos(*PERFIS_QUE_VEEM_O_PLANTAO)
@require_GET
def detalhe(request, pk):
    """Mostra um plantão da unidade de quem pediu."""
    plantao = objeto_visivel_ou_404(
        request, Plantao.objects.select_related("unidade", "coordenador"), pk
    )
    return _pagina_do_plantao(request, plantao)


@perfis_permitidos(Perfil.COORDENADOR)
@require_POST
def registrar_inconsistencia(request, pk):
    """O coordenador do plantão registra uma inconsistência encontrada na assunção."""
    plantao = objeto_visivel_ou_404(
        request, Plantao.objects.select_related("unidade", "coordenador"), pk
    )
    if not acoes.e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    if not plantao.aberto:
        messages.error(request, acoes.MENSAGEM_PLANTAO_PASSADO)
        return redirect(plantao)
    form = InconsistenciaForm(request.POST)
    if not form.is_valid():
        return _pagina_do_plantao(request, plantao, form=form)
    try:
        acoes.registrar_inconsistencia(request, plantao, form.cleaned_data["texto"])
    except acoes.AcaoRecusada as recusa:
        messages.error(request, str(recusa))
    else:
        messages.success(
            request, "Inconsistência registrada. A direção da unidade vai receber o aviso."
        )
    return redirect(plantao)


@perfis_permitidos(Perfil.DIRECAO)
@require_POST
def ciencia(request, pk):
    """A direção toma ciência de uma inconsistência da sua unidade."""
    inconsistencia = objeto_visivel_ou_404(
        request,
        Inconsistencia.objects.select_related("plantao__unidade"),
        pk,
        caminho="plantao__unidade",
    )
    try:
        acoes.dar_ciencia(request, inconsistencia)
    except acoes.CienciaJaRegistrada as recusa:
        messages.info(request, str(recusa))
    else:
        messages.success(request, "Ciência registrada. O aviso saiu da página inicial.")
    return redirect(f"{inconsistencia.plantao.get_absolute_url()}#inconsistencia-{inconsistencia.pk}")
