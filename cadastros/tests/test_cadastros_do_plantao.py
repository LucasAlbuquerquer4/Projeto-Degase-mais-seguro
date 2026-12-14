"""
Testes dos cadastros novos da seção 3: turmas, postos de serviço, viaturas e
itens de material carga, mais os campos novos da unidade (município e página
do Livro de Ocorrências).

Regras: nada se apaga, só se desativa; a unidade fica fixa depois do
cadastro; o nome não se repete na mesma unidade; tudo vai para a auditoria.
"""

import html
import re
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.urls import reverse

from auditoria.models import Acao, RegistroDeAuditoria
from cadastros.models import (
    MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA,
    ItemDeMaterialCarga,
    PostoDeServico,
    Turma,
    Unidade,
    Viatura,
    descrever_pagina_do_livro,
)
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

# (modelo, nome do campo que não se repete, um valor que já existe na Unidade Piloto)
CADASTROS = [
    (Turma, "nome", "Equipe A"),
    (PostoDeServico, "nome", "Portaria"),
    (Viatura, "identificacao", "VTR FICTÍCIA 01"),
    (ItemDeMaterialCarga, "nome", "Lanternas"),
]


def _erros_na_tela(resposta):
    """As mensagens de erro dos campos do formulário, como a pessoa lê."""
    texto = resposta.content.decode()
    listas = re.findall(r'<ul class="errorlist"[^>]*>(.*?)</ul>', texto, re.S)
    return [html.unescape(item).strip() for lista in listas for item in re.findall(r"<li>(.*?)</li>", lista, re.S)]


def _endereco(modelo, pagina, *args):
    return reverse(f"admin:cadastros_{modelo._meta.model_name}_{pagina}", args=args)


def _novo(modelo, unidade, campo, valor):
    extra = {"quantidade_de_referencia": 3} if modelo is ItemDeMaterialCarga else {}
    return modelo(unidade=unidade, **{campo: valor}, **extra)


# Regras dos cadastros ------------------------------------------------------------------


@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_nome_nao_se_repete_na_unidade_mas_pode_em_outra(ficticios, modelo, campo, existente):
    with pytest.raises(ValidationError) as erro:
        _novo(modelo, ficticios.piloto, campo, f"  {existente}  ").full_clean()
    assert campo in erro.value.message_dict
    _novo(modelo, ficticios.unidade_2, campo, existente).full_clean()


@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_nome_novo_fica_sem_espacos_nas_pontas(ficticios, modelo, campo, existente):
    objeto = _novo(modelo, ficticios.piloto, campo, "  Novo Cadastro Fictício  ")
    objeto.full_clean()
    assert getattr(objeto, campo) == "Novo Cadastro Fictício"


@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_banco_recusa_nome_repetido_na_unidade(ficticios, modelo, campo, existente):
    with pytest.raises(IntegrityError), transaction.atomic():
        modelo.objects.bulk_create([_novo(modelo, ficticios.piloto, campo, existente)])


@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_cadastro_novo_e_ativo_e_aparece_com_a_unidade(ficticios, modelo, campo, existente):
    objeto = modelo.objects.get(unidade=ficticios.piloto, **{campo: existente})
    assert objeto.ativa if hasattr(objeto, "ativa") else objeto.ativo
    assert str(objeto) == f"{existente} (Unidade Piloto Fictícia)"
    assert objeto.descricao_para_auditoria() == str(objeto)


@pytest.mark.parametrize("quantidade", [1, 999])
def test_quantidade_de_material_aceita_de_1_a_999(ficticios, quantidade):
    ItemDeMaterialCarga(unidade=ficticios.piloto, nome="Coletes", quantidade_de_referencia=quantidade).full_clean()


@pytest.mark.parametrize("quantidade", [0, 1000])
def test_quantidade_de_material_fora_do_limite_e_recusada(ficticios, quantidade):
    item = ItemDeMaterialCarga(unidade=ficticios.piloto, nome="Coletes", quantidade_de_referencia=quantidade)
    with pytest.raises(ValidationError) as erro:
        item.full_clean()
    assert "quantidade_de_referencia" in erro.value.message_dict
    with pytest.raises(IntegrityError, match="material_quantidade_valida"), transaction.atomic():
        ItemDeMaterialCarga.objects.bulk_create([item])


def test_postos_e_material_ficam_na_ordem_do_cadastro(ficticios):
    PostoDeServico.objects.create(unidade=ficticios.piloto, nome="Almoxarifado")
    ItemDeMaterialCarga.objects.create(unidade=ficticios.piloto, nome="Apitos", quantidade_de_referencia=2)
    assert list(ficticios.piloto.postos_de_servico.values_list("nome", flat=True))[-1] == "Almoxarifado"
    assert list(ficticios.piloto.itens_de_material_carga.values_list("nome", flat=True))[-1] == "Apitos"


def test_turma_com_servidores_nao_se_apaga(ficticios):
    with pytest.raises(ProtectedError):
        ficticios.turmas["Equipe A"].delete()


# Unidade: município e página do Livro ------------------------------------------------------


@pytest.mark.parametrize(
    ("largura", "altura", "texto"),
    [
        (Decimal("21"), Decimal("30"), "21 × 30 cm"),
        (Decimal("21.0"), Decimal("30.0"), "21 × 30 cm"),
        (Decimal("21.5"), Decimal("29.7"), "21,5 × 29,7 cm"),
        (Decimal("20"), Decimal("40"), "20 × 40 cm"),
        (None, None, "Sem tamanho cadastrado: A4 com margens de 2 cm"),
        (Decimal("21"), None, "Sem tamanho cadastrado: A4 com margens de 2 cm"),
    ],
)
def test_descricao_da_pagina_do_livro(largura, altura, texto):
    assert descrever_pagina_do_livro(largura, altura) == texto


def test_unidade_sem_municipio_e_recusada(ficticios):
    unidade = ficticios.unidade_2
    unidade.municipio = "   "
    with pytest.raises(ValidationError) as erro:
        unidade.full_clean()
    assert erro.value.message_dict["municipio"] == ["Informe o município da unidade."]


@pytest.mark.parametrize(("largura", "altura"), [(Decimal("21"), None), (None, Decimal("30"))])
def test_pagina_do_livro_precisa_das_duas_medidas(ficticios, largura, altura):
    unidade = ficticios.unidade_2
    unidade.livro_largura_cm, unidade.livro_altura_cm = largura, altura
    with pytest.raises(ValidationError) as erro:
        unidade.full_clean()
    assert erro.value.messages == [MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA]


@pytest.mark.parametrize(
    ("largura", "altura", "aceita"),
    [
        ("12", "15", True),
        ("35", "45", True),
        ("11.9", "30", False),
        ("35.1", "30", False),
        ("21", "14.9", False),
        ("21", "45.1", False),
    ],
)
def test_limites_da_pagina_do_livro(ficticios, largura, altura, aceita):
    unidade = ficticios.unidade_2
    unidade.livro_largura_cm, unidade.livro_altura_cm = Decimal(largura), Decimal(altura)
    if aceita:
        unidade.full_clean()
    else:
        with pytest.raises(ValidationError):
            unidade.full_clean()


@pytest.mark.parametrize(
    ("campos", "regra"),
    [
        ({"livro_largura_cm": Decimal("21")}, "unidade_pagina_do_livro_completa"),
        ({"livro_largura_cm": Decimal("50"), "livro_altura_cm": Decimal("30")}, "unidade_largura_do_livro_valida"),
        ({"livro_largura_cm": Decimal("21"), "livro_altura_cm": Decimal("50")}, "unidade_altura_do_livro_valida"),
    ],
)
def test_banco_recusa_pagina_do_livro_errada(ficticios, campos, regra):
    with pytest.raises(IntegrityError, match=regra), transaction.atomic():
        Unidade.objects.filter(pk=ficticios.unidade_2.pk).update(**campos)


def test_lista_de_nomes_por_alojamento_vem_desmarcada(ficticios):
    assert Unidade._meta.get_field("imprimir_relacao_nominal").default is False
    assert not ficticios.piloto.imprimir_relacao_nominal


# Na área de administração --------------------------------------------------------------------


def test_administrador_ve_os_cadastros_novos(client, entrar_como):
    entrar_como("admin.ti")
    html = client.get(reverse("admin:index")).content.decode()
    for titulo in ["Turmas", "Postos de serviço", "Viaturas", "Itens de material carga"]:
        assert titulo in html
    assert "Usuários e quadro de servidores" in html


@pytest.mark.parametrize("identificacao", OUTROS_PERFIS)
@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_outros_perfis_nao_veem_nem_mudam_os_cadastros_novos(
    client, entrar_como, ficticios, identificacao, modelo, campo, existente
):
    entrar_como(identificacao)
    objeto = modelo.objects.get(unidade=ficticios.piloto, **{campo: existente})
    for endereco in [
        _endereco(modelo, "changelist"),
        _endereco(modelo, "add"),
        _endereco(modelo, "change", objeto.pk),
    ]:
        assert client.get(endereco, follow=True).status_code == 403
    resposta = client.post(_endereco(modelo, "change", objeto.pk), {campo: "Mudado"}, follow=True)
    assert resposta.status_code == 403
    objeto.refresh_from_db()
    assert getattr(objeto, campo) == existente


@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_cadastros_novos_nao_se_apagam_nem_pelo_administrador(client, entrar_como, ficticios, modelo, campo, existente):
    entrar_como("admin.ti")
    objeto = modelo.objects.get(unidade=ficticios.piloto, **{campo: existente})
    assert client.post(_endereco(modelo, "delete", objeto.pk), {"post": "yes"}).status_code == 403
    resposta = client.post(
        _endereco(modelo, "changelist"), {"action": "delete_selected", "_selected_action": [str(objeto.pk)]}
    )
    assert resposta.status_code in (200, 302)
    assert modelo.objects.filter(pk=objeto.pk).exists()
    alterar = client.get(_endereco(modelo, "change", objeto.pk)).content.decode()
    assert _endereco(modelo, "delete", objeto.pk) not in alterar


@pytest.mark.parametrize(("modelo", "campo", "existente"), CADASTROS)
def test_unidade_fica_fixa_depois_do_cadastro(client, entrar_como, ficticios, modelo, campo, existente):
    entrar_como("admin.ti")
    objeto = modelo.objects.get(unidade=ficticios.piloto, **{campo: existente})
    endereco = _endereco(modelo, "change", objeto.pk)
    campos = campos_do_formulario(client.get(endereco))
    assert "unidade" not in campos
    campos["unidade"] = str(ficticios.unidade_2.pk)
    assert client.post(endereco, campos).status_code == 302
    objeto.refresh_from_db()
    assert objeto.unidade == ficticios.piloto


@pytest.mark.parametrize(
    ("modelo", "campo", "existente", "outro"),
    [
        (Turma, "nome", "Equipe A", "Equipe B"),
        (PostoDeServico, "nome", "Portaria", "Pátio"),
        (ItemDeMaterialCarga, "nome", "Lanternas", "Algemas"),
    ],
)
def test_renomear_para_um_nome_que_ja_existe_na_unidade_mostra_o_erro(
    client, entrar_como, ficticios, modelo, campo, existente, outro
):
    entrar_como("admin.ti")
    objeto = modelo.objects.get(unidade=ficticios.piloto, **{campo: existente})
    endereco = _endereco(modelo, "change", objeto.pk)
    campos = campos_do_formulario(client.get(endereco))
    campos[campo] = outro
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 200
    assert "Já existe" in resposta.content.decode()
    objeto.refresh_from_db()
    assert getattr(objeto, campo) == existente


def test_renomear_viatura_para_identificacao_que_ja_existe_mostra_o_erro(client, entrar_como, ficticios):
    Viatura.objects.create(unidade=ficticios.piloto, identificacao="VTR FICTÍCIA 02")
    entrar_como("admin.ti")
    viatura = Viatura.objects.get(identificacao="VTR FICTÍCIA 02")
    endereco = _endereco(Viatura, "change", viatura.pk)
    campos = campos_do_formulario(client.get(endereco))
    campos["identificacao"] = "VTR FICTÍCIA 01"
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 200
    assert "Já existe" in resposta.content.decode()


def test_cadastrar_turma_nova_fica_na_auditoria(client, entrar_como, ficticios):
    administrador = entrar_como("admin.ti")
    campos = campos_do_formulario(client.get(_endereco(Turma, "add")))
    campos.update({"unidade": str(ficticios.unidade_2.pk), "nome": "  Equipe Dois  ", "ativa": "on"})
    assert client.post(_endereco(Turma, "add"), campos).status_code == 302
    turma = Turma.objects.get(nome="Equipe Dois")
    assert turma.unidade == ficticios.unidade_2

    registro = RegistroDeAuditoria.objects.get(acao=Acao.CRIACAO, objeto_id=str(turma.pk))
    assert registro.usuario == administrador
    assert registro.objeto_descricao == "Equipe Dois (Unidade Fictícia 2)"
    assert registro.unidade == ficticios.unidade_2


def test_cadastrar_nome_repetido_pela_tela_mostra_o_erro(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    campos = campos_do_formulario(client.get(_endereco(PostoDeServico, "add")))
    campos.update({"unidade": str(ficticios.piloto.pk), "nome": "Portaria"})
    resposta = client.post(_endereco(PostoDeServico, "add"), campos)
    assert resposta.status_code == 200
    assert "Já existe" in resposta.content.decode()
    assert PostoDeServico.objects.filter(nome="Portaria").count() == 1


def test_desativar_um_posto_fica_na_auditoria(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    posto = PostoDeServico.objects.get(unidade=ficticios.piloto, nome="Ronda")
    endereco = _endereco(PostoDeServico, "change", posto.pk)
    campos = campos_do_formulario(client.get(endereco))
    del campos["ativo"]
    assert client.post(endereco, campos).status_code == 302
    posto.refresh_from_db()
    assert not posto.ativo
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ALTERACAO, objeto_id=str(posto.pk))
    assert "Ativo" in registro.detalhe


def test_material_com_quantidade_fora_do_limite_e_recusado_na_tela(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    item = ItemDeMaterialCarga.objects.get(unidade=ficticios.piloto, nome="Lanternas")
    endereco = _endereco(ItemDeMaterialCarga, "change", item.pk)
    campos = campos_do_formulario(client.get(endereco))
    campos["quantidade_de_referencia"] = "0"
    assert client.post(endereco, campos).status_code == 200
    item.refresh_from_db()
    assert item.quantidade_de_referencia == 4


def test_lista_de_turmas_mostra_os_servidores_ativos(client, entrar_como, ficticios):
    from cadastros.models import Usuario

    entrar_como("admin.ti")
    endereco = _endereco(Turma, "changelist")
    html = client.get(endereco).content.decode()
    assert html.count('<td class="field-servidores_ativos">12</td>') == 5

    Usuario.objects.filter(identificacao_funcional="servidor.a01").update(is_active=False)
    html = client.get(endereco).content.decode()
    assert html.count('<td class="field-servidores_ativos">12</td>') == 4
    assert '<td class="field-servidores_ativos">11</td>' in html


def test_pagina_da_turma_mostra_os_servidores_so_para_leitura(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    turma = ficticios.turmas["Equipe D"]
    resposta = client.get(_endereco(Turma, "change", turma.pk))
    html = resposta.content.decode()
    assert "coordenador.piloto" in html
    assert "servidor.d01" in html
    # O link de cada um é para ver o cadastro ("Visualizar"), e não para mudar a turma por aqui.
    assert html.count('class="inlineviewlink"') == 12
    assert "inlinechangelink" not in html
    # Só os campos escondidos que o Django precisa: nada para mudar.
    campos = campos_do_formulario(resposta)
    assert {nome for nome in campos if nome.startswith("servidores-0-")} == {"servidores-0-id", "servidores-0-turma"}


def test_administrador_cadastra_a_pagina_do_livro_com_virgula(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    html = client.get(endereco).content.decode()
    assert "Impressão da passagem para colar no Livro" in html
    campos = campos_do_formulario(client.get(endereco))
    campos.update(
        {
            "livro_largura_cm": "21,5",
            "livro_altura_cm": "29,7",
            "imprimir_relacao_nominal": "on",
            "municipio": " Outro Município Fictício ",
        }
    )
    assert client.post(endereco, campos).status_code == 302
    unidade.refresh_from_db()
    assert (unidade.livro_largura_cm, unidade.livro_altura_cm) == (Decimal("21.5"), Decimal("29.7"))
    assert unidade.imprimir_relacao_nominal
    assert unidade.municipio == "Outro Município Fictício"
    assert campos_do_formulario(client.get(endereco))["livro_largura_cm"] == "21,5"


@pytest.mark.parametrize(
    ("trocas", "mensagem"),
    [
        ({"municipio": "  "}, ["Este campo é obrigatório."]),
        ({"livro_largura_cm": "21", "livro_altura_cm": ""}, [MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA]),
        ({"livro_largura_cm": "", "livro_altura_cm": "30"}, [MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA]),
        # Um erro de cada vez: a medida fora do limite não traz junto o aviso das duas medidas.
        ({"livro_largura_cm": "210", "livro_altura_cm": "30"}, ["Certifique-se que este valor seja menor ou igual a 35."]),
        ({"livro_largura_cm": "11,5", "livro_altura_cm": "30"}, ["Certifique-se que este valor seja maior ou igual a 12."]),
        ({"livro_largura_cm": "21", "livro_altura_cm": "45,5"}, ["Certifique-se que este valor seja menor ou igual a 45."]),
        ({"livro_largura_cm": "21,55", "livro_altura_cm": "30"}, ["Certifique-se de que não tenha mais de 1 casa decimal."]),
        ({"livro_largura_cm": "vinte", "livro_altura_cm": "30"}, ["Informe um número."]),
    ],
)
def test_unidade_com_dado_errado_e_recusada_na_tela(client, entrar_como, ficticios, trocas, mensagem):
    entrar_como("admin.ti")
    unidade = ficticios.unidade_2
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos.update(trocas)
    resposta = client.post(endereco, campos)
    assert resposta.status_code == 200
    assert _erros_na_tela(resposta) == mensagem
    unidade.refresh_from_db()
    assert unidade.municipio == "Outro Município Fictício"
    assert unidade.livro_largura_cm is None


def test_lista_de_unidades_mostra_municipio_e_pagina_do_livro(client, entrar_como):
    entrar_como("admin.ti")
    html = client.get(reverse("admin:cadastros_unidade_changelist")).content.decode()
    assert "Município Fictício" in html
    assert "21 × 30 cm" in html
    assert "Sem tamanho cadastrado: A4 com margens de 2 cm" in html


def test_mudar_a_pagina_do_livro_fica_na_auditoria_sem_as_medidas(client, entrar_como, ficticios):
    entrar_como("admin.ti")
    unidade = ficticios.piloto
    endereco = reverse("admin:cadastros_unidade_change", args=[unidade.pk])
    campos = campos_do_formulario(client.get(endereco))
    campos.update({"livro_largura_cm": "22", "livro_altura_cm": "32"})
    assert client.post(endereco, campos).status_code == 302
    registro = RegistroDeAuditoria.objects.get(acao=Acao.ALTERACAO, objeto_id=str(unidade.pk))
    assert "Largura da página do Livro (cm)" in registro.detalhe
    assert "22" not in registro.detalhe
