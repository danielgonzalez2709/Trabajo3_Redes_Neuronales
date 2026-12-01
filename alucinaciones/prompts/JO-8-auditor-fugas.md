# JO-8 — prompt de la sesión principal a `auditor-fugas` (Opus), 2026-11-30

Audita de forma adversarial la fuga de información en JO-8 (M2, política de alertas; rama `dev/jose`, cambios sin commit).
Regla (`docs/spec/partes/jose.md` §3.4 D10): el umbral de alerta se elige SOLO con predicciones de validación del modelo
final (ajuste fino, semilla 0) y la prueba se evalúa una vez después. Lee `CLAUDE.md`, `jose.md` §3.4 (D8–D11) y el prompt
`alucinaciones/prompts/JO-8.md`.

Revisa `src/m2_conduccion/alertas.py`, `configs/m2/alertas.yaml`, `tests/test_alertas_m2.py` y `results/data/m2/alertas/*`.
Busca cualquier camino por el que la prueba influya en la elección (lectura de filas de test, rejilla o desempate derivados de
prueba, selección del modelo con prueba, ids que se crucen entre splits en `predicciones_validacion.csv`). Si la prueba de
guarda existente no cubre algún camino, agrega la prueba que lo demuestre en `tests/test_alertas_m2.py` (sin tocar el código
de producción) y reporta. Veredicto: SIN FUGA o FUGA, con evidencia. Ten presente que el modelo usó validación para la parada
temprana: no es fuga hacia prueba, pero di si el reporte lo declara.
