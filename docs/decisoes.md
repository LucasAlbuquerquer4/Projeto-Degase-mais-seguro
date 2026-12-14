# Decisões do projeto

Este arquivo complementa o `requisitos.md`. Ele guarda as respostas do dono do projeto a dúvidas sobre o `requisitos.md` e as escolhas feitas durante a construção que o `requisitos.md` não define. Cada item diz a seção a que se refere.

Se um item daqui contradisser o `requisitos.md`, vale o item daqui, que é mais recente. Para mudar uma decisão, fale com o dono do projeto e registre a mudança aqui.

Itens riscados e marcados "Substituído" não valem mais: ficam só como histórico. Nos itens registrados até 13/12/2026, "seção 4.2" quer dizer a passagem na versão 1 do `requisitos.md`. Na versão 2, a passagem está nas seções 4.4 a 4.9, e a 4.2 passou a ser a relação de socioeducandos.

## Respostas do dono do projeto

### Versão 2 do `requisitos.md`, recebida em 14/12/2026

- O dono do projeto reescreveu a passagem de plantão (seção 4) com o Anexo III do POSS e o item "Passagem de Plantão" do POP e criou a relação de socioeducandos (seção 4.2). No `CLAUDE.md`, a regra 2 passou a permitir o nome de adolescente só na relação, e a regra 4 passou a auditar também as movimentações, a correção de nome e a impressão da passagem.
- A versão 2 já incorpora as decisões deste arquivo até o passo 5. Os itens que ela mudou estão riscados abaixo, com a marca "Substituído em 14/12/2026" e a regra nova:
  - o efetivo de adolescentes e os conferes vêm da relação, e não mais do plantão anterior (seções 4.4 e 4.7);
  - o efetivo de agentes previsto vem do número de servidores ativos da turma (seção 4.1);
  - a conferência de adolescentes é separada por ala e, dentro de cada ala, por alojamento, com quantos a relação espera e quantos o coordenador contou, e não mais só pelo total (seção 4.5);
  - o passo só sai com as duas conferências, de adolescentes e de material, concluídas e com as diferenças explicadas (seção 4.5);
  - o material carga tem quantidade de referência, e as viaturas têm cadastro próprio (seções 3 e 4.4);
  - o pré-preenchimento, que o dono do projeto tinha chamado de seção 4.3, agora é a seção 4.7. A 4.3 passou a ser a das movimentações.
- Ainda em 14/12/2026, o dono do projeto completou a versão 2 no mesmo ramo. O cabeçalho do `requisitos.md` continua "Versão 2, de 13/12/2026". O que entrou:
  - a relação, os conferes, a conferência, as trocas, as revistas e o clima da ala aparecem separados por ala e, dentro de cada ala, por alojamento, na ordem do cadastro, com o total de cada alojamento, de cada ala e da unidade. Na conferência, quando bate, basta um toque por ala (seções 4.2, 4.4 e 4.5);
  - a impressão é feita para colar no Livro, com linha de corte, "Folha X de Y", quadro para escrever à mão, assinaturas na última folha e marca de versão provisória antes do recebo (seção 4.8);
  - o cadastro da unidade ganhou o tamanho da página do Livro, em centímetros, e a escolha de imprimir ou não a relação nominal por alojamento (seção 3);
  - o texto livre "Fatos relevantes do plantão" do tópico 16 deu lugar aos relatos do plantão: cada agente ou coordenador escreve o seu (seção 4.10);
  - nos dados fictícios, a página do Livro da Unidade Piloto tem 21 × 30 cm, e cada passagem anterior tem dois relatos de agentes (seção 13.1).

### Impressão da passagem para colar no Livro (seção 4.8), pedida em 14/12/2026

- A passagem impressa é colada no Livro de Ocorrências e assinada à mão por quem passa e por quem recebe. Por isso, a impressão precisa caber na folha do Livro e trazer os espaços de assinatura do tópico 17 (seção 4.6).
- ~~O tamanho da folha do Livro ainda vai ser confirmado. A versão 2 diz A4.~~ **Substituído em 14/12/2026** pela versão 2 completada (seções 3, 4.8 e 13.1): cada unidade cadastra o tamanho da página do seu Livro, em centímetros. O sistema imprime em papel A4, com uma linha de corte no tamanho da página menos 1 cm de cada lado. Sem o tamanho cadastrado, vale A4 com margens de 2 cm. Na Unidade Piloto, a página tem 21 × 30 cm.

### Plano depois da versão 2 e passo 6, aprovados em 14/12/2026

- O dono do projeto aprovou o plano em passos pequenos:
  - 6: cadastros novos;
  - 7: relação de socioeducandos;
  - 8: turma no plantão e tópicos 1 e 2 pela relação;
  - 9: impressão para colar no Livro;
  - 10: conferes e conferência pela relação;
  - 11 e 12: movimentações;
  - 13: relatos do plantão e clima da ala;
  - 14 a 17: tópicos 4 a 8, 10, 13 e 15;
  - 18 e 19: registro central, tópico 16 e painel geral;
  - 20: fechamento da fase 1.
- Quadro de servidores (seção 3): é o próprio cadastro de usuários, com a opção "Sem acesso ao sistema". Cada pessoa é cadastrada uma vez só. Quem está sem acesso não tem senha e não consegue entrar.
- Um coordenador de teste por turma (seção 13.1):
  - turma A: `coordenador2.piloto`, plantão de 3 dias atrás;
  - turma B: `coordenador3.piloto`, plantão de 2 dias atrás;
  - turma C: `coordenador4.piloto`, plantão de ontem;
  - turma D: `coordenador.piloto` e `agente.piloto`, plantão de hoje.

  O coordenador conta entre os 12 servidores da turma, e o efetivo previsto de hoje continua 12.

### Índice: dividir sempre por 48 (seção 6.3), decidido em 13/12/2026

O índice divide a soma dos pesos dos sinais presentes por 48, a soma dos pesos de todos os sinais da tabela 6.1, em qualquer fase.

- Motivo: assim o índice da fase 2 e o da fase 3 podem ser comparados, e os casos de teste da seção 14 já partem desse número.
- Consequência: na fase 2, o índice máximo é 85, porque S21, S22 e S23 ficam fora do checklist. A faixa vermelha (de 50 para cima) continua alcançável.

### Bloqueio da entrada (seção 12), decidido em 13/12/2026

- Depois de 5 senhas erradas seguidas, a entrada fica bloqueada por 15 minutos.
- A mensagem é a mesma para uma identificação que existe e para uma que não existe, para não dar pista a quem tenta adivinhar.

### Quem lê a auditoria (seção 12), decidido em 13/12/2026

- O Administrador (TI) vê a auditoria de todas as unidades.
- A direção da unidade vê só a da sua unidade.
- Ninguém edita nem apaga registros de auditoria.

### Tipo de escala do plantão (seção 4.1), decidido em 13/12/2026

- Cada unidade guarda a duração do plantão em horas (por exemplo, 24) e um nome livre para o regime (por exemplo, 24x72), que serve só para exibição.
- O sistema calcula a hora prevista da passagem pela duração em horas, nunca pelo nome do regime.

### Equipe técnica e o plantão (seções 2, 4 e 5.2), decidido em 13/12/2026

- A equipe técnica não vê o plantão nem a passagem.
- Ela vê os registros de intercorrência da sua unidade, porque é ela quem inclui, por adendo, os códigos dos internos envolvidos (seção 5.2). Esse acesso entra quando o registro de intercorrências (seção 5) for construído.

### "Recebo" junto com a abertura do plantão (seção 4.2, tópico 17), decidido em 13/12/2026

- O coordenador que chega faz o "recebo" na mesma tela em que abre o seu plantão. Ele lê a passagem, informa o efetivo de agentes, marca "li o Livro de Ocorrências e a passagem anterior", digita a senha e confirma uma vez só. O plantão anterior fecha e o novo abre no mesmo instante.
- A tela tem um campo opcional "Recebo com ressalva". Se quem chega encontrar uma diferença na conferência, escreve ali. A ressalva vira um aviso de inconsistência para a direção da unidade (POSS, art. 16, II).

### "Passo" esquecido (seção 4.2, tópico 17), decidido em 13/12/2026

- Se o coordenador que sai for embora sem o "passo", o coordenador que chega recebe mesmo assim, escrevendo o motivo. A direção da unidade recebe um aviso.
- Depois, o coordenador que saiu ainda pode registrar o "passo" como adendo. Esse adendo fica marcado como "atrasado".

### Confirmação com senha e assinatura no Livro (seção 4.2, tópico 17), decidido em 13/12/2026

- No "passo" e no "recebo", cada um confirma no próprio login e digita a senha de novo, como uma assinatura.
- A assinatura em papel no Livro de Ocorrências continua até o DEGASE decidir, porque o Anexo III do POSS prevê a assinatura de quem passa e de quem recebe. O sistema só guarda a confirmação digital. A tela do "passo", a do "recebo" e a versão para impressão dizem isso com clareza.

### Bloqueio da passagem no "passo" (seção 4.2), decidido em 13/12/2026

- O `requisitos.md` bloqueia a passagem depois do "recebo". Aqui o bloqueio começa já no "passo", para o texto não mudar depois de assinado. Depois do "passo", correção só por adendo, com autor, data e hora.
- Só quem passou e quem recebeu escrevem adendo.
- Antes do "passo", o coordenador do plantão pode corrigir a passagem. Cada vez que ele salva, o sistema guarda uma versão nova e mantém as anteriores: nada se perde.

### Passagem presencial e conferência conjunta (seção 4.2, conforme o Protocolo Operacional Padrão do DEGASE), decidido em 13/12/2026

- ~~Pré-preenchimento: o efetivo e o confere matinal vêm do plantão anterior. O coordenador só confere e corrige. O dono do projeto chamou esta regra de seção 4.3, mas o `requisitos.md` do projeto vai só até a seção 4.2.~~ **Substituído em 14/12/2026** pela versão 2 (seções 4.4 e 4.7): o efetivo de adolescentes e os conferes vêm da relação de socioeducandos, e o coordenador só confere. O pré-preenchimento agora é a seção 4.7; a 4.3 é a das movimentações.
- ~~Conferência de adolescentes: o número de adolescentes e "integridade física conferida" (sim ou não), com observação sem nomes.~~ **Substituído em 14/12/2026** pela versão 2 (seção 4.5): a conferência é por alojamento, com quantos a relação espera e quantos o coordenador contou. A diferença precisa ser explicada, trava o passo e avisa a direção na hora. Na integridade física, o adolescente com lesão ou queixa é escolhido da relação, e a observação continua sem nomes.
- Campo "Pendências e orientações da coordenação", para o plantão seguinte.
- ~~O "passo" só é liberado com a conferência de adolescentes concluída. No passo 6, a conferência de material passa a ser exigida também.~~ **Substituído em 14/12/2026** pela versão 2 (seção 4.5): o passo só é liberado com as duas conferências, de adolescentes e de material, concluídas e com as diferenças explicadas.

### Anotações para o passo 6 (seção 4.2), decididas em 13/12/2026

**Substituídas em 14/12/2026:** a versão 2 levou estas anotações para o `requisitos.md` e as ampliou: material carga nas seções 3, 4.4 e 4.5; tópicos 7 e 16 na seção 4.4; impressão na seção 4.8. Vale o `requisitos.md`. A lista de material mudou: as viaturas têm cadastro próprio, e cada item tem uma quantidade de referência. O texto livre "Fatos relevantes do plantão" do tópico 16 deu lugar aos relatos do plantão (seção 4.10).

- ~~Tópico 15 (material carga): lista fixa de itens, cadastrada pelo Administrador: rádios, baterias, carregadores, detectores de metal, algemas, chaves de algema, lanternas, cadeados, luminárias de emergência, viaturas, gerador, extintores, mangueiras e chaves da unidade. A quantidade e o estado de cada item vêm do plantão anterior. Diferença gera alerta ao coordenador.~~
- ~~Conferência de material: o "passo" só é liberado com ela concluída, além da conferência de adolescentes.~~
- ~~Tópico 7 (alteração de plantão): registrar também os atrasos, além das faltas e dos outros itens.~~
- ~~Tópico 16 (ocorrências): além da lista automática dos registros centrais, um texto livre "Fatos relevantes do plantão", com o aviso "Não escreva nome, apelido ou dado de adolescente."~~
- ~~Versão para impressão: deixar claro que a assinatura em papel no Livro de Ocorrências continua até o DEGASE decidir.~~

## Riscos aceitos

Riscos conhecidos que o dono do projeto decidiu aceitar, com o motivo. Cada um deve ser revisto se o motivo deixar de valer.

### Bloqueio da entrada de um colega (seção 12), aceito em 13/12/2026 para o piloto

- O risco: quem erra 5 senhas usando a identificação de um colega bloqueia a entrada desse colega por 15 minutos. Isso pode ser repetido e atrapalhar o plantão de alguém.
- Por que foi aceito: no piloto, a auditoria mostra de qual computador (endereço de rede, o IP) vieram as tentativas. O Administrador também pode desbloquear antes do prazo.
- Vale para o piloto. Antes de ampliar o uso do sistema, a decisão deve ser revista.

## Escolhas feitas durante a construção

### Passo 1: base do projeto

- Senha forte (seção 12): pelo menos 12 caracteres; não pode ser uma senha comum, ter só números ou parecer com a identificação funcional ou o nome do usuário.

### Passo 2: cadastros e perfis

- Há uma única tela de entrar para todos os perfis. A área de administração também usa essa tela.
- O número do processo SEI é obrigatório também ao cadastrar uma unidade nova, porque a fase inicial entra no histórico de fases (seção 3).
- Unidade, câmera e usuário nunca se apagam: são desativados. Ala, alojamento e ponto cego só podem ser apagados enquanto nada estiver ligado a eles.
- A senha dos usuários de teste fica escrita no projeto porque eles só existem no desenvolvimento (seção 13.1). O comando que os cria se recusa a rodar em produção.

### Passo 3: auditoria e bloqueio da entrada

- O bloqueio conta as senhas erradas pela identificação digitada, exista ela ou não. O sistema não guarda o texto digitado, só um código embaralhado dele, porque às vezes a pessoa digita a senha no campo da identificação por engano.
- Uma entrada certa zera a contagem. Tentativas feitas durante o bloqueio são recusadas e não aumentam o prazo.
- O Administrador pode desbloquear antes do prazo, na lista de usuários da área de administração.
- A auditoria registra: entrada e saída do sistema, entrada recusada, bloqueio e desbloqueio, tentativa de abrir tela sem permissão ou dados de outra unidade, e tudo o que o Administrador cria, altera ou apaga na área de administração, inclusive a mudança de fase.
- A auditoria guarda só referências, nunca conteúdo (seção 12). Quando o objeto é um usuário, aparece a identificação funcional, sem o nome. Registros futuros, como fichas e intercorrências, aparecem pelo número, nunca pelo texto.
- Cada registro de auditoria fica ligado à unidade a que se refere. É isso que define o que a direção vê. Registros sem unidade, como uma tentativa de entrar com identificação que não existe, só o Administrador vê.
- A troca da própria senha pelo Administrador também vai para a auditoria.
- Em produção, a TI informa quantos proxies (servidores intermediários) ficam na frente do sistema, na variável `DJANGO_NUMERO_DE_PROXIES`, para a auditoria gravar o endereço de rede (IP) certo de quem acessou.
- Os campos de data dos filtros usam o calendário do próprio celular ou computador. Em aparelhos configurados em português, eles mostram dd/mm/aaaa. Quem preferir digitar também pode usar dd/mm/aaaa.
- A área de administração ficou sem o menu lateral, para as listas caberem na tela.

### Passo 4: plantão

- Para abrir o plantão, o coordenador precisa marcar "li o Livro de Ocorrências e a passagem anterior" (POSS, art. 16, I). Sem a marcação, o plantão não abre. A hora da marcação fica guardada.
- A data e a hora de assunção são as do servidor, no momento em que o coordenador abre o plantão. Ninguém digita essa hora.
- O coordenador do plantão é quem abriu. Só ele registra inconsistências nesse plantão, e só enquanto o plantão estiver aberto. Outro coordenador da mesma unidade vê o plantão, mas não registra.
- A inconsistência pode ser registrada ao abrir o plantão ou depois, na tela do plantão. Cada uma fica guardada com autor, data e hora e não pode ser alterada nem apagada. O texto tem até 1.000 caracteres e mostra o aviso "Não escreva nome, apelido ou dado de adolescente."
- O aviso de inconsistência fica na página inicial da direção até alguém da direção da unidade clicar em "Estou ciente". Basta uma pessoa da direção. A ciência fica guardada com nome, data e hora. Quando o painel da unidade (seção 9) existir, o aviso passa para lá.
- O plantão guarda a escala que a unidade tinha quando ele foi aberto. Se a escala da unidade mudar depois, os plantões já abertos não mudam.
- A duração do plantão fica entre 1 e 48 horas. O efetivo previsto vai de 1 a 999, e o presente, de 0 a 999. Os limites servem para pegar erro de digitação. O efetivo presente pode ser maior que o previsto, por exemplo num reforço.
- Unidade desativada não abre plantão.
- A auditoria registra a abertura do plantão, cada inconsistência e cada ciência da direção, sem o texto da inconsistência. Ver o plantão não vai para a auditoria. Pela regra 4 do `CLAUDE.md`, só a consulta de fichas vai. (Atualizado em 14/12/2026: pela regra 4 nova, a impressão da passagem também vai.)
- O plantão fictício de hoje (seção 13.1) começa às 7h, no horário de Brasília. Se o comando rodar antes das 7h, o plantão começa na hora em que o comando rodou, para nunca ficar no futuro.

### Passo 5: passagem

- Os plantões de uma unidade formam uma corrente. Só o primeiro é aberto pela tela "Abrir plantão". Daí em diante, cada plantão começa pelo recebo do anterior, e a unidade tem sempre um plantão aberto só: o último da corrente. O banco de dados garante isso.
- A hora da passagem de um plantão é a hora do recebo, quando o plantão seguinte começa.
- Nesta etapa entram os tópicos 1 (cabeçalho), 2 (assunção de plantão), 3 (confere matinal), 12 (confere noturno) e 17 (passagem). Os tópicos 4 a 11, 13 a 16 e 18 e a versão para impressão ficam para o passo 6. Até lá, a página do plantão avisa que eles continuam só no Livro de Ocorrências. (Atualizado em 14/12/2026: com a versão 2, esses tópicos e a impressão entram em vários passos, e não só no passo 6.)
- No tópico 2, o servidor é o coordenador que assumiu o plantão. O cargo vem do cadastro do usuário, que ganhou o campo "cargo". O plantão guarda o cargo do dia: se o cadastro mudar depois, a passagem antiga não muda.
- ~~Pré-preenchimento: o "efetivo" que vem do plantão anterior foi entendido como o efetivo de adolescentes do tópico 2. Ele vem da conferência de adolescentes da passagem anterior e, sem ela, do efetivo de adolescentes anterior. O efetivo de agentes (previsto e presente) não vem preenchido: cada plantão tem a sua escala de agentes.~~ **Substituído em 14/12/2026** pela versão 2 (seções 4.1, 4.4 e 4.7): o efetivo de adolescentes vem da relação de socioeducandos, na unidade e fora dela, e o efetivo de agentes previsto vem preenchido com o número de servidores ativos da turma.
- ~~O confere matinal vem do confere noturno do plantão anterior e, sem ele, do confere matinal anterior. O confere noturno e a conferência de adolescentes começam em branco, porque são contagens novas. Os valores trazidos só valem depois que o coordenador salva. A tela diz de onde eles vieram.~~ **Substituído em 14/12/2026** pela versão 2 (seções 4.4, 4.5 e 4.7): nos conferes matinal e noturno e na conferência de adolescentes, o sistema mostra, separado por ala e, dentro de cada ala, por alojamento, quantos a relação espera, e o coordenador informa quantos contou, com o total de cada ala e da unidade. Na conferência, quando bate, basta um toque por ala.
- ~~O dono do projeto chamou o pré-preenchimento de "seção 4.3", mas o `requisitos.md` vai só até a 4.2. A regra foi registrada aqui.~~ **Substituído em 14/12/2026:** na versão 2, o pré-preenchimento é a seção 4.7, e a 4.3 passou a ser a das movimentações.
- Cada vez que o coordenador salva um tópico, o sistema guarda uma versão nova e mantém as anteriores. A página do plantão mostra a versão mais nova, e as anteriores ficam numa área que se abre com um toque.
- O confere guarda o nome da ala e do alojamento do dia: se a TI renomear depois, a passagem antiga continua igual. Cada alojamento vai de 0 a 99 adolescentes. O confere matinal não tem o campo de quem está em hospital; o noturno tem. (Atualizado em 14/12/2026: na versão 2, o confere noturno mostra, pela relação, todos os que estão fora da unidade, em hospital ou em outro lugar; seção 4.4, tópico 12.)
- ~~Conferência de adolescentes (tópico 17): quantos estão na unidade e quantos estão fora dela, e se a integridade física foi conferida, sim ou não. Com "não", a observação é obrigatória, para explicar o motivo. A quantidade final de adolescentes do tópico 17 é o total da conferência.~~ **Substituído em 14/12/2026** pela versão 2 (seção 4.5): conferência separada por ala e, dentro de cada ala, por alojamento, com o esperado pela relação e o contado; diferença explicada, passo travado e aviso à direção; o adolescente com lesão ou queixa é escolhido da relação.
- Limites de texto: pendências e orientações, até 2.000 caracteres; adendo, até 2.000; observação da conferência, até 1.000; ressalva e motivo de receber sem o passo, até 1.000, como a inconsistência. Todos mostram o aviso "Não escreva nome, apelido ou dado de adolescente."
- As pendências e orientações aparecem no alto da página do plantão seguinte. Podem ser salvas em branco, numa versão nova, quando não há mais nada pendente.
- ~~O passo só sai com a conferência de adolescentes feita.~~ **Substituído em 14/12/2026** pela versão 2 (seção 4.5): o passo só sai com as duas conferências concluídas e as diferenças explicadas. Antes disso, a página do plantão continua mostrando o que falta (seção 4.7).
- No passo, só o coordenador do plantão confirma. No recebo, pode ser qualquer coordenador da unidade. Numa dobra, o mesmo coordenador passa e recebe, mas só depois de fazer o passo. Sem o passo, o próprio coordenador do plantão não recebe; outro coordenador recebe a qualquer hora, escrevendo o motivo.
- Se o passo sair enquanto quem chega preenche o recebo sem ele, o sistema avisa, mostra a situação nova e pede a confirmação de novo, sem perder o que foi digitado (menos a senha).
- A senha digitada no passo, no recebo e no passo atrasado conta para o bloqueio da entrada, como na tela de entrar. Na 5ª senha errada seguida, a entrada fica bloqueada por 15 minutos e a pessoa sai do sistema: se alguém usava a sessão de outra pessoa, para ali. Durante o bloqueio, nem a senha certa confirma. A senha nunca fica guardada.
- Adendo: só depois do bloqueio, e só de quem passou ou de quem recebeu. Agente e direção leem os adendos, mas não escrevem.
- Passo atrasado: só quem saiu sem o passo registra, depois do recebo, uma vez só. A observação é opcional. Ele entra como adendo marcado "Passo atrasado", e a passagem não muda.
- A auditoria registra cada versão salva, o passo, o recebo, cada adendo, o passo atrasado e cada confirmação recusada, sem o que foi escrito. Ver a passagem não vai para a auditoria.
- Dados fictícios: entrou o usuário `coordenador2.piloto`, segundo coordenador da Unidade Piloto. Os 3 plantões anteriores têm a passagem confirmada (passo e recebo), com quantidades que batem com as fichas da seção 13.2: hoje, 6 adolescentes na ala A, 7 na B e 5 na C. Os coordenadores se revezam, e o plantão de hoje é do `coordenador.piloto`, com a passagem em branco. Os dados fictícios não geram registros de auditoria, porque ninguém fez nada no sistema. (Atualizado em 14/12/2026: a versão 2, seção 13.1, distribui os plantões fictícios entre as turmas A, B, C e D, com os coordenadores nas suas turmas. Isso muda quando o cadastro de turmas entrar. Feito no passo 6, também em 14/12/2026.)

### Passo 6: cadastros novos

- Turmas, postos de serviço, viaturas e itens de material carga: cada unidade tem os seus. O nome (na viatura, a identificação) não se repete na mesma unidade. Nada se apaga: cada um tem o campo "ativa" ou "ativo". A unidade fica fixa depois do cadastro, para os registros antigos continuarem certos.
- Postos e itens de material aparecem na ordem em que foram cadastrados, que é a ordem da passagem e da lista do POP. As turmas aparecem em ordem de nome. A quantidade de referência de cada item vai de 1 a 999.
- Quadro de servidores:
  - cada servidor do quadro está numa turma ativa da sua unidade ou é diarista, nunca os dois;
  - o diarista precisa do horário de expediente, e só ele tem esse horário;
  - quem está no quadro precisa do cargo, porque o cargo aparece na passagem;
  - os perfis sem unidade (central, COOSINT, Estatística e Administrador) não entram no quadro;
  - direção e equipe técnica podem ficar fora do quadro.
- Turma desativada não recebe ninguém novo, mas quem já está nela continua lá até o cadastro da pessoa mudar.
- "Sem acesso ao sistema": o perfil fica em branco e a senha fica desativada. Quatro travas garantem que a pessoa não entra:
  - o cadastro desativa qualquer senha ao conferir e ao salvar;
  - o banco de dados recusa uma senha que funcione;
  - a entrada no sistema só aceita quem tem perfil;
  - as telas também conferem o perfil.

  A tentativa de entrar recebe a mesma mensagem de senha errada, conta para o bloqueio e vai para a auditoria como "Sem acesso ao sistema".
- Na área de administração, quem está sem acesso não tem a linha da senha. Para dar o acesso, o Administrador escolhe o perfil e salva. O sistema avisa que falta a senha, definida depois pelo botão "Definir senha". Ao tirar o acesso de alguém, a senha é desativada na hora, e a sessão aberta, se havia, termina.
- O cadastro de usuários passou a se chamar "Usuários e quadro de servidores", com a coluna e o filtro do quadro. A lista de turmas mostra quantos servidores ativos cada uma tem. A página da turma mostra quem está nela, só para leitura: cada pessoa muda no próprio cadastro.
- Página do Livro: largura de 12 a 35 cm e altura de 15 a 45 cm, com até uma casa decimal, escrita com vírgula (21,5). Vão as duas medidas ou nenhuma. Os limites pegam erro de digitação, como 210 (milímetros) em vez de 21. A opção "imprimir a lista de nomes por alojamento" vem desmarcada.
- O município é obrigatório. Ele vai aparecer no cabeçalho da passagem (tópico 1) quando esse tópico for refeito, no passo 8.
- Dados fictícios:
  - as turmas Equipe A, B, C e D na Unidade Piloto e a Equipe Única na Unidade 2, com 12 servidores ativos cada, contando os usuários de teste da turma;
  - 2 diaristas, das 8h às 17h, 6 postos, a viatura "VTR FICTÍCIA 01" e os 13 itens de material carga;
  - os municípios "Município Fictício" e "Outro Município Fictício".

  Os outros servidores têm identificação como `servidor.a01` e nome como "Servidor Fictício A01", e estão sem acesso ao sistema.
- Para os testes rodarem mais rápido, os dados fictícios deixam as regras do banco de dados só com o banco, na hora de gravar. Um teste confere todas as regras, uma vez, para todo o quadro fictício.
