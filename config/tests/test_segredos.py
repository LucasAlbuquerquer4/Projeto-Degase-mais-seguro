"""
Testes da regra 7 do CLAUDE.md: segredos fora do código.

- A produção se recusa a iniciar sem as variáveis de ambiente obrigatórias.
- A produção exige PostgreSQL e passa na verificação de segurança do Django.
- O git ignora .env, bancos de dados, backups e exportações.
"""

import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from django.conf import settings

RAIZ = Path(settings.BASE_DIR)


def _rodar(comando, variaveis):
    """Roda um comando num processo separado, só com as variáveis indicadas."""
    ambiente = {
        chave: valor
        for chave, valor in os.environ.items()
        if not chave.startswith("DJANGO_") and chave != "DATABASE_URL"
    }
    ambiente.update(variaveis)
    return subprocess.run(
        [sys.executable, *comando],
        cwd=RAIZ,
        env=ambiente,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _producao_ficticia(**trocas):
    """Variáveis de produção bem formadas, mas inventadas (nenhum segredo real)."""
    variaveis = {
        "DJANGO_SETTINGS_MODULE": "config.settings.producao",
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(50),
        "DJANGO_ALLOWED_HOSTS": "profetas.exemplo.invalid",
        "DATABASE_URL": "postgres://exemplo@localhost:5432/profetas",
    }
    variaveis.update(trocas)
    return variaveis


def test_producao_se_recusa_a_iniciar_sem_a_chave_secreta():
    resultado = _rodar(["-c", "import config.settings.producao"], {})
    assert resultado.returncode != 0
    assert "Falta a variável de ambiente DJANGO_SECRET_KEY" in resultado.stderr


def test_producao_recusa_chave_curta():
    resultado = _rodar(
        ["-c", "import config.settings.producao"],
        _producao_ficticia(DJANGO_SECRET_KEY="curta"),
    )
    assert resultado.returncode != 0
    assert "50 ou mais caracteres" in resultado.stderr


def test_producao_exige_postgresql():
    resultado = _rodar(
        ["-c", "import config.settings.producao"],
        _producao_ficticia(DATABASE_URL="sqlite:///banco.sqlite3"),
    )
    assert resultado.returncode != 0
    assert "PostgreSQL" in resultado.stderr


def test_producao_le_o_numero_de_proxies_da_auditoria():
    codigo = "import config.settings.producao as p; print(p.NUMERO_DE_PROXIES)"
    sem_proxy = _rodar(["-c", codigo], _producao_ficticia())
    assert sem_proxy.returncode == 0, sem_proxy.stderr
    assert sem_proxy.stdout.strip() == "0"

    com_proxy = _rodar(["-c", codigo], _producao_ficticia(DJANGO_NUMERO_DE_PROXIES="1"))
    assert com_proxy.stdout.strip() == "1"

    negativo = _rodar(["-c", codigo], _producao_ficticia(DJANGO_NUMERO_DE_PROXIES="-1"))
    assert negativo.returncode != 0
    assert "não pode ser negativo" in negativo.stderr


def test_producao_passa_na_verificacao_de_seguranca_do_django():
    resultado = _rodar(
        ["manage.py", "check", "--deploy", "--fail-level", "WARNING"],
        _producao_ficticia(),
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


def _exige_repositorio_git():
    if shutil.which("git") is None or not (RAIZ / ".git").exists():
        pytest.skip("Sem git nesta máquina: a lista de arquivos ignorados não pode ser conferida.")


@pytest.mark.parametrize(
    "caminho",
    [
        ".env",
        ".env.producao",
        "db.sqlite3",
        "dump.sql",
        "backups/banco-2027-01-01.dump",
        "exportacoes/relatorio.csv",
        "qualquer_pasta/planilha.csv",
        "qualquer_pasta/planilha.xlsx",
        "sistema.log",
    ],
)
def test_git_nunca_guarda_segredos_bancos_backups_e_exportacoes(caminho):
    _exige_repositorio_git()
    resultado = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", caminho], cwd=RAIZ
    )
    assert resultado.returncode == 0, f"{caminho} não está sendo ignorado pelo git"


@pytest.mark.parametrize(
    "caminho",
    [".env.example", "exemplos/retroativo_ficticio.csv", "requisitos.md", "CLAUDE.md"],
)
def test_git_guarda_os_arquivos_do_projeto(caminho):
    _exige_repositorio_git()
    resultado = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", caminho], cwd=RAIZ
    )
    assert resultado.returncode == 1, f"{caminho} está sendo ignorado pelo git por engano"
