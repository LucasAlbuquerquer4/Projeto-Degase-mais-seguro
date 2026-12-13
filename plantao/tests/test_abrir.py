"""Testes de abrir (assumir) o plantão (seção 4.1)."""

from datetime import timedelta

import pytest
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.texto_livre import AVISO_TEXTO_LIVRE
from plantao.models import Inconsistencia, Plantao

from .conftest import AGORA

pytestmark = pytest.mark.django_db

ABRIR = reverse("plantao:abrir")
DADOS_VALIDOS = {"efetivo_previsto": "8", "efetivo_presente": "7", "li_o_livro": "on"}


def _abrir(client, **mudancas):
    dados = {**DADOS_VALIDOS, **mudancas}
    return client.post(ABRIR, {chave: valor for chave, valor in dados.items() if valor is not None})


def test_coordenador_ve_o_formulario_com_a_escala_da_unidade(client, entrar_como):
    entrar_como("coordenador.u2")
    resposta = client.get(ABRIR)
    html = resposta.content.decode()
    assert resposta.status_code == 200
    assert '<html lang="pt-BR">' in html
    assert "Unidade Fictícia 2" in html
    assert "24 horas (regime 24x72)" in html
    assert "Li o Livro de Ocorrências e a passagem anterior" in html
    assert AVISO_TEXTO_LIVRE in html


def test_coordenador_abre_o_plantao_com_hora_do_servidor(client, entrar_como, ficticios, relogio):
    coordenador = entrar_como("coordenador.u2")
    resposta = _abrir(client)

    plantao = Plantao.objects.get(unidade=ficticios.unidade_2)
    assert resposta.status_code == 302
    assert resposta.url == plantao.get_absolute_url()
    assert plantao.coordenador == coordenador
    assert plantao.assumido_em == AGORA
    assert plantao.leu_o_livro_em == AGORA
    assert plantao.passado_em is None
    assert (plantao.efetivo_previsto, plantao.efetivo_presente) == (8, 7)
    assert (plantao.escala_horas, plantao.escala_regime) == (24, "24x72")
    assert plantao.passagem_prevista == AGORA + timedelta(hours=24)
    assert not plantao.inconsistencias.exists()

    html = client.get(resposta.url).content.decode()
    assert "Plantão aberto." in html
    assert "15/01/2027 às 10:00" in html
    assert "16/01/2027 às 10:00" in html


def test_hora_de_assuncao_digitada_e_ignorada(client, entrar_como, ficticios, relogio):
    entrar_como("coordenador.u2")
    _abrir(client, assumido_em="2020-01-01T00:00", leu_o_livro_em="2020-01-01T00:00")
    plantao = Plantao.objects.get(unidade=ficticios.unidade_2)
    assert plantao.assumido_em == AGORA
    assert plantao.leu_o_livro_em == AGORA


def test_sem_marcar_a_leitura_do_livro_o_plantao_nao_abre(client, entrar_como, ficticios):
    entrar_como("coordenador.u2")
    resposta = _abrir(client, li_o_livro=None)
    assert resposta.status_code == 200
    assert "marque que leu o Livro de Ocorrências e a passagem anterior" in resposta.content.decode()
    assert not Plantao.objects.filter(unidade=ficticios.unidade_2).exists()
    assert not RegistroDeAuditoria.objects.filter(acao=Acao.ABERTURA_DE_PLANTAO).exists()


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("efetivo_previsto", "0"),
        ("efetivo_previsto", "-1"),
        ("efetivo_previsto", ""),
        ("efetivo_previsto", "1000"),
        ("efetivo_presente", "-1"),
        ("efetivo_presente", ""),
        ("efetivo_presente", "dez"),
    ],
)
def test_efetivo_invalido_e_recusado(client, entrar_como, ficticios, campo, valor):
    entrar_como("coordenador.u2")
    resposta = _abrir(client, **{campo: valor})
    assert resposta.status_code == 200
    assert 'aria-invalid="true"' in resposta.content.decode()
    assert not Plantao.objects.exists()


def test_efetivo_presente_pode_passar_do_previsto(client, entrar_como, ficticios):
    entrar_como("coordenador.u2")
    _abrir(client, efetivo_previsto="8", efetivo_presente="9")
    assert Plantao.objects.get(unidade=ficticios.unidade_2).efetivo_presente == 9


def test_abrir_fica_na_auditoria_sem_conteudo(client, entrar_como, ficticios):
    coordenador = entrar_como("coordenador.u2")
    _abrir(client)
    plantao = Plantao.objects.get()
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ABERTURA_DE_PLANTAO)
    assert registro.usuario == coordenador
    assert registro.unidade == ficticios.unidade_2
    assert registro.objeto_id == str(plantao.pk)
    assert registro.objeto_descricao == plantao.descricao_para_auditoria()
    assert registro.detalhe == "Marcou a leitura do Livro de Ocorrências e da passagem anterior."
    assert registro.ip == "127.0.0.1"


def test_abrir_com_inconsistencia_registra_a_inconsistencia(client, entrar_como, ficticios):
    coordenador = entrar_como("coordenador.u2")
    texto = "Contagem do confere noturno diferente da passagem anterior."
    _abrir(client, inconsistencia=f"  {texto}  ")

    plantao = Plantao.objects.get()
    inconsistencia = plantao.inconsistencias.get()
    assert inconsistencia.texto == texto
    assert inconsistencia.registrada_por == coordenador
    registro = RegistroDeAuditoria.objects.get(acao=Acao.INCONSISTENCIA)
    assert registro.unidade == ficticios.unidade_2
    assert registro.objeto_id == str(inconsistencia.pk)
    assert "Contagem" not in f"{registro.objeto_descricao} {registro.detalhe}"


def test_inconsistencia_so_com_espacos_nao_e_registrada(client, entrar_como):
    entrar_como("coordenador.u2")
    _abrir(client, inconsistencia="   ")
    assert Plantao.objects.count() == 1
    assert not Inconsistencia.objects.exists()


def test_inconsistencia_longa_demais_e_recusada_e_nada_e_gravado(client, entrar_como):
    entrar_como("coordenador.u2")
    resposta = _abrir(client, inconsistencia="x" * 1001)
    assert resposta.status_code == 200
    assert not Plantao.objects.exists()
    assert not Inconsistencia.objects.exists()


def test_so_um_plantao_aberto_por_unidade(client, entrar_como, ficticios, plantao_de_hoje):
    antes = Plantao.objects.filter(unidade=ficticios.piloto).count()
    entrar_como("coordenador.piloto")
    resposta = client.get(ABRIR)
    assert resposta.status_code == 302
    assert resposta.url == plantao_de_hoje.get_absolute_url()

    resposta = _abrir(client)
    assert resposta.status_code == 302
    assert resposta.url == plantao_de_hoje.get_absolute_url()
    assert Plantao.objects.filter(unidade=ficticios.piloto).count() == antes
    html = client.get(resposta.url).content.decode()
    assert "Já existe um plantão aberto nesta unidade." in html
    assert "receba o plantão aberto" in html


def test_plantao_aberto_em_outra_unidade_nao_impede_abrir(client, entrar_como, ficticios, plantao_de_hoje):
    entrar_como("coordenador.u2")
    assert client.get(ABRIR).status_code == 200
    _abrir(client)
    assert Plantao.objects.filter(unidade=ficticios.unidade_2).count() == 1


def test_plantao_guarda_a_escala_do_momento_em_que_abriu(client, entrar_como, ficticios, relogio):
    unidade = ficticios.unidade_2
    unidade.escala_horas, unidade.escala_regime = 12, "12x36"
    unidade.save()
    entrar_como("coordenador.u2")
    _abrir(client)

    unidade.escala_horas, unidade.escala_regime = 24, "24x72"
    unidade.save()
    plantao = Plantao.objects.get()
    assert (plantao.escala_horas, plantao.escala_regime) == (12, "12x36")
    assert plantao.passagem_prevista == AGORA + timedelta(hours=12)
    html = client.get(plantao.get_absolute_url()).content.decode()
    assert "12 horas (regime 12x36)" in html
    assert "15/01/2027 às 22:00" in html


def test_unidade_desativada_nao_abre_plantao(client, entrar_como, ficticios):
    unidade = ficticios.unidade_2
    unidade.ativa = False
    unidade.save()
    entrar_como("coordenador.u2")

    resposta = client.get(ABRIR)
    assert resposta.status_code == 302
    assert resposta.url == reverse("inicio")
    resposta = _abrir(client)
    assert resposta.status_code == 302
    assert not Plantao.objects.exists()
    assert "Esta unidade está desativada" in client.get(reverse("inicio")).content.decode()


def test_abrir_aceita_so_get_e_post(client, entrar_como):
    entrar_como("coordenador.u2")
    assert client.put(ABRIR).status_code == 405
