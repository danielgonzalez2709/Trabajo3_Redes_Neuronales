# AN-2 — prompt literal al `revisor-spec` (Sonnet), 2026-11-29

Solo lectura, rama `dev/andres`, `.venv/bin/python`. ¿Cumple AN-2 EXACTAMENTE? Lee `docs/spec/SPEC.md` §0, §3, §5.3, §6 y Anexo M1 tarea 7;
`docs/spec/partes/andres.md` §3.1 (A5) y §3.2 (D7); `alucinaciones/prompts/AN-1.md` §3 (bloque `perdidas.py`) y §4 (viñeta `perdidas`);
`alucinaciones/prompts/AN-2a.md` (sus precisiones ganan). Código: `src/m1_demanda/perdidas.py`, `tests/test_perdidas_m1.py`. Comprueba firma por
firma, precisión por precisión y prueba mínima por prueba mínima (≥ 5 casos por función). El implementador declaró 7 añadidos estrictos
propios (y<0, infinito, máscara no booleana, cuantiles no crecientes, forma de dispersion, escala tensor, constantes en código): di de cada uno si
contradice algo. Ejecuta y recalcula por un camino propio. No uses comandos que esperen entrada por teclado. Bloqueante/menor con archivo:línea.
APROBADO o RECHAZADO. CANDIDATO A HALLAZGO solo con evidencia.
