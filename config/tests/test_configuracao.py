"""Testes da configuração geral: módulos, idioma, fuso, datas, sessão, senha e logs."""

import datetime
import logging

import pytest
from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import formats, timezone, translation
from django.utils.log import AdminEmailHandler

MODULOS = [
    "cadastros",
    "plantao",
    "intercorrencias",
    "sinais",
    "fichas",
    "relatorios",
    "auditoria",
    "integracoes",
]


@pytest.mark.parametrize("modulo", MODULOS)
def test_cada_modulo_do_claude_md_esta_instalado(modulo):
    assert apps.is_installed(modulo)


def test_usuario_e_o_do_proprio_sistema():
    assert get_user_model()._meta.label == "cadastros.Usuario"


def test_idioma_portugues_e_fuso_de_brasilia():
    assert settings.LANGUAGE_CODE == "pt-br"
    assert settings.TIME_ZONE == "America/Sao_Paulo"
    assert settings.USE_TZ is True


def test_data_no_formato_dd_mm_aaaa():
    with translation.override("pt-br"):
        assert formats.date_format(datetime.date(2026, 12, 13)) == "13/12/2026"


def test_hora_mostrada_no_horario_de_brasilia():
    meio_dia_em_greenwich = datetime.datetime(2026, 12, 13, 12, 0, tzinfo=datetime.UTC)
    hora_local = timezone.localtime(meio_dia_em_greenwich)
    with translation.override("pt-br"):
        assert formats.date_format(hora_local, "DATETIME_FORMAT") == "13/12/2026 09:00"


def test_sessao_expira_apos_30_minutos_sem_uso():
    assert settings.SESSION_COOKIE_AGE == 30 * 60
    # Cada uso renova o prazo: só expira quem fica 30 minutos parado.
    assert settings.SESSION_SAVE_EVERY_REQUEST is True


@pytest.mark.parametrize(
    "senha",
    [
        "Curta-1",  # menos de 12 caracteres
        "123456789012",  # só números
        "password1234",  # senha comum
    ],
)
def test_senha_fraca_e_recusada(senha):
    with pytest.raises(ValidationError):
        validate_password(senha)


def test_senha_parecida_com_o_usuario_e_recusada():
    usuario = get_user_model()(identificacao_funcional="servidor.ficticio", nome="Servidor Fictício")
    with pytest.raises(ValidationError):
        validate_password("servidor.ficticio1", user=usuario)


def test_senha_forte_e_aceita():
    validate_password("Plantao-Seguro-2027")


def test_logs_nao_mandam_email_com_dados_de_formulario():
    assert settings.ADMINS == []
    for nome in ["django", "django.request"]:
        logger = logging.getLogger(nome)
        while logger:
            assert not any(isinstance(h, AdminEmailHandler) for h in logger.handlers)
            logger = logger.parent if logger.propagate else None
