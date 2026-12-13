"""Testes das regras dos cadastros (seção 3) e do histórico de fases."""

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from auditoria.models import AlteracaoProibida
from cadastros.models import (
    Ala,
    Alojamento,
    Camera,
    Fase,
    FaseSemAutorizacao,
    MudancaDeFase,
    TipoDeUnidade,
    Unidade,
    Usuario,
)
from cadastros.perfis import PERFIS_DE_UNIDADE, PERFIS_SEM_UNIDADE, Perfil

pytestmark = pytest.mark.django_db


# Usuário: perfil e unidade (seção 2) ---------------------------------------


@pytest.mark.parametrize("perfil", sorted(PERFIS_DE_UNIDADE))
def test_perfil_de_unidade_precisa_de_unidade(perfil):
    usuario = Usuario(identificacao_funcional="sem.unidade", nome="Fictício", perfil=perfil)
    usuario.set_password("Plantao-Seguro-2027")
    with pytest.raises(ValidationError) as erro:
        usuario.full_clean()
    assert "unidade" in erro.value.message_dict


@pytest.mark.parametrize("perfil", sorted(PERFIS_SEM_UNIDADE))
def test_perfil_sem_unidade_nao_pode_ter_unidade(ficticios, perfil):
    usuario = Usuario(
        identificacao_funcional="com.unidade", nome="Fictício", perfil=perfil, unidade=ficticios.piloto
    )
    usuario.set_password("Plantao-Seguro-2027")
    with pytest.raises(ValidationError) as erro:
        usuario.full_clean()
    assert "unidade" in erro.value.message_dict


def test_banco_tambem_recusa_perfil_de_unidade_sem_unidade():
    # Mesmo quem passar por fora das telas esbarra na regra do banco de dados.
    with pytest.raises(IntegrityError), transaction.atomic():
        Usuario.objects.bulk_create(
            [Usuario(identificacao_funcional="x", nome="Fictício", perfil=Perfil.COORDENADOR)]
        )


def test_banco_recusa_perfil_desconhecido():
    with pytest.raises(IntegrityError), transaction.atomic():
        Usuario.objects.bulk_create(
            [Usuario(identificacao_funcional="x", nome="Fictício", perfil="periculosidade")]
        )


def test_ninguem_e_superusuario(ficticios):
    assert all(not usuario.is_superuser for usuario in ficticios.usuarios.values())


def test_so_o_administrador_mexe_nos_cadastros_e_em_mais_nada(ficticios):
    administrador = ficticios.usuarios["admin.ti"]
    assert administrador.has_perm("cadastros.change_unidade")
    assert not administrador.has_perm("auth.change_group")
    assert not administrador.has_module_perms("fichas")
    for identificacao, usuario in ficticios.usuarios.items():
        if identificacao != "admin.ti":
            assert not usuario.has_perm("cadastros.view_unidade")
            assert not usuario.has_module_perms("cadastros")


def test_createsuperuser_cria_um_administrador_sem_unidade(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "Plantao-Seguro-2027")
    call_command(
        "createsuperuser",
        interactive=False,
        identificacao_funcional="ti.ficticia",
        nome="TI Fictícia",
        verbosity=0,
    )
    usuario = Usuario.objects.get(identificacao_funcional="ti.ficticia")
    assert usuario.perfil == Perfil.ADMINISTRADOR
    assert usuario.unidade is None


# Unidade e fase (seção 3) ----------------------------------------------------


def _nova_unidade(**campos):
    padrao = {"nome": "Unidade Nova Fictícia", "tipo": TipoDeUnidade.INTERNACAO, "capacidade": 8}
    return Unidade(**{**padrao, **campos})


def test_unidade_nao_nasce_sem_autorizacao_de_fase():
    with pytest.raises(FaseSemAutorizacao):
        _nova_unidade().save()
    assert not Unidade.objects.exists()


def test_so_o_administrador_define_a_fase(ficticios):
    unidade = _nova_unidade()
    for identificacao in ficticios.usuarios:
        if identificacao == "admin.ti":
            continue
        with pytest.raises(PermissionDenied):
            unidade.definir_fase(Fase.FASE_1, ficticios.usuarios[identificacao], "SEI-FICTICIO/9")


def test_fase_exige_processo_sei(ficticios):
    with pytest.raises(ValidationError):
        _nova_unidade().definir_fase(Fase.FASE_1, ficticios.usuarios["admin.ti"], "   ")


def test_cada_mudanca_de_fase_guarda_data_autor_e_processo_sei(ficticios):
    administrador = ficticios.usuarios["admin.ti"]
    unidade = _nova_unidade()
    unidade.definir_fase(Fase.FASE_1, administrador, "SEI-FICTICIO/0010")
    unidade.save()
    unidade.definir_fase(Fase.FASE_2, administrador, "SEI-FICTICIO/0011")
    unidade.save()

    historico = list(unidade.mudancas_de_fase.all())
    assert [(m.fase_anterior, m.fase_nova) for m in historico] == [(None, 1), (1, 2)]
    assert [m.processo_sei for m in historico] == ["SEI-FICTICIO/0010", "SEI-FICTICIO/0011"]
    assert all(m.autor == administrador and m.data_hora for m in historico)


def test_mudar_a_fase_por_fora_e_recusado(ficticios):
    unidade = ficticios.piloto
    unidade.fase = Fase.FASE_1
    with pytest.raises(FaseSemAutorizacao):
        unidade.save()
    unidade.refresh_from_db()
    assert unidade.fase == Fase.FASE_3


def test_salvar_sem_mudar_a_fase_nao_cria_historico(ficticios):
    unidade = ficticios.piloto
    antes = unidade.mudancas_de_fase.count()
    unidade.capacidade = 30
    unidade.save()
    assert unidade.mudancas_de_fase.count() == antes


def test_historico_de_fase_so_cresce(ficticios):
    mudanca = ficticios.piloto.mudancas_de_fase.get()
    mudanca.processo_sei = "SEI-ALTERADO"
    with pytest.raises(AlteracaoProibida):
        mudanca.save()
    with pytest.raises(AlteracaoProibida):
        mudanca.delete()
    with pytest.raises(AlteracaoProibida):
        MudancaDeFase.objects.update(processo_sei="SEI-ALTERADO")
    with pytest.raises(AlteracaoProibida):
        MudancaDeFase.objects.all().delete()
    assert MudancaDeFase.objects.filter(processo_sei="SEI-ALTERADO").count() == 0


def test_unidade_com_historico_nao_se_apaga(ficticios):
    with pytest.raises(ProtectedError):
        ficticios.unidade_2.delete()


# Ala, alojamento e câmera ----------------------------------------------------


def test_nome_da_ala_nao_se_repete_na_unidade(ficticios):
    with pytest.raises(ValidationError):
        Ala(unidade=ficticios.piloto, nome="Ala A", capacidade=8).full_clean()
    # Na outra unidade, o mesmo nome pode.
    Ala(unidade=ficticios.unidade_2, nome="Ala B", capacidade=8).full_clean()


def test_ala_em_uso_nao_se_apaga(ficticios):
    with pytest.raises(ProtectedError):
        ficticios.piloto.alas.get(nome="Ala A").delete()


def test_ala_sem_uso_pode_ser_apagada(ficticios):
    ala = Ala.objects.create(unidade=ficticios.piloto, nome="Ala Errada", capacidade=8)
    ala.delete()
    assert not Ala.objects.filter(nome="Ala Errada").exists()


def test_alojamento_nao_se_repete_na_ala(ficticios):
    ala = ficticios.piloto.alas.get(nome="Ala A")
    with pytest.raises(ValidationError):
        Alojamento(ala=ala, identificacao="A1", capacidade=4).full_clean()


@pytest.mark.parametrize(
    ("com_ala", "area", "campo_com_erro"),
    [
        (True, "pátio", "area"),  # as duas coisas
        (False, "", "area"),  # nenhuma
    ],
)
def test_camera_cobre_a_ala_ou_a_area(ficticios, com_ala, area, campo_com_erro):
    ala = ficticios.piloto.alas.get(nome="Ala A") if com_ala else None
    camera = Camera(unidade=ficticios.piloto, codigo="CAM-NOVA", ala=ala, area=area)
    with pytest.raises(ValidationError) as erro:
        camera.full_clean()
    assert campo_com_erro in erro.value.message_dict


def test_camera_de_area_e_aceita(ficticios):
    Camera(unidade=ficticios.piloto, codigo="CAM-PATIO", area="pátio").full_clean()


def test_camera_nao_cobre_ala_de_outra_unidade(ficticios):
    ala_da_outra = ficticios.unidade_2.alas.get()
    camera = Camera(unidade=ficticios.piloto, codigo="CAM-NOVA", ala=ala_da_outra)
    with pytest.raises(ValidationError) as erro:
        camera.full_clean()
    assert "ala" in erro.value.message_dict


def test_codigo_da_camera_nao_se_repete_na_unidade(ficticios):
    ala = ficticios.piloto.alas.get(nome="Ala B")
    with pytest.raises(ValidationError):
        Camera(unidade=ficticios.piloto, codigo="CAM-A1", ala=ala).full_clean()
