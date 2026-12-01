# Prompt CA-7 — implementador (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/implementador.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Python `.venv/bin/python`. Prueba primero.
**Prohibido `git add`, `git commit`, `git push`, `git stash`, `git checkout`, `git merge`** (merge de `main` pendiente en el
índice). En paralelo otro agente crea `src/m1_demanda/exportar.py`: no lo toques.

## Tarea (spec de Camila, CA-7, parte de operación): figuras de flota/conductores y de sensibilidad de M1
Figuras mínimas del enunciado (núcleo `docs/spec/SPEC.md`, Anexo, «Módulo 1 → Figuras mínimas del módulo») que son de Camila y
faltan: (a) «Flota y conductores requeridos por día durante los 30 días pronosticados» y (b) «Sensibilidad de la flota requerida
frente a variaciones de la demanda y del parámetro operativo más influyente». Las de series y descomposición ya existen
(`src/viz/figs_m1_datos.py`); las de pronóstico vs. real y error por horizonte son de Andrés: no las hagas.

Lee: núcleo §4.1 (`run.py figures`: los modelos no dibujan; las figuras se construyen desde `results/`), §5.9, §5.12;
`src/comun/cli.py` (`_figures` llama `generar()` de cada `src/viz/figs_*.py`); `src/viz/figs_m1_datos.py`, `src/viz/estilo.py` y
`src/viz/paleta.py` (estilo común: úsalo igual); `src/m1_demanda/operacion.py` (`dimensionar`, `parametros_desde_config`) y
`configs/m1/operacion.yaml`; `results/data/m1/operacion/` (salidas existentes).

Archivos tuyos: `src/viz/figs_m1_operacion.py` (nuevo, con `generar()` que devuelve las rutas escritas), `tests/test_figs_m1_operacion.py`
(nuevo) y las figuras generadas en `results/figures/m1/`.

**Contexto de datos (importante):** los 30 días pronosticados salen de CA-6, que espera los pronósticos de Andrés (AN-5) y aún no
existen. Camila decidió (27-nov) que el horizonte de negocio es el origen 2023-12-01. Diseña así:
1. Fija y documenta en el docstring el esquema de entrada que CA-6 escribirá (proponlo; Camila lo aprobará):
   `results/data/m1/negocio/flota_30d.csv` (columnas mínimas: `corredor, ruta_id, fecha, h, demanda, despachos, vehiculos,
   conductores_servicio, conductores`, y la variante de demanda usada: `punto` o `q0.9`) y `results/data/m1/negocio/sensibilidad.csv`
   (`parametro, variacion, vehiculos_total, conductores_total, ...` con la demanda ±10 % y cada parámetro operativo ±10 %).
2. `generar()`: si existen esos archivos, dibuja con ellos; si no, dibuja (a) con `results/data/m1/operacion/dimensionamiento_ejemplo.csv`
   con el título y el pie marcados «EJEMPLO con demanda observada (dic-2022), no es pronóstico» y omite (b) (no inventes la
   sensibilidad). Nunca uses datos sintéticos para una figura del blog.
3. (a): por corredor, vehículos y conductores por día (dos paneles o eje doble claro), con la nómina semanal N\* si está
   disponible. (b): gráfica tipo tornado o de barras del cambio porcentual de la flota por parámetro, ordenada por influencia,
   con la línea de demanda ±10 %.
4. Pruebas con DataFrames pequeños hechos a mano (tmp_path): `generar()` escribe los archivos esperados; con solo el ejemplo
   escribe (a) y no (b); con los dos CSV de negocio escribe ambas; el título de la del ejemplo dice «EJEMPLO».
5. Corre `.venv/bin/python run.py figures` y `.venv/bin/python -m pytest -q` (hay 2 fallos preexistentes en
   `tests/test_export_m3.py`, ajenos a esta tarea).

Reporta: rutas de las figuras escritas (y míralas: describe qué muestran), esquema propuesto para los CSV de CA-6, salida real de
pytest y de `run.py figures`, decisiones para Camila.
