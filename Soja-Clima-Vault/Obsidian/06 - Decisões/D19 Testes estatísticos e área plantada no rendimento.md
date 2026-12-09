---
tipo: decisao
id: D19
status: ativa
fonte: revisao
criado: 2026-12-09
tags: [decisao]
---
# D19: Testes estatísticos e área plantada no rendimento


## Contexto
Na revisão da apresentação sobre ENSO e rendimento (`notebooks/eda/eda_enso.ipynb`, seção 8), o professor pediu duas coisas:
1. **Testar a aleatoriedade** dos picos e variações em torno do zero, para mostrar se são ruído ou variações significativas, e dar respaldo numérico ao que se via nos gráficos. Ele sugeriu o teste binomial.
2. **Separar o efeito do clima das decisões do produtor**: preço, custo de insumos, crédito ou política agrícola podem levar a plantar menos e colher menos, sem que cada hectare tenha rendido menos.

O cenário da análise: 17 safras de rendimento (2009–2025), sendo **4 de El Niño** e 9 de La Niña, em 6 polos (MT, PR, RS, GO, MS e MATOPIBA), com a fase de cada safra dada pelo RONI.

## Decisão 1: três testes, cada um com uma função
| Teste | Nome | Função |
|---|---|---|
| 1 | **Sequências** (runs test) | Pré-condição: sobrou padrão no tempo? (a reta foi bem tirada?) Não olha o ENSO |
| 2 | **Permutação exata** | Teste principal: a diferença El Niño − La Niña é maior do que o acaso daria? |
| 3 | **Binomial** (acertos de sinal) | Checagem de consistência: o efeito aparece safra após safra, ou vem de uma safra só? |

E a correção para os 6 polos passa a ser o **FDR** (Benjamini-Hochberg), no lugar de Bonferroni, mostrando as duas.

## Por que x e não y
- **Permutação exata, e não 10 mil sorteios.** Com 4 safras de El Niño entre 13, existem só 715 formas de distribuir as etiquetas. Testar todas dá um p exato, que não muda de uma execução para outra. Com o sorteio, o ✱✱ de MT e GO dependia da variação aleatória dos sorteios (p exatos de 0,011 e 0,008, em cima da linha de Bonferroni, 0,008).
- **Binomial nas 13 safras de ENSO, e não só nas 4 de El Niño.** Com 4 safras, o melhor caso possível (4 de 4) tem p = 0,0625: o teste nunca passaria. O lado esperado é uma **hipótese**, tirada das seções de clima antes de olhar o rendimento safra a safra: o El Niño deixa o verão do Centro-Norte 0,7–0,8 °C mais quente (seção 7; ✱✱ no MT e em GO) e traz mais chuva na primavera do Sul (seção 5; ✱✱ no RS, ✱ no PR e no MS). O teste confere se os dados confirmam essa hipótese; ela é mais forte no MT, em GO e no RS do que no PR e no MS.
- **Binomial como checagem, e não como teste principal.** Ele joga fora o tamanho das quedas, depende do lado esperado e foi acrescentado depois de o rendimento ter sido visto.
- **Sem Mann-Whitney.** Cobriria o mesmo risco que o binomial (uma safra extrema puxando a média), e três testes com funções claras são mais fáceis de defender do que quatro.
- **FDR, e não Bonferroni.** Bonferroni (p < 0,05 ÷ 6 = 0,0083) controla a chance de qualquer falso positivo e é rígido para 6 testes. O FDR (Benjamini-Hochberg, 1995) ordena os p e compara o de posição k com k × 0,05 ÷ 6; a maior posição abaixo do limite passa, junto com todas as anteriores. Ele controla a fração de falsos positivos entre os resultados marcados, vale com testes positivamente dependentes (Benjamini-Yekutieli, 2001) e é o recomendado para clima (Wilks, 2016). É a mesma correção do D-10 da análise anterior.
- **Transparência sobre a escolha:** com Bonferroni, **nenhum polo passaria** (GO em p × 6 = 0,050; MT em 0,067). O FDR foi adotado durante a revisão, já sabendo desse resultado. Por isso o notebook e os slides mostram as duas correções lado a lado. GO (p = 0,0084) fica um pouco acima do seu próprio limite (0,0083), mas passa porque o MT passa na posição seguinte (0,011 < 0,0167). As seções 5 a 7 (chuva e temperatura) **continuam com Bonferroni**, e o notebook avisa disso.

## Decisão 2: checar a área plantada pela lógica em cadeia
O kg/ha já tira o efeito de plantar menos: com metade da área, a produção cai pela metade e o kg/ha não muda. Para a decisão de plantar ainda contaminar a comparação, duas coisas teriam de acontecer juntas:
- **(a)** a área plantada mudar com o ENSO;
- **(b)** a mudança de área mudar o kg/ha (por exemplo, largar primeiro as terras piores).

O teste principal é um **placebo** sobre o elo (a): a mesma comparação El Niño − La Niña, aplicada à área plantada, em cada polo e sem supor direção. Se a diferença de rendimento viesse da decisão de plantar, a área teria de mostrar uma diferença parecida nas mesmas safras. O placebo não supõe que a área seja imune ao ENSO (a previsão existe em agosto); ele **testa** se ela cresce de forma diferente.

**A tendência da área não é a reta.** Em fronteiras agrícolas a área se multiplica (Colíder, MT: de 12 mil para 450 mil ha), e a reta cria uma diferença falsa (+21% no MT). Por isso a área usa o crescimento ano a ano (bruto, sem descontar a média da microrregião; 2009 não tem crescimento, então ficam 12 safras de ENSO e 495 combinações) e uma curva de 2º grau.

## Resultados
| Polo | El Niño − La Niña (pontos) | p exato | q (FDR) | Acertos de sinal | Sem a safra mais extrema |
|---|---|---|---|---|---|
| MT | −9 ✱✱ | 0,011 (Bonferroni 0,067) | 0,034 | 11/13 | −7 (p ≈ 0,05) |
| GO | −7 ✱✱ | 0,008 (Bonferroni 0,050) | 0,034 | 12/13 | −5 (p = 0,03) |
| MATOPIBA | −14 ✱ | 0,029 | 0,059 | 11/13 | −5 (p = 0,21, sem 2015/16) |
| RS, PR, MS | sem marca | > 0,25 | — | 4 a 8/13 | — |

Valores obtidos com a base reconstruída do SIDRA; ao rodar o notebook com a base final do projeto, podem variar levemente.

- **Sequências:** o rendimento não tem padrão no tempo (6,5% das 153 microrregiões com p < 0,05, contra 5% esperados por acaso). A área plantada tem: vem em blocos de vários anos (MT e GO), como se espera de ciclos econômicos.
- **MT e GO:** efeito real e consistente. **MATOPIBA:** a direção é consistente, mas o tamanho vem quase todo de 2015/16.
- **Placebo (elo a):** a área cresce em todas as safras, mas **não cresce de forma diferente** entre El Niño e La Niña em nenhum polo. MT: +4,1% ao ano no El Niño e +4,9% na La Niña (−0,8 ponto, p = 0,67). Nos 6 polos, as diferenças vão de −2,1 (MS) a +3,4 pontos (PR), todas com p ≥ 0,13. O RONI de jun–ago também não se correlaciona com o crescimento da área em nenhum polo (maior ρ = 0,41 no PR, p = 0,12).
- **Elo (b):** juntando as combinações de microrregião e safra de cada polo, a correlação entre área acima da curva e rendimento é **negativa, fraca, mas significativa** no MT (−0,17), em GO (−0,26) e no MATOPIBA (−0,13), provavelmente por terra nova rendendo menos; no Sul e no MS não há relação. Como o elo (a) não acontece, o efeito implícito na diferença de GO é de cerca de −0,1 ponto, contra −7 observados.
- **Conclusão:** a diferença de rendimento não vem da decisão de quanto plantar; vem de cada hectare render menos.

## Limitações
- **Poucas safras:** só 4 de El Niño. MT e GO passam no FDR com q ≈ 0,03, perto do limite; **com Bonferroni, nenhum polo passaria**.
- **Binomial e lado esperado:** o binomial foi acrescentado depois de ver o rendimento, e o lado que ele usa é uma hipótese das seções de clima; por isso é só uma checagem de consistência.
- **Teste de sequências com pouco poder** com 17 safras: mostra que não há sinal de padrão no tempo, mas não prova a aleatoriedade.
- **Área plantada × colhida na PAM:** em quase 9 de cada 10 combinações de microrregião e safra, a área plantada é registrada igual à colhida. A comparação entre as duas mostra pouco.

Relacionado: [[D03 Alvo é o rendimento]] · [[D14 Índices do Pacífico ONI e SOI]] · [[D15 Tendência tecnológica e detrending]] · [[SIDRA — Tabela 1612]] · [[ENSO]] · [[Limitações conhecidas]]
