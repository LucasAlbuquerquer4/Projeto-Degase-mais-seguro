"""Liga a área de administração própria do sistema (cadastros/admin_site.py)."""

from django.contrib.admin.apps import AdminConfig


class AdminDoSistemaConfig(AdminConfig):
    default_site = "cadastros.admin_site.AdminDoSistema"
