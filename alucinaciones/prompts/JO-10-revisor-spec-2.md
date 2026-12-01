# JO-10 — prompt de la sesión principal a `revisor-spec`, parte 2 (notebook 04), 2026-12-01

## Prompt

Revisa la parte 2 de JO-10 (notebook de M2) en `dev/jose` (cambios sin commit). Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. No modifiques
archivos; si ejecutas algo, deja `git status` como estaba.

Archivos: `notebooks/04_m2.py`, `notebooks/04_m2.ipynb`, `src/m2_conduccion/notebook.py`, `tests/test_notebook_04.py`. Prompt
del implementador: `alucinaciones/prompts/JO-10-implementador-3.md`.

Contrasta contra `docs/spec/SPEC.md` §5.10 (primera celda = parámetros con claves de `--set`; segunda imprime la config;
«Predicción antes de ejecutar»; ejecución que compara con la referencia guardada; cero lógica; < 2 min en CPU) y §5.12
(nombres de sección de la plantilla común), `docs/spec/partes/jose.md` §3.1–§3.5, y el patrón aceptado de
`notebooks/05_m3.py`.

Verifica en concreto: (1) cada cifra que muestra el `.ipynb` sale de un archivo de `results/` (compara al menos 6 cifras contra
los JSON); (2) no hay texto de resultados escrito a mano ni interpretaciones inventadas; (3) la demo en vivo no escribe en lo
versionado; (4) las secciones omitidas de §5.12 (2, 5, 6) y la reducción de figuras a 900 px son decisiones razonables y están
declaradas; (5) la forma de recuperar la ruta de `resumen_demo.json` desde la salida de `correr_demo` es robusta o frágil.

Reporte: APROBADO o RECHAZADO, hallazgos numerados (bloqueante / menor) con archivo:línea y evidencia.
