## Resumen

<!-- DA-9 (Daniel). Cifras de results/data/ al 2026-11-30 (M1: AN-5, results/data/m1/summary.json). -->

Una empresa de transporte intermunicipal de pasajeros tiene tres retos: saber cuántos pasajeros tendrá cada ruta en los próximos
30 días y con cuánta flota y cuántos conductores atenderlos (M1), detectar en imágenes de cabina a los conductores distraídos
(M2) y recomendar destinos de viaje a sus clientes (M3). En cada reto se comparó una red neuronal con al menos un modelo de
referencia, con los mismos datos y particiones, el presupuesto de búsqueda declarado, 30 semillas por red y el número de
parámetros de cada modelo. Los modelos entrenados se sirven, sin reentrenar, en una aplicación web estática.

Los datos son reales y abiertos:

- **M1:** registros de despachos de la Superintendencia de Transporte para tres corredores (Bogotá–Cali, Bogotá–Sogamoso y
  Pasto–Ipiales), seis rutas con sus dos sentidos, entre 2021 y 2023.
- **M2:** 7 276 imágenes de conductores en cinco clases de comportamiento, partidas por grupos de casi duplicados para que una
  misma escena no quede a la vez en entrenamiento y en prueba.
- **M3:** un conjunto de viajes a India con 999 usuarios, 1 000 destinos y 1 998 interacciones, con una densidad del 0,20 %.

La respuesta a «¿cuándo es mejor la red?» no fue la misma en los tres módulos ([[tab:resumen-resultados]]):

- **M1.** La red ganó por poco en el pronóstico puntual y perdió en los cuantiles altos. En prueba, la GRU (elegida con la
  validación antes de ver la prueba) tuvo un MASE de 1,057 ± 0,045 y el perceptrón multicapa 1,056 ± 0,048, frente a 1,099 de la
  regresión con calendario y 1,357 del ingenuo estacional; 24 de las 30 semillas de cada red quedaron por debajo de la regresión.
  Pero sus cuantiles P90 y P95 son demasiado anchos: cubren el 96,8 % y el 99,8 % de los días (en vez del 90 % y el 95 %), y en
  pinball de esos cuantiles la regresión es mejor. Para dimensionar la flota con el P90 o el P95, eso significa vehículos y
  conductores de sobra.
- **M2.** La red ganó con claridad cuando partió de una ResNet-18 preentrenada y se ajustó entera: obtuvo un F1 macro de 0,735
  en prueba. La regresión logística sobre la misma ResNet congelada obtuvo 0,521. La CNN diseñada y entrenada desde cero obtuvo
  0,382 y quedó por debajo de esa referencia, con mucha más variación entre semillas.
- **M3.** Ningún modelo se distinguió del azar. La red de dos torres acertó en el top-10 al 0,98 % de los usuarios de prueba, el
  recomendador aleatorio al 1,00 % y la factorización matricial al 1,05 %. Además, la red concentró sus recomendaciones en pocos
  destinos: su top-5 cubre el 1,6 % del catálogo. En estos datos la red no aporta valor, y el reporte lo dice.

::: tabla resumen-resultados
Título: Métrica principal en prueba de la mejor red y de sus referencias en cada módulo
Fuente: `results/data/m1/summary.json`, `results/data/m2/summary.json` y `results/data/m3/summary.json`. Media ± desviación estándar sobre 30 semillas; la logística y las referencias de M1 son deterministas (una corrida).

| Módulo | Métrica (prueba) | Red neuronal | Referencias |
|---|---|---|---|
| M1 · demanda | MASE (menor es mejor) | GRU 1,057 ± 0,045 · perceptrón multicapa 1,056 ± 0,048 | Ingenuo estacional 1,357 · regresión con calendario 1,099 |
| M2 · conducción | F1 macro (mayor es mejor) | Ajuste fino ResNet-18 0,735 ± 0,027 · CNN propia 0,382 ± 0,070 | Logística sobre ResNet-18 congelada 0,521 |
| M3 · recomendación | Acierto@10 (mayor es mejor) | Dos torres 0,0098 ± 0,0034 | MF-ALS 0,0105 ± 0,0043 · popularidad 0,0069 ± 0,0020 · aleatorio 0,0096 ± 0,0040 (esperado 0,0100) |
:::

En los tres módulos se auditó la fuga de información. Las cifras salen de archivos de `results/`, y los errores de las
herramientas de IA que el equipo detectó quedaron registrados como evidencia (secciones «Uso de IA» y «Cacería de la
alucinación»).
