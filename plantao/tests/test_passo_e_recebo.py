"""
Passo, recebo, adendo e passo atrasado (seção 4.2, tópico 17, e docs/decisoes.md).

- "Passo": quem passa confirma com a senha, só com a conferência de
  adolescentes feita. A passagem fica bloqueada.
- "Recebo": quem chega confirma com a senha e abre o seu plantão na hora.
  "Recebo com ressalva" vira aviso para a direção. Sem o passo, quem chega
  recebe escrevendo o motivo, e a direção recebe um aviso.
- A senha errada conta para o bloqueio da entrada; na 5ª, a pessoa sai.
- Adendo, só depois do bloqueio e só de quem passou ou recebeu.
- Passo atrasado: quem saiu sem o passo registra depois, uma vez, como adendo.
- A assinatura em papel no Livro de Ocorrências continua.
"""

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client, RequestFactory
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros import entrada
from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
from cadastros.models import ControleDeEntrada, Usuario
from plantao import acoes
from plantao.consultas import montar_passagem
from plantao.models import Adendo, Inconsistencia, Passo, Plantao, TipoDeAdendo, TipoDeInconsistencia

pytestmark = pytest.mark.django_db

SENHA = SENHA_DE_DESENVOLVIMENTO
SENHA_ERRADA = "senha-que-ninguem-tem"
AVISO_DO_LIVRO = "A assinatura em papel continua."


def _pedido(usuario):
    request = RequestFactory().post("/")
    request.user = usuario
    return request


def _fazer_a_conferencia(plantao):
    acoes.salvar_conferencia(
        _pedido(plantao.coordenador),
        plantao,
        na_unidade=18,
        fora_da_unidade=0,
        integridade_conferida=True,
    )


def _passo(client, plantao, senha=SENHA):
    return client.post(reverse("plantao:passo", args=[plantao.pk]), {"senha": senha})


def _receber(client, plantao, **outros):
    dados = {"efetivo_previsto": "12", "efetivo_presente": "11", "li_o_livro": "on", "senha": SENHA}
    dados.update(outros)
    return client.post(reverse("plantao:receber", args=[plantao.pk]), dados)


def _passado_pelo_coordenador(client, entrar_como, plantao):
    """O coordenador de hoje faz a conferência e o passo."""
    _fazer_a_conferencia(plantao)
    entrar_como("coordenador.piloto")
    assert _passo(client, plantao).status_code == 302
    assert Passo.objects.filter(plantao=plantao).exists()


def _recebido_sem_passo(client, entrar_como, plantao, motivo="O coordenador saiu sem o passo."):
    entrar_como("coordenador2.piloto")
    resposta = _receber(client, plantao, motivo_sem_passo=motivo)
    assert resposta.status_code == 302
    return Plantao.objects.get(anterior=plantao)


def _html(resposta):
    return resposta.content.decode()


# Passo -------------------------------------------------------------------------------


def test_sem_a_conferencia_o_passo_nao_abre(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    resposta = client.get(reverse("plantao:passo", args=[plantao_de_hoje.pk]), follow=True)
    assert resposta.redirect_chain[-1][0] == plantao_de_hoje.get_absolute_url()
    assert (
        "Ainda não dá para fazer o passo. Falta: Fazer a conferência de adolescentes (tópico 17)."
        in _html(resposta)
    )
    _passo(client, plantao_de_hoje)
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()


def test_acao_tambem_exige_a_conferencia(plantao_de_hoje):
    with pytest.raises(acoes.AcaoRecusada, match="Fazer a conferência de adolescentes"):
        acoes.registrar_passo(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, SENHA)
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()


def test_pagina_do_passo_mostra_a_passagem_e_o_aviso_do_livro(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    entrar_como("coordenador.piloto")
    html = _html(client.get(reverse("plantao:passo", args=[plantao_de_hoje.pk])))
    assert "Confirmar o passo" in html
    assert "17. Passagem" in html
    assert html.count(AVISO_DO_LIVRO) == 1, "o aviso aparece uma vez, junto da senha"
    assert "até o DEGASE decidir de outro modo" in html
    assert 'autocomplete="current-password"' in html


def test_passo_com_a_senha_bloqueia_a_passagem(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    coordenador = entrar_como("coordenador.piloto")
    resposta = _passo(client, plantao_de_hoje)
    assert resposta.status_code == 302
    assert resposta.url == plantao_de_hoje.get_absolute_url()

    passo = Passo.objects.get(plantao=plantao_de_hoje)
    assert passo.coordenador == coordenador
    assert montar_passagem(plantao_de_hoje).bloqueada
    plantao_de_hoje.refresh_from_db()
    assert plantao_de_hoje.aberto  # Continua aberto até o recebo.

    html = _html(client.get(resposta.url))
    assert "Passo confirmado. A passagem está bloqueada e aguarda o recebo de quem chega." in html
    assert "Passada, aguardando o recebo" in html
    assert "Confirmado por Coordenador Fictício da Unidade Piloto em 15/01/2027 às 10:00." in html
    registro = RegistroDeAuditoria.objects.get(acao=Acao.PASSO)
    assert registro.usuario == coordenador
    assert registro.detalhe == "Quem passa confirmou com a senha. A passagem ficou bloqueada."
    assert registro.objeto_descricao == f"Passo do plantão nº {plantao_de_hoje.pk}"
    assert registro.unidade == plantao_de_hoje.unidade


def test_passo_com_senha_errada_nao_confirma(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    coordenador = entrar_como("coordenador.piloto")
    resposta = _passo(client, plantao_de_hoje, SENHA_ERRADA)
    assert resposta.status_code == 200
    html = _html(resposta)
    assert entrada.MENSAGEM_SENHA_ERRADA in html
    assert SENHA_ERRADA not in html
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()
    registro = RegistroDeAuditoria.objects.get(acao=Acao.CONFIRMACAO_RECUSADA)
    assert registro.usuario == coordenador
    assert registro.detalhe == "Senha errada ao confirmar o passo (1 de 5)."


def test_senha_vazia_nem_chega_a_ser_conferida(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    entrar_como("coordenador.piloto")
    resposta = _passo(client, plantao_de_hoje, "")
    assert resposta.status_code == 200
    assert not RegistroDeAuditoria.objects.filter(acao=Acao.CONFIRMACAO_RECUSADA).exists()


def test_quinta_senha_errada_tira_do_sistema_e_bloqueia_a_entrada(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    coordenador = entrar_como("coordenador.piloto")
    for _ in range(4):
        assert _passo(client, plantao_de_hoje, SENHA_ERRADA).status_code == 200
    resposta = _passo(client, plantao_de_hoje, SENHA_ERRADA)
    assert resposta.status_code == 302
    assert resposta.url == reverse("entrar")

    html = _html(client.get(resposta.url))
    assert (
        "Senha errada 5 vezes seguidas. Por segurança, você saiu do sistema, e a entrada fica "
        "bloqueada até 10:15."
    ) in html
    assert client.get(reverse("inicio")).status_code == 302  # Saiu do sistema.
    # Nem com a senha certa entra de novo, até o bloqueio acabar.
    resposta = client.post(reverse("entrar"), {"username": "coordenador.piloto", "password": SENHA})
    assert resposta.status_code == 200
    assert "Entrada bloqueada até 10:15" in _html(resposta)
    acoes_registradas = list(
        RegistroDeAuditoria.objects.filter(usuario=coordenador).order_by("id").values_list("acao", flat=True)
    )
    assert acoes_registradas[-3:] == [Acao.CONFIRMACAO_RECUSADA, Acao.BLOQUEIO, Acao.SAIDA]
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()


def test_durante_o_bloqueio_nem_a_senha_certa_confirma(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    entrar_como("coordenador.piloto")
    # Alguém errou 5 vezes a senha desta identificação na tela de entrar.
    outro_navegador = Client()
    for _ in range(5):
        outro_navegador.post(reverse("entrar"), {"username": "coordenador.piloto", "password": "x"})

    resposta = _passo(client, plantao_de_hoje)
    assert resposta.status_code == 200
    assert "A sua entrada está bloqueada até 10:15" in _html(resposta)
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()
    assert RegistroDeAuditoria.objects.filter(
        acao=Acao.CONFIRMACAO_RECUSADA,
        detalhe="Tentativa de confirmar o passo durante o bloqueio da entrada.",
    ).exists()


def test_senha_certa_zera_a_contagem_de_senhas_erradas(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    entrar_como("coordenador.piloto")
    for _ in range(4):
        _passo(client, plantao_de_hoje, SENHA_ERRADA)
    _passo(client, plantao_de_hoje)
    assert Passo.objects.filter(plantao=plantao_de_hoje).exists()
    assert ControleDeEntrada.objects.get().falhas_seguidas == 0


def test_a_senha_nunca_fica_guardada(client, entrar_como, plantao_de_hoje):
    _fazer_a_conferencia(plantao_de_hoje)
    entrar_como("coordenador.piloto")
    resposta = _passo(client, plantao_de_hoje, SENHA_ERRADA)
    assert resposta.wsgi_request.sensitive_post_parameters == ("senha",)
    for registro in RegistroDeAuditoria.objects.all():
        assert SENHA_ERRADA not in f"{registro.detalhe} {registro.objeto_descricao}"


def test_passo_feito_nao_se_repete(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    resposta = client.get(reverse("plantao:passo", args=[plantao_de_hoje.pk]), follow=True)
    assert acoes.MENSAGEM_PASSAGEM_BLOQUEADA in _html(resposta)
    with pytest.raises(acoes.AcaoRecusada):
        acoes.registrar_passo(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, SENHA)
    assert Passo.objects.filter(plantao=plantao_de_hoje).count() == 1


@pytest.mark.parametrize("identificacao", ["coordenador2.piloto", "agente.piloto", "direcao.piloto", "coordenador.u2"])
def test_so_o_coordenador_do_plantao_faz_o_passo_mesmo_fora_das_telas(ficticios, plantao_de_hoje, identificacao):
    _fazer_a_conferencia(plantao_de_hoje)
    with pytest.raises(PermissionDenied):
        acoes.registrar_passo(_pedido(ficticios.usuarios[identificacao]), plantao_de_hoje, SENHA)
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()


# Recebo ------------------------------------------------------------------------------


def test_receber_depois_do_passo_abre_o_plantao_de_quem_chega(client, entrar_como, plantao_de_hoje, relogio):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    relogio.adiantar(minutes=10)
    quem_chega = entrar_como("coordenador2.piloto")
    resposta = _receber(client, plantao_de_hoje)

    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    assert resposta.status_code == 302
    assert resposta.url == novo.get_absolute_url()
    assert novo.coordenador == quem_chega
    assert novo.cargo_do_coordenador == "Agente socioeducativo"
    assert (novo.efetivo_previsto, novo.efetivo_presente) == (12, 11)
    assert novo.assumido_em == relogio.agora == novo.leu_o_livro_em
    assert (novo.escala_horas, novo.escala_regime) == (24, "24x72")
    assert not novo.recebido_sem_passo
    assert not novo.inconsistencias.exists()
    plantao_de_hoje.refresh_from_db()
    assert not plantao_de_hoje.aberto
    assert plantao_de_hoje.passado_em == relogio.agora

    html = _html(client.get(resposta.url))
    assert "Plantão recebido. O seu plantão está aberto." in html
    assert f"pelo recebo do <a href=\"{plantao_de_hoje.get_absolute_url()}\">plantão de 15/01/2027</a>" in html
    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    assert "Passada e recebida" in html
    assert "Confirmado por Coordenador Fictício 2 da Unidade Piloto em 15/01/2027 às 10:10." in html

    recebo = RegistroDeAuditoria.objects.get(acao=Acao.RECEBO)
    assert recebo.usuario == quem_chega
    assert recebo.detalhe == "Quem recebe confirmou com a senha."
    assert recebo.objeto_id == str(plantao_de_hoje.pk)
    abertura = RegistroDeAuditoria.objects.get(acao=Acao.ABERTURA_DE_PLANTAO)
    assert abertura.objeto_id == str(novo.pk)
    assert abertura.detalhe.startswith(f"Assumiu pelo recebo do plantão nº {plantao_de_hoje.pk}.")


def test_pagina_do_recebo_mostra_a_passagem_e_o_aviso_do_livro(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador2.piloto")
    html = _html(client.get(reverse("plantao:receber", args=[plantao_de_hoje.pk])))
    assert "Confirmar o recebo" in html
    assert "Feito por Coordenador Fictício da Unidade Piloto em 15/01/2027 às 10:00" in html
    assert "17. Passagem" in html
    assert html.count(AVISO_DO_LIVRO) == 1, "o aviso aparece uma vez, junto da senha"
    assert "Recebo com ressalva (se houver)" in html
    assert "Motivo de receber sem o passo" not in html


def test_pendencias_deixadas_aparecem_para_quem_recebe(client, entrar_como, plantao_de_hoje):
    texto = "Conferir o extintor do corredor da ala C, com a validade vencendo."
    acoes.salvar_pendencias(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, texto=texto)
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador2.piloto")
    _receber(client, plantao_de_hoje)
    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    html = _html(client.get(novo.get_absolute_url()))
    assert "Pendências e orientações do plantão anterior" in html
    assert texto in html


def test_recebo_com_ressalva_vira_aviso_para_a_direcao(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    quem_chega = entrar_como("coordenador2.piloto")
    ressalva = "Na conferência conjunta, o alojamento B2 tinha 1 adolescente a menos que o confere."
    _receber(client, plantao_de_hoje, ressalva=f"  {ressalva}  ")

    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    aviso = Inconsistencia.objects.get(plantao=novo)
    assert (aviso.tipo, aviso.texto, aviso.registrada_por) == (TipoDeInconsistencia.RESSALVA, ressalva, quem_chega)
    registro = RegistroDeAuditoria.objects.get(acao=Acao.INCONSISTENCIA)
    assert registro.detalhe == "Recebo com ressalva: aviso enviado à direção da unidade."
    assert ressalva not in registro.detalhe + registro.objeto_descricao

    entrar_como("direcao.piloto")
    html = _html(client.get(reverse("inicio")))
    assert "Recebo com ressalva" in html
    assert ressalva in html
    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    assert "Recebo com ressalva:" in html
    assert ressalva in html


def test_sem_o_passo_quem_chega_precisa_escrever_o_motivo(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador2.piloto")
    html = _html(client.get(reverse("plantao:receber", args=[plantao_de_hoje.pk])))
    assert "O passo deste plantão não foi feito." in html
    assert "Motivo de receber sem o passo" in html

    resposta = _receber(client, plantao_de_hoje)
    assert resposta.status_code == 200
    assert "Este campo é obrigatório." in _html(resposta)
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()
    # Com o formulário incompleto, a senha nem é conferida.
    assert not RegistroDeAuditoria.objects.filter(acao=Acao.CONFIRMACAO_RECUSADA).exists()


def test_receber_sem_o_passo_avisa_a_direcao(client, entrar_como, plantao_de_hoje):
    motivo = "O coordenador saiu para acompanhar um adolescente ao hospital e não voltou a tempo."
    novo = _recebido_sem_passo(client, entrar_como, plantao_de_hoje, motivo)
    assert novo.recebido_sem_passo
    aviso = Inconsistencia.objects.get(plantao=novo)
    assert (aviso.tipo, aviso.texto) == (TipoDeInconsistencia.SEM_PASSO, motivo)
    assert RegistroDeAuditoria.objects.get(acao=Acao.RECEBO).detalhe == (
        "Quem recebe confirmou com a senha, sem o passo de quem saiu."
    )
    assert RegistroDeAuditoria.objects.get(acao=Acao.INCONSISTENCIA).detalhe == (
        "Recebido sem o passo: aviso enviado à direção da unidade."
    )
    passagem = montar_passagem(plantao_de_hoje)
    assert passagem.bloqueada and passagem.situacao == "Recebida sem o passo"

    assert passagem.motivo_sem_passo.texto == motivo

    entrar_como("direcao.piloto")
    html = _html(client.get(reverse("inicio")))
    assert "Recebido sem o passo" in html
    assert motivo in html
    html = _html(client.get(novo.get_absolute_url()))
    assert "Recebido sem o passo" in html
    # A passagem de quem saiu também mostra o motivo, junto do recebo.
    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    assert "Recebido sem o passo. Motivo:" in html
    assert motivo in html


def test_ressalva_e_motivo_juntos_geram_dois_avisos(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador2.piloto")
    _receber(client, plantao_de_hoje, motivo_sem_passo="Saiu sem o passo.", ressalva="Livro sem assinatura.")
    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    assert sorted(novo.inconsistencias.values_list("tipo", flat=True)) == [
        TipoDeInconsistencia.RESSALVA,
        TipoDeInconsistencia.SEM_PASSO,
    ]


def test_coordenador_nao_recebe_o_proprio_plantao_sem_o_passo(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    resposta = client.get(reverse("plantao:receber", args=[plantao_de_hoje.pk]), follow=True)
    assert acoes.MENSAGEM_PROPRIO_PLANTAO_SEM_PASSO in _html(resposta)
    _receber(client, plantao_de_hoje, motivo_sem_passo="Tentativa.")
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()
    with pytest.raises(acoes.AcaoRecusada, match="faça o passo antes de receber"):
        acoes.receber_plantao(
            _pedido(plantao_de_hoje.coordenador),
            plantao_de_hoje,
            efetivo_previsto=12,
            efetivo_presente=12,
            li_o_livro=True,
            senha=SENHA,
            motivo_sem_passo="Tentativa.",
        )


@pytest.mark.parametrize("motivo", ["", "   "])
def test_acao_de_receber_sem_o_passo_tambem_exige_o_motivo(ficticios, plantao_de_hoje, motivo):
    """Mesmo fora da tela, ninguém recebe sem o passo e sem escrever o motivo."""
    with pytest.raises(acoes.AcaoRecusada) as recusa:
        acoes.receber_plantao(
            _pedido(ficticios.usuarios["coordenador2.piloto"]),
            plantao_de_hoje,
            efetivo_previsto=12,
            efetivo_presente=11,
            li_o_livro=True,
            senha=SENHA,
            motivo_sem_passo=motivo,
        )
    assert str(recusa.value) == acoes.MENSAGEM_FALTA_O_MOTIVO
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()


def test_numa_dobra_o_mesmo_coordenador_passa_e_recebe(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    resposta = _receber(client, plantao_de_hoje)
    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    assert resposta.url == novo.get_absolute_url()
    assert novo.coordenador == plantao_de_hoje.coordenador


def test_plantao_ja_recebido_nao_se_recebe_de_novo(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador2.piloto")
    _receber(client, plantao_de_hoje)
    novo = Plantao.objects.get(anterior=plantao_de_hoje)

    entrar_como("coordenador.piloto")
    resposta = client.get(reverse("plantao:receber", args=[plantao_de_hoje.pk]), follow=True)
    assert resposta.redirect_chain[-1][0] == novo.get_absolute_url()
    assert (
        "Este plantão já foi recebido por Coordenador Fictício 2 da Unidade Piloto em 15/01/2027 às 10:00."
        in _html(resposta)
    )
    _receber(client, plantao_de_hoje)
    assert Plantao.objects.filter(anterior=plantao_de_hoje).count() == 1
    with pytest.raises(acoes.PlantaoJaRecebido):
        acoes.receber_plantao(
            _pedido(plantao_de_hoje.coordenador),
            plantao_de_hoje,
            efetivo_previsto=12,
            efetivo_presente=12,
            li_o_livro=True,
            senha=SENHA,
        )


def test_recebo_com_senha_errada_nao_abre_o_plantao(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador2.piloto")
    resposta = _receber(client, plantao_de_hoje, senha=SENHA_ERRADA, ressalva="Ressalva digitada.")
    assert resposta.status_code == 200
    html = _html(resposta)
    assert entrada.MENSAGEM_SENHA_ERRADA in html
    assert "Ressalva digitada." in html  # O que a pessoa digitou não se perde.
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()
    assert not Inconsistencia.objects.exists()
    assert RegistroDeAuditoria.objects.get(acao=Acao.CONFIRMACAO_RECUSADA).detalhe == (
        "Senha errada ao confirmar o recebo (1 de 5)."
    )


def test_recebo_exige_marcar_a_leitura_do_livro(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador2.piloto")
    resposta = _receber(client, plantao_de_hoje, li_o_livro="")
    assert (
        "Para receber o plantão, marque que leu o Livro de Ocorrências e a passagem anterior."
        in _html(resposta)
    )
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()


def test_passo_feito_enquanto_quem_chega_preenchia_sem_ele(
    client, entrar_como, plantao_de_hoje, monkeypatch
):
    """O passo sai no meio do recebo: a tela volta com a situação nova, sem perder o digitado."""
    _fazer_a_conferencia(plantao_de_hoje)
    conferir_de_verdade = entrada.confirmar_com_senha

    def passo_no_meio(request, senha, *, para):
        conferir_de_verdade(request, senha, para=para)
        Passo.objects.create(plantao=plantao_de_hoje, coordenador=plantao_de_hoje.coordenador)

    monkeypatch.setattr(entrada, "confirmar_com_senha", passo_no_meio)
    entrar_como("coordenador2.piloto")
    resposta = _receber(client, plantao_de_hoje, motivo_sem_passo="Saiu sem o passo.", ressalva="Anotação.")
    assert resposta.status_code == 200
    html = _html(resposta)
    assert acoes.MENSAGEM_SITUACAO_MUDOU in html
    assert "Motivo de receber sem o passo" not in html
    assert "Anotação." in html
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()

    monkeypatch.setattr(entrada, "confirmar_com_senha", conferir_de_verdade)
    _receber(client, plantao_de_hoje, ressalva="Anotação.")
    novo = Plantao.objects.get(anterior=plantao_de_hoje)
    assert not novo.recebido_sem_passo


def test_unidade_desativada_nao_recebe_plantao(client, entrar_como, ficticios, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    ficticios.piloto.ativa = False
    ficticios.piloto.save()
    entrar_como("coordenador2.piloto")
    resposta = client.get(reverse("plantao:receber", args=[plantao_de_hoje.pk]), follow=True)
    assert "Esta unidade está desativada. Procure a TI." in _html(resposta)
    with pytest.raises(acoes.AcaoRecusada, match="desativada"):
        acoes.receber_plantao(
            _pedido(ficticios.usuarios["coordenador2.piloto"]),
            plantao_de_hoje,
            efetivo_previsto=12,
            efetivo_presente=12,
            li_o_livro=True,
            senha=SENHA,
        )
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()


@pytest.mark.parametrize("identificacao", ["agente.piloto", "direcao.piloto", "tecnica.piloto", "coordenador.u2"])
def test_so_coordenador_da_unidade_recebe_mesmo_fora_das_telas(ficticios, plantao_de_hoje, identificacao):
    with pytest.raises(PermissionDenied):
        acoes.receber_plantao(
            _pedido(ficticios.usuarios[identificacao]),
            plantao_de_hoje,
            efetivo_previsto=12,
            efetivo_presente=12,
            li_o_livro=True,
            senha=SENHA,
            motivo_sem_passo="Tentativa.",
        )
    assert not Plantao.objects.filter(anterior=plantao_de_hoje).exists()


# Adendo ------------------------------------------------------------------------------


def _adendo(client, plantao, texto="Correção: o confere noturno foi às 22h10, e não às 22h."):
    return client.post(reverse("plantao:adendo", args=[plantao.pk]), {"texto": texto})


def test_antes_do_bloqueio_nao_ha_adendo(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    assert "Escrever adendo" not in html
    assert _adendo(client, plantao_de_hoje).status_code == 403
    assert not Adendo.objects.filter(plantao=plantao_de_hoje).exists()


def test_quem_passou_escreve_adendo_depois_do_passo(client, entrar_como, plantao_de_hoje, relogio):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    relogio.adiantar(minutes=3)
    texto = "Correção: o confere noturno foi às 22h10, e não às 22h."
    resposta = _adendo(client, plantao_de_hoje, texto)
    assert resposta.status_code == 302
    assert resposta.url == f"{plantao_de_hoje.get_absolute_url()}#adendos"

    adendo = Adendo.objects.get(plantao=plantao_de_hoje)
    assert (adendo.texto, adendo.autor, adendo.tipo) == (texto, plantao_de_hoje.coordenador, TipoDeAdendo.CORRECAO)
    assert adendo.criado_em == relogio.agora
    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    assert "Adendo registrado." in html
    assert texto in html
    assert "15/01/2027 às 10:03" in html
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ADENDO)
    assert registro.detalhe == "Correção da passagem por adendo."
    assert "22h10" not in registro.detalhe + registro.objeto_descricao


def test_quem_recebeu_tambem_escreve_adendo(client, entrar_como, plantao_de_hoje):
    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador2.piloto")
    assert _adendo(client, plantao_de_hoje).status_code == 403  # Ainda não recebeu.
    _receber(client, plantao_de_hoje)
    assert _adendo(client, plantao_de_hoje).status_code == 302
    assert Adendo.objects.filter(plantao=plantao_de_hoje).count() == 1


def test_outro_coordenador_da_unidade_nao_escreve_adendo(client, ficticios, plantoes):
    # Ontem, o coordenador 4 passou e o coordenador da Unidade Piloto recebeu.
    # O coordenador 2 é da unidade, mas não passou nem recebeu.
    ontem = plantoes.anteriores[-1]
    terceiro = ficticios.usuarios["coordenador2.piloto"]
    assert terceiro not in (ontem.coordenador, ontem.seguinte.coordenador)
    client.force_login(terceiro)
    html = _html(client.get(ontem.get_absolute_url()))
    assert "Escrever adendo" not in html
    assert _adendo(client, ontem).status_code == 403
    # Mesmo com o adendo em branco, a recusa vem antes: não há formulário para mostrar.
    assert _adendo(client, ontem, "   ").status_code == 403
    assert not Adendo.objects.exists()
    with pytest.raises(PermissionDenied):
        acoes.registrar_adendo(_pedido(terceiro), ontem, "Tentativa.")


def test_adendo_vazio_e_recusado(client, entrar_como, plantoes):
    entrar_como("coordenador.piloto")
    ontem = plantoes.anteriores[-1]
    resposta = _adendo(client, ontem, "   ")
    assert resposta.status_code == 200
    assert "Este campo é obrigatório." in _html(resposta)
    assert not Adendo.objects.exists()


# Passo atrasado ---------------------------------------------------------------------


def test_quem_saiu_sem_o_passo_registra_o_passo_atrasado(client, entrar_como, plantao_de_hoje, relogio):
    _recebido_sem_passo(client, entrar_como, plantao_de_hoje)
    relogio.adiantar(minutes=20)
    coordenador = entrar_como("coordenador.piloto")
    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    endereco = reverse("plantao:passo_atrasado", args=[plantao_de_hoje.pk])
    assert f'href="{endereco}"' in html

    html = _html(client.get(endereco))
    assert "Coordenador Fictício 2 da Unidade Piloto recebeu o plantão em 15/01/2027 às 10:00" in html
    assert AVISO_DO_LIVRO in html

    resposta = client.post(endereco, {"senha": SENHA, "observacao": "Saí às pressas para o hospital."})
    assert resposta.url == f"{plantao_de_hoje.get_absolute_url()}#adendos"
    adendo = Adendo.objects.get(plantao=plantao_de_hoje)
    assert (adendo.tipo, adendo.autor) == (TipoDeAdendo.PASSO_ATRASADO, coordenador)
    assert adendo.texto == "Saí às pressas para o hospital."
    assert adendo.criado_em == relogio.agora
    assert not Passo.objects.filter(plantao=plantao_de_hoje).exists()  # A passagem não muda.

    html = _html(client.get(plantao_de_hoje.get_absolute_url()))
    assert "Passo atrasado registrado como adendo." in html
    assert "Recebida sem o passo; o passo foi registrado depois, com atraso" in html
    assert "Quem saiu confirmou o passo com a senha depois do recebo." in html
    assert f'href="{endereco}"' not in html
    registro = RegistroDeAuditoria.objects.get(acao=Acao.PASSO)
    assert registro.detalhe == "Passo atrasado: quem saiu confirmou com a senha depois do recebo."
    assert "hospital" not in registro.detalhe + registro.objeto_descricao


def test_passo_atrasado_so_uma_vez(client, entrar_como, plantao_de_hoje):
    _recebido_sem_passo(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador.piloto")
    endereco = reverse("plantao:passo_atrasado", args=[plantao_de_hoje.pk])
    client.post(endereco, {"senha": SENHA})
    resposta = client.get(endereco, follow=True)
    assert acoes.MENSAGEM_PASSO_ATRASADO_REPETIDO in _html(resposta)
    client.post(endereco, {"senha": SENHA})
    assert Adendo.objects.filter(plantao=plantao_de_hoje).count() == 1
    with pytest.raises(acoes.AcaoRecusada, match="já foi registrado"):
        acoes.registrar_passo_atrasado(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, SENHA)


def test_passo_atrasado_com_senha_errada_nao_entra(client, entrar_como, plantao_de_hoje):
    _recebido_sem_passo(client, entrar_como, plantao_de_hoje)
    entrar_como("coordenador.piloto")
    resposta = client.post(
        reverse("plantao:passo_atrasado", args=[plantao_de_hoje.pk]), {"senha": SENHA_ERRADA}
    )
    assert resposta.status_code == 200
    assert entrada.MENSAGEM_SENHA_ERRADA in _html(resposta)
    assert not Adendo.objects.exists()
    assert RegistroDeAuditoria.objects.get(acao=Acao.CONFIRMACAO_RECUSADA).detalhe == (
        "Senha errada ao registrar o passo atrasado (1 de 5)."
    )


def test_antes_do_recebo_nao_ha_passo_atrasado(client, entrar_como, plantao_de_hoje):
    entrar_como("coordenador.piloto")
    resposta = client.get(reverse("plantao:passo_atrasado", args=[plantao_de_hoje.pk]), follow=True)
    assert "Este plantão ainda não foi recebido: faça o passo normalmente." in _html(resposta)
    with pytest.raises(acoes.AcaoRecusada, match="ainda não foi recebido"):
        acoes.registrar_passo_atrasado(_pedido(plantao_de_hoje.coordenador), plantao_de_hoje, SENHA)


def test_com_o_passo_feito_nao_ha_passo_atrasado(client, plantoes):
    ontem = plantoes.anteriores[-1]
    client.force_login(ontem.coordenador)
    resposta = client.get(reverse("plantao:passo_atrasado", args=[ontem.pk]), follow=True)
    assert "O passo deste plantão já foi feito antes do recebo." in _html(resposta)
    with pytest.raises(acoes.AcaoRecusada, match="já foi feito"):
        acoes.registrar_passo_atrasado(_pedido(ontem.coordenador), ontem, SENHA)


def test_quem_recebeu_nao_registra_o_passo_atrasado(client, entrar_como, plantao_de_hoje):
    _recebido_sem_passo(client, entrar_como, plantao_de_hoje)
    resposta = client.get(reverse("plantao:passo_atrasado", args=[plantao_de_hoje.pk]))
    assert resposta.status_code == 403
    with pytest.raises(PermissionDenied):
        acoes.registrar_passo_atrasado(
            _pedido(Usuario.objects.get(identificacao_funcional="coordenador2.piloto")), plantao_de_hoje, SENHA
        )


# Página inicial -----------------------------------------------------------------------


def test_pagina_inicial_mostra_o_passo_e_o_botao_de_receber(client, entrar_como, plantao_de_hoje):
    receber = reverse("plantao:receber", args=[plantao_de_hoje.pk])
    entrar_como("coordenador.piloto")
    assert receber not in _html(client.get(reverse("inicio")))
    entrar_como("coordenador2.piloto")
    assert f'href="{receber}"' in _html(client.get(reverse("inicio")))

    _passado_pelo_coordenador(client, entrar_como, plantao_de_hoje)
    html = _html(client.get(reverse("inicio")))
    assert "Passo feito" in html
    assert "A passagem aguarda o recebo de quem chega." in html
    assert f'href="{receber}"' in html  # Numa dobra, quem passou também recebe.
    entrar_como("agente.piloto")
    html = _html(client.get(reverse("inicio")))
    assert "Passo feito" in html
    assert receber not in html
