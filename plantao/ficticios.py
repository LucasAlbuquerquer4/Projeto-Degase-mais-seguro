"""
Plantão fictício (seção 13.1 do requisitos.md).

"Plantão de hoje aberto na Unidade Piloto, com efetivo previsto 12 e
presente 10." Usado pelo comando "dados_ficticios" e pelos testes. As
passagens dos 3 plantões anteriores entram junto com a passagem (seção 4.2).
"""

from django.utils import timezone

from .models import Plantao

HORA_DE_INICIO_DO_PLANTAO = 7
EFETIVO_PREVISTO = 12
EFETIVO_PRESENTE = 10


def inicio_do_plantao_de_hoje(agora):
    """Hoje às 7h, no horário de Brasília. Se ainda não deu 7h, agora mesmo."""
    sete_horas = timezone.localtime(agora).replace(
        hour=HORA_DE_INICIO_DO_PLANTAO, minute=0, second=0, microsecond=0
    )
    return min(sete_horas, agora)


def criar_plantao_ficticio(cadastros, agora=None):
    """Abre o plantão de hoje na Unidade Piloto Fictícia, com o coordenador de teste."""
    piloto = cadastros.piloto
    assumido_em = inicio_do_plantao_de_hoje(agora or timezone.now())
    plantao = Plantao(
        unidade=piloto,
        coordenador=cadastros.usuarios["coordenador.piloto"],
        assumido_em=assumido_em,
        escala_horas=piloto.escala_horas,
        escala_regime=piloto.escala_regime,
        efetivo_previsto=EFETIVO_PREVISTO,
        efetivo_presente=EFETIVO_PRESENTE,
        leu_o_livro_em=assumido_em,
    )
    plantao.full_clean()
    plantao.save()
    return plantao
