"""
Testes do quadro de servidores (seção 3 do requisitos.md e docs/decisoes.md).

O cadastro de usuários é também o quadro de servidores:
- cada servidor do quadro está numa turma da sua unidade ou é diarista,
  com o horário de expediente;
- quem está no quadro sem acesso ao sistema fica com o perfil em branco e
  sem senha, e não entra no sistema de jeito nenhum.
"""

import pytest
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX, make_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.autenticacao import SoQuemTemPerfil
from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO
from cadastros.forms import MENSAGEM_SEM_ACESSO_SEM_SENHA
from cadastros.models import ControleDeEntrada, Usuario
from cadastros.perfis import SEM_ACESSO, Perfil
from config.tests.formularios import campos_do_formulario

pytestmark = pytest.mark.django_db

SENHA_NOVA = "Plantao-Seguro-2027"
SENHA_ERRADA = "Identificação funcional ou senha incorreta. Confira e tente de novo."


def _servidor(ficticios, **campos):
    """Um servidor novo do quadro, sem acesso ao sistema, na Equipe A da Unidade Piloto."""
    padrao = {
        "identificacao_funcional": "servidor.novo",
        "nome": "Servidor Novo Fictício",
        "cargo": "Agente socioeducativo",
        "perfil": SEM_ACESSO,
        "unidade": ficticios.piloto,
        "turma": ficticios.turmas["Equipe A"],
    }
    servidor = Usuario(**{**padrao, **campos})
    servidor.set_unusable_password()
    return servidor


def _erros(usuario):
    with pytest.raises(ValidationError) as erro:
        usuario.full_clean()
    return erro.value.message_dict


# As regras do cadastro -------------------------------------------------------------


def test_servidor_sem_acesso_numa_turma_e_aceito(ficticios):
    servidor = _servidor(ficticios)
    servidor.full_clean()
    servidor.save()
    assert not servidor.tem_acesso
    assert servidor.no_quadro
    assert servidor.descricao_no_quadro() == "Equipe A"
    assert not servidor.has_usable_password()


def test_diarista_e_aceito_com_o_horario(ficticios):
    diarista = _servidor(ficticios, turma=None, diarista=True, horario_de_expediente=" 7h às 16h ")
    diarista.full_clean()
    assert diarista.horario_de_expediente == "7h às 16h"
    assert diarista.descricao_no_quadro() == "Diarista (7h às 16h)"


def test_quem_tem_perfil_tambem_entra_no_quadro(ficticios):
    agente = ficticios.usuarios["agente.piloto"]
    assert agente.tem_acesso and agente.no_quadro
    assert agente.descricao_no_quadro() == "Equipe D"


@pytest.mark.parametrize("identificacao", ["direcao.piloto", "tecnica.piloto", "coosint", "admin.ti"])
def test_quem_nao_esta_no_quadro_nao_tem_turma(ficticios, identificacao):
    usuario = ficticios.usuarios[identificacao]
    assert usuario.tem_acesso and not usuario.no_quadro
    assert usuario.descricao_no_quadro() == ""


@pytest.mark.parametrize(
    ("trocas", "campo", "mensagem"),
    [
        (
            {"unidade": None, "turma": None, "diarista": True, "horario_de_expediente": "8h às 17h"},
            "unidade",
            "Quem está sem acesso ao sistema fica no quadro de servidores de uma unidade: escolha a unidade.",
        ),
        (
            {"turma": None},
            "turma",
            "Quem está sem acesso ao sistema entra só no quadro de servidores: escolha a turma ou marque diarista.",
        ),
        (
            {"diarista": True, "horario_de_expediente": "8h às 17h"},
            "diarista",
            "Escolha a turma OU marque diarista, não os dois.",
        ),
        (
            {"turma": None, "diarista": True, "horario_de_expediente": "   "},
            "horario_de_expediente",
            'Informe o horário de expediente do diarista, por exemplo "8h às 17h".',
        ),
        (
            {"cargo": "  "},
            "cargo",
            "Informe o cargo de quem está no quadro de servidores: ele aparece na passagem do plantão.",
        ),
    ],
)
def test_regras_do_quadro(ficticios, trocas, campo, mensagem):
    assert _erros(_servidor(ficticios, **trocas))[campo] == [mensagem]


def test_turma_de_outra_unidade_e_recusada(ficticios):
    servidor = _servidor(ficticios, turma=ficticios.turmas["Equipe Única"])
    assert _erros(servidor)["turma"] == ["Esta turma é de outra unidade."]


@pytest.mark.parametrize("perfil", [Perfil.COOSINT, Perfil.OPERADOR_CENTRAL, Perfil.ADMINISTRADOR])
@pytest.mark.parametrize("no_quadro", ["turma", "diarista"])
def test_perfil_sem_unidade_nao_entra_no_quadro(ficticios, perfil, no_quadro):
    usuario = _servidor(ficticios, perfil=perfil, unidade=None)
    if no_quadro == "diarista":
        usuario.turma = None
        usuario.diarista = True
        usuario.horario_de_expediente = "8h às 17h"
    usuario.set_password(SENHA_NOVA)
    assert _erros(usuario)["turma"] == [
        "Este perfil não fica ligado a uma unidade, por isso não entra no quadro de servidores."
    ]


def test_horario_de_expediente_so_fica_com_o_diarista(ficticios):
    servidor = _servidor(ficticios, horario_de_expediente="8h às 17h")
    servidor.full_clean()
    assert servidor.horario_de_expediente == ""


def test_turma_desativada_nao_recebe_ninguem_mas_quem_ja_esta_continua(ficticios):
    turma = ficticios.turmas["Equipe A"]
    turma.ativa = False
    turma.save()

    assert _erros(_servidor(ficticios))["turma"] == [
        "Esta turma está desativada. Escolha uma turma ativa."
    ]
    # Quem já estava na turma continua podendo ter o cadastro corrigido.
    antigo = ficticios.usuarios["coordenador2.piloto"]
    antigo.nome = "Coordenador Fictício 2 Corrigido"
    antigo.full_clean()
    # Quem muda de turma não pode ir para a desativada.
    outro = ficticios.usuarios["coordenador3.piloto"]
    outro.turma = turma
    assert _erros(outro)["turma"] == ["Esta turma está desativada. Escolha uma turma ativa."]


def test_varios_erros_aparecem_juntos(ficticios):
    servidor = _servidor(ficticios, cargo="", turma=ficticios.turmas["Equipe Única"])
    assert set(_erros(servidor)) == {"cargo", "turma"}


# Sem acesso, sem senha ---------------------------------------------------------------


def test_salvar_sem_acesso_desativa_qualquer_senha(ficticios):
    servidor = _servidor(ficticios)
    servidor.set_password(SENHA_NOVA)
    servidor.save()
    servidor.refresh_from_db()
    assert servidor.password.startswith(UNUSABLE_PASSWORD_PREFIX)
    assert not servidor.check_password(SENHA_NOVA)


def test_quem_perde_o_acesso_perde_a_senha_mesmo_salvando_so_o_perfil(ficticios):
    agente = ficticios.usuarios["agente.piloto"]
    agente.perfil = SEM_ACESSO
    agente.save(update_fields=["perfil"])
    agente.refresh_from_db()
    assert not agente.has_usable_password()
    assert not agente.check_password(SENHA_DE_DESENVOLVIMENTO)


def test_salvar_quem_tem_perfil_nao_mexe_na_senha(ficticios):
    agente = ficticios.usuarios["agente.piloto"]
    agente.nome = "Agente Fictício Corrigido"
    agente.save(update_fields=["nome"])
    agente.refresh_from_db()
    assert agente.check_password(SENHA_DE_DESENVOLVIMENTO)


def test_create_user_recusa_senha_para_quem_esta_sem_acesso(ficticios):
    with pytest.raises(ValueError, match="sem acesso ao sistema não tem senha"):
        Usuario.objects.create_user(
            "servidor.novo", "Servidor Novo Fictício", SEM_ACESSO, ficticios.piloto, SENHA_NOVA,
            cargo="Agente socioeducativo", turma=ficticios.turmas["Equipe A"],
        )
    servidor = Usuario.objects.create_user(
        "servidor.novo", "Servidor Novo Fictício", SEM_ACESSO, ficticios.piloto,
        cargo="Agente socioeducativo", turma=ficticios.turmas["Equipe A"],
    )
    assert not servidor.has_usable_password()


# O banco de dados também confere ---------------------------------------------------------


def _linha_valida(ficticios):
    """Um servidor do quadro que passa em todas as regras do banco de dados."""
    return {
        "identificacao_funcional": "servidor.novo",
        "nome": "Servidor Novo Fictício",
        "cargo": "Agente socioeducativo",
        "perfil": SEM_ACESSO,
        "unidade": ficticios.piloto,
        "turma": ficticios.turmas["Equipe A"],
        "diarista": False,
        "horario_de_expediente": "",
        "password": UNUSABLE_PASSWORD_PREFIX + "x",
    }


def test_a_linha_valida_entra_no_banco(ficticios):
    Usuario.objects.bulk_create([Usuario(**_linha_valida(ficticios))])
    assert Usuario.objects.filter(identificacao_funcional="servidor.novo").exists()


@pytest.mark.parametrize(
    ("trocas", "regra"),
    [
        ({"password": "md5$sal$senha-que-funcionaria"}, "usuario_sem_acesso_sem_senha"),
        ({"turma": None}, "usuario_sem_acesso_no_quadro"),
        ({"diarista": True, "horario_de_expediente": "8h às 17h"}, "usuario_turma_ou_diarista"),
        ({"turma": None, "diarista": True}, "usuario_horario_so_do_diarista"),
        ({"horario_de_expediente": "8h às 17h"}, "usuario_horario_so_do_diarista"),
        ({"cargo": ""}, "usuario_quadro_com_cargo"),
        ({"perfil": Perfil.COOSINT, "unidade": None, "password": "x"}, "usuario_quadro_da_unidade"),
        # Sem a unidade, quem está sem acesso foge de duas regras ao mesmo tempo.
        (
            {"unidade": None, "turma": None, "diarista": True, "horario_de_expediente": "8h"},
            "usuario_unidade_conforme_o_perfil|usuario_quadro_da_unidade",
        ),
    ],
)
def test_banco_recusa_quem_foge_das_regras_do_quadro(ficticios, trocas, regra):
    """Mesmo quem passar por fora das telas esbarra na regra do banco de dados."""
    with pytest.raises(IntegrityError, match=regra), transaction.atomic():
        Usuario.objects.bulk_create([Usuario(**{**_linha_valida(ficticios), **trocas})])


def test_banco_recusa_dar_senha_a_quem_esta_sem_acesso(ficticios):
    with pytest.raises(IntegrityError, match="usuario_sem_acesso_sem_senha"), transaction.atomic():
        Usuario.objects.filter(identificacao_funcional="servidor.a01").update(
            password=make_password(SENHA_NOVA)
        )


# Na tela de entrar --------------------------------------------------------------------------


def test_so_entra_quem_tem_perfil_mesmo_com_a_senha_certa(ficticios, monkeypatch):
    """Mesmo que alguém desse um jeito de pôr uma senha, quem está sem acesso não entra."""
    monkeypatch.setattr(Usuario, "check_password", lambda self, senha: True)
    assert authenticate(None, username="servidor.a01", password="qualquer") is None
    assert authenticate(None, username="diarista.01", password="qualquer") is None
    assert authenticate(None, username="agente.piloto", password="qualquer") is not None


def test_o_controle_de_entrada_exige_perfil():
    backend = SoQuemTemPerfil()
    assert not backend.user_can_authenticate(Usuario(perfil=SEM_ACESSO, is_active=True))
    assert not backend.user_can_authenticate(Usuario(perfil=Perfil.AGENTE, is_active=False))
    assert backend.user_can_authenticate(Usuario(perfil=Perfil.AGENTE, is_active=True))


def test_quem_esta_sem_acesso_recebe_a_mensagem_de_sempre_e_conta_para_o_bloqueio(client, ficticios):
    resposta = client.post(reverse("entrar"), {"username": "servidor.a01", "password": "qualquer"})
    assert resposta.status_code == 200
    assert SENHA_ERRADA in resposta.content.decode()
    assert ControleDeEntrada.objects.get().falhas_seguidas == 1

    [recusa] = RegistroDeAuditoria.objects.filter(acao=Acao.ENTRADA_RECUSADA)
    assert recusa.detalhe == "Sem acesso ao sistema (1 de 5)."
    assert recusa.objeto_descricao == "servidor.a01"
    assert recusa.unidade == ficticios.piloto


def test_sessao_forcada_de_quem_esta_sem_acesso_nao_vale(client, ficticios):
    client.force_login(Usuario.objects.get(identificacao_funcional="servidor.a01"))
    resposta = client.get(reverse("inicio"))
    assert resposta.status_code == 302
    assert resposta.url.startswith(reverse("entrar"))


def test_quem_perde_o_acesso_sai_do_sistema_na_hora(client, entrar_como):
    agente = entrar_como("agente.piloto")
    assert client.get(reverse("inicio")).status_code == 200
    agente.perfil = SEM_ACESSO
    agente.save()
    resposta = client.get(reverse("inicio"))
    assert resposta.status_code == 302
    assert resposta.url.startswith(reverse("entrar"))


# Na área de administração -------------------------------------------------------------------


def _novo_cadastro(client, **trocas):
    campos = campos_do_formulario(client.get(reverse("admin:cadastros_usuario_add")))
    campos.update(
        {
            "identificacao_funcional": "servidor.novo",
            "nome": "Servidor Novo Fictício",
            "cargo": "Agente socioeducativo",
            "perfil": "",
            "password1": "",
            "password2": "",
            **trocas,
        }
    )
    return client.post(reverse("admin:cadastros_usuario_add"), campos)


def test_administrador_cadastra_servidor_sem_acesso_sem_senha(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    resposta = _novo_cadastro(
        client, unidade=str(ficticios.piloto.pk), turma=str(ficticios.turmas["Equipe A"].pk)
    )
    assert resposta.status_code == 302
    servidor = Usuario.objects.get(identificacao_funcional="servidor.novo")
    assert (servidor.perfil, servidor.turma.nome) == (SEM_ACESSO, "Equipe A")
    assert not servidor.has_usable_password()
    assert not Client().login(username="servidor.novo", password="")

    registro = RegistroDeAuditoria.objects.get(acao=Acao.CRIACAO, objeto_id=str(servidor.pk))
    assert registro.objeto_descricao == "servidor.novo"
    assert "Servidor Novo Fictício" not in registro.detalhe


def test_administrador_cadastra_diarista_sem_acesso(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    resposta = _novo_cadastro(
        client, unidade=str(ficticios.piloto.pk), diarista="on", horario_de_expediente="8h às 17h"
    )
    assert resposta.status_code == 302
    servidor = Usuario.objects.get(identificacao_funcional="servidor.novo")
    assert servidor.descricao_no_quadro() == "Diarista (8h às 17h)"


def test_senha_digitada_para_quem_esta_sem_acesso_e_recusada(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    resposta = _novo_cadastro(
        client,
        unidade=str(ficticios.piloto.pk),
        turma=str(ficticios.turmas["Equipe A"].pk),
        password1=SENHA_NOVA,
        password2=SENHA_NOVA,
    )
    assert resposta.status_code == 200
    assert MENSAGEM_SEM_ACESSO_SEM_SENHA in resposta.content.decode()
    assert not Usuario.objects.filter(identificacao_funcional="servidor.novo").exists()


@pytest.mark.parametrize(("senha1", "senha2"), [("", ""), (SENHA_NOVA, ""), ("", SENHA_NOVA)])
def test_quem_tem_perfil_precisa_de_senha(client, entrar_como, ficticios, senha1, senha2):
    entrar_como("admin.ti")
    resposta = _novo_cadastro(
        client, perfil="agente", unidade=str(ficticios.piloto.pk), password1=senha1, password2=senha2
    )
    assert resposta.status_code == 200
    assert "Este campo é obrigatório." in resposta.content.decode()
    assert not Usuario.objects.filter(identificacao_funcional="servidor.novo").exists()


def test_senhas_diferentes_sao_recusadas(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    resposta = _novo_cadastro(
        client, perfil="agente", unidade=str(ficticios.piloto.pk), password1=SENHA_NOVA, password2="Outra-Senha-2027"
    )
    assert resposta.status_code == 200
    assert not Usuario.objects.filter(identificacao_funcional="servidor.novo").exists()


def test_servidor_sem_acesso_sem_quadro_e_recusado_na_tela(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    resposta = _novo_cadastro(client, unidade=str(ficticios.piloto.pk))
    assert resposta.status_code == 200
    assert "escolha a turma ou marque diarista" in resposta.content.decode()
    assert not Usuario.objects.filter(identificacao_funcional="servidor.novo").exists()


def _alterar(client, usuario, **trocas):
    endereco = reverse("admin:cadastros_usuario_change", args=[usuario.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos.update(trocas)
    return client.post(endereco, campos, follow=True)


def test_tirar_o_acesso_desativa_a_senha_e_avisa(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    agente = ficticios.usuarios["agente.piloto"]
    resposta = _alterar(client, agente, perfil="")
    assert "Acesso ao sistema retirado de agente.piloto: a senha foi desativada" in resposta.content.decode()
    agente.refresh_from_db()
    assert agente.perfil == SEM_ACESSO
    assert not agente.has_usable_password()
    assert not Client().login(username="agente.piloto", password=SENHA_DE_DESENVOLVIMENTO)


def test_tirar_o_acesso_de_quem_nao_esta_no_quadro_e_recusado(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    direcao = ficticios.usuarios["direcao.piloto"]
    resposta = _alterar(client, direcao, perfil="")
    assert "escolha a turma ou marque diarista" in resposta.content.decode()
    direcao.refresh_from_db()
    assert direcao.perfil == Perfil.DIRECAO
    assert direcao.check_password(SENHA_DE_DESENVOLVIMENTO)


def test_quem_esta_sem_acesso_nao_recebe_senha_pela_tela_da_senha(client, entrar_como):
    entrar_como("admin.ti")
    servidor = Usuario.objects.get(identificacao_funcional="servidor.a01")
    endereco = reverse("admin:auth_user_password_change", args=[servidor.pk])
    resposta = client.post(
        endereco, {"password1": SENHA_NOVA, "password2": SENHA_NOVA, "usable_password": "true"}, follow=True
    )
    assert resposta.redirect_chain[-1][0] == reverse("admin:cadastros_usuario_change", args=[servidor.pk])
    assert "Quem está sem acesso ao sistema não tem senha." in resposta.content.decode()
    servidor.refresh_from_db()
    assert not servidor.has_usable_password()


def test_dar_o_acesso_a_um_servidor_do_quadro(client, entrar_como):
    entrar_como("admin.ti")
    servidor = Usuario.objects.get(identificacao_funcional="servidor.a01")

    # 1. Escolher o perfil: o sistema avisa que ainda falta a senha.
    resposta = _alterar(client, servidor, perfil="agente")
    assert "Falta definir a senha de servidor.a01" in resposta.content.decode()
    servidor.refresh_from_db()
    assert servidor.perfil == Perfil.AGENTE
    assert not Client().login(username="servidor.a01", password=SENHA_NOVA)

    # 2. Definir a senha: agora a pessoa entra.
    alterar = client.get(reverse("admin:cadastros_usuario_change", args=[servidor.pk])).content.decode()
    assert "Definir senha" in alterar
    endereco = reverse("admin:auth_user_password_change", args=[servidor.pk])
    assert client.get(endereco).status_code == 200
    campos = campos_do_formulario(client.get(endereco))
    campos.update({"password1": SENHA_NOVA, "password2": SENHA_NOVA})
    assert client.post(endereco, campos).status_code == 302
    assert Client().login(username="servidor.a01", password=SENHA_NOVA)


def test_mudar_de_turma_fica_na_auditoria_sem_o_nome_da_turma(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    agente = ficticios.usuarios["agente.piloto"]
    resposta = _alterar(client, agente, turma=str(ficticios.turmas["Equipe B"].pk))
    assert resposta.status_code == 200
    agente.refresh_from_db()
    assert agente.turma.nome == "Equipe B"
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ALTERACAO, objeto_id=str(agente.pk))
    assert "Turma" in registro.detalhe
    assert "Equipe" not in registro.detalhe


def test_lista_de_turmas_para_escolher_so_tem_as_ativas(client, entrar_como, ficticios):
    turma = ficticios.turmas["Equipe B"]
    turma.ativa = False
    turma.save()
    entrar_como("admin.ti")

    novo = client.get(reverse("admin:cadastros_usuario_add")).content.decode()
    assert "Equipe A" in novo
    assert "Equipe B" not in novo
    # Quem já está na turma desativada continua vendo a sua turma.
    coordenador = ficticios.usuarios["coordenador3.piloto"]
    alterar = client.get(reverse("admin:cadastros_usuario_change", args=[coordenador.pk])).content.decode()
    assert "Equipe B" in alterar


def test_lista_de_usuarios_mostra_o_quadro_e_filtra(client, entrar_como):
    entrar_como("admin.ti")
    endereco = reverse("admin:cadastros_usuario_changelist")
    html = client.get(endereco).content.decode()
    assert "usuários e quadro de servidores" in html.lower()
    assert '<td class="field-quadro">Diarista (8h às 17h)</td>' in html
    assert '<td class="field-quadro">Equipe A</td>' in html
    assert '<td class="field-quadro">—</td>' in html
    assert "Sem acesso ao sistema (só no quadro de servidores)" in html

    def total(filtro):
        return client.get(endereco, filtro).context["cl"].result_count

    assert total({"perfil__exact": ""}) == 55
    assert total({"quadro": "turma"}) == 60
    assert total({"quadro": "diarista"}) == 2
    assert total({"quadro": "fora"}) == 7


def test_cadastro_de_quem_esta_sem_acesso_nem_mostra_a_senha(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    servidor = Usuario.objects.get(identificacao_funcional="servidor.a01")
    sem_acesso = client.get(reverse("admin:cadastros_usuario_change", args=[servidor.pk])).content.decode()
    # Nem a linha nem o botão que leva à tela da senha.
    assert "field-password" not in sem_acesso
    assert 'href="../password/"' not in sem_acesso
    agente = ficticios.usuarios["agente.piloto"]
    com_acesso = client.get(reverse("admin:cadastros_usuario_change", args=[agente.pk])).content.decode()
    assert "field-password" in com_acesso
    assert 'href="../password/"' in com_acesso
