"""Leitor de formulários HTML para os testes: envia os campos como o navegador."""

from html.parser import HTMLParser


class _LeitorDeFormulario(HTMLParser):
    """Lê os campos de um formulário HTML com os valores que o navegador enviaria."""

    def __init__(self):
        super().__init__()
        self.campos = {}
        self._lista = None
        self._texto = None

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        nome = atributos.get("name")
        if tag == "input" and nome:
            tipo = atributos.get("type", "text")
            if tipo in ("checkbox", "radio"):
                if "checked" in atributos:
                    self.campos[nome] = atributos.get("value", "on")
            elif tipo not in ("submit", "button", "image", "file"):
                self.campos[nome] = atributos.get("value", "")
        elif tag == "select" and nome:
            self._lista = nome
            self.campos[nome] = None
        elif tag == "option" and self._lista:
            valor = atributos.get("value", "")
            if self.campos[self._lista] is None or "selected" in atributos:
                self.campos[self._lista] = valor
        elif tag == "textarea" and nome:
            self._texto = nome
            self.campos[nome] = ""

    def handle_endtag(self, tag):
        if tag == "select":
            self._lista = None
        elif tag == "textarea":
            self._texto = None

    def handle_data(self, data):
        if self._texto:
            self.campos[self._texto] += data


def campos_do_formulario(resposta):
    """Os campos (nome e valor) de um formulário, como o navegador enviaria."""
    leitor = _LeitorDeFormulario()
    leitor.feed(resposta.content.decode())
    return {nome: valor for nome, valor in leitor.campos.items() if valor is not None}
