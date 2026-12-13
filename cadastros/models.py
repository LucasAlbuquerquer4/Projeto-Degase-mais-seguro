"""Cadastros e usuários (seção 3 do requisitos.md)."""

from django.contrib.auth.models import AbstractUser


class Usuario(AbstractUser):
    """
    Usuário do sistema.

    Por enquanto é o usuário padrão do Django. No próximo passo ganha
    identificação funcional, perfil e unidade (seções 2 e 3).
    """

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
