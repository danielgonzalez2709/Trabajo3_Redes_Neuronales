# JO-9 — segunda vuelta al `implementador` (Sonnet), 2026-12-01

Mensaje de José que lo origina: «dale, con las originales del zip» (los ejemplos y casos de paridad desde la imagen original
del zip crudo, no desde la procesada de 224×224).

Contexto: revisor-spec RECHAZÓ por `app/tests/servido.test.ts` (ya corregido por la sesión principal: ahora valida ids desde el
propio archivo). Con Node 22, `npm --prefix app test` da 198 pasadas y 1 fallida:
`paridad_onnx.test.ts:73` «la imagen de partida debe ser mayor que la entrada: expected 224 to be greater than 224». La paridad
del ONNX en onnxruntime-web (casos desde `entrada_archivo`) ya pasa.

## Prompt

Segunda vuelta de JO-9 (mismo repositorio y rama `dev/jose`, sin commits). Español neutro en código y textos.

Problema: los ejemplos y los casos de paridad con `imagen` salen de `data/processed/m2/imagenes/` (ya 224×224), así que la
prueba de la app `app/tests/paridad_onnx.test.ts` (l. 69-82) no puede ejercitar su redimensionado y falla en la l. 73. Léela
completa (y `app/lib/imagen.ts`) antes de cambiar nada.

Decisión de José [DECIDIDO, José, 1-dic]: los ejemplos (`ejemplos/*.png`) y los casos con `imagen` salen de la imagen ORIGINAL
del zip crudo `data/raw/m2/Multi-Class Driver Behavior Image Dataset.zip`, localizada por `archivo_original` de
`data/processed/m2/origen.csv` y verificada con su `sha256_original` (falla clara si no coincide o si falta el zip; indica en el
mensaje cómo obtenerlo con `scripts/descargar_m2.py`). Mismas imágenes elegidas que ahora (por id); no vuelvas a sortear.

Qué hacer (prueba primero):
1. Pruebas en `tests/test_exportar_m2.py`: cada ejemplo/caso con `imagen` es mayor que 224 en algún lado; el PNG servido es la
   original tras EXIF (D3 de JO-1, como hace `m2-datos`) y conversión a RGB (sin redimensionar); la `entrada` del caso = el
   preprocesado de la app aplicado a ese PNG (estirar a 224×224, bilineal tipo PIL, 0–1, media/desviación) y no la imagen de
   `data/processed/`; el SHA-256 del original coincide con `origen.csv`.
2. Cambia `src/m2_conduccion/exportar.py` y `configs/m2/exportar.yaml` (ruta del zip y de `origen.csv` por config). Reutiliza la
   lectura del zip / EXIF que ya exista en `src/m2_conduccion/` (busca con `rg`) en vez de duplicarla.
3. Corre `.venv/bin/python run.py m2 --config configs/m2/exportar.yaml`, luego
   `.venv/bin/python -m pytest tests/test_exportar_m2.py tests/test_no_network.py -q` y
   `PATH=~/.nvm/versions/node/v22.16.0/bin:$PATH npm --prefix app test` (las dependencias ya están instaladas). Todo en verde;
   no cambies las pruebas de la app ni sus tolerancias (`NIVEL_MAX_PIXEL` = 1, `TOL_PROB_ARCHIVO` = 0,01): si no alcanzan,
   DETENTE y repórtalo con las cifras.
4. Comprueba que dos corridas seguidas dejan los mismos SHA-256 en `app/public/model/m2/` y que `modelo.onnx` no cambió.

Entrega: archivos cambiados, tamaños de los ejemplos, diferencias máximas (píxel y probabilidad) que reporta la app, salidas de
las tres órdenes. No inventes nada.
