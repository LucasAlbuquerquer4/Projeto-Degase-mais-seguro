"""
Telas de administração dos cadastros, usadas pelo Administrador (TI).

Regras:
- unidades, câmeras e usuários não se apagam: são desativados;
- alas, alojamentos e pontos cegos só se apagam se nada os usa;
- o histórico de fases só cresce: aparece só para leitura;
- tudo o que se cria, altera ou apaga aqui vai para a auditoria.
"""

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group
from django.db.models import OuterRef, Subquery
from django.utils import timezone

from auditoria.models import Acao
from auditoria.no_admin import AuditadoNoAdmin
from auditoria.registro import registrar

from . import entrada
from .forms import UnidadeForm, UsuarioAlteracaoForm, UsuarioCriacaoForm
from .models import (
    Ala,
    Alojamento,
    Camera,
    ControleDeEntrada,
    MudancaDeFase,
    PontoCego,
    Unidade,
    Usuario,
)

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
class UnidadeAdmin(AuditadoNoAdmin, admin.ModelAdmin):
    form = UnidadeForm
    list_display = ("nome", "tipo", "capacidade", "fase", "escala", "ativa")
    list_filter = ("tipo", "fase", "ativa")
    search_fields = ("nome",)
    fieldsets = (
        (None, {"fields": ("nome", "tipo", "capacidade", "ativa")}),
        ("Fase do piloto", {"fields": ("fase", "processo_sei")}),
        ("Escala do plantão", {"fields": ("escala_horas", "escala_regime")}),
    )
    inlines = [AlaInline, CameraInline, PontoCegoInline, HistoricoDeFaseInline]

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="escala", ordering="escala_horas")
    def escala(self, unidade):
        return unidade.descricao_da_escala()

    def save_model(self, request, obj, form, change):
        fase_vai_mudar = form.fase_vai_mudar()
        if fase_vai_mudar:
            obj.definir_fase(
                form.cleaned_data["fase"],
                autor=request.user,
                processo_sei=form.cleaned_data["processo_sei"],
            )
        super().save_model(request, obj, form, change)
        if fase_vai_mudar:
            mudanca = obj.mudancas_de_fase.order_by("-data_hora", "-id").first()
            registrar(
                Acao.MUDANCA_DE_FASE,
                request=request,
                objeto=obj,
                detalhe=f"{mudanca} (processo SEI {mudanca.processo_sei}).",
            )


class AlojamentoInline(admin.TabularInline):
    model = Alojamento
    extra = 0
    fields = ("identificacao", "capacidade")


@admin.register(Ala)
class AlaAdmin(AuditadoNoAdmin, admin.ModelAdmin):
    list_display = ("nome", "unidade", "capacidade")
    list_filter = ("unidade",)
    list_select_related = ("unidade",)
    inlines = [AlojamentoInline]


@admin.register(Usuario)
class UsuarioAdmin(AuditadoNoAdmin, UserAdmin):
    form = UsuarioAlteracaoForm
    add_form = UsuarioCriacaoForm
    list_display = (
        "identificacao_funcional",
        "nome",
        "perfil",
        "unidade",
        "is_active",
        "entrada_bloqueada",
    )
    list_filter = ("perfil", "unidade", "is_active")
    actions = ["desbloquear_entrada"]
    list_select_related = ("unidade",)
    search_fields = ("identificacao_funcional", "nome")
    ordering = ("nome",)
    filter_horizontal = ()
    readonly_fields = ("last_login",)
    fieldsets = (
        (None, {"fields": ("identificacao_funcional", "password")}),
        ("Dados do servidor", {"fields": ("nome", "cargo", "perfil", "unidade", "is_active")}),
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
                    "cargo",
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

    def get_queryset(self, request):
        bloqueio_valendo = ControleDeEntrada.objects.filter(
            usuario=OuterRef("pk"), bloqueada_ate__gt=timezone.now()
        ).values("bloqueada_ate")[:1]
        return super().get_queryset(request).annotate(entrada_bloqueada_ate=Subquery(bloqueio_valendo))

    @admin.display(description="bloqueio", ordering="entrada_bloqueada_ate")
    def entrada_bloqueada(self, usuario):
        """Até quando a entrada está bloqueada por senhas erradas, se estiver."""
        ate = getattr(usuario, "entrada_bloqueada_ate", None)
        return f"Até {entrada.hora_do_bloqueio(ate)}" if ate else "—"

    @admin.action(description="Desbloquear a entrada dos usuários selecionados")
    def desbloquear_entrada(self, request, queryset):
        desbloqueados = [usuario for usuario in queryset if entrada.desbloquear(request, usuario)]
        if desbloqueados:
            self.message_user(
                request,
                f"Entrada desbloqueada: {len(desbloqueados)} usuário(s). Já podem entrar de novo.",
                messages.SUCCESS,
            )
        else:
            self.message_user(
                request, "Nenhum dos usuários selecionados estava bloqueado.", messages.INFO
            )
