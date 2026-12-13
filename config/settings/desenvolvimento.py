"""
Ambiente de desenvolvimento: o computador de quem programa.

Lê o arquivo .env, se existir (modelo em .env.example). Sem .env, usa
SQLite (arquivo db.sqlite3) e uma chave que só serve para desenvolvimento.
Aqui só entram dados fictícios (regra 1 do CLAUDE.md).
"""

from .base import *  # noqa: F403
from .base import BASE_DIR, env

env.read_env(BASE_DIR / ".env")

AMBIENTE = "desenvolvimento"

DEBUG = env.bool("DJANGO_DEBUG", default=True)

# Esta chave não é segredo: só vale no desenvolvimento.
# Em produção a chave vem obrigatoriamente do ambiente (producao.py).
SECRET_KEY = env.str("DJANGO_SECRET_KEY", default="") or "inseguro-somente-para-desenvolvimento"

ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[]) or ["localhost", "127.0.0.1", "[::1]"]

if env.str("DATABASE_URL", default=""):
    DATABASES = {"default": env.db("DATABASE_URL")}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
