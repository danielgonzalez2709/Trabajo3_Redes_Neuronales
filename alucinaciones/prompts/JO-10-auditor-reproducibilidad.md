# JO-10 — prompt de la sesión principal a `auditor-reproducibilidad`, 2026-12-01

## Prompt

Audita la reproducibilidad de la demo de M2 (JO-10, parte 1) en la rama `dev/jose` (cambios sin commit). Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. No modifiques
archivos del repo (usa el scratchpad o `/tmp` para copias).

Archivos: `configs/m2/demo.yaml`, `src/m2_conduccion/demo.py`, `src/m2_conduccion/experimento.py`, `tests/test_demo_m2.py`,
`tests/_m2_sintetico.py`. Criterio de aceptación de JO-10 (`docs/spec/partes/jose.md`): «Corre en CPU < 2 min». Núcleo
`docs/spec/SPEC.md` §4.1 y criterios «Demo < 2 min» y de reproducibilidad (sin internet, un comando, semillas fijas).

Verifica:
1. `.venv/bin/python run.py m2 --config configs/m2/demo.yaml` en CPU: mide 2 veces el tiempo de pared (< 120 s; reporta si
   alguna supera 115 s, el corte de `correr_demo`).
2. Sin internet: córrela una vez bloqueando la red (p. ej. `unshare -rn` si está disponible, o el mecanismo de
   `tests/test_no_network.py`) y confirma que termina igual.
3. Semillas fijas: dos corridas dan las mismas métricas (compara `results/data/m2_demo/resumen_demo.json` de ambas).
4. Llamada desde el notebook: en Python, `from src.comun.notebooks import config_notebook, correr_demo`;
   `correr_demo(config_notebook("configs/notebooks/00_sustentacion.yaml"), "m2", {"semillas.n_corridas": 1})` termina con
   estado correcto en < 115 s.
5. Qué archivos y datos locales necesita la demo (imágenes versionadas, partición, pesos de ImageNet no versionados) y si un
   clon limpio con `scripts/descargar_pesos_m2.py` basta; reporta el mensaje si faltan los pesos (prueba renombrando una copia,
   no el original, o leyendo el código).
6. `git status` igual al inicio después de todo.

Reporte: APROBADO o RECHAZADO, con tiempos, evidencia y hallazgos numerados.
