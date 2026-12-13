"""
Testes da tela de consulta da auditoria (seção 12 e docs/decisoes.md).

- O Administrador (TI) vê os registros de todas as unidades.
- A direção vê só os da sua unidade.
- Nenhum outro perfil abre a tela, e a tentativa fica na auditoria.
- A tela só mostra: não há como alterar nem apagar.
"""

from datetime import datetime, timedelta
from datetime import timezone as fuso
from unittest import mock

import pytest
from django.contrib import admin
from django.urls import reverse

from auditoria.consultas import registros_visiveis
from auditoria.models import Acao, RegistroDeAuditoria
from auditoria.registro import registrar
from cadastros.ficticios import USUARIOS_DE_TESTE

pytestmark = pytest.mark.django_db

QUEM_LE = {"admin.ti", "direcao.piloto", "direcao.u2"}
QUEM_NAO_LE = sorted({usuario[0] for usuario in USUARIOS_DE_TESTE} - QUEM_LE)


def _registros_de_exemplo(ficticios):
    """Um registro de cada unidade e um sem unidade, cada um com uma marca no detalhe."""
    return {
        "piloto": registrar(Acao.ALTERACAO, objeto=ficticios.piloto, detalhe="marca-da-piloto"),
        "u2": registrar(Acao.ALTERACAO, objeto=ficticios.unidade_2, detalhe="marca-da-u2"),
        "sem": registrar(Acao.ENTRADA_RECUSADA, detalhe="marca-sem-unidade"),
    }


def _abrir(client, **filtros):
    return client.get(reverse("auditoria:lista"), filtros)


# Quem vê o quê ---------------------------------------------------------------------------


def test_administrador_ve_todas_as_unidades_e_os_registros_sem_unidade(client, entrar_como, ficticios):
    _registros_de_exemplo(ficticios)
    entrar_como("admin.ti")
    resposta = _abrir(client)
    html = resposta.content.decode()
    assert resposta.status_code == 200
    for marca in ["marca-da-piloto", "marca-da-u2", "marca-sem-unidade"]:
        assert marca in html
    assert "Registros de todas as unidades." in html


@pytest.mark.parametrize(
    ("identificacao", "a_sua", "a_outra"),
    [
        ("direcao.piloto", "marca-da-piloto", "marca-da-u2"),
        ("direcao.u2", "marca-da-u2", "marca-da-piloto"),
    ],
)
def test_direcao_ve_so_a_sua_unidade(client, entrar_como, ficticios, identificacao, a_sua, a_outra):
    _registros_de_exemplo(ficticios)
    diretor = entrar_como(identificacao)
    html = _abrir(client).content.decode()
    assert a_sua in html
    assert a_outra not in html
    assert "marca-sem-unidade" not in html
    assert f"Registros da {diretor.unidade.nome}." in html


@pytest.mark.parametrize("identificacao", QUEM_NAO_LE)
def test_outros_perfis_nao_abrem_a_auditoria(client, entrar_como, identificacao):
    usuario = entrar_como(identificacao)
    resposta = _abrir(client)
    assert resposta.status_code == 403
    assert "Sem permissão" in resposta.content.decode()

    [negado] = RegistroDeAuditoria.objects.filter(acao=Acao.ACESSO_NEGADO)
    assert negado.usuario == usuario
    assert negado.objeto_descricao == "/auditoria/"


def test_sem_login_manda_para_a_tela_de_entrar(client, ficticios):
    resposta = _abrir(client)
    assert resposta.status_code == 302
    assert resposta.url == "/entrar/?next=/auditoria/"


def test_registros_visiveis_para_cada_usuario_de_teste(ficticios):
    exemplos = _registros_de_exemplo(ficticios)
    esperado = {
        "admin.ti": {"piloto", "u2", "sem"},
        "direcao.piloto": {"piloto"},
        "direcao.u2": {"u2"},
    }
    for identificacao, usuario in ficticios.usuarios.items():
        visiveis = set(registros_visiveis(usuario).values_list("pk", flat=True))
        chaves = esperado.get(identificacao, set())
        assert visiveis == {exemplos[chave].pk for chave in chaves}, identificacao


def test_direcao_desativada_nao_ve_nada(ficticios):
    _registros_de_exemplo(ficticios)
    diretor = ficticios.usuarios["direcao.piloto"]
    diretor.is_active = False
    assert not registros_visiveis(diretor).exists()


# Só leitura ------------------------------------------------------------------------------


def test_a_tela_so_mostra_nao_aceita_envio(client, entrar_como, ficticios):
    _registros_de_exemplo(ficticios)
    entrar_como("admin.ti")
    assert client.post(reverse("auditoria:lista"), {"acao": "entrada"}).status_code == 405
    assert RegistroDeAuditoria.objects.filter(detalhe__startswith="marca-").count() == 3


def test_auditoria_nao_aparece_na_area_de_administracao():
    assert RegistroDeAuditoria not in admin.site._registry


# Como os registros aparecem -------------------------------------------------------------


def _registrar_em(quando, **dados):
    with mock.patch("django.utils.timezone.now", return_value=quando):
        return registrar(**dados)


def test_data_e_hora_aparecem_no_horario_de_brasilia(client, entrar_como, ficticios):
    _registrar_em(datetime(2027, 1, 15, 13, 5, 9, tzinfo=fuso.utc), acao=Acao.ENTRADA_RECUSADA)
    entrar_como("admin.ti")
    assert "15/01/2027 10:05:09" in _abrir(client).content.decode()


def test_quem_ainda_nao_tinha_entrado_aparece_como_nao_identificado(client, entrar_como, ficticios):
    registrar(Acao.ENTRADA_RECUSADA, detalhe="Senha errada (1 de 5).")
    entrar_como("admin.ti")
    assert "Não identificado (ainda não tinha entrado)" in _abrir(client).content.decode()


def test_mostra_quem_o_perfil_o_objeto_o_ip_e_a_unidade(client, entrar_como, ficticios):
    administrador = entrar_como("admin.ti")
    registrar(Acao.ALTERACAO, usuario=administrador, objeto=ficticios.usuarios["agente.u2"])
    html = _abrir(client, acao="alteracao").content.decode()
    assert "Alteração" in html
    assert f"{administrador.nome} (admin.ti), Administrador (TI)" in html
    assert "Usuário: agente.u2" in html
    assert "Unidade Fictícia 2" in html


# Filtros e páginas -----------------------------------------------------------------------


def test_filtro_por_acao(client, entrar_como, ficticios):
    _registros_de_exemplo(ficticios)
    entrar_como("admin.ti")
    html = _abrir(client, acao="entrada_recusada").content.decode()
    assert "marca-sem-unidade" in html
    assert "marca-da-piloto" not in html


def test_filtro_por_data_usa_o_dia_de_brasilia(client, entrar_como, ficticios):
    # 02:30 de 16/01 no relógio do mundo (UTC) ainda é 23:30 de 15/01 em Brasília.
    _registrar_em(datetime(2027, 1, 16, 2, 30, tzinfo=fuso.utc), acao=Acao.ENTRADA, detalhe="noite-do-dia-15")
    _registrar_em(datetime(2027, 1, 16, 3, 30, tzinfo=fuso.utc), acao=Acao.ENTRADA, detalhe="madrugada-do-dia-16")
    _registrar_em(datetime(2027, 1, 14, 12, 0, tzinfo=fuso.utc), acao=Acao.ENTRADA, detalhe="dia-14")
    entrar_como("admin.ti")

    so_o_dia_15 = _abrir(client, de="2027-01-15", ate="2027-01-15").content.decode()
    assert "noite-do-dia-15" in so_o_dia_15
    assert "madrugada-do-dia-16" not in so_o_dia_15
    assert "dia-14" not in so_o_dia_15

    a_partir_do_dia_16 = _abrir(client, de="2027-01-16").content.decode()
    assert "madrugada-do-dia-16" in a_partir_do_dia_16
    assert "noite-do-dia-15" not in a_partir_do_dia_16


def test_filtro_aceita_a_data_digitada_em_dd_mm_aaaa(client, entrar_como, ficticios):
    """Em navegadores sem calendário, a pessoa digita a data como dd/mm/aaaa."""
    _registrar_em(datetime(2027, 1, 15, 15, 0, tzinfo=fuso.utc), acao=Acao.ENTRADA, detalhe="dia-15")
    _registrar_em(datetime(2027, 1, 14, 15, 0, tzinfo=fuso.utc), acao=Acao.ENTRADA, detalhe="dia-14")
    entrar_como("admin.ti")
    html = _abrir(client, de="15/01/2027", ate="15/01/2027").content.decode()
    assert "dia-15" in html
    assert "dia-14" not in html


def test_datas_invertidas_mostram_erro(client, entrar_como, ficticios):
    _registros_de_exemplo(ficticios)
    entrar_como("admin.ti")
    html = _abrir(client, de="2027-01-20", ate="2027-01-10").content.decode()
    assert "A data inicial não pode ser depois da data final." in html
    assert "marca-da-piloto" not in html


def test_lista_vem_em_paginas_de_50_do_mais_novo_para_o_mais_antigo(client, entrar_como, ficticios):
    inicio = datetime(2027, 1, 15, 13, 0, tzinfo=fuso.utc)
    for numero in range(1, 52):
        _registrar_em(inicio + timedelta(minutes=numero), acao=Acao.ENTRADA_RECUSADA, detalhe=f"tentativa-{numero:02d}")
    entrar_como("admin.ti")

    primeira = _abrir(client, acao="entrada_recusada").content.decode()
    assert "51 registros encontrados." in primeira
    assert primeira.index("tentativa-51") < primeira.index("tentativa-50")
    assert "tentativa-01" not in primeira
    assert "Página 1 de 2" in primeira
    # O link da página seguinte mantém o filtro escolhido.
    assert "?acao=entrada_recusada&amp;pagina=2" in primeira

    segunda = _abrir(client, acao="entrada_recusada", pagina=2).content.decode()
    assert "tentativa-01" in segunda
    assert "tentativa-02" not in segunda


# Botão na página inicial ----------------------------------------------------------------


def test_so_administrador_e_direcao_veem_o_botao_da_auditoria(client, ficticios):
    for identificacao, usuario in ficticios.usuarios.items():
        client.force_login(usuario)
        html = client.get(reverse("inicio")).content.decode()
        assert ("Ver a auditoria" in html) == (identificacao in QUEM_LE), identificacao
