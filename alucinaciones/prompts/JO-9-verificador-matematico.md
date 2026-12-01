# JO-9 — prompt a `verificador-matematico` (Sonnet), 2026-12-01

## Prompt

Verifica de forma independiente la matemática de JO-9 (exportación ONNX del ajuste fino ResNet-18 de M2 para la app), rama
`dev/jose`, cambios sin commit. No modifiques archivos del repositorio (puedes usar scripts en `/tmp`). Español neutro.

Afirmaciones a verificar, cada una con un cálculo propio (no te bases en las pruebas del implementador):
1. `mapas` del ONNX (`app/public/model/m2/modelo.onnx`) es exactamente el tensor al que se aplica el GAP en el modelo PyTorch
   (`models/m2/ajuste_fino.pt`, arquitectura en `src/m2_conduccion/redes.py`, carga como en `src/m2_conduccion/exportar.py`).
2. La cabeza es GAP + una sola lineal: logits = W·mean_{h,w}(mapas) + b con W = `pesos_cabeza`, b = `sesgo_cabeza` de
   `app/public/model/m2/meta.json` (atol 1e-4), en las 3 entradas de `casos/*.json` y en 2 imágenes de prueba más elegidas por ti.
3. CAM ≡ Grad-CAM con esa cabeza: ∂y_c/∂A_k(i,j) = w_ck/(H·W) constante, y H·W·Grad-CAM_c = ReLU(Σ_k w_ck A_k) (deriva y
   compruébalo numéricamente con autograd). Con esto, ¿el CAM sin sesgo del contrato (núcleo §5.6) es el que la app debe pintar?
4. `cam_clase_predicha`, `probabilidades` (softmax de los logits) y `clase_predicha` de cada caso son coherentes con el ONNX
   ejecutado por ti con onnxruntime.
5. El preprocesado declarado en `meta.json` (estirar, bilineal tipo PIL, 0–1, media/desviación de ImageNet) aplicado al PNG de
   `ejemplos/` reproduce la `entrada` del caso (lee `app/lib/imagen.ts` para ver qué hace la app).
Usa `.venv/bin/python`, CPU.

Veredicto: CORRECTO / CORRECTO CON OBSERVACIONES / INCORRECTO, por afirmación, con cifras.
