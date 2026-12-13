"""
Testes do que vai para a auditoria (seção 12 e regra 4 do CLAUDE.md):

- entrada e saída do sistema;
- tentativa de abrir tela sem permissão ou dados de outra unidade;
- tudo o que o Administrador cria, altera ou apaga na área de administração,
  inclusive a mudança de fase.
"""

import pytest
from django.contrib import admin
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from auditoria.no_admin import AuditadoNoAdmin
from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
from cadastros.models import Ala, Fase
from config.tests.formularios import campos_do_formulario

pytestmark = pytest.mark.django_db


def _registros(acao):
    return list(RegistroDeAuditoria.objects.filter(acao=acao).order_by("id"))


def _campos_do_registro(registro):
    return [registro.objeto_tipo, registro.objeto_descricao, registro.detalhe]


# Entrada e saída ----------------------------------------------------------------


def test_entrada_no_sistema_fica_na_auditoria(client, ficticios):
    coordenador = ficticios.usuarios["coordenador.u2"]
    resposta = client.post(
        reverse("entrar"), {"username": "coordenador.u2", "password": SENHA_DE_DESENVOLVIMENTO}
    )
    assert resposta.status_code == 302

    [entrada] = _registros(Acao.ENTRADA)
    assert entrada.usuario == coordenador
    assert entrada.perfil == "coordenador"
    assert entrada.unidade == ficticios.unidade_2
    assert entrada.ip == "127.0.0.1"


def test_saida_do_sistema_fica_na_auditoria(client, entrar_como):
    agente = entrar_como("agente.piloto")
    client.post(reverse("sair"))

    [saida] = _registros(Acao.SAIDA)
    assert saida.usuario == agente
    assert saida.unidade == agente.unidade


# Acesso negado --------------------------------------------------------------------


def test_tentar_abrir_a_administracao_sem_ser_administrador_fica_na_auditoria(client, entrar_como):
    coordenador = entrar_como("coordenador.piloto")
    resposta = client.get("/administracao/cadastros/unidade/?q=qualquer+texto")
    assert resposta.status_code == 403

    [negado] = _registros(Acao.ACESSO_NEGADO)
    assert negado.usuario == coordenador
    assert negado.objeto_tipo == "tela"
    # Só o endereço da tela: o que vem depois do "?" pode ter texto digitado.
    assert negado.objeto_descricao == "/administracao/cadastros/unidade/"
    assert negado.unidade == coordenador.unidade
    assert negado.ip == "127.0.0.1"


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_tela_recusada_pela_trava_de_perfil_fica_na_auditoria(client, entrar_como):
    agente = entrar_como("agente.piloto")
    assert client.get(reverse("teste_restrita")).status_code == 403

    [negado] = _registros(Acao.ACESSO_NEGADO)
    assert negado.usuario == agente
    assert negado.objeto_descricao == "/teste/restrita/"


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_tentar_ver_dados_de_outra_unidade_fica_na_auditoria(client, entrar_como, ficticios):
    coordenador = entrar_como("coordenador.u2")

    resposta = client.get(reverse("teste_unidade", args=[ficticios.piloto.pk]))
    assert resposta.status_code == 404

    [negado] = _registros(Acao.ACESSO_NEGADO)
    assert negado.usuario == coordenador
    assert negado.unidade == ficticios.unidade_2
    assert negado.detalhe == "Tentou abrir dados de outra unidade."


@pytest.mark.urls("cadastros.tests.urls_de_teste")
def test_unidade_inexistente_ou_da_propria_unidade_nao_e_acesso_negado(client, entrar_como, ficticios):
    entrar_como("coordenador.u2")
    assert client.get(reverse("teste_unidade", args=[999999])).status_code == 404
    assert client.get(reverse("teste_unidade", args=[ficticios.unidade_2.pk])).status_code == 200
    assert _registros(Acao.ACESSO_NEGADO) == []


def test_sem_login_nao_ha_acesso_negado_so_o_pedido_para_entrar(client, ficticios):
    assert client.get(reverse("admin:index")).status_code == 302
    assert client.get(reverse("inicio")).status_code == 302
    assert _registros(Acao.ACESSO_NEGADO) == []


# Área de administração -----------------------------------------------------------


def test_toda_tela_da_administracao_vai_para_a_auditoria():
    """Regra 4: tela de administração sem auditoria não passa."""
    sem_auditoria = [
        modelo.__name__
        for modelo, tela in admin.site._registry.items()
        if not isinstance(tela, AuditadoNoAdmin)
    ]
    assert sem_auditoria == []


def _criar_ala_pela_administracao(client, unidade, nome="Ala D"):
    campos = campos_do_formulario(client.get(reverse("admin:cadastros_ala_add")))
    campos.update({"unidade": str(unidade.pk), "nome": nome, "capacidade": "8"})
    resposta = client.post(reverse("admin:cadastros_ala_add"), campos)
    assert resposta.status_code == 302
    return Ala.objects.get(unidade=unidade, nome=nome)


def test_criar_e_apagar_pela_administracao_fica_na_auditoria(client, entrar_como, ficticios):
    administrador = entrar_como("admin.ti")
    ala = _criar_ala_pela_administracao(client, ficticios.piloto)

    [criacao] = _registros(Acao.CRIACAO)
    assert criacao.usuario == administrador
    assert criacao.perfil == "administrador"
    assert criacao.objeto_tipo == "ala"
    assert criacao.objeto_id == str(ala.pk)
    assert criacao.objeto_descricao == "Ala D (Unidade Piloto Fictícia)"
    assert criacao.unidade == ficticios.piloto
    assert criacao.ip == "127.0.0.1"

    resposta = client.post(reverse("admin:cadastros_ala_delete", args=[ala.pk]), {"post": "yes"})
    assert resposta.status_code == 302
    assert not Ala.objects.filter(pk=ala.pk).exists()

    [exclusao] = _registros(Acao.EXCLUSAO)
    assert exclusao.usuario == administrador
    assert exclusao.objeto_id == str(ala.pk)
    assert exclusao.objeto_descricao == "Ala D (Unidade Piloto Fictícia)"
    assert exclusao.unidade == ficticios.piloto


def test_alterar_pela_administracao_registra_os_campos_sem_os_valores(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos["capacidade"] = "37"
    assert client.post(endereco, campos).status_code == 302

    [alteracao] = _registros(Acao.ALTERACAO)
    assert alteracao.objeto_descricao == "Unidade Fictícia 2"
    assert alteracao.unidade == unidade
    assert alteracao.detalhe == "Alterado Capacidade."


def test_mudanca_de_fase_fica_na_auditoria_com_o_processo_sei(client, entrar_como, ficticios):
    administrador = entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos.update({"fase": str(Fase.FASE_3), "processo_sei": "SEI-FICTICIO/0300"})
    assert client.post(endereco, campos).status_code == 302

    [mudanca] = _registros(Acao.MUDANCA_DE_FASE)
    assert mudanca.usuario == administrador
    assert mudanca.unidade == unidade
    assert mudanca.detalhe == "Fase 2 para fase 3 (processo SEI SEI-FICTICIO/0300)."


def test_alterar_usuario_registra_a_identificacao_sem_o_nome(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    agente = ficticios.usuarios["agente.u2"]
    endereco = reverse("admin:cadastros_usuario_change", args=[agente.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos["nome"] = "Agente Renomeado Fictício"
    assert client.post(endereco, campos).status_code == 302

    [alteracao] = _registros(Acao.ALTERACAO)
    assert alteracao.objeto_tipo == "usuário"
    assert alteracao.objeto_descricao == "agente.u2"
    assert alteracao.unidade == ficticios.unidade_2
    assert alteracao.detalhe == "Alterado Nome."
    for campo in _campos_do_registro(alteracao):
        assert "Renomeado" not in campo
        assert agente.nome not in campo


def test_trocar_senha_pela_administracao_nao_guarda_a_senha(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    agente = ficticios.usuarios["agente.u2"]
    endereco = reverse("admin:auth_user_password_change", args=[agente.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos.update({"password1": "Nova-Senha-Ficticia-2027", "password2": "Nova-Senha-Ficticia-2027"})
    assert client.post(endereco, campos).status_code == 302
    agente.refresh_from_db()
    assert agente.check_password("Nova-Senha-Ficticia-2027")

    [alteracao] = _registros(Acao.ALTERACAO)
    assert alteracao.objeto_descricao == "agente.u2"
    for campo in _campos_do_registro(alteracao):
        assert "Nova-Senha" not in campo


def test_administrador_trocar_a_propria_senha_fica_na_auditoria(client, entrar_como):
    administrador = entrar_como("admin.ti")
    endereco = reverse("admin:password_change")
    campos = campos_do_formulario(client.get(endereco))
    campos.update(
        {
            "old_password": SENHA_DE_DESENVOLVIMENTO,
            "new_password1": "Outra-Senha-Ficticia-2027",
            "new_password2": "Outra-Senha-Ficticia-2027",
        }
    )
    assert client.post(endereco, campos).status_code == 302

    [alteracao] = _registros(Acao.ALTERACAO)
    assert alteracao.usuario == administrador
    assert alteracao.objeto_descricao == "admin.ti"
    assert alteracao.detalhe == "Trocou a própria senha."


def test_senha_atual_errada_na_troca_nao_vira_alteracao(client, entrar_como):
    entrar_como("admin.ti")
    endereco = reverse("admin:password_change")
    campos = campos_do_formulario(client.get(endereco))
    campos.update(
        {
            "old_password": "senha-errada",
            "new_password1": "Outra-Senha-Ficticia-2027",
            "new_password2": "Outra-Senha-Ficticia-2027",
        }
    )
    assert client.post(endereco, campos).status_code == 200
    assert _registros(Acao.ALTERACAO) == []
