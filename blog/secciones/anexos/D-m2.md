### Anexo D. M2: búsqueda, arquitecturas y fundamentación matemática

<!-- JO-11 (redactor-tecnico, Sonnet) para José. Detalle de las secciones «Modelos» y «Fundamentación matemática de M2» de la sección M2. Toda cifra sale de results/data/m2/ (la ruta va en la fuente de cada tabla). -->

#### Espacios de búsqueda

La [[tab:m2-espacios]] lista los espacios de la búsqueda (Optuna con TPE, semilla 2026, F1 macro de validación como criterio). Los rangos de
la tasa de aprendizaje dependen del optimizador (SGD necesita una tasa mayor que AdamW) y el factor de la cabeza del ajuste fino parte de 1 para
poder descubrir que no hace falta diferenciar (D6 de JO-5, `docs/spec/partes/jose.md` §3.3).

::: tabla m2-espacios
Título: Espacios de búsqueda de hiperparámetros de la CNN propia (ronda 1 y ronda 2) y del ajuste fino
Fuente: `results/data/m2/hpo_ensayos.json` y `results/data/m2/hpo_ensayos_cnn_propia_ronda1.json` (`espacio`, `epocas_max`, `paciencia`, `n_ensayos`). «log» = escala logarítmica.

| Hiperparámetro | CNN propia, ronda 1 (15 ensayos) | CNN propia, ronda 2 (15 ensayos) | Ajuste fino (10 ensayos) |
|---|---|---|---|
| Bloques | {3, 4, 5} | {3, 4, 5} | no aplica |
| Ancho base | {16, 32} | {16, 32, 64} | no aplica |
| Capas descongeladas | no aplica | no aplica | {`layer4`, `layer3`+`layer4`, todo} |
| Aumento de datos | {ninguno, suave, fuerte} | {ninguno, suave, fuerte} | {ninguno, suave, fuerte} |
| Optimizador | {AdamW, SGD} | {AdamW, SGD} | {AdamW, SGD} |
| Tasa de aprendizaje, AdamW | [1e-4, 3e-3] log | [1e-4, 3e-3] log | [1e-5, 1e-3] log (base) |
| Tasa de aprendizaje, SGD | [1e-3, 3e-2] log | [1e-3, 1e-1] log | [1e-4, 1e-2] log (base) |
| Factor de la tasa de la cabeza | no aplica | no aplica | [1, 10] log |
| Decaimiento de pesos | [1e-6, 1e-3] log | [1e-6, 1e-3] log | [1e-6, 1e-3] log |
| *Dropout* | [0, 0,5] | [0, 0,5] | [0, 0,5] |
| Tamaño de lote | {32, 64} | {32, 64} | {32, 64} |
| Épocas máximas / paciencia | 30 / 5 | 40 / 5 | 15 / 5 |
:::

#### Resultados de cada ensayo

La [[tab:m2-ensayos]] da el F1 macro de validación de cada ensayo, que es lo que dibuja la [[fig:m2-busqueda]] del cuerpo del reporte.

::: tabla m2-ensayos
Título: F1 macro de validación de cada ensayo de la búsqueda
Fuente: `results/data/m2/hpo_ensayos.json` (`ensayos[].f1_macro_validacion`; CNN propia ronda 2 y ajuste fino) y `results/data/m2/hpo_ensayos_cnn_propia_ronda1.json` (ronda 1). Los ensayos se numeran desde 0 dentro de cada ronda. Redondeado a tres decimales.

| Ensayo | CNN propia, ronda 1 | CNN propia, ronda 2 | Ajuste fino |
|---:|---:|---:|---:|
| 0 | 0,298 | 0,223 | 0,694 |
| 1 | **0,520** | 0,263 | 0,711 |
| 2 | 0,434 | 0,490 | 0,728 |
| 3 | 0,286 | 0,388 | 0,656 |
| 4 | 0,427 | 0,429 | 0,797 |
| 5 | 0,404 | 0,519 | 0,739 |
| 6 | 0,182 | 0,520 | 0,802 |
| 7 | 0,220 | 0,371 | **0,826** |
| 8 | 0,256 | 0,395 | 0,723 |
| 9 | 0,181 | **0,554** | 0,743 |
| 10 | 0,377 | 0,399 | |
| 11 | 0,357 | 0,554 | |
| 12 | 0,477 | 0,403 | |
| 13 | 0,401 | 0,545 | |
| 14 | 0,492 | 0,353 | |
:::

Las configuraciones de la ronda 1 con el mejor F1 (ensayo 1: 5 bloques, ancho 32, aumento suave, SGD con tasa de 0,0268) y de la ronda 2
(ensayo 9: 4 bloques, ancho 32, sin aumento, AdamW) están en los archivos citados. En la ronda 2, el ensayo 11 (5 bloques, aumento fuerte) queda a una diferencia de 0,0008 del mejor (0,5537 frente a 0,5545); con tres decimales los dos se ven iguales (`hpo_ensayos.json`, `mejor.numero` = 9).

#### Capas de las dos redes finales

La [[tab:m2-capas]] da, para la CNN propia, las formas y los parámetros de cada capa. Las convoluciones no llevan sesgo porque les sigue una
normalización por lotes (que aporta $\gamma$ y $\beta$): por ejemplo, la primera tiene $3\cdot 3\cdot 3\cdot 32 = 864$ parámetros.

::: tabla m2-capas
Título: Capas de la CNN propia elegida (entrada 3 × 224 × 224)
Fuente: `results/data/m2/arquitectura/cnn_propia.json` (`capas`: `forma_salida`, `activacion`, `parametros`). Cada bloque es convolución 3 × 3, normalización por lotes, ReLU y *max pooling* 2 × 2.

| Bloque | Convolución (canales de salida) | Parámetros de conv. | Parámetros de BN | Forma tras el pooling |
|---:|---:|---:|---:|---|
| 1 | 32 | 864 | 64 | 32 × 112 × 112 |
| 2 | 64 | 18 432 | 128 | 64 × 56 × 56 |
| 3 | 128 | 73 728 | 256 | 128 × 28 × 28 |
| 4 | 256 | 294 912 | 512 | 256 × 14 × 14 |
| Cabeza | GAP (256) → *dropout* → lineal (5) | 1 285 | | 5 |
| **Total** | | | | **390 181** |
:::

El ajuste fino usa la ResNet-18 completa (tallo `conv1`–`bn1`–ReLU–*max pooling*, cuatro grupos de capas residuales de 64, 128, 256 y 512 canales
con 147 968, 525 568, 2 099 712 y 8 393 728 parámetros, GAP, *dropout* y una lineal de 512 a 5 con 2 565 parámetros), 11 179 077 parámetros
entrenables en total, y mapas de 512 × 7 × 7 a la salida de `layer4` (`arquitectura/ajuste_fino.json`). El ONNX exportado contiene solo los operadores
`Add`, `Conv`, `Gemm`, `MaxPool`, `ReduceMean` y `Relu` (`exportar/resumen.json`, `operadores`).

#### Convolución, *pooling* y normalización por lotes

Una capa convolucional con $C_{\text{in}}$ canales de entrada y $C_{\text{out}}$ de salida, núcleo $k\times k$ y relleno $p$ calcula, para el
canal de salida $o$ y la posición $(i,j)$,

$$
y_{o,i,j} = b_o + \sum_{c=1}^{C_{\text{in}}}\sum_{u=0}^{k-1}\sum_{v=0}^{k-1} w_{o,c,u,v}\; x_{c,\,s\,i+u-p,\,s\,j+v-p}.
$$

(Con la convención de PyTorch es una correlación cruzada: no se invierte el núcleo.) El tamaño de salida con paso $s$ es
$\lfloor (n + 2p - k)/s \rfloor + 1$ por dimensión; con $k=3$, $p=1$, $s=1$ conserva el tamaño. El *max pooling* de $2\times2$ con paso 2
toma el máximo de cada ventana y reduce cada dimensión a la mitad. El **promedio global** (GAP) promedia cada canal sobre toda la rejilla:
$g_k = \frac{1}{HW}\sum_{i,j} A^k_{ij}$.

La **normalización por lotes** [@ioffe2015] normaliza cada canal con la media $\mu_B$ y la varianza $\sigma_B^2$ del lote durante el entrenamiento y
luego aplica una escala y un desplazamiento aprendidos,

$$
\hat{x} = \frac{x-\mu_B}{\sqrt{\sigma_B^2+\epsilon}}, \qquad y = \gamma\,\hat{x} + \beta,
$$

con $\epsilon > 0$ una constante pequeña. En evaluación se usan las estadísticas acumuladas durante el entrenamiento, no las del lote.

#### *Softmax* y entropía cruzada desde la verosimilitud multinomial

Sea $z\in\mathbb{R}^K$ el vector de logits ($K = 5$ clases) y
$$
p_k = \frac{e^{z_k}}{\sum_{j=1}^{K} e^{z_j}}
$$
la probabilidad de la clase $k$. Si la etiqueta de la imagen $n$ es $y_n$ y se codifica como un vector $t_n$ con un 1 en la clase verdadera, la
verosimilitud de $N$ imágenes independientes bajo el modelo categórico es
$\prod_{n=1}^{N}\prod_{k=1}^{K} p_{n,k}^{\,t_{n,k}}$. Maximizarla es lo mismo que minimizar su logaritmo negativo promedio,

$$
\mathcal{L}(\theta) = -\frac{1}{N}\sum_{n=1}^{N}\sum_{k=1}^{K} t_{n,k}\,\log p_{n,k} = -\frac{1}{N}\sum_{n=1}^{N}\Bigl(z_{n,y_n} - \log\sum_{j} e^{z_{n,j}}\Bigr),
$$

que es la entropía cruzada. `torch.nn.CrossEntropyLoss` calcula exactamente la expresión de la derecha, con el log-*softmax* incorporado:
**se le entregan los logits, no las probabilidades**; aplicar *softmax* antes lo haría dos veces. La regresión logística multinomial de la
referencia minimiza la misma pérdida con penalización L2 sobre las características congeladas (`scikit-learn`, lbfgs).

**Gradiente respecto de los logits.** Para una imagen, $\ell = -z_y + \log\sum_j e^{z_j}$. Como $\partial(-z_y)/\partial z_k = -t_k$ y
$\partial \log\sum_j e^{z_j}/\partial z_k = e^{z_k}/\sum_j e^{z_j} = p_k$, se obtiene $\partial\ell/\partial z_k = p_k - t_k$; promediando sobre las $N$ imágenes,

$$
\frac{\partial \mathcal{L}}{\partial z_{n,k}} = \frac{p_{n,k}-t_{n,k}}{N}.
$$

Es el punto de partida de la retropropagación en la última capa.

#### Ajuste fino, optimizador y aumento de datos

En el **ajuste fino** los parámetros se dividen en la base $\theta_b$ (inicializada con los pesos de ImageNet [@deng2009] de la ResNet-18 [@he2016]) y la cabeza nueva
$\theta_h$ (inicializada al azar). Se minimiza $\mathcal{L}(\theta_b,\theta_h)$ con tasas $\eta_b$ y $\eta_h = f\,\eta_b$, con $f$ el factor de la cabeza
(4,60 en la red elegida). La red elegida descongela toda la base. El optimizador es AdamW [@loshchilov2019]: con gradiente $g_t$,

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1)g_t,\quad v_t = \beta_2 v_{t-1} + (1-\beta_2)g_t^2,\quad
\theta_t = \theta_{t-1} - \eta\Bigl(\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon} + \lambda\,\theta_{t-1}\Bigr),
$$

con $\hat m_t$ y $\hat v_t$ las estimaciones corregidas del sesgo y $\lambda$ el decaimiento de pesos, **desacoplado** del gradiente. Es la parametrización de `torch.optim.AdamW`, en la que el decaimiento por paso es $\eta\lambda$; difiere de la del Algoritmo 2 de [@loshchilov2019], que lo multiplica por un factor de programación aparte. (Las definiciones
generales del optimizador y de la retropropagación están en «Fundamentos comunes».)

Las **transformaciones de aumento** se aplican solo al entrenamiento (`src/m2_conduccion/aumentos.py`). Sea $x\in[0,1]^{3\times H\times W}$ la imagen. Se muestrea un volteo
$f\in\{-1,+1\}$ (horizontal, con probabilidad 0,5), un área relativa $a\sim U(a_{\min},1)$ del recorte (cuadrado, de lado relativo $s=\sqrt{a}$; $a_{\min}$ = 0,8 en el suave y 0,6 en el fuerte),
una rotación $r\sim U(-R,R)$ ($R$ = 10° en el suave y 20° en el fuerte) y un desplazamiento $(t_x,t_y)\sim U(-(1-s),\,1-s)$. La salida en la coordenada normalizada $(u,v)\in[-1,1]^2$ lee la entrada en

$$
(x,y)^\top = s\,\mathrm{Rot}(r)\,(f\,u,\;v)^\top + (t_x,t_y)^\top,\qquad \mathrm{Rot}(r)=\begin{pmatrix}\cos r&-\sin r\\ \sin r&\cos r\end{pmatrix},
$$

con interpolación bilineal (un recorte redimensionado, girado y volteado) y relleno por reflexión donde la lectura cae fuera de la imagen. Después se aplican brillo $b\sim U(1-\delta,1+\delta)$
y contraste $c\sim U(1-\delta,1+\delta)$ ($\delta$ = 0,2 en el suave y 0,4 en el fuerte): $x' = \operatorname{clip}\bigl(c\,(b\,x - m) + m,\,0,\,1\bigr)$, con $m$ la media de $b\,x$ sobre los píxeles y los
tres canales de cada imagen. (Parámetros de `configs/m2/ajuste_fino.yaml` y D4 de JO-5, `docs/spec/partes/jose.md` §3.3.) El volteo crea cabinas con volante a la derecha, un costo declarado.

#### Métricas de clasificación

Con la matriz de confusión $C$ ($C_{ab}$ = imágenes de verdad $a$ predichas $b$) y $N$ imágenes,

$$
\text{exactitud}=\frac{\sum_a C_{aa}}{N},\quad
\text{precisión}_k=\frac{C_{kk}}{\sum_a C_{ak}},\quad
\text{sensibilidad}_k=\frac{C_{kk}}{\sum_b C_{kb}},
$$

$$
F1_k = \frac{2\,\text{precisión}_k\,\text{sensibilidad}_k}{\text{precisión}_k+\text{sensibilidad}_k},\qquad
\text{F1 macro}=\frac{1}{K}\sum_{k=1}^{K}F1_k .
$$

El F1 macro pesa igual a cada clase, por eso se usa para elegir y comparar. La **desviación** entre semillas es la muestral (ddof = 1). Para la política
de alertas, con $VP$, $FP$, $VN$ y $FN$ del problema binario «con alerta», la sensibilidad es $VP/(VP+FN)$, la especificidad $VN/(VN+FP)$,
$FA = 1000\,FP/N$ y $ND = 1000\,FN/N$.

#### CAM y Grad-CAM, y por qué coinciden con esta cabeza

Sea $A^k\in\mathbb{R}^{H\times W}$ el mapa del canal $k$ de la salida `mapas()`. La cabeza hace GAP y una capa lineal (en evaluación el *dropout*
es la identidad), de modo que el logit de la clase $c$ es

$$
y_c = b_c + \sum_k w_{ck}\,\frac{1}{HW}\sum_{i,j}A^k_{ij}.
$$

El **CAM** [@zhou2016] es $\text{CAM}_c(i,j)=\sum_k w_{ck}A^k_{ij}$ (sin el sesgo). **Grad-CAM** [@selvaraju2020] pondera cada mapa por el promedio del gradiente del logit
(antes del *softmax*) y aplica una ReLU:

$$
\alpha^c_k = \frac{1}{HW}\sum_{i,j}\frac{\partial y_c}{\partial A^k_{ij}},\qquad
\text{Grad-CAM}_c = \operatorname{ReLU}\Bigl(\sum_k \alpha^c_k A^k\Bigr).
$$

Con esta cabeza, $\partial y_c/\partial A^k_{ij} = w_{ck}/(HW)$ para toda posición, así que $\alpha^c_k = w_{ck}/(HW)$ y
$\text{Grad-CAM}_c = \operatorname{ReLU}(\text{CAM}_c)/(HW)$, es decir,

$$
H\cdot W\cdot \text{Grad-CAM}_c = \operatorname{ReLU}(\text{CAM}_c).
$$

La comprobación numérica con los dos modelos reales (100 comparaciones cada uno, float64) dio una diferencia relativa máxima de 7,2e-16 en el ajuste
fino y 6,4e-16 en la CNN propia, y un gradiente idéntico a $w/(HW)$ (`results/data/m2/interpretabilidad/resumen.json`, `cam_vs_grad_cam`). Para pintar, el mapa se pasa por
ReLU, se divide por su máximo y se remuestrea de forma bilineal al tamaño de la entrada (`regla_reescalado` del mismo archivo). Esto vale **solo** porque la
cabeza es GAP + una sola capa lineal; con otra cabeza, Grad-CAM y CAM difieren.

<!-- revisar: José — la verificación de las derivaciones (CAM ≡ Grad-CAM, entropía cruzada, AdamW) la hace el verificador-matematico; las constantes de los aumentos (escala mínima, rotación y brillo) coinciden con `configs/m2/ajuste_fino.yaml`. -->
