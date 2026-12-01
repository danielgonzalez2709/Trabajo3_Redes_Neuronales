<!-- AN-7 (Andrés). Texto para la sección 04 del blog; lo pega AN-9. Cifras: results/data/m1/valor_pronostico/ (resumen.json, por_ruta.csv). -->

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

Cada plan necesita en promedio 5 188 vehículos-día y unos 277 775 pasajeros suben en el origen. Entre las 30 semillas de la GRU, el total de los 40 planes con el puntual es de 632 790 ± 100 828
pasajeros sin atender y 9 665 ± 1 920 vehículos-día sobrantes; con el P90, 34 537 ± 15 162 y 66 644 ± 6 561.

## ¿Pronóstico puntual o cuantil alto?

Con el puntual quedan más pasajeros fuera y casi no sobran vehículos; con el P90 pasa lo contrario. Para la GRU, pasar del puntual al P90 evita unos 14 956 pasajeros sin atender por plan a cambio de 1 424 vehículos-día
sobrantes más. Cuál conviene depende de cuánto cuesta un pasajero sin atender frente a un vehículo-día que sobra.

## ¿Cómo cambia la decisión con el costo relativo?

No hay costos oficiales, así que se usa la razón r = costo de un pasajero sin atender / costo de un vehículo-día sobrante, y costo = r × sin atender + sobrantes. El P90 de la GRU cuesta menos que su puntual cuando
r > 0,095 (0,098 ± 0,021 entre semillas); en la regresión, cuando r > 0,047. En la práctica: con la GRU el P90 compensa si perder un pasajero vale más que 1/10 de vehículo-día, aproximadamente.
Entre todas las opciones de la GRU, la más barata es el P50 si r < 0,011; el puntual entre 0,011 y 0,037; el **P75** entre 0,037 y 0,212; el P90 entre 0,212 y 2,19, y el P95 después. El r por defecto de `operacion.yaml` (1,0) es un
supuesto sin cifra oficial; con él, la opción más barata es el P90 de la GRU.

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
  y en todas ellas la GRU queda por debajo. En las demás opciones no hay comparación posible.
- **Cada modelo con su opción más barata**, la GRU cuesta menos que la regresión en 30 de 30 semillas para r = 0,047, 0,1 y 1. Es una cifra optimista: la opción se elige mirando la prueba.
- **Con la misma opción en los dos**, el resultado cambia: con el puntual y el P75 la GRU cuesta menos en 30 de 30 semillas para esos r; con el P90, en 0 de 30 para r = 0,047 y 0,1 y en 30 de 30 para r = 1; con el P50 casi nunca, porque el P50 de la GRU queda bajo.
- **Cobertura parecida:** el P90 de la GRU (cobertura 0,968) tiene 6 413 vehículos-día sobrantes más y 44 042 pasajeros sin atender menos que el P95 de la regresión (0,939) en el total de los 40 planes.

Complejidad: la GRU tiene 10 931 parámetros y la regresión 102. Elegir la GRU (búsqueda de 25 configuraciones) costó 97 minutos y entrenar una vez, unos 4 minutos; la regresión se ajusta en 0,6 segundos y no tuvo búsqueda ni
selección en validación (0 configuraciones). Su MASE de prueba es 1,057 ± 0,045 en la GRU y 1,099 en la regresión. La semilla 0 de la GRU, la de la app, no es la media: deja 794 835 pasajeros sin atender con el puntual y 77 806 con el P90, y su cruce r* es 0,066. La MLP cuesta menos que la regresión en 28, 29 y 30 de 30 semillas para los tres r con la mejor opción de cada una.

**Respuesta.** En estos datos la red mejora la frontera operativa y se puede mantener con un entrenamiento de minutos en CPU, pero el beneficio depende de la opción: para un r entre 0,037 y 0,21 conviene el P75 de la GRU; su P90, que
sobrecubre, es su opción más barata solo desde r = 0,21. Que eso justifique una red cien veces más grande y su mantenimiento depende de r, y r no tiene una cifra oficial.

## Limitaciones

- No hay costos con fuente oficial: r es un supuesto que varía.
- **«Sin atender (B)» no es «sin silla (A)».** En Bogotá→Sogamoso y Sogamoso→Bogotá la ocupación planeada es 0,28 y 0,39, y con el puntual esas dos rutas aportan 56 % de B en la regresión y 53 % en la GRU, con 0 pasajeros sin silla (A). Con el P90 de la GRU, Bogotá→Sogamoso sola aporta 72 % de B. B mide exceso sobre lo planeado, no personas que se quedan en la terminal.
- La demanda observada está censurada por la oferta: no registra a quien no encontró silla, así que B y A son cotas de lo que se ve, no de la demanda perdida real.
- Solo se cuentan abordajes en la terminal, y f·y excluye a los pasajeros en tránsito.
- Los planes se traslapan: las fechas se repiten entre orígenes y las cifras no son de días independientes.
- La mejor red se eligió con validación, pero la mejor opción (punto o cuantil) se elige mirando la prueba, lo que es optimista. El P90 y el P95 de las redes sobrecubren y no se recalibraron tras ver la prueba.
- Plan del 2023-12-01 (fin de año; el mismo de CA-6): con la GRU (media de 30 semillas), 27 224 pasajeros sin atender con el puntual y 1 681 con el P90; 285 y 1 630 vehículos-día sobrantes.
