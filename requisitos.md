# Requisitos: Profetas do Plantão (versão 2, só com dados fictícios)

Este documento descreve o sistema que será construído. As seções são numeradas porque os comandos do guia apontam para elas. Base normativa: Portaria DEGASE 853/2020 (Plano Operacional de Segurança Socioeducativa, POSS), Protocolo Operacional Padrão (POP) do DEGASE, ECA (Lei 8.069/1990), Lei do SINASE (Lei 12.594/2012) e LGPD (Lei 13.709/2018).

**Versão 2, de 13/12/2026.** A passagem de plantão (seção 4) foi reescrita com o Anexo III do POSS e o item "Passagem de Plantão" do POP, e ganhou a relação de socioeducandos da unidade (seção 4.2), a separação por ala e alojamento, a impressão para colar no Livro (seção 4.8) e os relatos do plantão (seção 4.10). Esta versão já incorpora as decisões do `docs/decisoes.md` até o passo 5. Decisões novas continuam indo para o `docs/decisoes.md`.

## 1. Objetivo

Ajudar as unidades de internação a antecipar situações de tensão coletiva e a registrar intercorrências na hora. O Livro de Ocorrências continua sendo o documento oficial: o sistema não cria um registro paralelo a ele.

As funções são ligadas por fase, unidade por unidade (seção 3):

| Fase | O que fica ligado |
| --- | --- |
| 1 | Passagem padronizada, com a relação de socioeducandos e as movimentações registradas na hora (seção 4), e registro central de intercorrências (seção 5) |
| 2 | Tudo da fase 1, mais o checklist de sinais (seção 6). O índice é calculado e guardado, mas só a direção da unidade e a COOSINT o veem |
| 3 | Tudo da fase 2, mais o índice para o plantão, o protocolo por faixa (seção 8) e as fichas por código (seção 7) |

## 2. Perfis de acesso

| Perfil | Pode | Não pode |
| --- | --- | --- |
| Agente de plantão | Ver a passagem e a relação de socioeducandos da sua unidade; registrar movimentações (seção 4.3), atividades internas e revistas e escrever relatos do plantão (tópico 16) no plantão aberto; na fase 3, ver o índice das alas; preencher o checklist "Clima da ala" do seu plantão | Ver fichas; classificar ou confirmar registros; fazer passo ou recebo |
| Coordenador de plantão | Tudo o que o agente pode; abrir o primeiro plantão da unidade; preencher e conferir a passagem; fazer passo e recebo; anular movimentação com motivo; classificar e confirmar intercorrências da sua unidade; abrir registro quando a central estiver indisponível; registrar a ação tomada | Apagar qualquer coisa; ver fichas |
| Operador da central (DIMON) | Abrir registro de intercorrência de qualquer unidade; informar câmeras e trecho de vídeo; ver o painel geral | Classificar ou confirmar no lugar do coordenador; ver fichas, passagens ou nomes de adolescentes |
| Equipe técnica | Criar, revisar e arquivar fichas por código da sua unidade; registrar grupos, rixas e movimentação entre alas; ver os registros de intercorrência da sua unidade e incluir, por adendo, os códigos dos internos envolvidos | Ver o plantão, a passagem ou a relação de socioeducandos; alterar o texto dos registros |
| Direção da unidade | Ver tudo da sua unidade, inclusive a relação de socioeducandos, as fichas e, desde a fase 2, o índice; dar ciência dos avisos; corrigir o nome de um socioeducando, com motivo | Apagar qualquer coisa |
| COOSINT | Ver o painel de todas as unidades, os relatórios gerais e, desde a fase 2, o índice, sempre em quantidades | Ver fichas ou nomes de adolescentes |
| Estatística e DINT | Ver relatórios agregados e exportar CSV sem códigos nem nomes | Ver registros, passagens ou fichas um a um |
| Administrador (TI) | Cadastrar usuários, unidades, alas, alojamentos, câmeras, turmas, quadro de servidores, postos, viaturas e itens de material carga; mudar a fase de uma unidade; publicar versão de pesos aprovada | Ver fichas, registros, passagens e a relação de socioeducandos |

Cada usuário tem um perfil. Agente, coordenador, equipe técnica e direção ficam ligados a uma unidade e só veem dados dela. Nome de adolescente só aparece para agente, coordenador e direção da própria unidade (seção 4.2).

## 3. Cadastros

- **Unidade:** nome, município (para o cabeçalho da passagem), tipo (internação, internação provisória, semiliberdade), capacidade, ativa, fase do piloto (1, 2 ou 3) escala do plantão: duração em horas (de 1 a 48) e nome livre do regime (por exemplo, 24x72), que serve só para exibição; tamanho da página do Livro de Ocorrências da unidade, em centímetros (largura e altura), para a impressão caber nele (seção 4.8); e se a impressão inclui a relação nominal por alojamento (padrão: não). Cada mudança de fase guarda data, autor e o número do processo SEI que a autorizou.
- **Ala:** unidade, nome, capacidade.
- **Alojamento:** ala, identificação, capacidade.
- **Câmera:** unidade, código, local que cobre (ala ou área), ativa.
- **Ponto cego:** unidade, descrição do local.
- **Usuário:** nome, identificação funcional, cargo, perfil, unidade, ativo.
- **Turma:** unidade, nome (por exemplo, Equipe A), ativa. É o "plantão" do Anexo III do POSS.
- **Quadro de servidores:** unidade, turma (ou "diarista", com horário de expediente), nome, identificação funcional, cargo, ativo. Pode ser o próprio cadastro de usuários, com a opção de servidor sem acesso ao sistema.
- **Posto de serviço:** unidade, nome (por exemplo, portaria, ala A, pátio, ronda), ativo.
- **Viatura:** unidade, identificação (prefixo ou placa), ativa.
- **Item de material carga:** unidade, nome, quantidade de referência, ativo. Lista inicial, do POP: radiocomunicadores, baterias reserva, carregadores, detectores de metal, algemas, chaves de algema, lanternas, cadeados, luminárias de emergência, gerador de energia, extintores de incêndio, mangueiras e chaves da unidade. As viaturas entram pelo cadastro próprio.

Unidade, câmera, usuário, turma, servidor, posto, viatura e item de material nunca se apagam: são desativados. Ala, alojamento e ponto cego só podem ser apagados enquanto nada estiver ligado a eles.

## 4. Plantão e passagem padronizada (fase 1)

Base: POSS, arts. 16, 25 a 29 e Anexo III; POP do DEGASE, item "Passagem de Plantão".

Princípio: cada fato é registrado uma vez só, na hora em que acontece, por quem o executou. A passagem se monta sozinha a partir desses registros. O coordenador confere, completa o que falta e assina. O Livro de Ocorrências continua sendo o documento oficial: a versão para impressão da passagem (seção 4.8) vai para o Livro e recebe as assinaturas em papel, até o DEGASE decidir outra coisa.

### 4.1 Plantão

- Os plantões de uma unidade formam uma corrente. Só o primeiro é aberto pela tela "Abrir plantão". Daí em diante, cada plantão começa pelo recebo do anterior (seção 4.6). A unidade tem sempre um único plantão aberto: o último da corrente.
- Cada plantão guarda: unidade; turma; coordenador e o cargo dele no dia; data e hora de assunção, do servidor, sem edição; a escala da unidade no dia; efetivo de agentes previsto e presente.
- O efetivo previsto vem preenchido com o número de servidores ativos da turma. O presente é informado por quem assume. Se o presente for diferente do número de servidores do tópico 4, a página do plantão aponta a diferença.
- A hora prevista da passagem é a hora de assunção mais a duração da escala, em horas. O nome do regime nunca entra na conta.
- Ao assumir, o coordenador marca "li o Livro de Ocorrências e a passagem anterior" (POSS, art. 16, I). Sem a marcação, o plantão não abre. O sistema guarda a hora.
- Inconsistência encontrada (POSS, art. 16, II): o coordenador registra, e a direção da unidade recebe um aviso até alguém dela clicar em "Estou ciente".

### 4.2 Relação de socioeducandos da unidade

O Anexo III identifica o socioeducando nos tópicos 9, 11 e 14, e o art. 16, XVI, do POSS manda o coordenador controlar todo dia as trocas de alojamento. Para o plantão não escrever nomes à mão, o sistema mantém a relação de quem está na unidade.

- **Campos:** nome completo; nome social (opcional; quando preenchido, aparece no lugar do nome em todas as telas e na impressão); alojamento atual; situação (na unidade ou fora dela, com o motivo: hospital, audiência ou outro); data e hora de entrada na unidade; data e hora de desligamento.
- **Nunca entram:** data de nascimento, documentos pessoais, número de processo, ato infracional, medida, grupo, facção, saúde, família ou foto.
- **Quem vê:** agente, coordenador e direção da própria unidade. Os outros perfis veem só quantidades.
- **Quem altera:** ninguém edita a relação diretamente. Ela muda só pelas movimentações da seção 4.3. A direção pode corrigir um nome, com motivo, e o nome anterior fica guardado.
- **Organização:** a relação aparece separada por ala e, dentro de cada ala, por alojamento, com o total de cada alojamento, de cada ala e da unidade. Quem está fora da unidade aparece no fim, com o alojamento de origem e o motivo.
- **Desligado:** sai da relação ativa e fica arquivado. Nada se apaga.
- **Sem ligação com as fichas:** nenhuma tabela, campo ou tela liga um nome a um código de ficha (seção 7). Nenhuma tela, impressão ou exportação mostra nome e código juntos.
- **Nome só por seleção:** em campo de texto livre nunca se escreve nome. Para identificar um adolescente, o usuário escolhe da relação. Assim o nome fica num lugar só e pode ser anonimizado quando vencer o prazo de guarda (seção 12).
- **Desenvolvimento:** só nomes inventados, no formato "Adolescente Fictício 01". A carga real vem do SIIAD, feita pela TI no servidor oficial, depois da autorização formal (seção 15).

### 4.3 Movimentações

Registradas na hora pelo agente ou pelo coordenador do plantão aberto da unidade. Cada movimentação guarda quem registrou, a data e a hora do servidor e atualiza a relação no mesmo instante. Movimentação errada não se apaga: o coordenador a anula com motivo, e a anulação desfaz o efeito na relação.

| Movimentação | Campos (Anexo III) | Tópico |
| --- | --- | --- |
| Troca de alojamento | Socioeducando, alojamento anterior (automático), alojamento atual e motivo. O motivo não aceita a palavra "isolamento", porque o POSS proíbe esse termo na troca cautelar | 9 |
| Saída externa | Socioeducandos, local (hospital, audiência ou outro), viatura, condutor, agentes da escolta e hora de saída | 11 |
| Retorno | Hora de retorno, completando a saída | 11 |
| Recebimento | Hora, socioeducando (cadastrado aqui, com nome e nome social), origem, tipo e número do documento de encaminhamento, viatura, condutor, agente da escolta, pertences conferidos e confere assinado (sim ou não) e alojamento designado | 14.1 |
| Desligamento | Hora, socioeducando, destino, tipo e número do documento, viatura, condutor, agente da escolta, pertences entregues e confere assinado (sim ou não) | 14.2 |

- Condutor, escolta e equipe são escolhidos do quadro de servidores; viatura, do cadastro de viaturas.
- Quem sai e não volta até a passagem aparece como "fora da unidade" nos tópicos 2, 11 e 12.

### 4.4 Os tópicos da passagem

A passagem segue os 17 tópicos do Anexo III, na ordem, mais o tópico 18, criado com base no art. 26 do POSS.

| Tópico | O que contém | De onde vem |
| --- | --- | --- |
| 1. Cabeçalho | Unidade, município e data | Automático |
| 2. Assunção de plantão | Coordenador (nome, cargo e identificação funcional), turma, hora de assunção e efetivo de adolescentes, na unidade e fora dela | Recebo e relação; o coordenador confere |
| 3. Confere matinal | Por ala e, dentro dela, por alojamento: quantidade de cada alojamento, total da ala e total da unidade | Relação (esperado); o coordenador informa o contado (seção 4.5) |
| 4. Equipe de serviço | 4.1 plantão, com nome, identificação e escala, inclusive diaristas com horário; 4.2 RAS; 4.3 equipe administrativa (RH, SETEC, equipe técnica, saúde, educação física e outros), por função e nome | Último plantão da mesma turma ou, se não houver, o quadro da turma; o coordenador ajusta |
| 5. Identificação | Agentes sem identificação e o motivo | Vem como "todos com identificação"; um toque confirma |
| 6. Uniforme | Agentes sem uniforme e o motivo | Vem como "todos com uniforme"; um toque confirma |
| 7. Alteração de plantão | Folga, dispensa, falta, atraso (com hora de chegada), permuta (com quem), férias e licença, por servidor | Vem como "sem alteração"; o coordenador inclui o que houver |
| 8. Escala de postos | Posto, servidor e horário, no diurno e no noturno, com os dois grupos de revezamento noturno (22h às 2h e 2h às 6h) | Último plantão da mesma turma; o coordenador ajusta |
| 9. Troca de alojamento | Socioeducando, ala e alojamento anteriores, ala e alojamento atuais e motivo | Movimentações (seção 4.3) |
| 10. Atividades internas | Uma por linha: tipo (atendimento médico, enfermagem, odontologia, escola, atendimento técnico, oficina, esporte, outra), horário, ala ou alojamento, quantidade e, quando precisar, os socioeducandos | Registradas na hora por agente ou coordenador |
| 11. Encaminhamentos e atividades externas | Viatura, condutor, escolta, socioeducandos, local, saída e retorno | Movimentações (seção 4.3) |
| 12. Confere noturno | Por ala e, dentro dela, por alojamento, com os totais, mais os que estão fora (hospital e outros) | Relação (esperado); o coordenador informa o contado (seção 4.5) |
| 13. Revista | Horário, alojamentos revistados e resultado ("nada encontrado" ou o material encontrado, descrito sem nomes) | Registrada na hora por agente ou coordenador |
| 14. Recebimento e desligamento | Os campos da seção 4.3 | Movimentações (seção 4.3) |
| 15. Material carga | Item, quantidade, funcionamento e danos | Passagem anterior; conferido item por item (seção 4.5) |
| 16. Ocorrências diversas | 16.1 disciplinares e 16.2 policiais: lista automática dos registros centrais do plantão (seção 5). Para cada registro, o coordenador pode indicar os socioeducandos envolvidos, pela relação; essa indicação fica só na passagem, nunca no registro central. Ocorrência sem registro central, com justificativa. "Relatos do plantão": cada agente ou coordenador escreve o seu (seção 4.10) | Registros centrais e relatos; o coordenador completa |
| 17. Passagem de plantão | Conferência conjunta, pendências e orientações da coordenação, passo e recebo (seções 4.5 e 4.6) | O texto formal é montado sozinho |
| 18. Clima da ala | Fase 1: texto curto por ala, até 500 caracteres, sem nomes. Desde a fase 2: o checklist da seção 6 | Coordenador ou agente |

Regras:

- Permuta: o sistema conta as permutas de cada servidor no mês e avisa a partir da 4ª, porque o POSS permite até 3 por mês, com assinatura do coordenador.
- Atraso: a tela lembra que o atraso é comunicado na hora e que o servidor do plantão anterior fica no posto até ser substituído (POP).
- Tópicos 9, 10, 11, 13, 14 e 16 sem nenhum registro mostram "Nada a registrar neste plantão".
- Ala e alojamento: em toda tela e na impressão, o que é contado ou listado por lugar (relação, conferes, conferência, trocas, revistas e clima da ala) aparece separado por ala e, dentro de cada ala, por alojamento, na ordem do cadastro.

### 4.5 Conferência conjunta

O POP manda que a passagem seja presencial e que a equipe que sai e a que chega confiram juntas os adolescentes e o material. A equipe que sai só deixa o serviço depois da conferência concluída.

- **Adolescentes:** separado por ala e, dentro de cada ala, por alojamento, o sistema mostra quantos a relação espera, e o coordenador informa quantos contou. Quando bate, basta um toque por ala.
- **Diferença na contagem:** o passo fica travado até o coordenador explicar a diferença. A direção recebe um aviso na hora, porque pode ser evasão ou erro de registro. Vale também para os conferes matinal e noturno (tópicos 3 e 12).
- **Integridade física:** conferida, sim ou não. Se houver adolescente com lesão ou queixa, o coordenador o escolhe da relação e escreve a observação, sem nomes no texto.
- **Material:** item por item, a quantidade e o estado vêm da passagem anterior. O coordenador confirma ou informa a diferença. Diferença vira alerta ao coordenador na hora (POP: a falta de material é comunicada imediatamente).
- O passo só é liberado com as duas conferências concluídas e as diferenças explicadas. Antes disso, a página do plantão mostra o que falta.
- A tela lembra: "A equipe que encerra o plantão só deixa o serviço depois de concluída toda a conferência (POP)."

### 4.6 Passo, recebo e adendos (tópico 17)

- **Passo:** só o coordenador do plantão faz. Ele digita a senha de novo, como uma assinatura. Daí em diante, a passagem fica bloqueada. Antes do passo, cada vez que ele salva um tópico, o sistema guarda uma versão nova e mantém as anteriores.
- **Recebo:** qualquer coordenador da unidade faz, na mesma tela em que assume o próprio plantão. Ele lê a passagem, informa o efetivo de agentes, marca "li o Livro de Ocorrências e a passagem anterior", marca "conferi, junto com quem passa, os adolescentes e o material" e digita a senha. O plantão anterior fecha e o novo abre no mesmo instante. A hora da passagem é a hora do recebo.
- **Recebo com ressalva:** campo opcional. Se quem chega encontrar diferença, escreve ali, e a direção recebe aviso.
- **Dobra:** o mesmo coordenador pode passar e receber, mas só depois do passo.
- **Passo esquecido:** outro coordenador recebe mesmo assim, escrevendo o motivo, e a direção recebe aviso. Depois, quem saiu pode registrar, uma vez só, o passo atrasado, que entra como adendo marcado "Passo atrasado".
- **Senha:** a senha digitada no passo, no recebo e no passo atrasado conta para o bloqueio da entrada (seção 12). A senha nunca fica guardada.
- **Adendos:** depois do bloqueio, só quem passou e quem recebeu escrevem adendo, com autor, data e hora.
- **Texto formal:** o sistema monta a frase do Anexo III: "Eu, (nome), (cargo), identificação (número), passo o plantão às (hora) para (nome), (cargo), identificação (número), do plantão (turma), ao término contendo (quantidade) adolescentes." Em seguida vêm "PASSO" e "RECEBO", com espaço para as assinaturas em papel.
- O sistema guarda só a confirmação digital. As telas do passo e do recebo e a impressão dizem que a assinatura em papel no Livro continua.

### 4.7 Pré-preenchimento: o plantão só confere

Nada que já está no sistema é digitado de novo.

| Tópico | De onde vem |
| --- | --- |
| 1 | Cadastro da unidade |
| 2 | Recebo e relação |
| 3 e 12 | Relação (esperado); o contado é do coordenador |
| 4 e 8 | Último plantão da mesma turma ou quadro da turma |
| 5, 6 e 7 | "Sem alteração", confirmado com um toque |
| 9, 11 e 14 | Movimentações |
| 10 e 13 | Registros feitos na hora |
| 15 | Passagem anterior |
| 16 | Registros centrais de intercorrência e relatos do plantão (seção 4.10) |
| 17 | Conferências e texto formal montado sozinho |

- O efetivo de adolescentes e os conferes já não dependem do plantão anterior: vêm da relação, que está sempre atualizada.
- As pendências e orientações da coordenação aparecem no alto da página do plantão seguinte.
- Antes de liberar o passo, o sistema mostra a lista do que ainda falta.

### 4.8 Versão para impressão, para colar no Livro

A passagem é impressa para ser colada no Livro de Ocorrências e assinada ali.

- **Tamanho:** a folha cabe na página do Livro da unidade (seção 3). O sistema imprime em papel A4, com uma linha tracejada de corte no tamanho da página do Livro menos 1 cm de cada lado. Nada passa da linha. Sem o tamanho cadastrado, vale A4 com margens de 2 cm.
- **Cada folha:** unidade, data, número do plantão e "Folha X de Y" no alto, para as folhas não se misturarem; na borda, a frase "Rubrique cruzando a borda desta folha e a página do Livro".
- **Ordem:** todos os tópicos na ordem do Anexo III. Os tópicos 3, 12 e a conferência saem como uma tabela por ala, com uma linha por alojamento e o total da ala embaixo. O tópico 18 e os relatos do plantão saem antes do bloco de assinaturas.
- **Espaço para escrever à mão:** antes das assinaturas, um quadro pautado "Anotações do plantão, à mão", com meia página. O tamanho do quadro pode ser aumentado para uma página inteira na hora de imprimir. O que for escrito ali fica só no papel.
- **Assinaturas:** na última folha, o texto formal do tópico 17 e as linhas "PASSO" e "RECEBO", com nome, cargo e identificação já impressos e espaço para assinar.
- **Quando imprimir:** a versão para colar sai depois do recebo, com a hora e o nome de quem recebeu. Antes disso, a impressão sai marcada em todas as folhas: "Versão provisória: não colar no Livro".
- **Legível em qualquer impressora:** letra de no mínimo 10 pontos, preto e branco, sem fundo colorido.
- **Nomes:** nome de adolescente só nos tópicos 9, 10, 11, 14 e 16 e na conferência, como no Livro. A relação nominal por alojamento só sai se a unidade tiver escolhido isso no cadastro (seção 3).
- **Rodapé:** "Gerado pelo sistema Profetas do Plantão. A assinatura no Livro de Ocorrências continua obrigatória."
- Cada impressão vai para a auditoria (quem, quando, qual plantão e se foi provisória), sem o conteúdo.

### 4.9 Textos livres

- Todo campo de texto livre mostra o aviso "Não escreva nome, apelido ou dado de adolescente."
- Limites: inconsistência, ressalva, motivo de receber sem o passo e observações, até 1.000 caracteres; pendências e orientações, adendo e cada relato do plantão, até 2.000; clima da ala, até 500.

### 4.10 Relatos do plantão

Espaço para cada agente e coordenador escrever sobre o plantão, sem depender do coordenador.

- Qualquer agente ou coordenador do plantão aberto da unidade escreve quantos relatos quiser, até o passo.
- Cada relato guarda autor, data e hora do servidor e, se o autor quiser, a ala e o alojamento a que se refere e os socioeducandos envolvidos, escolhidos da relação.
- O texto mostra o aviso da seção 4.9: o nome entra só pela seleção, nunca escrito.
- Ninguém edita nem apaga o relato de outra pessoa. O autor corrige o seu escrevendo um relato novo, que aponta o anterior.
- Os relatos entram no tópico 16, em ordem de hora, com o nome e a função de quem escreveu, na tela e na impressão.
- Depois do passo, só adendo, como no resto da passagem.

## 5. Registro central de intercorrências (fase 1)

### 5.1 Fluxo

1. **Aberto:** o operador da central abre o registro, ou o coordenador, se a central estiver indisponível. Origem: "aviso da unidade" ou "visto pela câmera".
2. **Classificado:** o coordenador de plantão da unidade define tipo e gravidade.
3. **Confirmado:** o coordenador confirma e informa a referência no Livro de Ocorrências. Depois disso, só adendos.

### 5.2 Campos

- Número: ano e sequência (exemplo: 2027-000123).
- Hora de abertura: automática, do servidor, sem edição.
- Unidade, ala e local (texto curto, por exemplo "refeitório").
- Tipo: tumulto, motim, rebelião, agressão entre adolescentes, agressão a servidor, tentativa de evasão, evasão, autolesão, dano ao patrimônio, incêndio, outro.
- Natureza: disciplinar ou policial, que define onde o registro entra no tópico 16 da passagem.
- Gravidade, conforme a classificação de crises usada pelo DEGASE:
  - simples: dentro da capacidade de resposta do coordenador de plantão;
  - complexo: exige outros setores da unidade ou a direção;
  - crítico: supera a capacidade da unidade e exige o GAR ou forças externas.
- Número de internos envolvidos. Os códigos dos envolvidos só podem ser incluídos pela equipe técnica, por adendo, porque é ela quem tem a tabela de códigos. O registro central nunca guarda nomes: quem foi envolvido, pelo nome, fica só no tópico 16 da passagem (seção 4.4), que a central e a COOSINT não veem.
- Número de servidores envolvidos.
- Feridos (sim ou não) e encaminhamento.
- Danos ao patrimônio: descrição curta.
- Uso da força: nenhum, presença preventiva, presença ostensiva, controle de contato, controle físico ou instrumento de menor potencial ofensivo. Descrição e se houve verbalização.
- Câmeras que cobrem o local (lista da unidade) e trecho de vídeo a preservar (padrão: de 10 minutos antes a 20 minutos depois da abertura), com situação "pedido" ou "preservado". O vídeo fica no sistema de câmeras; aqui, só a referência.
- Ponto cego: sim ou não.
- Separação protetiva: sim ou não. Se sim, o sistema cria as comunicações obrigatórias, com prazo: imediata à coordenação de segurança e inteligência e à coordenação de medidas socioeducativas; e, em até 24 horas, ao Juízo, ao Ministério Público e à defesa (Lei 12.594/2012, art. 48, § 2º). Cada comunicação guarda data, hora, responsável, meio e número do processo SEI.
- GAR acionado e Gabinete de Gestão de Crise acionado: sim ou não.
- Quem abriu, classificou e confirmou, com horas.
- Referência no Livro de Ocorrências.
- Adendos: lista que só cresce, com autor, data, hora e texto.

### 5.3 Regras

- Nenhum registro pode ser apagado.
- Neste sistema, **ocorrência grave** é um registro confirmado de gravidade complexo ou crítico.
- Registro crítico aparece em destaque imediato no painel da direção, da COOSINT e da central.
- Prazo de comunicação que vence em menos de 2 horas aparece em alerta; prazo vencido aparece em vermelho.
- O registro entra automaticamente no tópico 16 da passagem do plantão em que foi aberto.

## 6. Sinais, checklist e índice (fase 2)

### 6.1 Sinais

Cada sinal tem código, texto, tipo, fonte, peso (1 a 3), se é automático e se está ativo. Os pesos têm versões: cada recalibração cria uma versão nova, e cada checklist guarda a versão usada.

| Código | Sinal | Tipo | Fonte | Peso |
| --- | --- | --- | --- | --- |
| S01 | Recusa coletiva de refeição ou de atividade | Grupo | Checklist | 3 |
| S02 | Silêncio fora do comum ou agitação no alojamento | Grupo | Checklist | 2 |
| S03 | Agrupamentos diferentes do habitual nos espaços | Grupo | Checklist | 2 |
| S04 | Pedidos de troca de alojamento ou de proteção | Grupo | Checklist | 3 |
| S05 | Sumiço de objetos (talheres, lençóis, material de oficina) | Grupo | Checklist | 3 |
| S06 | Bilhetes, recados, pichações ou gestos entre alas | Grupo | Checklist | 2 |
| S07 | Discussões com servidores ou entre adolescentes no plantão | Grupo | Checklist | 2 |
| S08 | Demora ou recusa para recolher | Grupo | Checklist | 2 |
| S09 | Demandas acumuladas sem resposta (técnica, saúde, jurídica, família) | Unidade | Checklist | 2 |
| S10 | Lotação acima da capacidade da ala | Unidade | Central de Vagas | 2 |
| S11 | Efetivo presente abaixo do previsto no plantão | Unidade | Plantão | 2 |
| S12 | Calor intenso (máxima acima de 32 °C) | Unidade | INMET | 1 |
| S13 | Visita cancelada, suspensa ou reduzida | Unidade | Checklist | 2 |
| S14 | Escola, oficina, esporte ou pátio suspensos | Unidade | Checklist | 2 |
| S15 | Entrada ou transferência de adolescentes na ala nos últimos 3 dias | Unidade | Fichas | 2 |
| S16 | Falta de água ou luz, ou atraso de refeição | Unidade | Checklist | 1 |
| S17 | Mudança de regra ou rotina sem explicação ao grupo | Unidade | Checklist | 2 |
| S18 | Data sensível (Dia das Mães, festas de fim de ano, decisão judicial aguardada) | Contexto | Calendário | 1 |
| S19 | Acontecimento externo com repercussão na unidade (conflito em comunidade, morte de pessoa próxima) | Contexto | Checklist | 2 |
| S20 | Ocorrência grave na mesma ala nos últimos 7 dias | Histórico | Registro central | 3 |
| S21 | Rivais declarados ou rixa registrada entre internos da mesma ala | Composição | Fichas | 3 |
| S22 | Chegada à ala, nos últimos 3 dias, de interno com ocorrência grave nos últimos 180 dias | Composição | Fichas | 2 |
| S23 | Um terço ou mais da ala com ocorrência grave nos últimos 180 dias | Composição | Fichas | 2 |

A soma dos pesos é 48.

Sinais automáticos:

- S20 liga quando há ocorrência grave confirmada na mesma ala nos últimos 7 dias.
- S11 liga quando o efetivo presente do plantão é menor que o previsto.
- S10, S12 e S15: marcação manual na fase 2; automáticos na fase 3, pelas integrações e pelas fichas.
- S21, S22 e S23: calculados pelas fichas, na fase 3 (seção 7). Na fase 2, ficam desligados e fora da tela.

### 6.2 Checklist "Clima da ala"

- Preenchido por ala, ao menos uma vez por plantão, no fim. Pode haver preenchimento extra durante o plantão.
- O usuário marca os sinais manuais; os automáticos aparecem marcados ou não, sem edição.
- Campos: ação tomada (nenhuma, escuta coletiva, equipe técnica acionada, círculo ou mediação restaurativa, reforço de efetivo, movimentação adiada, outra) e observação curta, com o aviso de não escrever nomes.
- O checklist guarda os sinais presentes, a versão de pesos, o índice, a faixa e se o gatilho disparou.

### 6.3 Cálculo

- Índice = soma dos pesos dos sinais presentes ÷ 48 × 100 (48 é a soma dos pesos dos 23 sinais, fixa em todas as fases, para que os índices das fases 2 e 3 sejam comparáveis). Na fase 2, S21, S22 e S23 ficam fora do checklist, então o índice máximo é 85 (41 ÷ 48), arredondado para o inteiro mais próximo, com meio ponto sempre para cima (12,5 vira 13). Atenção: a função `round` do Python arredonda 12,5 para 12; não use.
- Faixas: verde de 0 a 24, amarela de 25 a 49, vermelha de 50 a 100.
- Gatilho: dois ou mais sinais de peso 3 presentes levam a ala à faixa vermelha, qualquer que seja o índice.
- Na fase 2, índice e faixa aparecem só para a direção da unidade e a COOSINT. Na fase 3, aparecem também para o plantão, com o protocolo da seção 8.
- O cálculo fica numa função pura, testada com os casos da seção 14.

## 7. Fichas por código e composição da ala (fase 3)

### 7.1 Código

- 4 caracteres aleatórios, com letras de A a Z sem O e I, e números de 2 a 9.
- Gerado pelo sistema, único e sem relação com nome, processo ou prontuário.
- A ficha não guarda nome e não tem nenhuma ligação com a relação de socioeducandos (seção 4.2). A tabela que liga código e nome fica com a equipe técnica, fora do sistema.
- Se o adolescente for transferido para outra unidade, a ficha é arquivada; na nova unidade, ele recebe código novo.

### 7.2 Ficha

- Unidade, ala atual, data de entrada na unidade e data de entrada na ala atual.
- Faixa etária: 12 a 13, 14 a 15, 16 a 17 ou 18 a 21 anos.
- Gravidade do ato: com ou sem violência ou grave ameaça à pessoa (ECA, art. 122, I). Junto com a faixa etária, serve à separação que o ECA, art. 123, exige.
- Grupo declarado, codificado como G1, G2, G3 ou "nenhum ou não informado", usado só para separação. A correspondência entre esses códigos e os grupos reais fica fora do sistema, com a direção.
- Rixas registradas: lista de outros códigos da mesma unidade.
- Adolescente ameaçado: sim ou não.
- Fatores de proteção: escola, oficina, esporte, visita familiar regular, atendimento técnico em dia.
- Envolvimento em ocorrências: calculado, nunca digitado. Conta as ocorrências graves da mesma unidade, nos últimos 180 dias, em que a equipe técnica incluiu o código.
- Validade de 6 meses: ficha não revista aparece como pendente para a equipe técnica.
- Desligamento ou transferência: a ficha é arquivada, nunca apagada.
- Movimentação entre alas: registrada pela equipe técnica; atualiza a ala atual e a data de entrada na ala.

### 7.3 Composição automática da ala

Considerando os internos com ficha ativa na ala:

- S21 liga se há grupos codificados diferentes entre eles ou rixa registrada entre dois deles.
- S22 liga se algum entrou na ala há 3 dias ou menos e tem ocorrência grave nos últimos 180 dias.
- S23 liga se um terço ou mais deles tem ocorrência grave nos últimos 180 dias.
- S15 liga se algum entrou na ala há 3 dias ou menos.

### 7.4 Quem vê

- Equipe técnica e direção da unidade veem as fichas.
- O plantão vê só se S15, S21, S22 e S23 estão ligados, nunca a ficha nem os códigos que ligaram o sinal.
- Toda consulta a ficha gera registro de auditoria.

## 8. Protocolo por faixa (fase 3)

| Faixa | Ações sugeridas | Quem aciona |
| --- | --- | --- |
| Verde | Rotina normal; o checklist segue a cada plantão | Agente do plantão |
| Amarela | Presença preventiva e escuta coletiva; círculo ou mediação com a Justiça Restaurativa; equipe técnica para demandas pendentes; checar visita, refeição e atividades | Coordenador de plantão |
| Vermelha | Presença ostensiva e verbalização; avisar direção e COOSINT; pedir à DIMON reforço das câmeras na ala; reforço de efetivo nos horários críticos; adiar movimentações não essenciais na ala | Coordenador de plantão e direção |

- A tela de resultado mostra sempre: "O alerta não autoriza uso da força por antecipação."
- Os textos do protocolo são configuráveis pelo administrador.

## 9. Painéis e relatórios

O que cada painel mostra depende do perfil (seção 2) e da fase da unidade (seção 1).

- **Painel da unidade:** alas com índice atual e cor da faixa, registros abertos ou aguardando confirmação, prazos de comunicação, passagens não confirmadas, avisos à espera da ciência da direção (inconsistência, ressalva, recebo sem o passo, diferença de contagem ou de material) e fichas vencidas.
- **Painel geral (COOSINT e central):** todas as unidades e os registros abertos, com atualização a cada 15 segundos e os críticos em destaque.
- **Relatório mensal (desde a fase 1):** ocorrências por unidade, ala, tipo, gravidade e faixa de 2 horas; uso da força por nível; ocorrências em ponto cego; exportação CSV agregada, sem códigos.
- **Mapa de calor (desde a fase 2):** alas por dia nos últimos 28 dias, com cor pelo maior índice do dia e marca nos dias com ocorrência grave. Tocar num dia mostra o detalhe.

## 10. Métricas do piloto

Adesão, registro em tempo real e uso da força valem desde a fase 1. As demais valem desde a fase 2.

- **Adesão:** % de plantões com passagem completa e confirmada.
- **Registro em tempo real:** % das ocorrências do tópico 16 que têm registro central com câmera e trecho de vídeo informados, ou ponto cego marcado.
- **Antecipação:** % das ocorrências graves com índice 25 ou mais na mesma ala nas 48 horas anteriores, no período escolhido.
- **Alertas sem ocorrência:** % de checklists na faixa vermelha sem ocorrência grave na ala nas 48 horas seguintes, separando os que tiveram ação registrada.
- **Uso da força:** contagem mensal por nível.
- **Tempo de passagem:** minutos entre o início da conferência conjunta e o "recebo", medidos pelo sistema. Serve para comparar com o papel na fase 1.
- **Acerto retroativo (fase 2):** importação de CSV com a codificação manual das passagens antigas, com as colunas data, ala, sinais presentes (códigos separados por ponto e vírgula) e "ocorrência grave nas 48 horas seguintes" (sim ou não). O sistema calcula o índice de cada linha e a % de ocorrências antecipadas. Arquivo com cabeçalho que contenha "nome" é recusado, com explicação. Em desenvolvimento, só se usa um CSV de exemplo fictício; o CSV real só é importado no servidor do DEGASE.

## 11. Integrações (fictícias nesta versão)

Cada integração é uma interface com implementação fictícia. A implementação real é trabalho da TI do DEGASE e deve ficar documentada em `docs/integracoes.md`.

- **Central de Vagas:** lotação atual por ala (sinal S10).
- **SIIAD:** duas interfaces separadas. Uma traz dados para a ficha (data de entrada, faixa etária, gravidade do ato), nunca nomes. A outra faz a carga inicial e a atualização da relação de socioeducandos (nome, nome social e alojamento). A implementação real não pode guardar o mesmo identificador do SIIAD na ficha e na relação, para não ligar código e nome.
- **Hórus (DIMON):** lista de câmeras e pedido de preservação de trecho de vídeo.
- **INMET:** temperatura máxima do dia na região da unidade (sinal S12).

## 12. Segurança, LGPD e auditoria

- Login com senha forte, bloqueio de 15 minutos depois de 5 tentativas erradas (o Administrador pode desbloquear antes), e sessão que expira após 30 minutos sem uso. A mensagem de erro é a mesma para identificação existente e inexistente.
- Autorização por perfil e por unidade em todas as telas e endpoints, com teste para cada regra da seção 2.
- Auditoria que só cresce: usuário, ação, objeto, data, hora e IP, sem conteúdo sensível, só com referências (por exemplo: "usuário X abriu a ficha nº 12"). Quem lê: o Administrador vê de todas as unidades; a direção, só da sua. Ninguém edita nem apaga.
- Nome de adolescente só na relação de socioeducandos (seção 4.2), visível só para agente, coordenador e direção da própria unidade. Nunca em fichas, checklist, índice, registro central de intercorrências, painéis, relatórios, exportações, auditoria ou logs. Aviso em todo texto livre (seção 4.9).
- Auditoria também das movimentações e das anulações (seção 4.3), das correções de nome e de cada impressão da passagem, sempre só com referências (por exemplo: "movimentação nº 45" ou "socioeducando nº 12"), nunca com o nome.
- Guarda: a TI define, pela tabela de temporalidade do DEGASE, quando o nome de quem foi desligado é anonimizado. O registro continua, e o nome vira "Socioeducando nº (número)".
- Segredos em variáveis de ambiente, com `.env.example` sem valores reais.
- O sistema não guarda vídeo, só a referência do trecho.
- O comando de dados fictícios só roda em desenvolvimento e se recusa a rodar em produção.
- Documentar para a TI: HTTPS obrigatório em produção, backups, e guarda e descarte conforme a tabela de temporalidade de documentos do DEGASE.
- `docs/lgpd.md`: o que o sistema guarda, para quê, por quanto tempo, quem acessa e com qual base legal. Inclui a relação de socioeducandos e um risco que fica mesmo com as regras acima: quem tiver acesso direto ao banco de dados poderia tentar cruzar nomes e códigos por datas e alas. Por isso o acesso direto ao banco fica só com a TI, e esse risco deve constar no relatório de impacto à proteção de dados pessoais (LGPD, art. 5º, XVII).

## 13. Dados fictícios

O comando de dados fictícios apaga os dados fictícios anteriores e cria tudo de novo. Os códigos são fixos, para os testes darem sempre o mesmo resultado. As datas são contadas para trás a partir do dia em que o comando roda.

### 13.1 Unidades, usuários e plantão

- **Unidade Piloto Fictícia** (internação, fase 3): alas A, B e C, com capacidade 8 cada, 2 alojamentos por ala, 2 câmeras por ala e 1 ponto cego (corredor de serviço).
- **Unidade Fictícia 2** (internação, fase 2): uma ala, sem fichas nem registros. Serve para testar que cada usuário vê só a sua unidade e que, na fase 2, o plantão não vê o índice.
- Um usuário de teste para cada perfil, ligado à Unidade Piloto quando o perfil exige, mais um agente, um coordenador de plantão e um usuário da direção da Unidade Fictícia 2. Senhas só de desenvolvimento.
- Plantão de hoje aberto na Unidade Piloto, com efetivo previsto 12 e presente 10.
- INMET fictício: máxima de 35 °C hoje. Central de Vagas fictícia: lotação de cada ala igual ao número de fichas ativas dela.
- Passagens confirmadas dos 3 plantões anteriores.
- Turmas A, B, C e D na Unidade Piloto, com os plantões fictícios distribuídos entre elas de forma coerente com a escala de 24 horas, e uma turma na Unidade Fictícia 2.
- Quadro de servidores: 12 servidores por turma, com nomes no formato "Servidor Fictício A01", mais 2 diaristas, e os coordenadores de teste nas suas turmas.
- Postos: portaria, ala A, ala B, ala C, pátio e ronda. Uma viatura fictícia.
- Material carga, com quantidade de referência: 6 radiocomunicadores, 6 baterias reserva, 3 carregadores, 2 detectores de metal, 4 algemas, 4 chaves de algema, 4 lanternas, 10 cadeados, 4 luminárias de emergência, 1 gerador, 6 extintores, 2 mangueiras e 30 chaves da unidade.
- Relação de socioeducandos da Unidade Piloto: 18 nomes de "Adolescente Fictício 01" a "Adolescente Fictício 18", hoje com 3 em A1, 3 em A2, 4 em B1, 3 em B2, 2 em C1 e 3 em C2, como o confere noturno do último plantão. Um deles tem nome social fictício, para testar a exibição. As movimentações dos plantões anteriores batem com isso: uma troca de alojamento da ala C para a B no plantão de 2 dias atrás e um recebimento em C2 no plantão de ontem.
- Relação da Unidade Fictícia 2: 3 adolescentes fictícios, para testar que uma unidade não vê os nomes da outra.
- Página do Livro da Unidade Piloto: 21 × 30 cm. A Unidade Fictícia 2 fica sem o tamanho cadastrado, para testar o padrão A4.
- Dois relatos de agentes em cada uma das 3 passagens anteriores, um deles com um socioeducando escolhido da relação.
- O comando não cria nenhuma ligação entre os nomes fictícios e os códigos das fichas.

### 13.2 Fichas (todas na Unidade Piloto)

| Ala | Códigos | Grupo | Detalhes |
| --- | --- | --- | --- |
| A | K7Q2, M3X9, R8D4, T5L4, W2N6, Z9P3 | G1 | Ninguém entrou na ala nos últimos 3 dias |
| B | B4H8, C6J3, D2F5, E8G3, F2V7, H5S2, J9T4 | G2 | B4H8 entrou na ala B há 2 dias, vindo da ala C |
| C | L3W6, N7Y8, P2C9, Q6E7, S4R5 | G1, menos Q6E7, que é G2 | Q6E7 entrou na ala há 1 dia; rixa registrada entre N7Y8 e Q6E7 |

A data de entrada na unidade de cada interno é anterior a todos os registros que citam o seu código.

### 13.3 Registros históricos (todos confirmados e graves)

| Quando | Ala | Códigos incluídos pela equipe técnica |
| --- | --- | --- |
| há 300 dias | B | J9T4 |
| há 70 dias | A | M3X9 |
| há 40 dias | C | B4H8 |
| há 25 dias | B | C6J3 |
| há 20 dias | C | S4R5 |
| há 16 dias | B | nenhum (ocorrência coletiva) |
| há 10 dias | B | nenhum (ocorrência coletiva) |

Os quatro últimos estão dentro dos 28 dias do mapa de calor. Nenhum caiu nos últimos 7 dias, então o S20 está desligado hoje em todas as alas.

### 13.4 Checklists históricos

- Um checklist por ala por dia, nos últimos 28 dias, gravado pronto pelo comando, com sinais variados.
- Nas 48 horas antes de cada uma das três ocorrências da ala B dentro dos 28 dias, a ala B teve ao menos um checklist com índice 25 ou mais.
- Nas 48 horas antes da ocorrência da ala C de 20 dias atrás, todos os checklists da ala C ficaram abaixo de 25.
- Um arquivo `exemplos/retroativo_ficticio.csv`, com 30 linhas inventadas, para testar a importação da seção 10.

## 14. Critérios de aceite

### Fase 1

- Passagem com os 18 tópicos, na ordem do Anexo III, pré-preenchida como manda a seção 4.7: num plantão sem novidade, o coordenador só confere, toca para confirmar e assina.
- Movimentações atualizam a relação na hora; anulação com motivo desfaz o efeito; recusa da palavra "isolamento" no motivo da troca de alojamento.
- Conferência conjunta: diferença entre o esperado pela relação e o contado trava o passo até ser explicada e avisa a direção; diferença de material gera alerta; o passo só sai com as duas conferências concluídas.
- Passo, recebo (com a marcação da conferência conjunta), recebo com ressalva, recebo sem o passo, passo atrasado, adendo e senha que conta para o bloqueio, como na seção 4.6.
- Texto formal do tópico 17 montado sozinho.
- Permuta: aviso a partir da 4ª no mês para o mesmo servidor.
- Versão para impressão como manda a seção 4.8: linha de corte no tamanho do Livro, "Folha X de Y", conferes em tabela por ala e alojamento, quadro para escrever à mão, assinaturas na última folha, marca de versão provisória antes do recebo e cada impressão na auditoria.
- Relatos do plantão: agente escreve, ninguém edita o relato de outro, e os relatos aparecem no tópico 16 em ordem de hora.
- Relação, conferes e conferência separados por ala e, dentro dela, por alojamento, com os totais de cada alojamento, de cada ala e da unidade.
- Registro de intercorrência com o fluxo aberto, classificado e confirmado; nada pode ser apagado; adendos; auditoria; prazos de comunicação; entrada automática no tópico 16.
- Painel geral atualizando sozinho, com críticos em destaque.
- Plantão com 3 registros de intercorrência, uma troca de alojamento e nenhum outro dado novo: a passagem abre com os tópicos 9 e 16 preenchidos, os tópicos 1 a 8, 12 e 15 pré-preenchidos, e o coordenador só confere e confirma.
- Testes de permissão para todos os perfis, inclusive: o coordenador da Unidade Fictícia 2 não vê nada da Unidade Piloto; central, COOSINT, Estatística e DINT, equipe técnica e Administrador não veem nenhum nome de adolescente.
- Teste que percorre telas, impressões, exportações, auditoria e logs e confirma que nenhum deles mostra nome de adolescente e código de ficha juntos.

### Fase 2

Casos de teste da função de cálculo:

| Sinais presentes | Soma | Índice | Faixa |
| --- | --- | --- | --- |
| Nenhum | 0 | 0 | Verde |
| S12 | 1 | 2 | Verde |
| S02, S03 e S06 | 6 | 13 (12,5 arredondado para cima) | Verde |
| S02, S03, S06, S07, S08 e S09 | 12 | 25 | Amarela |
| S01, S02, S07, S09, S11, S12, S13, S15 e S17 | 18 | 38 | Amarela |
| Os mesmos 9, mais S22 | 20 | 42 | Amarela |
| Os mesmos 9, mais S21 | 21 | 44 | Vermelha, pelo gatilho (S01 e S21 têm peso 3) |

- Checklist com os sinais da fase 2 e versões de pesos.
- Índice escondido do agente e do coordenador enquanto a unidade estiver na fase 2.
- Importação do CSV de exemplo, com recusa de arquivo que tenha coluna de nome.

### Fase 3

- Fichas por código com validade, rixas, grupos e movimentação.
- Composição com os dados da seção 13:
  - ala A: S15, S21, S22 e S23 desligados;
  - ala B: S15 e S22 ligados; S23 desligado, porque só 2 de 7 internos contam (a ocorrência de J9T4 tem 300 dias);
  - ala C: S15 e S21 ligados.
- Checklist novo em cada ala, marcando à mão S01, S02, S07, S09, S13 e S17, no plantão de hoje (S11 ligado) e com o INMET fictício (S12 ligado):
  - ala A: índice 33, amarela;
  - ala B: índice 42, amarela;
  - ala C: índice 44, vermelha pelo gatilho.
- Mapa de calor com as 4 ocorrências graves dos últimos 28 dias marcadas.
- Métrica de antecipação nos últimos 28 dias: 3 de 4 (75%).
- Exportação CSV agregada sem códigos.

## 15. Fora do escopo desta versão

- Conexão com dados reais, inclusive nomes: feita depois pela TI do DEGASE, no servidor oficial, com autorização formal (processo SEI, parecer da TI e do encarregado de dados).
- Substituir a assinatura em papel no Livro de Ocorrências por assinatura digital: depende de decisão do DEGASE.
- Nota, ranking ou pontuação individual de adolescente.
- Reconhecimento facial ou análise automática de vídeo.
- Mudança automática de pesos: o sistema pode sugerir uma versão nova, mas uma pessoa aprova.
