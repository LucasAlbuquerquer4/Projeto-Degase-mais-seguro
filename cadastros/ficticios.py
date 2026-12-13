"""
Cadastros fictícios (seção 13.1 do requisitos.md).

Usado pelo comando "dados_ficticios" e pelos testes. Tudo aqui é inventado:
nenhum nome, número ou unidade real (regra 1 do CLAUDE.md).
"""

from dataclasses import dataclass, field

from .models import Ala, Alojamento, Camera, Fase, PontoCego, TipoDeUnidade, Unidade, Usuario
from .perfis import Perfil

# Senha de todos os usuários de teste. Só vale no desenvolvimento:
# o comando que cria estes usuários se recusa a rodar em produção.
SENHA_DE_DESENVOLVIMENTO = "Plantao-Ficticio-2027"

PILOTO = "Unidade Piloto Fictícia"
UNIDADE_2 = "Unidade Fictícia 2"

# (identificação funcional, nome, perfil, unidade)
USUARIOS_DE_TESTE = [
    ("admin.ti", "Administrador Fictício da TI", Perfil.ADMINISTRADOR, None),
    ("agente.piloto", "Agente Fictício da Unidade Piloto", Perfil.AGENTE, PILOTO),
    ("coordenador.piloto", "Coordenador Fictício da Unidade Piloto", Perfil.COORDENADOR, PILOTO),
    ("coordenador2.piloto", "Coordenador Fictício 2 da Unidade Piloto", Perfil.COORDENADOR, PILOTO),
    ("central.dimon", "Operador Fictício da Central", Perfil.OPERADOR_CENTRAL, None),
    ("tecnica.piloto", "Equipe Técnica Fictícia da Unidade Piloto", Perfil.EQUIPE_TECNICA, PILOTO),
    ("direcao.piloto", "Direção Fictícia da Unidade Piloto", Perfil.DIRECAO, PILOTO),
    ("coosint", "COOSINT Fictícia", Perfil.COOSINT, None),
    ("estatistica", "Estatística Fictícia da DINT", Perfil.ESTATISTICA, None),
    ("agente.u2", "Agente Fictício da Unidade 2", Perfil.AGENTE, UNIDADE_2),
    ("coordenador.u2", "Coordenador Fictício da Unidade 2", Perfil.COORDENADOR, UNIDADE_2),
    ("direcao.u2", "Direção Fictícia da Unidade 2", Perfil.DIRECAO, UNIDADE_2),
]


# O cargo aparece na passagem do plantão (tópico 2, assunção de plantão).
CARGO_POR_PERFIL = {
    Perfil.AGENTE: "Agente socioeducativo",
    Perfil.COORDENADOR: "Agente socioeducativo",
}


@dataclass
class CadastrosFicticios:
    piloto: Unidade
    unidade_2: Unidade
    usuarios: dict = field(default_factory=dict)


def _criar_unidade(nome, fase, alas, autor, processo_sei):
    unidade = Unidade(
        nome=nome,
        tipo=TipoDeUnidade.INTERNACAO,
        capacidade=sum(c for _, c in alas),
        escala_horas=24,
        escala_regime="24x72",
    )
    unidade.definir_fase(fase, autor=autor, processo_sei=processo_sei)
    unidade.save()
    for nome_da_ala, capacidade in alas:
        Ala.objects.create(unidade=unidade, nome=f"Ala {nome_da_ala}", capacidade=capacidade)
    return unidade


def criar_cadastros_ficticios():
    """Cria as unidades, alas, alojamentos, câmeras, ponto cego e usuários de teste."""
    identificacao, nome, perfil, _ = USUARIOS_DE_TESTE[0]
    administrador = Usuario.objects.create_user(
        identificacao, nome, perfil, password=SENHA_DE_DESENVOLVIMENTO
    )

    # Unidade Piloto Fictícia: fase 3, alas A, B e C com capacidade 8,
    # 2 alojamentos e 2 câmeras por ala e 1 ponto cego.
    piloto = _criar_unidade(
        PILOTO, Fase.FASE_3, [("A", 8), ("B", 8), ("C", 8)], administrador, "SEI-FICTICIO/0001"
    )
    for ala in piloto.alas.all():
        letra = ala.nome[-1]
        for numero in (1, 2):
            Alojamento.objects.create(ala=ala, identificacao=f"{letra}{numero}", capacidade=4)
            Camera.objects.create(unidade=piloto, codigo=f"CAM-{letra}{numero}", ala=ala)
    PontoCego.objects.create(unidade=piloto, descricao="Corredor de serviço")

    # Unidade Fictícia 2: fase 2, uma ala, sem fichas nem registros.
    unidade_2 = _criar_unidade(
        UNIDADE_2, Fase.FASE_2, [("A", 8)], administrador, "SEI-FICTICIO/0002"
    )
    for numero in (1, 2):
        Alojamento.objects.create(
            ala=unidade_2.alas.get(), identificacao=f"A{numero}", capacidade=4
        )

    unidades = {PILOTO: piloto, UNIDADE_2: unidade_2}
    cadastros = CadastrosFicticios(piloto=piloto, unidade_2=unidade_2)
    cadastros.usuarios[administrador.identificacao_funcional] = administrador
    for identificacao, nome, perfil, nome_da_unidade in USUARIOS_DE_TESTE[1:]:
        cadastros.usuarios[identificacao] = Usuario.objects.create_user(
            identificacao,
            nome,
            perfil,
            unidade=unidades.get(nome_da_unidade),
            password=SENHA_DE_DESENVOLVIMENTO,
            cargo=CARGO_POR_PERFIL.get(perfil, ""),
        )
    return cadastros
