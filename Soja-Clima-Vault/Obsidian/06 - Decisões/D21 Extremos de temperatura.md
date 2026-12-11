---
tipo: decisao
id: D21
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, clima, qualidade]
---
# D21: Extremos de temperatura


## Contexto
54 linhas da base de 615641a tinham mínima abaixo de 0 °C, incluindo Parecis-MT com −5,5 °C. Rastreado: é **Comodoro-MT em 2/mar/2018**, num mês em que o 1º quartil da mínima da estação é 19,3 °C. A mínima e a máxima do dia são o extremo das leituras horárias, então uma única leitura errada vira o extremo do dia e, depois, da safra.

## Decisão
`qualidade.marcar_extremos_temperatura` (k = 4): a mínima diária abaixo de **Q1 − 4·IQR** e a máxima acima de **Q3 + 4·IQR** da própria estação naquele mês do ano (todos os anos) viram ausentes. A amplitude e o GDD do dia também, porque dependem delas.

## Por quê
- Um limite fixo (ex.: < 0 °C) apagaria geadas reais no Sul e nas serras (RS, SC, PR, SP, RJ e MG têm milhares de dias abaixo de 0 °C) e deixaria passar picos errados de 5 °C no Centro-Oeste.
- O limite relativo à estação-mês com k = 4 mantém frentes frias reais (ex.: 1,9 °C em Comodoro em maio/2022) e pega picos isolados. Com k = 3 seriam 2.680 mínimas marcadas; com k = 4, 785.
- Usar todos os anos para os quartis é limpeza de dado, não informação do alvo; o efeito sobre a validação é desprezível.

## Resultado
785 mínimas e 209 máximas marcadas, em ~3 milhões de dias. Nenhuma mínima abaixo de 0 °C sobrou em MT, GO, MA, PA ou TO.

## Limitações
Extremos absolutos (`temp_max_abs`, `temp_min_abs`) continuam sensíveis ao número de estações da microrregião (máx./mín. entre estações).

Relacionado: [[D17 Limites físicos dos sensores]] · [[Módulo qualidade]]
