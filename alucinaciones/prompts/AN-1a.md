# AN-1a — prompt literal del orquestador (Opus 5.5) al `implementador-experto`, 2026-11-28

Eres el implementador-experto de **AN-1** (arnés de evaluación, partición y métricas de M1). Dirige Andrés, rama `dev/andres` (ya
activa). Responde en español. Repositorio: el directorio actual. Python: `.venv/bin/python`. Sin internet. **No hagas commits ni
push ni cambies de rama.** Si algo contradice el Spec o el código de Camila, detente en ese punto y repórtalo; no lo resuelvas.

## Contexto que debes leer (y nada de otros módulos)
- `docs/spec/SPEC.md`: §0, §3, §4.1, §5.1–§5.3, §6 y del Anexo solo Módulo 1 tareas 7 y 8 y «Fundamentación matemática del módulo».
- `docs/spec/partes/andres.md` §3.0–§3.2 (D1–D7 y A1–A4 son [DECIDIDO]: impleméntalas tal cual).
- `alucinaciones/prompts/AN-1.md`: **§3 (interfaz de `evaluacion.py`), §4 (pruebas mínimas) y §5 (código limpio) son tu
  especificación literal.** Donde choquen con las precisiones de abajo, ganan las precisiones.
- `src/m1_demanda/referencia.py`, `tests/test_referencia_m1.py`, `configs/m1/referencia.yaml`,
  `results/data/m1/referencia/presupuesto.json`, `docs/investigacion/DA-3_auditoria_fugas.md`, `src/comun/{config,results}.py`.

## Archivos
Crear: `src/m1_demanda/evaluacion.py`, `configs/m1/evaluacion.yaml`, `tests/test_evaluacion_m1.py`, `tests/test_fuga_m1.py` y las
salidas de `results/data/m1/evaluacion/` (las escribe `main`). No tocar ningún otro archivo; en particular ni `referencia.py`, ni
los `pred_test_*.parquet`, ni `run.py`, ni `src/comun/`. `perdidas.py` es AN-2: no lo escribas.

## Precisiones
1. `ajustar()` recibe SOLO `ruta_id, fecha, pasajeros` (días `sin_registro` como NaN en `pasajeros`; sin la columna
   `sin_registro`) y el calendario. Andrés lo decidió para cumplir §5.3 regla 1.
2. `metricas(pred, serie, particion, fin_escala: date | None = None)`: por defecto `particion.fin_entrenamiento`; para la
   validación se pasa `fin_busqueda`. Error explícito si algún objetivo de `pred` es ≤ `fin_escala`. `mase` usa desde
   `inicio_entrenamiento` hasta `fin_escala`; `mase_12m`, `escala_mase(y_train[-365:])` (ambos valores del par dentro de la
   ventana). Las escalas se calculan sobre la serie diaria CONTIGUA de cada ruta (reindexa; un hueco de fecha es error).
3. La máscara sale de `serie` (los `pred_test` de Camila traen `y` sin enmascarar). Error si `y` de `pred` (donde hay registro) no
   coincide con la serie. Error si falta la fecha objetivo en la serie.
4. Elementales sin pares observados → ValueError; longitudes distintas → ValueError; NaN en el pronóstico donde `y` es observado →
   ValueError. En `metricas`, un grupo sin observados da `valor` NaN y `n_dias` = 0. `n_dias` = número de pares (origen, fecha)
   observados (documéntalo). En JSON, NaN → null (`save_json` rechaza NaN).
5. MASE «TODAS» = promedio simple de las MASE por ruta, en cada agrupación. El resto de agregados = filas juntas.
6. `diagnostico_dispersion`, en train (≤ `fin_entrenamiento`), por ruta: (a) var/media cruda (ddof=1); (b) Var(y_t − y_{t−7}) /
   (2·media), ddof=1, pares observados; documenta por qué el 2 y que es una aproximación.
7. Importa `rejilla_origenes` y `sha256_particion` de `referencia.py`; no las dupliques. El número de orígenes de validación
   (9) se DERIVA de «último 2022-12-01, paso 7, primero ≥ fin_busqueda»; no se escribe a mano.
8. `main` lee los `pred_test_*` listados en la config (nunca los escribe), escribe `metricas_<modelo>.parquet`,
   `metricas_resumen.json`, `particion.json` y `dispersion.json` en la carpeta de salida de la config, imprime config y tiempo.
   CLI con `--config` y `--set` como `referencia.py`. Las salidas deben ser deterministas (sin tiempos dentro de los archivos).
   Los tramos y cuantiles salen de la config o de la interfaz, sin números mágicos.
9. pandas 3.1: cuidado con dtypes de texto y fechas; `fecha` en los parquet es `datetime.date`.
10. Referencias bibliográficas: `TODO(cita)`; no inventes ninguna.

## Pruebas (primero, y muéstrame que fallan antes de implementar)
Las del prompt §4 (≥ 5 casos por función, con extremos). Además:
- El arnés con los dos modelos de Camila (config real) reproduce sus dos `pred_test` (rtol 1e-6).
- La escala de validación no cambia si se alteran datos > `fin_busqueda`, y la de prueba si se alteran datos > `fin_entrenamiento`.
- Fuga por perturbación (×1000 y valores aleatorios) con los dos modelos de Camila y uno de juguete, usando orígenes ≥ fin de train
  del modelo. Incluye un **modelo tramposo** (que mira datos > origen) para demostrar que la prueba lo detecta.
- Espía: las columnas que llegan a `ajustar()` son exactamente las tres, y `ajustar()` se llama una sola vez.
- `ajustar()` no puede alterar la `serie` original del llamador.
- Al menos una métrica de los datos reales recalculada en la prueba por un camino independiente (pandas).

## Entrega final (informe breve)
Formulación (5–10 líneas), archivos, evidencia de rojo→verde con salida real de pytest, salida de
`.venv/bin/python -m src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml`, dudas o contradicciones, riesgos residuales.
