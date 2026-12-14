"""
Quem pode entrar no sistema (seções 2, 3 e 12 do requisitos.md).

O cadastro de usuários é também o quadro de servidores. Quem está no quadro
sem acesso ao sistema já não tem senha (o banco de dados recusa uma senha
que funcione). Esta é uma segunda trava: mesmo que alguém consiga dar uma
senha a essa pessoa, ela não entra, e uma sessão aberta antes deixa de valer
assim que o perfil fica em branco.
"""

from django.contrib.auth.backends import ModelBackend


class SoQuemTemPerfil(ModelBackend):
    """Confere identificação e senha como o Django, mas só aceita quem tem perfil."""

    def user_can_authenticate(self, user):
        return super().user_can_authenticate(user) and bool(getattr(user, "perfil", ""))
