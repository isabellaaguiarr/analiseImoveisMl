import joblib
import numpy as np
import pandas as pd
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
modelo = joblib.load(RAIZ / "Modelo" / "modelo_random_forest_imoveis.joblib")

novo_imovel = pd.DataFrame({
    "area_m2": [100.0],
    "quartos": [3],
    "suites": [1],
    "vagas": [2],
    "bairro": ["ASA NORTE"],
})

previsao_log = modelo.predict(novo_imovel)
preco = float(np.expm1(previsao_log[0]))
print(f"Preço estimado: R$ {preco:,.2f}")

#orque rodar o 06 inteiro reajusta a floresta de 300 árvores só para fazer uma conta.