"""
Datas no padrão dd/mm/aaaa em todo o sistema (CLAUDE.md, seção Tecnologia).

O Django, em português, escreveria "13 de dezembro de 2026". Aqui trocamos
para "13/12/2026". O que não estiver neste arquivo segue o padrão do Django.
"""

DATE_FORMAT = "d/m/Y"
DATETIME_FORMAT = "d/m/Y H:i"
SHORT_DATE_FORMAT = "d/m/Y"
SHORT_DATETIME_FORMAT = "d/m/Y H:i"
