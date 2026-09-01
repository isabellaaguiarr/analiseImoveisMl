import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RAIZ = Path(__file__).resolve().parent.parent
PASTA_RESULTADOS = RAIZ / "Resultados"
PASTA_RESULTADOS.mkdir(exist_ok=True)

df = pd.read_csv(RAIZ / "Data" / "dfimoveis_apartamento_venda_limpo.csv")

# 1. Base para avaliacao: sem registros de preco suspeito e sem preco ausente/invalido
df_modelo = df.copy()
if "preco_suspeito" in df_modelo.columns:
    print("Registros com preco suspeito removidos da avaliacao:", df_modelo["preco_suspeito"].fillna(False).sum())
    df_modelo = df_modelo[~df_modelo["preco_suspeito"].fillna(False)].copy()
df_modelo = df_modelo[df_modelo["preco"].notna() & (df_modelo["preco"] > 0)].copy()

# 2. Variaveis, alvo e split treino/teste (80/20)
variaveis_numericas = ["area_m2", "quartos", "suites", "vagas"]
variaveis_categoricas = ["bairro"]
features = variaveis_numericas + variaveis_categoricas

X = df_modelo[features].copy()
y = np.log1p(df_modelo["preco"])
X_treino, X_teste, y_treino, y_teste = train_test_split(X, y, test_size=0.20, random_state=42)
print("\nQuantidade de registros de treino:", len(X_treino))
print("Quantidade de registros de teste:", len(X_teste))

# 3. Pre-processamento + modelo final
preprocessador = ColumnTransformer([
    ("numericas", Pipeline([
        ("imputacao", SimpleImputer(strategy="median", add_indicator=True)),
        ("padronizacao", StandardScaler()),
    ]), variaveis_numericas),
    ("categoricas", Pipeline([
        ("imputacao", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ]), variaveis_categoricas),
])
pipeline_final = Pipeline([
    ("preprocessamento", preprocessador),
    ("modelo", RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1, min_samples_leaf=2)),
])
pipeline_final.fit(X_treino, y_treino)

# 4. Previsoes e metricas
previsao_log = pipeline_final.predict(X_teste)
preco_real = np.expm1(y_teste)
preco_previsto = np.expm1(previsao_log)

mae = mean_absolute_error(preco_real, preco_previsto)
rmse = np.sqrt(mean_squared_error(preco_real, preco_previsto))
r2_preco = r2_score(preco_real, preco_previsto)
r2_log = r2_score(y_teste, previsao_log)

comparacao = pd.DataFrame({
    "preco_real": np.asarray(preco_real),
    "preco_previsto": np.asarray(preco_previsto),
})
comparacao["erro"] = comparacao["preco_real"] - comparacao["preco_previsto"]
comparacao["erro_absoluto"] = comparacao["erro"].abs()
comparacao["erro_percentual"] = np.where(
    comparacao["preco_real"] > 0, comparacao["erro_absoluto"] / comparacao["preco_real"] * 100, np.nan
)
mediana_erro_percentual = comparacao["erro_percentual"].median()
media_erro_percentual = comparacao["erro_percentual"].mean()

print("\nMetricas do modelo final:")
print("MAE:", mae)
print("RMSE:", rmse)
print("R2 no preco:", r2_preco)
print("R2 no log do preco:", r2_log)
print("Mediana do erro percentual:", mediana_erro_percentual)
print("Media do erro percentual:", media_erro_percentual)

print("\nResumo dos erros percentuais:\n", comparacao["erro_percentual"].describe())
print("\nExemplos de previsoes:\n", comparacao[["preco_real", "preco_previsto", "erro_absoluto", "erro_percentual"]].head(20))
print("\nMaiores erros absolutos:\n", comparacao.sort_values("erro_absoluto", ascending=False).head(20))
print("\nMaiores erros percentuais:\n", comparacao.sort_values("erro_percentual", ascending=False).head(20))

# 5. Graficos de diagnostico
plt.figure(figsize=(8, 6))
plt.scatter(comparacao["preco_real"], comparacao["preco_previsto"], alpha=0.5)
limite = [min(comparacao["preco_real"].min(), comparacao["preco_previsto"].min()),
          max(comparacao["preco_real"].max(), comparacao["preco_previsto"].max())]
plt.plot(limite, limite, linestyle="--")
plt.title("Preco real x preco previsto")
plt.xlabel("Preco real")
plt.ylabel("Preco previsto")
plt.tight_layout()
plt.savefig(PASTA_RESULTADOS / "01_preco_real_x_previsto.png", dpi=300)
plt.show()

plt.figure(figsize=(10, 5))
plt.hist(comparacao["erro_absoluto"], bins=40)
plt.title("Distribuicao dos erros absolutos")
plt.xlabel("Erro absoluto")
plt.ylabel("Frequencia")
plt.tight_layout()
plt.savefig(PASTA_RESULTADOS / "02_distribuicao_erros_absolutos.png", dpi=300)
plt.show()

plt.figure(figsize=(10, 5))
plt.hist(comparacao["erro_percentual"].dropna(), bins=40)
plt.title("Distribuicao dos erros percentuais")
plt.xlabel("Erro percentual")
plt.ylabel("Frequencia")
plt.tight_layout()
plt.savefig(PASTA_RESULTADOS / "03_distribuicao_erros_percentuais.png", dpi=300)
plt.show()

plt.figure(figsize=(8, 6))
plt.scatter(comparacao["preco_previsto"], comparacao["erro"], alpha=0.5)
plt.axhline(y=0, linestyle="--")
plt.title("Residuos x preco previsto")
plt.xlabel("Preco previsto")
plt.ylabel("Residuo")
plt.tight_layout()
plt.savefig(PASTA_RESULTADOS / "04_residuos_x_preco_previsto.png", dpi=300)
plt.show()

# 6. Importancia das variaveis
nomes_features = pipeline_final.named_steps["preprocessamento"].get_feature_names_out()
importancias = pipeline_final.named_steps["modelo"].feature_importances_
df_importancias = pd.DataFrame({"variavel": nomes_features, "importancia": importancias}).sort_values(
    "importancia", ascending=False
)
print("\nImportancia das variaveis:\n", df_importancias)

top_importancias = df_importancias.head(15).sort_values("importancia")
plt.figure(figsize=(10, 6))
plt.barh(top_importancias["variavel"], top_importancias["importancia"])
plt.title("Importancia das variaveis no modelo")
plt.xlabel("Importancia")
plt.ylabel("Variavel")
plt.tight_layout()
plt.savefig(PASTA_RESULTADOS / "05_importancia_variaveis.png", dpi=300)
plt.show()

# 7. Salvamento dos resultados
comparacao.to_csv(PASTA_RESULTADOS / "previsoes_modelo_final.csv", index=False)
df_importancias.to_csv(PASTA_RESULTADOS / "importancia_variaveis.csv", index=False)
pd.DataFrame({
    "metrica": ["mae", "rmse", "r2_preco", "r2_log", "mediana_erro_percentual", "media_erro_percentual"],
    "valor": [mae, rmse, r2_preco, r2_log, mediana_erro_percentual, media_erro_percentual],
}).to_csv(PASTA_RESULTADOS / "metricas_modelo_final.csv", index=False)

print("\nModelo final: Random Forest")
print("Quantidade de registros utilizados:", len(df_modelo))
print("Quantidade de registros de teste:", len(X_teste))
print("Arquivos gerados na pasta:", PASTA_RESULTADOS)
print("\nAvaliacao concluida.")
