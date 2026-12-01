<!-- AN-7 (Andrés). Texto para la sección 04 del blog; lo pega AN-9. Cifras: results/data/m1/valor_pronostico/ (resumen.json, por_ruta.csv).
Las de frontera inversa, rejilla de r, planes ganados, dispersión de umbrales y f·y contra lo observado salen de alucinaciones/evidencias/AN-7/verificador_recalculo_salida.txt. -->

# Valor del pronóstico (pregunta de negocio 3)

Cada viernes de la prueba la empresa haría un plan de flota para 30 días; hay 40 planes. El plan se calcula con el pronóstico y `dimensionar()`; después se compara con los vehículos que
hacían falta para la demanda que ocurrió. Se miden dos errores. **Pasajeros sin atender (B):** los que suben en el origen por encima de la capacidad del plan *a la ocupación objetivo*,
Σ max(0, f·y − despachos · cap · ρ_r). **Vehículos-día sobrantes:** vehículos del plan por encima de los necesarios, por corredor y día. Como dato aparte se cuentan los **pasajeros sin silla (A)**,
con el bus lleno al 100 %. Los 40 planes se traslapan (una fecha aparece hasta en cinco), así que los totales no son pasajeros distintos de 2023.

::: tabla m1-valor-principal
Título: Pasajeros sin atender y vehículos-día sobrantes por plan de 30 días, según el modelo y la opción
Fuente: `results/data/m1/valor_pronostico/resumen.json` (promedio por plan de 40). GRU: media de 30 semillas (desviación entre semillas de los totales en el texto). La regresión es determinista.

| Modelo | Opción | Sin atender (B) | Sin silla (A) | Vehículos-día sobrantes | Vehículos-día faltantes |
|---|---|---:|---:|---:|---:|
| GRU (mejor red) | puntual | 15 820 | 63 | 242 | 411 |
| GRU (mejor red) | P90 | 863 | 0 | 1 666 | 36 |
| Regresión con calendario | puntual | 20 845 | 86 | 245 | 474 |
| Regresión con calendario | P90 | 3 789 | 1 | 1 041 | 76 |
:::

Cada plan necesita en promedio 5 188 vehículos-día, y se estima que 277 775 pasajeros suben en el origen (f·y, con la fracción f de train). Cada cifra de la GRU es el promedio de los resultados de sus 30 semillas, no el resultado de promediar los pronósticos. Entre las 30 semillas de la GRU, el total de los 40 planes con el puntual es de 632 790 ± 100 828
pasajeros sin atender y 9 665 ± 1 920 vehículos-día sobrantes; con el P90, 34 537 ± 15 162 y 66 644 ± 6 561.

## ¿Pronóstico puntual o cuantil alto?

Con el puntual quedan más pasajeros **por encima de la ocupación planeada** y sobran pocos vehículos (242 vehículos-día por plan en la GRU, el 4,7 % de los necesarios); con el P90 pasa lo contrario. En la GRU, pasar del puntual al P90
evita unos 14 956 pasajeros sin atender (B) por plan a cambio de 1 424 vehículos-día sobrantes más. Cuál conviene depende del costo relativo: en la GRU un cuantil alto (P75 o más) es más barato que el puntual para todo r mayor que 0,037; con r menor gana el puntual o el P50.

## ¿Cómo cambia la decisión con el costo relativo?

No hay costos oficiales, así que se usa la razón r = costo de un pasajero sin atender / costo de un vehículo-día sobrante, y costo = r × sin atender + sobrantes. El P90 de la GRU cuesta menos que su puntual cuando
r > 0,095 (0,098 ± 0,021 entre semillas); en la regresión, cuando r > 0,047. Es decir, con la GRU el P90 compensa si **exceder la ocupación planeada en un pasajero** vale más que 1/10 de vehículo-día, aproximadamente. Si r se leyera con los
pasajeros sin silla (A), el cruce sería entre 200 y 240 veces mayor: 22,5 en la GRU y 9,3 en la regresión (verificación independiente, `alucinaciones/evidencias/AN-7/`).
Entre todas las opciones de la GRU (media de 30 semillas), la más barata es el P50 si r < 0,011; el puntual entre 0,011 y 0,037; el **P75** entre 0,037 y 0,212; el P90 entre 0,212 y 2,19, y el P95 después. Esos límites cambian con la semilla: P75 desde
0,038 ± 0,008, P90 desde 0,223 ± 0,064, P95 desde 2,65 ± 1,26. El r por defecto de `operacion.yaml` (1,0) es un supuesto sin cifra oficial; con él, la opción más barata de la GRU es el P90 en 29 de 30 semillas, y con la semilla 0, la de la app, el P95.

::: figura m1-valor-curva-costo
Título: Costo de planear con el pronóstico puntual o con el P90 según la razón de costos r
Fuente: Elaboración propia a partir de results/data/m1/valor_pronostico/curva_costo.csv y resumen.json.
![Costo total contra r en escala logarítmica para la GRU y la regresión, con el puntual y el P90, y los cruces r*](figures/m1/m1_valor_curva_costo.png)
:::

## ¿Justifica la red su complejidad en términos operativos?

Con las 30 semillas, la GRU y la regresión **no se comparan bien por el mismo rótulo**: el P90 de la GRU cubre 0,968 y el de la regresión 0,877, así que se usa la frontera de sobrantes contra sin atender.

::: figura m1-valor-frontera
Título: Frontera entre vehículos-día sobrantes y pasajeros sin atender, por modelo y opción
Fuente: Elaboración propia a partir de results/data/m1/valor_pronostico/resumen.json.
![Frontera en ejes logarítmicos de la regresión, el ingenuo, la GRU y la MLP, con un marcador por opción](figures/m1/m1_valor_frontera.png)
:::

- **A igual número de vehículos sobrantes** (interpolación lineal de la frontera de la regresión), en el P75 las 30 semillas de la GRU dejan menos pasajeros sin atender. En el puntual y el P90 solo 15 y 7 semillas caen en el rango de sobrantes de la regresión,
  y en todas ellas la GRU queda por debajo. En el P50 y el P95 no hay comparación posible.
- **Alrededor del P90 de la regresión las dos empatan.** Al revés (los puntos de la regresión sobre la frontera de la GRU), la GRU queda por debajo en 30 semillas en el puntual, el P50 y el P75, en 29 en el P95 y en solo 19 de 30 en el P90.
- **Cada modelo con su opción más barata** (la regresión con P75, P90 y P95 para r = 0,047, 0,1 y 1), la GRU cuesta menos en 30 de 30 semillas en esos tres r, pero no en todos: en r ≈ 0,16 son 22 de 30 y el costo medio de la GRU es casi igual al de la regresión
  cerca de r = 0,215 (razón 0,998). Además, 30 semillas no son 30 pruebas independientes: son la misma demanda y miden el azar del entrenamiento. Por plan, con las opciones óptimas del total, el costo medio de la GRU es menor en 29, 30 y 22 de los 40 planes para r = 0,047, 0,1 y 1.
- **Con la misma opción en los dos**, con el puntual y el P75 la GRU cuesta menos en 30 de 30 semillas para esos r; con el P90, en 0 de 30 para r = 0,047 y 0,1 y en 30 de 30 para r = 1; con el P95, en 0, 0 y 14; con el P50 casi nunca.
- **La cobertura más cercana disponible:** el P90 de la GRU (0,968) frente al P95 de la regresión (0,939) tiene 6 413 vehículos-día sobrantes más y 44 042 pasajeros sin atender menos en el total de los 40 planes; por debajo de r = 0,146 la GRU cuesta más, y por encima, menos.

Complejidad: la GRU tiene 10 931 parámetros y la regresión 102. Elegir la GRU (búsqueda de 25 configuraciones) costó 97 minutos y entrenar una vez, unos 4 minutos; la regresión se ajusta en 0,6 segundos y no tuvo búsqueda ni
selección en validación (0 configuraciones). Su MASE de prueba es 1,057 ± 0,045 en la GRU y 1,099 en la regresión. La semilla 0 de la GRU, la de la app, no es la media: deja 794 835 pasajeros sin atender con el puntual y 77 806 con el P90, y su cruce r* es 0,066. La MLP cuesta menos que la regresión en 28, 29 y 30 de 30 semillas para los tres r con la mejor opción de cada una (27 de 30 en los tres r si se fija la opción óptima de la media).

**Respuesta.** En estos datos la red baja la frontera en el tramo del puntual al P75 y en el extremo alto; alrededor del P90 de la regresión la ventaja casi desaparece: entre r = 0,15 y 0,25 el costo medio de la GRU es de 92 % a 100,3 % del de la regresión. Las cifras de frontera inversa y de dispersión son de la verificación independiente (`alucinaciones/evidencias/AN-7/`). La mejor opción de la GRU es el P75 para
r entre 0,037 y 0,21; su P90, que sobrecubre, es la más barata solo desde r = 0,21. Que la ventaja justifique una red cien veces más grande y su mantenimiento depende de r, y r no tiene una cifra oficial.

## Limitaciones

- No hay costos con fuente oficial: r es un supuesto que varía.
- **«Sin atender (B)» no es «sin silla (A)».** En Bogotá→Sogamoso y Sogamoso→Bogotá la ocupación planeada es 0,28 y 0,39, y con el puntual esas dos rutas aportan 56 % de B en la regresión y 53 % en la GRU, con 0 pasajeros sin silla (A). Con el P90 de la GRU, Bogotá→Sogamoso sola aporta 72 % de B. B mide exceso sobre lo planeado, no personas que se quedan en la terminal; A es el 0,4 % de B con el puntual.
- La demanda observada está censurada por la oferta: no registra a quien no encontró silla, así que B y A pueden subestimar la demanda que no se atendió.
- Solo se cuentan abordajes en la terminal. f·y descuenta a los pasajeros en tránsito en promedio, con la fracción de train: en la prueba queda 6,4 % por encima de los abordajes reales en origen (hasta 17,9 % en Cali→Bogotá).
- B se mide por sentido y los vehículos por corredor: la flota también hace recorridos de reposición, que se suponen vacíos, que B no cuenta, así que B castiga el sentido menos cargado.
- Los planes se traslapan: las fechas se repiten entre orígenes y las cifras no son de días independientes.
- La mejor red se eligió con validación, pero la mejor opción (punto o cuantil) se elige mirando la prueba, lo que es optimista. El P90 y el P95 de las redes sobrecubren y no se recalibraron tras ver la prueba.
- Plan del 2023-12-01 (fin de año; el mismo de CA-6): con la GRU (media de 30 semillas), 27 224 pasajeros sin atender con el puntual y 1 681 con el P90; 285 y 1 630 vehículos-día sobrantes.
