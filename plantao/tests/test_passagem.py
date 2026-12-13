"""
Preencher a passagem (seção 4.2 e docs/decisoes.md).

- O coordenador do plantão preenche cada tópico. Cada vez que salva, nasce
  uma versão nova, e as anteriores ficam guardadas.
- O efetivo de adolescentes e o confere matinal vêm do plantão anterior; o
  coordenador confere e corrige. Os valores trazidos só valem depois de salvos.
- O passo só é liberado com a conferência de adolescentes feita.
- Depois do passo ou do recebo, a passagem fica bloqueada.
- Tudo vai para a auditoria, sem o que foi escrito.
"""

import re

import pytest
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
from cadastros.models import Alojamento
from cadastros.texto_livre import AVISO_TEXTO_LIVRE
from plantao import acoes
from plantao.consultas import montar_passagem, pendencias_deixadas_para
from plantao.models import (
    Confere,
    ConferenciaDeAdolescentes,
    ContagemNoAlojamento,
    EfetivoNaAssuncao,
    MomentoDoConfere,
    PendenciasDaCoordenacao,
    Plantao,
)

pytestmark = pytest.mark.django_db

# O confere noturno de ontem nos dados fictícios: 18 adolescentes.
NOTURNO_DE_ONTEM = {"A1": 3, "A2": 3, "B1": 4, "B2": 3, "C1": 2, "C2": 3}


def _url(plantao, topico):
    return reverse("plantao:preencher", args=[plantao.pk, topico])


def _valor(html, nome):
    """O valor que um campo do formulário traz preenchido (None se vazio)."""
    campo = re.search(rf'<input[^>]*name="{nome}"[^>]*>', html)
    assert campo, f"campo {nome} não encontrado"
    valor = re.search(r'value="([^"]*)"', campo.group(0))
    return valor.group(1) if valor else None


def _campos_do_confere(plantao, quantidades):
    alojamentos = Alojamento.objects.filter(ala__unidade=plantao.unidade_id)
    return {f"alojamento_{a.pk}": str(quantidades[a.identificacao]) for a in alojamentos}


def _pedido(usuario):
    request = RequestFactory().post("/")
    request.user = usuario
    return request


def _conferencia(plantao, **outros):
    dados = {"na_unidade": 18, "fora_da_unidade": 0, "integridade_conferida": True}
    dados.update(outros)
    return acoes.salvar_conferencia(_pedido(plantao.coordenador), plantao, **dados)


def _salvar_parte(parte, pedido, plantao):
    """Chama direto a ação que salva uma parte da passagem, sem passar pelas telas."""
    quantidades = {a.pk: 3 for a in Alojamento.objects.filter(ala__unidade=plantao.unidade_id)}
    if parte == "efetivo":
        return acoes.salvar_efetivo(pedido, plantao, na_unidade=1, fora_da_unidade=0)
    if parte == "confere":
        return acoes.salvar_confere(pedido, plantao, momento=MomentoDoConfere.NOTURNO, quantidades=quantidades)
    if parte == "conferencia":
        return acoes.salvar_conferencia(pedido, plantao, na_unidade=1, fora_da_unidade=0, integridade_conferida=True)
    return acoes.salvar_pendencias(pedido, plantao, texto="Nova orientação.")


# Abrir cada tópico -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("topico", "titulo"),
    [
        ("efetivo", "Tópico 2: efetivo de adolescentes na assunção"),
        ("confere-matinal", "Tópico 3: confere matinal"),
        ("confere-noturno", "Tópico 12: confere noturno"),
        ("conferencia", "Tópico 17: conferência de adolescentes"),
        ("pendencias", "Tópico 17: pendências e orientações da coordenação"),
    ],
)
def test_coordenador_do_plantao_abre_cada_topico(client, entrar_como, plantao_de_hoje, topico, titulo):
    entrar_como("coordenador.piloto")
    resposta = client.get(_url(plantao_de_hoje, topico))
    assert resposta.status_code == 200
    assert titulo in resposta.content.decode()


def test_topico_desconhecido_responde_404(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    assert client.get(_url(plantao_de_hoje, "material")).status_code == 404


def test_pagina_do_plantao_mostra_os_topicos_e_os_botoes(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    for trecho in (
        "1. Cabeçalho",
        "2. Assunção de plantão",
        "3. Confere matinal",
        "12. Confere noturno",
        "17. Passagem",
        "Agente socioeducativo",
        "Em preenchimento",
        "Os tópicos 4 a 11, 13 a 16 e 18 ainda vão entrar no sistema",
        "A assinatura em papel continua.",
    ):
        assert trecho in html
    for topico in ("efetivo", "confere-matinal", "confere-noturno", "conferencia", "pendencias"):
        assert f'href="{_url(plantao_de_hoje, topico)}"' in html


def test_passagem_guarda_o_cargo_do_dia(client, entrar_como, plantao_de_hoje):
    """Se o cadastro do coordenador mudar depois, a passagem continua com o cargo do dia."""
    coordenador = plantao_de_hoje.coordenador
    coordenador.cargo = "Cargo novo fictício"
    coordenador.save()
    entrar_como("agente.piloto")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "<dd>Agente socioeducativo</dd>" in html
    assert "Cargo novo fictício" not in html


@pytest.mark.parametrize("identificacao", ["agente.piloto", "direcao.piloto", "coordenador2.piloto"])
def test_quem_nao_e_o_coordenador_do_plantao_ve_a_passagem_sem_os_botoes(
    client, entrar_como, plantao_de_hoje, identificacao
):
    entrar_como(identificacao)
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "2. Assunção de plantão" in html
    assert "/passagem/" not in html
    assert "Fazer o passo" not in html


# Pré-preenchimento ------------------------------------------------------------------


def test_efetivo_vem_da_conferencia_do_plantao_anterior(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    html = client.get(_url(plantao_de_hoje, "efetivo")).content.decode()
    assert _valor(html, "na_unidade") == "18"
    assert _valor(html, "fora_da_unidade") == "0"
    assert (
        "Os números vieram da conferência de adolescentes do plantão anterior, salvo por "
        "Coordenador Fictício 2 da Unidade Piloto em 15/01/2027 às 06:40."
    ) in html
    assert "Os números só valem depois que você salvar." in html
    # Trazer não é salvar.
    assert not EfetivoNaAssuncao.objects.filter(plantao=plantao_de_hoje).exists()
    assert montar_passagem(plantao_de_hoje).efetivo.atual is None


def test_confere_matinal_vem_do_confere_noturno_do_plantao_anterior(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    html = client.get(_url(plantao_de_hoje, "confere-matinal")).content.decode()
    for nome, valor in _campos_do_confere(plantao_de_hoje, NOTURNO_DE_ONTEM).items():
        assert _valor(html, nome) == valor
    assert "Os números vieram do confere noturno do plantão anterior" in html
    assert 'name="em_hospital"' not in html
    assert not Confere.objects.filter(plantao=plantao_de_hoje).exists()


@pytest.mark.parametrize(("topico", "campo"), [("confere-noturno", None), ("conferencia", "na_unidade")])
def test_confere_noturno_e_conferencia_comecam_em_branco(client, entrar_como, plantao_de_hoje, topico, campo):
    entrar_como("coordenador.piloto")
    html = client.get(_url(plantao_de_hoje, topico)).content.decode()
    assert "Os números vieram" not in html
    nomes = [campo] if campo else list(_campos_do_confere(plantao_de_hoje, NOTURNO_DE_ONTEM))
    for nome in nomes:
        assert _valor(html, nome) is None


def test_sem_conferencia_anterior_o_efetivo_vem_do_efetivo_anterior(
    client, entrar_como, ficticios, plantao_de_hoje
):
    # Hoje o coordenador salva só o efetivo e sai sem conferência nem passo.
    acoes.salvar_efetivo(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, na_unidade=17, fora_da_unidade=1)
    entrar_como("coordenador2.piloto")
    resposta = client.post(
        reverse("plantao:receber", args=[plantao_de_hoje.pk]),
        {
            "efetivo_previsto": "12",
            "efetivo_presente": "12",
            "li_o_livro": "on",
            "motivo_sem_passo": "O coordenador saiu às pressas para uma audiência.",
            "senha": "Plantao-Ficticio-2027",
        },
    )
    assert resposta.status_code == 302
    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    html = client.get(_url(novo, "efetivo")).content.decode()
    assert (_valor(html, "na_unidade"), _valor(html, "fora_da_unidade")) == ("17", "1")
    assert "Os números vieram do efetivo de adolescentes na assunção do plantão anterior" in html


def test_primeiro_plantao_da_unidade_comeca_em_branco(client, entrar_como, ficticios):
    entrar_como("coordenador.u2")
    client.post(
        reverse("plantao:abrir"), {"efetivo_previsto": "8", "efetivo_presente": "8", "li_o_livro": "on"}
    )
    plantao = ficticios.unidade_2.plantoes.get()
    html = client.get(_url(plantao, "efetivo")).content.decode()
    assert _valor(html, "na_unidade") is None
    assert "Os números vieram" not in html


# Salvar: cada vez, uma versão nova ----------------------------------------------------


def test_cada_salvamento_guarda_uma_versao_e_mantem_as_anteriores(
    client, entrar_como, plantao_de_hoje, relogio
):
    coordenador = entrar_como("coordenador.piloto")
    resposta = client.post(_url(plantao_de_hoje, "efetivo"), {"na_unidade": "18", "fora_da_unidade": "0"})
    assert resposta.status_code == 302
    assert resposta.url == f"{plantao_de_hoje.get_absolute_url()}#topico-2"
    relogio.adiantar(minutes=5)
    client.post(_url(plantao_de_hoje, "efetivo"), {"na_unidade": "17", "fora_da_unidade": "1"})

    versoes = EfetivoNaAssuncao.objects.filter(plantao=plantao_de_hoje).order_by("salvo_em")
    assert [(v.na_unidade, v.fora_da_unidade) for v in versoes] == [(18, 0), (17, 1)]
    assert {v.autor for v in versoes} == {coordenador}

    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Efetivo de adolescentes salvo." in html
    assert "Versão 2, salva por Coordenador Fictício da Unidade Piloto em 15/01/2027 às 10:05." in html
    assert "Versões anteriores (1)" in html
    assert "Versão 1, salva por Coordenador Fictício da Unidade Piloto em 15/01/2027 às 10:00." in html

    # Corrigir começa da versão mais nova, e não do plantão anterior.
    html = client.get(_url(plantao_de_hoje, "efetivo")).content.decode()
    assert (_valor(html, "na_unidade"), _valor(html, "fora_da_unidade")) == ("17", "1")
    assert "O formulário começa com a versão 2" in html
    assert "Os números vieram" not in html

    registros = RegistroDeAuditoria.objects.filter(acao=Acao.PASSAGEM_SALVA).order_by("id")
    assert [r.detalhe for r in registros] == [
        "Tópico 2, efetivo de adolescentes: versão 1 salva.",
        "Tópico 2, efetivo de adolescentes: versão 2 salva.",
    ]
    assert registros[0].usuario == coordenador
    assert registros[0].unidade == plantao_de_hoje.unidade
    assert registros[0].objeto_descricao.startswith(
        f"Efetivo de adolescentes na assunção do plantão nº {plantao_de_hoje.pk}"
    )


def test_salvar_o_confere_matinal(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    dados = _campos_do_confere(plantao_de_hoje, NOTURNO_DE_ONTEM)
    resposta = client.post(_url(plantao_de_hoje, "confere-matinal"), dados)
    assert resposta.url.endswith("#topico-3")

    confere = Confere.objects.get(plantao=plantao_de_hoje)
    assert confere.momento == MomentoDoConfere.MATINAL
    assert confere.em_hospital == 0
    contagens = {c.identificacao_do_alojamento: (c.nome_da_ala, c.quantidade) for c in confere.contagens.all()}
    assert contagens["B1"] == ("Ala B", 4)
    assert sum(quantidade for _, quantidade in contagens.values()) == 18

    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Confere matinal salvo." in html
    assert re.search(r'<th scope="rowgroup">Ala B</th><td class="numero">7</td>', html)
    assert re.search(r'<th scope="row">Total</th><td class="numero">18</td>', html)
    registro = RegistroDeAuditoria.objects.get(acao=Acao.PASSAGEM_SALVA)
    assert registro.detalhe == "Tópico 3, confere matinal: versão 1 salva."


def test_confere_noturno_conta_quem_esta_em_hospital(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    dados = _campos_do_confere(plantao_de_hoje, {**NOTURNO_DE_ONTEM, "C2": 2}) | {"em_hospital": "1"}
    client.post(_url(plantao_de_hoje, "confere-noturno"), dados)
    confere = Confere.objects.get(plantao=plantao_de_hoje)
    assert (confere.momento, confere.em_hospital) == (MomentoDoConfere.NOTURNO, 1)
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert re.search(r'<th scope="row">Nos alojamentos</th><td class="numero">17</td>', html)
    assert re.search(r'<th scope="row">Em hospital</th><td class="numero">1</td>', html)
    assert re.search(r'<th scope="row">Total</th><td class="numero">18</td>', html)
    registro = RegistroDeAuditoria.objects.get(acao=Acao.PASSAGEM_SALVA)
    assert registro.detalhe == "Tópico 12, confere noturno: versão 1 salva."


def test_confere_matinal_e_noturno_tem_versoes_separadas(plantao_de_hoje):
    """São partes diferentes da passagem: cada uma conta as suas versões, também na auditoria."""
    pedido = _pedido(plantao_de_hoje.coordenador)
    quantidades = {a.pk: 3 for a in Alojamento.objects.filter(ala__unidade=plantao_de_hoje.unidade_id)}
    for momento in (MomentoDoConfere.MATINAL, MomentoDoConfere.MATINAL, MomentoDoConfere.NOTURNO):
        acoes.salvar_confere(pedido, plantao_de_hoje, momento=momento, quantidades=quantidades)
    detalhes = RegistroDeAuditoria.objects.filter(acao=Acao.PASSAGEM_SALVA).order_by("id")
    assert list(detalhes.values_list("detalhe", flat=True)) == [
        "Tópico 3, confere matinal: versão 1 salva.",
        "Tópico 3, confere matinal: versão 2 salva.",
        "Tópico 12, confere noturno: versão 1 salva.",
    ]
    passagem = montar_passagem(plantao_de_hoje)
    assert (passagem.matinal.atual.numero_da_versao, passagem.noturno.atual.numero_da_versao) == (2, 1)


def test_confere_matinal_ignora_o_campo_de_hospital(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    dados = _campos_do_confere(plantao_de_hoje, NOTURNO_DE_ONTEM) | {"em_hospital": "2"}
    client.post(_url(plantao_de_hoje, "confere-matinal"), dados)
    assert Confere.objects.get(plantao=plantao_de_hoje).em_hospital == 0


@pytest.mark.parametrize(("alojamento", "valor"), [("A1", ""), ("B2", "100"), ("C1", "-1"), ("C2", "dois")])
def test_confere_recusa_alojamento_sem_numero_ou_fora_do_limite(
    client, entrar_como, plantao_de_hoje, alojamento, valor
):
    entrar_como("coordenador.piloto")
    dados = _campos_do_confere(plantao_de_hoje, {**NOTURNO_DE_ONTEM, alojamento: valor})
    resposta = client.post(_url(plantao_de_hoje, "confere-matinal"), dados)
    assert resposta.status_code == 200
    assert 'class="erro-do-campo"' in resposta.content.decode()
    assert not Confere.objects.filter(plantao=plantao_de_hoje).exists()
    assert not RegistroDeAuditoria.objects.filter(acao=Acao.PASSAGEM_SALVA).exists()


def test_acao_recusa_confere_sem_todos_os_alojamentos(ficticios, plantao_de_hoje):
    quantidades = {a.pk: 3 for a in Alojamento.objects.filter(ala__unidade=plantao_de_hoje.unidade_id)}
    quantidades.popitem()
    with pytest.raises(acoes.AcaoRecusada, match="todos os alojamentos"):
        acoes.salvar_confere(
            _pedido(plantao_de_hoje.coordenador),
            plantao_de_hoje,
            momento=MomentoDoConfere.MATINAL,
            quantidades=quantidades,
        )
    # Alojamento de outra unidade também não entra.
    outro = Alojamento.objects.filter(ala__unidade=ficticios.unidade_2).first()
    quantidades[outro.pk] = 1
    with pytest.raises(acoes.AcaoRecusada):
        acoes.salvar_confere(
            _pedido(plantao_de_hoje.coordenador),
            plantao_de_hoje,
            momento=MomentoDoConfere.MATINAL,
            quantidades=quantidades,
        )
    assert not ContagemNoAlojamento.objects.filter(confere__plantao=plantao_de_hoje).exists()


def test_conferencia_sem_integridade_conferida_exige_observacao(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    dados = {"na_unidade": "18", "fora_da_unidade": "0", "integridade_conferida": "nao"}
    resposta = client.post(_url(plantao_de_hoje, "conferencia"), dados)
    assert resposta.status_code == 200
    assert "Explique na observação por que a integridade física não foi conferida." in resposta.content.decode()
    assert not ConferenciaDeAdolescentes.objects.filter(plantao=plantao_de_hoje).exists()

    observacao = "Adolescente do alojamento C2 em atendimento médico; conferência às 8h."
    client.post(_url(plantao_de_hoje, "conferencia"), dados | {"observacao": observacao})
    conferencia = ConferenciaDeAdolescentes.objects.get(plantao=plantao_de_hoje)
    assert (conferencia.integridade_conferida, conferencia.observacao) == (False, observacao)
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert re.search(r"<dt>Integridade física conferida</dt>\s*<dd>Não</dd>", html)
    assert observacao in html


def test_conferencia_exige_a_resposta_da_integridade(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    resposta = client.post(_url(plantao_de_hoje, "conferencia"), {"na_unidade": "18", "fora_da_unidade": "0"})
    assert "Marque se a integridade física foi conferida." in resposta.content.decode()
    assert not ConferenciaDeAdolescentes.objects.filter(plantao=plantao_de_hoje).exists()


def test_conferencia_mostra_a_quantidade_final_e_libera_o_passo(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Para liberar o passo, falta:" in html
    assert "Fazer a conferência de adolescentes (tópico 17)." in html
    assert reverse("plantao:passo", args=[plantao_de_hoje.pk]) not in html

    dados = {"na_unidade": "17", "fora_da_unidade": "1", "integridade_conferida": "sim"}
    resposta = client.post(_url(plantao_de_hoje, "conferencia"), dados)
    assert resposta.url.endswith("#topico-17")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Conferência de adolescentes salva." in html
    assert "Para liberar o passo, falta:" not in html
    assert f'href="{reverse("plantao:passo", args=[plantao_de_hoje.pk])}"' in html
    assert "<strong>18</strong> (da conferência de adolescentes)" in html


def test_pendencias_podem_ser_escritas_e_apagadas_numa_versao_nova(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    texto = "Rádio 2 sem bateria reserva. Conferir a lista de visitas de amanhã."
    client.post(_url(plantao_de_hoje, "pendencias"), {"texto": texto})
    client.post(_url(plantao_de_hoje, "pendencias"), {"texto": "   "})
    salvas = PendenciasDaCoordenacao.objects.filter(plantao=plantao_de_hoje).order_by("id")
    assert list(salvas.values_list("texto", flat=True)) == [texto, ""]
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Nenhuma." in html
    assert texto in html  # Na versão anterior, que continua guardada.


@pytest.mark.parametrize("topico", ["conferencia", "pendencias"])
def test_textos_livres_da_passagem_mostram_o_aviso(client, entrar_como, plantao_de_hoje, topico):
    entrar_como("coordenador.piloto")
    assert AVISO_TEXTO_LIVRE in client.get(_url(plantao_de_hoje, topico)).content.decode()


def test_pendencias_do_plantao_anterior_aparecem_no_alto_do_plantao(client, entrar_como, plantao_de_hoje):
    entrar_como("agente.piloto")
    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "Pendências e orientações do plantão anterior" in html
    assert "Deixadas por Coordenador Fictício 2 da Unidade Piloto, em 15/01/2027 às 06:45" in html
    assert "confirmar com a equipe técnica o atendimento inicial" in html


def test_pendencias_apagadas_antes_do_passo_nao_aparecem_para_quem_chega(
    client, entrar_como, ficticios, plantao_de_hoje
):
    pedido = _pedido(plantao_de_hoje.coordenador)
    acoes.salvar_pendencias(pedido, plantao_de_hoje, texto="Orientação que depois foi retirada.")
    acoes.salvar_pendencias(pedido, plantao_de_hoje, texto="")
    _conferencia(plantao_de_hoje)
    acoes.registrar_passo(pedido, plantao_de_hoje, SENHA_DE_DESENVOLVIMENTO)
    novo = acoes.receber_plantao(
        _pedido(ficticios.usuarios["coordenador2.piloto"]),
        plantao_de_hoje,
        efetivo_previsto=12,
        efetivo_presente=11,
        li_o_livro=True,
        senha=SENHA_DE_DESENVOLVIMENTO,
    )
    assert pendencias_deixadas_para(novo) is None
    entrar_como("agente.piloto")
    html = client.get(novo.get_absolute_url()).content.decode()
    assert "Pendências e orientações do plantão anterior" not in html
    assert "Orientação que depois foi retirada." not in html


# Bloqueio no passo e no recebo --------------------------------------------------------


def test_depois_do_passo_a_passagem_nao_aceita_mais_mudancas(client, entrar_como, plantao_de_hoje):
    _conferencia(plantao_de_hoje)
    entrar_como("coordenador.piloto")
    client.post(reverse("plantao:passo", args=[plantao_de_hoje.pk]), {"senha": "Plantao-Ficticio-2027"})
    assert montar_passagem(plantao_de_hoje).bloqueada

    for topico in ("efetivo", "confere-matinal", "conferencia", "pendencias"):
        resposta = client.get(_url(plantao_de_hoje, topico), follow=True)
        assert resposta.redirect_chain[-1][0] == plantao_de_hoje.get_absolute_url()
        assert acoes.MENSAGEM_PASSAGEM_BLOQUEADA in resposta.content.decode()
    client.post(_url(plantao_de_hoje, "efetivo"), {"na_unidade": "1", "fora_da_unidade": "0"})
    assert not EfetivoNaAssuncao.objects.filter(plantao=plantao_de_hoje).exists()
    assert ConferenciaDeAdolescentes.objects.filter(plantao=plantao_de_hoje).count() == 1

    html = client.get(plantao_de_hoje.get_absolute_url()).content.decode()
    assert "/passagem/" not in html
    assert "A passagem está bloqueada: correção, só por adendo." in html


@pytest.mark.parametrize("parte", ["efetivo", "confere", "conferencia", "pendencias"])
def test_acoes_recusam_mudar_passagem_ja_recebida(plantoes, parte):
    ontem = plantoes.anteriores[-1]
    contagem = RegistroDeAuditoria.objects.count()
    with pytest.raises(acoes.AcaoRecusada, match="já foi recebido"):
        _salvar_parte(parte, _pedido(ontem.coordenador), ontem)
    assert RegistroDeAuditoria.objects.count() == contagem


@pytest.mark.parametrize("parte", ["efetivo", "confere", "conferencia", "pendencias"])
def test_acoes_recusam_mudar_passagem_depois_do_passo(plantao_de_hoje, parte):
    """Mesmo fora das telas (ou se o passo sair no meio do preenchimento), a ação confere o bloqueio."""
    _conferencia(plantao_de_hoje)
    pedido = _pedido(plantao_de_hoje.coordenador)
    acoes.registrar_passo(pedido, plantao_de_hoje, SENHA_DE_DESENVOLVIMENTO)
    contagem = RegistroDeAuditoria.objects.count()
    with pytest.raises(acoes.AcaoRecusada) as recusa:
        _salvar_parte(parte, pedido, plantao_de_hoje)
    assert str(recusa.value) == acoes.MENSAGEM_PASSAGEM_BLOQUEADA
    assert RegistroDeAuditoria.objects.count() == contagem


@pytest.mark.parametrize("identificacao", ["coordenador2.piloto", "agente.piloto", "direcao.piloto", "coordenador.u2"])
def test_so_o_coordenador_do_plantao_preenche_mesmo_fora_das_telas(ficticios, plantao_de_hoje, identificacao):
    with pytest.raises(PermissionDenied):
        acoes.salvar_efetivo(
            _pedido(ficticios.usuarios[identificacao]), plantao_de_hoje, na_unidade=1, fora_da_unidade=0
        )
    with pytest.raises(PermissionDenied):
        acoes.salvar_pendencias(_pedido(ficticios.usuarios[identificacao]), plantao_de_hoje, texto="x")
    assert not EfetivoNaAssuncao.objects.filter(plantao=plantao_de_hoje).exists()
    assert not PendenciasDaCoordenacao.objects.filter(plantao=plantao_de_hoje).exists()
