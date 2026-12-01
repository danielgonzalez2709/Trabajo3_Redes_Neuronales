# AN-3 — prompt literal al `revisor-spec` (Sonnet), 2026-11-29

Revisa AN-3 (rama `dev/andres`, directorio actual, sin commits ni ediciones de tu parte; Python: `.venv/bin/python`; sin internet). Lee:
`docs/spec/SPEC.md` §0, §3, §4.1, §5.1–§5.3, §5.9, §6 y del Anexo M1 las tareas 6–8; `docs/spec/partes/andres.md` §3.0–§3.4;
`alucinaciones/prompts/AN-3.md` (§2–§5) y `alucinaciones/prompts/AN-3a.md` (sus precisiones y B1–B7 ganan). Código:
`src/m1_demanda/{ventanas,redes}.py`, `configs/m1/{base,demo}.yaml`, `tests/test_{ventanas,redes}_m1.py`, lo agregado a
`tests/test_fuga_m1.py` (`git diff 6ca910d -- tests/test_fuga_m1.py`). ¿Cumple EXACTAMENTE (ni más ni menos)? Comprueba una por una
R1–R12 y B1–B7, cada firma, cada clave de config, cada prueba mínima del §4 (≥ 5 casos por función). No te fíes del informe del
implementador: ejecuta y recalcula por un camino propio al menos: número de parámetros de las 3 redes, k₀ de dos rutas con pandas,
un ejemplo completo de `construir_ejemplos` (entrada, calendario, objetivos) y que 459 × 6 = 2 754. Corre `main` con `demo.yaml` y
`--set salida.carpeta=<carpeta temporal>` (nunca escribas en `results/`) y con `--set modelo.tipo=gru`. No corras la suite completa
(`test_no_network.py` reescribe archivos ajenos). El README de las redes se escribe al cierre (no es hallazgo). Clasifica: bloqueante /
menor, con archivo:línea y evidencia. Veredicto: APROBADO o RECHAZADO. CANDIDATO A HALLAZGO solo con evidencia. No uses comandos que
esperen entrada por teclado.
