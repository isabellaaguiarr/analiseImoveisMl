import re
import numpy as np
import pandas as pd
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "Data" / "dfimoveis_apartamento_venda.csv"
SAIDA = RAIZ / "Data" / "dfimoveis_apartamento_venda_limpo.csv"
SAIDA_SUSPEITOS = RAIZ / "Data" / "registros_suspeitos.csv"

df = pd.read_csv(ENTRADA)
df_original = df.copy()

print("Tipo original da coluna preco:", df["preco"].dtype)
print("\nPrimeiros valores da coluna preco:\n", df["preco"].head(20))


def converter_valor_monetario(valor):
    """'R$ 2.900.000' / '2900000,50' / 2900000 -> float; invalido -> NaN."""
    if pd.isna(valor):
        return np.nan
    if isinstance(valor, (int, float, np.integer, np.floating)):
        return float(valor)

    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if texto in ("", "nan", "None", "-", "Sobconsulta", "Consulte"):
        return np.nan

    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
        texto = texto.replace(".", "")

    try:
        return float(texto)
    except ValueError:
        return np.nan


# 1. Conversao da variavel preco
nulos_preco_antes = df["preco"].isnull().sum()
df["preco"] = df["preco"].apply(converter_valor_monetario)
print("\nNulos em preco antes/depois da conversao:", nulos_preco_antes, "/", df["preco"].isnull().sum())
print("\nEstatisticas de preco depois da conversao:\n", df["preco"].describe())

# 2. Demais variaveis numericas
for coluna in ["area_m2", "quartos", "suites", "vagas"]:
    df[coluna] = pd.to_numeric(df[coluna], errors="coerce")
df["preco_m2"] = df["preco_m2"].apply(converter_valor_monetario)

# 3. Correcao de registros confirmados pela descricao do anuncio
print("\nAplicando correcoes confirmadas pela descricao dos anuncios:")
correcoes = [
    ("1401812", "area_m2", 140.0),
    ("1061558", "preco", 2200000.0),
    ("880341018-251", "vagas", 1.0),
    ("1410263", "area_m2", 31.0),
]
for codigo, coluna, valor in correcoes:
    df.loc[df["codigo"].astype(str) == codigo, coluna] = valor
    print(f"Codigo {codigo}: {coluna} corrigida para {valor}")

print("\nRegistros corrigidos:\n", df[df["codigo"].astype(str).isin([c for c, _, _ in correcoes])][
    ["codigo", "bairro", "preco", "area_m2", "quartos", "suites", "vagas"]
])
print("\nTipos depois da conversao:\n", df[["preco", "preco_m2", "area_m2", "quartos", "suites", "vagas"]].dtypes)

# 4. Valores ausentes nas variaveis usadas na modelagem
variaveis_modelagem = ["preco", "area_m2", "quartos", "suites", "vagas", "bairro"]
print("\nNulos nas variaveis principais:\n", pd.DataFrame({
    "nulos": df[variaveis_modelagem].isnull().sum(),
    "percentual": df[variaveis_modelagem].isnull().mean() * 100,
}))

# 5. Valores impossiveis
print("\nPrecos menores ou iguais a zero:", (df["preco"] <= 0).sum())
print("Areas menores ou iguais a zero:", (df["area_m2"] <= 0).sum())
print("Quartos negativos:", (df["quartos"] < 0).sum())
print("Suites negativas:", (df["suites"] < 0).sum())
print("Vagas negativas:", (df["vagas"] < 0).sum())

# 6. Investigacao de valores suspeitos
colunas_conferencia = ["codigo", "bairro", "preco", "area_m2", "quartos", "suites", "vagas"]
print("\nPrecos abaixo de 100 mil:\n", df[df["preco"] < 100_000][colunas_conferencia])
print("\nPrecos acima de 100 milhoes:\n", df[df["preco"] > 100_000_000][colunas_conferencia])
print("\nAreas menores que 10 m2:\n", df[df["area_m2"] < 10][colunas_conferencia])
print("\nVagas maiores que 10:\n", df[df["vagas"] > 10][colunas_conferencia])

# 7. Marcadores de registros suspeitos
df["preco_suspeito"] = (df["preco"] < 100_000) | (df["preco"] > 100_000_000)
df["area_suspeita"] = df["area_m2"] < 10
df["vagas_suspeitas"] = df["vagas"] > 10
df["registro_suspeito"] = df["preco_suspeito"] | df["area_suspeita"] | df["vagas_suspeitas"]

df[df["registro_suspeito"]].to_csv(SAIDA_SUSPEITOS, index=False)
print("\nQuantidade de registros com preco suspeito:", df["preco_suspeito"].sum())
print("Quantidade total de registros suspeitos:", df["registro_suspeito"].sum())
print("Arquivo de registros suspeitos salvo em:", SAIDA_SUSPEITOS)

# 8. Limpeza da base
df_limpo = df.copy()

antes = len(df_limpo)
df_limpo = df_limpo.drop_duplicates()
print("\nLinhas removidas por duplicidade total:", antes - len(df_limpo))

antes = len(df_limpo)
df_limpo = df_limpo.dropna(subset=["preco"])
print("Registros removidos por preco ausente:", antes - len(df_limpo))

antes = len(df_limpo)
df_limpo = df_limpo[df_limpo["preco"] > 0].copy()
print("Registros removidos por preco menor ou igual a zero:", antes - len(df_limpo))

antes = len(df_limpo)
df_limpo = df_limpo[df_limpo["area_m2"].isna() | (df_limpo["area_m2"] > 0)].copy()
print("Registros removidos por area menor ou igual a zero:", antes - len(df_limpo))

# vagas e areas suspeitas sem correcao conhecida viram ausentes (nao removidas)
print("\nValores de vagas acima de 10 transformados em NaN:", (df_limpo["vagas"] > 10).sum())
df_limpo.loc[df_limpo["vagas"] > 10, "vagas"] = np.nan

print("Areas menores que 10 m2 transformadas em NaN:", (df_limpo["area_m2"] < 10).sum())
df_limpo.loc[df_limpo["area_m2"] < 10, "area_m2"] = np.nan

# 9. Preco por metro quadrado calculado
df_limpo["preco_m2_calculado"] = np.where(df_limpo["area_m2"] > 0, df_limpo["preco"] / df_limpo["area_m2"], np.nan)
df_limpo["diferenca_preco_m2"] = (df_limpo["preco_m2"] - df_limpo["preco_m2_calculado"]).abs()
print("\nComparacao entre preco_m2 informado e calculado:\n", df_limpo[
    ["preco", "area_m2", "preco_m2", "preco_m2_calculado", "diferenca_preco_m2"]
].head(20))

# 10. Conferencia final
print("\nMenores precos depois da conversao:\n", df_limpo[colunas_conferencia + ["preco_suspeito"]].sort_values("preco").head(20))
print("\nMaiores precos depois da conversao:\n", df_limpo[colunas_conferencia + ["preco_suspeito"]].sort_values("preco", ascending=False).head(20))

print("\nTamanho da base original:", df_original.shape)
print("Tamanho da base depois da limpeza:", df_limpo.shape)
print("Nulos depois da limpeza:\n", df_limpo[variaveis_modelagem].isnull().sum())
print("Quantidade de precos suspeitos mantidos na base:", df_limpo["preco_suspeito"].sum())
print("Quantidade total de registros suspeitos mantidos na base:", df_limpo["registro_suspeito"].sum())

# 11. Salvamento
df_limpo.to_csv(SAIDA, index=False)
print("\nBase limpa salva em:", SAIDA)
