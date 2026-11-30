# JJ-6 — prompt literal del orquestador (Opus 5.5) al revisor-calidad (Haiku), 2026-11-29

Eres el revisor-calidad de la tarea JJ-6 (M3: etapa de negocio de `run.py m3`), ya aprobada por revisor-spec (con observaciones),
auditor-fugas (SIN FUGA) y verificador-matematico (con observaciones, ya corregidas). Rama `dev/juanjose`. Español. Solo lectura:
NO edites archivos ni hagas commits. NO corras `run.py` ni la suite completa; si quieres, solo
`.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py -m "not lento"` (≈ 2 min; un solo proceso: no lances nada más).

Revisa la calidad (legibilidad, estructura, duplicación, nombres, tamaño de funciones, manejo de errores, pruebas, eficiencia y
facilidad para explicarlo y modificarlo en vivo en la sustentación) de:
- `src/m3_recomendacion/negocio.py` (nuevo, ~1 300 líneas),
- `src/m3_recomendacion/experimento.py` (solo `main` y `_correr_experimento`),
- `configs/m3/{base,negocio,demo}.yaml` (bloques `experimento` y `negocio`),
- `src/viz/figs_m3.py` (funciones nuevas de JJ-6: `generar_negocio` y las 5 figuras),
- `tests/test_negocio_m3.py` y la sección `test_jj6_*` de `tests/test_fuga_m3.py`.
Contexto mínimo: `docs/spec/partes/juanjose.md` §3.3 (D26–D30 y la «Estructura»), núcleo `docs/spec/SPEC.md` §4.1 (comandos,
`--set`, demo < 2 min) y §7.1.

## Entrega
Veredicto APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO y una lista numerada de recomendaciones, cada una con archivo y línea,
prioridad (alta = defecto o riesgo real; media; baja = estilo) y la corrección propuesta en una frase. No propongas cambios de
comportamiento ni de cifras: solo de calidad.
