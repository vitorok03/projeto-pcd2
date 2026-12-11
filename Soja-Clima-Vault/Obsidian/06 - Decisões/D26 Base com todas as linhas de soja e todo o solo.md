---
tipo: decisao
id: D26
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, base]
---
# D26: Base com todas as linhas de soja e todo o solo


## Decisão
- No `05`, a soja define as linhas: **todas** as microrregiões-ano com soja entram (left join), com ou sem clima. A coluna `tem_clima` diz se a linha tem chuva e temperatura nas 4 janelas.
- `selecionar_colunas_solo` não é mais chamada: **todo o solo** fica na base.
- `05_unir_bases` é o orquestrador oficial e grava **parquet**; o `main.ipynb` virou um roteiro que só roda as etapas em ordem; `carregar_base_final` lê parquet.

## Por quê
- A tendência do rendimento deve usar **todos** os anos da microrregião, não só os que têm clima; e a avaliação B (uso real) precisa das linhas sem clima.
- O solo: decisão de 10/12 de não reduzir agora e escolher na modelagem. Além disso, a função antiga só removia 8 prefixos e deixava 37 colunas passarem sem querer.
- Dois orquestradores (`main` e `05`) geravam bases diferentes (CSV e parquet); agora só existe uma.

## Consequências para quem usa a base
- Notebooks de EDA que assumiam "toda linha tem clima" precisam filtrar `tem_clima` (ou `dropna`).
- `desvio_clima` e `rendimento_tendencia` continuam na base para a EDA, mas **não podem ser variáveis do modelo** (nacionais e ajustados com todos os anos).
- Base nova: 4.663 linhas, 323 microrregiões, safras 2009–2025, 150 colunas (160 desde 11/12, com `temp_max_media` e `dias_calor`, ver [[D31 Calor como dias acima de 32 °C]]).

Relacionado: [[D13 Solo como covariável estática]] · [[D16 Filtros da base de modelagem]]
