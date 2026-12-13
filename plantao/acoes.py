"""
Ações do plantão e da passagem (seções 4.1 e 4.2 e docs/decisoes.md).

- Abrir o primeiro plantão da unidade; os seguintes começam pelo recebo.
- Registrar inconsistência e dar ciência da direção.
- Preencher a passagem: cada vez que o coordenador salva, nasce uma versão.
- "Passo": quem sai confirma com a senha, e a passagem fica bloqueada.
- "Recebo": quem chega confirma com a senha e abre o seu plantão.
- Adendo e passo atrasado.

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
from cadastros import entrada
from cadastros.models import Alojamento, Unidade
from cadastros.perfis import Perfil
from cadastros.permissoes import pode_usar

from . import regras
from .consultas import montar_passagem
from .models import (
    Adendo,
    CienciaDaDirecao,
    Confere,
    ConferenciaDeAdolescentes,
    ContagemNoAlojamento,
    EfetivoNaAssuncao,
    Inconsistencia,
    MomentoDoConfere,
    Passo,
    PendenciasDaCoordenacao,
    Plantao,
    TipoDeAdendo,
    TipoDeInconsistencia,
)

MENSAGEM_SEM_LEITURA_DO_LIVRO = (
    "Para abrir o plantão, marque que leu o Livro de Ocorrências e a passagem anterior."
)
MENSAGEM_PLANTAO_PASSADO = (
    "Este plantão já foi passado: não dá mais para registrar inconsistência nele."
)
MENSAGEM_PASSAGEM_BLOQUEADA = (
    "O passo deste plantão já foi feito, e a passagem está bloqueada. Correção, só por adendo."
)
MENSAGEM_PLANTAO_RECEBIDO = (
    "Este plantão já foi recebido, e a passagem está bloqueada. Correção, só por adendo."
)
MENSAGEM_UNIDADE_DESATIVADA = "Esta unidade está desativada. Procure a TI."
MENSAGEM_SITUACAO_MUDOU = (
    "A situação do plantão mudou enquanto você preenchia. Confira e confirme de novo."
)
MENSAGEM_PROPRIO_PLANTAO_SEM_PASSO = (
    "Você é o coordenador deste plantão: faça o passo antes de receber."
)
MENSAGEM_FALTA_O_MOTIVO = (
    "O passo deste plantão não foi feito. Para receber mesmo assim, escreva o motivo."
)
MENSAGEM_PASSO_ATRASADO_REPETIDO = "O passo atrasado deste plantão já foi registrado."

# O que a auditoria diz de cada aviso para a direção (sem o texto, seção 12).
_DETALHE_DO_AVISO = {
    TipoDeInconsistencia.INCONSISTENCIA: "Aviso enviado à direção da unidade.",
    TipoDeInconsistencia.RESSALVA: "Recebo com ressalva: aviso enviado à direção da unidade.",
    TipoDeInconsistencia.SEM_PASSO: "Recebido sem o passo: aviso enviado à direção da unidade.",
}


class AcaoRecusada(Exception):
    """A ação não pode ser feita. A mensagem explica o motivo em português simples."""


class PlantaoJaAberto(AcaoRecusada):
    def __init__(self):
        super().__init__("Já existe um plantão aberto nesta unidade.")


class PlantaoJaRecebido(AcaoRecusada):
    def __init__(self, recebimento):
        self.recebimento = recebimento
        quando = timezone.localtime(recebimento.assumido_em)
        super().__init__(
            f"Este plantão já foi recebido por {recebimento.coordenador.nome} "
            f"em {quando:%d/%m/%Y} às {quando:%H:%M}."
        )


class SituacaoMudou(AcaoRecusada):
    """O passo foi feito enquanto quem chega preenchia o recebo sem ele."""

    def __init__(self):
        super().__init__(MENSAGEM_SITUACAO_MUDOU)


class CienciaJaRegistrada(AcaoRecusada):
    def __init__(self, ciencia):
        self.ciencia = ciencia
        quando = timezone.localtime(ciencia.data_hora)
        super().__init__(
            f"A ciência desta inconsistência já tinha sido registrada por {ciencia.usuario.nome} "
            f"em {quando:%d/%m/%Y} às {quando:%H:%M}."
        )


# Situação do plantão, sempre lida do banco na hora --------------------------------


def _recebimento(plantao_id):
    return Plantao.objects.select_related("coordenador").filter(anterior_id=plantao_id).first()


def _tem_passo(plantao_id):
    return Passo.objects.filter(plantao_id=plantao_id).exists()


def _travar(plantao):
    """
    Trava o plantão até o fim do bloco atômico: duas ações sobre o mesmo
    plantão, ao mesmo tempo, esperam uma pela outra.
    """
    return Plantao.objects.select_for_update().get(pk=plantao.pk)


# Quem pode o quê -----------------------------------------------------------------


def e_coordenador_da_unidade(usuario, unidade_id):
    return pode_usar(usuario, {Perfil.COORDENADOR}) and usuario.unidade_id == unidade_id


def e_o_coordenador_do_plantao(usuario, plantao):
    """O usuário é o coordenador que abriu este plantão, e continua coordenador da unidade?"""
    return e_coordenador_da_unidade(usuario, plantao.unidade_id) and usuario.pk == plantao.coordenador_id


def pode_registrar_inconsistencia(usuario, plantao):
    """Só o coordenador que abriu o plantão, e só enquanto o plantão estiver aberto."""
    return e_o_coordenador_do_plantao(usuario, plantao) and plantao.aberto


def pode_preencher_a_passagem(usuario, passagem):
    """Só o coordenador do plantão, antes do passo e do recebo."""
    return e_o_coordenador_do_plantao(usuario, passagem.plantao) and not passagem.bloqueada


def pode_receber(usuario, plantao, *, tem_passo, recebido):
    """
    Coordenador da unidade, com o plantão ainda aberto. Sem o passo feito,
    quem é o coordenador do plantão não recebe o próprio plantão. Com o passo
    feito, pode (numa dobra, a mesma pessoa passa e recebe).
    """
    if not e_coordenador_da_unidade(usuario, plantao.unidade_id) or recebido:
        return False
    return tem_passo or usuario.pk != plantao.coordenador_id


def pode_escrever_adendo(usuario, passagem):
    """Só quem passou e quem recebeu, depois do bloqueio da passagem."""
    plantao = passagem.plantao
    if not e_coordenador_da_unidade(usuario, plantao.unidade_id) or not passagem.bloqueada:
        return False
    recebeu = passagem.recebida and usuario.pk == passagem.recebimento.coordenador_id
    return usuario.pk == plantao.coordenador_id or recebeu


def pode_registrar_passo_atrasado(usuario, passagem):
    """Quem saiu sem o passo, depois que o plantão foi recebido, uma vez só."""
    return (
        e_o_coordenador_do_plantao(usuario, passagem.plantao)
        and passagem.recebida
        and passagem.passo is None
        and passagem.passo_atrasado is None
    )


# Abrir o primeiro plantão --------------------------------------------------------


def _unidade_tem_plantao(unidade_id):
    return Plantao.objects.filter(unidade_id=unidade_id).exists()


def abrir_plantao(request, *, efetivo_previsto, efetivo_presente, li_o_livro, inconsistencia=""):
    """
    O coordenador abre (assume) o primeiro plantão da sua unidade e devolve o
    plantão. Os plantões seguintes começam pelo recebo (receber_plantao).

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
                raise AcaoRecusada(MENSAGEM_UNIDADE_DESATIVADA)
            if _unidade_tem_plantao(unidade.pk):
                raise PlantaoJaAberto
            agora = timezone.now()
            plantao = Plantao(
                unidade=unidade,
                coordenador=coordenador,
                cargo_do_coordenador=coordenador.cargo,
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
        if _unidade_tem_plantao(coordenador.unidade_id):
            raise PlantaoJaAberto from None
        raise
    return plantao


# Inconsistência e ciência ---------------------------------------------------------


def registrar_inconsistencia(request, plantao, texto):
    """O coordenador do plantão registra uma inconsistência; a direção recebe o aviso."""
    if not e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    texto = (texto or "").strip()
    if not texto:
        raise AcaoRecusada("Escreva a inconsistência encontrada.")
    with transaction.atomic():
        plantao = _travar(plantao)
        if not plantao.aberto:
            raise AcaoRecusada(MENSAGEM_PLANTAO_PASSADO)
        return _gravar_inconsistencia(request, plantao, texto)


def _gravar_inconsistencia(request, plantao, texto, tipo=TipoDeInconsistencia.INCONSISTENCIA):
    inconsistencia = Inconsistencia(
        plantao=plantao, tipo=tipo, texto=texto, registrada_por=request.user
    )
    inconsistencia.full_clean()
    inconsistencia.save()
    registrar(
        Acao.INCONSISTENCIA,
        request=request,
        objeto=inconsistencia,
        unidade=plantao.unidade,
        detalhe=_DETALHE_DO_AVISO[tipo],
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


# Preencher a passagem ---------------------------------------------------------------


def _conferir_quem_preenche(usuario, plantao):
    if not e_o_coordenador_do_plantao(usuario, plantao):
        raise PermissionDenied


def _travar_para_preencher(plantao):
    """Trava o plantão e confere, já travado, que a passagem ainda aceita mudanças."""
    plantao = _travar(plantao)
    if _recebimento(plantao.pk) is not None:
        raise AcaoRecusada(MENSAGEM_PLANTAO_RECEBIDO)
    if _tem_passo(plantao.pk):
        raise AcaoRecusada(MENSAGEM_PASSAGEM_BLOQUEADA)
    return plantao


def _registrar_versao(request, versao, plantao, topico):
    """Registra na auditoria a versão salva, sem o conteúdo (seção 12)."""
    numero = type(versao).objects.filter(plantao=plantao, **_filtro_da_parte(versao)).count()
    registrar(
        Acao.PASSAGEM_SALVA,
        request=request,
        objeto=versao,
        unidade=plantao.unidade,
        detalhe=f"{topico}: versão {numero} salva.",
    )


def _filtro_da_parte(versao):
    return {"momento": versao.momento} if isinstance(versao, Confere) else {}


def _gravar_versao(request, versao, topico):
    versao.full_clean()
    versao.save()
    _registrar_versao(request, versao, versao.plantao, topico)
    return versao


def salvar_efetivo(request, plantao, *, na_unidade, fora_da_unidade):
    """Tópico 2: o coordenador confere e salva o efetivo de adolescentes na assunção."""
    _conferir_quem_preenche(request.user, plantao)
    with transaction.atomic():
        plantao = _travar_para_preencher(plantao)
        versao = EfetivoNaAssuncao(
            plantao=plantao,
            autor=request.user,
            salvo_em=timezone.now(),
            na_unidade=na_unidade,
            fora_da_unidade=fora_da_unidade,
        )
        return _gravar_versao(request, versao, "Tópico 2, efetivo de adolescentes")


def salvar_confere(request, plantao, *, momento, quantidades, em_hospital=0):
    """
    Tópicos 3 e 12: o coordenador salva o confere matinal ou o noturno.

    "quantidades" diz quantos adolescentes há em cada alojamento da unidade,
    pelo número (id) do alojamento. Todos os alojamentos entram.
    """
    _conferir_quem_preenche(request.user, plantao)
    momento = MomentoDoConfere(momento)
    alojamentos = list(
        Alojamento.objects.filter(ala__unidade_id=plantao.unidade_id).select_related("ala")
    )
    if set(quantidades) != {alojamento.pk for alojamento in alojamentos}:
        raise AcaoRecusada("Informe a quantidade de adolescentes de todos os alojamentos da unidade.")
    with transaction.atomic():
        plantao = _travar_para_preencher(plantao)
        confere = Confere(
            plantao=plantao,
            autor=request.user,
            salvo_em=timezone.now(),
            momento=momento,
            em_hospital=em_hospital,
        )
        confere.full_clean()
        confere.save()
        for alojamento in alojamentos:
            contagem = ContagemNoAlojamento(
                confere=confere,
                alojamento=alojamento,
                nome_da_ala=alojamento.ala.nome,
                identificacao_do_alojamento=alojamento.identificacao,
                quantidade=quantidades[alojamento.pk],
            )
            contagem.full_clean()
            contagem.save()
        numero_do_topico = 3 if momento == MomentoDoConfere.MATINAL else 12
        _registrar_versao(
            request, confere, plantao, f"Tópico {numero_do_topico}, {momento.label.lower()}"
        )
        return confere


def salvar_conferencia(
    request, plantao, *, na_unidade, fora_da_unidade, integridade_conferida, observacao=""
):
    """Tópico 17: a conferência conjunta de adolescentes, que libera o passo."""
    _conferir_quem_preenche(request.user, plantao)
    with transaction.atomic():
        plantao = _travar_para_preencher(plantao)
        versao = ConferenciaDeAdolescentes(
            plantao=plantao,
            autor=request.user,
            salvo_em=timezone.now(),
            na_unidade=na_unidade,
            fora_da_unidade=fora_da_unidade,
            integridade_conferida=integridade_conferida,
            observacao=(observacao or "").strip(),
        )
        return _gravar_versao(request, versao, "Tópico 17, conferência de adolescentes")


def salvar_pendencias(request, plantao, *, texto):
    """Tópico 17: pendências e orientações da coordenação para o plantão seguinte."""
    _conferir_quem_preenche(request.user, plantao)
    with transaction.atomic():
        plantao = _travar_para_preencher(plantao)
        versao = PendenciasDaCoordenacao(
            plantao=plantao,
            autor=request.user,
            salvo_em=timezone.now(),
            texto=(texto or "").strip(),
        )
        return _gravar_versao(request, versao, "Tópico 17, pendências e orientações")


# Passo ----------------------------------------------------------------------------


def _conferir_passo_liberado(plantao):
    if _recebimento(plantao.pk) is not None:
        raise AcaoRecusada(MENSAGEM_PLANTAO_RECEBIDO)
    if _tem_passo(plantao.pk):
        raise AcaoRecusada(MENSAGEM_PASSAGEM_BLOQUEADA)
    faltas = regras.o_que_falta_para_o_passo(
        conferencia_de_adolescentes_feita=ConferenciaDeAdolescentes.objects.filter(
            plantao=plantao
        ).exists()
    )
    if faltas:
        raise AcaoRecusada("Ainda não dá para fazer o passo. Falta: " + " ".join(faltas))


def registrar_passo(request, plantao, senha):
    """
    O "passo": o coordenador que sai confirma a passagem com a senha. A
    passagem fica bloqueada: correção, só por adendo (docs/decisoes.md).
    """
    if not e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    _conferir_passo_liberado(plantao)
    # A senha é conferida fora do bloco atômico: a senha errada precisa ficar
    # contada mesmo com o passo recusado.
    entrada.confirmar_com_senha(request, senha, para="confirmar o passo")
    try:
        with transaction.atomic():
            plantao = _travar(plantao)
            _conferir_passo_liberado(plantao)
            passo = Passo(plantao=plantao, coordenador=request.user, confirmado_em=timezone.now())
            passo.full_clean()
            passo.save()
            registrar(
                Acao.PASSO,
                request=request,
                objeto=passo,
                unidade=plantao.unidade,
                detalhe="Quem passa confirmou com a senha. A passagem ficou bloqueada.",
            )
    except IntegrityError:
        if _tem_passo(plantao.pk):
            raise AcaoRecusada(MENSAGEM_PASSAGEM_BLOQUEADA) from None
        raise
    return passo


# Recebo ---------------------------------------------------------------------------


def _conferir_recebo_possivel(coordenador, plantao, motivo):
    """Confere se o plantão pode ser recebido agora e devolve se o passo foi feito."""
    if not Unidade.objects.filter(pk=plantao.unidade_id, ativa=True).exists():
        raise AcaoRecusada(MENSAGEM_UNIDADE_DESATIVADA)
    recebimento = _recebimento(plantao.pk)
    if recebimento is not None:
        raise PlantaoJaRecebido(recebimento)
    com_passo = _tem_passo(plantao.pk)
    if not com_passo:
        if coordenador.pk == plantao.coordenador_id:
            raise AcaoRecusada(MENSAGEM_PROPRIO_PLANTAO_SEM_PASSO)
        if not motivo:
            raise AcaoRecusada(MENSAGEM_FALTA_O_MOTIVO)
    return com_passo


def receber_plantao(
    request,
    plantao,
    *,
    efetivo_previsto,
    efetivo_presente,
    li_o_livro,
    senha,
    ressalva="",
    motivo_sem_passo="",
):
    """
    O coordenador que chega recebe o plantão aberto e abre o seu, no mesmo
    instante (docs/decisoes.md). Devolve o plantão novo.

    - Com o passo feito, recebe normalmente.
    - Sem o passo (quem saiu foi embora sem ele), recebe escrevendo o motivo,
      e a direção recebe um aviso. Quem é o coordenador do plantão não recebe
      o próprio plantão sem o passo.
    - "Recebo com ressalva" é opcional e vira aviso de inconsistência para a
      direção.
    - A senha é conferida como uma assinatura. A assinatura em papel no Livro
      de Ocorrências continua.
    """
    coordenador = request.user
    if not e_coordenador_da_unidade(coordenador, plantao.unidade_id):
        raise PermissionDenied
    if not li_o_livro:
        raise AcaoRecusada(MENSAGEM_SEM_LEITURA_DO_LIVRO)
    ressalva = (ressalva or "").strip()
    motivo = (motivo_sem_passo or "").strip()
    com_passo = _conferir_recebo_possivel(coordenador, plantao, motivo)
    # Fora do bloco atômico: a senha errada precisa ficar contada.
    entrada.confirmar_com_senha(request, senha, para="confirmar o recebo")
    try:
        with transaction.atomic():
            # Trava a unidade e o plantão, nesta ordem: dois recebos ao mesmo
            # tempo não abrem dois plantões, e ninguém salva a passagem no meio.
            unidade = Unidade.objects.select_for_update().get(pk=plantao.unidade_id)
            plantao = _travar(plantao)
            if _conferir_recebo_possivel(coordenador, plantao, motivo) != com_passo:
                raise SituacaoMudou
            agora = timezone.now()
            novo = Plantao(
                unidade=unidade,
                coordenador=coordenador,
                cargo_do_coordenador=coordenador.cargo,
                anterior=plantao,
                recebido_sem_passo=not com_passo,
                assumido_em=agora,
                escala_horas=unidade.escala_horas,
                escala_regime=unidade.escala_regime,
                efetivo_previsto=efetivo_previsto,
                efetivo_presente=efetivo_presente,
                leu_o_livro_em=agora,
            )
            novo.full_clean()
            novo.save()
            if com_passo:
                detalhe = "Quem recebe confirmou com a senha."
            else:
                detalhe = "Quem recebe confirmou com a senha, sem o passo de quem saiu."
            registrar(Acao.RECEBO, request=request, objeto=plantao, detalhe=detalhe)
            registrar(
                Acao.ABERTURA_DE_PLANTAO,
                request=request,
                objeto=novo,
                detalhe=f"Assumiu pelo recebo do plantão nº {plantao.pk}. Marcou a leitura do "
                "Livro de Ocorrências e da passagem anterior.",
            )
            if not com_passo:
                _gravar_inconsistencia(request, novo, motivo, TipoDeInconsistencia.SEM_PASSO)
            if ressalva:
                _gravar_inconsistencia(request, novo, ressalva, TipoDeInconsistencia.RESSALVA)
    except IntegrityError:
        # Outra pessoa recebeu o plantão no mesmo instante: vale a primeira.
        recebimento = _recebimento(plantao.pk)
        if recebimento is not None:
            raise PlantaoJaRecebido(recebimento) from None
        raise
    return novo


# Adendo e passo atrasado -------------------------------------------------------------


def registrar_adendo(request, plantao, texto):
    """Correção da passagem depois do bloqueio, por quem passou ou por quem recebeu."""
    if not pode_escrever_adendo(request.user, montar_passagem(plantao)):
        raise PermissionDenied
    texto = (texto or "").strip()
    if not texto:
        raise AcaoRecusada("Escreva o adendo.")
    with transaction.atomic():
        adendo = Adendo(
            plantao=plantao,
            autor=request.user,
            tipo=TipoDeAdendo.CORRECAO,
            texto=texto,
            criado_em=timezone.now(),
        )
        adendo.full_clean()
        adendo.save()
        registrar(
            Acao.ADENDO,
            request=request,
            objeto=adendo,
            unidade=plantao.unidade,
            detalhe="Correção da passagem por adendo.",
        )
    return adendo


def _conferir_passo_atrasado_possivel(plantao):
    if _recebimento(plantao.pk) is None:
        raise AcaoRecusada("Este plantão ainda não foi recebido: faça o passo normalmente.")
    if _tem_passo(plantao.pk):
        raise AcaoRecusada("O passo deste plantão já foi feito antes do recebo.")
    if Adendo.objects.filter(plantao=plantao, tipo=TipoDeAdendo.PASSO_ATRASADO).exists():
        raise AcaoRecusada(MENSAGEM_PASSO_ATRASADO_REPETIDO)


def registrar_passo_atrasado(request, plantao, senha, observacao=""):
    """
    Quem saiu sem o passo ainda pode registrá-lo depois do recebo. O passo
    entra como adendo, marcado como atrasado (docs/decisoes.md).
    """
    if not e_o_coordenador_do_plantao(request.user, plantao):
        raise PermissionDenied
    _conferir_passo_atrasado_possivel(plantao)
    entrada.confirmar_com_senha(request, senha, para="registrar o passo atrasado")
    try:
        with transaction.atomic():
            plantao = _travar(plantao)
            _conferir_passo_atrasado_possivel(plantao)
            adendo = Adendo(
                plantao=plantao,
                autor=request.user,
                tipo=TipoDeAdendo.PASSO_ATRASADO,
                texto=(observacao or "").strip(),
                criado_em=timezone.now(),
            )
            adendo.full_clean()
            adendo.save()
            registrar(
                Acao.PASSO,
                request=request,
                objeto=adendo,
                unidade=plantao.unidade,
                detalhe="Passo atrasado: quem saiu confirmou com a senha depois do recebo.",
            )
    except IntegrityError:
        if Adendo.objects.filter(plantao=plantao, tipo=TipoDeAdendo.PASSO_ATRASADO).exists():
            raise AcaoRecusada(MENSAGEM_PASSO_ATRASADO_REPETIDO) from None
        raise
    return adendo
