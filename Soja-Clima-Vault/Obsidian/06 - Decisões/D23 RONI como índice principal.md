---
tipo: decisao
id: D23
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, enso]
---
# D23: RONI como índice principal


**Atualiza a [[D14 Índices do Pacífico ONI e SOI]].**

## Decisão
- `pacifico.baixar_roni` / `ler_roni` / `adicionar_roni`: RONI do CPC/NOAA (`RONI.ascii.txt`, formato `SEAS YR ANOM`), cada trimestre no **mês central** (DJF de 2020 = jan/2020), a mesma convenção do ONI da PSL.
- `roni_medio` = média de **out a mar** (os mesmos meses do `oni_medio`, os meses centrais dos trimestres que cabem em set–abr).
- O RONI é o índice ENSO do modelo; ONI e SOI ficam na base só para comparação.

## Por quê
- [testado na EDA do ENSO] Depois de 2010 o ONI fica "quente demais", porque o oceano tropical inteiro aqueceu: conferido de novo nos dados baixados, o ONI fica em média +0,22 °C acima do RONI nos anos 2010 e +0,44 °C nos 2020. Isso muda a fase de 4 das 20 safras.
- O RONI de jun–ago (antes do plantio) só seria necessário para um modelo de "previsão em agosto", que ficou fora do escopo por prazo.

Relacionado: [[ENSO]] · [[Módulo pacifico]] · [[Q05 Defasagem dos índices ONI e SOI]]
