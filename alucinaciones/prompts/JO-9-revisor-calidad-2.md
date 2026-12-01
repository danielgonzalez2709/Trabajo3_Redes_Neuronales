# JO-9 — segunda pasada de `revisor-calidad` (Sonnet), 2026-12-01

## Prompt

Segunda pasada de calidad de JO-9 (rama `dev/jose`, sin commit). No modifiques archivos. Español neutro.
Tu primera revisión pidió B1 (partir `main`) y N1–N8 (`alucinaciones/prompts/JO-9-revisor-calidad.md`); el encargo de
corrección está en `alucinaciones/prompts/JO-9-implementador-4.md` (N1 y N2 quedaron fuera a propósito, como pendientes).
La sesión principal resolvió N4 en `app/tests/servido.test.ts` (solo «5 clases»; lo demás ya lo exige `validarMetaM2`) y agregó
el comentario de `paridad_onnx.test.ts`.

Comprueba en `src/m2_conduccion/exportar.py`, `configs/m2/exportar.yaml`, `tests/test_exportar_m2.py` y los dos tests de `app/`
que B1, N3, N5, N6, N7 y N4 quedaron bien resueltos, que el refactor no introdujo duplicación ni funciones confusas, y que José
puede leer `main` de corrido en la sustentación. Nota: el implementador además verifica los SHA-256 de los originales antes de
exportar el ONNX (fuera del encargo): dime si eso es claro o complica.
Corre `.venv/bin/python -m pytest tests/test_exportar_m2.py -q`.

Veredicto: APROBADO / CAMBIOS REQUERIDOS, con hallazgos numerados y archivo:línea.
