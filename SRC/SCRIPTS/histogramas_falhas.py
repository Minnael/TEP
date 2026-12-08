import pandas as pd
from histogramas_52_variaveis import pasta_imagens, pasta_tep, salvar_imagens

arquivos = [
    ('02_TEP_Faulty_Training.parquet', 'faulty_training', 'Faulty Training'),
    ('03_TEP_Faulty_Testing.parquet', 'faulty_testing', 'Faulty Testing'),
]

for arquivo_parquet, subpasta, titulo_origem in arquivos:
    caminho_arquivo = pasta_tep / arquivo_parquet
    coluna_falhas = pd.read_parquet(caminho_arquivo, columns=['faultNumber'])
    falhas = sorted(coluna_falhas['faultNumber'].unique())

    for falha in falhas:
        falha = int(falha)
        dados_falha = pd.read_parquet(caminho_arquivo, filters=[('faultNumber', '==', falha)])
        pasta_falha = pasta_imagens / subpasta / f'falha{falha}'
        salvar_imagens(dados_falha, pasta_falha, f'{titulo_origem} - Falha {falha}')

