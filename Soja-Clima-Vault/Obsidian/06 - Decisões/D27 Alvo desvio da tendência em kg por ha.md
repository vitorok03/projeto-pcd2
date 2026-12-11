---
tipo: decisao
id: D27
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, modelagem]
---
# D27: Alvo: desvio da tendência, em kg/ha


**Atualiza a [[D03 Alvo é o rendimento]] e a [[D15 Tendência tecnológica e detrending]].**

## Decisão
- O modelo prevê o **desvio** = rendimento − tendência da microrregião, em **kg/ha**. A previsão final é tendência(T) + desvio previsto.
- **Tendência = nível da microrregião + inclinação comum da UF**, ajustada **só com os anos de treino** (`modelagem.ajustar_tendencia`). UFs com menos de 3 microrregiões usam a inclinação nacional. A microrregião precisa de ≥ 5 anos no treino.
- O % continua na EDA e nos slides (mais fácil de comunicar).

## Por quê
- O rendimento sobe ~1,2% ao ano pela tecnologia. Sem tirar isso, o modelo aprende "ano recente = rendimento maior" e o clima some atrás da tendência.
- A tendência ajustada com o ano de teste vazaria a resposta; por isso só anos de treino.
- **Kg/ha em vez de %** [testado]: o % não deixa a variância mais homogênea. Desvio em torno da reta de cada micro, do quartil de nível mais baixo ao mais alto: 488 → 239 kg/ha e 20,1% → 7,0%. Em kg/ha, o modelo prevê e é avaliado na mesma unidade.
- **Inclinação da UF** [testado, teste 2019–2025, MAE ponderado | sem peso]: reta por micro 404 | 382; últimos 10 anos 415 | 392; Theil-Sen 423 | 406; **nível + inclinação da UF 393 | 364**; nível + inclinação nacional 395 | 363. Com 10–15 anos por micro, um ano de seca entorta a reta própria.

## Limitação
A tendência projeta, em média, ~90 kg/ha **acima** do realizado nos anos recentes (2019–2025). O modelo do desvio não corrige um viés constante, só a variação de ano para ano.

Relacionado: [[Q06 Método de detrending]] · [[Detrending]]
