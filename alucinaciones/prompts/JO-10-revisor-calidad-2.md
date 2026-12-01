# JO-10 — prompt de la sesión principal a `revisor-calidad`, parte 2 (notebook 04), 2026-12-01

## Prompt

Revisa la calidad de la parte 2 de JO-10 (notebook de M2) en `dev/jose` (cambios sin commit). Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. No modifiques
archivos.

Archivos: `notebooks/04_m2.py`, `src/m2_conduccion/notebook.py`, `tests/test_notebook_04.py` (el `.ipynb` es generado).
Comparar con el patrón de M3 (`src/m3_recomendacion/notebook.py`, `tests/test_notebook_05.py`). El notebook debe poder
explicarse y modificarse en vivo en la sustentación.

Evalúa legibilidad, nombres, duplicación (con M3 o con otros módulos de M2), pruebas (comportamiento, casos borde, tiempo),
fragilidad (en especial cómo `comparar_con_referencia` obtiene la ruta del `resumen_demo.json` desde la salida de
`correr_demo`) y el tamaño del `.ipynb` versionado (4,1 MB).

Reporte: APROBADO o CAMBIOS, hallazgos numerados (bloqueante / no bloqueante) con archivo:línea y corrección propuesta.
