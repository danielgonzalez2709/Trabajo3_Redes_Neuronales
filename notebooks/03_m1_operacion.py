# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # 03 · M1 — Flota y conductores
# Dimensionamiento de flota y conductores sobre una demanda de EJEMPLO (dic-2022, observada en train; no es pronóstico).
# Cero lógica aquí: todo lo calcula `src/m1_demanda/operacion.py`
# (equivalente en terminal: `python run.py m1-operacion --config configs/m1/operacion.yaml --set operacion.ocupacion_objetivo=0.8`).

# %%
CONFIG = "configs/m1/operacion.yaml"
SET = {"operacion.ocupacion_objetivo": 0.8}  # mismas claves que `--set`; ejemplo de cambio en vivo (referencia: 0.61)

# %%
from src.comun.notebooks import config_notebook
from src.m1_demanda import notebooks_m1 as m1

cfg = config_notebook(CONFIG, SET, imprimir=False)
m1.imprimir_bloques(cfg, ["operacion", "calibracion"])

# %% [markdown]
# ### Predicción antes de ejecutar
# - Cambio que hago (`SET`): subo `operacion.ocupacion_objetivo` de 0,61 a 0,8.
# - Qué espero: cada despacho va más lleno, así que bajan los despachos, los vehículos y los conductores (el máximo diario
#   por corredor y N\*). Los multiplicadores `m` por ruta no cambian (se calibran con train, sin depender de ρ).
# - Qué contrastaré: `results/data/m1/operacion/resumen.json` (corrida con 0,61).

# %%
carpeta = m1.correr_operacion(cfg)
referencia = m1.referencia_operacion(cfg)

# %% [markdown]
# ### Cuánto cambió frente a la corrida versionada
# Máximo diario por corredor (vehículos, conductores en servicio, nómina diaria), N\* de semanas completas y multiplicadores.

# %%
m1.mostrar_tabla(m1.cambio_resumen_operacion(carpeta, referencia))

# %% [markdown]
# ### Flota y conductores del ejemplo

# %%
m1.mostrar_imagen(m1.figura_operacion(carpeta))

# %% [markdown]
# La parte de los 30 días pronosticados y la sensibilidad (demanda ±10 % y cada parámetro ±10 %) se agrega con CA-6.
