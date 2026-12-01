# AN-4c — prompt literal del orquestador (Opus 5.5) al `revisor-calidad`, 2026-11-29

Revisa la calidad de **AN-4** (búsqueda de hiperparámetros de M1), rama `dev/andres`, código del commit `c236fdc` (revisor-spec ya lo aprobó). Solo lectura: no
edites, no hagas commits; no corras la suite completa ni la búsqueda real (`configs/m1/hpo.yaml`). Python: `.venv/bin/python`. Sin `cat > /tmp/...` ni heredocs;
si necesitas un temporal, `mktemp -d`. Puedes y debes correr `.venv/bin/python -m pytest -q tests/test_hpo_m1.py` (≈ 80 s): **no afirmes que una prueba falla sin
haberla ejecutado y pegar su salida.**
Archivos: `src/m1_demanda/hpo.py`, `configs/m1/hpo.yaml`, `configs/m1/hpo_demo.yaml`, `tests/test_hpo_m1.py` y el diff de `src/m1_demanda/redes.py`. Contexto:
`alucinaciones/prompts/AN-4.md` §2–§4 y respuestas C1–C3, `alucinaciones/prompts/AN-4a.md` (precisiones). No propongas cambiar decisiones [DECIDIDO].
Mira: claridad para explicarlo y modificarlo en la sustentación (Andrés es principiante), una función = un paso (≤ ~40 líneas), nombres, docstrings ciertos y en
español, duplicación, errores con mensaje útil, números mágicos, sobreingeniería, código muerto, pruebas que no pueden fallar o frágiles, dependencia de métodos
privados, casos borde (todo fallido, una semilla, corte a mitad de corrida, dos procesos), y cualquier afirmación técnica sin respaldo.
Entrega: APROBADO o RECHAZADO; hallazgos bloqueantes y menores con archivo:línea, por qué importa y el cambio mínimo propuesto.
