"""Testes do comando de dados fictícios (seções 12 e 13.1)."""

import io

import pytest
from django.core.management import CommandError, call_command

from cadastros.ficticios import (
    PILOTO,
    SENHA_DE_DESENVOLVIMENTO,
    TURMA_DOS_USUARIOS_DE_TESTE,
    UNIDADE_2,
    USUARIOS_DE_TESTE,
)
from cadastros.models import (
    Ala,
    Alojamento,
    Camera,
    Fase,
    ItemDeMaterialCarga,
    PontoCego,
    PostoDeServico,
    Turma,
    Unidade,
    Usuario,
    Viatura,
)
from cadastros.perfis import SEM_ACESSO, Perfil

# 4 turmas de 12 na Unidade Piloto, mais 2 diaristas, e 1 turma de 12 na
# Unidade 2. Os 7 usuários de teste que estão numa turma contam entre os 12.
QUADRO_SEM_ACESSO = 4 * 12 + 2 + 12 - len(TURMA_DOS_USUARIOS_DE_TESTE)

pytestmark = pytest.mark.django_db


def _rodar():
    call_command("dados_ficticios", stdout=io.StringIO())


def test_cria_as_unidades_da_secao_13_1():
    _rodar()
    piloto = Unidade.objects.get(nome=PILOTO)
    assert piloto.fase == Fase.FASE_3
    assert sorted(piloto.alas.values_list("nome", flat=True)) == ["Ala A", "Ala B", "Ala C"]
    assert set(piloto.alas.values_list("capacidade", flat=True)) == {8}
    for ala in piloto.alas.all():
        assert ala.alojamentos.count() == 2
        assert ala.cameras.count() == 2
    assert list(piloto.pontos_cegos.values_list("descricao", flat=True)) == ["Corredor de serviço"]

    unidade_2 = Unidade.objects.get(nome=UNIDADE_2)
    assert unidade_2.fase == Fase.FASE_2
    assert unidade_2.alas.count() == 1


def test_cria_um_usuario_para_cada_perfil_e_tres_da_unidade_2():
    _rodar()
    com_acesso = Usuario.objects.exclude(perfil=SEM_ACESSO)
    assert set(com_acesso.values_list("perfil", flat=True)) == set(Perfil.values)
    piloto = Unidade.objects.get(nome=PILOTO)
    unidade_2 = Unidade.objects.get(nome=UNIDADE_2)
    assert set(
        com_acesso.filter(unidade=unidade_2).values_list("perfil", flat=True)
    ) == {Perfil.AGENTE, Perfil.COORDENADOR, Perfil.DIRECAO}
    for perfil in [Perfil.AGENTE, Perfil.EQUIPE_TECNICA, Perfil.DIRECAO]:
        assert Usuario.objects.filter(perfil=perfil, unidade=piloto).count() == 1
    # Um coordenador para cada turma da Unidade Piloto (seção 13.1).
    assert set(
        Usuario.objects.filter(perfil=Perfil.COORDENADOR, unidade=piloto).values_list(
            "identificacao_funcional", flat=True
        )
    ) == {"coordenador.piloto", "coordenador2.piloto", "coordenador3.piloto", "coordenador4.piloto"}


def test_agentes_coordenadores_e_servidores_do_quadro_tem_cargo():
    _rodar()
    for usuario in Usuario.objects.all():
        if usuario.perfil in (Perfil.AGENTE, Perfil.COORDENADOR) or usuario.no_quadro:
            assert usuario.cargo == "Agente socioeducativo"
        else:
            assert usuario.cargo == ""


def test_unidades_tem_municipio_e_pagina_do_livro():
    from decimal import Decimal

    _rodar()
    piloto = Unidade.objects.get(nome=PILOTO)
    unidade_2 = Unidade.objects.get(nome=UNIDADE_2)
    assert piloto.municipio == "Município Fictício"
    assert unidade_2.municipio == "Outro Município Fictício"
    assert (piloto.livro_largura_cm, piloto.livro_altura_cm) == (Decimal("21"), Decimal("30"))
    assert piloto.descricao_da_pagina_do_livro() == "21 × 30 cm"
    # A Unidade 2 fica sem o tamanho, para testar o padrão A4 (seção 13.1).
    assert (unidade_2.livro_largura_cm, unidade_2.livro_altura_cm) == (None, None)
    assert not piloto.imprimir_relacao_nominal and not unidade_2.imprimir_relacao_nominal


def test_cria_as_turmas_e_o_quadro_de_servidores():
    _rodar()
    piloto = Unidade.objects.get(nome=PILOTO)
    unidade_2 = Unidade.objects.get(nome=UNIDADE_2)
    assert list(piloto.turmas.values_list("nome", flat=True)) == [
        "Equipe A",
        "Equipe B",
        "Equipe C",
        "Equipe D",
    ]
    assert list(unidade_2.turmas.values_list("nome", flat=True)) == ["Equipe Única"]
    for turma in Turma.objects.all():
        assert turma.ativa
        assert turma.servidores.filter(is_active=True).count() == 12

    # Os usuários de teste de agente e coordenador estão nas suas turmas.
    for identificacao, nome_da_turma in TURMA_DOS_USUARIOS_DE_TESTE.items():
        assert Usuario.objects.get(identificacao_funcional=identificacao).turma.nome == nome_da_turma
    for identificacao in ("direcao.piloto", "tecnica.piloto", "direcao.u2", "admin.ti"):
        assert not Usuario.objects.get(identificacao_funcional=identificacao).no_quadro

    diaristas = Usuario.objects.filter(diarista=True)
    assert diaristas.count() == 2
    assert {(d.unidade, d.horario_de_expediente) for d in diaristas} == {(piloto, "8h às 17h")}

    # Os outros servidores do quadro: nomes inventados, sem acesso e sem senha.
    sem_acesso = Usuario.objects.filter(perfil=SEM_ACESSO)
    assert sem_acesso.count() == QUADRO_SEM_ACESSO
    assert sem_acesso.get(identificacao_funcional="servidor.a01").nome == "Servidor Fictício A01"
    assert sem_acesso.get(identificacao_funcional="servidor.u01").unidade == unidade_2
    for servidor in sem_acesso:
        assert servidor.nome.startswith("Servidor Fictício ")
        assert not servidor.has_usable_password()


def test_todo_o_quadro_ficticio_segue_as_regras_do_cadastro():
    """O quadro entra de uma vez no banco: aqui ele passa pela conferência completa."""
    _rodar()
    for usuario in Usuario.objects.select_related("turma"):
        usuario.full_clean()


def test_servidor_sem_acesso_nao_entra(client):
    _rodar()
    for identificacao in ("servidor.a01", "diarista.01", "servidor.u01"):
        assert not client.login(identificacao_funcional=identificacao, password=SENHA_DE_DESENVOLVIMENTO)


def test_cria_postos_viatura_e_material_carga_na_ordem_da_lista():
    _rodar()
    piloto = Unidade.objects.get(nome=PILOTO)
    assert list(piloto.postos_de_servico.values_list("nome", flat=True)) == [
        "Portaria",
        "Ala A",
        "Ala B",
        "Ala C",
        "Pátio",
        "Ronda",
    ]
    assert list(piloto.viaturas.values_list("identificacao", flat=True)) == ["VTR FICTÍCIA 01"]
    assert list(piloto.itens_de_material_carga.values_list("nome", "quantidade_de_referencia")) == [
        ("Radiocomunicadores", 6),
        ("Baterias reserva", 6),
        ("Carregadores", 3),
        ("Detectores de metal", 2),
        ("Algemas", 4),
        ("Chaves de algema", 4),
        ("Lanternas", 4),
        ("Cadeados", 10),
        ("Luminárias de emergência", 4),
        ("Gerador de energia", 1),
        ("Extintores de incêndio", 6),
        ("Mangueiras", 2),
        ("Chaves da unidade", 30),
    ]
    for modelo in (PostoDeServico, Viatura, ItemDeMaterialCarga):
        assert not modelo.objects.filter(unidade__nome=UNIDADE_2).exists()


def test_cria_o_plantao_de_hoje_aberto_na_unidade_piloto():
    from django.utils import timezone

    from plantao.models import Plantao

    _rodar()
    plantao = Plantao.objects.get(seguinte__isnull=True)
    assert plantao.unidade.nome == PILOTO
    assert plantao.aberto
    assert plantao.coordenador.identificacao_funcional == "coordenador.piloto"
    assert (plantao.efetivo_previsto, plantao.efetivo_presente) == (12, 10)
    assert (plantao.escala_horas, plantao.escala_regime) == (24, "24x72")
    assert plantao.leu_o_livro_em == plantao.assumido_em
    agora = timezone.localtime()
    assert timezone.localtime(plantao.assumido_em).date() == agora.date()
    assert plantao.assumido_em <= timezone.now()
    assert not plantao.inconsistencias.exists()
    assert plantao.cargo_do_coordenador == "Agente socioeducativo"
    assert not Plantao.objects.filter(unidade__nome=UNIDADE_2).exists()


def test_cria_as_passagens_confirmadas_dos_3_plantoes_anteriores():
    from datetime import timedelta

    from plantao.consultas import montar_passagem
    from plantao.models import Inconsistencia, Plantao

    _rodar()
    hoje = Plantao.objects.get(seguinte__isnull=True)
    corrente = [hoje]
    while corrente[-1].anterior is not None:
        corrente.append(corrente[-1].anterior)
    anteriores = list(reversed(corrente[1:]))
    assert len(anteriores) == 3 and Plantao.objects.count() == 4
    # Um plantão por turma, na ordem A, B, C e D (seção 13.1).
    assert [p.coordenador.identificacao_funcional for p in anteriores + [hoje]] == [
        "coordenador2.piloto",
        "coordenador3.piloto",
        "coordenador4.piloto",
        "coordenador.piloto",
    ]
    assert [p.coordenador.turma.nome for p in anteriores + [hoje]] == [
        "Equipe A",
        "Equipe B",
        "Equipe C",
        "Equipe D",
    ]
    # O efetivo previsto de hoje é o número de servidores ativos da turma D.
    assert hoje.efetivo_previsto == hoje.coordenador.turma.servidores.filter(is_active=True).count()
    totais_no_fim = []
    for plantao in anteriores:
        passagem = montar_passagem(plantao)
        assert passagem.situacao == "Passada e recebida"
        assert passagem.passo.coordenador == plantao.coordenador
        assert passagem.recebimento.assumido_em - plantao.assumido_em == timedelta(hours=24)
        assert passagem.passo.confirmado_em < passagem.recebimento.assumido_em
        for parte in (passagem.efetivo, passagem.matinal, passagem.noturno, passagem.conferencia):
            assert len(parte.versoes) == 1
        assert passagem.pendencias.atual.texto
        assert passagem.conferencia.atual.integridade_conferida
        assert passagem.conferencia.atual.total == passagem.noturno.atual.total
        assert sum(len(linhas) for _, _, linhas in passagem.matinal.atual.alas) == 6
        totais_no_fim.append(passagem.conferencia.atual.total)
    # Hoje, como nas fichas da seção 13.2: ala A com 6, B com 7 e C com 5.
    noturno_de_ontem = montar_passagem(anteriores[-1]).noturno.atual
    assert [(ala, total) for ala, total, _ in noturno_de_ontem.alas] == [
        ("Ala A", 6),
        ("Ala B", 7),
        ("Ala C", 5),
    ]
    assert totais_no_fim == [17, 17, 18]
    assert not Inconsistencia.objects.exists()
    # A passagem de hoje começa em branco.
    assert montar_passagem(hoje).situacao == "Em preenchimento"
    assert montar_passagem(hoje).efetivo.atual is None


def test_todos_os_usuarios_de_teste_entram_com_a_senha_de_desenvolvimento(client):
    _rodar()
    for identificacao, *_ in USUARIOS_DE_TESTE:
        assert client.login(identificacao_funcional=identificacao, password=SENHA_DE_DESENVOLVIMENTO)
        client.logout()


def test_pode_rodar_de_novo_e_da_o_mesmo_resultado():
    from auditoria.models import RegistroDeAuditoria
    from plantao.models import Confere, ContagemNoAlojamento, Passo, Plantao

    modelos = (Unidade, Ala, Alojamento, Camera, PontoCego, Usuario)
    modelos += (Turma, PostoDeServico, Viatura, ItemDeMaterialCarga)
    modelos += (Plantao, Confere, ContagemNoAlojamento, Passo, RegistroDeAuditoria)
    _rodar()
    contagem = [m.objects.count() for m in modelos]
    _rodar()
    assert [m.objects.count() for m in modelos] == contagem
    # 3 plantões anteriores com 2 conferes cada, de 6 alojamentos. Os dados
    # fictícios não geram auditoria: ninguém fez nada no sistema.
    usuarios = len(USUARIOS_DE_TESTE) + QUADRO_SEM_ACESSO
    assert contagem == [2, 4, 8, 6, 1, usuarios, 5, 6, 1, 13, 4, 6, 36, 3, 0]


def test_recusa_rodar_em_producao_e_nao_apaga_nada(settings, ficticios):
    settings.AMBIENTE = "producao"
    with pytest.raises(CommandError, match="só roda em desenvolvimento"):
        _rodar()
    assert Unidade.objects.count() == 2
    assert Usuario.objects.count() == len(USUARIOS_DE_TESTE) + QUADRO_SEM_ACESSO
