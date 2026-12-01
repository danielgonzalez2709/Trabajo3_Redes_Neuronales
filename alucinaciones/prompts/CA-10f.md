# Prompt CA-10f — redactor-tecnico (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/redactor-tecnico.md` (léelo). Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila, `.venv/bin/python`.
**Prohibido `git add/commit/push/stash/checkout`.** No corras `run.py export`, `run.py figures`, `run.py m1`, `run.py m1-eda`,
`run.py m2*`, `run.py m3*` ni la suite completa (regeneran artefactos de otros). Otras dos sesiones editan en paralelo otros
archivos de Camila: toca SOLO los archivos que se te asignan. No edites `docs/`, `alucinaciones/registro.md`, `run.py`, `src/comun/`.
No inventes datos: todo número sale de un archivo del repo, citado.

## Tarea: ética de M1 con los datos de CA-6 en `blog/secciones/10-etica.md` (SOLO la subsección «M1: demanda de pasajeros y operación de flota» y las filas M1 de la tabla de riesgos)
No toques M2, M3 ni las partes comunes. Lee la sección 05 del blog (respuestas de negocio y limitaciones, ya verificadas) y
`results/data/m1/negocio/resumen.json` (`contraste_observado`, `totales`, `temporada`), `results/data/m1/summary.json` (cobertura del q0.9 por ruta de la GRU).
Agrega, con cifras citadas: (1) qué pasa si se programa con el pronóstico puntual: en las tres rutas se queda corto frente a lo
observado del mismo horizonte (vehículos y nómina diaria: puntual vs. observado), con el riesgo para pasajeros (sin silla) y
conductores (sobrecarga, jornadas); (2) en Bogotá–Sogamoso ni el q0.9 alcanza (115 vs. 139 vehículos; cobertura 0,887 del q0.9 en
11001-15759 en prueba): por eso los cuantiles se muestran y la decisión de cuantil es de negocio; (3) la flota es «demanda q0.9 de
cada día», no «90 % de confianza»; (4) la recomendación de arriendo en temporada alta depende de supuestos (tiempos, ocupación) sin
fuente oficial. Actualiza la columna de estado de las filas M1 de la tabla si ya no está «pendiente». Estilo sobrio, sin repetir la
sección 05: enlázala. Corre `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml` y `.venv/bin/python -m pytest -q tests/test_blog.py`.
Archivo permitido: `blog/secciones/10-etica.md`. Reporta cada número con su archivo y los `revisar:` que dejes.
