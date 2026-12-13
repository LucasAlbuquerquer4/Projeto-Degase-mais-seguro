"""
A trava de permissão (regra 6 do CLAUDE.md e seção 2 do requisitos.md).

Toda tela responde a duas perguntas:

1. O perfil do usuário pode abrir esta tela?
   Cada tela declara os perfis permitidos com @perfis_permitidos(...).
   Um teste automático falha se alguma tela do sistema ficar sem essa marca.
2. Os dados mostrados são de uma unidade que ele pode ver?
   As telas buscam os dados por unidades_visiveis(), filtrar_por_unidade()
   ou unidade_visivel_ou_404().

As regras ficam em funções simples, testadas uma a uma.
"""

from functools import wraps

from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from .models import Unidade
from .perfis import PERFIS_DE_UNIDADE, PERFIS_SEM_UNIDADE, Perfil


def usuario_valido(usuario):
    """Entrou no sistema, está ativo e, se o perfil exige, tem unidade."""
    if not (usuario.is_authenticated and usuario.is_active):
        return False
    if usuario.perfil in PERFIS_DE_UNIDADE:
        return usuario.unidade_id is not None
    return usuario.perfil in PERFIS_SEM_UNIDADE


def pode_usar(usuario, perfis):
    """O usuário pode abrir uma tela feita para estes perfis?"""
    return usuario_valido(usuario) and usuario.perfil in perfis


def perfis_permitidos(*perfis):
    """
    Marca uma tela com os perfis que podem abri-la.

    Quem tiver outro perfil recebe a página "Sem permissão" (erro 403).
    Exemplo:  @perfis_permitidos(Perfil.COORDENADOR, Perfil.DIRECAO)
    """
    if not perfis:
        raise ValueError("Informe ao menos um perfil.")
    desconhecidos = set(perfis) - set(Perfil.values)
    if desconhecidos:
        raise ValueError(f"Perfil desconhecido: {', '.join(sorted(map(str, desconhecidos)))}")
    permitidos = frozenset(Perfil(perfil) for perfil in perfis)

    def decorador(tela):
        @wraps(tela)
        def tela_com_trava(request, *args, **kwargs):
            if not pode_usar(request.user, permitidos):
                raise PermissionDenied
            return tela(request, *args, **kwargs)

        tela_com_trava.perfis_permitidos = permitidos
        return tela_com_trava

    return decorador


def pode_ver_unidade(usuario, unidade_id):
    """
    O usuário pode ver dados desta unidade?

    Agente, coordenador, equipe técnica e direção: só a própria unidade.
    Os demais perfis: qualquer unidade (o que veem depende da tela).
    """
    if not usuario_valido(usuario):
        return False
    if usuario.perfil in PERFIS_DE_UNIDADE:
        return usuario.unidade_id == unidade_id
    return True


def unidades_visiveis(usuario):
    """As unidades cujos dados o usuário pode ver."""
    if not usuario_valido(usuario):
        return Unidade.objects.none()
    if usuario.perfil in PERFIS_DE_UNIDADE:
        return Unidade.objects.filter(pk=usuario.unidade_id)
    return Unidade.objects.all()


def filtrar_por_unidade(usuario, consulta, caminho="unidade"):
    """
    Deixa numa consulta só o que é de unidades que o usuário pode ver.

    "caminho" diz como chegar à unidade a partir do item: "unidade" para
    uma câmera, "ala__unidade" para um alojamento, e assim por diante.
    """
    return consulta.filter(**{f"{caminho}__in": unidades_visiveis(usuario)})


def unidade_visivel_ou_404(usuario, unidade_id):
    """
    Busca uma unidade que o usuário pode ver.

    Unidade de fora do seu alcance responde "não encontrada" (erro 404),
    sem revelar se ela existe.
    """
    return get_object_or_404(unidades_visiveis(usuario), pk=unidade_id)
