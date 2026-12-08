# Detecção e Diagnóstico Interpretável de Falhas no Processo Tennessee Eastman (TEP) utilizando Mineração de Padrões Sequenciais com *PrefixSpan*

Repositório oficial do Trabalho de Conclusão de Curso (TCC) em **Engenharia de Computação** (DCA/CT/UFRN).

- **Autor:** Minnael Campelo de Oliveira
- **Orientador:** Prof. Dr. Luiz Affonso Henderson Guedes de Oliveira (DCA/UFRN)
- **Repositório:** [https://github.com/Minnael/TEP](https://github.com/Minnael/TEP)

Este projeto implementa um pipeline modular, 100% determinístico e reprodutível para **detecção de falhas e apoio ao diagnóstico interpretável** sobre a base expandida do **Tennessee Eastman Process (TEP)** (52 variáveis monitoradas em malha fechada, 20 cenários de falha, 15,33 milhões de registros), convertendo séries temporais contínuas em logs de eventos discretos e extraindo assinaturas sequenciais fechadas com o algoritmo **PrefixSpan**.

---

## 📌 Visão Geral do Pipeline

O fluxo metodológico é dividido em **6 etapas sequenciais** com separação estrita entre treinamento (Bases 1 e 2) e validação independente (Bases 3 e 4), sem vazamento de dados (*data leakage*):

```mermaid
flowchart TD
    D1["Base 1: 01_TEP_FaultFree_Training<br/>(500 corridas × 500 am. = 250k)"] --> E2["Etapa 2: etapa2_obterMetricas.py<br/>(Régua Estatística μ ± 4,5σ)"]
    D2["Base 2: 02_TEP_Faulty_Training<br/>(20 falhas × 500 × 500 = 5,0M)"] --> E3["Etapa 3: etapa3_discretizar.py<br/>(Janela 21–80, 1ª ocorrência, First-K = 8)"]
    E2 --> E3
    E3 --> J1["SRC/JSON/banco_transacoes_tep.json<br/>(Log de Trajetórias)"]
    J1 --> E4["Etapa 4: etapa4_minerador.py<br/>(PrefixSpan Fechado, sup ≥ 50%, L ∈ [2,5])"]
    E4 --> J2["SRC/JSON/regras_tep.json<br/>(254 Assinaturas Fechadas)"]
    D3["Base 3: 03_TEP_Faulty_Testing<br/>(20 falhas × 500 × 960 = 9,6M)"] --> E5["Etapa 5: etapa5_detector.py<br/>(Janela 160–220: FDR e Detection Delay)"]
    J2 --> E5
    E2 --> E5
    D4["Base 4: 04_TEP_FaultFree_Testing<br/>(500 corridas × 960 am. = 480k / 48h)"] --> E6["Etapa 6: etapa6_falsoAlarme.py<br/>(Motor Unificado: FAR em 24.000 h)"]
    J2 --> E6
    E2 --> E6
```

---

## 📂 Estrutura do Repositório

```text
TEP/
├── Docs/
│   └── TEP + PREFIXSPAN.pdf                   # Diretrizes iniciais do pipeline
├── SRC/
│   ├── JSON/
│   │   ├── banco_transacoes_tep.json          # Log de trajetórias discretizadas (First-K, K=8)
│   │   └── regras_tep.json                    # 254 assinaturas sequenciais fechadas geradas
│   ├── SCRIPTS/
│   │   ├── IMAGENS/                           # Histogramas exploratórios gerados (PNG)
│   │   ├── histogramas_52_variaveis.py        # Histogramas das 52 variáveis (operação normal)
│   │   ├── histogramas_falhas.py              # Histogramas das 52 variáveis por falha (1 a 20)
│   │   └── comparar_baselines.py              # Experimento auxiliar: Univariado 4,5σ vs. PCA (SPE)
│   ├── TEP/                                   # [Não versionado no Git - baixar do Harvard Dataverse]
│   │   ├── 01_TEP_FaultFree_Training.{RData, parquet}
│   │   ├── 02_TEP_Faulty_Training.{RData, parquet}
│   │   ├── 03_TEP_Faulty_Testing.{RData, parquet}
│   │   └── 04_TEP_FaultFree_Testing.{RData, parquet}
│   ├── etapa1_conversor.py                    # Conversão única .RData -> Apache Parquet
│   ├── etapa2_obterMetricas.py                # Calibração de μ_j, σ_j e limites μ_j ± 4,5σ_j
│   ├── etapa3_discretizar.py                  # Discretização simbólica, 1ª ocorrência e First-K
│   ├── etapa4_minerador.py                    # Mineração de padrões sequenciais fechados (PrefixSpan)
│   ├── etapa5_detector.py                     # Casamento incremental (FDR e Detection Delay)
│   └── etapa6_falsoAlarme.py                  # Motor unificado de avaliação de falsos alarmes (FAR 48h)
├── main.py                                    # Menu interativo para execução das etapas
├── pyproject.toml                             # Especificação do projeto e dependências
├── uv.lock                                    # Lockfile reprodutível (uv)
├── .python-version                            # Versão fixa do Python (3.13)
└── README.md
```

---

## ⚙️ Configurações e Parâmetros Fixados

Todo o pipeline é **100% determinístico** (não utiliza sementes aleatórias internas; as 500 corridas por cenário são pré-geradas no benchmark oficial).

| Etapa | Script | Parâmetros e Configurações Adotadas | Saída / Métrica |
| :---: | :--- | :--- | :--- |
| **1** | [`SRC/etapa1_conversor.py`](SRC/etapa1_conversor.py) | Conversão única dos 4 `.RData` (15,33 milhões de registros, 55 colunas: 3 metadados + 52 sensores) | 4 arquivos `.parquet` em `SRC/TEP/` |
| **2** | [`SRC/etapa2_obterMetricas.py`](SRC/etapa2_obterMetricas.py) | Média ($\mu_j$) e desvio padrão amostral ($\sigma_j$, `ddof=1`) sobre 250.000 amostras normais; fator $k = 4{,}5$ ($\mu_j \pm 4{,}5\sigma_j$) | Limites `limite_inf` e `limite_sup` das 52 variáveis |
| **3** | [`SRC/etapa3_discretizar.py`](SRC/etapa3_discretizar.py) | Janela pós-falha `janela = 60` (amostras `21..80`, 3 h após injeção em $t=20$); eventos `_ALTO`/`_BAIXO`; deduplicação na 1ª ocorrência; recorte `max_eventos = 8` (*First-K*); desempate intra-amostra pela ordem canônica das colunas | [`SRC/JSON/banco_transacoes_tep.json`](SRC/JSON/banco_transacoes_tep.json) |
| **4** | [`SRC/etapa4_minerador.py`](SRC/etapa4_minerador.py) | `PrefixSpan` com `closed = True`; `suporte_percentual = 0.5` sobre denominador fixo de 500 corridas (`suporte_minimo = 250`); `min_len = 2`; `max_len = 5`; ordenação por suporte decrescente | [`SRC/JSON/regras_tep.json`](SRC/JSON/regras_tep.json) (254 assinaturas fechadas) |
| **5** | [`SRC/etapa5_detector.py`](SRC/etapa5_detector.py) | Janela pós-falha `160..220` ($\Delta t \in [0, 60]$ amostras de 3 min), sem *First-K* nem deduplicação; avaliação falha por falha ($\mathcal{R}_f$) em ordem decrescente de suporte, parando no 1º casamento | FDR (%) e *Detection Delay* médio (amostras / min) |
| **6** | [`SRC/etapa6_falsoAlarme.py`](SRC/etapa6_falsoAlarme.py) | Motor unificado ($\bigcup_f \mathcal{R}_f$, todas as 254 regras em paralelo) sobre 500 corridas normais completas (`1..960`, 48 h cada = 24.000 h), sem *First-K* | FAR em nível de corrida (%) |

---

## 📥 Obtenção dos Dados (Benchmark TEP Expandido)

Por questões de tamanho (~2,7 GB somando `.RData` e `.parquet`), a pasta `SRC/TEP/` não é versionada no Git (consta no `.gitignore`). Para reproduzir todas as etapas do zero:

1. Baixe os 4 arquivos `.RData` oficiais de **Rieth et al. (2017)** no Harvard Dataverse:
   👉 **[https://doi.org/10.7910/DVN/6C3JR1](https://doi.org/10.7910/DVN/6C3JR1)**
2. Crie a pasta `SRC/TEP/` e salve os 4 arquivos com os nomes padronizados abaixo:

| Arquivo original no Dataverse | Nome esperado em `SRC/TEP/` | Linhas | Corridas × Amostras |
| :--- | :--- | :---: | :---: |
| `TEP_FaultFree_Training.RData` | `01_TEP_FaultFree_Training.RData` | 250.000 | 500 × 500 (25 h) |
| `TEP_Faulty_Training.RData` | `02_TEP_Faulty_Training.RData` | 5.000.000 | 20 × 500 × 500 (falha após $t=20$) |
| `TEP_Faulty_Testing.RData` | `03_TEP_Faulty_Testing.RData` | 9.600.000 | 20 × 500 × 960 (falha após $t=160$) |
| `TEP_FaultFree_Testing.RData` | `04_TEP_FaultFree_Testing.RData` | 480.000 | 500 × 960 (48 h contínuas) |

> **Observação:** caso queira apenas inspecionar ou executar a **Etapa 4** (mineração de padrões), os arquivos [`SRC/JSON/banco_transacoes_tep.json`](SRC/JSON/banco_transacoes_tep.json) e [`SRC/JSON/regras_tep.json`](SRC/JSON/regras_tep.json) já estão versionados neste repositório e não dependem do download dos `.RData`.

---

## 🚀 Instalação e Instruções de Reprodução

### 1. Pré-requisitos e ambiente
Requer **Python >= 3.13** e, preferencialmente, o gerenciador [uv](https://github.com/astral-sh/uv).

```bash
git clone https://github.com/Minnael/TEP.git
cd TEP
uv sync
```

*(Alternativa via `pip`: `pip install pandas prefixspan pyarrow pyreadr matplotlib`)*

### 2. Execução via menu interativo (recomendado)
Na raiz do repositório:

```bash
uv run python main.py
```

- **Opção `1`**: executa a conversão única `.RData` → `.parquet` (`etapa1_conversor.py`).
- **Opção `2` a `6`**: executa individualmente cada etapa do pipeline.
- **Opção `7`**: executa o pipeline completo de treino e validação em sequência (**Etapas 3 → 4 → 5 → 6**).

### 3. Execução individual pela linha de comando
Com o ambiente virtual ativo:

```bash
# Etapa 1 (executada uma única vez dentro de SRC/TEP/, onde ficam os .RData)
cd SRC/TEP
python ../etapa1_conversor.py

# Etapas 2 a 6 (executadas a partir de SRC/)
cd ..
python etapa2_obterMetricas.py  # Exibe a tabela de limites μ ± 4,5σ das 52 variáveis
python etapa3_discretizar.py    # Gera JSON/banco_transacoes_tep.json
python etapa4_minerador.py      # Gera JSON/regras_tep.json (254 assinaturas fechadas)
python etapa5_detector.py       # Mede FDR e Detection Delay nas 10.000 corridas de teste
python etapa6_falsoAlarme.py    # Mede FAR unificada nas 500 corridas normais de 48 h
```

### 4. Scripts auxiliares (`SRC/SCRIPTS/`)
```bash
python SRC/SCRIPTS/histogramas_52_variaveis.py   # Gera histogramas da operação normal (Bases 1 e 4)
python SRC/SCRIPTS/histogramas_falhas.py         # Gera histogramas por falha (Bases 2 e 3)
python SRC/SCRIPTS/comparar_baselines.py         # Experimento complementar: Univariado 4,5σ vs. PCA (SPE)
```

---

## 🧾 Assinaturas Geradas (`SRC/JSON/regras_tep.json`)

O arquivo [`SRC/JSON/regras_tep.json`](SRC/JSON/regras_tep.json) contém integralmente as **254 assinaturas sequenciais fechadas** mineradas pela Etapa 4 (distribuídas em comprimento como `L=2`: 85, `L=3`: 87, `L=4`: 61 e `L=5`: 21), no formato:

```json
{
  "4": [
    [500, ["xmeas_9_ALTO", "xmv_10_ALTO"]]
  ],
  "6": [
    [500, ["xmeas_1_BAIXO", "xmv_3_ALTO", "xmeas_20_BAIXO"]],
    ...
  ]
}
```

Cada chave corresponde ao identificador da falha (`"1"` a `"20"`) e armazena uma lista de pares `[suporte_absoluto_em_500, [evento_1, ..., evento_L]]` ordenados por suporte decrescente.

---

## 📊 Cobertura das 20 Falhas do TEP e Resultados Oficiais

Entre os **20 cenários padronizados do TEP**, o pipeline extraiu assinaturas fechadas acima do corte de 50% (250/500 corridas) para **11 falhas** e registrou **0 regras** para **9 falhas**.

### 1. As 11 Falhas Contempladas (com regras mineradas)

Avaliação sobre **500 simulações independentes** por cenário na Base 3 (`sample` 160 a 220; cada amostra = 3 min):

| Falha | Descrição do Distúrbio no TEP | Regras | Assinatura Principal (Suporte no Treino) | Detecções | FDR (%) | Atraso Médio | Desv. Padrão |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **4** | Degrau na temp. da água de resfriamento do reator | 1 | `xmeas_9_ALTO → xmv_10_ALTO` (500 / 100,0%) | 500/500 | **100,0%** | **1,00 am.** (3,0 min) | 0,00 am. |
| **7** | Perda de pressão no cabeçote de C (degrau) | 39 | `xmeas_4_BAIXO → xmeas_16_BAIXO` (500 / 100,0%) | 500/500 | **100,0%** | **1,41 am.** (4,2 min) | 0,50 am. |
| **14** | Travamento (*sticking*) na válvula de resfr. do reator | 17 | `xmeas_9_BAIXO → xmv_10_BAIXO` (475 / 95,0%) | 500/500 | **100,0%** | **2,87 am.** (8,6 min) | 1,29 am. |
| **6** | Perda na alimentação de A (degrau) | 17 | `xmeas_1_BAIXO → xmv_3_ALTO → xmeas_20_BAIXO` (500 / 100,0%) | 500/500 | **100,0%** | **8,10 am.** (24,3 min) | 2,15 am. |
| **1** | Degrau na razão de alimentação A/C | 27 | `xmeas_20_BAIXO → xmeas_23_BAIXO` (468 / 93,6%) | 500/500 | **100,0%** | **9,93 am.** (29,8 min) | 2,07 am. |
| **12** | Variação aleatória na temp. da água do condensador | 2 | `xmeas_22_ALTO → xmeas_11_ALTO` (304 / 60,8%) | 500/500 | **100,0%** | **16,94 am.** (50,8 min) | 11,29 am. |
| **5** | Degrau na temp. da água do condensador | 63 | `xmeas_22_ALTO → xmeas_7_BAIXO` (499 / 99,8%) | 500/500 | **100,0%** | **17,37 am.** (52,1 min) | 2,40 am. |
| **11** | Variação aleatória na temp. da água do reator | 5 | `xmv_10_ALTO → xmeas_9_BAIXO` (351 / 70,2%) | 500/500 | **100,0%** | **23,86 am.** (71,6 min) | 12,67 am. |
| **2** | Degrau na composição do inerte B | 80 | `xmv_6_ALTO → xmeas_16_ALTO` (490 / 98,0%) | 500/500 | **100,0%** | **39,41 am.** (118,2 min) | 8,00 am. |
| **17** | Distúrbio de causa desconhecida | 2 | `xmeas_21_BAIXO → xmv_10_ALTO` (366 / 73,2%) | 391/500 | **78,2%** | **37,44 am.** (112,3 min) | 13,27 am. |
| **20** | Distúrbio de causa desconhecida | 1 | `xmv_5_BAIXO → xmeas_20_BAIXO` (277 / 55,4%) | 311/500 | **62,2%** | **43,08 am.** (129,3 min) | 11,93 am. |

- **Média nas 11 falhas contempladas:** FDR = **94,58%** | Atraso médio = **18,31 amostras** (**54,9 min**)
- **Média global nas 20 falhas do TEP:** FDR = **52,02%**

### 2. As 9 Falhas Não Contempladas (0 regras mineradas com suporte ≥ 50%)

A análise do log [`SRC/JSON/banco_transacoes_tep.json`](SRC/JSON/banco_transacoes_tep.json) classifica as 9 falhas sem assinaturas em três mecanismos bem definidos:

| Grupo | Falhas | Corridas com eventos no treino | Motivo Técnico / Estatístico |
| :--- | :---: | :---: | :--- |
| **1. Baixa observabilidade clássica** | **3, 9 e 15** | 1/500 cada | Compensadas pelas malhas de controle do TEP sem alteração observável em média ou variância estacionária (achado clássico em Chiang et al., 2001; Yin et al., 2012). |
| **2. Baixa amplitude univariada ($4{,}5\sigma$)** | **10 e 16** | 52/500 (F10) e 50/500 (F16) | Permanecem majoritariamente dentro da banda $\mu_j \pm 4{,}5\sigma_j$ na janela de 3 h, com média de 1,02 e 1,28 evento/corrida ativa — abaixo de suporte 50% e $L_{\min}=2$. |
| **3. Sem consenso sequencial rígido $\ge 50\%$** | **8, 13, 18 e 19** | 246 a 495/500 | Alta emissão de eventos, porém sem uma única sequência ordenada em $\ge 250$ corridas: ordem estocástica pulverizada na **F8** (melhor par: 35,2%), polaridade bilateral dividida na **F13** (~40% vs. ~36%) e **F19** (~23% vs. ~22%), e 246/500 corridas ativas (49,2%) na **F18**. |

### 🛡️ Avaliação de Falsos Alarmes em Operação Normal (48 Horas)
- **Horizonte avaliado:** 500 corridas independentes × 48 h = **24.000 horas** (480.000 amostras normais na Base 4) com todas as **254 regras ativas em paralelo**.
- **Corridas sem nenhum disparo:** 498 / 500 (**99,60%**).
- **Corridas com falso alarme:** 2 / 500 — **FAR = 0,40%** (contra **9,20%** em cruzamentos univariados isolados a $4{,}5\sigma$), resultado qualitativamente alinhado à diretriz de combate à fadiga de alarmes da norma **ANSI/ISA-18.2**.
  - *Corrida 268* (regra da Falha 1: `xmeas_20_BAIXO → xmeas_1_ALTO`, $t = 797 \rightarrow 809$, lacuna de 12 am. / 36 min).
  - *Corrida 348* (regra da Falha 5: `xmeas_11_ALTO → xmeas_4_BAIXO`, $t = 51 \rightarrow 403$, lacuna de 352 am. / 17,6 h — evidenciando o ganho potencial de uma restrição de *max-gap* em operação prolongada).

---

## 🔬 Discussão Técnica

1. **Contenção da Explosão Combinatória (*First-K* + Padrões Fechados):** em falhas em cascata que acionam dezenas de sensores, a mineração irrestrita gera dezenas de milhares de padrões redundantes. A combinação de deduplicação na primeira ocorrência, recorte aos primeiros $K = 8$ eventos em [`SRC/etapa3_discretizar.py`](SRC/etapa3_discretizar.py) e fechamento (`closed=True`) com $L \in [2, 5]$ em [`SRC/etapa4_minerador.py`](SRC/etapa4_minerador.py) condensou toda a base para **254 regras interpretáveis** (63 na Falha 5).
2. **Efeito do *Jitter* Temporal:** o ruído estocástico de medição faz sensores com tempos de resposta próximos permutarem a ordem de cruzamento entre corridas. Assinaturas concisas de 2 a 5 eventos equilibram resiliência ao ruído, interpretabilidade física em malha fechada e menor atraso de resposta.

---

## 📚 Referências Bibliográficas

1. **Downs, J. J., & Vogel, E. F. (1993).** *A plant-wide industrial process control problem.* Computers & Chemical Engineering, 17(3), 245–255.
2. **Chiang, L. H., Russell, E. L., & Braatz, R. D. (2001).** *Fault Detection and Diagnosis in Industrial Systems.* Springer.
3. **Yan, X., Han, J., & Afshar, R. (2003).** *CloSpan: Mining closed sequential patterns in large datasets.* SIAM International Conference on Data Mining (SDM), 166–177.
4. **Pei, J., Han, J., Mortazavi-Asl, B., Wang, J., Pinto, H., Chen, Q., Dayal, U., & Hsu, M. C. (2004).** *Mining sequential patterns by pattern-growth: The PrefixSpan approach.* IEEE Transactions on Knowledge and Data Engineering, 16(11), 1424–1440.
5. **Yin, S., Ding, S. X., Haghani, A., Hao, H., & Zhang, P. (2012).** *A comparison study on basic data-driven fault diagnosis and process monitoring methods on the benchmark Tennessee Eastman process.* Journal of Process Control, 22(9), 1567–1581.
6. **ANSI/ISA-18.2 (2016).** *Management of Alarm Systems for the Process Industries.* International Society of Automation.
7. **Rieth, C. A., Amsel, B. D., Tran, R., & Cook, M. B. (2017).** *Additional Tennessee Eastman Process Simulation Data for Anomaly Detection Evaluation.* Harvard Dataverse, V1. DOI: `10.7910/DVN/6C3JR1`.
