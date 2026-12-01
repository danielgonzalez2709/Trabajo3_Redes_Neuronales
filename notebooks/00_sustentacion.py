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
# Cada `SET_Mx` de la celda de parámetros ya trae los parámetros principales de su demo **con el valor que usa el proyecto**:
# para un cambio en vivo se edita el valor, se escribe la predicción y se ejecuta la celda del módulo. Sin tocar nada, la demo
# corre igual que con su config (una prueba vigila que estos valores sean los de las configs).
# Cero lógica aquí: todo corre con `src/` a través de `run.py`.

# %%
CONFIG = "configs/notebooks/00_sustentacion.yaml"

# Mismas claves que `--set` en la terminal (una clave inexistente es un error). Para volver al valor del proyecto, deshacer el
# cambio; para quitar un parámetro de la lista, borrarlo (la demo usa entonces el de su config).

# M1 · demanda (configs/m1/demo.yaml: la MLP ganadora de la búsqueda, AN-4/AN-8)
SET_M1 = {
    "modelo.tipo": "mlp",                       # mlp | gru
    "modelo.ventana": 56,                       # días de historia que ve la red
    "modelo.capas": 2,
    "modelo.unidades": 32,                      # neuronas por capa
    "regularizacion.dropout": 0.18434517256137356,
    "regularizacion.weight_decay": 1.910302916543853e-06,
    "entrenamiento.optimizador": "sgd",         # sgd | adamw
    "entrenamiento.lr": 0.0072062126729021386,  # tasa de aprendizaje
    "entrenamiento.tam_lote": 64,
    "entrenamiento.max_epocas": 200,
    "entrenamiento.paciencia": 15,              # épocas sin mejorar antes de la parada temprana
    "semillas.n": 1,                            # más semillas alargan la demo (~75 s cada una)
}

# M2 · conducción (configs/m2/demo.yaml; los hiperparámetros son los elegidos en la búsqueda, JO-5)
SET_M2 = {
    "entrada.max_por_clase": 10,                # imágenes por clase en train, validación y prueba
    "entrenamiento.epocas_max": 3,
    "entrenamiento.paciencia": 3,
    "semillas.n_corridas": 2,
    "modelos.cnn_propia.ejecutar": True,
    "modelos.cnn_propia.hiperparametros.bloques": 4,
    "modelos.cnn_propia.hiperparametros.ancho_base": 32,
    "modelos.cnn_propia.hiperparametros.aumento": "ninguno",      # ninguno | suave | fuerte
    "modelos.cnn_propia.hiperparametros.optimizador": "adamw",    # adamw | sgd
    "modelos.cnn_propia.hiperparametros.lr": 0.0013229011988546843,
    "modelos.cnn_propia.hiperparametros.weight_decay": 0.00017970251456573888,
    "modelos.cnn_propia.hiperparametros.dropout": 0.263948245779351,
    "modelos.cnn_propia.hiperparametros.lote": 32,
    "modelos.ajuste_fino.ejecutar": True,
    "modelos.ajuste_fino.hiperparametros.descongelar": "todo",    # layer4 | layer3+layer4 | todo
    "modelos.ajuste_fino.hiperparametros.aumento": "fuerte",
    "modelos.ajuste_fino.hiperparametros.optimizador": "adamw",
    "modelos.ajuste_fino.hiperparametros.lr": 0.00018896081802686018,
    "modelos.ajuste_fino.hiperparametros.factor_lr_cabeza": 4.60207454799237,
    "modelos.ajuste_fino.hiperparametros.weight_decay": 6.172344607295385e-05,
    "modelos.ajuste_fino.hiperparametros.dropout": 0.23446688943904742,
    "modelos.ajuste_fino.hiperparametros.lote": 32,
}

# M3 · recomendación (configs/m3/demo.yaml: la red de dos torres elegida en la búsqueda, JJ-5)
SET_M3 = {
    "evaluacion.k": [1, 3, 5, 10],              # valores de K de las métricas @K
    "semillas.n": 3,
    "modelo.dim_embedding": 32,                 # 4 | 8 | 16 | 32
    "modelo.capas_usuario": 1,
    "modelo.unidades_usuario": 64,
    "modelo.capas_destino": 1,
    "modelo.unidades_destino": 16,
    "modelo.negativos_por_positivo": 2,
    "perdida.tipo": "bce",                      # bce | bpr
    "entrenamiento.lr": 0.0007434215990914675,
    "entrenamiento.max_epocas": 100,
    "entrenamiento.paciencia": 10,
    "entrenamiento.tam_lote": 256,
    "regularizacion.weight_decay": 0.000359255347484978,
    "regularizacion.dropout": 0.25122337342804407,
}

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
