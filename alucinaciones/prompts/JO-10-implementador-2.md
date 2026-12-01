# JO-10 — prompt de la sesión principal a `implementador` (Sonnet), segunda vuelta, 2026-12-01

Origen: revisor-calidad pidió CAMBIOS (3 bloqueantes de claridad, 8 recomendados) sobre la parte 1 de JO-10 (demo de M2).

## Prompt

Tarea: corregir la demo de M2 (JO-10, parte 1) según la revisión de calidad. Rama `dev/jose`; no hagas commits ni push.
Directorio: /home/jose-miguel-pulgarin/Documents/projects/Trabajo3_Redes_Neuronales. Intérprete: `.venv/bin/python`.
Idioma: español neutro y profesional. Contexto previo: `alucinaciones/prompts/JO-10-implementador.md` (tarea original; sus
reglas siguen valiendo: no tocar `src/comun/`, `run.py`, `configs/notebooks/`, ni `src/m2_conduccion/semillas.py`, que es de
JO-6). Archivos tuyos: `configs/m2/demo.yaml`, `src/m2_conduccion/demo.py`, `tests/test_demo_m2.py` (y, si hace falta para el
punto 4, un ayudante nuevo en `tests/`).

Prueba primero en cada corrección que cambie comportamiento.

### Obligatorios
1. Tiempo de búsqueda heredado en la salida («tiempo: búsqueda 4761 s + semillas 23 s», de `semillas._imprimir`): en
   `demo.main`, capturar la salida de `semillas.main(sub)` con `contextlib.redirect_stdout` y reimprimir solo el avance por
   corrida; el tiempo que se muestre debe ser el de la demo. Prueba que lo fije (la palabra «búsqueda» con el tiempo heredado
   no aparece en la salida de la demo).
2. `validar` no valida `semillas.n_corridas`: usar `seeds.validar_entero(..., "semillas.n_corridas", minimo=1)` y validar
   también `entrada.max_por_clase` (entero ≥ 1) ANTES de borrar o crear nada. Pruebas con `n_corridas=0`, `n_corridas=2.5` y
   `max_por_clase=0`; corregir el nombre de la prueba de la línea ~103 si promete algo que no verifica.
3. Una sola comprobación de `salida.referencia`, dentro de `validar`; quitar la duplicada de `main` y de `results_leer`.

### Recomendados (aplícalos)
4. No importar `_cfg` privada de `test_semillas_m2`: mover el ayudante sintético a un módulo de pruebas compartido
   (`tests/conftest.py` o `tests/_m2_sintetico.py`) y usarlo desde ambas pruebas, sin cambiar lo que prueba
   `test_semillas_m2.py`.
5. Renombrar `results_leer` a `_leer_json` y ubicarla con las demás auxiliares.
6. Simplificar `construir_tabla`: una función de fila; guardar `sub` por red al correr en vez de recalcular `config_modelo`.
8. Encabezado de `demo.yaml`: qué hacer si se niega a escribir (redirigir `salida.carpeta`); efecto de `entrenamiento.paciencia`;
   partir el diccionario de hiperparámetros en una clave por línea con su comentario; explicar que `config:` apunta a las
   configs de semillas que heredan lo elegido en la búsqueda. Si pones costos por semilla, MÍDELOS con la demo real; si no,
   no los pongas.
9. Agregar `"."` a la prueba de rutas rechazadas.
10. Prueba de determinismo: dos corridas sintéticas con la misma config dan las mismas métricas. Prueba con `n_corridas=1`
    que ejercite `imprimir`. Si el determinismo no se cumple, repórtalo (no lo ocultes).
11. Comentar de dónde sale el `10` de `n_prueba_demo` en la prueba.
- Menores: `_fmt` en lugar del `lambda` con `noqa`; no repetir el texto de `NOTA`.

### Aceptación
- `pytest tests/test_demo_m2.py tests/test_semillas_m2.py tests/test_no_network.py` en verde; reporta conteos.
- Corre UNA vez la demo real `.venv/bin/python run.py m2 --config configs/m2/demo.yaml`, mide el tiempo de pared (< 100 s) y
  pega las últimas líneas de la salida (sin el tiempo heredado).
- `git status` solo con tus archivos.

Reporte: cambios por punto, pruebas, tiempo medido y lo que no aplicaste y por qué.
