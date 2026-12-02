# Bot Telegram

O bot Telegram fica em:

```text
limulus/telegram_poller.py
```

Ele usa long polling pela API HTTP do Telegram. Nao ha webhook nem servidor web.

## Formato Das Mensagens

Regra: o minimo de texto possivel, so o necessario para treinar. Cada exercicio
e uma mensagem:

```text
Supino inclinado
Barra reta 2,20 m

1 set  6 kg em cada lado
2 set  7 kg em cada lado
3 set  9 kg em cada lado

12 reps
2 min de descanso

[ 7 ] [ 8 ] [ 9 ] [ 10 ]
```

- O peso e o de anilhas em cada lado da barra, com a barra descontada. Nas
  barrinhas de 40 cm (carga por mao), e o de cada ponta.
- Os botoes gravam o RPE da ultima serie e a carga alvo. O clique tira os
  botoes, acrescenta `RPE n` ao card e envia o proximo exercicio.
- Cliques repetidos, antigos ou fora de ordem nao gravam nada.
- Sem carga alvo, o card pede o peso de cada lado e o RPE.
- No ultimo exercicio, o bot envia `Treino feito`.

O teclado "Iniciar treino" / "Ver dieta" fica sempre visivel. Os rotulos antigos
com emoji ainda sao aceitos.

## Logs E Falhas De Rede

O terminal mostra logs com data, hora, nivel e contexto. Comandos sao
identificados pelo nome; entradas de peso aparecem apenas como
`registro_carga`, sem registrar o valor enviado. Quando existe sessao ativa, o
log inclui `session_id`.

O token e a URL completa da API nunca devem aparecer nos logs.

- falha temporaria no polling: espera 3 segundos e dobra gradualmente ate 60
- falha temporaria ao enviar: repete depois de 1 e 2 segundos
- token invalido ou bot inexistente: registra erro permanente e encerra
- resposta temporariamente invalida: trata como falha de rede e tenta novamente

## Configuracao

O token fica em:

```text
.env
```

Formato esperado:

```text
TELEGRAM_TOKEN=seu_token_aqui
```

O bot so responde ao `CHAT_ID` configurado no codigo.

## Comandos Principais

```text
/gerar          cria uma sessao de treino
/prever         mostra uma previa sem salvar
/treinob        mostra o treino B de garagem
/exercicios     lista exercicios atuais
/aquecimento    mostra o aquecimento
/volume         mostra volume por musculo
/dashboard      atualiza o dashboard local
/planos         lista planos de treino
/plano NOME     seleciona o plano ativo
/peso VALOR     registra o peso corporal
/peso           mostra as ultimas medicoes
/cintura VALOR  registra a circunferencia da cintura em cm
/cintura        mostra as ultimas medicoes
/status         reenvia o exercicio atual
/desfazer       apaga o ultimo registro
/ajuda          mostra ajuda
```

Todos os comandos textuais exigem `/` e usam somente os nomes oficiais em
PT-BR. Entradas numericas continuam reservadas para carga e RPE.

## `/peso`

`/peso 118`, `/peso 118,5` e `/peso 118.5` registram uma nova medicao em
quilogramas com data e horario. O valor deve ficar entre 30 e 400 kg.

`/peso` sem valor lista as cinco medicoes mais recentes.

## `/cintura`

`/cintura 110`, `/cintura 110,5` e `/cintura 110.5` registram uma nova
medicao em centimetros com data e horario. O valor deve ficar entre 40 e
250 cm.

`/cintura` sem valor lista as cinco medicoes mais recentes.

## Startup

Fluxo normal:

```text
start_bot.py
  -> telegram_poller.main()
```

O launcher nao imprime banner. A saida de terminal fica restrita aos logs do
polling e a erros de configuracao.

Se o token estiver ausente, o bot imprime:

```text
TELEGRAM_TOKEN nao encontrado no .env
```

e nao inicia o polling.

## Loop De Polling

`main()`:

1. inicia `offset = 0`
2. chama `get_updates(offset)`
3. atualiza `offset` para `update_id + 1`
4. ignora mensagens de outros chats
5. despacha comandos ou entrada de carga
6. dorme 3 segundos

`Ctrl+C` encerra o processo.

## `/gerar`

Retoma a sessao pendente ou cria uma nova e envia o exercicio atual:

```text
handle_generate()
  -> load_session()
  -> ods_ops.generate_training() e ods_ops.write_session(), se nao houver sessao
  -> send_current_exercise(exercicio atual)
```

A carga alvo segue a regra de RPE e a piramide de `ods_ops.get_set_weights()`
(80%, 90% e 100% do alvo). `ods_ops.weight_per_side()` desconta a barra de
`LOAD_EQUIPMENT` e divide por dois. O SQLite guarda a carga total.

Os nomes exibidos omitem qualificadores de equipamento, como `(barra)`. O SQLite
conserva os nomes completos para historico e progressao.

## `/prever`

Mostra os cards do treino do plano ativo, sem botoes e sem criar sessao:

```text
handle_preview()
  -> ods_ops.preview_training()
  -> _format_training_msg(exercises)
  -> send(texto do treino)
```

Esse comando nao cria linhas em `training_sessions`, nao cria `training_logs` e
nao escreve `session.json`. Ele pode inicializar o SQLite se o catalogo ainda
nao existir, porque le os exercicios ativos.

## `/treinob`

Mostra o Treino B de garagem com 10 voltas fixas, sem criar sessao, logs ou
`session.json`.

Fluxo:

```text
handle_training_b()
  -> ods_ops.build_training_b()
  -> _format_training_b_msg(exercises)
  -> send(texto do treino B)
```

O Treino B usa pesos unicos calculados pelo alvo de cada exercicio de origem,
lido direto do historico (`read_previous_performance` + `suggest_next_weight`),
sem depender do plano ativo, ja que Terra Romeno e Remada curvada ficam em
planos diferentes. Nao pede nem registra RPE:

```text
Farmer walk ida e volta             -> 45% do Levantamento Terra Romeno
Remada leve com barra               -> 60% da Remada curvada
```

Os pesos sao arredondados para carga montavel. Quando houver carga, o bot
mostra a montagem: barra reta de 2,50 m com 9 kg para remada com barra, e barra
de 40 cm para farmer walk. Marcha forte no lugar, agachamento com pausa,
flexao e sombra de boxe ou corda sem corda usam peso corporal.

## Descanso Entre Series

```text
Tríceps testa, roscas, Pullover, Elevação lateral, Crucifixo invertido apoiado: 1 min
Demais exercicios: 2 min
```

## `/exercicios`

Le os exercicios ativos do SQLite e envia uma linha por exercicio (`Supino reto 3x12`).

## `/aquecimento`

Mostra um aquecimento dinamico curto de corpo todo, pensado para durar cerca
de 5 minutos sem virar um segundo treino:

```text
1. Marcha rapida ou polichinelo leve — 60s
2. Circulos de braco e abrir/fechar bracos — 30s
3. Rotacao de tronco — 30s
4. Agachamento livre — 1x10
5. Afundo alternado ou passada para tras — 1x6 por perna
6. Bom dia sem peso ou com barra vazia — 1x10
7. Flexao facil — 1x5-8
8. Prancha com toque no ombro — 10 toques
```

## `/volume`

Le exercicios ativos e consulta `exercise_muscle_groups` no SQLite para calcular
series do plano ativo por grupo principal e secundario. Bot e dashboard usam essa mesma fonte.

## `/planos` E `/plano NOME`

`/planos` lista os modelos cadastrados, quantidade de exercicios e qual esta
ativo. `/plano NOME` troca o plano ativo.

O plano selecionado passa a ser usado por:

- `/gerar`
- `/prever`
- `/exercicios`
- `/volume`

A troca nao altera sessoes antigas nem uma sessao ja gerada. Novos planos sao
cadastrados por `db_ops.replace_training_plan()`.

Planos atuais: `A` a `E` (segunda a sexta, cerca de 32-37 min) e `Forca`. A a E
alternam em sequencia ao concluir uma sessao do plano ativo
(`db_ops.PLAN_ROTATION`: A, B, C, D, E e volta para A); `Forca` e o antigo plano de
11 exercicios, inativo, selecionavel com `/plano Forca`, e nao entra na
rotacao.

## `/dashboard`

Executa `dashboard.salvar_dashboard()` e atualiza
`temp/dashboard-treino.html`. Responde `Dashboard atualizado`.

O comando:

- nao cria ou altera sessoes e logs
- nao envia o caminho local do arquivo
- nao envia o HTML completo
- registra falhas no terminal e responde de forma curta no Telegram

## `/status`

Reenvia o exercicio atual. Com tudo preenchido, responde `Treino feito`.

## `/desfazer`

Limpa o ultimo exercicio preenchido da sessao ativa e reenvia o card dele. Se
nada foi preenchido, responde `Nada para desfazer.`

## Entrada Manual

Para registrar um peso diferente do indicado, envie o peso de cada lado da barra
e, se quiser, o RPE:

```text
10
10 8
10,5 8
```

`ods_ops.weight_from_side()` converte para a carga total: 10 kg de cada lado na
barra de 11 kg gravam 31 kg. Nos exercicios por mao, o valor e o de cada ponta da
barrinha. Entrada invalida recebe um exemplo do formato.

## Formato Da Sessao Ativa

`session.json` contem:

```json
{
  "date": "YYYY-MM-DD",
  "session_id": 1,
  "exercises": [
    {
      "log_id": 1,
      "name": "Tríceps testa",
      "sets": 3,
      "reps": 12,
      "target_weight": 18.0,
      "rest_interval": "1 min",
      "loading_note": "barra W 6kg + 12kg de anilhas"
    }
  ]
}
```

Ao carregar o arquivo, o bot confirma que todos os logs pertencem a
`session_id` e que ainda existe pelo menos um exercicio pendente. Se o arquivo
nao existir, estiver corrompido ou apontar para uma sessao antiga, o bot
reconstroi o cache pela sessao SQLite mais recente com `weight IS NULL`.
Sessoes completas nao sao reabertas.

Se nao existir nenhuma sessao incompleta no SQLite, o bot pede `/gerar`.

## Falhas Comuns

Token ausente:

- bot nao inicia polling

Token errado:

- chamadas da API falham

Chat ID errado:

- bot recebe updates mas ignora mensagens

`session.json` ausente:

- o bot recupera a sessao SQLite mais recente com logs pendentes
- sem sessao incompleta, responde `Nenhum treino aberto. Toque em
  Iniciar treino.`

SQLite travado:

- fechar visualizadores de banco
- parar outros processos Python
- pausar OneDrive se necessario

## Regra De Seguranca

O bot nao deixa o usuario escolher diretamente uma linha do banco. Ele usa os
`log_id` da sessao ativa e a contagem de linhas preenchidas para decidir qual
exercicio recebera a proxima carga.
