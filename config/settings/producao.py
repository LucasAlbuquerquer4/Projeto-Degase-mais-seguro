"""
Ambiente de produção: o servidor oficial do DEGASE, instalado pela TI.

Tudo o que é segredo ou endereço vem de variáveis de ambiente (modelo em
.env.example). Se faltar alguma obrigatória, o sistema se recusa a iniciar,
com uma mensagem dizendo o que falta.
"""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import env


def obrigatoria(nome):
    """Lê uma variável de ambiente que não pode faltar nem ficar em branco."""
    valor = env.str(nome, default="").strip()
    if not valor:
        raise ImproperlyConfigured(
            f"Falta a variável de ambiente {nome}. Veja o modelo em .env.example."
        )
    return valor


AMBIENTE = "producao"
DEBUG = False

SECRET_KEY = obrigatoria("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith(("inseguro", "django-insecure")):
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY precisa ter 50 ou mais caracteres aleatórios, gerados pela TI."
    )

ALLOWED_HOSTS = [nome.strip() for nome in obrigatoria("DJANGO_ALLOWED_HOSTS").split(",") if nome.strip()]

DATABASES = {"default": env.db_url_config(obrigatoria("DATABASE_URL"))}
if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured(
        "Em produção o banco precisa ser PostgreSQL (DATABASE_URL=postgres://...)."
    )

CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])


# HTTPS obrigatório (seção 12) ---------------------------------------------

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Avisa os navegadores para usar sempre HTTPS neste endereço (1 ano).
SECURE_HSTS_SECONDS = env.int("DJANGO_HSTS_SEGUNDOS", default=365 * 24 * 60 * 60)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Se o HTTPS for feito por um proxy na frente do sistema, a TI liga esta
# opção, e o proxy precisa enviar o cabeçalho X-Forwarded-Proto.
if env.bool("DJANGO_ATRAS_DE_PROXY_HTTPS", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Quantos proxies ficam na frente do sistema. Com 1 ou mais, a auditoria lê
# o endereço de rede (IP) de quem acessou no cabeçalho X-Forwarded-For.
NUMERO_DE_PROXIES = env.int("DJANGO_NUMERO_DE_PROXIES", default=0)
if NUMERO_DE_PROXIES < 0:
    raise ImproperlyConfigured("DJANGO_NUMERO_DE_PROXIES não pode ser negativo.")

# Pôr o endereço na lista de pré-carga dos navegadores (HSTS preload) é
# decisão da TI do DEGASE para o domínio inteiro, e difícil de desfazer.
# Por isso fica desligado e o aviso correspondente é silenciado.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
