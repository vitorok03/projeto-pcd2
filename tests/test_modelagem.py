"""Testes da modelagem: tendência ajustada só no treino, baselines e validação."""
import numpy as np
import pandas as pd
import pytest

from soja_clima.modelagem import (ajustar_tendencia, avaliar, baselines, preparar_base,
                                  prever_tendencia, validar, JANELAS_TODAS, colunas_clima,
                                  VARIAVEIS_CHUVA, VARIAVEIS_TEMPERATURA, VARIAVEIS_CALOR,
                                  ajustar_modelo_final, ic_ganho_bootstrap, importancia_permutacao)


def _painel(n_micros=6, anos=range(2009, 2022), seed=0):
    """Painel sintético: rendimento = nível + 50 kg/ha/ano + 300 x chuva padronizada."""
    rng = np.random.default_rng(seed)
    linhas = []
    for i in range(n_micros):
        codigo = f'51{i:03d}' if i < 3 else f'43{i:03d}'   # 3 micros em MT, 3 no RS
        for ano in anos:
            linha = {'code_micro': codigo, 'ano': ano, 'area_colhida_ha': 1000.0 * (i + 1),
                     'roni_medio': rng.normal(), 'clay_0-5cm_mean': 300.0 + i}
            chuva = rng.normal()
            for c in colunas_clima(JANELAS_TODAS, VARIAVEIS_CHUVA + VARIAVEIS_TEMPERATURA + VARIAVEIS_CALOR):
                linha[c] = rng.normal() + (chuva if c.startswith('prec_total') else 0)
            linha['rendimento_kg_ha'] = 2500 + 100 * i + 50 * (ano - 2009) + 300 * chuva
            linhas.append(linha)
    return pd.DataFrame(linhas)


def test_tendencia_recupera_inclinacao_e_nao_usa_o_teste():
    df = preparar_base(_painel())
    treino = df[df['ano'] < 2019]
    niveis = ajustar_tendencia(treino)
    assert niveis['inclinacao'].between(20, 80).all()   # 50 kg/ha/ano + ruído da chuva (±300 kg/ha)
    # mudar o ano de teste não muda a tendência ajustada no treino
    teste = df[df['ano'] == 2019].copy()
    p1 = prever_tendencia(teste, niveis)
    teste['rendimento_kg_ha'] = 0
    assert np.allclose(p1, prever_tendencia(teste, ajustar_tendencia(treino)))


def test_micro_com_pouco_historico_fica_sem_tendencia():
    df = preparar_base(_painel())
    df = df[~((df['code_micro'] == '51000') & (df['ano'] < 2016))]   # só 3 anos antes de 2019
    niveis = ajustar_tendencia(df[df['ano'] < 2019])
    assert '51000' not in niveis.index


def test_persistencia_e_media5():
    df = preparar_base(_painel())
    treino, teste = df[df['ano'] < 2019], df[df['ano'] == 2019]
    b = baselines(treino, teste)
    m = teste['code_micro'] == '51001'
    ultimo = treino[(treino['code_micro'] == '51001') & (treino['ano'] == 2018)]['rendimento_kg_ha'].iloc[0]
    assert b.loc[m, 'persistencia'].iloc[0] == ultimo
    esperado5 = treino[treino['code_micro'] == '51001'].sort_values('ano')['rendimento_kg_ha'].iloc[-5:].mean()
    assert b.loc[m, 'media5'].iloc[0] == pytest.approx(esperado5)


def test_validar_modelo_bate_a_tendencia_quando_o_clima_explica():
    res = validar(_painel(n_micros=8), anos_teste=range(2018, 2022))
    tab = avaliar(res, ['tendencia', 'ridge', 'boosting'], 'A')
    assert tab.loc['total', 'ridge (pond.)'] < tab.loc['total', 'tendencia (pond.)']
    assert res['ridge_B'].notna().all()


def test_validar_sem_clima_cai_na_tendencia():
    df = _painel(n_micros=8)
    df.loc[df['ano'] == 2020, 'prec_total_plantio'] = np.nan
    res = validar(df, anos_teste=[2020], modelos=('ridge',))
    assert not res['tem_clima'].any()
    assert np.allclose(res['ridge_B'], res['tendencia'])


def test_modelo_final_usa_so_3_variaveis_de_clima_sem_uf_e_bate_a_tendencia():
    from soja_clima.modelagem import CONFIG_MODELO_FINAL, _dobra, preparar_base
    df = preparar_base(_painel(n_micros=8))
    cfg = CONFIG_MODELO_FINAL
    tr, te, Xtr, Xte, _, _ = _dobra(df, 2019, cfg['janelas'], True, cfg['usar_global'], cfg['usar_solo'],
                                    cfg['variaveis'], cfg['excluir'])
    assert list(Xtr.columns) == ['prec_total_floracao_enchimento', 'dias_calor_floracao_enchimento',
                                 'dias_calor_maturacao']
    assert (tr['UF'] == 'BR').all()                      # sem UF
    res = validar(_painel(n_micros=8), anos_teste=range(2017, 2022), **CONFIG_MODELO_FINAL)
    tab = avaliar(res, ['tendencia', 'boosting_simples'], 'A')
    assert tab.loc['total', 'boosting_simples (pond.)'] < tab.loc['total', 'tendencia (pond.)']


def test_coluna_excluida_nao_e_exigida():
    """Sem chuva em J4 a linha continua no modelo que exclui essa coluna."""
    from soja_clima.modelagem import CONFIG_MODELO_FINAL
    df = _painel(n_micros=8)
    df.loc[df['ano'] == 2020, 'prec_total_maturacao'] = np.nan
    res = validar(df, anos_teste=[2020], **CONFIG_MODELO_FINAL)
    assert res['tem_clima'].all() and res['boosting_simples'].notna().all()


def test_linha_sem_variavel_nao_usada_continua_no_modelo():
    """`tem_clima` olha só as variáveis que o modelo usa: faltar dias_secos
    não tira a linha de um modelo que usa só prec_total."""
    df = _painel(n_micros=8)
    df.loc[df['ano'] == 2020, 'dias_secos_maturacao'] = np.nan
    res = validar(df, anos_teste=[2020], janelas=['maturacao'], variaveis=['prec_total'],
                  modelos=('ridge_simples',), usar_global=False, usar_solo=False)
    assert res['tem_clima'].all() and res['ridge_simples'].notna().all()


CONFIG_TESTE = dict(janelas=['maturacao'], variaveis=['prec_total'], excluir=(), usar_global=False,
                    usar_solo=False, modelos=('boosting_simples',))


def test_bootstrap_por_ano_contem_o_ganho_observado():
    res = validar(_painel(n_micros=8), anos_teste=range(2017, 2022), **CONFIG_TESTE)
    ic = ic_ganho_bootstrap(res, 'boosting_simples', n=300)
    assert ic['anos'] == 5 and ic['ic_inf'] <= ic['ganho'] <= ic['ic_sup']


def test_importancia_aponta_a_variavel_que_explica_o_rendimento():
    """No painel sintético, só a chuva explica o desvio: embaralhá-la
    piora o erro; a UF não."""
    imp = importancia_permutacao(_painel(n_micros=8), anos_teste=range(2017, 2022), n_rep=5, **CONFIG_TESTE)
    assert imp['prec_total_maturacao'] > imp['UF'] + 10   # 26 contra 0 neste painel pequeno


def test_modelo_final_ajustado_so_com_anos_anteriores():
    modelo, X = ajustar_modelo_final(_painel(n_micros=8), ate_ano=2020, **CONFIG_TESTE)
    assert list(X.columns) == ['prec_total_maturacao', 'UF'] and len(X) == 8 * (2020 - 2009)
