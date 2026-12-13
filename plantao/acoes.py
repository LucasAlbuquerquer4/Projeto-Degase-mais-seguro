"""
Ações do plantão: abrir, registrar inconsistência e dar ciência (seção 4.1).

Cada ação confere as regras, grava e registra na auditoria de uma vez só:
se algo falhar no meio, nada fica gravado pela metade. As telas
(plantao/views.py) já conferem o perfil e a unidade; as ações conferem de
novo, para que nenhum outro caminho passe por cima das regras (regra 6 do
CLAUDE.md).
"""

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone

from auditoria.models import Acao
from auditoria.registro import registrar
from cadastros.models import Unidade
from cadastros.perfis import Perfil
from cadastros.permissoes import pode_usar

from .models import CienciaDaDirecao, Inconsistencia, Plantao

MENSAGEM_SEM_LEITURA_DO_LIVRO = (
    "Para abrir o plantão, marque que leu o Livro de Ocorrências e a passagem anterior."
)
MENSAGEM_PLANTAO_PASSADO = (
    "Este plantão já foi passado: não dá mais para registrar inconsistência nele."
)


class AcaoRecusada(Exception):
    """A ação não pode ser feita. A mensagem explica o motivo em português simples."""


class PlantaoJaAberto(AcaoRecusada):
    def __init__(self):
        super().__init__("Já existe um plantão aberto nesta unidade.")


class CienciaJaRegistrada(AcaoRecusada):
    def __init__(self, ciencia):
        self.ciencia = ciencia
        quando = timezone.localtime(ciencia.data_hora)
        super().__init__(
            f"A ciência desta inconsistência já tinha sido registrada por {ciencia.usuario.nome} "
            f"em {quando:%d/%m/%Y} às {quando:%H:%M}."
        )


def _existe_plantao_aberto(unidade_id):
    return Plantao.objects.filter(unidade_id=unidade_id, passado_em__isnull=True).exists()


def abrir_plantao(request, *, efetivo_previsto, efetivo_presente, li_o_livro, inconsistencia=""):
    """
    O coordenador abre (assume) o plantão da sua unidade e devolve o plantão.

    A hora de assunção e a hora da marcação "li o Livro de Ocorrências e a
    passagem anterior" são as do servidor, neste momento: ninguém digita.
    O plantão guarda a escala que a unidade tem agora.
    """
    coordenador = request.user
    if not pode_usar(coordenador, {Perfil.COORDENADOR}):
        raise PermissionDenied
    if not li_o_livro:
        raise AcaoRecusada(MENSAGEM_SEM_LEITURA_DO_LIVRO)
    texto = (inconsistencia or "").strip()
    try:
        with transaction.atomic():
            # Trava a unidade: dois pedidos ao mesmo tempo não abrem dois plantões.
            unidade = Unidade.objects.select_for_update().get(pk=coordenador.unidade_id)
            if not unidade.ativa:
                raise AcaoRecusada("Esta unidade está desativada. Procure a TI.")
            if _existe_plantao_aberto(unidade.pk):
                raise PlantaoJaAberto
            agora = timezone.now()
            plantao = Plantao(
                unidade=unidade,
                coordenador=coordenador,
                assumido_em=agora,
                escala_horas=unidade.escala_horas,
                escala_regime=unidade.escala_regime,
                efetivo_previsto=efetivo_previsto,
                efetivo_presente=efetivo_presente,
                leu_o_livro_em=agora,
            )
            plantao.full_clean()
            plantao.save()
            registrar(
                Acao.ABERTURA_DE_PLANTAO,
                request=request,
                objeto=plantao,
                detalhe="Marcou a leitura do Livro de Ocorrências e da passagem anterior.",
            )
            if texto:
                _gravar_inconsistencia(request, plantao, texto)
    except IntegrityError:
        # Outro pedido abriu um plantão no mesmo instante: o banco recusou este.
        if _existe_plantao_aberto(coordenador.unidade_id):
            raise PlantaoJaAberto from None
        raise
    return plantao


def pode_registrar_inconsistencia(usuario, plantao):
    """Só o coordenador que abriu o plantão, e só enquanto o plantão estiver aberto."""
    return e_o_coordenador_do_plantao(usuario, plantao) and plantao.aberto


def e_o_coordenador_do_plantao(usuario, plantao):
    """O usuário é o coordenador que abriu este plantão, e continua coordenador da unidade?"""
    return (
        pode_usar(usuario, {Perfil.COORDENADOR})
        and usuario.pk == plantao.coordenador_id
        and usuario.unidade_id == plantao.unidade_id
    )


def registrar_inconsistencia(request, plantao, texto):
    """O coordenador do plantão registra uma inconsistência; a direção recebe o aviso."""
    if not e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    if not plantao.aberto:
        raise AcaoRecusada(MENSAGEM_PLANTAO_PASSADO)
    texto = (texto or "").strip()
    if not texto:
        raise AcaoRecusada("Escreva a inconsistência encontrada.")
    with transaction.atomic():
        return _gravar_inconsistencia(request, plantao, texto)


def _gravar_inconsistencia(request, plantao, texto):
    inconsistencia = Inconsistencia(plantao=plantao, texto=texto, registrada_por=request.user)
    inconsistencia.full_clean()
    inconsistencia.save()
    registrar(
        Acao.INCONSISTENCIA,
        request=request,
        objeto=inconsistencia,
        unidade=plantao.unidade,
        detalhe="Aviso enviado à direção da unidade.",
    )
    return inconsistencia


def _ciencia_existente(inconsistencia):
    return CienciaDaDirecao.objects.select_related("usuario").filter(inconsistencia=inconsistencia).first()


def dar_ciencia(request, inconsistencia):
    """
    A direção da unidade toma ciência de uma inconsistência, e o aviso sai da
    página inicial. Basta uma ciência por inconsistência.
    """
    usuario = request.user
    unidade = inconsistencia.plantao.unidade
    if not (pode_usar(usuario, {Perfil.DIRECAO}) and usuario.unidade_id == unidade.pk):
        raise PermissionDenied
    existente = _ciencia_existente(inconsistencia)
    if existente is not None:
        raise CienciaJaRegistrada(existente)
    try:
        with transaction.atomic():
            ciencia = CienciaDaDirecao.objects.create(inconsistencia=inconsistencia, usuario=usuario)
            registrar(
                Acao.CIENCIA,
                request=request,
                objeto=inconsistencia,
                unidade=unidade,
                detalhe="A direção tomou ciência da inconsistência.",
            )
    except IntegrityError:
        # Duas pessoas da direção clicaram ao mesmo tempo: vale a primeira.
        existente = _ciencia_existente(inconsistencia)
        if existente is not None:
            raise CienciaJaRegistrada(existente) from None
        raise
    return ciencia
