# JO-5 — prompt literal de la sesión principal (Opus 5.5) al revisor-calidad, 2026-11-29

Revisa la calidad del código de la tarea JO-5 del Trabajo 3 (M2: CNN propia + ajuste fino de ResNet-18 + búsqueda Optuna),
ya aprobada por revisor-spec con observaciones. Rama `dev/jose`, repo en el directorio actual (Windows, Python
`.venv/Scripts/python`). Idioma: español neutro.

Diff: `git diff 9f76425..HEAD -- src tests configs` (nuevos `src/m2_conduccion/{redes,aumentos,entrenamiento,busqueda}.py`,
`configs/m2/{cnn_propia,ajuste_fino}.yaml`, `tests/test_redes_m2.py`; cambiado `src/m2_conduccion/experimento.py`). Contrato
de referencia (solo para contexto, no lo re-revises): `docs/spec/partes/jose.md` §3.3, D1–D9 de JO-5.

Revisa: legibilidad y nombres; funciones cortas y fáciles de explicar en una sustentación (José debe poder explicar cada una
en vivo y predecir el efecto de cambiar un parámetro de la config); duplicación con `referencia.py`, `duplicados.py`,
`particion.py` y `src/comun/`; manejo de errores con mensajes claros; eficiencia (memoria de la GPU de 4 GB, copias
innecesarias CPU↔GPU, `torch.no_grad`/`inference_mode` en validación, `zero_grad(set_to_none=True)`, AMP y `GradScaler` bien
usados); pruebas (comportamiento, no implementación; velocidad; determinismo; que no escriban en archivos versionados).
Ya señalados por revisor-spec (no los repitas, solo añade si ves algo distinto): probabilidad del volteo fija en
`aumentos.py:41`; sin prueba de la ruta CUDA/AMP; `entrenar` no guarda los pesos de la mejor época (lo necesitará JO-6).
Además: el implementador reportó 40 pruebas en `tests/test_redes_m2.py` y el revisor-spec contó 39 pasadas; aclara la
diferencia (¿una saltada?).

No edites nada. Entrega veredicto APROBADO / NO APROBADO y hallazgos con severidad (BLOCKER, CRITICAL, WARNING, SUGGESTION),
`archivo:línea`, por qué importa y la corrección concreta sugerida.
