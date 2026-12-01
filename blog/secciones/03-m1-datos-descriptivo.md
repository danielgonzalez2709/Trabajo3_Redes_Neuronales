## M1 — Demanda de pasajeros: datos y análisis descriptivo

<!-- pendiente: Daniel y Camila (DA-4, CA-4) -->

### Análisis descriptivo

#### Ficha del conjunto

<!-- borrador DA-9a (redactor-tecnico, Sonnet) para Daniel; las demás subsecciones son de Camila (CA-4). -->

El conjunto de M1 es «Operación de pasajeros y despacho de vehículos en la modalidad de transporte de pasajeros por carretera»,
publicado por la Superintendencia de Transporte en datos.gov.co (`eh75-8ah6`, licencia CC BY-SA 4.0) [@supertransporte2026]. Tiene
**49 202 812 registros y 10 variables**, y cada registro es un agregado por terminal, clase de vehículo, nivel de servicio, ruta,
fecha, hora y tipo de despacho, no un viaje individual. El volumen por año es muy desigual (2020 tiene 14 265 filas y 2024 solo
106 498), así que se usa el **periodo 2021-01-01 a 2023-12-31** (36 meses continuos, 1 095 días), decisión de Daniel del 24 de
noviembre. **La caída de la pandemia (2020) no está en los datos**, y la recuperación posterior se analiza como tendencia 2021–2023,
no como un antes y un después.

**Rutas analizadas.** Son seis series, tres pares de ida y regreso, con códigos DIVIPOLA y nombres tomados del DANE
(`data/processed/m1/rutas.yaml`, construido con `divipola.csv`). Una ruta es un sentido: Bogotá–Cali y Cali–Bogotá son dos series
distintas ([[tab:m1-rutas]]).


::: tabla m1-rutas
Título: Las seis rutas dirigidas de M1 y sus registros crudos, 2021–2023
Fuente: `data/processed/m1/rutas.yaml` (códigos, nombres y tipo de corredor) y `results/data/m1/eda/ficha.json`, `conteos.registros_crudos_por_ruta` (registros crudos, consulta del 2026-11-24).

| Ruta (`ruta_id`) | Origen (DIVIPOLA, nombre DANE) | Destino (DIVIPOLA, nombre DANE) | Regreso | Corredor | Registros crudos |
|---|---|---|---|---|---:|
| 11001-76001 | 11001, BOGOTÁ, D.C. | 76001, SANTIAGO DE CALI (Valle del Cauca) | 76001-11001 | largo, el de mayor volumen | 297 559 |
| 76001-11001 | 76001, SANTIAGO DE CALI | 11001, BOGOTÁ, D.C. | 11001-76001 | largo, el de mayor volumen | 201 801 |
| 11001-15759 | 11001, BOGOTÁ, D.C. | 15759, SOGAMOSO (Boyacá) | 15759-11001 | medio | 362 258 |
| 15759-11001 | 15759, SOGAMOSO | 11001, BOGOTÁ, D.C. | 11001-15759 | medio | 258 171 |
| 52001-52356 | 52001, PASTO (Nariño) | 52356, IPIALES (Nariño) | 52356-52001 | regional y de frontera, fuera de Bogotá | 119 609 |
| 52356-52001 | 52356, IPIALES | 52001, PASTO | 52001-52356 | regional y de frontera, fuera de Bogotá | 133 348 |
:::

Los tres pares se escogieron entre 2 099 pares dirigidos por completitud de la serie y volumen, no por el comportamiento de la
demanda: un corredor largo y de mayor volumen, uno medio con Bogotá y uno regional y de frontera fuera de Bogotá. En total las seis
series suman 16 218 405 pasajeros y 6 570 filas de serie (6 rutas × 1 095 días). Los cuatro conteos de registros y filas no son
comparables entre sí y se definen en [[tab:m1-conteos]]. [Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle).

#### Diccionario y calidad

<!-- borrador DA-9a (redactor-tecnico, Sonnet) para Daniel. -->

El conjunto tiene 10 variables, con la descripción literal de la fuente en [[tab:m1-diccionario]]. Al compararla con los datos se
documentan 14 inconsistencias ([[tab:m1-inconsistencias]]). Dos importan para el modelado: existen días con despachos y ningún
pasajero reportado, y `pasajeros` no mide solo a quien aborda en la terminal de origen, porque en las cuatro rutas con Bogotá la
mayoría de los pasajeros se reporta en terminales de tránsito. La fila 7 es una observación sobre la actualización de la fuente, no
sobre la calidad de las series de 2021–2023 que se usan.

La serie diaria de cada ruta dirigida suma los registros del día, es decir, **origen más tránsito** (decisión de Daniel del 24 de
noviembre, núcleo §5.1). La proporción de pasajeros reportados en tránsito varía mucho entre rutas: de 0,93 % (52001-52356) a
65,37 % (11001-76001). Hay 82 días sin registro entre las seis series, todos en mayo de 2021: se conservan con pasajeros y
despachos en 0 y la marca `sin_registro = true`, y ese 0 es una **imputación, no una observación**. Por eso los modelos entrenan
desde el 2021-06-01.

Se usan cuatro reglas de días anómalos (R1 a R4), que marcan 29 días de 6 570 ([[tab:m1-marcados]]); nada se borra. **Las marcas
miran el futuro y no entran a los modelos**: `anomalo` y `sin_registro` son solo descriptivas (regla 0.9 del Spec) y a lo sumo sirven
para decidir qué días excluir de la pérdida.

::: tabla m1-marcados
Título: Días sin registro y días anómalos por ruta y regla, 2021-01-01 a 2023-12-31
Fuente: `data/processed/m1/resumen_datos.json`, `por_ruta[*].dias_sin_registro`, `dias_anomalos` y `dias_anomalos_por_regla`. «Anómalos» cuenta días distintos (unión de reglas); una columna por regla puede sumar más porque un día puede cumplir varias.

| Ruta | Días | Sin registro | Anómalos (unión) | R1 | R2 | R3 | R4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11001-76001 | 1 095 | 26 | 5 | 1 | 5 | 0 | 1 |
| 76001-11001 | 1 095 | 26 | 5 | 0 | 5 | 0 | 1 |
| 11001-15759 | 1 095 | 3 | 1 | 0 | 1 | 0 | 0 |
| 15759-11001 | 1 095 | 4 | 3 | 1 | 3 | 0 | 2 |
| 52001-52356 | 1 095 | 9 | 10 | 0 | 10 | 0 | 2 |
| 52356-52001 | 1 095 | 14 | 5 | 0 | 5 | 0 | 1 |
| **Total** | **6 570** | **82** | **29** | **2** | **29** | **0** | **7** |
:::

[Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle).

#### Variable objetivo

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila; la ficha y el diccionario son de Daniel. -->

La variable objetivo es el número de pasajeros por ruta dirigida y día, **origen más tránsito**, un entero mayor o igual que cero.
Por eso la pérdida de entrenamiento debe ser de conteo o trabajar sobre $\log(1 + y)$ (estado [PROPUESTO]). La media diaria va de
1 426 pasajeros (Ipiales→Pasto) a 3 603 (Bogotá→Cali), un factor de 2,5 entre rutas ([[tab:m1-objetivo]]). Hay 84 días con cero
pasajeros en 6 570 (1,3 %) y casi todos son imputación: 82 son días `sin_registro` y solo 2 son despachos con cero pasajeros
reportados. El nivel de 2021 está muy por debajo del de 2022–2023 ([[fig:m1-series]]), y ese escalón y el hueco de mayo de 2021 son
el motivo de que los modelos entrenen desde el 2021-06-01. La demanda observada es la que quedó registrada, no la demanda latente.
[Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle).

::: figura m1-series
Título: Demanda diaria de pasajeros por ruta dirigida, 2021–2023, con los días sin registro y los días marcados como anómalos
Fuente: Elaboración propia a partir de `data/processed/m1/demanda_diaria.parquet` (Supertransporte, datos.gov.co `eh75-8ah6`); figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_series_rutas.png`.
![Seis paneles con la serie diaria de pasajeros de cada ruta entre 2021 y 2023; bandas grises en mayo de 2021 y cruces rojas en los días anómalos](figures/m1/m1_series_rutas.png)
:::

#### Estructura y heterogeneidad

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila. Todas las cifras de esta subsección salen de results/data/m1/eda/. -->

**Escala y asimetría entre rutas.** La media diaria de junio a diciembre de 2023 va de 1 702 (Pasto→Ipiales) a 4 296
(Bogotá→Sogamoso), una razón de 2,5, y los dos sentidos de un mismo par no coinciden: un modelo único exige normalizar por ruta.

**Tendencia y recuperación posterior a la pandemia.** El año 2020 no está en los datos, así que la «recuperación» solo puede leerse
como la tendencia 2021–2023 ([[tab:m1-tendencia]], [[fig:m1-tendencia]]). Entre 2021 y 2022 la demanda sube en las seis rutas (de
9,2 % a 71,0 % en junio–diciembre). Entre 2022 y 2023 el cuadro es mixto: bajan Bogotá→Cali (−11,2 %), Cali→Bogotá (−4,7 %) y
Pasto→Ipiales (−0,5 %), y Bogotá→Sogamoso sube 51,5 %, un aumento que coincide con el cambio de régimen del tránsito y no es una
recuperación de la demanda sin más.

::: figura m1-tendencia
Título: Media diaria de pasajeros por ruta en enero–abril y en junio–diciembre, 2021–2023 (proxy de recuperación; 2020 no está en los datos)
Fuente: Elaboración propia a partir de `results/data/m1/eda/tendencia_anual.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_tendencia_anual.png`.
![Dos paneles con la media diaria de cada ruta en 2021, 2022 y 2023, uno para enero a abril y otro para junio a diciembre](figures/m1/m1_tendencia_anual.png)
:::

**Estacionalidad semanal.** Bogotá→Sogamoso tiene el contraste mayor (viernes 1,29 veces la media, domingo 0,85) y Bogotá→Cali el
menor (viernes 1,09, martes 0,94) ([[tab:m1-semanal]], [[fig:m1-perfil-semanal]]). Es una lectura de los datos, no una explicación
causal.

::: figura m1-perfil-semanal
Título: Perfil semanal de la demanda por ruta (media del día sobre la media semanal), desde 2021-06-01
Fuente: Elaboración propia a partir de `results/data/m1/eda/perfil_semanal.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_perfil_semanal.png`.
![Seis líneas, una por ruta, con la razón entre la media de cada día de la semana y la media semanal](figures/m1/m1_perfil_semanal.png)
:::

**Descomposición en tendencia y estacionalidad.** La fuerza semanal va de 0,13 (Bogotá→Cali) a 0,66 (Pasto→Ipiales)
([[tab:m1-descomposicion]], [[fig:m1-descomp-cali]], [[fig:m1-descomp-pasto]]). **La fuerza anual (0,41 a 0,84) no debe leerse como
estacionalidad anual confirmada**: con 944 días hay unos 2,6 ciclos anuales y el componente anual absorbe días atípicos.

**Estacionalidad anual y fin de año.** Diciembre queda por encima de la media del año en 11 de las 12 combinaciones ruta–año, y enero
no tiene un patrón común ([[tab:m1-mensual]], [[fig:m1-perfil-mensual]]). Con solo dos años no se separa la tendencia de la
estacionalidad.

**El tránsito pesa tanto como el origen y cambia de régimen.** En cuatro de las seis rutas el tránsito es la mayor parte: entre
52,9 % y 72,7 % en las rutas con Bogotá y por debajo de 6 % en Pasto–Ipiales ([[tab:m1-transito]], [[fig:m1-transito-origen]]). En
Bogotá→Sogamoso el tránsito por día pasa de 1 352 a 2 735 pasajeros (razón 2,02) mientras el origen casi no cambia (razón 1,03)
([[fig:m1-transito-mensual]]). La hipótesis de trabajo es un cambio de reporte, no de la demanda; **no está verificada**.

::: figura m1-transito-origen
Título: Proporción de pasajeros de tránsito sobre el total (origen + tránsito) por ruta y año
Fuente: Elaboración propia a partir de `results/data/m1/eda/transito_por_ruta_anio.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_transito_origen.png`. La línea discontinua marca tránsito = origen (50 %).
![Barras con el porcentaje de pasajeros en tránsito de cada ruta en 2021, 2022 y 2023, con una línea en 50 por ciento](figures/m1/m1_transito_origen.png)
:::

**Composición por clase de vehículo y calendario.** Las rutas con Bogotá y Cali o Sogamoso son de bus (más del 85 % de los
pasajeros en cada año) y en Pasto–Ipiales domina el MICROBUS ([[fig:m1-clases]]), de modo que la capacidad media por despacho
cambia dentro del periodo. Semana Santa (1,09 a 1,42) y vacaciones escolares (1,04 a 1,27) tienen razón mediana mayor que 1 en las
seis rutas, mientras que **el festivo mismo no sube la demanda del propio día** ([[tab:m1-calendario]]). [Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle).

#### Hipótesis explícitas

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila. -->

Se formulan diez hipótesis (`results/data/m1/eda/hipotesis.json`, identificadores H-M1-1 a H-M1-10). Las seis primeras son las
que pide el Anexo (día de la semana, festivos y puentes, temporadas escolares, Semana Santa, fin de año y recuperación posterior a
la pandemia). Las cuatro últimas salen de la auditoría de los datos reales (`docs/investigacion/DA-3_auditoria_fugas.md`) y de
los hallazgos de la estructura: peso del tránsito, cambio de régimen del tránsito, composición por clase y escala entre rutas.
Cada una declara su evidencia esperada **antes** de mirar el resultado; los umbrales de esa evidencia son convención del equipo
([[tab:m1-hipotesis]]).

::: tabla m1-hipotesis
Título: Hipótesis de M1, evidencia esperada y dónde se ven
Fuente: `results/data/m1/eda/hipotesis.json` (campos `enunciado`, `evidencia_esperada` y `figura_o_tabla`; resumidos). Los umbrales de «evidencia esperada» son convención del equipo.

| Id | Enunciado (resumido) | Evidencia esperada si es cierta | Figura o tabla |
|---|---|---|---|
| H-M1-1 | La demanda depende del día de la semana y esa estructura se repite cada siete días | Razón máx./mín. del perfil semanal > 1,2 en las seis rutas y fuerza semanal alta; se refutaría con perfiles planos | [[tab:m1-semanal]]; [[tab:m1-descomposicion]]; [[fig:m1-perfil-semanal]] |
| H-M1-2 | Los festivos y los puentes aumentan la demanda respecto del mismo día de la semana en días vecinos | Razón mediana > 1 en los días marcados frente al mismo día de la semana a ±42 días sin marca | [[tab:m1-calendario]] |
| H-M1-3 | Las vacaciones escolares (de la ciudad de origen de cada ruta) elevan la demanda | Razón mediana > 1 en los días de vacaciones (±42 días) | [[tab:m1-calendario]] |
| H-M1-4 | Semana Santa modifica la demanda, con un patrón distinto entre días de la semana (salida y regreso) | Razón mediana ≠ 1 en Semana Santa, con signos distintos por día (en esta sección solo se midió la razón mediana de la semana; el patrón por día no se analizó) | [[tab:m1-calendario]] |
| H-M1-5 | Diciembre y enero superan la media del año en las rutas con mayor tránsito y no se explican solo por la tendencia | Razón mes/año > 1 en diciembre o enero en la mayoría de las rutas; refutada si todas quedan por debajo de 1 | [[tab:m1-mensual]]; [[fig:m1-perfil-mensual]] |
| H-M1-6 | La demanda crece cada año en todas las rutas (recuperación posterior a la pandemia, medida como tendencia) | Variación positiva de la media de junio–diciembre 2022 vs. 2021 y 2023 vs. 2022 en las seis rutas | [[tab:m1-tendencia]]; [[fig:m1-tendencia]] |
| H-M1-7 | En las rutas con Bogotá el tránsito pesa tanto como el origen; en Pasto–Ipiales casi no hay tránsito | Tránsito entre 40 % y 70 % en los corredores de Bogotá y < 6 % en Pasto–Ipiales | [[tab:m1-transito]]; [[fig:m1-transito-origen]] |
| H-M1-8 | El tránsito de Bogotá→Sogamoso cambia de régimen desde noviembre de 2022 (el origen no) | Razón tránsito después/antes claramente > 1 con razón de origen cercana a 1 | [[fig:m1-transito-mensual]] |
| H-M1-9 | La composición por clase de vehículo cambia con el tiempo y entre sentidos | Participación de MICROBUS = 0 en 2023 en Bogotá→Cali; clases distintas en cada sentido de Pasto–Ipiales | [[fig:m1-clases]] |
| H-M1-10 | Las rutas difieren en escala entre sí y entre sentidos, así que un modelo único exige normalizar por ruta | Razón entre la mayor y la menor media diaria claramente > 1 | [[tab:m1-tendencia]]; [[fig:m1-series]] |
:::

H-M1-7 a H-M1-10 no vienen del enunciado y son hipótesis del equipo; si el jurado las considera accesorias, no afectan a las seis
obligatorias. Las decisiones de formulación de H-M1-3 y H-M1-5 están en el anexo. [Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle).

<!-- revisar: Camila — confirma los umbrales de «evidencia esperada» (1,2; 40–70 %; 6 %), que son convención del equipo y no de una norma. -->

#### Implicaciones para el modelado

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila. Fuente: results/data/m1/eda/implicaciones.json; todas las decisiones están en estado [PROPUESTO]. -->

Del descriptivo salen siete decisiones de modelado, todas en estado [PROPUESTO] hasta que las confirmen los resultados de
AN-5 ([[tab:m1-implicaciones]]). Responden a la plantilla común del núcleo §5.12 (ventana, variables de calendario, pérdida de
conteo, partición) y a tres hallazgos propios de M1.

::: tabla m1-implicaciones
Título: Implicaciones del análisis descriptivo para el modelado de M1
Fuente: `results/data/m1/eda/implicaciones.json` (campos `decision` y `base`; resumidos). Todas en estado [PROPUESTO].

| # | Tema | Decisión propuesta | En qué se basa |
|---|---|---|---|
| 1 | Ventana | Rezagos en múltiplos de 7 días (mínimo 28) y una variante de 365 días; el horizonte de 30 días obliga a pronosticar directo o recursivo, sin covariables observadas | Estacionalidad semanal con fuerza 0,13–0,66 y anual 0,41–0,84 (esta última sesgada al alza: 944 días, 2,6 ciclos y días atípicos absorbidos) |
| 2 | Variables de calendario | Día de la semana y mes por fecha; festivo, puente, Semana Santa, vacaciones escolares y `fin_de_anio` solo desde `calendario.parquet`, conocibles 30 días antes | H-M1-1 y H-M1-5 se evalúan por fecha; H-M1-2, H-M1-3 y H-M1-4 dependen del calendario |
| 3 | Pérdida | De conteo (Poisson o binomial negativa) o MAE sobre log(1 + y); cuantil alto con pérdida pinball; enmascarar `sin_registro` y `despachos_sin_pasajeros` | Variable entera ≥ 0, media diaria entre 1 426 y 3 603; 84 ceros, 82 de ellos `sin_registro` |
| 4 | Partición | Partición temporal con origen rodante desde 2021-06-01, último origen anclado al 2023-12-01 para que el test cubra el fin de año; escalas de normalización solo con train | Variación de la media jun–dic entre años de −11,2 % a 71,0 %: hay tendencia, ninguna partición aleatoria |
| 5 | Cambio de régimen | Indicadora de régimen solo con datos de train o ventana reciente para el escalado; reportar el MASE de 11001-15759 con y sin el cambio | Razón del tránsito de 2,02 entre mayo–octubre de 2022 y diciembre de 2022–mayo de 2023 en 11001-15759 <!-- revisar: Camila — `implicaciones.json` (y el texto que genera `eda.py`) describe mal la ventana: dice «entre 2022-10 y 2022-12»; las ventanas comparadas son las de `hallazgos.json`, `salto_transito` --> |
| 6 | Mayo de 2021 | Serie completa en el descriptivo con marcas; entrenar desde 2021-06-01 y no usar los ceros de mayo de 2021 como demanda | 82 días-ruta `sin_registro`, todos antes de 2021-06-01; la descomposición desde esa fecha no imputó ningún día |
| 7 | Tránsito | Modelar la serie total (origen + tránsito), usar despachos de ORIGEN para flota y explorar origen y tránsito por separado solo si se conocen 30 días antes | El tránsito supera al origen en 12 de 18 combinaciones ruta–año |
:::

Dos consecuencias para el diseño que el texto de la tabla no dice con todas las letras. Primero, la heterogeneidad entre rutas
(escala, estacionalidad semanal de 0,13 a 0,66, cambio de régimen) apunta a que un modelo global necesita normalizar por ruta
y a que reportar el error por ruta, y no solo agregado, es obligatorio (Anexo, evaluación). Segundo, el cambio de régimen de
Bogotá→Sogamoso puede dominar el error de esa ruta en el test; el descriptivo no puede decir cuánto, y por eso la implicación 5
pide reportar con y sin él.

#### Veredicto de las hipótesis

<!-- pendiente: Camila (cerrar con AN-5/CA-6) -->

Las diez hipótesis siguen en **pendiente**: la regla del núcleo §5.12 es que el veredicto se cierra después de modelar, con
evidencia de los modelos (por ejemplo, el efecto de las variables de calendario sobre el error de la regresión con calendario y
de las redes). Lo que hay ahora es el **resultado descriptivo** de cada una, que se guarda en `hipotesis.json` (campo `resultado`)
y se resume en [[tab:m1-veredicto]]. La tabla no usa las palabras «confirmada» o «refutada» y la columna «Lectura» no es un
veredicto: señala si el resultado descriptivo va en el sentido de la evidencia esperada.

En conjunto ([[tab:m1-veredicto]]), H-M1-3, 8, 9 y 10 van descriptivamente en el sentido esperado; H-M1-4 también, aunque sin
analizar el patrón por día de la semana; H-M1-7, con la salvedad del 72,7 %; y H-M1-5, sin poder separar la tendencia. H-M1-1,
2 y 6 tienen resultados mixtos. **Ningún veredicto se emite todavía.** Los puntos que más probablemente cambien al modelar son H-M1-2 y H-M1-6, porque dependen de
separar el efecto del calendario del de la tendencia, y H-M1-5, porque con dos años completos no se separa la estacionalidad
anual de la tendencia.

<!-- pendiente: Camila (cerrar con AN-5/CA-6) — pasar `veredicto` a confirmada / refutada / no concluyente en hipotesis.json con la evidencia de los modelos y regenerar esta tabla. -->

[Anexo D](#anexo-d-m1-datos-y-analisis-descriptivo-en-detalle).
