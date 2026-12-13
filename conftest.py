"""Peças compartilhadas pelos testes automáticos (pytest)."""

import pytest


@pytest.fixture
def ficticios(db):
    """Os cadastros fictícios da seção 13.1: unidades, alas, câmeras e usuários de teste."""
    from cadastros.ficticios import criar_cadastros_ficticios

    return criar_cadastros_ficticios()


@pytest.fixture
def entrar_como(client, ficticios):
    """Entra no sistema como um usuário de teste, pela identificação funcional."""

    def _entrar(identificacao):
        usuario = ficticios.usuarios[identificacao]
        client.force_login(usuario)
        return usuario

    return _entrar
