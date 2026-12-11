"""Diagnósticos de qualidade dos dados climáticos: faixas plausíveis,
gaps, valores repetidos suspeitos e estações fora do território
brasileiro (ex: a estação antártica do INMET, com metadado de UF
incorreto no cabeçalho)."""
import numpy as np
import pandas as pd

from .inmet import ler_arquivo_inmet

# Faixas fisicamente plausíveis para o Brasil -- ajuste se tiver estações
# em regiões com extremos conhecidos (ex: Sul tem mínimas mais baixas).
FAIXAS_PLAUSIVEIS = {
    'temperatura': (-10, 45),
    'precipitacao': (0, 150),   # mm em 1 hora
    'umidade': (0, 100),
    'vento': (0, 40),           # m/s
}

# Caixa geográfica aproximada do Brasil continental. Usada para excluir
# estações com coordenada fora do país (ex: a estação antártica do
# INMET, cujo cabeçalho traz "UF: SP" por erro de metadado, mas cujas
# coordenadas reais são -84/-79 -- muito ao sul de qualquer ponto do
# Brasil).
BRASIL_LAT = (-34, 6)
BRASIL_LON = (-74, -32)


def filtrar_estacoes_fora_do_brasil(df, coluna_lat='latitude', coluna_lon='longitude'):
    """Remove linhas cuja coordenada cai fora da caixa geográfica do
    Brasil. Retorna (df_filtrado, df_removido) -- inspecione o segundo
    antes de descartar, para confirmar que são mesmo os casos esperados."""
    dentro = (df[coluna_lat].between(*BRASIL_LAT) & df[coluna_lon].between(*BRASIL_LON))
    return df[dentro].copy(), df[~dentro].copy()


def detectar_sequencias_repetidas(df, coluna, min_repeticoes=3):
    """Sinaliza sequências de valor IDÊNTICO se repetindo por várias
    linhas seguidas na mesma coluna -- assinatura comum de sensor
    travado/saturado, não fenômeno real (ex: temp_max = 45.0°C em 3 dias
    seguidos no inverno). Espera-se que `df` já esteja ordenado por data
    e filtrado para uma única estação antes de chamar esta função."""
    valores = df[coluna]
    grupo_mudou = (valores != valores.shift()).cumsum()
    tamanhos = valores.groupby(grupo_mudou).transform('size')
    suspeitos = df[(tamanhos >= min_repeticoes) & valores.notna()].copy()
    suspeitos['tamanho_sequencia'] = tamanhos[(tamanhos >= min_repeticoes) & valores.notna()]
    return suspeitos


def diagnosticar_arquivo(path):
    """Diagnóstico leve de UM arquivo: completude, valores fora de faixa
    física, maior gap contínuo. Pensado para rodar em milhares de
    arquivos sem guardar os dados horários brutos em memória -- só o
    resumo (1 linha) é retornado."""
    df = ler_arquivo_inmet(path)

    diag = {
        'arquivo': path.split('/')[-1],
        'codigo_estacao': df['codigo_estacao'].iloc[0],
        'estacao': df['estacao'].iloc[0],
        'uf': df['uf'].iloc[0],
        'latitude': df['latitude'].iloc[0],
        'longitude': df['longitude'].iloc[0],
        'ano': df['data'].dt.year.mode()[0],
        'n_horas': len(df),
        'periodo_min': df['data'].min(),
        'periodo_max': df['data'].max(),
    }

    for var in ['temperatura', 'precipitacao', 'umidade', 'vento', 'radiacao']:
        diag[f'{var}_pct_faltante'] = round(df[var].isna().mean() * 100, 1)

    for var, (lo, hi) in FAIXAS_PLAUSIVEIS.items():
        fora = ((df[var] < lo) | (df[var] > hi)).sum()
        diag[f'{var}_fora_faixa'] = int(fora)

    faltando = df['temperatura'].isna()
    grupos = (~faltando).cumsum()
    maior_gap = faltando.groupby(grupos).sum().max() if faltando.any() else 0
    diag['maior_gap_horas_temp'] = int(maior_gap)

    return diag


# ---------------------------------------------------------------------------
# Limpeza do clima DIÁRIO antes da agregação (decisões de 10/12/2026, ver
# vault "D20 Zeros falsos de chuva" e "D21 Extremos de temperatura").
# ---------------------------------------------------------------------------

RAIO_VIZINHOS_KM = 100        # vizinhas para conferir um mês sem chuva
CHUVA_MIN_VIZINHOS_MM = 30    # se as vizinhas tiveram >= isso, o 0 mm é falha
MEDIANA_MIN_SEM_VIZINHOS_MM = 100  # regra da EDA do ENSO, só sem vizinhas
DIAS_MIN_MES = 20             # mês só é avaliado com >= 20 dias de dado
 # out-abr: estação chuvosa em todas as regiões produtoras de soja
MESES_CHUVOSOS = [10, 11, 12, 1, 2, 3, 4]
K_IQR_TEMPERATURA = 4         # extremos: fora de Q1 - 4*IQR / Q3 + 4*IQR


def _distancias_km(lat, lon):
    """Matriz de distâncias (haversine, km) entre pontos."""
    lat = np.radians(np.asarray(lat, dtype=float))
    lon = np.radians(np.asarray(lon, dtype=float))
    dlat = lat[:, None] - lat[None, :]
    dlon = lon[:, None] - lon[None, :]
    a = np.sin(dlat / 2) ** 2 + np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.sin(dlon / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def marcar_zeros_falsos_chuva(diario, coluna_lat='latitude', coluna_lon='longitude',
                              raio_km=RAIO_VIZINHOS_KM,
                              chuva_min_vizinhos_mm=CHUVA_MIN_VIZINHOS_MM,
                              mediana_min_sem_vizinhos_mm=MEDIANA_MIN_SEM_VIZINHOS_MM,
                              dias_min=DIAS_MIN_MES):
    """Marca como AUSENTE (NaN) a chuva de meses inteiros registrados com
    0 mm quando isso é falha do pluviômetro, e não seca.

    Por que acontece: o diário soma a chuva horária, e a soma de horas sem
    dado dá 0; o dia só é descartado por falta de TEMPERATURA. Um
    pluviômetro parado com o termômetro funcionando vira "0 mm".

    Regra (estação-mês com >= `dias_min` dias e total = 0 mm):
    - com estações vizinhas (até `raio_km`) no mesmo mês: é falha se a
      mediana da chuva das vizinhas for >= `chuva_min_vizinhos_mm`;
    - sem vizinhas (ou com todas as vizinhas também em 0 mm): é falha se a mediana histórica daquele mês na própria
      estação (meses com chuva) for >= `mediana_min_sem_vizinhos_mm`
      (regra usada na EDA do ENSO);
    - sem vizinhas e sem nenhum mês com chuva naquele mês do ano em toda a
      série da estação: é falha se o mês for de out a abr (estação chuvosa
      em todas as regiões de soja; nenhuma estação do país passa todos os
      janeiros sem chuva). Pega pluviômetros parados por anos seguidos.

    Nos meses marcados, `prec_total` e `dia_seco` viram NaN (temperatura
    fica). Retorna (diario_limpo, meses_marcados)."""
    df = diario.copy()
    df['data'] = pd.to_datetime(df['data'])
    df['ano_m'] = df['data'].dt.year
    df['mes_m'] = df['data'].dt.month

    mensal = (df.groupby(['codigo_estacao', 'ano_m', 'mes_m'])['prec_total']
                .agg(prec='sum', dias='count').reset_index())
    mensal = mensal[mensal['dias'] >= dias_min]
    clim = (mensal[mensal['prec'] > 0].groupby(['codigo_estacao', 'mes_m'])['prec']
            .median().rename('mediana_mes'))
    mensal = mensal.join(clim, on=['codigo_estacao', 'mes_m'])

    coords = df.groupby('codigo_estacao')[[coluna_lat, coluna_lon]].median()
    dist = _distancias_km(coords[coluna_lat], coords[coluna_lon])
    codigos = coords.index.to_numpy()
    posicao = {c: i for i, c in enumerate(codigos)}
    prec_mes = mensal.set_index(['codigo_estacao', 'ano_m', 'mes_m'])['prec']

    zeros = mensal[mensal['prec'] == 0].copy()
    medianas_viz, n_viz = [], []
    for linha in zeros.itertuples(index=False):
        i = posicao[linha.codigo_estacao]
        vizinhas = codigos[(dist[i] <= raio_km) & (dist[i] > 0)]
        valores = [prec_mes.get((v, linha.ano_m, linha.mes_m)) for v in vizinhas]
        valores = [v for v in valores if v is not None and not pd.isna(v)]
        medianas_viz.append(np.median(valores) if valores else np.nan)
        n_viz.append(len(valores))
    zeros['mediana_vizinhas'] = medianas_viz
    zeros['n_vizinhas'] = n_viz

    # vizinhas que também marcaram 0 mm não ajudam a decidir (podem estar
    # quebradas juntas, como Santarém e Monte Alegre-PA em 2025): nesse
    # caso a decisão cai nas regras sem vizinhas
    com_viz = (zeros['n_vizinhas'] > 0) & (zeros['mediana_vizinhas'] > 0)
    sem_historico = zeros['mediana_mes'].isna() & zeros['mes_m'].isin(MESES_CHUVOSOS)
    falso = (com_viz & (zeros['mediana_vizinhas'] >= chuva_min_vizinhos_mm)) | (
        ~com_viz & (zeros['mediana_mes'] >= mediana_min_sem_vizinhos_mm)) | (
        ~com_viz & sem_historico)
    marcados = zeros[falso].rename(columns={'ano_m': 'ano', 'mes_m': 'mes'})
    marcados['criterio'] = np.select(
        [(marcados['n_vizinhas'] > 0) & (marcados['mediana_vizinhas'] > 0), marcados['mediana_mes'].notna()],
        ['vizinhas', 'climatologia'], default='nunca_choveu_no_mes')

    chave = pd.MultiIndex.from_frame(marcados[['codigo_estacao', 'ano', 'mes']])
    alvo = pd.MultiIndex.from_frame(df[['codigo_estacao', 'ano_m', 'mes_m']]).isin(chave)
    df.loc[alvo, 'prec_total'] = np.nan
    if 'dia_seco' in df.columns:
        df['dia_seco'] = df['dia_seco'].astype(float)
        df.loc[alvo, 'dia_seco'] = np.nan
    return df.drop(columns=['ano_m', 'mes_m']), marcados.reset_index(drop=True)


def marcar_extremos_temperatura(diario, k=K_IQR_TEMPERATURA):
    """Marca como AUSENTE mínimas e máximas diárias fora do comportamento
    da própria estação naquele mês do ano: mínima < Q1 - k*IQR e máxima >
    Q3 + k*IQR (quartis da estação-mês, todos os anos).

    Por que assim: a mínima/máxima do dia é o extremo das leituras
    horárias, então uma única leitura errada vira o extremo (ex.: Comodoro-MT
    com -5,5 °C em 2/mar/2018, quando o Q1 de março da estação é 19,3 °C).
    Um limite fixo (ex.: < 0 °C) apagaria geadas reais no Sul e deixaria
    passar esse caso; o limite relativo à estação-mês com k=4 mantém frentes
    frias reais (ex.: 1,9 °C em Comodoro em mai/2022, frente fria
    registrada) e pega os picos isolados. Só o valor suspeito vira NaN;
    amplitude e GDD do dia também, porque dependem dele.
    Retorna (diario_limpo, resumo com as contagens)."""
    df = diario.copy()
    mes = pd.to_datetime(df['data']).dt.month
    resumo = {}
    for coluna, lado in (('temp_min', 'baixo'), ('temp_max', 'alto')):
        quartis = (df[coluna].groupby([df['codigo_estacao'], mes])
                   .quantile([0.25, 0.75]).unstack())
        chave = pd.MultiIndex.from_arrays([df['codigo_estacao'], mes])
        q1 = pd.Series(quartis[0.25].reindex(chave).to_numpy(), index=df.index)
        q3 = pd.Series(quartis[0.75].reindex(chave).to_numpy(), index=df.index)
        iqr = q3 - q1
        fora = df[coluna] < q1 - k * iqr if lado == 'baixo' else df[coluna] > q3 + k * iqr
        df.loc[fora, coluna] = np.nan
        for dependente in ('amplitude_termica', 'gdd'):
            if dependente in df.columns:
                df.loc[fora, dependente] = np.nan
        resumo[coluna] = int(fora.sum())
    return df, resumo
