# AN-5f — prompt literal del orquestador (Opus 5.5) al `analista-experimentos`, 2026-11-30

Analiza el resultado de **AN-5** (M1, 30 semillas en prueba): `results/data/m1/summary.json`, `results/data/m1/semillas/*.json`, `results/data/m1/semillas/pred/*.parquet`,
`results/data/m1/curvas/`, `results/data/m1/mejor_red.json` y los `pred_test_*` de las referencias (solo se leen). Solo lectura: no edites ni hagas commits, no vuelvas a entrenar ni
corras `run.py`. Python `.venv/bin/python`; temporales con `mktemp -d`. Contexto: `docs/spec/partes/andres.md` §3.1 y §3.3–§3.5, `docs/spec/SPEC.md` §5.3, §5.9 y §6,
`src/m1_demanda/evaluacion.py`.
Entrega: (1) tabla de las dos redes y las dos referencias: MASE media ± desviación (ddof 1), mejor, peor y mediana, `mase_12m`, MAE, pinball y cobertura de los cuatro cuantiles,
parámetros, tiempos de búsqueda y de las 30 semillas; (2) MASE, MAE y P90 por ruta y por tramo de horizonte; (3) cuántas semillas ganan a la regresión, en total y por ruta, y la
comparación PAREADA por semilla entre las dos redes; (4) ¿en qué métricas pierden las redes frente a la regresión? Mira en especial pinball y cobertura de P90 y P95, y el ancho de los
intervalos; (5) sesgo (punto − y) por ruta y mes de prueba, en especial 11001-15759; (6) sensibilidad sin las semillas 2026–2030; (7) comparación justa: ¿mismo presupuesto, misma evidencia,
mismos orígenes?; ¿la elección de `mejor_red.json` usó solo validación?; (8) todo lo sospechoso; (9) qué NO se puede afirmar con estos datos. Toda cifra debe salir de los archivos con código
que describas; recalcula las métricas desde los parquet y no solo las copies del resumen. Sin «significativo» ni «demuestra». Redondea a 3 decimales.
