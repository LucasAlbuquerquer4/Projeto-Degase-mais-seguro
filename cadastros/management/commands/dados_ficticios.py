"""
Comando "dados_ficticios" (seção 13 do requisitos.md).

Apaga tudo do banco de desenvolvimento e cria de novo os dados fictícios.
Pode ser rodado quantas vezes quiser. Recusa-se a rodar em produção
(seção 12).

Uso:  python manage.py dados_ficticios

Por enquanto cria os cadastros e os usuários de teste (seção 13.1).
Plantões, registros, fichas e checklists entram nos próximos passos.
"""

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO, USUARIOS_DE_TESTE, criar_cadastros_ficticios

AMBIENTES_PERMITIDOS = {"desenvolvimento", "teste"}


class Command(BaseCommand):
    help = "Apaga o banco de desenvolvimento e cria de novo os dados fictícios (seção 13)."

    def handle(self, *args, **options):
        ambiente = getattr(settings, "AMBIENTE", None)
        if ambiente not in AMBIENTES_PERMITIDOS:
            raise CommandError(
                f"Recusado: este comando só roda em desenvolvimento (ambiente atual: {ambiente}). "
                "Ele apaga o banco inteiro e não pode ser usado no servidor oficial."
            )

        # Apaga os dados anteriores (só no banco de desenvolvimento).
        call_command("flush", interactive=False, verbosity=0)
        with transaction.atomic():
            criar_cadastros_ficticios()

        self.stdout.write(self.style.SUCCESS("Dados fictícios criados."))
        self.stdout.write("Usuários de teste (identificação funcional e perfil):")
        for identificacao, _, perfil, unidade in USUARIOS_DE_TESTE:
            onde = f", {unidade}" if unidade else ""
            self.stdout.write(f"  {identificacao:<20} {perfil.label}{onde}")
        self.stdout.write(f"Senha de todos (só desenvolvimento): {SENHA_DE_DESENVOLVIMENTO}")
