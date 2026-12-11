---
tipo: decisao
id: D24
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, clima]
---
# D24: Coluna origem do clima


## Decisão
`merge.origem_clima_microrregiao` cria `origem` na base: **`propria`** quando ao menos uma estação está dentro da microrregião (ou a até 150 km da borda, fallback 1 do `geo.py`), **`substituta`** quando o clima vem só da estação mais próxima do centróide (fallback 2), **`sem_estacao`** quando não há nenhuma até 150 km.

## Por quê
- As 146 microrregiões com substituta entram no modelo (decisão de 10/12/2026: mais cobertura), mas o clima delas é de outro lugar. Com a coluna dá para medir se o erro é maior nelas e, se for, tirá-las.
- A EDA do ENSO não usou esses casos; a coluna deixa as duas análises comparáveis.

## Resultado
407 microrregiões com estação própria, 146 com substituta, 5 sem estação (2 delas com soja: Alvorada D'Oeste-RO e Caracaraí-RR, 0,05% da produção).

Relacionado: [[D06 Distância máxima de 150 km]] · [[Módulo geo]]
