"""
Cadastros (seção 3 do requisitos.md): unidades, alas, alojamentos, câmeras,
pontos cegos, turmas, postos de serviço, viaturas, itens de material carga e
usuários, mais o histórico de mudanças de fase.

O cadastro de usuários é também o quadro de servidores: quem está no quadro
sem acesso ao sistema fica com o perfil em branco e sem senha.

Cadastros com o campo "ativa"/"ativo" (unidade, câmera, turma, posto,
viatura, item de material e usuário) nunca se apagam: são desativados.
Nenhum cadastro já usado por outro pode ser apagado.
"""

from decimal import Decimal

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Q

from auditoria.models import SoCresce

from .perfis import ESCOLHAS_DO_CADASTRO, PERFIS_DE_UNIDADE, PERFIS_SEM_UNIDADE, SEM_ACESSO, Perfil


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


# Página do Livro de Ocorrências, em centímetros (seções 3 e 4.8). Os limites
# pegam erro de digitação, como 210 (milímetros) em vez de 21 (centímetros).
LIVRO_LARGURA_MINIMA_CM = Decimal("12")
LIVRO_LARGURA_MAXIMA_CM = Decimal("35")
LIVRO_ALTURA_MINIMA_CM = Decimal("15")
LIVRO_ALTURA_MAXIMA_CM = Decimal("45")


MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA = (
    "Informe a largura e a altura da página do Livro, ou deixe as duas em branco."
)


def _centimetros(valor):
    """21 vira "21", e 21,5 vira "21,5"."""
    texto = f"{valor.normalize():f}" if isinstance(valor, Decimal) else str(valor)
    return texto.replace(".", ",")


def descrever_pagina_do_livro(largura, altura):
    """O tamanho da página do Livro em palavras, por exemplo "21 × 30 cm"."""
    if largura is None or altura is None:
        return "Sem tamanho cadastrado: A4 com margens de 2 cm"
    return f"{_centimetros(largura)} × {_centimetros(altura)} cm"


class Unidade(models.Model):
    nome = models.CharField("nome", max_length=120, unique=True)
    municipio = models.CharField(
        "município",
        max_length=80,
        help_text="Aparece no cabeçalho da passagem do plantão (tópico 1).",
    )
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
    livro_largura_cm = models.DecimalField(
        "largura da página do Livro (cm)",
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(LIVRO_LARGURA_MINIMA_CM),
            MaxValueValidator(LIVRO_LARGURA_MAXIMA_CM),
        ],
        help_text=f"Em centímetros, de {_centimetros(LIVRO_LARGURA_MINIMA_CM)} "
        f"a {_centimetros(LIVRO_LARGURA_MAXIMA_CM)}. Por exemplo: 21.",
    )
    livro_altura_cm = models.DecimalField(
        "altura da página do Livro (cm)",
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(LIVRO_ALTURA_MINIMA_CM),
            MaxValueValidator(LIVRO_ALTURA_MAXIMA_CM),
        ],
        help_text=f"Em centímetros, de {_centimetros(LIVRO_ALTURA_MINIMA_CM)} "
        f"a {_centimetros(LIVRO_ALTURA_MAXIMA_CM)}. Por exemplo: 30.",
    )
    imprimir_relacao_nominal = models.BooleanField(
        "imprimir a lista de nomes por alojamento",
        default=False,
        help_text="Marque para a impressão da passagem trazer a relação nominal de cada "
        "alojamento. Desmarcado, ela sai só com as quantidades (seção 4.8).",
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
            models.CheckConstraint(
                condition=Q(livro_largura_cm__isnull=True, livro_altura_cm__isnull=True)
                | Q(livro_largura_cm__isnull=False, livro_altura_cm__isnull=False),
                name="unidade_pagina_do_livro_completa",
                violation_error_message=MENSAGEM_PAGINA_DO_LIVRO_INCOMPLETA,
            ),
            models.CheckConstraint(
                condition=Q(livro_largura_cm__isnull=True)
                | Q(
                    livro_largura_cm__gte=LIVRO_LARGURA_MINIMA_CM,
                    livro_largura_cm__lte=LIVRO_LARGURA_MAXIMA_CM,
                ),
                name="unidade_largura_do_livro_valida",
            ),
            models.CheckConstraint(
                condition=Q(livro_altura_cm__isnull=True)
                | Q(
                    livro_altura_cm__gte=LIVRO_ALTURA_MINIMA_CM,
                    livro_altura_cm__lte=LIVRO_ALTURA_MAXIMA_CM,
                ),
                name="unidade_altura_do_livro_valida",
            ),
        ]

    def __str__(self):
        return self.nome

    def descricao_para_auditoria(self):
        return self.nome

    def descricao_da_escala(self):
        return descrever_escala(self.escala_horas, self.escala_regime)

    def descricao_da_pagina_do_livro(self):
        return descrever_pagina_do_livro(self.livro_largura_cm, self.livro_altura_cm)

    def clean(self):
        super().clean()
        self.escala_regime = (self.escala_regime or "").strip()
        self.municipio = (self.municipio or "").strip()
        if not self.municipio:
            raise ValidationError({"municipio": "Informe o município da unidade."})
        # A página do Livro com uma medida só é recusada pela regra
        # "unidade_pagina_do_livro_completa" (Meta.constraints) e, na tela,
        # pelo formulário da unidade, que aponta o campo que falta.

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


def _sem_espacos_nas_pontas(texto):
    return (texto or "").strip()


def _conferir_unico_na_unidade(objeto, campo, mensagem):
    """
    O nome (ou a identificação) não se repete na mesma unidade.

    O banco de dados também confere. Aqui a regra vira uma mensagem no campo,
    inclusive na tela de alteração, em que a unidade fica só para leitura e o
    Django deixaria de conferir a regra por conta própria.
    """
    valor = getattr(objeto, campo)
    if objeto.unidade_id is None or not valor:
        return
    repetidos = type(objeto)._default_manager.filter(unidade_id=objeto.unidade_id, **{campo: valor})
    if objeto.pk is not None:
        repetidos = repetidos.exclude(pk=objeto.pk)
    if repetidos.exists():
        raise ValidationError({campo: mensagem})


class Turma(models.Model):
    """
    Turma de plantão (seção 3): o "plantão" do Anexo III do POSS, por exemplo
    "Equipe A". Os servidores da turma ficam no cadastro de usuários.
    """

    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="turmas"
    )
    nome = models.CharField(
        "nome",
        max_length=60,
        help_text='Por exemplo, "Equipe A". É o "plantão" do Anexo III do POSS.',
    )
    ativa = models.BooleanField(
        "ativa", default=True, help_text="Desmarque para tirar a turma de uso sem apagá-la."
    )

    class Meta:
        verbose_name = "turma"
        verbose_name_plural = "turmas"
        ordering = ["unidade__nome", "nome"]
        constraints = [
            models.UniqueConstraint(fields=["unidade", "nome"], name="turma_nome_unico_na_unidade"),
        ]

    def __str__(self):
        return f"{self.nome} ({self.unidade})"

    def descricao_para_auditoria(self):
        return str(self)

    def clean(self):
        super().clean()
        self.nome = _sem_espacos_nas_pontas(self.nome)
        _conferir_unico_na_unidade(self, "nome", "Já existe uma turma com este nome nesta unidade.")


class PostoDeServico(models.Model):
    """Posto de serviço da escala de postos (seção 3 e tópico 8 da passagem)."""

    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="postos_de_servico"
    )
    nome = models.CharField(
        "nome", max_length=60, help_text='Por exemplo, "Portaria", "Ala A", "Pátio" ou "Ronda".'
    )
    ativo = models.BooleanField(
        "ativo", default=True, help_text="Desmarque para tirar o posto de uso sem apagá-lo."
    )

    class Meta:
        verbose_name = "posto de serviço"
        verbose_name_plural = "postos de serviço"
        # Na ordem do cadastro, que é a ordem em que aparecem na passagem.
        ordering = ["unidade__nome", "id"]
        constraints = [
            models.UniqueConstraint(fields=["unidade", "nome"], name="posto_nome_unico_na_unidade"),
        ]

    def __str__(self):
        return f"{self.nome} ({self.unidade})"

    def descricao_para_auditoria(self):
        return str(self)

    def clean(self):
        super().clean()
        self.nome = _sem_espacos_nas_pontas(self.nome)
        _conferir_unico_na_unidade(self, "nome", "Já existe um posto de serviço com este nome nesta unidade.")


class Viatura(models.Model):
    """Viatura da unidade (seção 3), usada nas movimentações (seção 4.3)."""

    unidade = models.ForeignKey(
        Unidade, verbose_name="unidade", on_delete=models.PROTECT, related_name="viaturas"
    )
    identificacao = models.CharField(
        "identificação", max_length=30, help_text="O prefixo ou a placa da viatura."
    )
    ativa = models.BooleanField(
        "ativa", default=True, help_text="Desmarque para tirar a viatura de uso sem apagá-la."
    )

    class Meta:
        verbose_name = "viatura"
        verbose_name_plural = "viaturas"
        ordering = ["unidade__nome", "identificacao"]
        constraints = [
            models.UniqueConstraint(
                fields=["unidade", "identificacao"], name="viatura_identificacao_unica_na_unidade"
            ),
        ]

    def __str__(self):
        return f"{self.identificacao} ({self.unidade})"

    def descricao_para_auditoria(self):
        return str(self)

    def clean(self):
        super().clean()
        self.identificacao = _sem_espacos_nas_pontas(self.identificacao)
        _conferir_unico_na_unidade(
            self, "identificacao", "Já existe uma viatura com esta identificação nesta unidade."
        )


QUANTIDADE_MINIMA_DE_MATERIAL = 1
QUANTIDADE_MAXIMA_DE_MATERIAL = 999


class ItemDeMaterialCarga(models.Model):
    """Item do material carga (seção 3), conferido item por item na passagem (tópico 15)."""

    unidade = models.ForeignKey(
        Unidade,
        verbose_name="unidade",
        on_delete=models.PROTECT,
        related_name="itens_de_material_carga",
    )
    nome = models.CharField(
        "nome", max_length=80, help_text='Por exemplo, "Radiocomunicadores" ou "Lanternas".'
    )
    quantidade_de_referencia = models.PositiveSmallIntegerField(
        "quantidade de referência",
        validators=[
            MinValueValidator(QUANTIDADE_MINIMA_DE_MATERIAL),
            MaxValueValidator(QUANTIDADE_MAXIMA_DE_MATERIAL),
        ],
        help_text="Quantos a unidade deve ter. A conferência do material na passagem parte "
        f"deste número. De {QUANTIDADE_MINIMA_DE_MATERIAL} a {QUANTIDADE_MAXIMA_DE_MATERIAL}.",
    )
    ativo = models.BooleanField(
        "ativo", default=True, help_text="Desmarque para tirar o item de uso sem apagá-lo."
    )

    class Meta:
        verbose_name = "item de material carga"
        verbose_name_plural = "itens de material carga"
        # Na ordem do cadastro, que é a ordem da lista do POP.
        ordering = ["unidade__nome", "id"]
        constraints = [
            models.UniqueConstraint(fields=["unidade", "nome"], name="material_nome_unico_na_unidade"),
            models.CheckConstraint(
                condition=Q(quantidade_de_referencia__gte=QUANTIDADE_MINIMA_DE_MATERIAL)
                & Q(quantidade_de_referencia__lte=QUANTIDADE_MAXIMA_DE_MATERIAL),
                name="material_quantidade_valida",
                violation_error_message=f"A quantidade de referência deve ficar entre "
                f"{QUANTIDADE_MINIMA_DE_MATERIAL} e {QUANTIDADE_MAXIMA_DE_MATERIAL}.",
            ),
        ]

    def __str__(self):
        return f"{self.nome} ({self.unidade})"

    def descricao_para_auditoria(self):
        return str(self)

    def clean(self):
        super().clean()
        self.nome = _sem_espacos_nas_pontas(self.nome)
        _conferir_unico_na_unidade(self, "nome", "Já existe um item de material carga com este nome nesta unidade.")


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, identificacao_funcional, nome, perfil, unidade=None, password=None, **outros):
        if perfil == SEM_ACESSO and password is not None:
            raise ValueError("Quem está sem acesso ao sistema não tem senha.")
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
_PERFIS_SEM_UNIDADE = sorted(perfil.value for perfil in PERFIS_SEM_UNIDADE)


class Usuario(AbstractBaseUser):
    """
    Usuário do sistema e servidor do quadro (seções 2 e 3).

    Entra no sistema pela identificação funcional. As permissões vêm só do
    perfil: não há superusuário nem permissões avulsas.

    O cadastro é também o quadro de servidores: cada servidor do quadro está
    numa turma da sua unidade ou é diarista, com horário de expediente. Quem
    está no quadro sem acesso ao sistema fica com o perfil em branco
    (SEM_ACESSO) e sem senha: não entra nem abre tela nenhuma.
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
    perfil = models.CharField(
        "perfil",
        max_length=20,
        choices=ESCOLHAS_DO_CADASTRO,
        blank=True,
        help_text='Define o que a pessoa faz no sistema. Escolha "Sem acesso ao sistema" para quem '
        "só entra no quadro de servidores: essa pessoa não tem senha e não consegue entrar.",
    )
    unidade = models.ForeignKey(
        Unidade,
        verbose_name="unidade",
        on_delete=models.PROTECT,
        related_name="usuarios",
        null=True,
        blank=True,
        help_text="Obrigatória para agente, coordenador, equipe técnica, direção e para quem "
        "está sem acesso ao sistema. Em branco para os demais perfis.",
    )
    turma = models.ForeignKey(
        Turma,
        verbose_name="turma",
        on_delete=models.PROTECT,
        related_name="servidores",
        null=True,
        blank=True,
        help_text="A turma de plantão do servidor, da mesma unidade. Em branco para o diarista "
        "e para quem não está no quadro de servidores.",
    )
    diarista = models.BooleanField(
        "diarista",
        default=False,
        help_text="Marque para quem trabalha em horário de expediente, fora das turmas de plantão.",
    )
    horario_de_expediente = models.CharField(
        "horário de expediente",
        max_length=60,
        blank=True,
        help_text='Só para o diarista. Por exemplo: "8h às 17h".',
    )
    is_active = models.BooleanField(
        "ativo",
        default=True,
        help_text="Desmarque quando a pessoa deixar a unidade: ela perde o acesso e sai do quadro "
        "de servidores, sem ser apagada.",
    )

    objects = UsuarioManager()

    USERNAME_FIELD = "identificacao_funcional"
    REQUIRED_FIELDS = ["nome"]

    # Ninguém passa por cima das regras de perfil.
    is_superuser = False

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários e quadro de servidores"
        ordering = ["nome"]
        constraints = [
            models.CheckConstraint(
                condition=Q(perfil__in=Perfil.values) | Q(perfil=SEM_ACESSO),
                name="usuario_perfil_valido",
            ),
            models.CheckConstraint(
                condition=(Q(perfil__in=[*_PERFIS_DE_UNIDADE, SEM_ACESSO]) & Q(unidade__isnull=False))
                | (Q(perfil__in=_PERFIS_SEM_UNIDADE) & Q(unidade__isnull=True)),
                name="usuario_unidade_conforme_o_perfil",
                violation_error_message="A unidade não combina com o perfil escolhido.",
            ),
            # Quadro de servidores (seção 3).
            models.CheckConstraint(
                condition=Q(turma__isnull=True) | Q(diarista=False),
                name="usuario_turma_ou_diarista",
                violation_error_message="Escolha a turma OU marque diarista, não os dois.",
            ),
            models.CheckConstraint(
                condition=(Q(diarista=True) & ~Q(horario_de_expediente=""))
                | Q(diarista=False, horario_de_expediente=""),
                name="usuario_horario_so_do_diarista",
                violation_error_message="O diarista precisa do horário de expediente, "
                "e só ele tem esse horário.",
            ),
            models.CheckConstraint(
                condition=Q(turma__isnull=True, diarista=False) | Q(unidade__isnull=False),
                name="usuario_quadro_da_unidade",
                violation_error_message="O quadro de servidores é de uma unidade: escolha a unidade.",
            ),
            models.CheckConstraint(
                condition=Q(turma__isnull=True, diarista=False) | ~Q(cargo=""),
                name="usuario_quadro_com_cargo",
                violation_error_message="Quem está no quadro de servidores precisa do cargo.",
            ),
            models.CheckConstraint(
                condition=~Q(perfil=SEM_ACESSO) | Q(turma__isnull=False) | Q(diarista=True),
                name="usuario_sem_acesso_no_quadro",
                violation_error_message="Quem está sem acesso ao sistema precisa estar no quadro "
                "de servidores: numa turma ou como diarista.",
            ),
            # Sem acesso, sem senha: o banco de dados recusa qualquer senha que funcione.
            models.CheckConstraint(
                condition=~Q(perfil=SEM_ACESSO) | Q(password__startswith=UNUSABLE_PASSWORD_PREFIX),
                name="usuario_sem_acesso_sem_senha",
                violation_error_message="Quem está sem acesso ao sistema não tem senha.",
            ),
        ]

    def __str__(self):
        return f"{self.nome} ({self.identificacao_funcional})"

    def descricao_para_auditoria(self):
        """Na auditoria, o usuário aparece pela identificação funcional, sem o nome."""
        return self.identificacao_funcional

    @property
    def tem_acesso(self):
        """Tem um perfil, ou seja, pode entrar no sistema (se estiver ativo)."""
        return self.perfil != SEM_ACESSO

    @property
    def no_quadro(self):
        """Está no quadro de servidores: numa turma ou como diarista."""
        return self.turma_id is not None or self.diarista

    def descricao_no_quadro(self):
        """Onde a pessoa fica no quadro, por exemplo "Equipe A" ou "Diarista (8h às 17h)"."""
        if self.turma_id is not None:
            return self.turma.nome
        if self.diarista:
            return f"Diarista ({self.horario_de_expediente})"
        return ""

    def _turma_mudou(self):
        if self._state.adding:
            return True
        antes = Usuario.objects.filter(pk=self.pk).values_list("turma_id", flat=True).first()
        return antes != self.turma_id

    def clean(self):
        super().clean()
        self.cargo = (self.cargo or "").strip()
        self.horario_de_expediente = (self.horario_de_expediente or "").strip() if self.diarista else ""
        sem_acesso = self.perfil == SEM_ACESSO
        if sem_acesso and self.has_usable_password():
            # Sem acesso ao sistema, sem senha. A senha antiga deixa de valer já
            # aqui, antes de a regra do banco de dados ser conferida.
            self.set_unusable_password()
        erros = {}

        if self.perfil in PERFIS_DE_UNIDADE and self.unidade_id is None:
            erros["unidade"] = "Este perfil precisa estar ligado a uma unidade."
        elif sem_acesso and self.unidade_id is None:
            erros["unidade"] = (
                "Quem está sem acesso ao sistema fica no quadro de servidores de uma unidade: "
                "escolha a unidade."
            )
        elif self.perfil in PERFIS_SEM_UNIDADE and self.unidade_id is not None:
            erros["unidade"] = "Este perfil não fica ligado a uma unidade: deixe em branco."

        if self.turma_id is not None and self.diarista:
            erros["diarista"] = "Escolha a turma OU marque diarista, não os dois."
        elif self.diarista and not self.horario_de_expediente:
            erros["horario_de_expediente"] = (
                'Informe o horário de expediente do diarista, por exemplo "8h às 17h".'
            )

        if self.no_quadro and self.perfil in PERFIS_SEM_UNIDADE:
            erros["turma"] = (
                "Este perfil não fica ligado a uma unidade, por isso não entra no quadro de servidores."
            )
        elif self.turma_id is not None and self.unidade_id is not None:
            if self.turma.unidade_id != self.unidade_id:
                erros["turma"] = "Esta turma é de outra unidade."
            elif not self.turma.ativa and self._turma_mudou():
                erros["turma"] = "Esta turma está desativada. Escolha uma turma ativa."
        if sem_acesso and not self.no_quadro:
            erros["turma"] = (
                "Quem está sem acesso ao sistema entra só no quadro de servidores: "
                "escolha a turma ou marque diarista."
            )
        if self.no_quadro and not self.cargo:
            erros["cargo"] = (
                "Informe o cargo de quem está no quadro de servidores: ele aparece na passagem do plantão."
            )

        if erros:
            raise ValidationError(erros)

    def save(self, *args, **kwargs):
        # Sem acesso ao sistema, sem senha: nem uma senha antiga continua valendo,
        # e quem estava dentro do sistema sai na hora.
        if self.perfil == SEM_ACESSO and self.has_usable_password():
            self.set_unusable_password()
            campos = kwargs.get("update_fields")
            if campos is not None:
                kwargs["update_fields"] = {*campos, "password"}
        super().save(*args, **kwargs)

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
