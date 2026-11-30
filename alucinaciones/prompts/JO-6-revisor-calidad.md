# JO-6 — prompt literal de la sesión principal a `revisor-calidad`, 2026-11-30

Revisa la calidad del código de la tarea **JO-6 (M2: 30 semillas)**, ya aprobada por `revisor-spec`, en
`C:\Users\Jose Miguel\Documents\ia\Trabajo3_Redes_Neuronales`, rama `dev/jose` (commit `4689b5e`). Archivos:
`src/m2_conduccion/semillas.py`, `src/m2_conduccion/experimento.py`, `configs/m2/semillas_cnn_propia.yaml`,
`configs/m2/semillas_ajuste_fino.yaml`, `tests/test_semillas_m2.py`. Contexto del contrato: `docs/spec/partes/jose.md` §3.3,
D11–D16 (no lo re-revises: eso ya está aprobado).

Mira legibilidad, estructura, pruebas (¿prueban comportamiento o detalles?), eficiencia, duplicación con `busqueda.py` y
`referencia.py`, uso de funciones privadas de otros módulos (`busqueda._preparar_determinismo`, `_restaurar_determinismo`,
`entrenamiento._cargar_split`) y facilidad para que José lo explique y lo modifique en vivo en la sustentación.
Puedes correr `.venv/Scripts/python -m pytest tests/test_semillas_m2.py -q`. NO edites archivos y NO corras las 30 semillas
(ya se corrieron; los resultados en `results/data/m2/` son los versionados).

Veredicto APROBADO / NO APROBADO y lista numerada de hallazgos (bloqueante / no bloqueante) con `archivo:línea` y propuesta
concreta. Sé breve.
