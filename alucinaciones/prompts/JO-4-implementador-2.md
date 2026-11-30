# JO-4 — 2.º prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Corrección de D3 (ya escrita en `docs/spec/partes/jose.md` §3.3): el mejor C cayó en el borde inferior (1e-4), así que la
búsqueda no encerraba el óptimo. Cambia la rejilla de `configs/m2/referencia.yaml` a C = 1e-7, 1e-6, 1e-5, 1e-4, 1e-3,
1e-2, 1e-1, 1, 10, 100 (10 valores) y el comentario de D3 en consecuencia (`n_configuraciones_busqueda` = 10). Si alguna
prueba o texto asume 7 valores, ajústalo. Vuelve a correr `.venv/bin/python run.py m2 --config configs/m2/referencia.yaml`,
luego `pytest -q tests/test_referencia_m2.py` (no la suite completa) y commitea (conventional commit en inglés, sin
atribución a IA, sin push). Si el mejor C vuelve a quedar en un borde, NO amplíes más: repórtalo.
Entrega: tabla por C (F1 macro y exactitud de validación, convergió), C elegido, métricas de prueba, tiempos y resultado de
las pruebas.
