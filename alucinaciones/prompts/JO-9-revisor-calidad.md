# JO-9 — prompt a `revisor-calidad` (Sonnet), 2026-12-01

## Prompt

Revisa la calidad del código de JO-9 (exportación ONNX + `meta.json` + paridad de M2), ya APROBADO CON MENORES por revisor-spec
(segunda pasada) y CORRECTO por verificador-matematico. Rama `dev/jose`, cambios sin commit (`git status`, `git diff`). No
modifiques archivos. Español neutro.

Archivos: `src/m2_conduccion/exportar.py`, `configs/m2/exportar.yaml`, `tests/test_exportar_m2.py`, diffs de
`src/m2_conduccion/experimento.py`, `tests/test_no_network.py`, `app/tests/servido.test.ts` y `app/tests/paridad_onnx.test.ts`.
Encargos: `alucinaciones/prompts/JO-9-implementador{,-2,-3}.md`.

Menores ya reportados por revisor-spec (no los repitas; dime si estás de acuerdo y cómo los resolverías):
- M1: `servido.test.ts:58` el título dice «las 5 clases del enunciado» y parte de lo nuevo es redundante con `validarMetaM2`.
- M2: `exportar.py` escribe `modelo.onnx` en `carpeta_app` antes de comprobar el zip y `origen.csv`; un zip ausente deja salida a medias.
- M3: la cabecera de `configs/m2/exportar.yaml` no lista los requisitos (pesos, zip crudo, resultados de JO-7 y JO-8).

Evalúa: legibilidad y tamaño de funciones (¿`main` hace demasiado?), duplicación con `alertas.py`, `interpretabilidad.py`,
`datos.py` y `scripts/generar_juguetes_app.py`, uso de miembros privados de otros módulos (p. ej. `datos._a_rgb`), escritura
atómica y salidas a medias, valor y tiempo de las pruebas (¿algo lento o frágil?), y si José puede explicarlo y modificarlo en la
sustentación. Corre `.venv/bin/python -m pytest tests/test_exportar_m2.py -q --durations=10`.

Veredicto: APROBADO / CAMBIOS REQUERIDOS, con hallazgos numerados (bloqueante/no bloqueante), archivo:línea y propuesta concreta.
