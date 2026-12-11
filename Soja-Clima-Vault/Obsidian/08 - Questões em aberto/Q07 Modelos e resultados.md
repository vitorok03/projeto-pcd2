---
tipo: questao
id: Q07
status: respondida
fonte: sessao-2026-12-10
tags: [questao]
---
# Q07: Modelos e resultados


## Pergunta
Que modelos foram treinados e como se comparam ao baseline?

## Contexto
Desenho: persistência, Ridge com efeito fixo, Random Forest ([[D08 Validação temporal e baselines]]). O `main.ipynb` termina na base final; nenhum notebook de modelagem foi lido, e os resultados reais não estão registrados aqui.

## A registrar
Tabela com modelo, MAE, RMSE (kg/ha), ano de corte, nº de linhas de treino/teste e os sinais dos coeficientes climáticos.

## Resultados da rodada de 10/12/2026

`notebooks/modelagem.ipynb`, base regerada pelo `05` (4.663 linhas, safras 2009–2025). Teste em cada ano de 2019 a 2025, janela expansiva. MAE em kg/ha, **ponderado pela área | sem peso**.

**Avaliação A** (só linhas com clima; mesmas linhas para todos os métodos):

| Método | 4 janelas (1.025 linhas) | Verão J3–J4 (1.190 linhas) |
|---|---|---|
| Persistência | 530 \| 468 | 527 \| 457 |
| Média dos últimos 5 anos | 403 \| 370 | 404 \| 369 |
| Tendência | 405 \| 373 | 404 \| 369 |
| Ridge | 356 \| 351 | 356 \| 352 |
| Boosting | 348 \| 349 | **339 \| 339** |

**Avaliação B** (todas as 1.933 linhas; sem clima, a previsão é a tendência): tendência 393 | 363; boosting 357 | 351 (4 janelas) e **349 | 345** (verão, 69% da área com clima).

**Por ano** (A, 4 janelas, ponderado; tendência → boosting): 2019 254 → 275 · 2020 485 → 423 · 2021 266 → 274 · **2022 783 → 652** · 2023 386 → 283 · 2024 435 → 359 · 2025 362 → 294. O boosting bate a tendência em 5 de 7 anos; o ganho está nos anos ruins.

**Local × global** (A, 4 janelas, ponderado): local + global 356 (Ridge) / 348 (boosting); só local 355 / 348; só global (RONI + solo) 395 / 426. O RONI não acrescenta nada quando o clima local está no modelo.

**Leitura:** o clima local reduz o erro em 12–16% em relação à tendência nas linhas com clima; o efeito do ENSO passa pelo clima local (como a EDA previa). Cuidados: só 7 anos de teste; 2022 tem só 34% da área com clima nas 4 janelas.

Decisões: [[D27 Alvo desvio da tendência em kg por ha]] · [[D28 Validação em janela expansiva e avaliações A e B]] · [[D29 Modelos, janelas e buraco de 2021-2022]]

## Modelo simples final (4 rodadas de ajuste, 10 e 11/12/2026)
Boosting de profundidade 2 com só 3 variáveis de clima, sem UF:
- chuva total em J3;
- dias com máxima ≥ 32 °C em J3 e J4.

Resultados:
- **avaliação A:** **314 | 330** (ponderado | sem peso) contra 401 | 362 da tendência, nas 1.283 linhas com essas variáveis. Bate a tendência nos 7 anos, ponderado;
- **avaliação B:** **329 | 342** contra 393 | 363;
- **ganho:** 87 kg/ha, IC 95% de 32 a 156 (bootstrap de anos);
- **só com o clima até 8/jan:** 328 nas mesmas linhas, ou seja, ~85% do ganho já em janeiro;
- **variável mais importante:** chuva em J3;
- **limitação:** subestima secas extremas (em 2022 previu ~280 dos 673 kg/ha de queda).

O modelo de 10/12 (temperatura máxima + UF) errava 335. Acrescentar UF, RONI ou solo ao modelo final piora o erro de 3 a 14 kg/ha (seção 6.5 do notebook): solo e UF explicam o nível das micros, não o desvio do ano. Cinco tentativas de melhorar o modelo (11/12) não passaram a regra de ≥ 10 kg/ha; ganho final modesto (erro 12% → 10% da produtividade). Ver [[D30 Modelo simples final]] e [[D31 Calor como dias acima de 32 °C]].
