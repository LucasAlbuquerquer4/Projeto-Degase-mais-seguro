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
