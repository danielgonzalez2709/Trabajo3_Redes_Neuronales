## Fundamentos comunes

Esta sección reúne la matemática que comparten las redes finales de los tres módulos: la neurona artificial, las funciones de activación
que sí se usan, el algoritmo de retropropagación, las ecuaciones de actualización de los optimizadores y la formulación de cada
técnica de regularización. Se limita a lo que usa el código: no describe técnicas que el proyecto no emplea. Las redes finales son
un MLP y una GRU en M1, la CNN propia y el ajuste fino de ResNet-18 en M2, y la red de dos torres en M3. La fundamentación propia de
cada módulo (celdas recurrentes, convolución, pérdidas y métricas) está en la sección de su módulo y se enlaza al final.
<!-- revisar: Andrés — todo lo que esta sección dice de M1 (activaciones, optimizadores, regularización) se midió en la rama de AN-4 y AN-5, que aún no está en `main`; si las configuraciones o la red cambian antes del PR, hay que repetir la medición. -->

### Neurona artificial y red como composición de capas

Una **neurona artificial** recibe un vector de entrada $\mathbf{x} \in \mathbb{R}^n$, calcula una combinación lineal con pesos
$\mathbf{w} \in \mathbb{R}^n$ y un sesgo $b \in \mathbb{R}$, y aplica una función de activación $\varphi$:

$$
z = \mathbf{w}^\top \mathbf{x} + b, \qquad a = \varphi(z).
$$

Una **capa densa** con $m$ neuronas junta sus pesos en una matriz $W^{(l)} \in \mathbb{R}^{m \times n}$ y sus sesgos en un vector
$\mathbf{b}^{(l)} \in \mathbb{R}^m$:

$$
\mathbf{z}^{(l)} = W^{(l)}\mathbf{a}^{(l-1)} + \mathbf{b}^{(l)}, \qquad
\mathbf{a}^{(l)} = \varphi^{(l)}\!\left(\mathbf{z}^{(l)}\right), \qquad \mathbf{a}^{(0)} = \mathbf{x}.
$$

Una **red** de $L$ capas es la composición $f = f_L \circ \dots \circ f_1$, donde $f_l(\mathbf{a}) = \varphi^{(l)}(W^{(l)}\mathbf{a} +
\mathbf{b}^{(l)})$. Los **parámetros entrenables** son todos los $W^{(l)}$ y $\mathbf{b}^{(l)}$, que se agrupan en un solo vector
$\theta$ [@goodfellow2016]. Sin una activación no lineal, la composición de capas se reduce a una sola transformación afín, y la red no
sería más expresiva que una regresión lineal. Por eso las capas ocultas llevan una no linealidad. Las capas recurrentes de M1 y
convolucionales de M2 siguen el mismo principio con otra forma de combinar la entrada.

### Funciones de activación usadas

Estas son las activaciones que aparecen en las redes finales. [[tab:fc-activaciones]] las resume con su fórmula, su derivada y el lugar
donde se usan.

**ReLU.** $\mathrm{ReLU}(z) = \max(0, z)$. Su derivada es $0$ para $z < 0$ y $1$ para $z > 0$. En $z = 0$ no es derivable: PyTorch
toma el valor $0$ (se comprobó con `torch.relu` y autograd en la versión instalada, 2.15.0). Es la activación de las capas ocultas
de los tres módulos: los bloques densos de M1, las convoluciones de M2 (CNN propia y ResNet-18) y las dos torres de M3.

**Sigmoide.** $\sigma(z) = 1/(1 + e^{-z})$, con valores en $(0, 1)$ y derivada $\sigma'(z) = \sigma(z)\bigl(1 - \sigma(z)\bigr)$.
Aparece dentro de la GRU de M1, en las compuertas de reinicio y de actualización, sin que el código la escriba como capa. En M3 es
implícita: la pérdida de entropía cruzada binaria se calcula sobre el puntaje sin transformar (el logit $s$), y el gradiente respecto de $s$ es
$\sigma(s) - y$, con $y \in \{0, 1\}$ la etiqueta. Para obtener ese resultado se deriva $-\bigl[y\ln\sigma(s) + (1-y)\ln(1-\sigma(s))\bigr]$ y se usa la derivada de $\sigma$.

**Tangente hiperbólica.** $\tanh(z) = (e^{z} - e^{-z})/(e^{z} + e^{-z})$, con valores en $(-1, 1)$ y derivada
$\tanh'(z) = 1 - \tanh^2(z)$. Solo aparece dentro de la GRU de M1, en el estado candidato. La GRU se desarrolla en la sección de M1.
<!-- revisar: Andrés — el inventario deja pendiente la redacción «sigmoide y tanh internas de la celda recurrente» (las ecuaciones de la celda en el código llevan una cita sin resolver). -->

**Softplus.** $\mathrm{softplus}(z) = \ln(1 + e^{z})$, con valores en $(0, \infty)$ y derivada $\mathrm{softplus}'(z) = \sigma(z)$. Es una
versión suave de la ReLU. M1 la usa en la salida porque la media y, en la binomial negativa del MLP, la dispersión de la distribución de conteos deben ser positivas, y los
cuantiles deben crecer: cada cuantil superior se obtiene sumando un incremento positivo al anterior, mientras el cuantil base se
deja lineal. En la tabla se detalla qué cantidad usa softplus.

**Softmax.** Para un vector de logits $\mathbf{z} \in \mathbb{R}^K$,
$p_i = e^{z_i}/\sum_{k} e^{z_k}$. Su jacobiano es

$$
\frac{\partial p_i}{\partial z_j} = p_i\,(\delta_{ij} - p_j),
$$

con $\delta_{ij}$ la delta de Kronecker. M2 la usa de forma implícita al entrenar: la red entrega logits y la entropía cruzada
$L = -\sum_i y_i \ln p_i$ aplica el logaritmo de la softmax internamente. Con $\mathbf{y}$ en codificación *one-hot*, el gradiente combinado se simplifica:

$$
\frac{\partial L}{\partial z_j} = p_j - y_j \quad\Longleftrightarrow\quad \nabla_{\mathbf{z}} L = \mathbf{p} - \mathbf{y}.
$$

La predicción de M2 es el índice del mayor logit; no hace falta aplicar la softmax para decidir la clase. La softmax sí se aplica de forma explícita para reportar las
probabilidades de prueba y en la aplicación web.
<!-- revisar: José — confirmar la softmax explícita en las probabilidades de prueba (semillas.py) y en la app (app/lib/onnx.ts); lo encontró el verificador-matematico en R1. -->

**Identidad (salida lineal).** $\varphi(z) = z$, con derivada $1$. La usan la capa final de las torres de M3 (el puntaje es un
producto interno más un sesgo), los logits de M2 y la última capa del decodificador de M1.

::: tabla fc-activaciones
Título: Funciones de activación usadas en las redes finales, con su derivada y el lugar donde se usan
Fuente: código de las redes finales: `src/m1_demanda/redes.py` y `src/m1_demanda/perdidas.py` (M1; rama de AN-4 y AN-5, aún no en `main`), `src/m2_conduccion/redes.py` y `src/m2_conduccion/entrenamiento.py` (M2), `src/m3_recomendacion/red.py` (M3); `results/data/m1/arquitectura/red_gru.json` (rama de M1). Derivadas calculadas a mano; la de la ReLU en cero, comprobada con autograd de PyTorch 2.15.0.

| Activación | Fórmula | Derivada | Dónde se usa |
|---|---|---|---|
| ReLU | $\max(0, z)$ | $0$ si $z<0$; $1$ si $z>0$ (en $z=0$ PyTorch usa $0$) | M1: codificador MLP y decodificador de ambas redes. M2: CNN propia y ResNet-18. M3: capa oculta de cada torre |
| Sigmoide | $1/(1+e^{-z})$ | $\sigma(z)\,(1-\sigma(z))$ | M1 (`red_gru`): compuertas de la GRU, internas a la celda. M3: implícita en la entropía cruzada binaria con logits |
| Tanh | $(e^{z}-e^{-z})/(e^{z}+e^{-z})$ | $1-\tanh^2(z)$ | M1 (`red_gru`): estado candidato de la GRU, interna a la celda |
| Softplus | $\ln(1+e^{z})$ | $\sigma(z)$ | M1: media e incrementos de cuantiles en las dos redes y dispersión en el MLP (binomial negativa); el cuantil base es lineal |
| Softmax | $e^{z_i}/\sum_k e^{z_k}$ | $p_i(\delta_{ij}-p_j)$; con entropía cruzada, $\mathbf{p}-\mathbf{y}$ | M2: implícita en la entropía cruzada al entrenar; explícita en las probabilidades de prueba y de la aplicación |
| Identidad | $z$ | $1$ | M1: base del cuantil y última capa del decodificador. M2: logits. M3: puntaje $s_{ui}$ |
:::

### Retropropagación (*backpropagation*)

La retropropagación calcula el gradiente de la pérdida respecto de todos los parámetros aplicando la regla de la cadena de forma
ordenada [@rumelhart1986]. El algoritmo tiene dos pasos para cada minilote.

**Paso hacia adelante.** Se evalúa la red capa por capa, desde $\mathbf{a}^{(0)} = \mathbf{x}$ hasta $\mathbf{a}^{(L)}$, y se guardan los
$\mathbf{z}^{(l)}$ y los $\mathbf{a}^{(l)}$ de cada capa. Con la salida se calcula la pérdida $L$.

**Paso hacia atrás.** Se define el error de la capa $l$ como $\boldsymbol\delta^{(l)} = \partial L/\partial \mathbf{z}^{(l)}$. Para capas
densas:

$$
\begin{aligned}
\boldsymbol\delta^{(L)} &= \nabla_{\mathbf{a}^{(L)}} L \,\odot\, \varphi'\!\left(\mathbf{z}^{(L)}\right), \\
\boldsymbol\delta^{(l)} &= \left(W^{(l+1)\top}\boldsymbol\delta^{(l+1)}\right) \odot \varphi'\!\left(\mathbf{z}^{(l)}\right), \\
\frac{\partial L}{\partial W^{(l)}} &= \boldsymbol\delta^{(l)}\,\mathbf{a}^{(l-1)\top}, \qquad
\frac{\partial L}{\partial \mathbf{b}^{(l)}} = \boldsymbol\delta^{(l)},
\end{aligned}
$$

donde $\odot$ es el producto elemento a elemento. Cuando la salida es una softmax con entropía cruzada, o una sigmoide con entropía cruzada
binaria, el error de la última capa es directamente $\mathbf{p} - \mathbf{y}$ o $\sigma(s) - y$, sin multiplicar por la derivada de la activación.
En un minilote de $B$ ejemplos, la pérdida es el promedio $L = \tfrac{1}{B}\sum_{n=1}^{B} \ell_n$, y el gradiente de cada parámetro es el
promedio de los gradientes de los ejemplos. Las capas convolucionales, la batch normalization y la celda recurrente aplican la misma regla de la cadena con sus propias
derivadas.

**Ejemplo numérico hecho a mano.** Sea una sola neurona lineal con pérdida $L = (wx + b - t)^2$, con $w = 1{,}5$, $x = 2$, $b = 0{,}5$ y
objetivo $t = 7$. Paso hacia adelante: $\hat y = wx + b = 1{,}5 \cdot 2 + 0{,}5 = 3{,}5$ y $L = (3{,}5 - 7)^2 = 12{,}25$. Paso hacia atrás, con
$\partial L/\partial \hat y = 2(\hat y - t) = -7$:

$$
\frac{\partial L}{\partial w} = 2(\hat y - t)\,x = -7 \cdot 2 = -14, \qquad
\frac{\partial L}{\partial b} = 2(\hat y - t) = -7.
$$

Un paso de descenso por gradiente con $\eta = 0{,}05$ da $w \leftarrow 1{,}5 - 0{,}05\cdot(-14) = 2{,}2$ y
$b \leftarrow 0{,}5 - 0{,}05\cdot(-7) = 0{,}85$. La nueva predicción es $\hat y = 2{,}2\cdot 2 + 0{,}85 = 5{,}25$ y la nueva pérdida es
$L = (5{,}25 - 7)^2 = 3{,}0625$: la pérdida baja de $12{,}25$ a $3{,}0625$. Este fragmento de PyTorch obtiene los mismos gradientes con autograd:

```python
import torch
w = torch.tensor(1.5, requires_grad=True)
b = torch.tensor(0.5, requires_grad=True)
x, t = 2.0, 7.0
loss = (w * x + b - t) ** 2
loss.backward()
print(w.grad.item(), b.grad.item())  # -14.0 -7.0
```

El guion completo, con el paso de descenso y la pérdida nueva, da $-14{,}0$, $-7{,}0$ y $3{,}0625$; coincide con la cuenta a mano.
<!-- fuente: alucinaciones/evidencias/JJ-8/ejemplo_backprop.py y ejemplo_backprop_salida.txt -->

**Cómo lo hace PyTorch.** PyTorch construye un grafo de cómputo dinámico mientras ejecuta el paso hacia adelante y lo recorre en sentido
contrario al llamar a `loss.backward()` [@paszke2019]. Esa llamada **acumula** el gradiente en el campo `.grad` de cada parámetro; por eso
cada iteración debe empezar con `optimizer.zero_grad()`. Después, `optimizer.step()` usa los gradientes para actualizar los parámetros.
Las redes de los tres módulos usan este mecanismo. M2 añade precisión mixta (AMP): la pérdida se multiplica por un factor de escala antes
de `backward` para que los gradientes pequeños no se pierdan en media precisión, y los gradientes se dividen por ese factor antes del
paso del optimizador. M1 y M3 entrenan en precisión simple, sin AMP.

### Optimizadores usados

Los optimizadores usan el gradiente $\nabla L(\theta)$ que entrega la retropropagación. Las ecuaciones siguientes son las de la
implementación de PyTorch 2.15.0, la versión del proyecto, y se verificaron contra su código fuente. En todas, $\eta$ es la tasa de
aprendizaje, $\lambda$ el coeficiente de *weight decay* y $t$ el número de paso. Ninguna de las redes usa programador de tasa de aprendizaje: $\eta$ es constante.

**SGD con momento** [@sutskever2013]. Con amortiguamiento $0$ y sin Nesterov, que es la configuración usada:

$$
\begin{aligned}
\mathbf{g}_t &= \nabla L(\theta_{t-1}) + \lambda\,\theta_{t-1}, \\
\mathbf{v}_t &= \mu\,\mathbf{v}_{t-1} + \mathbf{g}_t, \\
\theta_t &= \theta_{t-1} - \eta\,\mathbf{v}_t.
\end{aligned}
$$

En el primer paso PyTorch inicializa el búfer con el gradiente, $\mathbf{v}_1 = \mathbf{g}_1$, lo que equivale a partir de
$\mathbf{v}_0 = \mathbf{0}$. Con $\mu = 0$ se obtiene el descenso por gradiente simple. @sutskever2013 escriben el momento con
$\eta$ dentro de la velocidad ($\mathbf{v}_t = \mu\mathbf{v}_{t-1} - \eta\,\mathbf{g}_t$, $\theta_t = \theta_{t-1} + \mathbf{v}_t$); con
$\eta$ constante, como en este proyecto, las dos formas dan la misma trayectoria.

**Adam con L2 acoplado** [@kingma2015]. El término de decaimiento entra al gradiente, y por tanto pasa por los momentos:

$$
\begin{aligned}
\mathbf{g}_t &= \nabla L(\theta_{t-1}) + \lambda\,\theta_{t-1}, \\
\mathbf{m}_t &= \beta_1 \mathbf{m}_{t-1} + (1-\beta_1)\,\mathbf{g}_t, \qquad
\mathbf{v}_t = \beta_2 \mathbf{v}_{t-1} + (1-\beta_2)\,\mathbf{g}_t^{2}, \\
\hat{\mathbf{m}}_t &= \frac{\mathbf{m}_t}{1-\beta_1^{\,t}}, \qquad
\hat{\mathbf{v}}_t = \frac{\mathbf{v}_t}{1-\beta_2^{\,t}}, \\
\theta_t &= \theta_{t-1} - \eta\,\frac{\hat{\mathbf{m}}_t}{\sqrt{\hat{\mathbf{v}}_t} + \epsilon},
\end{aligned}
$$

con $\mathbf{m}_0 = \mathbf{v}_0 = \mathbf{0}$, el cuadrado y la raíz aplicados elemento a elemento, y $\beta_1$, $\beta_2$ y $\epsilon$ en sus valores por defecto
de PyTorch ($0{,}9$; $0{,}999$; $10^{-8}$) en las cuatro redes que usan Adam o AdamW.

**AdamW (decaimiento desacoplado)** [@loshchilov2019]. PyTorch primero encoge los pesos y luego da el paso de Adam con el gradiente
sin $\lambda$:

$$
\begin{aligned}
\theta_{t-1}' &= \theta_{t-1}\,(1 - \eta\lambda), \\
\mathbf{g}_t &= \nabla L(\theta_{t-1}), \\
\theta_t &= \theta_{t-1}' - \eta\,\frac{\hat{\mathbf{m}}_t}{\sqrt{\hat{\mathbf{v}}_t} + \epsilon},
\end{aligned}
$$

con $\mathbf{m}_t$, $\mathbf{v}_t$, $\hat{\mathbf{m}}_t$ y $\hat{\mathbf{v}}_t$ calculados como en Adam. **No es lo mismo** que L2 en Adam: en Adam con L2 el término $\lambda\theta$ se
suma al gradiente y queda dividido por $\sqrt{\hat{\mathbf{v}}_t}$, de modo que los parámetros con gradientes grandes se regularizan menos
que los de gradientes pequeños. En AdamW el encogimiento es el mismo factor $(1-\eta\lambda)$ para todos los pesos que comparten la tasa de aprendizaje, sin importar el tamaño de su gradiente (en el ajuste fino de M2 la cabeza, con una $\eta$ 4,602 veces mayor, se encoge 4,602 veces más por paso). En SGD sin momento ambas formas
coinciden: $\theta_t = (1-\eta\lambda)\theta_{t-1} - \eta\nabla L$ en los dos casos. Con momento, el término $\lambda\theta$ del L2 se
acumula en $\mathbf{v}_t$, pero nunca se divide por una escala propia de cada parámetro como en Adam.

[[tab:fc-optimizadores]] da el optimizador final de cada red con sus hiperparámetros. M1 y M3 usan Adam con L2 acoplado (no AdamW), y
M2 usa AdamW; la distinción importa porque la misma palabra, «weight decay», designa dos operaciones distintas. Los valores se
redondean a cuatro cifras significativas.

::: tabla fc-optimizadores
Título: Optimizador y sus hiperparámetros finales en cada red
Fuente: `configs/m1/red_secuencial.yaml`, `configs/m1/red_mlp.yaml` y `src/m1_demanda/redes.py` (M1; rama de AN-4 y AN-5, aún no en `main`); `configs/m2/cnn_propia.yaml`, `configs/m2/ajuste_fino.yaml` y `src/m2_conduccion/entrenamiento.py` (M2); `configs/m3/base.yaml` y `src/m3_recomendacion/red.py` (M3). Los valores se leen de las configuraciones finales.

| Módulo y red | Optimizador | $\eta$ | $\beta_1$, $\beta_2$, $\epsilon$ o $\mu$ | $\lambda$ | Notas |
|---|---|---:|---|---:|---|
| M1 `red_gru` | Adam, L2 acoplado | $2{,}965\times10^{-3}$ | $0{,}9$; $0{,}999$; $10^{-8}$ | $1{,}106\times10^{-4}$ | $\lambda = 0$ para el parámetro $\theta_r$ de dispersión por ruta (grupo aparte) |
| M1 `red_mlp` | SGD con momento, L2 acoplado | $7{,}206\times10^{-3}$ | $\mu = 0{,}9$ (fijo en el código) | $1{,}910\times10^{-6}$ | $\lambda = 0$ para $\theta_r$; sin Nesterov |
| M2 CNN propia | AdamW, desacoplado | $1{,}323\times10^{-3}$ | $0{,}9$; $0{,}999$; $10^{-8}$ | $1{,}797\times10^{-4}$ | un solo grupo; el decaimiento alcanza a todos los parámetros entrenables, incluidos los de BN y los sesgos |
| M2 ajuste fino de ResNet-18 | AdamW, desacoplado | $1{,}890\times10^{-4}$ (cuerpo); $8{,}696\times10^{-4}$ (cabeza) | $0{,}9$; $0{,}999$; $10^{-8}$ | $6{,}172\times10^{-5}$ en ambos grupos | lr de la cabeza = $4{,}602 \times$ lr base; todo el cuerpo descongelado |
| M3 red de dos torres | Adam, L2 acoplado | $7{,}434\times10^{-4}$ | $0{,}9$; $0{,}999$; $10^{-8}$ | $3{,}593\times10^{-4}$ | $\lambda$ sobre todos los parámetros (capas densas y embeddings) |
:::
<!-- revisar: Andrés — que el momento 0,9 de SGD en M1 es parte de la definición de la red y no un hiperparámetro buscado, y los valores de M1 de la tabla (rama de AN-4 y AN-5). -->
<!-- revisar: José — que el decaimiento de AdamW alcance también a BN y sesgos sea deliberado (un solo valor de λ sin exclusiones). -->
<!-- revisar: Juan José — que para M3 el texto diga «Adam con L2 acoplado» y no AdamW. -->

### Regularización usada

La regularización reduce el sobreajuste: limita la libertad del modelo o añade ruido controlado al entrenamiento [@goodfellow2016].
[[tab:fc-regularizacion]] resume qué técnica usa cada red.

**L2 acoplado.** Se suma a la pérdida un término de penalización sobre los pesos:

$$
\tilde L(\theta) = L(\theta) + \frac{\lambda}{2}\,\lVert\theta\rVert_2^{2}, \qquad \nabla\tilde L = \nabla L + \lambda\,\theta.
$$

Es el $\lambda\theta_{t-1}$ que las ecuaciones de SGD y de Adam suman al gradiente. Lo usan M1 (GRU con Adam y MLP con SGD) y M3 (Adam).
En M1 el parámetro de dispersión por ruta queda fuera de la penalización.

**Decaimiento desacoplado (AdamW).** El encogimiento $\theta \leftarrow \theta(1-\eta\lambda)$ se aplica fuera del gradiente, como se vio en las
ecuaciones de AdamW. Lo usa M2 en sus dos redes [@loshchilov2019].

**Dropout.** En entrenamiento, cada unidad $h_j$ se apaga con probabilidad $p$ y las que quedan se reescalan
[@srivastava2014]:

$$
m_j \sim \mathrm{Bernoulli}(1-p), \qquad \tilde h_j = \frac{m_j\,h_j}{1-p}.
$$

En evaluación se usa la identidad, $\tilde h_j = h_j$. Esta es la forma «invertida» que implementa `nn.Dropout` de PyTorch (se comprobó: con
$p = 0{,}25$ los valores no apagados valen $1{,}333$ y en evaluación todo pasa sin cambio). Como el factor $1/(1-p)$ ya mantiene la
esperanza de la activación, no hay que reescalar al evaluar. M1 lo aplica tras la ReLU del codificador del MLP, en el decodificador de ambas redes y, en la GRU, entre sus dos capas. M2 lo aplica sobre el vector que
sale del promedio global antes de la capa final. M3 lo aplica tras la ReLU de cada torre. Las probabilidades finales
están en [[tab:fc-regularizacion]].

**«Dropout de id» (M3).** Durante el entrenamiento, con probabilidad $0{,}2$ el identificador de un usuario o de un destino se
reemplaza por el índice $0$, que significa «sin id». Así la red aprende a puntuar sin el embedding de identidad, que es lo que ocurre con perfiles nuevos y destinos
sin historial. El detalle está en la sección de M3.

**Parada temprana** [@prechelt1998]. Se mide una métrica de validación después de cada época. Si $M_e$ es esa métrica en la época $e$, la mejor época es
$e^{*} = \arg\max_e M_e$ (si conviene que crezca) o $\arg\min_e M_e$ (si conviene que decrezca), y se detiene el entrenamiento tras $P$ épocas
seguidas sin una mejora estricta de la métrica. Los tres módulos la usan con criterios distintos:

- M1 mide la pérdida total de validación, con $P = 15$ y un máximo de 200 épocas. No restaura pesos: reentrena desde cero durante $e^{*}$ épocas.
- M2 mide el F1 macro de validación, con $P = 5$ y un máximo de 40 épocas para la CNN propia y 15 para el ajuste fino. Restaura los pesos de la época $e^{*}$.
- M3 mide el NDCG@5 de validación, con $P = 10$ y un máximo de 100 épocas. Restaura los pesos de la época $e^{*}$.

Ninguno usa una mejora mínima: basta con superar estrictamente la mejor marca.

**Batch normalization** [@ioffe2015]. Para cada canal, normaliza con la media $\mu_B$ y la varianza $\sigma_B^2$ del minilote y luego aplica una escala y un
desplazamiento aprendidos $\gamma$ y $\beta$:

$$
\hat x = \frac{x - \mu_B}{\sqrt{\sigma_B^2 + \epsilon}}, \qquad y = \gamma\,\hat x + \beta,
$$

con $\epsilon$ una constante pequeña que evita dividir entre cero.

En evaluación se usan estadísticas móviles acumuladas durante el entrenamiento en lugar de las del minilote. Solo la usa M2: la CNN propia
la aplica tras cada convolución y la ResNet-18 la trae en su arquitectura. Su papel principal es estabilizar el entrenamiento; el efecto
regularizador, por el ruido de las estadísticas del minilote, es secundario.

**Aumento de datos.** Aplica transformaciones aleatorias a las imágenes de entrenamiento y deja las de validación y prueba solo normalizadas.
Equivale a minimizar la pérdida esperada sobre las transformaciones, $\mathbb{E}_{T}\,\ell\bigl(f(T(\mathbf{x})), y\bigr)$, en lugar de la pérdida sobre las imágenes originales.
Solo lo usa el ajuste fino de M2 en su versión «fuerte»: volteo horizontal con probabilidad $0{,}5$, recorte redimensionado con fracción
de área en $[0{,}6;\, 1]$, rotación de hasta $\pm 20^\circ$, y factores de brillo y de contraste elegidos al azar en $[0{,}6;\, 1{,}4]$, con relleno por reflexión. La CNN propia final no usa aumento.

**Recorte de gradiente por norma** [@pascanu2013]. Si la norma del gradiente supera un umbral $c$, se reescala:

$$
\mathbf{g} \leftarrow \mathbf{g}\cdot\min\!\left(1, \frac{c}{\lVert\mathbf{g}\rVert_2}\right).
$$

Lo usa solo M1, con $c = 1{,}0$ y la norma 2 sobre todos los parámetros, entre `backward` y `step`. Es una técnica de estabilización más que de regularización: evita pasos enormes cuando el gradiente se dispara.

::: tabla fc-regularizacion
Título: Técnicas de regularización y de estabilización usadas, por módulo y red, con sus hiperparámetros finales
Fuente: configuraciones finales `configs/m1/red_secuencial.yaml`, `configs/m1/red_mlp.yaml` y `configs/m1/base.yaml` (M1; rama de AN-4 y AN-5, aún no en `main`), `configs/m2/cnn_propia.yaml`, `configs/m2/ajuste_fino.yaml` y `configs/m2/referencia.yaml` (M2), `configs/m3/base.yaml` (M3); código de las redes y del entrenamiento en `src/m1_demanda/redes.py`, `src/m2_conduccion/` y `src/m3_recomendacion/`; `results/data/m2/referencia/busqueda.json` (C de la logística).

| Técnica | Módulos y redes que la usan | Hiperparámetros finales |
|---|---|---|
| L2 acoplado (weight decay en Adam o SGD) | M1 `red_gru` y `red_mlp`; M3 red de dos torres | $\lambda = 1{,}106\times10^{-4}$ (M1 GRU); $1{,}910\times10^{-6}$ (M1 MLP); $3{,}593\times10^{-4}$ (M3) |
| Decaimiento desacoplado (AdamW) | M2 CNN propia y ajuste fino | $\lambda = 1{,}797\times10^{-4}$ (CNN propia); $6{,}172\times10^{-5}$ (ajuste fino) |
| Dropout | M1 `red_mlp` y `red_gru`; M2 CNN propia y ajuste fino; M3 red de dos torres | $p = 0{,}184$ (M1 MLP); $0{,}288$ (M1 GRU); $0{,}264$ (M2 CNN propia); $0{,}234$ (M2 ajuste fino); $0{,}251$ (M3) |
| «Dropout de id» | M3 red de dos torres | probabilidad $0{,}2$ (fija) |
| Parada temprana | M1: pérdida de validación, reentrena con $e^{*}$ épocas. M2: F1 macro de validación, restaura los mejores pesos. M3: NDCG@5 de validación, restaura la mejor época | $P = 15$, máx. 200 (M1); $P = 5$, máx. 40 (CNN propia) o 15 (ajuste fino) (M2); $P = 10$, máx. 100 (M3); sin mejora mínima |
| Batch normalization | M2 CNN propia (tras cada convolución) y ResNet-18 | sin hiperparámetros propios de entrenamiento; estadísticas móviles en evaluación |
| Aumento de datos | M2 ajuste fino (solo entrenamiento); la CNN propia final no lo usa | volteo $p = 0{,}5$; área $[0{,}6;\,1]$; rotación $\pm 20^\circ$; factores de brillo y contraste en $[0{,}6;\,1{,}4]$ |
| Recorte de gradiente por norma | M1 `red_mlp` y `red_gru` | norma 2, umbral $c = 1{,}0$ |
| L2 de la referencia (no es red) | M3 factorización de matrices por mínimos cuadrados alternados; M2 regresión logística | $\lambda = 2{,}104\times10^{-3}$ (M3); $C = 10^{-4}$ (M2) |
:::
<!-- revisar: Andrés — la fila de M1 de la tabla (dropout, parada temprana, recorte de gradiente y weight decay) sale de la rama de AN-4 y AN-5. -->

En la regresión logística de M2, el parámetro $C$ es el inverso de la fuerza de la penalización L2 (menor $C$, más
regularización). Esa referencia y la factorización de M3 no son redes: se incluyen solo como contraste.

Lo que no es común a los tres módulos se explica en la sección de cada módulo: la GRU y las pérdidas de conteo y de pinball, en
«M1 — Redes neuronales para series de tiempo»; la convolución, el *pooling*, la entropía cruzada y Grad-CAM, en «M2 — Conducción
distractiva (imágenes)»; y la entropía cruzada binaria con negativos y la pérdida BPR, en «Red neuronal de dos torres», dentro de
«M3 — Recomendación de destinos».
