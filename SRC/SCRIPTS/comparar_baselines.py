from pathlib import Path
import numpy as np
import pandas as pd


def calcular_spe(dados_padronizados, componentes):
    """Calcula o erro quadrático de reconstrução (SPE / Q) no PCA."""
    projecao = dados_padronizados @ componentes
    reconstrucao = projecao @ componentes.T
    return np.sum((dados_padronizados - reconstrucao) ** 2, axis=1)


def resumir_deteccao(dados_teste, coluna_alarme):
    """Calcula taxa de detecção e atraso médio por falha (janela 161..220)."""
    total_corridas = dados_teste['simulationRun'].nunique()
    disparos = dados_teste[dados_teste[coluna_alarme]]
    primeiro_disparo = disparos.groupby(['faultNumber', 'simulationRun'])['sample'].min()
    falhas_com_disparo = set(primeiro_disparo.index.get_level_values(0))

    resultados = {}
    for falha in range(1, 21):
        if falha in falhas_com_disparo:
            amostras = primeiro_disparo.loc[falha]
            taxa = (len(amostras) / total_corridas) * 100
            delay = float((amostras - 160).mean())
        else:
            taxa, delay = 0.0, 0.0
        resultados[falha] = (taxa, delay)
    return resultados


def main():
    pasta_tep = Path(__file__).resolve().parent.parent / 'TEP'

    # 1. Treino apenas com operação normal (01_TEP_FaultFree_Training)
    dados_treino = pd.read_parquet(pasta_tep / '01_TEP_FaultFree_Training.parquet')
    sensores = dados_treino.columns[3:].tolist()
    matriz_treino = dados_treino[sensores].to_numpy(dtype=np.float64)

    medias = matriz_treino.mean(axis=0)
    desvios = matriz_treino.std(axis=0, ddof=1)
    treino_padrao = (matriz_treino - medias) / desvios

    # Ajuste do PCA (90% da variância explicada)
    matriz_cov = np.cov(treino_padrao, rowvar=False)
    autovalores, autovetores = np.linalg.eigh(matriz_cov)
    ordem = np.argsort(autovalores)[::-1]
    autovalores = autovalores[ordem]
    autovetores = autovetores[:, ordem]

    variancia_acum = np.cumsum(autovalores) / np.sum(autovalores)
    num_componentes = int(np.searchsorted(variancia_acum, 0.90) + 1)
    componentes = autovetores[:, :num_componentes]

    spe_treino = calcular_spe(treino_padrao, componentes)

    # Calibração justa (sem data leakage): iguala o alpha por amostra ao do Univariado 4.5σ no treino
    alpha_univ_treino = np.mean(np.any(np.abs(treino_padrao) > 4.5, axis=1))
    percentil_equivalente = (1.0 - alpha_univ_treino) * 100.0
    limite_spe = np.percentile(spe_treino, percentil_equivalente)

    # Alternativa: se quiser alinhar AMBOS a um FAR alvo de 48h (ex.: o FAR do PrefixSpan):
    # far_alvo_48h = 0.05  # 5% em 960 amostras
    # alpha_alvo = 1.0 - (1.0 - far_alvo_48h) ** (1.0 / 960)
    # limite_univ = np.percentile(np.max(np.abs(treino_padrao), axis=1), (1.0 - alpha_alvo) * 100.0)
    # limite_spe = np.percentile(spe_treino, (1.0 - alpha_alvo) * 100.0)

    print(
        f'PCA ajustado: {num_componentes} componentes | '
        f'Alpha treino (Univ 4.5σ): {alpha_univ_treino:.6f} | '
        f'Limite SPE ({percentil_equivalente:.4f}%): {limite_spe:.2f}\n'
    )

    # 2. Teste de Detecção (03_TEP_Faulty_Testing, amostras 161..220)
    dados_teste = pd.read_parquet(
        pasta_tep / '03_TEP_Faulty_Testing.parquet',
        filters=[('sample', '>=', 161), ('sample', '<=', 220)],
    ).sort_values(['faultNumber', 'simulationRun', 'sample'])

    teste_padrao = (dados_teste[sensores].to_numpy(dtype=np.float64) - medias) / desvios
    dados_teste['alarme_univ'] = np.any(np.abs(teste_padrao) > 4.5, axis=1)
    dados_teste['alarme_pca'] = calcular_spe(teste_padrao, componentes) > limite_spe

    res_univ = resumir_deteccao(dados_teste, 'alarme_univ')
    res_pca = resumir_deteccao(dados_teste, 'alarme_pca')

    print('Falha | Univariado 4.5σ (FDR / Delay) | PCA SPE calibrado (FDR / Delay)')
    print('-' * 75)
    for falha in range(1, 21):
        taxa_u, delay_u = res_univ[falha]
        taxa_p, delay_p = res_pca[falha]
        print(f'  {falha:2d}  | {taxa_u:6.1f}% / {delay_u:5.1f} amostras     | {taxa_p:6.1f}% / {delay_p:5.1f} amostras')

    # 3. Teste de Falsos Alarmes em 48h (04_TEP_FaultFree_Testing)
    dados_normais = pd.read_parquet(pasta_tep / '04_TEP_FaultFree_Testing.parquet')
    normal_padrao = (dados_normais[sensores].to_numpy(dtype=np.float64) - medias) / desvios
    total_corridas = dados_normais['simulationRun'].nunique()

    falsos_univ = dados_normais.loc[np.any(np.abs(normal_padrao) > 4.5, axis=1), 'simulationRun'].nunique()
    falsos_pca = dados_normais.loc[calcular_spe(normal_padrao, componentes) > limite_spe, 'simulationRun'].nunique()

    print('\n' + '=' * 75)
    print(f'FAR em 48h - Univariado 4.5σ:      {falsos_univ}/{total_corridas} ({(falsos_univ / total_corridas) * 100:.2f}%)')
    print(f'FAR em 48h - PCA SPE calibrado:    {falsos_pca}/{total_corridas} ({(falsos_pca / total_corridas) * 100:.2f}%)')
    print('=' * 75)


if __name__ == '__main__':
    main()