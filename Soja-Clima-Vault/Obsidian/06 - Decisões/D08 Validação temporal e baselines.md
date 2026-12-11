---
tipo: decisao
id: D08
status: revisada
fonte: a-confirmar
criado: 2026-11-10
tags: [decisao]
---
# D08: Validação temporal e baselines

> **Revisada em 10/12/2026:** ver [[D28 Validação em janela expansiva e avaliações A e B]].


## Contexto
Os dados são um painel (microrregião × ano). Embaralhar linhas vaza o futuro para o treino.

## Decisão (desenho das conversas)
- Corte **temporal** (ex.: percentil 80 dos anos como início do teste), nunca aleatório
- Baseline de [[Persistência (baseline)]]
- Regressão regularizada com [[Efeito fixo]] de microrregião + lag do rendimento + clima
- Random Forest/Gradient Boosting depois, desconfiando de amostras pequenas
- Modelo misto (`MixedLM`) como alternativa se houver pouco histórico por microrregião
- Métricas em kg/ha (MAE, RMSE), sempre comparadas ao baseline

## A confirmar
O que de fato foi implementado: [[Q07 Modelos e resultados]].
