"""
Consultas do plantão e da passagem usadas por mais de uma tela.

- montar_passagem(): tudo o que a passagem de um plantão tem. Inclui a versão
  mais nova de cada parte, as anteriores, o passo, o recebo e os adendos.
- efetivo_para_conferir() e confere_matinal_para_conferir(): o que vem do
  plantão anterior para o coordenador conferir ao assumir
  (pré-preenchimento, docs/decisoes.md).
- pendencias_deixadas_para(): as pendências e orientações que o plantão
  anterior deixou para este.
"""

from dataclasses import dataclass, field

from . import regras
from .models import (
    Adendo,
    Confere,
    ConferenciaDeAdolescentes,
    EfetivoNaAssuncao,
    Inconsistencia,
    MomentoDoConfere,
    Passo,
    PendenciasDaCoordenacao,
    Plantao,
    TipoDeInconsistencia,
)


def plantao_aberto(unidade_id):
    """O plantão aberto da unidade (o último da corrente), ou None."""
    return (
        Plantao.objects.select_related("unidade", "coordenador", "passo__coordenador")
        .filter(unidade_id=unidade_id, seguinte__isnull=True)
        .first()
    )


def inconsistencias_aguardando_ciencia(unidade_id):
    """Inconsistências da unidade de que a direção ainda não tomou ciência, das mais novas para as mais antigas."""
    return (
        Inconsistencia.objects.select_related("plantao__coordenador", "registrada_por")
        .filter(plantao__unidade_id=unidade_id, ciencia__isnull=True)
        .order_by("-registrada_em", "-id")
    )


# Passagem -----------------------------------------------------------------------


@dataclass
class ParteDaPassagem:
    """As versões salvas de uma parte da passagem, da mais antiga para a mais nova."""

    versoes: list = field(default_factory=list)

    @property
    def atual(self):
        """A versão que vale: a mais nova. None se a parte ainda não foi preenchida."""
        return self.versoes[-1] if self.versoes else None

    @property
    def anteriores(self):
        """As versões que a mais nova substituiu, da mais nova para a mais antiga."""
        return list(reversed(self.versoes[:-1]))


@dataclass
class Passagem:
    """A passagem de um plantão, pronta para mostrar e para conferir as regras."""

    plantao: Plantao
    efetivo: ParteDaPassagem
    matinal: ParteDaPassagem
    noturno: ParteDaPassagem
    conferencia: ParteDaPassagem
    pendencias: ParteDaPassagem
    passo: Passo | None
    recebimento: Plantao | None
    # Ressalva e recebo sem o passo, escritos por quem recebeu.
    avisos_do_recebimento: list
    adendos: list

    @property
    def recebida(self):
        return self.recebimento is not None

    @property
    def passo_atrasado(self):
        return next((adendo for adendo in self.adendos if adendo.atrasado), None)

    @property
    def bloqueada(self):
        return regras.passagem_bloqueada(tem_passo=self.passo is not None, recebida=self.recebida)

    @property
    def situacao(self):
        return regras.situacao_da_passagem(
            tem_passo=self.passo is not None,
            recebida=self.recebida,
            tem_passo_atrasado=self.passo_atrasado is not None,
        )

    @property
    def faltas_para_o_passo(self):
        return regras.o_que_falta_para_o_passo(
            conferencia_de_adolescentes_feita=self.conferencia.atual is not None
        )

    def _aviso(self, tipo):
        return next((aviso for aviso in self.avisos_do_recebimento if aviso.tipo == tipo), None)

    @property
    def ressalva(self):
        return self._aviso(TipoDeInconsistencia.RESSALVA)

    @property
    def motivo_sem_passo(self):
        return self._aviso(TipoDeInconsistencia.SEM_PASSO)


def preparar_confere(confere):
    """
    Junta ao confere, para mostrar na tela:
    - alas: [(nome da ala, total da ala, [contagens dos alojamentos])];
    - total_nos_alojamentos e total (com quem está em hospital).
    """
    linhas = list(confere.contagens.all())
    totais = regras.somar_por_ala((linha.nome_da_ala, linha.quantidade) for linha in linhas)
    confere.alas = [
        (ala, total, [linha for linha in linhas if linha.nome_da_ala == ala])
        for ala, total in totais
    ]
    confere.total_nos_alojamentos = sum(linha.quantidade for linha in linhas)
    confere.total = confere.total_nos_alojamentos + confere.em_hospital
    return confere


def _parte(consulta):
    versoes = list(consulta.select_related("autor").order_by("salvo_em", "id"))
    for numero, versao in enumerate(versoes, start=1):
        versao.numero_da_versao = numero
    return ParteDaPassagem(versoes)


def _conferes(plantao, momento):
    parte = _parte(
        Confere.objects.filter(plantao=plantao, momento=momento).prefetch_related("contagens")
    )
    for confere in parte.versoes:
        preparar_confere(confere)
    return parte


def montar_passagem(plantao):
    """Tudo o que a passagem deste plantão tem, buscado no banco agora."""
    recebimento = Plantao.objects.select_related("coordenador").filter(anterior=plantao).first()
    avisos = []
    if recebimento is not None:
        avisos = list(
            recebimento.inconsistencias.filter(
                tipo__in=[TipoDeInconsistencia.RESSALVA, TipoDeInconsistencia.SEM_PASSO]
            ).select_related("registrada_por", "ciencia__usuario")
        )
    return Passagem(
        plantao=plantao,
        efetivo=_parte(EfetivoNaAssuncao.objects.filter(plantao=plantao)),
        matinal=_conferes(plantao, MomentoDoConfere.MATINAL),
        noturno=_conferes(plantao, MomentoDoConfere.NOTURNO),
        conferencia=_parte(ConferenciaDeAdolescentes.objects.filter(plantao=plantao)),
        pendencias=_parte(PendenciasDaCoordenacao.objects.filter(plantao=plantao)),
        passo=Passo.objects.select_related("coordenador").filter(plantao=plantao).first(),
        recebimento=recebimento,
        avisos_do_recebimento=avisos,
        adendos=list(
            Adendo.objects.filter(plantao=plantao).select_related("autor").order_by("criado_em", "id")
        ),
    )


# Pré-preenchimento ----------------------------------------------------------------
#
# Ao assumir, o coordenador confere e corrige o que vem do plantão anterior
# (docs/decisoes.md). Os valores trazidos só valem depois que ele salva.


def _ultima(consulta):
    return consulta.select_related("autor").order_by("-salvo_em", "-id").first()


def efetivo_para_conferir(plantao):
    """
    De onde vem o efetivo de adolescentes do tópico 2: a conferência de
    adolescentes do plantão anterior ou, sem ela, o efetivo da assunção
    anterior. None no primeiro plantão da unidade.
    """
    if plantao.anterior_id is None:
        return None
    return regras.origem_do_efetivo(
        _ultima(ConferenciaDeAdolescentes.objects.filter(plantao_id=plantao.anterior_id)),
        _ultima(EfetivoNaAssuncao.objects.filter(plantao_id=plantao.anterior_id)),
    )


def confere_matinal_para_conferir(plantao):
    """
    De onde vem o confere matinal do tópico 3: o confere noturno do plantão
    anterior ou, sem ele, o confere matinal anterior. None no primeiro
    plantão da unidade.
    """
    if plantao.anterior_id is None:
        return None
    conferes = Confere.objects.filter(plantao_id=plantao.anterior_id).prefetch_related("contagens")
    confere = regras.origem_do_confere_matinal(
        _ultima(conferes.filter(momento=MomentoDoConfere.NOTURNO)),
        _ultima(conferes.filter(momento=MomentoDoConfere.MATINAL)),
    )
    return None if confere is None else preparar_confere(confere)


def pendencias_deixadas_para(plantao):
    """
    A versão mais nova das pendências e orientações do plantão anterior, ou
    None se ele não deixou nenhuma (ou se este é o primeiro plantão).
    """
    if plantao.anterior_id is None:
        return None
    pendencias = _ultima(PendenciasDaCoordenacao.objects.filter(plantao_id=plantao.anterior_id))
    if pendencias is None or not pendencias.texto.strip():
        return None
    return pendencias
