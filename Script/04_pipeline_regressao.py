import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.dummy import DummyRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RAIZ = Path(__file__).resolve().parent.parent
df = pd.read_csv(RAIZ / "Data" / "dfimoveis_apartamento_venda_limpo.csv")

# 1. Base para modelagem: sem registros de preco suspeito e sem preco ausente/invalido
df_modelo = df.copy()
if "preco_suspeito" in df_modelo.columns:
    print("Registros com preco suspeito removidos apenas da modelagem:", df_modelo["preco_suspeito"].fillna(False).sum())
    df_modelo = df_modelo[~df_modelo["preco_suspeito"].fillna(False)].copy()
df_modelo = df_modelo[df_modelo["preco"].notna() & (df_modelo["preco"] > 0)].copy()

# 2. Variaveis e alvo (log do preco, para reduzir a assimetria)
variaveis_numericas = ["area_m2", "quartos", "suites", "vagas"]
variaveis_categoricas = ["bairro"]
features = variaveis_numericas + variaveis_categoricas

X = df_modelo[features].copy()
y = np.log1p(df_modelo["preco"])

print("\nQuantidade de registros usados na modelagem:", len(df_modelo))
print("Variaveis utilizadas:", features)
print("Valores nulos nas variaveis explicativas:\n", X.isnull().sum())
print("Resumo do preco:\n", df_modelo["preco"].describe())
print("Resumo do log do preco:\n", y.describe())

# 3. Treino/teste
X_treino, X_teste, y_treino, y_teste = train_test_split(X, y, test_size=0.20, random_state=42)
print("\nQuantidade de registros de treino:", len(X_treino))
print("Quantidade de registros de teste:", len(X_teste))

# 4. Pre-processamento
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

# 5. Modelos comparados
modelos = {
    "baseline": DummyRegressor(strategy="median"),
    "regressao_linear": LinearRegression(),
    "ridge": Ridge(alpha=1.0),
    "random_forest": RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1, min_samples_leaf=2),
}


def avaliar_modelo(nome, modelo):
    pipeline = Pipeline([("preprocessamento", preprocessador), ("modelo", modelo)])
    pipeline.fit(X_treino, y_treino)

    previsao_log = pipeline.predict(X_teste)
    preco_real = np.expm1(y_teste)
    preco_previsto = np.expm1(previsao_log)

    mae = mean_absolute_error(preco_real, preco_previsto)
    rmse = np.sqrt(mean_squared_error(preco_real, preco_previsto))
    resultado = {
        "modelo": nome,
        "mae": mae,
        "rmse": rmse,
        "r2_preco": r2_score(preco_real, preco_previsto),
        "r2_log": r2_score(y_teste, previsao_log),
        "mae_percentual_mediana": mae / np.median(preco_real) * 100,
    }
    return pipeline, resultado, preco_real, preco_previsto


# 6. Treinamento e comparacao
resultados, pipelines_treinados, previsoes_modelos = [], {}, {}
for nome, modelo in modelos.items():
    print(f"\nTreinando modelo: {nome}")
    pipeline, resultado, preco_real, preco_previsto = avaliar_modelo(nome, modelo)
    pipelines_treinados[nome] = pipeline
    previsoes_modelos[nome] = {"real": preco_real, "previsto": preco_previsto}
    resultados.append(resultado)

df_resultados = pd.DataFrame(resultados).sort_values("mae")
print("\nResultados dos modelos:\n", df_resultados)

# 7. Melhor modelo pelo MAE
melhor_modelo_nome = df_resultados.iloc[0]["modelo"]
print("\nMelhor modelo pelo MAE:", melhor_modelo_nome)

preco_real_melhor = previsoes_modelos[melhor_modelo_nome]["real"]
preco_previsto_melhor = previsoes_modelos[melhor_modelo_nome]["previsto"]
comparacao = pd.DataFrame({
    "preco_real": np.asarray(preco_real_melhor),
    "preco_previsto": np.asarray(preco_previsto_melhor),
})
comparacao["erro_absoluto"] = (comparacao["preco_real"] - comparacao["preco_previsto"]).abs()
comparacao["erro_percentual"] = np.where(
    comparacao["preco_real"] > 0, comparacao["erro_absoluto"] / comparacao["preco_real"] * 100, np.nan
)

print("\nExemplos de previsoes do melhor modelo:\n", comparacao.head(20))
print("\nMediana do erro percentual:", comparacao["erro_percentual"].median())

# 8. Salvamento
caminho_resultados = RAIZ / "Data" / "resultados_regressao.csv"
df_resultados.to_csv(caminho_resultados, index=False)
print("\nResultados salvos em:", caminho_resultados)
