"""
Quem lê o quê na auditoria (seção 12 e docs/decisoes.md).

- O Administrador (TI) lê os registros de todas as unidades, inclusive os
  que não são de unidade nenhuma (por exemplo, entrada com identificação
  que não existe).
- A direção da unidade lê só os registros da sua unidade.
- Os demais perfis não leem a auditoria.
"""

from cadastros.perfis import Perfil
from cadastros.permissoes import usuario_valido

from .models import RegistroDeAuditoria

PERFIS_QUE_LEEM_A_AUDITORIA = (Perfil.ADMINISTRADOR, Perfil.DIRECAO)


def registros_visiveis(usuario):
    """Os registros de auditoria que o usuário pode ler."""
    registros = RegistroDeAuditoria.objects.all()
    if not usuario_valido(usuario):
        return registros.none()
    if usuario.perfil == Perfil.ADMINISTRADOR:
        return registros
    if usuario.perfil == Perfil.DIRECAO:
        return registros.filter(unidade_id=usuario.unidade_id)
    return registros.none()
