"""
Plantões fictícios (seção 13.1 do requisitos.md).

- "Passagens confirmadas dos 3 plantões anteriores": cada uma tem o efetivo
  de adolescentes, os conferes matinal e noturno, a conferência de
  adolescentes, as pendências e o passo. O recebo de cada uma é a abertura
  do plantão seguinte.
- "Plantão de hoje aberto na Unidade Piloto, com efetivo previsto 12 e
  presente 10." A passagem de hoje começa em branco.

As quantidades batem com as fichas da seção 13.2: hoje a ala A tem 6
adolescentes, a B tem 7 e a C tem 5 (18 ao todo). No plantão de anteontem,
um adolescente passou da ala C para a B; no de ontem, um adolescente foi
recebido na ala C. Ninguém está fora da unidade.

Cada plantão é de uma turma, na ordem da escala de 24 horas, e cada turma
tem o seu coordenador (seção 13.1): o coordenador 2 (Equipe A) abriu o
primeiro plantão, o 3 (Equipe B) e o 4 (Equipe C) cuidaram dos seguintes, e
o coordenador da Unidade Piloto (Equipe D) recebeu o de ontem e está no de
hoje. A Equipe A é a próxima: o coordenador 2 testa o recebo.

Tudo aqui é inventado (regra 1 do CLAUDE.md). Usado pelo comando
"dados_ficticios" e pelos testes.
"""

from dataclasses import dataclass
from datetime import timedelta

from django.utils import timezone

from cadastros.models import Alojamento

from .models import (
    Confere,
    ConferenciaDeAdolescentes,
    ContagemNoAlojamento,
    EfetivoNaAssuncao,
    MomentoDoConfere,
    Passo,
    PendenciasDaCoordenacao,
    Plantao,
)

HORA_DE_INICIO_DO_PLANTAO = 7
EFETIVO_PREVISTO = 12
EFETIVO_PRESENTE = 10

# Adolescentes por alojamento.
NO_INICIO = {"A1": 3, "A2": 3, "B1": 3, "B2": 3, "C1": 3, "C2": 2}  # 17
DEPOIS_DA_TROCA = {**NO_INICIO, "B1": 4, "C1": 2}  # 17: um adolescente da ala C para a B
DEPOIS_DO_RECEBIMENTO = {**DEPOIS_DA_TROCA, "C2": 3}  # 18: um adolescente recebido na ala C


@dataclass(frozen=True)
class PassagemFicticia:
    """O que cada um dos 3 plantões anteriores registrou."""

    coordenador: str
    efetivo_previsto: int
    efetivo_presente: int
    confere_matinal: dict
    confere_noturno: dict
    observacao_da_conferencia: str
    pendencias: str


PASSAGENS_ANTERIORES = [
    PassagemFicticia(
        coordenador="coordenador2.piloto",
        efetivo_previsto=12,
        efetivo_presente=11,
        confere_matinal=NO_INICIO,
        confere_noturno=NO_INICIO,
        observacao_da_conferencia="",
        pendencias="Rádio 3 com a bateria fraca: trocar no início do plantão. "
        "Reforçar a ronda no corredor de serviço durante a noite.",
    ),
    PassagemFicticia(
        coordenador="coordenador3.piloto",
        efetivo_previsto=12,
        efetivo_presente=12,
        confere_matinal=NO_INICIO,
        confere_noturno=DEPOIS_DA_TROCA,
        observacao_da_conferencia="Escoriação leve no joelho de um adolescente do alojamento "
        "B1, atendido pela enfermagem às 20h.",
        pendencias="Acompanhar a ala B depois da troca de alojamento feita neste plantão. "
        "A enfermagem pediu retorno do atendimento das 20h no alojamento B1.",
    ),
    PassagemFicticia(
        coordenador="coordenador4.piloto",
        efetivo_previsto=12,
        efetivo_presente=10,
        confere_matinal=DEPOIS_DA_TROCA,
        confere_noturno=DEPOIS_DO_RECEBIMENTO,
        observacao_da_conferencia="",
        pendencias="Adolescente recebido neste plantão no alojamento C2: confirmar com a equipe "
        "técnica o atendimento inicial. Visita das famílias marcada para as 14h.",
    ),
]

# Quando cada parte da passagem foi salva, contando do início do plantão.
DEPOIS_DO_INICIO = {
    "efetivo": timedelta(minutes=20),
    "matinal": timedelta(hours=1),
    "noturno": timedelta(hours=15),
    "conferencia": timedelta(hours=23, minutes=40),
    "pendencias": timedelta(hours=23, minutes=45),
    "passo": timedelta(hours=23, minutes=50),
}


@dataclass
class PlantoesFicticios:
    anteriores: list  # Do mais antigo para o mais novo.
    hoje: Plantao


def inicio_do_plantao_de_hoje(agora):
    """Hoje às 7h, no horário de Brasília. Se ainda não deu 7h, agora mesmo."""
    sete_horas = timezone.localtime(agora).replace(
        hour=HORA_DE_INICIO_DO_PLANTAO, minute=0, second=0, microsecond=0
    )
    return min(sete_horas, agora)


def _salvar(registro):
    registro.full_clean()
    registro.save()
    return registro


def _abrir(unidade, coordenador, assumido_em, anterior, efetivo_previsto, efetivo_presente):
    return _salvar(
        Plantao(
            unidade=unidade,
            coordenador=coordenador,
            cargo_do_coordenador=coordenador.cargo,
            anterior=anterior,
            assumido_em=assumido_em,
            escala_horas=unidade.escala_horas,
            escala_regime=unidade.escala_regime,
            efetivo_previsto=efetivo_previsto,
            efetivo_presente=efetivo_presente,
            leu_o_livro_em=assumido_em,
        )
    )


def _confere(plantao, momento, quantidades, alojamentos, salvo_em):
    confere = _salvar(
        Confere(
            plantao=plantao,
            autor=plantao.coordenador,
            salvo_em=salvo_em,
            momento=momento,
            em_hospital=0,
        )
    )
    for identificacao, quantidade in quantidades.items():
        alojamento = alojamentos[identificacao]
        _salvar(
            ContagemNoAlojamento(
                confere=confere,
                alojamento=alojamento,
                nome_da_ala=alojamento.ala.nome,
                identificacao_do_alojamento=alojamento.identificacao,
                quantidade=quantidade,
            )
        )
    return confere


def _preencher_a_passagem(plantao, dados, alojamentos):
    """Preenche e confirma (passo) a passagem de um plantão anterior."""
    inicio = plantao.assumido_em
    coordenador = plantao.coordenador
    no_inicio = sum(dados.confere_matinal.values())
    no_fim = sum(dados.confere_noturno.values())
    _salvar(
        EfetivoNaAssuncao(
            plantao=plantao,
            autor=coordenador,
            salvo_em=inicio + DEPOIS_DO_INICIO["efetivo"],
            na_unidade=no_inicio,
            fora_da_unidade=0,
        )
    )
    _confere(
        plantao,
        MomentoDoConfere.MATINAL,
        dados.confere_matinal,
        alojamentos,
        inicio + DEPOIS_DO_INICIO["matinal"],
    )
    _confere(
        plantao,
        MomentoDoConfere.NOTURNO,
        dados.confere_noturno,
        alojamentos,
        inicio + DEPOIS_DO_INICIO["noturno"],
    )
    _salvar(
        ConferenciaDeAdolescentes(
            plantao=plantao,
            autor=coordenador,
            salvo_em=inicio + DEPOIS_DO_INICIO["conferencia"],
            na_unidade=no_fim,
            fora_da_unidade=0,
            integridade_conferida=True,
            observacao=dados.observacao_da_conferencia,
        )
    )
    _salvar(
        PendenciasDaCoordenacao(
            plantao=plantao,
            autor=coordenador,
            salvo_em=inicio + DEPOIS_DO_INICIO["pendencias"],
            texto=dados.pendencias,
        )
    )
    _salvar(
        Passo(
            plantao=plantao,
            coordenador=coordenador,
            confirmado_em=inicio + DEPOIS_DO_INICIO["passo"],
        )
    )


def criar_plantoes_ficticios(cadastros, agora=None):
    """
    Cria, na Unidade Piloto Fictícia, os 3 plantões anteriores com a passagem
    confirmada e o plantão de hoje aberto. Cada plantão dura o que a escala
    da unidade manda (24 horas nos dados fictícios).
    """
    piloto = cadastros.piloto
    usuarios = cadastros.usuarios
    inicio_de_hoje = inicio_do_plantao_de_hoje(agora or timezone.now())
    duracao = timedelta(hours=piloto.escala_horas)
    alojamentos = {
        alojamento.identificacao: alojamento
        for alojamento in Alojamento.objects.filter(ala__unidade=piloto).select_related("ala")
    }

    anteriores = []
    anterior = None
    for numero, dados in enumerate(PASSAGENS_ANTERIORES):
        plantao = _abrir(
            piloto,
            usuarios[dados.coordenador],
            inicio_de_hoje - duracao * (len(PASSAGENS_ANTERIORES) - numero),
            anterior,
            dados.efetivo_previsto,
            dados.efetivo_presente,
        )
        _preencher_a_passagem(plantao, dados, alojamentos)
        anteriores.append(plantao)
        anterior = plantao

    hoje = _abrir(
        piloto,
        usuarios["coordenador.piloto"],
        inicio_de_hoje,
        anterior,
        EFETIVO_PREVISTO,
        EFETIVO_PRESENTE,
    )
    return PlantoesFicticios(anteriores=anteriores, hoje=hoje)
