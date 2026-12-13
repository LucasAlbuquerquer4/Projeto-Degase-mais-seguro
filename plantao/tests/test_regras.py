"""Testes das regras de cálculo do plantão (funções puras)."""

from datetime import UTC, datetime, timedelta

import pytest

from cadastros.models import descrever_escala
from plantao.ficticios import inicio_do_plantao_de_hoje
from plantao.regras import hora_prevista_da_passagem

from .conftest import BRASILIA


@pytest.mark.parametrize(
    ("horas", "esperado"),
    [
        (24, datetime(2027, 1, 16, 7, 0, tzinfo=BRASILIA)),
        (12, datetime(2027, 1, 15, 19, 0, tzinfo=BRASILIA)),
        (1, datetime(2027, 1, 15, 8, 0, tzinfo=BRASILIA)),
        (48, datetime(2027, 1, 17, 7, 0, tzinfo=BRASILIA)),
    ],
)
def test_passagem_prevista_e_a_assuncao_mais_a_duracao(horas, esperado):
    assuncao = datetime(2027, 1, 15, 7, 0, tzinfo=BRASILIA)
    assert hora_prevista_da_passagem(assuncao, horas) == esperado


def test_passagem_prevista_atravessa_a_meia_noite_e_o_fim_do_ano():
    assuncao = datetime(2027, 12, 31, 19, 30, tzinfo=BRASILIA)
    assert hora_prevista_da_passagem(assuncao, 12) == datetime(2028, 1, 1, 7, 30, tzinfo=BRASILIA)


def test_passagem_prevista_conta_horas_de_verdade():
    assuncao = datetime(2027, 3, 10, 7, 0, tzinfo=BRASILIA)
    assert hora_prevista_da_passagem(assuncao, 24) - assuncao == timedelta(hours=24)


@pytest.mark.parametrize(
    ("horas", "regime", "esperado"),
    [
        (24, "24x72", "24 horas (regime 24x72)"),
        (12, "12x36", "12 horas (regime 12x36)"),
        (24, "", "24 horas"),
        (24, "   ", "24 horas"),
        (1, "", "1 hora"),
    ],
)
def test_escala_em_palavras(horas, regime, esperado):
    assert descrever_escala(horas, regime) == esperado


def test_plantao_ficticio_comeca_hoje_as_7h():
    agora = datetime(2027, 1, 15, 10, 0, tzinfo=BRASILIA)
    assert inicio_do_plantao_de_hoje(agora) == datetime(2027, 1, 15, 7, 0, tzinfo=BRASILIA)


def test_plantao_ficticio_antes_das_7h_comeca_agora_e_nunca_no_futuro():
    agora = datetime(2027, 1, 15, 2, 30, tzinfo=BRASILIA)
    assert inicio_do_plantao_de_hoje(agora) == agora


def test_plantao_ficticio_usa_o_dia_de_brasilia_e_nao_o_de_utc():
    # 01h30 em UTC do dia 16 ainda é 22h30 do dia 15 em Brasília.
    agora = datetime(2027, 1, 16, 1, 30, tzinfo=UTC)
    assert inicio_do_plantao_de_hoje(agora) == datetime(2027, 1, 15, 7, 0, tzinfo=BRASILIA)
