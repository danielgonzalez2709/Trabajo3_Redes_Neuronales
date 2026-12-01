# JJ-8 F3/R1 — verificador-matematico (Opus), 2026-11-30

Objeto: `blog/secciones/02-fundamentos-comunes.md` (árbol de trabajo de `dev/juanjose`, sin commit; 316 líneas al empezar; durante la
verificación otro proceso lo editó a 315 líneas: E1 quedó corregido y la línea 312 cambió; los números de línea de este informe
siguen valiendo hasta la 310; solo cambió el párrafo final). `r1_verificar_tablas.py` se volvió a correr sobre la versión editada: TODO OK. Verificación
independiente y adversarial: derivación propia, comprobación numérica con autograd y `torch.optim` (torch 2.15.0+cpu del `.venv`,
Python 3.12.6), lectura del código fuente de `torch/optim/{sgd,adam,adamw}.py` y `torch/nn/utils/clip_grad.py` del `.venv`, y
contraste con el código y las configs reales (M1 en `origin/dev/andres` @ `d4e4ab9`; M2 y M3 en el árbol de trabajo).

Guiones y salidas (todo en esta carpeta, prefijo `r1_`):
- `r1_verificar_fundamentos.py` → `r1_verificar_fundamentos_salida.txt` (activaciones, retropropagación, ejemplo, optimizadores,
  regularización, parada temprana, aumento): **RESUMEN: TODO OK** (52 comprobaciones, incluidos 2 controles negativos que muestran
  que la prueba discrimina: ε dentro de la raíz y AdamW frente a Adam + L2 dan trayectorias distintas).
- `r1_verificar_tablas.py` → `r1_verificar_tablas_salida.txt` (cada número de las tablas frente a las configs; grupos de
  parámetros de M1 y M3; herencias de las configs de semillas de M2): **RESUMEN: TODO OK** (42 comprobaciones).

Fuentes primarias consultadas el 2026-11-30:
- PyTorch 2.15, `torch.optim.SGD`: https://docs.pytorch.org/docs/2.15/generated/torch.optim.SGD.html (g ← g + λθ; b₁ = g₁; b_t = μb_{t−1} + (1 − τ)g_t; θ ← θ − γg).
- PyTorch 2.15, `torch.optim.Adam`: https://docs.pytorch.org/docs/2.15/generated/torch.optim.Adam.html (g ← g + λθ si no es desacoplado; m̂, v̂; θ ← θ − γ m̂/(√v̂ + ε); betas (0,9; 0,999), eps 1e-8).
- PyTorch 2.15, `torch.optim.AdamW`: https://docs.pytorch.org/docs/2.15/generated/torch.optim.AdamW.html (θ_t ← θ_{t−1} − γλθ_{t−1} antes del paso; ε fuera de la raíz; weight_decay por defecto 0,01).
- PyTorch 2.15, `torch.nn.utils.clip_grad_norm_`: https://docs.pytorch.org/docs/2.15/generated/torch.nn.utils.clip_grad_norm_.html (norma de todos los gradientes como un solo vector; devuelve la norma total). La documentación NO menciona el 1e-6; el código sí (`clip_grad.py:164`, `clip_coef = max_norm / (total_norm + 1e-6)`, recortado a 1).
- Loshchilov y Hutter, «Decoupled Weight Decay Regularization», ICLR 2019: https://arxiv.org/abs/1711.05101 y https://arxiv.org/html/1711.05101 (equivalencia de L2 y weight decay en SGD estándar con reescalado por la tasa de aprendizaje; no en Adam; «weights … with large typical gradient magnitude … are regularized by a smaller relative amount than other weights»).
- Kingma y Ba, «Adam: A Method for Stochastic Optimization», ICLR 2015: https://arxiv.org/abs/1412.6980 (v9).
- Código fuente local (manda sobre la documentación): `.venv/Lib/site-packages/torch/optim/sgd.py:343-379` (`_single_tensor_sgd`: L2 sumado, `buf = grad.clone()` en el primer paso, `buf.mul_(momentum).add_(grad, alpha=1 - dampening)`), `adam.py:417-429` (desacoplado: `param.mul_(1 - lr * weight_decay)`; acoplado: `grad = grad.add(param, alpha=weight_decay)`), `adam.py:529-545` (`denom = sqrt(v)/sqrt(bc2) + eps`, paso `−lr/bc1`), `adamw.py:20-57` (`AdamW(Adam)` con `decoupled_weight_decay=True`).

## Veredicto global: **APROBADO CON CAMBIOS**

Todas las ecuaciones de la sección son correctas y coinciden con PyTorch 2.15.0 (error 0,0 en 5 pasos de SGD, Adam y AdamW, rutas
`foreach` True y False). El ejemplo numérico es exacto (aritmética racional). Los 13 números de las tablas coinciden con las configs.
No hay errores bloqueantes. Hay **4 errores menores** de redacción frente al código (E1–E4) y **6 precisiones** recomendadas (P1–P6).

## Tabla de afirmaciones verificadas

Notación: `F:` = salida de `r1_verificar_fundamentos_salida.txt`; `T:` = salida de `r1_verificar_tablas_salida.txt`; `A:` = `origin/dev/andres` @ `d4e4ab9`.

| Línea del blog | Afirmación | Resultado | Evidencia |
|---|---|---|---|
| 6 | Redes finales: MLP y GRU (M1), CNN propia y ResNet-18 (M2), dos torres (M3) | correcta | `A:configs/m1/experimento.yaml:14`; `A:configs/m1/red_secuencial.yaml:8-10` (GRU, 2 capas); `configs/m2/semillas_*.yaml:12`; T: «Redes finales» |
| 15-25 | Neurona z = wᵀx + b, a = φ(z); capa densa z = W a + b, a⁽⁰⁾ = x | correcta | definición estándar; usada tal cual en la red de prueba de F: §2 |
| 27-29 | Red = composición; sin no linealidad se reduce a una afín | correcta | composición de afines es afín: W₂(W₁a + b₁) + b₂ = (W₂W₁)a + (W₂b₁ + b₂) |
| 30-31 | «Las capas convolucionales y recurrentes de M1 y M2» | menor (P1) | M1 no tiene convoluciones ni M2 recurrentes: `A:redes.py:223-263`; `src/m2_conduccion/redes.py:103-170` |
| 38-39 | ReLU′ = 0 (z<0), 1 (z>0); en 0 PyTorch da 0 | correcta | F: §1, `torch.relu` y `nn.ReLU` dan 0,0 en z = 0 |
| 40 | ReLU en «las capas ocultas de las tres redes» | menor (P2) | la GRU de M1 no usa ReLU en sus capas ocultas recurrentes (`A:redes.py:256-258`); ReLU solo en su decodificador; la frase siguiente lo matiza |
| 42 | σ = 1/(1+e^−z), σ′ = σ(1−σ) | correcta | F: §1, error 0 |
| 43 | σ en las compuertas r y z de la GRU | correcta | `A:redes.py:240-244` (docstring con la convención de `nn.GRU`); `A:results/data/m1/arquitectura/red_gru.json` |
| 44-45 | BCE sobre logits; ∂/∂s = σ(s) − y | correcta | a mano: ∂/∂s[−y ln σ − (1−y) ln(1−σ)] = −y(1−σ) + (1−y)σ = σ − y; F: §1 (error < 1e-15); M3 usa `binary_cross_entropy_with_logits` (`src/m3_recomendacion/red.py:79`) |
| 47-48 | tanh y tanh′ = 1 − tanh²; solo en el candidato de la GRU | correcta | F: §1; `A:redes.py:243` |
| 51 | softplus = ln(1+e^z), softplus′ = σ | correcta | d/dz ln(1+e^z) = e^z/(1+e^z) = σ(z); F: §1 (error 1,1e-16) |
| 52-54, 85 | Softplus en media, dispersión e incrementos; cuantil base lineal | correcta con matiz (E4) | `A:src/m1_demanda/perdidas.py:238` (incrementos), `:260` (μ = e·softplus(z) + 1e-6), `A:redes.py:317,335`; la dispersión k solo entra en la pérdida de la binomial negativa (`A:redes.py:437-440`) y la GRU final es Poisson (`A:configs/m1/red_secuencial.yaml:16`) |
| 56-61 | Jacobiano de softmax p_i(δ_ij − p_j) | correcta | ∂p_i/∂z_j = p_iδ_ij − p_ip_j; F: §1 (autograd, error 0) |
| 63-68 | CE + softmax: ∇_z L = p − y | correcta | ∂/∂z_j(−Σ y_i ln p_i) = −Σ y_i(δ_ij − p_j) = p_j − y_j (pues Σ y_i = 1); F: §1 ((p − y)/B con la media de `CrossEntropyLoss`) |
| 63, 86 | Softmax en M2 solo «implícita» | incompleta (E3) | implícita al entrenar (`src/m2_conduccion/entrenamiento.py:125-127`), pero **explícita** al evaluar en prueba (`src/m2_conduccion/semillas.py:125-137`, `torch.softmax` para las probabilidades guardadas) y en la app (`app/lib/clasificar.ts:21`, `app/lib/onnx.ts:67`) |
| 70 | Predicción = argmax de logits | correcta | softmax es monótona; `entrenamiento.py:164`; `semillas.py` toma argmax de p (mismo índice) |
| 73-74, 87 | Identidad: final de las torres de M3, logits de M2, última capa del decodificador de M1, base del cuantil | correcta | `red.py:96-104,154`; `src/m2_conduccion/redes.py:63,120,146`; `A:redes.py:272,276,334` |
| 82 | ReLU: codificador MLP y decodificador de ambas (M1); CNN y ResNet-18 (M2); oculta de cada torre (M3) | correcta | `A:redes.py:229,271`; `src/m2_conduccion/redes.py:115`; ResNet-18 de torchvision (`nn.ReLU(inplace=True)`); `red.py:101`; T: capas M3 = Linear, ReLU, Dropout, Linear |
| 101-108 | δ⁽ᴸ⁾ = ∇_a L ⊙ φ′(z⁽ᴸ⁾); δ⁽ˡ⁾ = (W⁽ˡ⁺¹⁾ᵀ δ⁽ˡ⁺¹⁾) ⊙ φ′(z⁽ˡ⁾); ∂L/∂W = δ a⁽ˡ⁻¹⁾ᵀ; ∂L/∂b = δ | correcta | regla de la cadena; F: §2, red densa 6-8-7-4 con ReLU y B = 5: error 2,2e-16 (softmax + CE) y 2,8e-14 (lineal + MSE) frente a `backward()` |
| 110-111 | Con softmax + CE o σ + BCE, el error de la última capa es p − y o σ(s) − y «sin multiplicar por la derivada de la activación» | correcta | la forma con ⊙φ′ solo vale para activaciones elemento a elemento; con softmax el Jacobiano no es diagonal y Jᵀ(−y/p) = p − y; F: §2 usa δ⁽ᴸ⁾ = p − y y coincide |
| 112-113 | Minilote: L = (1/B)Σℓ_n; gradiente = promedio | correcta | linealidad del gradiente; F: §2 divide por B y coincide |
| 116-139 | Ejemplo: ŷ 3,5; L 12,25; −14; −7; w 2,2; b 0,85; ŷ 5,25; L 3,0625 | correcta | F: §3 en fracciones exactas: ŷ = 7/2, L = 49/4, ∂L/∂w = −14, ∂L/∂b = −7, w₁ = 11/5, b₁ = 17/20, ŷ₁ = 21/4, L₁ = 49/16; el fragmento del blog da −14,0 y −7,0. Guion del redactor (`ejemplo_backprop.py`) leído: correcto (compara float32 con float64 y tolerancia 1e-12; pasa porque 2,2·2 + 0,85 − 7 redondea a −1,75 exacto en float32) |
| 142-144 | `backward()` acumula en `.grad`; `zero_grad()`; `step()` | correcta | M1 `A:redes.py:498-501`; M2 `entrenamiento.py:195-198`; M3 `red.py:290-292` |
| 145-147 | AMP solo en M2 (escala la pérdida, desescala antes del paso); M1 y M3 en precisión simple | correcta (P5) | `entrenamiento.py:58-60,192-198,213`; `configs/m2/*.yaml` `amp: true`; M2 corrió en CUDA (`results/data/m2/summary.json`); sin `autocast` ni `GradScaler` en `A:redes.py` ni en `red.py` |
| 153 | Sin programador de lr en ninguna red | correcta | búsqueda de `scheduler` y `lr_scheduler` en `A:src/m1_demanda/` (redes, experimento, hpo, perdidas), `src/m2_conduccion/`, `src/m3_recomendacion/`: sin resultados |
| 155-166 | SGD: g = ∇L + λθ; v = μv + g; θ ← θ − ηv; v₁ = g₁ ⇔ v₀ = 0 | correcta | `sgd.py:346-379`; doc 2.15; F: §4 error 0,0 en 5 pasos; búfer tras el paso 1 = g₁ |
| 168-182 | Adam + L2: g = ∇L + λθ; m, v; m̂, v̂; θ ← θ − η m̂/(√v̂ + ε) | correcta | `adam.py:417-429,529-545`; doc 2.15; F: §4 error 0,0; control: con ε dentro de la raíz difiere (2,3e-3 con ε = 0,5) |
| 181-182 | β₁, β₂, ε por defecto «en las tres redes que lo usan» | **incorrecta (E1)** | Adam (L2) lo usan **dos** redes (M1 `red_gru` y M3); con AdamW son **cuatro**. Los valores por defecto sí: F: §4 (firmas); `A:redes.py:481`, `entrenamiento.py:143`, `red.py:588` no pasan betas ni eps |
| 184-195 | AdamW: θ′ = θ(1 − ηλ); g = ∇L(θ_{t−1}); θ ← θ′ − η m̂/(√v̂ + ε) | correcta | `adam.py:419-420` (`param.mul_(1 - lr * weight_decay)` antes de los momentos; el gradiente se calculó en θ_{t−1}); doc 2.15; F: §4 error 0,0 |
| 195-197 | En Adam + L2 los parámetros con gradientes grandes se regularizan menos | correcta | Loshchilov y Hutter (2019), §2; F: §4c: en 50 pasos, el encogimiento debido a λ es 4,6e-2 con ‖g‖ ~ 1e-3 y 6,1e-5 con ‖g‖ ~ 10 (Adam), y 4,98e-4 en ambos casos (AdamW) |
| 197 | En AdamW el encogimiento es «el mismo factor (1 − ηλ) para todos los pesos» | **incorrecta en este proyecto (E2)** | `entrenamiento.py:135-143`: el ajuste fino de M2 tiene dos grupos con η distinto y el mismo λ; F: §4b: la cabeza se encoge 4,6021 veces más por paso que el cuerpo (5,37e-8 frente a 1,17e-8) |
| 197-198 | SGD sin momento: L2 ≡ decaimiento, θ_t = (1 − ηλ)θ − η∇L | correcta | θ − η(∇L + λθ) = (1 − ηλ)θ − η∇L; F: §4d (error < 1e-15); Loshchilov y Hutter (equivalencia en SGD con reescalado por η) |
| 198-199 | Con momento, λθ se acumula en v_t sin escala por parámetro | correcta | `sgd.py:355-369` (el búfer suma g, que ya incluye λθ; no hay división) |
| 201-202 | M1 y M3 Adam + L2; M2 AdamW | correcta (el MLP de M1 es SGD, y así lo dice la tabla) | `A:redes.py:477-482`; `entrenamiento.py:142-143`; `red.py:588-589`; T |
| 211-215 | Tabla fc-optimizadores: η, λ, μ y factor de la cabeza | correcta (13 de 13) | T: cada valor de la config, redondeado a 4 cifras, aparece literal en el blog; lr de la cabeza = 0,00018896… × 4,60207… = 8,696e-4; momento 0,9 en `A:redes.py:68,482` |
| 211-212 | M1 excluye θ_r del weight decay (grupo con 0) | correcta | `A:redes.py:468-474`; T |
| 213 | CNN propia: un solo grupo; el decaimiento alcanza BN y sesgos | correcta | `entrenamiento.py:134,141,143`; la conv no tiene sesgo (`redes.py:113`, `bias=False`); sí BN (γ, β) y la lineal |
| 214 | Ajuste fino: λ en ambos grupos; cabeza = 4,602 × lr; todo descongelado | correcta | `entrenamiento.py:135-143`; `configs/m2/ajuste_fino.yaml:88,92`; F: §4b (mismo λ en los dos `param_groups`) |
| 215 | M3: λ sobre todos los parámetros (densas y embeddings) | correcta | `red.py:588-589` (`Adam(self.red.parameters(), …)`); T: `named_parameters()` incluye `torre_*.embedding.weight` y `torre_*.mlp.*`; un solo grupo |
| 229 | L̃ = L + (λ/2)‖θ‖², ∇ = ∇L + λθ | correcta | F: §5; coincide con el `weight_decay` de PyTorch (g + λθ). Ver P4 sobre la convención de la MF |
| 232-233 | L2 en M1 (GRU con Adam, MLP con SGD) y M3; θ_r fuera | correcta | ver filas 211-215 |
| 235-236 | AdamW en las dos de M2 | correcta | `configs/m2/cnn_propia.yaml` y `configs/m2/ajuste_fino.yaml`: `optimizador: adamw` |
| 241-246 | Dropout invertido; identidad en evaluación; con p = 0,25 los no apagados valen 1,333 | correcta | F: §5: valores {0; 1,333333}, fracción apagada 0,2508, media 0,999; en `eval()` idéntico |
| 247-248 | M1: tras la ReLU del codificador MLP, en el decodificador de ambas y entre las 2 capas de la GRU; M2 sobre el GAP; M3 tras la ReLU de cada torre | correcta | `A:redes.py:229,257-258,271,276` (`nn.GRU(dropout=p)` solo si capas > 1); `src/m2_conduccion/redes.py:63,119,145`; `red.py:101` |
| 251-253 | Dropout de id con probabilidad 0,2 (usuario o destino → índice 0) | correcta | `configs/m3/base.yaml:81`; `red.py:195-201,490-491`; `padding_idx=0` (`red.py:113,131`) |
| 255-257 | e* = argmax/argmin; parada tras P épocas seguidas sin mejora estricta | correcta | F: §5b: las reglas de M1 (`A:redes.py:649-669`) y de M2/M3 (`entrenamiento.py:227-233`, `red.py:560-566`) dan e* = 5 y parada en la época 8 = e* + P con P = 3; un empate no mejora |
| 259 | M1: pérdida total de validación, P = 15, máx. 200; no restaura: reentrena desde cero e* épocas | correcta (P6) | `A:configs/m1/base.yaml:34-35`; `A:redes.py:679-688,695`; `A:src/m1_demanda/experimento.py:598-604` (`epocas = … or curva["mejor_epoca"]`; `fabrica_red(cfg_red, particion.fin_entrenamiento, epocas, semilla)`: red nueva con datos hasta `fin_entrenamiento`) |
| 260 | M2: F1 macro, P = 5, máx. 40 / 15; restaura | correcta | `configs/m2/cnn_propia.yaml:62-63`, `ajuste_fino.yaml:63-64`; las configs de semillas no los pisan (T); `semillas.py:210` (`restaurar_mejor=True`); `entrenamiento.py:235-236` |
| 261 | M3: NDCG@5, P = 10, máx. 100; restaura | correcta | `configs/m3/base.yaml:88-89`; `red.py:560-568` |
| 263 | Sin mejora mínima | correcta | comparaciones `<` y `>` estrictas, sin `min_delta`, en las tres |
| 265-272 | BN: x̂ = (x − μ_B)/√(σ_B² + ε), y = γx̂ + β | correcta | F: §5 (`BatchNorm2d`, error < 1e-12; σ_B² sesgada; ε = 1e-5) |
| 274 | En evaluación, estadísticas móviles | correcta | F: §5 (r ← 0,9r + 0,1·estadístico; la varianza móvil usa la insesgada; `eval()` las usa) |
| 274-275 | Solo M2: CNN propia tras cada convolución; ResNet-18 la trae | correcta | `src/m2_conduccion/redes.py:113-116`; M1 y M3 sin BN (búsqueda; T: M3) |
| 278-281 | Aumento: solo en train; volteo 0,5; área [0,6; 1]; ±20°; brillo y contraste «±0,4»; reflexión; CNN propia sin aumento | correcta con matiz (P3) | `configs/m2/ajuste_fino.yaml:35,42-47,89`; `cnn_propia.yaml:89`; `aumentos.py:39-63`; `entrenamiento.py:159,189`; F: §6 (200 000 muestras de `parametros_afines`: área [0,6000; 1,0000], volteo 0,4994, ángulo [−20,00; 20,00]°; brillo y contraste son **factores** en [0,6; 1,4]) |
| 279 | Pérdida esperada E_T ℓ(f(T(x)), y) | correcta | con T muestreada en cada paso, el gradiente del minilote es un estimador insesgado de ∇E_T ℓ promediado sobre los datos |
| 283-289 | Recorte g · min(1, c/‖g‖₂); solo M1, c = 1,0, norma 2 sobre todos los parámetros, entre `backward` y `step` | correcta (P5) | `A:redes.py:496-501`; `A:configs/m1/base.yaml:36` (heredado por las dos finales, T); PyTorch usa c/(‖g‖ + 1e-6) (`clip_grad.py:164-168`): F: §5, diferencia ≤ 5,1e-7 y norma tras recortar 0,99999935: irrelevante |
| 297-305 | Tabla fc-regularizacion (λ, p, P, máx., aumento, c, λ de la MF, C de la logística) | correcta | T: los 5 p de dropout, los λ y los valores de parada; `configs/m3/base.yaml:59` (λ de la MF 0,002104…); `results/data/m2/referencia/busqueda.json:4` (`c_elegido` 0,0001) |
| 309-310 | C de la logística = inverso de la fuerza de L2 | correcta | `src/m2_conduccion/referencia.py:8,125-129` (sklearn `LogisticRegression(C=…)`, lbfgs, l2; sklearn 1.9.1 instalado) |

## Omisiones (punto 6 del prompt)

Búsqueda en el código de las redes finales de `nn.`, `F.`, `torch.optim`, `clip_grad`, `Dropout`, `BatchNorm`, `LayerNorm`,
`weight_decay`, `autocast`, `GradScaler`, `scheduler`, `label_smoothing` y transformaciones (`A:src/m1_demanda/redes.py`,
`A:src/m1_demanda/perdidas.py`, `src/m2_conduccion/*.py`, `src/m3_recomendacion/red.py`). **No falta ninguna activación,
optimizador ni técnica de regularización.** Lo que el código usa y la sección no nombra no es de su alcance: inicialización de
embeddings en cero con `padding_idx=0` (M3, `red.py:113-115,131-133`), lote de una imagen omitido por BN (M2,
`entrenamiento.py:187-188`), pesos preentrenados de ImageNet (M2, se trata en su sección), piso `EPSILON_TASA` = 1e-6 de la
tasa (M1, `A:perdidas.py:31`), muestreo de negativos (M3). La única omisión real es la softmax explícita de M2 (E3).

## Errores

Ninguno bloqueante. Las sustituciones se dan sobre fragmentos literales del blog que no contienen LaTeX (para que se puedan
buscar tal cual); donde el texto nuevo lleva una letra griega, escríbase en LaTeX como el resto de la sección.

### E1 (menor) — «en las tres redes que lo usan» (línea 182)

Adam con L2 lo usan **dos** redes finales (M1 `red_gru`: `A:redes.py:481`; M3: `red.py:588`). Si se cuenta también AdamW (que
hereda de Adam los mismos valores por defecto, `adamw.py:20-48`), son **cuatro** (más las dos de M2: `entrenamiento.py:143`).
Ninguna lectura da tres.
- Texto actual: «en las tres redes que lo usan.»
- Propuesto: «en las cuatro redes que usan Adam o AdamW (M1 `red_gru`, las dos de M2 y M3).»
- Origen: redactor-tecnico (Sonnet, F2). El inventario F1 y el prompt del orquestador no dan ese número.
- Estado: **ya corregido en el árbol de trabajo durante esta verificación** (la línea 182 dice ahora «en las cuatro redes que usan Adam o AdamW.», igual que la propuesta; no lo cambié yo). Se mantiene como candidato porque la versión entregada por el redactor lo tenía.
- **CANDIDATO A HALLAZGO** — categoría Código (afirmación sobre qué hace el código), menor. Evidencia: `r1_verificar_tablas_salida.txt`
  («M1: GRU con adam, MLP con sgd»; «M2: adamw en las dos»; «M3: Adam(self.red.parameters(), ...)»); `A:configs/m1/red_secuencial.yaml:23`,
  `A:configs/m1/red_mlp.yaml:23`, `configs/m2/cnn_propia.yaml:90`, `configs/m2/ajuste_fino.yaml:90`, `src/m3_recomendacion/red.py:588`.

### E2 (menor) — «En AdamW el encogimiento es el mismo factor (1 − ηλ) para todos los pesos» (línea 197)

Es cierto solo para los pesos que comparten η y λ. En el ajuste fino de M2 hay dos grupos con el mismo λ y η distinto
(`src/m2_conduccion/entrenamiento.py:135-143`): la cabeza usa η × 4,602, así que su factor por paso es 1 − 4,602·ηλ. Medido con
`torch.optim.AdamW` y los valores reales: la cabeza se encoge 5,37e-8 por paso y el cuerpo 1,17e-8 (razón 4,6021;
`r1_verificar_fundamentos_salida.txt`, §4b). La idea que el párrafo quiere transmitir (no depende del tamaño del gradiente) sí es
correcta (§4c).
- Texto actual (fragmento sin LaTeX): «para todos los pesos. En SGD sin momento ambas formas»
- Propuesto: «para todos los pesos que comparten la tasa de aprendizaje, sin importar el tamaño de su gradiente (en el ajuste fino
  de M2 la cabeza, con una η 4,602 veces mayor, se encoge 4,602 veces más por paso). En SGD sin momento ambas formas»
- Origen: redactor-tecnico (Sonnet, F2); el prompt del orquestador no lo dice (pide explicar que en Adam + L2 «el término λθ queda
  dividido por √v̂»).
- **CANDIDATO A HALLAZGO** — categoría Conceptos (generalización falsa en el contexto del proyecto), menor. Evidencia lista:
  `r1_verificar_fundamentos.py` §4b y su salida.

### E3 (menor) — Softmax de M2 «implícita» (líneas 63-64 y 86; resuelve el `revisar: José` de la línea 71)

Al entrenar es implícita (`nn.CrossEntropyLoss` sobre logits, `entrenamiento.py:125-127`), pero el código de las redes finales
también la aplica **explícitamente**: `src/m2_conduccion/semillas.py:125-137` (`predecir`: `torch.softmax(logits.float(), dim=1)`,
probabilidades de prueba que se guardan) y la app (`app/lib/clasificar.ts:21`, `app/lib/onnx.ts:67`, `probabilidades: softmax(logits)`).
- Texto actual (línea 63): «M2 la usa de forma implícita: la red entrega logits»
- Propuesto: «M2 la usa de forma implícita al entrenar: la red entrega logits»
- Añadir al final del párrafo de la línea 70: «Al evaluar en prueba y en la aplicación sí se aplica de forma explícita, para reportar
  probabilidades; el índice del máximo no cambia.»
- Tabla, línea 86, texto actual: «M2: implícita en la entropía cruzada sobre logits»; propuesto: «M2: implícita en la entropía
  cruzada al entrenar; explícita en las probabilidades de prueba y de la app».
- El comentario `<!-- revisar: José … -->` de la línea 71 queda contestado con esta evidencia (que José lo confirme).
- Origen: el resumen del prompt del orquestador («softmax implícita en la entropía cruzada de M2») y el inventario F1 del
  analista-experimentos (Sonnet), que no revisó `semillas.py` y dejó la app como `[VERIFICAR 4]`; el redactor lo reprodujo.
- **CANDIDATO A HALLAZGO** — categoría Código (omisión), menor; origen en el prompt del orquestador y en el analista.

### E4 (menor) — Softplus para «la dispersión» en las dos redes de M1 (líneas 52-53 y 85)

μ, los incrementos de cuantiles y k = softplus(θ_r) + 1e-6 se calculan en las dos redes (`A:redes.py:335`), pero k solo entra en la
pérdida de la binomial negativa (`A:redes.py:437-440`), que es la del MLP (`A:configs/m1/red_mlp.yaml:16`). La GRU final es Poisson
(`A:configs/m1/red_secuencial.yaml:16`): ahí k no interviene (su θ_r ni siquiera recibe gradiente).
- Texto actual (línea 52): «porque la media y la dispersión de la distribución de conteos deben ser positivas»
- Propuesto: «porque la media y, en la binomial negativa del MLP, la dispersión de la distribución de conteos deben ser positivas»
- Tabla, línea 85, texto actual: «M1: media, dispersión e incrementos de cuantiles (el cuantil base es lineal)»; propuesto: «M1: media
  e incrementos de cuantiles en las dos redes y dispersión en el MLP (binomial negativa); el cuantil base es lineal».
- Origen: el resumen del prompt del orquestador («media, dispersión e incrementos de cuantiles») y la cadena genérica de
  `A:results/data/m1/arquitectura/red_gru.json` («softplus en μ, k e incrementos de cuantiles»); el inventario F1 sí tenía el
  matiz («con Poisson k existe pero no se usa») y el redactor (Sonnet) lo perdió.
- **CANDIDATO A HALLAZGO** — categoría Código, menor (redactor-tecnico, con origen parcial en el prompt del orquestador).

## Precisiones recomendadas (no son errores; mejoran la exactitud frente al código)

- **P1 (línea 30-31).** «Las capas convolucionales y recurrentes de M1 y M2 siguen» → «Las capas recurrentes de M1 y las
  convolucionales de M2 siguen» (M1 no tiene convoluciones ni M2 recurrentes).
- **P2 (línea 40).** «Es la activación de las capas ocultas de las tres redes:» → «Es la activación de las capas ocultas no
  recurrentes de los tres módulos:» (hay cinco redes finales y la GRU usa σ y tanh en sus capas recurrentes).
  El mismo uso de «las tres redes» para decir «los tres módulos» aparece en las líneas 3 («comparten las tres redes finales del
  proyecto», contradicho por la línea 6, que enumera cinco), 145 («Las tres redes del proyecto usan este mecanismo») y 312 («Lo que
  no es común a las tres redes»): cambiar «las tres redes» por «los tres módulos» (o «las cinco redes finales») en las cuatro.
- **P3 (líneas 281 y 303).** El brillo y el contraste no se desplazan ±0,4: se multiplican por factores b, c ~ U(0,6; 1,4), y el
  contraste actúa alrededor de la media de cada imagen: x′ = clip(c·(b·x − m) + m, 0, 1) (`aumentos.py:11-12,50-63`; F: §6).
  Propuesto en la línea 281: «y factores de brillo y de contraste muestreados en [0,6; 1,4] (el contraste, alrededor de la media de
  cada imagen)»; en la tabla: «brillo y contraste: factores en [0,6; 1,4]».
- **P4 (líneas 229 y 305).** La fórmula del blog usa (λ/2)‖θ‖²; la MF de M3 usa λ(Σ‖x_u‖² + Σ‖y_i‖²) **sin** el ½
  (`src/m3_recomendacion/referencias.py:151-156`) y sklearn minimiza ½‖w‖² + C·Σℓ. El λ = 2,104e-3 de la tabla es el del código de
  la MF; conviene decir «(convención de cada implementación: en la MF, λ multiplica ‖X‖² + ‖Y‖² sin el ½)» para que nadie lo
  compare con los λ de las redes.
- **P5 (líneas 145-147 y 289).** AMP: `GradScaler` además omite el paso si el gradiente escalado tiene inf o NaN y ajusta el factor
  de escala (`torch/amp/grad_scaler.py`, `step` → `unscale_` → `_maybe_opt_step`). Recorte: PyTorch usa c/(‖g‖₂ + 10⁻⁶)
  (`clip_grad.py:164-168`; diferencia ≤ 5,1e-7 en F: §5); basta una nota al pie si se quiere la fórmula exacta.
- **P6 (línea 259).** «No restaura pesos: reentrena desde cero durante e* épocas.» → «No restaura pesos: entrena una red nueva desde
  cero durante e* épocas, ya con los datos hasta el fin del entrenamiento (e* sale de una curva con datos hasta el fin de la
  búsqueda).» (`A:src/m1_demanda/experimento.py:5-6,598-604`).
- **P7 (línea 302).** «sin hiperparámetros propios de entrenamiento» → «ε = 10⁻⁵ y momento 0,1 de las estadísticas móviles (valores
  por defecto de PyTorch); estadísticas móviles en evaluación» (F: §5; `src/m2_conduccion/redes.py:114` usa `nn.BatchNorm2d(ancho)` sin argumentos).
- **P8 (opcional, líneas 155 y 184).** Las ecuaciones son las de PyTorch, no las de los artículos citados: Sutskever et al. (2013)
  ponen η dentro de la velocidad (v ← μv − η∇L; θ ← θ + v), equivalente a la de PyTorch con η constante (aquí lo es, sin
  programador); y en el AdamW de Loshchilov y Hutter el λ no se multiplica por la tasa α (θ ← θ − η_t(α·m̂/(√v̂ + ε) + λθ)),
  mientras PyTorch usa θ(1 − γλ). Los λ de la tabla son, por tanto, los de la convención de PyTorch. La documentación de
  `torch.optim.SGD` 2.15 advierte la primera diferencia.

## Comentarios `revisar` de la sección

- Línea 71 (José, softmax en la app): contestado por E3 — la app aplica softmax a los logits (`app/lib/onnx.ts:67`) y también
  `semillas.predecir` (`semillas.py:136`). Falta que José lo confirme para el ONNX de JO-9 (no está en este árbol).
- Línea 219 (Juan José, M3 «Adam con L2 acoplado»): confirmado. `torch.optim.Adam(self.red.parameters(), lr=…, weight_decay=…)`
  (`red.py:588-589`) con `decoupled_weight_decay=False` por defecto (firma en F: §4) → L2 acoplado, rama `grad.add(param, alpha=weight_decay)` de `adam.py:429`.
- Líneas 8, 49, 217, 307 (Andrés): todos los valores de M1 coinciden con `origin/dev/andres` @ `d4e4ab9` (T); si AN-4/AN-5
  cambian antes del PR, repetir `r1_verificar_tablas.py` (lee la rama con `git show`).
- Línea 218 (José, AdamW sobre BN y sesgos): el código lo hace así (un solo grupo, `entrenamiento.py:134-143`); que sea deliberado
  lo decide José.

## Coherencia blog ↔ Spec ↔ código

- Spec de Andrés R8/B8 (`docs/spec/partes/andres.md:134-135`): Adam o SGD con momento 0,9; weight decay fuera de θ_ruta → coincide
  con el blog y con `A:redes.py:468-482`.
- Spec de José (`docs/spec/partes/jose.md:164-171`, D10 en la línea 181): AdamW o SGD; lr de la cabeza = factor × lr; paciencia 5;
  épocas máximas 40 (CNN, tras D10) y 15 → coincide con el blog y las configs.
- Spec de Juan José D19 (`docs/spec/partes/juanjose.md:158`): Adam, weight decay (L2), dropout, parada por NDCG@5 → coincide.

## Lista de cambios (resumen para el orquestador)

1. E1, línea 182: «en las tres redes que lo usan.» → «en las cuatro redes que usan Adam o AdamW (M1 `red_gru`, las dos de M2 y M3).» (ya aplicado en el árbol de trabajo).
2. E2, línea 197: «para todos los pesos. En SGD sin momento ambas formas» → «para todos los pesos que comparten la tasa de
   aprendizaje, sin importar el tamaño de su gradiente (en el ajuste fino de M2 la cabeza, con una η 4,602 veces mayor, se encoge
   4,602 veces más por paso). En SGD sin momento ambas formas».
3. E3, línea 63: «M2 la usa de forma implícita:» → «M2 la usa de forma implícita al entrenar:»; añadir tras la línea 70 la frase
   sobre la softmax explícita en prueba y en la app; tabla, línea 86: «M2: implícita en la entropía cruzada al entrenar; explícita
   en las probabilidades de prueba y de la app».
4. E4, línea 52: «porque la media y la dispersión» → «porque la media y, en la binomial negativa del MLP, la dispersión»; tabla,
   línea 85: «M1: media e incrementos de cuantiles en las dos redes y dispersión en el MLP (binomial negativa); el cuantil base es lineal».
5. Opcionales P1–P8 (arriba).

Candidatos a la cacería: E1 (Código, menor, redactor-tecnico Sonnet), E2 (Conceptos, menor, redactor-tecnico Sonnet), E3 (Código,
menor, prompt del orquestador + analista-experimentos Sonnet), E4 (Código, menor, redactor-tecnico Sonnet con origen parcial en el
prompt del orquestador). Evidencia: este informe, `r1_verificar_fundamentos.py`, `r1_verificar_tablas.py` y sus salidas.

## Segunda pasada (2026-11-30)

Revisé solo los cambios que aplicó el orquestador (blog de 316 líneas; lo comparé con mi primera lectura, línea por línea). No modifiqué nada.

| Línea | Texto nuevo | Resultado | Evidencia |
|---|---|---|---|
| 3 | «comparten las redes finales de los tres módulos» | correcta | coherente con la línea 6 (cinco redes finales) |
| 30-31 | «Las capas recurrentes de M1 y convolucionales de M2» | correcta (P1) | `A:redes.py:254-258`; `src/m2_conduccion/redes.py:113` |
| 40 | «capas ocultas de los tres módulos: los bloques densos de M1, …» | correcta | la enumeración deja fuera la GRU; ReLU en `A:redes.py:229,271`, `redes.py:115`, `red.py:101` (no se añadió «no recurrentes», no hace falta con la enumeración) |
| 52, 86 | dispersión solo en la binomial negativa del MLP; tabla «media e incrementos … en las dos redes y dispersión en el MLP» | correcta (E4) | `A:redes.py:437-440`; `A:configs/m1/red_mlp.yaml:16` (binomial_negativa) y `red_secuencial.yaml:16` (poisson) |
| 63, 70-71, 87 | implícita al entrenar; explícita para las probabilidades de prueba y en la aplicación web | correcta (E3) | `entrenamiento.py:125-127`; `semillas.py:125-137` (`torch.softmax`); `app/lib/onnx.ts:67` (`softmax(logits)`); el `revisar: José` de la línea 72 queda bien planteado |
| 146 | «Las redes de los tres módulos usan este mecanismo» | correcta | `A:redes.py:498-501`; `entrenamiento.py:195-198`; `red.py:290-292` |
| 183 | «en las cuatro redes que usan Adam o AdamW» | correcta (E1) | `A:redes.py:481`; `entrenamiento.py:143` (las dos de M2); `red.py:588` |
| 198 | «para todos los pesos que comparten la tasa de aprendizaje, sin importar el tamaño de su gradiente (en el ajuste fino de M2 la cabeza, con una η 4,602 veces mayor, se encoge 4,602 veces más por paso)» | correcta (E2) | `entrenamiento.py:135-143` (lr cabeza = lr · `factor_lr_cabeza`; el mismo λ); `ajuste_fino.yaml:92` (4,60207…); `r1_verificar_fundamentos_salida.txt` §4b: encogimiento por paso 5,37e-8 frente a 1,17e-8, razón 4,6021 (el factor es 1 − 4,602·ηλ, de modo que la cantidad encogida ηλθ es 4,602 veces mayor) |
| 282, 304 | «factores de brillo y de contraste elegidos al azar en [0,6; 1,4]» | correcta (P3) | `aumentos.py:50-51` (U(1 − B, 1 + B) con B = 0,4 de `ajuste_fino.yaml:46-47`), `aumentos.py:60-63` (multiplicativos); F: §6, 200 000 muestras en [0,6000; 1,4000] |
| 313 | «Lo que no es común a los tres módulos …: la GRU y las pérdidas …» (sin «y la LSTM») | correcta | las finales de M1 no tienen LSTM (`A:configs/m1/experimento.yaml:14`, `red_secuencial.yaml:8`) |

`r1_verificar_tablas.py` volvió a dar TODO OK sobre la versión editada (los números de las tablas no cambiaron).

**Veredicto de la segunda pasada: APROBADO.** Los cambios E1–E4, P1, P2 y P3 son correctos y coinciden con el código; no introducen errores nuevos. Quedan pendientes solo las precisiones opcionales P4–P8, a criterio del autor.
