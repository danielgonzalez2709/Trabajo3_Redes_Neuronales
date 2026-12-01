# M3 — Recomendación de destinos de viaje

- **Dueño (núcleo §1.1):** Juan José. Módulos: `datos.py` (JJ-1), `eda.py`, `eda_estadistica.py`, `eda_hipotesis.py` (JJ-2),
  `particion.py` (JJ-3), `metricas.py`, `referencias.py`, `hpo.py`, `experimento.py` (JJ-4), `contenido.py`, `red.py` (JJ-5),
  `negocio.py` (JJ-6), `exportar.py` (JJ-7), `notebook.py` (JJ-10; notebook 05).
- **Comandos** (siempre con `.venv\Scripts\python`; ninguno usa internet). Tiempos en la máquina de desarrollo (CPU):
  - `run.py m3-datos --config configs/m3/datos.yaml` — crudo → `data/processed/m3/` y partición (< 10 s).
  - `run.py m3-eda --config configs/m3/eda.yaml` — análisis descriptivo (unos 5 s). **Aviso:** vuelve H-M3-7..9 a «pendiente»
    hasta correr el negocio.
  - `run.py m3-hpo --config configs/m3/hpo.yaml` — búsqueda Optuna (TPE, semilla 2026, 20 ensayos por familia, NDCG@5 en
    validación) de la MF (`mf_als`, 16,01 s) y de la red (`red`, 38,47 s); escribe `results/data/m3/hpo_ensayos.json`
    (tiempos en `modelos.<modelo>.tiempo_busqueda_s` de `summary.json`).
  - `run.py m3 --config configs/m3/base.yaml` — 30 semillas × 4 modelos (popularidad, MF, aleatorio, red), una evaluación en
    prueba, y después la etapa de negocio. Total 144,5 s (arnés 86,1 + negocio 52,9). Tiempos por modelo en `summary.json`
    (`tiempo_total_s`): red 100,08 s, MF 29,06 s, popularidad 4,70 s, aleatorio 4,53 s. La MF y la red usan los
    hiperparámetros de la config (copia exacta del mejor ensayo de `m3-hpo`; si coinciden, `summary.json` reporta el
    presupuesto de la búsqueda).
  - `run.py m3 --config configs/m3/demo.yaml` — demo en vivo: 3 semillas × 4 modelos, sin negocio (22–33 s de pared en CPU, medido el 29-nov). La
    MF se busca en vivo con 4 ensayos y la red usa los bloques de la config (`red.hiperparametros_desde: config`). Escribe solo
    en `results/data/m3_demo/` y `models/m3_demo/` (no versionados).
  - `run.py m3 --config configs/m3/negocio.yaml` — solo la etapa de negocio sobre lo guardado por `base.yaml` (73,9 s):
    usuarios nuevos, concentración, campaña, cinco usuarios y H-M3-7..9 → `results/data/m3/negocio/` y `eda/hipotesis.json`.
    Tiempos por pieza en `tiempo_s` de cada JSON de `results/data/m3/negocio/` (usuarios nuevos 50,6 s; hipótesis 3,4 s;
    usuarios de ejemplo 0,8 s; concentración 0,4 s; campaña 0,3 s).
  - `run.py export` — exporta la red de `models/m3/` a la app (JJ-7; ver «Exportación a la app» abajo): reescribe los 4 JSON de
    `app/public/model/m3/` y `results/data/m3/embeddings_2d.json` (unos 12 s; sin reentrenar y determinista).
  - `run.py figures` — las figuras del descriptivo, de los modelos y del negocio en `blog/docs/figures/m3/`.
  - Notebook 05 (`notebooks/05_m3.py` percent → `notebooks/05_m3.ipynb`): `run.py notebooks` genera y ejecuta todos los
    notebooks (incluido el 00). Solo el 05:
    `.venv\Scripts\python -c "from pathlib import Path; from src.comun.notebooks import ejecutar; print(ejecutar(Path('notebooks/05_m3.py')))"`
    (25,4 s). Primera celda CONFIG/SET; la última compara la demo con `results/data/m3/summary.json`
    (`src/m3_recomendacion/notebook.py::comparar_con_referencia`).
- **Claves en vivo (núcleo §4.1):** `--set modelo.dim_embedding=8`, `--set modelo.negativos_por_positivo=1`,
  `--set perdida.tipo=bpr`, `--set "evaluacion.k=[1,3,5,10,20]"` (lista), `--set semillas.n=5`; funcionan con `base.yaml` y con
  la demo (las dos usan `config` para la red). Un `--set` sobre un hiperparámetro buscado hace que ese modelo se reporte con
  1 configuración y 0 s; uno sobre un fijo (no buscado) no cambia el presupuesto reportado, porque `hpo_ensayos.json` no guarda
  los fijos.
- **Configs:** `configs/m3/datos.yaml` (fuente, citas, partición), `eda.yaml` (descriptivo), `hpo.yaml` (espacios de búsqueda:
  `busqueda.espacio` de la MF y `red.busqueda.espacio` de la red), `base.yaml` (evaluación, MF y los bloques `modelo`,
  `perdida`, `entrenamiento`, `regularizacion` y `red` de la red; bloque `negocio`), `negocio.yaml` (solo la etapa de negocio),
  `demo.yaml`.
- **Datos:** `data/processed/m3/{destinos,usuarios,interacciones}.parquet` (núcleo §5.7; `split` ∈ {`train`, `validacion`,
  `prueba`}, una sola partición para todos los modelos) y `results/data/m3/particion/resumen.json` (huella y SHA-256). `Name`,
  `Email` y `ReviewText` no pasan a ninguna salida.
- **Red de dos torres (JJ-5, D15–D19 de `docs/spec/partes/juanjose.md` §3.2):** `contenido.py` arma el contenido (tipo del
  destino y preferencias del usuario, one-hot con orden fijo) leyendo solo `destinos.parquet` y `usuarios.parquet`; `red.py`
  tiene las torres (`TorreUsuario`, `TorreDestino`, `DosTorres`), las pérdidas `perdida_bce` y `perdida_bpr`, el muestreo de
  negativos, `train_loop` / `val_loop` y el recomendador `RedDosTorres` (la formulación está en su docstring).
- **Resultados (núcleo §5.9) en `results/data/m3/`:** `summary.json`, `semillas/<modelo>_seed<k>.json`, `metricas_por_k.json`,
  `metricas_por_grupo.json`, `recomendaciones_prueba.parquet`, `hpo_ensayos.json`, `curvas/red.json` (pérdidas y NDCG@5 de
  validación por época, mejor época y parada temprana), `arquitectura/red.json` (capas, formas, activaciones, parámetros),
  `eda/` (descriptivo e hipótesis), `negocio/` (usuarios nuevos, concentración, campaña, usuarios de ejemplo e hipótesis de
  modelado) y `embeddings_2d.json` (t-SNE de la exportación). Modelos en `models/m3/`: `mf_als.{npz,json}` y `red.{pt,json}`
  (state_dict; columnas one-hot y mapas de id para la exportación de JJ-7), de la semilla `base_seed + 0`.
- **Pruebas:** `tests/test_datos_m3.py`, `tests/test_eda_m3.py`, `tests/test_fuga_m3.py` (partición y guardas de fuga de todos
  los modelos, incluidas `AJUSTES_SOLO_TRAIN` y `AJUSTES_SIN_PRUEBA`), `tests/test_metricas_m3.py` (métricas, referencias y
  arnés), `tests/test_red_m3.py` (red: formas, parámetros, pérdidas a mano y por diferencias finitas, negativos, determinismo,
  parada temprana, claves en vivo y punta a punta), `tests/test_negocio_m3.py` (JJ-6), `tests/test_export_m3.py` (JJ-7:
  réplica de los validadores, paridad, identidad del modelo, privacidad, determinismo) y `tests/test_notebook_05.py` (JJ-10).
- **Exportación a la app (JJ-7, `exportar.py`; núcleo §5.8; D20–D25 de `docs/spec/partes/juanjose.md`):** carga `models/m3/red.pt`
  y `red.json` (semilla 0; no reentrena) y exige que los índices de id recalculados con train coincidan con `mapa_ids`. Descarta
  las interacciones de prueba al leerlas.
  - `destinos.json`: los 1 000 destinos en orden de `destino_id` con `embedding` = v_i, `sesgo` = b_i (de su torre; índice de id
    0 si no tiene train), `embedding_2d` (t-SNE de scikit-learn con `perplexity=30, learning_rate="auto", init="pca",
    max_iter=1000, metric="euclidean", random_state=2026, method="barnes_hut", angle=0.5`, sobre los v_i sin el sesgo,
    redondeado a 4 decimales) y `atributos` (`tipo`, `lugar`). Las mismas coordenadas van en `results/data/m3/embeddings_2d.json`
    con los parámetros, la versión de sklearn, la semilla del modelo, `con_train` por destino y la `evidencia` de `red.json`.
    Las coordenadas t-SNE del mapa 2D (`embeddings_2d`) pueden variar entre sistemas operativos porque t-SNE depende de la
    biblioteca numérica; los embeddings, puntajes y recomendaciones son idénticos (medido en un clon limpio en Linux: diferencia
    0,0 en los embeddings).
  - `perfil_nuevo.json`: la MLP de la torre de usuario (índice de id 0: los ids se suman a su salida, así que es la MLP tal cual)
    con una sola preferencia, `tipos_destino`, de 5 opciones (aventura, playas, ciudad, historia, naturaleza) en el orden de
    `columnas_usuario`. **En los datos solo existen 3 combinaciones de preferencias ({Playas, Historia}, {Aventura, Naturaleza},
    {Ciudad, Historia}): cualquier otra combinación es una extrapolación de la red.**
  - `casos_paridad.json`: 14 casos (las 3 combinaciones reales, cada preferencia sola, las 5 juntas, 2 no reales y 3 con
    `vistos`; k ∈ {1, 5, 10}) calculados en float64 con los números escritos y la misma aritmética que la app.
  - `usuarios.json`: 999 usuarios («Usuario <id>», nunca nombre ni correo). El `historial` (train ∪ validación) trae dos campos
    extra, `origen` (`resena` o `historial`) y `nombre` del destino, que el validador de la app ignora. El `top_k` (10) es de la
    red con el índice de id del usuario, sin su historial; sus `puntaje` van con 6 decimales (la app no los recalcula).
  - **Precisión:** los pesos de la torre, los embeddings y los sesgos de destinos se escriben con la representación float32 más
    corta que reproduce el valor (≤ 9 cifras significativas), no con 6 decimales: así la torre exportada difiere de la red cargada
    en ~6e-8 (con 6 decimales llegaba a 3e-6). **Desempate:** puntaje descendente y, en empate, `destino_id` ascendente comparado
    como texto (como `app/lib/recomendar.ts`: «10» va antes que «9»).
  - El chequeo con los validadores reales de la app es `npm --prefix app test`.
