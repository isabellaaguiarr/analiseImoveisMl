import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import zscore

# ============================================================
# Pessoa B — Variáveis numéricas
# Objetivos:
# - Estatísticas descritivas de preço, m², quartos e vagas
# - Distribuições: histogramas e boxplots
# - Identificação de outliers: IQR / z-score
# ============================================================

# -------------------------------------------------- #
#  Conhecer a base
#  Depois investigar qualidade
#  Converter os dados 
#  Tratar duplicados e nulos 
#  Pessoa B com estatisticas, distribuicoes e outliers 
# --------------------------------------------------- # 


# 1. Carregamento dos dados
caminho = "C:/Users/isabe/Documents/sextoSSemestre/projetoV/analiseImoveisMl/Data/dfimoveis_apartamento_venda.csv"

df_analise = pd.read_csv(caminho)
df_original = df_analise.copy()

# 2. Analise estrutural inicial
print("Quantidade de linhas e colunas:")
print(df_analise.shape)

print("\nColunas disponiveis:")
print(df_analise.columns.tolist())

print("\nTipos das variaveis:")
print(df_analise.dtypes)

print("\nPrimeiras linhas:")
print(df_analise.head())

print("\nInformacoes gerais:")
df_analise.info()


# 3. Analise de valores nulos
analise_nulos = pd.DataFrame({
    "quantidade_nulos": df_analise.isnull().sum(),
    "percentual_nulos": df_analise.isnull().mean() * 100
})

analise_nulos = analise_nulos.sort_values(
    by="percentual_nulos",
    ascending=False
)

print("\nAnalise de valores nulos:")
print(analise_nulos)


# 4. Analise de valores unicos
analise_unicos = pd.DataFrame({
    "quantidade_unicos": df_analise.nunique(dropna=False)
})

analise_unicos = analise_unicos.sort_values(
    by="quantidade_unicos",
    ascending=True
)

print("\nQuantidade de valores unicos:")
print(analise_unicos)


# 5. Analise inicial de duplicidades
print("\nLinhas totalmente duplicadas:")
print(df_analise.duplicated().sum())

print("\nCodigos duplicados:")
print(df_analise["codigo"].duplicated().sum())

print("\nIDs externos duplicados:")
print(df_analise["id_externo"].duplicated().sum())


duplicados_codigo = df_analise[
    df_analise["codigo"].duplicated(keep=False)
].sort_values("codigo")

print("\nExemplos de codigos duplicados:")
print(
    duplicados_codigo[
        [
            "codigo",
            "id_externo",
            "bairro",
            "preco",
            "area_m2",
            "quartos",
            "vagas"
        ]
    ].head(20)
)


# 6. Analise das variaveis importantes antes da conversao
colunas_principais = [
    "preco",
    "preco_m2",
    "area_m2",
    "quartos",
    "suites",
    "vagas",
    "bairro"
]

for coluna in colunas_principais:

    print(f"\nColuna: {coluna}")

    print("Tipo:")
    print(df_analise[coluna].dtype)

    print("Nulos:")
    print(df_analise[coluna].isnull().sum())

    print("Exemplos:")
    print(df_analise[coluna].dropna().head(10).tolist())


# 7. Funcao para conversao de valores monetarios
def converter_valor_brasileiro(serie):

    serie = serie.astype(str)

    serie = serie.str.replace("R$", "", regex=False)

    serie = serie.str.replace(" ", "", regex=False)

    serie = serie.str.replace(".", "", regex=False)

    serie = serie.str.replace(",", ".", regex=False)

    serie = serie.replace([
        "",
        "nan",
        "None",
        "-",
        "Sobconsulta",
        "Consulte"
    ], np.nan)

    return pd.to_numeric(
        serie,
        errors="coerce"
    )


# 8. Conversao da variavel preco
nulos_preco_antes = df_analise["preco"].isnull().sum()

df_analise["preco"] = converter_valor_brasileiro(
    df_analise["preco"]
)

nulos_preco_depois = df_analise["preco"].isnull().sum()

print("\nNulos em preco antes da conversao:")
print(nulos_preco_antes)

print("\nNulos em preco depois da conversao:")
print(nulos_preco_depois)

print("\nTipo da variavel preco:")
print(df_analise["preco"].dtype)


# 9. Conversao das demais variaveis numericas
colunas_numericas = [
    "area_m2",
    "quartos",
    "suites",
    "vagas"
]

for coluna in colunas_numericas:

    df_analise[coluna] = pd.to_numeric(
        df_analise[coluna],
        errors="coerce"
    )


# 10. Conversao de preco_m2
df_analise["preco_m2"] = pd.to_numeric(
    df_analise["preco_m2"],
    errors="coerce"
)


# 11. Conferencia dos tipos depois da conversao
print("\nTipos depois da conversao:")

print(
    df_analise[
        [
            "preco",
            "preco_m2",
            "area_m2",
            "quartos",
            "suites",
            "vagas"
        ]
    ].dtypes
)


# 12. Analise de valores ausentes nas variaveis principais
variaveis_modelagem = [
    "preco",
    "area_m2",
    "quartos",
    "suites",
    "vagas",
    "bairro"
]

nulos_modelagem = pd.DataFrame({
    "nulos": df_analise[variaveis_modelagem].isnull().sum(),
    "percentual": df_analise[variaveis_modelagem].isnull().mean() * 100
})

print("\nNulos nas variaveis principais:")
print(nulos_modelagem)


# 13. Analise de valores suspeitos
print("\nQuantidade de precos menores ou iguais a zero:")
print(
    (df_analise["preco"] <= 0).sum()
)

print("\nQuantidade de areas menores ou iguais a zero:")
print(
    (df_analise["area_m2"] <= 0).sum()
)

print("\nQuantidade de quartos negativos:")
print(
    (df_analise["quartos"] < 0).sum()
)

print("\nQuantidade de suites negativas:")
print(
    (df_analise["suites"] < 0).sum()
)

print("\nQuantidade de vagas negativas:")
print(
    (df_analise["vagas"] < 0).sum()
)


# 14. Visualizacao dos menores e maiores valores
print("\nMenores precos:")
print(
    df_analise[
        [
            "codigo",
            "bairro",
            "preco",
            "area_m2",
            "quartos",
            "vagas"
        ]
    ]
    .sort_values("preco")
    .head(10)
)

print("\nMaiores precos:")
print(
    df_analise[
        [
            "codigo",
            "bairro",
            "preco",
            "area_m2",
            "quartos",
            "vagas"
        ]
    ]
    .sort_values("preco", ascending=False)
    .head(10)
)

print("\nMenores areas:")
print(
    df_analise[
        [
            "codigo",
            "bairro",
            "preco",
            "area_m2",
            "quartos",
            "vagas"
        ]
    ]
    .sort_values("area_m2")
    .head(10)
)

print("\nMaiores areas:")
print(
    df_analise[
        [
            "codigo",
            "bairro",
            "preco",
            "area_m2",
            "quartos",
            "vagas"
        ]
    ]
    .sort_values("area_m2", ascending=False)
    .head(10)
)


# 15. Analise da distribuicao de quartos
print("\nDistribuicao de quartos:")
print(
    df_analise["quartos"]
    .value_counts(dropna=False)
    .sort_index()
)


# 16. Analise da distribuicao de suites

print("\nDistribuicao de suites:")
print(
    df_analise["suites"]
    .value_counts(dropna=False)
    .sort_index()
)


# 17. Analise da distribuicao de vagas
print("\nDistribuicao de vagas:")
print(
    df_analise["vagas"]
    .value_counts(dropna=False)
    .sort_index()
)


# 18. Analise dos bairros
print("\nQuantidade de bairros:")
print(
    df_analise["bairro"].nunique()
)

print("\nBairros com maior quantidade de anuncios:")
print(
    df_analise["bairro"]
    .value_counts()
    .head(20)
)


# 19. Criacao de uma base para limpeza
df_limpo = df_analise.copy()


# 20. Remocao de linhas totalmente duplicadas
quantidade_antes = len(df_limpo)

df_limpo = df_limpo.drop_duplicates()

quantidade_depois = len(df_limpo)

print("\nLinhas removidas por duplicidade total:")
print(
    quantidade_antes - quantidade_depois
)


# 21. Remocao de registros sem preco
quantidade_antes = len(df_limpo)

df_limpo = df_limpo.dropna(
    subset=["preco"]
)

quantidade_depois = len(df_limpo)

print("\nRegistros removidos por preco ausente:")
print(
    quantidade_antes - quantidade_depois
)


# 22. Remocao de precos impossiveis
quantidade_antes = len(df_limpo)

df_limpo = df_limpo[
    df_limpo["preco"] > 0
].copy()

quantidade_depois = len(df_limpo)

print("\nRegistros removidos por preco menor ou igual a zero:")
print(
    quantidade_antes - quantidade_depois
)


# 23. Remocao de areas impossiveis
quantidade_antes = len(df_limpo)

df_limpo = df_limpo[
    df_limpo["area_m2"].isna() |
    (df_limpo["area_m2"] > 0)
].copy()

quantidade_depois = len(df_limpo)

print("\nRegistros removidos por area menor ou igual a zero:")
print(
    quantidade_antes - quantidade_depois
)


# 24. Criacao do preco por metro quadrado calculado
df_limpo["preco_m2_calculado"] = np.where(
    df_limpo["area_m2"] > 0,
    df_limpo["preco"] / df_limpo["area_m2"],
    np.nan
)


# 25. Comparacao entre preco_m2 informado e calculado

df_limpo["diferenca_preco_m2"] = (
    df_limpo["preco_m2"] -
    df_limpo["preco_m2_calculado"]
).abs()

print("\nComparacao entre preco_m2 informado e calculado:")

print(
    df_limpo[
        [
            "preco",
            "area_m2",
            "preco_m2",
            "preco_m2_calculado",
            "diferenca_preco_m2"
        ]
    ].head(20)
)


# 26. Base especifica para analise da Pessoa B
variaveis_b = [
    "preco",
    "area_m2",
    "quartos",
    "vagas"
]

df_pessoa_b = df_limpo[
    variaveis_b
].copy()


# 27. Estatisticas descritivas
estatisticas = df_pessoa_b.describe().T

estatisticas["mediana"] = df_pessoa_b.median()

estatisticas["variancia"] = df_pessoa_b.var()

estatisticas["assimetria"] = df_pessoa_b.skew()

estatisticas["nulos"] = df_pessoa_b.isnull().sum()

estatisticas["percentual_nulos"] = (
    df_pessoa_b.isnull().mean() * 100
)

print("\nEstatisticas descritivas:")
print(estatisticas)


# 28. Estatisticas individuais de preco
print("\nEstatisticas de preco:")

print(
    df_limpo["preco"].describe()
)

print("\nMediana do preco:")
print(
    df_limpo["preco"].median()
)

print("\nAssimetria do preco:")
print(
    df_limpo["preco"].skew()
)


# 29. Estatisticas individuais de area
print("\nEstatisticas de area:")

print(
    df_limpo["area_m2"].describe()
)

print("\nMediana da area:")
print(
    df_limpo["area_m2"].median()
)

print("\nAssimetria da area:")
print(
    df_limpo["area_m2"].skew()
)


# 30. Histograma do preco
plt.figure(figsize=(10, 5))

plt.hist(
    df_limpo["preco"].dropna(),
    bins=40
)

plt.title("Distribuicao dos precos dos imoveis")
plt.xlabel("Preco")
plt.ylabel("Frequencia")

plt.tight_layout()
plt.show()


# 31. Histograma da area
plt.figure(figsize=(10, 5))

plt.hist(
    df_limpo["area_m2"].dropna(),
    bins=40
)

plt.title("Distribuicao da area dos imoveis")
plt.xlabel("Area em m2")
plt.ylabel("Frequencia")

plt.tight_layout()
plt.show()


# 32. Grafico de quantidade de quartos
contagem_quartos = (
    df_limpo["quartos"]
    .value_counts()
    .sort_index()
)

plt.figure(figsize=(10, 5))

plt.bar(
    contagem_quartos.index.astype(str),
    contagem_quartos.values
)

plt.title("Quantidade de imoveis por numero de quartos")
plt.xlabel("Quartos")
plt.ylabel("Quantidade de imoveis")

plt.tight_layout()
plt.show()


# 33. Grafico de quantidade de vagas
contagem_vagas = (
    df_limpo["vagas"]
    .value_counts()
    .sort_index()
)

plt.figure(figsize=(10, 5))

plt.bar(
    contagem_vagas.index.astype(str),
    contagem_vagas.values
)

plt.title("Quantidade de imoveis por numero de vagas")
plt.xlabel("Vagas")
plt.ylabel("Quantidade de imoveis")

plt.tight_layout()
plt.show()


# 34. Boxplot do preco
plt.figure(figsize=(10, 4))

plt.boxplot(
    df_limpo["preco"].dropna(),
    vert=False
)

plt.title("Boxplot do preco")
plt.xlabel("Preco")

plt.tight_layout()
plt.show()


# 35. Boxplot da area
plt.figure(figsize=(10, 4))

plt.boxplot(
    df_limpo["area_m2"].dropna(),
    vert=False
)

plt.title("Boxplot da area")
plt.xlabel("Area em m2")

plt.tight_layout()
plt.show()


# 36. Boxplot dos quartos
plt.figure(figsize=(10, 4))

plt.boxplot(
    df_limpo["quartos"].dropna(),
    vert=False
)

plt.title("Boxplot de quartos")
plt.xlabel("Quartos")

plt.tight_layout()
plt.show()


# 37. Boxplot das vagas
plt.figure(figsize=(10, 4))

plt.boxplot(
    df_limpo["vagas"].dropna(),
    vert=False
)

plt.title("Boxplot de vagas")
plt.xlabel("Vagas")

plt.tight_layout()
plt.show()


# 38. Funcao para identificar outliers pelo metodo IQR
def identificar_outliers_iqr(dataframe, coluna):

    dados = dataframe[coluna].dropna()

    q1 = dados.quantile(0.25)
    q3 = dados.quantile(0.75)

    iqr = q3 - q1

    limite_inferior = q1 - 1.5 * iqr
    limite_superior = q3 + 1.5 * iqr

    mascara = (
        (dataframe[coluna] < limite_inferior) |
        (dataframe[coluna] > limite_superior)
    )

    outliers = dataframe[mascara].copy()

    resultado = {
        "variavel": coluna,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "limite_inferior": limite_inferior,
        "limite_superior": limite_superior,
        "quantidade_outliers": len(outliers),
        "percentual_outliers": len(outliers) / len(dataframe) * 100
    }

    return resultado, outliers


# 39. Identificacao de outliers por IQR
resultados_iqr = []

outliers_iqr = {}

for coluna in variaveis_b:

    resultado, outliers = identificar_outliers_iqr(
        df_limpo,
        coluna
    )

    resultados_iqr.append(resultado)

    outliers_iqr[coluna] = outliers


df_resultados_iqr = pd.DataFrame(
    resultados_iqr
)

print("\nResultado da analise de outliers pelo IQR:")
print(df_resultados_iqr)


# 40. Visualizacao dos maiores outliers de preco
print("\nMaiores outliers de preco:")

print(
    outliers_iqr["preco"][
        [
            "codigo",
            "bairro",
            "preco",
            "area_m2",
            "quartos",
            "suites",
            "vagas"
        ]
    ]
    .sort_values(
        "preco",
        ascending=False
    )
    .head(30)
)


# 41. Identificacao de outliers pelo z-score
resultados_zscore = []

for coluna in variaveis_b:

    dados_validos = df_limpo[
        df_limpo[coluna].notna()
    ].copy()

    if len(dados_validos) > 1:

        dados_validos["z_score"] = np.abs(
            zscore(
                dados_validos[coluna]
            )
        )

        outliers_z = dados_validos[
            dados_validos["z_score"] > 3
        ]

        resultados_zscore.append({
            "variavel": coluna,
            "quantidade_outliers": len(outliers_z),
            "percentual_outliers": (
                len(outliers_z) /
                len(dados_validos) *
                100
            )
        })


df_resultados_zscore = pd.DataFrame(
    resultados_zscore
)

print("\nResultado da analise de outliers pelo z-score:")
print(df_resultados_zscore)


# 42. Relacao entre area e preco
dados_area_preco = df_limpo[
    ["area_m2", "preco"]
].dropna()

plt.figure(figsize=(9, 6))

plt.scatter(
    dados_area_preco["area_m2"],
    dados_area_preco["preco"],
    alpha=0.4
)

plt.title("Relacao entre area e preco")
plt.xlabel("Area em m2")
plt.ylabel("Preco")

plt.tight_layout()
plt.show()


# 43. Relacao entre quartos e preco
dados_quartos_preco = df_limpo[
    ["quartos", "preco"]
].dropna()

plt.figure(figsize=(9, 6))

plt.scatter(
    dados_quartos_preco["quartos"],
    dados_quartos_preco["preco"],
    alpha=0.4
)

plt.title("Relacao entre quartos e preco")
plt.xlabel("Quartos")
plt.ylabel("Preco")

plt.tight_layout()
plt.show()


# 44. Relacao entre vagas e preco
dados_vagas_preco = df_limpo[
    ["vagas", "preco"]
].dropna()

plt.figure(figsize=(9, 6))

plt.scatter(
    dados_vagas_preco["vagas"],
    dados_vagas_preco["preco"],
    alpha=0.4
)

plt.title("Relacao entre vagas e preco")
plt.xlabel("Vagas")
plt.ylabel("Preco")

plt.tight_layout()
plt.show()


# 45. Matriz de correlacao
variaveis_correlacao = [
    "preco",
    "area_m2",
    "quartos",
    "suites",
    "vagas"
]

matriz_correlacao = df_limpo[
    variaveis_correlacao
].corr()

print("\nMatriz de correlacao:")
print(matriz_correlacao)


# 46. Correlacao das variaveis com o preco
correlacao_preco = (
    matriz_correlacao["preco"]
    .sort_values(ascending=False)
)

print("\nCorrelacao das variaveis com o preco:")
print(correlacao_preco)


# 47. Analise de preco por bairro
analise_bairros = (
    df_limpo
    .groupby("bairro")
    .agg(
        quantidade_imoveis=("preco", "count"),
        preco_medio=("preco", "mean"),
        preco_mediano=("preco", "median"),
        area_media=("area_m2", "mean")
    )
    .sort_values(
        "quantidade_imoveis",
        ascending=False
    )
)

print("\nAnalise por bairro:")
print(
    analise_bairros.head(20)
)


# 48. Analise do preco por metro quadrado por bairro
analise_preco_m2_bairro = (
    df_limpo
    .groupby("bairro")
    .agg(
        quantidade_imoveis=("preco_m2_calculado", "count"),
        preco_m2_medio=("preco_m2_calculado", "mean"),
        preco_m2_mediano=("preco_m2_calculado", "median")
    )
    .sort_values(
        "quantidade_imoveis",
        ascending=False
    )
)

print("\nPreco por metro quadrado por bairro:")
print(
    analise_preco_m2_bairro.head(20)
)


# 49. Resumo final da base
print("\nTamanho da base original:")
print(df_original.shape)

print("\nTamanho da base depois da limpeza inicial:")
print(df_limpo.shape)

print("\nQuantidade de registros disponiveis:")
print(len(df_limpo))

print("\nQuantidade de registros com preco:")
print(df_limpo["preco"].notna().sum())

print("\nQuantidade de registros com area:")
print(df_limpo["area_m2"].notna().sum())

print("\nQuantidade de registros com quartos:")
print(df_limpo["quartos"].notna().sum())

print("\nQuantidade de registros com vagas:")
print(df_limpo["vagas"].notna().sum())