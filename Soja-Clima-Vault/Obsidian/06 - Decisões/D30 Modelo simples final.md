---
tipo: decisao
id: D30
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
atualizado: 2026-12-11
tags: [decisao, modelagem]
---
# D30: Modelo simples final

## Decisão (revista em 11/12, ver [[D31 Calor como dias acima de 32 °C]])
Para a entrega, o modelo é:
- **alvo:** desvio do rendimento em relação à tendência (nível da microrregião + inclinação da UF, ajustada só no treino; [[D27 Alvo desvio da tendência em kg por ha]]);
- **modelo:** `HistGradientBoostingRegressor` com **100 árvores de profundidade 2**, passo 0,05, folhas com ≥ 40 linhas e penalidade L2 = 1 (`PARAMETROS_BOOSTING_SIMPLES`);
- **variáveis:** só **3 de clima**:
  - chuva total em J3 (30/nov–8/jan);
  - dias com máxima ≥ 32 °C (sem tendência) em J3 e em J4 (9/jan–29/abr).
- Sem UF, sem RONI, sem solo.
- No código: `modelagem.CONFIG_MODELO_FINAL`.

## Regra de escolha
4 rodadas curtas de teste → diagnóstico → ajuste, sempre com a mesma validação ([[D28 Validação em janela expansiva e avaliações A e B]]). Se um modelo mais complexo ganhasse por menos de ~10 kg/ha de MAE ponderado, ficava o mais simples.

## Rodadas (avaliação A, MAE ponderado pela área, 2019–2025; tendência = 404)
1. **Ridge com/sem interações, boosting padrão e raso (profundidade 3), com/sem solo, 4 janelas × verão.** O verão foi igual ou melhor que as 4 janelas em todos os modelos. Boosting raso: 337 com solo, 344 sem solo (diferença de 7) → sem solo. Ridge simples: 362–364 (fora da margem). Ridge com interações: 355–363, com centenas de variáveis.
2. **Profundidade 3 × 2; com e sem RONI; 5 × 3 variáveis por janela.** Tudo entre 341 e 351. Sem RONI: 341 (o RONI não ajuda). Profundidade 2 com 3 variáveis: 342.
3. **Profundidade 2 com 3 e 2 variáveis, com e sem RONI; Ridge simples com as mesmas variáveis.** 3 variáveis com RONI 342, sem RONI 339; **chuva + temperatura máxima (dia mais quente) em J3 e J4, com UF: 335** (modelo de 10/12); Ridge simples 357–359.
4. **(11/12) Como medir o calor e o que tirar.** Dias com máxima ≥ 32 °C ganharam da temperatura máxima nas duas janelas (2015–2018: 286 × 303; 2019–2025: 327 × 335). Sem a chuva de J4 e sem a UF, empate na avaliação B (soma das duas janelas 626 × 626) → **3 variáveis, sem UF**. Detalhes na [[D31 Calor como dias acima de 32 °C]].

## Resultado do modelo final (2019–2025)
| Ano | Tendência | Modelo final | Modelo de 10/12 |
|---|---|---|---|
| 2019 | 258 | 253 | 265 |
| 2020 | 453 | 376 | 364 |
| 2021 | 255 | 242 | 235 |
| 2022 | 870 | 533 | 629 |
| 2023 | 348 | 198 | 279 |
| 2024 | 424 | 332 | 352 |
| 2025 | 357 | 348 | 326 |
| **Total (ponderado \| sem peso)** | **401 \| 362** | **314 \| 330** | 335 \| 338 |

- A tabela usa a avaliação A: as 1.283 linhas com as 3 variáveis.
  - O modelo de 10/12 foi avaliado nas suas 1.190 linhas, onde a tendência erra 404.
  - O modelo novo cobre mais linhas porque não precisa da chuva de J4.
- **Avaliação B** (todas as 1.933 linhas; 74% da área com clima): tendência 393 | 363, modelo **329 | 342**.
- **Ponderado pela área, bate a tendência nos 7 anos.**
- **Sem peso, bate em 5 dos 7.** Fica pior em 2021 (285 × 276) e 2025 (305 × 287): o ganho está nas micros grandes.
- **Por origem do clima:** estação própria 402 → 315; substituta 376 → 300.
- **Outras métricas** (ponderadas, avaliação A), tendência → modelo:
  - RMSE 579 → 439;
  - MAPE 17,8% → 12,9%;
  - viés +93 → +53 kg/ha;
  - R² do desvio em relação à tendência 0 → 0,43.

## Leitura do modelo (notebook de modelagem, seções 6.2–6.4)
- **Previsão antecipada:** só com o clima até 8/jan (J3), o mesmo modelo erra **328** contra 401 da tendência, nas mesmas 1.283 linhas do modelo final (314). Em todas as 1.395 linhas com clima em J3: 329 contra 399. ~85% do ganho já existe em janeiro, 3–4 meses antes da colheita, quando ainda não há estimativa do IBGE ou da Conab.
- **Incerteza:** bootstrap de anos inteiros (os erros de um mesmo ano andam juntos). Ganho do modelo final: **87 kg/ha, IC 95% de 32 a 156**. Versão de janeiro: 71 (15 a 133).
- **Importância fora da amostra** (quanto o MAE ponderado sobe ao embaralhar a variável dentro do ano):

| Variável | Aumento do MAE (kg/ha) |
|---|---|
| chuva em J3 | 46 |
| dias de calor em J4 | 30 |
| dias de calor em J3 | 24 |

- **Efeitos (dependência parcial, modelo treinado com 2009–2024):**
  - abaixo de ~120 mm em J3, o desvio cai até ~−300 kg/ha; acima de ~170 mm, o efeito é plano;
  - ~10 dias de calor acima do normal em J3 custam ~200 kg/ha;
  - ~20 dias acima do normal em J4 custam ~200 kg/ha.

## RONI, solo e UF: efeito na EDA, nenhum ganho no modelo (seção 6.5)
Na EDA as três variáveis mostraram efeito: o RONI (La Niña custa ~9 pontos de rendimento relativo em MT e ~7 em GO; [[D19 Testes estatísticos e área plantada no rendimento]]), o solo e a UF (cada um explica ~46% do **nível** médio das micros).

Mas o alvo do modelo já desconta o nível de cada micro (a tendência). Solo e UF explicam **0%** do desvio de cada ano (R² 0,0), e o efeito do RONI chega pelo clima local, que já está no modelo.

Teste: o modelo final com cada uma acrescentada, nas linhas com RONI (MAE ponderado, avaliação A):

| Variante | 2015–2018 | 2019–2025 |
|---|---|---|
| Modelo final (sem as três) | **291** | **314** |
| + UF | 289 | 319 |
| + RONI | 304 | 328 |
| + solo | 294 | 317 |
| + as três | 298 | 326 |

- Sem peso, o padrão é o mesmo: final 320 | 330, as três 325 | 335.
- Todas pioram de +3 a +14 kg/ha. A única exceção é a UF em 2015–2018 (−2), que é ruído.
- Por isso as três ficam fora. A conclusão é que "importam para o nível, não para o desvio do ano".

## Tentativas de melhorar (seção 6.6, 11/12)
O modelo ainda erra ~10% da produtividade (314 kg/ha ≈ 5,2 sacas/ha; a tendência erra 12%, 401 kg/ha) e prevê só ~40% da queda de 2022. Testamos 5 mudanças baratas. A regra foi fixada **antes** de rodar: entra só se o MAE ponderado (A, mesmas linhas) cair ≥ 10 kg/ha em 2019–2025 sem piorar mais de 5 em 2015–2018.

| Variante | 2015–2018 | 2019–2025 | só 2022 |
|---|---|---|---|
| Modelo final | 291 | 314 | 533 |
| Monotônico (chuva só ajuda, calor só atrapalha) | 280 | 313 | 530 |
| Alvo relativo (desvio em % da tendência) | 289 | 312 | 472 |
| Linear (Ridge, extrapola) | 290 | 348 | 732 |
| Linear + boosting nos resíduos | 283 | 315 | 536 |
| Linear + boosting monotônico | 276 | 322 | 540 |
| + dias secos J3/J4 (nas mesmas linhas) | 302 → 286 | 318 → 329 | — |

- **Nenhuma passa a regra; o modelo final fica.**
- Nem o modelo linear, que pode extrapolar, acerta 2022. O limite está na informação (3 números de clima por estação, rede esparsa, sem umidade do solo), não no tipo de modelo.
- O alvo relativo ajuda nas secas (2022: 533 → 472), mas só −2 no total: candidato se houver mais anos de seca para testar.

## Casos especiais: padrões nos extremos (seção 6.7)
Teste 2019–2025, avaliação A, ponderado pela área; extremos = 10% das linhas.

| Condição no verão | % área | Desvio real | Desvio previsto | MAE tendência | MAE modelo |
|---|---|---|---|---|---|
| Seca: chuva J3 ≤ 83 mm | 9% | −988 | −595 | 1.128 | 706 |
| Seca + calor (J3 ≥ p75) | 4% | −1.260 | −802 | 1.344 | 859 |
| Calor J3 ≥ 28 dias | 7% | −402 | −396 | 518 | 428 |
| Chuva J3 ≥ 433 mm | 9% | +165 | +113 | 207 | 142 |
| Sem extremo | 73% | +2 | +38 | 338 | 287 |

- **O ganho vem dos extremos.** Nas secas o modelo acerta a direção, mas prevê ~60% da queda; excesso de chuva não prejudica.
- **2022 por UF** (real × previsto): RS −1.457 × −764; PR −1.581 × −512; MS −1.323 × −500 (chuva J3 nas estações com mediana de 196 mm). GO e BA ficaram acima do normal, e o modelo acertou a direção.

## Por quê
- Bate com a EDA: o **calor e a chuva do verão** são os fatores mais fortes; a primavera pesa pouco; o ENSO age pelo clima local ([[D19 Testes estatísticos e área plantada no rendimento]]).
- Profundidade 2: cada árvore combina no máximo duas variáveis (ex.: calor × chuva), o que é fácil de explicar.
- Dias de calor medem o estresse térmico que importa para a soja e são mais estáveis que o dia mais quente ([[D31 Calor como dias acima de 32 °C]]).

## Limitações e cuidados
- **Secas extremas ainda são subestimadas**, mas menos que antes. Em 2022 o rendimento ficou em média 673 kg/ha abaixo da tendência; o modelo previu ~280 kg/ha dessa queda (ficou 392 acima; o de 10/12 previa ~145). Árvores não extrapolam além do pior caso visto no treino.
- **Micros pequenas:** sem peso, o modelo fica pior que a tendência em 2021 e 2025, porque o treino é ponderado pela área. Misturar modelo e tendência não melhora o erro ponderado.
- **Seleção:** as rodadas 1–3 olharam só 2019–2025. A rodada 4 usou também 2015–2018, que deixou de ser independente. As diferenças entre as melhores alternativas (≤ 16 kg/ha numa janela) são pequenas perto da distância para a tendência (50–90 kg/ha).
- Só 7 anos de teste, e 2022 tem pouca área com clima.
- O RONI fica fora do modelo, mas o resultado "o RONI não acrescenta ao clima local" é um achado do projeto (seção acima).

Relacionado: [[D29 Modelos, janelas e buraco de 2021-2022]] · [[D31 Calor como dias acima de 32 °C]] · [[Q07 Modelos e resultados]]

## Cobertura do clima em 2022 e RONI no modelo de janeiro (11/12)

- Área colhida com as 3 variáveis do modelo, por safra: 80–91% em 2015–2020 e 2023–2024, **56% em 2021, 46% em 2022**, 73% em 2025. No MS, 62% em 2022 (≈100% nos outros anos).
- Estações do INMET com dados (`clima_diario.parquet`): 575 (2019T4) → 346 (2021T3, mínimo) → 369 (2022T1) → 532 (2023T4). A queda foi temporária e pegou o verão da safra 2022. O INMET reconheceu falhas na rede. Reportagens atribuem o problema a dificuldades de manutenção na pandemia e a cortes de orçamento.
- Modelo de janeiro (só J3) com RONI, erro ponderado: 311 → 333 (2015–18) e 329 → 346 (2019–25). O RONI piora até o modelo com menos clima. Isso reforça que o efeito do ENSO chega pela chuva e pelo calor já medidos.
