# AN-4g — prompt literal del orquestador (Opus 5.5) al `analista-experimentos`, 2026-11-30

Analiza el resultado de la búsqueda de **AN-4** (M1): `results/data/m1/hpo_ensayos.json` (y los logs `results/data/m1/hpo_{mlp,secuencial}.log`). Solo lectura: no edites ni
hagas commits, no vuelvas a correr la búsqueda y **no leas ni evalúes nada de la prueba** (2023, `pred_test_*`). Python `.venv/bin/python`; temporales con `mktemp -d`.
Contexto: `docs/spec/partes/andres.md` §3.3–§3.4, `docs/spec/SPEC.md` §5.9 y §6, `configs/m1/{hpo,base}.yaml`, `src/m1_demanda/hpo.py` (docstring).
Entrega: (1) tabla de los 25 ensayos por familia (número, MASE, cobertura P90, parámetros, mejor/parada, tiempo, rasgos principales); (2) los top-3 con media ± desviación (ddof 1),
media sin `run_id` 0, mejor y peor; comparación PAREADA por semilla entre los dos primeros; (3) ganadoras: qué valores quedaron en un borde o muy cerca
(en escala log donde corresponda) y qué dicen los demás ensayos sobre ese borde; (4) por familia: fallidos, ensayos que agotaron 200 épocas, Poisson frente a binomial negativa,
Adam frente a SGD, GRU frente a LSTM, ventana — con cuántos ensayos hay de cada uno (TPE no muestrea parejo: no concluyas con 3 ensayos); (5) por ruta (MASE y P90 de la
ganadora, media de 5 semillas), en especial 11001-15759; (6) comparación justa: ¿mismo presupuesto, misma evidencia, mismo trato?; (7) todo lo sospechoso; (8) qué NO se puede
afirmar con estos datos. Toda cifra debe salir del JSON con código que pegues o describas; sin «significativo» ni «demuestra». Redondea a 3 decimales.
