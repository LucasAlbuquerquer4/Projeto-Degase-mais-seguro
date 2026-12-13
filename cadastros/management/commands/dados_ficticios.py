"""
Comando "dados_ficticios" (seção 13 do requisitos.md).

Apaga tudo do banco de desenvolvimento e cria de novo os dados fictícios.
Pode ser rodado quantas vezes quiser. Recusa-se a rodar em produção
(seção 12).

Uso:  python manage.py dados_ficticios

Por enquanto cria os cadastros, os usuários de teste, os 3 plantões
anteriores com a passagem confirmada e o plantão de hoje aberto na Unidade
Piloto (seção 13.1). Registros, fichas e checklists entram nos próximos
passos.
"""

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from cadastros.ficticios import SENHA_DE_DESENVOLVIMENTO, USUARIOS_DE_TESTE, criar_cadastros_ficticios
from plantao.ficticios import criar_plantoes_ficticios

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
            cadastros = criar_cadastros_ficticios()
            plantoes = criar_plantoes_ficticios(cadastros)

        hoje = plantoes.hoje
        self.stdout.write(self.style.SUCCESS("Dados fictícios criados."))
        self.stdout.write(
            f"Plantão aberto na {hoje.unidade}: {hoje}, efetivo previsto "
            f"{hoje.efetivo_previsto} e presente {hoje.efetivo_presente}."
        )
        self.stdout.write(
            f"Passagens confirmadas dos {len(plantoes.anteriores)} plantões anteriores: "
            + ", ".join(str(plantao) for plantao in plantoes.anteriores)
            + "."
        )
        self.stdout.write("Usuários de teste (identificação funcional e perfil):")
        for identificacao, _, perfil, unidade in USUARIOS_DE_TESTE:
            onde = f", {unidade}" if unidade else ""
            self.stdout.write(f"  {identificacao:<20} {perfil.label}{onde}")
        self.stdout.write(f"Senha de todos (só desenvolvimento): {SENHA_DE_DESENVOLVIMENTO}")
