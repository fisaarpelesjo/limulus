# Visao Geral Do Sistema

O Limulus e um diario de treino controlado pelo Telegram.

Responsabilidades principais:

1. manter o SQLite versionado em `data/limulus.db`
2. rodar um bot Telegram com long polling
3. guardar a sessao ativa em `session.json`
4. gerar um dashboard HTML local com a evolucao do volume de treino
5. extrair frames de videos locais para analise de execucao

## Fluxo Principal

```text
Usuario envia /gerar
  -> bot cria uma sessao no SQLite
  -> bot cria um log por exercicio ativo
  -> bot escreve session.json
  -> bot envia o exercicio atual (peso de cada lado por serie, repeticoes,
     descanso e botoes de RPE)

Usuario conclui o ultimo exercicio de uma sessao do plano A ou B
  -> bot envia "Treino feito"
  -> o outro plano passa a ser o ativo

Usuario envia /prever
  -> bot monta o treino em texto com alvo e descanso
  -> bot nao cria sessao, logs nem session.json

Usuario envia 80 ou 80 8
  -> bot carrega session.json
  -> bot conta logs preenchidos
  -> bot atualiza o proximo exercicio pendente
  -> bot responde com progresso

Usuario envia /desfazer
  -> bot encontra o ultimo log preenchido
  -> bot limpa carga e RPE

Usuario roda python gerar_dashboard.py
  -> dashboard le training_sessions e training_logs
  -> calcula volume = series x repeticoes x carga
  -> consolida carga, RPE, 1RM estimado, PRs, grupos musculares e periodos
  -> cruza volume x RPE, carga x RPE e ultima sessao contra media recente
  -> renderiza graficos de dados com Chart.js, mantendo o mapa anatomico em SVG
  -> organiza as secoes em pagina unica com layout escuro usando Carbon Web
     Components oficiais e adiciona filtros rapidos
  -> escreve temp/dashboard-treino.html

Usuario roda python gerar_frames.py --todos --instalar-ffmpeg
  -> launcher verifica e instala ffmpeg quando necessario
  -> localiza todos os videos em videos/entrada/
  -> modulo chama ffmpeg sem interacao
  -> cria uma pasta por video em videos/saida/
  -> informa a quantidade de frames gerada
```

## Entry Points

```bash
python start_bot.py
python gerar_dashboard.py
python gerar_frames.py --todos --instalar-ffmpeg
```

No Windows:

```bat
start_bot.bat
```

## Arquivos Principais

`start_bot.py`: launcher multiplataforma.

`gerar_dashboard.py`: gera `temp/dashboard-treino.html`.

`gerar_frames.py`: extrai frames de videos locais usando `ffmpeg`.

`limulus/telegram_poller.py`: comandos, polling e mensagens Telegram.

`limulus/ods_ops.py`: gera sessoes e escreve `session.json`.

`limulus/video_ops.py`: valida e executa a extracao de frames.

`limulus/dashboard.py`: consolida logs de treino e renderiza HTML local.

`limulus/db_ops.py`: acesso SQLite.

`tests/`: testes locais.

## Fonte Da Verdade

SQLite e a fonte da verdade para exercicios e logs.

`session.json` nao e fonte da verdade; ele so guarda o contexto da sessao ativa.
Ao carregar o estado, o bot valida os IDs contra o SQLite. Se o arquivo estiver
ausente, corrompido ou antigo, ele reconstrui a sessao mais recente com logs
pendentes. Uma sessao completa nao e recuperada como ativa.

## Catalogo Atual

Dois treinos de corpo inteiro (schema 17) que alternam a cada sessao, para 2 a 3
treinos por semana, com cerca de 55 min cada. Foco em hipertrofia de peito,
costas, ombros e bracos, com um so exercicio de perna por treino. O agachamento e
sempre o Zercher:

```text
Plano A
1. Supino reto (barra)                      4x12
2. Remada curvada (barra)                   4x12
3. Agachamento Zercher                      3x12
4. Desenvolvimento (barra em pé)            3x12
5. Elevação lateral                         3x15
6. Rosca direta                             3x15
7. Tríceps testa                            3x15

Plano B
1. Supino inclinado (barra)                 4x12
2. Remada apoiada no banco (barras 40 cm)   4x12
3. Levantamento Terra Romeno                3x12
4. Pullover (barra)                         3x15
5. Elevação lateral                         3x15
6. Rosca direta                             3x15
7. Tríceps testa                            3x15
```

Cada exercicio usa piramide crescente (80% -> 90% -> 100% do alvo); o RPE vale
para a ultima serie. O antigo plano de forca, com 11 exercicios, virou o plano
`Forca`, inativo e selecionavel com `/plano Forca`. `Supino fechado (barra)` e
`Remada alta (barra)` estao inativos; historico antigo permanece como historico.

## Idioma

A interface principal deve ser em PT-BR:

- comandos principais do Telegram
- mensagens do bot
- docs de uso
- mensagens de launcher

Comandos textuais do Telegram exigem `/` e usam somente os nomes oficiais em
PT-BR.
