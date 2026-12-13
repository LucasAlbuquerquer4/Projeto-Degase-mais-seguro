"""
As ações do plantão conferem as regras de novo, mesmo chamadas fora das
telas (regra 6 do CLAUDE.md): nenhum outro caminho passa por cima delas.
"""

import pytest
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory

from plantao import acoes
from plantao.models import CienciaDaDirecao, Inconsistencia, Plantao

pytestmark = pytest.mark.django_db


def _pedido(usuario):
    request = RequestFactory().post("/")
    request.user = usuario
    return request


DADOS = {"efetivo_previsto": 8, "efetivo_presente": 8, "li_o_livro": True}


@pytest.mark.parametrize(
    "identificacao", ["agente.u2", "direcao.u2", "tecnica.piloto", "central.dimon", "admin.ti"]
)
def test_so_coordenador_abre_plantao(ficticios, identificacao):
    with pytest.raises(PermissionDenied):
        acoes.abrir_plantao(_pedido(ficticios.usuarios[identificacao]), **DADOS)
    assert not Plantao.objects.exists()


def test_coordenador_desativado_nao_abre_plantao(ficticios):
    coordenador = ficticios.usuarios["coordenador.u2"]
    coordenador.is_active = False
    with pytest.raises(PermissionDenied):
        acoes.abrir_plantao(_pedido(coordenador), **DADOS)


def test_abrir_sem_marcar_a_leitura_do_livro_e_recusado(ficticios):
    with pytest.raises(acoes.AcaoRecusada, match="marque que leu o Livro"):
        acoes.abrir_plantao(_pedido(ficticios.usuarios["coordenador.u2"]), **{**DADOS, "li_o_livro": False})
    assert not Plantao.objects.exists()


def test_unidade_desativada_nao_abre_plantao(ficticios):
    unidade = ficticios.unidade_2
    unidade.ativa = False
    unidade.save()
    with pytest.raises(acoes.AcaoRecusada, match="desativada"):
        acoes.abrir_plantao(_pedido(ficticios.usuarios["coordenador.u2"]), **DADOS)
    assert not Plantao.objects.exists()


def test_segundo_plantao_aberto_e_recusado(ficticios, plantao_de_hoje):
    with pytest.raises(acoes.PlantaoJaAberto):
        acoes.abrir_plantao(_pedido(ficticios.usuarios["coordenador.piloto"]), **DADOS)


def test_efetivo_fora_do_limite_e_recusado_e_nada_fica_gravado(ficticios):
    from django.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        acoes.abrir_plantao(
            _pedido(ficticios.usuarios["coordenador.u2"]), **{**DADOS, "efetivo_previsto": 0}
        )
    assert not Plantao.objects.exists()


@pytest.mark.parametrize("identificacao", ["agente.piloto", "direcao.piloto", "coordenador.u2"])
def test_so_o_coordenador_do_plantao_registra_inconsistencia(ficticios, plantao_de_hoje, identificacao):
    with pytest.raises(PermissionDenied):
        acoes.registrar_inconsistencia(_pedido(ficticios.usuarios[identificacao]), plantao_de_hoje, "Texto.")
    assert not Inconsistencia.objects.exists()


def test_coordenador_que_mudou_de_unidade_nao_registra_mais(ficticios, plantao_de_hoje):
    coordenador = ficticios.usuarios["coordenador.piloto"]
    coordenador.unidade = ficticios.unidade_2
    with pytest.raises(PermissionDenied):
        acoes.registrar_inconsistencia(_pedido(coordenador), plantao_de_hoje, "Texto.")


def test_inconsistencia_vazia_e_recusada(ficticios, plantao_de_hoje):
    with pytest.raises(acoes.AcaoRecusada):
        acoes.registrar_inconsistencia(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, "  ")


@pytest.mark.parametrize("identificacao", ["agente.piloto", "coordenador.piloto", "tecnica.piloto", "direcao.u2"])
def test_so_a_direcao_da_unidade_da_ciencia(ficticios, plantao_de_hoje, identificacao):
    inconsistencia = Inconsistencia.objects.create(
        plantao=plantao_de_hoje, texto="Texto.", registrada_por=plantao_de_hoje.coordenador
    )
    with pytest.raises(PermissionDenied):
        acoes.dar_ciencia(_pedido(ficticios.usuarios[identificacao]), inconsistencia)
    assert not CienciaDaDirecao.objects.exists()
