# Análise e Predição de Preços de Imóveis

Análise de apartamentos à venda em Brasília (Asa Sul e Asa Norte) e construção de um modelo de regressão para estimar o preço a partir de área, quartos, suítes, vagas e bairro.

## Estrutura do projeto

```text
Script/
  01_eda.py                 analise exploratoria inicial
  02_limpeza.py              limpeza e padronizacao da base
  03_analise.py               estatisticas, outliers e correlacoes
  04_pipeline_regressao.py    comparacao de modelos de regressao
  05_avaliacao_modelo.py      avaliacao detalhada do modelo final
  06_modelo_final.py          treino final, salvamento e prever_preco()
Data/            base bruta, base limpa e resultados intermediarios
Modelo/           modelo treinado (.joblib) e metadados
Resultados/       metricas e graficos da avaliacao final
```

Cada script lê a saída do anterior (a base bruta em `Data/`, depois a base limpa) e roda de forma independente com `python Script/0N_*.py`.

## 01 · EDA

Primeiro contato com a base: shape, tipos, nulos, valores únicos, duplicidades e distribuição das variáveis principais, antes de qualquer alteração.

## 02 · Limpeza

Conversão segura de `preco`, `preco_m2` e das variáveis numéricas, correção de registros com erro de preenchimento confirmado pela descrição do anúncio, marcação de registros suspeitos e geração da base limpa.

Correções aplicadas (confirmadas no texto do anúncio):

| Código | Campo | Valor corrigido |
| --- | --- | --- |
| 1401812 | area_m2 | 140 |
| 1061558 | preco | 2.200.000 |
| 880341018-251 | vagas | 1 |
| 1410263 | area_m2 | 31 |

Um registro com preço de R$ 810.000.000 não teve o valor correto confirmado — foi mantido na base, mas marcado como suspeito e excluído da modelagem.

Resultado: **1.698 registros** na base limpa, **1.697 válidos** para análise/modelagem.

## 03 · Análise estatística

Descritivas, histogramas, boxplots, outliers (IQR e Z-score) e correlações.

| Variável | Pearson c/ preço | Spearman c/ preço |
| --- | ---: | ---: |
| area_m2 | 0,897 | 0,920 |
| suites | 0,591 | 0,495 |
| vagas | 0,560 | 0,477 |
| quartos | 0,509 | 0,741 |

`area_m2` domina a relação com o preço nas duas medidas.

O preço tem forte assimetria positiva (skew ≈ **6,83**). Aplicando `log_preco = np.log1p(preco)` a assimetria cai para ≈ **0,16** — por isso o alvo dos modelos é o log do preço (convertido de volta com `np.expm1` nas previsões).

## 04 · Comparação de modelos

Pipeline: imputação por mediana + indicador de ausência e padronização nas numéricas; imputação pela moda + one-hot em `bairro`. Split 80/20, `random_state=42`.

| Modelo | MAE | RMSE | R² preço | R² log |
| --- | ---: | ---: | ---: | ---: |
| **Random Forest** | 185.929 | 397.475 | 0,901 | 0,915 |
| Ridge | 376.493 | 1.970.566 | -1,436 | 0,818 |
| Regressão Linear | 376.929 | 1.975.533 | -1,448 | 0,818 |
| Baseline (mediana) | 718.214 | 1.268.029 | -0,009 | -0,048 |

Ridge e Linear têm bom R² no log do preço, mas ao desfazer o log (`expm1`) alguns imóveis de valor muito alto geram previsões extremas que destroem o R² e o RMSE na escala original — o Random Forest não sofre esse efeito e é o modelo escolhido.

## 05 · Avaliação do modelo final

Random Forest reavaliado com o mesmo split 80/20:

| Métrica | Resultado |
| --- | ---: |
| MAE | R$ 185.929 |
| RMSE | R$ 397.475 |
| R² no preço | 0,901 |
| R² no log do preço | 0,915 |
| Mediana do erro percentual | 10,16% |

O modelo explica ~90% da variação dos preços no teste; metade das previsões erra menos de 10,16%. Os maiores erros concentram-se nos imóveis de maior valor (menos representados na base).

Importância de variáveis (Random Forest): `area_m2` domina com ~92%; o restante se divide entre indicador de ausência de vagas, vagas, indicador de ausência de suítes, quartos, suítes e os dummies de bairro (Asa Sul/Asa Norte).

Gráficos e CSVs salvos em `Resultados/`.

## 06 · Modelo final

Treinado com toda a base válida (1.697 registros) e salvo em `Modelo/modelo_random_forest_imoveis.joblib`, com metadados em `Modelo/metadados_modelo.json`.

```python
prever_preco(modelo, area_m2=100, quartos=3, suites=1, vagas=1, bairro="ASA NORTE")
# R$ 1.358.014,20
```

`suites` e `vagas` ausentes podem ser passados como `np.nan` — o pipeline trata isso automaticamente.

## Principais dificuldades

- **Qualidade dos dados**: valores de preenchimento claramente errados (ex.: preço 2.200 em vez de 2.200.000, área 1,4 em vez de 140 m²) exigiram diferenciar erro de digitação de outlier real antes de remover ou corrigir qualquer coisa.
- **Valores ausentes**: `suites` e `vagas` tinham bastante ausência — tratados com `SimpleImputer` (mediana) + indicador de ausência, em vez de descartar os registros.
- **Assimetria do preço**: corrigida com `log1p`/`expm1`.
- **Outliers**: IQR e Z-score usados só como ferramenta de investigação, nunca como regra automática de exclusão — imóveis de alto padrão podem ser legitimamente caros.

## Conclusão

A preparação e correção cuidadosa da base foi decisiva para o resultado final. `area_m2` é, de longe, a variável mais relevante para o preço, o que a EDA já indicava pelas correlações. Entre os modelos testados, o Random Forest teve o melhor desempenho (R² ≈ 0,90, erro percentual mediano ≈ 10%) e foi o escolhido; o modelo final está salvo e pronto para gerar novas previsões sem retreinar.

## Tecnologias

Python · Pandas · NumPy · Matplotlib · SciPy · Scikit-learn · Joblib

## Fluxo

```text
Data (bruta) -> 01_eda -> 02_limpeza -> Data (limpa) -> 03_analise
   -> 04_pipeline_regressao -> Random Forest selecionado
   -> 05_avaliacao_modelo -> 06_modelo_final -> Modelo salvo
```
