## M2 — Conducción distractiva (imágenes)

<!-- JO-2 (redactor-tecnico, Sonnet) para José. Toda cifra sale de results/data/m2/eda/ (incluida anotacion/) o de results/data/m2/particion/resumen.json; la ruta va entre paréntesis o en la fuente de cada tabla o figura. Las subsecciones «Implicaciones» y «Veredicto» son parciales hasta JO-5/JO-6/JO-10. -->

### Análisis descriptivo

Las imágenes de M2 son fotografías de conductores tomadas con teléfonos en Bangladesh, según la fuente. Esta sección describe el
conjunto tal como entra al modelado y lo que implica para evaluarlo; ninguna frase atribuye a los datos un patrón que la fuente no
declare ni que no se haya medido aquí. Lo que la fuente no etiqueta (ángulo, tipo de vehículo) se declara como anotación nuestra,
con su método y sus límites, en «Estructura y heterogeneidad».

#### Ficha del conjunto

El conjunto es el que pide el enunciado: *Multi-Class Driver Behavior Image Dataset*, versión 1, publicado en Mendeley Data
(`results/data/m2/eda/ficha.json`, campos `fuente`, `cita` y `url`). Su cita, tal como la registra `ficha.json` (campo `cita`), es:
Afridi, A. S., Kafy, A., Moon, N. N., & Shakil, M. S. (2024). *Multi-class driver behavior image dataset* (Version 1) [Data set].
Mendeley Data. https://doi.org/10.17632/mzb4b6dff3.1. El artículo que lo describe es: Afridi, A. S., Kafy, A., Moon, N. N., &
Shakil, M. S. (2025). A multi-class driver behavior dataset for real-time detection and road safety enhancement. *Data in Brief, 60*,
Article 111529. https://doi.org/10.1016/j.dib.2025.111529 (`ficha.json`, `periodo.cita`). El año 2024 es el del conjunto en Mendeley
y 2025 el del artículo (`docs/investigacion/JO-1_fuentes_m2.md`, F-6).

<!-- TODO(cita): las dos referencias de arriba están copiadas de `ficha.json` y de docs/investigacion/JO-1_fuentes_m2.md, pero no existen en blog/references.bib (hoy solo tiene supertransporte2026, dane2024 y mehra2024). Pedir su verificación y alta (claves sugeridas: afridi2024 para el conjunto, afridi2025 para el artículo) y reemplazarlas por [@afridi2024] y [@afridi2025]. -->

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

**Lo que declara la fuente frente a lo que se midió.** El artículo declara **7 286 imágenes** de **400 × 600 píxeles** y «October 2024»
(`ficha.json`, `periodo` y `conteos.declarado_vs_medido`; `docs/investigacion/JO-1_fuentes_m2.md`, F-29 y F-30). Lo medido es otra
cosa:

- **Cantidad.** El .zip trae las 7 286 imágenes declaradas, con los mismos conteos por clase que el artículo; 10 no se pueden leer, así que
  entran 7 276 (`declarado_vs_medido.total`: diferencia de −10 sobre las legibles).
- **Resolución.** **Ninguna** de las imágenes mide 400 × 600, ni en la orientación horizontal ni en la vertical
  (`declarado_vs_medido.imagenes_con_la_resolucion_declarada` = 0 e `imagenes_con_la_resolucion_declarada_en_cualquier_orientacion` = 0).
  La más frecuente es 640 × 480 (91,1 %) y hay 32 resoluciones distintas.
- **Fechas.** Las fechas medidas en el archivo (sin interpretar) son de tres tipos: 431 imágenes traen fecha EXIF entre el
  2024-09-30 y el 2024-10-28 (324 de septiembre y 107 de octubre); 183 tienen un nombre de archivo con fecha **2019-04-24**, y 11 tienen
  nombre con fecha 2024-09-14 (`ficha.json`, `conteos.fechas_medidas`). Es decir, hay fotos de abril de 2019 y de septiembre de 2024,
  no solo de octubre de 2024.

Son hallazgos de datos, no errores nuestros: el artículo y el archivo no coinciden en la resolución ni en el periodo, y el conjunto no se
corrige para que coincidan.

**Licencia y ética.** El campo de licencia de la página de Mendeley es CC BY 4.0, que exige crédito apropiado, enlace a la licencia e
indicar los cambios (`docs/investigacion/JO-1_fuentes_m2.md`, F-8 y F-11); aquí se cita la fuente y se declaran los cambios (224×224,
JPEG de calidad 85). El depósito del mismo conjunto en Zenodo incluye un acuerdo de uso con condiciones distintas (uso no comercial, no
redistribuir, imágenes con rostros visibles) frente a CC BY 4.0 (`JO-1_fuentes_m2.md`, C-6). Esa contradicción y la presencia de
rostros no se resuelven aquí: la decisión de redistribuir o no las imágenes en el repositorio público es de Daniel, dueño del repositorio, y la sección de ética la tiene registrada como pendiente.


#### Diccionario y calidad

**La fuente no documenta variables por imagen.** Solo describe las 5 clases (carpetas); no declara etiqueta de tipo de vehículo,
iluminación ni ángulo, aunque el artículo dice que el conjunto «includes variations in lighting, vehicle type, and driving conditions»
(`results/data/m2/eda/diccionario.json`, `nota_variables`; `ficha.json`, `variables_que_la_fuente_no_trae` = tipo_vehiculo,
iluminacion, angulo; `JO-1_fuentes_m2.md`, F-42). Las definiciones de las clases son las de los autores, en inglés, y el artículo y
Mendeley las describen con palabras distintas; la correspondencia entre las carpetas y los nombres de la Tabla 1 del artículo es por
nombre (inferencia nuestra; «Others» ↔ `other_activities`). La [[tab:m2-clases]] las lista.

::: tabla m2-clases
Título: Clases de M2 según el artículo (Tabla 1), con su carpeta y el número de imágenes legibles
Fuente: `results/data/m2/eda/diccionario.json`, `clases.<carpeta>.articulo` (`nombre` y `texto`; resumidos, el texto completo está en inglés en el archivo); conteos de `results/data/m2/eda/ficha.json`, `conteos.por_clase_legibles`. Los textos de Mendeley difieren y están en el mismo archivo (`clases.<carpeta>.mendeley`).

| Carpeta | Nombre en el artículo | Definición del artículo (resumida) | Imágenes legibles |
|---|---|---|---:|
| `safe_driving` | Safe Driving | conducción con atención completa, buena postura y agarre firme del volante | 1 679 |
| `talking_phone` | Talking phone | teléfono en la mano o junto al oído en una llamada | 1 513 |
| `texting_phone` | Texting phone | escribir mensajes mientras se conduce | 1 561 |
| `turning` | Turning | el conductor gira el vehículo | 1 339 |
| `other_activities` | Others | otros comportamientos: hablar con pasajeros, comer, beber o dormir | 1 184 |
:::

Una diferencia entre fuentes que importa para leer la clase `other_activities`: el artículo la ejemplifica con hablar con pasajeros,
comer, beber o dormir; Mendeley, con beber agua u otra cosa, dormir o hablar con alguien de atrás (`diccionario.json`,
`diferencias_entre_fuentes`). Es una clase «cajón» heterogénea por definición.

**Cómo se construyó el conjunto, según el artículo, y el aumento previo.** Según las fuentes
(`docs/investigacion/JO-1_fuentes_m2.md`, §3 y §6): 178 conductores de 20 a 50 años fueron fotografiados durante unos 30 días, 1 a 2
horas al día, en vehículos particulares y buses públicos, con dos teléfonos (iPhone 11 y Moto Edge 50 Fusion), bajo distintas
condiciones de luz y en Ashulia o Savar (Dhaka); cada imagen se anotó a mano en una de las cinco clases (F-12 a F-17 y F-20). El
artículo no dice quién anotó ni cuántos anotadores hubo (`TODO(dato-faltante)` del propio JO-1, F-20). Sobre el procesamiento, el
artículo describe un filtro de mediana, ecualización de histograma y un redimensionado a 224 × 224 (§3.2), y un **aumento de datos**
(rotación de hasta 15°, volteo horizontal, brillo, recorte y zoom) cuyas «imágenes extendidas» se guardaron en la misma carpeta de su
clase original (§3.3 y §3.4); pero también dice que el aumento fue «online», durante el entrenamiento. Las fuentes se contradicen:
Mendeley dice que las imágenes están «unprocessed and unannotated» y el artículo declara 400 × 600 y 224 × 224 a la vez (C-2 a C-4 de
JO-1). **No se sabe, por el artículo, cuáles de las 7 286 imágenes son aumentadas ni de qué original provienen**
(`JO-1_fuentes_m2.md`, F-39). Esa incertidumbre es la razón de la partición por grupos de casi duplicados (véase «Partición»).

**Archivos ilegibles y exclusiones.** Diez imágenes no se pueden abrir (`UnidentifiedImageError`; sus primeros 12 bytes son ceros):
6 de `other_activities` y 4 de `turning`; se excluyen, se registran en `results/data/m2/eda/calidad.csv` y su identificador queda
reservado (decisión D1 de `docs/spec/partes/jose.md` §3.1). La [[tab:m2-calidad]] compara lo declarado con lo medido por clase.

::: tabla m2-calidad
Título: Imágenes por clase declaradas por el artículo, medidas en el .zip y legibles
Fuente: `results/data/m2/eda/ficha.json`, `conteos.declarado_vs_medido.por_clase` (`declarado`, `medido_en_zip`, `medido_legibles`, `diferencia_legibles`); mismas cifras en `results/data/m2/eda/calidad.csv`, categoría `declarado_vs_medido`. Declarado: Afridi et al. (2025), §2.1.

| Clase | Declaradas | En el .zip | Legibles | Diferencia (legibles − declaradas) |
|---|---:|---:|---:|---:|
| `safe_driving` | 1 679 | 1 679 | 1 679 | 0 |
| `turning` | 1 343 | 1 343 | 1 339 | −4 |
| `talking_phone` | 1 513 | 1 513 | 1 513 | 0 |
| `texting_phone` | 1 561 | 1 561 | 1 561 | 0 |
| `other_activities` | 1 190 | 1 190 | 1 184 | −6 |
| **Total** | **7 286** | **7 286** | **7 276** | **−10** |
:::

**Preprocesado que usa M2 y su diferencia con la app.** Las 7 276 imágenes legibles se versionan procesadas en
`data/processed/m2/imagenes/`: orientación EXIF aplicada antes de redimensionar (113 imágenes: 112 con orientación 6 y 1 con
orientación 8), **224 × 224** estirado con interpolación bilineal, RGB (el alfa de los 200 PNG es opaco y se descarta sin pérdida) y
**JPEG de calidad 85** (`results/data/m2/eda/procesado.json`, `config.preprocesado`; `ficha.json`, `conteos.exif` y `conteos.png_alfa`).
`ancho` y `alto` de `data/processed/m2/indice.csv` son las dimensiones **originales** tras EXIF.

Hay una **diferencia declarada con la aplicación web**: la app redimensiona la foto original sin recomprimirla en JPEG, mientras que el
entrenamiento usa la imagen recomprimida a calidad 85. En una muestra de 292 imágenes (una de cada 25 en el orden de `indice.csv`;
43 954 176 valores de canal), la diferencia absoluta media es de **2,741 niveles** (de 0 a 255), con mediana 2, percentil 95 de 9,
percentil 99 de 14 y máximo 90; el 55,7 % de los valores difiere en más de 1 nivel (`ficha.json`, `conteos.diferencias_con_app`;
evidencia en `alucinaciones/evidencias/JO-1/experimento_jpeg85_salida.txt`). La decisión de mantener la calidad 85 y declarar la
diferencia es de José (27-nov) y se confirmó al exportar el modelo: la app no recomprime en JPEG, de modo que la diferencia sigue siendo una limitación declarada y no corregida.


#### Variable objetivo

La variable objetivo es la **clase de comportamiento** de cada fotografía, una de cinco. El conjunto está **moderadamente
desbalanceado**: la clase mayor es `safe_driving`, con 1 679 imágenes (23,1 %), y la menor `other_activities`, con 1 184 (16,3 %);
el cociente entre ambas es de 1,42 (cálculo nuestro sobre estas dos cifras). Un clasificador que prediga siempre la clase mayoritaria
acertaría 23,1 % y uno que acierte al azar de forma uniforme, 20 % (`results/data/m2/eda/balance_clases.csv`, columnas `n` y `pct`). La
[[tab:m2-balance]] y la [[fig:m2-balance]] muestran el balance por clase y por split.

::: tabla m2-balance
Título: Imágenes por clase y por split en la partición final de M2
Fuente: `results/data/m2/eda/balance_clases.csv` (`n`, `pct`, `n_train`, `n_validacion`, `n_prueba`; los porcentajes por split están en `pct_train`, `pct_validacion` y `pct_prueba`, aquí redondeados a un decimal). Partición por grupos de casi duplicados con semilla 2026 (véase «Partición»).

| Clase | Imágenes | % del total | Entrenamiento | Validación | Prueba |
|---|---:|---:|---:|---:|---:|
| `other_activities` | 1 184 | 16,3 | 829 | 178 | 177 |
| `safe_driving` | 1 679 | 23,1 | 1 175 | 252 | 252 |
| `talking_phone` | 1 513 | 20,8 | 1 059 | 227 | 227 |
| `texting_phone` | 1 561 | 21,5 | 1 095 | 233 | 233 |
| `turning` | 1 339 | 18,4 | 937 | 201 | 201 |
| **Total** | **7 276** | **100,0** | **5 095** | **1 091** | **1 090** |
:::

::: figura m2-balance
Título: Imágenes por clase y por split (entrenamiento, validación y prueba)
Fuente: Elaboración propia a partir de results/data/m2/eda/balance_clases.csv; datos de Afridi et al. (2024).
![Barras horizontales apiladas con el número de imágenes de cada una de las 5 clases, divididas en entrenamiento, validación y prueba, con el total y el porcentaje de cada clase](figures/m2/balance_clases.png)
:::

La partición conserva la proporción 70/15/15 en cada clase: la mayor desviación de una clase respecto de esa proporción es de
0,127 desviaciones típicas de una partición al azar por imagen (`results/data/m2/particion/resumen.json`,
`desviacion_maxima_por_clase_en_sigmas`). Por eso el desbalance es el mismo en entrenamiento, validación y prueba, y la comparación entre modelos
se hace con métricas por clase (F1 macro, recall por clase) y no solo con la exactitud.

#### Estructura y heterogeneidad

La fuente no etiqueta iluminación, ángulo ni tipo de vehículo. La **iluminación** se mide con una cantidad calculada sobre todas las
imágenes (el brillo medio); el **ángulo** y el **tipo de vehículo** solo se pueden conocer anotando una muestra a mano, y eso se
declara así. Los **duplicados** se miden con las mismas herramientas que construyen la partición.

**Métodos estadísticos (lo que hace el código, `src/m2_conduccion/eda.py`).** El brillo de una imagen es la media de la luminancia
por píxel sobre la imagen de 224 × 224 versionada, con los coeficientes BT.601:

$$
Y = 0{,}299\,R + 0{,}587\,G + 0{,}114\,B, \qquad \text{brillo} = \operatorname{media}_{\text{píxeles}}(Y)
$$

(`brillo_prueba.json`, `coeficientes_rgb` y `formula`). Las pruebas son:

- **Kruskal-Wallis** del brillo entre las 5 clases, con tamaño de efecto $\varepsilon^2 = H/(n-1)$, donde $H$ es el estadístico que devuelve
  `scipy.stats.kruskal` (`brillo_prueba.json`; el código no añade ninguna otra corrección).
- **Brown-Forsythe** (Levene con la mediana) para comparar la **dispersión** del brillo, entre las 5 clases y de la clase
  `other_activities` contra el resto (`brillo_dispersion.json`). Compara la dispersión, no el nivel.
- **Sensibilidad con una imagen por (grupo, clase).** Ambas pruebas se repiten eligiendo, al azar con semilla, una imagen por cada
  combinación de grupo de casi duplicados y clase (n = 570), para quitar la dependencia entre casi duplicados.
- **χ² de Pearson por permutación** para los cruces entre variables anotadas, con 20 000 permutaciones de una de las variables
  (`cruces.json`, `n_permutaciones`); el p es $p = (1+\#\{\chi^{2*} \ge \chi^2_{obs}\})/(1+B)$, con $B$ = 20 000 (el χ² aproximado no
  vale con celdas esperadas chicas) y el tamaño de efecto es la **V de Cramér sin corrección de sesgo**,
  $V = \sqrt{\chi^2 / \bigl(n\,(\min(\text{filas},\text{columnas}) - 1)\bigr)}$.
- **Fisher exacto bilateral** para dos contrastes 2×2 (una clase contra el resto), con la razón de momios.
- **κ de Cohen** sin ponderar entre la pre-anotación de la IA y la revisión humana, $\kappa = (p_o - p_e)/(1 - p_e)$ sobre la unión de
  categorías observadas.

<!-- TODO(cita): el estimador ε² = H/(n−1) de Kruskal-Wallis necesita una referencia verificada en blog/references.bib; ninguna otra de las pruebas citadas (Brown-Forsythe, V de Cramér, Fisher, κ de Cohen) está tampoco en la bibliografía del blog: no se citan de memoria. -->

**Iluminación: brillo medio.** El brillo medio por clase va de 91,7 a 98,8 (de 0 a 255). La [[tab:m2-brillo]] y la [[fig:m2-brillo]]
muestran su distribución.

::: tabla m2-brillo
Título: Brillo medio (0 a 255) por clase, con todas las imágenes legibles
Fuente: `results/data/m2/eda/brillo_por_clase.csv` (`n`, `media`, `desviacion`, `mediana`); redondeado a un decimal.

| Clase | Imágenes | Media | Desviación | Mediana |
|---|---:|---:|---:|---:|
| `other_activities` | 1 184 | 98,8 | 16,2 | 95,8 |
| `safe_driving` | 1 679 | 93,5 | 13,0 | 91,1 |
| `talking_phone` | 1 513 | 93,0 | 11,7 | 91,5 |
| `texting_phone` | 1 561 | 91,7 | 11,5 | 91,1 |
| `turning` | 1 339 | 95,0 | 13,6 | 92,4 |
:::

::: figura m2-brillo
Título: Distribución del brillo medio de la imagen (luminancia BT.601, 0 a 255) por clase
Fuente: Elaboración propia a partir de results/data/m2/eda/brillo_por_imagen.csv y brillo_por_clase.csv; datos de Afridi et al. (2024).
![Diagramas de caja del brillo medio de las imágenes de cada una de las 5 clases, con valores atípicos hacia el lado brillante, sobre todo en other_activities](figures/m2/brillo_por_clase.png)
:::

Con **todas** las imágenes, la diferencia de brillo entre clases parece muy significativa: Kruskal-Wallis $H$ = 186,5 con 4 grados de
libertad, $p$ = 3,0e-39 y $\varepsilon^2$ = 0,026 (n = 7 276; `brillo_prueba.json`). Pero esas 7 276 imágenes no son independientes:
están agrupadas en **341 grupos de casi duplicados** (véase «Partición»), de modo que la prueba trata como 7 276 observaciones lo que
son muchas menos escenas distintas, y su p es **optimista**. Con **una imagen por (grupo, clase)** (n = 570), el mismo contraste da
$H$ = 8,3, $p$ = 0,081 y $\varepsilon^2$ = 0,015: la diferencia de brillo entre clases **deja de ser significativa al 5 %**
(`brillo_prueba.json`, `sensibilidad_una_por_grupo_y_clase`). El tamaño de efecto sí es pequeño en las dos versiones (0,026 y
0,015); lo que cambia es la significancia, que es la que inflan los casi duplicados.

Lo mismo pasa con la **dispersión**. La clase `other_activities` tiene una desviación del brillo de 16,2 frente a 12,5 del resto
(cociente 1,30; Brown-Forsythe $W$ = 61,8, $p$ = 4,4e-15; `brillo_dispersion.json`, `foco_contra_resto`), pero con una imagen por
(grupo, clase) la desviación es 18,9 frente a 20,5 y $p$ = 0,081: la mayor dispersión **no se sostiene** como propia de esa clase. Entre las 5
clases, Brown-Forsythe da $W$ = 16,9 y $p$ = 8,0e-14 con todas las imágenes y $W$ = 0,95 y $p$ = 0,436 con una por (grupo, clase)
(`levene_todas_las_clases`).

**Duplicados y casi duplicados.** Las 7 276 imágenes forman **341 grupos**: 176 de una sola imagen y 165 con dos o más; **7 100
imágenes (97,6 %) están en grupos de 2 o más** y el mayor tiene 444 (6,1 %) (`results/data/m2/eda/duplicados_resumen.json`,
`distribucion_tamanos`, `imagenes_en_grupos_de_2_o_mas` y `grupo_mas_grande`). Dicho de otra forma, casi toda foto del conjunto
tiene otra casi igual, como corresponde a un conjunto en el que cada conductor fue fotografiado en ráfagas. Hay además **17 952 pares
de casi duplicados entre clases distintas** (80 grupos tienen imágenes de clases mezcladas); se revisaron a ojo y son la misma escena
segundos después con otra acción, no etiquetas mal puestas, por lo que no se corrigen (D4 de JO-3; `duplicados_resumen.json`,
`pares_entre_clases`, `grupos_con_clases_mezcladas`). El par con más casos es `talking_phone`|`texting_phone` (5 895), seguido de
`safe_driving`|`texting_phone` (4 445).

**Ángulo y tipo de vehículo: una muestra anotada a mano.** Como la fuente no etiqueta estas variables, se anotó una **muestra de 100
imágenes**: 20 por clase, **una por grupo de casi duplicados** (grupos distintos dentro de cada clase), elegidas con la semilla 2026
(`results/data/m2/eda/anotacion/muestra.csv`; `configs/m2/eda.yaml`). El método es una **pre-anotación por IA revisada por un
integrante**: una IA etiquetó cada imagen por separado, sin ver la clase (las imágenes se le presentaron con nombres neutros y en orden aleatorio), usando el
libro de códigos de `anotacion/libro_codigos.json`, y José revisó y corrigió esas etiquetas el 28 de noviembre de 2026 mirando las
imágenes con la etiqueta de la IA a la vista. Las hojas de revisión mostraban el id y las dos etiquetas de la IA, no el nombre de
la clase, pero seguían el orden de `muestra.csv` (agrupadas por clase), así que la clase era deducible para quien revisaba. El libro de códigos define: vehículo = `bus` (volante grande casi horizontal,
pasamanos o avisos), `automovil` (consola, asiento tapizado, cinturón) o `no_determinable`; ángulo = `lateral` (perfil del conductor,
se ve un ojo), `diagonal` (desde el acompañante, más de media cara visible), `frontal` (desde el tablero, cara de frente) o
`no_determinable`. La [[fig:m2-ejemplos]] muestra ejemplos por clase de esa muestra.

::: figura m2-ejemplos
Título: Ejemplos por clase de la muestra anotada (224×224)
Fuente: Elaboración propia a partir de results/data/m2/eda/anotacion/muestra.csv e imágenes de data/processed/m2/imagenes/; datos de Afridi et al. (2024). Contiene rostros visibles de conductores (véase la nota de ética en la Ficha).
![Cuadrícula con 6 imágenes de ejemplo por cada una de las 5 clases, tomadas de la muestra que se anotó](figures/m2/ejemplos_por_clase.png)
:::

El **acuerdo entre la IA y la revisión de José** está en la [[tab:m2-acuerdo]]. En vehículo, la IA y José coinciden en las 100
imágenes (acuerdo 1,00; $\kappa$ = 1,00; 30 `bus` y 70 `automovil`). En ángulo coinciden en 81 de 100 (acuerdo 0,81; $\kappa$ = 0,72;
acuerdo esperado por azar 0,324). La IA marcó 12 ángulos como `no_determinable` (6 de `other_activities`, 5 de `turning`, 1 de
`talking_phone`) y José los resolvió todos a una categoría concreta; ninguno quedó `no_determinable` en la revisión humana.
El total de **correcciones reales de ángulo es 19** (12 de esos `no_determinable` y 7 cambios entre `lateral`, `diagonal` y `frontal`)
y 0 de vehículo. La columna `nota` de `muestra.csv` dice «angulo corregido por José» en **20** filas: en una de ellas la etiqueta revisada
coincidió con la de la IA, así que el conteo de correcciones es 19.

::: tabla m2-acuerdo
Título: Acuerdo entre la pre-anotación de la IA y la revisión humana (n = 100)
Fuente: `results/data/m2/eda/anotacion/acuerdo.json` (`vehiculo` y `angulo`: `acuerdo`, `acuerdo_esperado_por_azar`, `kappa`, `correcciones`, `ia_no_determinable`, `matriz_confusion_ia_x_humano`). κ redondeado a dos decimales. Las columnas humanas son la verdad del análisis; el κ mide cuánto de la pre-anotación sobrevivió a la revisión, no un acuerdo entre anotadores independientes.

| Variable | Acuerdo | Acuerdo esperado por azar | κ | Correcciones | «No determinable» de la IA |
|---|---:|---:|---:|---:|---:|
| Tipo de vehículo | 1,00 | 0,58 | 1,00 | 0 | 0 |
| Ángulo | 0,81 | 0,324 | 0,72 | 19 | 12 |
:::

**Limitaciones de esta anotación**, que condicionan cómo leerla:

- **Posible anclaje.** José revisó con la etiqueta de la IA a la vista y **no hubo un segundo anotador independiente**. Por eso el
  acuerdo y el κ no miden la fiabilidad real de la etiqueta y pueden estar inflados; un acuerdo perfecto en vehículo es compatible
  con una etiqueta fácil de ver, pero también con anclaje, y no demuestra lo primero.
- **La muestra no representa los marginales del conjunto.** Es de una imagen por grupo y 20 por clase por diseño: las proporciones de
  bus, de ángulos y de clases de la muestra no son las del conjunto de 7 276 imágenes.
- **n = 100.** Con 20 imágenes por clase la potencia es baja: un efecto moderado no se distingue del azar. Toda conclusión de esta
  subsección es **exploratoria**, y los p de las permutaciones y de Fisher **no se corrigen por comparaciones múltiples**
  (`cruces.json`, `aviso`).
- **La revisión humana no fue ciega a la clase.** La IA etiquetó sin ver la clase, pero las hojas de revisión iban agrupadas por
  clase, de modo que José podía deducirla. Si la clase influyó en sus correcciones, los cruces clase × ángulo y clase × vehículo
  (y la H-M2-7) podrían reflejar en parte esa expectativa y no solo la imagen.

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

**Otras fuentes de heterogeneidad medidas.** La resolución varía mucho: el 91,1 % de las imágenes mide 640 × 480, pero hay imágenes
horizontales de 683 × 384 y verticales de 3072 × 4096 o 2460 × 3280, y 32 resoluciones distintas en total; la resolución por clase
está en `results/data/m2/eda/resolucion_por_clase.csv` (por ejemplo, el 82,1 % de `other_activities` mide 640 × 480 frente al 91,2 % de
`safe_driving`). Como todas se estiran a 224 × 224 (D2), las imágenes de 4:3 y de 3:4 se deforman de manera distinta.

#### Hipótesis explícitas

Se formulan siete hipótesis sobre qué clases serán difíciles de separar y qué atajos o sesgos puede explotar un modelo. Las siete se
cierran al modelar (JO-6 y JO-7, véase «Cierre de las hipótesis»); el descriptivo solo aporta el contexto que cada una necesita. Los enunciados, justificaciones y
evidencias esperadas están en `results/data/m2/eda/hipotesis.json` ([[tab:m2-hipotesis]]).

::: tabla m2-hipotesis
Título: Hipótesis de M2, justificación, evidencia esperada y dónde se ven
Fuente: `results/data/m2/eda/hipotesis.json` (campos `enunciado`, `justificacion`, `evidencia_esperada` y `figura_o_tabla`; resumidos). Las cifras citadas salen de los archivos de la columna «Figura o tabla».

| Id | Enunciado (resumido) | Justificación (resumida) | Evidencia esperada si es cierta | Figura o tabla |
|---|---|---|---|---|
| H-M2-1 | Las clases más difíciles de separar son `talking_phone` y `texting_phone`; el segundo par a vigilar es `safe_driving`–`texting_phone` | Comparten el objeto (el teléfono) y el contexto; son los dos pares con más casi duplicados entre clases (5 895 y 4 445 de 17 952); una confusión mayor puede deberse también a ruido de etiqueta en esas ráfagas | La suma de errores mutuos entre las dos clases es la mayor de los pares y sus F1 están entre los más bajos | [[tab:m2-particion]]; `duplicados_resumen.json` |
| H-M2-2 | `turning` se asocia a tomas con ángulo distinto de lateral (diagonal o frontal): el modelo podría reconocer el encuadre en vez del gesto | `turning` tiene 4 de 20 tomas laterales (20 %) frente a 43,8 % del resto (Fisher p = 0,072); clase × ángulo: V = 0,22, p = 0,292; n = 100 | Recall de `turning` más alto en diagonal o frontal que en lateral (intervalo bootstrap por grupo que excluya 0) y Grad-CAM fuera de manos y volante | [[fig:m2-cruces]]; `cruces.json` |
| H-M2-3 | `other_activities`, por ser clase «cajón», tendrá el mayor error relativo a su tamaño | Más dispersión de brillo con todas las imágenes (16,2 frente a 12,5), pero no con una por grupo (18,9 frente a 20,5; p = 0,081); 6 de 12 ángulos «no determinables» de la IA; 1 184 imágenes (16,3 %) | Recall más bajo y mayor fracción de sus errores repartida entre las demás clases | `brillo_dispersion.json`; `acuerdo.json`; [[tab:m2-balance]] |
| H-M2-4 | Vehículo y ángulo definen subgrupos con desempeño distinto y están confundidos entre sí | Bus lateral en 2 de 30 frente a 37 de 70 de automóvil (V = 0,43, p = 0,0001); `safe_driving` con bus en 45 % frente a 26,2 % (post hoc, p = 0,11) | Exactitud o F1 de prueba distinta entre bus y automóvil y entre ángulos, con el efecto del vehículo que se reduce al condicionar por ángulo | [[tab:m2-vehiculo-angulo]]; [[fig:m2-cruces]] |
| H-M2-5 | El brillo no es un atajo útil: un clasificador solo con brillo medio no supera de forma apreciable el azar en prueba | Kruskal-Wallis: ε² = 0,026 con todas las imágenes y 0,015 con una por (grupo, clase) (p = 0,081); clase mayoritaria 23,1 % frente a 20 % del azar | Exactitud de un modelo solo con brillo cercana a 23,1 % | [[fig:m2-brillo]]; [[tab:m2-brillo]] |
| H-M2-6 | La exactitud en prueba será optimista por la fuga residual por conductor: las fotos con vecino más parecido en train se clasificarán mejor | La partición separa los pares con coseno ≥ 0,95, pero 1 026 de 1 090 imágenes de prueba (94 %) tienen en train un vecino con coseno entre 0,90 y 0,95; 75 fotos de prueba tienen una de train a 60 s o menos | La exactitud de prueba sube con el coseno al vecino de train (0,94–0,95 frente a < 0,90, con intervalo que excluya 0) | [[tab:m2-fuga]]; `frontera.csv` |
| H-M2-7 | El ángulo es una variable de subgrupo menos fiable que el vehículo: su etiqueta tiene más ruido | Acuerdo IA–humano de 100 % en vehículo (κ = 1,00) y 81 % en ángulo (κ = 0,72); 19 correcciones de ángulo; sin segundo anotador, el acuerdo puede estar inflado | Una segunda anotación humana independiente del ángulo da un κ claramente menor que el del vehículo | [[tab:m2-acuerdo]] |
:::

Dos de las hipótesis tienen un origen que conviene decir. H-M2-1 y H-M2-2 son **candidatas planteadas a priori** (antes de ver los
cruces); el contraste de `safe_driving` con bus dentro de H-M2-4 se vio **después** en el cruce clase × vehículo (post hoc)
(`hipotesis.json` y `cruces.json`, campo `origen` de cada contraste). Los umbrales de la columna «evidencia esperada» son criterios para
cuando existan las métricas de los modelos, no resultados.



#### Implicaciones para el modelado

**(a) Partición por grupos de casi duplicados.** Una partición por imagen pondría fotos casi iguales en entrenamiento y en prueba, y la
exactitud medida en prueba sobreestimaría el desempeño con conductores nuevos. Por eso la unidad de partición es el **grupo de casi
duplicados**, y el resto del blog (y todos los modelos) usan la misma partición con la misma huella (véase «Partición»). Lo que esa
partición **no** elimina, la fuga por conductor, se declara con cifras allí y entra al modelado como H-M2-6: la exactitud en prueba
debe leerse como una cota optimista.

**(b) Aumentos de datos.** El aumento es un hiperparámetro de la búsqueda (decisión D4 de JO-5, `docs/spec/partes/jose.md` §3.3):
`ninguno`, `suave` (volteo horizontal, recorte redimensionado de escala 0,8–1, rotación de ±10° y brillo/contraste de ±0,2) o `fuerte`
(volteo, escala 0,6–1, rotación de ±20° y brillo/contraste de ±0,4), siempre **solo sobre el entrenamiento**. El volteo se incluye porque
el artículo declara volteos en el propio conjunto y `turning` no distingue lado; el costo es que crea cabinas con volante a la derecha. Qué
aumento quedó en cada red lo decidió la búsqueda (véase «Modelos»).

**(c) Resolución.** El preprocesado fijo es 224 × 224 estirado (D2 de JO-1; D1 de JO-5: normalización de ImageNet). Como el 91,1 % de las imágenes es 640 × 480, estirarlas a 1:1
deforma las proporciones y las imágenes verticales se deforman en sentido opuesto; que la red tolere esa deformación y que la app aplique exactamente la misma
transformación es una condición del contrato con la app (núcleo §5), no algo que el modelo aprenda por sí mismo. La diferencia de
recompresión JPEG con la app (2,741 niveles de media) debe vigilarse al exportar el modelo.

**(d) Evaluación por subgrupos.** Además de las métricas por clase, tiene sentido reportar el desempeño por **tipo de vehículo** y por
**ángulo**, con intervalos bootstrap por grupo (H-M2-4). Hoy solo hay 100 imágenes anotadas, de las cuales 31 son de prueba
(`muestra.csv`, columna `split`); para un análisis por subgrupos en prueba hay que anotar las 1 090 imágenes de prueba o una muestra
mucho mayor, con un segundo anotador independiente, porque la fiabilidad de la etiqueta de ángulo es la más débil (H-M2-7).

**(e) Qué esperar del descriptivo.** Con casi duplicados entre clases (17 952 pares), con ráfagas del mismo conductor y con un ángulo
que casi siempre acompaña al tipo de vehículo, lo razonable es esperar que algunos errores de prueba sean ruido de etiqueta y no
fallas del modelo, y que parte del desempeño dependa de claves de contexto (encuadre, vehículo, cámara) y no del gesto. Grad-CAM y la
evaluación por subgrupos son las herramientas para distinguirlo.


#### Veredicto de las hipótesis

Las siete hipótesis de M2 están en estado **pendiente**: el descriptivo no mide separabilidad, atajos ni desempeño por subgrupo, y
todas se cierran con los modelos (`hipotesis.json`, campo `veredicto` = `pendiente` en las siete). La [[tab:m2-veredictos]] deja
preparada la tabla con lo que el descriptivo ya muestra y con qué hay que mirar para cerrar cada una.

::: tabla m2-veredictos
Título: Veredicto de las hipótesis de M2 (todas pendientes hasta modelar)
Fuente: `results/data/m2/eda/hipotesis.json` (campos `enunciado`, `resultado`, `veredicto` y `evidencia_esperada`; resumidos). Todos los `veredicto` son `pendiente`.

| Id | Enunciado (corto) | Veredicto | Lo que ya muestra el descriptivo | Con qué se cierra |
|---|---|---|---|---|
| H-M2-1 | `talking_phone` y `texting_phone` son el par más confundido | pendiente | 5 895 casi duplicados entre ambas (puesto 1 de 10); `safe_driving`–`texting_phone` 4 445 (puesto 2) | Matriz de confusión de prueba (JO-6) |
| H-M2-2 | `turning` se asocia a tomas con ángulo distinto de lateral | pendiente | 4 laterales de 20 (20 %) frente a 43,8 % del resto; Fisher p = 0,072 | Recall de `turning` por ángulo y Grad-CAM |
| H-M2-3 | `other_activities` tiene el mayor error relativo a su tamaño | pendiente | Dispersión de brillo no sostenida con una imagen por grupo (p = 0,081); 6 de 12 ángulos no determinables de la IA | Recall por clase y reparto de errores |
| H-M2-4 | Vehículo y ángulo definen subgrupos confundidos entre sí | pendiente | Vehículo × ángulo: V = 0,43, p = 0,0001; clase × vehículo y clase × ángulo no significativos | Desempeño por vehículo y por ángulo con bootstrap por grupo |
| H-M2-5 | El brillo no es un atajo útil | pendiente | ε² = 0,026 con todas las imágenes y 0,015 con una por (grupo, clase) | Exactitud de un clasificador solo con brillo frente a 23,1 % |
| H-M2-6 | La exactitud en prueba es optimista por la fuga por conductor | pendiente | 1 026 de 1 090 imágenes de prueba con vecino en train a coseno 0,90–0,95 | Exactitud según el coseno al vecino de train |
| H-M2-7 | El ángulo es menos fiable que el vehículo | pendiente | κ = 0,72 en ángulo frente a 1,00 en vehículo (con anclaje y sin segundo anotador) | Segunda anotación independiente |
:::

Esa tabla es el estado **antes de modelar**: las cifras de la columna «Lo que ya muestra el descriptivo» son contexto, no evidencia a favor o en contra. El veredicto tras modelar está en «Cierre de las hipótesis», más abajo ([[tab:m2-cierre]]).

### Partición

El enunciado pide definir y justificar cómo se separan entrenamiento, validación y prueba, con una condición: el modelo no puede
ver en entrenamiento información de la prueba, y la comparación entre modelos exige el mismo preprocesamiento y las mismas
particiones. En M2 el riesgo es concreto: el artículo declara 178 conductores fotografiados durante unos 30 días y un aumento de datos
previo cuyas imágenes se guardaron junto a las originales sin decir cuáles son, así que el conjunto está lleno de fotos casi
iguales (7 100 de 7 276 están en grupos de 2 o más). Esta subsección dice cuál es la partición, por qué es esa y qué fuga queda.

**Método.** Se construye un grafo con una arista entre dos imágenes si se cumple **alguna** de tres condiciones; los **grupos de casi
duplicados** son sus componentes conexas (`results/data/m2/particion/resumen.json`, `metodo`):

1. **Hash perceptual con espejo.** Un pHash de 64 bits (`imagehash`) de cada imagen 224 × 224 versionada y de su espejo horizontal
   (el artículo menciona volteos). Con $H$ la distancia de Hamming y $\bar{x}$ el espejo horizontal de $x$,
   $$d_H(a, b) = \min\bigl(H(a, b),\; H(a, \bar{b}),\; H(\bar{a}, b)\bigr),$$
   y hay arista si $d_H \le \tau_H$.
2. **Características de una red congelada.** El vector de 512 dimensiones (promedio global) de una ResNet-18 preentrenada en ImageNet,
   en modo de evaluación y con la normalización de ImageNet, y su similitud coseno: hay arista si $\cos \ge \tau_c$. Los pesos se
   bajan una sola vez con un script que verifica su SHA-256; los experimentos no usan internet.
3. **Marca de tiempo de la cámara.** Dos fotos cuyas marcas de tiempo, leídas del nombre original, difieren en $\tau_s$ segundos o
   menos (la marca es metadato, no la clase). Solo 598 de 7 276 fotos la traen: 404 con nombre `IMG_AAAAMMDD_HHMMSSmmm`, 183 con
   `AAAA-MM-DDhh-mm-ss` y 11 con `photo_AAAA-MM-DD_hh-mm-ss` (`tiempo_camara.fotos_con_marca_por_formato`). Esta tercera condición se
   añadió (D9) después de que el auditor de fugas encontrara ráfagas que los dos criterios anteriores no unían.

El grafo no usa la clase ni el split, y ninguna transformación se ajusta con los datos (pHash fijo, red con pesos de ImageNet
congelados), de modo que el preprocesamiento no puede filtrar información de prueba.

**Umbrales y por qué.** Los umbrales son $\tau_H = 2$, $\tau_c = 0{,}95$ y $\tau_s = 10$ s (`umbrales`; decisión D6 y D9 de
`docs/spec/partes/jose.md` §3.2, aprobada por José el 28-nov). Se eligieron **sin etiquetas y antes de partir**, con la distribución
medida y la revisión visual de pares en la frontera ([[fig:m2-frontera]]), como **los más permisivos que no superan una guarda del
15 %** del conjunto en un solo grupo:

- Con $d_H \le 4$, el grupo mayor ya reúne 2 607 imágenes (35,8 %); con $d_H \le 2$, 179 (`barrido_umbrales.hamming`). Como cada pHash
  tiene exactamente 32 unos, $d_H$ siempre es par. Con $d_H \le 2$ los pares revisados son el mismo conductor en la misma escena; con 4
  ya aparecen conductores distintos en el mismo carro.
- Con coseno ≥ 0,94, el grupo mayor reúne 2 082 imágenes (28,6 %); con coseno ≥ 0,95, 434 (`barrido_umbrales.coseno`). El grupo mayor de
  la partición final, que combina los tres criterios, tiene **444 imágenes (6,1 %)**.

Un umbral más permisivo protegería más contra la fuga, pero junta conductores distintos del mismo vehículo (encadenamiento) y deja de
permitir la estratificación. Es un compromiso, y por eso la fuga residual de abajo se declara en vez de ocultarse.

::: figura m2-frontera
Título: Pares de imágenes en la frontera de los umbrales de la partición de M2
Fuente: Elaboración propia a partir de results/data/m2/particion/frontera.csv y resumen.json (`pie_figura_frontera`); datos de Afridi et al. (2024). d_H: Hamming del pHash de 64 bits con espejo; cos: coseno del GAP de ResNet-18 ImageNet congelada. Texto de color: clases distintas. Umbrales decididos por José (D6, 28-nov). Contiene rostros visibles de conductores.
![Pares de imágenes justo dentro y justo fuera de cada umbral (Hamming y coseno), con su distancia y las clases de cada imagen](figures/m2/frontera_duplicados.png)
:::

**Qué quedó en cada conjunto.** La partición es **70/15/15 por grupo, estratificada por el conteo de clases de cada grupo** (no por su
clase mayoritaria) y con semilla 2026. Cada grupo $g$, de mayor a menor tamaño (empates barajados con la semilla), va al split
$k^*$ que menos aumenta el error cuadrático total. Con $p_k$ la proporción objetivo del split $k$, $N_c$ las imágenes de la clase
$c$, $n_{kc}$ las ya asignadas al split $k$ de esa clase y $v_{gc}$ las del grupo $g$ en la clase $c$:

$$
d_{kc} = p_k N_c - n_{kc}, \qquad k^* = \arg\max_k \sum_c v_{gc}\, d_{kc},
$$

que es el split que menos aumenta $\sum_k \sum_c d_{kc}^2$ (`resumen.json`, `metodo`). La [[tab:m2-particion]] resume el resultado.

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

**Verificación sin fuga y una sola partición para todos los modelos.** **Ningún par con arista cruza splits y ningún grupo está en
dos splits**; se comprueba antes de escribir y en `tests/test_fuga_m2.py`, que además recalcula el pHash de las imágenes versionadas y las
marcas de tiempo de `origen.csv` (`resumen.json`, `fugas_descartadas`). La partición se escribe una vez en las columnas
`grupo_duplicado` y `split` de `data/processed/m2/indice.csv`, y su huella irá en la evidencia de todos los resultados de M2
(núcleo §6): si dos corridas tienen huellas distintas, no son comparables. La validación sirve solo para elegir hiperparámetros y parar el
entrenamiento; los modelos finales se entrenan con entrenamiento y se evalúan una vez en prueba.

**Fuga residual por conductor (declarada).** La fuente **no trae identificador de conductor** (178 según el artículo), así que la
partición no puede separar al mismo conductor en otra pose. Los casi duplicados entre 0,90 y 0,95 de coseno quedan fuera de los
umbrales y por tanto pueden estar en splits distintos; las cifras, recalculadas en cada corrida sobre la partición escrita, están en la
[[tab:m2-fuga]].

::: tabla m2-fuga
Título: Fuga residual por conductor en validación y prueba: vecino más cercano en entrenamiento
Fuente: `results/data/m2/particion/resumen.json`, `fuga_residual.validacion` y `fuga_residual.prueba` (`n`, `vecino_en_train_coseno_ge_umbral`, `vecino_en_train_coseno_0_90_a_0_95`, `vecino_en_train_coseno_0_94_a_0_95`, `vecino_en_train_coseno_lt_0_90`, `mediana_coseno_vecino_en_train`, `maximo_coseno_vecino_en_train`, `fotos_con_marca`, `fotos_con_marca_y_una_de_train_a_le_10_s`, `fotos_con_marca_y_una_de_train_a_le_60_s`). Intervalos [a, b) del coseno al vecino más cercano en entrenamiento. Los porcentajes de la fila 2 son división nuestra de las dos cifras de cada columna.

| Medida | Validación | Prueba |
|---|---:|---:|
| Imágenes | 1 091 | 1 090 |
| Con vecino en train a coseno ≥ 0,95 | 0 | 0 |
| Con vecino en train a coseno entre 0,90 y 0,95 | 1 023 (93,8 %) | 1 026 (94,1 %) |
| …de ellas, a coseno entre 0,94 y 0,95 | 143 | 142 |
| Con vecino en train a coseno < 0,90 | 68 | 64 |
| Mediana del coseno al vecino más cercano en train | 0,928 | 0,927 |
| Máximo del coseno al vecino más cercano en train | 0,9499 | 0,9497 |
| Fotos con marca de tiempo | 118 | 155 |
| …con una foto de train a 10 s o menos | 0 | 0 |
| …con una foto de train a 60 s o menos | 39 | 75 |
:::

Lectura de la [[tab:m2-fuga]]: por construcción ninguna imagen de validación ni de prueba tiene un vecino de entrenamiento a coseno ≥ 0,95
ni a 10 s o menos; pero **alrededor del 94 % de las imágenes de validación y de prueba tienen en entrenamiento un vecino a coseno
entre 0,90 y 0,95** (mediana 0,927 en prueba) y **75 fotos de prueba tienen una foto de entrenamiento a 60 s o menos**. Esas fotos son
probablemente el mismo conductor en otra pose o ráfagas (sin identificador de conductor no se puede comprobar) sin marca de tiempo por debajo de los umbrales (D5, D9). El auditor de fugas
probó además, de forma empírica y sobre la partición anterior a D9, 9 variantes por imagen de prueba (rotaciones de ±5°, ±10° y ±15°, zoom de 0,9 y 0,8, y espejo): una
variante llegó a coseno 0,9516 con una imagen de entrenamiento y 23 quedaron a $d_H \le 2$
(`resumen.json`, `fugas_descartadas`; evidencia en `alucinaciones/evidencias/JO-3/auditor-fugas/auditoria.json`). **No es una garantía del
criterio**: la protección contra rotaciones y recortes es empírica.

**Consecuencia para leer los resultados.** La exactitud en prueba **puede sobrestimar** la de conductores nuevos (H-M2-6); no se
elimina esta fuga porque no hay con qué identificarla. Todas las cifras de prueba de M2 deben presentarse con esta advertencia y, de
ser posible, desglosadas por el coseno al vecino de entrenamiento.

### Caso de uso

La empresa de transporte quiere detectar con una cámara en cabina cuándo un conductor maneja distraído. El diseño que se evalúa aquí es
el siguiente (decisión D8 de JO-11 en `docs/spec/partes/jose.md` §3.6):

- **Quién recibe la alerta.** El conductor, como aviso en cabina, y el despachador de la empresa, como **registro** de la alerta. La
  alerta **nunca** desencadena una sanción automática: con el umbral elegido (véase «Preguntas de negocio»), el modelo alerta en el
  76,2 % de las imágenes de `safe_driving` de prueba (cálculo nuestro con `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv`
  y el umbral 0,20 de `results/data/m2/alertas/resumen.json`), así que una alerta aislada no es prueba de una distracción.
- **En qué momento.** Cuando la probabilidad de «con alerta» de una imagen alcanza el umbral. La unidad de decisión es **la imagen**: el
  conjunto no trae secuencias de fotogramas, de modo que no se evaluó ninguna regla temporal (por ejemplo, exigir varios fotogramas
  seguidos) (`alertas/resumen.json`, `unidad`).
- **Restricciones del vehículo.** Solo se declara lo medido en el repositorio. El modelo exportado a la app pesa **44,7 MB** en
  float32 (44 706 723 bytes, ONNX opset 17) y tiene 11 179 077 parámetros (`results/data/m2/exportar/resumen.json`, `onnx_bytes`, `opset`;
  `results/data/m2/summary.json`, `ajuste_fino.n_parametros`). La entrada es una imagen de 224 × 224 en RGB. Las imágenes del
  conjunto vienen de dos teléfonos (según EXIF, un motorola edge 50 fusion y un iPhone 11; véase «Ficha del conjunto»).
  **No se midió** la latencia por imagen en el hardware de un vehículo, ni el consumo, ni el comportamiento con la cámara de la flota
  (`TODO(dato-faltante)`: no hay cámara ni cómputo de a bordo definidos en el repositorio).

<!-- revisar: José — canal de la alerta (cabina y registro), «nunca sanción automática» y los datos de cámara y cómputo de a bordo, que no existen en el repo. -->

### Modelos

Se comparan tres modelos sobre la **misma partición** y el **mismo preprocesamiento** (224 × 224 estirado, RGB, escala 0–1 y
normalización con la media y la desviación de ImageNet [@deng2009]; `summary.json`, `evidencia.preprocesado`), como pide la regla de
comparación justa (núcleo §6). El detalle de espacios de búsqueda, hiperparámetros y capas está en el [Anexo D](#anexo-d-m2-busqueda-arquitecturas-y-fundamentacion-matematica).

**Referencia: regresión logística sobre ResNet-18 congelada.** Se extrae el vector de 512 dimensiones (promedio global) de una ResNet-18
[@he2016] preentrenada en ImageNet y congelada, se estandariza con media y desviación **solo de entrenamiento** y se ajusta una regresión
logística multinomial con penalización L2 (lbfgs). El parámetro de regularización $C$ se busca en una rejilla de 10 valores
logarítmicos entre $10^{-7}$ y $10^{2}$ con el F1 macro de validación; el mejor es $C = 10^{-4}$, un valor interior de la rejilla (no
está en un borde), con F1 macro de validación 0,529 (`results/data/m2/referencia/busqueda.json`, `c_elegido`, `c_en_borde`). La rejilla
inicial llegaba solo a $10^{-4}$, caía en el borde y se amplió (D3 de JO-4). Entrena 2 565 parámetros ($5 \times 512 + 5$), más
11 176 512 de la ResNet-18 congelada y 1 024 estadísticas del escalador (`summary.json`, `logistica`). Es determinista: se corre una vez.

**CNN propia (desde cero).** Bloques conv 3×3–normalización por lotes–ReLU–*max pooling* 2×2, con una cabeza de promedio global (GAP) +
*dropout* + capa lineal de 5 salidas. El número de bloques (3, 4 o 5) y el ancho base (16, 32 o 64 canales, que se duplica en cada
bloque) son parte de la búsqueda. La red elegida tiene 4 bloques (32, 64, 128 y 256 canales), 390 181 parámetros entrenables y mapas de
256 × 14 × 14 antes del GAP ([[fig:m2-arq-cnn]]; `results/data/m2/arquitectura/cnn_propia.json`).

::: figura m2-arq-cnn
Título: Arquitectura de la CNN propia elegida (capas, formas de salida, activaciones y parámetros entrenables)
Fuente: Elaboración propia a partir de results/data/m2/arquitectura/cnn_propia.json (semilla 0); preprocesado de ImageNet [@deng2009].
![Diagrama de bloques de la CNN propia: cuatro bloques convolución, normalización por lotes, ReLU y max pooling, seguidos de GAP, dropout y una capa lineal de 5 salidas, con las formas de cada capa y 390 181 parámetros](figures/m2/arquitectura_cnn_propia.png)
:::

**Ajuste fino de ResNet-18.** Se parte de la ResNet-18 preentrenada [@he2016] con los pesos locales verificados por SHA-256, se reemplaza
la capa final por *dropout* + lineal de 5 salidas (el GAP es el propio de la red) y se entrena con la cabeza nueva a una tasa de
aprendizaje mayor que la base. Qué capas se descongelan (`layer4`, `layer3`+`layer4` o todo) es un hiperparámetro. La red elegida
descongela **todo**, con 11 179 077 parámetros entrenables y mapas de 512 × 7 × 7 (salida de `layer4` tras su ReLU)
([[fig:m2-arq-af]]; `arquitectura/ajuste_fino.json`). La cabeza (GAP + una sola capa lineal) es la que permite que CAM sea equivalente a
Grad-CAM, como se demuestra en el Anexo D.

::: figura m2-arq-af
Título: Arquitectura del ajuste fino de ResNet-18 (bloques, formas de salida, activaciones y parámetros entrenables)
Fuente: Elaboración propia a partir de results/data/m2/arquitectura/ajuste_fino.json (semilla 0); arquitectura de [@he2016] con pesos de ImageNet [@deng2009].
![Diagrama por bloques de la ResNet-18 con ajuste fino: tallo, cuatro grupos de capas residuales, GAP, dropout y una capa lineal de 5 salidas, con formas y 11 179 077 parámetros entrenables](figures/m2/arquitectura_ajuste_fino.png)
:::

**Búsqueda de hiperparámetros.** Se usa Optuna [@akiba2019] con el muestreador TPE [@bergstra2011], semilla 2026, y como criterio el
**F1 macro de validación** en la época elegida por la parada temprana. Se buscan arquitectura, aumento de datos, optimizador (AdamW
[@loshchilov2019] o SGD con momento 0,9), tasa de aprendizaje (con rango condicionado al optimizador), decaimiento de pesos, *dropout* y
tamaño de lote (`results/data/m2/hpo_ensayos.json`, `espacio`). Los espacios completos están en el Anexo D. El presupuesto es de **10
ensayos para el ajuste fino** y de **30 para la CNN propia, en dos rondas de 15**: en la primera, el mejor ensayo (F1 macro de validación
0,520) tenía la tasa de aprendizaje de SGD en el borde superior del rango (0,027 de 0,03) y el *dropout* en el piso natural (0), así que
se amplió el espacio (tasa de SGD hasta 0,1, ancho base 64 y 40 épocas máximo) y se hicieron 15 ensayos más (D10 de JO-5;
`results/data/m2/hpo_ensayos_cnn_propia_ronda1.json`). Con la segunda ronda, ninguno de los hiperparámetros continuos de las dos redes
quedó en el borde (`en_borde` vacío en ambos bloques de `hpo_ensayos.json`). La [[fig:m2-busqueda]] muestra el F1 macro de validación de
todos los ensayos, y la [[tab:m2-config]] resume lo que quedó elegido.

::: figura m2-busqueda
Título: F1 macro de validación de los ensayos de la búsqueda de hiperparámetros (CNN propia en dos rondas y ajuste fino)
Fuente: Elaboración propia a partir de results/data/m2/hpo_ensayos.json y results/data/m2/hpo_ensayos_cnn_propia_ronda1.json; la regresión logística aparece como referencia.
![Puntos con el F1 macro de validación de cada ensayo: 15 de la ronda 1 y 15 de la ronda 2 de la CNN propia y 10 del ajuste fino, y la logística como rombo](figures/m2/busqueda_hpo.png)
:::

::: tabla m2-config
Título: Configuración elegida por la búsqueda para cada red (el mejor ensayo por F1 macro de validación)
Fuente: `results/data/m2/hpo_ensayos.json` (`mejor.hiperparametros` y `mejor.f1_macro_validacion`, `n_configuraciones_busqueda`); `results/data/m2/summary.json` (`hiperparametros`). Valores redondeados.

| Concepto | CNN propia | Ajuste fino de ResNet-18 |
|---|---|---|
| Ensayos de la búsqueda | 30 (15 + 15) | 10 |
| F1 macro de validación del mejor ensayo | 0,554 | 0,826 |
| Arquitectura / capas entrenadas | 4 bloques, ancho base 32 | todo descongelado |
| Aumento de datos | ninguno | fuerte |
| Optimizador | AdamW | AdamW |
| Tasa de aprendizaje | 1,32e-3 | 1,89e-4 (cabeza: 4,60 × la base) |
| Decaimiento de pesos | 1,80e-4 | 6,17e-5 |
| *Dropout* | 0,264 | 0,234 |
| Tamaño de lote | 32 | 32 |
:::

**Aumento de datos, regularización y optimizador.** La búsqueda eligió **ningún aumento** para la CNN propia y el aumento **fuerte**
para el ajuste fino (volteo horizontal, recorte redimensionado de escala 0,6–1, rotación de ±20° y brillo y contraste de ±0,4; solo sobre
entrenamiento). Ambas redes usan AdamW, que aplica el decaimiento de pesos de forma desacoplada [@loshchilov2019], *dropout* antes de la
capa lineal, normalización por lotes (en ambas) y parada temprana con paciencia de 5 épocas sobre el F1 macro de validación. Se entrena con
precisión mixta (fp16) en GPU. Que el ajuste fino prefiera el aumento fuerte y la CNN, ninguno, es lo que se observó en una sola búsqueda
pequeña; no se probó por qué (la CNN, con 390 181 parámetros desde cero, podría estar limitada por capacidad, pero también caben pocos
datos, entrenamiento corto u optimización: es una hipótesis, no un resultado).

**Parada temprana.** Las curvas de aprendizaje de la semilla 0 ([[fig:m2-curvas-cnn]] y [[fig:m2-curvas-af]]) muestran la pérdida de
entrenamiento y de validación por época y la época elegida por la parada temprana (la mejor en F1 macro de validación): la CNN propia corrió 13 épocas y se quedó con la 8; el ajuste fino
corrió 15 y se quedó con la 10 (`results/data/m2/curvas/*.json`, `epoca_parada`, contada desde 1). La parada actúa 5 épocas después de la mejor (paciencia de 5).
En ambas la pérdida de validación es muy irregular entre épocas (en la CNN llega a 7,43 en una época), lo que ya anticipa la
inestabilidad de la CNN entre semillas.

::: figura m2-curvas-cnn
Título: Curvas de aprendizaje de la CNN propia (semilla 0): pérdida de entrenamiento y de validación por época y época de la parada temprana
Fuente: Elaboración propia a partir de results/data/m2/curvas/cnn_propia.json.
![Pérdida de entrenamiento (decreciente) y de validación (irregular) por época de la CNN propia, con una marca en la época 8, la elegida por la parada temprana](figures/m2/curvas_cnn_propia.png)
:::

::: figura m2-curvas-af
Título: Curvas de aprendizaje del ajuste fino de ResNet-18 (semilla 0): pérdida de entrenamiento y de validación por época y época de la parada temprana
Fuente: Elaboración propia a partir de results/data/m2/curvas/ajuste_fino.json.
![Pérdida de entrenamiento y de validación por época del ajuste fino, con una marca en la época 10, la elegida por la parada temprana](figures/m2/curvas_ajuste_fino.png)
:::

<!-- revisar: José — que el aumento fuerte «se prefiera» y el aumento «ninguno» de la CNN se describen solo como lo que eligió la búsqueda, sin explicación causal. -->

### Resultados con 30 semillas

Cada red final se entrenó con la configuración de la búsqueda y las semillas $2026 + k$ para $k = 0, \dots, 29$ (`base_seed + run_id`;
`summary.json`, `semillas`). Cada corrida usa solo entrenamiento para ajustar pesos, validación para la parada temprana y se evalúa
**una vez** en prueba. La semilla 0 (2026) coincide con la del ensayo 0 de la búsqueda; no hay fuga, porque la búsqueda solo usó
validación. La logística es determinista y se corre una vez, con desviación 0. La [[tab:m2-resultados]] resume el desempeño en prueba
y el costo, y la [[fig:m2-cajas]] muestra el F1 macro de las 30 semillas.

::: tabla m2-resultados
Título: Desempeño en prueba (n = 1 090), complejidad y costo de cómputo de los tres modelos de M2
Fuente: `results/data/m2/summary.json` (`metricas.exactitud` y `metricas.f1_macro`: media, desviación muestral con ddof = 1, mejor y peor; `n_parametros`, `n_configuraciones_busqueda`, `tiempo_total_s`, `tiempo`, `device`, `dispositivo`). Logística: una corrida. Redes: 30 semillas. Tiempos de las redes en una RTX 3050 Ti Laptop (4 GB); logística en CPU, e incluye 176,3 s de extracción de características.

| Modelo | F1 macro (media ± desv.) | Mejor / peor F1 | Exactitud (media ± desv.) | Parámetros entrenables | Ensayos de búsqueda | Tiempo total (s) |
|---|---:|---:|---:|---:|---:|---:|
| Logística sobre ResNet-18 congelada | 0,521 ± 0 | 0,521 / 0,521 | 0,543 ± 0 | 2 565 | 10 | 245 |
| CNN propia | 0,382 ± 0,070 | 0,563 / 0,260 | 0,426 ± 0,059 | 390 181 | 30 | 7 534 (búsqueda 4 761 + semillas 2 773) |
| Ajuste fino de ResNet-18 | 0,735 ± 0,027 | 0,788 / 0,683 | 0,728 ± 0,030 | 11 179 077 | 10 | 4 879 (búsqueda 1 002 + semillas 3 877) |
:::

::: figura m2-cajas
Título: F1 macro de prueba de las 30 semillas de cada red, con la logística determinista como referencia
Fuente: Elaboración propia a partir de results/data/m2/semillas/*.json y results/data/m2/summary.json (la logística, una sola corrida, se marca como rombo).
![Diagramas de caja del F1 macro de prueba de la CNN propia y del ajuste fino sobre 30 semillas, con los puntos de cada semilla y un rombo para la logística](figures/m2/cajas_f1_semillas.png)
:::

Lo que muestran la [[tab:m2-resultados]] y la [[fig:m2-cajas]]:

- **El ajuste fino supera a la logística en las 30 semillas** (F1 macro mínimo de 0,683 frente a 0,521; conteo nuestro sobre
  `semillas/ajuste_fino_seed*.json`), con una variabilidad pequeña (desviación 0,027).
- **La CNN propia queda por debajo de la logística y es inestable.** Su F1 macro medio es 0,382 frente a 0,521; solo **1 de las 30
  semillas** (0,563) supera a la logística, y el rango entre semillas va de 0,260 a 0,563 (desviación 0,070, 2,6 veces la del ajuste
  fino). La mejor época (la que elige la parada temprana) fue la 1 a 3 en **6 de las 30 corridas** de la CNN (y en 4 de 30 del ajuste fino); conteo
  nuestro sobre el campo `epoca_parada` de `semillas/cnn_propia_seed*.json` y `ajuste_fino_seed*.json`.
- **La validación de la búsqueda queda por encima de la prueba.** El mejor ensayo de la búsqueda tuvo F1 macro de validación 0,554
  (CNN propia) y 0,826 (ajuste fino), frente a 0,382 y 0,735 en prueba. Parte de la brecha es seleccionar el máximo de varios ensayos
  sobre validación (con una sola semilla); la media de validación de las 30 semillas es 0,441 y 0,8155 (`interpretabilidad/resumen.json`,
  `medias_validacion_f1_macro`), menor que la del mejor ensayo, pero **por encima de la prueba en las dos redes** (0,382 y 0,735). Una causa es que la validación eligió la época de la parada temprana, de modo que sus métricas son optimistas (`alertas/resumen.json`, `limitaciones`). La fuga residual por
  conductor, que opera en validación y en prueba por igual, no explica esta brecha entre los dos conjuntos.
- **Desempeño por clase.** La CNN propia tiene sensibilidad media de 0,396 en `safe_driving` con una desviación de 0,313 entre semillas
  (de 0 a 0,897); el ajuste fino es mucho más estable por clase (`summary.json`, `metricas_por_clase`).

<!-- revisar: José — la frase «la fuga residual no explica la brecha validación–prueba» es una inferencia del redactor (la fuga afecta a ambos conjuntos) y puede ser candidata a la cacería; confirma o elimina. -->

### Evaluación del mejor modelo

El mejor modelo es el **ajuste fino**, elegido por la media de F1 macro de **validación** de las 30 semillas (0,8155 frente a 0,5295 de la
logística y 0,4410 de la CNN propia) y no por la prueba (`results/data/m2/interpretabilidad/metricas_prueba.json`, `criterio_mejor`). Se evalúa el modelo final, la
**semilla 0** (fijada antes de ver resultados; `summary.json`, `modelo_final`), cuyo desempeño en prueba es exactitud 0,720 y F1 macro
0,727 (la media de las 30 semillas es 0,728 y 0,735). La [[tab:m2-clase]] da la precisión y la sensibilidad por clase y la
[[fig:m2-matriz]], la matriz de confusión.

::: tabla m2-clase
Título: Precisión, sensibilidad y F1 por clase del ajuste fino (semilla 0) en el conjunto de prueba
Fuente: `results/data/m2/interpretabilidad/metricas_prueba.json` (`modelos.ajuste_fino.por_clase`). Redondeado a tres decimales. Exactitud 0,720, F1 macro 0,727, precisión macro 0,777, sensibilidad macro 0,734.

| Clase | Imágenes de prueba | Precisión | Sensibilidad | F1 |
|---|---:|---:|---:|---:|
| `other_activities` | 177 | 0,396 | 0,802 | 0,530 |
| `safe_driving` | 252 | 0,808 | 0,417 | 0,550 |
| `talking_phone` | 227 | 0,981 | 0,894 | 0,935 |
| `texting_phone` | 233 | 0,854 | 0,678 | 0,756 |
| `turning` | 201 | 0,847 | 0,881 | 0,863 |
:::

::: figura m2-matriz
Título: Matriz de confusión del ajuste fino de ResNet-18 (semilla 0) en el conjunto de prueba
Fuente: Elaboración propia a partir de results/data/m2/interpretabilidad/metricas_prueba.json (`matriz_confusion`; filas = clase verdadera, columnas = clase predicha).
![Matriz de confusión 5 × 5 con los conteos y los porcentajes por fila; la columna de other_activities concentra muchos errores de safe_driving y texting_phone](figures/m2/matriz_confusion_ajuste_fino.png)
:::

Lectura: `talking_phone` y `turning` son las mejor separadas (F1 0,935 y 0,863); `safe_driving` tiene precisión alta (0,808) pero
sensibilidad baja (0,417): **121 de sus 252 imágenes se predicen como `other_activities`** (48,0 %), el error más grande de toda la
matriz, y otras 14 como `turning`. `other_activities` es el «cajón»: tiene sensibilidad alta (0,802) pero precisión baja (0,396),
porque recibe las imágenes de otras clases (121 de `safe_driving`, 67 de `texting_phone`, 17 de `talking_phone` y 12 de `turning`: 217 en total)
(`metricas_prueba.json`, `matriz_confusion`).

**Advertencia de la fuga residual por conductor.** Todas las cifras de prueba de M2 pueden ser **optimistas**: la partición no puede
separar al mismo conductor en otra pose (la fuente no trae id de conductor), y 1 026 de las 1 090 imágenes de prueba tienen en
entrenamiento un vecino a coseno entre 0,90 y 0,95 ([[tab:m2-fuga]]). No se midió cuánto sube la exactitud con la cercanía al vecino
(H-M2-6, más abajo).

**Diez aciertos y diez errores.** La [[fig:m2-galeria-aciertos]] y la [[fig:m2-galeria-errores]] muestran 10 aciertos (2 por clase) y 10
errores del ajuste fino, elegidos de forma reproducible (semilla 2026, a lo sumo una imagen por grupo de casi duplicados; los errores
reparten 2 por cada uno de los 5 pares verdadera → predicha más frecuentes) (`interpretabilidad/resumen.json`, `regla_seleccion`,
`pares_elegidos`). No son una muestra aleatoria simple de los errores: sirven para ver la variedad, no para estimar proporciones.

::: figura m2-galeria-aciertos
Título: Diez imágenes de prueba bien clasificadas por el ajuste fino (2 por clase)
Fuente: Elaboración propia a partir de results/data/m2/interpretabilidad/galeria.csv e imágenes de data/processed/m2/imagenes/; datos de [@afridi2024]. Contiene rostros visibles de conductores.
![Cuadrícula de 10 imágenes de prueba con la clase verdadera y la probabilidad de la clase predicha por el ajuste fino, dos por clase](figures/m2/galeria_aciertos.png)
:::

::: figura m2-galeria-errores
Título: Diez imágenes de prueba mal clasificadas por el ajuste fino (2 por cada uno de los 5 pares de error más frecuentes)
Fuente: Elaboración propia a partir de results/data/m2/interpretabilidad/galeria.csv e imágenes de data/processed/m2/imagenes/; datos de [@afridi2024]. Contiene rostros visibles de conductores.
![Cuadrícula de 10 imágenes de prueba con la clase verdadera, la clase predicha por el ajuste fino y su probabilidad](figures/m2/galeria_errores.png)
:::

La [[tab:m2-errores]] lista los diez errores con la explicación. La lectura visual de las imágenes es de José
(`docs/investigacion/JO-7_errores_observados.md`); lo que la tabla marca como hipótesis no se verificó.

::: tabla m2-errores
Título: Los diez errores de la galería del ajuste fino (semilla 0) en prueba, con la observación visual
Fuente: `results/data/m2/interpretabilidad/galeria.csv` (tipo `error`: `clase`, `prediccion`, `probabilidad`, `p_clase_verdadera`); observación visual de José en `docs/investigacion/JO-7_errores_observados.md`. Probabilidades redondeadas a dos decimales.

| Imagen | Verdadera → predicha | P(predicha) | P(verdadera) | Observación |
|---|---|---:|---:|---|
| m2_02438 | `safe_driving` → `other_activities` | 0,96 | 0,01 | Imagen clara |
| m2_01288 | `safe_driving` → `other_activities` | 0,75 | 0,20 | Imagen clara |
| m2_04431 | `texting_phone` → `other_activities` | 0,71 | 0,10 | Imagen clara; el teléfono se ve |
| m2_04429 | `texting_phone` → `other_activities` | 0,45 | 0,10 | El teléfono es menos claro que en otras imágenes de la clase: único caso con ambigüedad visual |
| m2_02942 | `talking_phone` → `other_activities` | 0,71 | 0,07 | Imagen clara |
| m2_02925 | `talking_phone` → `other_activities` | 0,45 | 0,40 | Imagen clara; margen estrecho |
| m2_00185 | `other_activities` → `safe_driving` | 0,59 | 0,02 | Imagen clara |
| m2_00182 | `other_activities` → `safe_driving` | 0,60 | 0,17 | Imagen clara |
| m2_01238 | `safe_driving` → `turning` | 0,40 | 0,09 | El conductor no parece estar girando |
| m2_01226 | `safe_driving` → `turning` | 0,80 | 0,03 | El conductor no parece estar girando |
:::

Lo que se puede decir de los errores: **9 de 10 no se explican por una ambigüedad visual** de la imagen (solo m2_04429 tiene un teléfono poco
claro); 6 de 10 terminan en `other_activities`, la clase heterogénea que absorbe casos, y dos de `safe_driving` se predicen como
`turning` aunque el conductor no parece girar. **Hipótesis, no verificadas:** que la resolución del mapa de 7 × 7 no permita distinguir
la mano del teléfono, y que el ruido de etiqueta de las ráfagas (misma escena, otra acción; 17 952 pares de casi duplicados entre clases,
«Partición») haga que algunas imágenes de `safe_driving` y de `other_activities` sean casi indistinguibles. Una lectura nuestra de
las miniaturas, no medida: 7 de los 10 errores parecen ser cabinas de bus, mientras que el bus es el 30 % de la muestra anotada; con 10
imágenes no es una evidencia sobre el tipo de vehículo (H-M2-4).

<!-- revisar: José — la explicación de los 10 errores sale de tus observaciones; las dos hipótesis y la lectura «7 de 10 parecen buses» son del redactor, no verificadas. -->

### Interpretabilidad

Se usa **Grad-CAM** [@selvaraju2020] sobre el tensor al que se aplica el promedio global (la salida de `mapas()`), con respecto al logit (antes del
*softmax*) de la clase predicha y con ReLU final. Con la cabeza GAP + una sola capa lineal, Grad-CAM coincide con CAM [@zhou2016]:
$H \cdot W \cdot \text{Grad-CAM}_c = \operatorname{ReLU}(\text{CAM}_c)$ (derivación en el Anexo D). Se comprobó con los dos modelos
reales, 100 comparaciones cada uno en float64: la diferencia relativa máxima es **7,2e-16** en el ajuste fino (rejilla de 7 × 7) y
**6,4e-16** en la CNN propia (14 × 14), y el gradiente coincide exactamente con $w/(HW)$ (`results/data/m2/interpretabilidad/resumen.json`, `cam_vs_grad_cam`).
Esto es lo que justifica que la app calcule CAM en el navegador.

**Qué mira el modelo.** No hay anotación de dónde está el conductor, el teléfono o el fondo, de modo que **no se calculó ninguna métrica
de «mira al conductor»** (D7 de JO-7): el análisis es cualitativo. La [[fig:m2-gradcam-aciertos]] y la [[fig:m2-gradcam-errores]]
muestran las mismas 20 imágenes de las galerías con el mapa de las dos redes. En el ajuste fino los mapas de los aciertos se concentran
en la zona del conductor (tronco, brazos y manos, y cabeza), y en las imágenes de teléfono sobre la mano que lo sostiene cerca del
oído o del regazo; en los errores el mapa sigue sobre el conductor y no sobre las ventanas o el fondo. Los mapas de la CNN propia son menos
consistentes: en varias imágenes se concentran en el vidrio, la ventana o zonas del fondo y no en el conductor. Con una rejilla de 7 × 7 no se
puede afirmar si el modelo se apoya en el teléfono o en la mano, ni se debe leer el mapa como una explicación causal. Respuesta a la
pregunta del enunciado: **el ajuste fino mira al conductor y no principalmente al fondo, pero eso no basta para distinguir bien la acción**;
la CNN propia no siempre mira al conductor, coherente con su F1 macro de 0,361 (semilla 0).

::: figura m2-gradcam-aciertos
Título: Grad-CAM sobre los 10 aciertos del mejor modelo, con las dos redes lado a lado
Fuente: Elaboración propia a partir de results/data/m2/interpretabilidad/mapas.npz y galeria.csv; método de [@selvaraju2020]; datos de [@afridi2024]. Contiene rostros visibles de conductores.
![Imágenes de los 10 aciertos con el mapa Grad-CAM del ajuste fino y de la CNN propia (viridis); el título marca en rojo cuando una red se equivoca](figures/m2/gradcam_aciertos.png)
:::

::: figura m2-gradcam-errores
Título: Grad-CAM sobre los 10 errores del mejor modelo, con las dos redes lado a lado
Fuente: Elaboración propia a partir de results/data/m2/interpretabilidad/mapas.npz y galeria.csv; método de [@selvaraju2020]; datos de [@afridi2024]. Contiene rostros visibles de conductores.
![Imágenes de los 10 errores con el mapa Grad-CAM del ajuste fino y de la CNN propia (viridis), con la clase predicha por cada red](figures/m2/gradcam_errores.png)
:::

<!-- revisar: José — la descripción de los mapas (ajuste fino sobre el conductor, CNN a veces sobre vidrio y fondo) combina tu observación de JO-7 con una lectura del redactor de las figuras; sin métrica cuantitativa. -->

### Cierre de las hipótesis

Se cierran con el criterio de «evidencia esperada» de `hipotesis.json` y lo medido en el ajuste fino (semilla 0) en prueba. Las que
necesitan un cálculo o una anotación que no existe quedan **no concluyentes**, y se dice por qué ([[tab:m2-cierre]]).
El archivo `hipotesis.json` conserva `veredicto` = `pendiente`: esta tabla es el veredicto del blog.

::: tabla m2-cierre
Título: Veredicto final de las hipótesis de M2 tras modelar
Fuente: `results/data/m2/eda/hipotesis.json` (criterios de `evidencia_esperada`); `results/data/m2/interpretabilidad/metricas_prueba.json` (matriz de confusión y métricas por clase del ajuste fino, semilla 0); `results/data/m2/eda/duplicados_resumen.json`. Las sumas de errores mutuos son cálculo nuestro sobre la matriz.

| Id | Veredicto | Evidencia |
|---|---|---|
| H-M2-1 | **Refutada** | El par `talking_phone`–`texting_phone` suma 6 errores mutuos (5 + 1), de los menores de la matriz; el par con más es `safe_driving`–`other_activities` (121 + 14 = 135). `talking_phone` tiene el F1 más alto (0,935) y `texting_phone` 0,756. El segundo par vigilado, `safe_driving`–`texting_phone`, suma 16 (12 + 4). Los pares con más casi duplicados entre clases no son los más confundidos |
| H-M2-2 | No concluyente | Exige el recall de `turning` por ángulo con un intervalo bootstrap y solo hay 100 imágenes anotadas, 31 de prueba. Sí se observa que `turning` tiene sensibilidad alta (0,881) |
| H-M2-3 | **Refutada** | La afirmación central (mayor error relativo a su tamaño, recall más bajo) es falsa: el error de `other_activities` es 19,8 % (35 de 177) frente a 58,3 % (147 de 252) de `safe_driving`, y su recall (0,802) es el tercero de cinco; el más bajo es `safe_driving` (0,417). La parte de dispersión sí se cumple: su mayor destino de error concentra el 40 % (14 de 35), frente al 82 % (121 de 147) de `safe_driving`. Su debilidad es la precisión (0,396): absorbe errores de otras clases |
| H-M2-4 | No concluyente | Pide anotar vehículo y ángulo en las imágenes de prueba (hoy solo 31 anotadas) para medir el desempeño por subgrupo |
| H-M2-5 | No concluyente | No se entrenó el clasificador solo con brillo; no se mide su exactitud frente a 23,1 % |
| H-M2-6 | No concluyente | No se midió la exactitud de prueba según el coseno al vecino de entrenamiento; solo se declara que 1 026 de 1 090 imágenes tienen un vecino a 0,90–0,95 |
| H-M2-7 | No concluyente | Requiere una segunda anotación humana independiente del ángulo, que no existe (κ = 0,72 es contra la pre-anotación de la IA) |
:::

Las hipótesis H-M2-2, H-M2-4, H-M2-5, H-M2-6 y H-M2-7 quedan abiertas: **no se cierran con lo medido**, y no se declaran confirmadas ni
refutadas.

<!-- revisar: José — veredictos: H-M2-1 refutada, H-M2-3 refutada (la afirmación central es falsa; la parte de dispersión se cumple), las otras cinco no concluyentes por falta de cálculo; hipotesis.json no se modificó. -->

### Preguntas de negocio

**Política de alertas.**

**Agrupación.** «Sin alerta» = `safe_driving` y `turning`; «con alerta» = `texting_phone`, `talking_phone` y `other_activities`
(D8 de JO-8). La fuente define `turning` como «the driver is turning the car, requiring full attention» (`results/data/m2/eda/procesado.json`):
es una maniobra legítima, y alertarla produciría fatiga de alertas. El costo declarado es que una distracción que el modelo toma por
giro no dispara la alerta. Con el umbral 0,20 hay 17 distracciones no detectadas: 14 son de `other_activities` y 3 de `texting_phone`; el modelo
predice `turning` en 7 de ellas y `safe_driving` en 10, y si `turning` también alertara (con la misma regla de umbral sobre la suma de probabilidades) se
detectarían 12 de las 17 (cálculo nuestro con `semillas/ajuste_fino_predicciones_prueba.csv`).

**Regla y costo.** Con el ajuste fino de la semilla 0, la probabilidad de «con alerta» es la suma de las probabilidades de las tres clases
agrupadas, y hay alerta si $P \ge u$ (el umbral $u$). Con $FA$ las falsas alarmas y $ND$ las distracciones no detectadas, por cada 1.000
imágenes,

$$
\text{costo}_c(u) = FA(u) + c \cdot ND(u),
$$

con $c = 5$ (una distracción no detectada cuesta cinco falsas alarmas), fijado antes de ver resultados. El umbral se elige con las
predicciones de **validación** (rejilla de 0,01 a 0,99, empate → umbral mayor) y la prueba se evalúa una sola vez
(`results/data/m2/alertas/resumen.json`, `regla`, `costo`). Salió **0,20**. La [[tab:m2-alertas]] muestra las falsas alarmas y las no
detectadas en prueba con varios umbrales y la [[fig:m2-alertas]], la curva completa.

::: tabla m2-alertas
Título: Falsas alarmas y distracciones no detectadas por 1.000 imágenes de prueba, según el umbral (ajuste fino, semilla 0)
Fuente: `results/data/m2/alertas/resumen.json`, `tabla_blog` (`fa_por_1000`, `nd_por_1000`, `sensibilidad`, `especificidad`) y `umbral_por_costo` (umbral elegido para c = 1, 2, 5 y 10). Prueba: n = 1 090, de las cuales 637 (58,4 %) son «con alerta». Redondeado a un decimal.

| Umbral | Falsas alarmas por 1.000 | No detectadas por 1.000 | Sensibilidad | Especificidad |
|---:|---:|---:|---:|---:|
| 0,10 | 228,4 | 3,7 | 0,994 | 0,450 |
| **0,20 (elegido, c = 5)** | **205,5** | **15,6** | **0,973** | **0,506** |
| 0,30 | 183,5 | 22,0 | 0,962 | 0,558 |
| 0,40 | 161,5 | 23,9 | 0,959 | 0,611 |
| 0,50 | 142,2 | 31,2 | 0,947 | 0,658 |
| 0,60 | 123,9 | 42,2 | 0,928 | 0,702 |
| 0,70 | 108,3 | 49,5 | 0,915 | 0,740 |
| 0,80 | 84,4 | 66,1 | 0,887 | 0,797 |
| 0,90 | 53,2 | 90,8 | 0,845 | 0,872 |
:::

::: figura m2-alertas
Título: Falsas alarmas y distracciones no detectadas por 1.000 imágenes según el umbral de alerta, con el umbral elegido
Fuente: Elaboración propia a partir de results/data/m2/alertas/curva_validacion.csv, curva_prueba.csv y resumen.json.
![Curvas de falsas alarmas y de distracciones no detectadas por 1.000 imágenes en validación y en prueba frente al umbral, con una marca en 0,20](figures/m2/alertas_umbral.png)
:::

El umbral depende del costo relativo $c$: con $c = 1$ el umbral elegido es 0,84 (72,5 falsas alarmas y 77,1 no detectadas por 1.000
imágenes de prueba), con $c = 2$ es 0,65 (118,3 y 46,8), con $c = 5$ es 0,20 (205,5 y 15,6) y con $c = 10$ es 0,05 (248,6 y 0,0)
(`resumen.json`, `umbral_por_costo`). **Lectura honesta:** con $c = 5$ el sistema alerta en el 77,4 % de las imágenes de prueba, aunque
el 58,4 % son distracciones; 224 de las 844 alertas (26,5 %) son falsas y la especificidad es 0,506. La curva de costo es poco profunda entre
0,05 y 0,25, de modo que 0,20 funciona más como una zona que como un valor exacto; y con el mismo costo, la curva de prueba tendría su
mínimo en 0,11 (244,0 frente a 283,5): se anota como diagnóstico posterior y **no se usó** para cambiar el umbral (D12 de JO-8). Elegir $c$ es una
decisión de la empresa, y no hay en el repositorio un estudio de costos que respalde el 5 (`TODO(cita)`).

**Generalización a una flota colombiana.**

Según los autores del conjunto, los datos vienen de Dhaka (Bangladesh), de carros particulares y buses públicos, con teléfonos como cámara (no lo verificamos sobre las imágenes), y la fuente no etiqueta
iluminación, ángulo ni tipo de vehículo. **Supuesto declarado:** cámara de cabina con un encuadre como el del conjunto. No se cuenta
con la cámara ni el montaje de la empresa (D6 de JO-11). Hipótesis falsables, no resultados:

- **H-G1 (prevalencia).** Las cifras «por 1.000 imágenes» dependen de la proporción de distracciones, que aquí es 58,4 % en prueba. En una
  flota real es probablemente menor, y entonces **la proporción de alertas falsas sube** aunque la sensibilidad se mantenga. No hay una
  fuente de prevalencia en el repositorio (`TODO(dato-faltante)`); por eso solo se muestran escenarios **hipotéticos** (D7).
- **H-G2 (conductores nuevos).** La especificidad en conductores nuevos es menor que 0,506, porque la fuga residual por conductor hace
  optimista la medida.
- **H-G3 (cámara y luz).** La sensibilidad cae de noche o con una cámara distinta de un teléfono; la fuente no tiene datos de iluminación
  para anticiparlo.

La [[tab:m2-escenarios]] calcula, para prevalencias **hipotéticas** $\pi$ de 5 %, 10 % y 20 %, cuántas alertas por 1.000 imágenes serían
falsas y no detectadas, suponiendo que la sensibilidad $S = 0{,}973$ y la especificidad $E = 0{,}506$ medidas en prueba con el umbral 0,20 no
cambian con $\pi$ (supuesto que falta validar):

$$
FA = 1000\,(1-\pi)(1-E), \qquad ND = 1000\,\pi\,(1-S), \qquad VPP = \frac{\pi S}{\pi S + (1-\pi)(1-E)},
$$

donde $VPP$ es el valor predictivo positivo (la fracción de alertas que corresponde a una distracción real).

::: tabla m2-escenarios
Título: Escenarios HIPOTÉTICOS de prevalencia de distracción: alertas por 1.000 imágenes y valor predictivo con el umbral 0,20
Fuente: cálculo nuestro con las fórmulas del texto, a partir de la sensibilidad (620/637 = 0,973) y la especificidad (229/453 = 0,506) de prueba de `results/data/m2/alertas/resumen.json` (`costo_principal.prueba`: VP 620, FP 224, VN 229, FN 17). Las prevalencias de 5 %, 10 % y 20 % NO son datos ni estimaciones: son escenarios. Supone que S y E no cambian con la prevalencia.

| Prevalencia hipotética π | Falsas alarmas por 1.000 | No detectadas por 1.000 | Alertas por 1.000 | VPP (alertas que son distracción) |
|---:|---:|---:|---:|---:|
| 5 % | 469,8 | 1,3 | 518,4 | 9,4 % |
| 10 % | 445,0 | 2,7 | 542,4 | 17,9 % |
| 20 % | 395,6 | 5,3 | 590,2 | 33,0 % |
:::

Con una prevalencia del 5 %, 9 de cada 10 alertas serían falsas. Antes de desplegar, el requisito (D6) es **validar con datos propios
anotados**: un piloto con consentimiento en vehículos de la flota, anotado con el libro de códigos de JO-2, con separación **por
conductor** para no repetir la fuga residual, midiendo falsas alarmas y no detectadas por 1.000 imágenes con el umbral 0,20 antes de
cambiarlo.

**Medidas preventivas.**

Con base en las clases y los errores medidos (ajuste fino, semilla 0, prueba):

- **El teléfono es lo más frecuente y lo mejor detectado.** Escribir y hablar suman 460 de las 1 090 imágenes de prueba (42,2 %) y son
  las dos distracciones de mejor desempeño (`talking_phone`: sensibilidad 0,894 y precisión 0,981; `texting_phone`: 0,678 y 0,854).
  Una política específica para el uso del teléfono tiene la mayor cobertura medida.
- **`other_activities` es la clase más difícil de convertir en una alerta confiable** (precisión 0,396): como clase «cajón», absorbe errores.
  De las 224 falsas alarmas del umbral 0,20, 133 (59,4 %) tienen `other_activities` como clase más probable.
- **Revisión humana antes de actuar con consecuencias para el conductor.** Con $c = 5$ la tasa de alertas es alta (77,4 % de las
  imágenes); una muestra de alertas debe revisarse antes de cualquier acción, y de las 224 falsas alarmas, 74 (33,0 %) tienen una clase «sin alerta» como la más probable; en 67 de ellas P(con alerta) es menor que 0,5 y alertan solo porque el
  umbral es bajo, y en 7 es de 0,5 o más (cálculos nuestros con `ajuste_fino_predicciones_prueba.csv`).
- **Medir la tasa de alertas por conductor y por turno**, no depender de una alerta aislada (el conjunto no tiene secuencias; la
  propuesta no se probó).

**Medidas que no se basan en el modelo.** Lo siguiente sale de fuentes verificadas (`docs/investigacion/JO-11_fuentes_preventivas.md`) y se presenta como
recomendaciones, **no como medidas de eficacia demostrada**: la Organización Mundial de la Salud advierte que la eficacia de estas medidas sobre el uso del teléfono al conducir y,
sobre todo, sobre los siniestros «has yet to be adequately documented» [@oms2011]. (1) Una **política de la empresa** que prohíba el teléfono en los vehículos de la flota: la OMS dice que
las políticas del empleador «may also be a viable approach» para conductores profesionales [@oms2011]. (2) **Capacitación** de los conductores [@oms2011]; en Colombia, las empresas con flota de más de diez
vehículos deben diseñar un Plan Estratégico de Seguridad Vial (PESV) que incluya capacitaciones en seguridad vial (Ley 1503 de 2011, art. 12, transcrito en [@mintransporte2022]). (3) Un
**programa de prevención de la distracción dentro del PESV**, con mecanismo de control, responsables, procedimiento ante la distracción y campañas (Anexo de [@mintransporte2022], Paso 8); la norma
no menciona visión por computador. (4) La **norma del celular al conducir**: el Código Nacional de Tránsito sanciona usar el teléfono al conducir salvo con manos libres (art. 131, C.38 [@congreso2002]). La OMS señala que
prohibir solo el teléfono en la mano podría aumentar el uso de manos libres, con un riesgo similar; es una hipótesis **a evaluar**, no un resultado [@oms2011]. Aparte, el mismo PESV pide un programa de prevención de la fatiga
(control de jornada y descanso) [@mintransporte2022]; es una medida distinta, no una medida contra la distracción.

<!-- revisar: José — párrafo de medidas no basadas en el modelo: solo lo que dicen las fuentes de JO-11_fuentes_preventivas.md; verifica las citas literales. -->

### Fundamentación matemática de M2

El Anexo D desarrolla las definiciones y las derivaciones; aquí se resume lo que usa cada pieza de M2 (la definición de neurona, las
funciones de activación comunes, la retropropagación y la regularización van en «Fundamentos comunes»):

- **Convolución** sobre un mapa de $C_{\text{in}}$ canales: $y_{o,i,j} = b_o + \sum_{c}\sum_{u,v} w_{o,c,u,v}\, x_{c,\,s i+u-p,\,s j+v-p}$ (paso $s$, relleno $p$) (en PyTorch es
  correlación cruzada). Con $3\times3$ y relleno 1 conserva el tamaño; el *max pooling* de $2\times2$ lo reduce a la mitad.
- **Normalización por lotes** [@ioffe2015]: $\hat{x} = (x-\mu_B)/\sqrt{\sigma_B^2+\epsilon}$ y $y = \gamma\hat{x}+\beta$.
- **Softmax y entropía cruzada.** $p_k = e^{z_k}/\sum_j e^{z_j}$; maximizar la verosimilitud multinomial equivale a minimizar
  $\mathcal{L} = -\frac{1}{N}\sum_n \log p_{n,y_n}$. `CrossEntropyLoss` de PyTorch ya incluye el log-*softmax*: se le entregan los logits.
- **Ajuste fino y aumento.** Se inicializa con los pesos preentrenados y se entrena todo con AdamW [@loshchilov2019], con tasa de la cabeza
  igual al factor 4,60 por la de la base; el aumento aplica volteo, recorte con escala, rotación y brillo y contraste solo en entrenamiento.
- **Métricas.** Exactitud, precisión, sensibilidad y F1 por clase, con F1 macro como promedio simple entre las cinco clases.
- **CAM y Grad-CAM** [@zhou2016; @selvaraju2020]: para la cabeza GAP + lineal, $H\cdot W\cdot\text{Grad-CAM}_c=\operatorname{ReLU}(\text{CAM}_c)$.

### Limitaciones y discusión de M2

**Limitaciones.**

- **Fuga por conductor.** La partición separa grupos de casi duplicados, no conductores (no hay id): las cifras de prueba pueden ser
  optimistas (H-M2-6, no cerrada).
- **Preprocesado distinto del de la app.** El entrenamiento usa imágenes recomprimidas en JPEG de calidad 85 y la app no recomprime
  (diferencia media de 2,741 niveles; D2 de JO-11): limitación declarada y no corregida. Los casos de paridad se midieron contra el modelo
  exportado (probabilidades hasta 3,0e-7 de diferencia entre ONNX Runtime y PyTorch; `exportar/resumen.json`, `paridad`), no contra la
  diferencia de recompresión.
- **Cámara y país.** Según los autores, los datos son de Dhaka, con teléfonos; el desempeño con la cámara de la flota colombiana no se midió.
- **Ruido de etiqueta.** Hay ráfagas de la misma escena con acciones distintas (17 952 pares de casi duplicados entre clases) y una clase
  `other_activities` heterogénea; parte del error de prueba puede ser ruido de etiqueta.
- **Sin métrica de foco del Grad-CAM.** El análisis de qué mira el modelo es cualitativo.
- **Ética.** Privacidad de los conductores, rostros visibles y la contradicción entre el acuerdo de Zenodo y CC BY 4.0: sección «Ética».
  La decisión de redistribuir las imágenes en el repositorio público es de Daniel (D1 de JO-11); no se da por resuelta.

**¿Qué aportó la red neuronal frente al modelo de referencia?** Respuesta con las cinco dimensiones del enunciado.

- **Métricas.** El ajuste fino de ResNet-18 mejora de forma clara a la logística: F1 macro de prueba 0,735 frente a 0,521, y mejora en las 30 semillas.
  La CNN propia diseñada desde cero **no aporta**: 0,382, por debajo de la logística, y solo 1 de 30 semillas la supera.
- **Variabilidad entre semillas.** El ajuste fino es estable (desviación 0,027, rango 0,683–0,788); la CNN propia es inestable (desviación 0,070, rango
  0,260–0,563; 6 de 30 con la mejor época entre la 1 y la 3).
- **Costo de cómputo.** La logística tardó 245 s en total en CPU (176,3 s de extracción de características) y tiene 2 565 parámetros entrenables. El ajuste fino
  tardó 4 879 s en GPU (búsqueda de 10 ensayos y 30 corridas; 129 s por corrida) con 11 179 077 parámetros entrenables, unas 20 veces más tiempo (cociente nuestro,
  4 879 / 245), y exige GPU. La CNN propia fue la más cara (7 534 s) y la peor.
- **Interpretabilidad.** El ajuste fino y la CNN permiten Grad-CAM; el del ajuste fino cae sobre el conductor y el de la CNN, a veces, sobre el fondo. La
  logística sobre características congeladas no ofrece un mapa por imagen.
- **Consecuencias para el negocio.** La mejora es real pero no alcanza para una alerta sin supervisión: con el umbral 0,20 hay 205,5 falsas alarmas y 15,6
  distracciones no detectadas por 1.000 imágenes de prueba, y 224 de 844 alertas son falsas. El valor práctico depende de una prevalencia y de un costo relativo
  que la empresa debe fijar y validar con datos propios.

**Aprendizajes de M2.**

1. **Una partición por imagen habría sido engañosa:** 97,6 % de las imágenes tienen un casi duplicado, y la fuga residual por conductor sigue siendo
   una cota optimista que hay que declarar, no ocultar.
2. **El preentrenamiento pesa más que el diseño propio con estos datos:** de la logística sobre características congeladas (0,521) al ajuste fino (0,735),
   mientras la CNN desde cero (0,382) no alcanza ni a la logística.
3. **Reportar 30 semillas cambia la conclusión:** la mejor semilla de la CNN (0,563) supera a la logística, pero el promedio no.
4. **Seleccionar el máximo de la validación sobrestima:** los mejores ensayos (0,554 y 0,826) quedaron por encima de lo medido en prueba (0,382 y 0,735).
5. **La búsqueda debe encerrar el óptimo:** hubo que ampliar el rango de la logística y el de la CNN porque el mejor valor caía en el borde.
6. **La agrupación de clases decide el costo de los errores:** `turning` sin alerta evita fatiga, pero convierte la confusión
   `safe_driving` → `other_activities` en falsas alarmas.
7. **El umbral es una decisión de negocio:** de 0,05 a 0,84 según el costo relativo $c$; la curva es poco profunda y el valor exacto es frágil.
8. **Grad-CAM exige comprobar la equivalencia con CAM** (diferencia relativa máxima 7,2e-16) y se queda corto como evidencia: sin anotación del foco no hay métrica.
9. **La paridad entre el entrenamiento y el despliegue se mide:** probabilidades ONNX vs. PyTorch hasta 3,0e-7; la recompresión JPEG sigue sin corregirse.

<!-- revisar: José — la lista de aprendizajes y las consecuencias para el negocio son redacción del redactor a partir de los resultados; confirma el énfasis. -->
