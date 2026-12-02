# Melhorias Futuras

Este documento registra somente melhorias que ainda precisam ser avaliadas ou
implementadas no Limulus.

## Estado Atual

Entregue: fluxo de treino por botoes, carga exibida vinculada ao clique,
protecao contra duplicidade, inicio/fim persistidos e resumo com duracao.
Tambem entregues: piramide crescente por serie e conversao de carga por
repeticoes (schema 14) e dois treinos de corpo inteiro, A e B, com rotacao
automatica (schema 17). O jogo estilo JRPG e o Mini App,
entregues em 2026-11-23, foram removidos em 2026-12-02: o usuario quer so o
necessario para treinar.

Pendente priorizado: volume real da piramide no dashboard (ver abaixo).

Novas propostas devem entrar neste arquivo apenas quando resolverem uma
necessidade observada no uso. Evite adicionar funcionalidades por antecipacao
ou manter tarefas ja concluidas como se ainda fizessem parte da fila.

## Principios

- preservar o SQLite como fonte da verdade
- manter o bot simples de operar pelo celular
- priorizar confiabilidade antes de adicionar funcionalidades
- evitar interpretar RPE 9 isolado como estagnacao
- manter compatibilidade com o historico existente
- testar mudancas sem alterar o banco ou a sessao reais
- manter interface e documentacao em PT-BR
- evitar novos aliases e exigir `/` nos comandos textuais do Telegram
- mensagens do bot com o minimo de texto; nao reintroduzir elementos de jogo

## Novas Propostas

### Volume Real Da Piramide No Dashboard

**Problema observado:** desde a piramide crescente (80% -> 90% -> 100% do
alvo), `training_logs.weight` guarda apenas a carga da serie de topo. O
dashboard e o resumo pos-treino continuam calculando `sets x reps x weight`, o
que superestima o volume em cerca de 10% nas sessoes novas. A carga de cada
serie nao e persistida.

**Comportamento esperado:**

- calcular o volume das sessoes com piramide pela soma das cargas por serie
- manter o calculo atual para sessoes historicas sem piramide
- nao alterar o registro rapido por botao de RPE nem o formato `80 8`

**Criterios objetivos de conclusao:**

1. O volume de uma sessao com piramide bate com a soma das series exibidas.
2. Sessoes anteriores ao schema 14 mantem o volume atual.
3. Testes cobrem sessao com piramide, sessao historica e comparacao entre elas.

**Riscos e decisoes pendentes:**

- decidir entre persistir a carga de cada serie (nova tabela ou colunas) ou
  recalcular por `ods_ops.get_set_weights()` no momento da consulta
- recalcular depende de a regra da piramide nao mudar; persistir exige migracao
- marcar de forma confiavel quais sessoes usaram piramide

### Analises Avancadas Do Dashboard

**Estado parcial:** foram entregues painel de equilibrio muscular, PRs
expandidos, grafico de carga vs. RPE, filtro rapido por segmento anatomico,
calendario/heatmap de sessoes, relatorio semanal local e renderizacao dos
graficos de dados com Chart.js. Permanecem pendentes tendencias semanais por
segmento, deteccao automatica de lacunas, fadiga acumulada, sugestao de proxima
sessao, alvos semanais configuraveis e notas de tecnica/dor/amplitude.

**Problema observado:** o dashboard ja mostra volume, RPE, mapa muscular e
comparacoes basicas, mas ainda nao transforma esses dados em uma leitura
integrada do equilibrio do programa, lacunas de treino, fadiga recente e
proximas decisoes de progressao.

**Comportamento esperado:**

- mostrar tendencia semanal por grupo e segmento anatomico, com comparacao
  contra a media recente
- criar um painel de equilibrio muscular, comparando anterior vs. posterior,
  empurrar vs. puxar, quadriceps vs. posteriores, peitoral vs. costas e
  deltoide anterior/lateral/posterior
- detectar lacunas do programa, como ausencia de puxada vertical, panturrilha,
  core direto, rotadores externos ou excesso relativo de deltoide anterior
- calcular um indicador descritivo de fadiga acumulada por segmento usando
  volume recente, RPE e proximidade temporal, sem diagnostico clinico
- sugerir a proxima sessao de forma conservadora, indicando quais exercicios
  podem subir, manter ou exigir cautela com base em RPE, consolidacoes e
  segmentos sobrecarregados
- expandir recordes para maior carga, maior volume, melhor 1RM estimado e
  melhor desempenho com a mesma carga e menor RPE
- mostrar grafico de carga vs. RPE por exercicio para evidenciar consolidacao,
  queda de esforco e possiveis travamentos
- permitir definir alvos semanais por grupo ou segmento e exibir abaixo, no
  alvo ou acima do intervalo planejado
- adicionar filtros interativos por periodo, exercicio, grupo muscular e
  segmento anatomico, usando JavaScript puro ou uma biblioteca leve quando isso
  simplificar a manutencao
- criar calendario/heatmap de sessoes por dia, com intensidade visual por
  volume, RPE ou fadiga estimada
- gerar um relatorio semanal em HTML ou PDF com volume, RPE, segmentos
  treinados, recordes, lacunas e sugestoes
- permitir notas de tecnica, dor, amplitude, execucao e observacoes por
  exercicio ou sessao para contextualizar alertas que RPE e carga nao explicam
  sozinhos

**Impacto esperado:** transformar o dashboard de um painel descritivo em uma
ferramenta de revisao do programa, ajudando a tomar decisoes sobre progressao,
recuperacao, lacunas e equilibrio muscular sem adicionar atrito ao registro pelo
Telegram.

**Criterios objetivos de conclusao:**

1. A tendencia por segmento mostra pelo menos volume semanal, media movel e
   variacao percentual em periodo configuravel.
2. O painel de equilibrio apresenta relacoes claras e auditaveis, sem rotular
   automaticamente desequilibrio como lesao ou diagnostico.
3. A deteccao de lacunas usa regras configuraveis e explica qual evidencia foi
   usada para cada alerta.
4. A fadiga acumulada informa formula, janela temporal e limitacoes, e evita
   classificacoes clinicas.
5. As sugestoes da proxima sessao mostram o motivo da recomendacao e nunca
   aumentam carga automaticamente.
6. Graficos interativos mantem o dashboard funcionando como HTML local sem
   servidor obrigatorio.
7. Exportacao semanal nao inclui segredos, caminhos locais sensiveis ou estado
   temporario indevido.
8. Notas de tecnica ficam persistidas em estrutura propria e sao opcionais no
   fluxo normal.
9. Testes cobrem os calculos centrais, dados ausentes, historico antigo,
   configuracoes e renderizacao HTML.
10. A documentacao diferencia volume atribuido, estimativas e observacoes
    subjetivas de medidas fisiologicas reais.

**Riscos e decisoes pendentes:**

- avaliar se Chart.js deve continuar via CDN com versao fixa ou ser empacotado
  localmente para uso completamente offline
- definir configuracao de alvos semanais sem tornar o banco ou o bot complexos
- escolher uma formula simples e auditavel para fadiga acumulada, deixando claro
  que ela e heuristica
- evitar que sugestoes automaticas substituam julgamento sobre tecnica, dor,
  sono, alimentacao e recuperacao
- definir se relatorios PDF serao gerados por HTML local, navegador headless ou
  biblioteca Python
- projetar notas de tecnica sem poluir o registro rapido de carga e RPE

### Registro De Repeticoes Reais E Indicadores De Forca

**Problema observado:** o sistema registra carga e RPE, mas presume que todas
as series e repeticoes prescritas foram concluidas. Quando um treino `3x5`
termina, por exemplo, em `5, 5 e 4` repeticoes, o volume e o desempenho ficam
superestimados.

**Comportamento esperado:**

- preservar o formato atual `80 8`, interpretado como 80 kg, RPE 8 e execucao
  completa conforme a prescricao
- aceitar opcionalmente repeticoes reais por serie, como `80 5,5,4 9`
- validar a quantidade de series e os valores informados antes de gravar
- armazenar as repeticoes realizadas sem substituir a prescricao original
- calcular volume real a partir da soma das repeticoes executadas
- apresentar 1RM estimado, recordes e tendencias como estimativas, com formula
  e limitacoes documentadas
- diferenciar claramente carga, repeticoes e RPE observados de indicadores
  derivados
- nao criar classificacoes universais, diagnosticos ou um score composto sem
  referencia e criterio tecnico documentados

**Impacto esperado:** tornar o historico mais fiel quando houver series
incompletas e permitir acompanhar ganho de forca, desempenho com a mesma carga,
volume executado e evolucao por exercicio sem aumentar o atrito do registro
normal.

**Criterios objetivos de conclusao:**

1. `80 8` continua funcionando sem mudanca no fluxo atual.
2. `80 5,5,5 8` e `80 5,5,4 9` sao aceitos e persistidos corretamente.
3. Entradas com quantidade de series divergente da prescricao ou repeticoes
   invalidas retornam erro claro e nao alteram o banco.
4. Volume, resumo da sessao, dashboard, recordes e comparacoes usam repeticoes
   reais quando existirem e recorrem as prescritas nos registros antigos.
5. Migracao preserva integralmente o historico existente.
6. Testes isolados cobrem parser, validacao, migracao, desfazer, recuperacao de
   sessao, resumo e compatibilidade com registros antigos.
7. A documentacao informa a formula escolhida para 1RM estimado, sua faixa de
   aplicacao e as limitacoes da estimativa.

**Riscos e decisoes pendentes:**

- definir se as repeticoes serao armazenadas em tabela filha por serie ou em
  outra estrutura SQLite normalizada
- definir se o RPE continuara representando o exercicio ou passara a aceitar
  valor por serie em uma etapa futura
- escolher e referenciar a formula de 1RM estimado antes de expor comparacoes
  de forca
- evitar comparar diretamente exercicios, tecnicas ou amplitudes diferentes
  como se medissem a mesma capacidade

### Perfil Individual De Fadiga Por Exercicio

**Dependencia:** esta proposta depende do registro de repeticoes reais por
serie. Analises relacionadas ao descanso tambem dependem do registro do
intervalo realmente realizado, pois o descanso atualmente armazenado e apenas
o prescrito.

**Problema observado:** carga total e RPE final nao mostram quanto o desempenho
caiu entre as series. Duas sessoes com a mesma carga podem representar
capacidades diferentes de sustentar repeticoes e recuperar-se durante o
exercicio.

**Comportamento esperado:**

- calcular a queda absoluta e percentual de repeticoes entre a primeira e as
  demais series realizadas com a mesma carga
- acompanhar a capacidade de sustentar o desempenho separadamente por
  exercicio
- comparar apenas sessoes com prescricao, tecnica e carga suficientemente
  compativeis
- relacionar a queda de repeticoes ao RPE registrado sem tratar associacao como
  causalidade
- quando houver intervalo realizado, comparar faixas de descanso com a
  manutencao das repeticoes
- mostrar tendencias individuais descritivas, sem classificacao clinica ou
  limite universal de fadiga
- explicar os dados usados e o motivo de cada observacao apresentada

**Impacto esperado:** complementar os indicadores de forca com uma medida de
repetibilidade do desempenho, ajudando a identificar se a mesma carga esta
sendo sustentada com menor queda entre series e menor esforco percebido.

**Criterios objetivos de conclusao:**

1. O calculo usa somente repeticoes realmente registradas e nao inventa
   distribuicao por serie para registros antigos.
2. Sessoes com series em cargas diferentes nao sao resumidas por uma unica
   queda percentual sem criterio documentado.
3. O historico por exercicio mostra repeticoes por serie, queda de desempenho,
   carga e RPE usados na comparacao.
4. Observacoes sobre descanso aparecem apenas quando o intervalo realizado foi
   medido e existe amostra individual minima documentada.
5. O sistema usa linguagem descritiva como `queda de repeticoes`, evitando
   diagnosticar fadiga, recuperacao insuficiente ou risco de lesao.
6. Testes cobrem series completas, incompletas, cargas diferentes, dados
   antigos e amostras insuficientes.
7. A documentacao tecnica apresenta definicoes, referencias, limitacoes e
   criterios de comparabilidade.

**Riscos e decisoes pendentes:**

- definir como registrar o intervalo realizado sem tornar o fluxo do Telegram
  lento ou trabalhoso
- definir a amostra minima para apresentar tendencia individual
- decidir como tratar alteracoes deliberadas de carga entre series
- evitar rotulos arbitrarios como fadiga baixa, moderada ou alta sem pontos de
  corte sustentados pela literatura e pelo contexto de aplicacao

### Prescricao Autorregulada Por Top Set E Back-off

**Dependencias:** esta proposta depende do registro de repeticoes reais e da
definicao documentada do calculo de 1RM estimado. Sua aplicacao exige que o
plano identifique explicitamente quais exercicios usam top set e quais series
sao back-offs.

**Problema observado:** a progressao atual usa o desempenho da sessao anterior,
mas nao ajusta as series seguintes conforme o rendimento apresentado no
proprio dia. Em exercicios principais, um top set pode fornecer uma referencia
pratica para ajustar os back-offs sem abandonar a prescricao planejada.

**Comportamento esperado:**

- permitir configurar por exercicio um top set com faixa de repeticoes e RPE
  alvo
- registrar carga, repeticoes reais e RPE do top set
- calcular uma estimativa de forca do dia usando formula e tabela de RPE/RIR
  previamente definidas e referenciadas
- calcular os back-offs por percentual configurado da carga do top set ou do
  1RM estimado do dia
- arredondar a recomendacao conforme os incrementos de carga realmente
  disponiveis para o equipamento
- reduzir ou manter os back-offs quando o top set exceder o RPE alvo ou ficar
  incompleto
- nunca aumentar automaticamente a carga ja colocada no exercicio sem
  confirmacao do usuario
- preservar planos e exercicios que continuam usando a progressao atual
- mostrar formula, dados de entrada e motivo de cada ajuste sugerido

**Impacto esperado:** adaptar o volume secundario ao desempenho observado na
sessao, mantendo a progressao de forca auditavel e mais sensivel a variacoes
diarias de rendimento.

**Criterios objetivos de conclusao:**

1. O recurso e ativado somente em exercicios configurados para top set e
   back-off.
2. O bot aceita o registro normal nos demais exercicios sem alterar o fluxo
   existente.
3. A recomendacao informa top set registrado, metodo de calculo, percentual,
   arredondamento e carga sugerida para o back-off.
4. Top set acima do RPE alvo ou com repeticoes incompletas nao gera aumento
   automatico dos back-offs.
5. Dados insuficientes, RPE ausente ou entrada fora da faixa validada resultam
   em orientacao conservadora claramente explicada.
6. O banco preserva separadamente prescricao, desempenho realizado e
   recomendacao calculada.
7. Testes cobrem RPE abaixo, dentro e acima do alvo, repeticoes incompletas,
   arredondamento, falta de RPE, exercicios nao configurados e historico antigo.
8. A documentacao apresenta referencias, formula de 1RM estimado, tabela de
   RPE/RIR, faixa de aplicacao e limitacoes.

**Riscos e decisoes pendentes:**

- selecionar referencias e uma tabela de RPE/RIR apropriada ao treinamento de
  forca antes de definir as regras numericas
- definir se o back-off usa percentual da carga real do top set ou do 1RM
  estimado do dia em cada tipo de plano
- limitar estimativas em series longas ou exercicios nos quais o RPE e menos
  confiavel
- evitar que variacoes de tecnica, amplitude ou equipamento sejam
  interpretadas como mudanca real de forca
- definir como representar top set e back-offs no esquema dos planos sem
  comprometer a compatibilidade com os modelos existentes

### Mapa De Intensidade Para Forca

**Dependencias:** esta proposta depende do registro de repeticoes reais e de
uma referencia de 1RM ou 1RM estimado valida para cada exercicio analisado.

**Problema observado:** volume total isolado nao informa quanto do treinamento
foi executado em intensidades especificas para o desenvolvimento e a pratica de
forca maxima. O projeto ainda nao mostra a distribuicao das repeticoes conforme
a intensidade relativa.

**Comportamento esperado:**

- calcular a intensidade relativa de cada registro como percentual da
  referencia de 1RM adotada para o exercicio
- consolidar repeticoes realizadas por faixa de intensidade em cada exercicio,
  sessao, semana e periodo selecionado
- mostrar contagens especificas de repeticoes acima de limites configurados,
  como 80%, 85% e 90%
- apresentar intensidade media ponderada pelas repeticoes realizadas
- separar claramente 1RM testado de 1RM estimado
- permitir faixas configuraveis e registrar a versao da classificacao usada
- analisar exercicios individualmente antes de produzir qualquer consolidacao
  geral
- exibir dados insuficientes ou referencia desatualizada em vez de calcular
  percentuais enganosos
- tratar o mapa como descricao da exposicao a intensidade, nao como prova
  isolada de que a prescricao e adequada

**Impacto esperado:** mostrar se o treinamento executado esta concentrado em
cargas leves, moderadas ou altas em relacao a capacidade estimada do proprio
praticante, complementando volume, RPE e tendencia de forca.

**Criterios objetivos de conclusao:**

1. Cada percentual informa qual referencia de 1RM foi usada, sua data e se ela
   foi testada ou estimada.
2. As faixas de intensidade possuem definicao, referencia e configuracao
   documentadas, sem serem apresentadas como limites universais.
3. As contagens usam repeticoes realmente executadas quando disponiveis e
   identificam registros antigos baseados na prescricao.
4. A intensidade media e ponderada pelas repeticoes, com formula visivel na
   documentacao.
5. Exercicios com tecnica, amplitude ou equipamento diferentes nao compartilham
   automaticamente a mesma referencia de 1RM.
6. O dashboard permite consultar a distribuicao por exercicio e periodo sem
   misturar indiscriminadamente levantamentos principais e acessorios.
7. Testes cobrem limites das faixas, arredondamento, referencia ausente,
   referencia desatualizada, 1RM testado, 1RM estimado e dados antigos.
8. A documentacao explica que exposicao a cargas altas e apenas uma parte da
   preparacao para forca e deve ser interpretada com volume, esforco,
   recuperacao e especificidade.

**Riscos e decisoes pendentes:**

- selecionar referencias academicas e definir faixas padrao antes de codificar
  limites numericos
- definir quando uma referencia de 1RM fica desatualizada
- decidir quais exercicios aceitam mapa de intensidade por padrao
- evitar que estimativas instaveis de 1RM causem mudancas artificiais de faixa
- definir se o sistema permitira registrar testes diretos de 1RM separadamente
  dos recordes estimados

### Melhores Series E Recordes Por Repeticoes

**Dependencia:** a identificacao precisa de recordes por repeticoes depende do
registro das repeticoes realmente executadas. Registros antigos podem continuar
usando a prescricao, mas devem ser identificados como tal.

**Problema observado:** o resumo atual identifica recordes gerais de carga ou
volume, mas nao diferencia claramente melhor carga para uma quantidade de
repeticoes, melhor 1RM estimado e melhora de desempenho com menor RPE.

**Comportamento esperado:**

- identificar a maior carga concluida para cada quantidade de repeticoes por
  exercicio
- identificar a melhor serie por volume, calculado como carga multiplicada
  pelas repeticoes daquela serie
- identificar separadamente o maior 1RM estimado, sempre rotulado como
  estimativa
- reconhecer quando a mesma carga e quantidade de repeticoes forem realizadas
  com RPE menor
- reconhecer quando a mesma carga for realizada com mais repeticoes
- mostrar recordes no resumo da sessao e no historico do exercicio
- preservar separadamente recordes observados, recordes estimados e melhoras de
  eficiencia por RPE
- exigir tecnica, amplitude, equipamento e variante de exercicio compativeis
  nas comparacoes

**Impacto esperado:** tornar o ganho de forca visivel em diferentes faixas de
repeticoes sem depender apenas do maior peso absoluto ou do volume total da
sessao.

**Criterios objetivos de conclusao:**

1. Um recorde como `maior carga para 5 repeticoes` usa repeticoes realmente
   concluidas quando esse dado estiver disponivel.
2. Recordes baseados em prescricao antiga aparecem identificados e nao sao
   tratados como equivalentes silenciosamente.
3. O sistema nao chama maior 1RM estimado de recorde real de 1RM.
4. Queda de RPE com carga e repeticoes iguais aparece como melhora de
   eficiencia, nao como aumento comprovado de forca maxima.
5. Series incompletas podem gerar recorde para a quantidade efetivamente
   realizada, mas nao para a quantidade prescrita.
6. Empates possuem regra deterministica e documentada, considerando data, RPE
   e qualidade dos dados.
7. Testes cobrem recorde por repeticoes, volume por serie, 1RM estimado,
   melhora por RPE, empate, serie incompleta e historico antigo.
8. A documentacao define cada tipo de recorde, formula usada e limitacoes.

**Riscos e decisoes pendentes:**

- definir se serao exibidos recordes para qualquer numero de repeticoes ou
  apenas faixas configuradas por exercicio
- evitar excesso de notificacoes para recordes pouco relevantes
- escolher a formula de 1RM estimado antes de ativar esse tipo de recorde
- definir como mudancas de tecnica, amplitude ou equipamento invalidam a
  comparacao historica

### Peso Corporal E Forca Relativa

**Estado parcial:** o historico temporal de peso corporal, o comando
`/peso VALOR`, a consulta `/peso`, o backup/exportacao e o indicador de peso no
dashboard foram entregues. Permanecem neste roadmap a associacao temporal com
sessoes e os calculos de forca relativa.

**Dependencia:** os indicadores de forca relativa dependem de uma referencia de
1RM testado ou estimado para o exercicio. O registro de peso corporal permanece
opcional e nao bloqueia o fluxo de treino.

**Problema observado:** a evolucao atual considera carga e volume absolutos,
mas nao permite observar como a capacidade de produzir forca muda em relacao a
massa corporal do proprio praticante.

**Comportamento esperado:**

- [x] adicionar `/peso VALOR` para registrar peso corporal em quilogramas com
  data e horario
- [x] aceitar virgula ou ponto decimal e validar limites configurados
- [x] permitir consultar o peso atual e o historico sem alterar sessoes de treino
- associar cada sessao ao registro de peso corporal mais recente disponivel na
  data, sem copiar ou reescrever silenciosamente o historico
- calcular forca relativa como `1RM de referencia / peso corporal`
- separar resultados baseados em 1RM testado daqueles baseados em 1RM estimado
- mostrar evolucao de forca absoluta e relativa por exercicio
- identificar dados ausentes ou peso corporal desatualizado em vez de preencher
  valores por interpolacao
- manter o registro normal de carga e RPE completamente inalterado

**Impacto esperado:** permitir acompanhar se o rendimento esta melhorando,
mantendo-se ou caindo em relacao ao peso corporal, inclusive durante fases de
ganho ou perda de massa.

**Criterios objetivos de conclusao:**

1. `/peso 82,5` e `/peso 82.5` registram o mesmo valor validado.
2. O peso corporal e armazenado como serie temporal, sem sobrescrever registros
   anteriores.
3. Cada indicador informa a data e a origem do peso corporal utilizado.
4. Forca relativa baseada em 1RM estimado aparece explicitamente como
   estimativa.
5. O sistema nao calcula forca relativa quando o peso esta ausente ou fora do
   prazo de validade configurado.
6. Alterar ou excluir um peso exige operacao explicita e deixa o comportamento
   historico documentado.
7. O dashboard separa peso corporal, forca absoluta e forca relativa por
   exercicio e periodo.
8. Testes cobrem formato decimal, validacao, historico, peso ausente,
   desatualizacao, associacao temporal e compatibilidade com sessoes antigas.
9. A documentacao orienta que comparacoes sejam feitas em condicoes de pesagem
   semelhantes e explica as limitacoes da razao simples.

**Riscos e decisoes pendentes:**

- definir limites de validacao e prazo para considerar um peso atualizado
- decidir se a sessao guarda uma referencia imutavel ao peso ou resolve o valor
  pela linha temporal durante a consulta
- evitar classificacoes normativas universais baseadas apenas na razao entre
  carga e peso corporal
- usar DOTS ou outra formula alometrica somente se houver levantamento,
  populacao e contexto compativeis com a formula escolhida
- definir comandos seguros para corrigir ou remover registros de peso corporal

Antes de adicionar um item:

1. confirmar que o problema foi observado no uso real
2. descrever o impacto e o comportamento esperado
3. definir um criterio objetivo de conclusao
4. avaliar riscos para o banco e o historico
5. planejar testes isolados

### App Android (PWA Instalavel)

**Ideia registrada em 2026-11-23:** ter um
app no Android alem do Telegram.

**Proximo passo:** uma PWA servida pela VPS (caminho preferido),
instalavel na tela inicial e, se for preciso um `.apk`, empacotada com
Bubblewrap ou Capacitor. Reaproveita os modulos de `limulus/` por meio de uma
API leve na VPS e le o mesmo SQLite, convivendo com o bot.

**Decisoes pendentes:** dominio com HTTPS para a VPS, forma de proteger o
acesso (o bot hoje se protege pelo chat) e se havera notificacoes push.

## Historico De Entregas

### 2026-12-02

- schema 17: a divisao A a E (5 dias) virou dois treinos de corpo inteiro, A e B.
  Em novembro houve 8 sessoes, cerca de 2 por semana, e a divisao dava perto de 5
  series semanais de peito e de costas. Com 2 treinos por semana, agora sao 8 de
  peito, 11 de costas, 6 de biceps, 6 de triceps e 3 de cada lado da coxa, porque
  o usuario nao quer foco em pernas. O agachamento e sempre o Zercher
- retorno apos pausa passou de 10 para 14 dias, para um treino perdido nao
  derrubar a carga
- jogo JRPG removido por completo (imagens, EXP, loja, chefes, missoes, Mini App
  e secao do dashboard); as tabelas do schema 16 ficam sem uso
- card com a barra a usar, o peso de cada serie por lado da barra, repeticoes e descanso; botoes
  de RPE 7 a 10; `Treino feito` no fim, sem relatorio
- entrada manual passou a ser o peso de cada lado (`10 8`), nao a carga total
- descanso so de 1 ou 2 min

### 2026-11-23

- revisao final das mensagens: `/pausa` virou a estalagem do heroi, loja do
  mercador, aquecimento com acentos, Treino B com carga e peso do corpo, portal
  do heroi no `/app`; `/peso abc` e `/cintura xyz` nao mostram mais o erro do
  Python em ingles; formatadores antigos sem uso removidos
- bestiario ampliado para 48 bases (6 por familia, 24 sprites novos) em 4
  tiers por troca de paleta programatica (`paleta_do_tier`: Elite carmesim,
  Ancestral violeta, Lendário dourado com aura), 192 inimigos; o tier sai
  entre os liberados pelo nivel (`NIVEL_DO_TIER` 1, 10, 25 e 45) com 8% de
  chance de um acima; etiqueta de tier na batalha e no encontro; galeria 6x8
  com marcadores de tier; conquistas `bestiario_24` "Domador de feras",
  `bestiario_lendario` e `bestiario_completo`; a conclusao lista os inimigos
  com o nivel de antes da sessao, para os nomes baterem com a batalha
- bestiario: 8 familias de 3 inimigos (24, com 16 sprites novos) em
  `jogo.FAMILIAS_INIMIGOS`; o grupo muscular escolhe a familia e um sorteio
  estavel por `zlib.crc32("data|exercicio")` escolhe o inimigo do dia
  (substitui `INIMIGOS_POR_GRUPO`); `estado["inimigos_derrotados"]`,
  conquistas `bestiario_12` e `bestiario_24` (tambem no Mini App), comando
  `/bestiario` e botao "📕 Bestiário" com a galeria `render_bestiario`
- level up com GIF animado (`render_level_up_gif`, `sendAnimation`) antes da
  fanfarra em audio, porque o Telegram toca animacoes sozinho mas nao som
- conclusao do treino como "🏆 TREINO CONCLUÍDO · TODAS AS QUESTS VENCIDAS!",
  com uma linha ✅ por quest (exercicio, inimigo, carga, golpe) e o
  "📊 RELATÓRIO" (Dano total, Esforço médio, Contra a última batalha igual,
  Ficaram mais fortes, Dominados, Firmes no RPE 9, Recuo tático, Recordes)
- todos os textos do bot reescritos no estilo JRPG (grimorio no `/ajuda`,
  visao do oraculo no `/prever`, missao na garagem, arsenal, treino de cada
  musculo, mapas, cronica, provisoes, peso e cintura do heroi, ritual de
  aquecimento); erros com ⚠ continuam dizendo o motivo concreto
- treino em formato de quest: cada exercicio e uma batalha contra um inimigo
  escolhido pelo grupo muscular principal (`jogo.INIMIGOS_POR_GRUPO`, com tres
  monstros menores novos: Diabrete Rúnico, Morcego de Ferro e Cogumelo Bravo);
  inicio "⚔ BATALHA INICIADA!" com imagem de encontro; cada quest enviada como
  imagem de batalha (`render_batalha`, `file_id` em cache) com o card na
  legenda e fallback em texto; card com "⚔ QUEST i/n", objetivo em golpes e
  `🎯 Golpe final`; botoes 2x2 de golpe (Leve, Certeiro, Crítico, No limite)
  gravando RPE 7 a 10 como antes; confirmacao "💥 <Golpe>!" e "✅ Quest
  completa". Substitui o card antigo (header em caixa alta, `1ª série`,
  `Total com barra`, `RPE da última série`, "⚔ Nova batalha!" e botoes
  `RPE ≤7`/`8`/`9`/`≥10`)
- jogo estilo JRPG, fases 2 e 3 (schema 16, tabelas `jogo_estado`,
  `jogo_compras` e `jogo_pausas`): classes pelo atributo dominante que evoluem
  com o nivel; atributos FOR (forca relativa nos chefes), VIG (series
  efetivas por musculo via `exercise_muscle_groups`; substituiu o HIP
  planejado) e DIS (presenca e RPE 8-9 nas ultimas 8 semanas); chefes por
  padrao de movimento com ranks Ferro a Diamante pela razao 1RM estimado /
  peso corporal; conquistas; missoes semanais de qualidade; ouro e `/loja`
  com coringa extra; `/pausa N` e `/pausa fim`; diario; comandos `/menu`,
  `/chefes`, `/semana`, `/missoes`, `/conquistas`, `/diario` e `/app`;
  secao "Ficha do personagem" no dashboard
- camada visual do jogo: telas PNG em janela de menu JRPG azul
  (`limulus/jogo_visual.py`) com pixel art original e fonte bitmap propria
  com acentos (`limulus/jogo_sprites.py`); `pillow` entrou em
  `requirements.txt`
- tela de vitoria animada por edicoes da mensagem, confete em level up ou
  semana completa, som de level up original
  (`limulus/assets/jogo/level_up.ogg`) e HUD fixado no topo do chat
- Mini App do Telegram no GitHub Pages (`docs/app/index.html`), aberto por
  `/app` com o estado no fragmento `#d=`; primeiro passo do app Android
- jogo estilo JRPG, fase 1: `limulus/jogo.py` calcula EXP, nivel, titulo e
  sequencia a partir do historico; tela de vitoria ao concluir o treino e
  comando `/perfil`
- bot mais rapido: long polling de 25 s sem pausa entre ciclos e sessao HTTP
  reaproveitada para todas as chamadas a API do Telegram
- mensagens com tom JRPG leve: header `⚔ NOME`, "⚔ Nova batalha!",
  "⚔ Batalha em andamento", "↩ Turno desfeito", "Golpe registrado! ⚔",
  confirmacao `✓ 57 kg · RPE 8 · +10 EXP`, "🏁 TREINO CONCLUÍDO" e emojis nos
  cabecalhos de `/prever`, `/ajuda`, `/volume`, `/planos`, `/dieta`, `/peso` e
  `/cintura`
- teclado de inicio renomeado para "⚔ Iniciar treino" e "🍖 Ver dieta";
  comando invalido sem sessao ativa devolve o teclado novo, trocando o antigo
  que tenha ficado no celular
- Muay Thai removido do codigo (`limulus/muaythai.py`, comandos `/mt*`,
  `/fundamentos`, `/proximo`, `/tecnicas`, `/como` e `mt_session.json`); fica no
  historico do git para voltar quando estiver de novo nos planos

### 2026-10-26

- schema 15: planos `A` a `E` de segunda a sexta, cerca de 40 min cada, foco
  em emagrecimento e definicao (empurrar, puxar, inferior, empurrar, puxar)
- `Agachamento Zercher` volta a ser o agachamento ativo; `Agachamento com barra
  nas costas` fica so no plano `Forca`, sem barra atras da nuca
- rotacao automatica A, B, C, D, E e volta para A ao concluir a sessao
- cada exercicio usa as mesmas series e reps em todos os dias, para a
  progressao por RPE nao virar conversao por repeticoes
- descansos menores para caber em 40 min: Zercher, supino reto e Terra Romeno
  2 min; supino inclinado e remada curvada 90 s
- carga mais leve e mais repeticoes para o retorno apos um mes parado por
  crise de enxaqueca: compostos 3x12 e acessorios 3x15
- progressao por RPE cautelosa: RPE 7 ou menor passa de +4 kg para +2 kg
- pausa de 21 dias ou mais volta com 80% da ultima carga (ja convertida por
  reps), arredondada para baixo em anilhas; de 10 a 20 dias segue -4 kg
- `Elevação lateral` 4x15 (60 s) no fim dos dias de empurrar `A` e `D`, para
  dar largura de ombro; feita com duas barras ocas de 40 cm, uma em cada mao,
  com carga registrada por mao (`per_hand` em `LOAD_EQUIPMENT`) e alvo inicial
  de 4 kg por mao
- foco em costas, peito e ombro, com braco direto como quinto exercicio:
  `Tríceps testa` 3x15 fecha `A` e `D` e `Rosca direta` 3x15 entra em `B` e
  `E` (60 s, barra W de 6 kg). Antes o biceps (~6-8 series
  equivalentes) e o triceps (~9) so recebiam trabalho indireto das remadas e
  dos supinos; agora cada um ganha 6 series diretas por semana. `A`, `B`,
  `D` e `E` tem 5 exercicios (cerca de 35-37 min) e `C` tem 4 (cerca de
  32 min); `Rosca inversa (barra)` fica so em `B`
- lombar menos carregada na sexta: `Remada curvada (barra)` e `Remada
  curvada alta no peito (barra)` saem de `E` e entram `Remada apoiada no banco (barras 40 cm)`
  3x12 (90 s, 14 kg por mao) e `Crucifixo invertido apoiado (barras 40 cm)` 3x15
  (60 s, 4 kg por mao), feitos deitado de brucos no banco inclinado com uma
  barra de 40 cm em cada mao (`per_hand`). As remadas curvadas ficam so na
  terca
- ajuste apos o primeiro treino `A` do retorno: supino inclinado e
  desenvolvimento falharam no ultimo set (RPE 10) com 31 e 29 kg, e o supino
  reto e a elevacao lateral tambem. A conversao de Epley a partir de cargas de
  5-8 reps superestimou a carga de 12-15 reps, somada ao mes parado e aos
  descansos de 60-90 s
- RPE 10 ou maior passa de -2 kg para -4 kg; nos exercicios com carga por mao
  (`per_hand`) a descida fica em -2 kg e a carga nao fica abaixo da barra
- pausa de 21 dias ou mais passa de 80% para 68% da ultima carga convertida
  (`RETURN_LONG_FACTOR`), o que deixa os planos `B`, `C` e `E` cerca de 15%
  mais leves no primeiro treino de cada exercicio
- alvos iniciais por mao: elevacao lateral 2 kg, remada apoiada no banco
  12 kg e crucifixo invertido apoiado 2 kg

### 2026-09-29

- schema 14: plano antigo `A` renomeado para `Forca` (inativo) e novos planos
  `A` e `B` de hipertrofia e emagrecimento, 6 exercicios cada
- rotacao automatica A/B ao concluir a sessao do plano ativo
- piramide crescente 80% -> 90% -> 100% do alvo, com RPE da serie de topo
- conversao da carga pelo 1RM estimado (Epley) quando as reps do plano mudam
- novos descansos por exercicio (3 min, 2 min, 90 s e 60 s)
- `/treinob` passou a ler os alvos de origem direto do historico
- retorno apos pausa: exercicio parado ha 10 dias ou mais volta com a ultima
  carga menos 4 kg, sem progressao por RPE

### 2026-06-25

- perfil corporal persistido com altura e idade
- calculo de IMC e relacao cintura/altura no dashboard usando as medicoes mais
  recentes
- Agachamento sumô com barra à frente passou a usar barra reta de 2,20 m e
  11 kg na montagem, preservando a carga total registrada

### 2026-06-24

- configuracao da barra reta de 2,20 m e 11 kg nos supinos, Agachamento
  Zercher, Remada curvada, Desenvolvimento em pe, Levantamento Terra Romeno e
  Remada curvada alta no peito

### 2026-06-23

- registro temporal da circunferencia da cintura pelo comando `/cintura`,
  com consulta de historico, dashboard, backup e exportacao

### 2026-06-10

- extracao em lote de frames para analise de execucao:
  `8761362 feat: extrai frames de videos locais`
- documentacao do fluxo de videos e frames:
  `2eb008a docs: documenta analise de videos por frames`
- remocao de aliases e exigencia de `/` nos comandos textuais:
  `d2957cb refactor: remove aliases de comandos`
- catalogo centralizado de comandos:
  `3f9d58e docs: centraliza catalogo de comandos`

### 2026-06-09

- alertas coerentes com a regra de RPE:
  `4b693c5 feat: contextualize training alerts`
- testes diretos das regras de treino:
  `13f0b3f test: cover training rules`
- recuperacao da sessao ativa pelo SQLite:
  `a09a605 feat: recover active training sessions`
- versionamento e migracoes do esquema:
  `fee63a4 feat: version SQLite schema`
- backup, exportacao e restauracao:
  `f8ab04b feat: add data backup tools`
- observabilidade e tratamento de falhas do Telegram:
  `b7ff6a3 feat: improve Telegram reliability`
- resumo automatico ao concluir o treino:
  `09d134b feat: summarize completed workouts`
- grupos musculares armazenados no SQLite:
  `1713401 feat: store muscle groups in SQLite`
- planos de treino selecionaveis:
  `846654f feat: add selectable training plans`
- atualizacao do dashboard pelo Telegram:
  `f92b322 feat: update dashboard from Telegram`

## Itens Fora De Prioridade

Os itens abaixo nao devem ser implementados sem uma necessidade concreta:

- criar servidor web apenas para substituir o long polling
- trocar SQLite por banco remoto
- criar aplicativo movel separado
- adicionar contas e autenticacao multiusuario
- tornar o dashboard publico

Esses itens aumentam manutencao e superficie de falha sem resolver problemas
atuais do projeto.

## Manutencao Deste Documento

Ao iniciar uma melhoria:

- registrar a decisao tecnica no documento relacionado
- criar ou atualizar testes
- atualizar `AGENTS.md`, `CLAUDE.md` e
  `.github/copilot-instructions.md` quando o comportamento ou a estrutura mudar
- revisar README, `docs/index.md` e demais guias afetados

Ao concluir:

- remover o item de `Novas Propostas`
- registrar a entrega no historico com data e commit
