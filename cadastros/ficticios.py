"""
Cadastros fictícios (seção 13.1 do requisitos.md).

Usado pelo comando "dados_ficticios" e pelos testes. Tudo aqui é inventado:
nenhum nome, número ou unidade real (regra 1 do CLAUDE.md).

- Unidade Piloto Fictícia: alas A, B e C, turmas A, B, C e D com 12
  servidores cada, 2 diaristas, 6 postos, 1 viatura e o material carga.
- Unidade Fictícia 2: uma ala e uma turma com 12 servidores.
- Os usuários de teste de agente e coordenador ficam nas suas turmas e
  contam entre os 12. Os outros servidores do quadro ficam sem acesso ao
  sistema: não têm senha e não entram.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from .models import (
    Ala,
    Alojamento,
    Camera,
    Fase,
    ItemDeMaterialCarga,
    PontoCego,
    PostoDeServico,
    TipoDeUnidade,
    Turma,
    Unidade,
    Usuario,
    Viatura,
)
from .perfis import SEM_ACESSO, Perfil

# Senha de todos os usuários de teste. Só vale no desenvolvimento:
# o comando que cria estes usuários se recusa a rodar em produção.
SENHA_DE_DESENVOLVIMENTO = "Plantao-Ficticio-2027"

PILOTO = "Unidade Piloto Fictícia"
UNIDADE_2 = "Unidade Fictícia 2"

MUNICIPIO = {PILOTO: "Município Fictício", UNIDADE_2: "Outro Município Fictício"}

# Página do Livro de Ocorrências (largura e altura, em cm). A Unidade 2 fica
# sem o tamanho, para testar o padrão A4 (seção 13.1).
PAGINA_DO_LIVRO = {PILOTO: (Decimal("21"), Decimal("30")), UNIDADE_2: (None, None)}

# (identificação funcional, nome, perfil, unidade)
USUARIOS_DE_TESTE = [
    ("admin.ti", "Administrador Fictício da TI", Perfil.ADMINISTRADOR, None),
    ("agente.piloto", "Agente Fictício da Unidade Piloto", Perfil.AGENTE, PILOTO),
    ("coordenador.piloto", "Coordenador Fictício da Unidade Piloto", Perfil.COORDENADOR, PILOTO),
    ("coordenador2.piloto", "Coordenador Fictício 2 da Unidade Piloto", Perfil.COORDENADOR, PILOTO),
    ("coordenador3.piloto", "Coordenador Fictício 3 da Unidade Piloto", Perfil.COORDENADOR, PILOTO),
    ("coordenador4.piloto", "Coordenador Fictício 4 da Unidade Piloto", Perfil.COORDENADOR, PILOTO),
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
CARGO_DO_QUADRO = "Agente socioeducativo"
CARGO_POR_PERFIL = {
    Perfil.AGENTE: CARGO_DO_QUADRO,
    Perfil.COORDENADOR: CARGO_DO_QUADRO,
}

# Turmas (seção 13.1). Na Unidade Piloto, os plantões fictícios seguem a
# escala de 24 horas na ordem A, B, C e D: a turma D está no plantão de hoje.
# A letra entra no nome dos servidores fictícios: "Servidor Fictício A01".
TURMAS = {
    PILOTO: [("Equipe A", "A"), ("Equipe B", "B"), ("Equipe C", "C"), ("Equipe D", "D")],
    UNIDADE_2: [("Equipe Única", "U")],
}
SERVIDORES_POR_TURMA = 12

# Usuários de teste que trabalham numa turma. Contam entre os 12 dela.
TURMA_DOS_USUARIOS_DE_TESTE = {
    "coordenador2.piloto": "Equipe A",
    "coordenador3.piloto": "Equipe B",
    "coordenador4.piloto": "Equipe C",
    "coordenador.piloto": "Equipe D",
    "agente.piloto": "Equipe D",
    "coordenador.u2": "Equipe Única",
    "agente.u2": "Equipe Única",
}

DIARISTAS_DA_PILOTO = 2
HORARIO_DOS_DIARISTAS = "8h às 17h"

POSTOS_DA_PILOTO = ["Portaria", "Ala A", "Ala B", "Ala C", "Pátio", "Ronda"]
VIATURAS_DA_PILOTO = ["VTR FICTÍCIA 01"]

# Lista do POP (seção 3), com as quantidades da seção 13.1.
MATERIAL_DA_PILOTO = [
    ("Radiocomunicadores", 6),
    ("Baterias reserva", 6),
    ("Carregadores", 3),
    ("Detectores de metal", 2),
    ("Algemas", 4),
    ("Chaves de algema", 4),
    ("Lanternas", 4),
    ("Cadeados", 10),
    ("Luminárias de emergência", 4),
    ("Gerador de energia", 1),
    ("Extintores de incêndio", 6),
    ("Mangueiras", 2),
    ("Chaves da unidade", 30),
]


@dataclass
class CadastrosFicticios:
    piloto: Unidade
    unidade_2: Unidade
    usuarios: dict = field(default_factory=dict)
    # Pelo nome, por exemplo turmas["Equipe A"]. Os nomes não se repetem entre as unidades.
    turmas: dict = field(default_factory=dict)


def _criar_unidade(nome, fase, alas, autor, processo_sei):
    largura, altura = PAGINA_DO_LIVRO[nome]
    unidade = Unidade(
        nome=nome,
        municipio=MUNICIPIO[nome],
        tipo=TipoDeUnidade.INTERNACAO,
        capacidade=sum(c for _, c in alas),
        escala_horas=24,
        escala_regime="24x72",
        livro_largura_cm=largura,
        livro_altura_cm=altura,
    )
    unidade.definir_fase(fase, autor=autor, processo_sei=processo_sei)
    unidade.full_clean()
    unidade.save()
    for nome_da_ala, capacidade in alas:
        Ala.objects.create(unidade=unidade, nome=f"Ala {nome_da_ala}", capacidade=capacidade)
    return unidade


def _criar_usuario_de_teste(identificacao, nome, perfil, unidade=None, turma=None):
    """
    Cria um usuário de teste com a senha de desenvolvimento.

    Como em Usuario.objects.create_user, as regras do cadastro são conferidas
    antes de gravar. As regras do banco de dados (Usuario.Meta.constraints)
    ficam só com o banco, na gravação: conferi-las também aqui, uma consulta
    por regra, deixava cada teste mais lento. O teste
    test_todo_o_quadro_ficticio_segue_as_regras_do_cadastro confere tudo.
    """
    usuario = Usuario(
        identificacao_funcional=identificacao,
        nome=nome,
        perfil=perfil,
        unidade=unidade,
        cargo=CARGO_POR_PERFIL.get(perfil, ""),
        turma=turma,
    )
    usuario.set_password(SENHA_DE_DESENVOLVIMENTO)
    usuario.full_clean(validate_constraints=False)
    usuario.save()
    return usuario


def _servidor_sem_acesso(identificacao, nome, unidade, turma=None, horario=""):
    """Servidor do quadro sem acesso ao sistema: sem perfil e sem senha."""
    servidor = Usuario(
        identificacao_funcional=identificacao,
        nome=nome,
        cargo=CARGO_DO_QUADRO,
        perfil=SEM_ACESSO,
        unidade=unidade,
        turma=turma,
        diarista=bool(horario),
        horario_de_expediente=horario,
    )
    servidor.set_unusable_password()
    return servidor


def _criar_o_quadro(cadastros, unidades):
    """
    Completa cada turma até 12 servidores e cria os diaristas da Unidade
    Piloto. São muitos: entram de uma vez só no banco de dados, que confere
    as regras do quadro (cadastros/models.py, Usuario.Meta.constraints).
    """
    ja_na_turma = {}
    for nome_da_turma in TURMA_DOS_USUARIOS_DE_TESTE.values():
        ja_na_turma[nome_da_turma] = ja_na_turma.get(nome_da_turma, 0) + 1

    servidores = []
    for nome_da_unidade, turmas in TURMAS.items():
        for nome_da_turma, letra in turmas:
            turma = cadastros.turmas[nome_da_turma]
            for numero in range(1, SERVIDORES_POR_TURMA - ja_na_turma.get(nome_da_turma, 0) + 1):
                servidores.append(
                    _servidor_sem_acesso(
                        f"servidor.{letra.lower()}{numero:02d}",
                        f"Servidor Fictício {letra}{numero:02d}",
                        unidades[nome_da_unidade],
                        turma=turma,
                    )
                )
    for numero in range(1, DIARISTAS_DA_PILOTO + 1):
        servidores.append(
            _servidor_sem_acesso(
                f"diarista.{numero:02d}",
                f"Servidor Fictício Diarista {numero:02d}",
                cadastros.piloto,
                horario=HORARIO_DOS_DIARISTAS,
            )
        )
    Usuario.objects.bulk_create(servidores)


def criar_cadastros_ficticios():
    """
    Cria as unidades, alas, alojamentos, câmeras, ponto cego, turmas, postos,
    viatura, material carga, usuários de teste e o quadro de servidores.
    """
    identificacao, nome, perfil, _ = USUARIOS_DE_TESTE[0]
    administrador = _criar_usuario_de_teste(identificacao, nome, perfil)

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

    # Turmas, postos, viatura e material carga (seção 13.1). Postos e material
    # na ordem da lista, que é a ordem em que aparecem na passagem.
    for nome_da_unidade, turmas in TURMAS.items():
        for nome_da_turma, _ in turmas:
            cadastros.turmas[nome_da_turma] = Turma.objects.create(
                unidade=unidades[nome_da_unidade], nome=nome_da_turma
            )
    PostoDeServico.objects.bulk_create(
        PostoDeServico(unidade=piloto, nome=nome) for nome in POSTOS_DA_PILOTO
    )
    Viatura.objects.bulk_create(
        Viatura(unidade=piloto, identificacao=identificacao) for identificacao in VIATURAS_DA_PILOTO
    )
    ItemDeMaterialCarga.objects.bulk_create(
        ItemDeMaterialCarga(unidade=piloto, nome=nome, quantidade_de_referencia=quantidade)
        for nome, quantidade in MATERIAL_DA_PILOTO
    )

    cadastros.usuarios[administrador.identificacao_funcional] = administrador
    for identificacao, nome, perfil, nome_da_unidade in USUARIOS_DE_TESTE[1:]:
        nome_da_turma = TURMA_DOS_USUARIOS_DE_TESTE.get(identificacao)
        cadastros.usuarios[identificacao] = _criar_usuario_de_teste(
            identificacao,
            nome,
            perfil,
            unidade=unidades.get(nome_da_unidade),
            turma=cadastros.turmas.get(nome_da_turma),
        )

    _criar_o_quadro(cadastros, unidades)
    return cadastros
