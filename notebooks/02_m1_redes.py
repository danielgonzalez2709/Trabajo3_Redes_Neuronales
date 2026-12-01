# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # 02 · M1 — Redes neuronales: demo en vivo
# Entrena en vivo la red de `configs/m1/demo.yaml` (la MLP ganadora de la búsqueda, con UNA semilla) y la compara con la
# corrida oficial. Cero lógica aquí: todo lo calcula `src/` (`src/m1_demanda/experimento.py` y
# `src/m1_demanda/notebooks_redes.py`); cada cifra que se muestra sale de un archivo.
# Equivalente en terminal: `python run.py m1 --config configs/m1/demo.yaml --set modelo.unidades=64`.

# %%
CONFIG = "configs/m1/demo.yaml"  # "configs/m1/demo_gru.yaml" corre la GRU (más lenta y con menos épocas que la oficial)
SET = {}  # mismas claves que `--set`; {} = la red ganadora tal cual. Ejemplo de cambio: {"modelo.unidades": 64}
RUTA = "11001-15759"  # ruta del pronóstico del final (cualquier `ruta_id` de pred_test_<modelo>.parquet)

# %%
from src.comun.notebooks import config_notebook
from src.m1_demanda import notebooks_redes as m1r

cfg = config_notebook(CONFIG, SET, imprimir=False)
m1r.imprimir_bloques(cfg, ["modelo", "regularizacion", "entrenamiento", "perdida", "experimento"])

# %% [markdown]
# ### Predicción antes de ejecutar
# - Cambio que hago (`SET`): con `SET = {}` no cambio nada, y la demo es la red ganadora tal cual. Para probar un cambio, descomento el
#   ejemplo de `SET` (más unidades por capa) o cambio cualquier otra clave del bloque `modelo`, `perdida`, `regularizacion` o
#   `entrenamiento`; si pongo `CONFIG = "configs/m1/demo_gru.yaml"` corre la GRU.
# - Qué espero: sin cambio, la MASE de la demo debe ser la de la semilla `run_id=0` de la corrida oficial **en la máquina de la corrida
#   oficial** (en otra máquina o con otra versión de torch puede diferir un poco). Con un cambio, no sé si la MASE baja o sube:
#   más unidades dan más capacidad pero también más riesgo de sobreajuste; lo que sí espero es que cambie el número de parámetros
#   y las épocas que decide la curva de aprendizaje.
# - Contra qué comparo: la regresión con calendario y el ingenuo estacional (tabla de la demo), la MASE de la MISMA semilla
#   oficial y la desviación entre las semillas oficiales. Una sola semilla no basta para decir que un cambio mejora o empeora:
#   solo si la diferencia es mucho mayor que esa desviación (que se lee de `summary.json`) vale la pena sospechar un efecto real.

# %% [markdown]
# La demo escribe en carpetas temporales, no en las de `experimento` que se imprimieron arriba. Más semillas (`semillas.n`), la GRU o una
# tasa de aprendizaje menor la alargan: los tiempos medidos están en `alucinaciones/evidencias/AN-8/tiempos_demo.txt`.

# %%
carpeta = m1r.correr_demo_redes(cfg)

# %% [markdown]
# ### Resultado de la demo (UNA semilla)
# MASE y cobertura del P90 en los orígenes de prueba, con las épocas que decidió la curva y el tiempo de la corrida.
# La regresión y el ingenuo son las referencias de la corrida oficial (una sola corrida cada una).

# %%
m1r.mostrar_tabla(m1r.resultado_demo(carpeta))

# %% [markdown]
# ### Corrida oficial, 30 semillas
# MASE media y desviación entre semillas, y cobertura media del P90, leídas de `results/data/m1/summary.json`. La demo es UNA
# semilla: no es comparable con la media oficial sin mirar la desviación.

# %%
m1r.mostrar_tabla(m1r.tabla_oficial())

# %% [markdown]
# ### La misma semilla en la corrida oficial
# Cada semilla de la demo contra la misma semilla de la misma red en la corrida oficial (archivo `semillas/<red>_seed<k>.json`). Sin
# cambios y con la MLP por defecto, la diferencia debe ser prácticamente cero en la máquina de la corrida oficial. Con la GRU de la demo
# (menos épocas) o con cualquier cambio, no tiene por qué serlo. La columna `desviación oficial` es la de las semillas oficiales.

# %%
m1r.mostrar_tabla(m1r.frente_a_la_oficial(carpeta))

# %% [markdown]
# ### Pronóstico exportado de una ruta
# Los días pronosticados que usa la app para la ruta `RUTA`, del modelo de `results/data/m1/mejor_red.json` (semilla `run_id=0`, corrida oficial), con el P90 y
# lo real `y` (el origen es el último de la prueba; esos días ya ocurrieron). No depende de la demo de arriba.

# %%
m1r.modelo_exportado()

# %%
m1r.mostrar_tabla(m1r.pronostico_ruta(RUTA))
