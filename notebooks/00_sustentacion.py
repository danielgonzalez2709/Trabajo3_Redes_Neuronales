# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # 00 · Sustentación
# Una celda por módulo: el profesor escoge el módulo y pide cambios de hiperparámetros en vivo.
# Se edita el dict `SET_Mx` de la celda de parámetros, se escribe la predicción y se ejecuta la celda del módulo.
# Cero lógica aquí: todo corre con `src/` a través de `run.py`.

# %%
CONFIG = "configs/notebooks/00_sustentacion.yaml"

# Un SET por módulo; mismas claves que `--set` en la terminal (clave inexistente = error).
SET_M1 = {}  # p. ej. {"modelo.unidades": 64} (claves en configs/m1/demo.yaml; más semillas alargan la demo)
SET_M2 = {}  # p. ej. {"entrenamiento.epocas_max": 2} o {"modelos.ajuste_fino.hiperparametros.lr": 1e-4} (claves en configs/m2/demo.yaml)
SET_M3 = {}  # p. ej. {"evaluacion.k": 3} o {"modelo.dim_embedding": 8} (claves en configs/m3/demo.yaml)

# %%
from src.comun.notebooks import config_notebook, correr_demo

cfg = config_notebook(CONFIG)

# %% [markdown]
# ## M1 · Demanda de pasajeros (series de tiempo)
# Demuestra el pronóstico de demanda en modo demo (dueño de la demo: Andrés): entrena la MLP ganadora de la búsqueda
# (`configs/m1/demo.yaml`, una semilla) y la compara en prueba con las referencias guardadas (unos 75 s en CPU; límite 180 s).
# Con la semilla 0 sin cambios reproduce la MASE de la corrida oficial. Cierra otros programas antes de correrla.
# Equivalente en terminal: `python run.py m1 --config configs/m1/demo.yaml`

# %% [markdown]
# ### Predicción antes de ejecutar
# - Cambio que hago (`SET_M1`):
# - Qué espero que pase con la métrica y por qué:
# - Qué contrastaré con la corrida de referencia:

# %%
res_m1 = correr_demo(cfg, "m1", SET_M1)
print("Estado M1:", res_m1["estado"])

# %% [markdown]
# ## M2 · Conducción distractiva (imágenes)
# Demuestra la clasificación de imágenes en modo demo (dueño de la demo: José, JO-10): entrena la CNN propia y el ajuste fino de
# ResNet-18 con los hiperparámetros ya elegidos en la búsqueda (sin búsqueda nueva), sobre 10 imágenes por clase, 3 épocas y
# 2 semillas, en CPU y sin internet (55–70 s). La regresión logística no se recalcula: se lee de los resultados reales. La demo
# no se compara en igualdad con las 30 semillas: es para ver que el flujo corre y cómo responde a un cambio.
# Equivalente en terminal: `python run.py m2 --config configs/m2/demo.yaml`

# %% [markdown]
# ### Predicción antes de ejecutar
# - Cambio que hago (`SET_M2`):
# - Qué espero que pase con la métrica y por qué:
# - Qué contrastaré con la corrida de referencia:

# %%
res_m2 = correr_demo(cfg, "m2", SET_M2)
print("Estado M2:", res_m2["estado"])

# %% [markdown]
# ## M3 · Recomendación de destinos
# Demuestra el recomendador con referencias y red en modo demo (dueño de la demo: Juan José): popularidad, factorización
# (ALS, búsqueda corta en vivo), aleatorio y red de dos torres, 3 semillas, métricas @K en prueba (< 1 min en CPU).
# Equivalente en terminal: `python run.py m3 --config configs/m3/demo.yaml`

# %% [markdown]
# ### Predicción antes de ejecutar
# - Cambio que hago (`SET_M3`):
# - Qué espero que pase con la métrica y por qué:
# - Qué contrastaré con la corrida de referencia:

# %%
res_m3 = correr_demo(cfg, "m3", SET_M3)
print("Estado M3:", res_m3["estado"])
