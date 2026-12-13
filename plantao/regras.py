"""
Regras de cálculo do plantão (seção 4.1 e docs/decisoes.md).

Funções puras: recebem valores e devolvem o resultado, sem banco de dados,
para ficarem fáceis de testar.
"""

from datetime import timedelta


def hora_prevista_da_passagem(assumido_em, escala_horas):
    """
    A hora prevista da passagem: a hora de assunção mais a duração do plantão.

    A conta usa só a duração em horas, nunca o nome do regime (24x72, 12x36),
    que serve só para exibição.
    """
    return assumido_em + timedelta(hours=escala_horas)
