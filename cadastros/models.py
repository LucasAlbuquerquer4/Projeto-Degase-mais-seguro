"""
Cadastros (seção 3 do requisitos.md): unidades, alas, alojamentos, câmeras,
pontos cegos e usuários, mais o histórico de mudanças de fase.

Cadastros com o campo "ativa"/"ativo" (unidade, câmera e usuário) nunca se
apagam: são desativados. Nenhum cadastro já usado por outro pode ser apagado.
"""

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Q

from auditoria.models import SoCresce

from .perfis import PERFIS_DE_UNIDADE, Perfil


class TipoDeUnidade(models.TextChoices):
    INTERNACAO = "internacao", "Internação"
    INTERNACAO_PROVISORIA = "internacao_provisoria", "Internação provisória"
    SEMILIBERDADE = "semiliberdade", "Semiliberdade"


class Fase(models.IntegerChoices):
    """Fases do piloto (seção 1)."""

    FASE_1 = 1, "Fase 1: passagem padronizada e registro central"
    FASE_2 = 2, "Fase 2: fase 1 mais o checklist de sinais"
    FASE_3 = 3, "Fase 3: fase 2 mais índice no plantão, protocolo e fichas"


class FaseSemAutorizacao(Exception):
    """Tentativa de definir ou mudar a fase sem autor e processo SEI."""


# Escala do plantão (seção 4.1 e docs/decisoes.md): a duração em horas é o que
# conta para os cálculos. O limite pega erro de digitação (240 em vez de 24).
ESCALA_PADRAO_HORAS = 24
ESCALA_MINIMA_HORAS = 1
ESCALA_MAXIMA_HORAS = 48


def descrever_escala(horas, regime=""):
    """A escala em palavras, por exemplo "24 horas (regime 24x72)"."""
    texto = f"{horas} hora{'' if horas == 1 else 's'}"
    regime = (regime or "").strip()
    return f"{texto} (regime {regime})" if regime else texto


class Unidade(models.Model):
    nome = models.CharField("nome", max_length=120, unique=True)
    tipo = models.CharField("tipo", max_length=30, choices=TipoDeUnidade.choices)
    capacidade = models.PositiveSmallIntegerField("capacidade", validators=[MinValueValidator(1)])
    ativa = models.BooleanField(
        "ativa", default=True, help_text="Desmarque para tirar a unidade de uso sem apagá-la."
    )
    fase = models.PositiveSmallIntegerField(
        "fase do piloto", choices=Fase.choices, default=Fase.FASE_1
    )
    escala_horas = models.PositiveSmallIntegerField(
        "duração do plantão (horas)",
        default=ESCALA_PADRAO_HORAS,
        validators=[MinValueValidator(ESCALA_MINIMA_HORAS), MaxValueValidator(ESCALA_MAXIMA_HORAS)],
        help_text=f"Quantas horas dura cada plantão, de {ESCALA_MINIMA_HORAS} a {ESCALA_MAXIMA_HORAS}. "
        "O sistema usa este número para calcular a hora prevista da passagem.",
    )
    escala_regime = models.CharField(
        "regime da escala",
        max_length=30,
        blank=True,
        help_text='Nome do regime, só para exibição, por exemplo "24x72". Não entra em nenhum cálculo.',
    )

    class Meta:
        verbose_name = "unidade"
        verbose_name_plural = "unidades"
        ordering = ["nome"]
        constraints = [
            models.CheckConstraint(condition=Q(fase__in=Fase.values), name="unidade_fase_valida"),
            models.CheckConstraint(
                condition=Q(escala_horas__gte=ESCALA_MINIMA_HORAS)
                & Q(escala_horas__lte=ESCALA_MAXIMA_HORAS),
                name="unidade_escala_valida",
                violation_error_message=f"A duração do plantão deve ficar entre "
                f"{ESCALA_MINIMA_HORAS} e {ESCALA_MAXIMA_HORAS} horas.",
            ),
        ]

    def __str__(self):
        return self.nome

    def descricao_para_auditoria(self):
        return self.nome

    def descricao_da_escala(self):
        return descrever_escala(self.escala_horas, self.escala_regime)

    def clean(self):
        super().clean()
        self.escala_regime = (self.escala_regime or "").strip()

    def definir_fase(self, fase, autor, processo_sei):
        """
        Define a fase (no cadastro) ou muda a fase da unidade.

        Só o Administrador (TI) pode, e sempre com o número do processo SEI
        que autorizou (seções 2 e 3). A mudança fica no histórico ao salvar.
        """
        if not (autor and autor.is_active and getattr(autor, "perfil", None) == Perfil.ADMINISTRADOR):
            raise PermissionDenied("Só o Administrador (TI) pode mudar a fase de uma unidade.")
        processo_sei = (processo_sei or "").strip()
        if not processo_sei:
            raise ValidationError(
                {"processo_sei": "Informe o número do processo SEI que autorizou esta fase."}
            )
        self.fase = fase
        self._autorizacao_de_fase = (autor, processo_sei)

    def save(self, *args, **kwargs):
        nova = self._state.adding
        fase_anterior = None
        if not nova:
            fase_anterior = Unidade.objects.filter(pk=self.pk).values_list("fase", flat=True).first()
        fase_mudou = nova or fase_anterior != self.fase
        autorizacao = getattr(self, "_autorizacao_de_fase", None)
        if fase_mudou and autorizacao is None:
            raise FaseSemAutorizacao(
                "A fase só pode ser definida ou mudada com autor e processo SEI (use definir_fase)."
            )
        with transaction.atomic():
            super().save(*args, **kwargs)
            if fase_mudou:
                autor, processo_sei = autorizacao
                MudancaDeFase.objects.create(
                    unidade=self,
                    fase_anterior=fase_anterior,
                    fase_nova=self.fase,
                    autor=autor,
                    processo_sei=processo_sei,
                )
        self._autorizacao_de_fase = None


class Ala(models.Model):
    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="alas"
    )
    nome = models.CharField("nome", max_length=60)
    capacidade = models.PositiveSmallIntegerField("capacidade", validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "ala"
        verbose_name_plural = "alas"
        ordering = ["unidade__nome", "nome"]
        constraints = [
            models.UniqueConstraint(fields=["unidade", "nome"], name="ala_nome_unico_na_unidade"),
        ]

    def __str__(self):
        return f"{self.nome} ({self.unidade})"

    def descricao_para_auditoria(self):
        return str(self)


class Alojamento(models.Model):
    ala = models.ForeignKey(
        Ala, verbose_name="ala", on_delete=models.PROTECT, related_name="alojamentos"
    )
    identificacao = models.CharField("identificação", max_length=30)
    capacidade = models.PositiveSmallIntegerField("capacidade", validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "alojamento"
        verbose_name_plural = "alojamentos"
        ordering = ["ala__unidade__nome", "ala__nome", "identificacao"]
        constraints = [
            models.UniqueConstraint(
                fields=["ala", "identificacao"], name="alojamento_identificacao_unica_na_ala"
            ),
        ]

    def __str__(self):
        return f"Alojamento {self.identificacao}"

    def descricao_para_auditoria(self):
        return f"Alojamento {self.identificacao}, {self.ala}"


class Camera(models.Model):
    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="cameras"
    )
    codigo = models.CharField("código", max_length=30)
    ala = models.ForeignKey(
        Ala,
        verbose_name="ala",
        on_delete=models.PROTECT,
        related_name="cameras",
        null=True,
        blank=True,
        help_text="Preencha a ala OU a área.",
    )
    area = models.CharField(
        "área",
        max_length=100,
        blank=True,
        help_text='Por exemplo, "pátio" ou "refeitório". Preencha a ala OU a área.',
    )
    ativa = models.BooleanField("ativa", default=True)

    class Meta:
        verbose_name = "câmera"
        verbose_name_plural = "câmeras"
        ordering = ["unidade__nome", "codigo"]
        constraints = [
            models.UniqueConstraint(fields=["unidade", "codigo"], name="camera_codigo_unico_na_unidade"),
            models.CheckConstraint(
                condition=(Q(ala__isnull=False) & Q(area=""))
                | (Q(ala__isnull=True) & ~Q(area="")),
                name="camera_cobre_ala_ou_area",
            ),
        ]

    def __str__(self):
        return f"{self.codigo} ({self.local})"

    def descricao_para_auditoria(self):
        return f"{self.codigo} ({self.unidade})"

    @property
    def local(self):
        """O local que a câmera cobre: a ala ou a área."""
        return self.ala.nome if self.ala_id else self.area

    def clean(self):
        super().clean()
        self.area = (self.area or "").strip()
        if self.ala_id and self.area:
            raise ValidationError({"area": "Preencha a ala OU a área, não as duas."})
        if not self.ala_id and not self.area:
            raise ValidationError({"area": "Informe a ala ou a área que a câmera cobre."})
        if self.ala_id and self.unidade_id and self.ala.unidade_id != self.unidade_id:
            raise ValidationError({"ala": "Esta ala é de outra unidade."})


class PontoCego(models.Model):
    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="pontos_cegos"
    )
    descricao = models.CharField("descrição do local", max_length=200)

    class Meta:
        verbose_name = "ponto cego"
        verbose_name_plural = "pontos cegos"
        ordering = ["unidade__nome", "descricao"]

    def __str__(self):
        return self.descricao

    def descricao_para_auditoria(self):
        return f"{self.descricao} ({self.unidade})"


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, identificacao_funcional, nome, perfil, unidade=None, password=None, **outros):
        usuario = self.model(
            identificacao_funcional=identificacao_funcional,
            nome=nome,
            perfil=perfil,
            unidade=unidade,
            **outros,
        )
        usuario.set_password(password)
        usuario.full_clean()
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, identificacao_funcional, nome, password=None, **outros):
        """Usado pelo comando createsuperuser: cria um Administrador (TI)."""
        return self.create_user(
            identificacao_funcional, nome, Perfil.ADMINISTRADOR, None, password, **outros
        )


_PERFIS_DE_UNIDADE = sorted(perfil.value for perfil in PERFIS_DE_UNIDADE)


class Usuario(AbstractBaseUser):
    """
    Usuário do sistema (seções 2 e 3).

    Entra no sistema pela identificação funcional. As permissões vêm só do
    perfil: não há superusuário nem permissões avulsas.
    """

    identificacao_funcional = models.CharField(
        "identificação funcional",
        max_length=30,
        unique=True,
        help_text="Usada para entrar no sistema.",
    )
    nome = models.CharField("nome", max_length=150)
    cargo = models.CharField(
        "cargo",
        max_length=80,
        blank=True,
        help_text="Por exemplo: Agente socioeducativo. Aparece na passagem do plantão "
        "(tópico 2, assunção de plantão).",
    )
    perfil = models.CharField("perfil", max_length=20, choices=Perfil.choices)
    unidade = models.ForeignKey(
        Unidade,
        verbose_name="unidade",
        on_delete=models.PROTECT,
        related_name="usuarios",
        null=True,
        blank=True,
        help_text="Obrigatória para agente, coordenador, equipe técnica e direção. "
        "Em branco para os demais perfis.",
    )
    is_active = models.BooleanField(
        "ativo",
        default=True,
        help_text="Desmarque para tirar o acesso sem apagar o usuário.",
    )

    objects = UsuarioManager()

    USERNAME_FIELD = "identificacao_funcional"
    REQUIRED_FIELDS = ["nome"]

    # Ninguém passa por cima das regras de perfil.
    is_superuser = False

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
        ordering = ["nome"]
        constraints = [
            models.CheckConstraint(condition=Q(perfil__in=Perfil.values), name="usuario_perfil_valido"),
            models.CheckConstraint(
                condition=(Q(perfil__in=_PERFIS_DE_UNIDADE) & Q(unidade__isnull=False))
                | (~Q(perfil__in=_PERFIS_DE_UNIDADE) & Q(unidade__isnull=True)),
                name="usuario_unidade_conforme_o_perfil",
                violation_error_message="A unidade não combina com o perfil escolhido.",
            ),
        ]

    def __str__(self):
        return f"{self.nome} ({self.identificacao_funcional})"

    def descricao_para_auditoria(self):
        """Na auditoria, o usuário aparece pela identificação funcional, sem o nome."""
        return self.identificacao_funcional

    def clean(self):
        super().clean()
        if self.perfil in PERFIS_DE_UNIDADE and self.unidade_id is None:
            raise ValidationError({"unidade": "Este perfil precisa estar ligado a uma unidade."})
        if self.perfil and self.perfil not in PERFIS_DE_UNIDADE and self.unidade_id is not None:
            raise ValidationError(
                {"unidade": "Este perfil não fica ligado a uma unidade: deixe em branco."}
            )

    def get_full_name(self):
        return self.nome

    def get_short_name(self):
        return self.nome

    @property
    def is_staff(self):
        """A área de administração é só do Administrador (TI)."""
        return self.is_active and self.perfil == Perfil.ADMINISTRADOR

    # Permissões do Django: usadas só na área de administração, onde o
    # Administrador (TI) mexe apenas nos cadastros (seção 2).
    def has_perm(self, perm, obj=None):
        return self.is_staff and perm.split(".", 1)[0] == "cadastros"

    def has_perms(self, perm_list, obj=None):
        return all(self.has_perm(perm, obj) for perm in perm_list)

    def has_module_perms(self, app_label):
        return self.is_staff and app_label == "cadastros"


class MudancaDeFase(SoCresce):
    """Histórico das fases de cada unidade: só cresce (seção 3)."""

    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="mudancas_de_fase"
    )
    fase_anterior = models.PositiveSmallIntegerField(
        "fase anterior",
        choices=Fase.choices,
        null=True,
        blank=True,
        help_text="Em branco quando é a fase definida no cadastro da unidade.",
    )
    fase_nova = models.PositiveSmallIntegerField("fase nova", choices=Fase.choices)
    data_hora = models.DateTimeField("data e hora", auto_now_add=True)
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="autor", on_delete=models.PROTECT, related_name="+"
    )
    processo_sei = models.CharField("processo SEI", max_length=40)

    class Meta:
        verbose_name = "mudança de fase"
        verbose_name_plural = "histórico de fases"
        ordering = ["data_hora", "id"]

    def __str__(self):
        if self.fase_anterior is None:
            return f"Fase {self.fase_nova} definida no cadastro"
        return f"Fase {self.fase_anterior} para fase {self.fase_nova}"


class ControleDeEntrada(models.Model):
    """
    Senhas erradas seguidas e bloqueio da entrada (seção 12).

    Conta pela identificação digitada, exista ela ou não: assim o sistema se
    comporta igual nos dois casos e não dá pista a quem tenta adivinhar.
    A identificação digitada não é guardada, só um código embaralhado dela
    (a chave), porque às vezes a pessoa digita a senha no campo errado.
    As regras ficam em cadastros/entrada.py.
    """

    chave = models.CharField("chave", max_length=64, unique=True)
    usuario = models.ForeignKey(
        Usuario,
        verbose_name="usuário",
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
        help_text="Preenchido quando a identificação digitada é de um usuário cadastrado.",
    )
    falhas_seguidas = models.PositiveSmallIntegerField("senhas erradas seguidas", default=0)
    bloqueada_ate = models.DateTimeField("entrada bloqueada até", null=True, blank=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "controle de entrada"
        verbose_name_plural = "controles de entrada"

    def __str__(self):
        return f"Controle de entrada nº {self.pk}"
