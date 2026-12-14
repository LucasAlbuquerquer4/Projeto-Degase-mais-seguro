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
    "coordenador2.piloto": 200,
    "coordenador3.piloto": 200,
    "coordenador4.piloto": 200,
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
    "coordenador2.piloto": 302,
    "coordenador3.piloto": 302,
    "coordenador4.piloto": 302,
    "coordenador.u2": 200,
}

# Registrar inconsistência no plantão da Piloto: só quem o abriu.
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
    elif ABRIR_PLANTAO[identificacao] == 302:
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
    client, entrar_como, plantao_de_hoje
):
    outro = entrar_como("coordenador2.piloto")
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


# Passagem (seção 4.2) ------------------------------------------------------------------
#
# - Preencher e fazer o passo: só o coordenador do plantão.
# - Receber: um coordenador da unidade (o do plantão, só depois do passo).
# - Adendo: só quem passou e quem recebeu, depois do bloqueio.
# - Passo atrasado: só quem saiu sem o passo.
# Quem é de outra unidade recebe "não encontrado" (404).

# Preencher um tópico do plantão de hoje (coordenador.piloto).
PREENCHER_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador.piloto": 200,
    "coordenador.u2": 404,
}

# Página do passo do plantão de hoje, com a conferência já feita.
PASSO_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador.piloto": 200,
    "coordenador.u2": 404,
}

# Página do recebo do plantão de hoje, ainda sem o passo: quem é o
# coordenador do plantão volta para ele com um aviso (302). Os outros
# coordenadores da unidade recebem, escrevendo o motivo.
RECEBER_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador.piloto": 302,
    "coordenador2.piloto": 200,
    "coordenador3.piloto": 200,
    "coordenador4.piloto": 200,
    "coordenador.u2": 404,
}

# Adendo no plantão de ontem: o coordenador 4 (Equipe C) passou e o
# coordenador da Unidade Piloto (Equipe D) recebeu.
ADENDO_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador.piloto": 302,
    "coordenador4.piloto": 302,
    "coordenador.u2": 404,
}

# Passo atrasado no plantão de ontem (que teve o passo): quem o passou volta
# para ele com um aviso; ninguém mais abre.
PASSO_ATRASADO_NA_PILOTO = {identificacao: 403 for identificacao in TODOS} | {
    "coordenador4.piloto": 302,
    "coordenador.u2": 404,
}


def test_as_tabelas_da_passagem_cobrem_todos_os_usuarios_de_teste():
    for tabela in (
        PREENCHER_NA_PILOTO,
        PASSO_NA_PILOTO,
        RECEBER_NA_PILOTO,
        ADENDO_NA_PILOTO,
        PASSO_ATRASADO_NA_PILOTO,
    ):
        assert set(tabela) == set(TODOS)


@pytest.mark.parametrize("identificacao", TODOS)
@pytest.mark.parametrize("topico", ["efetivo", "confere-matinal", "confere-noturno", "conferencia", "pendencias"])
def test_preencher_a_passagem(client, entrar_como, plantao_de_hoje, identificacao, topico):
    entrar_como(identificacao)
    url = reverse("plantao:preencher", args=[plantao_de_hoje.pk, topico])
    assert client.get(url).status_code == PREENCHER_NA_PILOTO[identificacao]


@pytest.mark.parametrize("identificacao", TODOS)
def test_salvar_a_passagem(client, entrar_como, plantao_de_hoje, identificacao):
    from plantao.models import EfetivoNaAssuncao

    entrar_como(identificacao)
    url = reverse("plantao:preencher", args=[plantao_de_hoje.pk, "efetivo"])
    resposta = client.post(url, {"na_unidade": "18", "fora_da_unidade": "0"})
    esperado = 302 if identificacao == "coordenador.piloto" else PREENCHER_NA_PILOTO[identificacao]
    assert resposta.status_code == esperado
    salvou = EfetivoNaAssuncao.objects.filter(plantao=plantao_de_hoje).exists()
    assert salvou == (identificacao == "coordenador.piloto")


@pytest.fixture
def conferencia_feita(plantao_de_hoje):
    from django.test import RequestFactory

    from plantao import acoes

    request = RequestFactory().post("/")
    request.user = plantao_de_hoje.coordenador
    acoes.salvar_conferencia(
        request, plantao_de_hoje, na_unidade=18, fora_da_unidade=0, integridade_conferida=True
    )
    return plantao_de_hoje


@pytest.mark.parametrize("identificacao", TODOS)
def test_fazer_o_passo(client, entrar_como, conferencia_feita, identificacao):
    from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
    from plantao.models import Passo

    plantao = conferencia_feita
    entrar_como(identificacao)
    url = reverse("plantao:passo", args=[plantao.pk])
    assert client.get(url).status_code == PASSO_NA_PILOTO[identificacao]
    resposta = client.post(url, {"senha": SENHA_DE_DESENVOLVIMENTO})
    esperado = 302 if identificacao == "coordenador.piloto" else PASSO_NA_PILOTO[identificacao]
    assert resposta.status_code == esperado
    assert Passo.objects.filter(plantao=plantao).exists() == (identificacao == "coordenador.piloto")


@pytest.mark.parametrize("identificacao", TODOS)
def test_receber_o_plantao(client, entrar_como, plantao_de_hoje, identificacao):
    from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
    from plantao.models import Plantao

    entrar_como(identificacao)
    url = reverse("plantao:receber", args=[plantao_de_hoje.pk])
    assert client.get(url).status_code == RECEBER_NA_PILOTO[identificacao]
    dados = {
        "efetivo_previsto": "12",
        "efetivo_presente": "12",
        "li_o_livro": "on",
        "motivo_sem_passo": "Quem saiu não fez o passo.",
        "senha": SENHA_DE_DESENVOLVIMENTO,
    }
    resposta = client.post(url, dados)
    pode_receber = RECEBER_NA_PILOTO[identificacao] == 200
    esperado = 302 if pode_receber else RECEBER_NA_PILOTO[identificacao]
    assert resposta.status_code == esperado
    recebeu = Plantao.objects.filter(anterior=plantao_de_hoje).exists()
    assert recebeu == pode_receber


@pytest.mark.parametrize("identificacao", TODOS)
def test_escrever_adendo(client, entrar_como, plantoes, identificacao):
    from plantao.models import Adendo

    ontem = plantoes.anteriores[-1]
    entrar_como(identificacao)
    resposta = client.post(reverse("plantao:adendo", args=[ontem.pk]), {"texto": "Correção da passagem."})
    assert resposta.status_code == ADENDO_NA_PILOTO[identificacao]
    assert Adendo.objects.filter(plantao=ontem).exists() == (ADENDO_NA_PILOTO[identificacao] == 302)


@pytest.mark.parametrize("identificacao", TODOS)
def test_registrar_o_passo_atrasado(client, entrar_como, plantoes, identificacao):
    from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
    from plantao.models import Adendo

    ontem = plantoes.anteriores[-1]
    entrar_como(identificacao)
    url = reverse("plantao:passo_atrasado", args=[ontem.pk])
    assert client.get(url).status_code == PASSO_ATRASADO_NA_PILOTO[identificacao]
    assert client.post(url, {"senha": SENHA_DE_DESENVOLVIMENTO}).status_code == PASSO_ATRASADO_NA_PILOTO[
        identificacao
    ]
    assert not Adendo.objects.exists()


@pytest.mark.parametrize(
    ("endereco", "metodo"),
    [
        ("preencher", "get"),
        ("preencher", "post"),
        ("passo", "get"),
        ("receber", "get"),
        ("receber", "post"),
        ("adendo", "post"),
        ("passo_atrasado", "get"),
    ],
)
def test_coordenador_de_outra_unidade_na_passagem_fica_na_auditoria(
    client, entrar_como, plantao_de_hoje, endereco, metodo
):
    usuario = entrar_como("coordenador.u2")
    args = [plantao_de_hoje.pk, "efetivo"] if endereco == "preencher" else [plantao_de_hoje.pk]
    url = reverse(f"plantao:{endereco}", args=args)
    resposta = getattr(client, metodo)(url)
    assert resposta.status_code == 404
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ACESSO_NEGADO, usuario=usuario)
    assert registro.detalhe == "Tentou abrir dados de outra unidade."


@pytest.mark.parametrize("endereco", ["preencher", "passo", "receber", "adendo", "passo_atrasado"])
def test_passagem_sem_login_manda_para_entrar(client, plantao_de_hoje, endereco):
    args = [plantao_de_hoje.pk, "efetivo"] if endereco == "preencher" else [plantao_de_hoje.pk]
    url = reverse(f"plantao:{endereco}", args=args)
    for resposta in (client.get(url), client.post(url)):
        assert resposta.status_code == 302
        assert resposta.url.startswith(reverse("entrar"))


def test_metodos_aceitos_nas_telas_da_passagem(client, entrar_como, plantoes):
    entrar_como("coordenador.piloto")
    hoje = plantoes.hoje
    assert client.get(reverse("plantao:adendo", args=[hoje.pk])).status_code == 405
    for endereco, args in (
        ("preencher", [hoje.pk, "efetivo"]),
        ("passo", [hoje.pk]),
        ("receber", [hoje.pk]),
        ("passo_atrasado", [hoje.pk]),
    ):
        assert client.put(reverse(f"plantao:{endereco}", args=args)).status_code == 405
