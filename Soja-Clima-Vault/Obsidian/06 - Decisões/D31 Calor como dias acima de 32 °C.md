---
tipo: decisao
id: D31
status: ativa
fonte: sessao-2026-12-11
criado: 2026-12-11
tags: [decisao, clima, modelagem]
---
# D31: Calor como dias acima de 32 °C

## Contexto
- O modelo de 10/12 ([[D30 Modelo simples final]]) media o calor pela `temp_max_abs`: o **dia mais quente** da janela. É um único valor diário, sensível a erro de sensor e ao número de estações da micro. Dentro da micro, a correlação com `n_estacoes` é 0,11–0,13 (+0,2 °C com 4 ou mais estações contra 1).
- Agronomicamente, o estresse térmico da soja depende de **quantos dias** a máxima passa de ~32 °C na floração e no enchimento, não do pico de um dia.

## Decisão
1. A agregação ganhou duas variáveis por janela (`agregacao.py`, `LIMIAR_CALOR = 32`), com as mesmas regras da [[D22 Completude por variável e totais estimados]]:
   - `dias_calor`: dias com máxima ≥ 32 °C. É um total estimado (fração dos dias com máxima registrada × dias da janela); dia sem máxima não conta como dia fresco;
   - `temp_max_media`: média das máximas diárias.
   Ambas usam a completude da temperatura e, no espaço, a média ponderada pela completude. Entram no modelo sem tendência, como as outras temperaturas.
2. O modelo final passa a usar **`dias_calor`** no lugar da `temp_max_abs`, sem a chuva em J4 e sem a UF (ver D30).

## Regra fixada antes de ver os resultados
A nova variável substitui a `temp_max_abs` só se não piorar mais de 5 kg/ha (MAE ponderado) nas duas janelas: 2015–2018 e 2019–2025.

## Resultados (avaliação A, mesmas linhas, MAE ponderado, com UF)
| Calor medido por | 2015–2018 | 2019–2025 |
|---|---|---|
| dia mais quente (`temp_max_abs`, anterior) | 303 | 335 |
| **dias ≥ 32 °C (`dias_calor`)** | **286** | **327** |
| média das máximas (`temp_max_media`) | 328 | 331 |
| temperatura média | 327 | 342 |

Os dias de calor ganham nas duas janelas; a média das máximas, não (dilui o calor extremo na média).

## Simplificação (mesma rodada)
Na importância fora da amostra do modelo anterior, a chuva em J4 (+3 kg/ha) e a UF (−4) não ajudavam a prever anos novos. Sem as duas, com `dias_calor`:

| Avaliação B (todas as linhas), MAE ponderado | 2015–2018 | 2019–2025 | Soma |
|---|---|---|---|
| anterior (temp. máxima, com UF) | 299 | 346 | 645 |
| dias de calor, 4 variáveis + UF | 286 | 340 | 626 |
| **dias de calor, 3 variáveis, sem UF** | 297 | **329** | **626** |

Empate na soma: pela regra de simplicidade, fica o de 3 variáveis. Ele também cobre mais área (74% contra 69% em 2019–2025), porque não precisa da chuva de J4.

## Cuidados
- A janela 2015–2018 entrou nesta decisão: deixou de ser totalmente independente. As diferenças entre as melhores alternativas (≤ 16 kg/ha numa janela) são pequenas perto da distância para a tendência (50–90 kg/ha).
- 32 °C é um limiar fixo, escolhido pela literatura e não testado contra outros valores, de propósito, para não ajustar mais um parâmetro aos mesmos anos.
- Na mesma revisão, os rótulos das janelas foram corrigidos: J1 1/set–10/out, J2 11/out–29/nov, J3 30/nov–8/jan, J4 9/jan–29/abr (estavam um dia adiantados; os dados não mudaram).

Relacionado: [[D21 Extremos de temperatura]] · [[D22 Completude por variável e totais estimados]] · [[D30 Modelo simples final]] · [[Q07 Modelos e resultados]]
