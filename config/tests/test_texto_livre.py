"""
Todo campo de texto livre mostra o aviso "Não escreva nome, apelido ou dado
de adolescente." (seções 4.2 e 12 e regra 2 do CLAUDE.md).

O teste procura todos os formulários do sistema. Um campo de texto de várias
linhas sem o aviso faz o teste falhar.
"""

import importlib
import importlib.util

from django import forms
from django.conf import settings

from cadastros.texto_livre import AVISO_TEXTO_LIVRE

MODULOS_DO_SISTEMA = [
    app for app in settings.INSTALLED_APPS if not app.startswith(("django.", "config."))
]


def _todos_os_formularios():
    for app in MODULOS_DO_SISTEMA:
        if importlib.util.find_spec(f"{app}.forms") is not None:
            importlib.import_module(f"{app}.forms")
    pendentes = [forms.BaseForm]
    vistos = []
    while pendentes:
        classe = pendentes.pop()
        for filha in classe.__subclasses__():
            pendentes.append(filha)
            if filha.__module__.split(".")[0] in MODULOS_DO_SISTEMA:
                vistos.append(filha)
    return vistos


def test_encontra_os_formularios_do_sistema():
    nomes = {classe.__name__ for classe in _todos_os_formularios()}
    assert {
        "AbrirPlantaoForm",
        "InconsistenciaForm",
        "ReceberForm",
        "ConferenciaForm",
        "PendenciasForm",
        "AdendoForm",
        "PassoAtrasadoForm",
        "FiltroDaAuditoria",
    } <= nomes


def test_todo_texto_livre_mostra_o_aviso():
    sem_aviso = [
        f"{classe.__module__}.{classe.__name__}.{nome}"
        for classe in _todos_os_formularios()
        for nome, campo in getattr(classe, "base_fields", {}).items()
        if isinstance(campo.widget, forms.Textarea) and campo.help_text != AVISO_TEXTO_LIVRE
    ]
    assert sem_aviso == []


def test_textos_livres_do_plantao_usam_o_campo_com_aviso():
    from plantao import forms as formularios

    campos = [
        formularios.AbrirPlantaoForm.base_fields["inconsistencia"],
        formularios.InconsistenciaForm.base_fields["texto"],
        formularios.ReceberForm.base_fields["motivo_sem_passo"],
        formularios.ReceberForm.base_fields["ressalva"],
        formularios.ConferenciaForm.base_fields["observacao"],
        formularios.PendenciasForm.base_fields["texto"],
        formularios.AdendoForm.base_fields["texto"],
        formularios.PassoAtrasadoForm.base_fields["observacao"],
    ]
    for campo in campos:
        assert getattr(campo, "texto_livre", False)
        assert campo.help_text == AVISO_TEXTO_LIVRE
