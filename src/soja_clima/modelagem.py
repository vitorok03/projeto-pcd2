"""Modelagem: o clima (local e global) melhora a previsão do rendimento da
soja em relação à tendência?

Decisões de 10/12/2026 (vault "Insights para a modelagem", seções 1, 2, 3,
7 e 11, e notas D27 a D29):
- alvo = desvio do rendimento (kg/ha) em relação à TENDÊNCIA da
  microrregião; previsão final = tendência(T) + desvio previsto;
- tendência = nível da microrregião + inclinação comum da UF, ajustada
  SÓ com os anos de treino (inclinação nacional como reserva);
- validação em janela expansiva: para cada ano T de teste, treina com
  todos os anos < T;
- métricas: MAE em kg/ha ponderado pela área colhida (principal) e sem
  peso, ano a ano, modelo e baselines sempre nas mesmas linhas;
- avaliação A (linhas com clima) e B (todas as linhas; sem clima, a
  previsão é a tendência);
- temperatura e radiação entram SEM TENDÊNCIA (mesma tendência, ajustada
  no treino), porque subiram ao longo dos anos;
- `desvio_clima` e `rendimento_tendencia` (nacionais, ajustados com
  todos os anos) nunca entram como variáveis.
"""
import numpy as np
import pandas as pd

ALVO = 'rendimento_kg_ha'
PESO = 'area_colhida_ha'
MIN_ANOS_TREINO = 5        # a micro precisa de >= 5 anos no treino para ser prevista
MIN_MICROS_UF = 3          # UF com menos micros usa a inclinação nacional

# Janelas fixas a partir de 1/set (nomes das colunas do pipeline -> rótulo)
JANELAS = {
    'plantio': 'J1: 1/set–10/out',
    'vegetativo': 'J2: 11/out–29/nov',
    'floracao_enchimento': 'J3: 30/nov–8/jan',
    'maturacao': 'J4: 9/jan–29/abr',
}
JANELAS_TODAS = list(JANELAS)
JANELAS_VERAO = ['floracao_enchimento', 'maturacao']

VARIAVEIS_CHUVA = ['prec_total', 'dias_secos']
VARIAVEIS_TEMPERATURA = ['temp_media', 'temp_max_abs', 'radiacao_media']  # entram sem tendência
# calor (D31): fora do conjunto padrão de 5 variáveis; também entram sem tendência
VARIAVEIS_CALOR = ['temp_max_media', 'dias_calor']

COLUNAS_PROIBIDAS = ('desvio_clima', 'rendimento_tendencia')

# código IBGE da UF (2 primeiros dígitos do code_micro) -> sigla
UF_POR_CODIGO = {
    '11': 'RO', '12': 'AC', '13': 'AM', '14': 'RR', '15': 'PA', '16': 'AP', '17': 'TO',
    '21': 'MA', '22': 'PI', '23': 'CE', '24': 'RN', '25': 'PB', '26': 'PE', '27': 'AL',
    '28': 'SE', '29': 'BA', '31': 'MG', '32': 'ES', '33': 'RJ', '35': 'SP', '41': 'PR',
    '42': 'SC', '43': 'RS', '50': 'MS', '51': 'MT', '52': 'GO', '53': 'DF',
}


def preparar_base(base):
    """Padroniza a base para a modelagem: code_micro texto, UF, alvo e peso
    válidos. Não remove linhas sem clima (elas servem à tendência e à
    avaliação B)."""
    df = base.copy()
    df['code_micro'] = df['code_micro'].astype(str).str.replace(r'\.0$', '', regex=True)
    df['UF'] = df['code_micro'].str[:2].map(UF_POR_CODIGO)
    df['ano'] = df['ano'].astype(int)
    df = df.dropna(subset=[ALVO, PESO])
    return df.drop(columns=[c for c in COLUNAS_PROIBIDAS if c in df.columns])


# ---------------------------------------------------------------------------
# Tendência: nível da micro + inclinação comum da UF
# ---------------------------------------------------------------------------

def ajustar_tendencia(treino, coluna=ALVO, min_anos=MIN_ANOS_TREINO, min_micros_uf=MIN_MICROS_UF):
    """Ajusta, só com as linhas de `treino`, a tendência de `coluna`:
    valor(micro, ano) = média da micro + inclinação da UF x (ano - ano médio da micro).

    A inclinação da UF é a regressão "dentro" das micros (cada micro
    centrada na própria média), com todas as micros da UF juntas: com
    10-15 anos por micro, uma reta própria fica torta por um único ano de
    seca; a inclinação comum é mais estável (teste de 10/12: MAE 393
    contra 404 kg/ha da reta por micro)."""
    d = treino.dropna(subset=[coluna])
    n_anos = d.groupby('code_micro')['ano'].transform('nunique')
    d = d[n_anos >= min_anos]
    niveis = d.groupby('code_micro').agg(nivel=(coluna, 'mean'), ano_medio=('ano', 'mean'),
                                          UF=('UF', 'first'))
    xc = d['ano'] - d['code_micro'].map(niveis['ano_medio'])
    yc = d[coluna] - d['code_micro'].map(niveis['nivel'])

    def inclinacao(mask):
        den = (xc[mask] ** 2).sum()
        return (xc[mask] * yc[mask]).sum() / den if den > 0 else 0.0

    nacional = inclinacao(pd.Series(True, index=d.index))
    micros_por_uf = niveis.groupby('UF').size()
    por_uf = {uf: inclinacao(d['UF'] == uf) for uf, n in micros_por_uf.items() if n >= min_micros_uf}
    niveis['inclinacao'] = niveis['UF'].map(por_uf).fillna(nacional)
    return niveis


def prever_tendencia(df, niveis):
    """Tendência para cada linha de `df` (NaN se a micro não tem histórico
    suficiente no treino)."""
    n = df['code_micro'].map(niveis['nivel'])
    a = df['code_micro'].map(niveis['ano_medio'])
    b = df['code_micro'].map(niveis['inclinacao'])
    return n + b * (df['ano'] - a)


# ---------------------------------------------------------------------------
# Baselines
# ---------------------------------------------------------------------------

def baselines(treino, teste):
    """Previsões dos baselines para as linhas de `teste`: tendência,
    média dos últimos 5 anos e persistência (ano anterior)."""
    niveis = ajustar_tendencia(treino)
    hist = treino.sort_values('ano').groupby('code_micro')
    media5 = hist[ALVO].apply(lambda s: s.iloc[-5:].mean() if len(s) >= MIN_ANOS_TREINO else np.nan)
    ultimo = treino.set_index(['code_micro', 'ano'])[ALVO]
    T = teste['ano']
    return pd.DataFrame({
        'tendencia': prever_tendencia(teste, niveis),
        'media5': teste['code_micro'].map(media5),
        'persistencia': [ultimo.get((m, t - 1), np.nan) for m, t in zip(teste['code_micro'], T)],
    }, index=teste.index)


# ---------------------------------------------------------------------------
# Variáveis
# ---------------------------------------------------------------------------

def colunas_clima(janelas, variaveis=None):
    variaveis = variaveis or VARIAVEIS_CHUVA + VARIAVEIS_TEMPERATURA
    return [f'{v}_{j}' for j in janelas for v in variaveis]


def colunas_solo(df):
    return [c for c in df.columns if c.endswith('_mean') and '-' in c and 'cm' in c]


def tem_clima(df, janelas, variaveis=None, excluir=()):
    """Linha com todas as variáveis de clima que o modelo usa nas `janelas`
    (menos as de `excluir`)."""
    colunas = [c for c in colunas_clima(janelas, variaveis) if c not in excluir]
    return df[colunas].notna().all(axis=1)


def montar_variaveis(treino, teste, janelas, usar_local=True, usar_global=True, usar_solo=True, variaveis=None):
    """Matrizes de variáveis para treino e teste.

    Temperatura, calor e radiação: valor menos a tendência da micro ajustada no
    treino (`ajustar_tendencia`, min_anos=3). Chuva e dias secos: valor
    absoluto. Global: `roni_medio`. Solo: todas as colunas da base."""
    Xtr, Xte = {}, {}
    if usar_local:
        for c in colunas_clima(janelas, variaveis):
            if any(c.startswith(v) for v in VARIAVEIS_TEMPERATURA + VARIAVEIS_CALOR):
                niveis = ajustar_tendencia(treino, coluna=c, min_anos=3)
                Xtr[c] = treino[c] - prever_tendencia(treino, niveis)
                Xte[c] = teste[c] - prever_tendencia(teste, niveis)
            else:
                Xtr[c], Xte[c] = treino[c], teste[c]
    if usar_global:
        Xtr['roni_medio'], Xte['roni_medio'] = treino['roni_medio'], teste['roni_medio']
    if usar_solo:
        for c in colunas_solo(treino):
            Xtr[c], Xte[c] = treino[c], teste[c]
    Xtr = pd.DataFrame(Xtr, index=treino.index)
    Xte = pd.DataFrame(Xte, index=teste.index)
    return Xtr, Xte


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------

def _ridge(Xtr, ytr, wtr, Xte, uf_tr, uf_te, anos_tr, alphas=np.logspace(-1, 4, 11), interacoes=True):
    """Ridge com as variáveis padronizadas e efeito de UF. Com
    `interacoes=True`, também interações clima x UF e RONI x UF (o mesmo milímetro vale diferente no RS e no
    MT; o ENSO tem sinal oposto no Sul e no Centro-Norte). O solo entra
    sem interação (é fixo no tempo; num modelo do desvio só serviria em
    interação com o clima, e isso fica para o boosting). O
    alpha é escolhido deixando um ano de treino de fora por vez, só dentro
    do treino (o teste não participa)."""
    from sklearn.linear_model import Ridge

    solo = [c for c in Xtr.columns if c in set(colunas_solo(Xtr))]
    media, desvio = Xtr.mean(), Xtr.std().replace(0, 1)
    Ztr = ((Xtr - media) / desvio).fillna(0)
    Zte = ((Xte - media) / desvio).fillna(0)
    ufs = sorted(uf_tr.unique())

    def expandir(Z, uf):
        partes = [Z]
        for u in ufs[1:]:
            ind = (uf == u).astype(float).to_numpy()[:, None]
            partes.append(pd.DataFrame(Z.to_numpy() * ind, index=Z.index,
                                       columns=[f'{c}__{u}' for c in Z.columns]))
            partes.append(pd.DataFrame({f'UF_{u}': ind[:, 0]}, index=Z.index))
        return pd.concat(partes, axis=1)

    interagir = [c for c in Ztr.columns if c not in solo]
    if interacoes:
        Etr = pd.concat([expandir(Ztr[interagir], uf_tr), Ztr[solo]], axis=1)
        Ete = pd.concat([expandir(Zte[interagir], uf_te), Zte[solo]], axis=1)
    else:  # só efeito de UF (dummies), sem interações
        dummies = lambda uf: pd.DataFrame({f'UF_{u}': (uf == u).astype(float) for u in ufs[1:]}, index=uf.index)
        Etr = pd.concat([Ztr, dummies(uf_tr)], axis=1)
        Ete = pd.concat([Zte, dummies(uf_te)], axis=1)
    anos = sorted(anos_tr.unique())
    erros = []
    for alpha in alphas:
        e = 0.0
        for a in anos:
            m = (anos_tr != a).to_numpy()
            r = Ridge(alpha=alpha).fit(Etr[m], ytr[m], sample_weight=wtr[m])
            e += np.sum(wtr[~m] * np.abs(r.predict(Etr[~m]) - ytr[~m]))
        erros.append(e)
    alpha = alphas[int(np.argmin(erros))]
    modelo = Ridge(alpha=alpha).fit(Etr, ytr, sample_weight=wtr)
    return modelo.predict(Ete), {'alpha': alpha, 'n_variaveis': Etr.shape[1]}


def _ajustar_boosting(Xtr, ytr, wtr, uf_tr, **parametros):
    """Ajusta o `HistGradientBoostingRegressor` com a UF como variável
    categórica. Devolve o modelo e a lista de UFs do treino (para codificar
    a UF de outras linhas com `_codificar_uf`)."""
    from sklearn.ensemble import HistGradientBoostingRegressor

    categorias = sorted(uf_tr.unique())
    modelo = HistGradientBoostingRegressor(categorical_features=['UF'], random_state=0, **parametros)
    modelo.fit(_codificar_uf(Xtr, uf_tr, categorias), ytr, sample_weight=wtr)
    return modelo, categorias


def _codificar_uf(X, uf, categorias):
    """A UF que não aparece no treino vira código -1, que o scikit-learn
    trata como valor ausente."""
    return X.assign(UF=pd.Categorical(uf, categories=categorias).codes)


def _boosting(Xtr, ytr, wtr, Xte, uf_tr, uf_te, **parametros):
    """Gradient boosting com a UF como variável categórica. Sem
    `parametros`, usa os padrões do scikit-learn; `boosting_raso` e
    `boosting_simples` usam poucas árvores rasas e regularização forte."""
    modelo, categorias = _ajustar_boosting(Xtr, ytr, wtr, uf_tr, **parametros)
    return modelo.predict(_codificar_uf(Xte, uf_te, categorias)), {}


# Boosting "raso" (rodadas de ajuste de 10/12): 100 árvores de profundidade
# 3, passo pequeno, folhas com >= 40 linhas e penalidade L2.
PARAMETROS_BOOSTING_RASO = dict(max_iter=100, max_depth=3, learning_rate=0.05,
                                min_samples_leaf=40, l2_regularization=1.0)
# Modelo final: igual ao raso, com árvores de profundidade 2 (no máximo
# interações de 2 variáveis em cada árvore).
PARAMETROS_BOOSTING_SIMPLES = {**PARAMETROS_BOOSTING_RASO, 'max_depth': 2}


MODELOS = {
    'ridge': lambda *a: _ridge(*a),
    'ridge_simples': lambda *a: _ridge(*a, interacoes=False),
    'boosting': lambda *a: _boosting(*a[:6]),
    'boosting_raso': lambda *a: _boosting(*a[:6], **PARAMETROS_BOOSTING_RASO),
    'boosting_simples': lambda *a: _boosting(*a[:6], **PARAMETROS_BOOSTING_SIMPLES),
}

# Modelo escolhido para a entrega (vault "D30 Modelo simples final" e "D31
# Calor como dias acima de 32 °C"): boosting com árvores de profundidade 2 e
# só 3 variáveis de clima -- chuva total em J3 (30/nov-8/jan) e dias com
# máxima >= 32 °C (sem tendência) em J3 e J4 (9/jan-29/abr). Sem UF, sem
# RONI e sem solo: fora da amostra não melhoraram o erro.
CONFIG_MODELO_FINAL = dict(
    janelas=JANELAS_VERAO,
    variaveis=['prec_total', 'dias_calor'],
    excluir=('prec_total_maturacao', 'UF'),
    usar_global=False,
    usar_solo=False,
    modelos=('boosting_simples',),
)


# ---------------------------------------------------------------------------
# Validação em janela expansiva
# ---------------------------------------------------------------------------

def _dobra(df, T, janelas, usar_local, usar_global, usar_solo, variaveis, excluir=()):
    """Treino (anos < T) e teste (ano T) de uma dobra da janela expansiva:
    tendência ajustada no treino, só linhas com clima nas `janelas`.
    `excluir`: colunas de clima a tirar das variáveis (ex.:
    'prec_total_maturacao'); 'UF' tira a UF (todas as linhas viram 'BR')."""
    treino, teste = df[df['ano'] < T], df[df['ano'] == T]
    niveis = ajustar_tendencia(treino)
    tr = treino.assign(tend=prever_tendencia(treino, niveis))
    tr = tr[tem_clima(tr, janelas, variaveis, excluir) & tr['tend'].notna()]
    te = teste.assign(tend=prever_tendencia(teste, niveis))
    te = te[tem_clima(te, janelas, variaveis, excluir) & te['tend'].notna()]
    Xtr, Xte = montar_variaveis(tr, te, janelas, usar_local, usar_global, usar_solo, variaveis)
    Xtr, Xte = Xtr.drop(columns=list(excluir), errors='ignore'), Xte.drop(columns=list(excluir), errors='ignore')
    if 'UF' in excluir:
        tr, te = tr.assign(UF='BR'), te.assign(UF='BR')
    ytr = (tr[ALVO] - tr['tend']).to_numpy()
    wtr = (tr[PESO] / tr[PESO].mean()).to_numpy()
    return tr, te, Xtr, Xte, ytr, wtr


def validar(base, anos_teste=range(2019, 2026), janelas=JANELAS_TODAS, modelos=('ridge', 'boosting'),
            usar_local=True, usar_global=True, usar_solo=True, variaveis=None, excluir=()):
    """Para cada ano T: ajusta a tendência com os anos < T, treina os
    modelos no desvio (só linhas com clima nas `janelas`), prevê T.

    Devolve uma linha por (micro, ano de teste) com o realizado, a área,
    `tem_clima`, os baselines e, para cada modelo, a previsão `modelo`
    (só onde há clima) e `modelo_B` (tendência onde não há clima)."""
    df = preparar_base(base)
    saidas = []
    for T in anos_teste:
        treino, teste = df[df['ano'] < T], df[df['ano'] == T]
        if teste.empty:
            continue
        b = baselines(treino, teste)
        res = teste[['code_micro', 'UF', 'ano', ALVO, PESO]].join(b)
        res['tem_clima'] = tem_clima(teste, janelas, variaveis, excluir)
        tr, te, Xtr, Xte, ytr, wtr = _dobra(df, T, janelas, usar_local, usar_global, usar_solo, variaveis, excluir)
        for nome in modelos:
            if te.empty or tr.empty:
                res[nome] = np.nan
                res[f'{nome}_B'] = res['tendencia']
                continue
            desvio, info = MODELOS[nome](Xtr, ytr, wtr, Xte, tr['UF'], te['UF'], tr['ano'])
            res[nome] = np.nan
            res.loc[te.index, nome] = res.loc[te.index, 'tendencia'] + desvio
            res[f'{nome}_B'] = res[nome].fillna(res['tendencia'])
            if info:
                res[f'{nome}_info'] = str(info)
        saidas.append(res)
    return pd.concat(saidas)


def mae(prev, real, peso=None):
    erro = np.abs(np.asarray(prev, float) - np.asarray(real, float))
    return float(np.average(erro, weights=peso)) if peso is not None else float(erro.mean())


def avaliar(res, metodos, avaliacao='A'):
    """MAE ponderado pela área e sem peso, por ano e no total.

    A: só linhas com clima e com todas as previsões (mesmas linhas para
    todos os métodos). B: todas as linhas com tendência; os modelos usam
    a tendência onde não há clima (`<modelo>_B`)."""
    r = res[res['tem_clima']] if avaliacao == 'A' else res
    r = r.dropna(subset=list(metodos))
    linhas = []
    for ano, g in list(r.groupby('ano')) + [('total', r)]:
        linha = {'ano': ano, 'linhas': len(g)}
        if avaliacao == 'B':
            linha['% área com clima'] = round(100 * g.loc[g['tem_clima'], PESO].sum() / g[PESO].sum())
        for m in metodos:
            linha[f'{m} (pond.)'] = round(mae(g[m], g[ALVO], g[PESO]))
        for m in metodos:
            linha[f'{m} (sem peso)'] = round(mae(g[m], g[ALVO]))
        linhas.append(linha)
    return pd.DataFrame(linhas).set_index('ano')


# ---------------------------------------------------------------------------
# Leitura do modelo final: incerteza e o que ele aprendeu
# ---------------------------------------------------------------------------

def ic_ganho_bootstrap(res, metodo, referencia='tendencia', n=2000, seed=0, nivel=95):
    """Ganho de MAE ponderado (referência - método, avaliação A) com
    intervalo por bootstrap de ANOS inteiros: os erros de um mesmo ano
    andam juntos (uma seca atinge a região toda), então o ano é a unidade
    de reamostragem, e não a linha."""
    r = res[res['tem_clima']].dropna(subset=[metodo, referencia])
    por_ano = {a: g for a, g in r.groupby('ano')}
    def ganho(g):
        return mae(g[referencia], g[ALVO], g[PESO]) - mae(g[metodo], g[ALVO], g[PESO])
    rng = np.random.default_rng(seed)
    anos = list(por_ano)
    amostras = [ganho(pd.concat([por_ano[a] for a in rng.choice(anos, len(anos))])) for _ in range(n)]
    cauda = (100 - nivel) / 2
    return {'ganho': round(ganho(r)), 'ic_inf': round(np.percentile(amostras, cauda)),
            'ic_sup': round(np.percentile(amostras, 100 - cauda)), 'anos': len(anos)}


def importancia_permutacao(base, anos_teste=range(2019, 2026), n_rep=20, seed=0, **config):
    """Importância por permutação FORA da amostra: em cada ano de teste,
    embaralha uma variável entre as linhas daquele ano e mede quanto o MAE
    ponderado sobe. Usa só o modelo boosting da `config`."""
    config = {**CONFIG_MODELO_FINAL, **config}
    parametros = {'boosting_simples': PARAMETROS_BOOSTING_SIMPLES, 'boosting_raso': PARAMETROS_BOOSTING_RASO,
                  'boosting': {}}[config['modelos'][0]]
    df = preparar_base(base)
    rng = np.random.default_rng(seed)
    erros = []
    for T in anos_teste:
        tr, te, Xtr, Xte, ytr, wtr = _dobra(df, T, config['janelas'], True, config['usar_global'],
                                            config['usar_solo'], config['variaveis'], config.get('excluir', ()))
        if te.empty:
            continue
        modelo, categorias = _ajustar_boosting(Xtr, ytr, wtr, tr['UF'], **parametros)
        X = _codificar_uf(Xte, te['UF'], categorias)
        y, w = (te[ALVO] - te['tend']).to_numpy(), te[PESO].to_numpy()
        base_erro = np.abs(modelo.predict(X) - y)
        for c in [c for c in X.columns if c not in config.get('excluir', ())]:
            for _ in range(n_rep):
                Xp = X.copy()
                Xp[c] = rng.permutation(Xp[c].to_numpy())
                erros.append({'variavel': c, 'ano': T, 'w': w.sum(),
                              'aumento': np.average(np.abs(modelo.predict(Xp) - y) - base_erro, weights=w)})
    e = pd.DataFrame(erros)
    # média dos anos ponderada pela área de cada ano (= MAE ponderado total)
    tab = e.groupby('variavel').apply(lambda g: np.average(g['aumento'], weights=g['w']), include_groups=False)
    return tab.sort_values(ascending=False).round().rename('aumento do MAE (kg/ha)')


def ajustar_modelo_final(base, ate_ano=2025, **config):
    """Ajusta o modelo final com todos os anos < `ate_ano` (a última dobra
    da validação). Devolve o modelo e a matriz de treino com a UF
    codificada, para gráficos de efeito (dependência parcial)."""
    config = {**CONFIG_MODELO_FINAL, **config}
    df = preparar_base(base)
    tr, _, Xtr, _, ytr, wtr = _dobra(df, ate_ano, config['janelas'], True, config['usar_global'],
                                     config['usar_solo'], config['variaveis'], config.get('excluir', ()))
    modelo, categorias = _ajustar_boosting(Xtr, ytr, wtr, tr['UF'], **PARAMETROS_BOOSTING_SIMPLES)
    return modelo, _codificar_uf(Xtr, tr['UF'], categorias)
