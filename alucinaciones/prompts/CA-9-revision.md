# Prompt CA-9-revision — revisor-spec, revisor-calidad y tutor-sustentacion — 2026-11-29 — orquesta: Camila

(Mismo texto para los tres; cada uno aplica su rol definido en `.claude/agents/<rol>.md`, que debe leer primero.)

Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Tarea CA-9 de Camila: notebooks de M1.
Archivos nuevos sin seguimiento en git: `notebooks/01_m1_datos.py` (+ `.ipynb` ejecutado; secciones 3–7 de Camila, 1–2 quedan
«pendiente: Daniel»), `notebooks/03_m1_operacion.py` (+ `.ipynb`), `src/m1_demanda/notebooks_m1.py` (helpers),
`tests/test_notebooks_m1.py`. Encargo literal: `alucinaciones/prompts/CA-9.md`. Aceptación (`docs/spec/partes/camila.md` §4):
< 2 min en CPU cada uno y primera celda de parámetros. Contexto: núcleo `docs/spec/SPEC.md` §4.1, §5.10, §5.12;
`src/comun/notebooks.py`; `notebooks/00_sustentacion.py`; `src/m1_demanda/operacion.py`, `eda.py`, `eda_hipotesis.py`.

Solo lectura sobre el repo: no modifiques archivos existentes ni ejecutes git add/commit/stash/checkout/merge; no corras
`run.py notebooks`, `run.py export`, `run.py figures` ni la suite completa (reescriben archivos ajenos). Puedes ejecutar los dos
notebooks a un directorio temporal o correr `.venv/bin/python -m pytest -q tests/test_notebooks_m1.py`.
- revisor-spec y revisor-calidad: reporta APROBADO / NO APROBADO con hallazgos `archivo:línea` y severidad.
- tutor-sustentacion: verifica que Camila pueda usar los notebooks en la sustentación (modificación en vivo con `SET`): escribe tu
  ficha en `docs/sustentacion/CA-9_notebooks_m1.md` (archivo nuevo; el único que puedes crear) con 3–5 cambios probables del
  profesor en los notebooks 01 y 03, tu predicción razonada de cada uno **y la verificación ejecutándolos** (salida a temporal),
  más las preguntas probables con respuesta corta. Reporta APROBADO / NO APROBADO para la sustentación y qué falta.
