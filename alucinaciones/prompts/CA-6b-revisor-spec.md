# Prompt CA-6b — revisor-spec (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/revisor-spec.md`. Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales,
rama dev/camila, `.venv/bin/python`. Solo lectura: no edites nada, no git, no corras `run.py` ni la suite completa
(solo `.venv/bin/python -m pytest -q tests/test_negocio_m1.py` si lo necesitas).

Revisa la tarea CA-6 (negocio 1, 2 y 4 de M1) contra: el prompt literal `alucinaciones/prompts/CA-6b.md` (decisiones
D1–D7 de Camila), `docs/spec/partes/camila.md` §3.3 y §3.6, el Anexo del núcleo `docs/spec/SPEC.md` (Módulo 1, preguntas
de negocio y figuras mínimas) y las reglas contra fuga de M1 (núcleo §5.3; calibración solo con train). Archivos nuevos:
`src/m1_demanda/negocio.py`, `configs/m1/negocio.yaml`, `tests/test_negocio_m1.py`, `results/data/m1/negocio/*`.
Comprueba: ni más ni menos que lo pedido; esquema [DECIDIDO] de `flota_30d.csv`, `nomina_semanal.csv`, `sensibilidad.csv`
(docstring de `src/viz/figs_m1_operacion.py`); parámetros por config; que el modelo salga de `mejor_red.json`; que la
semana normal y la alta salgan del calendario; que ningún dato de prueba entre en la calibración; que todo número del
`resumen.json` sea reproducible. Veredicto APROBADO / NO APROBADO con hallazgos `archivo:línea` (bloqueante / menor).
