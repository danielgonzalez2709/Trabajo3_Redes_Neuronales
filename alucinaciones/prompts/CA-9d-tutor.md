# Prompt CA-9d — tutor-sustentacion (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/tutor-sustentacion.md`. Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales,
rama dev/camila, `.venv/bin/python`. Puedes escribir SOLO `docs/sustentacion/CA-9_fichas_m1.md` (archivo nuevo). Sin git, sin `run.py`,
sin la suite completa; para predicciones de cambios de parámetros corre solo
`.venv/bin/python -m src.m1_demanda.negocio --config configs/m1/negocio.yaml --set salida.carpeta=<scratchpad>/x --set <clave>=<valor>`
(nunca sobre `results/`).

Prepara a Camila para sustentar SU parte de M1: calendario (CA-1), normativa y `operacion.yaml` (CA-2), `dimensionar()` y conductores
(CA-3, ecuaciones (1)–(5b) de `src/m1_demanda/operacion.py`), descriptivo e hipótesis con sus veredictos (CA-4 y CA-10:
`results/data/m1/eda/{hipotesis,veredictos}.json`), referencias (CA-5), negocio 1, 2 y 4 (CA-6: `results/data/m1/negocio/resumen.json`,
blog 05), figuras (CA-7), exportación (CA-8) y notebooks 01 y 03 (CA-9). Lee antes `docs/sustentacion/CA-9_notebooks_m1.md` y el blog 05.
Entrega en el archivo: (1) ficha de una página por bloque, con «qué hace», «por qué así», «qué supone» y «qué no hace»;
(2) 25 preguntas probables del profesor (incluye negocio: «¿cuántos vehículos adicionales en temporada alta y por qué?», «¿recomiendan
propia, arrendada o convenio?», limitaciones) con respuesta corta y la cifra y el archivo de donde sale; (3) 8 cambios de parámetros en
vivo con predicción razonada Y verificada corriendo el módulo (p. ej. `operacion.ocupacion_objetivo=0.8`, `operacion.ausentismo=0.15`,
`operacion.cuantil=0.75`, tiempo de recorrido): dirección y magnitud del cambio en vehículos y conductores totales; si algo no se puede
verificar, dilo. Usa solo cifras que estén en archivos; no inventes. Puntos débiles que el profesor puede explotar (supuestos sin
fuente oficial, TODO(cita), cobertura 0,723 de Bogotá→Sogamoso, empate ocupación = capacidad) y cómo responder con honestidad.
