"""
Telas do plantão e da passagem (seções 4.1 e 4.2 e docs/decisoes.md).

Quem vê o plantão e a passagem: agente, coordenador e direção da unidade
(seção 2 e docs/decisoes.md). A equipe técnica não vê. Os perfis sem unidade
também não: o Administrador (TI), por exemplo, não vê passagens.

Quem preenche a passagem e faz o "passo": só o coordenador do plantão.
Quem faz o "recebo": um coordenador da unidade. Adendo: só quem passou e
quem recebeu. As regras ficam em plantao/acoes.py, que confere tudo de novo.
"""

from django.contrib import messages
from django.contrib.auth import logout
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from cadastros import entrada
from cadastros.models import Alojamento
from cadastros.perfis import Perfil
from cadastros.permissoes import objeto_visivel_ou_404, perfis_permitidos, pode_usar

from . import acoes
from .consultas import (
    confere_matinal_para_conferir,
    efetivo_para_conferir,
    montar_passagem,
    pendencias_deixadas_para,
    plantao_aberto,
)
from .forms import (
    AbrirPlantaoForm,
    AdendoForm,
    ConferenciaForm,
    ConfereForm,
    EfetivoForm,
    InconsistenciaForm,
    PassoAtrasadoForm,
    PassoForm,
    PendenciasForm,
    ReceberForm,
)
from .models import ConferenciaDeAdolescentes, Inconsistencia, MomentoDoConfere, Plantao

PERFIS_QUE_VEEM_O_PLANTAO = (Perfil.AGENTE, Perfil.COORDENADOR, Perfil.DIRECAO)


def _buscar_plantao(request, pk):
    """Um plantão da unidade de quem pediu. De outra unidade: "não encontrado" (404)."""
    return objeto_visivel_ou_404(
        request, Plantao.objects.select_related("unidade", "coordenador", "anterior"), pk
    )


def _ir_para(plantao, ancora):
    return redirect(f"{plantao.get_absolute_url()}#{ancora}")


def _tratar_senha_recusada(request, form, recusa):
    """
    Senha recusada no passo, no recebo ou no passo atrasado.

    Na 5ª senha errada seguida, a entrada fica bloqueada e a pessoa sai do
    sistema: se alguém usava a sessão de outra pessoa, para ali. Nos outros
    casos, o erro aparece embaixo do campo da senha.
    """
    if isinstance(recusa, entrada.EntradaBloqueada) and recusa.acabou_de_bloquear:
        logout(request)
        messages.error(request, str(recusa))
        return redirect("entrar")
    form.add_error("senha", str(recusa))
    return None


def _mensagem_da_passagem_bloqueada(passagem):
    return acoes.MENSAGEM_PLANTAO_RECEBIDO if passagem.recebida else acoes.MENSAGEM_PASSAGEM_BLOQUEADA


# Abrir o primeiro plantão -----------------------------------------------------------


@perfis_permitidos(Perfil.COORDENADOR)
@require_http_methods(["GET", "POST"])
def abrir(request):
    """O coordenador abre (assume) o primeiro plantão da sua unidade."""
    unidade = request.user.unidade
    aberto = plantao_aberto(unidade.pk)
    if aberto is not None:
        messages.info(
            request,
            "Já existe um plantão aberto nesta unidade. Para assumir o próximo, "
            "receba o plantão aberto.",
        )
        return redirect(aberto)
    if not unidade.ativa:
        messages.error(request, acoes.MENSAGEM_UNIDADE_DESATIVADA)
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


# Página do plantão --------------------------------------------------------------------


def _pagina_do_plantao(request, plantao, *, form=None, form_do_adendo=None, status=200):
    usuario = request.user
    passagem = montar_passagem(plantao)
    pode_registrar = acoes.pode_registrar_inconsistencia(usuario, plantao)
    pode_escrever_adendo = acoes.pode_escrever_adendo(usuario, passagem)
    return render(
        request,
        "plantao/detalhe.html",
        {
            "plantao": plantao,
            "passagem": passagem,
            "pendencias_recebidas": pendencias_deixadas_para(plantao),
            "inconsistencias": plantao.inconsistencias.select_related(
                "registrada_por", "ciencia__usuario"
            ),
            "form": (form or InconsistenciaForm()) if pode_registrar else None,
            "form_do_adendo": (form_do_adendo or AdendoForm()) if pode_escrever_adendo else None,
            "pode_preencher": acoes.pode_preencher_a_passagem(usuario, passagem),
            "pode_receber": acoes.pode_receber(
                usuario, plantao, tem_passo=passagem.passo is not None, recebido=passagem.recebida
            ),
            "pode_registrar_passo_atrasado": acoes.pode_registrar_passo_atrasado(usuario, passagem),
            # O botão aparece para quem a própria tela da ciência aceita.
            "pode_dar_ciencia": pode_usar(usuario, ciencia.perfis_permitidos),
        },
        status=status,
    )


@perfis_permitidos(*PERFIS_QUE_VEEM_O_PLANTAO)
@require_GET
def detalhe(request, pk):
    """Mostra um plantão da unidade de quem pediu, com a passagem."""
    return _pagina_do_plantao(request, _buscar_plantao(request, pk))


# Inconsistência e ciência ----------------------------------------------------------------


@perfis_permitidos(Perfil.COORDENADOR)
@require_POST
def registrar_inconsistencia(request, pk):
    """O coordenador do plantão registra uma inconsistência encontrada na assunção."""
    plantao = _buscar_plantao(request, pk)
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


# Preencher a passagem, tópico a tópico --------------------------------------------------


def _quando(momento):
    momento = timezone.localtime(momento)
    return f"{momento:%d/%m/%Y} às {momento:%H:%M}"


def _de_onde_veio(versao):
    """Explica de onde vieram os valores trazidos do plantão anterior."""
    if isinstance(versao, ConferenciaDeAdolescentes):
        nome = "da conferência de adolescentes"
    elif hasattr(versao, "momento"):
        nome = f"do {versao.get_momento_display().lower()}"
    else:
        nome = "do efetivo de adolescentes na assunção"
    return (
        f"Os números vieram {nome} do plantão anterior, salvo por {versao.autor.nome} "
        f"em {_quando(versao.salvo_em)}."
    )


class _Topico:
    """Uma parte da passagem que o coordenador preenche (veja TOPICOS)."""

    slug = ""
    titulo = ""
    explicacao = ""
    mensagem = ""
    ancora = ""
    tipo = ""

    def parte(self, passagem):
        raise NotImplementedError

    def formulario(self, plantao, passagem, dados):
        """Devolve o formulário e, se ele veio preenchido do plantão anterior, de onde."""
        raise NotImplementedError

    def salvar(self, request, plantao, form):
        raise NotImplementedError


class _Efetivo(_Topico):
    slug = "efetivo"
    tipo = "efetivo"
    titulo = "Tópico 2: efetivo de adolescentes na assunção"
    explicacao = "Quantos adolescentes a unidade tem agora, incluindo os que estão fora dela."
    mensagem = "Efetivo de adolescentes salvo."
    ancora = "topico-2"

    def parte(self, passagem):
        return passagem.efetivo

    def formulario(self, plantao, passagem, dados):
        base, origem = passagem.efetivo.atual, None
        if base is None:
            base = efetivo_para_conferir(plantao)
            origem = None if base is None else _de_onde_veio(base)
        iniciais = {}
        if base is not None:
            iniciais = {"na_unidade": base.na_unidade, "fora_da_unidade": base.fora_da_unidade}
        return EfetivoForm(dados, initial=iniciais), origem

    def salvar(self, request, plantao, form):
        acoes.salvar_efetivo(request, plantao, **form.cleaned_data)


class _Confere(_Topico):
    tipo = "confere"
    momento = None

    def parte(self, passagem):
        return passagem.matinal if self.momento == MomentoDoConfere.MATINAL else passagem.noturno

    def _base_do_plantao_anterior(self, plantao):
        return None

    def formulario(self, plantao, passagem, dados):
        base, origem = self.parte(passagem).atual, None
        if base is None:
            base = self._base_do_plantao_anterior(plantao)
            origem = None if base is None else _de_onde_veio(base)
        alojamentos = Alojamento.objects.filter(ala__unidade_id=plantao.unidade_id).select_related(
            "ala"
        )
        iniciais = {}
        if base is not None:
            iniciais = ConfereForm.valores_iniciais(base)
        form = ConfereForm(
            dados,
            initial=iniciais,
            alojamentos=alojamentos,
            noturno=self.momento == MomentoDoConfere.NOTURNO,
        )
        return form, origem

    def salvar(self, request, plantao, form):
        acoes.salvar_confere(
            request,
            plantao,
            momento=self.momento,
            quantidades=form.quantidades(),
            em_hospital=form.cleaned_data.get("em_hospital", 0),
        )


class _ConfereMatinal(_Confere):
    slug = "confere-matinal"
    momento = MomentoDoConfere.MATINAL
    titulo = "Tópico 3: confere matinal"
    explicacao = "Quantos adolescentes há em cada alojamento no confere da manhã."
    mensagem = "Confere matinal salvo."
    ancora = "topico-3"

    def _base_do_plantao_anterior(self, plantao):
        return confere_matinal_para_conferir(plantao)


class _ConfereNoturno(_Confere):
    slug = "confere-noturno"
    momento = MomentoDoConfere.NOTURNO
    titulo = "Tópico 12: confere noturno"
    explicacao = (
        "Quantidade final de adolescentes em cada alojamento, contando também quem está em "
        "hospital."
    )
    mensagem = "Confere noturno salvo."
    ancora = "topico-12"


class _Conferencia(_Topico):
    slug = "conferencia"
    tipo = "conferencia"
    titulo = "Tópico 17: conferência de adolescentes"
    explicacao = (
        "Conferência conjunta, presencial, de quem passa e de quem recebe (Protocolo Operacional "
        "Padrão do DEGASE). Só números e a conferência da integridade física: nenhum nome. "
        "O passo só é liberado com ela feita."
    )
    mensagem = "Conferência de adolescentes salva."
    ancora = "topico-17"

    def parte(self, passagem):
        return passagem.conferencia

    def formulario(self, plantao, passagem, dados):
        atual = passagem.conferencia.atual
        iniciais = {} if atual is None else ConferenciaForm.valores_iniciais(atual)
        return ConferenciaForm(dados, initial=iniciais), None

    def salvar(self, request, plantao, form):
        acoes.salvar_conferencia(request, plantao, **form.cleaned_data)


class _Pendencias(_Topico):
    slug = "pendencias"
    tipo = "pendencias"
    titulo = "Tópico 17: pendências e orientações da coordenação"
    explicacao = (
        "O que o plantão seguinte precisa saber ou fazer. Quem receber o plantão vai ver este "
        "texto no alto da página do plantão."
    )
    mensagem = "Pendências e orientações salvas."
    ancora = "pendencias"

    def parte(self, passagem):
        return passagem.pendencias

    def formulario(self, plantao, passagem, dados):
        atual = passagem.pendencias.atual
        iniciais = {} if atual is None else {"texto": atual.texto}
        return PendenciasForm(dados, initial=iniciais), None

    def salvar(self, request, plantao, form):
        acoes.salvar_pendencias(request, plantao, texto=form.cleaned_data["texto"])


TOPICOS = {
    topico.slug: topico
    for topico in (_Efetivo(), _ConfereMatinal(), _ConfereNoturno(), _Conferencia(), _Pendencias())
}


@perfis_permitidos(Perfil.COORDENADOR)
@require_http_methods(["GET", "POST"])
def preencher(request, pk, topico):
    """
    O coordenador do plantão preenche ou corrige um tópico da passagem. Cada
    vez que ele salva, o sistema guarda uma versão nova e mantém as anteriores.
    """
    escolhido = TOPICOS.get(topico)
    if escolhido is None:
        raise Http404
    plantao = _buscar_plantao(request, pk)
    if not acoes.e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    passagem = montar_passagem(plantao)
    if passagem.bloqueada:
        messages.info(request, _mensagem_da_passagem_bloqueada(passagem))
        return redirect(plantao)
    form, origem = escolhido.formulario(
        plantao, passagem, request.POST if request.method == "POST" else None
    )
    if form.is_bound and form.is_valid():
        try:
            escolhido.salvar(request, plantao, form)
        except acoes.AcaoRecusada as recusa:
            messages.error(request, str(recusa))
            return redirect(plantao)
        messages.success(request, escolhido.mensagem)
        return _ir_para(plantao, escolhido.ancora)
    return render(
        request,
        "plantao/preencher.html",
        {
            "plantao": plantao,
            "topico": escolhido,
            "atual": escolhido.parte(passagem).atual,
            "origem": origem,
            "form": form,
        },
    )


# Passo e recebo ------------------------------------------------------------------------


@sensitive_post_parameters("senha")
@perfis_permitidos(Perfil.COORDENADOR)
@require_http_methods(["GET", "POST"])
def passo(request, pk):
    """O coordenador que sai confirma a passagem com a senha. A passagem fica bloqueada."""
    plantao = _buscar_plantao(request, pk)
    if not acoes.e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    passagem = montar_passagem(plantao)
    if passagem.bloqueada:
        messages.info(request, _mensagem_da_passagem_bloqueada(passagem))
        return redirect(plantao)
    if passagem.faltas_para_o_passo:
        messages.error(
            request, "Ainda não dá para fazer o passo. Falta: " + " ".join(passagem.faltas_para_o_passo)
        )
        return redirect(plantao)
    form = PassoForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        try:
            acoes.registrar_passo(request, plantao, form.cleaned_data["senha"])
        except entrada.ConfirmacaoRecusada as recusa:
            saida = _tratar_senha_recusada(request, form, recusa)
            if saida is not None:
                return saida
        except acoes.AcaoRecusada as recusa:
            messages.error(request, str(recusa))
            return redirect(plantao)
        else:
            messages.success(
                request,
                "Passo confirmado. A passagem está bloqueada e aguarda o recebo de quem chega.",
            )
            return redirect(plantao)
    return render(
        request, "plantao/passo.html", {"plantao": plantao, "passagem": passagem, "form": form}
    )


@sensitive_post_parameters("senha")
@perfis_permitidos(Perfil.COORDENADOR)
@require_http_methods(["GET", "POST"])
def receber(request, pk):
    """
    O coordenador que chega recebe o plantão aberto, confirma com a senha e
    abre o seu plantão no mesmo instante.
    """
    plantao = _buscar_plantao(request, pk)
    passagem = montar_passagem(plantao)
    if passagem.recebida:
        messages.info(request, str(acoes.PlantaoJaRecebido(passagem.recebimento)))
        return redirect(passagem.recebimento)
    if not plantao.unidade.ativa:
        messages.error(request, acoes.MENSAGEM_UNIDADE_DESATIVADA)
        return redirect(plantao)
    if not acoes.pode_receber(
        request.user, plantao, tem_passo=passagem.passo is not None, recebido=False
    ):
        # O coordenador da unidade só não recebe o próprio plantão sem o passo.
        messages.error(request, acoes.MENSAGEM_PROPRIO_PLANTAO_SEM_PASSO)
        return redirect(plantao)

    dados = request.POST if request.method == "POST" else None
    form = ReceberForm(dados, com_passo=passagem.passo is not None)
    if form.is_bound and form.is_valid():
        campos = form.cleaned_data
        try:
            novo = acoes.receber_plantao(
                request,
                plantao,
                efetivo_previsto=campos["efetivo_previsto"],
                efetivo_presente=campos["efetivo_presente"],
                li_o_livro=campos["li_o_livro"],
                senha=campos["senha"],
                ressalva=campos["ressalva"],
                motivo_sem_passo=campos.get("motivo_sem_passo", ""),
            )
        except entrada.ConfirmacaoRecusada as recusa:
            saida = _tratar_senha_recusada(request, form, recusa)
            if saida is not None:
                return saida
        except acoes.PlantaoJaRecebido as recusa:
            messages.info(request, str(recusa))
            return redirect(recusa.recebimento)
        except acoes.SituacaoMudou as recusa:
            # O passo saiu enquanto a pessoa preenchia: a tela volta com a
            # situação nova, sem perder o que foi digitado (menos a senha).
            passagem = montar_passagem(plantao)
            form = ReceberForm(dados, com_passo=passagem.passo is not None)
            form.add_error(None, str(recusa))
        except acoes.AcaoRecusada as recusa:
            form.add_error(None, str(recusa))
        else:
            messages.success(request, "Plantão recebido. O seu plantão está aberto.")
            return redirect(novo)
    return render(
        request, "plantao/receber.html", {"plantao": plantao, "passagem": passagem, "form": form}
    )


# Adendo e passo atrasado -------------------------------------------------------------


@perfis_permitidos(Perfil.COORDENADOR)
@require_POST
def adendo(request, pk):
    """Correção da passagem depois do bloqueio, por quem passou ou por quem recebeu."""
    plantao = _buscar_plantao(request, pk)
    if not acoes.pode_escrever_adendo(request.user, montar_passagem(plantao)):
        raise PermissionDenied
    form = AdendoForm(request.POST)
    if not form.is_valid():
        return _pagina_do_plantao(request, plantao, form_do_adendo=form)
    acoes.registrar_adendo(request, plantao, form.cleaned_data["texto"])
    messages.success(request, "Adendo registrado.")
    return _ir_para(plantao, "adendos")


@sensitive_post_parameters("senha")
@perfis_permitidos(Perfil.COORDENADOR)
@require_http_methods(["GET", "POST"])
def passo_atrasado(request, pk):
    """Quem saiu sem o passo registra o passo depois do recebo, como adendo atrasado."""
    plantao = _buscar_plantao(request, pk)
    if not acoes.e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    passagem = montar_passagem(plantao)
    if not acoes.pode_registrar_passo_atrasado(request.user, passagem):
        if passagem.passo_atrasado is not None:
            messages.info(request, acoes.MENSAGEM_PASSO_ATRASADO_REPETIDO)
        elif passagem.passo is not None:
            messages.info(request, "O passo deste plantão já foi feito antes do recebo.")
        else:
            messages.info(request, "Este plantão ainda não foi recebido: faça o passo normalmente.")
        return redirect(plantao)
    form = PassoAtrasadoForm(request.POST if request.method == "POST" else None)
    if form.is_bound and form.is_valid():
        try:
            acoes.registrar_passo_atrasado(
                request, plantao, form.cleaned_data["senha"], form.cleaned_data["observacao"]
            )
        except entrada.ConfirmacaoRecusada as recusa:
            saida = _tratar_senha_recusada(request, form, recusa)
            if saida is not None:
                return saida
        except acoes.AcaoRecusada as recusa:
            messages.error(request, str(recusa))
            return redirect(plantao)
        else:
            messages.success(request, "Passo atrasado registrado como adendo.")
            return _ir_para(plantao, "adendos")
    return render(
        request,
        "plantao/passo_atrasado.html",
        {"plantao": plantao, "passagem": passagem, "form": form},
    )
