# JO-9 — tercera vuelta al `implementador` (Sonnet), 2026-12-01

Mensaje de José que lo origina: «dale, cambialas por originales de 640×480».

Contexto: tras la segunda vuelta, 2 de los 5 ejemplos son originales de 3024×4032 (13,5 MB) y 2460×3280 (9,7 MB); los ejemplos
suman 24,5 MB en `app/public`. La sesión principal ya corrigió `app/tests/paridad_onnx.test.ts:77` (`Math.max(...dif)` →
`reduce`); `npm --prefix app test` da 199/199.

## Prompt

Tercera vuelta de JO-9 (mismo repositorio, rama `dev/jose`, sin commits). Español neutro.

Decisión de José [DECIDIDO, José, 1-dic]: los ejemplos y casos de paridad solo pueden salir de imágenes cuyo ORIGINAL (tras
EXIF) mida exactamente 640×480 (ancho × alto). La regla va en `configs/m2/exportar.yaml` (p. ej. `originales.tamano_permitido:
{ancho: 640, alto: 480}`) y se aplica como FILTRO ANTES del sorteo (con `ancho`/`alto` originales de `data/processed/m2/indice.csv`
o de `origen.csv`, lo que exista; comprueba cuál trae el tamaño original y que coincide tras EXIF), con la misma semilla y el
mismo procedimiento de sorteo; así la elección no depende de ningún resultado. Es aceptable que cambien las 5 imágenes (no
fuerces a conservar las 3 actuales); repórtalo.

Qué hacer (prueba primero):
1. Prueba en `tests/test_exportar_m2.py`: todo ejemplo/caso con `imagen` mide 640×480 y viene de una fila que pasa el filtro;
   el filtro se aplica antes del sorteo (por ejemplo, con un índice sintético donde la imagen que saldría sin filtro es de otro
   tamaño) y una clase sin candidatas falla con mensaje claro.
2. Cambia `exportar.py` y la config.
3. Corre `.venv/bin/python run.py m2 --config configs/m2/exportar.yaml`,
   `.venv/bin/python -m pytest tests/test_exportar_m2.py tests/test_no_network.py -q` y
   `PATH=~/.nvm/versions/node/v22.16.0/bin:$PATH npm --prefix app test`. Todo en verde; no toques las pruebas de la app.
4. Dos corridas seguidas → mismos SHA-256 en `app/public/model/m2/`; `modelo.onnx` sin cambios. Borra los PNG/JSON que queden
   obsoletos (lista lo que borras).

Entrega: ids y clases elegidos, tamaños en bytes de los ejemplos y total de `app/public/model/m2/`, diferencias máximas de la
app (píxel y probabilidad) y salidas de las tres órdenes.
