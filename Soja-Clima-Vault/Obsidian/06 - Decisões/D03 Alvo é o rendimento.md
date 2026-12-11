---
tipo: decisao
id: D03
status: revisada
fonte: conversa
criado: 2026-11-10
tags: [decisao]
---
# D03: Alvo é o rendimento

> **Revisada em 10/12/2026:** ver [[D27 Alvo desvio da tendência em kg por ha]].


## Contexto
`producao_ton` mistura decisão econômica (quanto plantar) com efeito climático (quão bem cada hectare produziu).

## Decisão
Alvo = `rendimento_kg_ha`. A produção bruta serve como contexto, não como variável a prever.

## Consequências
Na agregação para microrregião, o rendimento é recalculado como produção ÷ área colhida, nunca como média dos rendimentos municipais.

Relacionado: [[Módulo sidra]] · [[D15 Tendência tecnológica e detrending]]
