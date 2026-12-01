# JO-10 — prompt de la sesión principal a `implementador` (Sonnet), parte 2: notebook 04, 2026-12-01

Mensaje de José que lo origina: «sí, apruebo los 5, continua» (aprueba D1–D5 de la demo y sigue con el notebook 04).

## Prompt

Tarea: JO-10, parte 2 de 3 — notebook de M2: `notebooks/04_m2.py` (formato *percent*) y su `.ipynb` ejecutado. Rama
`dev/jose`; no hagas commits ni push. Directorio: /home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales.
Intérprete: `.venv/bin/python`. Idioma: español neutro y profesional. Las figuras comunes (parte 3) NO entran aquí.

### Lee antes de empezar
- `CLAUDE.md` (prueba primero, nada inventado, cero lógica en notebooks).
- `docs/spec/SPEC.md` §5.10 (contrato de notebooks: primera celda = parámetros `CONFIG` y `SET` con las mismas claves que
  `--set`; segunda celda resuelve e imprime la config; markdown «Predicción antes de ejecutar»; ejecución que compara contra la
  corrida de referencia guardada; cero lógica; < 2 min en CPU) y §5.12 (plantilla común del descriptivo; nombres de sección).
- `docs/spec/partes/jose.md` §3.1–§3.5 (decisiones de M2; la demo es §3.5 D1–D5).
- El patrón ya aceptado en M3, como modelo a imitar: `notebooks/05_m3.py`, `src/m3_recomendacion/notebook.py`,
  `tests/test_notebook_05.py`. También `src/comun/notebooks.py` (cómo `run.py notebooks` convierte y ejecuta).
- La demo: `configs/m2/demo.yaml`, `src/m2_conduccion/demo.py`, `results/data/m2/summary.json`.
- Resultados guardados de M2 que el notebook puede MOSTRAR (leer, no recalcular): `results/data/m2/` (eda, particion,
  summary, hpo_ensayos, interpretabilidad, alertas, exportar) y figuras de `blog/docs/figures/m2/`.

### Qué debe hacer
- Primera celda: `CONFIG = "configs/m2/demo.yaml"` y `SET = {}` con un comentario de las claves útiles (las del encabezado de
  `demo.yaml`).
- Segunda celda: resolver e imprimir la config (como 05_m3).
- Recorrido corto del módulo leyendo lo guardado, con las secciones de la plantilla común donde aplique: datos y partición sin
  fuga, modelos (logística, CNN propia, ajuste fino: métricas de 30 semillas de `summary.json`), interpretabilidad (matriz de
  confusión y Grad-CAM, mostrando figuras existentes), alertas (umbral y costos). Toda cifra se lee de archivos; nada escrito a
  mano.
- Celda markdown «Predicción antes de ejecutar» y celda que corre la demo en vivo y compara contra la referencia guardada,
  escribiendo en una carpeta temporal (nunca en lo versionado).
- La lógica de leer/armar tablas va en `src/m2_conduccion/notebook.py` (equivalente al de M3), con pruebas en
  `tests/test_notebook_04.py` escritas primero (incluida una prueba de que el notebook no tiene lógica propia y de que las cifras
  que imprime coinciden con los JSON, como en `test_notebook_05.py`).
- Generar el `.ipynb` ejecutado con el mecanismo del repo (`run.py notebooks` o la función de `src/comun/notebooks.py` para un
  solo notebook; si `run.py notebooks` ejecuta todos, ejecuta solo el 04 por la vía de la función). Mide el tiempo: < 120 s.

### No hagas
- No toques `src/comun/`, `run.py`, `configs/notebooks/`, notebooks de otros ni archivos de otros módulos.
- No regeneres ni pises figuras versionadas ni `results/data/m2/`.
- No inventes cifras ni textos sobre resultados: si una interpretación no sale de los archivos, déjala como
  `<!-- revisar: José -->`.

### Aceptación
- `pytest tests/test_notebook_04.py tests/test_demo_m2.py tests/test_no_network.py` en verde.
- `.ipynb` ejecutado sin errores, tiempo medido < 120 s.
- `git status` solo con tus archivos.

Reporte: archivos, estructura de secciones del notebook, tiempo, pruebas, lo marcado `revisar` y decisiones [PROPUESTO].
