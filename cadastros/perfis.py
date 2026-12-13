"""
Perfis de acesso (seção 2 do requisitos.md).

Cada usuário tem um perfil. Quatro perfis ficam ligados a uma unidade e só
veem dados dela. Os outros quatro não ficam ligados a nenhuma unidade: o que
cada um vê depende das telas que o seu perfil pode abrir.
"""

from django.db import models


class Perfil(models.TextChoices):
    AGENTE = "agente", "Agente de plantão"
    COORDENADOR = "coordenador", "Coordenador de plantão"
    OPERADOR_CENTRAL = "operador_central", "Operador da central (DIMON)"
    EQUIPE_TECNICA = "equipe_tecnica", "Equipe técnica"
    DIRECAO = "direcao", "Direção da unidade"
    COOSINT = "coosint", "COOSINT"
    ESTATISTICA = "estatistica", "Estatística e DINT"
    ADMINISTRADOR = "administrador", "Administrador (TI)"


TODOS_OS_PERFIS = frozenset(Perfil)

# Ficam ligados a uma unidade e só veem dados dela (seção 2, última frase).
PERFIS_DE_UNIDADE = frozenset(
    {Perfil.AGENTE, Perfil.COORDENADOR, Perfil.EQUIPE_TECNICA, Perfil.DIRECAO}
)

# Não ficam ligados a uma unidade.
PERFIS_SEM_UNIDADE = TODOS_OS_PERFIS - PERFIS_DE_UNIDADE

_ALCANCE_SEM_UNIDADE = {
    Perfil.OPERADOR_CENTRAL: "Todas as unidades: abrir registros e ver o painel geral",
    Perfil.COOSINT: "Todas as unidades: painel geral e relatórios",
    Perfil.ESTATISTICA: "Todas as unidades: só relatórios agregados",
    Perfil.ADMINISTRADOR: "Todas as unidades: só os cadastros",
}


def descricao_do_alcance(perfil):
    """Frase curta dizendo o que um perfil sem unidade alcança."""
    return _ALCANCE_SEM_UNIDADE.get(perfil, "")
