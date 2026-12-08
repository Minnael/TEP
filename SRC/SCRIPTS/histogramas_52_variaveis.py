from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import pandas as pd
import matplotlib.pyplot as plt

pasta_scripts = Path(__file__).resolve().parent
pasta_tep = pasta_scripts.parent / 'TEP'
pasta_imagens = pasta_scripts / 'IMAGENS'

grupos = [
    (1, 11),
    (12, 22),
    (23, 32),
    (33, 41),
    (42, 52),
]


def salvar_imagens(dados, pasta_saida, titulo_origem):
    """Salva 5 figuras com os histogramas das 52 variáveis em pasta_saida."""
    pasta_saida.mkdir(parents=True, exist_ok=True)
    variaveis = dados.columns[3:].tolist()

    for inicio, fim in grupos:
        grupo = variaveis[inicio - 1 : fim]
        figura, eixos = plt.subplots(3, 4, figsize=(16, 10))
        lista_eixos = eixos.flatten()

        for i, variavel in enumerate(grupo):
            lista_eixos[i].hist(dados[variavel], bins=30, edgecolor='black')
            lista_eixos[i].set_title(variavel)
            lista_eixos[i].set_ylabel('Frequência')

        for eixo_vazio in lista_eixos[len(grupo):]:
            eixo_vazio.set_visible(False)

        figura.suptitle(
            f'Histogramas ({titulo_origem}) - Variável {inicio} a Variável {fim} ({grupo[0]} a {grupo[-1]})',
            fontsize=14,
        )
        figura.tight_layout()

        caminho_imagem = pasta_saida / f'variavel_{inicio:02d}_a_variavel_{fim:02d}.png'
        figura.savefig(caminho_imagem, dpi=150)
        plt.close(figura)
        print(f'Imagem salva em: {caminho_imagem}')


if __name__ == '__main__':
    arquivos = [
        ('01_TEP_FaultFree_Training.parquet', 'fault_free_training', 'FaultFree Training'),
        ('04_TEP_FaultFree_Testing.parquet', 'fault_free_testing', 'FaultFree Testing'),
    ]

    for arquivo_parquet, subpasta, titulo_origem in arquivos:
        dados = pd.read_parquet(pasta_tep / arquivo_parquet)
        salvar_imagens(dados, pasta_imagens / subpasta, titulo_origem)
