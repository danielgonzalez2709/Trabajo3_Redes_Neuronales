# JO-4 — prompt literal de la sesión principal (Opus 5.5) al revisor-spec (Sonnet), 2026-11-29

Revisa la tarea JO-4 del Trabajo 3 (M2: regresión logística multinomial sobre características de una red preentrenada
congelada), rama `dev/jose`, commits 95e9fe1..9abe32f (`git diff 45210c5..HEAD`). Responde en español neutro.

Contrato: `docs/spec/partes/jose.md` §3.3 (decisiones D1–D6 de JO-4, incluida la corrección de D3: rejilla 1e-7…1e2, 10
valores) y fila JO-4 de §4 (aceptación: `summary.json` con presupuesto y parámetros). Núcleo `docs/spec/SPEC.md` §0, §3,
§4.1, §5.5, §5.9 y §6, y del Anexo «Módulo 2 → Tareas» (tarea 4) y «Regla de comparación justa». Nada de otras partes.

Verifica, con evidencia (archivo:línea o salida de comandos):
1. Cumple D1–D6 exactamente, ni más ni menos; todo parámetro viene de `configs/m2/referencia.yaml` y se puede cambiar con
   `--set`.
2. Sin fuga: escalador y modelo ajustados solo con train; C elegido solo con validación; prueba usada una sola vez.
3. `results/data/m2/summary.json` cumple §5.9 y §6 (métricas con media/desviación/mejor/peor, n_parametros,
   n_configuraciones_busqueda = 10, tiempo_total_s, device, evidencia con las huellas, que deben coincidir con
   `results/data/m2/particion/resumen.json` y `results/data/m2/eda/procesado.json`).
4. Las cifras escritas en `results/data/m2/referencia/` son coherentes entre sí (matriz de confusión ↔ métricas por clase ↔
   predicciones_prueba.csv); recalcula al menos exactitud y F1 macro desde el CSV.
5. Las pruebas de `tests/test_referencia_m2.py` prueban lo que dicen (no son triviales).
No modifiques archivos. Veredicto: APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO, con hallazgos numerados y su gravedad.
