import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import zscore
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
df_limpo = pd.read_csv(RAIZ / "Data" / "dfimoveis_apartamento_venda_limpo.csv")

# base usada na analise: sem os registros de preco suspeito
df = df_limpo[~df_limpo["preco_suspeito"].fillna(False)].copy()
print("Quantidade total da base limpa:", len(df_limpo))
print("Quantidade utilizada na analise para modelagem:", len(df))

# 1. Estatisticas descritivas
variaveis = ["preco", "area_m2", "quartos", "vagas"]
estatisticas = df[variaveis].describe().T
estatisticas["mediana"] = df[variaveis].median()
estatisticas["variancia"] = df[variaveis].var()
estatisticas["assimetria"] = df[variaveis].skew()
estatisticas["nulos"] = df[variaveis].isnull().sum()
estatisticas["percentual_nulos"] = df[variaveis].isnull().mean() * 100
print("\nEstatisticas descritivas:\n", estatisticas)

for coluna in ["preco", "area_m2"]:
    print(f"\nEstatisticas de {coluna}:\n", df[coluna].describe())
    print(f"Mediana de {coluna}:", df[coluna].median())
    print(f"Assimetria de {coluna}:", df[coluna].skew())

# 2. Log do preco (reduz a forte assimetria positiva da distribuicao original)
df["log_preco"] = np.log1p(df["preco"])


def histograma(dados, titulo, rotulo):
    plt.figure(figsize=(10, 5))
    plt.hist(dados.dropna(), bins=40)
    plt.title(titulo)
    plt.xlabel(rotulo)
    plt.ylabel("Frequencia")
    plt.tight_layout()
    plt.show()


def boxplot(dados, titulo, rotulo):
    plt.figure(figsize=(10, 4))
    plt.boxplot(dados.dropna(), vert=False)
    plt.title(titulo)
    plt.xlabel(rotulo)
    plt.tight_layout()
    plt.show()


histograma(df["preco"], "Distribuicao dos precos dos imoveis", "Preco")
histograma(df["log_preco"], "Distribuicao logaritmica do preco", "Log do preco")
histograma(df["area_m2"], "Distribuicao da area dos imoveis", "Area em m2")

for coluna, titulo in [("quartos", "Quantidade de imoveis por numero de quartos"),
                       ("vagas", "Quantidade de imoveis por numero de vagas")]:
    contagem = df[coluna].value_counts().sort_index()
    plt.figure(figsize=(10, 5))
    plt.bar(contagem.index.astype(str), contagem.values)
    plt.title(titulo)
    plt.xlabel(coluna.capitalize())
    plt.ylabel("Quantidade de imoveis")
    plt.tight_layout()
    plt.show()

boxplot(df["preco"], "Boxplot do preco", "Preco")
boxplot(df["log_preco"], "Boxplot do log do preco", "Log do preco")
boxplot(df["area_m2"], "Boxplot da area", "Area em m2")
boxplot(df["quartos"], "Boxplot de quartos", "Quartos")
boxplot(df["vagas"], "Boxplot de vagas", "Vagas")


# 3. Outliers pelo metodo IQR
def outliers_iqr(dataframe, coluna):
    dados = dataframe[coluna].dropna()
    q1, q3 = dados.quantile(0.25), dados.quantile(0.75)
    iqr = q3 - q1
    limite_inf, limite_sup = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    mascara = (dataframe[coluna] < limite_inf) | (dataframe[coluna] > limite_sup)
    out = dataframe[mascara].copy()
    resumo = {
        "variavel": coluna, "q1": q1, "q3": q3, "iqr": iqr,
        "limite_inferior": limite_inf, "limite_superior": limite_sup,
        "quantidade_outliers": len(out), "percentual_outliers": len(out) / len(dataframe) * 100,
    }
    return resumo, out


resultados_iqr, outliers_por_coluna = [], {}
for coluna in variaveis:
    resumo, out = outliers_iqr(df, coluna)
    resultados_iqr.append(resumo)
    outliers_por_coluna[coluna] = out

print("\nResultado da analise de outliers pelo IQR:\n", pd.DataFrame(resultados_iqr))
print("\nMaiores outliers de preco:\n", outliers_por_coluna["preco"][
    ["codigo", "bairro", "preco", "area_m2", "quartos", "suites", "vagas"]
].sort_values("preco", ascending=False).head(30))

# 4. Outliers pelo Z-score
resultados_zscore = []
for coluna in variaveis:
    validos = df[df[coluna].notna()].copy()
    if len(validos) <= 1:
        continue
    validos["z_score"] = np.abs(zscore(validos[coluna]))
    out_z = validos[validos["z_score"] > 3]
    resultados_zscore.append({
        "variavel": coluna,
        "quantidade_outliers": len(out_z),
        "percentual_outliers": len(out_z) / len(validos) * 100,
    })
print("\nResultado da analise de outliers pelo z-score:\n", pd.DataFrame(resultados_zscore))

# 5. Relacoes com o preco
for x, y, titulo, rotulo_x, rotulo_y in [
    ("area_m2", "preco", "Relacao entre area e preco", "Area em m2", "Preco"),
    ("area_m2", "log_preco", "Relacao entre area e log do preco", "Area em m2", "Log do preco"),
    ("quartos", "preco", "Relacao entre quartos e preco", "Quartos", "Preco"),
    ("vagas", "preco", "Relacao entre vagas e preco", "Vagas", "Preco"),
]:
    dados = df[[x, y]].dropna()
    plt.figure(figsize=(9, 6))
    plt.scatter(dados[x], dados[y], alpha=0.4)
    plt.title(titulo)
    plt.xlabel(rotulo_x)
    plt.ylabel(rotulo_y)
    plt.tight_layout()
    plt.show()

# 6. Correlacoes com o preco
variaveis_correlacao = ["preco", "area_m2", "quartos", "suites", "vagas"]
correlacao_pearson = df[variaveis_correlacao].corr(method="pearson")
correlacao_spearman = df[variaveis_correlacao].corr(method="spearman")
correlacao_log = df[["log_preco", "area_m2", "quartos", "suites", "vagas"]].corr(method="pearson")

print("\nMatriz de correlacao de Pearson:\n", correlacao_pearson)
print("\nCorrelacao de Pearson com o preco:\n", correlacao_pearson["preco"].sort_values(ascending=False))
print("\nMatriz de correlacao de Spearman:\n", correlacao_spearman)
print("\nCorrelacao de Spearman com o preco:\n", correlacao_spearman["preco"].sort_values(ascending=False))
print("\nCorrelacao com o log do preco:\n", correlacao_log["log_preco"].sort_values(ascending=False))

# 7. Analise por bairro
analise_bairros = df.groupby("bairro").agg(
    quantidade_imoveis=("preco", "count"),
    preco_medio=("preco", "mean"),
    preco_mediano=("preco", "median"),
    area_media=("area_m2", "mean"),
).sort_values("quantidade_imoveis", ascending=False)
print("\nAnalise por bairro:\n", analise_bairros.head(20))

analise_preco_m2_bairro = df.groupby("bairro").agg(
    quantidade_imoveis=("preco_m2_calculado", "count"),
    preco_m2_medio=("preco_m2_calculado", "mean"),
    preco_m2_mediano=("preco_m2_calculado", "median"),
).sort_values("quantidade_imoveis", ascending=False)
print("\nPreco por metro quadrado por bairro:\n", analise_preco_m2_bairro.head(20))

# 8. Registros suspeitos mantidos na base limpa
if "registro_suspeito" in df_limpo.columns:
    suspeitos = df_limpo[df_limpo["registro_suspeito"].fillna(False)]
    print("\nQuantidade de registros marcados como suspeitos:", len(suspeitos))
    print("\nRegistros suspeitos:\n", suspeitos[
        ["codigo", "bairro", "preco", "area_m2", "quartos", "suites", "vagas",
         "preco_suspeito", "area_suspeita", "vagas_suspeitas"]
    ].head(50))

# 9. Resumo final
print("\nQuantidade total da base limpa:", len(df_limpo))
print("Quantidade de registros usados na analise:", len(df))
for coluna in ["preco", "area_m2", "quartos", "vagas"]:
    print(f"Quantidade de registros com {coluna}:", df[coluna].notna().sum())
print("Assimetria do preco:", df["preco"].skew())
print("Assimetria do log do preco:", df["log_preco"].skew())
