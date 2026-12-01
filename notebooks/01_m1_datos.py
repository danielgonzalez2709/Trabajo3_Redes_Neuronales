# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # 01 · M1 — Análisis descriptivo de la demanda de pasajeros
# Plantilla común del análisis descriptivo (núcleo §5.12). Las secciones 1–2 son de Daniel (DA-11); las 3–7, de Camila (CA-4/CA-9).
# Cero lógica aquí: todo lo calcula `src/` (equivalente en terminal: `python run.py m1-eda --config configs/m1/datos.yaml`).

# %% [markdown]
# ## 1. Ficha del conjunto
# pendiente: Daniel (DA-11)

# %% [markdown]
# ## 2. Diccionario y calidad
# pendiente: Daniel (DA-11)

# %%
CONFIG = "configs/m1/datos.yaml"
SET = {"eda.ventana_calendario_dias": 21}  # mismas claves que `--set` (clave inexistente = error); referencia: 42; {} reproduce la versionada

# %%
from src.comun.notebooks import config_notebook
from src.m1_demanda import notebooks_m1 as m1

cfg = config_notebook(CONFIG, SET, imprimir=False)
m1.imprimir_bloques(cfg, ["eda"])

# %% [markdown]
# ### Predicción antes de ejecutar
# - Cambio que hago (`SET`): reduzco `eda.ventana_calendario_dias` de 42 a 21 (con `SET = {}` la corrida reproduce la versionada).
# - Qué espero: con una ventana más corta cada día marcado tiene menos vecinos de comparación, así que cambian
#   `efectos_calendario.csv` y `hipotesis.json` (resultados de H-M1-2, H-M1-3 y H-M1-4, que dependen del calendario); las demás tablas no cambian. Siguen las
#   diez hipótesis (H-M1-1 a H-M1-10). La corrida deja el veredicto en `pendiente`: los veredictos versionados los cierra
#   `python -m src.m1_demanda.veredictos` tras modelar (CA-10e), así que `hipotesis.json` difiere en `veredicto` y `evidencia`.
# - Qué contrastaré: cada archivo de la corrida temporal contra `results/data/m1/eda/` (columna `igual`).

# %%
carpeta_eda = m1.correr_eda(cfg)
carpeta_figuras = m1.figuras_eda(carpeta_eda)
referencia = m1.referencia_eda(cfg)

# %% [markdown]
# ### Comparación con la corrida versionada (`results/data/m1/eda/`)

# %%
m1.mostrar_tabla(m1.comparar_carpetas(carpeta_eda, referencia))

# %% [markdown]
# ## 3. Variable objetivo
# Pasajeros por ruta y día; ceros y anómalos.

# %%
m1.mostrar_seccion(3, carpeta_eda, carpeta_figuras)

# %% [markdown]
# ## 4. Estructura y heterogeneidad
# Tendencia, estacionalidad semanal y anual, diferencias entre rutas y pospandemia.

# %%
m1.mostrar_seccion(4, carpeta_eda, carpeta_figuras)

# %% [markdown]
# ## 5. Hipótesis explícitas

# %%
m1.mostrar_tabla(m1.tabla_hipotesis(carpeta_eda))

# %% [markdown]
# Mismas hipótesis y resultados que la corrida versionada:

# %%
m1.mostrar_tabla(m1.comparar_hipotesis(carpeta_eda, referencia))

# %% [markdown]
# ## 6. Implicaciones para el modelado

# %%
m1.mostrar_tabla(m1.tabla_implicaciones(carpeta_eda))

# %% [markdown]
# ## 7. Veredicto de las hipótesis
# Cerrados tras modelar (núcleo §5.12) con `python -m src.m1_demanda.veredictos --config configs/m1/veredictos.yaml`: 6 confirmadas,
# 1 refutada y 3 no concluyentes (`results/data/m1/eda/veredictos.json`, tabla de la sección 7 del blog).

# %%
m1.mostrar_tabla(m1.tabla_hipotesis(carpeta_eda)[["id", "veredicto"]])
