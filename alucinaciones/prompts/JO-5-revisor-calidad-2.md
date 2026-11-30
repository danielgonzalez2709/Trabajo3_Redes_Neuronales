# JO-5 — 2.º prompt literal de la sesión principal (Opus 5.5) al revisor-calidad, 2026-11-29

Re-revisión ACOTADA de JO-5 (M2). Repo en el directorio actual, rama `dev/jose`, Python `.venv/Scripts/python`. Español neutro.

Entrada: tus hallazgos de la 1.ª vuelta (`alucinaciones/prompts/JO-5-revisor-calidad.md` describe la tarea; los hallazgos 1–20
fueron: 1 demo CPU > 2 min; 2 `sha256_imagenes` copiado sin medir; 3 marcas validadas al final; 4 cudnn sin restaurar; 5
duplicación busqueda/referencia y entrenamiento/eda; 6 re-exportación de `sha256_archivo`; 7 legibilidad; 8 `validar_espacio`
sin forma de `lr`; 9 pruebas débiles; 10 pruebas faltantes; 11 volteo fijo; 12–20 sugerencias) y las correcciones pedidas al
implementador en `alucinaciones/prompts/JO-5-implementador-2.md`. Diff de las correcciones: `git diff 0ad3fc1..17b5de4`.

Reglas: verifica la resolución de CADA hallazgo (fixed / verified / wont-fix con motivo) y revisa SOLO las líneas tocadas
por ese diff; no releas el diff original. Un problema en una línea no tocada se registra como `info` y no reabre la revisión.
Corre `.venv/Scripts/python -m pytest -q tests/test_redes_m2.py tests/test_referencia_m2.py` y comprueba la demo en CPU de
una familia con la orden documentada en la cabecera de `configs/m2/cnn_propia.yaml` (salidas a `results/data/m2_demo/`; no
debe tocar nada versionado: verifica `git status`).

No edites nada. Entrega veredicto APROBADO / NO APROBADO y el ledger: `id`, `ubicación`, `severidad`, `estado`, `evidencia`.
