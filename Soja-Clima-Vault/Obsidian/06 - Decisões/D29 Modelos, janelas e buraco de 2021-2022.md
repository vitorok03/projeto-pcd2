---
tipo: decisao
id: D29
status: ativa
fonte: sessao-2026-12-10
criado: 2026-12-10
tags: [decisao, modelagem]
---
# D29: Modelos, janelas e o buraco de 2021–2022


## Decisão
- **Dois modelos**, sem ajuste fino: **Ridge** com variáveis padronizadas, efeito de UF e interações clima × UF e RONI × UF (o solo entra sem interação); e **gradient boosting** (`HistGradientBoostingRegressor` padrão) com a UF como categoria. Treino ponderado pela área, como a métrica.
- **Variáveis por janela:** chuva e dias secos (valor absoluto); temperatura média, máxima absoluta e radiação **sem tendência** (mesma tendência da [[D27 Alvo desvio da tendência em kg por ha]], ajustada no treino); `roni_medio`; todo o solo.
- **Duas opções de janelas:** as 4 (J1–J4) e só o verão (J3–J4).
- **Clima local × global:** treinar de novo sem o clima local e sem o RONI.
- **Buraco de 2021–2022:** aceitar e documentar. Treino só com linhas com clima, **sem imputação**.
- **Fases = janelas do calendário:** J1 1/set–10/out, J2 11/out–29/nov, J3 30/nov–8/jan, J4 9/jan–29/abr (28/abr em ano bissexto). O código do pipeline não muda; só os rótulos. (Datas conferidas com `agregacao.fase_fenologica` em 11/12: os rótulos anteriores estavam um dia adiantados; os dados nunca mudaram.)

## Por quê
- **Interação com a UF:** o mesmo milímetro vale diferente no RS e no MT, e o ENSO tem sinal oposto no Sul e no Centro-Norte (na média nacional o efeito se cancela). Estado em vez dos 6 polos da EDA porque os polos não cobrem todas as micros.
- **Temperatura sem tendência:** subiu de 0,2 a 1,0 °C por década; sem tirar a tendência, o modelo confunde "safra recente" com "safra quente".
- **Duas opções de janelas:** exigir as 4 janelas deixa ~66% da área no treino (cada janela falta em linhas diferentes); o verão é onde o clima mais pesa e cobre mais área.
- **Sem imputação:** a rede do INMET encolheu de meados de 2020 ao início de 2022 (MT de 38 para 4 estações). Imputar inventaria clima justamente na seca; deixar o modelo usar o "vazio" faria dele um sinal de "é 2021/2022".
- **Fases como janelas:** a semeadura varia por região (Centro-Oeste set–out, Sul out–dez, MATOPIBA nov–dez), então os nomes das fases só batem com a fenologia no Centro-Oeste.

## Limitações
- Na leitura por região: J3 é floração/enchimento no MT, GO e MS; floração no PR, SP e MG; plantio/vegetativo no RS, SC e MATOPIBA (onde a floração cai em J4). Calendário por estado **ainda a conferir no PDF da Conab** (não abriu nesta sessão).
- A janela termina em 29/abr, e a colheita no RS vai até maio.

Relacionado: [[D07 Fases fenológicas]] · [[D13 Solo como covariável estática]] · [[Insights para a modelagem]]
