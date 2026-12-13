"""
Campos de texto livre (seções 4.2 e 12 e regra 2 do CLAUDE.md).

Todo campo de texto livre mostra o aviso abaixo. Crie esses campos com
campo_de_texto_livre(): o aviso entra sozinho, e um teste automático
confere que nenhum formulário do sistema tem texto livre sem ele.
"""

from django import forms

AVISO_TEXTO_LIVRE = "Não escreva nome, apelido ou dado de adolescente."


def campo_de_texto_livre(label, *, max_length, required=True, linhas=4):
    """Campo de texto de várias linhas, com o aviso de não escrever dados de adolescente."""
    campo = forms.CharField(
        label=label,
        required=required,
        max_length=max_length,
        widget=forms.Textarea(attrs={"rows": linhas}),
        help_text=AVISO_TEXTO_LIVRE,
    )
    # Marca usada pelo modelo de tela "includes/campo.html" para destacar o aviso.
    campo.texto_livre = True
    return campo
