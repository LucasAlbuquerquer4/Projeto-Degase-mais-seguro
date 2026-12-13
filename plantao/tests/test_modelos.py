"""
Testes das regras guardadas no banco (seções 4.1 e 4.2 e regra 3 do CLAUDE.md):

- nada se apaga nem se altera: plantão, inconsistência, ciência e cada
  parte da passagem (versões, contagens, passo e adendos);
- os plantões de uma unidade formam uma corrente: só o primeiro nasce sem
  ter recebido outro, cada plantão é recebido uma vez só e, por isso, só o
  último fica aberto.
"""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from auditoria.models import AlteracaoProibida
from cadastros.models import Unidade
from plantao.models import (
    Adendo,
    CienciaDaDirecao,
    Confere,
    ConferenciaDeAdolescentes,
    ContagemNoAlojamento,
    EfetivoNaAssuncao,
    Inconsistencia,
    MomentoDoConfere,
    Passo,
    PendenciasDaCoordenacao,
    Plantao,
    TipoDeAdendo,
    TipoDeInconsistencia,
)

pytestmark = pytest.mark.django_db


def _novo_plantao(ficticios, unidade=None, **outros):
    unidade = unidade or ficticios.unidade_2
    coordenador = (
        ficticios.usuarios["coordenador.u2"]
        if unidade == ficticios.unidade_2
        else ficticios.usuarios["coordenador2.piloto"]
    )
    dados = {
        "unidade": unidade,
        "coordenador": coordenador,
        "assumido_em": timezone.now(),
        "escala_horas": 24,
        "efetivo_previsto": 8,
        "efetivo_presente": 8,
    }
    dados.update(outros)
    plantao = Plantao(**dados)
    plantao.leu_o_livro_em = plantao.assumido_em
    return plantao


def _inconsistencia(plantao, **outros):
    return Inconsistencia.objects.create(
        plantao=plantao,
        texto="Contagem diferente da passagem anterior.",
        registrada_por=plantao.coordenador,
        **outros,
    )


# Nada se altera nem se apaga ---------------------------------------------------


def _confirmar_que_so_cresce(objeto, campo, valor):
    modelo = type(objeto)
    original = getattr(objeto, campo)
    setattr(objeto, campo, valor)
    with pytest.raises(AlteracaoProibida):
        objeto.save()
    with pytest.raises(AlteracaoProibida):
        objeto.delete()
    with pytest.raises(AlteracaoProibida):
        modelo.objects.filter(pk=objeto.pk).update(**{campo: valor})
    with pytest.raises(AlteracaoProibida):
        modelo.objects.all().delete()
    objeto.refresh_from_db()
    assert getattr(objeto, campo) == original


def test_plantao_nao_pode_ser_alterado_nem_apagado(plantao_de_hoje):
    _confirmar_que_so_cresce(plantao_de_hoje, "efetivo_presente", 12)
    assert plantao_de_hoje.efetivo_presente == 10


def test_inconsistencia_nao_pode_ser_alterada_nem_apagada(plantao_de_hoje):
    _confirmar_que_so_cresce(_inconsistencia(plantao_de_hoje), "texto", "Outro texto.")


def test_ciencia_nao_pode_ser_alterada_nem_apagada(ficticios, plantao_de_hoje):
    ciencia = CienciaDaDirecao.objects.create(
        inconsistencia=_inconsistencia(plantao_de_hoje), usuario=ficticios.usuarios["direcao.piloto"]
    )
    _confirmar_que_so_cresce(ciencia, "usuario", ficticios.usuarios["direcao.u2"])


@pytest.mark.parametrize(
    ("modelo", "campo", "valor"),
    [
        (EfetivoNaAssuncao, "na_unidade", 1),
        (Confere, "em_hospital", 1),
        (ConferenciaDeAdolescentes, "observacao", "Outro texto."),
        (PendenciasDaCoordenacao, "texto", "Outro texto."),
    ],
)
def test_versoes_da_passagem_nao_podem_ser_alteradas_nem_apagadas(plantoes, modelo, campo, valor):
    versao = modelo.objects.filter(plantao=plantoes.anteriores[0]).first()
    _confirmar_que_so_cresce(versao, campo, valor)


def test_contagem_no_alojamento_nao_pode_ser_alterada_nem_apagada(plantoes):
    contagem = ContagemNoAlojamento.objects.filter(confere__plantao=plantoes.anteriores[0]).first()
    _confirmar_que_so_cresce(contagem, "quantidade", 0)


def test_passo_nao_pode_ser_alterado_nem_apagado(ficticios, plantoes):
    _confirmar_que_so_cresce(
        plantoes.anteriores[0].passo, "coordenador", ficticios.usuarios["coordenador.piloto"]
    )


def test_adendo_nao_pode_ser_alterado_nem_apagado(plantoes):
    plantao = plantoes.anteriores[0]
    adendo = Adendo.objects.create(plantao=plantao, autor=plantao.coordenador, texto="Correção.")
    _confirmar_que_so_cresce(adendo, "texto", "Outro texto.")


def test_unidade_com_plantao_nao_pode_ser_apagada_pelo_banco(plantao_de_hoje):
    with pytest.raises(ProtectedError):
        Unidade.objects.filter(pk=plantao_de_hoje.unidade_id).delete()


# A corrente de plantões ----------------------------------------------------------


def test_so_o_ultimo_plantao_da_corrente_fica_aberto(ficticios, plantoes):
    seguintes = plantoes.anteriores[1:] + [plantoes.hoje]
    for anterior, seguinte in zip(plantoes.anteriores, seguintes, strict=True):
        anterior.refresh_from_db()
        assert seguinte.anterior == anterior
        assert anterior.recebimento == seguinte
        assert not anterior.aberto
        assert anterior.passado_em == seguinte.assumido_em
    assert plantoes.hoje.aberto
    assert plantoes.hoje.passado_em is None
    assert list(Plantao.objects.filter(unidade=ficticios.piloto, seguinte__isnull=True)) == [
        plantoes.hoje
    ]


def test_banco_recusa_um_segundo_primeiro_plantao_na_mesma_unidade(ficticios, plantao_de_hoje):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, unidade=ficticios.piloto).save()
    assert Plantao.objects.filter(unidade=ficticios.piloto).count() == 4


def test_validacao_explica_que_o_proximo_plantao_comeca_pelo_recebo(ficticios, plantao_de_hoje):
    with pytest.raises(ValidationError, match="O próximo plantão começa pelo recebo"):
        _novo_plantao(ficticios, unidade=ficticios.piloto).full_clean()


def test_banco_recusa_receber_duas_vezes_o_mesmo_plantao(ficticios, plantao_de_hoje, relogio):
    depois = relogio.agora + timedelta(hours=1)
    _novo_plantao(ficticios, unidade=ficticios.piloto, anterior=plantao_de_hoje, assumido_em=depois).save()
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(
            ficticios, unidade=ficticios.piloto, anterior=plantao_de_hoje, assumido_em=depois
        ).save()


def test_cada_unidade_tem_o_seu_plantao_aberto(ficticios, plantao_de_hoje):
    _novo_plantao(ficticios).save()
    assert Plantao.objects.filter(seguinte__isnull=True).count() == 2


def test_validacao_recusa_receber_plantao_de_outra_unidade(ficticios, plantao_de_hoje, relogio):
    plantao = _novo_plantao(
        ficticios, anterior=plantao_de_hoje, assumido_em=relogio.agora + timedelta(hours=1)
    )
    with pytest.raises(ValidationError, match="mesma unidade"):
        plantao.full_clean()


@pytest.mark.parametrize("minutos", [0, -30])
def test_validacao_recusa_assuncao_antes_do_plantao_recebido(ficticios, plantao_de_hoje, minutos):
    plantao = _novo_plantao(
        ficticios,
        unidade=ficticios.piloto,
        anterior=plantao_de_hoje,
        assumido_em=plantao_de_hoje.assumido_em + timedelta(minutes=minutos),
    )
    with pytest.raises(ValidationError, match="depois da assunção do plantão recebido"):
        plantao.full_clean()


def test_banco_recusa_primeiro_plantao_marcado_como_recebido_sem_passo(ficticios):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, recebido_sem_passo=True).save()


def test_banco_recusa_efetivo_previsto_zero(ficticios):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, efetivo_previsto=0).save()


def test_banco_recusa_escala_fora_do_limite(ficticios):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, escala_horas=49).save()


def test_escala_da_unidade_fica_entre_1_e_48_horas(ficticios):
    unidade = ficticios.unidade_2
    for horas in (0, 49):
        unidade.escala_horas = horas
        with pytest.raises(ValidationError):
            unidade.full_clean()
    unidade.escala_horas = 12
    unidade.full_clean()


def test_banco_recusa_escala_da_unidade_fora_do_limite(ficticios):
    with pytest.raises(IntegrityError), transaction.atomic():
        Unidade.objects.filter(pk=ficticios.unidade_2.pk).update(escala_horas=0)


# Inconsistência e ciência ------------------------------------------------------------


def test_banco_recusa_inconsistencia_sem_texto(plantao_de_hoje):
    with pytest.raises(IntegrityError), transaction.atomic():
        Inconsistencia.objects.create(
            plantao=plantao_de_hoje, texto="", registrada_por=plantao_de_hoje.coordenador
        )


def test_banco_recusa_tipo_de_inconsistencia_desconhecido(plantao_de_hoje):
    with pytest.raises(IntegrityError), transaction.atomic():
        _inconsistencia(plantao_de_hoje, tipo="outro")


def test_banco_recusa_segunda_ciencia_da_mesma_inconsistencia(ficticios, plantao_de_hoje):
    inconsistencia = _inconsistencia(plantao_de_hoje)
    direcao = ficticios.usuarios["direcao.piloto"]
    CienciaDaDirecao.objects.create(inconsistencia=inconsistencia, usuario=direcao)
    with pytest.raises(IntegrityError), transaction.atomic():
        CienciaDaDirecao.objects.create(inconsistencia=inconsistencia, usuario=direcao)


# Partes da passagem ------------------------------------------------------------------


def _versao(modelo, plantao, **campos):
    return modelo.objects.create(plantao=plantao, autor=plantao.coordenador, **campos)


@pytest.mark.parametrize(
    ("modelo", "campos"),
    [
        (EfetivoNaAssuncao, {"na_unidade": 1000, "fora_da_unidade": 0}),
        (EfetivoNaAssuncao, {"na_unidade": 0, "fora_da_unidade": 1000}),
        (Confere, {"momento": "tarde"}),
        (Confere, {"momento": MomentoDoConfere.MATINAL, "em_hospital": 1}),
        (Confere, {"momento": MomentoDoConfere.NOTURNO, "em_hospital": 1000}),
        (
            ConferenciaDeAdolescentes,
            {"na_unidade": 18, "fora_da_unidade": 0, "integridade_conferida": False},
        ),
        (
            ConferenciaDeAdolescentes,
            {"na_unidade": 1000, "fora_da_unidade": 0, "integridade_conferida": True},
        ),
    ],
)
def test_banco_recusa_parte_da_passagem_invalida(plantao_de_hoje, modelo, campos):
    with pytest.raises(IntegrityError), transaction.atomic():
        _versao(modelo, plantao_de_hoje, **campos)


def test_conferencia_sem_integridade_conferida_exige_observacao(plantao_de_hoje):
    conferencia = ConferenciaDeAdolescentes(
        plantao=plantao_de_hoje,
        autor=plantao_de_hoje.coordenador,
        na_unidade=18,
        fora_da_unidade=0,
        integridade_conferida=False,
    )
    with pytest.raises(ValidationError, match="Explique na observação"):
        conferencia.full_clean()
    conferencia.observacao = "Adolescente do alojamento C2 dormindo; conferência às 7h."
    conferencia.full_clean()
    conferencia.save()


def test_noturno_aceita_adolescentes_em_hospital(plantao_de_hoje):
    confere = _versao(Confere, plantao_de_hoje, momento=MomentoDoConfere.NOTURNO, em_hospital=2)
    assert confere.em_hospital == 2


def test_banco_recusa_o_mesmo_alojamento_duas_vezes_no_confere(ficticios, plantao_de_hoje):
    confere = _versao(Confere, plantao_de_hoje, momento=MomentoDoConfere.MATINAL)
    alojamento = ficticios.piloto.alas.first().alojamentos.first()
    dados = {
        "confere": confere,
        "alojamento": alojamento,
        "nome_da_ala": alojamento.ala.nome,
        "identificacao_do_alojamento": alojamento.identificacao,
        "quantidade": 3,
    }
    ContagemNoAlojamento.objects.create(**dados)
    with pytest.raises(IntegrityError), transaction.atomic():
        ContagemNoAlojamento.objects.create(**dados)


def test_banco_recusa_mais_de_99_adolescentes_num_alojamento(ficticios, plantao_de_hoje):
    confere = _versao(Confere, plantao_de_hoje, momento=MomentoDoConfere.MATINAL)
    alojamento = ficticios.piloto.alas.first().alojamentos.first()
    with pytest.raises(IntegrityError), transaction.atomic():
        ContagemNoAlojamento.objects.create(
            confere=confere,
            alojamento=alojamento,
            nome_da_ala=alojamento.ala.nome,
            identificacao_do_alojamento=alojamento.identificacao,
            quantidade=100,
        )


def test_banco_recusa_segundo_passo_no_mesmo_plantao(plantoes):
    plantao = plantoes.anteriores[0]
    with pytest.raises(IntegrityError), transaction.atomic():
        Passo.objects.create(plantao=plantao, coordenador=plantao.coordenador)


def test_banco_recusa_adendo_sem_texto(plantoes):
    plantao = plantoes.anteriores[0]
    with pytest.raises(IntegrityError), transaction.atomic():
        Adendo.objects.create(plantao=plantao, autor=plantao.coordenador, texto="")


def test_banco_recusa_tipo_de_adendo_desconhecido(plantoes):
    plantao = plantoes.anteriores[0]
    with pytest.raises(IntegrityError), transaction.atomic():
        Adendo.objects.create(plantao=plantao, autor=plantao.coordenador, tipo="outro", texto="x")


def test_passo_atrasado_pode_ficar_sem_texto_mas_so_uma_vez(plantoes):
    plantao = plantoes.anteriores[0]
    atrasado = Adendo.objects.create(
        plantao=plantao, autor=plantao.coordenador, tipo=TipoDeAdendo.PASSO_ATRASADO
    )
    assert atrasado.atrasado
    with pytest.raises(IntegrityError), transaction.atomic():
        Adendo.objects.create(plantao=plantao, autor=plantao.coordenador, tipo=TipoDeAdendo.PASSO_ATRASADO)
    # Adendos comuns, quantos forem precisos.
    Adendo.objects.create(plantao=plantao, autor=plantao.coordenador, texto="Primeira correção.")
    Adendo.objects.create(plantao=plantao, autor=plantao.coordenador, texto="Segunda correção.")
    assert plantao.adendos.count() == 3


def test_contagem_guarda_os_nomes_do_dia(ficticios, plantoes):
    """Se a TI renomear a ala depois, a passagem antiga continua com o nome do dia."""
    ala = ficticios.piloto.alas.get(nome="Ala A")
    ala.nome = "Ala Azul"
    ala.save()
    contagens = ContagemNoAlojamento.objects.filter(confere__plantao=plantoes.anteriores[0])
    assert "Ala Azul" not in set(contagens.values_list("nome_da_ala", flat=True))
    assert "Ala A" in set(contagens.values_list("nome_da_ala", flat=True))


# Como aparecem na auditoria: só referências, nunca o texto ----------------------


def test_descricoes_para_a_auditoria_nao_levam_o_texto(plantoes, plantao_de_hoje):
    assert plantao_de_hoje.descricao_para_auditoria() == (
        f"Plantão nº {plantao_de_hoje.pk}, assumido em 15/01/2027 07:00"
    )
    inconsistencia = _inconsistencia(plantao_de_hoje)
    descricao = inconsistencia.descricao_para_auditoria()
    assert descricao == f"Inconsistência nº {inconsistencia.pk} do plantão nº {plantao_de_hoje.pk}"
    assert "Contagem" not in descricao

    ressalva = _inconsistencia(plantao_de_hoje, tipo=TipoDeInconsistencia.RESSALVA)
    assert ressalva.descricao_para_auditoria().endswith("(recebo com ressalva)")

    anterior = plantoes.anteriores[1]
    pendencias = PendenciasDaCoordenacao.objects.get(plantao=anterior)
    assert pendencias.descricao_para_auditoria() == (
        f"Pendências e orientações da coordenação do plantão nº {anterior.pk} "
        f"(registro nº {pendencias.pk})"
    )
    conferencia = ConferenciaDeAdolescentes.objects.get(plantao=anterior)
    assert "Escoriação" not in conferencia.descricao_para_auditoria()
    noturno = Confere.objects.get(plantao=anterior, momento=MomentoDoConfere.NOTURNO)
    assert noturno.descricao_para_auditoria().startswith("Confere noturno do plantão nº")
    assert anterior.passo.descricao_para_auditoria() == f"Passo do plantão nº {anterior.pk}"
    adendo = Adendo.objects.create(plantao=anterior, autor=anterior.coordenador, texto="Correção sigilosa.")
    assert "sigilosa" not in adendo.descricao_para_auditoria()
