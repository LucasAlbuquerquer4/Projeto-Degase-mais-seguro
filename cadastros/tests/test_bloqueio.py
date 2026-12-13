"""
Testes do bloqueio da entrada (seção 12 e docs/decisoes.md).

- 5 senhas erradas seguidas bloqueiam a entrada por 15 minutos.
- A mensagem é a mesma para uma identificação que existe e para uma que não existe.
- Uma entrada certa zera a contagem; tentativas no bloqueio não aumentam o prazo.
- O Administrador (TI) pode desbloquear antes do prazo.
- Recusas, bloqueios e desbloqueios vão para a auditoria, sem o texto digitado.
"""

import html
import re
from datetime import datetime, timedelta
from datetime import timezone as fuso

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.entrada import (
    LIMITE_DE_SENHAS_ERRADAS,
    TEMPO_DE_BLOQUEIO,
    Situacao,
    bloqueio_vigente,
    contar_senha_errada,
)
from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
from cadastros.models import ControleDeEntrada

pytestmark = pytest.mark.django_db

# 13h no relógio do mundo (UTC) = 10h em Brasília.
INICIO = datetime(2027, 1, 15, 13, 0, tzinfo=fuso.utc)
SENHA_ERRADA = "Identificação funcional ou senha incorreta. Confira e tente de novo."
BLOQUEADA = "Entrada bloqueada até 10:15, depois de 5 senhas erradas seguidas."


@pytest.fixture
def relogio(monkeypatch):
    """Um relógio parado em INICIO, que o teste adianta quando quer."""

    class Relogio:
        agora = INICIO

        def adiantar(self, **quanto):
            self.agora += timedelta(**quanto)

    parado = Relogio()
    monkeypatch.setattr(timezone, "now", lambda: parado.agora)
    return parado


def _tentar(cliente, identificacao, senha="senha-errada"):
    return cliente.post(reverse("entrar"), {"username": identificacao, "password": senha})


def _mensagem(resposta):
    """O texto do aviso de erro da tela de entrar, como a pessoa lê."""
    achado = re.search(r'<div class="erro" role="alert">(.*?)</div>', resposta.content.decode(), re.S)
    if not achado:
        return ""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", achado.group(1))).split())


def _entrou(resposta):
    return resposta.status_code == 302 and resposta.url == reverse("inicio")


# A regra, sem banco nem tela ---------------------------------------------------


def test_limite_e_prazo_sao_os_combinados():
    assert LIMITE_DE_SENHAS_ERRADAS == 5
    assert TEMPO_DE_BLOQUEIO == timedelta(minutes=15)


def test_ate_a_quarta_senha_errada_nao_bloqueia():
    falhas, ate = 0, None
    for numero in range(1, 5):
        situacao = contar_senha_errada(falhas, ate, INICIO)
        assert situacao == Situacao(numero, None, acabou_de_bloquear=False)
        falhas, ate = situacao.falhas_seguidas, situacao.bloqueada_ate


def test_a_quinta_senha_errada_seguida_bloqueia_por_15_minutos():
    situacao = contar_senha_errada(4, None, INICIO)
    assert situacao == Situacao(5, INICIO + timedelta(minutes=15), acabou_de_bloquear=True)


def test_tentativa_durante_o_bloqueio_nao_conta_nem_aumenta_o_prazo():
    ate = INICIO + timedelta(minutes=15)
    situacao = contar_senha_errada(5, ate, INICIO + timedelta(minutes=10))
    assert situacao == Situacao(5, ate, acabou_de_bloquear=False)


def test_depois_do_bloqueio_a_contagem_recomeca_do_zero():
    ate = INICIO + timedelta(minutes=15)
    assert contar_senha_errada(5, ate, ate) == Situacao(1, None, acabou_de_bloquear=False)


def test_o_bloqueio_vale_ate_o_ultimo_instante():
    ate = INICIO + timedelta(minutes=15)
    assert bloqueio_vigente(ate, ate - timedelta(microseconds=1))
    assert not bloqueio_vigente(ate, ate)
    assert not bloqueio_vigente(None, INICIO)


# Na tela de entrar ---------------------------------------------------------------


def test_quinta_senha_errada_bloqueia_e_nem_a_senha_certa_entra(client, ficticios, relogio):
    for _ in range(4):
        assert _mensagem(_tentar(client, "agente.piloto")).startswith(SENHA_ERRADA)
    assert _mensagem(_tentar(client, "agente.piloto")).startswith(BLOQUEADA)

    resposta = _tentar(client, "agente.piloto", SENHA_DE_DESENVOLVIMENTO)
    assert not _entrou(resposta)
    assert _mensagem(resposta).startswith(BLOQUEADA)
    assert client.get(reverse("inicio")).status_code == 302


def test_depois_de_15_minutos_entra_de_novo(client, ficticios, relogio):
    for _ in range(5):
        _tentar(client, "agente.piloto")

    relogio.adiantar(minutes=14, seconds=59)
    assert not _entrou(_tentar(client, "agente.piloto", SENHA_DE_DESENVOLVIMENTO))

    relogio.adiantar(seconds=1)
    assert _entrou(_tentar(client, "agente.piloto", SENHA_DE_DESENVOLVIMENTO))


def test_entrada_certa_zera_a_contagem(client, ficticios, relogio):
    for _ in range(4):
        _tentar(client, "agente.piloto")
    assert _entrou(_tentar(client, "agente.piloto", SENHA_DE_DESENVOLVIMENTO))
    client.post(reverse("sair"))

    for _ in range(4):
        assert _mensagem(_tentar(client, "agente.piloto")).startswith(SENHA_ERRADA)
    assert _entrou(_tentar(client, "agente.piloto", SENHA_DE_DESENVOLVIMENTO))


def test_mensagens_iguais_para_identificacao_que_existe_e_que_nao_existe(ficticios, relogio):
    """Decisão do dono do projeto: nenhuma pista sobre quais identificações existem."""
    existe, nao_existe = Client(), Client()
    for tentativa in range(1, 8):
        mensagem_1 = _mensagem(_tentar(existe, "agente.piloto"))
        mensagem_2 = _mensagem(_tentar(nao_existe, "ninguem.ficticio"))
        assert mensagem_1 == mensagem_2, tentativa
        assert mensagem_1.startswith(SENHA_ERRADA if tentativa < 5 else BLOQUEADA), tentativa


def test_usuario_desativado_recebe_a_mesma_mensagem_de_senha_errada(client, ficticios, relogio):
    usuario = ficticios.usuarios["coordenador.piloto"]
    usuario.is_active = False
    usuario.save()

    resposta = _tentar(client, "coordenador.piloto", SENHA_DE_DESENVOLVIMENTO)
    assert not _entrou(resposta)
    assert _mensagem(resposta) == _mensagem(_tentar(Client(), "ninguem.ficticio"))


def test_bloqueio_de_uma_identificacao_nao_atinge_outra(client, ficticios, relogio):
    for _ in range(5):
        _tentar(Client(), "agente.piloto")
    assert _entrou(_tentar(client, "coordenador.piloto", SENHA_DE_DESENVOLVIMENTO))


def test_o_texto_digitado_na_identificacao_nao_fica_guardado(ficticios, relogio):
    """Às vezes a pessoa digita a senha no campo da identificação, por engano."""
    digitado = "Senha-Digitada-No-Campo-Errado-77"
    for _ in range(6):
        _tentar(Client(), digitado)

    controle = ControleDeEntrada.objects.get()
    assert controle.falhas_seguidas == 5
    assert controle.bloqueada_ate == INICIO + timedelta(minutes=15)
    assert controle.usuario is None
    assert digitado not in controle.chave

    for registro in RegistroDeAuditoria.objects.all():
        for campo in [registro.objeto_tipo, registro.objeto_descricao, registro.detalhe]:
            assert digitado not in campo


# Na auditoria -----------------------------------------------------------------------


def test_recusas_e_bloqueio_ficam_na_auditoria(client, ficticios, relogio):
    for _ in range(6):
        _tentar(client, "agente.piloto")

    recusas = RegistroDeAuditoria.objects.filter(acao=Acao.ENTRADA_RECUSADA).order_by("id")
    assert [registro.detalhe for registro in recusas] == [
        "Senha errada (1 de 5).",
        "Senha errada (2 de 5).",
        "Senha errada (3 de 5).",
        "Senha errada (4 de 5).",
        "Senha errada (5 de 5).",
        "Tentativa durante o bloqueio.",
    ]
    for registro in recusas:
        assert registro.usuario is None
        assert registro.objeto_descricao == "agente.piloto"
        assert registro.unidade == ficticios.piloto
        assert registro.ip == "127.0.0.1"

    [bloqueio] = RegistroDeAuditoria.objects.filter(acao=Acao.BLOQUEIO)
    assert bloqueio.objeto_descricao == "agente.piloto"
    assert bloqueio.unidade == ficticios.piloto
    assert bloqueio.detalhe == "Bloqueada até 10:15, depois de 5 senhas erradas seguidas."


def test_identificacao_que_nao_existe_fica_na_auditoria_sem_unidade(client, ficticios, relogio):
    _tentar(client, "ninguem.ficticio")

    [recusa] = RegistroDeAuditoria.objects.filter(acao=Acao.ENTRADA_RECUSADA)
    assert recusa.detalhe == "Identificação não cadastrada (1 de 5)."
    assert recusa.objeto_descricao == ""
    assert recusa.unidade is None


def test_usuario_desativado_fica_na_auditoria_como_acesso_desativado(client, ficticios, relogio):
    usuario = ficticios.usuarios["coordenador.piloto"]
    usuario.is_active = False
    usuario.save()
    _tentar(client, "coordenador.piloto", SENHA_DE_DESENVOLVIMENTO)

    [recusa] = RegistroDeAuditoria.objects.filter(acao=Acao.ENTRADA_RECUSADA)
    assert recusa.detalhe == "Acesso desativado (1 de 5)."


# Desbloqueio pelo Administrador (TI) -------------------------------------------------


def _desbloquear_pela_lista_de_usuarios(client, *usuarios):
    return client.post(
        reverse("admin:cadastros_usuario_changelist"),
        {"action": "desbloquear_entrada", "_selected_action": [str(u.pk) for u in usuarios]},
        follow=True,
    )


def test_administrador_ve_o_bloqueio_e_desbloqueia(client, ficticios, relogio):
    agente = ficticios.usuarios["agente.piloto"]
    administrador = ficticios.usuarios["admin.ti"]
    bloqueado = Client()
    for _ in range(5):
        _tentar(bloqueado, "agente.piloto")

    client.force_login(administrador)
    lista = client.get(reverse("admin:cadastros_usuario_changelist")).content.decode()
    assert re.search(r'<td class="field-entrada_bloqueada">Até 10:15</td>', lista)
    assert lista.count("Até 10:15") == 1

    resposta = _desbloquear_pela_lista_de_usuarios(client, agente)
    assert "Entrada desbloqueada: 1 usuário(s)." in resposta.content.decode()
    assert _entrou(_tentar(bloqueado, "agente.piloto", SENHA_DE_DESENVOLVIMENTO))

    [desbloqueio] = RegistroDeAuditoria.objects.filter(acao=Acao.DESBLOQUEIO)
    assert desbloqueio.usuario == administrador
    assert desbloqueio.objeto_descricao == "agente.piloto"
    assert desbloqueio.unidade == ficticios.piloto


def test_desbloquear_quem_nao_esta_bloqueado_avisa_e_nao_registra(client, ficticios, relogio):
    client.force_login(ficticios.usuarios["admin.ti"])
    resposta = _desbloquear_pela_lista_de_usuarios(client, ficticios.usuarios["coordenador.piloto"])
    assert "Nenhum dos usuários selecionados estava bloqueado." in resposta.content.decode()
    assert not RegistroDeAuditoria.objects.filter(acao=Acao.DESBLOQUEIO).exists()


@pytest.mark.parametrize("identificacao", ["coordenador.piloto", "direcao.piloto", "coosint"])
def test_so_o_administrador_desbloqueia(client, ficticios, relogio, identificacao):
    agente = ficticios.usuarios["agente.piloto"]
    for _ in range(5):
        _tentar(Client(), "agente.piloto")

    client.force_login(ficticios.usuarios[identificacao])
    resposta = client.post(
        reverse("admin:cadastros_usuario_changelist"),
        {"action": "desbloquear_entrada", "_selected_action": [str(agente.pk)]},
    )
    assert resposta.status_code == 403
    assert _mensagem(_tentar(Client(), "agente.piloto", SENHA_DE_DESENVOLVIMENTO)).startswith(BLOQUEADA)
