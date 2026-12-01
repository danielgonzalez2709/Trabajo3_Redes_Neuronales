# JJ-10, R3 (cazador-alucinaciones, Opus), 2026-11-29 — evidencia de los candidatos

Scripts de solo lectura (no entrenan; `frios_posicion.py` carga `models/m3/red.pt` con `exportar.cargar_modelo`, sin reentrenar).
Cada uno tiene su salida en `<nombre>_salida.txt`. Ejecutar con `.venv\Scripts\python <script>` desde la raíz del repositorio.

## C1. «La red les da puntaje por su tipo, pero quedan por debajo de los que tienen entrenamiento» (blog 07, l. 1580)
- `frios_posicion.py` (semilla 0, la de la app): en los 606 usuarios de prueba el mejor destino frío supera entre el 62,3 % y el
  88,7 % de los destinos con train (mediana 77,2 %); su mejor posición es la 75 (mediana 150); 0 fríos en el top-10.
- Reproduce las cifras de `alucinaciones/evidencias/JJ-5/diagnosticos_red.md` (C3), cuyo script `x3_frios.py` dependía de un
  `S0.npz` del scratchpad que ya no existe.
- La misma frase sigue en el blog desde JJ-5 (l. 1181, «en la práctica quedan por debajo de los que tienen entrenamiento»;
  `git show HEAD:blog/secciones/07-m3-recomendacion.md`, l. 1251). `summary.json` (`destinos_frios.tratamiento.red`) ya dice lo
  correcto: «Pueden superar a destinos con train; si entran o no al top-K depende del entrenamiento».

## C2. «el error estándar del Recall@10 de la red es 0,0040 (unos 5,9 aciertos)» (blog 07, l. 1547)
- 5,9 aciertos es la MEDIA: 0,00979 × 606 = 5,93 (`summary.json`, `modelos.red.metricas.recall@10.media`).
- El error estándar en aciertos es 0,0040 × 606 = 2,4.
- La frase original de «Red neuronal de dos torres» (l. 1165) dice bien: «Para Recall@10 de la red (p̂ = 0,0098, unos 5,9 aciertos
  sobre 606) el error estándar … es 0,0040».

## C3. «Ninguna diferencia de Recall@5 o Recall@10 de la red con las referencias supera el error estándar de esa diferencia (0,55)»
(blog 07, l. 1519, 1547 y 1577; también l. 1576 para factorización − popularidad y l. 1569)
- `error_estandar_diferencias.py`: la aritmética del blog es correcta para el error estándar binomial de UNA evaluación con
  independencia entre modelos: 0,00286 / 0,00523 = 0,55 (y 0,00358 / 0,00534 = 0,67 para factorización − popularidad).
- Pero las diferencias citadas (0,0029; 0,0036) son de medias de 30 semillas. Con el método que el propio módulo usa para H-M3-7
  (bootstrap pareado de usuarios sobre la métrica de cada usuario promediada en las 30 semillas), el error estándar es 0,00230 y
  0,00232: la red − popularidad en Recall@10 es **1,25** errores estándar (IC 95 % −0,0020 a 0,0069) y factorización − popularidad
  **1,54** (IC −0,0012 a 0,0078). Los dos IC incluyen el 0: la conclusión «no se distinguen» se sostiene; «no supera un error
  estándar» no.
- Coherencia interna: el mismo párrafo (l. 1547) cita el IC de H-M3-7 (−0,0009 a 0,0023 para 0,00095 en NDCG@5), que corresponde
  a ≈ 0,0008 de error estándar, ≈ 1,2 veces la diferencia. La subsección de negocio (l. 1373) ya llama a √(p(1−p)/n) la «cota alta»
  del error estándar de una media entre repeticiones.

## C4. «Ningún modelo supera al azar por más de una desviación entre semillas» (docs/aportes/etica_m3.md, l. 18 y l. 126)
- `una_desviacion.py`: de 72 métricas de acierto (4 modelos × 18), una lo contradice: popularidad, acierto por lugar con K = 1,
  0,20165 frente a 0,19998 (diferencia 0,00167 > desviación 0,00067). Su IC 95 % frente a la línea base es −0,030 a 0,033
  (`hipotesis_modelado.json`): no es un efecto, pero la frase es literalmente falsa. La desviación de la popularidad es casi nula
  por construcción (solo desempata empates), así que «una desviación entre semillas» no es una vara útil para ella.

## Comprobación de la tabla nueva `m3-mejor-peor`
- `tabla_mejor_peor.py`: las 72 celdas «mejor / peor» coinciden con `summary.json` a cuatro decimales (0 discrepancias).

## C3 bis (3.ª vuelta, 30-nov). Error estándar de cada modelo
- `error_estandar_modelos.py` → `_salida.txt`: en Recall@10 el error de la media de 30 semillas va de 0,00069 (aleatorio) a 0,00265
  (popularidad), 0,00123 la red; el binomial de una evaluación, de 0,0034 a 0,0041. En la popularidad con K = 5 coinciden (0,00233):
  sus listas apenas cambian con la semilla.
