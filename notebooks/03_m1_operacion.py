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
# ## Negocio: flota y conductores de los próximos 30 días
# Con el pronóstico de la mejor red de M1 (`results/data/m1/mejor_red.json`), origen 2023-12-01 y h = 1..30. Dos demandas:
# `punto` (pronóstico puntual) y `q0.9` (cuantil 0,9, para no quedarse corto). Cero lógica aquí: lo calcula
# `src/m1_demanda/negocio.py` (terminal: `python -m src.m1_demanda.negocio --config configs/m1/negocio.yaml`).
# La salida va a una carpeta temporal; `results/data/m1/negocio/` no se toca.

# %%
CONFIG_NEGOCIO = "configs/m1/negocio.yaml"
SET_NEGOCIO = {"operacion.ocupacion_objetivo": 0.8}  # se usa en la última celda; la corrida base no lleva cambios

# %%
cfg_negocio = config_notebook(CONFIG_NEGOCIO, SET_NEGOCIO, imprimir=False)
m1.imprimir_bloques(cfg_negocio, ["negocio", "operacion"])
negocio_base = m1.correr_negocio(CONFIG_NEGOCIO)
referencia_negocio = m1.referencia_negocio(cfg_negocio)

# %% [markdown]
# ### Flota y conductores
# Máximo diario en los 30 días por corredor (vehículos y conductores en nómina diaria) y N\* (nómina semanal, semanas
# completas lunes–domingo). El total es la suma de los corredores.

# %%
m1.mostrar_tabla(m1.tabla_flota_negocio(negocio_base))

# %% [markdown]
# ### Flota extra en temporada alta frente a una semana normal
# La temporada alta = días `fin_de_anio` dentro del horizonte (10-dic en adelante); semana normal = 20 a 26 de noviembre de 2023.
# «Adicional» = máximo en la alta menos máximo en la semana normal.

# %%
m1.mostrar_tabla(m1.tabla_temporada_negocio(negocio_base))

# %% [markdown]
# ### Sensibilidad
# Análisis de sensibilidad: demanda y cada parámetro operativo ±10 % (variante `q0.9`); cambio porcentual de los totales frente a la base.

# %%
m1.mostrar_tabla(m1.tabla_sensibilidad_negocio(negocio_base))
m1.mostrar_imagenes(m1.figuras_negocio(negocio_base))

# %% [markdown]
# ### Predicción antes de ejecutar (cambio de parámetro)
# - Cambio que hago (`SET_NEGOCIO`): `operacion.ocupacion_objetivo` sube a 0,8 (la base trae el valor de `operacion.yaml`).
# - Qué espero: menos despachos, por tanto menos vehículos y conductores en ambas demandas. Los totales de la base ya están arriba.
# - Qué contrastaré: la tabla siguiente (cambio porcentual frente a la corrida base).

# %%
negocio_cambio = m1.correr_negocio(CONFIG_NEGOCIO, SET_NEGOCIO)
m1.mostrar_tabla(m1.cambio_negocio(negocio_cambio, negocio_base))
