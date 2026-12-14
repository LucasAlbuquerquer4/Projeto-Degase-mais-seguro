"""
Testes da área de administração (seção 2: só o Administrador (TI) entra).

Os formulários são lidos e enviados como um navegador faria.
"""

import pytest
from django.urls import reverse

from cadastros.models import Fase, MudancaDeFase, TipoDeUnidade, Unidade, Usuario
from config.tests.formularios import campos_do_formulario

pytestmark = pytest.mark.django_db

OUTROS_PERFIS = [
    "agente.piloto",
    "coordenador.piloto",
    "central.dimon",
    "tecnica.piloto",
    "direcao.piloto",
    "coosint",
    "estatistica",
]


def test_administrador_entra_e_ve_so_os_cadastros(client, entrar_como):
    entrar_como("admin.ti")
    resposta = client.get(reverse("admin:index"))
    html = resposta.content.decode()
    assert resposta.status_code == 200
    for titulo in ["Unidades", "Alas", "Usuários"]:
        assert titulo in html
    assert "Grupos" not in html


@pytest.mark.parametrize("identificacao", OUTROS_PERFIS)
@pytest.mark.parametrize("pagina", ["admin:index", "admin:cadastros_unidade_changelist"])
def test_outros_perfis_nao_entram_na_administracao(client, entrar_como, identificacao, pagina):
    entrar_como(identificacao)
    resposta = client.get(reverse(pagina), follow=True)
    assert resposta.status_code == 403
    assert "Sem permissão" in resposta.content.decode()


def test_sem_login_a_administracao_manda_para_a_tela_de_entrar(client, ficticios):
    resposta = client.get(reverse("admin:index"), follow=True)
    assert resposta.redirect_chain[-1][0].startswith(reverse("entrar"))
    assert resposta.status_code == 200


def test_unidade_e_usuario_nao_tem_botao_de_apagar(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    unidade = ficticios.piloto
    usuario = ficticios.usuarios["agente.piloto"]
    for endereco in [
        reverse("admin:cadastros_unidade_delete", args=[unidade.pk]),
        reverse("admin:cadastros_usuario_delete", args=[usuario.pk]),
    ]:
        assert client.post(endereco, {"post": "yes"}).status_code == 403
    assert Unidade.objects.filter(pk=unidade.pk).exists()
    assert Usuario.objects.filter(pk=usuario.pk).exists()


def _formulario_de_nova_unidade(client):
    campos = campos_do_formulario(client.get(reverse("admin:cadastros_unidade_add")))
    campos.update(
        {
            "nome": "Unidade Nova Fictícia",
            "municipio": "Município Novo Fictício",
            "tipo": TipoDeUnidade.SEMILIBERDADE,
            "capacidade": "10",
            "fase": str(Fase.FASE_1),
        }
    )
    return campos


def test_cadastrar_unidade_exige_processo_sei(client, entrar_como):
    entrar_como("admin.ti")
    campos = _formulario_de_nova_unidade(client)
    campos["processo_sei"] = ""
    resposta = client.post(reverse("admin:cadastros_unidade_add"), campos)
    assert resposta.status_code == 200
    assert "Informe o número do processo SEI" in resposta.content.decode()
    assert not Unidade.objects.filter(nome="Unidade Nova Fictícia").exists()


def test_cadastrar_unidade_registra_a_fase_no_historico(client, entrar_como):
    administrador = entrar_como("admin.ti")
    campos = _formulario_de_nova_unidade(client)
    campos["processo_sei"] = "SEI-FICTICIO/0100"
    resposta = client.post(reverse("admin:cadastros_unidade_add"), campos)
    assert resposta.status_code == 302

    unidade = Unidade.objects.get(nome="Unidade Nova Fictícia")
    mudanca = unidade.mudancas_de_fase.get()
    assert (mudanca.fase_anterior, mudanca.fase_nova) == (None, Fase.FASE_1)
    assert mudanca.autor == administrador
    assert mudanca.processo_sei == "SEI-FICTICIO/0100"


def test_mudar_fase_pela_administracao(client, entrar_como, ficticios):
    administrador = entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])

    # Sem processo SEI: recusado.
    campos = campos_do_formulario(client.get(endereco))
    campos["fase"] = str(Fase.FASE_3)
    resposta = client.post(endereco, campos)
    assert "Informe o número do processo SEI" in resposta.content.decode()
    unidade.refresh_from_db()
    assert unidade.fase == Fase.FASE_2

    # Com processo SEI: muda e entra no histórico.
    campos["processo_sei"] = "SEI-FICTICIO/0200"
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 302
    unidade.refresh_from_db()
    assert unidade.fase == Fase.FASE_3
    ultima = MudancaDeFase.objects.filter(unidade=unidade).last()
    assert (ultima.fase_anterior, ultima.fase_nova) == (Fase.FASE_2, Fase.FASE_3)
    assert ultima.autor == administrador


def test_editar_unidade_sem_mudar_fase_nao_pede_processo_sei(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos["capacidade"] = "12"
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 302
    unidade.refresh_from_db()
    assert unidade.capacidade == 12
    assert unidade.mudancas_de_fase.count() == 1


def _formulario_de_novo_usuario(client, **trocas):
    campos = campos_do_formulario(client.get(reverse("admin:cadastros_usuario_add")))
    campos.update(
        {
            "identificacao_funcional": "novo.ficticio",
            "nome": "Servidor Novo Fictício",
            "password1": "Plantao-Seguro-2027",
            "password2": "Plantao-Seguro-2027",
            **trocas,
        }
    )
    return campos


def test_cadastrar_coordenador_sem_unidade_e_recusado(client, entrar_como):
    entrar_como("admin.ti")
    campos = _formulario_de_novo_usuario(client, perfil="coordenador", unidade="")
    resposta = client.post(reverse("admin:cadastros_usuario_add"), campos)
    assert resposta.status_code == 200
    assert "precisa estar ligado a uma unidade" in resposta.content.decode()
    assert not Usuario.objects.filter(identificacao_funcional="novo.ficticio").exists()


def test_cadastrar_usuario_com_senha_fraca_e_recusado(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    campos = _formulario_de_novo_usuario(
        client, perfil="agente", unidade=str(ficticios.piloto.pk), password1="12345678", password2="12345678"
    )
    resposta = client.post(reverse("admin:cadastros_usuario_add"), campos)
    assert resposta.status_code == 200
    assert not Usuario.objects.filter(identificacao_funcional="novo.ficticio").exists()


def test_cadastrar_agente_da_unidade(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    campos = _formulario_de_novo_usuario(client, perfil="agente", unidade=str(ficticios.piloto.pk))
    resposta = client.post(reverse("admin:cadastros_usuario_add"), campos)
    assert resposta.status_code == 302
    novo = Usuario.objects.get(identificacao_funcional="novo.ficticio")
    assert novo.unidade == ficticios.piloto
    assert novo.check_password("Plantao-Seguro-2027")


def test_administrador_cadastra_e_corrige_o_cargo(client, entrar_como, ficticios):
    """O cargo aparece na passagem do plantão (tópico 2, assunção de plantão)."""
    entrar_como("admin.ti")
    campos = _formulario_de_novo_usuario(
        client, perfil="coordenador", unidade=str(ficticios.piloto.pk), cargo="Agente socioeducativo"
    )
    assert client.post(reverse("admin:cadastros_usuario_add"), campos).status_code == 302
    novo = Usuario.objects.get(identificacao_funcional="novo.ficticio")
    assert novo.cargo == "Agente socioeducativo"

    endereco = reverse("admin:cadastros_usuario_change", args=[novo.pk])
    campos = campos_do_formulario(client.get(endereco))
    assert campos["cargo"] == "Agente socioeducativo"
    campos["cargo"] = "Agente socioeducativo (coordenação de plantão)"
    assert client.post(endereco, campos).status_code == 302
    novo.refresh_from_db()
    assert novo.cargo == "Agente socioeducativo (coordenação de plantão)"


# Escala do plantão (seção 4.1 e docs/decisoes.md) ---------------------------------


def test_nova_unidade_vem_com_plantao_de_24_horas(client, entrar_como):
    entrar_como("admin.ti")
    campos = _formulario_de_nova_unidade(client)
    assert campos["escala_horas"] == "24"
    assert campos["escala_regime"] == ""
    campos["processo_sei"] = "SEI-FICTICIO/0400"
    client.post(reverse("admin:cadastros_unidade_add"), campos)
    unidade = Unidade.objects.get(nome="Unidade Nova Fictícia")
    assert (unidade.escala_horas, unidade.escala_regime) == (24, "")


def test_administrador_muda_a_escala_da_unidade(client, entrar_como, ficticios):
    from auditoria.models import Acao, RegistroDeAuditoria

    entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    html = client.get(endereco).content.decode()
    assert "Escala do plantão" in html
    assert "Duração do plantão (horas)" in html
    campos = campos_do_formulario(client.get(endereco))
    campos.update({"escala_horas": "12", "escala_regime": " 12x36 "})
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 302

    unidade.refresh_from_db()
    assert (unidade.escala_horas, unidade.escala_regime) == (12, "12x36")
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ALTERACAO, objeto_id=str(unidade.pk))
    assert "Duração do plantão (horas)" in registro.detalhe
    assert "Regime da escala" in registro.detalhe
    assert "12x36" not in registro.detalhe


@pytest.mark.parametrize("horas", ["0", "49", "", "doze"])
def test_escala_fora_do_limite_e_recusada(client, entrar_como, ficticios, horas):
    entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos["escala_horas"] = horas
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 200
    unidade.refresh_from_db()
    assert unidade.escala_horas == 24


def test_lista_de_unidades_mostra_a_escala(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    html = client.get(reverse("admin:cadastros_unidade_changelist")).content.decode()
    assert "24 horas (regime 24x72)" in html


def test_administrador_nao_ve_plantoes_na_administracao(client, entrar_como):
    entrar_como("admin.ti")
    html = client.get(reverse("admin:index")).content.decode()
    assert "Plantões" not in html
    assert "Inconsistências" not in html
