"""
Regras do plantão e da passagem (seções 4.1 e 4.2 e docs/decisoes.md).

Funções puras: recebem valores e devolvem o resultado, sem banco de dados,
para ficarem fáceis de testar.
"""

from datetime import timedelta


def hora_prevista_da_passagem(assumido_em, escala_horas):
    """
    A hora prevista da passagem: a hora de assunção mais a duração do plantão.

    A conta usa só a duração em horas, nunca o nome do regime (24x72, 12x36),
    que serve só para exibição.
    """
    return assumido_em + timedelta(hours=escala_horas)


def passagem_bloqueada(*, tem_passo, recebida):
    """
    A passagem fica bloqueada no "passo" (docs/decisoes.md). Se quem saiu foi
    embora sem o passo, ela fica bloqueada no recebo. Depois disso, correção
    só por adendo.
    """
    return tem_passo or recebida


def situacao_da_passagem(*, tem_passo, recebida, tem_passo_atrasado=False):
    """A situação da passagem em palavras, para mostrar na tela."""
    if recebida:
        if tem_passo:
            return "Passada e recebida"
        if tem_passo_atrasado:
            return "Recebida sem o passo; o passo foi registrado depois, com atraso"
        return "Recebida sem o passo"
    if tem_passo:
        return "Passada, aguardando o recebo"
    return "Em preenchimento"


def o_que_falta_para_o_passo(*, conferencia_de_adolescentes_feita):
    """
    O que ainda falta para liberar o "passo". Lista vazia: o passo está liberado.

    Pelo Protocolo Operacional Padrão do DEGASE, a passagem é presencial e a
    conferência é conjunta: o passo só sai com a conferência de adolescentes
    feita. No passo 6, entra também a conferência de material.
    """
    faltas = []
    if not conferencia_de_adolescentes_feita:
        faltas.append("Fazer a conferência de adolescentes (tópico 17).")
    return faltas


def origem_do_efetivo(conferencia_anterior, efetivo_anterior):
    """
    De onde vem o efetivo de adolescentes que o coordenador confere ao
    assumir (pré-preenchimento, docs/decisoes.md): da conferência de
    adolescentes da passagem anterior; se ela não foi feita, do efetivo da
    assunção anterior. Sem nenhum dos dois, None.
    """
    return conferencia_anterior if conferencia_anterior is not None else efetivo_anterior


def origem_do_confere_matinal(noturno_anterior, matinal_anterior):
    """
    De onde vem o confere matinal que o coordenador confere ao assumir
    (pré-preenchimento, docs/decisoes.md): da última contagem do plantão
    anterior, o confere noturno; se ele não foi feito, do confere matinal.
    Sem nenhum dos dois, None.
    """
    return noturno_anterior if noturno_anterior is not None else matinal_anterior


def somar_por_ala(contagens):
    """
    Soma as quantidades de cada ala, na ordem em que as alas aparecem.

    Recebe pares (ala, quantidade) e devolve pares (ala, total).
    """
    totais = {}
    for ala, quantidade in contagens:
        totais[ala] = totais.get(ala, 0) + quantidade
    return list(totais.items())
