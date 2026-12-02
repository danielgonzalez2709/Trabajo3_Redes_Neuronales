### Anexo E. M1: redes, búsqueda y fundamentación matemática

<!-- AN-9 (redactor-tecnico, Sonnet) para Andrés. Detalle de la sección «M1 — Redes neuronales para series de tiempo». Toda cifra sale de results/data/m1/ (la ruta va en la fuente de cada tabla o figura) o de configs/m1/hpo.yaml para los rangos del espacio. -->

#### Espacio de búsqueda

La [[tab:m1-redes-espacio]] lista el espacio de la búsqueda (Optuna con TPE, semilla 2026, MASE «TODAS» de validación como objetivo, 25 ensayos por familia). Los rangos son elegidos por el equipo y no vienen de la literatura; la tasa de aprendizaje depende del optimizador.

::: tabla m1-redes-espacio
Título: Espacio de búsqueda de hiperparámetros de las redes de M1
Fuente: `configs/m1/hpo.yaml` (`busqueda.espacio`) y `results/data/m1/hpo_ensayos.json` (`familias.<familia>.sampler`). «log» = escala logarítmica.

| Hiperparámetro | MLP | Secuencial (GRU o LSTM) |
|---|---|---|
| Tipo de celda | no aplica | {GRU, LSTM} |
| Ventana $L$ (días) | {14, 28, 56} | {14, 28, 56} |
| Capas del codificador | {1, 2, 3} | {1, 2} |
| Unidades del codificador | {16, 32, 64, 128} | {16, 32, 64} |
| Dimensión del embedding de ruta | {2, 3, 4} | {2, 3, 4} |
| Unidades del decodificador | {16, 32, 64} | {16, 32, 64} |
| *Dropout* | [0; 0,3] | [0; 0,3] |
| Decaimiento de pesos $\lambda$ | [1e-6; 1e-2] log | [1e-6; 1e-2] log |
| Optimizador | {Adam, SGD} | {Adam, SGD} |
| Tasa de aprendizaje, Adam | [1e-4; 3e-3] log | [1e-4; 3e-3] log |
| Tasa de aprendizaje, SGD | [1e-3; 1e-1] log | [1e-3; 1e-1] log |
| Pérdida de conteo | {binomial negativa, Poisson} | {binomial negativa, Poisson} |
| Ensayos / de arranque / semillas de la reevaluación | 25 / 10 / 5 | 25 / 10 / 5 |
:::

Fijos en `configs/m1/base.yaml`: lote de 64, tope de 200 épocas, paciencia de 15, recorte de la norma del gradiente en 1,0, peso del pinball $\lambda_q = 1$ y cuantiles 0,5; 0,75; 0,9 y 0,95. El muestreador es TPE multivariado, sin podado, en memoria y con un hilo (`hpo_ensayos.json`, `sampler`). Ningún ensayo falló ni agotó las 200 épocas.

#### Los 50 ensayos

La [[tab:m1-redes-ensayos-mlp]] y la [[tab:m1-redes-ensayos-sec]] dan los 25 ensayos de cada familia; «BN» es binomial negativa, «Emb.» la dimensión del embedding, «Dec.» las unidades del decodificador y $\lambda$ el decaimiento de pesos. La MASE de validación es optimista y solo ordena configuraciones entre sí. El ensayo ganador de cada familia es el **24** y se marca en negrita.

::: tabla m1-redes-ensayos-mlp
Título: Los 25 ensayos de la familia MLP: configuración y MASE de validación
Fuente: `results/data/m1/hpo_ensayos.json` (`familias.mlp.ensayos[].params` y `valor`). Una semilla (2026) por ensayo; tasa de aprendizaje y $\lambda$ a tres cifras significativas.

| Ensayo | Celda | Capas × unidades | Ventana | Emb. | Dec. | Optimizador | Tasa | Dropout | $\lambda$ | Pérdida | MASE val. |
|---:|---|---|---:|---:|---:|---|---:|---:|---:|---|---:|
| 0 | MLP | 3 × 16 | 56 | 4 | 32 | adam | 2,09$\times10^{-3}$ | 0,235 | 1,62$\times10^{-5}$ | Poisson | 1,144 |
| 1 | MLP | 2 × 32 | 56 | 4 | 32 | sgd | 1,41$\times10^{-2}$ | 0,156 | 7,38$\times10^{-5}$ | BN | 1,089 |
| 2 | MLP | 3 × 64 | 56 | 4 | 32 | adam | 9,50$\times10^{-4}$ | 0,196 | 9,66$\times10^{-3}$ | BN | 1,143 |
| 3 | MLP | 3 × 128 | 28 | 2 | 16 | sgd | 3,02$\times10^{-2}$ | 0,246 | 1,01$\times10^{-3}$ | BN | 1,114 |
| 4 | MLP | 3 × 128 | 14 | 2 | 64 | adam | 8,88$\times10^{-4}$ | 0,091 | 5,36$\times10^{-3}$ | Poisson | 1,170 |
| 5 | MLP | 3 × 64 | 28 | 2 | 64 | sgd | 8,56$\times10^{-3}$ | 0,266 | 2,53$\times10^{-3}$ | BN | 1,137 |
| 6 | MLP | 2 × 32 | 56 | 2 | 16 | sgd | 2,15$\times10^{-3}$ | 0,248 | 3,95$\times10^{-4}$ | BN | 1,135 |
| 7 | MLP | 2 × 128 | 56 | 4 | 32 | adam | 2,74$\times10^{-4}$ | 0,103 | 5,50$\times10^{-4}$ | BN | 1,108 |
| 8 | MLP | 2 × 64 | 14 | 3 | 16 | adam | 1,97$\times10^{-4}$ | 0,007 | 6,62$\times10^{-3}$ | BN | 1,107 |
| 9 | MLP | 1 × 32 | 56 | 2 | 64 | sgd | 2,56$\times10^{-3}$ | 0,126 | 5,92$\times10^{-5}$ | BN | 1,180 |
| 10 | MLP | 2 × 32 | 56 | 3 | 32 | sgd | 8,15$\times10^{-2}$ | 0,016 | 1,47$\times10^{-4}$ | BN | 1,123 |
| 11 | MLP | 1 × 64 | 14 | 3 | 16 | adam | 1,20$\times10^{-4}$ | 0,024 | 6,09$\times10^{-3}$ | BN | 1,095 |
| 12 | MLP | 1 × 64 | 14 | 3 | 16 | adam | 1,17$\times10^{-4}$ | 0,124 | 5,53$\times10^{-4}$ | Poisson | 1,162 |
| 13 | MLP | 1 × 64 | 14 | 4 | 16 | adam | 4,28$\times10^{-4}$ | 0,010 | 2,62$\times10^{-5}$ | BN | 1,136 |
| 14 | MLP | 1 × 64 | 14 | 3 | 32 | adam | 2,99$\times10^{-3}$ | 0,051 | 6,08$\times10^{-4}$ | BN | 1,125 |
| 15 | MLP | 2 × 32 | 56 | 4 | 32 | sgd | 1,35$\times10^{-2}$ | 0,117 | 1,13$\times10^{-5}$ | BN | 1,101 |
| 16 | MLP | 1 × 64 | 14 | 2 | 16 | adam | 1,08$\times10^{-4}$ | 0,130 | 8,92$\times10^{-3}$ | BN | 1,177 |
| 17 | MLP | 1 × 64 | 14 | 3 | 16 | adam | 6,37$\times10^{-4}$ | 0,153 | 2,14$\times10^{-5}$ | BN | 1,111 |
| 18 | MLP | 1 × 64 | 14 | 3 | 16 | adam | 1,48$\times10^{-3}$ | 0,198 | 1,31$\times10^{-6}$ | BN | 1,104 |
| 19 | MLP | 1 × 32 | 56 | 4 | 32 | sgd | 8,51$\times10^{-2}$ | 0,207 | 1,89$\times10^{-4}$ | BN | 1,133 |
| 20 | MLP | 1 × 64 | 14 | 3 | 16 | adam | 2,26$\times10^{-4}$ | 0,063 | 1,07$\times10^{-6}$ | BN | 1,091 |
| 21 | MLP | 1 × 64 | 14 | 4 | 16 | adam | 2,02$\times10^{-4}$ | 0,053 | 1,18$\times10^{-6}$ | BN | 1,131 |
| 22 | MLP | 1 × 64 | 28 | 3 | 16 | adam | 3,02$\times10^{-4}$ | 0,043 | 1,36$\times10^{-3}$ | BN | 1,154 |
| 23 | MLP | 1 × 64 | 14 | 2 | 16 | adam | 1,57$\times10^{-4}$ | 0,051 | 1,13$\times10^{-4}$ | BN | 1,186 |
| **24** | MLP | 2 × 32 | 56 | 4 | 16 | sgd | 7,21$\times10^{-3}$ | 0,184 | 1,91$\times10^{-6}$ | BN | 1,084 |
:::

::: tabla m1-redes-ensayos-sec
Título: Los 25 ensayos de la familia secuencial: configuración y MASE de validación
Fuente: `results/data/m1/hpo_ensayos.json` (`familias.secuencial.ensayos[].params` y `valor`). Una semilla (2026) por ensayo; tasa de aprendizaje y $\lambda$ a tres cifras significativas.

| Ensayo | Celda | Capas × unidades | Ventana | Emb. | Dec. | Optimizador | Tasa | Dropout | $\lambda$ | Pérdida | MASE val. |
|---:|---|---|---:|---:|---:|---|---:|---:|---:|---|---:|
| 0 | GRU | 2 × 64 | 56 | 4 | 32 | adam | 2,09$\times10^{-3}$ | 0,235 | 1,62$\times10^{-5}$ | Poisson | 1,091 |
| 1 | LSTM | 1 × 16 | 56 | 4 | 32 | sgd | 1,41$\times10^{-2}$ | 0,156 | 7,38$\times10^{-5}$ | BN | 1,117 |
| 2 | GRU | 1 × 32 | 56 | 4 | 32 | adam | 9,50$\times10^{-4}$ | 0,196 | 9,66$\times10^{-3}$ | BN | 1,121 |
| 3 | LSTM | 2 × 64 | 28 | 2 | 16 | sgd | 3,02$\times10^{-2}$ | 0,246 | 1,01$\times10^{-3}$ | BN | 1,170 |
| 4 | GRU | 1 × 64 | 14 | 2 | 64 | adam | 8,88$\times10^{-4}$ | 0,091 | 5,36$\times10^{-3}$ | Poisson | 1,224 |
| 5 | LSTM | 1 × 32 | 28 | 2 | 64 | sgd | 8,56$\times10^{-3}$ | 0,266 | 2,53$\times10^{-3}$ | BN | 1,081 |
| 6 | LSTM | 1 × 16 | 56 | 2 | 16 | sgd | 2,15$\times10^{-3}$ | 0,248 | 3,95$\times10^{-4}$ | BN | 1,130 |
| 7 | LSTM | 2 × 64 | 56 | 4 | 32 | adam | 2,74$\times10^{-4}$ | 0,103 | 5,50$\times10^{-4}$ | BN | 1,117 |
| 8 | LSTM | 2 × 32 | 14 | 3 | 16 | adam | 1,97$\times10^{-4}$ | 0,007 | 6,62$\times10^{-3}$ | BN | 1,153 |
| 9 | GRU | 2 × 16 | 56 | 2 | 64 | sgd | 2,56$\times10^{-3}$ | 0,126 | 5,92$\times10^{-5}$ | BN | 1,160 |
| 10 | LSTM | 1 × 32 | 14 | 2 | 64 | sgd | 6,88$\times10^{-2}$ | 0,184 | 7,97$\times10^{-4}$ | BN | 1,110 |
| 11 | GRU | 2 × 64 | 28 | 4 | 32 | adam | 2,77$\times10^{-3}$ | 0,204 | 6,65$\times10^{-6}$ | Poisson | 1,056 |
| 12 | GRU | 2 × 64 | 28 | 3 | 32 | adam | 2,75$\times10^{-3}$ | 0,095 | 1,32$\times10^{-5}$ | Poisson | 1,101 |
| 13 | LSTM | 1 × 32 | 28 | 2 | 64 | sgd | 7,93$\times10^{-3}$ | 0,285 | 2,10$\times10^{-6}$ | BN | 1,098 |
| 14 | LSTM | 1 × 16 | 28 | 3 | 64 | sgd | 1,04$\times10^{-3}$ | 0,265 | 6,25$\times10^{-3}$ | BN | 1,176 |
| 15 | LSTM | 1 × 32 | 14 | 2 | 64 | sgd | 6,70$\times10^{-3}$ | 0,272 | 7,25$\times10^{-3}$ | BN | 1,101 |
| 16 | GRU | 1 × 32 | 28 | 2 | 64 | sgd | 9,98$\times10^{-2}$ | 0,214 | 1,07$\times10^{-5}$ | BN | 1,127 |
| 17 | GRU | 2 × 64 | 28 | 3 | 32 | adam | 1,19$\times10^{-4}$ | 0,156 | 7,63$\times10^{-5}$ | Poisson | 1,141 |
| 18 | GRU | 2 × 64 | 28 | 4 | 32 | sgd | 2,81$\times10^{-2}$ | 0,068 | 8,55$\times10^{-3}$ | Poisson | 1,126 |
| 19 | GRU | 2 × 64 | 28 | 4 | 64 | adam | 5,34$\times10^{-4}$ | 0,201 | 2,32$\times10^{-6}$ | Poisson | 1,126 |
| 20 | GRU | 1 × 64 | 14 | 4 | 32 | adam | 1,35$\times10^{-3}$ | 0,154 | 6,63$\times10^{-6}$ | Poisson | 1,134 |
| 21 | GRU | 2 × 32 | 56 | 4 | 32 | adam | 2,76$\times10^{-3}$ | 0,279 | 2,30$\times10^{-5}$ | Poisson | 1,080 |
| 22 | LSTM | 1 × 32 | 28 | 2 | 64 | sgd | 4,20$\times10^{-3}$ | 0,296 | 7,37$\times10^{-5}$ | Poisson | 1,211 |
| 23 | GRU | 2 × 32 | 56 | 4 | 32 | adam | 2,77$\times10^{-3}$ | 0,282 | 1,44$\times10^{-3}$ | Poisson | 1,079 |
| **24** | GRU | 2 × 32 | 56 | 4 | 16 | adam | 2,97$\times10^{-3}$ | 0,288 | 1,11$\times10^{-4}$ | Poisson | 1,059 |
:::

Poisson, Adam y GRU van confundidos en los ensayos (casi todos los ensayos con Poisson de la familia secuencial usan GRU y Adam), por lo que no se concluye cuál de las tres causa la mejora de esa familia.

#### Reevaluación de los tres mejores con 5 semillas

Para no elegir por ruido, los tres mejores ensayos de cada familia se reentrenan con 5 semillas (2026 a 2030) y gana la de menor MASE media. La [[tab:m1-redes-reevaluacion]] da el resultado; `run_id` 0 debe reproducir el ensayo original y lo hace (`hpo_ensayos.json`; reentrenar desde los YAML con la semilla 2026 reproduce exactamente los dos valores).

::: tabla m1-redes-reevaluacion
Título: Reevaluación con 5 semillas de los tres mejores ensayos de cada familia (MASE de validación)
Fuente: `results/data/m1/hpo_ensayos.json` (`familias.<familia>.top3_reevaluacion`). «Sin `run_id` 0» es la media de las otras cuatro semillas e informa del sesgo de selección; no elige.

| Familia | Ensayo | Configuración | Parámetros | MASE media ± desv. (5 semillas) | Mejor / peor | Sin `run_id` 0 | Mejores épocas |
|---|---:|---|---:|---|---|---:|---|
| mlp | **24** | MLP 2×32; ventana 56; sgd; BN | 9 203 | 1,104 ± 0,013 | 1,084 / 1,117 | 1,109 | 87, 23, 32, 60, 27 |
| mlp | 1 | MLP 2×32; ventana 56; sgd; BN | 10 115 | 1,107 ± 0,019 | 1,089 / 1,129 | 1,111 | 22, 11, 20, 40, 17 |
| mlp | 20 | MLP 1×64; ventana 14; adam; BN | 5 085 | 1,118 ± 0,023 | 1,091 / 1,154 | 1,125 | 55, 73, 31, 68, 60 |
| secuencial | 11 | GRU 2×64; ventana 28; adam; Poisson | 41 283 | 1,068 ± 0,039 | 1,008 / 1,107 | 1,070 | 36, 10, 16, 21, 23 |
| secuencial | **24** | GRU 2×32; ventana 56; adam; Poisson | 10 931 | 1,065 ± 0,021 | 1,046 / 1,096 | 1,066 | 46, 35, 29, 57, 29 |
| secuencial | 23 | GRU 2×32; ventana 56; adam; Poisson | 11 843 | 1,124 ± 0,029 | 1,079 / 1,156 | 1,136 | 31, 25, 13, 13, 14 |
:::

Las ganadoras superan a su segunda por 0,003 (MLP) y 0,003 (GRU) frente a desviaciones entre semillas de 0,013 a 0,039: son «las elegidas», no «las mejores». En la familia secuencial el ensayo 11 (GRU de 2 × 64, 41 283 parámetros) queda empatado en la media con el 24 (1,068 frente a 1,065) y tiene la semilla más baja de todas (1,008); la elección del 24 es la de la regla fijada antes de mirar la prueba. El presupuesto de cada familia es de 25 configuraciones y 40 entrenamientos (25 más 15 de la reevaluación); tardaron 32 minutos (MLP) y 97 (secuencial) (`hpo_ensayos.json`, `presupuesto`).

#### Arquitecturas completas

La [[tab:m1-redes-capas-gru]] y la [[tab:m1-redes-capas-mlp]] dan, capa por capa, la forma de salida y los parámetros de las redes finales; el total coincide con el calculado a mano (`parametros_teoricos` en `src/m1_demanda/redes.py`, exigido por `test_n_parametros_es_la_formula_a_mano`).

::: tabla m1-redes-capas-gru
Título: Capas, formas y parámetros de la GRU final
Fuente: `results/data/m1/arquitectura/red_gru.json` (`capas`). Forma de salida: lote × día × unidades; para el decodificador, lote × 30 horizontes × unidades.

| Capa | Tipo | Forma de salida | Parámetros |
|---|---|---|---:|
| `codificador.recurrente` (2 capas, 32 unidades; $3(ud+u^2+2u)$ por capa: 3 648 y 6 336) | GRU | lote × 56 × 32 → contexto de 32 | 9 984 |
| `embedding` (6 rutas × 4) | Embedding | lote × 4 | 24 |
| `decodificador.oculta` (51 entradas → 16) | Linear | lote × 30 × 16 | 832 |
| `decodificador.activacion` | ReLU | lote × 30 × 16 | 0 |
| `decodificador.dropout` | Dropout | lote × 30 × 16 | 0 |
| `decodificador.salida` (16 → 5) | Linear | lote × 30 × 5 | 85 |
| `theta_ruta` (una dispersión por ruta; con Poisson no entra a la pérdida) | Parámetro | 6 | 6 |
| **Total** | | | **10 931** |
:::

::: tabla m1-redes-capas-mlp
Título: Capas, formas y parámetros del MLP final
Fuente: `results/data/m1/arquitectura/red_mlp.json` (`capas`). Forma de salida: lote × unidades; para el decodificador, lote × 30 horizontes × unidades.

| Capa | Tipo | Forma de salida | Parámetros |
|---|---|---|---:|
| `codificador.red.0` | Flatten | lote × 224 | 0 |
| `codificador.red.1.0` (225 × 32: $(224+1)\cdot 32$) | Linear | lote × 32 | 7 200 |
| `codificador.red.1.1` y `.1.2` | ReLU, Dropout | lote × 32 | 0 |
| `codificador.red.2.0` ($(32+1)\cdot 32$) | Linear | lote × 32 | 1 056 |
| `codificador.red.2.1` y `.2.2` | ReLU, Dropout | lote × 32 | 0 |
| `embedding` (6 rutas × 4) | Embedding | lote × 4 | 24 |
| `decodificador.oculta` (51 entradas → 16) | Linear | lote × 30 × 16 | 832 |
| `decodificador.activacion` y `.dropout` | ReLU, Dropout | lote × 30 × 16 | 0 |
| `decodificador.salida` (16 → 5) | Linear | lote × 30 × 5 | 85 |
| `theta_ruta` (una dispersión por ruta; la usa la binomial negativa) | Parámetro | 6 | 6 |
| **Total** | | | **9 203** |
:::

Las 51 entradas del decodificador son $32 + 4 + 1 + 13 + 1$: contexto, embedding, log-escala estandarizada, 13 variables de calendario del día objetivo y $h/30$. Las 224 entradas del MLP son $56 \times 4$: la ventana de 56 días por cuatro variables.

Curvas de aprendizaje del MLP (la de la GRU está en el cuerpo):

::: figura m1-redes-curvas-mlp
Título: Curvas de aprendizaje de la MLP: semilla 0 y validación de las 30 semillas
Fuente: Elaboración propia a partir de results/data/m1/curvas/red_mlp_seed<k>.json.
![A la izquierda, pérdida de entrenamiento y de validación de la semilla 0 con la mejor época 87 y la parada en la 102; a la derecha, las 30 curvas de validación con su mejor época entre 11 y 87](figures/m1/m1_redes_curvas_mlp.png)
:::

<!-- origen: curvas/red_mlp_seed0.json (mejor_epoca 87, epoca_parada 102); mejores épocas de las 30 semillas 11 a 87 -->

En la semilla 0 del MLP la mejor época es la 87 y la parada la 102 [[fig:m1-redes-curvas-mlp]]; la mejor época de las 30 semillas va de 11 a 87, así que la época óptima depende mucho de la semilla y por eso cada semilla corre su propia curva (`docs/spec/partes/andres.md` §3.4, C1).

#### Derivaciones paso a paso

**D1. Poisson.** $P(Y=y)=e^{-\mu}\mu^{y}/y!$. El logaritmo negativo es $\mu - y\log\mu + \log y!$ [ecuación (4) del cuerpo]. Como $\log y! = \operatorname{lgamma}(y+1)$ no depende de $\mu$, no cambia ni el gradiente ni el mínimo; aun así el entrenamiento la incluye (`completa=True`, `redes.perdida_total`) para que la pérdida de Poisson sea comparable con la de la binomial negativa, que siempre lleva su constante. Con $n$ días y $\mu$ constante, $\partial_\mu \sum_i(\mu - y_i\log\mu) = n - \sum_i y_i/\mu = 0 \Rightarrow \mu = \bar y$.

**D2. Binomial negativa como mezcla Gamma–Poisson.** Sea $\Lambda\sim\text{Gamma}$ con forma $k$ y tasa $k/\mu$ (media $\mu$, varianza $\mu^2/k$) y $Y\mid\Lambda\sim\text{Poisson}(\Lambda)$. Entonces

$$
P(Y=y) = \int_0^\infty \frac{e^{-\lambda}\lambda^{y}}{y!}\cdot\frac{(k/\mu)^k\lambda^{k-1}e^{-k\lambda/\mu}}{\Gamma(k)}\,d\lambda
= \frac{(k/\mu)^k}{y!\,\Gamma(k)}\int_0^\infty \lambda^{y+k-1}e^{-\lambda(1+k/\mu)}\,d\lambda
= \frac{\Gamma(y+k)}{y!\,\Gamma(k)}\,\frac{(k/\mu)^k}{(1+k/\mu)^{y+k}}.
$$

Como $(k/\mu)^k(1+k/\mu)^{-(y+k)} = k^k\mu^{y}(k+\mu)^{-(y+k)} = \left(\tfrac{k}{k+\mu}\right)^{k}\left(\tfrac{\mu}{k+\mu}\right)^{y}$, con $p = k/(k+\mu)$ queda $P(Y=y) = \frac{\Gamma(y+k)}{y!\,\Gamma(k)}\,p^k(1-p)^y$. La media es $\operatorname{E}[Y]=\operatorname{E}[\Lambda]=\mu$ y, por la ley de la varianza total, $\operatorname{Var}(Y)=\operatorname{E}[\Lambda]+\operatorname{Var}(\Lambda)=\mu+\mu^2/k$. El logaritmo negativo es

$$
-\log P = \log y! - \log\Gamma(y+k) + \log\Gamma(k) - k\log p - y\log(1-p).
$$

Se usan dos identidades de $p=k/(k+\mu)$: $-\log p = \log(1+\mu/k)$ y $-\log(1-p) = \log\frac{k+\mu}{\mu} = \log(1+\mu/k) + \log k - \log\mu$. Al agrupar $y\log k$ con las funciones gamma en $G(y,k) = \log\frac{\Gamma(k+y)}{\Gamma(k)\,k^y}$ resulta la ecuación (6) del cuerpo:
$$\log y! - G(y,k) - y\log\mu + (k+y)\log(1+\mu/k).$$
Si $k\to\infty$: $G\to 0$ y $(k+y)\log(1+\mu/k)\to\mu$, y se recupera la Poisson completa. La derivada respecto de $\mu$ es $\frac{k+y}{k+\mu}-\frac{y}{\mu}$ y, para $k$ fijo, $\sum_i\left(\frac{k+y_i}{k+\mu}-\frac{y_i}{\mu}\right)=0$ da $\mu=\bar y$, igual que en Poisson. La implementación evalúa $G$ con una serie de Stirling para $k$ grande y en doble precisión; el error relativo máximo medido es $5{,}9\times10^{-8}$ con entradas en `float32` (`src/m1_demanda/perdidas.py`, `nll_binomial_negativa`; no es una cota demostrada).

**D3. $k_0$ inicial.** De $\operatorname{Var}(Y)=\mu+\mu^2/k$ se despeja $k=\mu^2/(\operatorname{Var}(Y)-\mu)$. Como $\operatorname{Var}(y_t-y_{t-7})\approx 2\operatorname{Var}(Y)$ si los dos días son independientes con la misma media, la varianza se estima con $\operatorname{Var}(y_t-y_{t-7})/2$ y la media $m$ con la de la ruta en train: $k_0 = m^2/\bigl(\operatorname{Var}(y_t-y_{t-7})/2 - m\bigr)$. Si el denominador no es positivo se usa el tope `modelo.k_inicial_maximo` (1 000). La [[tab:m1-redes-dispersion]] da la razón varianza/media por ruta que motiva usar una binomial negativa. Motivo medido de este arranque: con un $k$ inicial de 0,69, Adam solo llegaba a 6,7 en 200 épocas y la parada temprana no se activaba (`docs/spec/partes/andres.md` §3.3, B1).

::: tabla m1-redes-dispersion
Título: Razón varianza/media de las diferencias a 7 días por ruta (Poisson independiente $\approx 1$)
Fuente: `results/data/m1/evaluacion/dispersion.json` (`rutas[].media`, `razon_residuos`, `n_pares`). La razón es $\operatorname{Var}(y_t-y_{t-7})/(2\cdot\text{media})$ y mezcla también cambios de nivel y estacionalidad.

| Ruta | Días | Media (pasajeros/día) | Pares | Razón (residuos) |
|---|---:|---:|---:|---:|
| 11001-15759 | 579 | 2290,4 | 572 | 104,3 |
| 11001-76001 | 579 | 3979,2 | 572 | 105,9 |
| 15759-11001 | 579 | 3316,8 | 572 | 53,9 |
| 52001-52356 | 579 | 1451,8 | 572 | 18,4 |
| 52356-52001 | 579 | 1359,7 | 572 | 23,4 |
| 76001-11001 | 579 | 2673,9 | 572 | 72,1 |
:::

**D4. Pinball.** Para $\rho_\tau(u)=\max\{\tau u,(\tau-1)u\}$, la derivada respecto de $\hat q$ es $-\tau$ si $y>\hat q$ y $1-\tau$ si $y<\hat q$. El valor esperado $L(q)=\operatorname{E}\rho_\tau(Y-q)$ se deriva como en la ecuación (7) del cuerpo y da $L'(q)=F(q)-\tau$, así que el cuantil de nivel $\tau$ es el mínimo. En el punto $y=\hat q$ la función no es derivable; PyTorch reparte el empate y da $(1-2\tau)/2$, un subgradiente válido porque está en $[-\tau,1-\tau]$. La suma de $n$ pinball es la suma de las log-verosimilitudes negativas de $n$ Laplace asimétricas con la misma escala fija $\sigma$, no la de una sola distribución conjunta; el código la divide entre $n$ para que su valor no crezca con el número de cuantiles.

**D5. Cuantiles sin cruce.** La definición $\hat q_{i+1}=\hat q_i + e\cdot\operatorname{softplus}(z)$ con $\operatorname{softplus}\ge 0$ implica $\hat q_{i+1}\ge\hat q_i$ por construcción. En coma flotante, si $s\ge0$ entonces $x+s$ redondeado es $\ge x$; si el incremento es 0 o se pierde al sumarse a una base grande hay empate, que es válido.

**D6. Positividad.** $\mu$, $k$ y los incrementos deben ser positivos y $z$ es un real cualquiera: se pasan por $\operatorname{softplus}$, que crece de manera lineal (no exponencial) y tiene derivada $\sigma(z)\le1$, de modo que $\partial\mu/\partial z = e\,\sigma(z)$ está acotada. Se suma $\varepsilon=10^{-6}$ para que $\log\mu$ nunca sea $-\infty$.

**D7. Parámetros de la GRU.** Una capa con $d$ entradas y $u$ unidades tiene tres bloques (reinicio, actualización, candidato), cada uno con $W_i\in\mathbb R^{u\times d}$, $W_h\in\mathbb R^{u\times u}$ y los sesgos $\mathbf b_i,\mathbf b_h\in\mathbb R^{u}$: $3(ud + u^2 + 2u)$. Con $u=32$: la primera capa ($d=4$) tiene $3(128+1\,024+64)=3\,648$ y la segunda ($d=32$) $3(1\,024+1\,024+64)=6\,336$, en total 9 984.

**D8. LSTM.** Con la misma notación y la convención de `torch.nn.LSTM` (con $\sigma$ la sigmoide, $\odot$ el producto elemento a elemento y $\mathbf h_0=\mathbf c_0=\mathbf 0$), cada paso calcula cuatro compuertas:

$$
\begin{aligned}
\mathbf i_t &= \sigma(W_{ii}\mathbf x_t+\mathbf b_{ii}+W_{hi}\mathbf h_{t-1}+\mathbf b_{hi}) &&\text{entrada}\\
\mathbf f_t &= \sigma(W_{if}\mathbf x_t+\mathbf b_{if}+W_{hf}\mathbf h_{t-1}+\mathbf b_{hf}) &&\text{olvido}\\
\mathbf g_t &= \tanh(W_{ig}\mathbf x_t+\mathbf b_{ig}+W_{hg}\mathbf h_{t-1}+\mathbf b_{hg}) &&\text{candidato}\\
\mathbf o_t &= \sigma(W_{io}\mathbf x_t+\mathbf b_{io}+W_{ho}\mathbf h_{t-1}+\mathbf b_{ho}) &&\text{salida}\\
\mathbf c_t &= \mathbf f_t\odot\mathbf c_{t-1}+\mathbf i_t\odot\mathbf g_t, \qquad \mathbf h_t=\mathbf o_t\odot\tanh(\mathbf c_t).
\end{aligned}
$$

La celda separa dos estados: $\mathbf c_t$ es la memoria, que se actualiza de forma aditiva (olvidar una fracción y sumar un candidato), y $\mathbf h_t$ es lo que se expone. La GRU, en cambio, fusiona ambos y usa dos compuertas. Cada compuerta lleva dos sesgos, y una capa con $d$ entradas y $u$ unidades tiene cuatro bloques: $4(ud+u^2+2u)$ parámetros, contra $3(ud+u^2+2u)$ de la GRU. Como en la GRU, el contexto es el último $\mathbf h_t$ de la última capa. Se comprobó numéricamente contra `nn.LSTM` (diferencia máxima de $1{,}1\times10^{-16}$ y 448 parámetros con $d=4$, $u=8$, igual a la fórmula; `alucinaciones/evidencias/AN-9/lstm_01_verificacion.py`). Es un tipo más del hiperparámetro `modelo.tipo` de la búsqueda; la GRU fue la elegida y la LSTM no se evaluó en prueba.

#### Más figuras de la prueba

::: figura m1-redes-prueba-completa
Título: Prueba completa: días 1 a 7 de cada uno de los 40 orígenes de la GRU, por ruta
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet (semilla 0).
![Seis paneles con la demanda real y el pronóstico de la GRU pegados semana a semana a lo largo de la prueba, con la banda P50 a P90](figures/m1/m1_redes_prueba_completa.png)
:::

<!-- origen: pred_test_red_gru.parquet: 40 orígenes a 7 días entre sí, 280 días por ruta -->

Los 40 orígenes están a 7 días entre sí, así que los bloques de los días 1 a 7 cubren 280 días por ruta sin huecos ni traslapes y muestran toda la prueba de una vez [[fig:m1-redes-prueba-completa]].

::: figura m1-redes-predichos-vs-observados
Título: Pronóstico puntual contra observado en la prueba: GRU y regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet y pred_test_regresion_calendario.parquet.
![Dos dispersiones de pronóstico contra observado con la recta y = x y color por ruta; r de 0,849 y MAE de 438,2 para la GRU, y 0,835 y 440,8 para la regresión](figures/m1/m1_redes_predichos_vs_observados.png)
:::

<!-- origen: pred_test_* (r y MAE calculados de las mismas filas por la figura) -->

La GRU (semilla 0) tiene correlación de 0,849 y MAE de 438,2 pasajeros por día, y la regresión 0,835 y 440,8: casi lo mismo [[fig:m1-redes-predichos-vs-observados]].

::: figura m1-redes-peores-pronosticos
Título: Los tres peores pronósticos de la GRU en la prueba
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet (semilla 0).
![Tres paneles de Bogotá a Sogamoso con origen 2023-09-08, 2023-11-24 y 2023-12-01, con MAE de 1 228,6, 1 223,3 y 1 167,0 pasajeros por día](figures/m1/m1_redes_peores_pronosticos.png)
:::

<!-- origen: pred_test_red_gru.parquet, MAE por (origen, ruta) de la figura -->

Los tres peores pares son de Bogotá → Sogamoso (MAE de 1 228,6, 1 223,3 y 1 167,0) y dos se traslapan 23 días, así que no son tres fallas independientes [[fig:m1-redes-peores-pronosticos]].

#### Resultados por tramo y cobertura por ruta

::: tabla m1-redes-tramos
Título: MASE de prueba por tramo del horizonte
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.por_tramo.<tramo>.TODAS.mase`). Media de las 30 semillas en las redes.

| Modelo | Días 1–7 | Días 8–14 | Días 15–30 |
|---|---:|---:|---:|
| GRU | 1,007 | 1,030 | 1,090 |
| MLP | 1,010 | 1,038 | 1,084 |
| Regresión con calendario | 1,055 | 1,082 | 1,126 |
| Ingenuo estacional | 1,260 | 1,317 | 1,417 |
:::

::: tabla m1-redes-cobertura-ruta
Título: Cobertura del P90 de prueba por ruta (ideal 0,90; media de las semillas en las redes)
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.por_ruta.<ruta>.cobertura_q0.9.media`).

| Ruta | GRU | MLP | Regresión | Ingenuo |
|---|---:|---:|---:|---:|
| 11001-15759 | 0,887 | 0,870 | 0,839 | 0,832 |
| 11001-76001 | 0,956 | 0,958 | 0,945 | 0,906 |
| 15759-11001 | 0,988 | 0,961 | 0,733 | 0,806 |
| 52001-52356 | 1,000 | 0,998 | 0,903 | 0,889 |
| 52356-52001 | 1,000 | 0,996 | 0,963 | 0,912 |
| 76001-11001 | 0,979 | 0,966 | 0,878 | 0,884 |
:::

La [[tab:m1-redes-cobertura-ruta]] muestra que el problema de calibración está concentrado: en Sogamoso → Bogotá el P90 de las redes cubre 0,988 (GRU) y 0,961 (MLP), y en Pasto → Ipiales y en Ipiales → Pasto la GRU cubre 1,000 (cuantil muy ancho), mientras que en Bogotá → Sogamoso las redes cubren 0,887 y 0,870, por debajo del 0,90 nominal. El MASE por tramo ([[tab:m1-redes-tramos]]) crece con el horizonte en las cuatro filas.

#### Métricas completas en prueba: MAE, RMSE, pinball y cobertura

La [[tab:m1-redes-metricas-completas]] completa la [[tab:m1-redes-resultados]] con las métricas que exige el enunciado (tarea 8) y que allí solo aparecen en parte: MAE y RMSE agregados, y pinball y cobertura de los cuatro cuantiles, cada una como media ± desviación entre las 30 semillas con [mejor; peor]. La [[tab:m1-redes-mae-ruta]] y la [[tab:m1-redes-rmse-ruta]] las dan por ruta. En las referencias, deterministas, solo hay un valor.

::: tabla m1-redes-metricas-completas
Título: Métricas de prueba agregadas de las cuatro propuestas: media ± desviación entre 30 semillas [mejor; peor]
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.TODAS`: `mae`, `rmse`, `pinball_q*`, `cobertura_q*`). Desviación con $n-1$; MAE y RMSE en pasajeros por día; el pinball es el promedio de las filas de prueba y la cobertura es la fracción de días con $y \le \hat q_\tau$.

| Modelo | MAE (pasajeros/día) | RMSE (pasajeros/día) | Pinball P50 | Pinball P75 | Pinball P90 | Pinball P95 | Cobertura P50 | Cobertura P75 | Cobertura P90 | Cobertura P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| GRU | 407,5 ± 16,5 [378,2; 438,2] | 588,7 ± 27,9 [542,6; 645,3] | 220,4 ± 13,1 [198,6; 246,2] | 176,5 ± 6,1 [167,8; 192,8] | 123,6 ± 6,6 [113,6; 140,2] | 112,2 ± 9,3 [97,5; 129,6] | 0,340 ± 0,057 [0,458; 0,244] | 0,809 ± 0,035 [0,753; 0,876] | 0,968 ± 0,012 [0,933; 0,985] | 0,998 ± 0,001 [0,994; 1,000] |
| MLP | 419,5 ± 22,7 [385,2; 468,1] | 622,9 ± 40,7 [564,8; 713,4] | 225,2 ± 20,2 [192,6; 273,6] | 182,6 ± 13,8 [163,0; 229,2] | 129,2 ± 25,4 [100,9; 194,5] | 118,1 ± 27,7 [63,7; 172,8] | 0,348 ± 0,068 [0,460; 0,187] | 0,772 ± 0,052 [0,751; 0,878] | 0,958 ± 0,029 [0,904; 0,993] | 0,997 ± 0,004 [0,981; 1,000] |
| Regresión con calendario | 440,8 | 659,4 | 223,2 | 188,5 | 109,6 | 69,1 | 0,475 | 0,707 | 0,877 | 0,939 |
| Ingenuo estacional | 547,7 | 824,6 | 273,9 | 229,6 | 137,3 | 85,8 | 0,533 | 0,734 | 0,871 | 0,934 |
:::

<!-- origen: summary.json modelos.*.TODAS.{mae,rmse,pinball_q0.5..0.95,cobertura_q0.5..0.95}.{media,desviacion,mejor,peor}; tabla generada por script desde el archivo -->

::: tabla m1-redes-mae-ruta
Título: MAE de prueba por ruta (pasajeros por día; media de 30 semillas en las redes)
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.por_ruta.<ruta>.mae.media`).

| Ruta | GRU | MLP | Regresión con calendario | Ingenuo estacional |
|---|---:|---:|---:|---:|
| 11001-15759 | 687,3 | 805,7 | 755,6 | 858,0 |
| 11001-76001 | 506,5 | 516,9 | 566,6 | 746,8 |
| 15759-11001 | 486,6 | 491,4 | 603,9 | 724,8 |
| 52001-52356 | 179,7 | 145,7 | 150,8 | 186,7 |
| 52356-52001 | 167,8 | 168,2 | 161,1 | 194,6 |
| 76001-11001 | 417,3 | 389,0 | 406,8 | 575,3 |
:::

::: tabla m1-redes-rmse-ruta
Título: RMSE de prueba por ruta (pasajeros por día; media de 30 semillas en las redes)
Fuente: `results/data/m1/summary.json` (`modelos.<modelo>.por_ruta.<ruta>.rmse.media`).

| Ruta | GRU | MLP | Regresión con calendario | Ingenuo estacional |
|---|---:|---:|---:|---:|
| 11001-15759 | 911,8 | 1 047,2 | 1 023,3 | 1 210,1 |
| 11001-76001 | 635,8 | 638,1 | 692,3 | 985,3 |
| 15759-11001 | 668,8 | 679,7 | 834,2 | 979,9 |
| 52001-52356 | 227,6 | 199,1 | 210,1 | 255,4 |
| 52356-52001 | 221,2 | 224,5 | 225,6 | 257,0 |
| 76001-11001 | 536,7 | 511,1 | 539,9 | 743,5 |
:::

#### Sensibilidad de la GRU al calendario

Con la GRU de la semilla 0 y el origen 2023-12-01 se repite el pronóstico apagando una entrada de calendario a la vez en los 30 días futuros (el pasado no cambia); `python -m src.m1_demanda.sensibilidad_red` reproduce el pronóstico base con diferencia 0. La [[tab:m1-redes-sensibilidad]] da el cambio del total de 30 días del pronóstico puntual.

::: tabla m1-redes-sensibilidad
Título: Cambio del total de 30 días del pronóstico puntual de la GRU al apagar una entrada de calendario (pasajeros; origen 2023-12-01, semilla 0)
Fuente: `results/data/m1/sensibilidad_red.json` (`diferencia_total_punto`; enteros más cercanos). Muestra lo que la red aprendió del calendario; no es un efecto causal.

| Ruta | Sin festivos | Sin puentes | Sin Semana Santa | Sin Jueves y Viernes Santo | Sin fin de año | Sin vacaciones |
|---|---:|---:|---:|---:|---:|---:|
| 11001-15759 | 4 591 | −5 285 | 0 | 0 | −10 490 | −12 136 |
| 11001-76001 | 1 479 | −4 458 | 0 | 0 | −4 124 | −15 835 |
| 15759-11001 | 722 | −1 778 | 0 | 0 | −5 002 | −4 750 |
| 52001-52356 | 734 | −319 | 0 | 0 | −2 172 | −2 240 |
| 52356-52001 | 775 | −102 | 0 | 0 | −276 | −1 415 |
| 76001-11001 | −79 | −1 814 | 0 | 0 | −3 283 | −4 515 |
:::

La red no responde a Semana Santa ni a Jueves y Viernes Santo porque ningún día de los 30 es de ninguno de los dos (días activos 0). Apagar los puentes baja el total en todas las rutas y apagar los festivos lo sube en cinco de seis, un signo que el calendario conocido no explica por sí solo; es una respuesta de la red, no una medición del efecto. Apagar el fin de año baja el total en todas las rutas y esos 22 días activos existen en el entrenamiento. Apagar las vacaciones escolares baja más aún (por ejemplo, 15 835 en Bogotá → Cali), pero en 22 de los 28 días activos de cinco de las seis rutas (y en 5 de 21 en Cali → Bogotá) la combinación «fin de año sin vacaciones» no existe en el entrenamiento y la red extrapola, así que esa cifra no se puede leer como el efecto aprendido de las vacaciones (`sensibilidad_red.json`, `escenarios[].dias_fuera_de_train`).

::: figura m1-redes-sensibilidad-calendario
Título: Sensibilidad de la GRU al calendario: pronóstico desde 2023-12-01 apagando entradas
Fuente: Elaboración propia a partir de results/data/m1/sensibilidad_red.json.
![Seis paneles con el pronóstico base de la GRU y el de cuatro escenarios con una entrada de calendario apagada; apagar el fin de año baja el total de Bogotá a Cali en 4 124 pasajeros en 30 días y apagar las vacaciones escolares en 15 835, aunque en 22 de esos 28 días esa combinación no existe en el entrenamiento](figures/m1/m1_redes_sensibilidad_calendario.png)
:::

<!-- origen: sensibilidad_red.json diferencia_total_punto['11001-76001']: 'sin_fin_de_anio' = -4123,88 (22 días, dias_fuera_de_train = 0); 'sin_vacaciones' = -15835,46 (28 días, dias_fuera_de_train = 22; 5 de 21 en Cali a Bogotá, donde además 1 día de la base ya está fuera de train: alucinaciones/evidencias/AN-6/combinaciones_calendario_salida.txt) -->

En Bogotá → Cali, apagar el fin de año baja el total de 30 días en 4 124 pasajeros y todas esas combinaciones existen en el entrenamiento; apagar las vacaciones escolares lo baja en 15 835, pero en 22 de esos 28 días la combinación no existe en el entrenamiento y ahí la red extrapola [[fig:m1-redes-sensibilidad-calendario]]. La figura muestra cómo responde la red al calendario, no un efecto causal.
