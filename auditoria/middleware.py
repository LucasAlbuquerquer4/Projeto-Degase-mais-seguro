"""
Tentativas de abrir uma tela sem permissão vão para a auditoria.

Quando a trava de permissão recusa alguém (página "Sem permissão", erro
403), este intermediário registra quem tentou, qual tela e de onde.
"""

from django.core.exceptions import PermissionDenied

from .models import Acao
from .registro import registrar


class AuditoriaDeAcessoNegado:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, PermissionDenied):
            usuario = getattr(request, "user", None)
            if usuario is not None and usuario.is_authenticated:
                registrar(Acao.ACESSO_NEGADO, request=request, tela=request.path)
        # Deixa o Django mostrar a página "Sem permissão" normalmente.
        return None
