# JO-5 — 3.er prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Última ronda corta tras la re-revisión de calidad (NO APROBADO sin bloqueantes). Misma rama y contrato. Prueba primero;
commit convencional sin atribución; sin push. NO corras la búsqueda real ni toques los bloques `hiperparametros`.

- R2-001 (`eda.py:931` `_leer_indice`): **wont-fix** por decisión de la sesión principal (valida otras columnas y tipos; código
  de JO-2 ya revisado). No lo toques.
- R2-002: una sola función de validación de splits (incluida la comprobación de split vacío) usada por `entrenamiento.py:65`
  y `referencia.py:71`; y una sola construcción de la evidencia común (`busqueda.py:126-141` frente a `referencia.py:690-705`),
  sin cambiar las claves que ya escribe JO-4 en `summary.json`. Las pruebas de JO-4 deben seguir verdes.
- R2-003 (`tests/test_redes_m2.py:464`): la prueba de la búsqueda debe afirmar que el mejor es el de mayor F1 (empate → menor
  número), recalculándolo de los ensayos o con un valor fijo esperado.
- R2-004: escribir la config destino de forma atómica (temporal + `os.replace`, como `save_json`) y que la docstring de
  `busqueda.py:18-19` diga exactamente lo que pasa.
- R2-005: prueba positiva de `amp_activo` con `torch.device("cuda")` y `amp: true` → True (sin GPU).
- R2-006: en la prueba de `restaurar_mejor`, garantizar y afirmar `epoca_parada < epocas_corridas`.
- R2-007: `b, e` → `bloque_busqueda, bloque_entrenamiento` en `busqueda.py:175`.
- R2-008: quitar la segunda llamada a `validar_espacio` (`busqueda.py:246`).
- R2-009: cabeceras de ambas configs con el tiempo medido como rango aproximado («≈ 20–30 s en CPU»), no un valor exacto.

Al final: `.venv/Scripts/python -m pytest -q tests/test_redes_m2.py tests/test_referencia_m2.py tests/test_eda_m2.py` y
reporta conteos. No corras la suite completa ni nada en GPU.
