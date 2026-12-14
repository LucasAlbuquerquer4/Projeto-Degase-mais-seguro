"""
Configurações comuns a todos os ambientes do Profetas do Plantão.

Cada ambiente tem o seu arquivo, que importa este e completa o resto:

- desenvolvimento.py: o computador de quem programa (SQLite, só dados fictícios);
- teste.py: os testes automáticos (pytest);
- producao.py: o servidor oficial do DEGASE, instalado pela TI (PostgreSQL e HTTPS).

Segredos (chave, senhas, endereço do banco) nunca ficam neste arquivo:
vêm de variáveis de ambiente (regra 7 do CLAUDE.md).
"""

from pathlib import Path

import environ

# Pasta raiz do projeto (onde fica o manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Leitor de variáveis de ambiente, usado pelos arquivos de cada ambiente.
env = environ.Env()


# Módulos ------------------------------------------------------------------

INSTALLED_APPS = [
    # Área de administração própria: só para o Administrador (TI).
    "config.apps.AdminDoSistemaConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Módulos do sistema: um por assunto, como manda o CLAUDE.md.
    "cadastros",
    "plantao",
    "intercorrencias",
    "sinais",
    "fichas",
    "relatorios",
    "auditoria",
    "integracoes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Toda tela exige login, salvo as marcadas como públicas (só a de entrar).
    # Assim, uma tela nova nasce protegida mesmo que alguém esqueça (regra 6).
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Registra na auditoria quem tentou abrir tela sem permissão (seção 12).
    "auditoria.middleware.AuditoriaDeAcessoNegado",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "config.contexto.ambiente",
            ],
        },
    },
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Usuários, login e sessão (seção 12) ---------------------------------------

AUTH_USER_MODEL = "cadastros.Usuario"

# Só entra quem tem perfil: quem está no quadro de servidores sem acesso ao
# sistema nunca entra (cadastros/autenticacao.py).
AUTHENTICATION_BACKENDS = ["cadastros.autenticacao.SoQuemTemPerfil"]

LOGIN_URL = "entrar"
LOGIN_REDIRECT_URL = "inicio"
LOGOUT_REDIRECT_URL = "entrar"

# A sessão expira depois de 30 minutos sem uso: cada acesso renova o prazo.
SESSION_COOKIE_AGE = 30 * 60
SESSION_SAVE_EVERY_REQUEST = True

# Quantos proxies (servidores intermediários, como o que faz o HTTPS) ficam
# na frente do sistema. A auditoria usa isso para achar o endereço de rede
# (IP) de quem acessou. Fora da produção, nenhum.
NUMERO_DE_PROXIES = 0

# Senha forte: pelo menos 12 caracteres, não pode ser comum, só números
# nem parecida com os dados do próprio usuário.
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("identificacao_funcional", "nome")},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Idioma, fuso e datas -----------------------------------------------------

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

# Datas sempre em dd/mm/aaaa (veja config/formatos/pt_BR/formats.py).
FORMAT_MODULE_PATH = ["config.formatos"]


# Arquivos de estilo e imagens --------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"


# Registro de funcionamento (logs) ------------------------------------------
# Regra 8: os logs não podem ter dados pessoais. Por isso o sistema não
# manda e-mail de erro (que levaria o conteúdo dos formulários) e só
# escreve mensagens curtas na saída padrão, que a TI recolhe.

ADMINS = []

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simples": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "saida_padrao": {"class": "logging.StreamHandler", "formatter": "simples"},
    },
    "root": {"handlers": ["saida_padrao"], "level": "WARNING"},
    "loggers": {
        "django": {"handlers": ["saida_padrao"], "level": "INFO", "propagate": False},
    },
}
