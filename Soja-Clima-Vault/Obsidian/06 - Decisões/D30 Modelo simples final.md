---
tipo: decisao
id: D30
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, modelagem]
---
# D30: Modelo simples final

## Decisão
Para a entrega, o modelo é:
- **alvo:** desvio do rendimento em relação à tendência (nível da microrregião + inclinação da UF, ajustada só no treino; [[D27 Alvo desvio da tendência em kg por ha]]);
- **modelo:** `HistGradientBoostingRegressor` com **100 árvores de profundidade 2**, passo 0,05, folhas com ≥ 40 linhas e penalidade L2 = 1 (`PARAMETROS_BOOSTING_SIMPLES`);
- **variáveis:** só **4 de clima** — chuva total e temperatura máxima (sem tendência) nas janelas de verão J3 (29/nov–7/jan) e J4 (8/jan–29/abr) — mais a UF. Sem RONI, sem solo.
- No código: `modelagem.CONFIG_MODELO_FINAL`.

## Regra de escolha
3 rodadas no máximo de teste → diagnóstico → ajuste, sempre com a mesma validação ([[D28 Validação em janela expansiva e avaliações A e B]]). Se um modelo mais complexo ganhasse por menos de ~10 kg/ha de MAE ponderado, ficava o mais simples.

## Rodadas (avaliação A, MAE ponderado pela área, 2019–2025; tendência = 404)
1. **Ridge com/sem interações, boosting padrão e raso (profundidade 3), com/sem solo, 4 janelas × verão.** O verão foi igual ou melhor que as 4 janelas em todos os modelos. Boosting raso: 337 com solo, 344 sem solo (diferença de 7) → sem solo. Ridge simples: 362–364 (fora da margem). Ridge com interações: 355–363, com centenas de variáveis.
2. **Profundidade 3 × 2; com e sem RONI; 5 × 3 variáveis por janela.** Tudo entre 341 e 351. Sem RONI: 341 (o RONI não ajuda). Profundidade 2 com 3 variáveis: 342.
3. **Profundidade 2 com 3 e 2 variáveis, com e sem RONI; Ridge simples com as mesmas variáveis.** 3 variáveis com RONI 342, sem RONI 339; **2 variáveis sem RONI 335**; Ridge simples 357–359.

O modelo escolhido teve o **menor erro de todos** e é também o **mais simples**.

## Resultado do modelo final
| Ano | Tendência | Modelo simples |
|---|---|---|
| 2019 | 260 | 265 |
| 2020 | 468 | 364 |
| 2021 | 263 | 235 |
| 2022 | 825 | 629 |
| 2023 | 372 | 279 |
| 2024 | 427 | 352 |
| 2025 | 360 | 326 |
| **Total (ponderado \| sem peso)** | **404 \| 369** | **335 \| 338** |

(Avaliação A, 1.190 linhas com clima no verão.) Na avaliação B, todas as 1.933 linhas: tendência 393 | 363, modelo 346 | 344. Ponderado pela área, bate a tendência em 6 de 7 anos (empata em 2019). **Sem peso**, bate em 4 (2020, 2022, 2023, 2024), empata em 2019 e fica pior em 2021 (306 × 287) e 2025 (303 × 290): o ganho está nas micros grandes, e nas pequenas o modelo às vezes erra mais que a tendência. Por origem do clima: estação própria 404 → 339; substituta 395 → 347.

## Por quê
- Bate com a EDA: o **calor e a chuva do verão** são os fatores mais fortes; a primavera pesa pouco; o ENSO age pelo clima local ([[D19 Testes estatísticos e área plantada no rendimento]]).
- Profundidade 2: cada árvore combina no máximo duas variáveis (ex.: calor × chuva, ou clima × UF), o que é fácil de explicar.
- O verão cobre mais área (69% contra 62% nas 4 janelas).

## Cuidados
- A escolha usou os mesmos anos de teste (~15 configurações). As diferenças entre as melhores (335–344) estão no ruído; a diferença para a tendência (~65–70 kg/ha) não.
- Conferência fora da escolha (auditoria 10/12): nos anos **2015–2018**, que não foram usados na escolha, o modelo final também é o melhor: **303 | 320** contra 359 | 352 da tendência; as alternativas ficam em 317–327 (ponderado): temperatura média no lugar da máxima 327, 5 variáveis com profundidade 2 320, com profundidade 3 318, Ridge sem interações 317. A escolha não depende dos anos de teste. (notebook de modelagem, seção 6.1.)
- A temperatura máxima é um extremo (o maior valor diário da janela) e depende um pouco do número de estações da micro: dentro da micro, a correlação com `n_estacoes` é 0,11–0,13 (+0,2 °C com 4 ou mais estações contra 1). Parte disso é o aquecimento, porque a rede cresceu ao longo dos anos; o modelo usa a temperatura sem tendência. Efeito pequeno, mas é o ponto mais frágil das variáveis.
- Só 7 anos de teste; 2022 tem pouca área com clima.
- O RONI fica fora do modelo, mas o resultado "o RONI não acrescenta ao clima local" é um achado do projeto.

Relacionado: [[D29 Modelos, janelas e buraco de 2021-2022]] · [[Q07 Modelos e resultados]]
