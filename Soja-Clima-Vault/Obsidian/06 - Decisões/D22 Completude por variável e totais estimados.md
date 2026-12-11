---
tipo: decisao
id: D22
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, clima]
---
# D22: Completude por variável e totais estimados


**Revisa parte da [[D04 Limiar de completude de 80 por cento]].**

## Contexto
- Depois da [[D20 Zeros falsos de chuva]], a chuva pode faltar num dia em que a temperatura existe. A completude única (dias com registro) não enxergava isso.
- A completude da microrregião era a média entre **todas** as estações, inclusive as descartadas: 188 linhas tinham completude < 0,8 com chuva preenchida, e as taxas diárias (`n_dias_validos` = completude × 241) saíam infladas.
- A D04 decidiu não normalizar a soma pela completude ("o gap pode ter sido o dia mais chuvoso").

## Decisão
1. A chuva tem **completude própria** (`completude_prec_*`): dias com chuva registrada ÷ dias esperados. Chuva e dias secos ficam ausentes abaixo de 80% dela; temperatura, radiação e GDD usam a completude de sempre.
2. Somas (chuva, dias secos, GDD) viram **totais estimados** = média dos dias com dado × dias esperados da janela.
3. A completude da microrregião é a média **só das estações que passaram** no limiar.
4. Taxas diárias = total ÷ 241.

## Por quê (e por que revisar a D04)
- A soma simples é **sempre** menor quando falta dado: com 85% dos dias, a chuva sai em média 15% menor, só por falta de registro. Como a completude muda ao longo dos anos (a rede cresceu e encolheu), isso cria uma tendência falsa na chuva.
- O argumento da D04 é sobre incerteza (o dia que falta pode ter sido o mais chuvoso), não sobre viés. O total estimado não tem viés na média e mantém a incerteza, que o limiar de 80% já limita.
- Com 100% dos dias, o total estimado é igual à soma de sempre.

## Consequências
- Valores de chuva, dias secos e GDD das janelas com 80–99% de dados ficam um pouco maiores que na base anterior.
- O limiar de 80% foi mantido também para a chuva. Relaxá-lo (ex.: 70%) recuperaria parte dos 9% de área perdidos na [[D20 Zeros falsos de chuva]], com totais mais incertos. Fica como teste de sensibilidade, se necessário.

Relacionado: [[Módulo agregacao]] · [[Completude]]
