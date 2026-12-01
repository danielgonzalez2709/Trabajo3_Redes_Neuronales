# JO-9 — prompt a `documentador` (Sonnet), 2026-12-01

## Prompt

Cierre documental de JO-9 (M2, José; rama `dev/jose`; no hagas commits). Español neutro. No decidas nada ni redactes contenido
técnico nuevo: transcribe lo que está abajo.

1. `docs/spec/PLAN.md`: JO-9 ⬜ → ✅ (1-dic) en la celda de José del sáb 28 (y donde más aparezca).
2. `docs/spec/partes/jose.md`: fila de JO-9 → ✅; y en §3.4 (tras D12) agrega un bloque «JO-9 [DECIDIDO, José, 1-dic]» con:
   - D13: se exporta el ajuste fino ResNet-18 semilla 0 (sin reentrenar, SHA-256 verificado) en float32 sin cuantizar
     (`modelo.onnx` 44,7 MB, opset 17, un solo archivo; entrada [1,3,224,224], salidas `logits` [1,5] y `mapas` [1,512,7,7]
     = salida de `layer4` tras su ReLU). Etapa `run.py m2 --config configs/m2/exportar.yaml` (CPU, ≈ 5 s); también la corre
     `run.py export`. Salidas: `app/public/model/m2/` y `results/data/m2/exportar/resumen.json`.
   - D14: ids de clase = los del conjunto (orden del entrenamiento); etiquetas: Otras actividades, Conducción segura, Hablar por
     teléfono, Escribir en el teléfono, Giro. `grupo_alerta` desde `configs/m2/alertas.yaml` (D8) y `umbral_por_defecto` 0,20
     desde `results/data/m2/alertas/resumen.json`; `grupo_alerta_provisional: false` (el contrato exige el campo).
   - D15: 5 ejemplos (uno por clase) y 3 casos de paridad (clases distintas) de PRUEBA, semilla 2026, a lo sumo uno por
     `grupo_duplicado`, solo de originales de 640×480 (filtro antes del sorteo); el PNG servido es el ORIGINAL del zip crudo
     (SHA-256 contra `origen.csv`, EXIF, RGB, sin redimensionar) para que la app ejercite su redimensionado. La etapa necesita
     el zip crudo y falla antes de escribir si falta. Ejemplos: m2_00612, m2_01850, m2_03607, m2_04869, m2_06908 (≈ 2 MB).
   - Resultados: paridad ONNX Runtime vs. PyTorch (CPU) prob ≤ 3,0e-7, mapas ≤ 1,9e-5, W·mean(mapas)+b ≤ 7,6e-7 (atol 1e-4);
     en la app (onnxruntime-web) 199/199 pruebas; redimensionado app vs. PIL ≤ 1 nivel; prob desde archivo ≤ 1,7e-3 (tol 0,01).
     Revisado por revisor-spec (2 pasadas, APROBADO CON MENORES), verificador-matematico (CORRECTO, 5/5) y revisor-calidad
     (2 pasadas, APROBADO). Pendientes no bloqueantes: N1 `_sha256_texto` triplicada (exportar/alertas/interpretabilidad);
     N2 `datos._a_rgb` e `interpretabilidad._cargar_modelo` privadas usadas desde `exportar.py`; doble comprobación de
     `casos.n` (validar y `elegir_imagenes`); `_armar_resumen` con 14 parámetros.
3. `alucinaciones/registro.md`: candidato (sin número, formato de los demás) «JO-9 ×1: el orquestador escribió en el encargo
   que `models/m2/ajuste_fino.pt` se obtiene con `scripts/descargar_pesos_m2.py` (ese script solo trae los pesos ImageNet de
   ResNet-18; `ajuste_fino.pt` lo escribe JO-6 y está versionado); Datos/Código, menor; lo detectó el implementador; evidencia:
   `alucinaciones/prompts/JO-9-implementador-4.md` punto 3 y `scripts/descargar_pesos_m2.py` l. 5 y 35-39».
4. `docs/MEMORIA.md` (≤ 150 líneas; condensa si hace falta sin perder decisiones):
   - Estado: línea «M2 (José, JO-9, `dev/jose`, pendiente de PR)» con lo esencial de D13–D15 y resultados.
   - Decisiones vigentes: «M2 JO-9 [DECIDIDO, José, 1-dic; `jose.md` §3.4, D13–D15]» en una línea.
   - Avisos: reemplaza el aviso «M2 JO-8 (José → Daniel)…» por: «M2 JO-9 (José → Daniel): `app/public/model/m2/` es el modelo
     real (`juguete: false`; ONNX 44,7 MB); ids de clase del conjunto (`safe_driving`…), `turning` sin alerta, umbral 0,20;
     `app/tests/servido.test.ts` ya no fija ids/etiquetas del juguete (solo 5 clases) y `paridad_onnx.test.ts:77` usa `reduce`
     (el spread desbordaba la pila con imágenes de 640×480). `run.py export` necesita el zip crudo de M2».
   - Pendientes de José: quitar JO-9 de «siguen JO-9, JO-10, JO-11»; agregar N1/N2 y los dos menores de calidad; «PR de JO-7 +
     JO-8 + JO-9».
   - Cacería: en «Candidatos M2» sube a 13 y agrega «JO-9 ×1 (orquestador: script de descarga de `ajuste_fino.pt`; Datos/Código,
     menor; lo detectó el implementador)».
   - Bitácora (arriba): «2026-12-01 · José · JO-9 ✅: ONNX real de M2 (ajuste fino, float32, 44,7 MB) con `meta.json` y paridad
     (PyTorch, ONNX Runtime y onnxruntime-web); ejemplos desde originales de 640×480; D13–D15; pruebas de la app adaptadas; 1 candidato.»
Reporta qué cambiaste en cada archivo y el número de líneas final de `docs/MEMORIA.md`.
