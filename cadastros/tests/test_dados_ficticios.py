"""Testes do comando de dados fictícios (seções 12 e 13.1)."""

import io

import pytest
from django.core.management import CommandError, call_command

from cadastros.ficticios import PILOTO, SENHA_DE_DESENVOLVIMENTO, UNIDADE_2, USUARIOS_DE_TESTE
from cadastros.models import Ala, Alojamento, Camera, Fase, PontoCego, Unidade, Usuario
from cadastros.perfis import Perfil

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
    assert set(Usuario.objects.values_list("perfil", flat=True)) == set(Perfil.values)
    piloto = Unidade.objects.get(nome=PILOTO)
    unidade_2 = Unidade.objects.get(nome=UNIDADE_2)
    assert set(
        Usuario.objects.filter(unidade=unidade_2).values_list("perfil", flat=True)
    ) == {Perfil.AGENTE, Perfil.COORDENADOR, Perfil.DIRECAO}
    for perfil in [Perfil.AGENTE, Perfil.COORDENADOR, Perfil.EQUIPE_TECNICA, Perfil.DIRECAO]:
        assert Usuario.objects.filter(perfil=perfil, unidade=piloto).count() == 1


def test_todos_os_usuarios_de_teste_entram_com_a_senha_de_desenvolvimento(client):
    _rodar()
    for identificacao, *_ in USUARIOS_DE_TESTE:
        assert client.login(identificacao_funcional=identificacao, password=SENHA_DE_DESENVOLVIMENTO)
        client.logout()


def test_pode_rodar_de_novo_e_da_o_mesmo_resultado():
    _rodar()
    contagem = [m.objects.count() for m in (Unidade, Ala, Alojamento, Camera, PontoCego, Usuario)]
    _rodar()
    assert [m.objects.count() for m in (Unidade, Ala, Alojamento, Camera, PontoCego, Usuario)] == contagem
    assert contagem == [2, 4, 8, 6, 1, len(USUARIOS_DE_TESTE)]


def test_recusa_rodar_em_producao_e_nao_apaga_nada(settings, ficticios):
    settings.AMBIENTE = "producao"
    with pytest.raises(CommandError, match="só roda em desenvolvimento"):
        _rodar()
    assert Unidade.objects.count() == 2
    assert Usuario.objects.count() == len(USUARIOS_DE_TESTE)
