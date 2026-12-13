"""Consultas do plantão usadas por mais de uma tela."""

from .models import Inconsistencia, Plantao


def plantao_aberto(unidade_id):
    """O plantão aberto da unidade, ou None."""
    return (
        Plantao.objects.select_related("unidade", "coordenador")
        .filter(unidade_id=unidade_id, passado_em__isnull=True)
        .first()
    )


def inconsistencias_aguardando_ciencia(unidade_id):
    """Inconsistências da unidade de que a direção ainda não tomou ciência, das mais novas para as mais antigas."""
    return (
        Inconsistencia.objects.select_related("plantao__coordenador", "registrada_por")
        .filter(plantao__unidade_id=unidade_id, ciencia__isnull=True)
        .order_by("-registrada_em", "-id")
    )
