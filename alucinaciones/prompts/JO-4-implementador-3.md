# JO-4 — 3.er prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Correcciones de JO-4 tras revisor-spec (aprobado con observaciones) y revisor-calidad (aprobado con observaciones). Prueba
primero donde aplique. Español neutro. Commits pequeños (conventional, en inglés, sin atribución a IA, sin push).

1. `README.md` del módulo y `configs/m2/referencia.yaml:3` citan `--set busqueda.max_iter=2000`, clave que no existe (el
   cargador falla con «Clave inexistente»; verificado por la sesión principal). Usa `modelo.max_iter=2000` y agrega el ejemplo
   `--set 'busqueda.rejilla_c=[0.01,1.0]'`. Documenta que la búsqueda completa tarda ~1,5 min en CPU y que se acorta con esa
   rejilla.
2. D3 (O1): función pura `en_borde(c, rejilla)`; escribe `c_en_borde` en `busqueda.json` y en `parametros_elegidos` de
   `summary.json`, e imprímelo. Pruebas: un caso en el borde y otro interior.
3. Haz públicas en `src/m2_conduccion/particion.py` las funciones `_caracteristicas` y `_ruta_tiempos` (sin guion bajo,
   actualizando sus llamadas y pruebas), llámalas directo desde `referencia.py` y borra el envoltorio. No cambies su lógica.
4. Pruebas: renombra `test_falla_si_faltan_ids_en_la_cache` a `test_falla_si_una_fila_no_tiene_split`; agrega un caso de ids
   que no coinciden entre caché e índice; clase ausente en train (mueve esa validación al inicio de `entrenar_y_evaluar`,
   antes de la búsqueda); columna constante en train (escala 1); split con nombre desconocido; simplifica la comparación que
   ignora `tiempo_s` con una auxiliar `sin_tiempo`.
5. `experimento.py`: sube `import importlib` al encabezado.
6. Vuelve a correr `.venv/bin/python run.py m2 --config configs/m2/referencia.yaml` para que las salidas incluyan
   `c_en_borde`; las métricas no deben cambiar (reporta si cambian). Corre `pytest -q tests/test_referencia_m2.py
   tests/test_fuga_m2.py tests/test_fuga_m2_auditoria.py`.
Entrega: commits, `c_en_borde` obtenido, métricas antes/después y resultado de las pruebas.
