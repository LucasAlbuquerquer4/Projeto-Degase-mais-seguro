"""
Como gravar um registro de auditoria (seção 12 e regra 4 do CLAUDE.md).

Use registrar(...) sempre que algo precisar ficar na auditoria. A função
descobre sozinha quem fez (quem está no pedido), de qual endereço de rede
(IP) e de qual unidade é o fato.

A auditoria guarda referências, nunca conteúdo. Cada modelo diz como quer
aparecer com o método descricao_para_auditoria(); quem não tiver esse método
aparece só pelo tipo e pelo número. Assim, um registro novo (uma ficha, uma
intercorrência) nunca leva texto livre para a auditoria por descuido.
"""

import ipaddress

from django.apps import apps
from django.conf import settings

from .models import RegistroDeAuditoria


def ip_do_cliente(meta, numero_de_proxies=0):
    """
    O endereço de rede (IP) de quem fez o pedido.

    Sem proxy na frente do sistema, é o endereço da conexão. Com proxies
    (servidores intermediários configurados pela TI), é o endereço que o
    primeiro proxy viu. Ele é lido de trás para a frente no cabeçalho
    X-Forwarded-For, porque o começo desse cabeçalho pode ter sido inventado
    por quem fez o pedido. Endereço ausente ou inválido: None.
    """
    candidato = meta.get("REMOTE_ADDR")
    if numero_de_proxies > 0:
        encaminhado = meta.get("HTTP_X_FORWARDED_FOR", "")
        partes = [parte.strip() for parte in encaminhado.split(",") if parte.strip()]
        if len(partes) >= numero_de_proxies:
            candidato = partes[-numero_de_proxies]
    try:
        return str(ipaddress.ip_address((candidato or "").strip()))
    except ValueError:
        return None


def descrever(objeto):
    """Tipo, número e descrição curta de um objeto, sem conteúdo sensível."""
    tipo = str(objeto._meta.verbose_name)
    numero = "" if objeto.pk is None else str(objeto.pk)
    metodo = getattr(objeto, "descricao_para_auditoria", None)
    descricao = str(metodo()) if callable(metodo) else f"{tipo} nº {numero}"
    return tipo, numero, descricao[:200]


def unidade_do_objeto(objeto):
    """A unidade a que um objeto pertence, ou None se ele não é de unidade nenhuma."""
    Unidade = apps.get_model("cadastros", "Unidade")
    if isinstance(objeto, Unidade):
        return objeto
    unidade = getattr(objeto, "unidade", None)
    if isinstance(unidade, Unidade):
        return unidade
    ala = getattr(objeto, "ala", None)
    if ala is not None:
        return unidade_do_objeto(ala)
    return None


def registrar(acao, *, request=None, usuario=None, objeto=None, tela="", unidade=None, detalhe=""):
    """
    Grava um registro de auditoria e o devolve.

    - acao: um valor de auditoria.models.Acao.
    - request: o pedido em andamento, de onde saem quem fez e o IP.
    - usuario: quem fez. Se não for informado, é quem entrou no sistema
      neste pedido. Fica em branco quando a pessoa ainda não tinha entrado.
    - objeto: o cadastro ou registro envolvido, se houver.
    - tela: o endereço da tela, quando o fato é sobre uma tela.
    - unidade: a unidade do fato. Se não for informada, vem do objeto; sem
      objeto, vem da unidade de quem fez.
    - detalhe: uma frase curta, sem nomes de pessoas e sem conteúdo de registros.
    """
    if usuario is None and request is not None:
        quem = getattr(request, "user", None)
        if quem is not None and quem.is_authenticated:
            usuario = quem

    objeto_tipo = objeto_id = objeto_descricao = ""
    if objeto is not None:
        objeto_tipo, objeto_id, objeto_descricao = descrever(objeto)
        if unidade is None:
            unidade = unidade_do_objeto(objeto)
    elif tela:
        objeto_tipo, objeto_descricao = "tela", tela[:200]
    if unidade is None and objeto is None and usuario is not None:
        unidade = getattr(usuario, "unidade", None)

    ip = None
    if request is not None:
        ip = ip_do_cliente(request.META, getattr(settings, "NUMERO_DE_PROXIES", 0))

    return RegistroDeAuditoria.objects.create(
        acao=acao,
        usuario=usuario,
        perfil=getattr(usuario, "perfil", "") or "",
        objeto_tipo=objeto_tipo,
        objeto_id=objeto_id,
        objeto_descricao=objeto_descricao,
        unidade=unidade,
        detalhe=detalhe,
        ip=ip,
    )
