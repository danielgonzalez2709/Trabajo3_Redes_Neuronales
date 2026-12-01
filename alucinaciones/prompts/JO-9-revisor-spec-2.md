# JO-9 — segunda revisión de `revisor-spec` (Sonnet), 2026-12-01

## Prompt

Segunda revisión de JO-9 en la rama `dev/jose` (cambios sin commit; `git status`, `git diff`). No modifiques archivos.
Español neutro.

Tu primera revisión está en `alucinaciones/prompts/JO-9-revisor-spec.md` (RECHAZADO por `app/tests/servido.test.ts`). Desde
entonces, con aprobación de José:
- `app/tests/servido.test.ts` (l. 58-66) ya no fija ids ni etiquetas del juguete: valida 5 ids únicos, que `grupo_alerta` tiene
  exactamente esos ids y que hay al menos una clase de cada grupo. Lo cambió la sesión principal; se avisará a Daniel en el PR.
- `app/tests/paridad_onnx.test.ts:77`: `Math.max(...dif)` → `reduce` (desbordaba la pila con imágenes grandes); sin cambiar
  tolerancias.
- Ejemplos y casos con `imagen` salen del ORIGINAL del zip crudo (SHA-256 contra `origen.csv`, EXIF, RGB) y solo de originales
  de 640×480, filtro aplicado antes del sorteo (`originales.tamano_permitido` en `configs/m2/exportar.yaml`).
  Encargos: `alucinaciones/prompts/JO-9-implementador-2.md` y `-3.md`.

Verifica: (1) que esos cambios cumplen lo decidido y no rompen §5.6, `validarMetaM2` ni las 6 condiciones de `jose.md` §3.0;
(2) que el cambio de `servido.test.ts` sigue cumpliendo la intención de su cabecera (l. 1-4) y no debilita lo que debía vigilar
(¿se perdió alguna comprobación que valía para juguete y real?); (3) fuga: filtro y sorteo solo sobre prueba, sin depender de
resultados; (4) reproducibilidad: qué necesita la etapa (zip crudo) y si los mensajes de error lo dicen.
Corre `.venv/bin/python -m pytest tests/test_exportar_m2.py tests/test_no_network.py -q` y
`PATH=~/.nvm/versions/node/v22.16.0/bin:$PATH npm --prefix app test`.

Veredicto: APROBADO / APROBADO CON MENORES / RECHAZADO, con hallazgos numerados, archivo:línea y evidencia.
