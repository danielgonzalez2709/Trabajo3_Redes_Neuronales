# JO-8 — prompt de la sesión principal a `revisor-spec` (Sonnet), 2026-11-30

Revisa la tarea JO-8 (M2, política de alertas; rama `dev/jose`, cambios sin commit) contra el Spec y el enunciado: ni más
ni menos. No modifiques archivos; reporta APROBADO o hallazgos (bloqueantes / menores) con archivo:línea.

Lee: `CLAUDE.md`; `docs/spec/partes/jose.md` §3.4 (D1, D7 y D8–D11) y §4 (fila JO-8); `docs/spec/SPEC.md` §0, §3, §4.1,
§5.6, §5.9 y Anexo «Módulo 2» (intro, «Preguntas de negocio» 1–3, «Figuras mínimas del módulo»); el prompt de la tarea en
`alucinaciones/prompts/JO-8.md`.

Revisa: `src/m2_conduccion/alertas.py`, `configs/m2/alertas.yaml`, `tests/test_alertas_m2.py`, los cambios de
`src/m2_conduccion/experimento.py` y `src/viz/figs_m2.py` (`git diff`), `results/data/m2/alertas/*`,
`blog/docs/figures/m2/alertas_umbral.png` y `docs/investigacion/JO-8_negocio.md`.

Comprueba en especial: agrupación D8 leída de la config; puntaje D9; umbral elegido solo con validación (D10) y prueba
evaluada una vez; costo D11 con c = 5 y sensibilidad 1, 2, 10; todo parámetro en la config; tabla por 1.000 imágenes y
figura mínima del Anexo; que el borrador no invente cifras, normas ni referencias (debe usar TODO(cita) / TODO(dato-faltante));
aceptación «Tabla por 1.000 imágenes y umbral justificado». Puedes correr `.venv/bin/python -m pytest tests/test_alertas_m2.py`.
