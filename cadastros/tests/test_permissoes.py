"""
Testes da trava de permissão (regra 6 do CLAUDE.md e seção 2 do requisitos.md).

Usam os usuários de teste da seção 13.1.
"""

import pytest
from django.urls import reverse

from cadastros.models import Ala, Camera
from cadastros.perfis import PERFIS_SEM_UNIDADE, Perfil
from cadastros.permissoes import (
    filtrar_por_unidade,
    perfis_permitidos,
    pode_ver_unidade,
    unidades_visiveis,
)

pytestmark = pytest.mark.django_db

USUARIOS_DA_PILOTO = ["agente.piloto", "coordenador.piloto", "tecnica.piloto", "direcao.piloto"]
USUARIOS_DA_UNIDADE_2 = ["agente.u2", "coordenador.u2", "direcao.u2"]
USUARIOS_SEM_UNIDADE = ["central.dimon", "coosint", "estatistica", "admin.ti"]


# Que unidades cada um vê -----------------------------------------------------


@pytest.mark.parametrize("identificacao", USUARIOS_DA_PILOTO)
def test_perfis_da_piloto_so_veem_a_piloto(ficticios, identificacao):
    usuario = ficticios.usuarios[identificacao]
    assert list(unidades_visiveis(usuario)) == [ficticios.piloto]
    assert pode_ver_unidade(usuario, ficticios.piloto.pk)
    assert not pode_ver_unidade(usuario, ficticios.unidade_2.pk)


@pytest.mark.parametrize("identificacao", USUARIOS_DA_UNIDADE_2)
def test_perfis_da_unidade_2_nao_veem_nada_da_piloto(ficticios, identificacao):
    usuario = ficticios.usuarios[identificacao]
    assert list(unidades_visiveis(usuario)) == [ficticios.unidade_2]
    assert not pode_ver_unidade(usuario, ficticios.piloto.pk)
    alas = filtrar_por_unidade(usuario, Ala.objects.all())
    assert {ala.unidade for ala in alas} == {ficticios.unidade_2}
    assert not filtrar_por_unidade(usuario, Camera.objects.all()).exists()


@pytest.mark.parametrize("identificacao", USUARIOS_SEM_UNIDADE)
def test_perfis_sem_unidade_alcancam_todas_as_unidades(ficticios, identificacao):
    usuario = ficticios.usuarios[identificacao]
    assert set(unidades_visiveis(usuario)) == {ficticios.piloto, ficticios.unidade_2}
    assert filtrar_por_unidade(usuario, Ala.objects.all()).count() == 4


def test_filtro_chega_a_unidade_por_outro_caminho(ficticios):
    from cadastros.models import Alojamento

    coordenador_u2 = ficticios.usuarios["coordenador.u2"]
    alojamentos = filtrar_por_unidade(coordenador_u2, Alojamento.objects.all(), "ala__unidade")
    assert sorted(a.identificacao for a in alojamentos) == ["A1", "A2"]
    assert all(a.ala.unidade == ficticios.unidade_2 for a in alojamentos)


def test_usuario_desativado_nao_ve_unidade_nenhuma(ficticios):
    usuario = ficticios.usuarios["coosint"]
    usuario.is_active = False
    assert not unidades_visiveis(usuario).exists()
    assert not pode_ver_unidade(usuario, ficticios.piloto.pk)


def test_perfis_sem_unidade_sao_os_quatro_da_secao_2():
    assert PERFIS_SEM_UNIDADE == {
        Perfil.OPERADOR_CENTRAL,
        Perfil.COOSINT,
        Perfil.ESTATISTICA,
        Perfil.ADMINISTRADOR,
    }


# A trava nas telas -----------------------------------------------------------

PERFIS_PERMITIDOS_NA_TELA_DE_TESTE = ["coordenador.piloto", "direcao.piloto", "coordenador.u2"]
OUTROS_PERFIS = ["agente.piloto", "central.dimon", "tecnica.piloto", "coosint", "estatistica", "admin.ti"]


@pytest.mark.urls("cadastros.tests.urls_de_teste")
@pytest.mark.parametrize("identificacao", PERFIS_PERMITIDOS_NA_TELA_DE_TESTE)
def test_tela_abre_para_os_perfis_permitidos(client, entrar_como, identificacao):
    entrar_como(identificacao)
    resposta = client.get(reverse("teste_restrita"))
    assert resposta.status_code == 200


@pytest.mark.urls("cadastros.tests.urls_de_teste")
@pytest.mark.parametrize("identificacao", OUTROS_PERFIS)
def test_tela_recusa_os_outros_perfis(client, entrar_como, identificacao):
    entrar_como(identificacao)
    resposta = client.get(reverse("teste_restrita"))
    assert resposta.status_code == 403
    assert "Sem permissão" in resposta.content.decode()


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_tela_sem_login_manda_para_entrar(client, ficticios):
    resposta = client.get(reverse("teste_restrita"))
    assert resposta.status_code == 302
    assert resposta.url.startswith(reverse("entrar"))


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_usuario_desativado_perde_o_acesso(client, entrar_como):
    usuario = entrar_como("coordenador.piloto")
    usuario.is_active = False
    usuario.save()
    resposta = client.get(reverse("teste_restrita"))
    assert resposta.status_code != 200


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_coordenador_da_unidade_2_nao_ve_a_unidade_piloto(client, entrar_como, ficticios):
    entrar_como("coordenador.u2")
    resposta = client.get(reverse("teste_unidade", args=[ficticios.piloto.pk]))
    assert resposta.status_code == 404
    assert "Unidade Piloto" not in resposta.content.decode()

    resposta = client.get(reverse("teste_unidade", args=[ficticios.unidade_2.pk]))
    assert resposta.status_code == 200


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_central_ve_qualquer_unidade(client, entrar_como, ficticios):
    entrar_como("central.dimon")
    for unidade in (ficticios.piloto, ficticios.unidade_2):
        resposta = client.get(reverse("teste_unidade", args=[unidade.pk]))
        assert resposta.status_code == 200


def test_trava_exige_ao_menos_um_perfil():
    with pytest.raises(ValueError):
        perfis_permitidos()


def test_trava_recusa_perfil_inventado():
    with pytest.raises(ValueError):
        perfis_permitidos("periculosidade")
