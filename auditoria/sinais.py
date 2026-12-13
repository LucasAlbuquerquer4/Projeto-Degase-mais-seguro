"""
Entrada e saída do sistema vão para a auditoria (seção 12).

O Django avisa quando alguém entra ou sai. Aqui a auditoria escuta esses
avisos. As entradas recusadas (senha errada, bloqueio) são registradas pela
tela de entrar (cadastros/entrada.py), que sabe o motivo.
"""

from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

from .models import Acao
from .registro import registrar


@receiver(user_logged_in, dispatch_uid="auditoria_entrada")
def auditar_entrada(sender, request, user, **kwargs):
    registrar(Acao.ENTRADA, request=request, usuario=user)


@receiver(user_logged_out, dispatch_uid="auditoria_saida")
def auditar_saida(sender, request, user, **kwargs):
    if user is not None:
        registrar(Acao.SAIDA, request=request, usuario=user)
