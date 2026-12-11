---
tipo: decisao
id: D20
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, clima, qualidade]
---
# D20: Zeros falsos de chuva


## Contexto
A base de 615641a tinha **26 safras inteiras com 0 mm de chuva** (21 com completude ≥ 80%) e ~100 zeros por fase. Em nível de estação, 116 estação-safras com 0 mm e ≥ 80% dos dias.

**Causa** (encontrada em `clima.py`): a chuva do dia é a soma das horas, e a soma de horas sem dado dá 0; o dia só é descartado quando faltam horas de **temperatura**. Um pluviômetro parado com o termômetro funcionando vira "0 mm".

## Decisão
`qualidade.marcar_zeros_falsos_chuva`, aplicada no `05` antes da agregação. Um **mês inteiro** com 0 mm (estação-mês com ≥ 20 dias) é falha se:
1. as estações vizinhas (até 100 km) tiveram, em mediana, **≥ 30 mm** naquele mês; ou
2. não há vizinhas úteis (nenhuma, ou todas também em 0 mm) e a mediana histórica daquele mês na própria estação é **≥ 100 mm** (a regra da EDA do ENSO); ou
3. não há vizinhas úteis, a estação nunca registrou chuva naquele mês do ano e o mês é de **out a abr**.

Nos meses marcados, `prec_total` e `dia_seco` viram ausentes; a temperatura fica.

## Por quê
- **A regra só pela climatologia (a da EDA) erra nos dois sentidos.** Nos 8.473 meses com 0 mm que têm vizinhas: com mediana do mês ≥ 100 mm, 157 tinham vizinhas também secas (< 5 mm), então eram seca de verdade e seriam apagados; e 1.052 meses com mediana entre 30 e 100 mm tinham vizinhas com ≥ 30 mm, então eram falha e passariam.
- Comparar com as vizinhas no **mesmo mês** separa falha de seca: uma seca real pega a região toda.
- 30 mm é um limiar conservador: um mês com 0 mm a menos de 100 km de estações com ≥ 30 mm é implausível.
- A regra 3 pega pluviômetros parados por anos (Santarém e Monte Alegre-PA em 2025 estavam quebrados juntos, e uma vizinha quebrada "confirmava" a outra).

## Resultado (10/12/2026)
- 4.141 meses-estação marcados (3.175 pelas vizinhas, 963 pela climatologia, 3 pela regra 3), de ~98 mil.
- Estação-safras com 0 mm e ≥ 80% dos dias: **116 → 3** (Jaguaruana-CE 2025, Carira-SE 2021, Remanso-BA 2024; semiárido, sem soja relevante).

## Limitações
- Falha que começa no meio do mês (mês com pouca chuva, mas não 0) não é pega.
- Sem vizinhas, um mês realmente seco com mediana histórica ≥ 100 mm seria marcado como falha (raro).
- **Custo:** a chuva de uma janela passa a ficar ausente quando um mês da janela foi marcado e a estação era a única da microrregião. Isso tirou **9% da área** da base com clima (sobretudo J4, jan–abr). Essas linhas tinham, antes, um mês falso de 0 mm.

Relacionado: [[D04 Limiar de completude de 80 por cento]] · [[D22 Completude por variável e totais estimados]] · [[Módulo qualidade]]
