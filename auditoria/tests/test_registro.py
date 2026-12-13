"""
Testes do registro de auditoria (seção 12 e regra 4 do CLAUDE.md).

- Ninguém altera nem apaga um registro de auditoria.
- O registro sabe sozinho quem fez, de onde (IP) e de qual unidade é o fato.
- Só guarda referências: usuário pela identificação funcional, sem o nome.
"""

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.test import RequestFactory

from auditoria.models import Acao, AlteracaoProibida, RegistroDeAuditoria
from auditoria.registro import descrever, ip_do_cliente, registrar
from cadastros.models import Alojamento, Camera, MudancaDeFase, PontoCego

pytestmark = pytest.mark.django_db


def _pedido(usuario=None, **meta):
    pedido = RequestFactory().get("/", **meta)
    pedido.user = usuario or AnonymousUser()
    return pedido


# Ninguém altera nem apaga ------------------------------------------------------


def test_registro_de_auditoria_nao_pode_ser_alterado_nem_apagado(ficticios):
    registro = registrar(Acao.ENTRADA, usuario=ficticios.usuarios["agente.piloto"])

    registro.detalhe = "tentativa de mudar"
    with pytest.raises(AlteracaoProibida):
        registro.save()
    with pytest.raises(AlteracaoProibida):
        registro.delete()
    with pytest.raises(AlteracaoProibida):
        RegistroDeAuditoria.objects.filter(pk=registro.pk).update(detalhe="mudado")
    with pytest.raises(AlteracaoProibida):
        RegistroDeAuditoria.objects.all().delete()

    guardado = RegistroDeAuditoria.objects.get(pk=registro.pk)
    assert guardado.detalhe == ""
    assert RegistroDeAuditoria.objects.count() == 1


def test_banco_recusa_acao_inventada():
    with pytest.raises(IntegrityError), transaction.atomic():
        RegistroDeAuditoria.objects.create(acao="acao_inventada")


# Quem, de onde e de qual unidade ----------------------------------------------


def test_registrar_pega_quem_o_perfil_o_ip_e_a_unidade_do_pedido(ficticios):
    coordenador = ficticios.usuarios["coordenador.u2"]
    registro = registrar(Acao.ENTRADA, request=_pedido(coordenador, REMOTE_ADDR="10.0.0.7"))

    assert registro.usuario == coordenador
    assert registro.perfil == "coordenador"
    assert registro.ip == "10.0.0.7"
    assert registro.unidade == ficticios.unidade_2
    assert registro.data_hora is not None


def test_sem_login_quem_fica_em_branco(ficticios):
    registro = registrar(Acao.ENTRADA_RECUSADA, request=_pedido(REMOTE_ADDR="10.0.0.8"))
    assert registro.usuario is None
    assert registro.perfil == ""
    assert registro.unidade is None
    assert registro.ip == "10.0.0.8"


def test_a_unidade_vem_do_objeto_mesmo_quando_quem_faz_nao_tem_unidade(ficticios):
    admin = ficticios.usuarios["admin.ti"]
    piloto = ficticios.piloto
    ala = piloto.alas.get(nome="Ala A")
    objetos = [
        piloto,
        ala,
        Alojamento.objects.filter(ala=ala).first(),
        Camera.objects.filter(unidade=piloto).first(),
        PontoCego.objects.filter(unidade=piloto).first(),
        ficticios.usuarios["agente.piloto"],
    ]
    for objeto in objetos:
        registro = registrar(Acao.ALTERACAO, usuario=admin, objeto=objeto)
        assert registro.unidade == piloto, objeto


def test_objeto_sem_unidade_fica_sem_unidade(ficticios):
    registro = registrar(
        Acao.ALTERACAO,
        usuario=ficticios.usuarios["admin.ti"],
        objeto=ficticios.usuarios["coosint"],
    )
    assert registro.unidade is None


def test_usuario_aparece_pela_identificacao_sem_o_nome(ficticios):
    agente = ficticios.usuarios["agente.piloto"]
    registro = registrar(Acao.ALTERACAO, usuario=ficticios.usuarios["admin.ti"], objeto=agente)

    assert registro.objeto_tipo == "usuário"
    assert registro.objeto_id == str(agente.pk)
    assert registro.objeto_descricao == "agente.piloto"
    campos = [registro.objeto_tipo, registro.objeto_descricao, registro.detalhe]
    assert not any(agente.nome in campo for campo in campos)


def test_objeto_sem_descricao_propria_aparece_so_pelo_tipo_e_numero(ficticios):
    """Um registro novo nunca leva texto livre para a auditoria por descuido."""
    mudanca = MudancaDeFase.objects.filter(unidade=ficticios.piloto).first()
    tipo, numero, descricao = descrever(mudanca)

    assert tipo == "mudança de fase"
    assert numero == str(mudanca.pk)
    assert descricao == f"mudança de fase nº {mudanca.pk}"
    assert mudanca.processo_sei not in descricao


def test_tela_negada_fica_registrada_pelo_endereco(ficticios):
    agente = ficticios.usuarios["agente.piloto"]
    registro = registrar(Acao.ACESSO_NEGADO, request=_pedido(agente), tela="/administracao/")
    assert registro.objeto_tipo == "tela"
    assert registro.objeto_descricao == "/administracao/"
    assert registro.unidade == ficticios.piloto


# Endereço de rede (IP) ---------------------------------------------------------


@pytest.mark.parametrize(
    ("meta", "proxies", "esperado"),
    [
        ({"REMOTE_ADDR": "10.1.2.3"}, 0, "10.1.2.3"),
        ({"REMOTE_ADDR": "::1"}, 0, "::1"),
        ({}, 0, None),
        ({"REMOTE_ADDR": "não é um endereço"}, 0, None),
        # Sem proxy configurado, o cabeçalho é ignorado: qualquer um pode inventá-lo.
        ({"REMOTE_ADDR": "10.1.2.3", "HTTP_X_FORWARDED_FOR": "6.6.6.6"}, 0, "10.1.2.3"),
        # Com um proxy: vale o último endereço do cabeçalho, que o proxy acrescentou.
        ({"REMOTE_ADDR": "172.18.0.2", "HTTP_X_FORWARDED_FOR": "200.1.1.1"}, 1, "200.1.1.1"),
        # Endereço inventado no começo do cabeçalho não engana.
        (
            {"REMOTE_ADDR": "172.18.0.2", "HTTP_X_FORWARDED_FOR": "6.6.6.6, 200.1.1.1"},
            1,
            "200.1.1.1",
        ),
        # Com dois proxies: o endereço que o primeiro proxy viu.
        (
            {"REMOTE_ADDR": "172.18.0.3", "HTTP_X_FORWARDED_FOR": "6.6.6.6, 200.1.1.1, 172.18.0.2"},
            2,
            "200.1.1.1",
        ),
        # Pedido que não passou pelo proxy: vale o endereço da conexão.
        ({"REMOTE_ADDR": "172.18.0.9"}, 1, "172.18.0.9"),
        ({"REMOTE_ADDR": "172.18.0.2", "HTTP_X_FORWARDED_FOR": "lixo"}, 1, None),
    ],
)
def test_ip_do_cliente(meta, proxies, esperado):
    assert ip_do_cliente(meta, proxies) == esperado


def test_registrar_usa_o_numero_de_proxies_da_configuracao(settings, ficticios):
    settings.NUMERO_DE_PROXIES = 1
    pedido = _pedido(REMOTE_ADDR="172.18.0.2", HTTP_X_FORWARDED_FOR="6.6.6.6, 200.1.1.1")
    assert registrar(Acao.ENTRADA_RECUSADA, request=pedido).ip == "200.1.1.1"
