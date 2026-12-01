# JJ-8, paso F1: inventario medido de activaciones, optimizadores, regularización y pérdidas (2026-11-30)

Fuente: lectura del código y de las configs finales; ningún entrenamiento ejecutado. Notación de las citas: `archivo:línea` = `main`
(árbol de trabajo de `dev/juanjose`); `A:archivo:línea` = `origin/dev/andres` en el commit `d4e4ab9` (AN-4 y AN-5; **no está en `main`**).
Las líneas de `A:` se midieron sobre `git show origin/dev/andres:<ruta>`.

## 0. Versiones y redes finales

- `.venv` local: torch **2.15.0+cpu**, torchvision **0.29.2+cpu**. `requirements.txt:108-109`: `torch==2.15.0`, `torchvision==0.29.2`.
- Firmas por defecto en esa versión (consultadas con `inspect.signature`):
  - `Adam(lr=0.001, betas=(0.9, 0.999), eps=1e-08, weight_decay=0, amsgrad=False, decoupled_weight_decay=False)`
  - `AdamW(lr=0.001, betas=(0.9, 0.999), eps=1e-08, weight_decay=0.01, amsgrad=False)`
  - `SGD(lr=0.001, momentum=0, dampening=0, weight_decay=0, nesterov=False)`
- Versión de torch con que corrió cada resultado: M1 `A:results/data/m1/summary.json` y `hpo_ensayos.json` → `2.15.0+cpu`. M2 y M3: sus
  `summary.json` y JSON de semillas **no registran** la versión de torch. M2 se corrió en GPU (`summary.json`: `device: cuda`, RTX 3050 Ti
  Laptop); `docs/MEMORIA.md` dice torch 2.15.0+cu132 en la máquina de José. Ver [VERIFICAR 6].
- Redes finales (las que entran en las 30 semillas):
  - M1 (`A:configs/m1/experimento.yaml:14`): `red_mlp` (`A:configs/m1/red_mlp.yaml`, ensayo 24) y `red_gru` (`A:configs/m1/red_secuencial.yaml`,
    ensayo 24, GRU). `A:results/data/m1/summary.json`: 30 semillas válidas cada una, CPU, `hilos: 1`, 9 203 y 10 931 parámetros.
    `A:results/data/m1/mejor_red.json`: `red_gru` es la mejor por MASE de validación (1,0646 frente a 1,1039). **No hay LSTM en las
    finales** (el espacio de la búsqueda sí la incluye: `A:configs/m1/hpo.yaml:41`).
  - M2: `cnn_propia` (390 181 parámetros) y `ajuste_fino` ResNet-18 (11 179 077), 30 semillas cada una en CUDA (`results/data/m2/summary.json`).
    Regresión logística de referencia (no es red).
  - M3: red de dos torres (52 192 parámetros; `results/data/m3/summary.json`), 30 semillas, CPU. MF-ALS y popularidad son referencias.

## 1. Funciones de activación realmente usadas

### M1 (`A:`)
| Dónde | Activación | Evidencia |
|---|---|---|
| Codificador MLP (`red_mlp`): 2 bloques Linear → **ReLU** → Dropout | ReLU | `A:src/m1_demanda/redes.py:229`; `A:results/data/m1/arquitectura/red_mlp.json` |
| Codificador GRU (`red_gru`): `nn.GRU` 2 capas, 32 unidades | **sigmoide** (compuertas r y z) y **tanh** (candidato n) internas de la celda de PyTorch; sin activación adicional sobre h_t | `A:redes.py:256-258` (celda `nn.GRU`), ecuaciones en el docstring `A:redes.py:240-249`; `arquitectura/red_gru.json` → `"codificador": "tanh y sigmoide (internas de la celda)"` |
| Decodificador (ambas): Linear(·,16) → **ReLU** → Dropout → Linear(16,5) | ReLU; la capa final es lineal (identidad) | `A:redes.py:271,276` |
| Salida: z_h ∈ R^5 por día → μ, k y 4 cuantiles | **softplus** en: μ_h = e·softplus(z[0]) + 1e-6 (media); k_r = softplus(θ_r) + 1e-6 (dispersión de la binomial negativa; θ_r parámetro por ruta, `A:redes.py:317`; con Poisson k existe pero no se usa); incrementos de cuantiles q̂_{i+1} = q̂_i + softplus(incremento) (el cuantil base z[1] es lineal, sin restricción) | `A:src/m1_demanda/perdidas.py:260` (`tasa_positiva`, `F.softplus`), `perdidas.py:238` (cuantiles monótonos), `A:redes.py:330-335` (forward); `arquitectura/red_gru.json`: `"salida": "softplus en μ, k e incrementos de cuantiles; base lineal"`. EPSILON_TASA = 1e-6 en `perdidas.py:31` |
| Softmax, sigmoide explícita, GELU, BatchNorm, LayerNorm | **No hay** | `grep` sin resultados en `redes.py`/`perdidas.py` |

### M2
| Dónde | Activación | Evidencia |
|---|---|---|
| CNN propia: `bloques` (4 finales) × Conv3×3 (sin sesgo) – BatchNorm2d – **ReLU** – MaxPool2×2; GAP; Dropout; Linear(·,5) | ReLU; salida lineal (logits) | `src/m2_conduccion/redes.py:113-120` |
| ResNet-18 de torchvision (BasicBlock): `nn.ReLU(inplace=True)` tras bn1 y dentro de cada bloque | ReLU | `torchvision/models/resnet.py` instalado (0.29.2): `self.relu = nn.ReLU(inplace=True)`; `redes.py:30-31` (bloques `conv1, bn1, relu, maxpool, layer1…layer4`) y `redes.py:136-160` |
| Cabeza del ajuste fino: GAP → Dropout → Linear(512,5); `fc` original = `Identity` | Ninguna (logits lineales) | `redes.py:145-146`; `duplicados.py:326` |
| Softmax | **Implícito** dentro de `nn.CrossEntropyLoss` (log-softmax); el modelo entrega logits y la predicción es `argmax` de logits | `src/m2_conduccion/entrenamiento.py:125-127`, `:162-164`; si la app aplica softmax aparte: [VERIFICAR 4] |
| Sigmoide / tanh / GELU | **No hay** | — |

### M3 (red de dos torres)
| Dónde | Activación | Evidencia |
|---|---|---|
| Cada torre: 1 bloque oculto Linear → **ReLU** → Dropout, luego Linear final **sin activación** (+ embedding de id sumado) | ReLU; salida lineal | `src/m3_recomendacion/red.py:96-104`; `configs/m3/base.yaml:75-78`; `results/data/m3/arquitectura/red.json` (usuario 5→64→32; destino 5→16→33; `activacion: relu` solo en la capa oculta) |
| Puntaje s_ui = ⟨u, v_i⟩ + b_i (logit) | Identidad; **sigmoide implícita** en la BCE | `red.py:154`; BCE: `red.py:79` usa `nn.functional.binary_cross_entropy_with_logits` (forma funcional de `BCEWithLogitsLoss`, misma operación estable) |
| Softmax | **No hay** | — |

## 2. Optimizadores finales (hiperparámetros efectivos)

| Red | Optimizador | lr | betas / eps | weight_decay | momentum / nesterov / dampening | Programador de lr | Evidencia |
|---|---|---|---|---|---|---|---|
| M1 `red_gru` | `torch.optim.Adam` (L2 **acoplado**: λθ se suma al gradiente; **no** AdamW) | 0,0029654701889911894 | defecto (0,9; 0,999) y 1e-8; `amsgrad=False` | 1,1057717370165352e-4 en todos los parámetros **excepto θ_ruta** (grupo aparte con 0) | — | ninguno | `A:configs/m1/red_secuencial.yaml:18-24`; `A:redes.py:468-482` |
| M1 `red_mlp` | `torch.optim.SGD` | 0,0072062126729021386 | — | 1,910302916543853e-6 (L2 acoplado, mismos grupos) | momentum **0,9** fijo en código (`MOMENTO_SGD`, `A:redes.py:68`); nesterov=False y dampening=0 por defecto | ninguno | `A:configs/m1/red_mlp.yaml:18-24`; `A:redes.py:482` |
| M2 `cnn_propia` | `torch.optim.AdamW` (decaimiento **desacoplado**) | 0,0013229011988546843 (un solo grupo) | defecto (0,9; 0,999) y 1e-8 | 1,7970251456573888e-4 (a todos los parámetros entrenables, incluidos BN y sesgos) | — | ninguno | `configs/m2/cnn_propia.yaml:86-95`; `entrenamiento.py:130-143` |
| M2 `ajuste_fino` | `torch.optim.AdamW` | base (todo descongelado: `conv1, bn1, layer1…4`): 0,00018896081802686018; **cabeza (Linear): lr × 4,60207454799237 = 0,000869611771209231** (dos grupos) | defecto (0,9; 0,999) y 1e-8 | 6,172344607295385e-5, igual en ambos grupos | — | ninguno | `configs/m2/ajuste_fino.yaml:85-96`; `entrenamiento.py:135-143` |
| M3 `red` | `torch.optim.Adam` (L2 **acoplado**, no AdamW) | 7,434215990914675e-4 | defecto (0,9; 0,999) y 1e-8; `amsgrad=False` | 3,59255347484978e-4 sobre **todos** los parámetros (MLP y embeddings) | — | ninguno | `configs/m3/base.yaml:86-92`; `src/m3_recomendacion/red.py:588-589` |

Notas:
- M1 y M3 usan **Adam + L2 acoplado** (no AdamW); M2 usa **AdamW**. El reporte debe distinguirlos (Anexo: «ecuaciones de actualización del optimizador utilizado»).
- Espacio de búsqueda del optimizador: M1 elige `adam|sgd` (`A:configs/m1/hpo.yaml:28`; lr adam [1e-4, 3e-3] log y sgd [1e-3, 1e-1] log, líneas 29-34; weight_decay [1e-6, 1e-2] log; dropout [0, 0,3]); la búsqueda eligió SGD para el MLP y Adam para el GRU. M2 elige `adamw|sgd` (`cnn_propia.yaml:53-56`, `ajuste_fino.yaml:52-55`) y eligió AdamW en las dos (SGD con `momento_sgd` 0,9 no entra en las finales). M3: Adam fijo, no se busca (lr [1e-4, 1e-2] log, weight_decay [1e-6, 1e-2] log; `configs/m3/hpo.yaml:36-38`).
- Ningún programador de lr (`scheduler`/`ReduceLROnPlateau`/coseno) en M1, M2 ni M3 (búsqueda sin resultados en `redes.py`, `entrenamiento.py`, `red.py`).
- Quedan por defecto de PyTorch: betas, eps y amsgrad (Adam y AdamW); nesterov y dampening (SGD de M1).
- Orden de pasos M1: `zero_grad → backward → clip_grad_norm_ → step` (`A:redes.py:498-501`).

## 3. Regularización

| Técnica | Quién la usa y valores finales | Evidencia |
|---|---|---|
| **Dropout** | M1 `red_mlp`: p = 0,18434517256137356 tras cada ReLU del codificador (2 capas) y en el decodificador (tras ReLU, antes de la Linear final). M1 `red_gru`: p = 0,2881838064083227 en el decodificador y **entre** las 2 capas del GRU (`nn.GRU(dropout=p)` solo si capas > 1; no sobre la última salida). M2 `cnn_propia`: p = 0,263948245779351 sobre el vector GAP antes de la Linear. M2 `ajuste_fino`: p = 0,23446688943904742, mismo lugar. M3: p = 0,25122337342804407 tras la ReLU de cada torre (una capa oculta por torre). | M1 `A:configs/m1/red_*.yaml:19`; `A:redes.py:229,258,271`; M2 `configs/m2/*.yaml` (bloque `hiperparametros`), `redes.py:119,145`; M3 `configs/m3/base.yaml:93`, `red.py:101` |
| **«Dropout de id»** (M3) | Cada índice de id (usuario y destino, por separado) se reemplaza por 0 («sin id») con probabilidad **0,2** solo al entrenar; fijo, no buscado | `configs/m3/base.yaml:81`; `red.py:195-196,490-491` |
| **Weight decay / L2** | M1 `red_gru`: Adam con L2 acoplado, 1,1058e-4, sin θ_ruta. M1 `red_mlp`: SGD con L2 acoplado, 1,9103e-6, sin θ_ruta. M2 `cnn_propia` 1,797e-4 y `ajuste_fino` 6,172e-5: **AdamW (desacoplado)**. M3: Adam con L2 acoplado, 3,5926e-4. Ninguna red tiene término L2 explícito en la pérdida. | tabla §2 |
| **Parada temprana** | **M1**: métrica = pérdida total de validación (NLL + pinball medio) en orígenes diarios hasta el último de validación; `paciencia` = 15; mejora estrictamente menor (sin `min_delta`); `max_epocas` = 200; **no restaura pesos**: `mejor_epoca` de cada semilla se usa para **reentrenar desde cero** un número fijo de épocas (`epocas: null` en `red_*.yaml:25`; `RedM1.ajustar` sin parada). **M2**: F1 macro de validación; `paciencia` = 5; mejora estricta (`>`); sin `min_delta`; `epocas_max` = 40 (CNN) y 15 (ajuste fino); **restaura los mejores pesos** (`restaurar_mejor=True`). **M3**: NDCG@5 de validación; `paciencia` = 10; mejora estricta; sin `min_delta`; `max_epocas` = 100; **restaura la mejor época**. | M1 `A:configs/m1/base.yaml:34-35`, `A:redes.py:649-670,679-690,571-581`; M2 `entrenamiento.py:220-236`, `semillas.py:210`, `configs/m2/*.yaml` (bloque `entrenamiento`); M3 `red.py:547-568`, `configs/m3/base.yaml:88-89` |
| **Batch normalization** | Solo M2: **CNN propia** (BatchNorm2d tras cada conv, 4 bloques; conv sin sesgo) y **ResNet-18** (BN propias de la arquitectura; con `descongelar: todo` entrenan en modo `train`; si hubiera capas congeladas quedarían en `eval`: `redes.py:154-160`). Su papel principal es estabilizar y normalizar las activaciones; el efecto regularizador es secundario. M1 y M3: no la usan. | `redes.py:114,154-160` |
| **Aumento de datos** | Solo M2 y solo en train (validación/prueba solo se normalizan). `cnn_propia` final: `aumento: ninguno`. `ajuste_fino` final: `fuerte` = volteo horizontal p = 0,5, recorte redimensionado con fracción de área ∈ [0,6; 1], rotación ±20°, brillo ±0,4, contraste ±0,4, relleno `reflection`. (`suave`, no elegido: 0,8; ±10°; ±0,2; ±0,2.) | `configs/m2/ajuste_fino.yaml:34-47,88-89`; `configs/m2/cnn_propia.yaml:34-47,89`; `aumentos.py:39-63,73-78`; solo train: `entrenamiento.py:189`, `evaluar` pasa `None` (`:159`) |
| **Recorte de gradiente** | Solo M1: `clip_grad_norm_(todos los parámetros, 1.0)` (norma 2 por defecto de PyTorch; umbral 1,0). M2 y M3: no. | `A:configs/m1/base.yaml:36`; `A:redes.py:500` |
| **Congelamiento de capas** | M2 `ajuste_fino`: espacio `descongelar ∈ {layer4, layer3+layer4, todo}`; **final = `todo`**, así que **no queda ninguna capa congelada** (la cabeza se entrena con lr ×4,6). | `redes.py:30-35,148-152`; `configs/m2/ajuste_fino.yaml:50,88` |
| **Suavizado de etiquetas, pesos por clase** | **No hay**: `nn.CrossEntropyLoss()` sin argumentos | `entrenamiento.py:125-127` |
| *No son redes (aparte)* | **MF-ALS (M3)**: L2 con λ = 0,002104317845122097 sobre ‖X‖² + ‖Y‖² de la pérdida ponderada; α = 1,484941433731389; 4 factores; 9 iteraciones (`configs/m3/base.yaml:57-61`; `referencias.py:156,169`). **Logística (M2)**: L2 de sklearn con **C\* = 1e-4** (`results/data/m2/referencia/busqueda.json:4`), solver lbfgs, `max_iter` 1000, sin pesos por clase, escalador estándar solo con train (`configs/m2/referencia.yaml:28-35`; `referencia.py:129`). Popularidad: sin parámetros entrenables. | |

## 4. Pérdida de cada red final

| Red | Pérdida | Clase/función |
|---|---|---|
| M1 `red_mlp` | NLL de **binomial negativa** (μ, k) + 1,0 × pinball medio de los 4 cuantiles (0,5; 0,75; 0,9; 0,95; en unidades de escala) | `A:redes.py:424-441` (`perdida_total`), `A:perdidas.py` (`nll_binomial_negativa`, `pinball_multiple`); propia, no de `torch.nn`; `A:red_mlp.yaml:15-16` |
| M1 `red_gru` | NLL de **Poisson** (completa) + 1,0 × pinball medio | `A:red_secuencial.yaml:15-16`; `A:perdidas.py:88` (`nll_poisson`) |
| M2 ambas | Entropía cruzada multiclase (5 clases) sobre logits | `nn.CrossEntropyLoss()` (`entrenamiento.py:125-127`) |
| M3 `red` | **BCE** con 2 negativos uniformes por positivo (la búsqueda eligió BCE; BPR disponible: `-logsigmoid(s⁺ − s⁻)`) | `red.py:70-79` (`binary_cross_entropy_with_logits`), `red.py:82-89`; `configs/m3/base.yaml:82,85` |

## 5. Cálculo del gradiente, AMP y acumulación

- **Autograd de PyTorch en las tres:** M1 `A:redes.py:499,501` (`perdida.backward()`, `optimizador.step()`); M2 `entrenamiento.py:195-198` (`escalador.scale(error).backward()`, `escalador.step(...)`); M3 `red.py:290-292` (`perdida.backward()`, `optimizador.step()`).
- **AMP:** solo M2 (`entrenamiento.amp: true` en ambas configs; `autocast` fp16 + `GradScaler` en CUDA; se ignora en CPU: `entrenamiento.py:58-60,192,196-198,213`; las pérdidas se calculan con `logits.float()`). M1 y M3: float32 sin AMP (sin `autocast`/`GradScaler` en `redes.py` de M1 ni `red.py` de M3).
- **Acumulación de gradientes:** ninguna en M1, M2 ni M3 (un `step` por minilote). Tamaños de lote: M1 64 (`A:base.yaml:32`); M2 32 en las dos finales (`hiperparametros.lote`); M3 256 positivos por minilote (`base.yaml:90`).
- Determinismo: M1 `hilos: 1`, CPU; M2 `cudnn.deterministic=True, benchmark=False` en CUDA (`busqueda.py:238`).

## 6. Tabla resumen: técnica → módulos/redes → hiperparámetros finales → archivo:línea

| Técnica | Quién la usa | Hiperparámetros finales | Archivo:línea |
|---|---|---|---|
| ReLU | M1 (codificador MLP, decodificador de ambas), M2 (CNN propia, ResNet-18), M3 (torres) | — | `A:redes.py:229,271`; `redes.py:115` (M2); `red.py:101` (M3) |
| Sigmoide y tanh (internas) | M1 `red_gru` | GRU 2 capas × 32 | `A:redes.py:256`, docstring `:240-249` |
| Softplus (salida) | M1 ambas (μ, k, incrementos de cuantiles) | ε = 1e-6 | `A:perdidas.py:238,260` |
| Softmax | M2 (implícita en `CrossEntropyLoss`) | — | `entrenamiento.py:125-127` |
| Sigmoide (implícita) | M3 (BCE con logits) | — | `red.py:79` |
| Identidad (salida lineal) | M1 base de cuantil, M2 logits, M3 logit s_ui | — | `A:redes.py:276`; `redes.py:120`; `red.py:154` |
| Adam (L2 acoplado) | M1 `red_gru`, M3 `red` | lr 2,965e-3 / 7,434e-4; wd 1,106e-4 / 3,593e-4; betas y eps por defecto | `A:redes.py:481`; `red.py:588` |
| SGD con momentum | M1 `red_mlp` | lr 7,206e-3; momentum 0,9; wd 1,910e-6 | `A:redes.py:482` |
| AdamW (desacoplado) | M2 ambas | lr 1,323e-3 / 1,890e-4 (cabeza ×4,602); wd 1,797e-4 / 6,172e-5 | `entrenamiento.py:143` |
| Dropout | M1 (0,184 / 0,288), M2 (0,264 / 0,234), M3 (0,251) | ver §3 | ver §3 |
| Dropout de id | M3 | 0,2 | `red.py:195`; `base.yaml:81` |
| Parada temprana | M1 (pérdida val, pac. 15, reentrena), M2 (F1 macro val, pac. 5, restaura), M3 (NDCG@5 val, pac. 10, restaura) | sin `min_delta` | ver §3 |
| BatchNorm | M2 (CNN propia, ResNet-18) | — | `redes.py:114` |
| Aumento de datos | M2 `ajuste_fino` (fuerte); CNN propia: ninguno | ver §3 | `aumentos.py:39-63` |
| Recorte de gradiente | M1 | norma 2, umbral 1,0 | `A:redes.py:500` |
| AMP | M2 | fp16 en CUDA | `entrenamiento.py:192,213` |
| Congelamiento | M2 `ajuste_fino` | final `todo` (nada congelado) | `redes.py:148-152` |
| L2 en pérdida | MF-ALS (M3, no es red), logística (M2, no es red) | λ = 2,104e-3; C = 1e-4 | `referencias.py:156`; `referencia.py:129` |

## 7. Alertas para el reporte (hechos medidos, no interpretaciones)

- M1 y M3 usan «weight decay» como **L2 acoplado en Adam/SGD**; M2 usa **AdamW desacoplado**. Una sola redacción genérica de «weight decay» sería incorrecta para al menos una de las dos formas.
- M1 `red_gru` usa sigmoide y tanh **solo dentro de `nn.GRU`** (no hay capas de activación visibles); la salida de M1 tiene softplus por tres vías (μ, k, incrementos de cuantiles); el cuantil base y la última Linear son lineales.
- M2: en el ajuste fino final no hay capas congeladas (`descongelar: todo`), aunque la búsqueda lo ofrecía; la CNN propia final no usa aumento (`aumento: ninguno`) pero sí dropout, BN y weight decay.
- M3: la red no usa BatchNorm ni aumento; su «regularización» incluye el dropout de id (0,2) y el L2 de Adam sobre embeddings.
- Los bloques `suave` y `fuerte` aparecen en `cnn_propia.yaml`, pero no afectan a la red final (elegido `ninguno`).

## 8. Lista de [VERIFICAR con su dueño]

1. **[VERIFICAR con Andrés]** Todo M1 sale de `origin/dev/andres` (`d4e4ab9`), aún sin PR a `main`; si las configs o `redes.py` cambian antes del PR, hay que repetir este inventario.
2. **[VERIFICAR con Andrés]** Que el momentum 0,9 de SGD es parte de la definición (`MOMENTO_SGD`), no un hiperparámetro buscado; y que la ausencia de LSTM en las finales es la intención (la ganadora de la familia secuencial es GRU).
3. **[VERIFICAR con Andrés]** La redacción de sigmoide/tanh del GRU como «internas de `nn.GRU`» (las ecuaciones de `A:redes.py:240-249` llevan `TODO(cita)` sin resolver) y la forma de la salida (μ, k, cuantiles) con softplus.
4. **[VERIFICAR con José]** Si la app/ONNX de M2 aplica softmax a los logits (el código de entrenamiento solo entrega logits; el exportador JO-7/JO-9 no está en `main`).
5. **[VERIFICAR con José]** Que el decaimiento de AdamW se aplique también a BatchNorm y sesgos (un solo `weight_decay` para todos los parámetros entrenables, sin exclusiones; `entrenamiento.py:132-145`), y que es deliberado.
6. **[VERIFICAR con José y Juan José]** La versión de torch con que corrieron M2 (cu132 según `docs/MEMORIA.md`) y M3: ninguno de sus JSON la registra; solo M1 la guarda (`2.15.0+cpu`). El `.venv` de esta sesión es `2.15.0+cpu`, así que no reproduce la corrida de M2 (GPU).
7. **[VERIFICAR con Juan José]** Que el reporte diga «Adam con L2 acoplado» (no AdamW) para M3, y que se acepte `binary_cross_entropy_with_logits` funcional como equivalente de `BCEWithLogitsLoss`.
8. **[VERIFICAR con Juan José]** Las referencias de BPR (Rendle et al., 2009) y ALS (Hu et al., 2008) siguen marcadas `[VERIFICAR en JJ-9]` en `red.py`/`referencias.py`; aquí no se afirman.
9. **[VERIFICAR con Andrés y José]** Que no se agregue un programador de lr ni acumulación de gradientes antes de la entrega (hoy no hay).
