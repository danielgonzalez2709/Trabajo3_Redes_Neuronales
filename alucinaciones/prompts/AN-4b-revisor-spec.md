# AN-4b — prompt literal del orquestador (Opus 5.5) al `revisor-spec`, 2026-11-29

Revisa **AN-4** (búsqueda de hiperparámetros de M1) en el commit `c236fdc`, rama `dev/andres`. Solo lectura: no edites, no hagas commits y no corras la
suite completa ni la búsqueda real (`configs/m1/hpo.yaml`). Python: `.venv/bin/python`. Temporales con `mktemp -d`.
Fuentes: `alucinaciones/prompts/AN-4.md` (§2 S1–S12, §3, §4 y respuestas C1–C3), `docs/spec/partes/andres.md` §3.1, §3.3, §3.4, y las precisiones de
`alucinaciones/prompts/AN-4a.md` (donde choquen: C1–C3 y precisiones ganan). Núcleo `docs/spec/SPEC.md` §4.1, §5.3, §5.9, §6; Anexo M1 tarea 6 y regla de
comparación justa. Código: `src/m1_demanda/hpo.py`, `configs/m1/hpo.yaml`, `configs/m1/hpo_demo.yaml`, `tests/test_hpo_m1.py`, `results/data/m1/.gitignore`,
diff de `src/m1_demanda/redes.py` (C3: solo nombres).
Comprueba punto por punto S1–S10, S12, C1–C3 y cada viñeta de §4 (¿la prueba existe y puede fallar?, plantando una mutación en una COPIA temporal del
repositorio o razonando con la línea exacta). S11 (YAML ganadores y `FABRICAS`) aún no toca. Presta atención a: espacio exacto de S6 y valores fijos; que
el objetivo sea la MASE TODAS con `fin_escala=fin_busqueda`; que las métricas guardadas incluyan todo lo que pide S3; formato S10; que nada más del
repositorio cambió; que `run.py m1-hpo` respete el contrato del núcleo §4.1 (`--set busqueda.familias=[mlp]`); que ningún dato, cita ni valor por defecto
esté inventado (compara con `.venv/lib/python3.12/site-packages/optuna/`).
Corre `.venv/bin/python -m pytest -q tests/test_hpo_m1.py`. Entrega: APROBADO o RECHAZADO, con tabla punto → cumple / no cumple → archivo:línea, y los
hallazgos separados en bloqueantes y menores. No afirmes que una prueba falla sin haberla ejecutado.
