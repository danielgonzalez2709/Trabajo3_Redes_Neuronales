## M2 — Conducción distractiva (imágenes)

<!-- JO-2 (redactor-tecnico, Sonnet) para José. Toda cifra sale de results/data/m2/eda/ (incluida anotacion/) o de results/data/m2/particion/resumen.json; la ruta va entre paréntesis o en la fuente de cada tabla o figura. Las subsecciones «Implicaciones» y «Veredicto» son parciales hasta JO-5/JO-6/JO-10. -->

<!-- pendiente: José (caso de uso, modelos y fundamentación de M2: otras tareas) -->

### Análisis descriptivo

Las imágenes de M2 son fotografías de conductores tomadas con teléfonos en Bangladesh, según la fuente. Esta sección describe el
conjunto tal como entra al modelado y lo que implica para evaluarlo; ninguna frase atribuye a los datos un patrón que la fuente no
declare ni que no se haya medido aquí. Lo que la fuente no etiqueta (ángulo, tipo de vehículo) se declara como anotación nuestra,
con su método y sus límites, en «Estructura y heterogeneidad».

#### Ficha del conjunto

El conjunto es el que pide el enunciado: *Multi-Class Driver Behavior Image Dataset*, versión 1, publicado en Mendeley Data (`results/data/m2/eda/ficha.json`); su cita completa y la del artículo que lo describe están en el anexo.

La descarga fue el **27 de noviembre de 2026**; el archivo es un solo `.zip` de 2 556 850 881 bytes cuyo SHA-256 está registrado
(`ficha.json`, `fecha_descarga` y `sha256`; `procesado.json`, `config.entrada.tamano_bytes_esperado`). La [[tab:m2-ficha]] resume lo
medido.

::: tabla m2-ficha
Título: Ficha del conjunto Multi-Class Driver Behavior Image Dataset tal como entra a M2
Fuente: `results/data/m2/eda/ficha.json` (`n_registros`, `n_variables`, `conteos.total_en_zip`, `conteos.ilegibles`, `conteos.legibles`, `conteos.por_clase_en_zip`, `conteos.por_clase_legibles`, `conteos.formatos`, `conteos.resoluciones_tras_exif_mas_frecuentes`, `conteos.resoluciones_distintas_tras_exif`, `conteos.exif`). Datos de Afridi et al. (2024), descarga del 2026-11-27. El porcentaje de 640×480 no está en el archivo: es 6 629 / 7 276.

| Concepto | Valor |
|---|---|
| Unidad de observación | una fotografía de un conductor dentro de un vehículo, etiquetada con una de 5 clases; la clase es la carpeta |
| Imágenes en el .zip | 7 286 |
| Imágenes ilegibles (excluidas) | 10 (6 de `other_activities` y 4 de `turning`) |
| Imágenes legibles (las que entran a M2) | 7 276 |
| Clases | 5: `other_activities`, `safe_driving`, `talking_phone`, `texting_phone`, `turning` |
| Variables | 2 (la imagen y la clase); la fuente no trae metadatos por imagen |
| Formatos originales | 7 076 JPEG y 200 PNG (los 200 PNG son RGBA con alfa totalmente opaco) |
| Resolución más frecuente tras la orientación EXIF | 640×480 en 6 629 imágenes (91,1 %) |
| Resoluciones distintas tras EXIF | 32 (otras frecuentes: 3072×4096 en 262, 683×384 en 183, 2460×3280 en 136) |
| Cámaras según EXIF | motorola edge 50 fusion (404 imágenes) e iPhone 11 (32 imágenes) |
| Periodo | «según el artículo»: octubre de 2024 (no hay fecha por imagen declarada) |
:::

**Lo que declara la fuente frente a lo que se midió.** El artículo declara **7 286 imágenes** de **400 × 600 píxeles** y «October 2024»; lo medido es otra cosa: el .zip trae las 7 286 imágenes (10 no se pueden leer, así que entran 7 276), **ninguna** mide 400 × 600 (la más frecuente es 640 × 480, 91,1 %) y hay fotos de abril de 2019 y de septiembre de 2024, no solo de octubre de 2024. Son hallazgos de datos, no errores nuestros: el conjunto no se corrige para que coincidan.

**Licencia y ética.** El campo de licencia de la página de Mendeley es CC BY 4.0, pero el depósito del mismo conjunto en Zenodo incluye un acuerdo de uso con condiciones distintas (uso no comercial, no redistribuir, imágenes con rostros visibles). Esa contradicción y la presencia de rostros no se resuelven aquí: quedan para la sección de ética (JO-11).

Detalle (citas, conteos de fechas y licencia): [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

#### Diccionario y calidad

La fuente no documenta variables por imagen: solo describe las 5 clases (las carpetas), sin etiqueta de tipo de vehículo, iluminación ni ángulo. `other_activities` es una clase «cajón», heterogénea por definición. Según el artículo hubo un aumento de datos cuyas imágenes se guardaron junto a las originales, pero **no se sabe cuáles de las 7 286 imágenes son aumentadas ni de qué original provienen**; esa incertidumbre es la razón de la partición por grupos de casi duplicados (véase «Partición»).

Diez imágenes no se pueden abrir (6 de `other_activities` y 4 de `turning`) y se excluyen: entran 7 276. M2 usa las imágenes a **224 × 224** estiradas, en RGB y como **JPEG de calidad 85**, con la orientación EXIF aplicada antes de redimensionar. Hay una **diferencia declarada con la aplicación web**: la app redimensiona la foto original sin recomprimirla en JPEG, y en una muestra de 292 imágenes la diferencia absoluta media es de **2,741 niveles** (de 0 a 255). Se declara y no se corrige.

Detalle (tablas de clases y de calidad, construcción del conjunto y preprocesado): [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

#### Variable objetivo

La variable objetivo es la **clase de comportamiento** de cada fotografía, una de cinco. El conjunto está **moderadamente
desbalanceado**: la clase mayor es `safe_driving`, con 1 679 imágenes (23,1 %), y la menor `other_activities`, con 1 184 (16,3 %);
el cociente entre ambas es de 1,42 (cálculo nuestro sobre estas dos cifras). Un clasificador que prediga siempre la clase mayoritaria
acertaría 23,1 % y uno que acierte al azar de forma uniforme, 20 % (`results/data/m2/eda/balance_clases.csv`, columnas `n` y `pct`). La

La [[fig:m2-balance]] muestra el balance por clase y por split.

::: figura m2-balance
Título: Imágenes por clase y por split (entrenamiento, validación y prueba)
Fuente: Elaboración propia a partir de results/data/m2/eda/balance_clases.csv; datos de Afridi et al. (2024).
![Barras horizontales apiladas con el número de imágenes de cada una de las 5 clases, divididas en entrenamiento, validación y prueba, con el total y el porcentaje de cada clase](figures/m2/balance_clases.png)
:::

La partición conserva la proporción 70/15/15 en cada clase: la mayor desviación de una clase respecto de esa proporción es de
0,127 desviaciones típicas de una partición al azar por imagen (`results/data/m2/particion/resumen.json`,
`desviacion_maxima_por_clase_en_sigmas`). Por eso el desbalance es el mismo en entrenamiento, validación y prueba, y la comparación entre modelos
se hace con métricas por clase (F1 macro, recall por clase) y no solo con la exactitud.

Detalle (tabla de balance por clase y split): [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

#### Estructura y heterogeneidad

La fuente no etiqueta iluminación, ángulo ni tipo de vehículo. La **iluminación** se mide con una cantidad calculada sobre todas las
imágenes (el brillo medio); el **ángulo** y el **tipo de vehículo** solo se pueden conocer anotando una muestra a mano, y eso se
declara así. Los **duplicados** se miden con las mismas herramientas que construyen la partición.

Las pruebas usadas son Kruskal-Wallis y Brown-Forsythe (con una versión de sensibilidad de una imagen por grupo y clase), χ² de Pearson por permutación, Fisher exacto y κ de Cohen; sus fórmulas y su método están en el anexo.

**Iluminación: brillo medio.** El brillo medio por clase va de 91,7 a 98,8 (de 0 a 255) ([[fig:m2-brillo]]). Con **todas** las imágenes la diferencia entre clases parece muy significativa (ε² = 0,026), pero esas imágenes están agrupadas en **341 grupos de casi duplicados** y el p es **optimista**: con **una imagen por (grupo, clase)** (n = 570) el contraste da p = 0,081 y ε² = 0,015, y la diferencia **deja de ser significativa al 5 %**. Lo mismo pasa con la dispersión: la desviación del brillo de `other_activities` es 16,2 frente a 12,5 del resto, pero con una imagen por (grupo, clase) es 18,9 frente a 20,5 y no se sostiene como propia de esa clase.

::: figura m2-brillo
Título: Distribución del brillo medio de la imagen (luminancia BT.601, 0 a 255) por clase
Fuente: Elaboración propia a partir de results/data/m2/eda/brillo_por_imagen.csv y brillo_por_clase.csv; datos de Afridi et al. (2024).
![Diagramas de caja del brillo medio de las imágenes de cada una de las 5 clases, con valores atípicos hacia el lado brillante, sobre todo en other_activities](figures/m2/brillo_por_clase.png)
:::

**Duplicados y casi duplicados.** Las 7 276 imágenes forman 341 grupos; **7 100 imágenes (97,6 %) están en grupos de 2 o más** y el mayor tiene 444 (6,1 %). Hay además **17 952 pares de casi duplicados entre clases distintas**; se revisaron a ojo y son la misma escena segundos después con otra acción, no etiquetas mal puestas, por lo que no se corrigen.

**Ángulo y tipo de vehículo.** Como la fuente no etiqueta estas variables, se anotó una **muestra de 100 imágenes** (20 por clase, una por grupo de casi duplicados) con una pre-anotación por IA revisada por José. El acuerdo entre la IA y la revisión es de 1,00 en vehículo ($\kappa$ = 1,00) y de 0,81 en ángulo ($\kappa$ = 0,72). No hubo un segundo anotador independiente, la revisión no fue ciega a la clase y n = 100, así que el acuerdo puede estar inflado y toda conclusión de esta subsección es **exploratoria**.

**Cruces con las etiquetas humanas.** La [[fig:m2-cruces]] muestra la clase contra el ángulo y contra el vehículo, y la
[[tab:m2-vehiculo-angulo]], el vehículo contra el ángulo.

::: figura m2-cruces
Título: Ángulo de la toma y tipo de vehículo por clase en la muestra anotada (100 imágenes, una por grupo; exploratorio)
Fuente: Elaboración propia a partir de results/data/m2/eda/anotacion/cruce_clase_x_angulo.csv, cruce_clase_x_vehiculo.csv y cruces.json (etiquetas humanas); datos de Afridi et al. (2024).
![Dos paneles de barras horizontales al 100 %: arriba, el ángulo (lateral, diagonal, frontal) por clase; abajo, el tipo de vehículo (bus, automóvil) por clase, con el número de imágenes en cada tramo y la V de Cramér y el p de permutación en el título](figures/m2/cruces_clase_angulo_vehiculo.png)
:::

::: tabla m2-vehiculo-angulo
Título: Tipo de vehículo por ángulo de la toma en la muestra anotada (etiquetas humanas, n = 100)
Fuente: `results/data/m2/eda/anotacion/cruce_vehiculo_x_angulo.csv` (`n_lateral`, `n_diagonal`, `n_frontal`, y sus porcentajes por fila redondeados a un decimal) y `cruces.json`, `cruces.vehiculo_x_angulo` (`V`, `p_permutacion`). χ² por permutación con 20 000 permutaciones.

| Vehículo | Imágenes | Lateral | Diagonal | Frontal |
|---|---:|---:|---:|---:|
| `bus` | 30 | 2 (6,7 %) | 20 (66,7 %) | 8 (26,7 %) |
| `automovil` | 70 | 37 (52,9 %) | 24 (34,3 %) | 9 (12,9 %) |

V de Cramér = 0,43; p de permutación = 0,0001 (0,00015).
:::

El **hallazgo principal** es que **el vehículo y el ángulo están asociados**: solo 2 de 30 imágenes de bus son laterales (6,7 %) frente
a 37 de 70 de automóvil (52,9 %), con V de Cramér = 0,43 y p de permutación ≈ 0,0001 (`cruces.json`, `vehiculo_x_angulo`). Es la única
asociación significativa al 5 % de las tres. La clase **no** se asocia de forma significativa con el vehículo (V = 0,20; p = 0,47) ni con el ángulo
(V = 0,22; p = 0,29) en esta muestra; con 20 imágenes por clase eso no descarta una asociación moderada. Dos contrastes de Fisher
puntuales tampoco son significativos al 5 %: `turning` tiene 4 de 20 tomas laterales (20 %) frente a 43,8 % del resto
(p = 0,072; razón de momios 0,32; planteado a priori) y `safe_driving` tiene bus en 9 de 20 (45 %) frente a 26,2 % del resto
(p = 0,11; razón de momios 2,30; visto después en el cruce, es decir, post hoc) (`cruces.json`, `contrastes`). La consecuencia para el
modelado es que **el tipo de vehículo y el ángulo están entrelazados**: si el desempeño es peor en bus, no se podrá atribuir solo al
vehículo ni solo al ángulo (H-M2-4).

La resolución también varía mucho: el 91,1 % de las imágenes mide 640 × 480 y hay 32 resoluciones distintas; como todas se estiran a 224 × 224 (D2), las imágenes de 4:3 y de 3:4 se deforman de manera distinta.

Detalle (métodos, brillo, duplicados, muestra anotada, acuerdo y limitaciones): [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

#### Hipótesis explícitas

Se formulan siete hipótesis sobre qué clases serán difíciles de separar y qué atajos o sesgos puede explotar un modelo; las siete se cierran al modelar (JO-6 y JO-7):

- **H-M2-1:** las clases más difíciles de separar son `talking_phone` y `texting_phone`; el segundo par a vigilar es `safe_driving`–`texting_phone`.
- **H-M2-2:** `turning` se asocia a tomas con ángulo distinto de lateral.
- **H-M2-3:** `other_activities`, por ser clase «cajón», tendrá el mayor error relativo a su tamaño.
- **H-M2-4:** vehículo y ángulo definen subgrupos con desempeño distinto y están confundidos entre sí.
- **H-M2-5:** el brillo no es un atajo útil.
- **H-M2-6:** la exactitud en prueba será optimista por la fuga residual por conductor.
- **H-M2-7:** el ángulo es una variable de subgrupo menos fiable que el vehículo.

Justificaciones, evidencias esperadas y origen de cada una: [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

#### Implicaciones para el modelado

- **Partición por grupos de casi duplicados.** La unidad de partición es el grupo, y lo que esa partición no elimina, la fuga por conductor, entra al modelado como H-M2-6: la exactitud en prueba debe leerse como una cota optimista.
- **Aumentos de datos [PROPUESTO para JO-5, no decidido].** Brillo y contraste moderados, rotaciones pequeñas y recortes suaves; el volteo horizontal es incierto; solo sobre el entrenamiento.
- **Resolución.** El preprocesado fijo es 224 × 224 estirado (D2); la app debe aplicar exactamente la misma transformación y la diferencia de recompresión JPEG (2,741 niveles de media) debe vigilarse al exportar el modelo.
- **Evaluación por subgrupos.** Conviene reportar el desempeño por tipo de vehículo y por ángulo, con intervalos bootstrap por grupo; hoy solo hay 100 imágenes anotadas, de las cuales 31 son de prueba.
- **Qué esperar.** Algunos errores de prueba serán ruido de etiqueta y parte del desempeño dependerá de claves de contexto (encuadre, vehículo, cámara) y no del gesto; Grad-CAM y la evaluación por subgrupos sirven para distinguirlo.

Detalle de cada punto: [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

#### Veredicto de las hipótesis

Las siete hipótesis de M2 están en estado **pendiente**: el descriptivo no mide separabilidad, atajos ni desempeño por subgrupo, y todas se cierran con los modelos (`hipotesis.json`, campo `veredicto` = `pendiente` en las siete). Ninguna tiene todavía veredicto: ni «confirmada», ni «refutada», ni «no concluyente».

La tabla con lo que ya muestra el descriptivo y con qué se cierra cada una está en el [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).

### Partición

El enunciado pide definir y justificar cómo se separan entrenamiento, validación y prueba, con una condición: el modelo no puede
ver en entrenamiento información de la prueba, y la comparación entre modelos exige el mismo preprocesamiento y las mismas
particiones. En M2 el riesgo es concreto: el artículo declara 178 conductores fotografiados durante unos 30 días y un aumento de datos
previo cuyas imágenes se guardaron junto a las originales sin decir cuáles son, así que el conjunto está lleno de fotos casi
iguales (7 100 de 7 276 están en grupos de 2 o más). Esta subsección dice cuál es la partición, por qué es esa y qué fuga queda.

**Método.** Los **grupos de casi duplicados** son las componentes conexas de un grafo con una arista entre dos imágenes si se cumple **alguna** de tres condiciones: un pHash de 64 bits con espejo a distancia de Hamming de 2 o menos; una similitud coseno de 0,95 o más entre características de una ResNet-18 congelada preentrenada en ImageNet; o marcas de tiempo de la cámara a 10 s o menos (solo 598 de 7 276 fotos la traen). El grafo no usa la clase ni el split, y ninguna transformación se ajusta con los datos. Los umbrales se eligieron sin etiquetas y antes de partir, como **los más permisivos que no superan una guarda del 15 %** del conjunto en un solo grupo: el grupo mayor de la partición final tiene **444 imágenes (6,1 %)**. Un umbral más permisivo juntaría conductores distintos del mismo vehículo, por eso la fuga residual se declara en vez de ocultarse.

**Qué quedó en cada conjunto.** La partición es **70/15/15 por grupo, estratificada por el conteo de clases de cada grupo**, con semilla 2026. La [[tab:m2-particion]] resume el resultado.

::: tabla m2-particion
Título: Resultado de la partición por grupos de casi duplicados de M2
Fuente: `results/data/m2/particion/resumen.json` (`n_imagenes`, `n_grupos`, `distribucion_tamanos`, `imagenes_en_grupos_de_2_o_mas`, `grupo_mas_grande`, `pares_por_criterio`, `conteos_split`, `pares_que_cruzan_splits`, `grupos_en_varios_splits`, `grupos_con_clases_mezcladas`, `pares_entre_clases`, `semilla`, `huella_particion`). La huella se acorta con puntos suspensivos; el valor completo está en el archivo. Los porcentajes del grupo mayor y de los splits son división nuestra de las cifras del archivo.

| Concepto | Valor |
|---|---|
| Imágenes | 7 276 |
| Grupos de casi duplicados | 341 (176 de una imagen) |
| Imágenes en grupos de 2 o más | 7 100 (97,6 %) |
| Grupo mayor | 444 imágenes (6,1 %), de las cuales 73 `other_activities`, 119 `safe_driving`, 96 `talking_phone`, 109 `texting_phone` y 47 `turning` |
| Aristas por criterio | 14 513 por hash y coseno a la vez; 3 155 solo por hash; 72 312 solo por coseno; 380 solo por marca de tiempo; 90 360 en total |
| Entrenamiento / validación / prueba | 5 095 / 1 091 / 1 090 imágenes (70,0 % / 15,0 % / 15,0 %) |
| Proporción por clase | 70/15/15 en cada clase (desviación máxima 0,127 desviaciones típicas) |
| Pares con arista en splits distintos | **0** |
| Grupos en más de un split | **0** |
| Grupos con clases mezcladas | 80 |
| Pares de casi duplicados entre clases distintas | 17 952 |
| Semilla | 2026 (`run_id` = 0) |
| Huella SHA-256 de la partición (`id, grupo_duplicado, split`) | `e0a6b55a…747370` |
:::

**Sin fuga y una sola partición para todos los modelos.** **Ningún par con arista cruza splits y ningún grupo está en dos splits**; se comprueba antes de escribir y en `tests/test_fuga_m2.py`. La partición se escribe una vez en `data/processed/m2/indice.csv` y su huella irá en la evidencia de todos los resultados de M2: si dos corridas tienen huellas distintas, no son comparables. La validación sirve solo para elegir hiperparámetros y parar el entrenamiento; los modelos finales se evalúan una vez en prueba.

**Fuga residual por conductor (declarada).** La fuente **no trae identificador de conductor** (178 según el artículo), así que la partición no puede separar al mismo conductor en otra pose: **alrededor del 94 % de las imágenes de validación y de prueba tienen en entrenamiento un vecino a coseno entre 0,90 y 0,95** (mediana 0,927 en prueba) y **75 fotos de prueba tienen una foto de entrenamiento a 60 s o menos**. La protección contra rotaciones y recortes es empírica, no una garantía del criterio.

**Consecuencia para leer los resultados.** La exactitud en prueba **puede sobrestimar** la de conductores nuevos (H-M2-6); no se
elimina esta fuga porque no hay con qué identificarla. Todas las cifras de prueba de M2 deben presentarse con esta advertencia y, de
ser posible, desglosadas por el coseno al vecino de entrenamiento.

Detalle (formulación del grafo, umbrales, figura de la frontera, fórmula de asignación, verificación y tabla de fuga): [Anexo F](#anexo-f-m2-datos-analisis-descriptivo-y-particion-en-detalle).
