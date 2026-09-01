import pandas as pd
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
df = pd.read_csv(RAIZ / "Data" / "dfimoveis_apartamento_venda.csv")

# 1. Estrutura geral
print("Quantidade de linhas e colunas:", df.shape)
print("\nColunas disponiveis:", df.columns.tolist())
print("\nTipos das variaveis:\n", df.dtypes)
print("\nPrimeiras linhas:\n", df.head())
print("\nInformacoes gerais:")
df.info()

# 2. Valores nulos
nulos = pd.DataFrame({
    "quantidade_nulos": df.isnull().sum(),
    "percentual_nulos": df.isnull().mean() * 100,
}).sort_values("percentual_nulos", ascending=False)
print("\nAnalise de valores nulos:\n", nulos)

# 3. Valores unicos
unicos = df.nunique(dropna=False).sort_values().to_frame("quantidade_unicos")
print("\nQuantidade de valores unicos:\n", unicos)

# 4. Duplicidades
print("\nLinhas totalmente duplicadas:", df.duplicated().sum())
print("Codigos duplicados:", df["codigo"].duplicated().sum())
print("IDs externos duplicados:", df["id_externo"].duplicated().sum())

duplicados_codigo = df[df["codigo"].duplicated(keep=False)].sort_values("codigo")
print("\nExemplos de codigos duplicados:\n", duplicados_codigo[
    ["codigo", "id_externo", "bairro", "preco", "area_m2", "quartos", "vagas"]
].head(20))

# 5. Variaveis principais antes da limpeza
colunas_principais = ["preco", "preco_m2", "area_m2", "quartos", "suites", "vagas", "bairro"]
for coluna in colunas_principais:
    print(f"\nColuna: {coluna}")
    print("Tipo:", df[coluna].dtype)
    print("Nulos:", df[coluna].isnull().sum())
    print("Exemplos:", df[coluna].dropna().head(10).tolist())

# 6. Distribuicoes discretas
for coluna in ["quartos", "suites", "vagas"]:
    print(f"\nDistribuicao de {coluna}:\n", df[coluna].value_counts(dropna=False).sort_index())

# 7. Bairros
print("\nQuantidade de bairros:", df["bairro"].nunique())
print("\nBairros com maior quantidade de anuncios:\n", df["bairro"].value_counts().head(20))
