## Discusión

<!-- DA-9 (Daniel), 2026-12-01. Cifras de results/data/m1/summary.json, results/data/m1/valor_pronostico/, results/data/m2/summary.json,
results/data/m2/alertas/resumen.json y results/data/m3/summary.json; el detalle está en las secciones de cada módulo. -->

Los tres módulos se evaluaron de la misma forma: la red frente a al menos una referencia, con los mismos datos, la misma
partición, un presupuesto de búsqueda declarado y 30 semillas ([[tab:resumen-resultados]]). Con esas reglas, la red ganó con
claridad en un módulo, ganó por poco en otro y no aportó en el tercero. Esta sección junta lo que eso enseña.

### Cuándo aportó la red

- **Imágenes (M2): aportó, pero gracias al preentrenamiento.** El ajuste fino de una ResNet-18 preentrenada llegó a un F1 macro
  de 0,735 ± 0,027 en prueba, frente a 0,521 de la regresión logística sobre la misma red congelada. La CNN entrenada desde cero,
  con 5 095 imágenes de entrenamiento, se quedó en 0,382 ± 0,070, por debajo de esa referencia. Lo que se aprovecha no es solo
  «una red», sino lo que la red ya aprendió en otro conjunto.
- **Series de tiempo (M1): aportó poco en el pronóstico puntual.** La GRU tuvo un MASE de 1,057 ± 0,045 y la regresión con
  calendario 1,099; 24 de las 30 semillas quedaron por debajo de la regresión. Con tres corredores y tres años de datos, una
  regresión con buen calendario ya captura buena parte de la estructura.
- **Recomendación (M3): no aportó.** La red de dos torres acertó en el top-10 al 0,98 % de los usuarios de prueba, el recomendador
  aleatorio al 1,00 % y la factorización matricial al 1,05 %. Con 1 998 interacciones (densidad del 0,20 %) y datos generados para
  fines educativos, no hay señal que una red pueda aprender mejor que el azar.

La lección común es que el tamaño y la naturaleza de los datos pesan más que la arquitectura: la red ganó donde había
conocimiento previo que transferir (M2) y no donde los datos eran pocos y casi sin estructura (M3).

### Las métricas de negocio cambian la respuesta

La métrica principal no basta para decidir. En los dos módulos donde la red ganó, la decisión de negocio depende de cómo se usa:

- **M1.** Los cuantiles altos de la GRU son demasiado anchos: el P90 cubre el 96,8 % de los días de prueba. Al pasar el pronóstico
  por el dimensionamiento de flota, planear con el P90 de la GRU deja en promedio 863 pasajeros por encima de la ocupación planeada
  por cada plan de 30 días, frente a 3 789 con el P90 de la regresión, pero a cambio de 1 666 vehículos-día sobrantes frente a 1 041.
  Cuál conviene depende de la razón r entre el costo de un pasajero sin atender y el de un vehículo-día sobrante, que no tiene
  cifra oficial: alrededor del P90 de la regresión las dos opciones casi empatan (sección de M1).
- **M2.** Con el umbral de alerta elegido en validación (0,20, para un costo de no detectar cinco veces el de una falsa alarma),
  el modelo detecta el 97,3 % de las distracciones de prueba, pero da 205,5 falsas alarmas por cada 1 000 imágenes y alerta en el
  77,4 % de las imágenes, cuando el 58,4 % son distracciones. Un sistema así molestaría al conductor; el umbral es una decisión
  de la empresa, no del modelo, y por eso la aplicación lo deja cambiar.
- **M3.** Además de no superar al azar, la red concentra sus recomendaciones: su top-5 cubre el 1,6 % del catálogo. Una campaña
  basada en ella no se distingue de una al azar (sección de M3).

### Lo que costó la complejidad

Las redes exigieron búsqueda de hiperparámetros, 30 semillas, más parámetros y más tiempo de cómputo que sus referencias. En M2
ese costo se pagó con una mejora grande. En M1 la mejora del pronóstico puntual existe, pero es pequeña frente a la variación
entre semillas, y los cuantiles necesitarían recalibración (que no se hizo, para no usar la prueba). En M3 el costo no compró nada.
Reportar el número de parámetros y el tiempo junto a la métrica fue lo que permitió hacer esta comparación.

### Limitaciones

- **Una sola partición de prueba por módulo.** Las 30 semillas miden el azar del entrenamiento, no la variación de los datos; en
  M1 la prueba son 40 orígenes de un mismo año.
- **Datos con límites conocidos.** M1 usa registros administrativos con meses casi vacíos y saltos de registro; M2 tiene fuga
  residual por conductor (la partición agrupa escenas casi iguales, no personas); M3 son datos generados, no registros reales.
- **Costos sin fuente oficial.** Las comparaciones de negocio de M1 y M2 usan razones de costo supuestas y lo declaran.
- **La aplicación sirve una semilla.** Los modelos de la app son los de la semilla 0, que no siempre coincide con la media de las
  30 (en M1 su MASE es 1,116).

### Qué haríamos distinto

- En M1, recalibrar los cuantiles con validación antes de exportar y evaluar con más años de datos cuando existan.
- En M2, agrupar la partición por conductor y no solo por escena, y anotar regiones para medir si el mapa de interpretabilidad
  mira al conductor.
- En M3, buscar un conjunto con interacciones reales y suficientes antes de diseñar la red.
- En todo el trabajo, fijar los costos de negocio con la empresa antes de modelar.
