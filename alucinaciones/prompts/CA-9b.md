# Prompt CA-9b — implementador (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/implementador.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Python `.venv/bin/python`. Prueba primero.
**Prohibido `git add`, `git commit`, `git push`, `git stash`, `git checkout`, `git merge`.** No corras `run.py notebooks`,
`run.py export`, `run.py figures` ni la suite completa (reescriben archivos ajenos de M2/M3).

Correcciones de CA-9 (notebooks de M1) tras las revisiones (`alucinaciones/prompts/CA-9.md` es el encargo original;
`CA-9-revision.md` el de las revisiones; ficha del tutor en `docs/sustentacion/CA-9_notebooks_m1.md`). Archivos:
`notebooks/01_m1_datos.py` (+ `.ipynb`), `notebooks/03_m1_operacion.py` (+ `.ipynb`), `src/m1_demanda/notebooks_m1.py`,
`tests/test_notebooks_m1.py`, `src/m1_demanda/eda.py`, `tests/test_eda_m1.py` y `configs/m1/datos.yaml` (solo el bloque nuevo).

1. (BLOQUEANTE) **Ningún `SET` cambia el descriptivo.** `m1-eda` lee sus parámetros de `cfg["eda"]` (valores por defecto en
   `src/m1_demanda/eda.py`, `PARAMETROS_POR_DEFECTO` / `parametros`, ~48-60), pero `configs/m1/datos.yaml` no tiene bloque `eda:`, así
   que `eda.*` da «Clave inexistente», y el ejemplo actual (`anomalos.caida_robusta.umbral_mad`) no tiene efecto porque el
   descriptivo lee las marcas ya calculadas. **Decisión de Camila (29-nov):** agregar un bloque `eda:` en `configs/m1/datos.yaml`
   (archivo de Daniel: solo agrega ese bloque, sin tocar nada más) con los MISMOS valores que hoy son los de por defecto en
   `eda.py`, cada uno con un comentario de una línea de qué hace. Las salidas versionadas de `results/data/m1/eda/` no deben
   cambiar (compruébalo con el notebook 01, que las compara). `run.py m1-datos` debe seguir funcionando igual con el bloque nuevo
   (verifícalo: si el cargador o `datos.py` rechazan claves desconocidas, detente y repórtalo). El ejemplo del notebook 01 pasa a
   `SET = {"eda.ventana_calendario_dias": 21}` (comentado o activo según el patrón del 00/03) con una «Predicción antes de
   ejecutar» que diga qué archivos cambian; según el tutor, 42 → 21 cambia `efectos_calendario.csv` y `hipotesis.json`: compruébalo.
   Prueba: con esa clave la salida difiere de la versionada en esos archivos y en ningún otro.
2. (BLOQUEANTE) `notebooks/01_m1_datos.py:35`: «las mismas seis hipótesis» → son diez (H-M1-1 a H-M1-10).
3. **Proteger `eda.inicio_analisis`**: si el periodo de análisis deja menos de dos años para la estacionalidad anual, hoy falla
   con `KeyError: 'seasonal_7'` (~`eda.py:379`). Haz que falle antes con un `ValueError` claro que diga el mínimo necesario (no
   cambies el método de descomposición). Prueba con un caso pequeño (`inicio_analisis` = 2022-01-01 o datos sintéticos).
4. **Config impresa corta**: los notebooks imprimen hoy ~300 líneas de YAML. Que el 01 imprima solo los bloques `eda` (y lo mínimo
   de `datos` que use) y el 03 solo `operacion` y `calibracion`. Hazlo con una función en `src/m1_demanda/notebooks_m1.py` (no
   cambies `src/comun/`); la segunda celda sigue llamando a `config_notebook` (§5.10) con `imprimir=False` y luego a tu función.
   Ajusta la prueba que exige `config_notebook` en la segunda celda si hace falta, sin quitar esa exigencia.
5. **Aligerar `01_m1_datos.ipynb`** (hoy 4,3 MB): figuras a menor resolución al mostrarlas (p. ej. ancho fijo) o mostrar solo
   las figuras clave por sección; meta < 1 MB. No cambies los PNG de `results/figures/m1/`.

Al final ejecuta solo tus dos notebooks con `src.comun.notebooks.ejecutar(...)` (tiempos), y
`.venv/bin/python -m pytest -q tests/test_notebooks_m1.py tests/test_eda_m1.py tests/test_operacion_m1.py tests/test_calendario_m1.py`.
Comprueba con `git status` que no cambiaron archivos de `results/`, `app/` ni `blog/`. Reporta: salida real, tiempos, tamaño del
`.ipynb`, el bloque `eda:` añadido y qué archivos cambian con el ejemplo.
