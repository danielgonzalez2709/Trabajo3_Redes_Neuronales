# Prompt literal — JJ-8 F1, analista-experimentos (Sonnet), 2026-11-30

Tarea JJ-8, paso F1 (Trabajo 3; te dirige Juan José; rama dev/juanjose). SOLO LECTURA del código: no ejecutes entrenamientos,
no modifiques ningún archivo del repositorio salvo el que se te pide escribir. Sin commits. Python: `.venv\Scripts\python`.

## Contexto
El enunciado (Anexo del núcleo, «Entregables», viñeta «Fundamentación matemática común») exige en el reporte: «definición de
neurona artificial y de cada función de activación utilizada; el algoritmo de backpropagation y las ecuaciones de actualización
del optimizador utilizado; la formulación de cada técnica de regularización». La spec de Juan José (§3.4) dice: «Lista cerrada
a partir de las configs finales de todos». Tu trabajo es esa lista, MEDIDA en el código real. Nada de memoria ni de suposiciones:
prohibido inventar (núcleo §0, regla 4). Si algo no se puede confirmar en el código o las configs, escríbelo como
`[VERIFICAR con su dueño]` y no lo afirmes.

## Dónde mirar
- M1 (Andrés, demanda; redes en `src/m1_demanda/redes.py`, `ventanas.py`, `perdidas.py`, `evaluacion.py` y `configs/m1/`):
  la búsqueda y las 30 semillas (AN-4, AN-5) NO están en `main`; están en la rama remota `origin/dev/andres` (ya traída con
  `git fetch`). Léelas con `git show origin/dev/andres:<ruta>` y `git ls-tree -r --name-only origin/dev/andres -- src/m1_demanda configs/m1 results/data/m1`.
  Busca la config FINAL (p. ej. `mejor_red.json`, `summary.json` de M1, configs de semillas) y qué redes entran en las 30 semillas
  (MLP, GRU, LSTM…). Indica para cada afirmación si viene de `main` o de `origin/dev/andres` (con el commit `d4e4ab9`).
- M2 (José, conducción): `src/m2_conduccion/` y `configs/m2/` en `main`; configs finales `semillas_cnn_propia.yaml`,
  `semillas_ajuste_fino.yaml` (hiperparámetros heredados de `cnn_propia.yaml` y `ajuste_fino.yaml`); referencia
  `referencia.yaml` (regresión logística: no es red, pero lista su regularización aparte).
- M3 (Juan José, recomendación): `src/m3_recomendacion/` y `configs/m3/base.yaml` en `main` (red de dos torres; MF-ALS y
  popularidad son referencias, no redes: lista su regularización aparte).

## Qué entregar (archivo `alucinaciones/evidencias/JJ-8/inventario_F1.md`, en español)
Para cada módulo y cada red FINAL (la que entra en las 30 semillas), con `archivo:línea` (o `rama:archivo:línea`) de cada dato:
1. **Funciones de activación** realmente usadas, incluidas las implícitas: ReLU, tanh y sigmoide dentro de GRU/LSTM
   (`nn.GRU`/`nn.LSTM` de PyTorch), softplus u otra transformación de la salida de M1 (y para qué parámetro: media, dispersión,
   cuantil…), softmax (¿explícita o dentro de `CrossEntropyLoss`?), sigmoide de BCE (¿`BCEWithLogitsLoss`?), identidad
   (salida lineal), GELU u otras. Las de ResNet-18 de torchvision también (ReLU), y si la cabeza agrega alguna.
2. **Optimizadores** de las configuraciones FINALES con TODOS sus hiperparámetros efectivos (lr, betas, eps, weight_decay,
   momentum, nesterov, dampening; factor del lr de la cabeza en M2; programador de lr si lo hay — p. ej. `ReduceLROnPlateau`,
   coseno — con sus parámetros). Si un valor no se fija en la config, di que queda el valor por defecto de PyTorch y cuál es
   según la versión instalada (consulta la firma con `.venv\Scripts\python -c "import torch, inspect; print(torch.__version__); print(inspect.signature(torch.optim.Adam))"`
   y lo mismo para AdamW y SGD). Distingue con cuidado: Adam con `weight_decay` (L2 acoplado: se suma λθ al gradiente) frente
   a AdamW (decaimiento desacoplado). Cuando el optimizador es elegido por la búsqueda (Optuna), da el elegido final y el espacio.
3. **Regularización**: dropout (dónde y con qué p), weight decay / L2 (acoplado o desacoplado; o L2 explícito en la pérdida),
   parada temprana (métrica, paciencia, `min_delta`, restaura los mejores pesos o no, épocas máximas), batch normalization
   (dónde; señala que su papel principal es estabilizar/normalizar y que su efecto regularizador es secundario — solo si el
   código la usa), aumento de datos (qué transformaciones y parámetros, solo en train), recorte de gradiente (norma y umbral),
   «dropout de id» de M3, congelamiento de capas en el ajuste fino, regularización de la MF (λ) y C de la logística (aparte, como
   «no es red»), suavizado de etiquetas u otras. Para cada una: quién la usa y con qué hiperparámetros finales.
4. **Pérdida** de cada red final (solo el nombre y la clase/función de PyTorch o propia; su fundamentación es de cada módulo).
5. **Cómo se calcula el gradiente**: confirma que todas usan autograd de PyTorch (`loss.backward()`, `optimizer.step()`), y si
   alguna usa AMP (`GradScaler`) o acumulación de gradientes.
6. Versión de torch del `.venv` y de `requirements.txt`.
7. Una **tabla resumen** «técnica → módulos/redes que la usan → hiperparámetros finales → archivo:línea».
8. Lista final de `[VERIFICAR con su dueño]` (qué no pudiste confirmar y a quién preguntarle: M1 Andrés, M2 José, M3 Juan José).

Sé exhaustivo pero breve; no copies código largo. Al final responde con el contenido esencial del archivo (la tabla y los
[VERIFICAR]) en tu mensaje.
