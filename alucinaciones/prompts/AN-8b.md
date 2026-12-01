# AN-8b — prompt literal del orquestador (Opus 5.5) al `implementador`, 2026-11-30 (bloque B: demos y notebook 02)

Tarea: **AN-8, bloque B (X11–X12)** de M1, en la rama `dev/andres-an8`. Lee primero, completos: `alucinaciones/prompts/AN-8.md` (§1, §2 X11–X12 y las respuestas F1–F4 del final, que mandan), `docs/spec/SPEC.md` §4.1 y §5.10,
`src/m1_demanda/experimento.py` (docstring, `main`, `preparar`, `_plan_en_vivo`, `correr_semilla`, `exigir_carpetas_demo`), `src/m1_demanda/redes.py` (`validar_config`, `fabrica_red`, `curva_de_aprendizaje`, `RedM1`),
`configs/m1/{base,red_mlp,red_secuencial,demo,experimento}.yaml`, `src/comun/{config,notebooks}.py`, `src/m1_demanda/notebooks_m1.py`, `notebooks/0{1,3}_m1_*.py`, `tests/test_notebooks_m1.py`, `tests/test_notebook_00.py`,
las pruebas de `tests/test_experimento_m1.py` y `tests/test_redes_m1.py` que usan `demo.yaml`, `results/data/m1/summary.json` (estructura) y `results/data/m1/pred_test_red_gru.parquet`.
Otro implementador trabaja a la vez en el bloque A: **no toques** `src/m1_demanda/exportar*.py`, `tests/test_export*_m1.py`, `tests/test_no_network.py`. Lista prohibida de AN-8.md §1 (incluye `experimento.py`, `redes.py`, `red_*.yaml`,
`base.yaml`, `experimento.yaml`, `results/data/m1/**`, `models/m1/*`, `src/comun/`, `app/**`, `configs/notebooks/`, `notebooks/00_*`): ni tocarla. **No hagas commits, checkout, stash ni reset.**
**No corras la demo real ni ejecutes el notebook ni midas tiempos** (lo hace el orquestador con la máquina libre): solo pruebas con datos sintéticos y redes diminutas. Temporales con `mktemp -d`. Python: `.venv/bin/python`.

Qué haces, **pruebas primero** y luego el código:
1. `configs/m1/demo.yaml`: `hereda: red_mlp.yaml` + bloque `experimento` en vivo (igual al actual) + `semillas.n: 1` + `salida.carpeta: results/data/m1_demo/redes` (se conserva: sin ella `python -m src.m1_demanda.redes --config demo.yaml`
   pisaría `results/data/m1/redes`). Ningún hiperparámetro se redefine. `configs/m1/demo_gru.yaml`: `hereda: red_secuencial.yaml` + lo mismo + `entrenamiento.max_epocas: 19` (provisional; el orquestador lo mide) y el comentario
   «más corta que la oficial; no reproduce su resultado». Comentarios de uso cortos en español en los dos.
2. `tests/test_demo_m1.py` (X11d): (1) config resuelta de cada demo = su `red_*.yaml` en `modelo`, `perdida`, `regularizacion`, `entrenamiento` (la GRU, salvo exactamente las claves declaradas); fechas, cuantiles, horizonte, hilos y device
   = los oficiales; carpetas `*_demo`; que `salida.carpeta` no es la oficial; que cargan con `rd.validar_config` y `ex.validar_experimento`. (2) parametrizada sobre CADA clave de la lista de X11d: un `--set` (texto, por `apply_overrides`, como lo
   escribe el profe) con un valor distinto del de la demo llega a lo que de verdad se usa al entrenar: no basta mirar el dict; comprueba con espías o con los objetos (parámetros y formas de la red, clase y `lr`/`weight_decay` del optimizador,
   pérdida, longitud de la ventana de entrada, tamaño del lote, norma del recorte, número de épocas de la curva y de la red final, paciencia que cambia la parada, semilla efectiva, número de archivos de semilla). Red diminuta y sintéticos como en
   `test_experimento_m1.py`. Si una clave NO llega, **detente y repórtalo** (no lo arregles). (3) clave mal escrita y valores inválidos (uno por clave) → error con el nombre de la clave antes de entrenar (espía: no se llama a la curva).
   (4) planta tú los errores: quitar cada clave del recorrido (p. ej. con un monkeypatch que la ignore) debe hacer fallar su caso.
3. Pruebas propias atadas a la demo vieja (`test_experimento_m1.py`, `test_redes_m1.py`): actualízalas con lo mínimo sin perder lo que comprueban; las que entrenan usan overrides diminutos para no alargar la suite (mide la duración de
   `test_experimento_m1.py` antes y después: no debe crecer más de 10 %).
4. `src/m1_demanda/notebooks_redes.py` + `tests/test_notebooks_redes_m1.py`: (a) `correr_demo_redes(cfg, carpeta=None)`: copia la cfg, pone `experimento.carpeta` y `experimento.modelos` en dos carpetas temporales distintas que terminan en
   `_demo` (E1), llama a `experimento.main` y devuelve la carpeta; no muestra la ruta temporal con el usuario en lo impreso; nunca toca lo versionado (prueba con huellas). (b) `resultado_demo(carpeta)`: tabla de la demo (modelo, semilla, MASE, cobertura P90,
   épocas, segundos) contra la regresión y el ingenuo. (c) `tabla_oficial(cfg_o_ruta)`: de `summary.json`, MASE media ± desviación y cobertura P90 de GRU, MLP, regresión e ingenuo. (d) `semilla_oficial(modelo, run_id)`: MASE de `semillas/<modelo>_seed<k>.json`, para compararla con la demo.
   (e) `pronostico_ruta(ruta_id)`: 30 días del modelo de `mejor_red.json` (de `pred_test_<modelo>.parquet`, origen = último de la partición; fecha, punto, P90, real `y`). Nada de números a mano. Puede importar de `notebooks_m1.py` sin modificarlo; importa torch solo si corre la demo.
5. `notebooks/02_m1_redes.py` (percent, como 01 y 03) con la estructura de X12 y §5.10: celda 1 `CONFIG = "configs/m1/demo.yaml"` y `SET = {}` con un ejemplo comentado `{"modelo.unidades": 64}` y la línea de la GRU; celda 2 `config_notebook(..., imprimir=False)` +
   `imprimir_bloques(cfg, ["modelo", "entrenamiento", "perdida", "experimento"])`; markdown «Predicción antes de ejecutar»; demo; su tabla; la tabla oficial rotulada «corrida oficial, 30 semillas» con la aclaración de que la demo es UNA semilla, que la MLP por defecto
   debe dar la MASE de su semilla 0 oficial **en la máquina de la corrida oficial** (la cifra se imprime desde el archivo), y que una sola semilla no basta para decir que un cambio mejora o empeora (la desviación entre semillas se lee de `summary.json`); el pronóstico de una ruta.
   Cero lógica en las celdas: sin `def`, bucles ni comprensiones (misma prueba que 01 y 03, replicada en `test_notebooks_redes_m1.py` para el 02). No digas «significativo» y no escribas cifras en el markdown salvo las que tú leas de los archivos en esa ejecución.
6. Corre `pytest tests/test_demo_m1.py tests/test_notebooks_redes_m1.py tests/test_notebooks_m1.py tests/test_experimento_m1.py tests/test_redes_m1.py tests/test_notebook_00.py tests/test_hpo_m1.py -q` y pega la salida real.
Informe final (conciso): archivos, decisiones, duraciones, salida de pytest, mutaciones probadas, dudas.
