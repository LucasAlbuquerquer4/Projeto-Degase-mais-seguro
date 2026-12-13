"""Peças compartilhadas pelos testes do plantão."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone

from plantao.ficticios import criar_plantao_ficticio

BRASILIA = ZoneInfo("America/Sao_Paulo")

# 15/01/2027, 10h no horário de Brasília (13h em UTC).
AGORA = datetime(2027, 1, 15, 10, 0, tzinfo=BRASILIA)


@pytest.fixture
def relogio(monkeypatch):
    """Um relógio parado em AGORA, que o teste adianta quando quer."""

    class Relogio:
        agora = AGORA

        def adiantar(self, **quanto):
            self.agora += timedelta(**quanto)

    parado = Relogio()
    monkeypatch.setattr(timezone, "now", lambda: parado.agora)
    return parado


@pytest.fixture
def plantao_de_hoje(ficticios, relogio):
    """O plantão fictício da seção 13.1: aberto hoje às 7h na Unidade Piloto."""
    return criar_plantao_ficticio(ficticios)
