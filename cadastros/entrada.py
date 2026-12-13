"""
Bloqueio da entrada depois de senhas erradas (seção 12 e docs/decisoes.md).

Regras:
- 5 senhas erradas seguidas bloqueiam a entrada por 15 minutos;
- a contagem é pela identificação digitada, exista ela ou não, e a mensagem
  é a mesma nos dois casos, para não dar pista a quem tenta adivinhar;
- uma entrada certa zera a contagem;
- tentativas feitas durante o bloqueio são recusadas e não aumentam o prazo;
- o Administrador (TI) pode desbloquear antes do prazo.

A regra de contagem fica numa função pura (contar_senha_errada), testada à
parte. Toda recusa, bloqueio e desbloqueio vai para a auditoria.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.crypto import salted_hmac

from auditoria.models import Acao
from auditoria.registro import registrar

from .models import ControleDeEntrada, Usuario

LIMITE_DE_SENHAS_ERRADAS = 5
TEMPO_DE_BLOQUEIO = timedelta(minutes=15)


# Regra pura --------------------------------------------------------------------


@dataclass(frozen=True)
class Situacao:
    """Como fica a entrada de uma identificação depois de uma senha errada."""

    falhas_seguidas: int
    bloqueada_ate: datetime | None
    acabou_de_bloquear: bool


def bloqueio_vigente(bloqueada_ate, agora):
    """O bloqueio ainda vale? Vale até o último instante antes do prazo."""
    return bloqueada_ate is not None and agora < bloqueada_ate


def contar_senha_errada(falhas_seguidas, bloqueada_ate, agora):
    """
    Conta mais uma senha errada e diz se a entrada fica bloqueada.

    - Durante o bloqueio, nada muda: a tentativa não conta nem aumenta o prazo.
    - Depois que o bloqueio vence, a contagem recomeça do zero.
    - A 5ª senha errada seguida bloqueia por 15 minutos a partir de agora.
    """
    if bloqueio_vigente(bloqueada_ate, agora):
        return Situacao(falhas_seguidas, bloqueada_ate, acabou_de_bloquear=False)
    if bloqueada_ate is not None:
        falhas_seguidas = 0
    falhas_seguidas += 1
    if falhas_seguidas >= LIMITE_DE_SENHAS_ERRADAS:
        return Situacao(falhas_seguidas, agora + TEMPO_DE_BLOQUEIO, acabou_de_bloquear=True)
    return Situacao(falhas_seguidas, None, acabou_de_bloquear=False)


def hora_do_bloqueio(bloqueada_ate):
    """A hora em que o bloqueio acaba, no horário de Brasília (por exemplo, 14:35)."""
    return timezone.localtime(bloqueada_ate).strftime("%H:%M")


# Contagem guardada no banco ----------------------------------------------------


def chave_da_identificacao(identificacao):
    """Código embaralhado da identificação digitada: o texto em si não é guardado."""
    return salted_hmac(
        "cadastros.entrada.chave_da_identificacao", identificacao, algorithm="sha256"
    ).hexdigest()


def _usuario_da_identificacao(identificacao):
    return Usuario.objects.filter(identificacao_funcional=identificacao).first()


def bloqueada_ate(identificacao):
    """Se a entrada desta identificação está bloqueada agora, até quando. Senão, None."""
    controle = ControleDeEntrada.objects.filter(chave=chave_da_identificacao(identificacao)).first()
    if controle is not None and bloqueio_vigente(controle.bloqueada_ate, timezone.now()):
        return controle.bloqueada_ate
    return None


def recusar_durante_o_bloqueio(request, identificacao):
    """Registra na auditoria uma tentativa feita durante o bloqueio."""
    registrar(
        Acao.ENTRADA_RECUSADA,
        request=request,
        objeto=_usuario_da_identificacao(identificacao),
        detalhe="Tentativa durante o bloqueio.",
    )


def registrar_senha_errada(request, identificacao):
    """Conta uma senha errada, bloqueia se for a 5ª seguida e registra na auditoria."""
    usuario = _usuario_da_identificacao(identificacao)
    with transaction.atomic():
        controle, _ = ControleDeEntrada.objects.select_for_update().get_or_create(
            chave=chave_da_identificacao(identificacao)
        )
        situacao = contar_senha_errada(
            controle.falhas_seguidas, controle.bloqueada_ate, timezone.now()
        )
        controle.falhas_seguidas = situacao.falhas_seguidas
        controle.bloqueada_ate = situacao.bloqueada_ate
        controle.usuario = usuario
        controle.save()

    if usuario is None:
        motivo = "Identificação não cadastrada"
    elif not usuario.is_active:
        motivo = "Acesso desativado"
    else:
        motivo = "Senha errada"
    registrar(
        Acao.ENTRADA_RECUSADA,
        request=request,
        objeto=usuario,
        detalhe=f"{motivo} ({situacao.falhas_seguidas} de {LIMITE_DE_SENHAS_ERRADAS}).",
    )
    if situacao.acabou_de_bloquear:
        registrar(
            Acao.BLOQUEIO,
            request=request,
            objeto=usuario,
            detalhe=f"Bloqueada até {hora_do_bloqueio(situacao.bloqueada_ate)}, depois de "
            f"{LIMITE_DE_SENHAS_ERRADAS} senhas erradas seguidas.",
        )
    return situacao


def registrar_entrada_certa(identificacao):
    """Entrada certa: zera a contagem de senhas erradas."""
    ControleDeEntrada.objects.filter(chave=chave_da_identificacao(identificacao)).update(
        falhas_seguidas=0, bloqueada_ate=None
    )


def desbloquear(request, usuario):
    """
    O Administrador libera a entrada de um usuário antes do prazo.

    Zera a contagem. Devolve True se havia um bloqueio valendo, que então vai
    para a auditoria.
    """
    controles = ControleDeEntrada.objects.filter(
        Q(chave=chave_da_identificacao(usuario.identificacao_funcional)) | Q(usuario=usuario)
    )
    estava_bloqueado = controles.filter(bloqueada_ate__gt=timezone.now()).exists()
    controles.update(falhas_seguidas=0, bloqueada_ate=None)
    if estava_bloqueado:
        registrar(Acao.DESBLOQUEIO, request=request, objeto=usuario)
    return estava_bloqueado
