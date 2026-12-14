# Profetas do Plantão: regras do projeto

## O que é este projeto

Sistema web para as unidades de internação do DEGASE/RJ (sistema socioeducativo do Rio de Janeiro). Ele põe em prática, em três fases, o pilar de antecipação da segurança socioeducativa:

1. **Fase 1:** passagem de plantão padronizada nos 17 tópicos do Livro de Ocorrências (Portaria DEGASE 853/2020, Anexo III), mais um tópico novo, "Clima da ala", montada a partir da relação de socioeducandos e das movimentações registradas na hora, com a conferência conjunta do Protocolo Operacional Padrão (POP); e registro central de intercorrências feito pelo operador da central de câmeras (DIMON/Hórus) e confirmado pelo coordenador de plantão.
2. **Fase 2:** checklist de sinais de tensão por ala, com índice de 0 a 100 que só a direção da unidade e a COOSINT veem.
3. **Fase 3:** índice e protocolo por faixa para o plantão, fichas de convivência por código e sinais automáticos de composição da ala.

Cada unidade tem a sua fase, e o sistema liga as funções conforme ela.

A especificação completa está em `requisitos.md`. Leia esse arquivo antes de qualquer tarefa e siga a numeração das seções dele.

As respostas do dono do projeto a dúvidas sobre o `requisitos.md`, e as escolhas feitas durante a construção, ficam em `docs/decisoes.md`. Leia esse arquivo também: ele vale junto com o `requisitos.md`.

## Quem está programando com você

O dono do projeto é servidor do DEGASE e **não é programador**. Por isso:

- Explique cada passo em português simples, sem jargão. Quando um termo técnico for inevitável, explique em uma frase.
- Trabalhe em passos pequenos. No fim de cada passo, diga o que mudou, como testar no navegador e qual é o próximo passo.
- Antes de qualquer mudança grande, apresente um plano curto e espere a aprovação.
- Se algo em `requisitos.md` estiver ambíguo ou contraditório, pergunte em vez de supor.
- No fim de cada passo: rode todos os testes, corrija o que falhar e faça um commit no git com mensagem em português.
- Nunca diga que algo está pronto sem ter rodado os testes.

## Regras que nunca podem ser quebradas

1. **Só dados fictícios.** Nunca peça, aceite, leia, importe ou armazene dados reais de adolescentes, servidores ou unidades. Se o usuário colar ou apontar dados que pareçam reais (nomes de pessoas, números de processo, CPF, endereço, exportação do SIIAD ou de qualquer banco do DEGASE), pare e avise que isso não pode ser feito aqui. A conexão com dados reais é feita pela TI do DEGASE no servidor oficial, fora do Claude Code (ECA, art. 143; LGPD, arts. 6º, 14 e 46; Código Penal, art. 325).
2. **Nome de adolescente só na relação de socioeducandos.** O nome fica só na relação da seção 4.2 do `requisitos.md` e aparece só nas telas e na impressão da passagem da própria unidade, para agente, coordenador e direção. Nunca em fichas, checklist, índice, registro central de intercorrências, painéis, relatórios, exportações, auditoria ou logs. As fichas continuam por código aleatório, sem nenhuma ligação com a relação: a tabela que liga código e nome fica com a equipe técnica, fora do sistema. Nenhuma tela, impressão ou exportação mostra nome e código juntos. Em texto livre, nunca nome: para identificar alguém, o usuário escolhe da relação. No desenvolvimento, só nomes inventados, no formato "Adolescente Fictício 01".
3. **Nada se apaga.** Registros de intercorrência, passagens de plantão e checklists não podem ser apagados. Depois de confirmados, não podem ser editados: correção entra como adendo, com autor, data e hora.
4. **Tudo é auditado.** Criação, classificação, confirmação, adendo, consulta de fichas, movimentações da relação de socioeducandos, correção de nome e impressão da passagem geram registro de auditoria (quem, o quê, quando), só com referências e nunca com nomes. A auditoria também não pode ser apagada.
5. **O índice mede a ala, nunca uma pessoa.** Não crie nota, ranking, "periculosidade" ou qualquer pontuação individual de adolescente.
6. **Permissão em tudo.** Toda tela, formulário e endpoint confere perfil e unidade do usuário, como manda a seção 2 do `requisitos.md`. Cada regra de permissão tem teste.
7. **Segredos fora do código.** Senhas, chaves e endereços de banco ficam em variáveis de ambiente. Nunca faça commit de `.env`, bancos de dados, backups ou exportações.
8. **Logs sem dados pessoais.**

## Tecnologia

- Python 3.12 ou mais novo, Django (a versão LTS mais recente), PostgreSQL em produção e SQLite no desenvolvimento.
- Telas com templates do Django, HTMX para atualizar partes da página e CSS simples. Tudo precisa funcionar bem no celular, porque agentes e coordenadores usam o sistema no plantão.
- Testes com pytest e pytest-django.
- Docker e docker compose para a TI instalar.
- Interface toda em português do Brasil, datas em dd/mm/aaaa e fuso de Brasília (America/Sao_Paulo).

Não troque a tecnologia sem o dono do projeto pedir. Se a TI do DEGASE exigir outra, a organização em módulos e as regras acima continuam valendo.

## Organização do código

- Um app Django por módulo: `cadastros`, `plantao`, `intercorrencias`, `sinais`, `fichas`, `relatorios`, `auditoria`, `integracoes`.
- Regras de cálculo (índice, faixas, gatilho, composição da ala, métricas) ficam em funções puras, separadas das telas, com testes próprios.
- Integrações (Central de Vagas, SIIAD, Hórus, INMET) são interfaces com implementação fictícia. A implementação real é trabalho da TI e fica documentada em `docs/integracoes.md`.
- Dados fictícios são criados por um comando próprio, que pode ser rodado de novo a qualquer momento.

## Comandos

Mantenha esta seção atualizada sempre que algo mudar.

Todos os comandos rodam na pasta do projeto, com o ambiente virtual ativado (a "caixa" onde ficam os programas do projeto). Para ativar: `. .venv/bin/activate` no Linux e no Mac, ou `.venv\Scripts\activate` no Windows.

- Instalar dependências: `python3 -m venv .venv`, ativar o ambiente virtual e rodar `pip install -r requirements-dev.txt`
- Configurar (opcional no desenvolvimento): copiar `.env.example` para `.env`. Sem `.env`, o sistema usa SQLite e uma chave só de desenvolvimento.
- Preparar o banco de desenvolvimento: `python manage.py migrate`
- Rodar o sistema: `python manage.py runserver` e abrir http://127.0.0.1:8000 no navegador
- Rodar os testes: `pytest`
- Recriar os dados fictícios: `python manage.py dados_ficticios`. Apaga tudo do banco de desenvolvimento e cria de novo (seção 13). Recusa-se a rodar em produção. Por enquanto cria unidades (com município e, na Unidade Piloto, a página do Livro de 21 × 30 cm), alas, alojamentos, câmeras, ponto cego, turmas, o quadro de servidores, postos de serviço, viatura, material carga, usuários, as passagens confirmadas dos 3 plantões anteriores e o plantão de hoje aberto na Unidade Piloto, com a passagem em branco (seção 13.1).
- Usuários de teste (criados pelo comando acima; senha de todos, só de desenvolvimento: `Plantao-Ficticio-2027`):
  - `admin.ti`: Administrador (TI)
  - `agente.piloto`, `coordenador.piloto`, `coordenador2.piloto`, `coordenador3.piloto`, `coordenador4.piloto`, `tecnica.piloto`, `direcao.piloto`: Unidade Piloto Fictícia (fase 3). Um coordenador por turma: `coordenador2.piloto` na Equipe A (plantão de 3 dias atrás), `coordenador3.piloto` na Equipe B (2 dias atrás), `coordenador4.piloto` na Equipe C (ontem) e `coordenador.piloto` na Equipe D, com o `agente.piloto` (plantão de hoje). Para testar o recebo, entre com outro coordenador.
  - `central.dimon`: Operador da central (DIMON)
  - `coosint`: COOSINT
  - `estatistica`: Estatística e DINT
  - `agente.u2`, `coordenador.u2`, `direcao.u2`: Unidade Fictícia 2 (fase 2). O agente e o coordenador ficam na Equipe Única.
- Quadro de servidores fictício: cada turma tem 12 servidores, contando os usuários de teste dela. Os outros servidores das turmas (`servidor.a01`, `servidor.a02` e assim por diante: a letra é a da turma, e "u" é a da Equipe Única) e os diaristas `diarista.01` e `diarista.02` estão "sem acesso ao sistema": não têm senha e não conseguem entrar.
- Criar o primeiro Administrador (TI) num banco novo, sem dados fictícios: `python manage.py createsuperuser`
- Área de administração (só o Administrador): http://127.0.0.1:8000/administracao/
- Auditoria (o Administrador vê todas as unidades; a direção, só a sua): http://127.0.0.1:8000/auditoria/
- Desbloquear a entrada de alguém antes dos 15 minutos: na área de administração, abrir "Usuários e quadro de servidores", marcar a pessoa e escolher a ação "Desbloquear a entrada dos usuários selecionados".
- Quadro de servidores (seção 3): na área de administração, em "Usuários e quadro de servidores". Cada pessoa é cadastrada uma vez só, com a turma ou como diarista. Quem só entra no quadro fica com o perfil "Sem acesso ao sistema", sem senha. Para dar o acesso depois: escolher o perfil, salvar e usar o botão "Definir senha".
- Turmas, postos de serviço, viaturas e itens de material carga: na área de administração, cada um na sua lista. Nada se apaga: desmarque "ativa" ou "ativo" para tirar de uso. A unidade fica fixa depois do cadastro.
- Plantão e passagem (agente, coordenador e direção da unidade): pela página inicial. O coordenador abre o primeiro plantão da unidade em http://127.0.0.1:8000/plantao/abrir/. Os seguintes começam pelo botão "Receber o plantão", na página inicial ou na página do plantão aberto. O coordenador do plantão preenche os tópicos na página do plantão e faz o passo; quem chega confirma o recebo.
- Escala do plantão de cada unidade (duração em horas e nome do regime), município, tamanho da página do Livro de Ocorrências e a opção de imprimir a lista de nomes por alojamento: na área de administração, em Unidades.

Configurações por ambiente ficam em `config/settings/`: `desenvolvimento.py` (padrão do `manage.py`), `teste.py` (usado pelo `pytest`) e `producao.py` (padrão do servidor; exige as variáveis do `.env.example`).
