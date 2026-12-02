<!-- AN-6 (Andrés). Pies para la sección 04 del blog; los pega AN-9 (esta sección no se edita aquí). Las figuras salen de
`python -c "from src.viz import figs_m1_redes as f; f.generar()"` (no de `run.py figures`) y se guardan en blog/docs/figures/m1/.
Cada cifra se leyó de results/data/m1/ (origen anotado en un comentario HTML bajo cada bloque). -->

# Figuras de las redes de M1 (AN-6)

::: figura m1-redes-pronostico-vs-real
Título: Pronóstico a 30 días de la GRU (semilla 0) desde el origen 2023-12-01, por ruta, con la regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet, semillas/red_gru_seed0.json, summary.json y data/processed/m1/.
![Seis paneles, uno por ruta, con 60 días de demanda real, el pronóstico puntual de la GRU, su banda P50 a P90, el P95 y el puntual de la regresión; el fin de año está sombreado y el P95 queda por encima de lo observado](figures/m1/m1_redes_pronostico_vs_real.png)
:::

<!-- origen: semillas/red_gru_seed0.json (MASE 1,116), summary.json (media 1,057; regresión 1,099; cobertura 0,968 y 0,998) -->
Lectura: la semilla 0, la que usa la app, tiene una MASE de prueba de 1,116, peor que la regresión con calendario (1,099) aunque la media de las 30 semillas es 1,057; el P90 y el P95 sobrecubren (cobertura de 0,968 y 0,998) y por eso las bandas altas se ven anchas [[fig:m1-redes-pronostico-vs-real]].

::: figura m1-redes-prueba-completa
Título: Prueba completa: días 1 a 7 de cada uno de los 40 orígenes de la GRU, por ruta
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet (semilla 0).
![Seis paneles con la demanda real y el pronóstico de la GRU pegados semana a semana a lo largo de la prueba, con la banda P50 a P90](figures/m1/m1_redes_prueba_completa.png)
:::

<!-- origen: pred_test_red_gru.parquet: 40 orígenes a 7 días entre sí, 280 días por ruta -->
Lectura: los 40 orígenes están a 7 días entre sí, así que los bloques de los días 1 a 7 cubren 280 días por ruta sin huecos ni traslapes y muestran toda la prueba de una vez [[fig:m1-redes-prueba-completa]].

::: figura m1-redes-error-horizonte
Título: Error de prueba (MASE) por día del horizonte de las dos redes y de las referencias
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y evaluacion/metricas_<referencia>.parquet.
![MASE por día h de 1 a 30 para GRU, MLP, regresión e ingenuo, con bandas mínimo-máximo de las 30 semillas y cortes en los tramos 1-7, 8-14 y 15-30](figures/m1/m1_redes_error_horizonte.png)
:::

<!-- origen: media de 30 semillas de la GRU y metricas_<ref>.parquet, h = 1 y h = 7 -->
Lectura: la MASE sube y baja con periodo de siete días: la GRU pasa de 1,119 en h = 1 a 1,243 en h = 7, y la regresión de 1,336 a 1,420 [[fig:m1-redes-error-horizonte]].

::: figura m1-redes-arquitectura-gru
Título: Arquitectura de la GRU: capas, formas y parámetros
Fuente: Elaboración propia a partir de results/data/m1/arquitectura/red_gru.json.
![Lista de 7 capas de la GRU con su forma de salida y parámetros, más las entradas, salidas y activaciones; el total es 10 931 parámetros](figures/m1/m1_redes_arquitectura_gru.png)
:::

<!-- origen: arquitectura/red_gru.json (n_parametros 10931; recurrente 9984) -->
Lectura: la GRU tiene 10 931 parámetros, de los cuales 9 984 están en el codificador recurrente [[fig:m1-redes-arquitectura-gru]].

::: figura m1-redes-arquitectura-mlp
Título: Arquitectura del MLP: capas, formas y parámetros
Fuente: Elaboración propia a partir de results/data/m1/arquitectura/red_mlp.json.
![Lista de 13 capas del MLP con su forma de salida y parámetros, más las entradas, salidas y activaciones; el total es 9 203 parámetros](figures/m1/m1_redes_arquitectura_mlp.png)
:::

<!-- origen: arquitectura/red_mlp.json (n_parametros 9203; primera capa lineal 7200) -->
Lectura: el MLP tiene 9 203 parámetros y 7 200 están en su primera capa lineal, la que recibe la ventana aplanada [[fig:m1-redes-arquitectura-mlp]].

::: figura m1-redes-curvas-gru
Título: Curvas de aprendizaje de la GRU: semilla 0 y validación de las 30 semillas
Fuente: Elaboración propia a partir de results/data/m1/curvas/red_gru_seed<k>.json.
![A la izquierda, pérdida de entrenamiento y de validación de la semilla 0 con la mejor época 46 y la parada en la 61; a la derecha, las 30 curvas de validación con su mejor época entre 16 y 57](figures/m1/m1_redes_curvas_gru.png)
:::

<!-- origen: curvas/red_gru_seed0.json (mejor_epoca 46, epoca_parada 61, paciencia 15); mejores épocas de las 30 semillas 16 a 57 -->
Lectura: en la semilla 0 la validación llega a su mínimo en la época 46 y el entrenamiento se detiene en la 61 (paciencia de 15); entre las 30 semillas la mejor época va de 16 a 57 [[fig:m1-redes-curvas-gru]].

::: figura m1-redes-curvas-mlp
Título: Curvas de aprendizaje del MLP: semilla 0 y validación de las 30 semillas
Fuente: Elaboración propia a partir de results/data/m1/curvas/red_mlp_seed<k>.json.
![A la izquierda, pérdida de entrenamiento y de validación de la semilla 0 con la mejor época 87 y la parada en la 102; a la derecha, las 30 curvas de validación con su mejor época entre 11 y 87](figures/m1/m1_redes_curvas_mlp.png)
:::

<!-- origen: curvas/red_mlp_seed0.json (mejor_epoca 87, epoca_parada 102); mejores épocas de las 30 semillas 11 a 87 -->
Lectura: el MLP tarda más en la semilla 0 (mejor época 87, parada 102) y la mejor época entre semillas va de 11 a 87, así que fijar un número de épocas para todas no tendría sentido [[fig:m1-redes-curvas-mlp]].

::: figura m1-redes-busqueda
Título: Búsqueda de hiperparámetros (Optuna, TPE) de las dos familias de redes
Fuente: Elaboración propia a partir de results/data/m1/hpo_ensayos.json.
![Dos paneles, mlp y secuencial, con la MASE de validación de 25 ensayos cada uno, el escalón del mejor hasta cada ensayo, el top 3 reevaluado con barras y la ganadora (ensayo 24) con una estrella](figures/m1/m1_redes_busqueda.png)
:::

<!-- origen: hpo_ensayos.json (ganadora ensayo 24 en ambas: mlp 1,104 ± 0,013; secuencial 1,065 ± 0,021; 32 y 97 min) -->
Lectura: en las dos familias ganó el ensayo 24 (MASE de validación de 1,104 ± 0,013 el MLP y 1,065 ± 0,021 la GRU, media de 5 semillas); esa MASE es optimista y no se compara con la prueba [[fig:m1-redes-busqueda]].

::: figura m1-redes-cajas-semillas
Título: MASE y pinball del P90 de prueba de las 30 semillas de cada red
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y summary.json.
![Dos paneles con cajas de GRU y MLP y sus 30 puntos; la regresión y el ingenuo son líneas horizontales; en el pinball del P90 las dos redes quedan por encima de la regresión](figures/m1/m1_redes_cajas_semillas.png)
:::

<!-- origen: summary.json (MASE GRU 1,057 ± 0,045, MLP 1,056 ± 0,048, regresión 1,099; pinball P90 GRU 123,6, MLP 129,2, regresión 109,6) -->
Lectura: en MASE las dos redes (1,057 y 1,056) quedan por debajo de la regresión (1,099) en promedio, pero en el pinball del P90 quedan por encima (123,6 y 129,2 frente a 109,6) [[fig:m1-redes-cajas-semillas]].

::: figura m1-redes-mase-por-ruta
Título: MASE de prueba por ruta: dispersión entre semillas y regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y summary.json.
![Cajas de GRU y MLP por ruta con la regresión como marca; Bogotá a Sogamoso es la ruta con mayor dispersión y error](figures/m1/m1_redes_mase_por_ruta.png)
:::

<!-- origen: semillas/red_gru_seed<k>.json por_ruta (mediana 1,456 en 11001-15759) y summary.json (regresión 1,630) -->
Lectura: en Bogotá a Sogamoso la mediana de la GRU es 1,456 frente a 1,630 de la regresión, pero es la ruta con mayor dispersión entre semillas [[fig:m1-redes-mase-por-ruta]].

::: figura m1-redes-predichos-vs-observados
Título: Pronóstico puntual contra observado en la prueba: GRU y regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet y pred_test_regresion_calendario.parquet.
![Dos dispersiones de pronóstico contra observado con la recta y = x y color por ruta; r de 0,849 y MAE de 438,2 para la GRU, y 0,835 y 440,8 para la regresión](figures/m1/m1_redes_predichos_vs_observados.png)
:::

<!-- origen: pred_test_* (r y MAE calculados de las mismas filas por la figura) -->
Lectura: la GRU (semilla 0) tiene correlación de 0,849 y MAE de 438,2 pasajeros por día, y la regresión 0,835 y 440,8: casi lo mismo [[fig:m1-redes-predichos-vs-observados]].

::: figura m1-redes-peores-pronosticos
Título: Los tres peores pronósticos de la GRU en la prueba
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet (semilla 0).
![Tres paneles de Bogotá a Sogamoso con origen 2023-09-08, 2023-11-24 y 2023-12-01, con MAE de 1 228,6, 1 223,3 y 1 167,0 pasajeros por día](figures/m1/m1_redes_peores_pronosticos.png)
:::

<!-- origen: pred_test_red_gru.parquet, MAE por (origen, ruta) de la figura -->
Lectura: los tres peores pares son de Bogotá a Sogamoso (MAE de 1 228,6, 1 223,3 y 1 167,0) y dos se traslapan 23 días, así que no son tres fallas independientes [[fig:m1-redes-peores-pronosticos]].

::: figura m1-redes-sensibilidad-calendario
Título: Sensibilidad de la GRU al calendario: pronóstico desde 2023-12-01 apagando entradas
Fuente: Elaboración propia a partir de results/data/m1/sensibilidad_red.json.
![Seis paneles con el pronóstico base de la GRU y el de cuatro escenarios con una entrada de calendario apagada; sin vacaciones escolares baja el total de Bogotá a Cali en 15 835 pasajeros en 30 días](figures/m1/m1_redes_sensibilidad_calendario.png)
:::

<!-- origen: sensibilidad_red.json diferencia_total_punto['11001-76001']['sin_vacaciones'] = -15835,5; 'sin_fin_de_anio' = -4123,9 -->
Lectura: en Bogotá a Cali, apagar las vacaciones escolares baja el total de 30 días en 15 835 pasajeros y apagar el fin de año en 4 124; muestra lo que la red aprendió del calendario, no un efecto causal [[fig:m1-redes-sensibilidad-calendario]].
