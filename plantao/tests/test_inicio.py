"""O quadro do plantão na página inicial (seção 4.1)."""

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

PERFIS_QUE_VEEM_O_QUADRO = ["agente.piloto", "coordenador.piloto", "direcao.piloto"]
PERFIS_SEM_O_QUADRO = ["tecnica.piloto", "central.dimon", "coosint", "estatistica", "admin.ti"]


def _inicio(client):
    return client.get(reverse("inicio")).content.decode()


@pytest.mark.parametrize("identificacao", PERFIS_QUE_VEEM_O_QUADRO)
def test_plantao_aberto_aparece_para_agente_coordenador_e_direcao(
    client, entrar_como, plantao_de_hoje, identificacao
):
    entrar_como(identificacao)
    html = _inicio(client)
    assert "Plantão aberto desde 15/01/2027 às 07:00, com o coordenador Coordenador Fictício da Unidade Piloto." in html
    assert "Passagem prevista para 16/01/2027 às 07:00." in html
    assert f'href="{plantao_de_hoje.get_absolute_url()}"' in html
    assert "Abrir plantão" not in html


@pytest.mark.parametrize("identificacao", PERFIS_SEM_O_QUADRO)
def test_equipe_tecnica_e_perfis_sem_unidade_nao_veem_o_quadro(client, entrar_como, plantao_de_hoje, identificacao):
    entrar_como(identificacao)
    html = _inicio(client)
    assert "Plantão aberto desde" not in html
    assert "Nenhum plantão aberto" not in html
    assert plantao_de_hoje.get_absolute_url() not in html


def test_coordenador_sem_plantao_aberto_ve_o_botao_de_abrir(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.u2")
    html = _inicio(client)
    assert "Nenhum plantão aberto nesta unidade." in html
    assert f'href="{reverse("plantao:abrir")}"' in html
    assert plantao_de_hoje.get_absolute_url() not in html


@pytest.mark.parametrize("identificacao", ["agente.u2", "direcao.u2"])
def test_agente_e_direcao_sem_plantao_aberto_nao_veem_o_botao_de_abrir(
    client, entrar_como, plantao_de_hoje, identificacao
):
    entrar_como(identificacao)
    html = _inicio(client)
    assert "Nenhum plantão aberto nesta unidade." in html
    assert reverse("plantao:abrir") not in html
