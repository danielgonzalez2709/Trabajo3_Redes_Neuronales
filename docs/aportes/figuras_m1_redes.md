<!-- AN-6 (Andrés). Pies para la sección 04 del blog; los pega AN-9 (esta sección no se edita aquí). Las figuras salen de
`python -c "from src.viz import figs_m1_redes as f; f.generar()"` y se guardan en blog/docs/figures/m1/. `run.py figures` también llama a `generar()` de
todo `src/viz/figs_*.py` (src/comun/cli.py:_figures), pero se evita para generar estas porque además reescribe las figuras de M2, M3 y de results/figures/m1/.
Cada cifra se leyó de results/data/m1/ (origen anotado en un comentario HTML bajo cada bloque). -->

# Figuras de las redes de M1 (AN-6)

::: figura m1-redes-pronostico-vs-real
Título: Pronóstico a 30 días de la GRU (semilla 0) desde el origen 2023-12-01, por ruta, con la regresión con calendario
Fuente: Elaboración propia a partir de results/data/m1/pred_test_red_gru.parquet, semillas/red_gru_seed0.json, summary.json y data/processed/m1/.
![Seis paneles, uno por ruta, con 60 días de demanda real, el pronóstico puntual de la GRU, su banda P50 a P90, el P95 y el puntual de la regresión; el fin de año está sombreado y en Bogotá a Sogamoso la demanda real supera el P95 en 2 de los 30 días](figures/m1/m1_redes_pronostico_vs_real.png)
:::

<!-- origen: semillas/red_gru_seed0.json (MASE 1,116; cobertura P90 0,933 y P95 0,994; por_ruta: menor cobertura del P90 0,723 en 11001-15759), summary.json (media 1,057; cobertura media 0,968 y 0,998; regresión 1,099); días sobre el P95 en 11001-15759: pred_test_red_gru.parquet, origen 2023-12-01 (2 de 30) -->
Lectura: la semilla 0, la que usa la app, tiene una MASE de prueba de 1,116, peor que la regresión con calendario (1,099) aunque la media de las 30 semillas es 1,057. En conjunto el P90 y el P95 sobrecubren (cobertura de 0,933 y 0,994 en la semilla 0; media de 30 semillas, 0,968 y 0,998), con bandas altas y anchas, pero no en todas las rutas: en Bogotá a Sogamoso la cobertura del P90 es 0,723 y la demanda real supera el P95 en 2 de los 30 días de este origen [[fig:m1-redes-pronostico-vs-real]].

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

<!-- origen: media de 30 semillas de la GRU y metricas_<ref>.parquet, h = 1 y h = 7; día de la semana de origenes_prueba de evaluacion/particion.json (todos viernes) -->
Lectura: la MASE sube y baja con periodo de siete días: la GRU pasa de 1,119 en h = 1 a 1,243 en h = 7, y la regresión de 1,336 a 1,420. Todos los orígenes de prueba caen en viernes (particion.json), así que h y día de la semana van juntos y esa oscilación no es efecto del horizonte por sí solo [[fig:m1-redes-error-horizonte]].

::: figura m1-redes-arquitectura-gru
Título: Diagrama de la arquitectura de la GRU: flujo, capas, formas y parámetros
Fuente: Elaboración propia a partir de results/data/m1/arquitectura/red_gru.json.
![Diagrama de flujo con flechas: pasado entra al codificador recurrente, ruta al embedding y a theta_ruta; contexto, embedding, escala y calendario se unen y pasan al decodificador, que produce mu y cuantiles, y theta_ruta produce k; el total es 10 931 parámetros](figures/m1/m1_redes_arquitectura_gru.png)
:::

<!-- origen: arquitectura/red_gru.json (n_parametros 10931; recurrente 9984) -->
Lectura: la GRU tiene 10 931 parámetros, de los cuales 9 984 están en el codificador recurrente (2 capas) [[fig:m1-redes-arquitectura-gru]].

::: figura m1-redes-arquitectura-mlp
Título: Diagrama de la arquitectura de la MLP: flujo, capas, formas y parámetros
Fuente: Elaboración propia a partir de results/data/m1/arquitectura/red_mlp.json.
![Diagrama de flujo con flechas como el de la GRU pero con un codificador de 7 capas (Flatten, dos Linear con ReLU y Dropout); el total es 9 203 parámetros](figures/m1/m1_redes_arquitectura_mlp.png)
:::

<!-- origen: arquitectura/red_mlp.json (n_parametros 9203; primera capa lineal 7200) -->
Lectura: la MLP tiene 9 203 parámetros y 7 200 están en su primera capa lineal, la que recibe la ventana aplanada [[fig:m1-redes-arquitectura-mlp]].

::: figura m1-redes-curvas-gru
Título: Curvas de aprendizaje de la GRU: semilla 0 y validación de las 30 semillas
Fuente: Elaboración propia a partir de results/data/m1/curvas/red_gru_seed<k>.json.
![A la izquierda, pérdida de entrenamiento y de validación de la semilla 0 con la mejor época 46 y la parada en la 61; a la derecha, las 30 curvas de validación con su mejor época entre 16 y 57](figures/m1/m1_redes_curvas_gru.png)
:::

<!-- origen: curvas/red_gru_seed0.json (mejor_epoca 46, epoca_parada 61, paciencia 15); mejores épocas de las 30 semillas 16 a 57 -->
Lectura: en la semilla 0 la validación llega a su mínimo en la época 46 y el entrenamiento se detiene en la 61 (paciencia de 15); entre las 30 semillas la mejor época va de 16 a 57 [[fig:m1-redes-curvas-gru]].

::: figura m1-redes-curvas-mlp
Título: Curvas de aprendizaje de la MLP: semilla 0 y validación de las 30 semillas
Fuente: Elaboración propia a partir de results/data/m1/curvas/red_mlp_seed<k>.json.
![A la izquierda, pérdida de entrenamiento y de validación de la semilla 0 con la mejor época 87 y la parada en la 102; a la derecha, las 30 curvas de validación con su mejor época entre 11 y 87](figures/m1/m1_redes_curvas_mlp.png)
:::

<!-- origen: curvas/red_mlp_seed0.json (mejor_epoca 87, epoca_parada 102); mejores épocas de las 30 semillas 11 a 87 -->
Lectura: en la semilla 0 de la MLP la mejor época es la 87 y la parada la 102; entre las 30 semillas la mejor época va de 11 a 87 [[fig:m1-redes-curvas-mlp]].

::: figura m1-redes-busqueda
Título: Búsqueda de hiperparámetros (Optuna, TPE) de las dos familias de redes
Fuente: Elaboración propia a partir de results/data/m1/hpo_ensayos.json.
![Dos paneles, mlp y secuencial, con la MASE de validación de 25 ensayos cada uno, el escalón del mejor hasta cada ensayo, el top 3 reevaluado con barras y la ganadora (ensayo 24) con una estrella](figures/m1/m1_redes_busqueda.png)
:::

<!-- origen: hpo_ensayos.json (ganadora ensayo 24 en ambas: mlp 1,104 ± 0,013; secuencial 1,065 ± 0,021; 32 y 97 min) -->
Lectura: en las dos familias ganó el ensayo 24 (MASE de validación de 1,104 ± 0,013 la MLP y 1,065 ± 0,021 la GRU, media de 5 semillas); esa MASE es optimista y no se compara con la prueba [[fig:m1-redes-busqueda]].

::: figura m1-redes-cajas-semillas
Título: MASE y pinball del P90 de prueba de las 30 semillas de cada red
Fuente: Elaboración propia a partir de results/data/m1/semillas/ y summary.json.
![Dos paneles con cajas de GRU y MLP y sus 30 puntos; la regresión y el ingenuo son líneas horizontales; en el pinball del P90 las medias de las dos redes quedan por encima de la regresión](figures/m1/m1_redes_cajas_semillas.png)
:::

<!-- origen: summary.json (MASE GRU 1,057 ± 0,045, MLP 1,056 ± 0,048, regresión 1,099; pinball P90 media GRU 123,6, MLP 129,2, regresión 109,6); semillas/ con pinball_q0.9 sobre 109,6: GRU 30 de 30, MLP 24 de 30 (verificado con un script; el título de la figura lo cuenta) -->
Lectura: en MASE las medias de las dos redes (1,057 y 1,056) quedan por debajo de la regresión (1,099); en el pinball del P90 las medias quedan por encima (123,6 y 129,2 frente a 109,6): 30 de 30 semillas de la GRU y 24 de 30 de la MLP [[fig:m1-redes-cajas-semillas]].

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
![Seis paneles con el pronóstico base de la GRU y el de cuatro escenarios con una entrada de calendario apagada; apagar el fin de año baja el total de Bogotá a Cali en 4 124 pasajeros en 30 días y apagar las vacaciones escolares en 15 835, aunque en 22 de esos 28 días esa combinación no existe en el entrenamiento](figures/m1/m1_redes_sensibilidad_calendario.png)
:::

<!-- origen: sensibilidad_red.json diferencia_total_punto['11001-76001']: 'sin_fin_de_anio' = -4123,88 (22 días, dias_fuera_de_train = 0); 'sin_vacaciones' = -15835,46 (28 días, dias_fuera_de_train = 22; 5 de 21 en Cali a Bogotá, donde además 1 día de la base ya está fuera de train: alucinaciones/evidencias/AN-6/combinaciones_calendario_salida.txt) (enteros más cercanos, igual que la figura) -->
Lectura: en Bogotá a Cali, apagar el fin de año baja el total de 30 días en 4 124 pasajeros y todas esas combinaciones de calendario existen en el entrenamiento; apagar las vacaciones escolares lo baja en 15 835, pero en 22 de esos 28 días la combinación (fin de año sin vacaciones) no existe en el entrenamiento y ahí la red extrapola, así que esa cifra no se puede leer como un efecto aprendido de las vacaciones; la figura muestra cómo responde la red al calendario (lo que la red aprendió), no un efecto causal [[fig:m1-redes-sensibilidad-calendario]].
