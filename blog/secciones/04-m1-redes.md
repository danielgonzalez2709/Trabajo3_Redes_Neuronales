## M1 — Redes neuronales para series de tiempo

<!-- AN-9 (redactor-tecnico, Sonnet) para Andrés. Cuerpo = mensajes principales; el detalle (espacios de búsqueda, los 50 ensayos, capas, derivaciones paso a paso, tablas por ruta y tramo, sensibilidad de calendario) está en el Anexo E. Toda cifra sale de results/data/m1/ (la ruta va en un comentario HTML bajo cada bloque) o de docs/aportes/ ya verificados. Spec de Andrés: docs/spec/partes/andres.md §3.1–§3.7. -->

Esta sección responde a las tareas 6, 7 y 8 del Anexo del enunciado para M1 (redes con ventanas, pérdida de conteo y cuantil alto, origen rodante a 30 días) y a la pregunta de negocio 3 (valor del pronóstico). Las activaciones, la retropropagación, SGD y Adam, el dropout y la parada temprana ya están en los fundamentos comunes (sección 2) y aquí solo se remite a ellos. La demanda que se pronostica es la de las seis series dirigidas descritas en la sección 3 y su traducción a flota es la de la sección 5.

### Pregunta y respuesta corta

**Pregunta.** ¿Una red neuronal (un MLP con ventanas de rezagos o una GRU) pronostica la demanda diaria de pasajeros a 30 días mejor que una regresión con calendario y que el ingenuo estacional, y vale la pena su complejidad para dimensionar flota?

**Respuesta corta.** Con la métrica puntual, sí, pero por poco y con variabilidad. Sobre los 40 orígenes de prueba y 30 semillas, la MASE de la GRU es 1,057 ± 0,045 y la del MLP 1,056 ± 0,048, frente a 1,099 de la regresión con calendario (102 parámetros) y 1,357 del ingenuo estacional; 24 de las 30 semillas de cada red superan a la regresión (`results/data/m1/summary.json`). Las dos redes empatan entre sí. Con los cuantiles altos pasa lo contrario: el pinball del P90 es 123,6 (GRU) y 129,2 (MLP) frente a 109,6 de la regresión, porque P90 y P95 de las redes sobrecubren (cobertura de 0,968 y 0,998 frente al 0,90 y el 0,95 nominales) y el P50 queda bajo (0,340 frente a 0,5). Para decidir flota, la ventaja de la GRU sobre la regresión existe en el pronóstico puntual y en el extremo alto y casi desaparece alrededor del P90 de la regresión; que justifique una red 107 veces más grande y cuatro minutos de entrenamiento por semilla depende de la razón de costos entre un pasajero sin atender y un vehículo-día sobrante, que no tiene cifra oficial.

### Diseño sin fuga

**Partición temporal.** Las fechas son las de la [[tab:m1-redes-particion]] (`results/data/m1/evaluacion/particion.json`). La búsqueda de hiperparámetros y la parada temprana solo ven objetivos hasta 2022-09-30 y se juzgan en 9 orígenes de validación (2022-10-06 a 2022-12-01); el modelo final se reentrena con objetivos hasta 2022-12-31 y se evalúa una sola vez en los 40 orígenes de prueba (2023-03-03 a 2023-12-01). La huella `7b248080…` de la partición coincide con la de las referencias de Camila, así que las redes y las referencias se juzgan sobre los mismos 40 orígenes.

::: tabla m1-redes-particion
Título: Partición temporal de M1 y qué decide cada fase
Fuente: `results/data/m1/evaluacion/particion.json` (`inicio_entrenamiento`, `fin_busqueda`, `fin_entrenamiento`, `origenes_validacion`, `origenes_prueba`) y `docs/spec/partes/andres.md` §3.1 (D1).

| Fase | Objetivos hasta | Orígenes | Qué se decide con ella |
|---|---|---|---|
| Búsqueda y curva | 2022-09-30 (desde 2021-06-01) | 9 de validación, 2022-10-06 … 2022-12-01 (cada 7 días) | Hiperparámetros y mejor época |
| Modelo final | 2022-12-31 | — | Reentrenar con la época elegida |
| Prueba | posterior a 2022-12-31 | 40, 2023-03-03 … 2023-12-01 (cada 7 días) | Solo se informa; no decide nada |
:::

**Origen rodante.** El modelo se ajusta una vez y en cada origen $t_0$ solo entra la historia hasta $t_0$ (sin reentrenar por origen, igual que las referencias). Los 40 orígenes de prueba son todos viernes (`particion.json`) y están separados 7 días, de modo que los pronósticos de 30 días se traslapan: la prueba tiene 1 200 pares (origen, horizonte) por ruta pero solo 303 fechas distintas, cada una pronosticada por entre 1 y 5 orígenes. Por eso las filas no son independientes y la desviación entre semillas mide la variabilidad del entrenamiento, no la de los datos (`summary.json`, `notas`).

**Máscara y escala.** Los días `sin_registro` valen 0 pero no son demanda: llegan al modelo como NaN y quedan fuera de las pérdidas, de las métricas y de la escala de MASE. Desde 2021-06-01 no hay ninguno (`summary.json` y `docs/spec/partes/andres.md` §3.1, D3); el código igual los maneja y está probado. Los días `anomalo` nunca son una entrada; los 2 de train (2021-06-01) sí entran a la pérdida, porque `anomalo` mira la serie completa y la única máscara es `sin_registro`. Los 2 anómalos de prueba (2023-05-21 y 22 en 15759-11001) sí se evalúan.

**Escala de MASE.** Para cada ruta, la media de $|y_t - y_{t-7}|$ sobre los pares de train con ambos valores observados, cortada en `fin_busqueda` al evaluar validación y en `fin_entrenamiento` al evaluar prueba. Es el MAE del ingenuo estacional de 7 días dentro de train; nunca usa datos de prueba.

**Regla 0.9 (conocible en el origen).** El Spec pide que el modelo use solo información conocible 30 días antes. Nosotros la leemos como «conocible **en el origen** del pronóstico», la misma lectura de las referencias de Camila: para el horizonte $h < 30$ eso admite datos fijados con menos de 30 días de antelación. Lo medido: solo 3 días de vacaciones escolares de 52001 (2022-01-03 a 2022-01-05) están en train bajo esa lectura más laxa (`docs/spec/partes/andres.md` §3.1, A7).

**Evidencia escasa del fin de año.** El tramo del 25 al 31 de diciembre de 2023 lo pronostica un solo origen (2023-12-01, $h = 24$ a $30$, 7 fechas): cualquier conclusión sobre temporada alta en prueba descansa en muy pocos orígenes independientes y se lee con ese límite.

**Controles automáticos.** `tests/test_fuga_m1.py` perturba los datos posteriores al origen y los posteriores a `fin` y exige que el pronóstico no cambie; cada red está registrada en las fábricas de esa prueba; la parada temprana vive en `curva_de_aprendizaje`, fuera de `ajustar()`, y hay una red tramposa que valida dentro de `ajustar()` para comprobar que la perturbación la detecta; las 60 redes guardadas se recargaron con la serie truncada en cada origen y reprodujeron las métricas (`docs/spec/partes/andres.md` §3.4b, «Verificado»).

### Fundamentación matemática

Notación: $r$ es la ruta, $t_0$ el origen, $h = 1, \dots, 30$ el horizonte, $y_{r,t}$ la demanda observada, $\hat y$ el pronóstico puntual y $\hat q_\tau$ el cuantil pronosticado de nivel $\tau$.

#### Métricas

**MASE.** Con la escala estacional de periodo 7 de la ruta,

$$
s_r = \frac{1}{n_r}\sum_{t \in \text{train}} \left|y_{r,t} - y_{r,t-7}\right|,
\qquad
\mathrm{MASE}_r = \frac{\operatorname{media}\,|y - \hat y|}{s_r},
\qquad
\mathrm{MASE}_{\text{TODAS}} = \frac{1}{6}\sum_r \mathrm{MASE}_r. \tag{1}
$$

$n_r$ cuenta los pares de train con ambos valores observados. MASE < 1 significa que el error del pronóstico es menor que el del ingenuo estacional dentro de train. El MASE con la diferencia ingenua es de @hyndman2006; la versión con escala estacional es la del texto de @hyndman2021 (no se atribuye a la de 2006). La MASE agregada es el promedio simple de las seis MASE por ruta (`src/m1_demanda/evaluacion.py`, `escala_mase` y `mase`).

**Pérdida cuantílica (pinball).** Con $u = y - \hat q_\tau$,

$$
\rho_\tau(u) = \left(\tau - \mathbf 1[u<0]\right)u = \max\{\tau u,\ (\tau-1)u\},
\qquad
\mathrm{pinball}_\tau = \operatorname{media}\,\rho_\tau(y - \hat q_\tau). \tag{2}
$$

Quedarse corto ($u>0$) pesa $\tau$ y pasarse ($u<0$) pesa $1-\tau$; con $\tau = 0{,}9$ quedarse corto cuesta 9 veces más. La función es la de @koenker1978 y es una puntuación consistente para el cuantil en el sentido de @gneiting2011b (no «propia», que es el término para distribuciones completas).

**Cobertura.** Para un cuantil $\tau$ es la fracción de días con $y \le \hat q_\tau$,

$$
\mathrm{cob}_\tau = \operatorname{media}\,\mathbf 1[\,y \le \hat q_\tau\,]. \tag{3}
$$

La cobertura ideal es $\tau$. Es una definición propia de este trabajo (unilateral, el empate cuenta como cubierto); la idea de contrastar la frecuencia observada con la nominal es la calibración de @gneiting2007. Una cobertura menor que $\tau$ significa faltantes frecuentes (cuantil bajo); mayor que $\tau$, cuantil alto y ancho.

#### Por qué una pérdida de conteo y dos familias

La demanda diaria de una ruta es un conteo no negativo, así que una pérdida cuadrática (que estima la media pero no aprovecha que la variable es un conteo ni que su varianza crece con la media) no es la adecuada y se busca la verosimilitud de un modelo de conteo [@cameron2013]. Se consideran dos, y la búsqueda elige entre ellas.

**Poisson.** Si $Y \sim \text{Poisson}(\mu)$, $P(Y=y) = e^{-\mu}\mu^y/y!$ y la log-verosimilitud negativa por día es

$$
\ell_{\text{P}}(\mu; y) = \mu - y\log\mu + \log y!. \tag{4}
$$

Para un día, su derivada $1 - y/\mu$ se anula en $\mu = y$; sumada sobre $n$ días, $n - \sum_i y_i/\mu$ se anula en $\mu = \bar y$. Tiene $\operatorname{Var}(Y) = \mu$: fija la varianza igual a la media.

**Binomial negativa.** Si se permite que la tasa varíe, $Y \mid \Lambda \sim \text{Poisson}(\Lambda)$ con $\Lambda \sim \text{Gamma}$ de media $\mu$ y forma $k$, al integrar $\Lambda$ resulta una binomial negativa con $\operatorname{E}[Y]=\mu$ y, por la ley de la varianza total,

$$
\operatorname{Var}(Y) = \operatorname{E}[\Lambda] + \operatorname{Var}(\Lambda) = \mu + \frac{\mu^2}{k}. \tag{5}
$$

DeepAR parametriza la binomial negativa con la media $\mu$ y un parámetro de forma $\alpha$, con $\operatorname{Var}(Y)=\mu+\alpha\mu^2$ [@salinas2020, §3.1]. Aquí se usa la dispersión $k = 1/\alpha$, que da $\operatorname{Var}(Y)=\mu+\mu^2/k$: es el mismo modelo reparametrizado. Se comprobó numéricamente que la pmf de DeepAR con $\alpha = 1/k$ coincide con la de (6) (`alucinaciones/evidencias/AN-9/vm_01_fundamentos_salida.txt`). Con $p = k/(k+\mu)$ la pmf es $\Gamma(y+k)/(\Gamma(k)\,y!)\,p^k(1-p)^y$ y su log-verosimilitud negativa es

$$
\ell_{\text{BN}}(\mu, k; y) = \log y! - \log\frac{\Gamma(k+y)}{\Gamma(k)\,k^{y}} - y\log\mu + (k+y)\log\!\left(1+\frac{\mu}{k}\right). \tag{6}
$$

Cuando $k \to \infty$ la varianza tiende a $\mu$ y (6) tiende a (4). La derivación paso a paso está en el [Anexo E](#anexo-e-m1-redes-busqueda-y-fundamentacion-matematica).

**Qué dicen los datos.** La razón entre $\operatorname{Var}(y_t - y_{t-7})/2$ y la media, que para un Poisson independiente sería 1, vale entre 18,4 y 105,9 según la ruta (104,3 en Bogotá–Sogamoso; `results/data/m1/evaluacion/dispersion.json`). Es evidencia de que la varianza es mucho mayor que la media, aunque la razón mezcla también cambios de nivel y estacionalidad y no es una prueba. La búsqueda trató la familia como un hiperparámetro: ganó la **binomial negativa** en el MLP y **Poisson** en la GRU (`hpo_ensayos.json`). En la GRU esto importa menos de lo que parece: con Poisson, $k$ no entra a la pérdida y los cuantiles no salen de la pmf sino de la cabeza de cuantiles entrenada con (2); y con Poisson la pérdida solo fija la media: la varianza que implica (igual a la media) no se usa para nada.

#### El cuantil como minimizador de la pérdida (por qué usar el pinball)

Sea $Y$ con función de distribución $F$ y $L(q) = \operatorname{E}\rho_\tau(Y - q)$. Separando el dominio en $y<q$ y $y\ge q$,
$L(q) = (\tau-1)\int_{-\infty}^{q}(y-q)\,dF + \tau\int_{q}^{\infty}(y-q)\,dF$. Al derivar (los términos de frontera se anulan porque el integrando vale 0 en $y=q$),

$$
L'(q) = -\tau\,\bigl(1-F(q)\bigr) + (1-\tau)\,F(q) = F(q) - \tau. \tag{7}
$$

Se anula en $F(q) = \tau$, y como $L'$ crece con $q$ ese punto es un mínimo: el cuantil $\tau$ minimiza el pinball esperado. Con conteos $F$ salta: $L'(q) = F(q) - \tau$ vale fuera de los saltos y el mínimo es el menor $q$ con $F(q) \ge \tau$ (condición de subgradiente). De otro modo: si $Y$ sigue una Laplace asimétrica con localización $q$, escala fija $\sigma$ y asimetría $\tau$, $f(y)=\tau(1-\tau)\sigma^{-1}\exp\{-\rho_\tau((y-q)/\sigma)\}$ y $P(Y \le q) = \tau$, de modo que minimizar su log-verosimilitud negativa en $q$ es minimizar (2) (`src/m1_demanda/perdidas.py`, `pinball`). No es la log-verosimilitud de una normal.

#### La GRU

El codificador recurrente de `red_gru` usa la convención de `torch.nn.GRU`, que **no** es exactamente la de @cho2014. Con $\sigma$ la sigmoide, $\odot$ el producto elemento a elemento, $\mathbf x_t$ la entrada del día $t$ y $\mathbf h_0 = \mathbf 0$:

$$
\begin{aligned}
\mathbf r_t &= \sigma\!\left(W_{ir}\mathbf x_t + \mathbf b_{ir} + W_{hr}\mathbf h_{t-1} + \mathbf b_{hr}\right) && \text{reinicio}\\
\mathbf z_t &= \sigma\!\left(W_{iz}\mathbf x_t + \mathbf b_{iz} + W_{hz}\mathbf h_{t-1} + \mathbf b_{hz}\right) && \text{actualización}\\
\mathbf n_t &= \tanh\!\left(W_{in}\mathbf x_t + \mathbf b_{in} + \mathbf r_t \odot \left(W_{hn}\mathbf h_{t-1} + \mathbf b_{hn}\right)\right) && \text{candidato}\\
\mathbf h_t &= (1-\mathbf z_t)\odot \mathbf n_t + \mathbf z_t \odot \mathbf h_{t-1} && \text{estado}
\end{aligned} \tag{8}
$$

La variante de @cho2014 aplica la compuerta de reinicio **antes** de la matriz recurrente, $W_{hn}(\mathbf r_t \odot \mathbf h_{t-1})$, y escribe las ecuaciones sin sesgos (los omite por claridad; así lo dice la versión de arXiv:1406.1078, apéndice A.1); en (8) se aplica **después**, $\mathbf r_t \odot (W_{hn}\mathbf h_{t-1} + \mathbf b_{hn})$, y cada compuerta tiene dos sesgos. Son dos variantes de la misma idea y las pruebas del proyecto comparan (8) a mano contra `nn.GRU` (`tests/test_redes_m1.py`). Una capa con $d$ entradas y $u$ unidades tiene $3(ud + u^2 + 2u)$ parámetros: tres bloques (reinicio, actualización, candidato), cada uno con $W_i \in \mathbb R^{u\times d}$, $W_h \in \mathbb R^{u\times u}$ y dos sesgos de largo $u$. Con $d = 4$ y $u = 32$ son 3 648, y con $d = 32$ y $u = 32$ son 6 336: las dos capas suman 9 984 (`results/data/m1/arquitectura/red_gru.json`). La LSTM también estaba en el espacio de la búsqueda (11 de los 25 ensayos secuenciales; los otros 14 fueron GRU) y no fue la elegida; sus ecuaciones están en D8 del Anexo E. Como contexto se toma el último estado oculto de la última capa, $\mathbf c = \mathbf h_L$; entre las dos capas hay dropout.

#### Decodificador, cuantiles sin cruce y pérdida total

Una sola red decodifica los 30 horizontes con los mismos pesos. Para cada día $h$ de un origen:

$$
\mathbf u_h = \bigl[\mathbf c,\ \mathbf e_r,\ (\log e - m)/s,\ \mathbf{cal}_h,\ h/30\bigr],
\qquad
\mathbf z_h = W_2\,\mathrm{Dropout}\bigl(\mathrm{ReLU}(W_1\mathbf u_h + \mathbf b_1)\bigr) + \mathbf b_2 \in \mathbb R^5. \tag{9}
$$

$\mathbf e_r$ es el embedding de la ruta (dimensión 4), $e$ la escala de la ventana (máximo entre 1 y la media de los observados de la ventana; las entradas se dividen por $e$), $m$ y $s$ la media y la desviación de $\log e$ en las ventanas de train, y $\mathbf{cal}_h$ las 13 variables de calendario del día objetivo. La media y los cuantiles son

$$
\mu_h = e\cdot\operatorname{softplus}(z_{h,0}) + \varepsilon,
\qquad
\hat q_{0{,}5} = e\,z_{h,1},\quad
\hat q_{i+1} = \hat q_i + e\,\operatorname{softplus}(z_{h,i+1}), \tag{10}
$$

con $\operatorname{softplus}(x) = \log(1+e^x) \ge 0$ y $\varepsilon = 10^{-6}$. Como cada incremento es no negativo, $\hat q_{0{,}5} \le \hat q_{0{,}75} \le \hat q_{0{,}9} \le \hat q_{0{,}95}$ **por construcción** y los cuantiles no se cruzan. La dispersión por ruta es $k_r = \operatorname{softplus}(\theta_r) + \varepsilon$ y arranca en un $k_0$ calculado con train, de $\operatorname{Var} = \mu + \mu^2/k$ y de la varianza de las diferencias a 7 días: $k_0 = m^2/(\operatorname{Var}(y_t - y_{t-7})/2 - m)$ (si el denominador no es positivo se usa un tope de 1 000). `punto` es la media $\mu_h$ y `q0.5` la mediana de la cabeza de cuantiles: son números distintos y ninguna restricción los ordena. Al pronosticar, los cuantiles se recortan en 0 (`src/m1_demanda/redes.py`).

La pérdida de entrenamiento suma la verosimilitud de conteo y el pinball de los cuatro cuantiles (0,5; 0,75; 0,9; 0,95), promediado sobre los días observados (los NaN no aportan pérdida ni gradiente):

$$
\mathcal L = \ell_{\text{conteo}}(\mu, k; y) + \lambda_q \cdot \frac{1}{4}\sum_{\tau}\mathrm{pinball}_\tau\!\left(\hat q_\tau/e,\ y/e\right),
\qquad \lambda_q = 1. \tag{11}
$$

La verosimilitud va en pasajeros y el pinball en unidades de la escala, para que las rutas sean comparables. $\lambda_q = 1$ es fijo (no se busca). El detalle de la derivación de (6) y del gradiente está en el anexo.

### Modelos

Se entrenan dos redes **globales** (una sola para las seis rutas) con embedding de ruta, no seis redes por ruta. La razón es el tamaño de la muestra: en la partición de búsqueda cada ruta aporta 459 ventanas con la ventana base de 28 días y la red global dispone de 2 754 (`docs/spec/partes/andres.md` §3.3, R1). Entradas del pasado: la ventana de $L$ días con cuatro variables por día (la demanda dividida por la escala, el seno y el coseno de $2\pi\,\text{día de la semana}/7$ y un indicador `especial` de festivo, puente, Semana Santa o fin de año); entradas del futuro: el calendario del día objetivo, conocible por construcción. El MLP aplana la ventana y aplica dos capas $[\text{Linear}, \text{ReLU}, \text{Dropout}]$; la GRU recorre la ventana día por día.

::: tabla m1-redes-modelos
Título: Configuración y tamaño de las dos redes finales (ganadoras de la búsqueda)
Fuente: `results/data/m1/hpo_ensayos.json` (`ganadora.params`), `results/data/m1/arquitectura/red_{mlp,gru}.json` y `results/data/m1/summary.json` (`n_parametros`, `tiempo_busqueda_s`, `tiempo_total_s`). Los tiempos son CPU de un hilo (AMD Ryzen 5 3500U, el equipo de Andrés: la búsqueda y las 30 semillas se corrieron en la misma máquina; el procesador consta en `summary.json` y que la búsqueda usó el mismo equipo es confirmación de Andrés, 1-dic) y suman los procesos.

| | MLP | GRU |
|---|---|---|
| Ensayo ganador | 24 | 24 |
| Ventana $L$ | 56 | 56 |
| Capas × unidades | 2 × 32 | 2 × 32 |
| Embedding de ruta / unidades del decodificador | 4 / 16 | 4 / 16 |
| Pérdida de conteo | binomial negativa | Poisson |
| Optimizador y tasa de aprendizaje | SGD (momento 0,9), $7{,}2\times10^{-3}$ | Adam, $2{,}97\times10^{-3}$ |
| Dropout / decaimiento de pesos $\lambda$ | 0,184 / $1{,}91\times10^{-6}$ | 0,288 / $1{,}11\times10^{-4}$ |
| Parámetros | 9 203 | 10 931 |
| Búsqueda (25 + 15 entrenamientos) | 32 min | 97 min |
| 30 semillas (suma de procesos) | 21 min | 119 min |
:::

<!-- origen: hpo_ensayos.json ganadora (ambas ensayo 24); summary.json tiempo_busqueda_s 1 942,5 y 5 793,9; tiempo_total_s 1 245,7 y 7 115,0; n_parametros 9 203 y 10 931; la ventana base 28 es la de base.yaml y de las pruebas de AN-3, las ganadoras usan 56 -->

La [[tab:m1-redes-modelos]] resume las dos configuraciones ganadoras: la GRU tiene 10 931 parámetros y el MLP 9 203, contra 102 de la regresión con calendario; la [[fig:m1-redes-arquitectura-gru]] y la [[fig:m1-redes-arquitectura-mlp]] muestran flujo, formas y parámetros de cada capa, y el [Anexo E](#anexo-e-m1-redes-busqueda-y-fundamentacion-matematica) trae la cuenta por capa. La ventana base de las pruebas es 28 días; las dos ganadoras de la búsqueda usan 56.

::: figura m1-redes-arquitectura-gru
Título: Diagrama de la arquitectura de la GRU: flujo, capas, formas y parámetros
Fuente: Elaboración propia a partir de results/data/m1/arquitectura/red_gru.json.
![Diagrama de flujo con flechas: pasado entra al codificador recurrente, ruta al embedding y a theta_ruta; contexto, embedding, escala y calendario se unen y pasan al decodificador, que produce mu y cuantiles, y theta_ruta produce k; el total es 10 931 parámetros](figures/m1/m1_redes_arquitectura_gru.png)
:::

<!-- origen: arquitectura/red_gru.json (n_parametros 10931; recurrente 9984) -->

::: figura m1-redes-arquitectura-mlp
Título: Diagrama de la arquitectura de la MLP: flujo, capas, formas y parámetros
Fuente: Elaboración propia a partir de results/data/m1/arquitectura/red_mlp.json.
![Diagrama de flujo con flechas como el de la GRU pero con un codificador de 7 capas (Flatten, dos Linear con ReLU y Dropout); el total es 9 203 parámetros](figures/m1/m1_redes_arquitectura_mlp.png)
:::

<!-- origen: arquitectura/red_mlp.json (n_parametros 9203; primera capa lineal 7200) -->

**Búsqueda.** Se usa Optuna con el muestreador TPE [@bergstra2011; @akiba2019] con semilla 2026, en memoria y sin podado, con 25 ensayos por familia, de los cuales los 10 primeros son de arranque (`hpo_ensayos.json`, `sampler`). El objetivo es la MASE «TODAS» en los 9 orígenes de validación; no se elige con la pérdida. Dos estudios: `mlp` y `secuencial` (GRU o LSTM como hiperparámetro). Los rangos son nuestros, no vienen de la literatura, y están en el Anexo E. Para no elegir por ruido, los 3 mejores de cada familia se reevalúan con 5 semillas y gana la de menor MASE **media**: eso son 25 + 15 = 40 entrenamientos por familia. Se eligió TPE por presupuesto: 25 configuraciones por familia (hasta 97 minutos en CPU con un hilo) no permiten una rejilla sobre 11 hiperparámetros. Se prefirió un modelo **global** a uno por ruta por el tamaño de la muestra y porque el embedding permite compartir estructura entre rutas parecidas.

::: figura m1-redes-busqueda
Título: Búsqueda de hiperparámetros (Optuna, TPE) de las dos familias de redes
Fuente: Elaboración propia a partir de results/data/m1/hpo_ensayos.json.
![Dos paneles, mlp y secuencial, con la MASE de validación de 25 ensayos cada uno, el escalón del mejor hasta cada ensayo, el top 3 reevaluado con barras y la ganadora (ensayo 24) con una estrella](figures/m1/m1_redes_busqueda.png)
:::

<!-- origen: hpo_ensayos.json (ganadora ensayo 24 en ambas: mlp 1,104 ± 0,013; secuencial 1,065 ± 0,021; 32 y 97 min) -->

En las dos familias ganó el ensayo 24: MASE de validación de 1,104 ± 0,013 (MLP) y 1,065 ± 0,021 (GRU), media de 5 semillas [[fig:m1-redes-busqueda]]. Esas cifras son **optimistas** y no se comparan con las de prueba ni con las referencias, porque la época y la configuración se eligen con los mismos 9 orígenes. Las ganadoras superan a su segunda por 0,003 (MLP: 1,104 frente a 1,107; GRU: 1,065 frente a 1,068), menos que la desviación entre semillas: son las elegidas, no necesariamente las mejores. Las dos quedaron en el borde del espacio (ventana 56, embedding 4 y decodificador 16 en ambas; la GRU además con tasa de aprendizaje de 0,00297, tope 0,003, y dropout de 0,288, tope 0,3): el óptimo podría estar fuera. Se decidió no ampliar el espacio después de verlo y se declara.

**Parada temprana.** Cada semilla entrena con un tope de 200 épocas y una paciencia de 15 sobre la pérdida de validación; la época con menor pérdida de validación es la que se usa para reentrenar una red nueva con datos hasta 2022-12-31. Como esa época viene de una curva con 3 meses menos de datos que el reentrenamiento, queda una pequeña inconsistencia que se declara (`summary.json`, `notas`). En la GRU la mejor época de las 30 semillas va de 16 a 57 y en el MLP de 11 a 87 [[fig:m1-redes-curvas-gru]]. La pérdida de validación de estas curvas usa 378 ejemplos con orígenes diarios, no los 9 orígenes de la búsqueda.

::: figura m1-redes-curvas-gru
Título: Curvas de aprendizaje de la GRU: semilla 0 y validación de las 30 semillas
Fuente: Elaboración propia a partir de results/data/m1/curvas/red_gru_seed<k>.json.
![A la izquierda, pérdida de entrenamiento y de validación de la semilla 0 con la mejor época 46 y la parada en la 61; a la derecha, las 30 curvas de validación con su mejor época entre 16 y 57](figures/m1/m1_redes_curvas_gru.png)
:::

<!-- origen: curvas/red_gru_seed0.json (mejor_epoca 46, epoca_parada 61, paciencia 15); mejores épocas de las 30 semillas 16 a 57; MLP 11 a 87 (curvas/red_mlp_seed<k>.json, figura en el Anexo E) -->

En la semilla 0 de la GRU el mínimo de validación está en la época 46 y el entrenamiento se detiene en la 61 [[fig:m1-redes-curvas-gru]]; las curvas del MLP están en el Anexo E.

### Resultados

#### Comparación en prueba

La [[tab:m1-redes-resultados]] compara las cuatro propuestas con las 30 semillas de cada red. La comparación es justa en el sentido del núcleo §6 solo con una salvedad que se declara: las referencias se ajustaron una vez, sin búsqueda; cada red se eligió entre 25 configuraciones con la validación. Además, las referencias ya tenían resultados de prueba conocidos antes de entrenar las redes; ninguna decisión de las redes usó la prueba (`summary.json`, `notas`).

::: tabla m1-redes-resultados
Título: Resultados de prueba de M1: 40 orígenes, 30 semillas por red (media ± desviación muestral entre semillas)
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.TODAS`, `comparacion`, `n_parametros`, `tiempo_busqueda_s`, `tiempo_total_s`). Desviación con $n-1$; la regresión y el ingenuo son deterministas. Las medias de las dos redes salen de las métricas de cada semilla, no de promediar pronósticos.

| Modelo | Parámetros | MASE | MAE (pasajeros/día) | Semillas con MASE < regresión | Presupuesto de búsqueda | Tiempo de búsqueda | 30 semillas (suma) |
|---|---:|---|---:|---:|---|---:|---:|
| GRU (elegida por validación) | 10 931 | 1,057 ± 0,045 [0,976; 1,146] | 407,5 | 24 de 30 | 25 configuraciones, 40 entrenamientos | 97 min | 119 min |
| MLP | 9 203 | 1,056 ± 0,048 [0,976; 1,157] | 419,5 | 24 de 30 | 25 configuraciones, 40 entrenamientos | 32 min | 21 min |
| Regresión con calendario | 102 | 1,099 | 440,8 | — | ninguna | — | 0,6 s |
| Ingenuo estacional | 0 | 1,357 | 547,7 | — | ninguna | — | 0,3 s |
:::

<!-- origen: summary.json modelos.red_gru/red_mlp/regresion_calendario/ingenuo_estacional TODAS.mase (media, desviacion, mejor, peor), TODAS.mae.media, comparacion.redes.<red>.TODAS.n_semillas_mejores = 24, n_configuraciones_busqueda 25, n_entrenamientos_busqueda 40; tiempo_total_s de las referencias 0,555 y 0,258 -->

El RMSE, el MAE por ruta y la desviación y los extremos de cada métrica están en el Anexo E, en la subsección «Métricas completas en prueba». La GRU y el MLP superan a la regresión en MASE y en MAE en promedio, y 24 de 30 semillas de cada una lo hacen, pero con una diferencia pequeña: $1{,}099 - 1{,}057 = 0{,}042$, menos que una desviación entre semillas (0,045 y 0,048) [[tab:m1-redes-resultados]]. Con el mismo criterio de la validación (1,065 frente a 1,104), esperaríamos una ventaja de la GRU sobre el MLP que **no** se repite en prueba: las dos empatan. Sin las semillas 2026 a 2030, que participaron en la elección, la GRU da 1,050 ± 0,042 y el MLP 1,055 ± 0,049 (`summary.json`, `sin_semillas_de_busqueda`): el resultado es el de las 30 semillas y esto es solo sensibilidad. Ambas redes superan con claridad al ingenuo (1,357). La [[fig:m1-redes-cajas-semillas]] muestra la dispersión: la variabilidad entre semillas es comparable a la diferencia con la regresión, así que una sola semilla puede quedar de un lado u otro.

::: figura m1-redes-cajas-semillas
Título: MASE y pinball del P90 de prueba de las 30 semillas de cada red
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y summary.json.
![Dos paneles con cajas de GRU y MLP y sus 30 puntos; la regresión y el ingenuo son líneas horizontales; en el pinball del P90 las medias de las dos redes quedan por encima de la regresión](figures/m1/m1_redes_cajas_semillas.png)
:::

<!-- origen: summary.json (MASE GRU 1,057 ± 0,045, MLP 1,056 ± 0,048, regresión 1,099; pinball P90 media GRU 123,6, MLP 129,2, regresión 109,6); semillas/ con pinball_q0.9 sobre 109,6: GRU 30 de 30, MLP 24 de 30 (verificado con un script; el título de la figura lo cuenta) -->

En MASE las medias de las dos redes quedan por debajo de la regresión; en el pinball del P90 quedan por encima (123,6 y 129,2 frente a 109,6): 30 de 30 semillas de la GRU y 24 de 30 del MLP [[fig:m1-redes-cajas-semillas]].

#### Cuantiles: cobertura y pinball

::: tabla m1-redes-cuantiles
Título: Cobertura y pinball de prueba por cuantil (media de las semillas en las redes)
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.TODAS.cobertura_q*` y `pinball_q*`). La cobertura ideal es el nivel nominal. Pinball en pasajeros por día.

| Modelo | Cob. P50 | Cob. P75 | Cob. P90 | Cob. P95 | Pinball P50 | Pinball P75 | Pinball P90 | Pinball P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GRU | 0,340 | 0,809 | 0,968 | 0,998 | 220,4 | 176,5 | 123,6 | 112,2 |
| MLP | 0,348 | 0,772 | 0,958 | 0,997 | 225,2 | 182,6 | 129,2 | 118,1 |
| Regresión con calendario | 0,475 | 0,707 | 0,877 | 0,939 | 223,2 | 188,5 | 109,6 | 69,1 |
| Ingenuo estacional | 0,533 | 0,734 | 0,871 | 0,934 | 273,9 | 229,6 | 137,3 | 85,8 |
:::

<!-- origen: summary.json modelos.<modelo>.TODAS (cobertura_q0.5, q0.75, q0.9, q0.95; pinball_q0.5 … q0.95) -->

La GRU gana en P50 y P75 y la MLP solo en P75 (en P50, 225,2 frente a 223,2 de la regresión); las dos pierden en P90 y P95 [[tab:m1-redes-cuantiles]]. La amplitud entre el P50 y el P95 es de 2 570 pasajeros en el MLP y de 2 472 en la GRU frente a 917 de la regresión (`docs/spec/partes/andres.md` §3.4b). Los cuantiles altos de las redes son demasiado altos y anchos y el P50 queda bajo (cobertura de 0,340 y 0,348 en lugar de 0,5). **La causa no se ha establecido**: no se probó si se debe a la pérdida, al peso del pinball, al escalado por ventana o a la elección de configuración con MASE puntual; solo se midió el síntoma. Se decidió no recalibrar los cuantiles después de ver la prueba (hacerlo con la prueba sería usarla para ajustar): los resultados quedan como están y el problema se declara.

#### Error por horizonte

::: figura m1-redes-error-horizonte
Título: Error de prueba (MASE) por día del horizonte de las dos redes y de las referencias
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y evaluacion/metricas_<referencia>.parquet.
![MASE por día h de 1 a 30 para GRU, MLP, regresión e ingenuo, con bandas mínimo-máximo de las 30 semillas y cortes en los tramos 1-7, 8-14 y 15-30](figures/m1/m1_redes_error_horizonte.png)
:::

<!-- origen: media de 30 semillas de la GRU y metricas_<ref>.parquet, h = 1 y h = 7; día de la semana de origenes_prueba de evaluacion/particion.json (todos viernes); tramos: summary.json por_tramo (GRU 1,007 / 1,030 / 1,090; MLP 1,010 / 1,038 / 1,084; regresión 1,055 / 1,082 / 1,126; ingenuo 1,260 / 1,317 / 1,417) -->

Por tramo, la MASE sube con el horizonte en todos los modelos: en los días 1 a 7 la GRU tiene 1,007, el MLP 1,010, la regresión 1,055 y el ingenuo 1,260; en los días 15 a 30, 1,090, 1,084, 1,126 y 1,417 (`summary.json`, `por_tramo`). La ventaja de las redes sobre la regresión está en los tres tramos, pero es de 0,04 a 0,05. En la MLP es menor que la desviación entre semillas en los tres tramos; en la GRU solo en los días 15 a 30 (en los días 1 a 7 y 8 a 14 la supera ligeramente: 0,048 frente a 0,041 y 0,052 frente a 0,040). Día a día, la MASE oscila con periodo de siete días: la GRU pasa de 1,119 en $h = 1$ a 1,243 en $h = 7$, y la regresión de 1,336 a 1,420 [[fig:m1-redes-error-horizonte]]. Todos los orígenes de prueba caen en viernes, así que $h$ y el día de la semana van juntos y esa oscilación no es efecto del horizonte por sí solo.

#### Por ruta

::: tabla m1-redes-por-ruta
Título: MASE de prueba por ruta: redes (media ± desviación entre semillas), regresión e ingenuo, y semillas de cada red que superan a la regresión
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.por_ruta.<ruta>.mase` y `comparacion.redes.<red>.por_ruta`).

| Ruta | GRU | Semillas GRU < regresión | MLP | Semillas MLP < regresión | Regresión | Ingenuo |
|---|---|---:|---|---:|---:|---:|
| 11001-15759 (Bogotá → Sogamoso) | 1,482 ± 0,205 | 22 de 30 | 1,737 ± 0,298 | 12 de 30 | 1,630 | 1,850 |
| 11001-76001 (Bogotá → Cali) | 0,732 ± 0,031 | 30 de 30 | 0,747 ± 0,035 | 29 de 30 | 0,819 | 1,080 |
| 15759-11001 (Sogamoso → Bogotá) | 1,124 ± 0,030 | 30 de 30 | 1,135 ± 0,037 | 30 de 30 | 1,395 | 1,675 |
| 52001-52356 (Pasto → Ipiales) | 1,183 ± 0,125 | 0 de 30 | 0,960 ± 0,042 | 24 de 30 | 0,993 | 1,229 |
| 52356-52001 (Ipiales → Pasto) | 0,904 ± 0,075 | 11 de 30 | 0,906 ± 0,054 | 6 de 30 | 0,868 | 1,048 |
| 76001-11001 (Cali → Bogotá) | 0,914 ± 0,030 | 8 de 30 | 0,852 ± 0,014 | 30 de 30 | 0,891 | 1,260 |
:::

<!-- origen: summary.json modelos.<modelo>.por_ruta.<ruta>.mase.media y .desviacion; comparacion.redes.<red>.por_ruta.<ruta>.n_semillas_mejores -->

La mejora no es uniforme [[tab:m1-redes-por-ruta]]. La GRU gana a la regresión en 30 de 30 semillas en Bogotá → Cali y en Sogamoso → Bogotá y en 22 de 30 en Bogotá → Sogamoso; pierde en Pasto → Ipiales (0 de 30) y, en Ipiales → Pasto y Cali → Bogotá (11 y 8 de 30), la regresión es mejor en la mayoría de las semillas. El MLP gana en cuatro rutas (Bogotá → Cali, Sogamoso → Bogotá, Pasto → Ipiales y Cali → Bogotá) y pierde en Bogotá → Sogamoso (12 de 30 semillas mejores) y en Ipiales → Pasto (6 de 30). Bogotá → Sogamoso es la ruta con mayor error y mayor dispersión entre semillas (desviación de 0,205 en la GRU y 0,298 en el MLP); es la del cambio de régimen del tránsito de noviembre de 2022 descrito en la sección 3, y las redes y la regresión la subestiman en los 10 meses de prueba (`docs/spec/partes/andres.md` §3.4b). La [[fig:m1-redes-mase-por-ruta]] lo muestra con la dispersión entre semillas; el pronóstico a 30 días de la semilla 0 desde el último origen está en la [[fig:m1-redes-pronostico-vs-real]].

::: figura m1-redes-mase-por-ruta
Título: MASE de prueba por ruta: dispersión entre semillas y regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y summary.json.
![Cajas de GRU y MLP por ruta con la regresión como marca; Bogotá a Sogamoso es la ruta con mayor dispersión y error](figures/m1/m1_redes_mase_por_ruta.png)
:::

<!-- origen: semillas/red_gru_seed<k>.json por_ruta (mediana 1,456 en 11001-15759) y summary.json (regresión 1,630) -->

En Bogotá → Sogamoso la mediana de la GRU es 1,456 frente a 1,630 de la regresión, pero con la mayor dispersión [[fig:m1-redes-mase-por-ruta]].

::: figura m1-redes-pronostico-vs-real
Título: Pronóstico a 30 días de la GRU (semilla 0) desde el origen 2023-12-01, por ruta, con la regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet, semillas/red_gru_seed0.json, summary.json y data/processed/m1/.
![Seis paneles, uno por ruta, con 60 días de demanda real, el pronóstico puntual de la GRU, su banda P50 a P90, el P95 y el puntual de la regresión; el fin de año está sombreado y en Bogotá a Sogamoso la demanda real supera el P95 en 2 de los 30 días](figures/m1/m1_redes_pronostico_vs_real.png)
:::

<!-- origen: semillas/red_gru_seed0.json (MASE 1,116; cobertura P90 0,933 y P95 0,994; por_ruta: menor cobertura del P90 0,723 en 11001-15759), summary.json (media 1,057; cobertura media 0,968 y 0,998; regresión 1,099); días sobre el P95 en 11001-15759: pred_test_red_gru.parquet, origen 2023-12-01 (2 de 30) -->

La semilla 0, la que usa la app, tiene una MASE de prueba de 1,116, **peor** que la regresión con calendario (1,099) aunque la media de las 30 semillas es 1,057. En conjunto el P90 y el P95 sobrecubren (0,933 y 0,994 en la semilla 0; 0,968 y 0,998 en la media), con bandas altas y anchas, pero no en todas las rutas: en Bogotá → Sogamoso la cobertura del P90 de la semilla 0 es 0,723 y la demanda real supera el P95 en 2 de los 30 días de este origen [[fig:m1-redes-pronostico-vs-real]]. Más figuras de la prueba completa, la dispersión del pronóstico contra lo observado y los tres peores pronósticos están en el Anexo E.

#### Temporada alta

El Anexo del enunciado pide al menos una temporada alta en prueba. La de fin de año 2023 (días `fin_de_anio` desde el 10 de diciembre, definición de la sección 5) está en prueba solo hasta el 31 de diciembre: 22 fechas, pronosticadas por 4 orígenes. La [[tab:m1-redes-temporada]] compara el MAE de los modelos sobre esas fechas con la semilla 0 de cada red.

::: tabla m1-redes-temporada
Título: Fin de año 2023 en prueba (10 al 31 de diciembre): MAE y cobertura del P90 de la semilla 0 de cada red, la regresión y el ingenuo
Fuente: Cálculo propio sobre `results/data/m1/pred_test_{red_gru,red_mlp,regresion_calendario,ingenuo_estacional}.parquet` (filas con fecha ≥ 2023-12-10; 276 pares origen-ruta-horizonte, 22 fechas, 4 orígenes). Las redes son la semilla 0, no la media.

| Modelo | MAE fin de año (pasajeros/día) | MAE en toda la prueba (misma semilla) | Cobertura del P90 en fin de año |
|---|---:|---:|---:|
| GRU (semilla 0) | 529,9 | 438,2 | 0,967 |
| MLP (semilla 0) | 484,2 | 422,0 | 0,895 |
| Regresión con calendario | 563,4 | 440,8 | 0,819 |
| Ingenuo estacional | 760,3 | 547,7 | 0,736 |
:::

<!-- origen: cálculo propio sobre pred_test_*.parquet (media de |y − punto| y de 1[y ≤ q0.9] sobre fecha ≥ 2023-12-10); MAE de toda la prueba: |y − punto| medio de las 7 200 filas de cada archivo (GRU 438,2; MLP 422,0; regresión 440,8; ingenuo 547,7). El MAE de la GRU semilla 0 (438,2) coincide con el de la figura de predichos contra observados -->

Todos los modelos se equivocan más en fin de año que en toda la prueba (por ejemplo, 529,9 frente a 438,2 en la GRU), y las dos redes quedan por debajo de la regresión (529,9 y 484,2 frente a 563,4) y muy por debajo del ingenuo (760,3), que no conoce el calendario [[tab:m1-redes-temporada]]. La GRU se queda corta en promedio unos 104 pasajeros por día en esas fechas (sesgo de −104,1, calculado de las mismas filas) y su cobertura del P90 (0,967) es la de un cuantil alto y ancho. Son 22 fechas y 4 orígenes traslapados: sirve para ver el orden de magnitud, no para concluir una diferencia estadística. El pronóstico desde el origen 2023-12-01 de la [[fig:m1-redes-pronostico-vs-real]] muestra el fin de año sombreado.

### Valor del pronóstico (pregunta de negocio 3)

Cada viernes de la prueba la empresa haría un plan de flota para 30 días con `dimensionar()` (sección 5); hay 40 planes. Se comparan el pronóstico puntual y el P90, la GRU (la mejor red por validación, `mejor_red.json`) y la regresión con calendario. Se miden dos errores: **pasajeros sin atender (B)**, los que suben en el origen por encima de la capacidad del plan a la ocupación objetivo, $\sum \max(0,\, f\,y - \text{despachos}\cdot \mathrm{cap}\cdot\rho_r)$; y **vehículos-día sobrantes**, los del plan por encima de los necesarios, por corredor y día. Como dato aparte se cuentan los pasajeros sin silla (A), con el bus lleno al 100 %. Los 40 planes se traslapan (una fecha aparece hasta en cinco), de modo que los totales no son pasajeros distintos de 2023.

::: tabla m1-redes-valor
Título: Pasajeros sin atender y vehículos-día sobrantes por plan de 30 días, según el modelo y la opción
Fuente: `results/data/m1/valor_pronostico/resumen.json` (promedio por plan de 40). GRU: media de 30 semillas. La regresión es determinista.

| Modelo | Opción | Sin atender (B) | Sin silla (A) | Vehículos-día sobrantes | Vehículos-día faltantes |
|---|---|---:|---:|---:|---:|
| GRU (mejor red) | puntual | 15 820 | 63 | 242 | 411 |
| GRU (mejor red) | P90 | 863 | 0 | 1 666 | 36 |
| Regresión con calendario | puntual | 20 845 | 86 | 245 | 474 |
| Regresión con calendario | P90 | 3 789 | 1 | 1 041 | 76 |
:::

<!-- origen: docs/aportes/valor_pronostico_m1.md (tabla m1-valor-principal), que cita results/data/m1/valor_pronostico/resumen.json; verificado por recálculo independiente en alucinaciones/evidencias/AN-7/ -->

Cada plan necesita en promedio 5 188 vehículos-día y se estima que 277 775 pasajeros suben en el origen (`resumen.json`). Entre las 30 semillas de la GRU, el total de los 40 planes con el puntual es de 632 790 ± 100 828 pasajeros sin atender y 9 665 ± 1 920 vehículos-día sobrantes; con el P90, 34 537 ± 15 162 y 66 644 ± 6 561.

**¿Pronóstico puntual o cuantil alto?** Con el puntual quedan más pasajeros por encima de la ocupación planeada y sobran pocos vehículos (242 vehículos-día por plan en la GRU, el 4,7 % de los necesarios); con el P90 pasa lo contrario. En la GRU, pasar del puntual al P90 evita unos 14 956 pasajeros sin atender por plan a cambio de 1 424 vehículos-día sobrantes más [[tab:m1-redes-valor]].

**¿Cómo cambia la decisión con el costo relativo?** No hay costos con fuente oficial, así que se usa la razón $r$ = costo de un pasajero sin atender sobre costo de un vehículo-día sobrante, y el costo es $r\times B + \text{sobrantes}$ (los faltantes no entran). El P90 de la GRU cuesta menos que su puntual cuando $r > 0{,}095$ (0,098 ± 0,021 entre semillas); en la regresión, cuando $r > 0{,}047$. Entre todas las opciones de la GRU (media de 30 semillas), la más barata es el P50 si $r < 0{,}011$; el puntual entre 0,011 y 0,037; el **P75** entre 0,037 y 0,212; el P90 entre 0,212 y 2,19, y el P95 después. Esos límites cambian con la semilla (P90 desde 0,223 ± 0,064); estas cifras de cruces y de dispersión entre semillas salen de la verificación independiente de AN-7 (`alucinaciones/evidencias/AN-7/`), no de `resumen.json`. El $r$ por defecto de `operacion.yaml` (1,0) es un supuesto sin cifra oficial; con él, la opción más barata de la GRU es el P90 en 29 de 30 semillas, y con la semilla 0, la de la app, el P95 (`docs/aportes/valor_pronostico_m1.md`).

::: figura m1-valor-curva-costo
Título: Costo de planear con el pronóstico puntual o con el P90 según la razón de costos r
Fuente: Elaboración propia a partir de results/data/m1/valor_pronostico/curva_costo.csv y resumen.json.
![Costo total contra r en escala logarítmica para la GRU y la regresión, con el puntual y el P90, y los cruces r*](figures/m1/m1_valor_curva_costo.png)
:::

<!-- origen: valor_pronostico/curva_costo.csv y resumen.json (cruces) -->

La [[fig:m1-valor-curva-costo]] muestra el costo contra $r$ con los cruces $r^*$.

**¿Justifica la red su complejidad en términos operativos?** El P90 de la GRU cubre 0,968 y el de la regresión 0,877, así que los dos «P90» no son comparables por el rótulo y se usa la frontera de sobrantes contra sin atender [[fig:m1-valor-frontera]].

::: figura m1-valor-frontera
Título: Frontera entre vehículos-día sobrantes y pasajeros sin atender, por modelo y opción
Fuente: Elaboración propia a partir de results/data/m1/valor_pronostico/resumen.json.
![Frontera en ejes logarítmicos de la regresión, el ingenuo, la GRU y la MLP, con un marcador por opción](figures/m1/m1_valor_frontera.png)
:::

<!-- origen: valor_pronostico/resumen.json (frontera) -->

- **A igual número de vehículos sobrantes**, en el P75 las 30 semillas de la GRU dejan menos pasajeros sin atender que la frontera de la regresión; en el puntual y el P90 solo 15 y 7 semillas caen en el rango de sobrantes de la regresión (y en todas la GRU queda por debajo); en el P50 y el P95 no hay comparación posible.
- **Alrededor del P90 de la regresión las dos empatan:** los puntos de la regresión contra la frontera de la GRU dejan a la GRU por debajo en 30 semillas en el puntual, el P50 y el P75, en 29 en el P95 y en solo 19 de 30 en el P90.
- **Cada modelo con su opción más barata**, la GRU cuesta menos en 30 de 30 semillas para $r = 0{,}047$, $0{,}1$ y $1$, pero en 22 de 30 para $r \approx 0{,}16$. Con la opción más barata de la curva media de la GRU (la misma para todas las semillas), su costo medio es casi igual al de la regresión cerca de $r = 0{,}215$ (razón 0,998). Treinta semillas no son 30 pruebas independientes: son la misma demanda y miden el azar del entrenamiento.

**Complejidad.** La GRU tiene 10 931 parámetros y la regresión 102. Elegir la GRU (25 configuraciones) costó 97 minutos y entrenar una vez, unos 4 minutos; la regresión se ajusta en 0,6 segundos y no tuvo búsqueda ni selección en validación. La semilla 0 de la GRU, la de la app, no es la media: deja 794 835 pasajeros sin atender con el puntual y 77 806 con el P90, y su cruce $r^*$ es 0,066 (`docs/aportes/valor_pronostico_m1.md`).

**Respuesta.** En estos datos la red baja la frontera en el tramo del puntual al P75 y en el extremo alto, y alrededor del P90 de la regresión la ventaja casi desaparece: entre $r = 0{,}15$ y $0{,}25$ el costo medio de la GRU, con la opción más barata de la curva media (la misma para todas las semillas), es de 92 % a 100,3 % del de la regresión. La mejor opción de la GRU es el P75 para $r$ entre 0,037 y 0,21; su P90, que sobrecubre, es la más barata solo desde $r = 0{,}21$. Que la ventaja justifique una red cien veces más grande y su mantenimiento depende de $r$, y $r$ no tiene una cifra oficial. La decisión práctica es esa y no hay una sola respuesta.

### Limitaciones y aprendizajes

**Limitaciones.**

- **Prueba corta y traslapada.** 303 fechas distintas, 40 orígenes semanales con horizonte de 30 días y todos viernes: la desviación entre semillas mide el azar del entrenamiento, no la variabilidad de los datos, y las diferencias de 0,04 en MASE no tienen una prueba de significancia independiente.
- **Elección con validación corta y optimista.** 9 orígenes de validación; la MASE de validación es optimista (la época y la configuración se eligen sobre ellos); además, 4 configuraciones del prototipo y 2 de AN-3 se miraron en validación antes de la búsqueda (`docs/spec/partes/andres.md` §3.3). La ganadora supera a la segunda por menos que el ruido.
- **Espacio de búsqueda con óptimos en el borde** y sin ampliar. Las dos ganadoras quedaron en el límite de varios rangos (ventana 56, embedding 4 y decodificador 16; la GRU, además, con tasa de aprendizaje 0,00297 de un tope de 0,003 y dropout 0,288 de un tope de 0,3), así que el óptimo podría estar fuera. Se decidió el 30-nov no ampliar el espacio después de verlo, para no reabrir la búsqueda con la prueba ya vista; es una limitación declarada, no un resultado. Las MASE de validación de la búsqueda pueden ser algo peores que las de un espacio mayor.
- **Cuantiles altos sin calibrar.** P90 y P95 sobrecubren y el P50 queda bajo; la causa no está establecida y no se recalibró tras ver la prueba. En Bogotá → Sogamoso el P90 de la GRU cubre 0,887 (media de semillas) y 0,723 con la semilla 0.
- **Cambio de régimen en 11001-15759.** El tránsito sube desde noviembre de 2022; los modelos lo subestiman y es la ruta de mayor error y dispersión.
- **Semilla exportada.** La semilla 0 (MASE 1,116) no es la media y está por debajo de la regresión; la app muestra un pronóstico, no «el» pronóstico de la GRU.
- **Evidencia del fin de año.** Un solo origen pronostica del 25 al 31 de diciembre de 2023 ($h = 24$ a $30$).
- **Demanda censurada y costos supuestos.** La demanda observada no registra a quien no encontró silla; la razón $r$ del valor del pronóstico es un supuesto.
- **Atribución de causas.** Lo que se dice del cambio de régimen o de la sobrecobertura son interpretaciones del equipo; solo se midió el síntoma.

**Aprendizajes.**

1. Con una prueba de 303 fechas y 30 semillas, una ventaja de 0,04 de MASE (4 %) es del orden de la variabilidad entre semillas: reportar medias y dispersión, no la mejor semilla.
2. Una red de más de 9 000 parámetros solo supera a una regresión de 102 con calendario por un margen pequeño en MASE (1,057 frente a 1,099); la propia regresión con calendario ya baja la MASE del ingenuo de 1,357 a 1,099. No se probó cuánto aporta cada entrada a la red, solo cómo responde a apagarlas (Anexo E).
3. La MASE de validación elegida sobre 9 orígenes no predijo la ventaja de la GRU sobre el MLP en prueba (1,065 frente a 1,104 en validación; 1,057 frente a 1,056 en prueba).
4. Un buen error puntual no garantiza buenos cuantiles: el pinball del P90 y el P95 empeoró frente a la regresión, y esto se vio solo al evaluar los cuantiles, no con la MASE.
5. El valor de un pronóstico se juzga con la decisión, no con la métrica: el mejor punto de operación (P75 para $r$ entre 0,037 y 0,212) no era ni el puntual ni el P90.
6. Un modelo global con embedding de ruta no resuelve una ruta con cambio de régimen.
7. La semilla que se exporta a la app puede ser peor que la media (1,116 frente a 1,057) y hay que decirlo en el propio pronóstico.
8. Fijar la regla de elección (qué modelo se exporta) con validación, por escrito y antes de ver la prueba, evita decidir con la prueba; las comparaciones con las referencias se declaran asimétricas (las referencias no tuvieron búsqueda).

Las derivaciones completas, las 50 configuraciones probadas, la cuenta de parámetros por capa, los resultados por tramo y la sensibilidad al calendario están en el [Anexo E](#anexo-e-m1-redes-busqueda-y-fundamentacion-matematica).
