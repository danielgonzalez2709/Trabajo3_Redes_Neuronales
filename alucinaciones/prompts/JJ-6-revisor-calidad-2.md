# JJ-6 — 2.º prompt literal del orquestador (Opus 5.5) al revisor-calidad (Haiku), 2026-11-29

Segunda pasada corta de tu revisión de calidad de JJ-6 (tu primer dictamen: APROBADO CON OBSERVACIONES, 20 recomendaciones). El
analista aplicó tus puntos 1–5, 7, 8 y 15–17 (validación temprana `negocio.validar_config`, cifras desde los datos en los textos,
pruebas de casos borde, `ValueError` en `elegir_cinco`, `experimento.GRUPOS` y umbral de la config, `_resumen_min_max`,
`_simular_predictivo` compartido, `main` sin `if codigo == 0`, `_escribir` sin mutar, `eda_cfg` como argumento) y después dos
cambios del verificador (predictivo anidado de la campaña, `por_construccion`, IC del acierto por lugar condicionado). Los puntos 6 y
9–14 (refactorizaciones grandes) quedan como pendientes no bloqueantes por decisión del orquestador.

Solo lectura (no edites ni hagas commits). Puedes correr `.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py -m "not lento"`
(un solo proceso). Revisa `src/m3_recomendacion/negocio.py`, `src/m3_recomendacion/experimento.py`, `src/viz/figs_m3.py`,
`configs/m3/base.yaml` y `tests/test_negocio_m3.py`: ¿quedaron bien aplicados los puntos 1–5, 7, 8, 15–17? ¿Las pruebas nuevas
prueban lo que dicen? ¿Hay algún defecto nuevo introducido? Entrega: APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO y la lista
(archivo, línea, prioridad) solo de lo que quede mal o sea nuevo.
