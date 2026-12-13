"""
Telas de administração dos cadastros, usadas pelo Administrador (TI).

Regras:
- unidades, câmeras e usuários não se apagam: são desativados;
- alas, alojamentos e pontos cegos só se apagam se nada os usa;
- o histórico de fases só cresce: aparece só para leitura.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from .forms import UnidadeForm, UsuarioAlteracaoForm, UsuarioCriacaoForm
from .models import Ala, Alojamento, Camera, MudancaDeFase, PontoCego, Unidade, Usuario

# Os grupos do Django não são usados: as permissões vêm do perfil (seção 2).
if admin.site.is_registered(Group):
    admin.site.unregister(Group)


class AlaInline(admin.TabularInline):
    model = Ala
    extra = 0
    fields = ("nome", "capacidade")
    show_change_link = True


class CameraInline(admin.TabularInline):
    model = Camera
    extra = 0
    can_delete = False
    fields = ("codigo", "ala", "area", "ativa")

    def get_formset(self, request, obj=None, **kwargs):
        self._unidade_em_edicao = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        campo = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "ala" and campo is not None:
            # Na lista de câmeras, a ala só se escolhe: nada de criar, mudar
            # ou apagar ala por aqui.
            for botao in ("can_add_related", "can_change_related", "can_delete_related", "can_view_related"):
                setattr(campo.widget, botao, False)
        return campo

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "ala":
            unidade = getattr(self, "_unidade_em_edicao", None)
            kwargs["queryset"] = (
                Ala.objects.filter(unidade=unidade).select_related("unidade")
                if unidade
                else Ala.objects.none()
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class PontoCegoInline(admin.TabularInline):
    model = PontoCego
    extra = 0
    fields = ("descricao",)


class HistoricoDeFaseInline(admin.TabularInline):
    model = MudancaDeFase
    extra = 0
    can_delete = False
    fields = ("data_hora", "fase_anterior", "fase_nova", "processo_sei", "autor")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Unidade)
class UnidadeAdmin(admin.ModelAdmin):
    form = UnidadeForm
    list_display = ("nome", "tipo", "capacidade", "fase", "ativa")
    list_filter = ("tipo", "fase", "ativa")
    search_fields = ("nome",)
    fieldsets = (
        (None, {"fields": ("nome", "tipo", "capacidade", "ativa")}),
        ("Fase do piloto", {"fields": ("fase", "processo_sei")}),
    )
    inlines = [AlaInline, CameraInline, PontoCegoInline, HistoricoDeFaseInline]

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if form.fase_vai_mudar():
            obj.definir_fase(
                form.cleaned_data["fase"],
                autor=request.user,
                processo_sei=form.cleaned_data["processo_sei"],
            )
        super().save_model(request, obj, form, change)


class AlojamentoInline(admin.TabularInline):
    model = Alojamento
    extra = 0
    fields = ("identificacao", "capacidade")


@admin.register(Ala)
class AlaAdmin(admin.ModelAdmin):
    list_display = ("nome", "unidade", "capacidade")
    list_filter = ("unidade",)
    list_select_related = ("unidade",)
    inlines = [AlojamentoInline]


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    form = UsuarioAlteracaoForm
    add_form = UsuarioCriacaoForm
    list_display = ("identificacao_funcional", "nome", "perfil", "unidade", "is_active")
    list_filter = ("perfil", "unidade", "is_active")
    list_select_related = ("unidade",)
    search_fields = ("identificacao_funcional", "nome")
    ordering = ("nome",)
    filter_horizontal = ()
    readonly_fields = ("last_login",)
    fieldsets = (
        (None, {"fields": ("identificacao_funcional", "password")}),
        ("Dados do servidor", {"fields": ("nome", "perfil", "unidade", "is_active")}),
        ("Acesso", {"fields": ("last_login",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "identificacao_funcional",
                    "nome",
                    "perfil",
                    "unidade",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    def has_delete_permission(self, request, obj=None):
        return False
