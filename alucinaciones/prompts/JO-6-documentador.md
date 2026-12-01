# JO-6 — prompt literal de la sesión principal a `documentador`, 2026-11-30

Cierra la tarea JO-6 (M2, 30 semillas) en la documentación de `C:\Users\Jose Miguel\Documents\ia\Trabajo3_Redes_Neuronales`
(rama `dev/jose`). Solo edita `docs/MEMORIA.md` y `docs/spec/PLAN.md`; no decides ni redactas contenido técnico nuevo: copia
lo que está en `docs/spec/partes/jose.md` §3.3 (bloque JO-6, D11–D16 y su «Resultado») y en `results/data/m2/summary.json`.

1. `docs/spec/PLAN.md`: en la fila del vie 27, cambia «⬜ JO-6 30 semillas (GPU)» por «✅ JO-6 30 semillas (30-nov)».
2. `docs/MEMORIA.md` (≤ 150 líneas en total; condensa si te pasas, sin perder decisiones vigentes):
   - Estado: la viñeta «M2 (José, `dev/jose`, pendiente de PR)» pasa a incluir JO-6: `run.py m2 --config
     configs/m2/semillas_cnn_propia.yaml` y `semillas_ajuste_fino.yaml` (etapa `semillas`, `src/m2_conduccion/semillas.py`,
     reanudable); F1 macro de prueba sobre 30 semillas: CNN propia 0,382 ± 0,070 [0,260; 0,563], ajuste fino 0,735 ± 0,027
     [0,683; 0,789], logística 0,521; modelo final = semilla 0 (0,361 / 0,727), pesos en `models/m2/{cnn_propia,ajuste_fino}.pt`;
     ~46 min CNN y ~65 min ajuste fino en la RTX 3050 Ti.
   - Decisiones vigentes: una viñeta «M2 JO-6 [DECIDIDO, José, 30-nov; `jose.md` §3.3, D11–D16]» con: etapa `semillas` que hereda
     los hiperparámetros de la búsqueda; semilla base_seed + run_id (0…29); prueba evaluada una vez por corrida; modelo final =
     run_id 0 fijado antes de ver resultados; solo sus pesos; desviación muestral (ddof = 1); tiempo de búsqueda CNN = ronda 1 +
     ronda 2; `curvas/` y `arquitectura/` de la semilla 0 y los de la búsqueda como `<modelo>_busqueda.json`.
   - Pendientes de José: quita «siguiente JO-6 (…)» y pon «siguiente JO-7 (evaluación + Grad-CAM con la semilla 0 del ajuste fino;
     `semillas/<modelo>_predicciones_prueba.csv`)»; agrega «en el blog: validación de la búsqueda por encima de prueba (0,554/0,826
     frente a 0,382/0,735) y la CNN propia por debajo de la logística e inestable (paradas en épocas 1–3)».
   - Avisos para el equipo: «M3 (José → Juan José): en la máquina de José (torch 2.15.0+cu132) fallan
     `test_export_m3::test_fuga_los_archivos_versionados_son_los_de_una_exportacion_nueva` y
     `test_fuga_red_pt_se_reproduce_con_train_y_validacion_e_ignora_prueba` (`red.pt` no se reproduce bit a bit); sin verificar
     la causa (probable versión de torch). También `test_eda_m1::test_rutas_por_defecto…` en Windows (`/tmp/x` → `C:/tmp/x`).»
   - Bitácora (arriba): «2026-11-30 · José · JO-6 ✅: 30 semillas de la CNN propia (0,382 ± 0,070) y del ajuste fino
     (0,735 ± 0,027) en la GPU local; D11–D16; modelo final = semilla 0; revisor-spec APROBADO.»
Reporta las líneas finales de MEMORIA y qué condensaste.
