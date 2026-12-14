"""
Telas de administração dos cadastros, usadas pelo Administrador (TI).

Regras:
- unidades, câmeras, turmas, postos, viaturas, itens de material carga e
  usuários não se apagam: são desativados;
- alas, alojamentos e pontos cegos só se apagam se nada os usa;
- o histórico de fases só cresce: aparece só para leitura;
- o cadastro de usuários é também o quadro de servidores: quem está sem
  acesso ao sistema não tem senha;
- tudo o que se cria, altera ou apaga aqui vai para a auditoria.
"""

from django.contrib import admin, messages
from django.contrib.admin.utils import unquote
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group
from django.db.models import Count, OuterRef, Q, Subquery
from django.shortcuts import redirect
from django.urls import reverse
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
    ItemDeMaterialCarga,
    MudancaDeFase,
    PontoCego,
    PostoDeServico,
    Turma,
    Unidade,
    Usuario,
    Viatura,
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
    list_display = ("nome", "municipio", "tipo", "capacidade", "fase", "escala", "pagina_do_livro", "ativa")
    list_filter = ("tipo", "fase", "ativa")
    search_fields = ("nome", "municipio")
    fieldsets = (
        (None, {"fields": ("nome", "municipio", "tipo", "capacidade", "ativa")}),
        ("Fase do piloto", {"fields": ("fase", "processo_sei")}),
        ("Escala do plantão", {"fields": ("escala_horas", "escala_regime")}),
        (
            "Impressão da passagem para colar no Livro",
            {
                "fields": ("livro_largura_cm", "livro_altura_cm", "imprimir_relacao_nominal"),
                "description": "Tamanho da página do Livro de Ocorrências da unidade. A impressão "
                "sai em papel A4, com uma linha de corte 1 cm menor que a página do Livro, de cada "
                "lado. Deixe a largura e a altura em branco para usar A4 com margens de 2 cm.",
            },
        ),
    )
    inlines = [AlaInline, CameraInline, PontoCegoInline, HistoricoDeFaseInline]

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="escala", ordering="escala_horas")
    def escala(self, unidade):
        return unidade.descricao_da_escala()

    @admin.display(description="página do Livro", ordering="livro_largura_cm")
    def pagina_do_livro(self, unidade):
        return unidade.descricao_da_pagina_do_livro()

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


class CadastroQueSoSeDesativa(AuditadoNoAdmin, admin.ModelAdmin):
    """
    Cadastro que nunca se apaga, só se desativa (seção 3). A unidade fica
    fixa depois do cadastro, para os registros antigos continuarem certos.
    """

    list_select_related = ("unidade",)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        campos = tuple(super().get_readonly_fields(request, obj))
        return (*campos, "unidade") if obj is not None else campos


class ServidoresDaTurmaInline(admin.TabularInline):
    """Quem está na turma, só para leitura: cada um muda no próprio cadastro."""

    model = Usuario
    fk_name = "turma"
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ("nome", "identificacao_funcional", "cargo", "perfil", "is_active")
    readonly_fields = fields
    verbose_name = "servidor da turma"
    verbose_name_plural = "servidores da turma (para mudar, abra o cadastro de cada um)"

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Turma)
class TurmaAdmin(CadastroQueSoSeDesativa):
    list_display = ("nome", "unidade", "servidores_ativos", "ativa")
    list_filter = ("unidade", "ativa")
    search_fields = ("nome",)
    fields = ("unidade", "nome", "ativa")
    inlines = [ServidoresDaTurmaInline]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                numero_de_servidores_ativos=Count("servidores", filter=Q(servidores__is_active=True))
            )
        )

    @admin.display(description="servidores ativos", ordering="numero_de_servidores_ativos")
    def servidores_ativos(self, turma):
        return turma.numero_de_servidores_ativos


@admin.register(PostoDeServico)
class PostoDeServicoAdmin(CadastroQueSoSeDesativa):
    list_display = ("nome", "unidade", "ativo")
    list_filter = ("unidade", "ativo")
    search_fields = ("nome",)
    fields = ("unidade", "nome", "ativo")


@admin.register(Viatura)
class ViaturaAdmin(CadastroQueSoSeDesativa):
    list_display = ("identificacao", "unidade", "ativa")
    list_filter = ("unidade", "ativa")
    search_fields = ("identificacao",)
    fields = ("unidade", "identificacao", "ativa")


@admin.register(ItemDeMaterialCarga)
class ItemDeMaterialCargaAdmin(CadastroQueSoSeDesativa):
    list_display = ("nome", "quantidade_de_referencia", "unidade", "ativo")
    list_filter = ("unidade", "ativo")
    search_fields = ("nome",)
    fields = ("unidade", "nome", "quantidade_de_referencia", "ativo")


class QuadroDeServidoresFilter(admin.SimpleListFilter):
    title = "quadro de servidores"
    parameter_name = "quadro"

    def lookups(self, request, model_admin):
        return [
            ("turma", "Numa turma"),
            ("diarista", "Diarista"),
            ("fora", "Fora do quadro"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "turma":
            return queryset.filter(turma__isnull=False)
        if self.value() == "diarista":
            return queryset.filter(diarista=True)
        if self.value() == "fora":
            return queryset.filter(turma__isnull=True, diarista=False)
        return queryset


@admin.register(Usuario)
class UsuarioAdmin(AuditadoNoAdmin, UserAdmin):
    form = UsuarioAlteracaoForm
    add_form = UsuarioCriacaoForm
    list_display = (
        "identificacao_funcional",
        "nome",
        "perfil",
        "unidade",
        "quadro",
        "is_active",
        "entrada_bloqueada",
    )
    list_filter = ("perfil", QuadroDeServidoresFilter, "unidade", "turma", "is_active")
    actions = ["desbloquear_entrada"]
    list_select_related = ("unidade", "turma")
    search_fields = ("identificacao_funcional", "nome")
    ordering = ("nome",)
    filter_horizontal = ()
    readonly_fields = ("last_login",)
    _DESCRICAO_DO_ACESSO = (
        'Escolha "Sem acesso ao sistema" para quem só entra no quadro de servidores: essa pessoa '
        "não tem senha e não consegue entrar."
    )
    _DESCRICAO_DO_QUADRO = (
        "Escolha a turma OU marque diarista, com o horário de expediente. Deixe os dois em branco "
        "para quem não entra no quadro de servidores."
    )
    fieldsets = (
        (None, {"fields": ("identificacao_funcional", "nome", "cargo", "unidade", "is_active")}),
        (
            "Acesso ao sistema",
            {
                "fields": ("perfil", "password", "last_login"),
                "description": _DESCRICAO_DO_ACESSO + " Para dar o acesso a alguém do quadro, escolha "
                'o perfil e salve; depois, use o botão "Definir senha".',
            },
        ),
        (
            "Quadro de servidores",
            {"fields": ("turma", "diarista", "horario_de_expediente"), "description": _DESCRICAO_DO_QUADRO},
        ),
    )
    add_fieldsets = (
        (
            None,
            {"classes": ("wide",), "fields": ("identificacao_funcional", "nome", "cargo", "unidade")},
        ),
        (
            "Acesso ao sistema",
            {
                "classes": ("wide",),
                "fields": ("perfil", "password1", "password2"),
                "description": _DESCRICAO_DO_ACESSO + " Para quem tem perfil, a senha é obrigatória.",
            },
        ),
        (
            "Quadro de servidores",
            {
                "classes": ("wide",),
                "fields": ("turma", "diarista", "horario_de_expediente"),
                "description": _DESCRICAO_DO_QUADRO,
            },
        ),
    )

    def has_delete_permission(self, request, obj=None):
        return False

    def get_fieldsets(self, request, obj=None):
        """Quem está sem acesso ao sistema não tem senha: a linha da senha nem aparece."""
        fieldsets = super().get_fieldsets(request, obj)
        if obj is None or obj.tem_acesso:
            return fieldsets
        return tuple(
            (titulo, {**opcoes, "fields": tuple(c for c in opcoes["fields"] if c != "password")})
            for titulo, opcoes in fieldsets
        )

    @admin.display(description="quadro de servidores", ordering="turma__nome")
    def quadro(self, usuario):
        return usuario.descricao_no_quadro() or "—"

    def save_model(self, request, obj, form, change):
        ficou_sem_acesso = change and "perfil" in form.changed_data and not obj.perfil
        super().save_model(request, obj, form, change)
        if ficou_sem_acesso:
            self.message_user(
                request,
                f"Acesso ao sistema retirado de {obj.identificacao_funcional}: a senha foi "
                "desativada e, se havia uma sessão aberta, ela terminou. A pessoa continua no "
                "quadro de servidores.",
                messages.WARNING,
            )
        elif obj.perfil and not obj.has_usable_password():
            self.message_user(
                request,
                f"Falta definir a senha de {obj.identificacao_funcional}: sem ela, a pessoa ainda "
                'não entra. Abra o cadastro e use o botão "Definir senha".',
                messages.WARNING,
            )

    def user_change_password(self, request, id, form_url=""):
        """Quem está sem acesso ao sistema não recebe senha: primeiro, escolha um perfil."""
        usuario = self.get_object(request, unquote(id))
        if usuario is not None and not usuario.perfil:
            self.message_user(
                request,
                "Quem está sem acesso ao sistema não tem senha. Para dar o acesso, escolha um "
                "perfil, salve e depois defina a senha.",
                messages.ERROR,
            )
            return redirect(reverse("admin:cadastros_usuario_change", args=[usuario.pk]))
        return super().user_change_password(request, id, form_url)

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
