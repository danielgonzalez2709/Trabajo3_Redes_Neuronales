## M1 — Operación y dimensionamiento

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila (CA-6). Todas las cifras salen de results/data/m1/operacion/, configs/m1/operacion.yaml y docs/investigacion/. -->

Esta sección traduce el pronóstico de demanda de M1 en flota y conductores. Cubre la tarea 1 del Anexo (caso de uso), las preguntas
de negocio 1, 2 y 4 y las tres limitaciones del enunciado. La pregunta 3 (valor del pronóstico, punto frente a cuantil alto) la
responde la sección de redes de M1 con los pronósticos de test. Los resultados de los 30 días de prueba, la sensibilidad y la
temporada alta **todavía no están**: dependen de los pronósticos de AN-5. Lo que hay hoy es el modelo, su calibración y su
validación, y un ejemplo con demanda observada.

### Caso de uso (tarea 1)

**Quién y para qué.** El usuario del pronóstico es el área de planeación de la operación de una empresa de transporte intermunicipal
de pasajeros por carretera, que debe decidir con anticipación cuántos despachos programar por ruta y por día, cuántos vehículos
tener disponibles y cuántos conductores en nómina. Un pronóstico bajo deja pasajeros en la terminal; uno alto deja vehículos y
conductores ociosos (Anexo, Módulo 1) <!-- revisar: Camila — el perfil del usuario (planeación de operaciones) es una descripción del equipo; el Anexo solo dice «una empresa de transporte intermunicipal». -->.

**Con cuánta anticipación y con qué información.** El pronóstico se emite en un origen $t_0$ y cubre los 30 días siguientes ($h = 1, \dots, 30$), solo con información conocible en $t_0$ (regla 0.9 del Spec). **Qué entra y qué sale.** La entrada de `dimensionar()` es la demanda por ruta y fecha, ya sea el pronóstico puntual o un cuantil alto (por defecto el 0,9); la salida es, por ruta y día, despachos, vehículos y conductores. Detalle: [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

### Fundamentación matemática de flota y conductores

Las ecuaciones son las del encabezado de `src/m1_demanda/operacion.py` y las del Spec de Camila §3.3. En resumen:

- **Capacidad efectiva (1).** Es el promedio de las capacidades de cada clase de vehículo, ponderado por su participación en los despachos de ORIGEN de la ruta en train; no se usa el vehículo más grande porque las rutas no usan la misma flota.
- **Despachos (2).** Solo la demanda que sube en el origen genera despachos nuevos: se multiplica la demanda por la fracción que sube en origen y se divide entre los pasajeros que caben a la ocupación objetivo $\rho$, **un solo escalar** que es además el control de la aplicación. El techo es porque un despacho es indivisible.
- **Vueltas y vehículos (3) y (4).** Un vehículo hace $v(r) = H / T_{\text{ciclo}}(r)$ vueltas por día (fraccionaria y sin piso ni mínimo), y las dos rutas de un corredor comparten la misma flota: la flota del corredor la fija el sentido más cargado y **no se suman** los dos sentidos.
- **Conductores (5a) y (5b).** Se cuentan por piernas, con segundo conductor cuando el recorrido supera 8 horas [@mintransporte2013, art. 6]; la nómina diaria divide entre $1 - a$ por el ausentismo y ajusta por el descanso semanal, y la nómina semanal mínima $N^{*}$ es menor que el máximo de la nómina diaria porque la demanda cambia de un día a otro. Con 10 horas de recorrido en Bogotá–Cali, la Resolución 315 **obliga** al segundo conductor y el modelo lo incluye. Derivación completa en el [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

### Calibración y validación

Todo lo que sale de los datos se calibra **solo con train** (`datos.fin_entrenamiento` = 2022-12-31, [PROPUESTO] mientras no exista la partición final de AN-1) y con una ventana de los últimos dos meses de train (2022-11-01 a 2022-12-31), para captar el régimen reciente. Resultado: $\rho^{*} = 0{,}6063$, que se redondea a $\rho = 0{,}61$ (con todo el train sería 0,5396). La fracción que sube en origen es 1 (o casi) en Pasto–Ipiales y entre 0,32 y 0,48 en las rutas con Bogotá, y $m_r$ va de 0,46 a 1,35: Pasto–Ipiales viaja más llena que la media, Bogotá–Cali cerca de ella y las dos rutas de Sogamoso menos. Los valores por ruta están en [[tab:m1-calibracion]]; el procedimiento, en el [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

::: tabla m1-calibracion
Título: Parámetros calibrados con train por ruta: fracción de la demanda que sube en origen, capacidad efectiva y multiplicadores de ocupación
Fuente: `results/data/m1/operacion/resumen.json`, bloque `calibracion` (`fraccion_demanda_en_origen`, `fraccion_todo_train`, `capacidad_efectiva`, `multiplicador_ocupacion_por_ruta` y `multiplicador_ocupacion_por_corredor`). Ventana de calibración: 2022-11-01 a 2022-12-31.

| Ruta | f (ventana, 2 meses) | f (todo el train) | cap_ef (pasajeros) | m_r (por ruta) | m_c (por corredor) |
|---|---:|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 0,409 | 0,327 | 40,0 | 1,058 | 1,048 |
| 76001-11001 (Cali→Bogotá) | 0,482 | 0,444 | 40,0 | 1,038 | 1,048 |
| 11001-15759 (Bogotá→Sogamoso) | 0,317 | 0,417 | 34,8 | 0,461 | 0,545 |
| 15759-11001 (Sogamoso→Bogotá) | 0,425 | 0,404 | 35,7 | 0,640 | 0,545 |
| 52001-52356 (Pasto→Ipiales) | 1,000 | 0,983 | 14,5 | 1,346 | 1,335 |
| 52356-52001 (Ipiales→Pasto) | 0,989 | 0,957 | 14,9 | 1,324 | 1,335 |
:::

La prueba de la calibración repite todo con datos solo hasta 2022-10-31 y mide cuánto de los despachos de ORIGEN observados reproduce el modelo en noviembre y diciembre de 2022 ([[tab:m1-validacion]]).

::: tabla m1-validacion
Título: Despachos de ORIGEN reproducidos por el modelo respecto de los observados, según la variante de ocupación (porcentaje del observado)
Fuente: `results/data/m1/operacion/resumen.json`, `calibracion.reproduccion_dentro_de_ventana` y `calibracion.validacion_fuera_de_ventana.reproduccion`. Dentro de la ventana: calibrado y medido en 2022-11-01 a 2022-12-31. Fuera: calibrado con datos hasta 2022-10-31 y medido en 2022-11-01 a 2022-12-31. Las tres últimas columnas son la suma sobre los días del máximo entre los dos sentidos del corredor, la cantidad que fija vehículos y conductores.

| Variante | Dentro de la ventana: total de despachos ORIGEN | Dentro: rango por ruta | Fuera de la ventana: total | Fuera: Bogotá–Sogamoso (suma de máximos diarios) | Fuera: Bogotá–Cali | Fuera: Pasto–Ipiales |
|---|---:|---:|---:|---:|---:|---:|
| ρ global (m = 1) | 100,4 % | 46,5–135,0 % | 108,0 % | 70,3 % | 106,7 % | 143,4 % |
| m por ruta (defecto) | 100,4 % | 100,3–100,9 % | 115,8 % | 171,4 % | 106,1 % | 104,1 % |
| m por corredor | 100,4 % | 84,9–117,9 % | 112,6 % | 135,2 % | 106,2 % | 104,0 % |
:::

Dentro de la ventana, las tres variantes reproducen el total (100,4 %), pero con una sola $\rho$ las rutas quedan entre 46,5 % y 135,0 %; esa es la razón de $m_r$, y también la limitación: dentro de la ventana esto es un ajuste, no una prueba. **Fuera de la ventana ninguna variante domina**, y en Bogotá–Sogamoso, el corredor con cambio de régimen, el error es grande con todas: 70,3 % ($\rho$ global), 171,4 % ($m_r$) y 135,2 % ($m_c$). Se conserva $m_r$ por ruta como valor por defecto y se reporta $m_c$ como sensibilidad. La consecuencia es operativa: **la flota de Bogotá–Sogamoso queda sobredimensionada si el régimen reciente del tránsito no se mantiene**, y $\rho^{*}$ y $m_r$ incluyen el pico de diciembre de la ventana, así que describen más la ocupación de temporada alta que la de una semana normal. Detalle: [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

### Normativa de jornada y de capacidad

Cada valor tomado de una norma se cita de su fuente primaria; la verificación está en `docs/investigacion/CA-2_verificacion.md`.

- **Jornada y descanso.** Jornada máxima de 42 horas semanales [@congreso2021, art. 3] y de ocho horas al día con descanso semanal [@congreso2025, art. 11].
- **Segundo conductor.** Más de ocho horas de recorrido entre origen y destino lo exigen [@mintransporte2013].
- **Sin norma de conducción.** No hallamos una norma que fije horas de conducción continua o diaria para el transporte de pasajeros por carretera: el valor de 7 horas de conducción efectiva es un **supuesto** del equipo.
- **Capacidad.** El Decreto 1079 de 2015 agrupa los vehículos por rango de capacidad [@presidencia2015]; la capacidad por clase es un supuesto dentro del rango.

Con $J_{ef} = 7$ h y $s = 1$ día libre, $J_{ef}\,(7 - s) = 7 \cdot 6 = 42$ h, que cabe en el máximo de 42 horas semanales. **Ese tope acota solo las horas de conducción** y depende del supuesto de que el relevo a bordo no consume jornada. Detalle y comentarios para Camila: [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

### Parámetros operativos

Los parámetros del archivo de configuración y su origen están en [[tab:m1-parametros]] del [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle). Todo valor que no viene de una norma ni de los datos está marcado como **supuesto** (`supuesto: true` en el YAML) con su justificación. Dos de los supuestos pesan más de lo que parece: los tiempos de ciclo y de recorrido, que son del equipo y fijan $v(r)$ y $k_r$, y las capacidades por clase, acotadas al rango del decreto con el máximo observado de pasajeros por despacho, que es una cota baja de la capacidad física. Ambos entran en el análisis de sensibilidad.

### Ejemplo de dimensionamiento con demanda observada

Mientras no están los pronósticos, el modelo se ejecutó con la **demanda observada** de diciembre de 2022, un mes de train con fin
de año (`configs/m1/operacion.yaml`, `ejemplo.mes`). Es un **ejemplo con demanda observada, no un pronóstico** y no responde a
ninguna pregunta de negocio: sirve para ver la forma de las salidas ([[fig:m1-flota-ejemplo]]).

::: figura m1-flota-ejemplo
Título: Flota y conductores requeridos por día en diciembre de 2022 (EJEMPLO con demanda observada, no es pronóstico)
Fuente: Elaboración propia a partir de `results/data/m1/operacion/flota_por_corredor.csv` y `nomina_semanal.csv` (modelo de `src/m1_demanda/operacion.py`, parámetros de `configs/m1/operacion.yaml`); figura generada por `src/viz/figs_m1_operacion.py` en `blog/docs/figures/m1/m1_flota_conductores_ejemplo.png`. La línea discontinua es la nómina semanal mínima N* máxima entre las semanas completas.
![Seis paneles, tres corredores en columnas: arriba los vehículos por día y abajo los conductores en servicio, la nómina diaria y la nómina semanal mínima en diciembre de 2022](figures/m1/m1_flota_conductores_ejemplo.png)
:::

Con la demanda observada de ese mes, el máximo diario es de 123 vehículos en Bogotá–Sogamoso, 112 en Bogotá–Cali y 41 en Pasto–Ipiales, y la nómina diaria máxima, de 629, 467 y 135 conductores. Los picos están en las semanas de fin de año, pero no en la misma semana en los tres corredores, y el dimensionamiento sigue la demanda de cada día. El modelo reproduce los despachos observados con un sesgo hacia arriba: el total modelado es 103,1 % de los observados, salvo Bogotá→Sogamoso (113,4 %), el mismo cambio de régimen de la validación. La nómina semanal mínima por semana está en [[tab:m1-semanas-ejemplo]]; su lectura, en el [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

::: tabla m1-semanas-ejemplo
Título: Máximo de vehículos por día y nómina semanal mínima N* (conductores) por semana de diciembre de 2022, EJEMPLO con demanda observada
Fuente: `results/data/m1/operacion/flota_por_corredor.csv` (máximo de `vehiculos` por semana de lunes a domingo) y `nomina_semanal.csv` (`nomina_semanal`). Cada celda: vehículos máximos / N*. Las semanas del 5 al 25 de diciembre son completas; la última tiene 6 días (hasta el 31 de diciembre) y su N* es una cota inferior. La semana del 28-nov al 4-dic (4 días) no se muestra.

| Corredor | 5–11 dic | 12–18 dic | 19–25 dic | 26–31 dic (6 días) |
|---|---:|---:|---:|---:|
| Bogotá–Sogamoso | 76 / 355 | 94 / 414 | 101 / 442 | 123 / 539 (cota inferior) |
| Bogotá–Cali | 97 / 375 | 98 / 368 | 112 / 400 | 107 / 383 (cota inferior) |
| Pasto–Ipiales | 38 / 108 | 41 / 116 | 39 / 110 | 37 / 103 (cota inferior) |
:::

### Respuestas a las preguntas de negocio

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) -->

**Pregunta 1. Dimensionamiento de flota.** La fórmula y la justificación de cada término están en las ecuaciones (1) a (4). **Las cifras de los 30 días de prueba son un resultado pendiente** y se llenan con los pronósticos de AN-5. Sin considerar los techos, los despachos **no** dependen de $T_{\text{ciclo}}$ ni de $H$, y ±10 % en la demanda mueve la flota en ±10 % aproximadamente; qué parámetro afecta más es una cuestión empírica que el análisis de sensibilidad responderá.

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — tabla de despachos y vehículos por ruta y día para los 30 días de test (results/data/m1/negocio/flota_30d.csv) y figura de flota por día. -->

**Pregunta 2. Conductores.** Se calculan con las ecuaciones (5a) y (5b), con la jornada del art. 11 de la Ley 2466 de 2025 [@congreso2025], el descanso semanal, el segundo conductor de la Resolución 315 de 2013 [@mintransporte2013] y un ausentismo supuesto de 0,09 ([[tab:m1-parametros]]). En el ejemplo de diciembre de 2022 con demanda observada, la nómina semanal mínima de las semanas completas llega a 442, 400 y 116 conductores en Bogotá–Sogamoso, Bogotá–Cali y Pasto–Ipiales. **La nómina de los 30 días de prueba es un resultado pendiente.**

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — nómina de los 30 días de test (negocio/flota_30d.csv, negocio/nomina_semanal.csv) -->

**Pregunta 4. Temporada alta.** Los adicionales se calculan como la diferencia entre el dimensionamiento de la semana alta y el de una semana normal; con demanda observada de 2022 (no un pronóstico), entre la semana del 5 al 11 y la del 19 al 25 de diciembre la nómina semanal mínima sube de 355 a 442 en Bogotá–Sogamoso (+24,5 %), de 375 a 400 en Bogotá–Cali (+6,7 %) y de 108 a 110 en Pasto–Ipiales (+1,9 %). El mapeo de flota propia, arrendada y convenio al marco legal es una decisión de Camila del 27-nov, y esta sección **no da cifras en pesos**: no hay fuente oficial de costos y los costos del modelo son relativos. Detalle y marco legal: [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — vehículos y conductores adicionales de la temporada alta de prueba frente a una semana normal (flota_30d.csv, variante q0.9), y temporada alta del test elegida. -->

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — recomendación propia / arrendada / convenio con los vehículos adicionales de la temporada alta de prueba y la sensibilidad. Debe respetar: ese marco legal; sin cifras de costo en pesos. -->

### Limitaciones

El Anexo pide discutir tres limitaciones. [[tab:m1-limitaciones]] las resume con lo que ya se puede decir con datos; las discusiones con los
pronósticos están pendientes.

::: tabla m1-limitaciones
Título: Limitaciones del enunciado, qué dicen los datos y cómo las trata el modelo
Fuente: Anexo del enunciado (Módulo 1, «Limitaciones que deben discutir»); `results/data/m1/eda/hallazgos.json`; `results/data/m1/operacion/resumen.json`, `flota_por_corredor.csv`; `configs/m1/operacion.yaml`.

| Limitación | Qué dicen los datos | Cómo la trata el modelo | Pendiente |
|---|---|---|---|
| Pasajeros que suben en la vía, no en la terminal de origen | La serie suma origen y tránsito: la mayoría de los pasajeros de las rutas con Bogotá se reportan en terminales de tránsito (52,9 % a 72,7 %), no en la de origen; los que suben fuera de una terminal no aparecen | $f(r)$ separa la demanda que sube en origen (0,32 a 1,00); los despachos de tránsito no generan flota nueva | Cuantificar cuánta demanda no registrada hay: no se puede con estos datos |
| El regreso de cada ruta es otra serie | Cada sentido tiene su demanda; en el ejemplo de diciembre de 2022 el sentido de ida manda en 29 de 31 días en Bogotá–Sogamoso, en 22 en Bogotá–Cali y en 13 en Pasto–Ipiales (empates a favor de la ida) | Ecuaciones (4) y (5a): la flota la fija el sentido más cargado y las piernas del sentido menos cargado son vacías; las dos filas de un corredor no se suman | Medir cuántos vehículos se sobrestimarían si se sumaran los sentidos |
| La demanda observada está limitada por la oferta | $\rho$ observada mide la carga media de los despachos que salieron; si no había sillas, ese pasajero no aparece. Los máximos de pasajeros por despacho (cota baja de la capacidad física) y la ocupación calibrada incluyen el pico de diciembre | $\rho$ y $m_r$ son supuestos calibrados con train; se estudian por sensibilidad | Estimar cuánta demanda se pierde: no se puede con estos datos |
:::

Las tres limitaciones se tratan en el modelo así: $f(r)$ separa la demanda que sube en origen, la flota del corredor la fija el sentido más cargado, y $\rho$ y $m_r$ son supuestos calibrados con train que se estudian por sensibilidad. Detalle: [Anexo E](#anexo-e-m1-operacion-y-dimensionamiento-en-detalle).

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — discusión con datos de las tres limitaciones usando los pronósticos de test y la sensibilidad. -->
