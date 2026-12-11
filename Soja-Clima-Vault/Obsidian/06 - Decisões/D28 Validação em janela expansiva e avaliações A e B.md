---
tipo: decisao
id: D28
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, modelagem]
---
# D28: Validação em janela expansiva e avaliações A e B


**Atualiza a [[D08 Validação temporal e baselines]].**

## Decisão
- **Janela expansiva:** para cada ano T de **2019 a 2025**, treina com todos os anos < T e testa em T.
- **Baselines:** tendência, média dos últimos 5 anos e persistência (ano anterior).
- **Métrica:** MAE em kg/ha **ponderado pela área colhida** (principal) e sem peso, ano a ano e no total. Modelo e baselines sempre nas mesmas linhas.
- **Avaliação A:** só linhas com clima (mede o que o clima acrescenta). **Avaliação B:** todas as linhas; sem clima, a previsão é a tendência (uso real), com a % da área coberta por ano.
- **Sem ajuste fino de hiperparâmetros** no teste. A única escolha automática é o alpha do Ridge, feita dentro do treino deixando um ano de fora por vez.

## Por quê
- **Teste por ano inteiro:** o clima de um ano atinge todas as micros ao mesmo tempo (a seca de 2022 pegou o Sul inteiro). Sortear linhas deixaria o modelo "ver" a seca no treino.
- **Janela expansiva:** é como o modelo seria usado de verdade; com 17 safras, usar todo o passado é melhor que uma janela fixa.
- **2019:** o primeiro treino já tem 10 anos; 92,8% das linhas de teste têm ≥ 5 anos de histórico; o teste inclui anos bons (2021, 2023) e ruins (2020, 2022, 2024).
- **Barra a bater** [testado]: em 2019–2025, persistência 519 | 449, tendência adotada (nível + inclinação da UF, [[D27 Alvo desvio da tendência em kg por ha]]) 393 | 364 e média de 5 anos 397 | 364 (ponderado | sem peso; as 1.931 linhas com ano anterior). A reta própria de cada micro, descartada, dava 404 | 382. O RF antigo (423) provavelmente não batia nem a tendência.
- **Ponderar pela área:** sem peso, uma micro com 500 ha conta o mesmo que uma com 1 milhão de ha.

Relacionado: [[Persistência (baseline)]] · [[Q07 Modelos e resultados]]
