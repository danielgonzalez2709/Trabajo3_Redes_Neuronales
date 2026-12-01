# JO-10 — prompt de la sesión principal a `revisor-spec`, 2026-12-01

## Prompt

Revisa la parte 1 de JO-10 (demo de M2 en CPU < 2 min) en la rama `dev/jose` (cambios sin commit). Directorio:
/home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`. No modifiques archivos.

Archivos de la tarea: `configs/m2/demo.yaml`, `src/m2_conduccion/demo.py`, `src/m2_conduccion/experimento.py` (registro de la
etapa `demo`), `tests/test_demo_m2.py`. El prompt del implementador está en `alucinaciones/prompts/JO-10-implementador.md`.

Contrasta contra: `docs/spec/partes/jose.md` (fila JO-10; §3.3 D1–D16), `docs/spec/SPEC.md` §4.1 y criterio «Demo < 2 min»,
Anexo (regla de comparación justa, reproducibilidad: semillas fijas, sin internet), `CLAUDE.md` (parámetros por config,
semillas con `src/comun/seeds.py`, prueba primero, no tocar compartidos), y el uso desde `notebooks/00_sustentacion.py` /
`src/comun/notebooks.py` (`correr_demo`, `salida_temporal`, `timeout_s=115`).

Verifica en concreto:
1. La demo corre con un comando y no escribe en `results/data/m2/`, `models/m2/`, configs versionadas ni figuras del blog;
   una sola clave (`salida.carpeta`) redirige toda la salida.
2. Hereda los hiperparámetros elegidos sin búsqueda nueva ni copia a mano; semillas `base_seed + run_id`.
3. La salida declara que es un submuestreo (train, validación y prueba) y que no se compara en igualdad con los resultados
   reales; la logística se lee del `summary.json` y se declara.
4. `--set` funciona y una clave inexistente falla.
5. Mide tú mismo una vez el tiempo de pared de `.venv/bin/python run.py m2 --config configs/m2/demo.yaml` (debe ser < 115 s)
   y, al terminar, deja `git status` igual que antes.
6. Revisa el desvío respecto al prompt: los pesos van a `<salida.carpeta>/modelos/` en vez de `models/m2_demo/`.
7. Nada inventado ni de más (ni de menos) frente al Spec.

Reporte: APROBADO o RECHAZADO, con hallazgos numerados (bloqueante / menor), archivo:línea y evidencia.
