# Requisitos: Profetas do Plantão (versão 1, só com dados fictícios)

Este documento descreve o sistema que será construído. As seções são numeradas porque os comandos do guia apontam para elas. Base normativa: Portaria DEGASE 853/2020 (Plano Operacional de Segurança Socioeducativa, POSS), ECA (Lei 8.069/1990), Lei do SINASE (Lei 12.594/2012) e LGPD (Lei 13.709/2018).

## 1. Objetivo

Ajudar as unidades de internação a antecipar situações de tensão coletiva e a registrar intercorrências na hora. O Livro de Ocorrências continua sendo o documento oficial: o sistema não cria um registro paralelo a ele.

As funções são ligadas por fase, unidade por unidade (seção 3):

| Fase | O que fica ligado |
| --- | --- |
| 1 | Passagem padronizada (seção 4) e registro central de intercorrências (seção 5) |
| 2 | Tudo da fase 1, mais o checklist de sinais (seção 6). O índice é calculado e guardado, mas só a direção da unidade e a COOSINT o veem |
| 3 | Tudo da fase 2, mais o índice para o plantão, o protocolo por faixa (seção 8) e as fichas por código (seção 7) |

## 2. Perfis de acesso

| Perfil | Pode | Não pode |
| --- | --- | --- |
| Agente de plantão | Ver a passagem da sua unidade e, na fase 3, o índice das alas; preencher o checklist "Clima da ala" do seu plantão | Ver fichas; classificar ou confirmar registros |
| Coordenador de plantão | Abrir e fechar plantão; preencher e confirmar a passagem; classificar e confirmar intercorrências da sua unidade; abrir registro quando a central estiver indisponível; registrar a ação tomada | Apagar qualquer coisa; ver fichas |
| Operador da central (DIMON) | Abrir registro de intercorrência de qualquer unidade; informar câmeras e trecho de vídeo; ver o painel geral | Classificar ou confirmar no lugar do coordenador; ver fichas |
| Equipe técnica | Criar, revisar e arquivar fichas por código da sua unidade; registrar grupos, rixas e movimentação entre alas; incluir, por adendo, os códigos dos internos envolvidos num registro | Alterar passagens ou o texto dos registros |
| Direção da unidade | Ver tudo da sua unidade, inclusive fichas e, desde a fase 2, o índice | Apagar qualquer coisa |
| COOSINT | Ver o painel de todas as unidades, os relatórios gerais e, desde a fase 2, o índice | Ver fichas |
| Estatística e DINT | Ver relatórios agregados e exportar CSV sem códigos | Ver registros ou fichas um a um |
| Administrador (TI) | Cadastrar usuários, unidades, alas, alojamentos e câmeras; mudar a fase de uma unidade; publicar versão de pesos aprovada | Ver fichas, registros e passagens |

Cada usuário tem um perfil. Agente, coordenador, equipe técnica e direção ficam ligados a uma unidade e só veem dados dela.

## 3. Cadastros

- **Unidade:** nome, tipo (internação, internação provisória, semiliberdade), capacidade, ativa, fase do piloto (1, 2 ou 3). Cada mudança de fase guarda data, autor e o número do processo SEI que a autorizou.
- **Ala:** unidade, nome, capacidade.
- **Alojamento:** ala, identificação, capacidade.
- **Câmera:** unidade, código, local que cobre (ala ou área), ativa.
- **Ponto cego:** unidade, descrição do local.
- **Usuário:** nome, identificação funcional, perfil, unidade, ativo.

## 4. Plantão e passagem padronizada (fase 1)

### 4.1 Plantão

- Unidade, data e hora de assunção, data e hora de passagem, coordenador, efetivo de agentes previsto e presente.
- O tipo de escala é configurável por unidade (por exemplo, 24 horas).
- Ao assumir, o coordenador marca "li o Livro de Ocorrências e a passagem anterior" (POSS, art. 16, I). O sistema guarda a hora.
- Se encontrar inconsistência, o coordenador registra no campo próprio e a direção recebe aviso no painel (POSS, art. 16, II).

### 4.2 Passagem nos tópicos do Anexo III do POSS

O plantão não identifica adolescentes no sistema: só quantidades e alojamentos. Os nomes continuam no Livro de Ocorrências oficial, e os códigos ficam com a equipe técnica.

A passagem segue os 17 tópicos, na ordem, mais o tópico 18, criado com base no art. 26 do POSS:

1. Cabeçalho: unidade e data, preenchidos automaticamente.
2. Assunção de plantão: servidor, cargo, identificação funcional, hora e efetivo de adolescentes, incluindo os que estão fora da unidade.
3. Confere matinal: quantidade por alojamento.
4. Equipe de serviço: plantão (incluindo diaristas e horário), RAS e equipe administrativa.
5. Identificação: agentes com e sem identificação, e o motivo.
6. Uniforme: agentes com e sem uniforme, e o motivo.
7. Alteração de plantão: folgas, dispensas, faltas, trocas, férias e licenças.
8. Escala de postos: posto, servidor e horário, diurno e noturno.
9. Troca de alojamento: alojamento anterior, alojamento atual, quantidade e motivo. O sistema recusa a palavra "isolamento" no motivo, porque o POSS proíbe esse termo na troca cautelar.
10. Atividades internas, uma por linha.
11. Encaminhamentos e atividades externas: viatura, condutor, agente da escolta, quantidade de adolescentes, local, saída e retorno.
12. Confere noturno: quantidade final por alojamento, incluindo quem está em hospital.
13. Revista: horário e alojamento.
14. Recebimento e desligamento: hora, viatura, condutor, agente da escolta, quantidade, origem ou destino, pertences conferidos (sim ou não) e, no recebimento, alojamento designado.
15. Material carga: item, quantidade, funcionamento e danos.
16. Ocorrências: lista automática dos registros centrais do plantão (seção 5), separados em disciplinares e policiais, mais campo para ocorrência sem registro central, com justificativa.
17. Passagem: quem passa e quem recebe confirmam por login ("passo" e "recebo"), com hora e quantidade final de adolescentes.
18. Clima da ala: na fase 1, texto curto por ala (até 500 caracteres); a partir da fase 2, o checklist da seção 6.

Regras:

- Todo campo de texto livre mostra o aviso "Não escreva nome, apelido ou dado de adolescente."
- Depois do "recebo", a passagem fica bloqueada. Correção só por adendo, com autor, data e hora.
- Versão para impressão com todos os tópicos.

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
- Número de internos envolvidos. Os códigos dos envolvidos só podem ser incluídos pela equipe técnica, por adendo, porque é ela quem tem a tabela de códigos.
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

- Índice = soma dos pesos dos sinais presentes ÷ soma dos pesos de todos os sinais ativos × 100, arredondado para o inteiro mais próximo, com meio ponto sempre para cima (12,5 vira 13). Atenção: a função `round` do Python arredonda 12,5 para 12; não use.
- Faixas: verde de 0 a 24, amarela de 25 a 49, vermelha de 50 a 100.
- Gatilho: dois ou mais sinais de peso 3 presentes levam a ala à faixa vermelha, qualquer que seja o índice.
- Na fase 2, índice e faixa aparecem só para a direção da unidade e a COOSINT. Na fase 3, aparecem também para o plantão, com o protocolo da seção 8.
- O cálculo fica numa função pura, testada com os casos da seção 14.

## 7. Fichas por código e composição da ala (fase 3)

### 7.1 Código

- 4 caracteres aleatórios, com letras de A a Z sem O e I, e números de 2 a 9.
- Gerado pelo sistema, único e sem relação com nome, processo ou prontuário.
- O sistema não guarda nomes. A tabela que liga código e nome fica com a equipe técnica, fora do sistema.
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

- **Painel da unidade:** alas com índice atual e cor da faixa, registros abertos ou aguardando confirmação, prazos de comunicação, passagens não confirmadas e fichas vencidas.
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
- **Acerto retroativo (fase 2):** importação de CSV com a codificação manual das passagens antigas, com as colunas data, ala, sinais presentes (códigos separados por ponto e vírgula) e "ocorrência grave nas 48 horas seguintes" (sim ou não). O sistema calcula o índice de cada linha e a % de ocorrências antecipadas. Arquivo com cabeçalho que contenha "nome" é recusado, com explicação. Em desenvolvimento, só se usa um CSV de exemplo fictício; o CSV real só é importado no servidor do DEGASE.

## 11. Integrações (fictícias nesta versão)

Cada integração é uma interface com implementação fictícia. A implementação real é trabalho da TI do DEGASE e deve ficar documentada em `docs/integracoes.md`.

- **Central de Vagas:** lotação atual por ala (sinal S10).
- **SIIAD:** dados para preencher a ficha (data de entrada, faixa etária, gravidade do ato). Nunca traz nomes.
- **Hórus (DIMON):** lista de câmeras e pedido de preservação de trecho de vídeo.
- **INMET:** temperatura máxima do dia na região da unidade (sinal S12).

## 12. Segurança, LGPD e auditoria

- Login com senha forte, bloqueio temporário depois de 5 tentativas erradas e sessão que expira após 30 minutos sem uso.
- Autorização por perfil e por unidade em todas as telas e endpoints, com teste para cada regra da seção 2.
- Auditoria que só cresce: usuário, ação, objeto, data, hora e IP, sem conteúdo sensível.
- Nenhum nome de adolescente em nenhum campo; aviso em todo texto livre.
- Segredos em variáveis de ambiente, com `.env.example` sem valores reais.
- O sistema não guarda vídeo, só a referência do trecho.
- O comando de dados fictícios só roda em desenvolvimento e se recusa a rodar em produção.
- Documentar para a TI: HTTPS obrigatório em produção, backups, e guarda e descarte conforme a tabela de temporalidade de documentos do DEGASE.
- `docs/lgpd.md`: o que o sistema guarda, para quê, por quanto tempo, quem acessa e com qual base legal.

## 13. Dados fictícios

O comando de dados fictícios apaga os dados fictícios anteriores e cria tudo de novo. Os códigos são fixos, para os testes darem sempre o mesmo resultado. As datas são contadas para trás a partir do dia em que o comando roda.

### 13.1 Unidades, usuários e plantão

- **Unidade Piloto Fictícia** (internação, fase 3): alas A, B e C, com capacidade 8 cada, 2 alojamentos por ala, 2 câmeras por ala e 1 ponto cego (corredor de serviço).
- **Unidade Fictícia 2** (internação, fase 2): uma ala, sem fichas nem registros. Serve para testar que cada usuário vê só a sua unidade e que, na fase 2, o plantão não vê o índice.
- Um usuário de teste para cada perfil, ligado à Unidade Piloto quando o perfil exige, mais um agente, um coordenador de plantão e um usuário da direção da Unidade Fictícia 2. Senhas só de desenvolvimento.
- Plantão de hoje aberto na Unidade Piloto, com efetivo previsto 12 e presente 10.
- INMET fictício: máxima de 35 °C hoje. Central de Vagas fictícia: lotação de cada ala igual ao número de fichas ativas dela.
- Passagens confirmadas dos 3 plantões anteriores.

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

- Passagem com os 18 tópicos, confirmação "passo" e "recebo", bloqueio depois de confirmada, adendo e versão para impressão.
- Recusa da palavra "isolamento" no motivo da troca de alojamento.
- Registro de intercorrência com o fluxo aberto, classificado e confirmado; nada pode ser apagado; adendos; auditoria; prazos de comunicação; entrada automática no tópico 16.
- Painel geral atualizando sozinho, com críticos em destaque.
- Testes de permissão para todos os perfis, inclusive: o coordenador da Unidade Fictícia 2 não vê nada da Unidade Piloto.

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

- Conexão com dados reais: feita depois pela TI do DEGASE, no servidor oficial, com autorização formal.
- Nota, ranking ou pontuação individual de adolescente.
- Reconhecimento facial ou análise automática de vídeo.
- Mudança automática de pesos: o sistema pode sugerir uma versão nova, mas uma pessoa aprova.
