"""
Inconsistência na assunção e aviso para a direção (seção 4.1, POSS art. 16, II).

O coordenador do plantão registra; a direção vê o aviso na página inicial
até tomar ciência. Nada se altera nem se apaga, e tudo vai para a auditoria.
"""

from datetime import timedelta

import pytest
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.texto_livre import AVISO_TEXTO_LIVRE
from plantao.models import CienciaDaDirecao, Inconsistencia, Plantao

pytestmark = pytest.mark.django_db

TEXTO = "Confere noturno da passagem anterior com 1 adolescente a mais que o confere matinal."


def _registrar(client, plantao, texto=TEXTO):
    return client.post(reverse("plantao:registrar_inconsistencia", args=[plantao.pk]), {"texto": texto})


def _dar_ciencia(client, inconsistencia):
    return client.post(reverse("plantao:ciencia", args=[inconsistencia.pk]))


# Registrar ----------------------------------------------------------------------


def test_coordenador_do_plantao_ve_o_formulario_com_o_aviso(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Registrar inconsistência" in html
    assert AVISO_TEXTO_LIVRE in html
    assert "Nenhuma inconsistência registrada." in html


@pytest.mark.parametrize("identificacao", ["agente.piloto", "direcao.piloto"])
def test_agente_e_direcao_veem_o_plantao_sem_o_formulario(client, entrar_como, plantao_de_hoje, identificacao):
    entrar_como(identificacao)
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "10 presentes de 12 previstos" in html
    assert "Coordenador Fictício da Unidade Piloto (coordenador.piloto)" in html
    assert "15/01/2027 às 07:00" in html
    assert "16/01/2027 às 07:00" in html
    assert "24 horas (regime 24x72)" in html
    assert "Registrar inconsistência" not in html


def test_coordenador_registra_inconsistencia(client, entrar_como, ficticios, plantao_de_hoje, relogio):
    coordenador = entrar_como("coordenador.piloto")
    relogio.adiantar(minutes=20)
    resposta = _registrar(client, plantao_de_hoje, f"  {TEXTO}\n")

    assert resposta.status_code == 302
    assert resposta.url == plantao_de_hoje.get_absolute_url()
    inconsistencia = Inconsistencia.objects.get()
    assert inconsistencia.texto == TEXTO
    assert inconsistencia.registrada_por == coordenador
    assert inconsistencia.registrada_em == relogio.agora

    html = client.get(resposta.url).content.decode()
    assert "A direção da unidade vai receber o aviso." in html
    assert TEXTO in html
    assert "Aguardando a ciência da direção" in html
    assert "15/01/2027 às 10:20" in html


def test_registro_de_inconsistencia_fica_na_auditoria_sem_o_texto(client, entrar_como, ficticios, plantao_de_hoje):
    coordenador = entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje)
    inconsistencia = Inconsistencia.objects.get()
    registro = RegistroDeAuditoria.objects.get(acao=Acao.INCONSISTENCIA)
    assert registro.usuario == coordenador
    assert registro.unidade == ficticios.piloto
    assert registro.objeto_id == str(inconsistencia.pk)
    assert registro.detalhe == "Aviso enviado à direção da unidade."
    assert "Confere" not in f"{registro.objeto_descricao} {registro.detalhe}"


def test_varias_inconsistencias_ficam_todas_guardadas_em_ordem(client, entrar_como, plantao_de_hoje, relogio):
    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje, "Primeira inconsistência.")
    relogio.adiantar(minutes=5)
    _registrar(client, plantao_de_hoje, "Segunda inconsistência.")
    textos = list(plantao_de_hoje.inconsistencias.values_list("texto", flat=True))
    assert textos == ["Primeira inconsistência.", "Segunda inconsistência."]


@pytest.mark.parametrize("texto", ["", "   ", "x" * 1001])
def test_texto_vazio_ou_longo_demais_e_recusado(client, entrar_como, plantao_de_hoje, texto):
    entrar_como("coordenador.piloto")
    resposta = _registrar(client, plantao_de_hoje, texto)
    assert resposta.status_code == 200
    assert 'aria-invalid="true"' in resposta.content.decode()
    assert not Inconsistencia.objects.exists()


def test_texto_com_1000_caracteres_e_aceito(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje, "x" * 1000)
    assert Inconsistencia.objects.count() == 1


def test_plantao_passado_nao_aceita_inconsistencia(client, entrar_como, ficticios, relogio):
    coordenador = ficticios.usuarios["coordenador.piloto"]
    passado = Plantao.objects.create(
        unidade=ficticios.piloto,
        coordenador=coordenador,
        assumido_em=relogio.agora - timedelta(days=1),
        passado_em=relogio.agora - timedelta(hours=1),
        escala_horas=24,
        efetivo_previsto=12,
        efetivo_presente=12,
        leu_o_livro_em=relogio.agora - timedelta(days=1),
    )
    entrar_como("coordenador.piloto")
    html = client.get(passado.get_absolute_url()).content.decode()
    assert "Passado" in html
    assert "Registrar inconsistência" not in html

    resposta = _registrar(client, passado)
    assert resposta.status_code == 302
    assert not Inconsistencia.objects.exists()
    assert "Este plantão já foi passado" in client.get(resposta.url).content.decode()


# Aviso e ciência da direção -------------------------------------------------------


def test_direcao_ve_o_aviso_na_pagina_inicial(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje)
    inconsistencia = Inconsistencia.objects.get()

    entrar_como("direcao.piloto")
    html = client.get(reverse("inicio")).content.decode()
    assert "Inconsistências aguardando a ciência da direção (1)" in html
    assert TEXTO in html
    assert f'{plantao_de_hoje.get_absolute_url()}#inconsistencia-{inconsistencia.pk}' in html
    # O aviso vem primeiro na página, antes do quadro do plantão e dos dados do acesso.
    assert html.index("aguardando a ciência") < html.index('id="titulo-do-plantao"') < html.index("Seu acesso")


@pytest.mark.parametrize(
    "identificacao",
    ["agente.piloto", "coordenador.piloto", "tecnica.piloto", "direcao.u2", "coosint", "admin.ti", "central.dimon"],
)
def test_so_a_direcao_da_unidade_ve_o_aviso(client, entrar_como, plantao_de_hoje, identificacao):
    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje)
    entrar_como(identificacao)
    html = client.get(reverse("inicio")).content.decode()
    assert "aguardando a ciência da direção" not in html
    assert TEXTO not in html


def test_direcao_da_ciencia_e_o_aviso_sai_da_pagina_inicial(client, entrar_como, ficticios, plantao_de_hoje, relogio):
    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje)
    inconsistencia = Inconsistencia.objects.get()

    direcao = entrar_como("direcao.piloto")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Estou ciente" in html

    # Menos de 30 minutos: a sessão continua valendo (seção 12).
    relogio.adiantar(minutes=25)
    resposta = _dar_ciencia(client, inconsistencia)
    assert resposta.status_code == 302
    assert resposta.url == f"{plantao_de_hoje.get_absolute_url()}#inconsistencia-{inconsistencia.pk}"

    ciencia = CienciaDaDirecao.objects.get()
    assert ciencia.inconsistencia == inconsistencia
    assert ciencia.usuario == direcao
    assert ciencia.data_hora == relogio.agora

    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Ciência registrada." in html
    assert "Ciência da direção" in html
    assert "Direção Fictícia da Unidade Piloto, em 15/01/2027 às 10:25" in html
    assert "Estou ciente" not in html
    assert "aguardando a ciência da direção" not in client.get(reverse("inicio")).content.decode()

    registro = RegistroDeAuditoria.objects.get(acao=Acao.CIENCIA)
    assert registro.usuario == direcao
    assert registro.unidade == ficticios.piloto
    assert registro.objeto_id == str(inconsistencia.pk)


def test_segunda_ciencia_nao_duplica_e_avisa_quem_ja_deu(client, entrar_como, ficticios, plantao_de_hoje):
    from cadastros.models import Usuario
    from cadastros.perfis import Perfil

    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje)
    inconsistencia = Inconsistencia.objects.get()
    entrar_como("direcao.piloto")
    _dar_ciencia(client, inconsistencia)

    adjunta = Usuario.objects.create_user(
        "direcao2.piloto",
        "Direção Adjunta Fictícia",
        Perfil.DIRECAO,
        unidade=ficticios.piloto,
        password="Senha-Ficticia-Longa-2027",
    )
    client.force_login(adjunta)
    resposta = _dar_ciencia(client, inconsistencia)
    assert resposta.status_code == 302
    assert CienciaDaDirecao.objects.count() == 1
    assert RegistroDeAuditoria.objects.filter(acao=Acao.CIENCIA).count() == 1
    html = client.get(resposta.url).content.decode()
    assert "já tinha sido registrada por Direção Fictícia da Unidade Piloto" in html


def test_aviso_lista_as_mais_novas_primeiro_e_conta_todas(client, entrar_como, plantao_de_hoje, relogio):
    entrar_como("coordenador.piloto")
    _registrar(client, plantao_de_hoje, "Inconsistência mais antiga.")
    relogio.adiantar(minutes=10)
    _registrar(client, plantao_de_hoje, "Inconsistência mais nova.")
    entrar_como("direcao.piloto")
    html = client.get(reverse("inicio")).content.decode()
    assert "Inconsistências aguardando a ciência da direção (2)" in html
    assert html.index("Inconsistência mais nova.") < html.index("Inconsistência mais antiga.")
