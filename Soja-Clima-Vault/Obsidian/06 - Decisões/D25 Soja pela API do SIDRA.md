---
tipo: decisao
id: D25
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, soja]
---
# D25: Soja pela API do SIDRA


## Decisão
`sidra.baixar_soja_sidra_api`: Tabela 1612, nível "Microrregião Geográfica" (`n9`), variáveis 109 (área plantada), 216 (área colhida), 214 (produção) e 112 (rendimento), produto 2713 (soja), **2005–2025**. Lotes de 4 anos, com nova tentativa e cache em JSON em `data/raw/sidra_api/`. Substitui a exportação manual `data/raw/dadosSidra2005_2024.csv`.

## Por quê
- **Testado antes de aplicar:** a API bate com a exportação do Vitor em 3.804 de 3.805 linhas (produção, áreas e rendimento). A única diferença é Tangará da Serra 2021, provavelmente uma revisão do IBGE.
- Acrescenta a **safra 2025** (309 linhas com área ≥ 100 ha); o clima diário vai até set/2026, então 2025 tem clima.
- Traz o **código** da microrregião: acaba o casamento por nome + UF ([[D11 Chave de junção nunca é só o nome]]).
- Reprodutível: qualquer pessoa roda o `05` sem exportar nada à mão.
- O IBGE às vezes responde com uma página HTML de proteção; por isso a nova tentativa e o cache.

## Consequências
A PAM é revisada pelo IBGE: apagar `data/raw/sidra_api/` baixa de novo os valores atuais.

Relacionado: [[SIDRA — Tabela 1612]] · [[Módulo sidra]]
