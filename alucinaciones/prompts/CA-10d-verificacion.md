# Prompt CA-10d — cazador-alucinaciones (Opus) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/cazador-alucinaciones.md`. Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales,
rama dev/camila, `.venv/bin/python`. Solo lectura del repo: no edites nada (tampoco `alucinaciones/registro.md`; reporta los
candidatos y Camila decide), sin git, sin `run.py`. Usa el scratchpad del sistema para scripts.

Contrasta, frase por frase, el texto NUEVO de `blog/secciones/05-m1-operacion.md` (ver `git diff -- blog/secciones/05-m1-operacion.md`)
con sus fuentes: `results/data/m1/negocio/{resumen.json,flota_30d.csv,nomina_semanal.csv,temporada_alta.csv,sensibilidad.csv}`,
`results/data/m1/summary.json`, `results/data/m1/mejor_red.json`, `configs/m1/negocio.yaml`, `configs/m1/operacion.yaml`,
`src/m1_demanda/negocio.py`, `src/m1_demanda/operacion.py`. Para cada número: ¿existe en el archivo citado o se deriva bien?
Para cada afirmación cualitativa (causas, empates, escalones, marco legal de la recomendación con sus citas ya en
`blog/references.bib` y `docs/investigacion/CA-6_*.md`): ¿la sostienen los archivos o es inferencia no marcada? Presta
especial atención a: «~20 de 90 días» (horas vs. ocupación), el cruce de escalón en Pasto–Ipiales con recorrido −10 %,
fechas de los picos, porcentajes calculados, la lectura «q0,9 de cada día», y que la recomendación no use costos sin fuente.
Puedes recalcular con pandas. Entrega tabla: línea | afirmación | estado (correcta / incorrecta / no sustentada) | evidencia |
corrección propuesta; y lista de candidatos a alucinación (categoría, gravedad, origen).
