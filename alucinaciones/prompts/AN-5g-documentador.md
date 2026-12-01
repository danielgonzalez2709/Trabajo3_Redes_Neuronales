# AN-5g — prompt literal del orquestador (Opus 5.5) al `documentador`, 2026-11-30

Actualiza **solo** `docs/MEMORIA.md` (≤ 150 líneas; hoy 110) para cerrar **AN-5** (M1). No edites ningún otro archivo ni hagas commits. No uses `cat > /tmp`. Fuente: `docs/spec/partes/andres.md` §3.4b (resultados) y
`results/data/m1/summary.json`; no inventes ni redondees distinto. Cambios: (1) añade una línea de estado «M1 (Andrés, AN-5 ✅)» con: `run.py m1 --config configs/m1/experimento.yaml`, `summary.json`,
`mejor_red.json`, `pred_test_red_{gru,mlp}.parquet`, `models/m1/`, MASE de prueba GRU 1,057 ± 0,045, MLP 1,056 ± 0,048, regresión 1,099, ingenuo 1,357; 24 de 30 semillas de cada red mejores que la regresión en MASE;
la mejor red (GRU) se eligió con validación antes de ver la prueba; pinball de P90 y P95 peor que la regresión; (2) quita «AN-5 en curso» de la línea de AN-4 y, si existe, de otras; (3) en «Decisiones vigentes», línea de M1 AN-4/AN-5: añade «no se recalibran
los cuantiles tras ver la prueba; se declara [Andrés, 30-nov]»; (4) en «Avisos»: Camila (CA-6) y Daniel (DA-6) usan `pred_test_red_gru.parquet` (`y` float64; en las referencias int64) y P90/P95 sobrecubren (0,968 / 0,998): la flota
dimensionada con ellos puede sobrar; `pred_test_red_mlp.parquet` (semilla 0) no es representativo en P95 (63,7 frente a 118,1 de media); (5) en «Pendientes», Daniel: DA-6 ya no espera AN-5; Andrés: AN-6 a AN-10; (6) Cacería: AN-5 ya está; no dupliques; (7) una línea nueva
arriba en la bitácora: `2026-11-30 · Andrés · AN-5 ✅: …`. No afirmes «significativo» ni causas.
