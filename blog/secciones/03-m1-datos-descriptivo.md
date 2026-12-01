## M1 — Demanda de pasajeros: datos y análisis descriptivo

<!-- pendiente: Daniel y Camila (DA-4, CA-4) -->

### Análisis descriptivo

#### Ficha del conjunto

<!-- borrador DA-9a (redactor-tecnico, Sonnet) para Daniel; las demás subsecciones son de Camila (CA-4). -->

El conjunto de M1 es el que pide el enunciado: «Operación de pasajeros y despacho de vehículos en la modalidad de transporte de
pasajeros por carretera», publicado por la Superintendencia de Transporte en el portal de datos abiertos del Estado colombiano
(datos.gov.co, identificador `eh75-8ah6`) [@supertransporte2026]. La fuente lo describe como los datos de movilidad de pasajeros
y de despachos de vehículos desde las terminales terrestres de pasajeros habilitadas u homologadas del país, y lo licencia con
Creative Commons Atribución-CompartirIgual 4.0 (CC BY-SA 4.0), que exige citar la fuente y compartir igual lo derivado
(`docs/investigacion/DA-2_fuentes_m1.md` §1.1). La consulta se hizo el 24 de noviembre de 2026; según los metadatos de la
fuente, sus filas se actualizaron por última vez el 3 de mayo de 2026 (`results/data/m1/eda/ficha.json`, campos `cita` y
`fecha_descarga`). Los municipios se identifican con la codificación DIVIPOLA del DANE, tomada de la publicación del propio DANE
en datos.gov.co (identificador `gdxc-w37w`, «actualización a corte 30 diciembre 2024», 1 122 filas, licencia CC BY-SA 4.0)
[@dane2024] (`data/fuentes.md`, sección DIVIPOLA).

**Tamaño del conjunto completo.** Tiene **49 202 812 registros y 10 variables**, con fechas de despacho desde el 2019-08-04 hasta
el 2026-04-07 una vez excluidas tres fechas imposibles (años 2202, 2222 y 6202) (`data/processed/m1/resumen_datos.json`,
bloque `conjunto_crudo`; cifras medidas con SoQL el 2026-11-24, `docs/investigacion/DA-2_fuentes_m1.md` §1.4). Cada registro es
un agregado por terminal, clase de vehículo, nivel de servicio, ruta, fecha, hora y tipo de despacho, no un viaje individual
(`ficha.json`, campo `unidad_de_observacion`).

**Periodo usado: 2021-01-01 a 2023-12-31** (36 meses continuos, 1 095 días). La fuente cubre más años, pero el volumen real es
muy desigual (`DA-2_fuentes_m1.md` §1.4):

- 2019 tiene 77 filas y 2020 tiene 14 265, frente a 9 959 766 en 2021, 12 018 845 en 2022 y 12 306 865 en 2023. Por eso
  **la caída de la pandemia (2020) no está en los datos**, y la hipótesis sobre la recuperación posterior a la pandemia se
  analiza como tendencia 2021–2023, no como un antes y un después.
- 2024 casi no tiene datos: 106 498 filas en todo el año. Enero de 2024 no tiene ninguna y de febrero a octubre hay entre 1 704
  y 3 873 filas por mes, frente a 801 799 en enero de 2021 o 1 106 919 en diciembre de 2022.
- Hay datos abundantes de nuevo en 2025 (11 667 035 filas) y 2026 (hasta el 7 de abril), pero quedan separados de 2021–2023 por el
  hueco de 2024, y el informe de fuentes cuenta solo 15 meses útiles allí (enero de 2025 a marzo de 2026), contra los 36 de
  2021–2023 (`DA-2_fuentes_m1.md` §5). Daniel decidió el periodo 2021–2023 el 24 de noviembre (núcleo §5.1 del Spec).

<!-- revisar: Daniel — el 'por qué' del periodo es una decisión tuya; confirma que la redacción refleja tu criterio. -->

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

**Criterio de selección.** Se ordenaron los pares de municipios por el mínimo de los dos sentidos, usando una muestra de 36
miércoles (uno por mes entre 2021 y 2023), y se exigió que ambos sentidos tuvieran registros en 35 o 36 de esos 36 días
(`data/processed/m1/rutas.yaml`, campo `criterios_seleccion`; `data/fuentes.md`, «Consulta del ranking de rutas»). La muestra
produjo 2 099 pares dirigidos (origen, destino). De ese orden se escogieron tres pares que representan tres situaciones:
un corredor largo y de mayor volumen, uno medio con Bogotá y uno regional y de frontera fuera de Bogotá. El criterio mide
completitud de la serie y volumen, no el comportamiento de la demanda en el tiempo.

<!-- revisar: Daniel — confirma que 'tres situaciones' resume bien por qué escogiste estos tres pares (daniel.md §3.2). -->

**Cuatro conteos que no son comparables entre sí.** Para no confundir «registros» con «filas», se reportan cuatro números con
su definición ([[tab:m1-conteos]]).

::: tabla m1-conteos
Título: Los cuatro conteos de registros y filas de M1
Fuente: `data/processed/m1/resumen_datos.json`, bloque `conteos_de_registros` (definiciones) y `results/data/m1/eda/ficha.json`, bloque `conteos`; `data/processed/m1/conteo_registros.csv` para los registros crudos de las rutas (`scripts/descargar_m1.py contar`, 2026-11-24).

| Conteo | Valor | Qué es |
|---|---:|---|
| Registros del conjunto completo | 49 202 812 | Registros de la fuente, de todas las rutas y fechas, medidos con SoQL (`count(*)`) |
| Registros crudos de las 6 rutas | 1 372 746 | Registros de la fuente, sin agrupar, de las rutas elegidas entre 2021-01-01 y 2023-12-31 |
| Filas agregadas descargadas | 25 248 | Filas que devolvió el servidor al agrupar por ruta, fecha, `tipo_despacho` y `clase_vehiculo` (base de la tabla de detalle) |
| Filas de la serie | 6 570 | Una por ruta dirigida y día: 6 rutas × 1 095 días (`demanda_diaria.parquet`) |
:::

La fuente es demasiado grande para bajarla completa, así que la agregación se hizo en el servidor con SoQL (`group by`) y solo se
descargaron las seis rutas (`data/fuentes.md`). Cada descarga mensual queda registrada con su SHA-256 (36 archivos
`AAAA-MM.parquet`, en `ficha.json`, campo `sha256`); el SHA-256 de `divipola.csv` es
`abc2608f58363cfadfdf91a56a53b944d2aa7784e200aa742c8171a2733da081` (`data/fuentes.md`). En total las seis series suman
16 218 405 pasajeros en el periodo (`ficha.json`, `conteos.pasajeros_totales`).

#### Diccionario y calidad

<!-- borrador DA-9a (redactor-tecnico, Sonnet) para Daniel. -->

**Variables y su significado en la fuente.** El conjunto tiene 10 variables. Su descripción es la que publica la
Superintendencia en el diccionario del conjunto (`columns[]` de los metadatos de la API, copia en
`data/raw/m1/views_eh75-8ah6.json`), reproducida sin modificar en `results/data/m1/eda/diccionario.json` ([[tab:m1-diccionario]]).
Todas las variables llegan como texto en el JSON de la API, incluidas las numéricas (`DA-2_fuentes_m1.md` §1.3).

::: tabla m1-diccionario
Título: Variables del conjunto `eh75-8ah6` con su descripción literal de la fuente
Fuente: `results/data/m1/eda/diccionario.json`, campo `variables` (descripción literal de los metadatos de la API de datos.gov.co, consulta del 2026-11-24).

| Variable (campo API) | Tipo (Socrata) | Descripción literal de la fuente |
|---|---|---|
| `terminal` | texto | «Corresponde a la sede de la terminal desde donde se realizan y reportan los despachos» |
| `clase_vehiculo` | texto | «Identificador numérico dado por el RUNT» |
| `nivel_servicio` | texto | «1 BASICO - CORRIENTE 2 LUJO 3 CORRIENTE DIRECTO» |
| `municipio_origen_ruta` | texto | «Código Divipola del municipio de origen de la ruta» |
| `municipio_destino_ruta` | texto | «Código Divipola del departamento de destino de la ruta» |
| `fecha_despacho` | fecha | «Fecha de realización del despacho. date (DD/MM/YYYY)» |
| `hora_despacho` | texto | «Hora 24H (hh)» |
| `tipo_despacho` | texto | «1 = Si el despacho de la ruta es en origen, y 2 = Si el despacho de la ruta es en transito» |
| `despachos` | número | «Número vehículos de transporte de pasajeros por carretera que salen desde la terminal» |
| `pasajeros` | número | «Número de pasajeros que abordaron viaje desde la terminal de transporte. Las terminales en tránsito sólo deben reportar los pasajeros que abordaron el vehículo en dicha terminal.» |
:::

**Inconsistencias entre el diccionario y los datos.** El enunciado pide documentarlas. Las filas 1 a 10 salen de comparar el
diccionario con consultas al conjunto completo (`diccionario.json`, campo `inconsistencias_informe`; informe de fuentes §1.7);
las filas 11 a 14 resumen las que aparecen en las rutas descargadas (`diccionario.json`, campo `inconsistencias_nuevas`)
([[tab:m1-inconsistencias]]).

::: tabla m1-inconsistencias
Título: Inconsistencias entre el diccionario y los datos
Fuente: `results/data/m1/eda/diccionario.json` (`inconsistencias_informe` e `inconsistencias_nuevas`); `docs/investigacion/DA-2_fuentes_m1.md` §1.7. Filas 1–10: conjunto completo, consulta del 2026-11-24. Filas 11–14: seis rutas, 2021–2023.

| # | El diccionario dice | Los datos muestran |
|---|---|---|
| 1 | `clase_vehiculo`: «Identificador numérico dado por el RUNT» | Texto: BUS, BUSETA, MICROBUS, CAMIONETA, AUTOMOVIL, CAMPERO |
| 2 | `nivel_servicio`: «1 BASICO - CORRIENTE 2 LUJO 3 CORRIENTE DIRECTO» | Texto: BASICO, LUJO y PREFERENCIAL DE LUJO (5 478 filas), valor que el diccionario no lista; no aparece CORRIENTE DIRECTO |
| 3 | `tipo_despacho`: «1 = ... origen, y 2 = ... en transito» | Texto: ORIGEN, TRANSITO |
| 4 | `municipio_destino_ruta`: «Código Divipola del departamento de destino de la ruta» | Códigos de municipio de 5 dígitos (p. ej. `76306`, Ginebra), no de departamento (2 dígitos) |
| 5 | `fecha_despacho`: «date (DD/MM/YYYY)» | Marca ISO, p. ej. `2022-06-14T00:00:00.000` |
| 6 | Descripción: «Datos disponibles desde 1 de enero de 2021» | Hay 77 filas de 2019 y 14 265 de 2020, desde 2019-08-04 |
| 7 | Frecuencia de actualización «Mensual» | La última fecha de despacho real es 2026-04-07 y la última actualización de filas fue el 2026-05-03; a 2026-11-24 el conjunto lleva unos 7 meses sin cargar datos (no se verificó si hay un corte nuevo sin publicar) |
| 8 | Sin mención de fechas inválidas | 3 filas con fecha en los años 2202, 2222 y 6202 |
| 9 | Sin mención de huecos | 2024 casi vacío (enero sin filas; de febrero a octubre, 0,3 % del volumen normal); diciembre de 2025 con cerca del 1 % del volumen normal |
| 10 | `pasajeros` y `despachos` descritos como «Número» | 13,4 % de las filas tienen `pasajeros = 0` pese a `despachos ≥ 1` |
| 11 | `pasajeros`: «Número de pasajeros que abordaron viaje desde la terminal»; `despachos`: «Número vehículos ... que salen desde la terminal» | Ruta 11001-76001, 2021-05-03: 1 despacho y 0 pasajeros en todo el día. Ruta 15759-11001, 2023-05-21: 214 despachos y 0 pasajeros en todo el día |
| 12 | `pasajeros`: «Las terminales en tránsito sólo deben reportar los pasajeros que abordaron el vehículo en dicha terminal» | En las cuatro rutas con Bogotá, la mayoría de los pasajeros se reporta en terminales de tránsito, no en la de origen (p. ej. 11001-76001: 2 517 599 en tránsito frente a 1 333 474 en origen). No hay identificador de vehículo para saber si un mismo vehículo cuenta como despacho en el origen y en cada terminal de tránsito |
| 13 | `tipo_despacho` y `clase_vehiculo`: sin mención de cambios de categoría o de reporte entre años | Ruta 11001-15759: la participación de ORIGEN en los pasajeros baja de 47,1 % (2021) a 39,2 % (2022) y 27,3 % (2023). Ruta 11001-76001: BUS pasa de 85,6 % a 89,8 % y 100,0 %, y MICROBUS de 11,9 % a 8,7 % y 0,0 %. Puede ser un cambio de reporte o de la operación: no verificado |
| 14 | Frecuencia «Mensual», sin mención de huecos | Días sin ningún registro en el periodo, todos en mayo de 2021: 11001-15759, 3; 11001-76001, 26; 15759-11001, 4; 52001-52356, 9; 52356-52001, 14; 76001-11001, 26 |
:::

La fila 7 es una observación sobre la actualización de la fuente, no sobre la calidad de las series de 2021–2023 que se usan. Las
filas 11 y 12 importan para el modelado: la segunda implica que `pasajeros` no mide solo a quien aborda en la terminal de origen,
que es lo que supone el enunciado en su lista de limitaciones, y la primera, que existen días con despachos y ningún pasajero
reportado.

<!-- revisar: Daniel — la lectura de las filas 7, 11 y 12 como 'importan para el modelado' es una interpretación del redactor; valida o ajusta. -->

**Cómo se agregan los registros.** Para cada ruta dirigida $r$, día $t$ y clave
$k = (\text{tipo\_despacho},\ \text{clase\_vehiculo})$, el servidor suma los registros crudos y se obtiene el detalle $P_{r,t,k}$
(pasajeros) y $D_{r,t,k}$ (despachos). La serie diaria es su suma sobre $k$, es decir, **origen más tránsito**
(decisión de Daniel del 24 de noviembre, núcleo §5.1):

$$
P_{r,t} = \sum_{k} P_{r,t,k}, \qquad D_{r,t} = \sum_{k} D_{r,t,k}.
$$

La fuente no tiene filas con `despachos = 0`, con `pasajeros` nulo ni con valores negativos (`DA-2_fuentes_m1.md` §1.4).
La proporción de pasajeros reportados en tránsito varía mucho entre rutas: va de 0,93 % (52001-52356) y 2,63 % (52356-52001) a
56,73 % (76001-11001), 59,72 % (15759-11001), 65,36 % (11001-15759) y 65,37 % (11001-76001) (`resumen_datos.json`,
`por_ruta[*].pct_pasajeros_transito`). Para contar vehículos y despachos de flota se usan solo los despachos de ORIGEN del detalle,
porque los de tránsito cuentan el mismo vehículo en cada terminal (núcleo §5.1, «Flota»).

**Días sin registro.** La serie se arma con una rejilla completa de fechas para cada ruta, sin huecos: $t$ recorre todos los días
de 2021-01-01 a 2023-12-31. Si un día no tiene ninguna fila en la fuente para esa ruta, se conserva la fila con
$P_{r,t} = D_{r,t} = 0$ y la marca `sin_registro = true`. Ese 0 es una **imputación, no una observación**: cada modelo decide si
lo excluye de la pérdida, lo interpola con información pasada o lo trata como cero, y nunca se marca como anómalo
(`resumen_datos.json`, campo `regla_sin_registro`). Hay 82 días así entre las seis series, todos en mayo de 2021
(`demanda_diaria.parquet`, `resumen_datos.json`): mayo de 2021 está casi vacío en la fuente (por ejemplo, la ruta 11001-76001
suma 261 pasajeros en todo el mes, según `demanda_diaria.parquet`). Por eso las series se conservan completas para el análisis
descriptivo y los modelos entrenan desde el 2021-06-01 (núcleo §5.1, clave `datos.inicio_entrenamiento`).

**Datos anómalos.** Se usan cuatro reglas, definidas en `src/m1_demanda/datos.py` y parametrizadas en `configs/m1/datos.yaml`.
La primera es la que pide el enunciado (despachos con cero pasajeros):

$$
\text{R1}_{r,t} \;=\; \neg\,\text{sin\_registro}_{r,t} \;\wedge\; D_{r,t} > 0 \;\wedge\; P_{r,t} = 0 .
$$

Las otras tres son atípicos robustos de la misma ruta, calculados solo con los días con registro. Para una serie transformada
$y_t$ (más abajo) se define la mediana móvil centrada, el residuo y una escala robusta:

$$
m_t = \operatorname{mediana}\{\, y_s : |s - t| \le h,\ s \text{ con registro} \,\}, \qquad h = \tfrac{\text{ventana} - 1}{2},
$$

$$
e_t = y_t - m_t, \qquad \hat\sigma_r = c \cdot \operatorname{mediana}_t \,\bigl|\, e_t - \operatorname{mediana}(e) \,\bigr|, \qquad c = 1{,}4826 ,
$$

con al menos `min_periodos` valores en la ventana para calcular $m_t$. $\hat\sigma_r$ es el MAD escalado de la ruta. Si el MAD es
cero o la ruta no tiene días con registro, la regla queda desactivada para esa ruta (comentario en `datos.py`). Las reglas son:

- **R2, `caida_robusta`**: $y_t = \log(1 + P_{r,t})$; marca si $e_t < -u\,\hat\sigma_r$.
- **R3, `pico_robusto`**: $y_t = \log(1 + P_{r,t})$; marca si $e_t > +u\,\hat\sigma_r$.
- **R4, `pasajeros_por_despacho_bajo`**: $y_t = \log\dfrac{1 + P_{r,t}}{1 + D_{r,t}}$; marca si $e_t < -u\,\hat\sigma_r$. Compara la
  ruta consigo misma: no usa ninguna capacidad de vehículo.

Un día es anómalo si alguna regla activa lo marca: $\text{anomalo}_{r,t} = \text{R1} \vee \text{R2} \vee \text{R3} \vee \text{R4}$.
Los parámetros están en `resumen_datos.json` (`reglas_anomalos`): ventana de 29 días ($h = 14$), `min_periodos` = 15, $c = 1{,}4826$,
$u = 10$ para R2 y R3 y $u = 8$ para R4. La [[tab:m1-marcados]] muestra cuántos días marca cada regla en cada ruta.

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

Las marcas son pocas: 29 días de 6 570 (`ficha.json`, `conteos.dias_anomalos`). Los dos casos de R1 son los de la fila 11 de la
[[tab:m1-inconsistencias]]. De los 29 días marcados, 24 caen entre el 2021-04-28 y el 2021-06-01, alrededor del hueco de mayo de
2021; los otros cinco son el 2021-01-01 (rutas 52001-52356 y 52356-52001), el 2023-01-01 (52356-52001) y el 2023-05-21 y 2023-05-22
(15759-11001) (`demanda_diaria.parquet`, columna `anomalo`; `marcas_anomalos.parquet` dice qué regla marcó cada día). Nada se
borra: los días anómalos y sin registro siguen en la serie con su marca.

**Las marcas miran el futuro y no entran a los modelos.** Las reglas R2 a R4 usan una ventana centrada y un MAD calculado con la
serie completa de la ruta, es decir, con información posterior al día marcado. Por eso `anomalo` y `sin_registro` son solo
descriptivas: no pueden usarse como variable de entrada de ningún modelo (regla 0.9 del Spec: ninguna variable de M1 puede depender
de información que no se conozca 30 días antes), y a lo sumo sirven para decidir qué días excluir de la pérdida. La auditoría de
fugas de M1 encontró que filtrar el entrenamiento con las marcas publicadas sería una fuga pequeña pero real, que con los umbrales
actuales resulta inocua (`docs/investigacion/DA-3_auditoria_fugas.md`, riesgo 2); las reglas contra fuga del arnés están en el
núcleo §5.3.

#### Variable objetivo

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila; la ficha y el diccionario son de Daniel. -->

La variable objetivo es el número de pasajeros por ruta dirigida $r$ y día $t$,

$$
y_{r,t} = P_{r,t} = \sum_{k} P_{r,t,k},
$$

es decir, **origen más tránsito**, un entero mayor o igual que cero (la agregación y la regla de los días sin registro están en
«Diccionario y calidad»). Es una variable de conteo: no hay valores negativos ni fraccionarios, y la fuente no trae filas con
`pasajeros` nulo (`DA-2_fuentes_m1.md` §1.4). Por eso la pérdida de entrenamiento debe ser de conteo o trabajar sobre
$\log(1 + y)$ (`results/data/m1/eda/implicaciones.json`, clave `perdida_conteo`, estado [PROPUESTO]). El pronóstico se pide a 30
días, así que cada serie se evalúa con origen rodante y horizonte de 1 a 30 días (núcleo §5.3).

[[tab:m1-objetivo]] resume la escala de cada ruta y los ceros. Media, mediana, mínimo y máximo se calculan solo con los días con
registro (`src/m1_demanda/eda.py`, función `tabla_objetivo`); el total de pasajeros y el conteo de ceros usan los 1 095 días.

::: tabla m1-objetivo
Título: Variable objetivo por ruta dirigida, 2021-01-01 a 2023-12-31
Fuente: `results/data/m1/eda/objetivo_por_ruta.csv` (campos `pasajeros_total`, `media_diaria`, `mediana_diaria`, `minimo`, `maximo`, `ceros`, `sin_registro`, `ceros_con_despachos`). La fila de totales suma las columnas aditivas.

| Ruta | Pasajeros, total | Media diaria | Mediana diaria | Mín. | Máx. | Días con 0 pasajeros | De ellos, sin registro | De ellos, con despachos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 3 851 073 | 3 602,5 | 3 525,0 | 0 | 7 289 | 27 | 26 | 1 |
| 76001-11001 (Cali→Bogotá) | 2 797 194 | 2 616,6 | 2 672,0 | 10 | 5 035 | 26 | 26 | 0 |
| 11001-15759 (Bogotá→Sogamoso) | 2 930 598 | 2 683,7 | 2 424,5 | 16 | 8 536 | 3 | 3 | 0 |
| 15759-11001 (Sogamoso→Bogotá) | 3 532 865 | 3 238,2 | 3 314,0 | 0 | 6 178 | 5 | 4 | 1 |
| 52001-52356 (Pasto→Ipiales) | 1 565 037 | 1 441,1 | 1 450,5 | 6 | 2 638 | 9 | 9 | 0 |
| 52356-52001 (Ipiales→Pasto) | 1 541 638 | 1 426,1 | 1 507,0 | 8 | 2 880 | 14 | 14 | 0 |
| **Total** | **16 218 405** |  |  |  |  | **84** | **82** | **2** |
:::

Lo que muestra la tabla y la [[fig:m1-series]]:

- **La escala cambia por un factor de 2,5 entre rutas.** La media diaria va de 1 426 pasajeros (Ipiales→Pasto) a 3 603
  (Bogotá→Cali) en todo el periodo (`objetivo_por_ruta.csv`). Las dos rutas de Pasto–Ipiales están en el rango de 1 400 a
  1 500 y las de Bogotá con Cali o Sogamoso entre 2 600 y 3 610.
- **Hay 84 días con cero pasajeros en 6 570 (1,3 %), y casi todos son imputación.** De los 84, 82 son días `sin_registro`
  (todos en mayo de 2021): el cero no es demanda sino ausencia de dato. Solo 2 son despachos con cero pasajeros reportados (regla
  R1; Bogotá→Cali el 2021-05-03 y Sogamoso→Bogotá el 2023-05-21). De los 29 días anómalos de la [[tab:m1-marcados]], 27 no son ceros (son caídas robustas respecto de la mediana móvil)
  y los otros 2 son justo esos dos ceros con despachos.
- **El nivel de 2021 está muy por debajo del de 2022–2023.** En la [[fig:m1-series]] se ve el escalón de la segunda mitad de
  2021 y el hueco de mayo de 2021 (barras grises), que es el motivo de que los modelos entrenen desde el 2021-06-01 y de que
  el descriptivo use ese mismo inicio para los perfiles y la descomposición (`datos.inicio_entrenamiento`,
  `eda.inicio_analisis`).
- **La demanda observada es la que quedó registrada, no la demanda latente.** Si una ruta no tiene sillas, el pasajero no
  aparece (limitación del Anexo, discutida en [[tab:m1-limitaciones]]).

::: figura m1-series
Título: Demanda diaria de pasajeros por ruta dirigida, 2021–2023, con los días sin registro y los días marcados como anómalos
Fuente: Elaboración propia a partir de `data/processed/m1/demanda_diaria.parquet` (Supertransporte, datos.gov.co `eh75-8ah6`); figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_series_rutas.png`.
![Seis paneles con la serie diaria de pasajeros de cada ruta entre 2021 y 2023; bandas grises en mayo de 2021 y cruces rojas en los días anómalos](figures/m1/m1_series_rutas.png)
:::

#### Estructura y heterogeneidad

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila. Todas las cifras de esta subsección salen de results/data/m1/eda/. -->

Salvo que se diga otra cosa, los perfiles, la descomposición y los efectos de calendario usan los días con registro desde el
2021-06-01 (`eda.inicio_analisis`); la descomposición cubre 944 días por ruta (`descomposicion_resumen.csv`, campo
`observaciones`).

**Escala y asimetría entre rutas.** La media diaria de junio a diciembre de 2023 es 4 296 (Bogotá→Sogamoso), 4 069
(Sogamoso→Bogotá), 3 617 (Bogotá→Cali), 2 991 (Cali→Bogotá), 1 846 (Ipiales→Pasto) y 1 702 (Pasto→Ipiales)
(`hallazgos.json`, bloque `escala_entre_rutas`). La mayor es 2,5 veces la menor (4 296,2 / 1 702,0). Los dos sentidos de un mismo
par no coinciden: Bogotá→Cali supera a Cali→Bogotá en 626 pasajeros por día, y en Pasto–Ipiales la dirección de mayor demanda es
Ipiales→Pasto (cálculo propio a partir de `escala_entre_rutas`). Un modelo único exige normalizar por ruta (implicación 4 de la
subsección siguiente).

**Tendencia y recuperación posterior a la pandemia.** El año 2020 no está en los datos, así que la «recuperación» solo puede
leerse como la tendencia 2021–2023. Se comparan dos ventanas equivalentes entre años, enero–abril y junio–diciembre
([[tab:m1-tendencia]], [[fig:m1-tendencia]]). Entre 2021 y 2022 la demanda sube en las seis rutas: de 9,2 % a 71,0 % en
junio–diciembre y de 83,4 % a 125,8 % en enero–abril. Entre 2022 y 2023 el cuadro es mixto: en junio–diciembre bajan
Bogotá→Cali (−11,2 %), Cali→Bogotá (−4,7 %) y Pasto→Ipiales (−0,5 %) y suben las otras tres, con Bogotá→Sogamoso (+51,5 %) muy
por encima del resto. El nivel de 2021 puede mezclar la recuperación con cambios de reporte (`hipotesis.json`, H-M1-6, que remite al núcleo §5.1), y el aumento
de Bogotá→Sogamoso coincide con el cambio de régimen del tránsito que se describe más abajo, de modo que no es una recuperación
de la demanda sin más.

::: tabla m1-tendencia
Título: Media diaria de pasajeros y variación entre años en dos ventanas equivalentes, por ruta
Fuente: `results/data/m1/eda/tendencia_anual.csv` (`media_jun_dic`, `variacion_pct_jun_dic`, `variacion_pct_ene_abr`). La ventana de junio–diciembre de 2021 arranca el 2021-06-01. Cada variación compara con el año anterior.

| Ruta | Media jun–dic 2021 | Media jun–dic 2022 | Media jun–dic 2023 | Variación jun–dic 2022 vs 2021 | Variación jun–dic 2023 vs 2022 | Variación ene–abr 2022 vs 2021 | Variación ene–abr 2023 vs 2022 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 3 729 | 4 073 | 3 617 | 9,2 % | −11,2 % | 83,4 % | −22,4 % |
| 76001-11001 (Cali→Bogotá) | 2 205 | 3 138 | 2 991 | 42,3 % | −4,7 % | 87,6 % | 6,4 % |
| 11001-15759 (Bogotá→Sogamoso) | 1 743 | 2 835 | 4 296 | 62,7 % | 51,5 % | 125,8 % | 61,0 % |
| 15759-11001 (Sogamoso→Bogotá) | 2 923 | 3 633 | 4 069 | 24,3 % | 12,0 % | 107,1 % | 3,6 % |
| 52001-52356 (Pasto→Ipiales) | 1 138 | 1 711 | 1 702 | 50,3 % | −0,5 % | 97,2 % | 15,3 % |
| 52356-52001 (Ipiales→Pasto) | 990 | 1 693 | 1 846 | 71,0 % | 9,0 % | 115,0 % | 31,0 % |
:::

::: figura m1-tendencia
Título: Media diaria de pasajeros por ruta en enero–abril y en junio–diciembre, 2021–2023 (proxy de recuperación; 2020 no está en los datos)
Fuente: Elaboración propia a partir de `results/data/m1/eda/tendencia_anual.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_tendencia_anual.png`.
![Dos paneles con la media diaria de cada ruta en 2021, 2022 y 2023, uno para enero a abril y otro para junio a diciembre](figures/m1/m1_tendencia_anual.png)
:::

**Estacionalidad semanal.** El perfil por día de la semana (media del día dividida por el promedio de las siete medias) separa
a las rutas ([[tab:m1-semanal]], [[fig:m1-perfil-semanal]]). Bogotá→Sogamoso tiene el contraste mayor (viernes 1,29 veces la
media, domingo 0,85) y Bogotá→Cali el menor (viernes 1,09, martes 0,94). En las dos rutas que llegan a Bogotá desde Sogamoso y
desde Cali el pico cae el lunes; en las otras cuatro, entre el viernes y el sábado. Es una lectura de los datos, no una
explicación causal.

::: tabla m1-semanal
Título: Día pico y día valle del perfil semanal por ruta, desde 2021-06-01
Fuente: `results/data/m1/eda/perfil_semanal.csv` (campo `razon_vs_media_semanal`); la columna «Pico / valle» es la razón entre las dos razones anteriores (cálculo propio).

| Ruta | Día pico (razón con la media semanal) | Día valle (razón con la media semanal) | Pico / valle |
|---|---|---|---:|
| 11001-76001 (Bogotá→Cali) | viernes (1,09×) | martes (0,94×) | 1,16 |
| 76001-11001 (Cali→Bogotá) | lunes (1,07×) | miércoles (0,92×) | 1,17 |
| 11001-15759 (Bogotá→Sogamoso) | viernes (1,29×) | domingo (0,85×) | 1,52 |
| 15759-11001 (Sogamoso→Bogotá) | lunes (1,14×) | miércoles (0,89×) | 1,28 |
| 52001-52356 (Pasto→Ipiales) | sábado (1,22×) | domingo (0,88×) | 1,38 |
| 52356-52001 (Ipiales→Pasto) | viernes (1,12×) | domingo (0,84×) | 1,32 |
:::

::: figura m1-perfil-semanal
Título: Perfil semanal de la demanda por ruta (media del día sobre la media semanal), desde 2021-06-01
Fuente: Elaboración propia a partir de `results/data/m1/eda/perfil_semanal.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_perfil_semanal.png`.
![Seis líneas, una por ruta, con la razón entre la media de cada día de la semana y la media semanal](figures/m1/m1_perfil_semanal.png)
:::

**Descomposición en tendencia y estacionalidad.** Se aplicó MSTL (statsmodels) a $\log(1 + y_{r,t})$ con periodos 7 y 365, de modo
que los componentes semanal y anual son multiplicativos en la escala original: $\log(1 + y) = T + S_{7} + S_{365} + R$. Los
dos componentes estacionales se estiman con grado 0 y ventanas fijas (`VENTANAS_MSTL` en `eda.py`); el MSTL es aditivo en $\log(1 + y)$, es decir, multiplicativo en la escala de $1 + y$. Como la llamada usa `robust=True`, el componente anual **no es periódico**: los pesos robustos lo dejan absorber días atípicos. La
«fuerza» de un componente $C$ frente al residuo $R$ es

$$
F_C = \max\!\left(0,\; 1 - \frac{\operatorname{Var}(R)}{\operatorname{Var}(C + R)}\right),
$$

calculada en `eda.fuerza` [@hyndman2021, sec. 4.3] <!-- TODO(cita): año de la 3.ª edición de Hyndman y Athanasopoulos (references.bib, `hyndman2021`) -->. [[tab:m1-descomposicion]]
da los resultados y la [[fig:m1-descomp-cali]] y la [[fig:m1-descomp-pasto]] muestran dos rutas (las seis descomposiciones están en
`blog/docs/figures/m1/`).

La fuerza semanal va de 0,13 (Bogotá→Cali) a 0,66 (Pasto→Ipiales), y la razón máximo/mínimo del ciclo semanal, de 1,19 a 1,48.
La semana importa mucho en Pasto–Ipiales y poco en Bogotá→Cali. **La fuerza anual (0,41 a 0,84) no debe leerse como
estacionalidad anual confirmada**: con 944 días hay unos 2,6 ciclos anuales, cada día del año se estima con 2 o 3 puntos y la
fuerza sale sesgada hacia arriba. Con ruido blanco de 944 días y esta misma configuración (robusta), la fuerza anual es 0,15 en promedio (entre 0,07 y 0,22 en 20 semillas; sin pesos robustos sería 0,39), así que el piso de ruido es bajo; el problema es que el componente anual además absorbe días atípicos: el 2023-05-21 de Sogamoso→Bogotá (0 pasajeros con 214 despachos, día anómalo) quedó dentro de él, y sin los días en que el componente se aparta de su valor del año anterior o siguiente la fuerza anual de esa ruta baja de 0,836 a 0,377 (`alucinaciones/evidencias/CA-10/experimento_mstl_ruido_salida.txt`). El 0,84 de esa ruta refleja ese día atípico, no una estacionalidad anual.
La tendencia (ventana mayor de 365 días) tampoco recoge la recuperación del primer año (figura de Bogotá→Cali: tendencia casi
plana entre 8,1 y 8,3 en $\log(1 + y)$ pese al escalón de 2021).

::: tabla m1-descomposicion
Título: Fuerza de la tendencia, de la estacionalidad semanal y de la anual (MSTL sobre log(1 + pasajeros)) por ruta
Fuente: `results/data/m1/eda/descomposicion_resumen.csv` (`fuerza_tendencia`, `fuerza_semanal`, `fuerza_anual`, `razon_max_min_semanal`; 944 observaciones por ruta, sin días imputados). La fuerza anual está sesgada al alza y en Sogamoso→Bogotá la inflan días atípicos (ver texto).

| Ruta | Fuerza de la tendencia | Fuerza semanal | Fuerza anual (sesgada al alza) | Razón máx./mín. del ciclo semanal |
|---|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 0,26 | 0,13 | 0,49 | 1,19 |
| 76001-11001 (Cali→Bogotá) | 0,53 | 0,18 | 0,53 | 1,21 |
| 11001-15759 (Bogotá→Sogamoso) | 0,78 | 0,39 | 0,41 | 1,48 |
| 15759-11001 (Sogamoso→Bogotá) | 0,47 | 0,37 | 0,84 | 1,28 |
| 52001-52356 (Pasto→Ipiales) | 0,77 | 0,66 | 0,53 | 1,39 |
| 52356-52001 (Ipiales→Pasto) | 0,82 | 0,41 | 0,42 | 1,30 |
:::

::: figura m1-descomp-cali
Título: Descomposición MSTL (periodos 7 y 365) de la ruta Bogotá→Cali (11001-76001), desde 2021-06-01
Fuente: Elaboración propia a partir de `results/data/m1/eda/descomposicion.parquet`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_descomposicion_11001-76001.png`. El componente anual no es periódico exacto (pesos robustos), está estimado con unos 2,6 ciclos y puede absorber días atípicos.
![Cinco paneles: serie observada en log(1 + pasajeros), tendencia, estacionalidad semanal, estacionalidad anual y residuo de Bogotá a Cali](figures/m1/m1_descomposicion_11001-76001.png)
:::

::: figura m1-descomp-pasto
Título: Descomposición MSTL (periodos 7 y 365) de la ruta Pasto→Ipiales (52001-52356), desde 2021-06-01
Fuente: Elaboración propia a partir de `results/data/m1/eda/descomposicion.parquet`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_descomposicion_52001-52356.png`. El componente anual no es periódico exacto (pesos robustos), está estimado con unos 2,6 ciclos y puede absorber días atípicos.
![Cinco paneles: serie observada en log(1 + pasajeros), tendencia, estacionalidad semanal, estacionalidad anual y residuo de Pasto a Ipiales](figures/m1/m1_descomposicion_52001-52356.png)
:::

**Estacionalidad anual y fin de año.** La evidencia directa son los perfiles mensuales de los dos años completos (2022 y 2023):
media diaria del mes dividida por la media diaria del año ([[tab:m1-mensual]], [[fig:m1-perfil-mensual]]). Diciembre queda por
encima de la media del año en 11 de las 12 combinaciones ruta–año (la excepción es Ipiales→Pasto en 2023, 0,99), y enero no
tiene un patrón común: va de 0,77 a 1,20. La consistencia entre años es desigual: la correlación del perfil mensual entre 2022 y
2023 es 0,77 en Bogotá→Sogamoso, 0,68 y 0,66 en Cali→Bogotá y Bogotá→Cali, 0,33 y 0,26 en Sogamoso→Bogotá e Ipiales→Pasto, y
−0,15 en Pasto→Ipiales (`hallazgos.json`, `consistencia_anual`). El diciembre de 2022 de Bogotá→Sogamoso (1,77) coincide con el
salto del tránsito de noviembre de 2022 y no se puede separar de él. Con solo dos años no se separa la tendencia de la
estacionalidad.

::: tabla m1-mensual
Título: Razón entre la media diaria del mes y la del año (diciembre y enero de los años completos) y consistencia entre años, por ruta
Fuente: `results/data/m1/eda/perfil_mensual.csv` (`razon_vs_media_anual`, solo `anio_completo` = verdadero: 2022 y 2023) y `results/data/m1/eda/hallazgos.json` (`consistencia_anual.corr_por_ruta`).

| Ruta | Diciembre 2022 | Diciembre 2023 | Enero 2022 | Enero 2023 | Correlación del perfil mensual 2022–2023 |
|---|---:|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 1,07 | 1,29 | 1,16 | 1,16 | 0,66 |
| 76001-11001 (Cali→Bogotá) | 1,19 | 1,09 | 1,07 | 1,20 | 0,68 |
| 11001-15759 (Bogotá→Sogamoso) | 1,77 | 1,27 | 0,86 | 0,96 | 0,77 |
| 15759-11001 (Sogamoso→Bogotá) | 1,07 | 1,25 | 1,07 | 0,93 | 0,33 |
| 52001-52356 (Pasto→Ipiales) | 1,16 | 1,07 | 0,87 | 1,06 | −0,15 |
| 52356-52001 (Ipiales→Pasto) | 1,25 | 0,99 | 0,77 | 0,98 | 0,26 |
:::

::: figura m1-perfil-mensual
Título: Perfil mensual de la demanda por ruta (media del mes sobre la media del año, promedio de 2022 y 2023)
Fuente: Elaboración propia a partir de `results/data/m1/eda/perfil_mensual.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_perfil_mensual.png`. Dos años completos: la tendencia no está separada.
![Seis líneas, una por ruta, con la razón de cada mes con la media del año, promediada entre 2022 y 2023](figures/m1/m1_perfil_mensual.png)
:::

**El tránsito pesa tanto como el origen y cambia de régimen.** La serie suma origen y tránsito, y en cuatro de las seis rutas el
tránsito es la mayor parte: la proporción de pasajeros en tránsito está entre 52,9 % y 72,7 % en las rutas con Bogotá y por debajo
de 6 % en Pasto–Ipiales ([[tab:m1-transito]], [[fig:m1-transito-origen]]). El tránsito supera al origen en 12 de las 18
combinaciones ruta–año (`hipotesis.json`, H-M1-7). El caso más claro es Bogotá→Sogamoso: del periodo mayo–octubre de 2022 al de
diciembre de 2022 a mayo de 2023, el tránsito por día pasa de 1 352 a 2 735 pasajeros (razón 2,02) mientras el origen casi no
cambia (1 020 a 1 048, razón 1,03) y los despachos de tránsito por día tampoco (223,6 a 228,3); en cambio, los pasajeros de
MICROBUS en tránsito por día pasan de 35 a 298 ([[fig:m1-transito-mensual]]; `hallazgos.json`, `salto_transito`). Con el mismo
número de despachos y el doble de pasajeros, y la aparición de una clase de vehículo en tránsito, la hipótesis de trabajo es un
cambio de reporte, no de la demanda; **no está verificada** <!-- revisar: Daniel, Camila — ¿hay manera de confirmar con la Supertransporte si cambió el reporte de tránsito en noviembre de 2022? -->.

::: tabla m1-transito
Título: Proporción de pasajeros en tránsito sobre el total (origen + tránsito), por ruta y año
Fuente: `results/data/m1/eda/hallazgos.json`, `transito_vs_origen.filas[*].pct_transito` (los mismos valores están en `transito_por_ruta_anio.csv`).

| Ruta | 2021 | 2022 | 2023 |
|---|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 66,8 % | 67,8 % | 61,3 % |
| 76001-11001 (Cali→Bogotá) | 54,8 % | 56,3 % | 58,3 % |
| 11001-15759 (Bogotá→Sogamoso) | 52,9 % | 60,8 % | 72,7 % |
| 15759-11001 (Sogamoso→Bogotá) | 62,7 % | 58,1 % | 59,4 % |
| 52001-52356 (Pasto→Ipiales) | 0,0 % | 2,4 % | 0,0 % |
| 52356-52001 (Ipiales→Pasto) | 0,8 % | 5,5 % | 0,9 % |
:::

::: figura m1-transito-origen
Título: Proporción de pasajeros de tránsito sobre el total (origen + tránsito) por ruta y año
Fuente: Elaboración propia a partir de `results/data/m1/eda/transito_por_ruta_anio.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_transito_origen.png`. La línea discontinua marca tránsito = origen (50 %).
![Barras con el porcentaje de pasajeros en tránsito de cada ruta en 2021, 2022 y 2023, con una línea en 50 por ciento](figures/m1/m1_transito_origen.png)
:::

::: figura m1-transito-mensual
Título: Pasajeros por día de origen y de tránsito en Bogotá→Sogamoso (11001-15759), promedio mensual, con el mes de referencia 2022-11
Fuente: Elaboración propia a partir de `results/data/m1/eda/transito_mensual.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_transito_mensual.png`.
![Líneas mensuales de pasajeros por día en origen, en tránsito y en tránsito solo de microbús para Bogotá a Sogamoso, con un salto del tránsito en noviembre de 2022](figures/m1/m1_transito_mensual.png)
:::

**Composición por clase de vehículo.** Las seis rutas no usan la misma flota ([[fig:m1-clases]]). Las rutas con Bogotá y Cali o
Sogamoso son de bus (más del 85 % de los pasajeros en cada año), mientras que en Pasto–Ipiales domina el MICROBUS con 64,5 % en
Pasto→Ipiales y 61,1 % en Ipiales→Pasto en 2023, y el resto es asimétrico entre sentidos: CAMPERO (32,6 %) en la ida y CAMIONETA
(31,4 %) en el regreso (`hipotesis.json`, H-M1-9; `clases_por_ruta_anio.csv`). En Bogotá→Cali el MICROBUS pasa de 11,9 % de los
pasajeros en 2021 a 8,7 % en 2022 y 0,0 % en 2023 (0,016 %, `hallazgos.json`, `microbus`), de modo que la capacidad media por
despacho cambia dentro del periodo. Eso importa para el dimensionamiento (sección «Operación»), que usa la composición de train.

::: figura m1-clases
Título: Composición por clase de vehículo (porcentaje de los pasajeros) por ruta y año
Fuente: Elaboración propia a partir de `results/data/m1/eda/clases_por_ruta_anio.csv`; figura generada por `src/viz/figs_m1_datos.py` en `blog/docs/figures/m1/m1_clases_rutas.png`.
![Barras apiladas con el porcentaje de pasajeros por clase de vehículo en cada ruta y año, de 2021 a 2023](figures/m1/m1_clases_rutas.png)
:::

**Festivos, puentes, vacaciones escolares y Semana Santa.** Para cada día marcado en el calendario exógeno
(`data/processed/m1/calendario.parquet`, fuentes en `data/fuentes.md`; los festivos y su traslado al lunes salen de la Ley 51 de 1983 [@congreso1983], las vacaciones escolares de los calendarios académicos de cada secretaría certificada, listados por el Ministerio de Educación [@mineducacion2021], bajo el marco del art. 2.4.3.4.1 del Decreto 1075 de 2015 <!-- TODO(cita): título, fecha y URL oficial del Decreto 1075 de 2015 (no están en `data/fuentes.md` ni en `CA-1_*.md`; solo el artículo, citado en el considerando de la Res. 2204 de 2021 de Bogotá) -->, y el fin de año de la Resolución 264 de 2020 [@mintransporte2020, art. 8]) se calcula la razón entre su demanda y la media del mismo
día de la semana a ±42 días sin esa marca (`eda.efecto_calendario`, `eda.ventana_calendario_dias`). Las vacaciones escolares usan
el calendario de la ciudad de origen de cada ruta. La ventana mira a los dos lados de la fecha, así que es una medida descriptiva
y no una variable de modelo. [[tab:m1-calendario]] muestra la **mediana** de esas razones por ruta.

::: tabla m1-calendario
Título: Mediana de la razón entre la demanda de los días marcados y la del mismo día de la semana a ±42 días, por ruta y tipo de día
Fuente: `results/data/m1/eda/efectos_calendario.csv` (`razon_mediana`; última fila: `n_dias`, mínimo y máximo entre rutas) calculado sobre `data/processed/m1/calendario.parquet` (CA-1, `sha256` c29dc412857e31bbbab647ae9d0f96a9b31deff8ad43fd7cde15790960ae2fb9, citado en `hipotesis.json`). Desde 2021-06-01, sin días `sin_registro`.

| Ruta | Festivo | Puente | Vacaciones escolares (ciudad de origen) | Semana Santa |
|---|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 1,04 | 1,08 | 1,27 | 1,42 |
| 76001-11001 (Cali→Bogotá) | 1,13 | 1,11 | 1,22 | 1,32 |
| 11001-15759 (Bogotá→Sogamoso) | 0,83 | 0,97 | 1,23 | 1,33 |
| 15759-11001 (Sogamoso→Bogotá) | 0,98 | 1,01 | 1,09 | 1,09 |
| 52001-52356 (Pasto→Ipiales) | 0,81 | 1,01 | 1,07 | 1,24 |
| 52356-52001 (Ipiales→Pasto) | 0,88 | 0,95 | 1,04 | 1,19 |
| Días marcados por ruta | 47 | 101 | 224–231 | 14 |
:::

Semana Santa (1,09 a 1,42) y vacaciones escolares (1,04 a 1,27) tienen razón mediana mayor que 1 en las seis rutas. De H-M1-4 solo se analizó la razón mediana de la semana completa; la parte del enunciado sobre un patrón distinto entre salida y regreso no se analizó. **El festivo
mismo no sube la demanda del propio día**: la mediana queda por debajo de 1 en cuatro de seis rutas (0,81 a 0,98) y el promedio
ponderado es 0,95 (`hipotesis.json`, H-M1-2). El puente, el fin de semana largo que incluye el festivo (definición del equipo, `data/fuentes.md`), queda entre 0,95 y 1,11. Una
lectura posible es que el viaje se concentra en los días contiguos al festivo y no en el festivo, pero esta tabla no separa
salida y regreso y no se ha probado <!-- revisar: Camila — ¿quieres decir algo más sobre festivo vs. puente, o dejarlo como observación? -->. Las razones no controlan la tendencia ni la
temporada: la ventana de ±42 días las reduce, no las elimina.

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

**Decisiones de formulación.** H-M1-3 se mide con la columna de vacaciones de la **ciudad de origen** de cada ruta, no con la de
Bogotá (decisión de Camila del 26-nov, `hipotesis.json`). H-M1-5 se mide solo con el perfil mensual: el calendario ya tiene la
columna `fin_de_anio` (10 de diciembre a 15 de enero, Resolución 264 de 2020, art. 8 [@mintransporte2020, art. 8], ver `data/fuentes.md`) que usarán los
modelos, pero la hipótesis descriptiva no la usa (decisión de Camila del 26-nov). H-M1-7 a H-M1-10 no vienen del enunciado y
son hipótesis del equipo; si el jurado las considera accesorias, no afectan a las seis obligatorias.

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

La regla del núcleo §5.12 es que el veredicto se cierra después de modelar. Aquí se cierra con `src/m1_demanda/veredictos.py`
(`configs/m1/veredictos.yaml`), que escribe el detalle en `results/data/m1/eda/veredictos.json` y cambia solo `veredicto` y
`evidencia` en `hipotesis.json`. La regla la propuso la orquestadora y Camila la revisó y decidió el 1-dic:

- **(a) Evidencia descriptiva.** Se compara el `resultado` de cada hipótesis con su `evidencia_esperada`. Los umbrales y enunciados no se
  tocan, salvo dos excepciones decididas: en H-M1-1, (a) no se cumple solo si alguna ruta tiene perfil plano (razón máx/mín ≤ 1, lo que
  su evidencia esperada llama refutación) y es mixta si todas superan 1 pero alguna no llega a 1,2; en H-M1-7, el tope de 70 % se aplica y
  se informa, pero rebasarlo en el sentido del enunciado no cuenta en contra. Si el enunciado dice «en todas las rutas» (H-M1-6), basta una
  ruta que falle. En H-M1-5 la evidencia esperada pide «la mayoría de las rutas». En las demás, (a) se cumple si todas las celdas
  ruta × marca van en el sentido esperado, no se cumple si ninguna y es mixta si algunas.
- **(b) Evidencia de modelado.** Es la regresión con calendario ajustada solo con datos hasta el 2022-12-31 (un Ridge por ruta sobre
  log(1 + pasajeros)), y la lectura depende de la hipótesis. H-M1-1: la razón de efectos de día de la semana. H-M1-2 y H-M1-3: el signo
  del coeficiente de la marca. H-M1-4: como la hipótesis es de dos colas, el efecto de jueves y viernes santos frente al del resto de la
  semana (apoya si difieren en signo en la mayoría de las rutas). H-M1-5: el efecto total de vacaciones escolares más fin de año. H-M1-10:
  el código (los modelos normalizan por ruta). H-M1-6, 7, 8 y 9 no tienen (b): H-M1-6, 7 y 9 son de datos y H-M1-8 se decide solo con (a).
- **Veredicto.** (a) se cumple y (b) apoya o no aplica: *confirmada*. (a) mixta, o (a) se cumple pero (b) no apoya, o (a) no se cumple
  pero (b) apoya: *no concluyente*. (a) no se cumple y (b) no apoya: *refutada*. Nada de prueba decide: el MASE de prueba y el contraste
  de CA-6 de H-M1-8, y el sesgo de la GRU en días con y sin marca, se guardan como contexto rotulado, y una prueba comprueba que
  cambiarlos no cambia el veredicto.

Cómo leer los coeficientes: son efectos parciales sobre log(1 + pasajeros), condicionados a las medias recientes de la propia regresión y
a las otras marcas, y no tienen un error estándar válido (cada fecha objetivo se repite hasta 30 veces, una por horizonte). No se comparan
uno a uno con la razón descriptiva; solo su signo se usa como evidencia.

Tres umbrales cuantifican palabras del enunciado que la evidencia esperada deja sin número y están en el YAML (decididos por
Camila el 1-dic): «claramente mayor que 1» es 1,2 (el de H-M1-1), «cercana a 1» es 1 ± 0,10 y «MICROBUS = 0» es menos de 0,05 %.
Ojo: en 2023 MICROBUS no es cero exacto, son unos 200 pasajeros (0,0158 %), que redondean a 0,0 %.

::: tabla m1-veredicto
Título: Veredicto y evidencia de las hipótesis de M1
Fuente: `results/data/m1/eda/veredictos.json` y `results/data/m1/eda/hipotesis.json`; coeficientes de la regresión con calendario ajustada solo con datos hasta el 2022-12-31 (`configs/m1/referencia.yaml`); MASE de prueba de `results/data/m1/summary.json` y contraste ex post de `results/data/m1/negocio/resumen.json`. Cifras de (a) resumidas de [[tab:m1-hipotesis]] y de esta sección.

| Id | Veredicto | Evidencia (a) descriptiva | Evidencia (b) de modelado |
|---|---|---|---|
| H-M1-1 | no concluyente | Razón pico/valle del perfil semanal > 1 en las seis rutas y > 1,2 en cuatro; Bogotá→Cali (1,16) y Cali→Bogotá (1,17) no llegan a 1,2 (mixta) | Razón de efectos de día en la regresión entre 1,13 y 1,38; supera 1,2 en cuatro rutas (mixta) |
| H-M1-2 | no concluyente | Festivo: razón mediana > 1 en 2 de 6 rutas (0,81–1,13); puente: en 4 de 6 (0,95–1,11) | Coeficiente de festivo negativo en las seis rutas (−0,34 a −0,01); de puente positivo en las seis (0,02 a 0,19) |
| H-M1-3 | confirmada | Vacaciones escolares: razón mediana de 1,04 a 1,27, > 1 en las seis rutas | Coeficiente positivo en las seis rutas (0,03 a 0,24) |
| H-M1-4 | no concluyente | Razón mediana de 1,09 a 1,42 (> 1 en las seis); por día de la semana hay razones por encima y por debajo de 1 en cada ruta (viernes < 1 en las seis) | Efecto de jueves y viernes santos (`semana_santa` + `jueves_viernes_santo`) de signo opuesto al del resto de la semana en 3 rutas (11001-76001, 15759-11001, 76001-11001) y del mismo signo en 3 (mixta) |
| H-M1-5 | confirmada | Diciembre sobre la media anual en las seis rutas (1,11 a 1,52); la tendencia no se separa con 2 años | Efecto total vacaciones escolares + fin de año positivo en las seis rutas (0,03 a 0,22); el de fin de año solo es de signo mixto porque en train está anidado en vacaciones |
| H-M1-6 | refutada | Jun–dic 2022 vs. 2021 crece en las seis, pero 2023 vs. 2022 baja en tres (−11,2 %, −0,5 % y −4,7 %) | No aplica (hipótesis de datos) |
| H-M1-7 | confirmada | Tránsito de 52,9 % a 72,7 % en los corredores de Bogotá (≥ 40 % en todas las rutas y años); < 6 % en Pasto–Ipiales; 17 de 18 celdas dentro de 40–70 %, y Bogotá→Sogamoso 2023 (72,7 %) rebasa el tope en el sentido del enunciado (excepción decidida: no cuenta en contra) | No aplica |
| H-M1-8 | confirmada | Tránsito por día × 2,02 y origen × 1,03 desde nov-2022 (6 meses antes y 6 después) | No aplica a la regla. Contexto de prueba (no decide): Bogotá→Sogamoso es la ruta de mayor MASE en la GRU (1,48 frente a 1,18 de la siguiente), en la regresión (1,63 frente a 1,40) y en el ingenuo (1,85 frente a 1,68); CA-6: 139 vehículos observados frente a 80 de punto y 115 del cuantil 0,9 |
| H-M1-9 | confirmada | MICROBUS en Bogotá→Cali: 11,9 %, 8,7 % y 0,016 % (2021–2023); Pasto–Ipiales: CAMPERO en la ida, CAMIONETA en el regreso | No aplica |
| H-M1-10 | confirmada | Media diaria jun–dic 2023 de 1 702 a 4 296 (razón 2,52); entre sentidos la razón es de 1,06 a 1,21 | Los modelos normalizan por ruta: la GRU y el MLP usan la escala de la ventana y un embedding de ruta (`redes.py`); la regresión ajusta un Ridge por ruta |
:::

El resultado está en [[tab:m1-veredicto]].

**Qué se confirmó.** Seis de diez: H-M1-3 (las vacaciones escolares elevan la demanda: razón mediana > 1 y coeficiente positivo en las seis
rutas), H-M1-5 (diciembre sobre la media anual en las seis rutas y efecto total de vacaciones más fin de año positivo en las seis),
H-M1-7 (el tránsito pesa al menos 40 % en los corredores de Bogotá y casi no existe en Pasto–Ipiales; 17 de 18 celdas dentro de 40–70 % y la
18.ª, Bogotá→Sogamoso 2023 con 72,7 %, rebasa el tope en el sentido del enunciado), H-M1-8 (el tránsito de Bogotá→Sogamoso se duplica sin salto del
origen), H-M1-9 y H-M1-10 (composición por clase y escala). En H-M1-5, «no se explica solo por la tendencia» sigue sin poder separarse con
2 años completos.

**Qué se refutó.** Una de diez: H-M1-6, porque la demanda no crece en todas las rutas en 2023 frente a 2022.

**Qué quedó sin decidir.** Tres de diez: H-M1-1, 2 y 4.
- H-M1-1: el perfil semanal no es plano en ninguna ruta (todas > 1,16 y fuerza semanal de 0,13 a 0,66), pero Bogotá→Cali (1,16) y
  Cali→Bogotá (1,17) no llegan al 1,2 de la evidencia esperada, y la regresión da una razón de efectos de día por encima de 1,2 en solo
  cuatro rutas.
- H-M1-2: los festivos van contra la hipótesis (razón mediana < 1 en cuatro rutas y coeficiente negativo en las seis) y los puentes a
  favor (coeficiente positivo en las seis, pero razón mediana cerca de 1). Festivo y puente se solapan: la correlación entre ambas marcas
  en train es 0,42 y 18 de los 29 festivos de train son puente. En los lunes de puente el efecto es festivo + puente, positivo en
  Bogotá→Cali (0,02) y Cali→Bogotá (0,13), donde el descriptivo también da razón mediana > 1, y negativo en las otras cuatro rutas.
- H-M1-4: el descriptivo muestra razones por encima y por debajo de 1 según el día en cada ruta, pero el (b) es mixto: el efecto de jueves
  y viernes santos tiene signo opuesto al del resto de la semana en 3 rutas y el mismo en 3. Es una prueba débil: en train hay una sola
  Semana Santa (2022), con 7 días de `semana_santa` y 2 de `jueves_viernes_santo`, y un coeficiente por marca no capta el patrón por día
  completo (salida y regreso).

**Colinealidad de H-M1-5.** En train (2021-06-01 a 2022-12-31) `fin_de_anio` son 59 días y están anidados en las vacaciones escolares: 59 de 59
en cuatro ciudades y 57 de 59 en Cali, con correlación de 0,57 a 0,60. Por eso el coeficiente de fin de año por sí solo (positivo en cuatro rutas
y negativo en dos, casi nulo) no es interpretable y se lee el efecto total. Las medias recientes de la propia regresión (7 y 28 días)
también pueden absorber parte del nivel de diciembre (no se verificó).

**Qué implica para el modelado.** La variable de calendario con evidencia a favor en las dos fuentes es vacaciones escolares (y, junto con
ella, fin de año). Puentes tiene coeficiente positivo pero razón mediana cercana a 1 (efecto pequeño); el festivo solo, con signo negativo,
no debe esperarse que aumente la demanda, pero en un lunes de puente el efecto conjunto puede ser positivo en algunas rutas. El cambio de
régimen de Bogotá→Sogamoso sigue siendo la ruta más difícil para los tres modelos (contraste de prueba, no una causa demostrada: el MASE alto
puede tener otras razones), por lo que su error se reporta aparte. Como contexto rotulado de prueba, el sesgo relativo medio de la GRU en
días con marca no tiene un signo común entre rutas (`veredictos.json`, `contexto_prueba`).

Si se vuelve a correr `run.py m1-eda`, `hipotesis.json` vuelve a `pendiente` hasta correr `veredictos.py`.
