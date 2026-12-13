"""Testes das telas: entrar, página inicial, sair e a trava de login em todas as telas."""

import pytest
from django.urls import URLResolver, get_resolver, reverse

pytestmark = pytest.mark.django_db

SENHA = "Plantao-Seguro-2027"

# As únicas telas que abrem sem login. Qualquer tela nova fora desta
# lista precisa exigir login, senão o teste abaixo falha.
TELAS_PUBLICAS = {"entrar", "admin:login"}


@pytest.fixture
def servidor(django_user_model):
    return django_user_model.objects.create_user(
        username="servidor.ficticio",
        password=SENHA,
        first_name="Servidor",
        last_name="Fictício",
    )


def _todas_as_telas(resolver=None, prefixo=None):
    resolver = resolver or get_resolver()
    for padrao in resolver.url_patterns:
        if isinstance(padrao, URLResolver):
            novo_prefixo = ":".join(p for p in [prefixo, padrao.namespace] if p) or None
            yield from _todas_as_telas(padrao, novo_prefixo)
        else:
            nome = padrao.name or str(padrao.pattern)
            yield ":".join(p for p in [prefixo, nome] if p), padrao.callback


def test_toda_tela_exige_login_menos_a_de_entrar():
    telas_abertas = {
        nome
        for nome, tela in _todas_as_telas()
        if getattr(tela, "login_required", True) is False
    }
    assert telas_abertas == TELAS_PUBLICAS


def test_pagina_inicial_sem_login_manda_para_entrar(client):
    resposta = client.get(reverse("inicio"))
    assert resposta.status_code == 302
    assert resposta.url == "/entrar/?next=/"


def test_tela_de_entrar_em_portugues(client):
    resposta = client.get(reverse("entrar"))
    html = resposta.content.decode()
    assert resposta.status_code == 200
    assert '<html lang="pt-BR">' in html
    assert "Profetas do Plantão" in html
    assert "Usuário" in html
    assert "Senha" in html


def test_senha_errada_mostra_erro_e_nao_entra(client, servidor):
    resposta = client.post(reverse("entrar"), {"username": "servidor.ficticio", "password": "errada"})
    assert resposta.status_code == 200
    assert "corretos" in resposta.content.decode()
    assert client.get(reverse("inicio")).status_code == 302


def test_entrar_e_ver_a_pagina_inicial(client, servidor):
    resposta = client.post(reverse("entrar"), {"username": "servidor.ficticio", "password": SENHA})
    assert resposta.status_code == 302
    assert resposta.url == reverse("inicio")

    html = client.get(reverse("inicio")).content.decode()
    assert "Olá, Servidor Fictício." in html
    assert "horário de Brasília" in html


def test_sair_encerra_a_sessao(client, servidor):
    client.force_login(servidor)
    resposta = client.post(reverse("sair"))
    assert resposta.status_code == 302
    assert resposta.url == reverse("entrar")
    assert client.get(reverse("inicio")).status_code == 302


def test_faixa_de_dados_ficticios_aparece_fora_da_producao(client, settings):
    aviso = "use só dados fictícios"
    assert aviso in client.get(reverse("entrar")).content.decode()

    settings.AMBIENTE = "producao"
    assert aviso not in client.get(reverse("entrar")).content.decode()
