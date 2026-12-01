# JO-8 — prompt de la sesión principal a `implementador` (Sonnet), 2026-11-30

Mensaje de José que lo origina: «Si, vamos con tus recomendaciones» (aprueba D12 (a), (b), (d) y, en (c), pasar el criterio
de JO-7 D1 a validación).

## Prompt

Tarea: corrección de JO-7 D1 decidida en JO-8 (M2; rama `dev/jose`, cambios sin commit; no hagas commits). Idioma: español
neutro y profesional en código, comentarios y textos.

Lee: `CLAUDE.md`; `docs/spec/partes/jose.md` §3.4 (D1 corregido y D12); `src/m2_conduccion/interpretabilidad.py`
(`_cargar_modelos`, l. ~324-334, y donde se escribe `criterio_mejor` en `resumen.json`); `configs/m2/interpretabilidad.yaml`
(l. 13-15); `tests/test_interpretabilidad_m2.py`; `tests/test_alertas_m2.py::test_fuga_el_mejor_modelo_tambien_gana_por_validacion`
(ya calcula el criterio nuevo: media de `metricas_validacion.f1_macro` de los 30 `results/data/m2/semillas/<familia>_seed*.json`
y, para la logística, `f1_macro_validacion` de la configuración con `c == c_elegido` en `results/data/m2/referencia/busqueda.json`).

Qué hacer (prueba primero):
1. Prueba en `tests/test_interpretabilidad_m2.py` de que `_cargar_modelos` falla si `mejor_modelo` no es el de mayor media de
   F1 macro de VALIDACIÓN (incluida la logística) y de que no lee `summary.json` ni ninguna métrica de prueba para elegir
   (por ejemplo, con un summary alterado que favorezca a otro modelo, no falla).
2. Cambiar `_cargar_modelos` a ese criterio. En la config: reemplazar `summary:` por las rutas que use el criterio (carpeta de
   semillas y `busqueda.json` de la referencia) y `criterio_mejor` por «media de F1 macro de VALIDACIÓN sobre las 30 semillas
   (la logística, su F1 de validación con el C elegido), no la semilla 0 (D1, corregido en JO-8 D12)». Registrar las medias de
   validación por modelo en `resumen.json` (por ejemplo `medias_validacion_f1_macro`).
3. Volver a correr `.venv/bin/python run.py m2 --config configs/m2/interpretabilidad.yaml` (CPU, ≈ 50 s) y comprobar con
   `git diff --stat results/data/m2/interpretabilidad` que solo cambia `resumen.json` (criterio, medias y tiempos); si cambia
   `galeria.csv`, `metricas_prueba.json` o `mapas.npz` más allá de tiempos, DETENTE y repórtalo.
4. Volver a correr `.venv/bin/python run.py m2 --config configs/m2/alertas.yaml` (lee `mejor_modelo` de ese resumen) y
   comprobar que `results/data/m2/alertas/` no cambia salvo tiempos y SHA-256 del resumen de interpretabilidad.
5. `.venv/bin/python -m pytest tests/test_interpretabilidad_m2.py tests/test_alertas_m2.py -q` en verde. No corras
   `run.py figures` completo.

Prohibido: cambiar otros criterios, la spec, o archivos fuera de los nombrados. Entrega breve: archivos tocados, diff de
`resumen.json`, medias de validación, resultado de pytest y cualquier sorpresa.
