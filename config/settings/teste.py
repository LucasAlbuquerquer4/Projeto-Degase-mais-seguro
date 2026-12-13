"""
Ambiente dos testes automáticos (pytest).

Não lê o .env: os testes dão sempre o mesmo resultado, em qualquer computador.
"""

from .base import *  # noqa: F403

AMBIENTE = "teste"
DEBUG = False

SECRET_KEY = "somente-para-os-testes-automaticos"
ALLOWED_HOSTS = ["testserver", "localhost"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Guarda as senhas de teste de um jeito rápido, para os testes rodarem depressa.
# Isso vale só aqui: no desenvolvimento e na produção, o Django usa o padrão seguro.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
