"""
Endereços (URLs) do sistema.

Toda tela declara os perfis que podem abri-la (cadastros/permissoes.py).
A única exceção é a tela de entrar. A área de administração tem a sua
própria trava: só o Administrador (TI) entra (cadastros/admin_site.py).
"""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from cadastros.forms import FormularioEntrar
from cadastros.perfis import TODOS_OS_PERFIS
from cadastros.permissoes import perfis_permitidos

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path(
        "entrar/",
        auth_views.LoginView.as_view(authentication_form=FormularioEntrar),
        name="entrar",
    ),
    path(
        "sair/",
        perfis_permitidos(*TODOS_OS_PERFIS)(auth_views.LogoutView.as_view()),
        name="sair",
    ),
    path("plantao/", include("plantao.urls")),
    path("auditoria/", include("auditoria.urls")),
    path("administracao/", admin.site.urls),
]
