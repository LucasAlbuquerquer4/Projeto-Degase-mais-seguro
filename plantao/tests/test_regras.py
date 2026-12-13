"""Testes das regras de cálculo do plantão (funções puras)."""

from datetime import UTC, datetime, timedelta

import pytest

from cadastros.models import descrever_escala
from plantao import regras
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


# Passagem (seção 4.2 e docs/decisoes.md) -------------------------------------------


@pytest.mark.parametrize(
    ("tem_passo", "recebida", "bloqueada"),
    [(False, False, False), (True, False, True), (False, True, True), (True, True, True)],
)
def test_passagem_fica_bloqueada_no_passo_ou_no_recebo(tem_passo, recebida, bloqueada):
    assert regras.passagem_bloqueada(tem_passo=tem_passo, recebida=recebida) is bloqueada


@pytest.mark.parametrize(
    ("tem_passo", "recebida", "atrasado", "esperado"),
    [
        (False, False, False, "Em preenchimento"),
        (True, False, False, "Passada, aguardando o recebo"),
        (True, True, False, "Passada e recebida"),
        (False, True, False, "Recebida sem o passo"),
        (False, True, True, "Recebida sem o passo; o passo foi registrado depois, com atraso"),
    ],
)
def test_situacao_da_passagem_em_palavras(tem_passo, recebida, atrasado, esperado):
    assert (
        regras.situacao_da_passagem(tem_passo=tem_passo, recebida=recebida, tem_passo_atrasado=atrasado)
        == esperado
    )


def test_passo_so_e_liberado_com_a_conferencia_de_adolescentes():
    assert regras.o_que_falta_para_o_passo(conferencia_de_adolescentes_feita=True) == []
    assert regras.o_que_falta_para_o_passo(conferencia_de_adolescentes_feita=False) == [
        "Fazer a conferência de adolescentes (tópico 17)."
    ]


def test_efetivo_vem_da_conferencia_anterior_e_sem_ela_do_efetivo_anterior():
    conferencia, efetivo = object(), object()
    assert regras.origem_do_efetivo(conferencia, efetivo) is conferencia
    assert regras.origem_do_efetivo(None, efetivo) is efetivo
    assert regras.origem_do_efetivo(None, None) is None


def test_confere_matinal_vem_do_noturno_anterior_e_sem_ele_do_matinal_anterior():
    noturno, matinal = object(), object()
    assert regras.origem_do_confere_matinal(noturno, matinal) is noturno
    assert regras.origem_do_confere_matinal(None, matinal) is matinal
    assert regras.origem_do_confere_matinal(None, None) is None


def test_somar_por_ala_mantem_a_ordem_das_alas():
    contagens = [("Ala B", 4), ("Ala A", 3), ("Ala B", 3), ("Ala A", 0), ("Ala C", 2)]
    assert regras.somar_por_ala(contagens) == [("Ala B", 7), ("Ala A", 3), ("Ala C", 2)]
    assert regras.somar_por_ala([]) == []
