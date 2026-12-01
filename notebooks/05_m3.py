# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # 05 · M3 — Recomendación de destinos
# Corre la demo de M3 (popularidad, factorización de matrices, red de dos torres y aleatorio, con pocas semillas) y la compara
# con la corrida de referencia guardada (`results/data/m3/summary.json`: 30 semillas y la configuración final).
# Se edita `SET` en la celda de parámetros, se escribe la predicción y se ejecutan las celdas siguientes.
# Cero lógica aquí: todo corre con `src/` a través de `run.py`.
# Equivalente en terminal: `python run.py m3 --config configs/m3/demo.yaml`

# %%
CONFIG = "configs/m3/demo.yaml"

# Mismas claves que `--set` en la terminal (una clave inexistente es un error).
SET = {}
# Ejemplo (descomentar): SET = {"modelo.dim_embedding": 8, "perdida.tipo": "bpr", "modelo.negativos_por_positivo": 8, "evaluacion.k": [1, 3, 5, 10, 20]}

# %%
from src.comun.notebooks import config_notebook, correr_demo

cfg = config_notebook(CONFIG, SET)

# %% [markdown]
# ### Predicción antes de ejecutar
# (Reescribir estas tres líneas antes de ejecutar si se cambia `SET`.)
# - Cambio que hago (`SET`): ninguno (`SET = {}`): la demo tal cual.
# - Qué espero que pase con la métrica y por qué: los cuatro modelos quedan cerca del azar (NDCG@5 ≈ 0,003 y Recall@10 ≈ 0,010),
#   porque las interacciones se comportan como un reparto uniforme al azar (análisis descriptivo de M3); con 3 semillas y 606
#   usuarios de prueba, un acierto más o menos mueve Recall@10 en ≈ 0,0017.
# - Qué contrastaré con la corrida de referencia: que cada media de la demo quede a pocos aciertos de la de referencia (no
#   igual: menos semillas y, en la factorización, otra configuración elegida con 4 ensayos) y que ningún modelo se despegue del azar.

# %%
res = correr_demo({"demos": {"m3": {"subcomando": "m3", "config": CONFIG}}}, "m3", SET)
print("Estado M3:", res["estado"])

# %% [markdown]
# ### Contraste con la corrida de referencia
# Por defecto la demo usa 3 semillas y 4 ensayos de búsqueda de la factorización; la referencia, 30 semillas y 20 ensayos. La demo escribe solo en
# `results/data/m3_demo/` y `models/m3_demo/`: no pisa lo versionado.

# %%
from src.m3_recomendacion.notebook import comparar_con_referencia

tabla = comparar_con_referencia(cfg["salida"]["carpeta"])
