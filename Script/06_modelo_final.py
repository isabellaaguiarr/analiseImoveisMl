import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestRegressor

RAIZ = Path(__file__).resolve().parent.parent
PASTA_MODELO = RAIZ / "Modelo"
PASTA_MODELO.mkdir(exist_ok=True)
CAMINHO_MODELO = PASTA_MODELO / "modelo_random_forest_imoveis.joblib"
CAMINHO_METADADOS = PASTA_MODELO / "metadados_modelo.json"

# 1. Base valida para o treino final (sem preco suspeito e sem preco ausente/invalido)
df = pd.read_csv(RAIZ / "Data" / "dfimoveis_apartamento_venda_limpo.csv")
df_modelo = df.copy()
if "preco_suspeito" in df_modelo.columns:
    print("Registros com preco suspeito removidos da modelagem:", df_modelo["preco_suspeito"].fillna(False).sum())
    df_modelo = df_modelo[~df_modelo["preco_suspeito"].fillna(False)].copy()
df_modelo = df_modelo[df_modelo["preco"].notna() & (df_modelo["preco"] > 0)].copy()

variaveis_numericas = ["area_m2", "quartos", "suites", "vagas"]
variaveis_categoricas = ["bairro"]
features = variaveis_numericas + variaveis_categoricas

X = df_modelo[features].copy()
y = np.log1p(df_modelo["preco"])

# 2. Pipeline final (mesmo pre-processamento usado na comparacao e na avaliacao)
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

# 3. Treino com toda a base valida
pipeline_final.fit(X, y)
print("\nModelo treinado com sucesso.")
print("Quantidade de registros utilizados:", len(df_modelo))

# 4. Salvamento do modelo e dos metadados
joblib.dump(pipeline_final, CAMINHO_MODELO)
print("\nModelo salvo em:", CAMINHO_MODELO)

metadados = {
    "modelo": "RandomForestRegressor",
    "variavel_alvo_original": "preco",
    "variavel_alvo_modelada": "log1p(preco)",
    "features": features,
    "variaveis_numericas": variaveis_numericas,
    "variaveis_categoricas": variaveis_categoricas,
    "quantidade_registros_treinamento": int(len(df_modelo)),
    "parametros": {"n_estimators": 300, "random_state": 42, "min_samples_leaf": 2},
    "observacao": "O modelo retorna o preco na escala original apos aplicar expm1 na previsao.",
}
with open(CAMINHO_METADADOS, "w", encoding="utf-8") as arquivo:
    json.dump(metadados, arquivo, indent=4, ensure_ascii=False)
print("Metadados salvos em:", CAMINHO_METADADOS)


def carregar_modelo(caminho):
    return joblib.load(caminho)


def prever_preco(modelo, area_m2, quartos, suites, vagas, bairro):
    """Preve o preco (na escala original) de um apartamento a partir das
    suas caracteristicas. Use np.nan em suites/vagas quando desconhecido."""
    novo_imovel = pd.DataFrame({
        "area_m2": [area_m2], "quartos": [quartos], "suites": [suites],
        "vagas": [vagas], "bairro": [bairro],
    })
    previsao_log = modelo.predict(novo_imovel)
    return float(np.expm1(previsao_log[0]))


def formatar_reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# 5. Exemplos de uso
modelo_carregado = carregar_modelo(CAMINHO_MODELO)

preco_exemplo = prever_preco(modelo_carregado, area_m2=100, quartos=3, suites=1, vagas=1, bairro="ASA NORTE")
print("\nExemplo de previsao:")
print("Preco estimado:", formatar_reais(preco_exemplo))

preco_exemplo_sem_vaga = prever_preco(modelo_carregado, area_m2=80, quartos=2, suites=np.nan, vagas=np.nan, bairro="ASA SUL")
print("\nExemplo de previsao com suites e vagas ausentes:")
print("Preco estimado:", formatar_reais(preco_exemplo_sem_vaga))

print("\nModelo final pronto para uso.")
print("Variaveis necessarias para uma nova previsao:", features)
