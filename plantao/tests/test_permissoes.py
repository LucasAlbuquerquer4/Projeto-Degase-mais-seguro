"""
Quem pode o quê no plantão (seção 2, regra 6 do CLAUDE.md e docs/decisoes.md).

- Ver o plantão: agente, coordenador e direção da unidade.
- Abrir o plantão: só o coordenador da unidade.
- Registrar inconsistência: só o coordenador que abriu o plantão.
- Dar ciência: só a direção da unidade.
- A equipe técnica não vê o plantão. Perfis sem unidade também não.
- Quem é de outra unidade recebe "não encontrado" (404), e a tentativa vai
  para a auditoria.
"""

import pytest
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.ficticios import USUARIOS_DE_TESTE
from plantao.models import CienciaDaDirecao, Inconsistencia

pytestmark = pytest.mark.django_db

TODOS = [usuario[0] for usuario in USUARIOS_DE_TESTE]

# O que cada usuário de teste recebe ao abrir o plantão da Unidade Piloto.
VER_O_PLANTAO_DA_PILOTO = {
    "agente.piloto": 200,
    "coordenador.piloto": 200,
    "direcao.piloto": 200,
    "tecnica.piloto": 403,
    "central.dimon": 403,
    "coosint": 403,
    "estatistica": 403,
    "admin.ti": 403,
    "agente.u2": 404,
    "coordenador.u2": 404,
    "direcao.u2": 404,
}

# Abrir plantão: a Piloto já tem plantão aberto (vai para ele); a Unidade 2 não.
ABRIR_PLANTAO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador.piloto": 302,
    "coordenador.u2": 200,
}

# Registrar inconsistência no plantão da Piloto.
REGISTRAR_INCONSISTENCIA_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador.piloto": 302,
    "coordenador.u2": 404,
}

# Dar ciência de uma inconsistência da Piloto.
DAR_CIENCIA_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "direcao.piloto": 302,
    "direcao.u2": 404,
}


def test_as_tabelas_cobrem_todos_os_usuarios_de_teste():
    for tabela in (VER_O_PLANTAO_DA_PILOTO, ABRIR_PLANTAO, REGISTRAR_INCONSISTENCIA_NA_PILOTO, DAR_CIENCIA_NA_PILOTO):
        assert set(tabela) == set(TODOS)


@pytest.fixture
def inconsistencia_da_piloto(plantao_de_hoje):
    return Inconsistencia.objects.create(
        plantao=plantao_de_hoje,
        texto="Material carga com item a menos que na passagem anterior.",
        registrada_por=plantao_de_hoje.coordenador,
    )


@pytest.mark.parametrize("identificacao", TODOS)
def test_ver_o_plantao(client, entrar_como, plantao_de_hoje, identificacao):
    entrar_como(identificacao)
    resposta = client.get(plantao_de_hoje.get_absolute_url())
    assert resposta.status_code == VER_O_PLANTAO_DA_PILOTO[identificacao]
    if resposta.status_code != 200:
        html = resposta.content.decode()
        assert "Efetivo de agentes" not in html
        assert plantao_de_hoje.coordenador.nome not in html


@pytest.mark.parametrize("identificacao", TODOS)
def test_abrir_o_plantao(client, entrar_como, plantao_de_hoje, identificacao):
    entrar_como(identificacao)
    assert client.get(reverse("plantao:abrir")).status_code == ABRIR_PLANTAO[identificacao]


@pytest.mark.parametrize("identificacao", TODOS)
def test_abrir_o_plantao_enviando_o_formulario(client, entrar_como, plantao_de_hoje, identificacao):
    usuario = entrar_como(identificacao)
    dados = {"efetivo_previsto": "8", "efetivo_presente": "8", "li_o_livro": "on"}
    resposta = client.post(reverse("plantao:abrir"), dados)
    abriu = usuario.unidade is not None and usuario.unidade.plantoes.count() == 1
    if identificacao == "coordenador.u2":
        assert resposta.status_code == 302 and abriu
    elif identificacao == "coordenador.piloto":
        assert resposta.status_code == 302
        assert resposta.url == plantao_de_hoje.get_absolute_url()
    else:
        assert resposta.status_code == 403


@pytest.mark.parametrize("identificacao", TODOS)
def test_registrar_inconsistencia(client, entrar_como, plantao_de_hoje, identificacao):
    entrar_como(identificacao)
    endereco = reverse("plantao:registrar_inconsistencia", args=[plantao_de_hoje.pk])
    resposta = client.post(endereco, {"texto": "Livro sem a assinatura do plantão anterior."})
    assert resposta.status_code == REGISTRAR_INCONSISTENCIA_NA_PILOTO[identificacao]
    registrou = Inconsistencia.objects.filter(plantao=plantao_de_hoje).exists()
    assert registrou == (identificacao == "coordenador.piloto")


@pytest.mark.parametrize("identificacao", TODOS)
def test_dar_ciencia(client, entrar_como, inconsistencia_da_piloto, identificacao):
    entrar_como(identificacao)
    resposta = client.post(reverse("plantao:ciencia", args=[inconsistencia_da_piloto.pk]))
    assert resposta.status_code == DAR_CIENCIA_NA_PILOTO[identificacao]
    assert CienciaDaDirecao.objects.exists() == (identificacao == "direcao.piloto")


def test_outro_coordenador_da_unidade_ve_mas_nao_registra_inconsistencia(
    client, ficticios, plantao_de_hoje
):
    from cadastros.models import Usuario
    from cadastros.perfis import Perfil

    outro = Usuario.objects.create_user(
        "coordenador2.piloto",
        "Segundo Coordenador Fictício",
        Perfil.COORDENADOR,
        unidade=ficticios.piloto,
        password="Senha-Ficticia-Longa-2027",
    )
    client.force_login(outro)
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Registrar inconsistência" not in html

    endereco = reverse("plantao:registrar_inconsistencia", args=[plantao_de_hoje.pk])
    resposta = client.post(endereco, {"texto": "Tentativa de outro coordenador."})
    assert resposta.status_code == 403
    assert not Inconsistencia.objects.exists()
    assert RegistroDeAuditoria.objects.filter(acao=Acao.ACESSO_NEGADO, usuario=outro).exists()


@pytest.mark.parametrize(
    ("identificacao", "endereco"),
    [
        ("coordenador.u2", "detalhe"),
        ("agente.u2", "detalhe"),
        ("direcao.u2", "detalhe"),
        ("coordenador.u2", "registrar_inconsistencia"),
    ],
)
def test_tentar_abrir_plantao_de_outra_unidade_fica_na_auditoria(
    client, entrar_como, plantao_de_hoje, identificacao, endereco
):
    usuario = entrar_como(identificacao)
    url = reverse(f"plantao:{endereco}", args=[plantao_de_hoje.pk])
    resposta = client.get(url) if endereco == "detalhe" else client.post(url, {"texto": "x"})
    assert resposta.status_code == 404
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ACESSO_NEGADO, usuario=usuario)
    assert registro.detalhe == "Tentou abrir dados de outra unidade."
    assert registro.unidade == usuario.unidade
    assert not Inconsistencia.objects.exists()


def test_ciencia_de_outra_unidade_fica_na_auditoria(client, entrar_como, inconsistencia_da_piloto):
    usuario = entrar_como("direcao.u2")
    resposta = client.post(reverse("plantao:ciencia", args=[inconsistencia_da_piloto.pk]))
    assert resposta.status_code == 404
    assert RegistroDeAuditoria.objects.filter(acao=Acao.ACESSO_NEGADO, usuario=usuario).exists()
    assert not CienciaDaDirecao.objects.exists()


def test_plantao_que_nao_existe_responde_404_sem_ir_para_a_auditoria(client, entrar_como, plantao_de_hoje):
    entrar_como("direcao.piloto")
    resposta = client.get(reverse("plantao:detalhe", args=[plantao_de_hoje.pk + 100]))
    assert resposta.status_code == 404
    assert not RegistroDeAuditoria.objects.filter(acao=Acao.ACESSO_NEGADO).exists()


@pytest.mark.parametrize(
    "endereco",
    ["plantao:abrir", "plantao:detalhe", "plantao:registrar_inconsistencia", "plantao:ciencia"],
)
def test_sem_login_manda_para_entrar(client, plantao_de_hoje, endereco):
    args = [] if endereco == "plantao:abrir" else [plantao_de_hoje.pk]
    url = reverse(endereco, args=args)
    resposta = client.get(url) if endereco in ("plantao:abrir", "plantao:detalhe") else client.post(url)
    assert resposta.status_code == 302
    assert resposta.url.startswith(reverse("entrar"))


def test_usuario_desativado_perde_o_acesso_ao_plantao(client, entrar_como, plantao_de_hoje):
    usuario = entrar_como("agente.piloto")
    usuario.is_active = False
    usuario.save()
    assert client.get(plantao_de_hoje.get_absolute_url()).status_code != 200


def test_telas_que_gravam_recusam_get(client, entrar_como, inconsistencia_da_piloto):
    entrar_como("coordenador.piloto")
    plantao = inconsistencia_da_piloto.plantao
    assert client.get(reverse("plantao:registrar_inconsistencia", args=[plantao.pk])).status_code == 405
    entrar_como("direcao.piloto")
    assert client.get(reverse("plantao:ciencia", args=[inconsistencia_da_piloto.pk])).status_code == 405
    assert client.post(plantao.get_absolute_url()).status_code == 405
