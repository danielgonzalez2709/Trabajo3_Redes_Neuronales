# Prompt CA-9b-revision — revisor-calidad y tutor-sustentacion (2.ª vuelta) — 2026-11-29 — orquesta: Camila

(Mismo texto para los dos; cada uno aplica su rol de `.claude/agents/<rol>.md`.)

Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Segunda vuelta de CA-9 (notebooks de M1)
tras las correcciones de `alucinaciones/prompts/CA-9b.md` (ahí están los hallazgos de la 1.ª vuelta y las decisiones de Camila).
Archivos: `notebooks/01_m1_datos.py` y `.ipynb`, `notebooks/03_m1_operacion.py` y `.ipynb`, `src/m1_demanda/notebooks_m1.py`,
`tests/test_notebooks_m1.py`, `src/m1_demanda/eda.py` (guardia de `inicio_analisis`), `tests/test_eda_m1.py`, y el bloque `eda:`
nuevo al final de `configs/m1/datos.yaml`. Ficha previa del tutor: `docs/sustentacion/CA-9_notebooks_m1.md`.

Solo lectura sobre el repo (el tutor puede actualizar su propia ficha `docs/sustentacion/CA-9_notebooks_m1.md`); no ejecutes git
add/commit/stash/checkout/merge ni `run.py notebooks/export/figures` ni la suite completa. Ejecuta los notebooks en copias a un
directorio temporal y `.venv/bin/python -m pytest -q tests/test_notebooks_m1.py tests/test_eda_m1.py`.
- revisor-calidad: comprueba que los bloqueantes (SET sin efecto; «seis» hipótesis) y lo aplicado quedaron bien; APROBADO / NO APROBADO.
- tutor-sustentacion: vuelve a probar en vivo el notebook 01 con 2–3 cambios de `SET` (incluido `eda.ventana_calendario_dias`) con
  predicción y verificación; actualiza la ficha; APROBADO / NO APROBADO para la sustentación de ambos notebooks.
