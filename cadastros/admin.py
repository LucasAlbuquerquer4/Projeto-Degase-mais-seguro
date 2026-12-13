"""Telas de administração dos cadastros (usadas pela TI)."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario

admin.site.site_header = "Profetas do Plantão: administração"
admin.site.site_title = "Profetas do Plantão"
admin.site.index_title = "Cadastros"

admin.site.register(Usuario, UserAdmin)
