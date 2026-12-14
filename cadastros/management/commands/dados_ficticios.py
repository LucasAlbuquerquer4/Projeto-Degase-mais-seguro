"""
Comando "dados_ficticios" (seção 13 do requisitos.md).

Apaga tudo do banco de desenvolvimento e cria de novo os dados fictícios.
Pode ser rodado quantas vezes quiser. Recusa-se a rodar em produção
(seção 12).

Uso:  python manage.py dados_ficticios

Por enquanto cria os cadastros (com turmas, quadro de servidores, postos,
viatura e material carga), os usuários de teste, os 3 plantões anteriores
com a passagem confirmada e o plantão de hoje aberto na Unidade Piloto
(seção 13.1). Registros, fichas e checklists entram nos próximos passos.
"""

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count, Q

from cadastros.ficticios import (
    SENHA_DE_DESENVOLVIMENTO,
    TURMA_DOS_USUARIOS_DE_TESTE,
    USUARIOS_DE_TESTE,
    criar_cadastros_ficticios,
)
from cadastros.models import Turma, Usuario
from cadastros.perfis import SEM_ACESSO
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
        self._resumo_do_quadro(cadastros)
        self.stdout.write("Usuários de teste (identificação funcional e perfil):")
        for identificacao, _, perfil, unidade in USUARIOS_DE_TESTE:
            onde = f", {unidade}" if unidade else ""
            turma = TURMA_DOS_USUARIOS_DE_TESTE.get(identificacao)
            na_turma = f", {turma}" if turma else ""
            self.stdout.write(f"  {identificacao:<20} {perfil.label}{onde}{na_turma}")
        self.stdout.write(f"Senha de todos (só desenvolvimento): {SENHA_DE_DESENVOLVIMENTO}")

    def _resumo_do_quadro(self, cadastros):
        self.stdout.write("Turmas e servidores ativos de cada uma:")
        turmas = Turma.objects.select_related("unidade").annotate(
            ativos=Count("servidores", filter=Q(servidores__is_active=True))
        )
        for turma in turmas:
            self.stdout.write(f"  {turma}: {turma.ativos}")
        piloto = cadastros.piloto
        diaristas = Usuario.objects.filter(unidade=piloto, diarista=True).count()
        sem_acesso = Usuario.objects.filter(perfil=SEM_ACESSO).count()
        self.stdout.write(
            f"Na {piloto}: {diaristas} diaristas, {piloto.postos_de_servico.count()} postos, "
            f"{piloto.viaturas.count()} viatura e {piloto.itens_de_material_carga.count()} itens de "
            f"material carga. Página do Livro: {piloto.descricao_da_pagina_do_livro()}."
        )
        self.stdout.write(
            f"Servidores do quadro sem acesso ao sistema: {sem_acesso}. Não têm senha e não entram."
        )
