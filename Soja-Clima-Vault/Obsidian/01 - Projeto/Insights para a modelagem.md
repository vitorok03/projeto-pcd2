---
tipo: projeto
status: rascunho
fonte: varredura de 10/12/2026 (vault, notebooks, código, slides e a base do commit 615641a)
criado: 2026-12-09
atualizado: 2026-12-10
tags: [modelagem]
---
# Insights para a modelagem

Varredura de tudo o que a exploração produziu: vault, `notebooks/eda/` (incluindo `eda_enso_9dez`), `src/`, `main.ipynb`, o novo `notebooks/pipeline/05_unir_bases.ipynb`, a base final versionada (`data/processed/base_final_modelagem.parquet`, commit 615641a do Vitor), o `notebooks/modelagem.ipynb` antigo e as duas apresentações ("O Pacífico e a soja" e "ENSO e Soja: testes estatísticos e área plantada").

Legenda de confiabilidade: **[testado]** = resultado com teste estatístico e checagens; **[indício]** = visto nos dados, sem teste formal; **[não confiável]** = análise com problema de método (ver seção 10); **[conferido na base]** = verificado diretamente na base nova.

## 0. A base nova (commit 615641a, "join final das bases")

- **Gerada por** `notebooks/pipeline/05_unir_bases.ipynb`, que se apresenta como o "orquestrador único". A soja agora vem da **exportação do SIDRA já agregada por microrregião** (`data/raw/dadosSidra2005_2024.csv`), ligada à malha do geobr por nome + UF (0 sem par). O caminho por município e centróide ficou só como validação cruzada no apêndice.
- **Tamanho:** 3.805 linhas, 307 microrregiões, safras **2009–2024 (16)**, 101 colunas. Cada filtro removeu: área < 100 ha, 4.115 linhas; rendimento > 6.000, 0; ano < 2009, 343.
- **Clima:** 699 estações; 146 ligações por estação substituta (até 150 km); 553 de 558 microrregiões com clima. Ficaram sem clima 5 microrregiões com soja, que somam 0,04% da produção. Isso resolve quase toda a [[Q01 Microrregiões produtoras fora da base final]].
- **Pacífico [conferido na base]:** `oni_medio` já usa out–mar, a mudança do Vitor (média de 6 meses); `soi_medio` usa set–abr (8 meses). Ainda é o **ONI**, não o RONI.
- **Solo [conferido na base]:** a mediana do carbono orgânico já entrou (`soc_0-5cm_mean` mudou de 337 para 324 em média; argila e pH iguais). Ainda falta corrigir a lista de colunas mantidas (ver seção 9).
- **Tendência:** `desvio_clima` continua **nacional**, um valor por ano.

## 1. Alvo: o que o modelo deve prever

- **[testado]** O rendimento sobe ~1,2% ao ano em 2009–2025 (GO e MATOPIBA +2,0%, PR +1,4%, MT +1,2%, MS +1,0%, RS −0,3%). Uma **reta por microrregião** descreve bem essa subida: a curva de 2º grau só ajusta melhor em 10% da área (5% seria acaso), e com curva ou média móvel os resultados se repetem.
- **[testado]** O que sobra depois da reta (anomalia, em %) **não tem padrão no tempo** (teste de sequências: 6,5% das 153 microrregiões com p < 0,05, contra 5% esperados). Então, depois de tirar a reta, as safras podem ser tratadas como independentes entre si.
- **[testado]** O kg/ha mede o clima, e não a decisão de quanto plantar: a área não cresce de forma diferente entre El Niño e La Niña (placebo, D19).
- **[indício]** A memória do rendimento some depois de tirar a tendência: a autocorrelação de 1 ano é negativa (−0,28 na série nacional). O `rendimento_lag1` do modelo antigo funcionava como substituto da tendência, e não como informação de clima.
- **Consequência:** o alvo natural é a **anomalia por microrregião** (desvio em relação à tendência da própria microrregião), e não o kg/ha bruto nem o `desvio_clima`.
  - O `desvio_clima` é **um valor nacional por ano** (na base nova vai de −323 kg/ha em 2022 a +264 em 2011): igual para todas as microrregiões, contém o próprio alvo e a tendência é ajustada com todos os anos (vazamento; ver [[Q06 Método de detrending]]). O mesmo vale para `rendimento_tendencia`. **Nenhuma das duas entra como variável.**
  - A tendência tem de ser ajustada **só com os anos de treino**.

### Decisão de 10/12: alvo em kg/ha, desvio da tendência
- **[testado] O % não deixa a variância mais homogênea.** Desvio em torno da reta de cada micro, por quartil de nível: do mais baixo ao mais alto, 488 → 239 kg/ha e 20,1% → 7,0% (Spearman nível × desvio: −0,52 em kg, −0,65 em %). As micros de rendimento baixo (Nordeste, Norte) variam mais nas duas escalas.
- **Alvo do modelo:** `rendimento − tendência`, em **kg/ha**. O % continua na EDA e nos slides, por ser mais fácil de comunicar.
- **Previsão final** = tendência(T) + desvio previsto.
- **[testado] Tendência escolhida: nível da micro + inclinação comum da UF**, ajustada só nos anos de treino. A inclinação nacional fica como reserva para UFs com poucos dados. Erro da tendência sozinha (teste 2019–2025, MAE ponderado pela área | sem peso):

  | Tendência | Ponderado | Sem peso | Viés |
  |---|---|---|---|
  | Reta por micro | 404 | 382 | +91 |
  | Reta por micro, últimos 10 anos | 415 | 392 | +97 |
  | Reta robusta (Theil-Sen) | 423 | 406 | +157 |
  | **Nível da micro + inclinação da UF** | **393** | **364** | +91 |
  | Nível da micro + inclinação nacional | 395 | 363 | +130 |

  Com só 10–15 anos por micro, um ano de seca entorta a reta própria; a inclinação da UF é mais estável e funciona com pouco histórico. Viés positivo = a tendência projeta acima do realizado nos anos recentes; o modelo de desvio não corrige um viés constante, só a variação de ano para ano.

## 2. Tamanho da amostra e validação

- **Base nova:** 16 safras (2009–2024), 3.805 linhas, 307 microrregiões. A EDA do ENSO tinha 17 (até 2025): **a safra 2024/25 ficou de fora** porque a exportação do SIDRA vai só até 2024. A PAM de 2025 já existe; vale exportar de novo até 2025.
- **Um ano de seca atinge muitas microrregiões ao mesmo tempo:** as linhas de uma mesma safra não são independentes. Na prática, há ~16 "observações" do efeito do clima de cada ano. Validar **por safra inteira** (treino nos anos anteriores, teste nos seguintes; ou deixar uma safra de fora por vez) e reportar o erro **safra a safra**.
- Pelo RONI, são 4 safras de El Niño (2010, 2016, 2019, 2024) e, sem 2025, 8 de La Niña. Uma safra extrema pode dominar (MATOPIBA 2015/16, −36%).
- **Áreas pequenas são ruidosas [conferido na base]:** Barra (BA) tem 254 kg/ha em 2017 com 433 ha. Pesar o erro pela área colhida, ou subir o mínimo de área, evita que essas linhas dominem.
- Baselines obrigatórios:
  - **tendência sozinha**: prever a reta da microrregião, ou seja, anomalia = 0;
  - **persistência**: o rendimento do ano anterior.
- Referência antiga (base de outra versão, teste ≥ 2021): persistência MAE 472 kg/ha; Ridge com efeito fixo, clima e lag 445; Random Forest 423. O `rendimento_lag1` respondia por 55% da importância.

### Decisão de 10/12: janela expansiva, teste 2019–2025
- **[testado] Baselines na janela expansiva** (dados da API do SIDRA, 1.931 linhas de teste, MAE em kg/ha, ponderado pela área | sem peso):

  | Baseline | 2019–2025 |
  |---|---|
  | Repetir o ano anterior | 519 \| 449 |
  | Reta por micro | 404 \| 382 |
  | Média dos últimos 5 anos | 397 \| 364 |

  Por ano (reta, ponderado): 2019 293 · 2020 471 · **2021 223** · **2022 685** · 2023 363 · 2024 422 · 2025 362. A diferença entre anos é o sinal do clima: reportar ano a ano.
- **A barra a bater é ~395 kg/ha, e não ~520.** O RF antigo (423) provavelmente não batia nem a tendência sozinha.
- **Como funciona:** para cada ano T de 2019 a 2025, treina com todos os anos antes de T e testa em T. Teste por ano inteiro, porque o clima de um ano atinge todas as micros juntas.
- **Por que 2019:** o primeiro treino já tem 10 anos (2009–2018); 92,8% das linhas de teste têm ≥ 5 anos de histórico; o teste inclui anos bons (2021, 2023) e ruins (2020, 2022, 2024).
- **Sem ajuste fino de hiperparâmetros** (usar os padrões), para simplificar. Se for preciso ajustar, usar 2015–2018 como janela própria, e não o teste.
- **Métricas:** MAE em kg/ha ponderado pela área colhida (principal) e sem peso, ano a ano e no total, modelo e baselines sempre nas mesmas linhas.

## 3. Clima: o que pesa no rendimento

- **[testado, nível estado/polo] Calor do verão (dez–fev) é o fator mais forte:** verão quente = rendimento menor em **todas** as regiões (ρ de −0,47 a −0,87).
- **[testado] Chuva do verão** pesa no RS (+0,61), em GO (+0,55), no PR e no MS. No MT e no MATOPIBA quase não pesa (0,07 e 0,21).
- **[testado] Chuva da primavera** (set–nov) é onde o ENSO mais mexe, mas pesa pouco no rendimento.
- **[testado] A temperatura subiu** +0,2 a +1,0 °C por década. Usar a temperatura **sem a tendência** de cada estação, senão o modelo confunde "safra recente" com "safra quente".
- **[indício]** Calor e seca andam juntos (dias secos têm menos nuvens). Num modelo linear, as duas variáveis do verão vão dividir o efeito.
- **Épocas:** a EDA validou três épocas (primavera set–nov, verão dez–fev, outono mar–abr). A base tem **4 fases com calendário fixo** a partir de 1º/set para o país inteiro (plantio 0–39 dias, vegetativo 40–89, floração/enchimento 90–129, maturação 130–240), ou seja, set–out, out–nov, dez–início de jan e jan–abr. Como a semeadura varia por região (Sul out–nov, Centro-Oeste set–out, MATOPIBA nov–dez), as fases fixas caem em momentos diferentes do ciclo real em cada região, e o verão dez–fev fica dividido entre duas fases.

### Decisão de 10/12: fases lidas como janelas do calendário
- **Código do pipeline: sem mudança.** Os nomes das colunas (`_plantio`, `_vegetativo`, `_floracao_enchimento`, `_maturacao`) continuam.
- **Na modelagem, só os rótulos de gráficos e tabelas mudam:**
  ```python
  JANELAS = {
      'plantio': 'J1: 1/set–10/out',
      'vegetativo': 'J2: 11/out–29/nov',
      'floracao_enchimento': 'J3: 30/nov–8/jan',
      'maturacao': 'J4: 9/jan–29/abr',
  }
  ```
- **Tabela de leitura por região** (no relatório e nos slides). Calendário aproximado: Centro-Oeste planta em set–out, Sul em out (até dez no RS), Nordeste/MATOPIBA em out–nov (até dez); colheita de jan a mai. O florescimento ocorre ~50–60 dias após a semeadura, e o período mais sensível à falta d'água é do florescimento ao enchimento de grãos (R1–R7; déficit em R1–R5 reduziu o rendimento em 40% num ensaio da Embrapa).

  | Região | Floração (aprox.) | O que J3 representa | Onde cai o período crítico |
  |---|---|---|---|
  | MT, GO, MS | nov–dez | floração/enchimento | J3 |
  | PR, SP, MG | dez–jan | floração | J3–J4 |
  | RS, SC, MATOPIBA | jan–fev | plantio/vegetativo | J4 |

- **Limitações a registrar:** os nomes das fases só batem com a fenologia no Centro-Oeste; a janela termina em 29/abr e a colheita no RS vai até maio.
- **Conferência da fonte (10/12): parcial.** O PDF do calendário da Conab ("Calendário de Plantio e Colheita de Grãos no Brasil", edições de 2021 e 2022) não abriu desta sessão (site bloqueado na rede). Os meses acima vêm de fontes secundárias que citam a Conab e da Embrapa; conferir os meses por estado no PDF da Conab antes de pôr nos slides.
- **[indício]** O efeito muda de região para região: o mesmo milímetro de chuva vale diferente no RS e no MT. O modelo precisa de **interação com a região** (polo ou estado) ou de árvores.
- **Candidatas promissoras, ainda não validadas** (vistas no `feature_engineering_e_insights`, mas contra o `desvio_clima` nacional; ver seção 10): graus-hora acima de 30 °C, dias acima de 35 °C, déficit de pressão de vapor (VPD) alto e índices de seca (SPI/SPEI, balanço hídrico). Fazem sentido físico e devem ser **refeitas contra a anomalia por microrregião**.
- **Testadas sem efeito:** choque térmico (variação brusca da máxima), vento forte na colheita, chuva na colheita, chuva no ano anterior e lags do clima (−0,02). Geada em março no Sul teve um único caso.

## 4. ENSO e índices do Pacífico

- **[testado] Usar o RONI, e não o ONI:** depois de 2010 o ONI fica "quente demais" (+0,2 °C nos anos 2010, +0,4 °C nos 2020) e muda a fase de 4 das 20 safras. A base nova ainda só tem o ONI.
- **[testado]** O ENSO age pelo clima da própria época: calor do verão no Centro-Norte (+0,7 a +0,8 °C no El Niño) e chuva no Sul. MT −9 e GO −7 pontos (El Niño − La Niña, FDR q = 0,034); MATOPIBA na mesma direção, mas dependente de 2015/16; RS, PR e MS sem efeito no rendimento.
- **[testado] Sem atraso escondido:** a varredura de defasagens ("Cerrado com 7 meses") não se confirmou.
- **[testado] O RONI de jun–ago já antecipa a safra** (0,95 com a primavera, 0,86 com o verão). É a variável a usar se o modelo tiver de prever **antes do plantio** ([[Q05 Defasagem dos índices ONI e SOI]]).
- **Consequências para o modelo:**
  - O índice é **um valor por ano**: fica confundido com tudo o que muda de ano para ano.
  - Com as variáveis de clima da safra no modelo, o RONI da própria safra acrescenta pouco, porque o efeito dele passa pelo clima.
  - Ele só aparece com **interação com a região** (sinal oposto no Sul e no Centro-Norte; na média nacional o efeito se cancela, ρ = −0,07).
- A janela out–mar do Vitor (meses do meio dos trimestres que cabem em set–abr) vale também para o RONI.

## 5. Solo

- Solo é **fixo no tempo**: explica diferenças de nível entre microrregiões, e não a variação de um ano para outro. Num modelo com efeito fixo de microrregião ele é redundante ([[D13 Solo como covariável estática]]).
- **[testado]** As camadas de profundidade são quase cópias da 0–5 cm (correlação ~1). Argila, areia e silte somam 1000 g/kg. A análise de componentes principais (PCA) mostra 2–3 eixos independentes: físico (56%: arenoso e denso contra argiloso e com carbono) e químico (17%: CTC e pH).
- **[conferido na base]** A mediana do carbono orgânico entrou. Mas a base tem **37 colunas de solo**, e não as 7 previstas: o arquivo de solo novo traz 13 propriedades em 6 camadas, e a função que descarta as redundantes só reconhece 8 prefixos. `cfvo`, `nitrogen`, `ocd`, `ocs`, `wv0010` e `wv1500` passam em todas as profundidades (ver seção 9).
- Os nomes continuam terminando em `_mean` mesmo quando o valor é a mediana (`soc`, `nitrogen`).
- Uso possível: em modelos sem efeito fixo, ou em **interação** com o clima (argila × chuva do verão, retenção de água). A "curva em U" com pico em ~943 mm é **[não confiável]** (calculada contra o `desvio_clima` nacional).

## 6. Área plantada

- **[testado]** No MT, em GO e no MATOPIBA, área acima da curva da microrregião vem com kg/ha um pouco menor (ρ −0,17, −0,26 e −0,13), provavelmente por terra nova. É uma variável de controle possível nessas regiões (área em relação à curva de 2º grau da microrregião).
- **[testado]** A área plantada é registrada igual à colhida em ~87–90% dos casos: perda de área por seca não aparece na PAM, e sim no kg/ha.

## 7. Qualidade dos dados que afeta o modelo

- **[conferido na base] Safras sem clima:** 16% das linhas não têm clima da safra inteira, porque toda estação da microrregião ficou abaixo de 80% de completude. O buraco se concentra em **2021 e 2022**:
  - 2022: 108 de 230 linhas sem clima, **40% da área**; no **MT, 92%** das linhas; 2021: 24% da área.
  - É justamente a seca de La Niña de 2021/22, o pior ano da série.
  - O limiar de 80% vale para os **241 dias** da safra: um buraco de 2 meses numa estação derruba a safra inteira. A EDA do ENSO exigia 80% dos dias **por mês** e por isso tinha o MT em 2022.
  - **[conferido nos dados] A causa é a própria rede do INMET, e não o pipeline.** Estações com chuva em dezembro: Brasil 556 (2019) → 341 (2021) → 471 (2022); MT 38 → **4** → 33. A rede encolheu de meados de 2020 até o início de 2022. Nenhuma correção de código recupera esses dados.
  - **[conferido, contra todas as linhas do SIDRA] Cobertura com clima nas 4 fases:** 60–73% das linhas e 72–87% da área nos anos normais; 2021, 54% e 59%; **2022, 35% e 43%**. Da área total 2009–2024: 6,9% fica fora da base (sem clima em fase nenhuma), 18% tem alguma fase faltando (cada fase falta em 7–10% da área, em linhas diferentes) e 75% tem as 4 fases.

### Decisão de 10/12: aceitar e documentar o buraco de 2021–2022
- **Treino:** só linhas com clima, **sem imputação**. Imputar inventaria clima justamente na seca; deixar o modelo usar o "vazio" faria dele um sinal de "é 2021/2022".
- **Teste, duas avaliações:**
  - **A (principal):** só as linhas com clima, com modelo e baselines nas mesmas linhas. Mede o que o clima acrescenta.
  - **B (uso real):** onde não há clima, a previsão é a tendência. Mede o desempenho sobre todas as linhas.
- Na tabela por ano, uma coluna com a % da área coberta e uma nota em 2022: "só 43% da área tem clima, por falha da rede do INMET".
- Alternativa estrutural, fora do prazo: chuva em grade (CHIRPS), que também resolveria zeros falsos e estações substitutas.
- **[conferido na base] Zeros falsos:** 26 safras com **0 mm de chuva na safra inteira**, 21 delas com completude ≥ 80% (por exemplo, Presidente Dutra-MA e Chapadas do Alto Itapecuru-MA em 2023 e 2024; Colíder-MT em 2009 e 2010). Há ~100 zeros por fase. É falha do pluviômetro gravada como 0 mm, que o pipeline não descarta.
- **[conferido na base] Mínimas suspeitas:** 54 linhas com mínima abaixo de 0 °C, incluindo Parecis (MT) com −5,5 °C em 2018. Verificar o sensor antes de usar `temp_min_anual`.
- **Completude média e taxas:** a `completude` da microrregião é a média entre estações, incluindo as que ficaram abaixo de 80%. Em 188 linhas a completude está abaixo de 0,8 mas a chuva vem de uma estação boa. Como `n_dias_validos` = completude × 241, as taxas por dia (`taxa_chuva_diaria`, `fracao_dias_secos`, `gdd_medio_diario`) saem infladas nesses casos.
- **Estações substitutas:** 146 ligações de microrregiões sem estação à estação mais próxima (até 150 km, [[D06 Distância máxima de 150 km]]). A EDA do ENSO não usou esses casos. A base não guarda a coluna `origem`, então não dá para separar depois.
- **Extremos entre estações:** a máxima e a mínima absolutas da microrregião são o max/min entre estações. Elas crescem com o número de estações (1 a 12 por microrregião, média 1,4), que aumentou ao longo dos anos.

## 8. Inconsistências no código e no repositório

| # | Inconsistência | Onde | Efeito |
|---|---|---|---|
| 1 | Dois orquestradores: `main.ipynb` (soja por município, grava **CSV**) e `05_unir_bases` (soja por microrregião, grava **parquet**). O README ainda aponta o `main.ipynb` | raiz, README | não fica claro qual base é a oficial |
| 2 | Tudo o que lê a base procura o **CSV**: `carregar_base_final`, `eda_enso_9dez`, `feature_engineering_e_insights`. A base nova é **parquet** | `merge.py`, notebooks | os notebooks não leem a base nova sem mudança |
| 3 | O texto do `05` diz que a saída é `base_final_modelagem.csv`, e a seção 3 fala em Pacífico "de setembro a abril"; o código grava parquet e o ONI já usa out–mar. A conferência do Pacífico (célula 9) também confere set–abr | `05_unir_bases` | documentação desatualizada; aviso de "meses incompletos" enganoso |
| 4 | `selecionar_colunas_solo` só remove 8 prefixos; com o arquivo de solo novo, 37 colunas de solo ficam na base | `merge.py` (`_PREFIXOS_SOLO`) | colinearidade entre camadas volta |
| 5 | A etapa 03 grava `solo_microrregioes_limpo2.parquet`, mas o `05` lê `solo_microrregioes_limpo.parquet` (substituído à mão no commit) | etapa 03, `05` | rodar o pipeline do zero não reproduz a base |
| 6 | A soja vem de `data/raw/dadosSidra2005_2024.csv`, exportação manual que não está no repositório e termina em 2024 | `05` | não reprodutível; perde a safra 2025 |
| 7 | O `.gitignore` deixou de ignorar `data/processed/`. Um `git add .` passaria a incluir o `clima_diario.parquet` e outros arquivos grandes (o GitHub recusa arquivos acima de 100 MB) | `.gitignore` | risco no próximo commit |
| 8 | Limiar de completude sobre a safra inteira (241 dias), em vez de por mês ou por época | `agregacao.py` | perde 40% da área em 2022 |
| 9 | Zeros falsos de chuva não são descartados | `agregacao.py` | chuva 0 mm em safras inteiras |
| 10 | `n_dias_validos` = completude média × 241 | `merge.py` | taxas por dia infladas |
| 11 | `desvio_clima` nacional, com tendência ajustada em todos os anos | `merge.py` | vazamento se usado no modelo |
| 12 | Nomes `_mean` em colunas que agora são mediana; nomes `*_anual` em colunas que são da safra | `solo.py`, `merge.py` | confusão na leitura |
| 13 | `notebooks/modelagem.ipynb` lê `base_inmet_sidra.parquet` e colunas que não existem mais | notebook | precisa ser reescrito |

## 9. Mudanças antes de modelar, em ordem (revisado em 10/12)

1. **Orquestrador:** `05_unir_bases` é o oficial e a base é **parquet**. O `main.ipynb` vira um roteiro sem lógica própria (roda os notebooks do pipeline em ordem e mostra um resumo da base); o README continua apontando para ele. Ajustar `carregar_base_final` e os notebooks que leem CSV. Combinar com o Vitor. Itens 1, 2 e 3 da tabela.
2. **Zeros falsos de chuva** (regra da EDA do ENSO) e **filtro de valores plausíveis** da mínima diária. Item 9.
3. **Completude:** manter o limiar por fase que já existe (a regra mês a mês não é necessária) e corrigir as 188 linhas da safra inteira abaixo de 0,8; preferir taxas (mm/dia) a somas. Itens 8 e 10.
4. **RONI:** `roni_medio` out–mar como principal; ONI só para comparação. O RONI de jun–ago só seria preciso para a versão "agosto", que ficou de fora.
5. **Coluna `origem`** (estação própria ou substituta). As substitutas entram no modelo.
6. **Soja pela API do SIDRA (2005–2025)**, por código da micro, com nova tentativa e cache. **Testado e funcionando, mas aguarda confirmação** antes de mudar o pipeline. O clima diário vai até set/2026, então a safra 2025 tem clima.
7. **Solo:** corrigir a etapa 03 (nome do arquivo). A seleção de colunas fica para a modelagem (não reduzir agora). Itens 4 e 5.
8. **Rever o `.gitignore`** com o Vitor antes do próximo commit. Item 7.
9. **Reescrever `notebooks/modelagem.ipynb`**, com as funções em `src/soja_clima/modelagem.py` e testes (seção 11). Itens 11 e 13.

## 10. Análises a refazer antes de usar

O `feature_engineering_e_insights.ipynb` compara variáveis de cada microrregião com o **`desvio_clima` nacional**: o eixo Y só tem ~16 valores distintos (as faixas horizontais nos gráficos), e a autocorrelação "por microrregião" sai idêntica nas 5 microrregiões. Além disso, algumas contagens passam do possível, como até 160 dias de chuva e 440 dias sem chuva nos 61 dias de mar–abr. Isso sugere que somam dias de várias estações, o mesmo erro do [[P11 Soma entre estações multiplicava a chuva]]. As conclusões desse notebook (VPD, molhamento foliar, solo × chuva, chuva por UF, clusters) são hipóteses a refazer, e não resultados.

O clustering (K-means) também foi testado na EDA do ENSO para dividir o país e deixado de fora: o resultado dependia da variável usada.

## 11. Plano da modelagem (revisado em 10/12)

Pergunta: **o clima (local e global) melhora a previsão do rendimento em relação à tendência?**

1. **Baselines:** tendência (nível da micro + inclinação da UF), média dos últimos 5 anos e persistência.
2. **Modelo de fim de safra:** alvo = desvio da tendência (kg/ha); variáveis = clima das janelas J1–J4, RONI out–mar, solo e região. Dois modelos com os padrões do scikit-learn: **Ridge** (com interações clima × região) e **gradient boosting**.
3. **Validação:** janela expansiva, teste 2019–2025, avaliações A e B (seção 7), MAE ponderado e sem peso, ano a ano.
4. **Se sobrar tempo:** treinar de novo sem o clima local e sem o ENSO, para ver quanto o erro piora (local × global). A versão "previsão em agosto" ficou de fora.

Funções em `src/soja_clima/modelagem.py`, com testes:
- `ajustar_tendencia(treino)` e `prever_tendencia(df)`;
- loop por ano de teste: ajusta a tendência com os anos < T, alvo = rendimento − tendência, treina, prevê tendência(T) + desvio previsto;
- `avaliar(...)`: MAE ponderado e sem peso por ano, com a % da área coberta.

## 12. Decisões de 10/12 e o que ainda falta decidir

**Decidido:** orquestrador `05` e `main` como roteiro · alvo em kg/ha, desvio da tendência (nível da micro + inclinação da UF) · teste 2019–2025 em janela expansiva, sem ajuste fino · baseline + modelo de fim de safra · 2021–2022: aceitar e documentar (avaliações A e B) · substitutas entram, com `origem` · RONI · solo inteiro por enquanto · fases lidas como janelas J1–J4.

**Ainda falta decidir:**
- Confirmar a troca da soja para a API do SIDRA (acrescenta a safra 2025).
- Liberar as correções do pipeline (itens 2 a 5 da seção 9) e combinar com o Vitor o que cada um mexe em `src/`.
- **Quais janelas entram:** exigir as 4 deixa 75% da área no treino; cada janela falta em 7–10% da área, em linhas diferentes. Usar só as janelas que mais pesam (verão: J3–J4) aumenta a cobertura.
- **Região para as interações:** os 6 polos da EDA, o estado ou a macrorregião. Os polos não cobrem todas as micros.
- **Temperatura como anomalia** em relação à climatologia da micro, calculada só com anos de treino: recomendado, falta confirmar.
- Conferir no PDF da Conab o calendário por estado antes de pôr a tabela de janelas nos slides.

## 13. Implementado em 10/12 (sem commit, branch local `modelagem-laura`)

Cada decisão, com o porquê e as alternativas, está numa nota própria:

| Nota | O que mudou |
|---|---|
| [[D20 Zeros falsos de chuva]] | meses de 0 mm marcados como ausentes, comparando com as vizinhas; estação-safras com 0 mm: 116 → 3 |
| [[D21 Extremos de temperatura]] | mínimas/máximas fora de Q1 − 4·IQR / Q3 + 4·IQR da estação-mês viram ausentes (785 + 209 dias) |
| [[D22 Completude por variável e totais estimados]] | chuva com completude própria; somas como totais estimados (**revisa a D04**) |
| [[D23 RONI como índice principal]] | `roni_medio` out–mar (**atualiza a D14**) |
| [[D24 Coluna origem]] | `origem`: própria, substituta ou sem estação |
| [[D25 Soja pela API do SIDRA]] | soja 2005–2025 pela API, com cache, ligada pelo código |
| [[D26 Base com todas as linhas de soja e todo o solo]] | left join (`tem_clima`), solo inteiro, `05` oficial em parquet, `main` como roteiro |
| [[D27 Alvo desvio da tendência em kg por ha]] | alvo e tendência (nível da micro + inclinação da UF) |
| [[D28 Validação em janela expansiva e avaliações A e B]] | validação, baselines e métricas |
| [[D29 Modelos, janelas e buraco de 2021-2022]] | Ridge e boosting, janelas, temperatura sem tendência, sem imputação |

**Custo conhecido:** com os zeros falsos ausentes, a chuva das janelas fica ausente em mais linhas: a área com clima nas 4 janelas (2009–2024) caiu de 75% para 66%. Essas linhas tinham um mês falso de 0 mm.

**Para combinar com o Vitor:** os notebooks de EDA (`eda_soja`, `eda_correlacao_anomalias`, `feature_engineering_e_insights`, `eda_enso`, `eda_enso_9dez`, `eda_clima_horario_diario`) ainda leem `base_final_modelagem.csv`, que não existe mais; e a base agora tem linhas sem clima (`tem_clima`).

## 14. Primeiros resultados (10/12)

Detalhes em [[Q07 Modelos e resultados]]. Resumo (avaliação A, MAE ponderado, 2019–2025): tendência 405 kg/ha → Ridge 356 → boosting 348; só o verão (J3–J4): boosting **339** (−16%). O ganho vem dos anos ruins (2020, 2022, 2023, 2024). Tirar o RONI não muda nada; o RONI sozinho quase não ajuda.

**Modelo simples final ([[D30 Modelo simples final]], revisto em 11/12 na [[D31 Calor como dias acima de 32 °C]]):**
- boosting de profundidade 2 com 3 variáveis: chuva em J3 e dias com máxima ≥ 32 °C em J3 e J4, sem UF;
- **314 kg/ha** contra 401 da tendência (−22%), batendo a tendência nos 7 anos;
- avaliação B: 329 contra 393;
- o modelo de 10/12 (dia mais quente + UF) errava 335.

**Leitura do modelo (11/12):**
- ganho de **87 kg/ha, IC 95% de 32 a 156** (bootstrap de anos);
- **previsão em janeiro** (só J3): 328 contra 401, ~85% do ganho, 3–4 meses antes da colheita;
- importância fora da amostra: chuva J3 46 > dias de calor J4 30 > dias de calor J3 24;
- subestima secas extremas (2022) e piora em micros pequenas.
- UF, RONI e solo têm efeito na EDA, mas acrescentados ao modelo final pioram o MAE de +3 a +14 kg/ha: solo e UF explicam ~46% do nível das micros e 0% do desvio do ano; o RONI age pelo clima local.

**Avaliação honesta (11/12):** o ganho é real mas modesto: erro de 12% → 10% da produtividade (6,7 → 5,2 sacas/ha); o clima explica 43% do desvio de cada ano. Cinco tentativas de melhorar (restrição de sentido, alvo em %, modelo linear, linear + árvores, dias secos) não passaram a regra de ≥ 10 kg/ha ([[D30 Modelo simples final]], seção "Tentativas de melhorar"). O limite está nos dados de clima, não no modelo.

**Próximos passos possíveis:** umidade do solo ou dados de satélite; estações mais próximas das lavouras; alvo em % da tendência se houver mais anos de seca; limiar de 70% na chuva.

Relacionado: [[D03 Alvo é o rendimento]] · [[D04 Limiar de completude de 80 por cento]] · [[D08 Validação temporal e baselines]] · [[D13 Solo como covariável estática]] · [[D14 Índices do Pacífico ONI e SOI]] · [[D15 Tendência tecnológica e detrending]] · [[D19 Testes estatísticos e área plantada no rendimento]] · [[Q01 Microrregiões produtoras fora da base final]] · [[Q05 Defasagem dos índices ONI e SOI]] · [[Q06 Método de detrending]] · [[Q07 Modelos e resultados]] · [[Pontos de atenção do código]]
