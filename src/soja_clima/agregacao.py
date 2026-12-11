"""Agregação temporal (diário -> estação-safra) e espacial (estação ->
microrregião). Ver o notebook de agregação para a explicação de por que
soma/média se comportam diferente nas duas direções."""
import numpy as np
import pandas as pd

# Dias esperados em cada fase (derivado dos limiares usados em
# fase_fenologica: plantio 0-39, vegetativo 40-89,
# floracao_enchimento 90-129, maturacao 130-240).
DIAS_ESPERADOS_FASE = {
    'plantio': 40,
    'vegetativo': 50,
    'floracao_enchimento': 40,
    'maturacao': 111,
}

LIMIAR_COMPLETUDE = 0.80  # abaixo disso, o valor agregado vira NaN
LIMIAR_CALOR = 32.0       # °C: máxima diária acima disso conta como dia de estresse térmico (D31)


def ano_safra(data):
    return data.year if data.month < 9 else data.year + 1


def fase_fenologica(data, safra):
    inicio = pd.Timestamp(safra - 1, 9, 1)
    dias = (data - inicio).days
    if dias < 0 or dias > 240:
        return None
    if dias < 40:
        return 'plantio'
    elif dias < 90:
        return 'vegetativo'
    elif dias < 130:
        return 'floracao_enchimento'
    else:
        return 'maturacao'


def agregar_diario_para_estacao_safra(diario_com_micro, usar_fases=True):
    """Agregação TEMPORAL (dentro da mesma estação): soma continua soma,
    média continua média, extremo continua extremo. A completude decide
    se o resultado é confiável (vira NaN abaixo do limiar).

    usar_fases=False agrega a safra inteira como um único período (bom
    para um baseline inicial); usar_fases=True quebra em
    plantio/vegetativo/floração-enchimento/maturação.

    Revisão de 10/12/2026 (vault "D22 Completude por variável e totais
    estimados"):
    - a chuva tem completude PRÓPRIA (`completude_prec`, dias com chuva
      registrada), porque os zeros falsos viram NaN só na chuva
      (`qualidade.marcar_zeros_falsos_chuva`); temperatura, radiação e GDD
      usam `completude` (dias com registro);
    - somas (chuva, dias secos, GDD) são TOTAIS ESTIMADOS = média dos dias
      com dado x dias esperados da fase. Com 100% dos dias é a soma de
      sempre; com 85% a soma simples sairia 15% menor só por falta de dado.

    Revisão de 11/12/2026 (vault "D31 Calor como dias acima de 32 °C"):
    `temp_max_abs` é um único dia (o mais quente da janela), sensível a
    erro de sensor e ao número de estações. Duas medidas mais estáveis do
    calor: `dias_calor` (dias com máxima >= LIMIAR_CALOR, total estimado
    como os dias secos) e `temp_max_media` (média das máximas diárias)."""
    df = diario_com_micro.copy()
    df['safra'] = df['data'].apply(ano_safra)

    if usar_fases:
        df['fase'] = df.apply(lambda r: fase_fenologica(r['data'], r['safra']), axis=1)
        df = df.dropna(subset=['fase']).copy()
    else:
        inicio_janela = df['data'].apply(lambda d: pd.Timestamp(ano_safra(d) - 1, 9, 1))
        dentro_da_janela = (df['data'] - inicio_janela).dt.days.between(0, 240)
        df = df[dentro_da_janela].copy()
        df['fase'] = 'safra_completa'

    df['dia_seco'] = df['dia_seco'].astype(float)
    # dia sem máxima registrada fica NaN (não conta como dia "não quente")
    df['dia_quente'] = (df['temp_max'] >= LIMIAR_CALOR).astype(float).where(df['temp_max'].notna())
    agg = df.groupby(['codigo_estacao', 'code_micro', 'safra', 'fase']).agg(
        prec_media_dia=('prec_total', 'mean'),
        fracao_seca=('dia_seco', 'mean'),
        temp_media=('temp_media', 'mean'),
        temp_max_abs=('temp_max', 'max'),
        temp_max_media=('temp_max', 'mean'),
        fracao_quente=('dia_quente', 'mean'),
        temp_min_abs=('temp_min', 'min'),
        gdd_medio_dia=('gdd', 'mean'),
        amplitude_media=('amplitude_termica', 'mean'),
        radiacao_media=('radiacao_total', 'mean'),
        dias_observados=('data', 'count'),
        dias_com_chuva_registrada=('prec_total', 'count'),
    ).reset_index()

    dias_esperados_map = DIAS_ESPERADOS_FASE if usar_fases else {'safra_completa': 241}
    agg['dias_esperados'] = agg['fase'].map(dias_esperados_map)
    agg['completude'] = (agg['dias_observados'] / agg['dias_esperados']).clip(upper=1.0)
    agg['completude_prec'] = (agg['dias_com_chuva_registrada'] / agg['dias_esperados']).clip(upper=1.0)

    agg['prec_total'] = agg['prec_media_dia'] * agg['dias_esperados']
    agg['dias_secos'] = agg['fracao_seca'] * agg['dias_esperados']
    agg['gdd_acumulado'] = agg['gdd_medio_dia'] * agg['dias_esperados']
    agg['dias_calor'] = agg['fracao_quente'] * agg['dias_esperados']

    colunas_chuva = ['prec_total', 'dias_secos']
    colunas_temperatura = ['temp_media', 'temp_max_abs', 'temp_min_abs', 'gdd_acumulado',
                           'amplitude_media', 'radiacao_media', 'temp_max_media', 'dias_calor']
    agg.loc[agg['completude'] < LIMIAR_COMPLETUDE, colunas_temperatura] = np.nan
    agg.loc[agg['completude_prec'] < LIMIAR_COMPLETUDE, colunas_chuva] = np.nan
    # a completude só descreve estações que passaram no limiar (senão a
    # média da microrregião mistura estações descartadas)
    agg.loc[agg['completude'] < LIMIAR_COMPLETUDE, 'completude'] = np.nan
    agg.loc[agg['completude_prec'] < LIMIAR_COMPLETUDE, 'completude_prec'] = np.nan

    colunas_estatisticas = colunas_chuva + colunas_temperatura
    pivot = agg.pivot_table(
        index=['codigo_estacao', 'code_micro', 'safra'],
        columns='fase',
        values=colunas_estatisticas + ['completude', 'completude_prec'],
        dropna=False,  # mantém colunas inteiras de NaN (ex.: chuva toda ausente)
    )
    # dropna=False também cria todas as combinações estação x micro x safra;
    # fica só com as que existem nos dados
    chaves = agg[['codigo_estacao', 'code_micro', 'safra']].drop_duplicates()
    pivot = pivot.reindex(pd.MultiIndex.from_frame(chaves))
    pivot.columns = [f"{a}_{b}" for a, b in pivot.columns]
    return pivot.reset_index()


def agregar_espacial_para_microrregiao(base_estacao_safra, fases=None):
    """Agregação ESPACIAL (entre estações da mesma microrregião): soma e
    média viram média PONDERADA pela completude; extremo continua sendo
    max/min entre as estações (nunca uma média de extremos).

    `fases` deve bater com o que foi usado em
    agregar_diario_para_estacao_safra: None (padrão) = as 4 fases
    fenológicas; passe ['safra_completa'] se usar_fases=False lá."""
    fases = fases if fases is not None else list(DIAS_ESPERADOS_FASE.keys())
    colunas_media_ponderada = ['prec_total', 'dias_secos', 'temp_media',
                                'gdd_acumulado', 'amplitude_media', 'radiacao_media',
                                'temp_max_media', 'dias_calor']
    colunas_chuva = ['prec_total', 'dias_secos']  # ponderadas pela completude da chuva
    colunas_extremo_max = ['temp_max_abs']
    colunas_extremo_min = ['temp_min_abs']

    def agregar_grupo(grupo):
        resultado = {}
        for fase in fases:
            col_completude = f'completude_{fase}'
            col_completude_prec = f'completude_prec_{fase}'
            peso_base = grupo[col_completude] if col_completude in grupo else None
            peso_chuva = grupo[col_completude_prec] if col_completude_prec in grupo else peso_base

            for col in colunas_media_ponderada:
                nome_col = f'{col}_{fase}'
                if nome_col not in grupo:
                    continue
                valores = grupo[nome_col]
                validos = valores.notna()
                peso = peso_chuva if col in colunas_chuva else peso_base
                pesos = peso[validos].fillna(0) if peso is not None else pd.Series(1.0, index=valores[validos].index)
                resultado[nome_col] = ((valores[validos] * pesos).sum() / pesos.sum()) if pesos.sum() > 0 else np.nan

            for col in colunas_extremo_max:
                nome_col = f'{col}_{fase}'
                if nome_col in grupo:
                    resultado[nome_col] = grupo[nome_col].max()

            for col in colunas_extremo_min:
                nome_col = f'{col}_{fase}'
                if nome_col in grupo:
                    resultado[nome_col] = grupo[nome_col].min()

            if col_completude in grupo:
                resultado[col_completude] = grupo[col_completude].mean()  # só estações válidas (NaN nas demais)
            if col_completude_prec in grupo:
                resultado[col_completude_prec] = grupo[col_completude_prec].mean()

        resultado['n_estacoes'] = grupo['codigo_estacao'].nunique()
        return pd.Series(resultado)

    return (
        base_estacao_safra.groupby(['code_micro', 'safra'])
        .apply(agregar_grupo, include_groups=False)
        .reset_index()
    )
