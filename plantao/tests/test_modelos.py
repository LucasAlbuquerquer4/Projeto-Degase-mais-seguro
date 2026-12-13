"""
Testes das regras guardadas no banco: nada se apaga nem se altera (regra 3)
e só há um plantão aberto por unidade (seção 4.1).
"""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from auditoria.models import AlteracaoProibida
from cadastros.models import Unidade
from plantao.models import CienciaDaDirecao, Inconsistencia, Plantao

pytestmark = pytest.mark.django_db


def _novo_plantao(ficticios, unidade=None, **outros):
    unidade = unidade or ficticios.unidade_2
    coordenador = (
        ficticios.usuarios["coordenador.u2"]
        if unidade == ficticios.unidade_2
        else ficticios.usuarios["coordenador.piloto"]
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


def _inconsistencia(plantao):
    return Inconsistencia.objects.create(
        plantao=plantao, texto="Contagem diferente da passagem anterior.", registrada_por=plantao.coordenador
    )


# Nada se altera nem se apaga ---------------------------------------------------


def test_plantao_nao_pode_ser_alterado_nem_apagado(plantao_de_hoje):
    plantao_de_hoje.efetivo_presente = 12
    with pytest.raises(AlteracaoProibida):
        plantao_de_hoje.save()
    with pytest.raises(AlteracaoProibida):
        plantao_de_hoje.delete()
    with pytest.raises(AlteracaoProibida):
        Plantao.objects.filter(pk=plantao_de_hoje.pk).update(efetivo_presente=12)
    with pytest.raises(AlteracaoProibida):
        Plantao.objects.all().delete()
    plantao_de_hoje.refresh_from_db()
    assert plantao_de_hoje.efetivo_presente == 10


def test_inconsistencia_nao_pode_ser_alterada_nem_apagada(plantao_de_hoje):
    inconsistencia = _inconsistencia(plantao_de_hoje)
    inconsistencia.texto = "Outro texto."
    with pytest.raises(AlteracaoProibida):
        inconsistencia.save()
    with pytest.raises(AlteracaoProibida):
        inconsistencia.delete()
    with pytest.raises(AlteracaoProibida):
        Inconsistencia.objects.update(texto="Outro texto.")
    with pytest.raises(AlteracaoProibida):
        Inconsistencia.objects.all().delete()


def test_ciencia_nao_pode_ser_alterada_nem_apagada(ficticios, plantao_de_hoje):
    ciencia = CienciaDaDirecao.objects.create(
        inconsistencia=_inconsistencia(plantao_de_hoje), usuario=ficticios.usuarios["direcao.piloto"]
    )
    with pytest.raises(AlteracaoProibida):
        ciencia.save()
    with pytest.raises(AlteracaoProibida):
        ciencia.delete()
    with pytest.raises(AlteracaoProibida):
        CienciaDaDirecao.objects.all().delete()


def test_unidade_com_plantao_nao_pode_ser_apagada_pelo_banco(plantao_de_hoje):
    from django.db.models import ProtectedError

    with pytest.raises(ProtectedError):
        Unidade.objects.filter(pk=plantao_de_hoje.unidade_id).delete()


# Regras guardadas no banco ------------------------------------------------------


def test_banco_recusa_dois_plantoes_abertos_na_mesma_unidade(ficticios, plantao_de_hoje):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, unidade=ficticios.piloto).save()
    assert Plantao.objects.filter(unidade=ficticios.piloto).count() == 1


def test_validacao_explica_que_ja_existe_plantao_aberto(ficticios, plantao_de_hoje):
    with pytest.raises(ValidationError, match="Já existe um plantão aberto nesta unidade"):
        _novo_plantao(ficticios, unidade=ficticios.piloto).full_clean()


def test_plantao_passado_nao_conta_como_aberto(ficticios, plantao_de_hoje, relogio):
    anterior = _novo_plantao(
        ficticios,
        unidade=ficticios.piloto,
        assumido_em=relogio.agora - timedelta(days=1),
        passado_em=relogio.agora - timedelta(hours=1),
    )
    anterior.save()
    assert not anterior.aberto
    assert plantao_de_hoje.aberto


def test_cada_unidade_tem_o_seu_plantao_aberto(ficticios, plantao_de_hoje):
    _novo_plantao(ficticios).save()
    assert Plantao.objects.filter(passado_em__isnull=True).count() == 2


def test_banco_recusa_efetivo_previsto_zero(ficticios):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, efetivo_previsto=0).save()


def test_banco_recusa_escala_fora_do_limite(ficticios):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, escala_horas=49).save()


def test_banco_recusa_passagem_antes_da_assuncao(ficticios, relogio):
    with pytest.raises(IntegrityError), transaction.atomic():
        _novo_plantao(ficticios, passado_em=relogio.agora - timedelta(minutes=1)).save()


def test_banco_recusa_inconsistencia_sem_texto(plantao_de_hoje):
    with pytest.raises(IntegrityError), transaction.atomic():
        Inconsistencia.objects.create(
            plantao=plantao_de_hoje, texto="", registrada_por=plantao_de_hoje.coordenador
        )


def test_banco_recusa_segunda_ciencia_da_mesma_inconsistencia(ficticios, plantao_de_hoje):
    inconsistencia = _inconsistencia(plantao_de_hoje)
    direcao = ficticios.usuarios["direcao.piloto"]
    CienciaDaDirecao.objects.create(inconsistencia=inconsistencia, usuario=direcao)
    with pytest.raises(IntegrityError), transaction.atomic():
        CienciaDaDirecao.objects.create(inconsistencia=inconsistencia, usuario=direcao)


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


# Como aparecem na auditoria: só referências, nunca o texto ----------------------


def test_descricoes_para_a_auditoria_nao_levam_o_texto(plantao_de_hoje):
    inconsistencia = _inconsistencia(plantao_de_hoje)
    assert plantao_de_hoje.descricao_para_auditoria() == (
        f"Plantão nº {plantao_de_hoje.pk}, assumido em 15/01/2027 07:00"
    )
    descricao = inconsistencia.descricao_para_auditoria()
    assert descricao == f"Inconsistência nº {inconsistencia.pk} do plantão nº {plantao_de_hoje.pk}"
    assert "Contagem" not in descricao
