# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # 04 · M2 — Conducción distractiva
# Recorre lo guardado de M2 (conjunto, partición sin fuga, modelos, interpretabilidad y alertas), corre la demo en CPU
# (las dos redes con los hiperparámetros ya elegidos, un submuestreo de imágenes, pocas épocas y pocas semillas) y la compara con la
# corrida de referencia guardada (`results/data/m2/summary.json`: 30 semillas, todas las imágenes, GPU).
# Se edita `SET` en la celda de parámetros, se escribe la predicción y se ejecutan las celdas siguientes.
# Cero lógica aquí: todo lo que se muestra sale de archivos de `results/` y todo lo que corre, de `src/` a través de `run.py`.
# Equivalente en terminal: `python run.py m2 --config configs/m2/demo.yaml`
# Las secciones 2, 5 y 6 de la plantilla común (núcleo §5.12: diccionario y calidad, hipótesis explícitas e implicaciones para
# el modelado) no se repiten aquí: están en el blog, sección 06 «M2 — Conducción distractiva».

# %%
CONFIG = "configs/m2/demo.yaml"

# Mismas claves que `--set` en la terminal (una clave inexistente es un error).
SET = {}
# Ejemplo (descomentar): SET = {"entrada.max_por_clase": 8, "entrenamiento.epocas_max": 2, "semillas.n_corridas": 1, "modelos.ajuste_fino.ejecutar": False}
# Otras claves útiles: "modelos.cnn_propia.hiperparametros.lr", "entrenamiento.paciencia", "semillas.base_seed", "modelos.cnn_propia.ejecutar".

# %%
from src.comun.notebooks import config_notebook, correr_demo

# La demo escribe en una carpeta temporal; su ruta sale de la salida de `correr_demo` (más abajo), no de la config.
config_notebook(CONFIG, SET);

# %% [markdown]
# ## 1. Ficha del conjunto
# Fuente, fecha de descarga, huella y conteos, leídos de `results/data/m2/eda/ficha.json`.

# %%
from src.m2_conduccion.notebook import ficha_conjunto

ficha = ficha_conjunto()

# %% [markdown]
# ## 3. Variable objetivo y 4. Estructura y heterogeneidad
# Imágenes por clase y por split, y los diagnósticos de la partición por grupos de casi duplicados
# (`results/data/m2/eda/balance_clases.csv` y `results/data/m2/particion/resumen.json`).

# %%
from src.m2_conduccion.notebook import balance_y_particion, mostrar_figura

balance = balance_y_particion()

# %%
mostrar_figura("balance_clases.png")

# %% [markdown]
# ## 7. Veredicto de las hipótesis
# Los veredictos se muestran tal como están en `results/data/m2/eda/hipotesis.json`.
# <!-- revisar: José — interpretación de los veredictos tras modelar (si siguen `pendiente`, decidir si se cierran con la matriz de confusión) -->

# %%
from src.m2_conduccion.notebook import veredicto_hipotesis

hipotesis = veredicto_hipotesis()

# %% [markdown]
# ## Modelos
# Regresión logística sobre ResNet-18 congelada, CNN propia y ajuste fino de ResNet-18: F1 macro y exactitud de prueba
# (media ± desviación entre las 30 semillas de las redes) de `results/data/m2/summary.json`.

# %%
from src.m2_conduccion.notebook import tabla_modelos

modelos = tabla_modelos()

# %% [markdown]
# ## Interpretabilidad
# Matriz de confusión de prueba del modelo final (ajuste fino, semilla 0) y Grad-CAM de las dos redes (figuras ya generadas, reducidas
# para el notebook). La tabla de la sección «Modelos» es la media de 30 semillas; la matriz es de una sola: la del modelo final (semilla 0), por
# eso sus cifras no coinciden con esa media.

# %%
from src.m2_conduccion.notebook import matriz_confusion

confusion = matriz_confusion("ajuste_fino")

# %%
mostrar_figura("matriz_confusion_ajuste_fino.png")

# %%
mostrar_figura("gradcam_aciertos.png")

# %%
mostrar_figura("gradcam_errores.png")

# %% [markdown]
# ## Alertas
# Política de alertas con costo = falsas alarmas + c · no detectadas: el umbral se elige con validación y la prueba se evalúa una vez
# (`results/data/m2/alertas/resumen.json`).

# %%
from src.m2_conduccion.notebook import tabla_alertas

alertas = tabla_alertas()

# %%
mostrar_figura("alertas_umbral.png")

# %% [markdown]
# ### Predicción antes de ejecutar
# (Reescribir estas tres líneas antes de ejecutar si se cambia `SET`.)
# - Cambio que hago (`SET`): ninguno (`SET = {}`): la demo tal cual.
# - Qué espero que pase con la métrica y por qué: el ajuste fino queda por encima de la CNN propia en F1 macro, porque parte de
#   ResNet-18 preentrenada y la CNN propia se entrena desde cero con muy pocas imágenes y épocas; ambas quedan por debajo de sus
#   valores de referencia, porque la demo usa un submuestreo, pocas épocas y pocas semillas.
# - Qué contrastaré con la corrida de referencia: que ambas medias de la demo queden por debajo de las de referencia y que el
#   orden entre las dos redes se conserve; la logística no se recalcula en la demo.
#   <!-- revisar: José — confirmar o reescribir la predicción antes de ejecutar -->

# %%
res = correr_demo({"demos": {"m2": {"subcomando": "m2", "config": CONFIG, "salida_temporal": "salida.carpeta"}}}, "m2", SET)
print("Estado M2:", res["estado"])

# %% [markdown]
# ### Contraste con la corrida de referencia
# La demo escribe solo en una carpeta temporal (nunca sobre `results/data/m2/`). Su prueba es un submuestreo declarado: no se compara
# en igualdad con la referencia.

# %%
from src.m2_conduccion.notebook import comparar_con_referencia

tabla = comparar_con_referencia(res)
