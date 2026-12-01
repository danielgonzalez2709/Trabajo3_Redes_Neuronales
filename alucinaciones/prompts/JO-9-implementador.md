# JO-9 — prompt de la sesión principal a `implementador` (Sonnet), 2026-12-01

Mensaje de José que lo origina: «Vamos con float32» (exportar el ajuste fino en float32, sin cuantizar, con la paridad
estricta del contrato §5.6).

## Prompt

Tarea: JO-9 — exportación ONNX + `meta.json` + paridad del modelo de M2 para la app (rama `dev/jose`; no hagas commits ni
push). Idioma: español neutro y profesional en código, comentarios, mensajes y textos de `meta.json` (sin voseo ni
regionalismos). Todo en CPU (`device: cpu`); no entrenes nada.

### Lee antes de empezar
- `CLAUDE.md` (reglas: prueba primero, nada inventado, parámetros por config, semillas con `src/comun/seeds.py`).
- `docs/spec/partes/jose.md`: §3.0 (contrato con la app y las 6 condiciones de CAM ≡ Grad-CAM), §3.4 (JO-7 D1–D7 y JO-8
  D8–D12) y la fila de JO-9 de la tabla de tareas.
- `docs/spec/SPEC.md` §5.6 (contrato del modelo de M2 para la app).
- `app/lib/contratos.ts` (`MetaM2`, `validarMetaM2` y lo que use de casos de paridad y ejemplos), `app/lib/imagen.ts`
  (preprocesado de la app) y cómo la app consume `app/public/model/m2/` (busca con `rg` en `app/`, incluidas sus pruebas en
  `app/tests/`).
- `scripts/generar_juguetes_app.py` (sección M2: formato exacto de `meta.json`, `casos/`, `ejemplos/`, `preprocesar_imagen`) y
  `tests/test_juguetes_app.py` (en especial `test_m2_cam_coincide_con_grad_cam`).
- El patrón de etapas de M2: `configs/m2/alertas.yaml`, `src/m2_conduccion/alertas.py`, `src/m2_conduccion/interpretabilidad.py`
  (cómo cargan el modelo de la semilla 0, verifican el SHA-256 de los pesos y despachan por `etapa`) y `src/m2_conduccion/redes.py`
  (dónde está la última conv / `mapas()` y la cabeza del ajuste fino).
- `results/data/m2/alertas/resumen.json` (umbral elegido con c = 5) y `results/data/m2/interpretabilidad/resumen.json`
  (`mejor_modelo`).

### Decisiones ya tomadas (no las cambies; si algo las contradice, DETENTE y repórtalo)
- Modelo: `ajuste_fino`, semilla 0 (`models/m2/ajuste_fino.pt`), sin reentrenar; verificar SHA-256 como en `alertas.py`
  y que `mejor_modelo` del resumen de interpretabilidad sea `ajuste_fino`.
- Precisión: float32, sin cuantizar [DECIDIDO, José, 1-dic].
- `grupo_alerta` (JO-8 D8): sin alerta = `safe_driving`, `turning`; con alerta = `texting_phone`, `talking_phone`,
  `other_activities`. `umbral_por_defecto` = el umbral de c = 5 que está en `results/data/m2/alertas/resumen.json` (0,20); léelo
  de ese archivo, no lo escribas a mano. Quitar `grupo_alerta_provisional` si el contrato lo permite.
- Preprocesado del contrato: estirar, bilineal, RGB, 0–1, media/desviación; `tamano_entrada` 224×224; media y desviación las
  del entrenamiento (las de ImageNet que usa la config del ajuste fino; léelas de la config, no las copies a mano).
- Ids de clase: los del conjunto (`other_activities`, `safe_driving`, `talking_phone`, `texting_phone`, `turning`) en el orden de
  entrenamiento de la config; etiquetas en español para la app. Si la app tiene ids del juguete (`conduccion_segura`, `giro`…)
  fijos en su código (no solo en datos), DETENTE y repórtalo antes de cambiar nada en `app/`.
- `juguete: false`; `aviso`/`modelo` describen el modelo real con cifras leídas de `results/` (nada inventado).

### Qué hacer (prueba primero)
1. Pruebas nuevas en `tests/test_exportar_m2.py` (escríbelas antes del código y verifica que fallan):
   - el `meta.json` generado pasa `validarMetaM2` (ejecuta el validador TS como lo hagan las pruebas existentes; si no hay
     forma, valida la misma estructura en Python y dilo);
   - el ONNX tiene salidas `logits` [1, 5] y `mapas` [1, C, H, W] con C = columnas de `pesos_cabeza`, entrada [1, 3, 224, 224];
   - paridad ONNX Runtime (CPU) vs. PyTorch (CPU, `eval()`): probabilidades y mapas con atol 1e-4 en cada caso de paridad;
   - `logits ≈ W·mean(mapas) + b` (atol 1e-4) y `pesos_cabeza`/`sesgo_cabeza` = `cabeza.weight`/`cabeza.bias`;
   - la versión con el modelo real de `test_m2_cam_coincide_con_grad_cam` (gradiente constante w/(H·W) y H·W·Grad-CAM = ReLU(CAM));
   - `mapas` es exactamente el tensor al que se aplica el GAP (la salida de `layer4` tras su ReLU final);
   - el preprocesado de Python para los casos coincide con el de la app (bilineal tipo PIL, estirar);
   - la etapa no escribe fuera de `salida.*` y una demo con `--set` a una carpeta temporal no toca lo versionado.
2. `src/m2_conduccion/exportar.py` + `configs/m2/exportar.yaml` (`etapa: exportar`, despachada como las otras etapas):
   - envoltorio en `eval()` que devuelve `(logits, mapas)`; `torch.onnx.export` con entrada fija [1, 3, 224, 224], nombres
     `entrada`/`logits`/`mapas` (o los que exija el contrato), opset compatible con ONNX Runtime Web (indica cuál y por qué);
     UN solo archivo `.onnx` sin datos externos (`.data`); `onnx.checker` en verde.
   - casos de paridad: máximo 3 (contrato), imágenes de PRUEBA elegidas con la semilla de la config, una clase distinta por caso;
     entradas en `casos/<id>.json`, imágenes en `ejemplos/`, con el formato del juguete. Ejemplos para la app como en el juguete.
   - borra de `app/public/model/m2/` solo los archivos del juguete que ya no correspondan; antes lista qué borras.
   - registra en `results/data/m2/exportar/resumen.json`: SHA-256 de pesos y del ONNX, opset, tamaños, máxima diferencia de
     paridad por caso, tiempos.
3. Corre `.venv/bin/python run.py m2 --config configs/m2/exportar.yaml` y luego
   `.venv/bin/python -m pytest tests/test_exportar_m2.py tests/test_juguetes_app.py -q` y las pruebas de la app que lean
   `app/public/model/m2/` (`cd app && npm test` o el subconjunto de M2). Si alguna prueba de la app dependía del juguete de M2
   como fixture, no la cambies: repórtalo.
4. Revisa `tests/test_no_network.py` (aviso de MEMORIA: quien agregue un `exportar.py` lo redirige en `exportes_a_temporal`) y
   ajústalo si aplica.

### Entrega
Reporte con: archivos creados/cambiados, comandos y su salida resumida (pasadas/fallidas), tamaño del ONNX, opset, máximas
diferencias de paridad, qué borraste de `app/public/model/m2/`, y cualquier `TODO(dato-faltante)` o duda. No inventes datos,
etiquetas ni cifras: todo sale de `results/`, de las configs o del código.
