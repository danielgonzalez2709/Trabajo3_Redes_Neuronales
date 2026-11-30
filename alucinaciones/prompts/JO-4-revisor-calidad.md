# JO-4 — prompt literal de la sesión principal (Opus 5.5) al revisor-calidad, 2026-11-29

Revisa la calidad del código de la tarea JO-4 del Trabajo 3 (M2: regresión logística multinomial sobre características
congeladas de ResNet-18), ya aprobada por revisor-spec con observaciones. Rama `dev/jose`, `git diff 45210c5..HEAD`.
Responde en español neutro. No modifiques archivos.

Archivos: `src/m2_conduccion/referencia.py`, `src/m2_conduccion/experimento.py`, `configs/m2/referencia.yaml`,
`tests/test_referencia_m2.py`, `src/m2_conduccion/README.md`. Contexto mínimo: `docs/spec/partes/jose.md` §3.3 (D1–D6 de JO-4).

Evalúa legibilidad, estructura (funciones pequeñas y puras), nombres, pruebas (valor, velocidad, determinismo), eficiencia y
sobre todo **facilidad para explicarlo y modificarlo en vivo en la sustentación** (p. ej. cambiar la rejilla de C con `--set`).
Puntos conocidos que debes valorar: (a) `referencia.py` reutiliza funciones privadas de `particion.py`
(`_caracteristicas`, `_ruta_tiempos`); (b) observación O1 de revisor-spec: el resultado no registra si el C elegido quedó en
un borde de la rejilla, y D3 exige declararlo; (c) la búsqueda tarda ~80 s por el multihilo de BLAS.
Veredicto: APROBADO / APROBADO CON OBSERVACIONES / RECHAZADO, con hallazgos numerados (bloqueante / importante / menor),
archivo:línea y la corrección propuesta.
