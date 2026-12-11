"""Leitura e preparação da produção de soja do SIDRA (Tabela 1612)."""
from io import StringIO

import numpy as np
import pandas as pd


def ler_sidra_soja(path):
    """Lê um arquivo do SIDRA (tabela 1612, PAM MUNICÍPIO) e retorna uma
    tabela limpa em nível de município, com UF extraída do nome."""
    with open(path, encoding='utf-8-sig') as f:
        linhas = f.readlines()

    idx_fonte = next(i for i, l in enumerate(linhas) if l.startswith('"Fonte:'))

    # Corte manual em vez de skipfooter: o rodapé de notas do SIDRA tem
    # campos com quebra de linha dentro de aspas, o que faz o skipfooter
    # (baseado em contagem de linhas físicas) remover linhas de dado a mais.
    bloco = ''.join(linhas[2:idx_fonte])
    df = pd.read_csv(StringIO(bloco), sep=';', quotechar='"')

    extraido = df['Município'].str.extract(r'^(.*) \(([A-Z]{2})\)$')
    df['municipio'] = extraido[0]
    df['uf'] = extraido[1]

    df = df.rename(columns={
        'Ano': 'ano',
        'Área plantada (Hectares)': 'area_plantada_ha',
        'Área colhida (Hectares)': 'area_colhida_ha',
        'Quantidade produzida (Toneladas)': 'producao_ton',
        'Rendimento médio da produção (Quilogramas por Hectare)': 'rendimento_kg_ha',
    })

    colunas_numericas = ['area_plantada_ha', 'area_colhida_ha', 'producao_ton', 'rendimento_kg_ha']
    for col in colunas_numericas:
        if not pd.api.types.is_numeric_dtype(df[col]):
            df[col] = (df[col].astype(str).str.strip()
                       .replace({'-': np.nan, '..': np.nan, '...': np.nan, 'X': np.nan})
                       .str.replace('.', '', regex=False)
                       .str.replace(',', '.', regex=False)
                       .astype(float))

    return df[['municipio', 'uf', 'ano', 'area_plantada_ha', 'area_colhida_ha',
                'producao_ton', 'rendimento_kg_ha']]


def agregar_soja_para_microrregiao(producao_soja_com_micro):
    """Usar quando a soja vem por MUNICÍPIO (não já por microrregião) --
    soma é necessária aqui porque vários municípios se combinam numa
    microrregião. Rendimento NÃO é média dos rendimentos municipais --
    é recalculado a partir das somas (senão municípios pequenos pesariam
    igual a grandes)."""
    agg = producao_soja_com_micro.groupby(['code_micro', 'ano']).agg(
        area_plantada_ha=('area_plantada_ha', 'sum'),
        area_colhida_ha=('area_colhida_ha', 'sum'),
        producao_ton=('producao_ton', 'sum'),
        n_municipios=('municipio', 'nunique'),
    ).reset_index()

    agg['rendimento_kg_ha'] = np.where(
        agg['area_colhida_ha'] > 0,
        (agg['producao_ton'] * 1000) / agg['area_colhida_ha'],
        np.nan,
    )
    return agg


def preparar_soja_microrregiao(df):
    """Usar quando o SIDRA já foi exportado agregado por microrregião
    (ex: após join com geobr por 'Microrregião Geográfica'). NÃO soma
    nada -- cada linha já deveria ser (microrregião, ano). Em vez de
    assumir isso, verifica: (1) se não há duplicidade escondida na
    exportação, e (2) se o rendimento informado bate com produção/área,
    como checagem cruzada de que o parsing dos números está correto."""
    df = df.rename(columns={
        'Ano': 'ano',
        'Área plantada (Hectares)': 'area_plantada_ha',
        'Área colhida (Hectares)': 'area_colhida_ha',
        'Quantidade produzida (Toneladas)': 'producao_ton',
        'Rendimento médio da produção (Quilogramas por Hectare)': 'rendimento_kg_ha_sidra',
    })

    colunas_numericas = ['area_plantada_ha', 'area_colhida_ha', 'producao_ton', 'rendimento_kg_ha_sidra']
    for col in colunas_numericas:
        # is_numeric_dtype em vez de checar "== object": em algumas
        # versões do pandas, colunas de texto são reportadas como dtype
        # "str" em vez do "object" clássico.
        if not pd.api.types.is_numeric_dtype(df[col]):
            df[col] = (df[col].astype(str).str.strip()
                       .replace({'-': np.nan, '..': np.nan, '...': np.nan, 'X': np.nan})
                       .str.replace('.', '', regex=False)
                       .str.replace(',', '.', regex=False)
                       .astype(float))

    df['ano'] = pd.to_numeric(df['ano'], errors='coerce').astype('Int64')

    contagem = df.groupby(['code_micro', 'ano']).size()
    duplicados = contagem[contagem > 1]
    if len(duplicados) > 0:
        print(f"ATENÇÃO: {len(duplicados)} combinação(ões) code_micro-ano duplicada(s) "
              "-- a soma NÃO é dispensável neste arquivo.")
    else:
        print("OK: cada (code_micro, ano) aparece exatamente uma vez.")

    df['rendimento_kg_ha_calc'] = np.where(
        df['area_colhida_ha'] > 0,
        (df['producao_ton'] * 1000) / df['area_colhida_ha'],
        np.nan,
    )
    diff = (df['rendimento_kg_ha_calc'] - df['rendimento_kg_ha_sidra']).abs()
    divergentes = df[diff > 1]
    if len(divergentes) > 0:
        print(f"ATENÇÃO: {len(divergentes)} linha(s) onde o rendimento recalculado "
              "diverge do informado pelo SIDRA (checar parsing).")
    else:
        print("OK: rendimento recalculado bate com o do SIDRA em todas as linhas.")

    colunas_finais = ['code_micro', 'name_micro', 'abbrev_state', 'ano',
                       'area_plantada_ha', 'area_colhida_ha', 'producao_ton', 'rendimento_kg_ha_sidra']
    return df[colunas_finais].rename(columns={'rendimento_kg_ha_sidra': 'rendimento_kg_ha'})


# ---------------------------------------------------------------------------
# Soja direto da API do SIDRA (Tabela 1612, nível Microrregião Geográfica).
# Desde 10/12/2026 substitui a exportação manual `dadosSidra2005_2024.csv`
# (vault "D25 Soja pela API do SIDRA"): reprodutível, vai até a última PAM
# publicada e já traz o código da microrregião (sem casar por nome).
# ---------------------------------------------------------------------------
import json
import time
from pathlib import Path

import requests

URL_SIDRA = ("https://apisidra.ibge.gov.br/values/t/1612/n9/all/v/214,109,216,112"
             "/p/{anos}/c81/2713")
_VARIAVEIS_SIDRA = {
    '109': 'area_plantada_ha',
    '216': 'area_colhida_ha',
    '214': 'producao_ton',
    '112': 'rendimento_kg_ha_sidra',
}


def _baixar_lote_sidra(anos, tentativas=4, espera_s=5):
    """Uma chamada à API (poucos anos por vez: a API limita o tamanho da
    resposta). O IBGE às vezes devolve uma página HTML de proteção em vez
    do JSON; nesse caso espera e tenta de novo."""
    url = URL_SIDRA.format(anos=','.join(str(a) for a in anos))
    ultimo_erro = None
    for tentativa in range(tentativas):
        try:
            resposta = requests.get(url, timeout=120)
            resposta.raise_for_status()
            dados = resposta.json()
            if not isinstance(dados, list) or len(dados) < 2:
                raise ValueError('resposta sem linhas de dados')
            return dados
        except Exception as erro:
            ultimo_erro = erro
            time.sleep(espera_s * (tentativa + 1))
    raise ConnectionError(f"API do SIDRA falhou para {anos}: {ultimo_erro}")


def baixar_soja_sidra_api(ano_inicio=2005, ano_fim=2025, pasta_cache='data/raw/sidra_api',
                          anos_por_lote=4):
    """Produção, áreas e rendimento da soja por microrregião e ano.

    Cada lote de anos fica em cache como JSON em `pasta_cache`; apague a
    pasta para baixar de novo (por exemplo, quando o IBGE revisar a PAM).
    Devolve uma linha por (code_micro, ano) com code_micro (texto),
    NM_MICRO, UF, ano, area_plantada_ha, area_colhida_ha, producao_ton e
    rendimento_kg_ha (= produção / área colhida; confere com o do IBGE)."""
    pasta = Path(pasta_cache)
    pasta.mkdir(parents=True, exist_ok=True)
    anos = list(range(ano_inicio, ano_fim + 1))
    linhas = []
    for i in range(0, len(anos), anos_por_lote):
        lote = anos[i:i + anos_por_lote]
        arquivo = pasta / f"sidra_1612_micro_{lote[0]}_{lote[-1]}.json"
        if arquivo.exists():
            dados = json.loads(arquivo.read_text(encoding='utf-8'))
        else:
            dados = _baixar_lote_sidra(lote)
            arquivo.write_text(json.dumps(dados, ensure_ascii=False), encoding='utf-8')
        linhas.extend(dados[1:])  # a 1ª linha é o cabeçalho

    bruto = pd.DataFrame(linhas)
    bruto = bruto[bruto['D2C'].isin(_VARIAVEIS_SIDRA)]
    bruto['valor'] = pd.to_numeric(bruto['V'], errors='coerce')  # '-', '...', 'X' -> NaN
    tabela = (bruto.pivot_table(index=['D1C', 'D1N', 'D3C'], columns='D2C', values='valor', aggfunc='first')
                   .rename(columns=_VARIAVEIS_SIDRA).reset_index())
    nome_uf = tabela['D1N'].str.extract(r'^(.*) - ([A-Z]{2})$')
    soja = pd.DataFrame({
        'code_micro': tabela['D1C'].astype(str),
        'NM_MICRO': nome_uf[0],
        'UF': nome_uf[1],
        'ano': tabela['D3C'].astype(int),
    })
    for col in _VARIAVEIS_SIDRA.values():
        soja[col] = tabela.get(col)
    soja = soja.dropna(subset=['producao_ton', 'area_colhida_ha'], how='all')
    soja['rendimento_kg_ha'] = np.where(soja['area_colhida_ha'] > 0,
                                        soja['producao_ton'] * 1000 / soja['area_colhida_ha'], np.nan)
    divergentes = (soja['rendimento_kg_ha'] - soja['rendimento_kg_ha_sidra']).abs() > 1
    if divergentes.any():
        print(f"ATENÇÃO: {divergentes.sum()} linha(s) com rendimento recalculado diferente do IBGE")
    assert not soja.duplicated(['code_micro', 'ano']).any(), 'duplicatas (code_micro, ano) no SIDRA'
    return (soja.drop(columns='rendimento_kg_ha_sidra')
                .sort_values(['code_micro', 'ano']).reset_index(drop=True))
