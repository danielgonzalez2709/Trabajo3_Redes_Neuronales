# AN-1c — prompt literal al `revisor-spec` (Sonnet), 2026-11-29

Solo lectura, rama `dev/andres`. Revisa el cambio `modelo.fin`: `docs/spec/SPEC.md` §5.3 (v0.8, protocolo, firma y regla 6), `andres.md` A6 y
`alucinaciones/prompts/AN-1c.md`, contra `git diff b305522 HEAD -- src/m1_demanda/evaluacion.py tests/test_evaluacion_m1.py tests/test_fuga_m1.py`.
¿Cumple exactamente, ni más ni menos? ¿Firmas con tipos, docstrings, funciones ≤ 40 líneas (`ast`)? ¿Las pruebas adaptadas perdieron algún
aserto? ¿Los modelos de Camila cumplen sin cambios? Ejecuta. No uses comandos que esperen entrada por teclado (nada de `cat >` sin origen). No
revises `perdidas.py` (otro agente). Hallazgos bloqueante/menor con archivo:línea; APROBADO o RECHAZADO.
