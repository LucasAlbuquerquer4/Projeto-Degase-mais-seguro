"""Testes das telas gerais: entrar, início, sair e a trava em todas as telas."""

import pytest
from django.urls import URLResolver, get_resolver, reverse

from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO, USUARIOS_DE_TESTE
from cadastros.perfis import Perfil

pytestmark = pytest.mark.django_db

# Telas que abrem sem login: só a de entrar. A "admin:login" não mostra
# nada: só manda para a tela de entrar ou recusa (cadastros/admin_site.py).
TELAS_PUBLICAS = {"entrar", "admin:login"}


def _todas_as_telas(resolver=None, prefixo=None):
    resolver = resolver or get_resolver()
    for padrao in resolver.url_patterns:
        if isinstance(padrao, URLResolver):
            novo_prefixo = ":".join(p for p in [prefixo, padrao.namespace] if p) or None
            yield from _todas_as_telas(padrao, novo_prefixo)
        else:
            nome = padrao.name or str(padrao.pattern)
            yield ":".join(p for p in [prefixo, nome] if p), padrao.callback


def test_so_a_tela_de_entrar_abre_sem_login():
    telas_abertas = {
        nome
        for nome, tela in _todas_as_telas()
        if getattr(tela, "login_required", True) is False
    }
    assert telas_abertas == TELAS_PUBLICAS


def test_toda_tela_do_sistema_declara_os_perfis_permitidos():
    """Regra 6: tela sem trava de perfil não passa. A administração tem trava própria."""
    sem_trava = [
        nome
        for nome, tela in _todas_as_telas()
        if not nome.startswith("admin:")
        and nome not in TELAS_PUBLICAS
        and not getattr(tela, "perfis_permitidos", None)
    ]
    assert sem_trava == []


def test_pagina_inicial_sem_login_manda_para_entrar(client):
    resposta = client.get(reverse("inicio"))
    assert resposta.status_code == 302
    assert resposta.url == "/entrar/?next=/"


def test_tela_de_entrar_pede_identificacao_funcional(client):
    resposta = client.get(reverse("entrar"))
    html = resposta.content.decode()
    assert resposta.status_code == 200
    assert '<html lang="pt-BR">' in html
    assert "Profetas do Plantão" in html
    assert "Identificação funcional" in html
    assert "Senha" in html


def test_senha_errada_mostra_erro_e_nao_entra(client, ficticios):
    resposta = client.post(
        reverse("entrar"), {"username": "coordenador.piloto", "password": "errada"}
    )
    assert resposta.status_code == 200
    assert "Identificação funcional ou senha incorreta" in resposta.content.decode()
    assert client.get(reverse("inicio")).status_code == 302


def test_usuario_desativado_nao_entra(client, ficticios):
    usuario = ficticios.usuarios["coordenador.piloto"]
    usuario.is_active = False
    usuario.save()
    resposta = client.post(
        reverse("entrar"),
        {"username": "coordenador.piloto", "password": SENHA_DE_DESENVOLVIMENTO},
    )
    assert resposta.status_code == 200
    assert client.get(reverse("inicio")).status_code == 302


@pytest.mark.parametrize("identificacao", [usuario[0] for usuario in USUARIOS_DE_TESTE])
def test_cada_usuario_de_teste_entra_e_ve_o_seu_perfil(client, ficticios, identificacao):
    usuario = ficticios.usuarios[identificacao]
    resposta = client.post(
        reverse("entrar"), {"username": identificacao, "password": SENHA_DE_DESENVOLVIMENTO}
    )
    assert resposta.status_code == 302
    assert resposta.url == reverse("inicio")

    html = client.get(reverse("inicio")).content.decode()
    assert f"Olá, {usuario.nome}." in html
    assert usuario.get_perfil_display() in html
    if usuario.unidade:
        assert usuario.unidade.nome in html
    else:
        assert "Todas as unidades" in html


def test_inicio_mostra_a_unidade_e_a_fase(client, entrar_como):
    entrar_como("coordenador.u2")
    html = client.get(reverse("inicio")).content.decode()
    assert "Unidade Fictícia 2" in html
    assert "Fase 2" in html
    assert "Unidade Piloto" not in html


def test_so_o_administrador_ve_o_botao_da_administracao(client, entrar_como, ficticios):
    for identificacao, usuario in ficticios.usuarios.items():
        client.force_login(usuario)
        html = client.get(reverse("inicio")).content.decode()
        tem_botao = "Abrir a área de administração" in html
        assert tem_botao == (usuario.perfil == Perfil.ADMINISTRADOR), identificacao


def test_sair_encerra_a_sessao(client, entrar_como):
    entrar_como("agente.piloto")
    resposta = client.post(reverse("sair"))
    assert resposta.status_code == 302
    assert resposta.url == reverse("entrar")
    assert client.get(reverse("inicio")).status_code == 302


def test_faixa_de_dados_ficticios_aparece_fora_da_producao(client, settings):
    aviso = "use só dados fictícios"
    assert aviso in client.get(reverse("entrar")).content.decode()

    settings.AMBIENTE = "producao"
    assert aviso not in client.get(reverse("entrar")).content.decode()


def test_toda_tela_herda_a_pagina_base_em_portugues_do_brasil():
    """Toda tela do sistema herda o base.html, que declara lang="pt-BR"."""
    from django.conf import settings

    pasta = settings.BASE_DIR / "templates"
    base = (pasta / "base.html").read_text(encoding="utf-8")
    assert '<html lang="pt-BR">' in base
    sem_base = [
        str(arquivo.relative_to(pasta))
        for arquivo in pasta.rglob("*.html")
        if arquivo.name != "base.html"
        and arquivo.parent.name != "includes"
        and '{% extends "base.html" %}' not in arquivo.read_text(encoding="utf-8")
    ]
    assert sem_base == []


def test_area_de_administracao_tambem_esta_em_portugues(client, entrar_como):
    entrar_como("admin.ti")
    html = client.get(reverse("admin:index")).content.decode()
    assert '<html lang="pt-br"' in html
    assert "Alterar senha" in html
