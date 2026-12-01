# Prompt CA-9c — implementador (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/implementador.md` (léelo). Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila, `.venv/bin/python`.
**Prohibido `git add/commit/push/stash/checkout`.** No corras `run.py export`, `run.py figures`, `run.py m1`, `run.py m1-eda`,
`run.py m2*`, `run.py m3*` ni la suite completa (regeneran artefactos de otros). Otras dos sesiones editan en paralelo otros
archivos de Camila: toca SOLO los archivos que se te asignan. No edites `docs/`, `alucinaciones/registro.md`, `run.py`, `src/comun/`.
No inventes datos: todo número sale de un archivo del repo, citado.

## Tarea: agregar al notebook 03 la sección de negocio de M1 (CA-6), que hoy dice «se agrega con CA-6» (línea ~51 de `notebooks/03_m1_operacion.py`)
Lee primero `alucinaciones/prompts/CA-9.md` y `CA-9b.md` (convenciones: jupytext percent; primera celda CONFIG/SET, segunda
`config_notebook(..., imprimir=False)` + `imprimir_bloques`; CERO lógica en el notebook; ayudantes en `src/m1_demanda/notebooks_m1.py`;
corre en < 2 min en CPU; el .ipynb se sincroniza desde el .py como en CA-9), `notebooks/03_m1_operacion.py`, `src/m1_demanda/notebooks_m1.py`,
`tests/test_notebooks_m1.py`, y `src/m1_demanda/negocio.py` + `configs/m1/negocio.yaml` (CA-6: `main(argv)` con `--config --set`).
Sección nueva: correr el negocio con la config (salida redirigida a una carpeta temporal para no pisar `results/data/m1/negocio/`;
`--set salida.carpeta=...`), mostrar flota y conductores de los 30 días (q0.9 y punto), temporada alta frente a semana normal
(adicionales) y la sensibilidad (tabla y la figura `src/viz/figs_m1_operacion.generar` con carpetas temporales), y una celda donde el
profesor cambie un parámetro con SET (p. ej. `operacion.ocupacion_objetivo`) y vea el cambio. Textos en español, cortos.
Archivos permitidos: `notebooks/03_m1_operacion.py`, `notebooks/03_m1_operacion.ipynb`, `src/m1_demanda/notebooks_m1.py`, `tests/test_notebooks_m1.py`.
Prueba primero. Ejecuta el notebook de punta a punta (`jupyter nbconvert --execute` o como lo hagan las pruebas) y mide el tiempo.
Corre `.venv/bin/python -m pytest -q tests/test_notebooks_m1.py tests/test_negocio_m1.py`. Comprueba con `git status` que no cambió nada en `results/` ni `blog/`.
Reporta: celdas nuevas, tiempo de ejecución, salida de pytest.
