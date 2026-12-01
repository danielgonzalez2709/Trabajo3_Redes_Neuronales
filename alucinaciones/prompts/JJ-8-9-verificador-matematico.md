# Prompt literal — JJ-8 F3 / R1, verificador-matematico (Opus), 2026-11-30

Tarea JJ-8, pasos F3 y R1 (Trabajo 3; te dirige Juan José; rama dev/juanjose). Verificación INDEPENDIENTE y adversarial de la
sección `blog/secciones/02-fundamentos-comunes.md` (fundamentación matemática común del reporte). NO modifiques el blog ni el
código: solo escribe tus guiones y su salida en `alucinaciones/evidencias/JJ-8/` (prefijo `r1_`) y tu informe en
`alucinaciones/evidencias/JJ-8/r1_verificador_matematico.md`. Sin commits. Python: `.venv\Scripts\python` (torch 2.15.0+cpu).

## Qué exige el enunciado
«Fundamentación matemática común: definición de neurona artificial y de cada función de activación utilizada; el algoritmo de
backpropagation y las ecuaciones de actualización del optimizador utilizado; la formulación de cada técnica de regularización.»

## Qué verificar
1. **Cada ecuación y derivada** de la sección: neurona y capa densa; ReLU (y su derivada en 0 según autograd de torch 2.15.0),
   sigmoide, tanh, softplus (derivada = σ), softmax (Jacobiano), gradiente combinado softmax + entropía cruzada (p − y) y
   sigmoide + BCE (σ(s) − y); las ecuaciones de retropropagación para capas densas (δ^(L), δ^(l), ∂L/∂W, ∂L/∂b, promedio del
   minilote) y la frase «el error de la última capa es directamente p − y … sin multiplicar por la derivada de la activación».
   Comprueba numéricamente con autograd en una red densa pequeña aleatoria (2–3 capas, ReLU) que las fórmulas de δ dan los mismos
   gradientes que `backward()`.
2. **El ejemplo numérico**: L = (wx + b − t)² con w = 1,5, x = 2, b = 0,5, t = 7 → ŷ, L, ∂L/∂w = −14, ∂L/∂b = −7, y el paso con
   η = 0,05 (w = 2,2; b = 0,85; ŷ = 5,25; L = 3,0625). Recalcúlalo tú con código (no reutilices el guion del redactor sin leerlo;
   puedes revisar `alucinaciones/evidencias/JJ-8/ejemplo_backprop.py`).
3. **Optimizadores**: que las ecuaciones de SGD con momento (dampening 0, sin Nesterov, v₁ = g₁), Adam con L2 acoplado (momentos,
   corrección de sesgo, ε fuera de la raíz) y AdamW (θ ← θ(1 − ηλ) y luego el paso de Adam sin λ) coincidan con el código
   fuente de `torch/optim/sgd.py`, `adam.py` y `adamw.py` del `.venv` (léelo) y con una simulación: implementa a mano 3–5 pasos
   de cada uno sobre un tensor y compáralos con `torch.optim` (tolerancia 1e-7). Revisa la afirmación de la sección: «En SGD sin
   momento ambas formas coinciden: θ_t = (1 − ηλ)θ_{t−1} − η∇L en los dos casos. Con momento, el término λθ del L2 se acumula en
   v_t, pero nunca se divide por una escala propia de cada parámetro como en Adam», y la de que en Adam con L2 «los parámetros con
   gradientes grandes se regularizan menos».
4. **Regularización**: L2 (gradiente λθ), dropout invertido (y que `nn.Dropout` lo haga así en entrenamiento y sea identidad en
   evaluación), batch normalization (fórmula, estadísticas móviles en evaluación), aumento de datos (pérdida esperada), recorte de
   gradiente por norma (g · min(1, c/‖g‖₂), compáralo con `torch.nn.utils.clip_grad_norm_`, que usa un ε en el denominador:
   dilo si importa), parada temprana (definición de e*).
5. **Coincidencia con el código** (lo más importante): cada afirmación de qué módulo usa qué activación, optimizador,
   hiperparámetro y técnica, y cada número de las tres tablas, contra el código y las configs reales. Punto de partida (no lo
   des por bueno: compruébalo en las líneas citadas): `alucinaciones/evidencias/JJ-8/inventario_F1.md`. M1 está en la rama remota
   `origin/dev/andres` (commit `d4e4ab9`, sin fusionar): léelo con `git show origin/dev/andres:<ruta>`; M2 y M3 en el árbol de
   trabajo (`src/m2_conduccion/`, `configs/m2/`, `src/m3_recomendacion/`, `configs/m3/base.yaml`). Comprueba en particular:
   λ de M3 aplicado a todos los parámetros (capas densas y embeddings); M1 excluye θ_r del weight decay; M1 «no restaura pesos:
   reentrena desde cero durante e* épocas»; M2 y M3 restauran; paciencias y máximos de épocas; dropout de cada red y dónde se
   aplica; parámetros del aumento «fuerte» (incluido «relleno por reflexión»); recorte c = 1,0 en las dos redes de M1; que no haya
   programador de lr; que M1 y M3 no usen AMP; la identidad «última capa del decodificador de M1»; C = 1e-4 de la logística y
   λ = 2,104e-3 de la MF.
6. Que la sección no omita ninguna activación, optimizador o técnica de regularización que el código de las redes finales sí use
   (búscalo tú en el código: `nn.`, `F.`, `torch.optim`, `clip_grad`, `Dropout`, `BatchNorm`, `weight_decay`, transformaciones).

## Informe
En `r1_verificador_matematico.md`: veredicto global APROBADO / APROBADO CON CAMBIOS / RECHAZADO; tabla de cada afirmación
verificada (línea de la sección → resultado → evidencia: guion, salida o `archivo:línea`); lista de errores (bloqueantes y
menores) con la corrección exacta propuesta (texto actual → texto propuesto). Cualquier error que provenga de un agente
anterior (redactor o analista) márcalo como candidato a la cacería (categoría Matemáticas, Código o Conceptos) indicando qué
agente lo produjo. En tu mensaje final da el veredicto y la lista de cambios.
