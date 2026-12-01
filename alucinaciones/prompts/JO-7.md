# JO-7 — prompts literales, 2026-11-30

## Mensajes de José a la sesión principal (Opus 5.5)
1. «Dale, arranquemos con JO-7»
2. «explicame de manera practica y sencilla de que va esta tarea»
3. «ahora explicame el plan en sencillo»
4. «dale» (aprueba D1–D6 de `docs/spec/partes/jose.md` §3.4, propuestos por la sesión principal)

## Prompt de la sesión principal a `implementador-experto` (Opus)

Tarea JO-7 del Trabajo 3 (módulo M2, conducción distractiva; responsable José; rama `dev/jose`, ya en ella). Idioma del
proyecto: español neutro y profesional en código, comentarios, docstrings y textos (sin regionalismos).

### Lee SOLO esto antes de empezar
- `CLAUDE.md` (reglas del proyecto) y `docs/MEMORIA.md` (avisos de M2).
- `docs/spec/partes/jose.md`: §3.0 (contrato con la app y CAM ≡ Grad-CAM), §3.3 D13–D15 (salidas de JO-6), **§3.4 completo
  con las decisiones D1–D6 de JO-7**, §4 (fila JO-7) y §5 (puntos calientes: Grad-CAM con gradiente respecto a la entrada o
  sin ReLU final es un ERROR).
- `docs/spec/SPEC.md`: §3 (fila «Interpretabilidad M2 en la app»), §4.1, §5.5, §5.6, §5.9, §5.10 y del Anexo: «Módulo 2»
  → «Tareas» 6 y 7 y «Figuras mínimas del módulo».
- Código existente que vas a reutilizar (no reescribir): `src/m2_conduccion/{redes.py,semillas.py,experimento.py,datos.py}`
  (`RedGAP.mapas()`, `con_mapas()`, `pesos_cabeza()`, `construir_red()`), `src/viz/figs_m2.py`, `src/viz/{paleta,estilo}.py`,
  `tests/test_juguetes_app.py::test_m2_cam_coincide_con_grad_cam` (patrón de la prueba de equivalencia).
- Insumos: `models/m2/{ajuste_fino,cnn_propia}.pt` (state_dict, semilla 0), `configs/m2/semillas_*.yaml` y
  `configs/m2/{ajuste_fino,cnn_propia}.yaml` (hiperparámetros), `results/data/m2/semillas/{ajuste_fino,cnn_propia}_predicciones_prueba.csv`
  (id, clase, prediccion, p_<clase>), `results/data/m2/semillas/*_seed0.json`, `results/data/m2/summary.json`,
  `data/processed/m2/indice.csv` (`grupo_duplicado`, `split`) e imágenes 224×224 en `data/processed/m2/imagenes/`.

### Qué construir (prueba primero, luego código)
1. Etapa `interpretabilidad` en el despacho `ETAPAS` de `src/m2_conduccion/experimento.py` → módulo nuevo
   `src/m2_conduccion/interpretabilidad.py` con `main(cfg)`. Config `configs/m2/interpretabilidad.yaml` con TODOS los
   parámetros (modelos, rutas, semilla 2026, número de aciertos por clase = 2, número de errores = 10, `device: cpu`).
   Comando: `python run.py m2 --config configs/m2/interpretabilidad.yaml`. Sin internet; semillas con `src/comun/seeds.py`.
2. Reconstruye cada red final con `construir_red()` y los hiperparámetros de su config, carga el `.pt`, `eval()`. Verifica que
   sus predicciones sobre prueba reproducen el CSV de predicciones de JO-6 (misma clase predicha; probabilidades con atol
   razonable en CPU vs. GPU/AMP — si no coinciden, PARA y repórtalo, no lo maquilles).
3. Evaluación del mejor modelo (ajuste fino; D1) sobre prueba, desde las predicciones: exactitud, F1 macro, precisión y
   sensibilidad por clase, matriz de confusión (clases en el orden del entrenamiento). Para la CNN propia también (comparación).
   Contrastar las métricas contra sklearn en las pruebas.
4. Selección de galerías (D3): 10 aciertos (2 por clase) y 10 errores repartidos entre los pares (verdadera → predicha) más
   frecuentes de la matriz del mejor modelo; a lo sumo una imagen por `grupo_duplicado`; reproducible con semilla 2026; regla
   documentada en el docstring y en la salida. Nunca elegir a mano ni por «se ve bonito».
5. Grad-CAM (D2): sobre la salida de `mapas()` (el tensor al que se aplica el GAP), gradiente del LOGIT de la clase predicha
   (antes del softmax) respecto a esos mapas, α = media espacial del gradiente, mapa = ReLU(Σ α·A), con autograd. CAM =
   Σ w_c·A con `cabeza.weight` (sin sesgo). Para las 20 imágenes y las DOS redes. Guarda mapas a resolución de la rejilla
   (sin interpolar) y la regla de reescalado para pintar.
6. Prueba obligatoria (D4) en `tests/test_interpretabilidad_m2.py`: con los dos modelos REALES (saltar con mensaje claro si
   faltan los `.pt`), en float64, H·W·Grad-CAM = ReLU(CAM) para todas las clases de varias imágenes (rtol 1e-5); además
   pruebas de la selección (conteos, una por grupo, determinismo, solo split prueba), de las métricas contra sklearn y de
   que la salida respeta el esquema. Pruebas rápidas (< ~1 min en CPU en total).
7. Salidas en `results/data/m2/interpretabilidad/`: `metricas_prueba.json` (por red), `galeria.csv` (id, clase, predicción,
   probabilidad, tipo acierto/error, par de confusión), `mapas.npz` (o JSON; sin pickle) con Grad-CAM y CAM por red e imagen,
   `resumen.json` (regla de selección, semilla, huellas de la partición y del preprocesamiento como en `evidencia`, tiempo,
   dispositivo, máxima diferencia CAM vs. Grad-CAM). No pises otros archivos de `results/data/m2/`.
8. Figuras (los modelos NO dibujan; arquitectura del núcleo §3): en `src/viz/figs_m2.py`, enganchadas a `generar()` de
   `run.py figures`, a `blog/docs/figures/m2/`: matriz de confusión del mejor modelo (cuentas y normalizada por fila),
   galería de aciertos y galería de errores (cada imagen con clase verdadera, predicha y probabilidad), y mapas Grad-CAM
   superpuestos para las 20 imágenes con las dos redes lado a lado. Paleta y estilo del proyecto.
9. D5: no inventes una métrica de «mira al conductor»; no hay anotación de su ubicación. No escribas explicaciones de los
   errores (las hace José); deja solo los datos y las figuras.

### Reglas
- Prohibido inventar datos, cifras, referencias o DOI: la cita de Selvaraju et al. queda como `TODO(cita)`.
- Solo toca: `src/m2_conduccion/interpretabilidad.py`, `src/m2_conduccion/experimento.py` (una línea en `ETAPAS`),
  `configs/m2/interpretabilidad.yaml`, `src/viz/figs_m2.py`, `tests/test_interpretabilidad_m2.py`,
  `results/data/m2/interpretabilidad/`, `blog/docs/figures/m2/`, y si hace falta `src/m2_conduccion/README.md`. Nada
  compartido (`src/comun/`, `run.py`, `requirements.txt`) ni el Spec.
- Corre la etapa de verdad, corre `run.py figures` (o solo `figs_m2.generar()`) y la suite de pytest de M2; reporta tiempos.
- Commits frecuentes en `dev/jose` con conventional commits en inglés, SIN líneas de coautoría ni atribución a IA. No hagas
  push.
- Si una decisión no está en D1–D6 y cambia resultados, no la tomes: repórtala como [PROPUESTO].
- Si haces descubrimientos importantes, guárdalos en engram con `mem_save` y `project: 'trabajo3_redes_neuronales'`.

### Entrega
Resumen: archivos, comando, tiempos, métricas de las dos redes, pares de confusión elegidos, máxima diferencia CAM vs.
Grad-CAM, resultado de pytest, [PROPUESTO] pendientes y cualquier sorpresa (p. ej., predicciones que no reproducen JO-6).

## Prompt de la sesión principal a `revisor-spec` (Sonnet)

Revisa la tarea JO-7 (M2, José; rama `dev/jose`, commits `dc21e97`, `e4c54e2`, `fd11763` sobre `c554fad`). Instrucción del
implementador: `alucinaciones/prompts/JO-7.md` (sección del implementador-experto). Decisiones: `docs/spec/partes/jose.md`
§3.0, §3.3 D13–D15 y §3.4 (D1–D6 de JO-7), §4 fila JO-7, §5. Núcleo `docs/spec/SPEC.md` §3 (fila interpretabilidad M2),
§4.1, §5.5, §5.6, §5.9, §5.10 y Anexo «Módulo 2» (tareas 6 y 7, figuras mínimas). Verifica que la implementación cumpla
EXACTAMENTE D1–D6 y el Anexo (ni más ni menos): selección de galerías, Grad-CAM sobre el logit y con ReLU, prueba CAM ≡
Grad-CAM con modelos reales, ausencia de fuga (solo prueba, sin entrenamiento), parámetros por config, figuras vía
`run.py figures`, archivos tocados solo los permitidos. Corre `.venv/bin/python -m pytest tests/test_interpretabilidad_m2.py
tests/test_fuga_m2.py -q` y reporta la salida. Evalúa además los tres [PROPUESTO] del implementador (errores_por_par = 2;
atol_probabilidad 0,01 con exigir_misma_clase false por m2_00193, que cambia de clase CPU vs. GPU/AMP en la CNN propia;
viridis en Grad-CAM) y di si alguno contradice el Spec. No modifiques archivos. Veredicto APROBADO / CON HALLAZGOS con lista
priorizada (archivo:línea).

## Prompt de la sesión principal a `verificador-matematico` (Opus)

Verifica de forma independiente la matemática de JO-7 (M2) en `src/m2_conduccion/interpretabilidad.py` y
`tests/test_interpretabilidad_m2.py` (rama `dev/jose`). Contexto: `docs/spec/partes/jose.md` §3.0 (condiciones de CAM ≡
Grad-CAM), §3.4 D2 y D4, §5 (puntos calientes). Revisa: (1) Grad-CAM según Selvaraju et al.: α = media espacial del gradiente
del logit (antes del softmax) respecto a las activaciones de la capa cuyo tensor entra al GAP, mapa = ReLU(Σ α·A); que la
capa elegida en cada red (`mapas()` de `src/m2_conduccion/redes.py`: layer4 tras ReLU en ResNet-18; último maxpool en la
CNN propia) sea efectivamente la entrada del GAP y que el dropout de la cabeza no rompa la equivalencia en eval; (2) la
derivación H·W·Grad-CAM = ReLU(CAM) y que la prueba la compruebe de verdad (float64, todas las clases, CAM negativos
presentes, control negativo); (3) las métricas desde la matriz de confusión (exactitud, F1 macro, precisión y sensibilidad
por clase, 0/0 = 0, normalización por fila); (4) el reescalado para pintar (M/max M, bilineal) frente a la app
(`app/lib/clasificar.ts`); (5) el argumento sobre m2_00193 (margen 0,0016 en GPU/AMP frente a −0,0002 en CPU float32) y si la
tolerancia atol 0,01 es razonable. Puedes ejecutar código y pruebas (`.venv/bin/python`), sin modificar archivos del repo
(usa un directorio temporal). Reporta CORRECTO / ERRORES con evidencia (archivo:línea, cálculo).

## Prompt de la sesión principal a `revisor-calidad` (Sonnet)

Revisa la calidad del código de JO-7 (M2, José; rama `dev/jose`, commits `dc21e97`, `e4c54e2`, `fd11763`), ya APROBADO por
revisor-spec: `src/m2_conduccion/interpretabilidad.py`, `configs/m2/interpretabilidad.yaml`, la parte nueva de
`src/viz/figs_m2.py`, `tests/test_interpretabilidad_m2.py` y la sección de JO-7 de `src/m2_conduccion/README.md`. Criterios:
legibilidad, estructura (funciones cortas y con una responsabilidad), pruebas (que prueben comportamiento, rápidas,
deterministas), eficiencia razonable en CPU y, sobre todo, que José pueda explicarlo y modificar un parámetro en vivo en la
sustentación. No reabras decisiones del Spec (`docs/spec/partes/jose.md` §3.4 D1–D6). No modifiques archivos. Veredicto
APROBADO / CON HALLAZGOS, con hallazgos priorizados (bloqueante / recomendable / menor) y archivo:línea.

## Ronda de correcciones: sesión principal → `implementador-experto` (mismo agente, continuación)

revisor-spec: APROBADO. verificador-matematico: CORRECTO (fuente primaria: Selvaraju et al., arXiv:1610.02391v4, IJCV 2019,
DOI 10.1007/s11263-019-01228-7; la cita sigue como `TODO(cita)` en el código hasta JO-11). revisor-calidad: CON HALLAZGOS.
Aplica, prueba primero donde aplique, sin cambiar resultados ni decisiones D1–D6:
- R1. Partir `main()` de `interpretabilidad.py` (≈130 líneas) en funciones con una responsabilidad: p. ej.
  `_mapas_y_comparacion(...)` (donde se vea la ecuación H·W·Grad-CAM = ReLU(CAM)), `_metricas_de_red(...)`,
  `_armar_galeria(...)`, `_escribir_salidas(...)`; `main()` ≈ 30 líneas que cuenten la historia.
- R2. Mover a la config el `1e-9` (l.414; p. ej. `verificacion.atol_metricas`) y el `1e-300` (l.445) o, si este último es
  una guarda numérica y no un parámetro, dejarlo como constante con nombre y corregir el comentario del yaml que dice que
  el módulo no fija ningún parámetro.
- R3. Pruebas de casos borde: error de «no alcanzan los errores» (l.177); sensibilidad 0/0 = 0 (clase sin muestras
  verdaderas); `reescalar_para_pintar` con máximo no finito y con mapa todo negativo.
- M1–M8 del revisor-calidad: imports de `entrenamiento` al encabezado de las pruebas; unificar los tiempos (README, yaml)
  con lo medido; quitar `torch.set_grad_enabled(True)` global; comprobar el lote de tamaño 1 antes del forward; explicar o
  quitar el parche de `split` (l.419) pasando la etiqueta de prueba como argumento; acortar el docstring del módulo dejando
  la ecuación y las reglas solo en las constantes; dict `{"acierto": "aciertos", "error": "errores"}` en `figs_m2.py`;
  una línea en `grad_cam()` que diga que es la API simple para pruebas y demo.
- Del verificador: matizar «la fila suma 1» (l.15: una fila vacía suma 0 por 0/0 = 0); mencionar la ReLU en
  `REGLA_REESCALADO` (l.82); corregir el docstring de `src/m2_conduccion/redes.py:5` («última capa convolucional, tras su
  ReLU»: en la CNN propia es la salida del último maxpool, como dicen sus l.14-15).
Después: correr la etapa y comprobar que `galeria.csv`, `metricas_prueba.json` y `mapas.npz` salen idénticos a los
versionados; correr `run.py figures` (restaurando con `git checkout` los PNG ajenos de M1/M3) y las pruebas de M2
(`test_interpretabilidad_m2.py`, `test_fuga_m2.py`, `test_juguetes_app.py` y el resto de `tests/test_*m2*.py`). Commits en
inglés, conventional commits, sin coautoría ni atribución a IA; sin push. Reporta archivos, pruebas (salida real) y si algún
resultado cambió.

## Decisiones de José tras los revisores (30-nov)
5. «A» (atol_probabilidad 0,01 y exigir_misma_clase false).
6. «2 por confusion» (errores_por_par = 2).
7. «virisids» (viridis en Grad-CAM).
Decisiones: `docs/spec/partes/jose.md` §3.4, D7.
