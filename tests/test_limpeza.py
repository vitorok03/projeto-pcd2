"""Testes das correções do pipeline de 10/12/2026: zeros falsos de chuva,
extremos de temperatura, completude por variável, RONI, origem e SIDRA."""
import json

import numpy as np
import pandas as pd
import pytest

from soja_clima.agregacao import agregar_diario_para_estacao_safra
from soja_clima.merge import agregar_pacifico_safra, origem_clima_microrregiao
from soja_clima.pacifico import ler_roni
from soja_clima.qualidade import marcar_extremos_temperatura, marcar_zeros_falsos_chuva
from soja_clima.sidra import baixar_soja_sidra_api


def _diario(codigo, inicio, dias, chuva, lat=-15.0, lon=-50.0, temp_min=20.0, temp_max=30.0):
    datas = pd.date_range(inicio, periods=dias, freq='D')
    chuva = np.broadcast_to(np.asarray(chuva, dtype=float), (dias,)).copy()
    tmin = np.broadcast_to(np.asarray(temp_min, dtype=float), (dias,)).copy()
    return pd.DataFrame({
        'codigo_estacao': codigo, 'data': datas, 'latitude': lat, 'longitude': lon,
        'prec_total': chuva, 'dia_seco': (chuva < 2).astype(int),
        'temp_media': 25.0, 'temp_max': temp_max, 'temp_min': tmin,
        'gdd': 15.0, 'amplitude_termica': temp_max - tmin, 'radiacao_total': 20000.0,
    })


# --- zeros falsos -----------------------------------------------------------

def test_zero_com_vizinha_chuvosa_vira_ausente():
    # A001 com pluviômetro parado em jan/2020; A002, a ~11 km, choveu 10 mm/dia
    a = _diario('A001', '2020-01-01', 31, 0.0)
    b = _diario('A002', '2020-01-01', 31, 10.0, lat=-15.1)
    limpo, marcados = marcar_zeros_falsos_chuva(pd.concat([a, b]))
    assert len(marcados) == 1 and marcados.iloc[0]['codigo_estacao'] == 'A001'
    assert marcados.iloc[0]['criterio'] == 'vizinhas'
    assert limpo.loc[limpo['codigo_estacao'] == 'A001', 'prec_total'].isna().all()
    assert limpo.loc[limpo['codigo_estacao'] == 'A001', 'dia_seco'].isna().all()
    assert limpo.loc[limpo['codigo_estacao'] == 'A001', 'temp_media'].notna().all()  # temperatura fica
    assert limpo.loc[limpo['codigo_estacao'] == 'A002', 'prec_total'].notna().all()


def test_zero_com_vizinha_tambem_seca_e_mantido():
    # seca real: as duas estações sem chuva no mesmo mês
    a = _diario('A001', '2020-07-01', 31, 0.0)
    b = _diario('A002', '2020-07-01', 31, 0.0, lat=-15.1)
    limpo, marcados = marcar_zeros_falsos_chuva(pd.concat([a, b]))
    assert marcados.empty
    assert (limpo['prec_total'] == 0).all()


def test_zero_sem_vizinha_usa_climatologia_da_estacao():
    # estação isolada: janeiro costuma ter 300 mm, mas 2021 veio com 0 mm
    anos = [_diario('A001', f'{ano}-01-01', 31, 10.0) for ano in (2018, 2019, 2020)]
    falho = _diario('A001', '2021-01-01', 31, 0.0)
    _, marcados = marcar_zeros_falsos_chuva(pd.concat(anos + [falho]))
    assert list(marcados['ano']) == [2021]
    assert marcados.iloc[0]['criterio'] == 'climatologia'


# --- extremos de temperatura -------------------------------------------------

def test_minima_isolada_absurda_vira_ausente_e_frente_fria_fica():
    rng = np.random.default_rng(0)
    dias = 31 * 5
    tmin = 19 + rng.normal(0, 0.8, dias)
    df = pd.concat([_diario('A001', f'{ano}-03-01', 31, 5.0, temp_min=tmin[i * 31:(i + 1) * 31])
                    for i, ano in enumerate(range(2016, 2021))], ignore_index=True)
    df.loc[10, 'temp_min'] = -5.5      # leitura errada
    df.loc[40, 'temp_min'] = 15.5      # frio de verdade, dentro do plausível
    limpo, resumo = marcar_extremos_temperatura(df)
    assert np.isnan(limpo.loc[10, 'temp_min']) and np.isnan(limpo.loc[10, 'gdd'])
    assert limpo.loc[40, 'temp_min'] == 15.5
    assert resumo['temp_min'] == 1


# --- completude por variável e totais estimados ------------------------------

def test_total_estimado_e_completude_da_chuva_separada():
    df = _diario('A001', '2019-09-01', 241, 5.0)
    df['code_micro'] = '5101'
    df.loc[df.index[:30], 'prec_total'] = np.nan   # 30 dias sem chuva registrada
    df.loc[df.index[:30], 'dia_seco'] = np.nan
    res = agregar_diario_para_estacao_safra(df, usar_fases=False).iloc[0]
    assert res['completude_safra_completa'] == pytest.approx(1.0)
    assert res['completude_prec_safra_completa'] == pytest.approx(211 / 241)
    # total estimado: 5 mm/dia nos dias com dado x 241 dias (e não 5 x 211)
    assert res['prec_total_safra_completa'] == pytest.approx(5.0 * 241)


def test_chuva_abaixo_do_limiar_vira_nan_mas_temperatura_fica():
    df = _diario('A001', '2019-09-01', 241, 5.0)
    df['code_micro'] = '5101'
    df.loc[df.index[:100], 'prec_total'] = np.nan
    res = agregar_diario_para_estacao_safra(df, usar_fases=False).iloc[0]
    assert np.isnan(res['prec_total_safra_completa'])
    assert res['temp_media_safra_completa'] == pytest.approx(25.0)



def test_dias_calor_e_media_das_maximas():
    """Fase de 40 dias com 10 dias a 34 °C e 30 a 30 °C; 4 dias sem máxima
    (sensor) não contam como dias frescos: total estimado = 10/36 x 40."""
    df = _diario('A001', '2019-11-30', 40, 5.0)          # floracao_enchimento: 30/nov-8/jan
    df['code_micro'] = '5101'
    df['temp_max'] = [34.0] * 10 + [30.0] * 30
    df.loc[df.index[-4:], 'temp_max'] = np.nan
    res = agregar_diario_para_estacao_safra(df).iloc[0]
    assert res['dias_calor_floracao_enchimento'] == pytest.approx(10 / 36 * 40)
    assert res['temp_max_media_floracao_enchimento'] == pytest.approx((10 * 34 + 26 * 30) / 36)
    assert res['temp_max_abs_floracao_enchimento'] == 34.0

# --- RONI ------------------------------------------------------------------

def test_ler_roni_usa_mes_central(tmp_path):
    arq = tmp_path / 'roni.txt'
    arq.write_text("SEAS   YR  ANOM\nDJF  2020  0.50\nNDJ  2019  1.00\nOND  2019 -99.90\n")
    r = ler_roni(str(arq)).set_index(['ano', 'mes'])['roni']
    assert r[(2020, 1)] == 0.5 and r[(2019, 12)] == 1.0
    assert (2019, 11) not in r.index


def test_roni_medio_usa_out_mar():
    meses = pd.DataFrame({'ano': [2019] * 12 + [2020] * 12, 'mes': list(range(1, 13)) * 2})
    meses['oni'] = 0.0
    meses['soi'] = 0.0
    meses['roni'] = np.where(meses['mes'].isin([10, 11, 12, 1, 2, 3]), 2.0, -9.0)
    res = agregar_pacifico_safra(meses).set_index('ano')
    assert res.loc[2020, 'roni_medio'] == 2.0


# --- origem ------------------------------------------------------------------

def test_origem_substituta_so_quando_todas_as_estacoes_sao_substitutas():
    mapa = pd.DataFrame({
        'codigo_estacao': ['A1', 'A2', 'A3', 'A3'],
        'code_micro': ['100', '100', '200', '300'],
        'origem': ['dentro_do_poligono', 'substituta_por_centroide',
                   'dentro_do_poligono', 'substituta_por_centroide'],
    })
    o = origem_clima_microrregiao(mapa).set_index('code_micro')['origem']
    assert o['100'] == 'propria' and o['200'] == 'propria' and o['300'] == 'substituta'


# --- SIDRA (a partir do cache, sem rede) -------------------------------------

def test_sidra_api_le_cache_e_recalcula_rendimento(tmp_path):
    cab = {'D1C': 'x'}
    linhas = [cab]
    for var, valor in (('109', '1000'), ('216', '800'), ('214', '2400'), ('112', '3000')):
        linhas.append({'D1C': '51001', 'D1N': 'Aripuanã - MT', 'D2C': var, 'D3C': '2020', 'V': valor})
    linhas.append({'D1C': '51002', 'D1N': 'Alta Floresta - MT', 'D2C': '214', 'D3C': '2020', 'V': '-'})
    (tmp_path / 'sidra_1612_micro_2020_2020.json').write_text(json.dumps(linhas))
    soja = baixar_soja_sidra_api(2020, 2020, pasta_cache=tmp_path, anos_por_lote=1)
    assert len(soja) == 1
    linha = soja.iloc[0]
    assert linha['code_micro'] == '51001' and linha['UF'] == 'MT' and linha['NM_MICRO'] == 'Aripuanã'
    assert linha['rendimento_kg_ha'] == pytest.approx(3000.0)


def test_estacao_isolada_que_nunca_registrou_chuva_no_verao_e_falha():
    a = pd.concat([_diario('A001', f'{ano}-01-01', 31, 0.0) for ano in (2019, 2020)])
    b = _diario('A001', '2020-07-01', 31, 0.0)  # julho seco: pode ser real, fica
    _, marcados = marcar_zeros_falsos_chuva(pd.concat([a, b]))
    assert sorted(marcados['mes'].unique()) == [1]
    assert (marcados['criterio'] == 'nunca_choveu_no_mes').all()


def test_agregacao_nao_cria_combinacoes_de_estacao_e_microrregiao_que_nao_existem():
    """Regressão: pivot_table(dropna=False) criava todas as combinações
    estação x micro x safra, e o n_estacoes saía igual ao total de estações."""
    from soja_clima.agregacao import agregar_espacial_para_microrregiao
    a = _diario('A', '2019-09-01', 241, 5.0).assign(code_micro='1')
    b = _diario('B', '2020-09-01', 241, 5.0).assign(code_micro='2')
    b.loc[b.index[:100], 'prec_total'] = np.nan   # B sem chuva válida, mas com temperatura
    est = agregar_diario_para_estacao_safra(pd.concat([a, b]), usar_fases=False)
    assert len(est) == 2
    assert set(zip(est['codigo_estacao'], est['code_micro'], est['safra'])) == {('A', '1', 2020), ('B', '2', 2021)}
    micro = agregar_espacial_para_microrregiao(est, fases=['safra_completa']).set_index('code_micro')
    assert (micro['n_estacoes'] == 1).all()
    assert np.isnan(micro.loc['2', 'prec_total_safra_completa'])
    assert micro.loc['2', 'temp_media_safra_completa'] == pytest.approx(25.0)
