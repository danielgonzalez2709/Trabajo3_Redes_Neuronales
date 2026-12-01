# Prompt CA-78-revision-calidad — revisor-calidad — 2026-11-29 — orquesta: Camila

Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Revisa dos tareas de Camila, sin commitear
(archivos nuevos, sin seguimiento en git; hay además un merge de `main` pendiente en el índice que NO es parte de la revisión):
- **CA-7** (figuras de operación de M1): `src/viz/figs_m1_operacion.py`, `tests/test_figs_m1_operacion.py`,
  `results/figures/m1/m1_flota_conductores_30d.png`. Encargo literal: `alucinaciones/prompts/CA-7.md`.
- **CA-8** (exportación a la app): `src/m1_demanda/exportar.py`, `tests/test_export_m1.py`. Encargo literal:
  `alucinaciones/prompts/CA-8.md`.
Decisiones de Camila posteriores al encargo (29-nov): la app sigue sirviendo el `operacion.json` de juguete hasta que
`pronosticos.json` sea real (AN-8), por eso el exportador no lo sobrescribe sin `--forzar` y la prueba de «versionado = exportación
nueva» se salta mientras tanto; el regreso del corredor en los casos de paridad va en `parametros` con prefijo `regreso.` (sin
cambiar `app/lib/contratos.ts`); el esquema de los CSV de CA-6 del docstring de `figs_m1_operacion.py` está aprobado
(`docs/spec/partes/camila.md` §3.6). Contexto: núcleo `docs/spec/SPEC.md` §4.1, §5.4, §5.9, §5.12 y el Anexo (Módulo 1 → Figuras
mínimas); `docs/spec/partes/camila.md` §3.3, §3.6 y §4; `app/lib/contratos.ts` (`validarOperacion`); `src/m1_demanda/operacion.py`.

Solo lectura: no modifiques archivos del repo ni ejecutes git add/commit/stash/checkout/merge. Si corres `run.py export` o
`run.py figures`, redirige las salidas a un directorio temporal o avisa qué archivos reescribió (regeneran archivos de M2/M3
ajenos). Puedes correr `.venv/bin/python -m pytest` (hay 1 fallo preexistente en `tests/test_export_m3.py`, ajeno).
Reporta APROBADO / NO APROBADO por tarea, con hallazgos `archivo:línea` y severidad.
