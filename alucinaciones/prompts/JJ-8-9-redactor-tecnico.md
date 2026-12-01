# Prompt literal — JJ-8 F2, redactor-tecnico (Sonnet), 2026-11-30

Tarea JJ-8, paso F2 (Trabajo 3; te dirige Juan José; rama dev/juanjose). Redacta la sección del blog
`blog/secciones/02-fundamentos-comunes.md` (hoy es un esqueleto; reemplázalo entero). Es el ÚNICO archivo que puedes modificar.
Sin commits. Python: `.venv\Scripts\python`.

## Qué exige el enunciado (Anexo del núcleo, «Entregables», reporte técnico)
«Fundamentación matemática común: definición de neurona artificial y de cada función de activación utilizada; el algoritmo de
backpropagation y las ecuaciones de actualización del optimizador utilizado; la formulación de cada técnica de regularización.
Además, la fundamentación propia de cada módulo.» La fundamentación propia de cada módulo (GRU/LSTM, convolución, pérdidas,
métricas) NO va aquí: se enlaza por su nombre de sección. Spec de Juan José §3.4: «Lista cerrada a partir de las configs finales
de todos. Cada ecuación revisada por el verificador-matematico».

## Fuente de los hechos (OBLIGATORIA)
Lee primero `alucinaciones/evidencias/JJ-8/inventario_F1.md` (inventario medido en el código, con archivo:línea). TODO lo que
digas sobre qué módulo usa qué activación, optimizador, regularización o hiperparámetro sale de ahí; si dudas, abre la línea
citada (M1 está en la rama `origin/dev/andres`: `git show origin/dev/andres:<ruta>`). Prohibido inventar (núcleo §0, regla 4).
Lo que el inventario marca `[VERIFICAR con su dueño]` no se afirma: déjalo como comentario
`<!-- revisar: <dueño> — … -->`. Valores: con los dígitos de las configs, redondeados a 3 o 4 cifras significativas de forma
consistente; usa coma decimal (0,9; 2,965 × 10⁻³) como el resto del blog.

Resumen del inventario (compruébalo en el archivo): redes finales M1 `red_mlp` y `red_gru` (GRU 2 × 32), M2 CNN propia y
ajuste fino de ResNet-18, M3 red de dos torres. ReLU en las tres; sigmoide y tanh solo dentro de la GRU de M1; softplus en la
salida de M1 (media, dispersión e incrementos de cuantiles; cuantil base lineal); softmax implícita en la entropía cruzada de M2;
sigmoide implícita en la BCE con logits de M3. Optimizadores: M1 `red_gru` Adam con L2 acoplado; M1 `red_mlp` SGD con momento
0,9 y L2 acoplado; M2 AdamW (decaimiento desacoplado) en las dos redes, con un factor de lr para la cabeza del ajuste fino; M3
Adam con L2 acoplado. Sin programador de lr. Regularización: dropout (M1, M2, M3), «dropout de id» de M3, weight decay acoplado
(M1, M3) o desacoplado (M2), parada temprana (las tres, con distinta métrica/paciencia/restauración), batch normalization (M2),
aumento de datos (M2, solo ajuste fino y solo en train), recorte de gradiente por norma (M1). AMP con `GradScaler` en M2. Las
referencias que no son redes (MF-ALS con λ; logística con C, L2) van solo en la tabla, marcadas «no es red».

## Estructura (en este orden; `##` para el título de la sección y `###` para subsecciones)
`## Fundamentos comunes` y una entrada breve (qué cubre, que la fundamentación propia está en cada módulo).
1. **Neurona artificial y red como composición de capas**: $z = \mathbf{w}^\top\mathbf{x} + b$, $a = \varphi(z)$; capa
   $\mathbf{a}^{(l)} = \varphi^{(l)}(W^{(l)}\mathbf{a}^{(l-1)} + \mathbf{b}^{(l)})$; red $f = f_L \circ \dots \circ f_1$;
   parámetros entrenables. Una frase sobre por qué hace falta la no linealidad.
2. **Funciones de activación usadas**: para cada una (ReLU, sigmoide, tanh, softplus, softmax, identidad/lineal), fórmula,
   derivada (ReLU: 0 para z < 0 y 1 para z > 0; en z = 0 PyTorch usa 0 — dilo solo si lo compruebas con
   `torch.relu` + autograd; σ' = σ(1 − σ); tanh' = 1 − tanh²; softplus' = σ; Jacobiano de softmax
   $\partial p_i/\partial z_j = p_i(\delta_{ij} - p_j)$ y el gradiente combinado de softmax + entropía cruzada $\mathbf{p} - \mathbf{y}$;
   sigmoide + BCE: $\sigma(s) - y$), en qué módulo/red se usa y por qué (p. ej. softplus porque μ y k deben ser positivos;
   sigmoide/tanh en las compuertas de la GRU — sin desarrollar la GRU, que es de M1). Cierra con una **tabla**
   `::: tabla fc-activaciones` (Título:, Fuente:) activación → fórmula → derivada → dónde se usa.
3. **Retropropagación (backpropagation)**: regla de la cadena; paso hacia adelante (guardar $z^{(l)}$, $a^{(l)}$); paso hacia
   atrás para capas densas: $\boldsymbol\delta^{(L)} = \nabla_{\mathbf{a}^{(L)}}L \odot \varphi'(\mathbf{z}^{(L)})$,
   $\boldsymbol\delta^{(l)} = (W^{(l+1)\top}\boldsymbol\delta^{(l+1)}) \odot \varphi'(\mathbf{z}^{(l)})$,
   $\partial L/\partial W^{(l)} = \boldsymbol\delta^{(l)}\mathbf{a}^{(l-1)\top}$, $\partial L/\partial \mathbf{b}^{(l)} = \boldsymbol\delta^{(l)}$; promedio
   sobre el minilote. **Ejemplo numérico hecho a mano**: $L = (wx + b - t)^2$ con $w = 1{,}5$, $x = 2$, $b = 0{,}5$, $t = 7$:
   $\hat y = 3{,}5$, $L = 12{,}25$, $\partial L/\partial w = 2(\hat y - t)x = -14$, $\partial L/\partial b = 2(\hat y - t) = -7$;
   muestra también un paso de descenso por gradiente con $\eta = 0{,}05$ y la nueva pérdida (calcúlalo y compruébalo con
   código antes de escribirlo; pega el fragmento de PyTorch de 5–8 líneas que lo verifica con autograd — `requires_grad=True`,
   `loss.backward()`, `w.grad`, `b.grad`). Luego **cómo lo hace PyTorch**: grafo dinámico, `loss.backward()` acumula en
   `.grad` (por eso `optimizer.zero_grad()`), `optimizer.step()`; las tres redes del proyecto usan este autograd; AMP en M2
   (la pérdida se multiplica por un factor de escala antes de `backward` y los gradientes se dividen por él antes del paso).
4. **Optimizadores usados**, con las ecuaciones en la forma que implementa PyTorch (compruébala en la documentación oficial
   de `torch.optim.SGD`, `Adam` y `AdamW` de la versión instalada, 2.15.0 según el inventario; o en el código fuente de
   `torch/optim/*.py` del `.venv`, que es lo que manda):
   - SGD con momento (forma de PyTorch, dampening 0, sin Nesterov): $\mathbf{g}_t = \nabla L(\theta_{t-1}) + \lambda\theta_{t-1}$,
     $\mathbf{v}_t = \mu\mathbf{v}_{t-1} + \mathbf{g}_t$, $\theta_t = \theta_{t-1} - \eta\mathbf{v}_t$ (confirma en el código cómo
     se inicializa $\mathbf{v}$ en el primer paso).
   - Adam con L2 acoplado: $\mathbf{g}_t = \nabla L + \lambda\theta_{t-1}$; $m_t$, $v_t$, corrección de sesgo $\hat m_t$, $\hat v_t$,
     $\theta_t = \theta_{t-1} - \eta\,\hat m_t/(\sqrt{\hat v_t} + \epsilon)$.
   - AdamW (desacoplado), como lo hace PyTorch: $\theta \leftarrow \theta(1 - \eta\lambda)$ y luego el paso de Adam sin $\lambda$
     en el gradiente. Explica por qué no es lo mismo que L2 en Adam (el término $\lambda\theta$ queda dividido por
     $\sqrt{\hat v_t}$) y que en SGD sí coinciden (con $\lambda$ reescalado).
   - Después de las ecuaciones, **tabla** `::: tabla fc-optimizadores` (Título:, Fuente: las configs/archivos de resultados de
     cada módulo) módulo/red → optimizador → η → β₁, β₂, ε o μ → λ (y si es acoplado o desacoplado) → notas (grupos de
     parámetros: M1 excluye $\theta_r$ de la dispersión del weight decay; M2 lr de la cabeza = factor × lr base).
5. **Regularización usada**, una subsección corta por técnica con su formulación y dónde se usa:
   L2 acoplado ($\tilde L = L + \tfrac{\lambda}{2}\lVert\theta\rVert^2$, gradiente $+\lambda\theta$); decaimiento desacoplado
   (AdamW); dropout invertido (máscara $m_j \sim \mathrm{Bernoulli}(1-p)$, $\tilde h_j = m_j h_j/(1-p)$ en entrenamiento,
   identidad en evaluación — como `nn.Dropout`; confírmalo); «dropout de id» de M3 (con probabilidad 0,2 el id se reemplaza por
   el índice 0 «sin id»; el detalle está en M3); parada temprana (época $e^\* = \arg\max$ o $\arg\min$ de la métrica de
   validación, se detiene tras $P$ épocas sin mejora estricta; qué hace cada módulo con los pesos: M2 y M3 restauran los de
   $e^\*$; M1 reentrena desde cero con $e^\*$ épocas — compruébalo en el inventario); batch normalization (M2: normalización por
   canal con media y varianza del minilote, $\gamma$, $\beta$, estadísticas móviles en evaluación; su papel principal es
   estabilizar el entrenamiento y el regularizador es un efecto secundario); aumento de datos (M2, ajuste fino: transformaciones
   aleatorias solo en train, con sus parámetros; equivale a minimizar la pérdida esperada sobre las transformaciones); recorte de
   gradiente por norma (M1: $\mathbf{g} \leftarrow \mathbf{g}\cdot\min(1, c/\lVert\mathbf{g}\rVert_2)$ con $c$ de la config —
   aclara que es una técnica de estabilización más que de regularización).
6. **Tabla resumen** `::: tabla fc-regularizacion` «técnica → módulos/redes que la usan → hiperparámetros finales», con
   Título: y Fuente:, incluidas las dos referencias que no son redes (marcadas «no es red»).
7. Una frase final que remita a la fundamentación propia de cada módulo por el nombre de su sección: «M1 — Redes neuronales para
   series de tiempo» (GRU/LSTM, pérdidas de conteo y pinball), «M2 — Conducción distractiva (imágenes)» (convolución, pooling,
   entropía cruzada, Grad-CAM) y, en «M3 — Recomendación de destinos», «Red neuronal de dos torres» (BCE con negativos, BPR).

## Formato del blog (lo valida un hook; el build falla si no se cumple)
- Ecuaciones KaTeX con `$…$` en línea y `$$…$$` en bloque (línea propia). No uses `\begin{align}`; usa `\begin{aligned}` dentro
  de `$$`.
- Tablas como bloque:
  ```
  ::: tabla fc-activaciones
  Título: …
  Fuente: …
  | … | … |
  |---|---|
  :::
  ```
  y CADA tabla se cita en el texto ANTES con `[[tab:fc-activaciones]]` (una tabla no citada rompe el build). Ids en minúsculas
  con guiones. No hay figuras obligatorias en esta sección; si no aportan, no pongas ninguna.
- Citas APA con `[@clave]` (paréntesis) o `@clave` (narrativa). Usa SOLO estas claves (las agrega Juan José a `references.bib`
  después de verificarlas; no ejecutes el build porque aún no existen): `@rumelhart1986` (retropropagación), `@goodfellow2016`
  (texto general: neurona, activaciones, regularización, parada temprana), `@kingma2015` (Adam), `@loshchilov2019` (AdamW y
  diferencia con L2), `@srivastava2014` (dropout), `@ioffe2015` (batch normalization), `@paszke2019` (PyTorch y autograd),
  `@pascanu2013` (recorte de gradiente), `@sutskever2013` (momento), `@prechelt1998` (parada temprana). No inventes otras ni
  añadas datos bibliográficos en el texto (años y autores van solo por la clave).
- Sin rutas de archivos dentro de las frases (solo en las líneas `Fuente:` de las tablas). Sin nombres de variables de código
  en las frases salvo que sean imprescindibles; nada de jerga innecesaria. Español claro, frases cortas, voz activa.
- Extensión orientativa: 200–320 líneas.

## Antes de terminar
- Recalcula con `.venv\Scripts\python` el ejemplo numérico (y el paso con η = 0,05) y guarda el guion y su salida en
  `alucinaciones/evidencias/JJ-8/ejemplo_backprop.py` y `ejemplo_backprop_salida.txt` (puedes crear esos dos archivos).
- Comprueba con un guion rápido que cada `[[tab:…]]` tiene su bloque y viceversa.
- En tu mensaje final: lista de afirmaciones que dependen de un `revisar`, las claves que citaste y dónde, y cualquier duda.
