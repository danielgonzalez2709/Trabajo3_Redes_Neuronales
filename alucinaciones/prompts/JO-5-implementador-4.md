# JO-5 — 4.º prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Retoques finales de JO-5 (revisor-calidad 3.ª vuelta APROBADO; recomendados). Rama `dev/jose` (ya fusionada con `main`).
Prueba primero donde aplique; commit convencional sin atribución; sin push. NO corras búsquedas ni nada en GPU; NO toques
los bloques `hiperparametros`, `configs/m2/*.yaml` fuera de comentarios, ni `results/`.

- R3-001: `src/m2_conduccion/busqueda.py:34-35`, un solo import de `src.comun.results`.
- R3-003: pruebas unitarias en `tests/test_referencia_m2.py` de `referencia.validar_splits`: split vacío y split fuera de los
  esperados fallan con mensaje claro.
- R3-004: partir en varias líneas el `return` de `_familia` (`busqueda.py:177-178`).
- R3-009: unir los dos `from src.comun import ...` de `tests/test_redes_m2.py:27,29`.
- Comentario en la cabecera de `configs/m2/cnn_propia.yaml` (solo comentario): D10, ronda 2 (la ronda 1 está en
  `results/data/m2/hpo_ensayos_cnn_propia_ronda1.json`); presupuesto declarado de la CNN = 30 configuraciones (15 + 15);
  aviso: con `ancho_base` 64 un ensayo tardó ~33 min en la GPU de 4 GB (la VRAM se desborda a memoria del sistema).
- `src/m2_conduccion/README.md`: sección breve de JO-5 (comandos de búsqueda y demo en CPU, salidas, cómo redirigir
  `salida.carpeta` y `salida.config_destino`, D1–D10 por referencia a `jose.md` §3.3). Sin cifras inventadas: las que cites,
  léelas de `results/data/m2/hpo_ensayos.json` y `hpo_ensayos_cnn_propia_ronda1.json`.

Al final: `.venv/Scripts/python -m pytest -q tests/test_redes_m2.py tests/test_referencia_m2.py` y reporta conteos.
