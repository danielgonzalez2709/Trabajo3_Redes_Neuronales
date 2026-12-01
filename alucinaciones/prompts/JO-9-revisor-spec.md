# JO-9 — prompt de la sesión principal a `revisor-spec` (Sonnet), 2026-12-01

## Prompt

Revisa JO-9 (exportación ONNX + `meta.json` + paridad del modelo de M2 para la app) en la rama `dev/jose` (cambios sin commit;
`git status` y `git diff`). No modifiques archivos: solo reporta. Idioma del reporte: español neutro.

El encargo literal al implementador está en `alucinaciones/prompts/JO-9-implementador.md`: compáralo con lo entregado.
Fuentes de verdad: `docs/spec/SPEC.md` §5.6 (contrato) y Anexo (enunciado, módulo M2: lo que pide de la app), `docs/spec/partes/jose.md`
§3.0 (6 condiciones de CAM ≡ Grad-CAM), §3.4 (JO-7 D1–D7, JO-8 D8–D12) y la fila de JO-9; `app/lib/contratos.ts`.

Archivos a revisar: `src/m2_conduccion/exportar.py`, `configs/m2/exportar.yaml`, `src/m2_conduccion/experimento.py` (diff),
`tests/test_exportar_m2.py`, `tests/test_no_network.py` (diff), `results/data/m2/exportar/resumen.json` y `app/public/model/m2/*`.

Verifica en particular:
1. Contrato §5.6 y `validarMetaM2`: campos, nombres de entrada/salidas, forma NCHW de `mapas`, `pesos_cabeza`/`sesgo_cabeza`,
   máximo 3 casos de paridad, preprocesado declarado, `juguete: false`.
2. Las 6 condiciones de §3.0 y que las pruebas las demuestran con el modelo real (no con un juguete).
3. Decisiones: modelo ajuste fino semilla 0 sin reentrenar con SHA-256 verificado; `grupo_alerta` = JO-8 D8; `umbral_por_defecto`
   leído de `results/data/m2/alertas/resumen.json`; media/desviación/tamaño leídos de la config; float32 sin cuantizar.
4. Nada inventado: cifras de `aviso`/`modelo` leídas de `results/`; etiquetas en español marcadas [PROPUESTO].
5. Fuga: los casos y ejemplos salen solo de imágenes de prueba y no se usa nada de prueba para decidir algo del modelo.
6. Parámetros por config, semillas por `src/comun/seeds.py` o la semilla de la config, y que una demo con `--set` no pisa lo versionado.
7. Impacto fuera de la tarea: `run.py export` ahora regenera el ONNX (¿es determinista?, ¿respeta núcleo §4.1?) y
   `app/tests/servido.test.ts` fija las etiquetas y `grupo_alerta` del juguete (CI corre `npm --prefix app test`).
Corre `.venv/bin/python -m pytest tests/test_exportar_m2.py tests/test_no_network.py -q`.

Veredicto: APROBADO / APROBADO CON MENORES / RECHAZADO, con hallazgos numerados (bloqueante o menor), archivo:línea y evidencia.
