# Decisões do projeto

Este arquivo complementa o `requisitos.md`. Ele guarda as respostas do dono do projeto a dúvidas sobre o `requisitos.md` e as escolhas feitas durante a construção que o `requisitos.md` não define. Cada item diz a seção a que se refere.

Se um item daqui contradisser o `requisitos.md`, vale o item daqui, que é mais recente. Para mudar uma decisão, fale com o dono do projeto e registre a mudança aqui.

## Respostas do dono do projeto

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
- A auditoria registra a abertura do plantão, cada inconsistência e cada ciência da direção, sem o texto da inconsistência. Ver o plantão não vai para a auditoria. Pela regra 4 do `CLAUDE.md`, só a consulta de fichas vai.
- O plantão fictício de hoje (seção 13.1) começa às 7h, no horário de Brasília. Se o comando rodar antes das 7h, o plantão começa na hora em que o comando rodou, para nunca ficar no futuro.
