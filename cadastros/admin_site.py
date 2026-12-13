"""
Área de administração: só para o perfil Administrador (TI) (seção 2).

Não há tela de entrar própria: todos entram pela tela de entrar do sistema.
Quem entrou com outro perfil recebe a página "Sem permissão".
"""

from django.contrib import admin
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache

from .perfis import Perfil


class AdminDoSistema(admin.AdminSite):
    site_header = "Profetas do Plantão: administração"
    site_title = "Profetas do Plantão"
    index_title = "Cadastros"

    def has_permission(self, request):
        usuario = request.user
        return bool(
            usuario.is_authenticated
            and usuario.is_active
            and getattr(usuario, "perfil", None) == Perfil.ADMINISTRADOR
        )

    @method_decorator(never_cache)
    @login_not_required
    def login(self, request, extra_context=None):
        indice = reverse("admin:index", current_app=self.name)
        destino = request.GET.get(REDIRECT_FIELD_NAME, "")
        if not url_has_allowed_host_and_scheme(
            destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            destino = indice
        if not request.user.is_authenticated:
            return redirect_to_login(destino, login_url=reverse("entrar"))
        if self.has_permission(request):
            return redirect(destino)
        raise PermissionDenied
