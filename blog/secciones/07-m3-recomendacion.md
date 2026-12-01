## M3 — Recomendación de destinos

**Caso de uso.** La empresa lanza una línea de turismo internacional con destinos en India. La recomendación se muestra en la
aplicación web de la empresa, en la sección de esa línea, cuando el cliente entra a explorar viajes; opcionalmente podría
repetirse en un correo de campaña. Se muestran **K = 5 destinos por defecto** (`k_defecto` = 5 y `k_max` = 10 en el contrato de la aplicación; núcleo §5.8) y las métricas se evalúan para K ∈ {1, 3, 5, 10}. Al momento de
recomendar se dispone del historial de interacciones previas del cliente (visitas y reseñas), de las preferencias que declara al
registrarse y de datos demográficos básicos (género, número de adultos y número de niños). No se usan el nombre ni el correo
(decisión D6, por privacidad). Un cliente nuevo solo tiene sus preferencias. <!-- fuente: app/public/model/m3/perfil_nuevo.json, k_defecto y k_max -->


### Análisis descriptivo

Los datos de M3 son **generados, no observados** (véase la Ficha). Ninguna frase de esta sección atribuye un patrón al comportamiento
de turistas reales: describe el conjunto de Kaggle y lo que implica para evaluar métodos de recomendación. Las decisiones de diseño del módulo se citan como D1 a D30 (D1 a D10: datos y partición; D11 a D19: modelos y evaluación; D20 a D25: exportación a la aplicación; D26 a D30: evaluación de negocio).

#### Ficha del conjunto

El conjunto es el que pide el enunciado: *Travel Recommendation Dataset* (India Travel Recommender System Dataset), publicado en
Kaggle por Aman Mehra [@mehra2024]. La descarga fue manual el **25 de noviembre de 2026**; el archivo `archive.zip` y los cuatro CSV quedan registrados con su SHA-256. La fecha **2024-01-23** que aparece en los análisis es la **creación de la versión 1 en
Kaggle**, no una fecha de publicación del conjunto. <!-- fuente: ficha.json, fuente, cita, url, fecha_descarga, sha256, periodo y real_o_sintetico.senales_medidas.visit_date -->

**Tamaño.** Hay **999 usuarios**, **1 000 destinos** y **1 998 interacciones**, que son la unión de 999 reseñas y 999 registros de
historial; los dos archivos no comparten ningún par (usuario, destino) y por eso se unen como una sola interacción implícita
(decisión D1). Los 1 000 destinos son en realidad **5 lugares** repetidos 200 veces cada uno. No todos los usuarios y destinos aparecen en alguna
interacción ([[tab:m3-ficha]]). <!-- fuente: ficha.json, conteos.lugares y real_o_sintetico.senales_medidas.destinos -->

::: tabla m3-ficha
Título: Ficha del conjunto Travel Recommendation Dataset tal como entra a M3
Fuente: `results/data/m3/eda/ficha.json` (`fuente`, `cita`, `url`, `fecha_descarga`, `sha256`, `periodo`, `unidad_de_observacion`, `real_o_sintetico`, `licencia`, `conteos.interacciones`, `conteos.usuarios_que_aparecen`, `conteos.destinos_que_aparecen`, `conteos.escala_calificacion`, `conteos.densidad`, `conteos.variables_por_archivo`, `n_variables`); `results/data/m3/eda/calificaciones.csv` (media y desviación). Datos de [@mehra2024], descarga del 2026-11-25.

| Concepto | Reseñas | Historial | Unión (interacciones del modelo) |
|---|---:|---:|---:|
| Interacciones | 999 | 999 | 1 998 |
| Usuarios que aparecen (de 999) | 624 | 642 | 858 |
| Destinos que aparecen (de 1 000) | 651 | 638 | 866 |
| Escala de la calificación | 1 a 5, enteros | 1 a 5, enteros | 1 a 5, enteros |
| Calificación: media (desviación) | 3,023 (1,419) | 2,905 (1,398) | 2,964 (1,409) |
| Densidad con las matrices completas (999 × 1 000 = 999 000 pares) | 0,001 | 0,001 | 0,002 (0,2 %) |
| Densidad con los usuarios y destinos que aparecen | 0,00246 | 0,00244 | 0,00269 |
| Denominador de esta segunda densidad | 406 224 | 409 596 | 743 028 |
:::

La unidad de observación es el par (usuario, destino) con una interacción implícita; la calificación es un atributo de la
interacción, no el objetivo del modelo. La densidad de la matriz usuario–destino es de
**0,2 %** si se cuenta sobre todos los usuarios y destinos del catálogo (0,002) y de 0,269 % si se cuenta solo sobre los que aparecen en alguna interacción (0,00269, redondeado a tres cifras significativas). La calificación va de 1 a 5, con valores enteros, y en la unión sus frecuencias son 404, 427, 386, 399 y 382 para las calificaciones 1 a 5 ([[tab:m3-calificaciones-frecuencia]]).

**¿Real o sintético?** La documentación de la fuente dice que el conjunto fue «generated for educational and research purposes» y
«enriched with gender diversity». La fuente **no usa la palabra «synthetic»** ni dice con qué método se generó. Además, los datos muestran señales medidas que son compatibles con generación por programa:

- Los 1 000 destinos son 5 lugares con 200 ids cada uno.
- Las 999 reseñas tienen solo 3 textos distintos (333 cada uno), sin relación con el lugar del destino reseñado: V de Cramér = 0,043
  y p del χ² = 0,884.
- `VisitDate` toma 3 valores (2024-01-01, 2024-02-15 y 2024-03-20) y 666 de 999 filas son posteriores a la creación de la versión 1 en Kaggle (2024-01-23).
- Los 999 usuarios tienen solo 20 nombres distintos y 3 combinaciones de preferencias.
- Los nombres de destino (5), los textos de reseña (3), las fechas (3) y las preferencias (3) son periódicos en el identificador.

La conclusión es: **datos generados, no observados** (decisión D4). Lo que implica es que las
conclusiones valen para comparar **métodos de recomendación** sobre este conjunto, pero no dicen cómo se comportarían turistas
reales; y que, si los datos se generaron sin estructura, es esperable que ningún modelo supere por mucho a la línea base de azar. <!-- fuente: ficha.json, real_o_sintetico (citas_literales, palabra_synthetic_en_la_fuente, senales_medidas, periodicidad_con_el_id y conclusion) -->

**Licencia.** El campo formal de licencia de Kaggle es **MIT**, pero la descripción del conjunto dice en su sección «License»:
«CC0: Public Domain - The dataset is in the public domain and can be used without restrictions.» y, en «Usage», «This dataset is
free to use for non-commercial purposes. For commercial use, please contact the dataset provider. Remember to cite the source when using this dataset in your projects.» Las declaraciones son distintas entre sí. Aquí se cita la fuente, como pide
la sección «Usage» de la descripción, y la contradicción queda documentada para la sección de ética (decisión D5). <!-- fuente: ficha.json, licencia -->

#### Diccionario y calidad

**La fuente no documenta ninguna columna**: la revisión de los metadatos de Kaggle encontró 0 columnas documentadas y solo una descripción narrativa de cada componente. Por eso el significado de **cada** variable aparece en el
diccionario como «no documentado por la fuente», y la correspondencia entre archivos y componentes de la descripción es inferencia nuestra. La [[tab:m3-diccionario]] lista las variables y el nombre con
que pasan a los archivos procesados.

::: tabla m3-diccionario
Título: Variables de M3, con su nombre procesado (el significado no está documentado por la fuente)
Fuente: `results/data/m3/eda/diccionario.json`, campos `fuente_del_diccionario` y `columnas_documentadas_por_la_fuente` (revisión de `datasetFiles[].columns` e `info.description` de los metadatos de Kaggle), `inconsistencias` y `variables` (`columna_original`, `nombre_procesado`, `tipo`, `columnas_derivadas`, `excluida_motivo`, `nota_correspondencia`). Los conteos de valores distintos salen de `results/data/m3/eda/ficha.json`, `conteos.variables_de_contenido` (`n_categorias`) y de `calidad.csv` (`unicos`, `duplicados_clave`, `faltantes` y `pct_faltantes`, por tabla).

| Archivo de la fuente | Columna original | Nombre procesado | Tipo | Observación |
|---|---|---|---|---|
| Expanded_Destinations.csv | DestinationID | `destinos.destino_id` | entero | 1 000 valores únicos |
| Expanded_Destinations.csv | Name | `destinos.nombre` | texto | 5 valores; de aquí se deriva `destinos.lugar` (5 lugares) |
| Expanded_Destinations.csv | State | `destinos.estado` | texto | 5 valores |
| Expanded_Destinations.csv | Type | `destinos.tipo` | texto | 5 valores |
| Expanded_Destinations.csv | Popularity | `destinos.popularidad` | decimal | 1 000 valores distintos, de 7,504 a 9,500 |
| Expanded_Destinations.csv | BestTimeToVisit | `destinos.mejor_epoca` | texto | 5 valores |
| Final_Updated_Expanded_Users.csv | UserID | `usuarios.usuario_id` | entero | 999 valores únicos |
| Final_Updated_Expanded_Users.csv | Preferences | `usuarios.preferencias` | texto | 3 combinaciones; de aquí se derivan `pref_adventure`, `pref_beaches`, `pref_city`, `pref_historical` y `pref_nature` |
| Final_Updated_Expanded_Users.csv | Gender | `usuarios.genero` | texto | 2 valores |
| Final_Updated_Expanded_Users.csv | NumberOfAdults | `usuarios.n_adultos` | entero | 2 valores |
| Final_Updated_Expanded_Users.csv | NumberOfChildren | `usuarios.n_ninos` | entero | 3 valores |
| Final_Updated_Expanded_Users.csv | Name, Email | no pasan a lo procesado | texto | Privacidad (D6): se describen solo con conteos |
| Final_Updated_Expanded_Reviews.csv | ReviewID, UserID, DestinationID, Rating | `interacciones.id_origen`, `usuario_id`, `destino_id`, `calificacion` | entero | Origen `resena` |
| Final_Updated_Expanded_Reviews.csv | ReviewText | no pasa a lo procesado | texto | 3 textos distintos (D6) |
| Final_Updated_Expanded_UserHistory.csv | HistoryID, UserID, DestinationID, ExperienceRating | `interacciones.id_origen`, `usuario_id`, `destino_id`, `calificacion` | entero | Origen `historial` |
| Final_Updated_Expanded_UserHistory.csv | VisitDate | `interacciones.fecha_visita` | texto con forma AAAA-MM-DD | 3 valores; solo descriptiva (D3) |
:::

**Faltantes y duplicados.** Las tres tablas procesadas no tienen filas duplicadas por clave ni faltantes, salvo `fecha_visita`, que
no existe en las reseñas: 999 de 1 998 interacciones (50,0 %) no la tienen, y las demás toman 3 valores distintos.

**Inconsistencias del diccionario** (todas se presentan en los datos):

- **1 000 ids, 5 lugares.** Los 1 000 `DestinationID` corresponden a 5 lugares (`goa_beaches`, `jaipur_city`, `kerala_backwaters`,
  `leh_ladakh`, `taj_mahal`) con 200 ids cada uno, que comparten nombre, estado, tipo y temporada.
- **«mountain» no existe.** La descripción menciona destinos de tipo «mountain»; los valores de `Type` son solo `Adventure`, `Beach`,
  `City`, `Historical` y `Nature`.
- **`VisitDate`.** Solo 3 valores, función exacta de `HistoryID` módulo 3, y 666 de 999 posteriores a la creación de la versión 1
  en Kaggle: no es una fecha real y queda solo descriptiva.
- **Texto de las reseñas.** `ReviewText` solo toma 3 valores, función exacta de `ReviewID` módulo 3.
- **Vocabularios distintos.** 4 de las 5 opciones de `Preferences` coinciden con valores de `Type`; solo está en preferencias
  «Beaches» y solo en el tipo «Beach». Cruzarlos exige un emparejamiento **nuestro**, no de la fuente.
- **Licencia.** El campo formal (MIT) no aparece en la sección «License» de la descripción.

**Qué no pasa a lo procesado (D6).** `Name` y `Email` identifican a la persona y no pasan a los datos procesados ni a los resultados (20
nombres distintos y 20 correos distintos en 999 usuarios; los 999 correos tienen la forma «nombre en minúsculas + dominio»).
`ReviewText` tampoco pasa, por ser 3 textos sin relación con el destino.

#### Variable objetivo

El objetivo de los modelos es la **interacción implícita**: dado un usuario, ordenar los destinos con los que probablemente
interactuará. La calificación (1 a 5) se conserva como atributo con su origen (reseña o historial), pero no es el objetivo
(decisión D1).

**Interacciones por usuario y por destino.** [[fig:m3-cola-larga]] compara la distribución observada con la que resultaría de
repartir las mismas 1 998 interacciones al azar y de forma uniforme (2 000 simulaciones).
Por usuario, 141 de 999 no tienen ninguna interacción, 252 tienen una, 280 tienen dos, 195 tienen tres, 79 tienen cuatro y 52 tienen
cinco o más, con un máximo observado de 7. Por destino, 134 de 1 000 no tienen ninguna, 271 tienen una, 270 dos, 184 tres, 89 cuatro,
37 cinco y 15 seis o más, con un máximo observado de 7.
Todas las barras de los dos histogramas caen dentro del IC 95 % del reparto al azar; véase «Estructura y heterogeneidad».

::: figura m3-cola-larga
Título: Distribución de interacciones por usuario y por destino frente al reparto uniforme al azar
Fuente: Elaboración propia a partir de results/data/m3/eda/distribucion_actividad.json; datos generados de [@mehra2024].
![Histogramas del número de usuarios y de destinos según su número de interacciones, con la media y el intervalo de 95 % del reparto uniforme al azar](figures/m3/cola_larga.png)
:::

**Calificaciones por origen.** La [[fig:m3-calificaciones]] y la [[tab:m3-calificaciones-frecuencia]] muestran que las calificaciones se
reparten casi uniformemente entre 1 y 5 en los dos orígenes; la media es 3,023 en reseñas y 2,905 en historial. Si esa diferencia importa para unir los dos orígenes se prueba en H-M3-6.

::: figura m3-calificaciones
Título: Distribución de las calificaciones por origen de la interacción (reseña o historial)
Fuente: Elaboración propia a partir de results/data/m3/eda/calificaciones.csv; datos generados de [@mehra2024].
![Barras agrupadas con la proporción de cada calificación de 1 a 5 en reseñas y en historial](figures/m3/calificaciones_origen.png)
:::

::: tabla m3-calificaciones-frecuencia
Título: Frecuencia de cada calificación por origen de la interacción
Fuente: `results/data/m3/eda/calificaciones.csv` (columna `conteo`; media y desviación en `media_origen` y `desviacion_origen`).

| Calificación | Reseñas | Historial | Unión |
|---|---:|---:|---:|
| 1 | 198 | 206 | 404 |
| 2 | 199 | 228 | 427 |
| 3 | 185 | 201 | 386 |
| 4 | 216 | 183 | 399 |
| 5 | 201 | 181 | 382 |
| **Total** | **999** | **999** | **1 998** |
| Media (desviación) | 3,023 (1,419) | 2,905 (1,398) | 2,964 (1,409) |
:::

#### Estructura y heterogeneidad

**Cola larga y concentración en populares.** Para medir la concentración se usan tres cantidades. Para $n$ entidades con
$x_{(1)} \le \dots \le x_{(n)}$ interacciones ordenadas de menos a más y cuotas $s_i = x_i / \sum_j x_j$:

$$
\text{Gini} = \frac{2 \sum_{i=1}^{n} i\, x_{(i)}}{n \sum_{i=1}^{n} x_{(i)}} - \frac{n+1}{n}, \qquad
\text{HHI} = \sum_{i=1}^{n} s_i^2 ,
$$

y la **cuota top** $f$ es la fracción de las interacciones que acumulan las $\lceil f\,n \rceil$ entidades con más interacciones (con
$f = 0{,}1$ y $f = 0{,}2$). Este Gini no está reescalado (su máximo es $(n-1)/n$; el reescalado $G\,n/(n-1)$, en [0, 1], **no** es una corrección de sesgo y no se usa en las tablas) y el HHI va de $1/n$ a 1.

Un reparto uniforme ya produce desigualdad por azar (unos destinos reciben 0 interacciones y otros varias). Por eso cada medida se
compara con su valor bajo el reparto uniforme simulado de las mismas 1 998 interacciones (2 000 simulaciones; la referencia es una
multinomial con probabilidad $1/n$ que no impone pares usuario–destino únicos) y no con 0. Se miden a nivel de `destino_id` (1 000 entidades) y de `lugar` (5 entidades) ([[tab:m3-concentracion]]
y [[fig:m3-lorenz]]).

::: tabla m3-concentracion
Título: Concentración de las interacciones por destino y por lugar frente al reparto uniforme al azar
Fuente: `results/data/m3/eda/concentracion.json`, `niveles.<nivel>.observado` y `niveles.<nivel>.azar_uniforme` (media, `ic95` y `p_observado_mayor_o_igual`; 2 000 simulaciones). Valores redondeados a tres cifras decimales (cinco para el HHI de destinos). Para `lugar`, el 10 % y el 20 % más popular son el mismo lugar (1 de 5).

| Nivel | Medida | Observado | Azar: media | Azar: IC 95 % | p (azar ≥ observado) |
|---|---|---:|---:|---|---:|
| `destino_id` (1 000) | Gini | 0,383 | 0,386 | 0,370 a 0,401 | 0,624 |
| `destino_id` (1 000) | HHI | 0,00149 | 0,00150 | 0,00146 a 0,00154 | 0,676 |
| `destino_id` (1 000) | Cuota del 10 % más popular | 0,236 | 0,238 | 0,229 a 0,247 | 0,672 |
| `destino_id` (1 000) | Cuota del 20 % más popular | 0,406 | 0,409 | 0,396 a 0,421 | 0,679 |
| `lugar` (5) | Gini | 0,025 | 0,023 | 0,008 a 0,040 | 0,383 |
| `lugar` (5) | HHI | 0,200 | 0,200 | 0,200 a 0,201 | 0,388 |
| `lugar` (5) | Cuota del 10 % y del 20 % más popular | 0,211 | 0,212 | 0,204 a 0,223 | 0,526 |
:::

La concentración observada **no supera a la del azar**: a nivel de `destino_id` el Gini (0,383) está dentro de la banda del reparto
uniforme (media 0,386, IC 95 % de 0,370 a 0,401); lo mismo vale para el HHI (0,00149 frente a 0,00150) y para la cuota del 10 % más
popular (0,236 frente a 0,238). Los destinos populares no aparecen: 134 de 1 000 destinos no tienen ninguna interacción y el máximo es 7, compatible con un reparto uniforme (máximo medio del azar: 7,915).
Por lugar, las proporciones de interacciones van de 0,188 (`jaipur_city`, 376 interacciones) a 0,211 (`leh_ladakh`, 422), con un Gini de 0,025 frente a 0,023 del azar. Por eso la curva de Lorenz observada se confunde con la del azar en ambos niveles. La banda gris de [[fig:m3-lorenz]] es el IC 95 %
**puntual** (calculado vértice a vértice sobre las 2 000 simulaciones), no una banda simultánea para toda la curva. <!-- fuente: concentracion.json (entidades_con_cero, niveles.lugar.observado.gini y niveles.lugar.azar_uniforme.gini.media), distribucion_actividad.json (max_interacciones_observado y destinos.max_interacciones_azar_media) e interacciones_por_lugar.csv -->

::: figura m3-lorenz
Título: Curva de Lorenz de las interacciones por destino y por lugar frente al reparto uniforme al azar
Fuente: Elaboración propia a partir de results/data/m3/eda/concentracion.json (`lorenz`, observada y del azar uniforme); datos generados de [@mehra2024].
![Curvas de Lorenz observadas y del reparto uniforme al azar, con su intervalo de 95 %, a nivel de destino y de lugar](figures/m3/lorenz.png)
:::

La región plana al inicio de la curva de Lorenz de destinos corresponde a los 134 destinos sin ninguna interacción; la curva
casi no se separa de la banda del azar.

**Usuarios con pocas interacciones.** Se llama «pocas» a **1 o 2 interacciones** y «muchas» a 3 o más; los usuarios con 0
interacciones no son un grupo evaluable y se reportan aparte. La
justificación sale de la partición por usuario (D3): quien tiene 1 o 2 interacciones aporta a lo sumo una interacción de prueba y
ninguna de validación, y quien tiene 3 o más aporta además validación. La [[tab:m3-actividad]] da la proporción de cada grupo y la
sensibilidad al umbral.

::: tabla m3-actividad
Título: Usuarios por grupo de actividad y sensibilidad del umbral de «pocas interacciones»
Fuente: `results/data/m3/eda/actividad_usuarios.json`, `grupos`, `proporcion_pocas` y `sensibilidad_umbral`. Proporciones redondeadas a un decimal (en %).

| Grupo (umbral `pocas_max` = 2) | Usuarios | % de los 999 usuarios | Interacciones | Media de interacciones |
|---|---:|---:|---:|---:|
| Sin interacciones (0) | 141 | 14,1 | 0 | 0,00 |
| Pocas (1 a 2) | 532 | 53,3 | 812 | 1,53 |
| Muchas (3 o más) | 326 | 32,6 | 1 186 | 3,64 |

| `pocas_max` | Usuarios «pocas» | Usuarios «muchas» | % «pocas» de los 999 | % «pocas» de los 858 que aparecen |
|---|---:|---:|---:|---:|
| 1 | 252 | 606 | 25,2 | 29,4 |
| **2 (elegido)** | **532** | **326** | **53,3** | **62,0** |
| 3 | 727 | 131 | 72,8 | 84,7 |
| 4 | 806 | 52 | 80,7 | 93,9 |
:::

Con el umbral elegido, **532 usuarios (53,3 % de los 999, o 62,0 % de los 858 que aparecen en alguna interacción)** tienen pocas interacciones. Es la mayoría: un recomendador colaborativo tendrá poca información
sobre más de la mitad de los usuarios. El umbral es una decisión nuestra (D12): con `pocas_max` entre 1 y 4, «pocas» va del 25,2 % al 80,7 % de los usuarios.

#### Hipótesis explícitas

Se formulan nueve hipótesis sobre qué explica las preferencias y cómo se comportarán los modelos. Las seis primeras se prueban aquí
con los datos; las tres últimas se cerraron al modelar, en la subsección «Evaluación y preguntas de negocio». Los enunciados, justificaciones y evidencias esperadas están en la [[tab:m3-hipotesis]].

::: tabla m3-hipotesis
Título: Hipótesis de M3, justificación, evidencia esperada y dónde se ven
Fuente: `results/data/m3/eda/hipotesis.json` (campos `enunciado`, `justificacion`, `evidencia_esperada` y `figura_o_tabla`; resumidos). Los umbrales de «evidencia esperada» son convención nuestra, de `configs/m3/eda.yaml`.

| Id | Enunciado (resumido) | Justificación (resumida) | Evidencia esperada si es cierta | Figura o tabla |
|---|---|---|---|---|
| H-M3-1 | Las preferencias del usuario explican el **tipo** de destino con el que interactúa: su tasa de coincidencia supera la del azar | `Preferences` y `Type` son las variables de contenido que podrían relacionarse; el emparejamiento opción→tipo es léxico y nuestro | Tasa mayor que la línea base exacta en al menos 0,050 y p ajustado < 0,05 | [[fig:m3-preferencias-tipo]]; [[tab:m3-pruebas]] |
| H-M3-2 | La calificación es mayor cuando el tipo del destino está cubierto por las preferencias | Si las preferencias reflejaran gusto, lo preferido se calificaría mejor | Delta de Cliff ≥ 0,147 y p ajustado < 0,05 | [[tab:m3-calificaciones-frecuencia]]; [[tab:m3-pruebas]] |
| H-M3-3 | La popularidad del destino (`Popularity`) se relaciona con su número de interacciones | Es la única variable del destino que cambia entre los 1 000 ids | ρ de Spearman en valor absoluto ≥ 0,100 y p ajustado < 0,05 | [[tab:m3-pruebas]] |
| H-M3-4 | La demografía (género, adultos, niños) se relaciona con el tipo de destino | Hipótesis de sentido común sobre quién va adónde | V de Cramér ≥ 0,100 y p ajustado < 0,05 en al menos una variable | [[tab:m3-pruebas]] |
| H-M3-5 | Las interacciones se concentran en pocos destinos más de lo esperado por azar, a nivel `destino_id` o `lugar` | El enunciado pide la concentración en populares; se compara contra el reparto uniforme | Gini observado ≥ media del azar + 0,050, fuera de su IC 95 % | [[fig:m3-cola-larga]]; [[fig:m3-lorenz]]; [[tab:m3-concentracion]] |
| H-M3-6 | Reseñas e historial se comportan distinto: difieren en los tipos de destino o en la distribución de las calificaciones | La unión de D1 solo es inocua si los dos orígenes se parecen | V de Cramér ≥ 0,100 o delta de Cliff ≥ 0,147 | [[fig:m3-calificaciones]] |
| H-M3-7 | Una red con contenido no supera a la línea base de popularidad por más que la variabilidad entre semillas (NDCG@5, 30 semillas) | Con relación preferencias–tipo débil o nula, el contenido puede no aportar | Falsable: si la diferencia de medias supera la desviación entre las 30 semillas de la red, se refuta | Se cerró al modelar: [[tab:m3-veredictos-modelado]] |
| H-M3-8 | El acierto por lugar (5) es mucho mayor que por `destino_id` (1 000) en todos los modelos | Acertar el lugar es un problema de 5 clases; acertar el id, de 1 000 (D2) | Falsable: Recall@K por lugar ≤ por id en algún modelo y K refuta | Se cerró al modelar: [[tab:m3-veredictos-modelado]] |
| H-M3-9 | Los usuarios con pocas interacciones (1 a 2) obtienen menor NDCG@5 que los de muchas (3 o más) en popularidad y en la red | Con D3 tienen una sola interacción de entrenamiento | Falsable: NDCG@5 de «pocas» ≥ el de «muchas» en algún modelo refuta | Se cerró al modelar: [[tab:m3-veredictos-modelado]] |
:::

**Criterio de veredicto (convención nuestra).** Se aplica a las 10 pruebas confirmatorias de
H-M3-1 a H-M3-6, con ajuste de Holm sobre esa familia (m = 10) y $\alpha = 0{,}05$. Una prueba **cumple** si el p ajustado es menor que $\alpha$ y el efecto alcanza el mínimo
declarado; **refuta** si el p ajustado es mayor o igual que $\alpha$ y el IC 95 % del efecto contiene el 0 y queda por completo
dentro de (−mínimo, +mínimo) (en las pruebas «mayor», empieza en 0 o antes y termina por debajo del mínimo); en cualquier otro
caso, p. ej. un efecto detectable pero menor que el mínimo, queda **indeterminada**. Una hipótesis
con varias pruebas es confirmada si alguna cumple, refutada si todas refutan y, en otro caso, no concluyente; un efecto detectable
pero menor que el mínimo nunca confirma. Los efectos mínimos (0,05 de diferencia de tasa, V de Cramér 0,10, delta de Cliff 0,147,
ρ de Spearman 0,10 y exceso de Gini 0,05) son una **convención nuestra** declarada en la configuración del análisis. La marca «en el límite» indica que un límite del IC 95 % está a menos de 0,005 del mínimo (tolerancia): con esa cercanía el veredicto depende del ruido de Monte Carlo y no debe leerse como hallazgo; no mueve ningún veredicto. La marca vale para H-M3-1 a H-M3-6 y **no se aplica a H-M3-7 a H-M3-9**: su efecto mínimo (0,003) es menor que la tolerancia (0,005) y la marca no informaría.

<!-- TODO(cita): el 0,147 de δ de Cliff se atribuye a Romano et al. (2006); verificar la fuente primaria en JJ-9 -->
<!-- TODO(cita): Bergsma (2013), doi 10.1016/j.jkss.2012.10.002 — verificar en JJ-9 (V de Cramér con corrección de sesgo) -->
<!-- TODO(cita): Gini, HHI y el ajuste de Holm necesitan referencia verificada en blog/references.bib; no se citan de memoria. -->

En la [[tab:m3-pruebas]], las pruebas `H1_permutacion_tasa` y `H4_n_adultos` llevan la marca «en el límite».

El método del p depende de la prueba:

- **H-M3-1, H-M3-2 y H-M3-4:** permutación de la variable del usuario **entre usuarios** (10 000 permutaciones,
  $p = (1+\#\{T^* \ge T_{obs}\})/(1+B)$), lo que respeta que un usuario aporta varias interacciones.
- **H-M3-3:** permutación de la popularidad **entre destinos** (10 000 permutaciones).
- **H-M3-5:** simulación del reparto uniforme de las mismas interacciones (2 000 simulaciones).
- **H-M3-6:** p **asintóticos** (χ² y Mann–Whitney con corrección por empates), que suponen independencia entre interacciones aunque
  una misma persona puede aparecer en reseñas y en historial (la unión de usuarios que aparecen, 858, es menor que la suma de los
  de cada origen, 624 y 642; [[tab:m3-ficha]]).

Los **IC 95 %** son por percentiles de 2 000 remuestreos de usuarios (por destinos en H-M3-3), con una excepción: en H-M3-5 son
«observado menos los percentiles de las 2 000 simulaciones», una inversión aproximada bajo un modelo de desplazamiento (el azar
solo corre la distribución), **no un bootstrap**. La [[tab:m3-pruebas]] reúne los resultados.

::: tabla m3-pruebas
Título: Resultados de las 10 pruebas confirmatorias de H-M3-1 a H-M3-6
Fuente: `results/data/m3/eda/pruebas_hipotesis.json`, `pruebas[*]` con `familia` = confirmatoria (`estadistico`, `p_crudo`, `p_ajustado`, `efecto`); criterio por prueba de `hipotesis.json` (`resultado`). Holm sobre m = 10. p y efectos redondeados a tres decimales; χ² a dos; U entero. Los IC de H-M3-5 son «observado menos percentiles de la simulación» (inversión aproximada, no bootstrap); los p de H-M3-6 son asintóticos. Marca `efecto.en_el_limite` = true en `H1_permutacion_tasa` y `H4_n_adultos` (tolerancia `tolerancia_limite` = 0,005; solo para H-M3-1 a H-M3-6). Método del p y parámetros: `metodo_p`, `n_permutaciones`, `n_bootstrap` y `n_simulaciones_azar`; criterio: `alfa`, `ajuste`, `m_familia`, `familia_confirmatoria` y `criterio_de_veredicto` (`regla` y `efecto_minimo`, copiados de `configs/m3/eda.yaml`). Las pruebas complementarias (`C_H1_chi2_combinacion_tipo` y `C_H6_chi2_origen_calificacion`) están en el mismo archivo y las tablas de H-M3-4, en `demografia_tipo.csv`.

| Prueba (`id_prueba`) | Hip. | Estadístico | p crudo | p ajustado (Holm) | Efecto (IC 95 %) | Efecto mínimo | Criterio |
|---|---|---|---:|---:|---|---:|---|
| `H1_permutacion_tasa` | H-M3-1 | tasa de coincidencia = 0,423 | 0,020 | 0,200 | tasa − línea base exacta = 0,023 (0,001 a 0,047) | 0,050 | indeterminada (en el límite) |
| `H2_permutacion_calificacion` | H-M3-2 | diferencia de medias = −0,042 | 0,847 | 1,000 | delta de Cliff = −0,017 (−0,066 a 0,033) | 0,147 | refuta |
| `H3_spearman_popularidad` | H-M3-3 | ρ de Spearman = −0,011 | 0,720 | 1,000 | ρ = −0,011 (−0,073 a 0,051) | 0,100 | refuta |
| `H4_genero` | H-M3-4 | χ² = 0,40 (gl 4) | 0,982 | 1,000 | V corregida = 0,000 (0,000 a 0,065) | 0,100 | refuta |
| `H4_n_adultos` | H-M3-4 | χ² = 6,60 (gl 4) | 0,164 | 1,000 | V corregida = 0,036 (0,000 a 0,101) | 0,100 | indeterminada (en el límite) |
| `H4_n_ninos` | H-M3-4 | χ² = 10,55 (gl 8) | 0,239 | 1,000 | V corregida = 0,025 (0,000 a 0,082) | 0,100 | refuta |
| `H5_gini_destino_id` | H-M3-5 | Gini = 0,383 | 0,624 | 1,000 | Gini − media del azar = −0,002 (−0,018 a 0,014) | 0,050 | refuta |
| `H5_gini_lugar` | H-M3-5 | Gini = 0,025 | 0,383 | 1,000 | Gini − media del azar = 0,002 (−0,015 a 0,017) | 0,050 | refuta |
| `H6_chi2_origen_tipo` | H-M3-6 | χ² = 1,05 (gl 4) | 0,902 | 1,000 | V corregida = 0,000 (0,000 a 0,069) | 0,100 | refuta |
| `H6_mann_whitney_calificacion` | H-M3-6 | U = 522 489 | 0,063 | 0,567 | delta de Cliff = 0,047 (−0,005 a 0,098) | 0,147 | refuta |
:::

**H-M3-1, preferencias y tipo de destino.** La [[fig:m3-preferencias-tipo]] muestra, para cada combinación de preferencias, la
proporción de interacciones con cada tipo de destino y recuadra los tipos cubiertos por esas preferencias. Como la fuente no
documenta la correspondencia entre las opciones de `Preferences` y los valores de `Type`, se empareja por nombre (Beaches→Beach,
Historical→Historical, City→City, Adventure→Adventure, Nature→Nature): es un **emparejamiento léxico nuestro** y, con otro, cambian
las conclusiones de H-M3-1 y H-M3-2 (decisión D26c).

::: figura m3-preferencias-tipo
Título: Tipo de destino de las interacciones por combinación de preferencias del usuario
Fuente: Elaboración propia a partir de results/data/m3/eda/matriz_preferencias_tipo.csv y coincidencia_preferencias.json (`global`, `nulo_permutacion`, `por_combinacion` y `chi2_combinacion_tipo` con `aporte`, `residuo_maximo_absoluto`, `residuos_estandarizados` y `residuos_de_pearson`) y de pruebas_hipotesis.json (`efecto.ic_ajustado`, `efecto.en_el_limite` y `C_H1_chi2_combinacion_tipo`); veredicto de H-M3-1 en hipotesis.json; datos generados de [@mehra2024]. Emparejamiento preferencia–tipo léxico, nuestro.
![Mapa de calor con la proporción de interacciones de cada tipo de destino por combinación de preferencias, con recuadro en los tipos cubiertos](figures/m3/preferencias_tipo.png)
:::

La **tasa de coincidencia observada es 0,423** (846 de 1 998 interacciones), frente a una **línea base de azar exacta de 0,400**
(la fracción del catálogo cuyo tipo está en las preferencias, dado que hay 200 ids de cada uno de los 5 tipos) y de 0,401 con la
distribución marginal observada de tipos. La diferencia es 0,023 (IC 95 % de 0,001 a 0,047) con la línea exacta y 0,022 (de −0,001
a 0,045) con la marginal; bajo permutación, la tasa media es 0,401 (IC 95 % de 0,380 a 0,422). El efecto es pequeño: unos 2,3 puntos porcentuales, menos que el
mínimo declarado de 5,0. El p crudo de la permutación es 0,020 y el p ajustado por Holm (m = 10) es 0,200. El IC 95 % sin ajustar
(0,001 a 0,047) excluye el 0 y excluye un efecto de 0,050 o más; pero el IC ajustado por multiplicidad, de nivel 99,5 %
($1-\alpha/m$ con m = 10, mismos remuestreos de usuarios), va de −0,010 a 0,058: **incluye el 0 y también incluye el mínimo 0,050**. Con estos datos no se puede ni afirmar que las preferencias expliquen el tipo ni descartar un efecto del tamaño mínimo: la prueba es
indeterminada y la hipótesis queda **no concluyente**. Además, el resultado está marcado «en el límite»: el extremo que decide es el inferior del IC 95 % (0,0006), pegado al 0 —si fuera 0 o menos, la prueba refutaría—, y además
el superior (0,0469) está a menos de 0,005 del mínimo. El veredicto depende del ruido de
Monte Carlo y no debe leerse como hallazgo.

Por combinación la tasa varía: 0,454 en «Adventure, Nature» (n = 659), 0,430 en «Beaches, Historical» (n = 684) y 0,386 en «City,
Historical» (n = 655), frente a 0,400 en cada una. La prueba complementaria
de independencia combinación × tipo da χ² = 18,35 (gl 8, p asintótico 0,019, sin ajustar y fuera de la familia de Holm) y una V de Cramér
corregida por sesgo de 0,051 (IC 95 % de 0,029 a 0,099, sin corregir 0,068): es un **indicio de asociación débil** (p sin ajustar, prueba fuera de la familia de Holm, V por debajo del mínimo 0,10), y esa prueba
supone independencia entre interacciones, que no se cumple del todo porque cada usuario aporta varias. Además, en su mayor parte
**no está en las celdas que coinciden con las preferencias**: las 6 celdas coincidentes aportan 5,70 del χ² de 18,35 y las 9 no
coincidentes, 12,65. El residuo máximo en valor absoluto es −3,73 en «Beaches, Historical» × Nature (residuo estandarizado
ajustado; el de Pearson de esa celda es −2,70), es decir, hay menos interacciones con Nature de las esperadas para quien declara
playa e historia, y Nature no está cubierto por esas preferencias.

**H-M3-2 a H-M3-6.** La calificación media cuando el tipo coincide con las preferencias es 2,940 (n = 846) y 2,982 cuando no
coincide (n = 1 152); la diferencia es −0,042 (IC 95 % de −0,164 a 0,082) y el delta de Cliff −0,017: H-M3-2 se refuta (efecto
compatible con cero, IC por debajo de 0,147). La popularidad de la fuente no acompaña a la demanda: ρ de Spearman = −0,011 (IC 95 % de
−0,073 a 0,051) con 134 de 1 000 destinos sin interacciones, por lo que hay muchos empates (rangos medios) (H-M3-3 refutada). La
demografía: **no se detectó asociación** con el tipo de destino. Las V corregidas de género, número de adultos y número de niños son
0,000, 0,036 y 0,025; los IC excluyen V ≥ 0,10 para género (0,000 a 0,065) y niños (0,000 a 0,082), pero no para adultos (0,000 a
0,101), y por eso H-M3-4 queda no concluyente. El resultado de `n_adultos` está en el límite del criterio (marca «en el límite», tolerancia 0,005) y no debe leerse como hallazgo. La concentración no
supera al azar (H-M3-5 refutada, [[tab:m3-concentracion]]). Reseñas e historial **no difieren en más que un efecto pequeño**
(|δ| < 0,147 y V corregida < 0,10): en el tipo de destino la V corregida es 0,000 (IC 95 % de 0,000 a 0,069) y en la calificación
el delta de Cliff es 0,047 (IC 95 % de −0,005 a 0,098; p ajustado 0,567) (H-M3-6 refutada). El δ mide un desplazamiento de las
calificaciones; la prueba complementaria sobre toda su distribución (χ² origen × calificación, fuera de la familia) da una
V corregida de 0,036 con IC 95 % de 0,000 a 0,102, que no excluye un efecto de 0,10. El IC de δ se obtiene remuestreando
usuarios, así que tiene en cuenta que un mismo usuario puede aportar interacciones en los dos orígenes; los p asintóticos (χ² y
Mann–Whitney) no lo hacen. Esto indica que la unión de D1 no oculta, en estos datos, una diferencia grande entre orígenes, pero no que sean
idénticos. Todo esto vale para estos datos generados, no para turistas reales.

#### Implicaciones para el modelado

**(a) Partición por usuario (D3).** No se parte por tiempo porque `VisitDate` no es una fecha real. La regla es: prueba = 1
interacción al azar de cada usuario con 2 o más; validación = 1 más de cada usuario con 3 o más; el resto, entrenamiento (los
usuarios con 1 interacción quedan solo en entrenamiento). Contar esa regla sobre los datos da **1 066 interacciones de
entrenamiento, 326 de validación y 606 de prueba**, y esas cifras, también por grupo de actividad, **coinciden** con las de la
partición final construida con semilla y pruebas de fuga (véase la subsección «Partición» y la [[tab:m3-particion-final]], cuya
fuente incluye esa comprobación). Lo que importa para el modelado es que **el grupo «pocas» sí existe en
prueba** (280 usuarios), que **la validación solo contiene usuarios de «muchas»** y que los 252 usuarios con una sola interacción
nunca se evalúan.

**(b) Negativos: uniformes frente a por popularidad.** Un muestreo de negativos por popularidad tiene sentido si unos pocos destinos
concentran las interacciones: así los negativos «difíciles» son los populares que el usuario no tocó. Aquí la concentración **no supera
a la del azar**: Gini 0,383 frente a 0,386 y cuota del 10 % más popular 0,236 frente a 0,238 a nivel de `destino_id`
([[tab:m3-concentracion]]), y la popularidad de la fuente tiene ρ = −0,011 con las interacciones. Por lo tanto, muestrear negativos
por popularidad (sea por conteo de entrenamiento o por `Popularity`) es de esperar que aporte poco frente a hacerlo de forma uniforme: la «popularidad» que
un modelo estimaría con 1 066 interacciones de entrenamiento sería sobre todo ruido de muestreo. La elección debe justificarse con
esta medida y no con la intuición de que los datos de consumo suelen ser de cola larga.

**(c) Variables de contenido disponibles (D2).** Del destino: `tipo`, `estado`, `mejor_epoca`, `popularidad` y `lugar`. Del usuario:
`preferencias` (3 combinaciones, 333 usuarios cada una) y demografía (`genero`,
`n_adultos`, `n_ninos`). Como los 1 000 ids son 5 lugares, `tipo`, `estado` y `mejor_epoca` son constantes por lugar y no agregan información
frente a `lugar`; solo `popularidad` varía entre ids. Qué mostraron las hipótesis sobre su poder explicativo: las preferencias
apenas elevan la coincidencia con el tipo (0,423 frente a 0,400; no concluyente, efecto 0,023 por debajo de 0,050); en la demografía no se
detectó asociación con el tipo (V corregida de 0,000 a 0,036; no concluyente, porque el IC de los adultos no excluye V ≥ 0,10); la
popularidad no mostró relación con las interacciones (ρ = −0,011, IC 95 % de −0,073 a 0,051; refutada). Con esa evidencia el contenido tiene, en estos datos, un poder explicativo bajo; no es motivo para
omitirlo (el enunciado exige al menos una variable de contenido), pero sí para no esperar de él una mejora grande. <!-- fuente: coincidencia_preferencias.json, por_combinacion -->

**(d) Los 1 000 ids son 5 lugares.** Un modelo que aprenda un parámetro por `destino_id` no puede distinguir dos ids del mismo lugar
más que por su `popularidad` (que no se relaciona con las interacciones, H-M3-3) y por el propio id. De ahí el **acierto por lugar**
(5 clases, D2) como evaluación complementaria al acierto por `destino_id` (1 000 clases): el primero responde si el modelo acierta el tipo de
destino que le interesa al usuario, el segundo, si acierta el id exacto. Las interacciones se reparten casi por igual entre los 5
lugares (de 376 a 422). H-M3-8 se cierra al modelar. <!-- fuente: interacciones_por_lugar.csv -->

**(e) Qué esperar si los datos no tienen patrón.** Si los datos se generaron sin estructura que un modelo pueda aprender (concentración igual a la del azar, popularidad sin relación detectada con las interacciones, preferencias con efecto pequeño), lo esperable es que
las métricas de **todos** los modelos queden cerca de las de un recomendador al azar y que las **diferencias entre modelos sean menores que la variabilidad entre
semillas**. Por eso importan las 30 semillas y reportar media y desviación (núcleo §6), y por eso H-M3-7 se formula como
falsable contra esa desviación. Una diferencia pequeña entre la red y la popularidad no debería leerse como superioridad de ningún modelo.

#### Veredicto de las hipótesis

Los veredictos de H-M3-1 a H-M3-6 salen del criterio declarado arriba (convención nuestra) y de las 10 pruebas confirmatorias con ajuste
de Holm; los de H-M3-7 a H-M3-9 se cerraron después de modelar, con el mismo criterio, en la subsección «Evaluación y preguntas de
negocio» ([[tab:m3-veredictos-modelado]]), donde están las pruebas y sus advertencias.

::: tabla m3-veredictos
Título: Veredicto de las hipótesis de M3
Fuente: `results/data/m3/eda/hipotesis.json` (campos `enunciado` y `veredicto`; enunciados resumidos) y `pruebas_hipotesis.json` para la evidencia. El criterio es convención nuestra (`configs/m3/eda.yaml`).

| Id | Enunciado (corto) | Veredicto | Evidencia |
|---|---|---|---|
| H-M3-1 | Las preferencias explican el tipo de destino | no concluyente | Tasa 0,423 frente a 0,400; efecto 0,023 (IC 95 % 0,001 a 0,047; IC ajustado −0,010 a 0,058), p ajustado 0,200; en el límite |
| H-M3-2 | Mayor calificación si el tipo está cubierto por las preferencias | refutada | Delta de Cliff −0,017 (IC 95 % −0,066 a 0,033); p ajustado 1,000 |
| H-M3-3 | La popularidad se relaciona con las interacciones | refutada | ρ = −0,011 (IC 95 % −0,073 a 0,051); p ajustado 1,000 |
| H-M3-4 | La demografía se relaciona con el tipo de destino | no concluyente | V corregida 0,000, 0,036 y 0,025; IC de género y niños bajo 0,10, el de adultos llega a 0,101 (en el límite) |
| H-M3-5 | Concentración mayor que la del azar (por `destino_id` o `lugar`) | refutada | Gini 0,383 frente a 0,386 del azar (IC 95 % 0,370 a 0,401) |
| H-M3-6 | Reseñas e historial difieren en tipos o en calificaciones | refutada | No difieren en más que un efecto pequeño: V corregida 0,000 (hasta 0,069); delta de Cliff 0,047 (−0,005 a 0,098) |
| H-M3-7 | La red con contenido no supera a la popularidad más que la variabilidad entre semillas | confirmada | NDCG@5 red − popularidad 0,00095 (IC 95 % −0,001 a 0,002), p ajustado 0,499; efecto mínimo 0,003 |
| H-M3-8 | El acierto por lugar es mucho mayor que por `destino_id` | confirmada | Por construcción (5 lugares frente a 1 000 ids); frente al azar por lugar, la red con K = 3 queda por debajo (0,231 frente a 0,488) |
| H-M3-9 | «Pocas» interacciones obtienen menor NDCG@5 que «muchas» | refutada | Muchas − pocas: popularidad −0,0035 (IC 95 % −0,009 a 0,000), red −0,0018 (IC 95 % −0,004 a 0,000) |
:::

Lectura de conjunto de H-M3-1 a H-M3-6 ([[tab:m3-veredictos]]): de las seis hipótesis que se pueden cerrar con los datos, cuatro quedan refutadas y dos
no concluyentes; **ninguna de ellas se confirma** (H-M3-7 a H-M3-9 se cerraron al modelar, en la subsección «Evaluación y preguntas de negocio»). En estos datos generados no se detectó un efecto del tamaño mínimo declarado de las preferencias sobre el tipo
(H-M3-1, no concluyente, con un efecto de 0,023 y IC ajustado hasta 0,058), de la demografía (H-M3-4, no concluyente: no se
excluye V ≥ 0,10 para adultos) ni de la popularidad de la fuente (H-M3-3); tampoco hay concentración mayor que la del azar (H-M3-5) ni
diferencias grandes entre reseñas e historial (H-M3-6). «Refutada» significa aquí, por nuestro criterio, que el efecto es
compatible con cero y que se excluye un efecto del tamaño mínimo declarado, no que se haya demostrado que no existe ningún efecto; y
«no concluyente» significa que los datos no permiten ni confirmar ni descartar un efecto de ese tamaño.

### Partición

El enunciado pide definir y justificar cómo se separan entrenamiento, validación y prueba, con una condición: ninguna interacción de
prueba puede usarse para entrenar. Además, todos los modelos de un módulo deben usar el mismo preprocesamiento y las mismas
particiones. Esta subsección dice cuál es la partición de M3, por qué es esa y qué se mide sobre ella.

**La regla (D3).** La partición es **por usuario**. Para cada usuario se ordenan sus interacciones al azar; si tiene 2 o más, la
primera va a **prueba**; si tiene 3 o más, la segunda va a **validación**; el resto es **entrenamiento**. Un usuario con una sola
interacción queda solo en entrenamiento. El azar usa una semilla fija, 2026 ([[tab:m3-particion-final]]), y las
interacciones se toman en un orden canónico por origen e identificador de origen, de modo que repetir el proceso da exactamente la
misma partición. Una interacción se identifica por el par (origen, `id_origen`), porque los identificadores de reseña y de historial
se solapan.

**Por qué no es temporal.** La opción natural, partir por tiempo, no es posible: `VisitDate` no es una fecha real (3 valores ligados
al número de fila, 2 de ellos —666 de 999 filas— posteriores a la creación de la versión 1 en Kaggle; véase la Ficha y la
decisión D3). La fecha queda solo descriptiva.

**Una sola partición para todos los modelos (D8).** La partición se calcula una vez, en el paso de datos, y se guarda en la columna
`split` de las interacciones procesadas. La usan por igual las referencias y la red. Para poder comprobar que es la misma, se guarda
su huella SHA-256 (de la tabla `usuario_id, destino_id, split` ordenada), que irá en la evidencia de cada archivo de resultados
(núcleo §6): si dos corridas tienen huellas distintas, no son comparables.

**Cómo se usa cada conjunto (D9).** La validación sirve solo para elegir hiperparámetros y para parar el entrenamiento. Los modelos
finales (referencias y red, con sus 30 semillas) se entrenan **solo con entrenamiento** y se evalúan **una vez** en prueba. Toda
estadística sacada de las interacciones, como la popularidad, los conteos por destino o los negativos muestreados por popularidad,
se calcula **solo con entrenamiento**. Si se calcularan con todos los datos, la popularidad «sabría» qué destinos aparecen en prueba.

**Qué se ordena al evaluar (D10).** Para cada usuario se ordenan todos los destinos del catálogo **excepto los que ya conoce**: en
prueba, los de entrenamiento y validación; en validación, los de entrenamiento. Un destino ya visto nunca cuenta como acierto. Los
141 usuarios sin interacciones no se evalúan en prueba: no tienen interacciones con qué medir. Sirven para mostrar recomendaciones sin métricas (por ejemplo, un usuario de la tabla de ejemplos); el caso de usuarios nuevos (pregunta de negocio 1) se mide en «Evaluación y preguntas de negocio» con usuarios de prueba a los que se les oculta el historial.

**Qué quedó en cada conjunto.** La [[tab:m3-particion-final]] da las interacciones y los usuarios por partición y por grupo de
actividad. El grupo se define con el **total** de interacciones del usuario (entrenamiento, validación y prueba juntas): «pocas» es
1 a 2 y «muchas» es 3 o más. Solo sirve para estratificar el reporte; no es una variable de ningún modelo. Hay 858 usuarios con
alguna interacción, todos con al menos una en entrenamiento; 606 tienen una interacción de prueba y 326 una de validación. La
validación contiene únicamente usuarios de «muchas»; de los 532 usuarios de «pocas», 252 (con una sola interacción) nunca se
evalúan y los otros 280 sí tienen prueba, con una única interacción de entrenamiento cada uno.

::: tabla m3-particion-final
Título: Interacciones y usuarios por partición y grupo de actividad en la partición final de M3
Fuente: `results/data/m3/particion/resumen.json` (`conteos.interacciones`, `conteos.usuarios`, `por_grupo_de_actividad.<grupo>` con `n_usuarios`, `interacciones`, `usuarios_con_prueba`, `usuarios_con_validacion` y `usuarios_solo_train`; la semilla 2026 sale de `semilla` con `run_id` = 0 y la huella SHA-256 de la partición, de `sha256.huella`). Los 141 usuarios sin interacciones (`conteos.usuarios_sin_interacciones_no_evaluables`) no están en ningún grupo y no se evalúan; «Solo entrenamiento» cuenta usuarios cuya única interacción es de entrenamiento. Comprobación: `results/data/m3/eda/actividad_usuarios.json`, `particion_d3` (`interacciones`, `usuarios_con_prueba`, `usuarios_con_validacion`, `usuarios_solo_entrenamiento`, `total`) da las mismas cifras de la regla D3.

| Grupo | Usuarios | Interacciones de entrenamiento | Interacciones de validación | Interacciones de prueba | Usuarios con prueba | Usuarios con validación | Solo entrenamiento |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pocas (1 a 2) | 532 | 532 | 0 | 280 | 280 | 0 | 252 |
| Muchas (3 o más) | 326 | 534 | 326 | 326 | 326 | 326 | 0 |
| **Total** | **858** | **1 066** | **326** | **606** | **606** | **326** | **252** |
:::

**Dos hechos medidos que condicionan la evaluación.** Se miden sobre la partición para leer los resultados; como usan prueba y
validación, ningún modelo los usa como entrada (D9). Las cifras están en la [[tab:m3-particion-diagnosticos]].

::: tabla m3-particion-diagnosticos
Título: Diagnósticos de la partición final de M3: destinos fríos y coincidencia de lugar con el historial conocido
Fuente: `results/data/m3/particion/resumen.json`, `diagnosticos.items_frios.<split>` (`interacciones`, `interacciones_con_destino_sin_train`, `destinos_distintos`, `destinos_distintos_sin_train`) y `diagnosticos.mismo_lugar_en_historial_conocido.<split>` (`usuarios`, `con_otro_id_del_mismo_lugar`, `n_lugares` y `esperado_por_azar`; el supuesto del azar está en `supuesto_esperado_por_azar`). Los porcentajes no están en el archivo: son la división de las dos cifras de cada celda (205/606, 111/326, 204/606, 198,0/606, 95/326 y 95,8/326).

| Medida | Prueba | Validación |
|---|---:|---:|
| Interacciones del conjunto | 606 | 326 |
| Interacciones con destino sin ninguna interacción en entrenamiento (destino frío) | 205 (33,8 %) | 111 (34,0 %) |
| Destinos distintos | 463 | 280 |
| Destinos distintos sin interacción en entrenamiento | 158 | 95 |
| Usuarios evaluables | 606 | 326 |
| Usuarios con otro id del mismo lugar en su historial conocido | 204 (33,7 %) | 95 (29,1 %) |
| Esperado por azar con 5 lugares | 198,0 (32,7 %) | 95,8 (29,4 %) |
:::

- **Destinos fríos.** De las 606 interacciones de prueba, **205 (33,8 %)** son de destinos que no tienen **ninguna** interacción en
  entrenamiento; en destinos distintos, son 158 de 463. Para esas 205 interacciones la popularidad de entrenamiento es 0 y un
  filtrado colaborativo no tiene señal. En validación son 111 de 326 (34,0 %).
- **Coincidencia de lugar con el historial conocido.** Se cuenta cuántos usuarios de prueba tienen en su historial conocido
  (entrenamiento o validación) algún otro id del **mismo lugar** que su destino de prueba: son **204 de 606 (33,7 %)**. Es **lo
  esperable por azar**: como los 1 000 ids son 5 lugares (D2), el azar predice **198,0 usuarios (32,7 %)**, bajo el supuesto de que
  el lugar del destino de prueba es uniforme sobre los 5 lugares e independiente del historial conocido, con un objetivo por
  usuario. En validación son 95 de 326 (29,1 %) frente a 95,8 esperados (29,4 %). Además, un modelo no sabe cuál de los lugares
  que el usuario ya conoce es el del destino que se busca, de modo que esa coincidencia no vuelve «trivial» ni «resuelto de
  antemano» el acierto por lugar.

Dos consecuencias para leer los resultados. Primera, un tercio de la prueba (destinos fríos) no tiene señal en las interacciones
de entrenamiento. Segunda, todo acierto por lugar debe compararse con su línea base del azar, y la métrica principal es la de
`destino_id`.

Como la validación solo tiene usuarios de «muchas», los hiperparámetros se eligen con ese grupo: es un sesgo de selección que hay
que tener en cuenta al comparar los grupos «pocas» y «muchas» en prueba.


### Métricas de evaluación

El enunciado pide métricas @K, cobertura del catálogo, concentración de las recomendaciones y desempeño por grupo de actividad.
Esta subsección define cada una con la misma fórmula que usa el código; los resultados se leen en «Modelos de referencia». Los
candidatos de cada usuario y la partición son los de la subsección «Partición».

**Notación.** $\mathcal{U}$ es el conjunto de usuarios evaluados (606 en prueba) y $n$ el tamaño del catálogo (1 000 destinos). Para un usuario $u$: $C_u$ son sus **candidatos** (el
catálogo menos el historial conocido) y $N_u = |C_u|$; $R_u \subset C_u$ son sus destinos **relevantes** (el destino de la
partición evaluada; en prueba y en validación $|R_u| = 1$); y $L_u^K = (L_u(1), \dots, L_u(K))$ es la lista recomendada,
ordenada de mejor a peor, sin repetidos y contenida en $C_u$, donde $L_u(r)$ es el destino en el **rango** $r$ (1 es el primero).
En las intersecciones $L_u^K$ se trata como conjunto.

**Métricas por usuario.** Acierto, Precision y Recall en $K$:

$$
\text{Acierto@}K(u) = \mathbb{1}\!\left[\,|L_u^K \cap R_u| > 0\,\right], \qquad
\text{Precision@}K(u) = \frac{|L_u^K \cap R_u|}{K}, \qquad
\text{Recall@}K(u) = \frac{|L_u^K \cap R_u|}{|R_u|},
$$

donde Precision@$K$ divide por el $K$ nominal. NDCG@$K$ binario es el cociente entre la ganancia descontada de la lista y la de una
lista ideal:

$$
\text{DCG@}K(u) = \sum_{r=1}^{K} \frac{\mathbb{1}[L_u(r) \in R_u]}{\log_2(r+1)}, \qquad
\text{IDCG@}K(u) = \sum_{r=1}^{\min(|R_u|,\,K)} \frac{1}{\log_2(r+1)}, \qquad
\text{NDCG@}K(u) = \frac{\text{DCG@}K(u)}{\text{IDCG@}K(u)} .
$$

**Con un único relevante.** Como cada usuario de prueba tiene exactamente un destino relevante, las fórmulas generales se
simplifican: $\text{Recall@}K(u) = \text{Acierto@}K(u)$, $\text{Precision@}K(u) = \text{Acierto@}K(u)/K$ e $\text{IDCG@}K(u) = 1$.
Por eso Precision@$K$ **tiene techo $1/K$** (0,1 con $K = 10$, aunque el usuario acierte siempre) y Recall@$K$ coincide con el
acierto. Siguen siendo tres métricas porque las fórmulas generales son las del enunciado y el módulo no cambia si algún día hay más
de un relevante. Con un relevante en el rango $r_u$, NDCG@$K$ vale $1/\log_2(r_u+1)$ si $r_u \le K$ y 0 si no (por ejemplo, 1 en el
rango 1, 0,631 en el 2, 0,387 en el 5 y 0,289 en el 10).

**Promedio sobre los usuarios evaluados.** Cada métrica por usuario $M_u$ (Acierto, Precision, Recall, NDCG y acierto por lugar) se
reporta como el promedio simple

$$
\overline{M}@K = \frac{1}{|\mathcal{U}|} \sum_{u \in \mathcal{U}} M_u@K ,
$$

y en cada una de las 30 semillas se calcula una vez ese promedio; las tablas dan la media y la desviación de esos 30 valores
(desviación muestral, con $n-1$ en el denominador).

**Cobertura, exposiciones y concentración.** La **cobertura** es la fracción del catálogo que aparece en alguna lista, y la
**exposición** $e_i$ de un destino es en cuántas listas entra:

$$
\text{Cobertura@}K = \frac{\left|\bigcup_{u \in \mathcal{U}} L_u^K\right|}{n}, \qquad
e_i = \#\{\,u \in \mathcal{U} : i \in L_u^K\,\}, \quad i = 1, \dots, n .
$$

Estas dos no se promedian por usuario: se calculan sobre todas las listas de una corrida. La concentración de las exposiciones usa
las mismas definiciones del análisis descriptivo (subsección «Estructura y heterogeneidad»), con $e_i$ en lugar del número de
interacciones $x_i$: con $e_{(1)} \le \dots \le e_{(n)}$ las exposiciones ordenadas de menos a más (los destinos con exposición 0
**cuentan**: son $n = 1\,000$ en total) y $s_i = e_i / \sum_j e_j$,

$$
\text{Gini} = \frac{2 \sum_{i=1}^{n} i\, e_{(i)}}{n \sum_{i=1}^{n} e_{(i)}} - \frac{n+1}{n}, \qquad
\text{HHI} = \sum_{i=1}^{n} s_i^2 .
$$

El Gini no está reescalado y, en general, va de 0 a $(n-1)/n = 0{,}999$; el HHI va de $1/n = 0{,}001$ a 1. Pero **los extremos
alcanzables dependen de $K$ y del número de usuarios**: cada lista tiene $K$ destinos distintos, así que un destino aparece a lo
sumo una vez por usuario y las exposiciones suman $\sum_i e_i = \sum_u |L_u^K|$ ($606\,K$ con listas completas). La mayor
concentración posible es que todos los usuarios reciban los mismos $K$ destinos, y entonces

$$
\text{Gini} \le 1 - \frac{K}{n}, \qquad \text{HHI} \le \frac{1}{K},
$$

es decir, Gini $\le$ 0,999, 0,997, 0,995 y 0,990 y HHI $\le$ 1, 0,333, 0,200 y 0,100 para $K = 1, 3, 5, 10$ (aritmética a partir de las definiciones, no cifras de un archivo de resultados). En el otro extremo, con
$K = 1$ hay 606 exposiciones repartidas entre 1 000 destinos: al menos 394 destinos tienen $e_i = 0$ y HHI $\ge 1/606 = 0{,}0017$,
aunque las listas se sortearan sin ningún criterio. Por eso estas medidas se comparan con el máximo alcanzable para ese $K$ y con el
recomendador aleatorio, y no con 0 ni con 1. Son las que se usarán para la pregunta de negocio 2 (concentración de las
recomendaciones); aquí solo se miden.

**Acierto por lugar.** Los 1 000 destinos son 5 lugares (decisión D2). Con $\ell(i)$ el lugar del destino $i$ y $o_u$ el destino
objetivo de $u$ (con $R_u = \{o_u\}$), el **acierto por lugar** es

$$
\text{Lugar@}K(u) = \mathbb{1}\!\left[\,\exists\, i \in L_u^K : \ell(i) = \ell(o_u)\,\right],
$$

que se promedia como las demás. Solo se calcula para $K \in \{1, 3\}$ (D12) y **siempre junto a su línea base del azar**, porque con
5 lugares acertar uno por casualidad es fácil (véase el diagnóstico de la partición en la [[tab:m3-particion-diagnosticos]]).

**El recomendador aleatorio como piso, con valores esperados.** El aleatorio recomienda, a cada usuario, un subconjunto uniforme de
$K'_u = \min(K, N_u)$ candidatos, en orden al azar. Su valor esperado para cada métrica tiene forma cerrada (aquí $|R_u| = 1$, y
como $N_u$ es cercano a 1 000 y $K \le 10$, $K'_u = K$):

$$
\mathbb{E}[\text{Acierto@}K] = 1 - \frac{\binom{N_u - |R_u|}{K'_u}}{\binom{N_u}{K'_u}} = \frac{K'_u}{N_u}, \qquad
\mathbb{E}[\text{Precision@}K] = \frac{|R_u|\,K'_u}{N_u\, K}, \qquad
\mathbb{E}[\text{Recall@}K] = \frac{K'_u}{N_u},
$$

$$
\mathbb{E}[\text{NDCG@}K] = \frac{1}{N_u} \sum_{r=1}^{K'_u} \frac{1}{\log_2(r+1)}, \qquad
\mathbb{E}[\text{Lugar@}K] = 1 - \frac{\binom{N_u - m_u}{K'_u}}{\binom{N_u}{K'_u}}, \quad
m_u = \#\{\,i \in C_u : \ell(i) = \ell(o_u)\,\},
$$

$$
\mathbb{E}[\text{Cobertura@}K] = \frac{1}{n} \sum_{i=1}^{n} \left[\, 1 - \prod_{u:\, i \in C_u} \left(1 - \frac{K'_u}{N_u}\right) \right],
$$

donde en NDCG el relevante está en cada rango con probabilidad $1/N_u$, $m_u$ incluye al propio objetivo y la cobertura supone
independencia entre usuarios (exacta, porque cada usuario sortea por separado). Los esperados de Acierto, Precision, Recall, NDCG y
Lugar se promedian sobre los usuarios evaluados con la ecuación de arriba; así, $\mathbb{E}[\text{Precision@}K]$ es la misma
constante para todo $K \le N_u$ (0,0010 en prueba) y $\mathbb{E}[\text{Recall@}K] \approx K/N_u$. Son el piso con el que se leen los
resultados: una métrica cercana a su esperado aleatorio no muestra nada que el azar no explique.

**Valores de $K$.** $K \in \{1, 3, 5, 10\}$ (`evaluacion.k`, D12); $K = 5$ es el valor por defecto del caso de uso (el que muestra la
aplicación) y $K = 10$ es el máximo del contrato.

**Resultados por grupo de actividad.** El grupo de un usuario se define con el **total** de sus interacciones (entrenamiento,
validación y prueba): «pocas» es 1 a 2 y «muchas» es 3 o más (véase «Partición»). Se reporta cada métrica por grupo, con los
usuarios de prueba de cada uno (280 y 326), **solo para estratificar**: el grupo no es entrada de ningún modelo. La cobertura por grupo no se reporta: se calcula solo con las listas de ese grupo y no es comparable con la global. La validación solo tiene usuarios de «muchas», así que los hiperparámetros de la factorización y de la red se eligieron con ese grupo.

<!-- TODO(cita): NDCG, el acierto/recall@K y la cobertura/diversidad del catálogo necesitan referencia verificada en blog/references.bib (JJ-9); no se citan de memoria. -->

### Modelos de referencia

El enunciado pide comparar la red con al menos dos modelos de referencia bajo el mismo preprocesamiento y la misma partición. Los tres
de esta subsección usan la partición única (huella `b35cd70b…58e8b8`, la misma en todos los resultados),
se ajustan **solo con entrenamiento**, se evalúan una vez en prueba con las 30 semillas $0, \dots, 29$ (`semillas.base_seed` =
0 y `semillas.n` = 30) y reciben los mismos candidatos. La [[tab:m3-presupuesto]] resume su presupuesto y su costo.

**Popularidad (D11 a).** El puntaje es el conteo de interacciones del destino en entrenamiento, igual para todos los usuarios:

$$
s^{\text{pop}}_{ui} = n_i = \#\{\,(u', i) \in \text{train}\,\} \quad \text{para todo } u .
$$

Un destino sin ninguna interacción en entrenamiento tiene puntaje 0 y queda al final; los empates se rompen al azar con la semilla de
la corrida (se permutan los candidatos de forma uniforme y se ordena de forma estable por puntaje descendente). **La columna
`popularidad` de la fuente no se usa**: es un atributo del destino y no un conteo de interacciones, y el descriptivo muestra que no
se relaciona con ellas (H-M3-3, ρ de Spearman = −0,011). No tiene hiperparámetros, pero estima un conteo por destino, así que
reporta 1 000 parámetros.

**Factorización de matrices implícita por ALS (D11 b).** Sigue la formulación de Hu, Koren y Volinsky (2008) para retroalimentación
implícita. <!-- TODO(cita): Hu, Koren y Volinsky (2008) [VERIFICAR en JJ-9]; pasar a [@clave] cuando esté en references.bib -->
Con $r_{ui} = 1$ si el par $(u, i)$ es una interacción de entrenamiento y 0 si no (la calificación no se usa), se define la
preferencia $p_{ui} = r_{ui}$ y la confianza $c_{ui} = 1 + \alpha\, r_{ui}$. Cada usuario con al menos una interacción de
entrenamiento tiene un factor $x_u \in \mathbb{R}^f$ y cada destino del catálogo un factor $y_i \in \mathbb{R}^f$ (las sumas sobre
usuarios recorren solo a esos usuarios); el modelo minimiza, **sobre todos los pares usuario × destino** (no solo los observados),

$$
L(X, Y) = \sum_{u, i} c_{ui}\,\bigl(p_{ui} - x_u^\top y_i\bigr)^2 + \lambda \Bigl(\sum_{u} \lVert x_u \rVert^2 + \sum_{i} \lVert y_i \rVert^2\Bigr),
$$

y puntúa $s_{ui} = x_u^\top y_i$. Con $Y$ fija, $L$ se separa por usuario y cada $x_u$ resuelve un problema cuadrático estrictamente
convexo (la matriz $Y^\top C^u Y + \lambda I$ es definida positiva si $\lambda > 0$), cuyo minimizador es cerrado; lo mismo vale para
cada $y_i$ con $X$ fija. Con $C^u$ la matriz diagonal de las confianzas $c_{ui}$ de los destinos, $C^i$ la de las confianzas $c_{ui}$ de
los usuarios, $N(u)$ los destinos de entrenamiento de $u$ y $N(i)$ los usuarios de entrenamiento de $i$:

$$
x_u = \bigl(Y^\top C^u Y + \lambda I\bigr)^{-1} Y^\top C^u\, p(u), \qquad
y_i = \bigl(X^\top C^i X + \lambda I\bigr)^{-1} X^\top C^i\, p(i),
$$

y, como $C^u$ difiere de la identidad solo en los destinos de $N(u)$, la matriz del sistema se arma con la identidad que hace barato
el paso:

$$
Y^\top C^u Y = Y^\top Y + Y^\top (C^u - I)\, Y = Y^\top Y + \alpha \sum_{i \in N(u)} y_i y_i^\top, \qquad
Y^\top C^u\, p(u) = (1 + \alpha) \sum_{i \in N(u)} y_i ,
$$

y lo mismo para $y_i$ con los factores $x_u$, $u \in N(i)$. Así $Y^\top Y$ se calcula una vez por medio paso y por cada usuario
solo se suman sus destinos (sin armar la matriz usuario × destino por usuario). Como cada medio paso minimiza exactamente $L$ en
un bloque con el otro fijo, **la pérdida no aumenta en ningún medio paso** (salvo error de redondeo) y el algoritmo es
determinista dada la inicialización. **Inicialización:** las entradas de $X$ y de $Y$ se sortean de $\mathcal{N}(0, \sigma^2)$ con
$\sigma = 0{,}01$ (`escala_inicial`, valor fijo, no se busca) usando la semilla de la corrida, y las filas de $Y$ de destinos sin
interacciones de entrenamiento se ponen en 0. Cada barrido actualiza $X$ con $Y$ fija y luego $Y$ con $X$ fija, durante
`iteraciones` barridos. **Destinos sin entrenamiento:** su minimizador exacto es $y_i = 0$ (todos sus $p_{ui}$ valen 0 y
$\lambda > 0$) y así quedan; su puntaje es 0 para todos los usuarios y el modelo no tiene información de ellos. **Parámetros:**
$(n_{\text{usuarios}} + n_{\text{destinos}}) \cdot f$, con $n_{\text{usuarios}} = 858$ (los usuarios con alguna interacción de
entrenamiento, véase «Partición») y $n_{\text{destinos}} = 1\,000$, es decir $7\,432$ con $f = 4$. Esa cifra incluye las filas de
los 345 destinos sin entrenamiento, que valen 0 por construcción; sin ellas, los parámetros con datos son
$(858 + 655) \cdot 4 = 6\,052$. Cada medio paso cuesta del orden
de $(\text{filas del otro lado} + |\text{train}|)\, f^2 + \text{filas}\cdot f^3$ operaciones, porque se forma $F^\top F$ una vez, se
suman $|N(\cdot)|$ términos $f \times f$ por fila y se resuelve un sistema $f \times f$ por fila (orden de magnitud deducido del algoritmo, no medido).

**Aleatorio.** Piso de referencia: el puntaje de cada par es un número uniforme en (0, 1), independiente; con el desempate al azar
el top-$K$ entre los candidatos es un subconjunto uniforme sin reemplazo. No estima nada (0 parámetros) y su valor esperado es
analítico (ecuaciones de «Métricas de evaluación»). Las 30 semillas del aleatorio sirven para comprobar que el código de las
métricas coincide con ese esperado y para mostrar cuánto varían las métricas solo por azar.

**Búsqueda declarada (comparación justa).** Solo la factorización tiene hiperparámetros que buscar. Se usa Optuna con el muestreador
TPE (semilla 2026), **20 ensayos** (el mismo presupuesto de la red, núcleo §6) y por objetivo el **NDCG@5 medio en
validación** (326 usuarios, candidatos = catálogo menos entrenamiento). Cada ensayo ajusta el modelo solo con entrenamiento, y en
todos el modelo y el desempate usan la misma semilla de corrida (la semilla 0), así que solo cambian los hiperparámetros. La
búsqueda no lee prueba. El espacio es elección del equipo, no de la literatura ([[tab:m3-hpo-espacio]]). Popularidad y aleatorio
tienen 0 hiperparámetros y 1 configuración. Recuérdese el sesgo anotado en «Partición»: como la
validación solo contiene usuarios de «muchas», la configuración elegida optimiza para ese grupo.

<!-- TODO(cita): Optuna y el muestreador TPE necesitan referencia verificada en blog/references.bib (JJ-9). -->

**Por qué se acota λ: la solución nula.** Con $\lambda$ grande, el único mínimo global de $L$ es $X = Y = 0$. Sea $P$ la matriz de
preferencias de entrenamiento ($p_{ui}$) y $\sigma_{\max}$ su mayor valor singular. En $(X, Y) = (0, 0)$ solo contribuyen los pares
observados, $L(0, 0) = (1 + \alpha)\,|\text{train}|$, y con $Z = XY^\top$ (de elementos $z_{ui} = x_u^\top y_i$) se tiene

$$
L(X, Y) - L(0, 0) = \sum_{u,i} c_{ui}\, z_{ui}^2 - 2(1 + \alpha)\,\langle P, Z \rangle + \lambda\bigl(\lVert X \rVert^2 + \lVert Y \rVert^2\bigr)
\;\ge\; \bigl(\lambda - (1 + \alpha)\,\sigma_{\max}\bigr)\bigl(\lVert X \rVert^2 + \lVert Y \rVert^2\bigr),
$$

porque $\sum c_{ui} z_{ui}^2 \ge 0$, $\langle P, Z \rangle \le \sigma_{\max} \lVert Z \rVert_*$ y $\lVert Z \rVert_* \le \tfrac{1}{2}
(\lVert X \rVert^2 + \lVert Y \rVert^2)$ (norma nuclear de $Z$; las normas de $X$ y $Y$ son de Frobenius). Si
$\lambda \ge (1 + \alpha)\,\sigma_{\max}$, entonces $X = Y = 0$ es el único mínimo global de $L$. La condición es **exacta**: si
$\lambda < (1 + \alpha)\,\sigma_{\max}$, el origen es un punto de silla (en la dirección de los primeros vectores singulares,
$L - L(0, 0) = 2t^2\,(\lambda - (1 + \alpha)\,\sigma_{\max}) + O(t^4) < 0$) y existe un mínimo no nulo. Con los datos de
entrenamiento, $\sigma_{\max} = 2{,}871$ y, como $\alpha \ge \alpha_{\min} = 1$ en el rango declarado,
$(1 + \alpha)\,\sigma_{\max} \ge (1 + \alpha_{\min})\,\sigma_{\max} = 5{,}742$. **En una primera corrida** el espacio permitía
$\lambda$ hasta 100 y la búsqueda eligió esa solución nula (los factores guardados eran del orden de $10^{-23}$ y la pérdida era
exactamente $L(0, 0)$): sus listas salían del residuo numérico y no de lo aprendido. Se detectó al verificar la pérdida de los
factores, y es parte de la metodología de este trabajo. Esa primera corrida no se conserva (se sobrescribió), así que esas dos cifras no se pueden regenerar: salen de la verificación en que se detectó el colapso. Por eso el tope de $\lambda$ es **5,0**, por debajo de 5,742: ningún punto del espacio cae en la región degenerada. Lo que es solo **suficiente, no necesario**
es ese tope del espacio (para $\alpha$ grande, $\lambda$ podría llegar más arriba sin colapsar).

Además hay una guarda. Un ajuste de la factorización se marca como **degenerado** si se cumple cualquiera de estas tres condiciones:
$\lambda \ge (1 + \alpha)\,\sigma_{\max}(P_{\text{train}})$; la pérdida final es $\ge L(0, 0) = (1 + \alpha)\,|\text{train}|$; o
$\max_{u,i} |x_u^\top y_i| < 10^{-8}$ (`tolerancia_degenerado`). Un ensayo degenerado se registra, cuenta en el presupuesto y nunca puede
ser el mejor, y el experimento falla si la factorización final lo es; la tolerancia por sí sola no basta, porque solo detecta
puntajes numéricamente nulos. En la búsqueda actual hay 0 ensayos degenerados, y el puntaje máximo de las 30
factorizaciones finales es en media 0,805 (desviación 0,028), muy por encima de $10^{-8}$.

::: tabla m3-hpo-espacio
Título: Espacio de búsqueda de la factorización por ALS y mejor configuración (20 ensayos de Optuna, TPE)
Fuente: `results/data/m3/hpo_ensayos.json`, `familias.mf_als` (`espacio`, `mejor`, `n_degenerados`, `cota_solucion_nula` con `sigma_max_train`, `alfa_min`, `lambda_max`, `cota` y `lambda_max_bajo_la_cota`; `nota_degenerados`, `ensayos[*].valor`, `semilla_sampler`); `results/data/m3/summary.json`, `modelos.mf_als.diagnosticos.max_abs_puntaje` (`media` y `desviacion` entre 30 semillas, para el puntaje máximo de las factorizaciones finales); `configs/m3/hpo.yaml`, `busqueda.espacio`; `configs/m3/base.yaml`, `mf_als.tolerancia_degenerado`. Los rangos son elección del equipo (decidida por el autor del módulo); el tope de λ = 5,0 sale de la cota de arriba. La primera corrida, con λ hasta 100 (factores del orden de 1e-23 y pérdida igual a L(0, 0)), ya no existe en `results/`; su evidencia está en `alucinaciones/evidencias/JJ-4/colapso_mf.md`. Valor del objetivo: NDCG@5 medio en validación de una sola semilla (la 0) con los 326 usuarios de «muchas», a cuatro cifras significativas.

| Hiperparámetro | Tipo | Rango | Escala | Mejor valor (ensayo 19) |
|---|---|---|---|---:|
| Factores f (`factores`) | entero | 4 a 64 | logarítmica | 4 |
| Regularización λ (`regularizacion`) | real | 0,001 a 5 | logarítmica | 0,002104 |
| Confianza α (`alfa`) | real | 1 a 100 | logarítmica | 1,485 |
| Barridos (`iteraciones`) | entero | 5 a 30 | lineal | 9 |
| Escala inicial σ (`escala_inicial`) | real | no se busca | no aplica | 0,01 (fijo) |
| **NDCG@5 en validación** | | | | **0,01015** |
:::

El mejor valor del objetivo es **0,01015** (ensayo 19; $f = 4$, $\lambda = 0{,}002104$, $\alpha = 1{,}485$, 9 barridos), con Recall@5 de 0,0184 en validación (6 de 326 usuarios; 0,0184 × 326 ≈ 6). Los valores de los 20 ensayos van de 0 (ensayo 7) a
0,01015, y ninguno es degenerado. Los cuatro hiperparámetros del mejor ensayo quedan en el extremo bajo o cerca de él: $f = 4$ es el
mínimo del rango, $\lambda = 0{,}0021$ queda cerca del mínimo (0,001) y $\alpha = 1{,}485$ cerca del suyo (1); los barridos (9) quedan
en el tramo bajo del rango. No se amplió el rango: los datos no tienen patrón (todos los modelos quedan al nivel del azar) y ampliarlo no cambiaría esa conclusión (decisión del autor del módulo).

::: tabla m3-presupuesto
Título: Presupuesto y costo de cómputo de los tres modelos de referencia
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>` (`hiperparametros`, `n_parametros`, `n_configuraciones_busqueda`, `tiempo_busqueda_s`, `tiempo_corridas_finales_s`, `tiempo_total_s`, `device`; y `diagnosticos.n_parametros_con_datos`, resumido entre semillas con `media`, `desviacion`, `minimo`, `maximo` y `n`). Los tiempos son de pared, de una sola ejecución; las corridas finales son las 30 semillas juntas e incluyen el ajuste, la puntuación, el ordenamiento y las métricas de cada una. Dispositivo: CPU (`device` = cpu). Los parámetros de la factorización son (858 usuarios + 1 000 destinos) · f = 7 432 e incluyen las filas de los 345 destinos sin entrenamiento, que valen 0 por construcción; sin ellas son (858 + 655) · 4 = 6 052 (`modelos.mf_als.diagnosticos.n_parametros_con_datos`, `media`).

| Modelo | Hiperparámetros | Parámetros estimados | Configuraciones de la búsqueda | Búsqueda (s) | 30 corridas finales (s) | Total (s) |
|---|---|---:|---:|---:|---:|---:|
| Popularidad | ninguno | 1 000 | 1 | 0,00 | 4,70 | 4,70 |
| Factorización por ALS | f = 4, λ = 0,002104, α = 1,485, 9 barridos (los 4 buscados; σ = 0,01 fijo) | 7 432 (6 052 con datos) | 20 | 16,01 | 13,05 | 29,06 |
| Aleatorio | ninguno | 0 | 1 | 0,00 | 4,53 | 4,53 |
:::

<!-- TODO(dato-faltante): hardware de la máquina que midió los tiempos de la tabla m3-presupuesto (CPU, RAM, sistema); no está en summary.json. -->

**Resultados en prueba.** La [[tab:m3-resultados-k]] da la media y la desviación entre las 30 semillas de Precision, Recall, NDCG y
cobertura para cada $K$, junto con el esperado analítico del aleatorio. Recall@$K$ es igual al acierto@$K$ y Precision@$K$ es el
acierto dividido por $K$ (un relevante por usuario).

::: tabla m3-resultados-k
Título: Resultados en prueba por K de los tres modelos de referencia (media ± desviación entre 30 semillas) y esperado analítico del aleatorio
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>.metricas` (`precision@K`, `recall@K`, `ndcg@K`, `cobertura@K`; `media` y `desviacion`, ddof = 1, n = 30) y `linea_base_aleatoria_analitica.global` (esperado del aleatorio). 606 usuarios de prueba. Las mismas cifras están en `results/data/m3/metricas_por_k.json`. El mejor y el peor valor entre las 30 semillas de estas métricas están en la [[tab:m3-mejor-peor]]. Cuatro decimales.

| Métrica | K | Popularidad | Factorización por ALS | Aleatorio | Esperado del aleatorio |
|---|---:|---:|---:|---:|---:|
| Precision | 1 | 0,0000 ± 0,0000 | 0,0007 ± 0,0009 | 0,0010 ± 0,0015 | 0,0010 |
| Precision | 3 | 0,0006 ± 0,0003 | 0,0007 ± 0,0007 | 0,0009 ± 0,0008 | 0,0010 |
| Precision | 5 | 0,0007 ± 0,0000 | 0,0009 ± 0,0005 | 0,0010 ± 0,0007 | 0,0010 |
| Precision | 10 | 0,0007 ± 0,0002 | 0,0011 ± 0,0004 | 0,0010 ± 0,0004 | 0,0010 |
| Recall (= acierto) | 1 | 0,0000 ± 0,0000 | 0,0007 ± 0,0009 | 0,0010 ± 0,0015 | 0,0010 |
| Recall (= acierto) | 3 | 0,0017 ± 0,0010 | 0,0021 ± 0,0021 | 0,0028 ± 0,0023 | 0,0030 |
| Recall (= acierto) | 5 | 0,0033 ± 0,0000 | 0,0044 ± 0,0025 | 0,0048 ± 0,0034 | 0,0050 |
| Recall (= acierto) | 10 | 0,0069 ± 0,0020 | 0,0105 ± 0,0043 | 0,0096 ± 0,0040 | 0,0100 |
| NDCG | 1 | 0,0000 ± 0,0000 | 0,0007 ± 0,0009 | 0,0010 ± 0,0015 | 0,0010 |
| NDCG | 3 | 0,0010 ± 0,0006 | 0,0015 ± 0,0014 | 0,0021 ± 0,0019 | 0,0021 |
| NDCG | 5 | 0,0016 ± 0,0002 | 0,0024 ± 0,0015 | 0,0029 ± 0,0022 | 0,0030 |
| NDCG | 10 | 0,0028 ± 0,0007 | 0,0043 ± 0,0017 | 0,0044 ± 0,0022 | 0,0046 |
| Cobertura | 1 | 0,0037 ± 0,0006 | 0,0245 ± 0,0025 | 0,4561 ± 0,0084 | 0,4546 |
| Cobertura | 3 | 0,0050 ± 0,0000 | 0,0486 ± 0,0023 | 0,8398 ± 0,0090 | 0,8381 |
| Cobertura | 5 | 0,0183 ± 0,0015 | 0,0677 ± 0,0035 | 0,9523 ± 0,0067 | 0,9521 |
| Cobertura | 10 | 0,0250 ± 0,0000 | 0,1006 ± 0,0043 | 0,9974 ± 0,0018 | 0,9977 |
:::

**Por grupo de actividad.** La [[tab:m3-resultados-grupo]] repite NDCG@5 y Recall@10 para los usuarios de «pocas» y de «muchas», con el mejor y el peor valor entre las 30 semillas; incluye la red, que se describe en la subsección siguiente.

::: tabla m3-resultados-grupo
Título: NDCG@5 y Recall@10 en prueba por grupo de actividad para los cuatro modelos (media ± desviación entre 30 semillas, y entre paréntesis mejor / peor semilla) y esperado del aleatorio de cada grupo
Fuente: `results/data/m3/metricas_por_grupo.json`, `modelos.<modelo>.<grupo>` (`n_usuarios`, `ndcg@5`, `recall@10`; `media`, `desviacion`, `mejor`, `peor` y `n` = 30; incluye `modelos.red`) y `aleatorio_analitico.<grupo>` (esperado del aleatorio, promediado sobre los usuarios del grupo). El grupo se define con el total de interacciones del usuario (pocas = 1 a 2; muchas = 3 o más). Cada celda es «media ± desviación (mejor / peor)». La red se describe en la subsección «Red neuronal de dos torres». Cuatro decimales.

| Grupo | Usuarios de prueba | Métrica | Popularidad | Factorización por ALS | Aleatorio | Red de dos torres | Esperado del aleatorio |
|---|---:|---|---:|---:|---:|---:|---:|
| Pocas (1 a 2) | 280 | NDCG@5 | 0,0035 ± 0,0004 (0,0045 / 0,0028) | 0,0028 ± 0,0020 (0,0083 / 0,0000) | 0,0027 ± 0,0024 (0,0107 / 0,0000) | 0,0035 ± 0,0020 (0,0077 / 0,0000) | 0,0030 |
| Pocas (1 a 2) | 280 | Recall@10 | 0,0115 ± 0,0032 (0,0179 / 0,0071) | 0,0115 ± 0,0061 (0,0286 / 0,0036) | 0,0092 ± 0,0054 (0,0214 / 0,0036) | 0,0123 ± 0,0048 (0,0214 / 0,0071) | 0,0100 |
| Muchas (3 o más) | 326 | NDCG@5 | 0,0000 ± 0,0000 (0,0000 / 0,0000) | 0,0021 ± 0,0019 (0,0072 / 0,0000) | 0,0031 ± 0,0029 (0,0108 / 0,0000) | 0,0017 ± 0,0018 (0,0062 / 0,0000) | 0,0030 |
| Muchas (3 o más) | 326 | Recall@10 | 0,0030 ± 0,0031 (0,0123 / 0,0000) | 0,0096 ± 0,0045 (0,0184 / 0,0031) | 0,0099 ± 0,0056 (0,0215 / 0,0000) | 0,0077 ± 0,0046 (0,0215 / 0,0031) | 0,0100 |
:::

**Concentración y acierto por lugar.** La [[tab:m3-exposiciones]] reúne el Gini y el HHI de las exposiciones para cada $K$ y el acierto
por lugar para $K \in \{1, 3\}$ con su línea base del azar (la línea base es la misma para los tres modelos).

::: tabla m3-exposiciones
Título: Concentración de las exposiciones (Gini y HHI) y acierto por lugar en prueba, con la línea base del azar
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>.concentracion` (`gini@K`, `hhi@K`; `media` y `desviacion` entre 30 semillas), `modelos.<modelo>.metricas` (`acierto_por_lugar@K`) y `modelos.<modelo>.acierto_por_lugar_linea_base` (también `linea_base_aleatoria_analitica.global`). Las exposiciones son sobre los 1 000 destinos del catálogo y los 606 usuarios de prueba; Gini sin reescalar. Máximos alcanzables (aritmética del redactor, no están en el archivo): Gini ≤ 1 − K/1 000 y HHI ≤ 1/K, cuando todos los usuarios reciben los mismos K destinos; con K = 1, HHI ≥ 1/606. Cuatro decimales para las medias y las desviaciones.

| K | Gini: popularidad | Gini: factorización | Gini: aleatorio | Gini máximo alcanzable | HHI: popularidad | HHI: factorización | HHI: aleatorio | HHI máximo alcanzable |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,9990 ± 0,0000 | 0,9893 ± 0,0013 | 0,6308 ± 0,0109 | 0,999 | 0,9869 ± 0,0000 | 0,0911 ± 0,0126 | 0,0026 ± 0,0001 | 1,000 |
| 3 | 0,9957 ± 0,0000 | 0,9790 ± 0,0012 | 0,4021 ± 0,0075 | 0,997 | 0,2217 ± 0,0001 | 0,0448 ± 0,0033 | 0,0016 ± 0,0000 | 0,333 |
| 5 | 0,9949 ± 0,0000 | 0,9694 ± 0,0015 | 0,3166 ± 0,0063 | 0,995 | 0,1972 ± 0,0000 | 0,0305 ± 0,0016 | 0,0013 ± 0,0000 | 0,200 |
| 10 | 0,9828 ± 0,0001 | 0,9494 ± 0,0016 | 0,2269 ± 0,0048 | 0,990 | 0,0620 ± 0,0000 | 0,0181 ± 0,0006 | 0,0012 ± 0,0000 | 0,100 |

| Acierto por lugar | Popularidad | Factorización por ALS | Aleatorio | Línea base del azar |
|---|---:|---:|---:|---:|
| K = 1 | 0,2017 ± 0,0007 | 0,2045 ± 0,0166 | 0,1999 ± 0,0179 | 0,2000 |
| K = 3 | 0,4756 ± 0,0093 | 0,5063 ± 0,0241 | 0,4876 ± 0,0219 | 0,4883 |
:::

**Destinos fríos (D14).** Un destino frío es uno sin ninguna interacción en entrenamiento. Entre los 606 usuarios de prueba, 205 tienen
un objetivo frío (ya contados en «Partición»), y 345 de los 1 000 destinos del catálogo son fríos. La popularidad los pone al final y
no puede acertar esos 205 usuarios mientras tenga al menos $K$ candidatos con conteo mayor que 0 (el mínimo entre usuarios es 649,
mayor que $K = 10$, así que la condición se cumple): su acierto tiene un techo de $(606 - 205)/606 = 0{,}6617$. La factorización les
da puntaje 0 a todos los destinos fríos y su posición depende del signo de los demás puntajes del usuario, así que se mide cuántas
veces entra un destino frío en la lista. El aleatorio no distingue entre destinos fríos y no fríos ([[tab:m3-frios-modelos]]).

::: tabla m3-frios-modelos
Título: Destinos fríos en prueba: techo de acierto de la popularidad y destinos fríos en las listas de cada modelo
Fuente: `results/data/m3/summary.json`, `destinos_frios` (`usuarios_prueba`, `usuarios_prueba_con_objetivo_frio`, `destinos_sin_train_en_catalogo`, `techo_acierto_popularidad`, `min_candidatos_no_frios`, `popularidad_techo_valido`) y `destinos_frios.por_modelo.<modelo>.<K>` (`frios_por_lista` y `acierto_objetivo_no_frio`; `media` y `desviacion` entre 30 semillas). «Fríos por lista» es el promedio, sobre los usuarios de prueba, de cuántos destinos fríos hay en su lista de K; «acierto con objetivo no frío» es el acierto@K de los 401 usuarios cuyo objetivo no es frío (606 − 205, cálculo del redactor). Techo de la popularidad = 0,6617 = 401/606.

| Concepto | Valor |
|---|---:|
| Usuarios de prueba | 606 |
| Usuarios de prueba con objetivo frío | 205 |
| Destinos fríos en el catálogo (de 1 000) | 345 |
| Techo de acierto de la popularidad | 0,6617 |
| Mínimo de candidatos no fríos por usuario (supera a K = 10) | 649 |

| K | Fríos por lista: popularidad | Fríos por lista: factorización | Fríos por lista: aleatorio | Acierto con objetivo no frío: popularidad | Acierto con objetivo no frío: factorización | Acierto con objetivo no frío: aleatorio |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,000 ± 0,000 | 0,000 ± 0,000 | 0,342 ± 0,021 | 0,0000 ± 0,0000 | 0,0011 ± 0,0014 | 0,0012 ± 0,0022 |
| 3 | 0,000 ± 0,000 | 0,000 ± 0,000 | 1,039 ± 0,035 | 0,0026 ± 0,0015 | 0,0032 ± 0,0031 | 0,0033 ± 0,0033 |
| 5 | 0,000 ± 0,000 | 0,000 ± 0,000 | 1,726 ± 0,044 | 0,0050 ± 0,0000 | 0,0067 ± 0,0037 | 0,0053 ± 0,0043 |
| 10 | 0,000 ± 0,000 | 0,000 ± 0,000 | 3,429 ± 0,058 | 0,0105 ± 0,0030 | 0,0159 ± 0,0064 | 0,0101 ± 0,0058 |
:::

**Lectura de los resultados.** Todo lo que sigue es interpretación nuestra de las tablas; los errores estándar y las multiplicaciones por el número de usuarios son cálculos propios con las medias entre semillas, no cifras de un archivo de resultados.

1. **Los tres modelos quedan en torno al piso del azar.** En Recall@10 la factorización alcanza 0,0105, el aleatorio 0,0096 y el
   esperado del aleatorio es 0,0100; la popularidad, 0,0069. En NDCG@10 las medias son 0,0043, 0,0044 y 0,0028 frente a un esperado
   de 0,0046. En Recall@$K$ la factorización queda por debajo del esperado con $K = 1, 3, 5$ (por 0,0003, 0,0009 y 0,0006) y por
   encima con $K = 10$ (por 0,0005); la popularidad queda por debajo en los cuatro $K$ (por 0,0010, 0,0013, 0,0017 y 0,0031). La mayor
   diferencia con el esperado **en Recall@$K$** de la [[tab:m3-resultados-k]] es la de la popularidad con $K = 10$ (0,0069 frente a 0,0100) y equivale a
   **menos de dos aciertos** sobre 606 usuarios (0,0031 × 606 ≈ 1,9); las demás son de un acierto o menos (la popularidad con
   $K = 5$, ≈ 1,0). Como Precision@$K$ tiene techo $1/K$ y su esperado es 0,001, lo que se ve es el mismo hecho: acertar con un
   destino de 1 000 por casualidad ocurre rara vez.
2. **La desviación entre semillas no es la incertidumbre de la prueba.** Las desviaciones de la tabla recogen solo lo que cambia con
   la semilla (la inicialización de la factorización, los empates de la popularidad y el sorteo del aleatorio) con la prueba fija;
   **no** recogen que los 606 usuarios de prueba son una muestra. Para una proporción $\hat p$ medida sobre $n = 606$ usuarios, el
   error estándar es $\sqrt{\hat p (1 - \hat p)/n}$: en Recall@10 es 0,0041 para la factorización ($\hat p = 0{,}0105$, unos 6,4
   aciertos), 0,0034 para la popularidad ($\hat p = 0{,}0069$, 4,2 aciertos) y 0,0040 para el aleatorio ($\hat p = 0{,}0096$); en
   Recall@5, 0,0027, 0,0023 y 0,0028. La diferencia de dos modelos tiene error estándar $\sqrt{\text{SE}_1^2 + \text{SE}_2^2}$ (con
   la aproximación de tratarlos como independientes): para la factorización frente a la popularidad es 0,0053 en Recall@10, donde
   la diferencia es 0,0036, y 0,0036 en Recall@5, donde es 0,0011. Con unos pocos aciertos la aproximación normal es solo un orden de
   magnitud. Con estos datos **no se puede decir que algún modelo supere o quede por debajo del azar**, ni ordenar la
   factorización y la popularidad entre sí: ninguna diferencia de Recall@5 o Recall@10 entre modelos o con el esperado supera su
   error estándar. Para el acierto por lugar el error estándar con la línea base es 0,016 ($K = 1$) y 0,020 ($K = 3$), y la mayor
   diferencia con la línea base (factorización, $K = 3$, +0,0180) es de 0,9 error estándar con una semilla. El IC bootstrap del promedio de las 30 semillas por usuario, que para esa comparación sí excluye el 0, se discute en «Evaluación y preguntas de negocio»: son unidades distintas.
3. **Lo que ya sabíamos del descriptivo.** El descriptivo mostró que las interacciones se parecen a un reparto uniforme al azar: la
   concentración no supera a la del azar y la popularidad de la fuente no se relaciona con ellas. Una popularidad calculada con
   1 066 interacciones de entrenamiento sería sobre todo ruido de muestreo, y una factorización con 858 usuarios y esas mismas
   interacciones tiene poco que aprender. Los resultados son los esperables de ese hecho, y las medias del aleatorio coinciden con su
   esperado analítico dentro de la desviación entre semillas. Esto no se contrastó con una corrida sobre datos que sí tengan estructura, y vale para estos datos generados, no para turistas reales.
4. **Por grupo, con pocos aciertos.** En «pocas» la popularidad llega a 0,0115 en Recall@10 y en «muchas» a 0,0030; la factorización,
   a 0,0115 y 0,0096; el aleatorio, a 0,0092 y 0,0099. Con 280 y 326 usuarios son de 1,0 a 3,2 aciertos medios por grupo (media ×
   usuarios del grupo), y los errores estándar de $\hat p$ van de 0,003 a 0,006, del mismo orden que las diferencias. La hipótesis
   H-M3-9 (pocas frente a muchas) se cerró en la subsección «Evaluación y preguntas de negocio» con la popularidad y la red (la factorización y el aleatorio son pruebas complementarias, fuera del veredicto).
5. **Los destinos fríos no explican el resultado.** La popularidad no puede acertar el tercio de usuarios con objetivo frío (techo
   0,6617), pero entre los 401 con objetivo no frío su acierto con $K = 10$ es 0,0105, muy por debajo de ese techo y del mismo orden
   que el del aleatorio en ese subgrupo (0,0101) y que el de la factorización (0,0159). La factorización no mete ningún destino frío
   en su lista; el aleatorio mete 3,43 por lista con $K = 10$, cerca de lo que daría la fracción de destinos fríos del catálogo (345 de 1 000; 345/1 000 × 10 = 3,45, aproximado porque los candidatos excluyen el historial conocido).
6. **Concentración.** Frente a los máximos alcanzables de la [[tab:m3-exposiciones]], la popularidad está casi en el tope con
   $K = 1$ y $K = 5$: con $K = 5$ su Gini es 0,9949 (máximo 0,995) y su HHI 0,1972 (máximo 0,200), unos 5 destinos igualmente expuestos ($1/\text{HHI} \approx 5{,}1$, número equivalente de destinos; definición nuestra), y con $K = 1$ el HHI es 0,9869 (máximo 1): casi todos reciben el mismo destino. Con
   $K = 3$ y $K = 10$ queda más lejos (HHI 0,2217 de 0,333 y 0,0620 de 0,100). La factorización queda en medio (con $K = 5$, Gini
   0,9694 y HHI 0,0305, unos 33 destinos equivalentes; cobertura 0,0677) y el aleatorio, que no tiene criterio, expone casi todo el
   catálogo (cobertura 0,9523 con $K = 5$; HHI 0,0013, unos 750 destinos equivalentes). Una concentración alta de la popularidad
   significa que a casi todos se les muestran los mismos destinos; que la de la factorización sea menor que la de la popularidad pero
   mucho mayor que la del aleatorio significa que sus exposiciones se concentran en muchos menos destinos que las de un recomendador sin criterio, aunque su acierto no sea mayor que el del azar (no se midió la similitud entre listas, solo la concentración de las exposiciones). Qué implica eso para el negocio es la pregunta 2 y se responde en «Evaluación y preguntas de negocio».
7. **Costo.** La factorización cuesta 7 432 parámetros (6 052 con datos) y 29,06 s en total (16,01 s de búsqueda y 13,05 s de 30
   corridas), frente a 1 000 parámetros y 4,70 s de la popularidad. El único modelo con una configuración elegida con datos es la
   factorización, y su valor de validación (NDCG@5 = 0,01015) es mayor que su NDCG@5 en prueba (0,0024 ± 0,0015). Las dos cifras no
   son comparables sin cautela: la de validación es de **una sola semilla** y de **otra población** (los 326 usuarios de «muchas»),
   y es el máximo de 20 ensayos, así que es optimista por la propia selección; la de prueba es el promedio de 30 semillas sobre 606
   usuarios.

Estos resultados son solo de los tres modelos de referencia: la red se describe y se evalúa en la subsección siguiente, y ninguna de las hipótesis H-M3-7 a H-M3-9 se cierra aquí (se cierran en «Evaluación y preguntas de negocio»).

### Red neuronal de dos torres

El enunciado pide un recomendador neuronal que use, además de las interacciones, al menos una variable de contenido, y que se
justifiquen la dimensión de los *embeddings*, el muestreo de negativos y la función de pérdida. Esta subsección describe la
red de dos torres, deriva sus dos pérdidas de un modelo probabilístico, justifica cada decisión con las cifras de la búsqueda y
compara su resultado en prueba con las referencias de la subsección anterior, con la misma partición, los mismos candidatos y las mismas 30 semillas. Los datos son generados: lo que se concluya vale para el método sobre este conjunto,
no para turistas reales.

**Arquitectura.**

La [[fig:m3-red-arquitectura]] muestra las capas, sus dimensiones, las activaciones y los parámetros de la red elegida. La red
tiene una **torre de usuario** y una **torre de destino**, y el puntaje de un par es el producto interno de sus salidas más un
sesgo del destino.

::: figura m3-red-arquitectura
Título: Arquitectura de la red de dos torres de M3 (configuración elegida por la búsqueda; 52 192 parámetros entrenables)
Fuente: Elaboración propia a partir de results/data/m3/arquitectura/red.json (`capas[*].parametros` y `total_parametros`); cálculo propio: 3 121 = 384 + 2 080 + 96 + 561 en las capas lineales, 49 071 = 27 456 + 21 615 en los *embeddings* de id y 49 071 / 52 192 = 94,0 %; datos generados de [@mehra2024].
![Diagrama de las dos torres: la de usuario (5 preferencias, capa de 64 unidades con ReLU, capa lineal de 32 y embedding de id) y la de destino (tipo en 5 columnas, capa de 16 unidades con ReLU, capa lineal de 33 y embedding de id), que se combinan en el puntaje s_ui](figures/m3/red_arquitectura.png)
:::

**Entradas.** Para el usuario $u$, $x_u \in \{0,1\}^5$ son sus cinco preferencias en one-hot. Para el destino $i$, $x_i \in
\{0,1\}^5$ es su `tipo` en one-hot. Además, a cada usuario y a cada destino se le asigna un **índice de id** $k(u)$ o $k(i)$, con
$k \in \{0, 1, \dots, n\}$: los valores $1, \dots, n$ son para los usuarios y destinos con al menos una interacción en
entrenamiento (858 usuarios y 655 destinos) y el índice 0 significa «**sin id**»: lo reciben los destinos fríos, los usuarios sin
interacciones de entrenamiento y los perfiles nuevos.

**Torre de usuario.** Con $L_u$ capas ocultas,

$$
h_0 = x_u, \qquad h_l = \operatorname{Dropout}\!\bigl(\operatorname{ReLU}(W_l\, h_{l-1} + c_l)\bigr), \quad l = 1, \dots, L_u, \qquad
u = A\, h_{L_u} + a + E_U[k(u)] \in \mathbb{R}^d .
$$

**Torre de destino.** Con $L_i$ capas ocultas,

$$
g_0 = x_i, \qquad g_l = \operatorname{Dropout}\!\bigl(\operatorname{ReLU}(W'_l\, g_{l-1} + c'_l)\bigr), \quad l = 1, \dots, L_i, \qquad
[\,v_i \,;\, b_i\,] = A'\, g_{L_i} + a' + E_I[k(i)] \in \mathbb{R}^{d+1},
$$

donde las primeras $d$ componentes son el vector $v_i$ del destino y la última es su sesgo $b_i$. En la configuración elegida ($d = 32$ y una capa oculta por torre, de 64 unidades en la de usuario y de 16 en la de destino) las dimensiones son $5 \to 64 \to 32$ en la torre de usuario y $5 \to 16 \to 33$ en la de destino ([[tab:m3-hpo-red]]).

**Puntaje.** El puntaje del par (un *logit*) es

$$
s_{ui} = \langle u, v_i \rangle + b_i .
$$

$E_U$ y $E_I$ son las tablas de *embeddings* de id (con $n+1$ filas); su fila 0 es un **vector nulo fijo** (no se entrena, no
recibe gradiente y no cuenta como parámetro) y las demás filas arrancan en cero, de modo que la red empieza como una MLP de
contenido sola. Las capas ocultas usan ReLU y *dropout*; la última capa de cada torre es lineal y no tiene activación. Además se
aplica un «**dropout de id**»: en entrenamiento, cada índice de id (el de usuario y el de destino, por separado) se reemplaza por
0 con probabilidad $p$ (`modelo.dropout_id` = 0,2), para que la parte de contenido aprenda a puntuar sola. Para recomendar, se
ordenan los candidatos del usuario por $s_{ui}$ de mayor a menor; como $\sigma$ es creciente, usar el *logit* o la probabilidad da
el mismo orden.

**Qué contenido entra y cuál no.** La torre de usuario recibe solo sus preferencias y la de destino solo el `tipo`. No se agregan
`lugar`, `estado` ni `mejor_epoca` porque en el catálogo son la misma variable de 5 categorías que `tipo`: los 1 000 destinos
tienen solo 5 combinaciones distintas de las cuatro columnas, así que agregarlas repetiría la misma información. **Ninguna
popularidad** entra a la red: ni el atributo `Popularity` de la fuente, que no se relaciona con las interacciones (H-M3-3, $\rho$
de Spearman = −0,011), ni el conteo de entrenamiento, porque el sesgo $b_i$ y el *embedding* de id ya pueden aprender la
frecuencia de cada destino en entrenamiento. Los 999 usuarios tienen solo 3 combinaciones distintas de preferencias, de modo
que, sin el *embedding* de id, la torre de usuario produciría a lo sumo tres vectores distintos (consecuencia lógica de esas 3 combinaciones). <!-- fuente: data/processed/m3/destinos.parquet y usuarios.parquet (5 combinaciones de lugar, estado, tipo y mejor época; 3 combinaciones de preferencias) -->

**Perfil nuevo en la aplicación.** Con $k(u) = 0$ la torre de usuario es solo una MLP de las preferencias, con capas lineales y
ReLU: es la `torre_usuario` que se exporta a la aplicación, que solo admite esas dos operaciones (núcleo §5.8). Un destino frío
($k(i) = 0$) recibe $v_i$ y $b_i$ solo por su tipo, y todos los fríos del mismo tipo reciben el mismo puntaje.

**Parámetros.** La red elegida tiene 52 192 parámetros entrenables: 3 121 en las capas lineales de las dos torres (384 + 2 080 en la
de usuario y 96 + 561 en la de destino) y 49 071 en los *embeddings* de id (27 456 de usuario y 21 615 de destino), es decir, el
94,0 % del total.

**Pérdidas derivadas de su modelo probabilístico.**

Se entrena con un minilote de $B$ positivos $(u, i)$ de entrenamiento y, para cada uno, $m$ destinos **negativos** $j$ muestreados
uniformemente entre los que el usuario no tiene en entrenamiento. Sean $s^{+}_{b}$ el puntaje del positivo $b$ y $s^{-}_{bj}$ el
de su negativo $j$. La búsqueda decide entre dos pérdidas; las dos son el menos logaritmo de una verosimilitud y se calculan sobre
*logits* de forma estable (con $-\log\sigma(x) = \operatorname{softplus}(-x)$ y $-\log(1-\sigma(x)) = \operatorname{softplus}(x)$),
con $\sigma(x) = 1/(1+e^{-x})$.

**Entropía cruzada binaria (BCE) con negativos muestreados.** Modelo: cada par observado es un resultado
$y_{ui} \sim \text{Bernoulli}\bigl(\sigma(s_{ui})\bigr)$, independiente de los demás, con $y_{ui} = 1$ en los positivos y
$y_{ui} = 0$ en los negativos muestreados. La verosimilitud de un par es $\sigma(s_{ui})^{y_{ui}}\bigl(1-\sigma(s_{ui})\bigr)^{1-y_{ui}}$
y, por independencia, la de todos los pares del minilote es el producto. Su menos logaritmo es $-\sum_{(u,i)} \bigl[\,y_{ui}\log\sigma(s_{ui}) + (1-y_{ui})\log\bigl(1-\sigma(s_{ui})\bigr)\bigr]$; con $B$ pares positivos ($y = 1$) y $Bm$ negativos ($y = 0$), y normalizado por el número de términos $B(1+m)$, es

$$
\mathcal{L}_{\text{BCE}} = -\frac{1}{B(1+m)} \left[ \sum_{b=1}^{B} \log \sigma\bigl(s^{+}_{b}\bigr) + \sum_{b=1}^{B}\sum_{j=1}^{m} \log\Bigl(1 - \sigma\bigl(s^{-}_{bj}\bigr)\Bigr) \right].
$$

Los $Bm$ negativos muestreados sustituyen a la suma sobre todos los pares no observados, que sería demasiado grande.

**Preferencia por pares (BPR).** Modelo: para el usuario $u$, el destino $i$ (positivo) se prefiere al destino $j$ (negativo) con
probabilidad $P(i \succ_u j) = \sigma(s_{ui} - s_{uj})$, y los pares son independientes. Su verosimilitud es $\prod_{b,j}\sigma\bigl(s^{+}_{b} - s^{-}_{bj}\bigr)$; su menos logaritmo, normalizado por el número de pares $Bm$, es

$$
\mathcal{L}_{\text{BPR}} = -\frac{1}{Bm} \sum_{b=1}^{B}\sum_{j=1}^{m} \log \sigma\bigl(s^{+}_{b} - s^{-}_{bj}\bigr).
$$

**Signo.** Con $\delta = s^{+}_{b} - s^{-}_{bj}$ (positivo menos negativo), $\partial\bigl(-\log\sigma(\delta)\bigr)/\partial\delta = -\bigl(1-\sigma(\delta)\bigr) < 0$: subir el puntaje del positivo, o bajar el del negativo, reduce la pérdida. Con la diferencia invertida ($s^{-} - s^{+}$) la pérdida premiaría lo contrario.

Esta formulación es la de Rendle, Freudenthaler, Gantner y Schmidt-Thieme (2009). <!-- TODO(cita): Rendle et al. (2009) para BPR no está en blog/references.bib; pasar a [@clave] cuando JJ-9 la verifique (el código la marca [VERIFICAR en JJ-9]) -->

**No son equivalentes.** La BPR solo mira **diferencias** entre puntajes: sumar una misma constante $c$ a todos los puntajes deja
$s^{+}_{b} - s^{-}_{bj}$ y, por tanto, $\mathcal{L}_{\text{BPR}}$ sin cambio. La BCE sí cambia, porque $\sigma(s + c) \neq \sigma(s)$:
fija además el nivel absoluto del puntaje (qué tan probable es una interacción), así que entrenan de forma distinta aunque las
dos sirvan para ordenar. En ambas, los negativos muestreados no son «destinos que al usuario no le gustan», sino pares no
observados.

**Justificación de las decisiones.**

**Dimensión $d$ de los *embeddings*.** La búsqueda ofrece $d \in \{4, 8, 16, 32\}$ y eligió $d = 32$. Hay que decir con
honestidad de dónde sale: del máximo de NDCG@5 de validación entre 20 ensayos, cuyos valores corresponden a muy pocos aciertos (el
mejor, 0,006726, acierta a 4 de los 326 usuarios de validación en el top-5: su Recall@5 es 0,01227 y 0,01227 × 326 = 4), y no de
un criterio de parsimonia. Con 1 066 interacciones de entrenamiento, la red tiene 52 192 / 1 066 ≈ **49 parámetros por
interacción** (la factorización, 7 432 / 1 066 ≈ 7, con $f = 4$ elegido por su propia búsqueda): la red puede memorizar el
entrenamiento, y por eso se regulariza con *dropout*, *weight decay* y parada temprana. La [[tab:m3-hpo-red-grupos]] agrupa los
ensayos por $d$ y por pérdida; con 3 ensayos para $d = 32$ y otros 3 para $d = 4$ no es evidencia de que una dimensión sea mejor.

**Muestreo de negativos.** Los negativos son uniformes sobre el catálogo menos el historial de entrenamiento del usuario, y se
**re-muestrean en cada época**, con $m$ negativos por positivo (`modelo.negativos_por_positivo`; la búsqueda eligió $m = 2$, así
que cada época usa 2 132 negativos). No se muestrea por popularidad porque no aportaría: la concentración observada de las
interacciones es la del azar (H-M3-5: Gini por destino 0,383 frente a 0,386 del reparto uniforme, IC 95 % [0,370; 0,401]), de modo que un muestreo proporcional a la popularidad sería, en la práctica, un muestreo uniforme con más ruido (lectura nuestra, no un resultado).

**Función de pérdida.** La búsqueda eligió la **BCE** ($\mathcal{L}_{\text{BCE}}$): de los 20 ensayos, 14 usaron BCE (mejor valor
0,006726) y 6 usaron BPR (mejor valor 0,004389), y el mejor ensayo usa BCE ([[tab:m3-hpo-red-grupos]]).

::: tabla m3-hpo-red-grupos
Título: NDCG@5 de validación de los 20 ensayos de la búsqueda de la red, agrupados por dimensión de los embeddings y por pérdida
Fuente: Cálculo propio a partir de `results/data/m3/hpo_ensayos.json`, `familias.red.ensayos[*]` (`params` y `valor`). «Ensayos» es cuántos de los 20 ensayos usaron ese valor; «Media» y «Máximo» son del NDCG@5 medio en validación de una sola semilla (la 0) con 326 usuarios, a cuatro cifras significativas. Con 3 a 14 ensayos por grupo (y una sola semilla) son descripciones, no comparaciones.

| Grupo | Valor | Ensayos | Media | Máximo |
|---|---|---:|---:|---:|
| Dimensión $d$ | 4 | 3 | 0,004108 | 0,004601 |
| Dimensión $d$ | 8 | 5 | 0,002353 | 0,005003 |
| Dimensión $d$ | 16 | 9 | 0,002702 | 0,006135 |
| Dimensión $d$ | 32 | 3 | 0,005194 | 0,006726 |
| Pérdida | BCE | 14 | 0,003610 | 0,006726 |
| Pérdida | BPR | 6 | 0,002241 | 0,004389 |
:::

**Búsqueda de hiperparámetros y entrenamiento.**

La búsqueda usa Optuna con el muestreador TPE (semilla 2026), **20 ensayos** (el mismo presupuesto que la factorización, núcleo
§6) y por objetivo el **NDCG@5 medio en validación** (326 usuarios, candidatos = catálogo menos entrenamiento). Cada ensayo entrena
solo con entrenamiento, usa validación únicamente para la parada temprana y se evalúa con los pesos de su mejor época; la búsqueda
no lee prueba. Se buscan 12 hiperparámetros ([[tab:m3-hpo-red]]) en 20 ensayos, de modo que el espacio se explora poco; el
espacio es elección del equipo, no de la literatura. En los 20 ensayos hay 0 degenerados. La búsqueda tarda **38,47 s** en CPU. La
[[fig:m3-busqueda]] muestra el desempeño de cada ensayo junto con el de la factorización.

::: figura m3-busqueda
Título: Búsqueda de hiperparámetros (Optuna, TPE con semilla fija): NDCG@5 en validación de cada ensayo, red de dos torres y factorización por ALS
Fuente: Elaboración propia a partir de results/data/m3/hpo_ensayos.json (`familias.red` y `familias.mf_als`); datos generados de [@mehra2024].
![Dos paneles con el NDCG@5 de validación de cada uno de los 20 ensayos de la red y de la factorización, la mejor marca acumulada y el mejor ensayo señalado (ensayo 18 de la red, ensayo 19 de la factorización)](figures/m3/busqueda_m3.png)
:::

::: tabla m3-hpo-red
Título: Espacio de búsqueda de la red de dos torres, mejor configuración (ensayo 18) y hiperparámetros fijos
Fuente: `results/data/m3/hpo_ensayos.json`, `familias.red` (`espacio`, `mejor`, `n_degenerados`, `semilla_sampler`, `ensayos[*].valor`, `tiempo_total_s`); `configs/m3/hpo.yaml`, `red.busqueda.espacio`; `configs/m3/base.yaml` (bloques `modelo`, `perdida`, `entrenamiento` y `regularizacion`, para los fijos). Los rangos son elección del equipo (decidida por el autor del módulo), salvo $d$ (D18) y la pérdida (D16). Negativos por época (2 132): `results/data/m3/summary.json`, `modelos.red.diagnosticos.negativos_por_epoca`. El valor del objetivo es el NDCG@5 medio en validación de una sola semilla (la 0) con 326 usuarios, a cuatro cifras significativas; entre los 20 ensayos va de 0 (ensayos 5 y 8) a 0,006726.

| Hiperparámetro | Tipo | Rango o valores | Escala | Mejor valor (ensayo 18) |
|---|---|---|---|---:|
| Dimensión $d$ (`modelo.dim_embedding`) | categórico | 4, 8, 16, 32 | no aplica | 32 |
| Tasa de aprendizaje (`entrenamiento.lr`) | real | 0,0001 a 0,01 | logarítmica | 0,0007434 |
| *Weight decay* (`regularizacion.weight_decay`) | real | 0,000001 a 0,01 | logarítmica | 0,0003593 |
| *Dropout* de las capas ocultas (`regularizacion.dropout`) | real | 0 a 0,5 | lineal | 0,2512 |
| Capas ocultas de usuario (`modelo.capas_usuario`) | categórico | 0, 1, 2 | no aplica | 1 |
| Unidades de usuario (`modelo.unidades_usuario`) | categórico | 16, 32, 64 | no aplica | 64 |
| Capas ocultas de destino (`modelo.capas_destino`) | categórico | 0, 1, 2 | no aplica | 1 |
| Unidades de destino (`modelo.unidades_destino`) | categórico | 16, 32, 64 | no aplica | 16 |
| Negativos por positivo $m$ (`modelo.negativos_por_positivo`) | categórico | 1, 2, 4, 8 | no aplica | 2 |
| Pérdida (`perdida.tipo`) | categórico | BCE, BPR | no aplica | BCE |
| *Embedding* de id de destino (`modelo.usar_id_destino`) | categórico | sí, no | no aplica | sí |
| *Embedding* de id de usuario (`modelo.usar_id_usuario`) | categórico | sí, no | no aplica | sí |
| *Dropout* de id $p$ (`modelo.dropout_id`) | no se busca | fijo | no aplica | 0,2 |
| Demografía en la torre de usuario (`modelo.usar_demografia`) | no se busca | fijo | no aplica | no |
| Épocas máximas (`entrenamiento.max_epocas`) | no se busca | fijo | no aplica | 100 |
| Paciencia (`entrenamiento.paciencia`) | no se busca | fijo | no aplica | 10 |
| Tamaño del minilote (`entrenamiento.tam_lote`) | no se busca | fijo | no aplica | 256 |
| **NDCG@5 en validación** | | | | **0,006726** |
:::

**Entrenamiento y parada temprana.** Se optimiza con Adam, con *weight decay* $\lambda$ (L2 acoplado al gradiente) y *dropout* en
las capas ocultas; la fundamentación de estas piezas es común a los tres módulos y no se desarrolla aquí. La parada temprana
mira el NDCG@5 de validación con **paciencia de 10 épocas** (`entrenamiento.paciencia`), se queda con los pesos de la mejor época
y detiene el entrenamiento 10 épocas después. La [[fig:m3-red-curvas]] muestra una corrida (la semilla 0).

::: figura m3-red-curvas
Título: Curvas de aprendizaje de la red (semilla 0): pérdida BCE de entrenamiento y de validación por época, y NDCG@5 de validación con la mejor época y la parada temprana
Fuente: Elaboración propia a partir de results/data/m3/curvas/red.json; datos generados de [@mehra2024].
![Dos paneles: la pérdida de entrenamiento baja de 0,6421 a 0,6190 mientras la de validación sube de 0,6384 a 0,6420; el NDCG@5 de validación sube hasta la época 10 y luego baja, y la parada ocurre en la época 20](figures/m3/red_curvas.png)
:::

En esa corrida, la pérdida BCE de **entrenamiento** baja de 0,6421 (época 1) a 0,6190 (época 20), mientras la de **validación**
no baja: pasa de 0,6384 (época 1) a un mínimo de 0,6381 (época 3) y sube a 0,6420 (época 20). El NDCG@5 de validación sube hasta
0,006726 en la **época 10** (la mejor, 4 aciertos de 326 usuarios, como en el ensayo 18) y después cae; con paciencia de 10, la
**parada** ocurre en la época 20. La curva de NDCG@5 se mueve en saltos de uno o dos aciertos, así que es ruidosa. Entre las 30
semillas, la mejor época tiene media 7,4 y desviación 8,5 (mínimo 1, máximo 41) y la época de parada, media 17,4 (mínimo 11,
máximo 51; [[tab:m3-red-diagnosticos]]): en las 30 semillas la parada temprana detiene el entrenamiento antes de las 100 épocas
máximas.

**Resultados en prueba frente a las referencias.**

La [[tab:m3-resultados-red]] reúne, para los cuatro modelos, la media y la desviación entre las 30 semillas de NDCG@5, NDCG@10,
Recall@5, Recall@10 y cobertura@10, su número de parámetros, las configuraciones de la búsqueda y el tiempo total, junto con el
esperado del aleatorio. La [[fig:m3-cajas]] muestra la variabilidad de NDCG@5 y Recall@10 entre las 30 semillas, y la [[tab:m3-mejor-peor]] da el mejor y el peor valor de cada métrica entre las 30 semillas para los cuatro modelos.

::: tabla m3-resultados-red
Título: Resultados en prueba de la red de dos torres y los tres modelos de referencia (media ± desviación entre 30 semillas), con su presupuesto y el esperado analítico del aleatorio
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>.metricas` (`ndcg@5`, `ndcg@10`, `recall@5`, `recall@10`, `cobertura@10`; `media` y `desviacion`, ddof = 1, n = 30), `modelos.<modelo>.n_parametros`, `n_configuraciones_busqueda` y `tiempo_total_s` (búsqueda y 30 corridas finales, una sola ejecución en CPU), y `linea_base_aleatoria_analitica.global`. 606 usuarios de prueba. Cuatro decimales; los tiempos, a dos decimales. Recall@K es igual al acierto@K. El mejor y el peor valor entre las 30 semillas de estas métricas están en la [[tab:m3-mejor-peor]].

| Modelo | NDCG@5 | NDCG@10 | Recall@5 | Recall@10 | Cobertura@10 | Parámetros | Configuraciones de la búsqueda | Tiempo total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularidad | 0,0016 ± 0,0002 | 0,0028 ± 0,0007 | 0,0033 ± 0,0000 | 0,0069 ± 0,0020 | 0,0250 ± 0,0000 | 1 000 | 1 | 4,70 |
| Factorización por ALS | 0,0024 ± 0,0015 | 0,0043 ± 0,0017 | 0,0044 ± 0,0025 | 0,0105 ± 0,0043 | 0,1006 ± 0,0043 | 7 432 | 20 | 29,06 |
| Aleatorio | 0,0029 ± 0,0022 | 0,0044 ± 0,0022 | 0,0048 ± 0,0034 | 0,0096 ± 0,0040 | 0,9974 ± 0,0018 | 0 | 1 | 4,53 |
| **Red de dos torres** | 0,0026 ± 0,0010 | 0,0042 ± 0,0014 | 0,0045 ± 0,0017 | 0,0098 ± 0,0034 | 0,0284 ± 0,0108 | 52 192 | 20 | 100,08 |
| Esperado del aleatorio | 0,0030 | 0,0046 | 0,0050 | 0,0100 | 0,9977 | no aplica | no aplica | no aplica |
:::

::: figura m3-cajas
Título: Comparación de los cuatro modelos en prueba: NDCG@5 y Recall@10 en las 30 semillas
Fuente: Elaboración propia a partir de results/data/m3/semillas/<modelo>_seed<n>.json (30 archivos por modelo) y results/data/m3/summary.json (`linea_base_aleatoria_analitica.global`); datos generados de [@mehra2024].
![Diagramas de caja con un punto por semilla para la popularidad, la factorización, el aleatorio y la red, en NDCG@5 y en Recall@10, con una línea punteada en el esperado del azar](figures/m3/cajas_m3.png)
:::

::: tabla m3-mejor-peor
Título: Mejor y peor valor entre las 30 semillas de cada métrica en prueba (mejor / peor), para los cuatro modelos
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>.metricas.<métrica>` (`precision@K`, `recall@K`, `ndcg@K`, `cobertura@K` con K = 1, 3, 5, 10 y `acierto_por_lugar@K` con K = 1, 3; campos `mejor` y `peor`, con `n` = 30). «Mejor» es el mayor y «peor» el menor valor entre las 30 semillas de la métrica. 606 usuarios de prueba. Recall@K es igual al acierto@K y Precision@K es el acierto dividido por K. Cuatro decimales. Las medias y las desviaciones de las mismas métricas están en la [[tab:m3-resultados-k]] y la [[tab:m3-resultados-red]].

| Métrica | K | Popularidad | Factorización por ALS | Aleatorio | Red de dos torres |
|---|---:|---:|---:|---:|---:|
| Precision | 1 | 0,0000 / 0,0000 | 0,0033 / 0,0000 | 0,0050 / 0,0000 | 0,0017 / 0,0000 |
| Precision | 3 | 0,0011 / 0,0000 | 0,0028 / 0,0000 | 0,0028 / 0,0000 | 0,0017 / 0,0000 |
| Precision | 5 | 0,0007 / 0,0007 | 0,0023 / 0,0003 | 0,0023 / 0,0000 | 0,0017 / 0,0003 |
| Precision | 10 | 0,0010 / 0,0003 | 0,0020 / 0,0005 | 0,0021 / 0,0002 | 0,0017 / 0,0005 |
| Recall (= acierto) | 1 | 0,0000 / 0,0000 | 0,0033 / 0,0000 | 0,0050 / 0,0000 | 0,0017 / 0,0000 |
| Recall (= acierto) | 3 | 0,0033 / 0,0000 | 0,0083 / 0,0000 | 0,0083 / 0,0000 | 0,0050 / 0,0000 |
| Recall (= acierto) | 5 | 0,0033 / 0,0033 | 0,0116 / 0,0017 | 0,0116 / 0,0000 | 0,0083 / 0,0017 |
| Recall (= acierto) | 10 | 0,0099 / 0,0033 | 0,0198 / 0,0050 | 0,0215 / 0,0017 | 0,0165 / 0,0050 |
| NDCG | 1 | 0,0000 / 0,0000 | 0,0033 / 0,0000 | 0,0050 / 0,0000 | 0,0017 / 0,0000 |
| NDCG | 3 | 0,0021 / 0,0000 | 0,0050 / 0,0000 | 0,0068 / 0,0000 | 0,0035 / 0,0000 |
| NDCG | 5 | 0,0021 / 0,0013 | 0,0064 / 0,0006 | 0,0082 / 0,0000 | 0,0045 / 0,0008 |
| NDCG | 10 | 0,0039 / 0,0013 | 0,0081 / 0,0018 | 0,0092 / 0,0012 | 0,0074 / 0,0021 |
| Cobertura | 1 | 0,0050 / 0,0020 | 0,0290 / 0,0210 | 0,4730 / 0,4350 | 0,0080 / 0,0020 |
| Cobertura | 3 | 0,0050 / 0,0050 | 0,0540 / 0,0440 | 0,8630 / 0,8250 | 0,0200 / 0,0050 |
| Cobertura | 5 | 0,0200 / 0,0150 | 0,0730 / 0,0590 | 0,9640 / 0,9410 | 0,0270 / 0,0070 |
| Cobertura | 10 | 0,0250 / 0,0250 | 0,1100 / 0,0890 | 1,0000 / 0,9930 | 0,0510 / 0,0140 |
| Acierto por lugar | 1 | 0,2030 / 0,2013 | 0,2426 / 0,1733 | 0,2376 / 0,1716 | 0,2195 / 0,1749 |
| Acierto por lugar | 3 | 0,4917 / 0,4472 | 0,5776 / 0,4604 | 0,5363 / 0,4373 | 0,3432 / 0,1749 |
:::

**Lectura frente al error muestral.** Las desviaciones de la tabla recogen solo lo que cambia con la semilla, con la prueba fija; no
recogen que los 606 usuarios de prueba son una muestra. Para Recall@10 de la red ($\hat p = 0{,}0098$, unos 5,9 aciertos sobre
606) el error estándar $\sqrt{\hat p(1-\hat p)/606}$ es 0,0040, del mismo orden que la propia media. En Recall@10 la red queda
0,0029 por encima de la popularidad (error estándar de la diferencia, 0,0052), 0,0007 por debajo de la factorización (0,0058) y
0,0002 por encima del aleatorio (0,0056), y 0,0002 por debajo del esperado del azar (0,0100). En Recall@5 (error estándar de la
red, 0,0027) queda 0,0012 por encima de la popularidad, 0,0001 por encima de la factorización, 0,0004 por debajo del aleatorio y
0,0006 por debajo del esperado (0,0050), con errores estándar de las diferencias de 0,0036 a 0,0039 (todos son cálculos propios con las medias entre semillas; el de una diferencia supone independencia entre los modelos, aunque se evalúan sobre los mismos usuarios). **Ninguna diferencia de
Recall@5 o Recall@10 de la red con las referencias o con el esperado supera su error estándar**; la mayor, frente a la
popularidad en Recall@10, es de 0,55 errores estándar. La desviación entre semillas de la red es menor que la del aleatorio y la de
la factorización en NDCG@5 (0,0010 frente a 0,0022 y 0,0015), pero lo que limita lo que se puede decir es el error muestral de los
606 usuarios, no esa desviación. La pregunta «¿qué aportó la red?» se responde en «Discusión y aprendizajes de M3».

La red es el modelo más costoso: 52 192 parámetros frente a 7 432 de la factorización y 100,08 s en total (38,47 s de búsqueda y
61,62 s de las 30 corridas finales), unas 3,4 veces los 29,06 s de la factorización. Su cobertura@10 es 0,0284, parecida a la de
la popularidad (0,0250) y muy lejos de la del aleatorio (0,9974): entre todas sus listas aparece una fracción pequeña del catálogo.

**Destinos fríos.** Como la popularidad y la factorización, la red **no acierta ningún objetivo frío** y **no mete ningún destino frío
en sus listas** (el acierto con objetivo frío y los destinos fríos por lista valen 0,000 con $K = 1, 3, 5, 10$, en las 30 semillas), aunque a los destinos fríos les da puntaje por su tipo: con la red guardada (semilla 0) superan a muchos destinos con entrenamiento, pero
nunca a los primeros de cada usuario (ninguno entra al top-10 en las 30 semillas). Entre los 401 usuarios cuyo objetivo no es frío, su acierto con $K = 10$ es 0,0148 ± 0,0052 (frente
a 0,0159 de la factorización, 0,0105 de la popularidad y 0,0101 del aleatorio; [[tab:m3-frios-modelos]]). <!-- fuente: summary.json, destinos_frios.por_modelo.red -->

**Acierto por lugar.** Con $K = 1$ la red acierta el lugar en 0,1982 ± 0,0133 (línea base del azar, 0,2000) y con $K = 3$ en
**0,2308 ± 0,0457**, frente a una línea base del azar de 0,4883, que alcanzan el aleatorio (0,4876) y la factorización (0,5063).
Con $K = 3$ la red queda 0,2575 por debajo de la línea base, unos 12,7 errores estándar (0,0203), a diferencia de las demás
comparaciones de esta subsección. Esto es coherente con que las 3 recomendaciones de la red suelan ser de un mismo lugar, que se mide en «Evaluación y preguntas de negocio» (top-3 con 1,16 lugares distintos en promedio).

**Diagnósticos de la red.** Ninguna de las 30 semillas es degenerada (el diagnóstico de degeneración es falso en todas). Se reportan
además cuatro medidas de cuánto cambia el orden de los destinos entre usuarios. **Se calculan sobre los 326 usuarios de
validación**, no sobre los de prueba. Con $S$ la matriz de puntajes de esos usuarios sobre los destinos del catálogo,
$\bar{s}_{u\cdot}$ y $\bar{s}_{\cdot i}$ sus medias por fila y por columna y $\bar{s}$ la media global, se define la interacción
doblemente centrada $E_{ui} = s_{ui} - \bar{s}_{u\cdot} - \bar{s}_{\cdot i} + \bar{s}$, que es la parte del puntaje que cambia el
orden entre usuarios (el desplazamiento de cada usuario y el nivel de cada destino, incluido $b_i$, no lo cambian). La
**personalización** es el promedio sobre destinos de la desviación estándar entre usuarios de $E_{ui}$ (ddof = 0) y la **fracción
de varianza de interacción** es $\lVert E \rVert^2 / \lVert S - \bar{s} \rVert^2$. Las otras dos son el número de **listas top-10
distintas** (entre los 326 usuarios) y la **fracción de usuarios que comparten el top-1 más frecuente**. Todas están en la
[[tab:m3-red-diagnosticos]].

::: tabla m3-red-diagnosticos
Título: Diagnósticos de la red entre las 30 semillas: entrenamiento y personalización del ranking (sobre los 326 usuarios de validación)
Fuente: `results/data/m3/summary.json`, `modelos.red.diagnosticos` (`mejor_epoca`, `epoca_parada`, `ndcg5_validacion_mejor`, `personalizacion`, `fraccion_varianza_interaccion`, `listas_top10_distintas`, `fraccion_mismo_top1` y `degenerado`; `media`, `desviacion` (ddof = 1), `minimo`, `maximo` y `n` = 30; `usuarios_diagnostico` = validacion). Definiciones en `src/m3_recomendacion/red.py` (`medidas_personalizacion`). Las semillas 8, 10, 13 y 16 (fracción 1,0000; 6, 3, 6 y 4 listas top-10 distintas) salen de `results/data/m3/semillas/red_seed<n>.json` (`diagnosticos.fraccion_mismo_top1` y `listas_top10_distintas`). Cuatro decimales, salvo las épocas y las listas (un decimal en la media y la desviación).

| Diagnóstico | Media ± desviación | Mínimo | Máximo |
|---|---:|---:|---:|
| Mejor época | 7,4 ± 8,5 | 1 | 41 |
| Época de parada | 17,4 ± 8,5 | 11 | 51 |
| NDCG@5 de validación en la mejor época | 0,0058 ± 0,0022 | 0,0000 | 0,0096 |
| Personalización | 0,0421 ± 0,0251 | 0,0126 | 0,1547 |
| Fracción de varianza de interacción | 0,2034 ± 0,1979 | 0,0098 | 0,6857 |
| Listas top-10 distintas (de 326 usuarios) | 52,6 ± 59,6 | 3 | 174 |
| Fracción con el mismo top-1 | 0,5562 ± 0,2389 | 0,3344 | 1,0000 |
:::

La [[tab:m3-red-diagnosticos]] muestra que el orden entre usuarios cambia poco y de forma muy desigual entre semillas: en promedio
solo el 20,3 % de la varianza de los puntajes es interacción usuario × destino (de 1,0 % a 68,6 % según la semilla), una fracción de
0,5562 de los usuarios comparte el top-1 más frecuente (de 0,3344 a 1,0000) y los 326 usuarios reciben en promedio 52,6 listas
top-10 distintas, con semillas de 3 a 174. **En 4 de las 30 semillas (8, 10, 13 y 16) todos los usuarios de validación reciben el
mismo top-1** (fracción 1,0000; en esas semillas hay entre 3 y 6 listas top-10 distintas). Esas semillas no están marcadas como degeneradas porque la guarda
de degeneración (puntajes no finitos, puntajes constantes por usuario o producto de normas bajo la tolerancia) no se cumple.

La respuesta a si la red aporta algo frente a las referencias está en «Discusión y aprendizajes de M3»; las hipótesis H-M3-7 a H-M3-9 se cierran en «Evaluación y preguntas de negocio». Todo lo anterior vale para estos datos generados, no para turistas reales.

### Evaluación y preguntas de negocio

Esta subsección evalúa los cuatro modelos en función de $K$, mide qué tan concentradas y variadas son sus recomendaciones, mira el acierto por lugar, muestra cinco usuarios concretos, proyecta los *embeddings* de los destinos, responde las tres preguntas de negocio del enunciado y cierra H-M3-7, H-M3-8 y H-M3-9. Todo usa la partición única, los mismos candidatos y las 30 semillas; la pregunta de usuarios nuevos reajusta los modelos con un entrenamiento reducido y las demás leen lo ya guardado. Los datos son generados: lo que sigue describe cómo se comportan los métodos sobre este conjunto, no cómo se comportarían turistas reales. Las cinco piezas de negocio son baratas de calcular: la simulación de usuarios nuevos fue la más lenta (30 repeticiones con reajuste de los modelos; menos de un minuto en CPU) y cada una de las otras tardó pocos segundos (menos de 4 s). <!-- fuente: tiempo_s de usuarios_nuevos.json, concentracion.json, campana.json, usuarios_ejemplo.json e hipotesis_modelado.json; tiempos de una sola ejecución -->

**Métricas en función de K.**

La [[fig:m3-metricas-k]] muestra Precision@$K$, Recall@$K$ y NDCG@$K$ de los cuatro modelos con $K \in \{1, 3, 5, 10\}$ y el esperado analítico del azar. Las cifras de popularidad, factorización y aleatorio están en la [[tab:m3-resultados-k]] y las de la red con $K = 5$ y $K = 10$, en la [[tab:m3-resultados-red]].

::: figura m3-metricas-k
Título: Precision, Recall y NDCG en función de K en prueba para los cuatro modelos (media ± desviación entre 30 semillas) y esperado analítico del azar
Fuente: Elaboración propia a partir de results/data/m3/metricas_por_k.json (las mismas cifras de results/data/m3/summary.json, `modelos.<modelo>.metricas` y `linea_base_aleatoria_analitica.global`); datos generados de [@mehra2024].
![Tres paneles con Precision, Recall y NDCG en prueba para K igual a 1, 3, 5 y 10, con una curva por modelo (popularidad, factorización, aleatorio y red), barras de una desviación entre semillas y una línea discontinua con el esperado del azar](figures/m3/metricas_k_m3.png)
:::

Con un único destino relevante por usuario, Recall@$K$ coincide con el acierto@$K$ y Precision@$K$ es ese acierto dividido por $K$, así que los tres paneles son la misma información vista de tres formas. Las curvas de los cuatro modelos suben con $K$ igual que la del azar: su Recall@$K$ esperado pasa de 0,0010 con $K = 1$ a 0,0100 con $K = 10$, y su NDCG@$K$ de 0,0010 a 0,0046. Para la factorización, la red y el aleatorio el esperado del azar cae dentro de una desviación entre semillas en los cuatro $K$ y en las tres métricas (con $K = 10$, Recall 0,0105, 0,0098 y 0,0096; NDCG 0,0043, 0,0042 y 0,0044). La popularidad es la única que queda por debajo del esperado **por más de una desviación entre semillas**, en los cuatro $K$ y las tres métricas (Recall@10 de 0,0069 frente a 0,0100), con una desviación entre semillas muy pequeña porque solo refleja el desempate de empates. La red y el aleatorio también quedan por debajo del esperado en la media (en las 12 combinaciones de métrica y $K$), pero dentro de una desviación, y la factorización en 10 de las 12. Con la popularidad, esa diferencia equivale a menos de dos aciertos sobre 606 usuarios, como se vio en «Modelos de referencia», donde también se explicó que la desviación entre semillas no es la incertidumbre de la prueba. Ningún modelo se despega del azar con ningún $K$ (lectura nuestra de la comparación de las medias con el esperado, no una prueba; resume el error muestral discutido en «Modelos de referencia» y «Red neuronal de dos torres»).

**Concentración y cobertura de las recomendaciones.**

La concentración y la cobertura se definen en «Métricas de evaluación»: la cobertura es la fracción del catálogo que aparece en alguna lista, y el Gini y el HHI se calculan sobre las exposiciones de los 1 000 destinos. A esas medidas se agrega aquí la **cuota del $x$ % más popular**: la fracción de las exposiciones que va al $x$ % de destinos con más interacciones en entrenamiento, con $x \in \{1, 5, 10\}$ (10, 50 y 100 destinos). La [[fig:m3-concentracion-cobertura]] muestra la cobertura por $K$ y dónde caen las exposiciones del top-5 según cuántas interacciones de entrenamiento tiene cada destino, y la [[tab:m3-concentracion-modelos]] da las cifras con $K = 5$ (el valor por defecto) y $K = 1$. Complementa la [[tab:m3-exposiciones]], que no incluye la red ni las cuotas.

::: figura m3-concentracion-cobertura
Título: Cobertura@K de los cuatro modelos y cuota de las exposiciones del top-5 según las interacciones de entrenamiento de cada destino
Fuente: Elaboración propia a partir de results/data/m3/negocio/concentracion.json (`por_modelo.<modelo>.k.<K>.cobertura` y `cuota_por_grupo_popularidad`; `grupos_popularidad`); 606 usuarios de prueba y 30 semillas; datos generados de [@mehra2024].
![Panel (a): barras de la cobertura del catálogo por K y modelo; panel (b): cuota de las exposiciones del top-5 por grupo de popularidad de entrenamiento (0, 1, 2, 3, 4 y 5 o más interacciones) frente a la fracción del catálogo en cada grupo](figures/m3/concentracion_m3.png)
:::

::: tabla m3-concentracion-modelos
Título: Cobertura, concentración (Gini y HHI) y cuota de las exposiciones que va al 1 %, 5 % y 10 % de destinos más populares en entrenamiento, por modelo (media ± desviación entre 30 semillas)
Fuente: `results/data/m3/negocio/concentracion.json`, `por_modelo.<modelo>.k.<K>` (`cobertura`, `gini`, `hhi` y `cuota_top.<fracción>`; `media` y `desviacion`, ddof = 1, n = 30), con 606 usuarios de prueba. Máximos alcanzables (aritmética de «Métricas de evaluación», no están en el archivo): con $K = 5$, Gini ≤ 0,995 y HHI ≤ 0,200; con $K = 1$, Gini ≤ 0,999 y HHI ≤ 1. Pertenencia fraccional en los cortes empatados (`cortes`): el 1 % de los 1 000 destinos son 10, de los cuales 5 tienen 5 o más interacciones y los otros 5 se reparten entre los 20 que tienen exactamente 4 (cada uno entra con peso 5/20); el 5 % son 50 (25 destinos de 3 interacciones de 77 empatados) y el 10 % son 100 (75 de esos 77). Es el esperado con desempate al azar. Cuatro decimales.

| Modelo | K | Cobertura | Gini | HHI | Cuota del 1 % | Cuota del 5 % | Cuota del 10 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Popularidad | 5 | 0,0183 ± 0,0015 | 0,9949 ± 0,0000 | 0,1972 ± 0,0000 | 0,9948 ± 0,0000 | 1,0000 ± 0,0000 | 1,0000 ± 0,0000 |
| Factorización por ALS | 5 | 0,0677 ± 0,0035 | 0,9694 ± 0,0015 | 0,0305 ± 0,0016 | 0,2917 ± 0,0185 | 0,6233 ± 0,0215 | 0,8581 ± 0,0213 |
| Red de dos torres | 5 | 0,0160 ± 0,0061 | 0,9904 ± 0,0031 | 0,1081 ± 0,0350 | 0,2034 ± 0,1178 | 0,5561 ± 0,2097 | 0,7797 ± 0,2017 |
| Aleatorio | 5 | 0,9523 ± 0,0067 | 0,3166 ± 0,0063 | 0,0013 ± 0,0000 | 0,0100 ± 0,0015 | 0,0502 ± 0,0027 | 0,1010 ± 0,0050 |
| Popularidad | 1 | 0,0037 ± 0,0006 | 0,9990 ± 0,0000 | 0,9869 ± 0,0000 | 1,0000 ± 0,0000 | 1,0000 ± 0,0000 | 1,0000 ± 0,0000 |
| Factorización por ALS | 1 | 0,0245 ± 0,0025 | 0,9893 ± 0,0013 | 0,0911 ± 0,0126 | 0,5268 ± 0,0699 | 0,8685 ± 0,0402 | 0,9891 ± 0,0129 |
| Red de dos torres | 1 | 0,0049 ± 0,0016 | 0,9977 ± 0,0009 | 0,4929 ± 0,2357 | 0,3068 ± 0,2716 | 0,7314 ± 0,2733 | 0,9222 ± 0,1875 |
| Aleatorio | 1 | 0,4561 ± 0,0084 | 0,6308 ± 0,0109 | 0,0026 ± 0,0001 | 0,0106 ± 0,0033 | 0,0503 ± 0,0065 | 0,1008 ± 0,0107 |
:::

**Popularidad.** Con $K = 5$ está en el tope alcanzable: Gini 0,9949, HHI 0,1972 (1/HHI ≈ 5,1 destinos igualmente expuestos, definición nuestra) y 99,3 % de sus exposiciones en los 5 destinos con 5 o más interacciones de entrenamiento (el 0,5 % del catálogo); con $K = 1$ el HHI es 0,9869: casi todos los usuarios reciben el mismo destino. **Factorización.** Queda en medio: con $K = 5$ el 1 % más popular recibe 29,2 % de las exposiciones y el 10 %, 85,8 %, con cobertura 0,0677. **Aleatorio.** Reparte como el catálogo (cuotas 0,0100, 0,0502 y 0,1010 para el 1, 5 y 10 %; cobertura 0,9523), que es la referencia «sin sesgo de popularidad». **Red.** Su media es **más concentrada que la de la factorización** (con $K = 5$: Gini 0,9904 frente a 0,9694, HHI 0,1081 frente a 0,0305 y cobertura 0,0160 frente a 0,0677); solo está menos sesgada hacia los destinos populares (cuota del 1 % de 0,2034 frente a 0,2917, y del 10 % de 0,7797 frente a 0,8581). Su cobertura es muy baja, del orden de la popularidad (0,0160 frente a 0,0183 con $K = 5$), pero **la media esconde una dispersión grande entre semillas**: con $K = 5$ el HHI va de 0,0583 a 0,1800 y la cuota del 1 % más popular, de 0,0002 a 0,4374; con $K = 1$ el HHI va de 0,2221 a 0,9901, es decir que en una de las semillas casi todos los usuarios reciben el mismo destino y en otra no.

Los destinos sin ninguna interacción en entrenamiento (el 34,5 % del catálogo) no reciben **ninguna** exposición con la popularidad, la factorización ni la red (0,0 %, 0,0 % y 0,0 % con $K = 5$), frente a 34,5 % del aleatorio, y los de una sola interacción (el 37,7 % del catálogo) reciben 0,0 %, 0,2 % y 3,8 % ([[fig:m3-concentracion-cobertura]], panel b). Una concentración alta significa que a casi todos los usuarios se les muestran los mismos pocos destinos y que el resto del catálogo no existe para ellos; que la de la factorización y la red sea menor que la de la popularidad pero mucho mayor que la del aleatorio no significa que acierten más, como se vio en «Modelos de referencia» y en «Red neuronal de dos torres».

**Acierto por lugar.**

El acierto por lugar ($K \in \{1, 3\}$, D12) se lee siempre junto a su línea base del azar, que vale 0,2000 con $K = 1$ y 0,4883 con $K = 3$ (con 5 lugares, acertar uno por casualidad es fácil). La [[tab:m3-lugar-modelos]] da el acierto por lugar de los cuatro modelos y cuántos lugares distintos cubre en promedio el top-3 de cada uno.

::: tabla m3-lugar-modelos
Título: Acierto por lugar en prueba con K = 1 y K = 3 y lugares distintos en el top-3, por modelo (media ± desviación entre 30 semillas), frente a la línea base del azar
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>.metricas.acierto_por_lugar@K` (`media` y `desviacion`, ddof = 1, n = 30) y `linea_base_aleatoria_analitica.global` (línea base del azar: esperado analítico del aleatorio); `results/data/m3/negocio/concentracion.json`, `lugares_distintos_top3` (promedio, entre los usuarios de prueba, de los lugares distintos entre los 3 destinos de su lista). El esperado bajo independencia sale de `acierto_por_lugar_k3_esperado_total_independencia.<modelo>` (`esperado` y `diferencia` = observado − esperado; 18 180 pares semilla–usuario): lo que acertaría la lista de ese modelo si el lugar del destino de prueba fuera independiente de los lugares de la lista (cuota de prueba de los lugares cubiertos por el top-3). 606 usuarios de prueba. Cuatro decimales; tres para los lugares distintos. Cálculo propio: 15 452 / 18 180 = 85,0 % de los pares (semilla, usuario) con un solo lugar en el top-3 de la red, con 15 452 + 2 547 + 181 = 18 180 (tabla siguiente).

| Modelo | Acierto por lugar, K = 1 | Acierto por lugar, K = 3 | Esperado bajo independencia, K = 3 (observado − esperado) | Lugares distintos en el top-3 (de 3) |
|---|---:|---:|---:|---:|
| Popularidad | 0,2017 ± 0,0007 | 0,4756 ± 0,0093 | 0,4770 (−0,0014) | 2,331 ± 0,017 |
| Factorización por ALS | 0,2045 ± 0,0166 | 0,5063 ± 0,0241 | 0,5038 (0,0025) | 2,526 ± 0,075 |
| Red de dos torres | 0,1982 ± 0,0133 | 0,2308 ± 0,0457 | 0,2313 (−0,0005) | 1,160 ± 0,228 |
| Aleatorio | 0,1999 ± 0,0179 | 0,4876 ± 0,0219 | 0,4880 (−0,0003) | 2,440 ± 0,024 |
| Línea base del azar | 0,2000 | 0,4883 | no aplica | no aplica |
:::

Con $K = 1$ los cuatro modelos aciertan el lugar tanto como el azar (de 0,1982 a 0,2045 frente a 0,2000). Con $K = 3$ la **red queda por debajo del azar: 0,2308 frente a 0,4883**, una diferencia de −0,2575 (IC 95 % de −0,267 a −0,248, bootstrap de usuarios sobre el promedio de las 30 semillas, que no recoge la variación de reentrenar). Su top-3 cubre en promedio 1,16 lugares distintos, frente a 2,44 del aleatorio (2,33 de la popularidad y 2,53 de la factorización): en 85,0 % de los pares (semilla, usuario) sus tres destinos son de un solo lugar (15 452 de 18 180). La [[tab:m3-lugar-distintos]] separa el acierto por lugar con $K = 3$ según cuántos lugares distintos tiene la lista.

::: tabla m3-lugar-distintos
Título: Acierto por lugar con K = 3 según el número de lugares distintos del top-3, por modelo (pares semilla–usuario)
Fuente: `results/data/m3/negocio/concentracion.json`, `acierto_por_lugar_k3_segun_lugares_distintos.<modelo>.<1, 2 o 3>` (`acierto_por_lugar` y `n`; `n` cuenta pares (semilla, usuario): 30 × 606 = 18 180 por modelo). El esperado bajo independencia de cada celda (`esperado_condicional_independencia`) es la cuota de prueba de los lugares cubiertos por el top-3, promediada sobre los pares de la celda. La línea base del azar de cada celda (`linea_base_azar`, esperado analítico con los candidatos de los mismos pares) vale entre 0,4883 y 0,4884 en todas. Cuatro decimales.

| Modelo | 1 lugar distinto | 2 lugares distintos | 3 lugares distintos |
|---|---:|---:|---:|
| Popularidad | sin casos (n = 0) | 0,4115 (esperado 0,4118; n = 12 168) | 0,6055 (esperado 0,6089; n = 6 012) |
| Factorización por ALS | 0,1961 (esperado 0,2007; n = 153) | 0,4032 (esperado 0,3989; n = 8 314) | 0,5995 (esperado 0,5985; n = 9 713) |
| Red de dos torres | 0,1971 (esperado 0,1995; n = 15 452) | 0,4083 (esperado 0,3986; n = 2 547) | 0,6077 (esperado 0,6007; n = 181) |
| Aleatorio | 0,2175 (esperado 0,1998; n = 708) | 0,4028 (esperado 0,3999; n = 8 759) | 0,5949 (esperado 0,5999; n = 8 713) |
:::

Dentro de cada columna los cuatro modelos aciertan casi lo mismo: con 2 lugares distintos entre 0,4028 y 0,4115, y con 3 entre 0,5949 y 0,6077. Lo que cambia el promedio es **en cuántos lugares reparte la lista, no qué lugares elige**. La comparación con el esperado bajo independencia lo confirma: si el lugar del destino de prueba fuera independiente de los lugares de la lista, la red acertaría 0,2313 con $K = 3$ y acierta 0,2308 (diferencia −0,0005); para la popularidad, la factorización y el aleatorio las diferencias son −0,0014, 0,0025 y −0,0003. **La caída de la red por debajo del azar se explica entera por su concentración en un lugar, sin que haya habilidad (ni desventaja) por lugar**: cuando reparte en más lugares acierta lo que acertaría el azar con esos lugares (lectura nuestra, apoyada en los intervalos que siguen). Lo respalda el IC 95 % (bootstrap de usuarios) de observado − esperado: red −0,0005 [−0,0098; +0,0093], factorización +0,0025 [−0,0099; +0,0150], aleatorio −0,0003 [−0,0074; +0,0068] y popularidad −0,0014 [−0,0354; +0,0308]: la resolución es de unos ±0,01 (±0,035 en la popularidad). Por qué la red repite el lugar es una **hipótesis** y no una medida: la torre de destino solo recibe el tipo, que es función del lugar, y los 200 destinos de un lugar se diferencian solo por su *embedding* de id y su sesgo (que arrancan en cero y se aprenden con pocas interacciones); sería coherente con que los mejores destinos de la red queden juntos en un lugar, pero no se midió la norma de esos *embeddings*. La factorización es el único modelo cuya diferencia con la línea base tiene un IC que excluye el 0 con $K = 3$ (+0,018, IC 95 % de 0,006 a 0,031); es una comparación informativa, sin valor de $p$ ni veredicto (la línea base es un esperado analítico y no una muestra), y con 8 comparaciones informativas (4 modelos × 2 valores de $K$) que una excluya el 0 no es inesperado. No contradice «Modelos de referencia», donde esa misma diferencia (+0,018) es de 0,9 errores estándar: son dos unidades distintas (allí, una sola semilla con el error binomial de 606 usuarios; aquí, el promedio de las 30 semillas por usuario con su *bootstrap*), y se citan las dos.

**Cinco usuarios de ejemplo.**

Para ver qué hacen los modelos con personas concretas, la [[tab:m3-ejemplos]] muestra cinco usuarios con las listas de la red de la aplicación (semilla 0, top-5 sin el historial conocido, con el mismo desempate que la aplicación) y de la mejor referencia, que es la factorización (NDCG@5 medio en prueba de 0,0024, frente a 0,0016 de la popularidad); para un usuario sin entrenamiento la factorización no tiene factor y se usa la popularidad. **Criterio de selección:** los usuarios no son una muestra al azar sino casos elegidos por roles, de forma determinista y en este orden: el de más interacciones, uno con una sola, uno de los 141 sin historial y uno de prueba cuyo destino no tiene entrenamiento; en cada paso se prefiere, entre los que cumplen el rol, el de menor id con una combinación de preferencias aún no elegida (las tres combinaciones quedan cubiertas con los tres primeros). **Con los cuatro roles no se cumple el criterio de D29 de tener cinco usuarios** (el enunciado pide al menos cinco y los roles dan cuatro). Como sobraba lugar, la regla agrega el de menor id con 2 interacciones (usuario 3), que además tiene un destino de prueba no frío; es un usuario de relleno, no un rol pedido por la decisión D29. Los empates de ambas referencias se rompen por `destino_id` ascendente (el arnés los rompe al azar), y el historial es entrenamiento y validación, nunca prueba.

::: tabla m3-ejemplos
Título: Cinco usuarios de ejemplo: historial conocido, destino de prueba, top-5 de la red y de la mejor referencia, y acierto del destino y del lugar
Fuente: `results/data/m3/negocio/usuarios_ejemplo.json`, `usuarios[*]` (`roles`, `preferencias`, `tipos_de_las_preferencias`, `n_interacciones_conocidas`, `n_interacciones_total`, `historial`, `destino_de_prueba`, `top5_red`, `top5_referencia` y `acierto`); `k` = 5. Entre paréntesis, los `destino_id`. En el catálogo cada lugar tiene un solo tipo: Taj Mahal = Historical, Jaipur City = City, Kerala Backwaters = Nature, Leh Ladakh = Adventure y Goa Beaches = Beach. Acierto = «destino / lugar» de la red y de la referencia; «no aplica» = el usuario no tiene destino de prueba.

| Usuario y rol | Preferencias | Interacciones conocidas (total) | Historial | Destino de prueba | Top-5 de la red | Top-5 de la referencia | Acierto de la red; de la referencia (destino / lugar) |
|---|---|---:|---|---|---|---|---|
| 20 (más interacciones) | Adventure, Nature | 6 (7) | Jaipur City; Taj Mahal ×2; Kerala Backwaters ×3 | Taj Mahal (491) | Taj Mahal ×4 (926, 676, 966, 346); Leh Ladakh (850) | factorización: Leh Ladakh ×3 (180, 20, 390); Kerala Backwaters (969); Taj Mahal (586) | no / sí; no / sí |
| 6 (una sola interacción) | City, Historical | 1 (1) | Jaipur City | no tiene | Goa Beaches ×2 (587, 287); Kerala Backwaters ×3 (189, 399, 969) | factorización: Jaipur City ×2 (348, 103); Taj Mahal (676); Leh Ladakh (390); Kerala Backwaters (404) | no aplica |
| 19 (sin historial) | Beaches, Historical | 0 (0) | vacío | no tiene | Taj Mahal ×5 (346, 676, 511, 886, 926) | popularidad: Jaipur City ×2 (348, 273); Kerala Backwaters ×2 (24, 969); Taj Mahal (886) | no aplica |
| 1 (destino de prueba frío) | Beaches, Historical | 1 (2) | Taj Mahal | Goa Beaches (467), sin train | Taj Mahal ×5 (346, 676, 511, 886, 926) | factorización: Taj Mahal ×2 (311, 831); Kerala Backwaters ×2 (429, 434); Leh Ladakh (180) | no / no; no / no |
| 3 (2 interacciones, prueba no fría) | City, Historical | 1 (2) | Kerala Backwaters | Taj Mahal (421) | Kerala Backwaters ×5 (189, 399, 969, 24, 374) | factorización: Jaipur City ×2 (878, 208); Goa Beaches ×2 (507, 537); Leh Ladakh (20) | no / no; no / no |
:::

Para cada usuario se miden dos hechos sobre el top-5 de la red y de la referencia: la fracción de destinos cuyo tipo es uno de los que el usuario declaró (el catálogo tiene 40 % de cada par de tipos) y cuántos lugares distintos cubre la lista. Con cinco destinos por lista y cinco usuarios, **nada de lo que sigue permite comparar modelos**: son ilustraciones de lo que ya se midió en agregado (reparto casi uniforme al azar de las interacciones; poco efecto de las preferencias, H-M3-1; ningún destino frío en las listas de la red ni de la factorización).

- **Usuario 20 (el de más interacciones; 6 conocidas de 7).** Declara Adventure y Nature. Solo 20 % del top-5 de la red es de esos tipos (cuatro destinos son Taj Mahal, de tipo Historical) y 4 de 5 son de lugares que ya visitó; la referencia llega a 80 %, pero con cinco destinos eso no se distingue del 40 % del catálogo. Ninguna lista contiene su destino de prueba (Taj Mahal, id 491), y las dos contienen otro Taj Mahal, así que el lugar se acierta en ambas.
- **Usuario 6 (una sola interacción: Jaipur City).** Declara City e Historical. Ningún destino del top-5 de la red es de esos tipos (0 %: Goa Beaches y Kerala Backwaters) ni de un lugar ya visitado; la referencia tiene 60 % de esos tipos y 2 de 5 de lugares ya visitados. Su única interacción es de entrenamiento: no hay destino de prueba y no hay acierto que medir.
- **Usuario 19 (sin historial).** Declara Beaches e Historical. La red solo puede usar sus preferencias y entrega cinco Taj Mahal (100 % de tipo coincidente, un solo lugar, ningún Beach); la referencia es la popularidad (20 % de tipo coincidente, 3 lugares distintos). La lista de la red es **idéntica en ids y en orden** a la del usuario 1, que tiene las mismas preferencias y sí tiene historial. Sin destino de prueba.
- **Usuario 1 (destino de prueba frío).** Declara Beaches e Historical; su historial es un Taj Mahal y su destino de prueba es Goa Beaches (id 467), que no tiene ninguna interacción de entrenamiento. La red y la factorización no ponen destinos fríos en sus listas (véase la [[tab:m3-frios-modelos]]), así que no podían acertarlo: la red entrega cinco Taj Mahal (100 % de tipo coincidente, pero 5 de 5 de un lugar ya visitado) y la factorización, 40 % de tipo coincidente en 3 lugares. Ni el destino ni el lugar se aciertan.
- **Usuario 3 (2 interacciones; prueba no fría).** Declara City e Historical y su única interacción conocida es Kerala Backwaters (Nature); su destino de prueba es un Taj Mahal (Historical, id 421), de un tipo que sí declaró. La red entrega cinco Kerala Backwaters (0 % de tipo coincidente: repite el lugar de su historial) y la referencia, 40 % en 3 lugares sin repetir el historial. Ni el destino ni el lugar se aciertan.

En los tres usuarios con destino de prueba ninguna lista acierta el destino exacto y el lugar se acierta en uno de tres (el usuario 20) tanto con la red como con la referencia. Con $K = 5$ la probabilidad de azar de acertar el destino exacto es 0,0050 por usuario; para el lugar con $K = 5$ no hay línea base calculada en los resultados (solo para $K = 1$ y $K = 3$), así que el acierto por lugar de la tabla no se interpreta.

**Proyección 2D de los embeddings de destinos.**

La [[fig:m3-embeddings-2d]] proyecta a dos dimensiones los vectores $v_i$ de la torre de destino de la red de la aplicación (semilla 0; 32 dimensiones, sin el sesgo $b_i$). Son las mismas coordenadas que dibuja la aplicación: t-SNE de scikit-learn 1.9.1 con perplexity 30, inicialización PCA, tasa de aprendizaje `auto`, 1 000 iteraciones, distancia euclídea, método Barnes–Hut (ángulo 0,5) y `random_state` 2026.

::: figura m3-embeddings-2d
Título: Proyección t-SNE de los embeddings v_i de los 1 000 destinos, por lugar y según tengan o no interacciones de entrenamiento
Fuente: Elaboración propia a partir de results/data/m3/embeddings_2d.json (`destinos[*]` con `x`, `y`, `lugar` y `con_train`; `tsne`); mismas coordenadas de app/public/model/m3/destinos.json (`embedding_2d`; `embedding` y `sesgo` para comparar los vectores de los destinos sin entrenamiento); cálculo propio: un único v_i y un único sesgo por lugar entre los destinos sin entrenamiento (5 en total), conteos de 68, 77, 64, 67 y 69 por lugar según `con_train`, y rangos de x e y de esos puntos (3,2 a 3,6 en cuatro lugares y 28,7 por 26,6 en Jaipur City); datos generados de [@mehra2024].
![Nube de 1 000 puntos en cinco grupos separados, uno por lugar y por tipo (Beach, City, Nature, Adventure e Historical); los destinos con entrenamiento forman figuras alargadas y los destinos sin entrenamiento, cruces, forman una nube compacta por lugar salvo en Jaipur City, donde se dispersan en un disco](figures/m3/embeddings_2d_m3.png)
:::

Salen **cinco grupos y coinciden con los cinco lugares**. La razón es el diseño de la torre: el tipo es la única variable de contenido de la torre de destino y, en este catálogo, es función del lugar (un tipo por lugar), de modo que el contenido separa los 5 lugares y nada más. Dentro de un lugar, sus 200 destinos comparten el nombre y el tipo: dos destinos «Taj Mahal» se distinguen solo por su *embedding* de id y su sesgo. Los 345 destinos sin entrenamiento (cruces; 68, 77, 64, 67 y 69 en Goa Beaches, Jaipur City, Kerala Backwaters, Leh Ladakh y Taj Mahal) usan el índice de id 0 y, por tanto, **todos los de un mismo lugar tienen exactamente el mismo $v_i$ y el mismo sesgo**: son un solo punto en 32 dimensiones por lugar (cinco en total). En la proyección se ven como una nube compacta de unas 3 a 4 unidades de ancho en cuatro lugares y como un disco disperso de unas 29 en Jaipur City: ese «anillo» no es estructura, es un artefacto de t-SNE aplicado a 77 puntos idénticos. Tampoco deben leerse como estructura las formas internas (filamentos y arcos) de los destinos con entrenamiento, ni la distancia entre grupos: t-SNE conserva vecindarios, no distancias, y no se comprobó la estabilidad de la proyección con otra semilla de t-SNE. Lo que sí dice la figura es coherente con el resultado de «Acierto por lugar»: el contenido que ve la red separa lugares, no destinos, y la diferencia entre dos destinos del mismo lugar depende solo de lo aprendido con 1 066 interacciones de entrenamiento.

**Usuarios nuevos.**

**Ninguna estrategia se distingue del azar en exactitud (acierto@K y NDCG@K) con estos datos, así que la exactitud no decide; se recomienda «contenido + popularidad» como decisión de diseño, no como resultado medido: es coherente con lo que el cliente declara y reparte mejor la demanda (más cobertura que la popularidad sola).** El acierto@10 de las cuatro queda entre 0,0067 y 0,0123 frente a 0,0100 esperado, con un error muestral binomial de 0,0099 por repetición de 100 usuarios.

**Cómo se simuló (D26).** En cada una de las 30 repeticiones se eligen 100 de los 606 usuarios de prueba sin reemplazo y se borran **todas** sus interacciones de entrenamiento y de validación (la parada temprana de la red tampoco puede verlos): en promedio 135,8 de entrenamiento (de 125 a 147) y 53,4 de validación (de 43 a 63) por repetición. La popularidad, el contenido y la red se reajustan con el entrenamiento reducido; los candidatos son todo el catálogo y el relevante es su interacción de prueba. La red usa el índice de id 0 (solo las preferencias); «contenido + popularidad» pone primero los destinos cuyo tipo empareja con las preferencias declaradas (el emparejamiento léxico de H-M3-1) ordenados por popularidad y luego el resto; **la factorización no aplica**, porque sin interacciones de entrenamiento no hay factor del usuario. Con el entrenamiento reducido, la fracción de usuarios cuyo objetivo es un destino frío sube a 0,403 ± 0,051 (de 0,31 a 0,51), frente a 0,338 (205 de 606) en la partición completa. La [[tab:m3-usuarios-nuevos-estrategias]] y la [[fig:m3-usuarios-nuevos]] dan los resultados.

::: tabla m3-usuarios-nuevos-estrategias
Título: Usuarios nuevos simulados: acierto, NDCG, cobertura, acierto por lugar y listas distintas por estrategia (media ± desviación entre 30 repeticiones de 100 usuarios)
Fuente: `results/data/m3/negocio/usuarios_nuevos.json`, `estrategias.<estrategia>` (`acierto@5`, `acierto@10`, `ndcg@10`, `cobertura@10`, `acierto_por_lugar@3` y `listas_distintas`; `media` y `desviacion`, ddof = 1, n = 30), `azar_analitico` (esperado del azar con 1 000 candidatos) y `error_muestral_binomial` (√(p₀(1 − p₀)/n) con n = 100 usuarios de una repetición). La factorización no aplica. «Listas distintas» = listas top-10 distintas entre los 100 usuarios de una repetición: en la popularidad y en el contenido proviene del desempate al azar entre destinos con el mismo conteo, no de personalización. Cuatro decimales; la cobertura es sobre los 1 000 destinos.

| Estrategia | Acierto@5 | Acierto@10 | NDCG@10 | Cobertura@10 | Acierto por lugar, K = 3 | Listas distintas (de 100) |
|---|---:|---:|---:|---:|---:|---:|
| Popularidad de entrenamiento | 0,0050 ± 0,0057 | 0,0103 ± 0,0093 | 0,0044 ± 0,0041 | 0,0173 ± 0,0019 | 0,5063 ± 0,0886 | 100,0 |
| Contenido + popularidad | 0,0053 ± 0,0082 | 0,0120 ± 0,0132 | 0,0048 ± 0,0054 | 0,0674 ± 0,0099 | 0,3763 ± 0,0510 | 100,0 |
| Red de dos torres (índice de id 0) | 0,0057 ± 0,0068 | 0,0123 ± 0,0122 | 0,0048 ± 0,0048 | 0,0219 ± 0,0041 | 0,2243 ± 0,0640 | 3,0 |
| Aleatorio | 0,0043 ± 0,0063 | 0,0067 ± 0,0088 | 0,0031 ± 0,0041 | 0,6341 ± 0,0078 | 0,4793 ± 0,0568 | 100,0 |
| Esperado del azar | 0,0050 | 0,0100 | 0,0045 | 0,6340 | 0,4884 | no aplica |
| Error muestral de una repetición (n = 100) | 0,0071 | 0,0099 | no aplica | no aplica | no aplica | no aplica |
:::

::: figura m3-usuarios-nuevos
Título: Usuarios nuevos simulados: acierto@10 y NDCG@10 de las cuatro estrategias en 30 repeticiones, con el esperado del azar y el error muestral de una repetición
Fuente: Elaboración propia a partir de results/data/m3/negocio/usuarios_nuevos.json (`por_repeticion[*].estrategias`, `estrategias`, `azar_analitico` y `error_muestral_binomial`); datos generados de [@mehra2024].
![Dos paneles con un punto por repetición para popularidad, red con índice de id 0, contenido más popularidad y aleatorio: acierto@10 con una banda gris de más o menos el error muestral de una repetición alrededor del esperado 0,0100, y NDCG@10 con su esperado 0,0045; rombos con la media y barras de una desviación](figures/m3/usuarios_nuevos_m3.png)
:::

Lo que se ve en la tabla: la red y el contenido quedan 0,0023 y 0,0020 por encima del esperado en acierto@10, la popularidad 0,0003 y el aleatorio, **−0,0033 por debajo de su propio esperado**, lo que da la escala del ruido de la simulación. Todas esas diferencias son menores que el error muestral de una sola repetición (0,0099) y que la desviación entre repeticiones de cada estrategia (de 0,0088 a 0,0132); la diferencia de la red con el esperado es de 1,0 errores estándar de la media entre las 30 repeticiones (0,0022), que además se vuelven a elegir de los mismos 606 usuarios y no son independientes. Con NDCG@10 la lectura es la misma (de 0,0031 a 0,0048, esperado 0,0045).

Dos hechos distinguen las estrategias aunque no su exactitud. **Listas:** la red sin id entrega **3 listas distintas** en los 100 usuarios (una por cada combinación de preferencias, que en los datos son tres), mientras que la popularidad y el contenido entregan 100 porque desempatan al azar. **Acierto por lugar con $K = 3$:** 0,5063 (popularidad), 0,4793 (aleatorio), 0,3763 (contenido) y 0,2243 (red) frente a 0,4884 del azar: el contenido (cuyas listas solo traen destinos de los tipos declarados, es decir, de dos lugares como máximo) y la red (que repite el lugar, como en prueba) quedan por debajo del azar. La cobertura@10 va de 0,0173 (popularidad) y 0,0219 (red) a 0,0674 (contenido) y 0,6341 (aleatorio).

**«No se distingue del azar» no es «es igual al azar».** Las 30 repeticiones eligen 100 de los mismos 606 usuarios y en total cubren unos 603 usuarios distintos; con ese tamaño, el error estándar de un acierto@10 de 0,01 es de unos 0,004, que es la cota alta del error estándar de la media (si el acierto dependiera solo del usuario); la cota baja, que supone repeticiones independientes, es la desviación entre repeticiones / √30, de 0,0016 a 0,0024 según la estrategia, así que el error real está entre ≈ 0,002 y ≈ 0,004. Con la cota alta solo se detectaría un acierto@10 de ≈ 0,018 o más (una diferencia de ≈ 0,008, casi el doble del azar); con la baja, de ≈ 0,014 (una diferencia de ≈ 0,004). Aun con la baja, la red (+0,0023) queda a ≈ 1 error estándar del azar. Una ventaja real menor que ≈ 0,004–0,008 podría no verse en esta simulación.

**Qué se recomienda: una decisión de diseño.** La exactitud no decide entre las cuatro, así que la elección no es un resultado medido y se dice como tal. Se elige **«contenido + popularidad»** por dos razones: es coherente con lo que el cliente declara al registrarse (sus listas solo traen destinos de los tipos que dijo preferir y se explican con eso) y reparte mejor la demanda que la popularidad sola (cobertura@10 de 0,0674 frente a 0,0173, lo único medido en esta lista); además no necesita entrenar una red. Su costo es que reparte sus listas en pocos lugares (acierto por lugar con $K = 3$ por debajo del azar), cosa inherente a mostrar solo lo que el cliente dice preferir. La popularidad es la más simple, pero reparte sus listas en muy pocos destinos (cobertura@10 de 0,0173 aquí y, con el entrenamiento completo, casi todas sus exposiciones del top-5 en 5 destinos; véase «Concentración de la demanda»). La red cuesta más de ajustar y, sin id, entrega solo tres listas. No se afirma ninguna ventaja de exactitud de ninguna de ellas.

**Limitaciones.** Los usuarios nuevos se simulan quitando el historial de usuarios que sí existen: sus preferencias son las reales de los datos y no hay garantía de que un cliente que llega hoy se parezca a ellos; las 30 repeticiones reutilizan los mismos 606 usuarios; y los datos son generados, de modo que lo medido es la capacidad de acertar el destino exacto en un reparto casi uniforme al azar, no el gusto de turistas reales. Hay además una información de segundo orden: la configuración final de la red (y la de la factorización) salió de una búsqueda de hiperparámetros que vio el entrenamiento y la validación de **todos** los usuarios, incluidos estos «nuevos» (nunca su prueba); los modelos de cada repetición no los ven, pero la búsqueda no se repite por repetición, así que la red tiene una ventaja de segundo orden que no se tradujo en un mejor acierto.

**Concentración de la demanda.**

**Sí, con la popularidad y con la red de la aplicación; con la factorización depende de la holgura que se acepte (algún lugar supera 1,2 veces su demanda observada en algo más de la mitad de las semillas y 1,5 veces en ninguna), y con el aleatorio no.** Si la empresa mostrara las listas de la popularidad, dos lugares recibirían cerca del 40 % de las exposiciones cada uno (Jaipur City, 39,8 %, y Kerala Backwaters, 39,7 %; 1,96 y 1,85 veces su demanda observada en prueba) y Goa Beaches y Leh Ladakh casi nada. Con la red de la aplicación (la semilla 0, el modelo que sirve la app), con $K = 5$ el 49,9 % de los top-5 iría a Taj Mahal (2,61 veces su demanda de prueba; 2,41 frente a la de entrenamiento) y ninguno a Jaipur City, y con $K = 1$ el 48,0 % (2,51 veces). La factorización reparte, en media, entre 0,87 y 1,10 veces la demanda observada de cada lugar, pero la media esconde lo que pasa en cada semilla ([[tab:m3-holguras]]).

**Cómo se mide (D27).** Con las listas top-5 de prueba de las 30 semillas, cada usuario reparte una unidad entre sus $K = 5$ recomendaciones (1/5 cada una) y se suma por lugar: es la **cuota recomendada** de cada lugar. Se compara con la **demanda observada**; la base principal es la cuota de las interacciones de **prueba** de esos mismos 606 usuarios y, como sensibilidad, la de entrenamiento. La **sobrecarga relativa** es el cociente cuota recomendada / cuota observada (mayor que 1: el lugar recibiría más de lo que demanda hoy). A nivel de destino la concentración ya está en la [[tab:m3-concentracion-modelos]]: con $K = 5$ el 10 % de destinos más populares en entrenamiento recibe 100,0 % de las exposiciones de la popularidad, 85,8 % de las de la factorización, 78,0 % de las de la red y 10,1 % de las del aleatorio; en las interacciones observadas el 10 % más popular acumula 23,6 % ([[tab:m3-concentracion]]), aunque esa cifra ordena por el propio conteo de todas las interacciones y no es idéntica a la de las exposiciones.

La [[tab:m3-reparto-lugar]] da el reparto por lugar con $K = 5$ y la [[tab:m3-holguras]] cuántas semillas superarían una capacidad supuesta.

::: tabla m3-reparto-lugar
Título: Reparto por lugar del top-5 de prueba (cuota recomendada y, entre paréntesis, sobrecarga relativa) frente a la demanda observada, por modelo
Fuente: `results/data/m3/negocio/concentracion.json`, `demanda_observada.<prueba o train>.cuota` y `por_modelo.<modelo>.k.5.por_lugar.prueba.<lugar>` (`cuota_recomendada` y `sobrecarga`; `media` entre 30 semillas, y mínimo y máximo para la red) y `por_modelo.red.k.5.semilla_app.por_lugar.prueba.<lugar>` (red de la aplicación, semilla 0, mismos 606 usuarios; sus cuotas coinciden con `results/data/m3/negocio/campana.json`, `eleccion_del_lugar.lugares.<lugar>.cuota_top5_red`). Sobrecarga frente a la demanda de prueba; con la de entrenamiento (sensibilidad, `por_lugar.train`) las cifras cambian poco, véase el texto. Cuatro decimales para las cuotas y dos para las sobrecargas.

| Lugar | Demanda observada: prueba | Demanda observada: entrenamiento | Popularidad | Factorización | Aleatorio | Red, media de 30 semillas (mínimo a máximo de la cuota) | Red de la aplicación (semilla 0) |
|---|---:|---:|---:|---:|---:|---|---:|
| Goa Beaches | 0,1782 | 0,2054 | 0,0027 (0,02) | 0,1949 (1,09) | 0,2001 (1,12) | 0,2300 (1,29); 0,0000 a 1,0000 | 0,1396 (0,78) |
| Jaipur City | 0,2030 | 0,1839 | 0,3981 (1,96) | 0,2225 (1,10) | 0,2023 (1,00) | 0,0503 (0,25); 0,0000 a 0,3960 | 0,0000 (0,00) |
| Kerala Backwaters | 0,2145 | 0,2008 | 0,3973 (1,85) | 0,1867 (0,87) | 0,1984 (0,92) | 0,2442 (1,14); 0,0000 a 1,0000 | 0,2017 (0,94) |
| Leh Ladakh | 0,2129 | 0,2026 | 0,0015 (0,01) | 0,1946 (0,91) | 0,1983 (0,93) | 0,2218 (1,04); 0,0000 a 1,0000 | 0,1597 (0,75) |
| Taj Mahal | 0,1914 | 0,2073 | 0,2004 (1,05) | 0,2014 (1,05) | 0,2009 (1,05) | 0,2538 (1,33); 0,0000 a 1,0000 | 0,4990 (2,61) |
:::

::: tabla m3-holguras
Título: Fracción de las 30 semillas en que un lugar (y en que algún lugar) recibiría más que su demanda observada por la holgura supuesta (1,0, 1,2 y 1,5), con K = 5
Fuente: `results/data/m3/negocio/concentracion.json`, `por_modelo.<modelo>.k.5.por_lugar.prueba.<lugar>.fraccion_semillas_sobre_la_holgura` (sobrecarga estrictamente mayor que la holgura; `holguras_supuesto` = 1,0, 1,2 y 1,5) y, en la última fila, `por_modelo.<modelo>.k.5.fraccion_semillas_algun_lugar_sobre_la_holgura.prueba` (fracción de semillas en que al menos un lugar supera la holgura). Con la holgura 1,0 esa fila vale 1,00 **por construcción** (las cuotas recomendadas y las observadas suman 1, así que el mayor cociente es siempre ≥ 1) y no informa: solo informan las holguras 1,2 y 1,5. SUPUESTO paramétrico: capacidad de un lugar = holgura × su demanda observada en prueba; no hay capacidades físicas. Cada celda es «holgura 1,0 / 1,2 / 1,5»; dos decimales.

| Lugar | Popularidad | Factorización | Aleatorio | Red |
|---|---|---|---|---|
| Goa Beaches | 0,00 / 0,00 / 0,00 | 0,67 / 0,27 / 0,00 | 1,00 / 0,00 / 0,00 | 0,37 / 0,33 / 0,27 |
| Jaipur City | 1,00 / 1,00 / 1,00 | 0,83 / 0,13 / 0,00 | 0,50 / 0,00 / 0,00 | 0,13 / 0,13 / 0,13 |
| Kerala Backwaters | 1,00 / 1,00 / 1,00 | 0,17 / 0,00 / 0,00 | 0,00 / 0,00 / 0,00 | 0,33 / 0,33 / 0,30 |
| Leh Ladakh | 0,00 / 0,00 / 0,00 | 0,30 / 0,03 / 0,00 | 0,03 / 0,00 / 0,00 | 0,27 / 0,27 / 0,23 |
| Taj Mahal | 1,00 / 0,00 / 0,00 | 0,63 / 0,17 / 0,00 | 0,97 / 0,00 / 0,00 | 0,47 / 0,47 / 0,47 |
| **Algún lugar** | **1,00 por construcción / 1,00 / 1,00** | **1,00 por construcción / 0,53 / 0,00** | **1,00 por construcción / 0,00 / 0,00** | **1,00 por construcción / 1,00 / 1,00** |
:::

**Qué muestran las tablas.** La popularidad sobrecarga dos lugares en las 30 semillas con cualquier holgura (Jaipur City y Kerala Backwaters), y deja a Goa Beaches y Leh Ladakh con menos de 0,3 % de las exposiciones. (La holgura 1,0 de la fila «Algún lugar» no informa: vale 1,00 por construcción, porque las cuotas recomendadas y observadas suman 1.) El aleatorio no supera la holgura de 1,2 ni la de 1,5 en ninguna semilla; su exceso sobre 1,0 en Goa Beaches es **sistemático**, no azar del muestreo (1,12 de media y por encima de 1,0 en todas las semillas), porque su demanda de prueba (0,178) es menor que 0,2 y el aleatorio reparte alrededor de 0,2 por lugar. En la factorización, lugar por lugar las fracciones son moderadas (a lo sumo 27 % de las semillas con una holgura de 1,2, en Goa Beaches), pero **en 53 % de las semillas algún lugar supera 1,2 y en 0 % supera 1,5**: la respuesta depende de la holgura. **La media de la red esconde el problema**: su sobrecarga media por lugar (de 0,25 a 1,33) parece moderada, pero en cuatro de los cinco lugares hay al menos una semilla en que **todo** el top-5 de todos los usuarios cae en ese lugar (cuota máxima de 1,0000), y **en todas las semillas (100 %) algún lugar supera incluso una holgura de 1,5**; cada lugar, por separado, se sobrecargaría con esa holgura en entre 13 % (Jaipur City) y 47 % (Taj Mahal) de las semillas. La red de la aplicación es una de esas semillas (la 0) y su reparto, con 49,9 % en Taj Mahal y 0,0 % en Jaipur City, es el de un modelo concreto, no el promedio. Con la demanda de entrenamiento como base (sensibilidad), la factorización supera una holgura de 1,2 en Jaipur City (sobrecarga 1,21; algún lugar la supera en 67 % de las semillas) y la popularidad deja de superar 1,0 en Taj Mahal (0,97): las conclusiones sobre la popularidad y la red no cambian.

**Supuestos y límites.** (i) Las holguras son un supuesto paramétrico: el conjunto no trae capacidades físicas (cupos, plazas, habitaciones), así que no se puede decir si un lugar «se saturaría», solo cuánto recibiría frente a lo que hoy se demanda. (ii) La demanda observada es en sí un reparto casi uniforme (de 0,1782 a 0,2145 por lugar en prueba): una sobrecarga de 1,0 significa «lo que ya llega», y no hay un lugar estructuralmente más demandado. (iii) La cuota suma solo las listas de los 606 usuarios de prueba. (iv) Los datos son generados: la concentración de las recomendaciones de la popularidad y de la red proviene del modelo, no de una demanda real concentrada. Qué hacer con esto (por ejemplo, limitar la cuota por lugar al recomendar) no se evaluó aquí.

**Campaña.**

**Se promovería Jaipur City a un grupo de 200 usuarios (el 20 % de los 999 con mayor puntaje para ese lugar), con 39,4 conversiones esperadas frente a 35,0 de un grupo al azar de 200 usuarios, una diferencia de 4,4 que los datos de validación no permiten distinguir de cero** (lift de 0,022 en la tasa, IC 95 % de −0,066 a 0,110).

**El lugar (D28).** La campaña promociona un lugar, porque un solo `destino_id` no tiene una tasa de conversión medible (los 1 000 ids son 5 lugares). Se promociona el lugar que la red de la aplicación **menos recomienda frente a su demanda de entrenamiento**: el de menor cociente entre la cuota de su top-5 en los usuarios de prueba (semilla 0) y la cuota de las interacciones de entrenamiento ([[tab:m3-campana-eleccion]]). El criterio usa solo las listas de la red y el entrenamiento: **no usa tasas de conversión de validación ni etiquetas de prueba**, para no elegir como ganador al lugar con mejor resultado en la propia estimación. Sale Jaipur City (0,00), y también con el promedio de las 30 semillas (0,27).

::: tabla m3-campana-eleccion
Título: Elección del lugar de la campaña: cuota del top-5 de la red frente a la demanda de entrenamiento
Fuente: `results/data/m3/negocio/campana.json`, `eleccion_del_lugar.lugares.<lugar>` (`cuota_top5_red`, `cuota_demanda_train`, `cociente`, `cuota_top5_red_30_semillas` y `cociente_30_semillas`); red de la aplicación (semilla 0) con los 606 usuarios de prueba y K = 5; las columnas «30 semillas» son el promedio de las 30 semillas. Cuatro decimales para las cuotas y dos para los cocientes.

| Lugar | Cuota del top-5 de la red (semilla 0) | Demanda de entrenamiento | Cociente (semilla 0) | Cociente (30 semillas) |
|---|---:|---:|---:|---:|
| Goa Beaches | 0,1396 | 0,2054 | 0,68 | 1,12 |
| Jaipur City (elegido) | 0,0000 | 0,1839 | 0,00 | 0,27 |
| Kerala Backwaters | 0,2017 | 0,2008 | 1,00 | 1,22 |
| Leh Ladakh | 0,1597 | 0,2026 | 0,79 | 1,09 |
| Taj Mahal | 0,4990 | 0,2073 | 2,41 | 1,22 |
:::

**El grupo objetivo.** El puntaje de un usuario para el lugar $\ell$ es el máximo puntaje de la red de la aplicación entre los destinos de ese lugar que aún no ha visto,

$$
s_u^{\ell} = \max_{\,i \in \ell,\; i \notin \text{vistos}(u)} s_{ui},
$$

y el grupo objetivo son los $N = 200$ usuarios con mayor $s_u^{\ell}$ ($\lceil 0{,}2 \cdot 999 \rceil$; umbral de puntaje −0,665; desempate por `usuario_id` ascendente). Los puntajes son *logits*: **no se convierten con $\sigma(s)$**, porque la red se entrenó con negativos muestreados y $\sigma(s)$ no es una probabilidad calibrada de conversión; y aun calibrada, $\sigma(\max s)$ no sería la probabilidad del evento, que es un **lugar** (el máximo sobre unos 200 ids del lugar) y no un id. Su composición no es balanceada: 185 de los 200 declaran City e Historical (de 333 usuarios con esa combinación), 15 declaran Beaches e Historical y ninguno Adventure y Nature; por actividad conocida (entrenamiento y validación), 47 de los 141 usuarios sin historial, 136 de 727 con 1 o 2 interacciones y 17 de 131 con 3 o más. Con solo tres combinaciones de preferencias en los datos, el grupo objetivo es casi una combinación de preferencias: la campaña equivale, en la práctica, a dirigirse a quienes declaran City (lectura nuestra de esa composición, no una medida de efecto).

**La estimación (solo validación).** La tasa se mide en los 326 usuarios de **validación**: el grupo objetivo es el 20 % superior por puntaje (⌈0,2 · 326⌉ = 66 usuarios), y la conversión es que su interacción de validación sea de ese lugar. Con $x$ aciertos en $n$ usuarios, la tasa y su intervalo de Wilson al 95 % son

$$
\hat p = \frac{x}{n}, \qquad \text{IC}_{95\,\%} = \frac{\hat p + \dfrac{z^2}{2n} \pm z\sqrt{\dfrac{\hat p(1-\hat p)}{n} + \dfrac{z^2}{4n^2}}}{1 + \dfrac{z^2}{n}}, \qquad z = \Phi^{-1}(0{,}975),
$$

las conversiones esperadas entre los $N = 200$ usuarios del grupo objetivo son $E = \hat p\,N$, con los límites de Wilson multiplicados por $N$ (el **IC 95 % del valor esperado**, que refleja solo la incertidumbre de la tasa), y el lift es la diferencia entre la tasa del grupo y la tasa base de todos los usuarios de validación, $\Delta = \hat p_{\text{grupo}} - \hat p_{\text{base}}$, con un IC 95 % por *bootstrap* de usuarios de validación (2 000 réplicas, volviendo a elegir en cada una el 20 % superior). El «grupo al azar» es un grupo del mismo tamaño con la tasa base. Además se da el **intervalo predictivo 95 %** de las conversiones *reales* de un grupo de $N$ usuarios: beta-binomial con la posterior de Jeffreys $\text{Beta}(x + \tfrac12,\, n - x + \tfrac12)$ de cada grupo (100 000 simulaciones), que suma la variación binomial de $N$ usuarios a la incertidumbre de la tasa; el de las conversiones incrementales modela los grupos **anidados**: los 66 usuarios del grupo objetivo están dentro de los 326 de la tasa base (sus 13 aciertos están entre los 57). Con $n = 66$, $x = 13$, $n_0 = 326$ y $x_0 = 57$, la tasa del grupo es $p_1 \sim \text{Beta}(x + \tfrac12,\, n - x + \tfrac12)$, la del resto de usuarios de validación es $p_{\text{resto}} \sim \text{Beta}((x_0 - x) + \tfrac12,\, (n_0 - n) - (x_0 - x) + \tfrac12)$ (independientes, Jeffreys) y la tasa de la base, que es la del grupo al azar, es

$$
p_0 = \frac{n\,p_1 + (n_0 - n)\,p_{\text{resto}}}{n_0}, \qquad X_1 \sim \text{Bin}(N, p_1), \quad X_0 \sim \text{Bin}(N, p_0), \quad \Delta X = X_1 - X_0,
$$

y el intervalo predictivo de las conversiones incrementales es el de $\Delta X$; el **valor esperado de la diferencia**, $N(p_1 - p_0)$, sin la variación binomial, tiene su propio intervalo. **No se modela un efecto de segundo orden:** un grupo al azar real de 200 de los 999 usuarios compartiría unos 40 usuarios con el grupo objetivo (200 · 200 / 999 ≈ 40). La [[tab:m3-campana-resultados]] y la [[fig:m3-campana]] dan los resultados.

::: tabla m3-campana-resultados
Título: Campaña de Jaipur City: tasa de conversión, lift, conversiones esperadas e intervalos predictivos en validación, y comprobación en prueba
Fuente: `results/data/m3/negocio/campana.json`, `estimacion_validacion` (`n_grupo`, `n_aciertos`, `tasa`, `ic_wilson`, `tasa_base`, `n_aciertos_base`, `ic_wilson_base`, `lift`, `conversiones_esperadas` y `conversiones_grupo_al_azar` con su `ic` («IC 95 % del valor esperado N·p (Wilson × N)»), `conversiones_incrementales` e `intervalo_predictivo`) y `comprobacion_en_prueba` (`n_grupo`, `n_aciertos`, `tasa`, `ic_wilson`, `tasa_base`, `ic_wilson_base` y `conversiones_esperadas`). La comprobación en prueba NO es la estimación de la campaña (esta sale solo de validación): usa la misma regla, se mide una vez después de fijar el lugar y el procedimiento, y no entra en ninguna decisión. Los 123 aciertos de la tasa base en prueba salen de `concentracion.json`, `demanda_observada.prueba.conteo`. Conversiones con un decimal; tasas con cuatro. Los intervalos predictivos son enteros porque cuentan conversiones; el de las incrementales modela los grupos anidados (`intervalo_predictivo.incrementales`, con `valor_esperado_de_la_diferencia`).

| Concepto | Estimación en validación (326 usuarios; cifra principal) | Comprobación en prueba (606 usuarios; chequeo secundario) |
|---|---:|---:|
| Usuarios del grupo objetivo (20 % superior) | 66 | 122 |
| Aciertos (la interacción es de Jaipur City) | 13 | 30 |
| Tasa del grupo objetivo (IC de Wilson 95 %) | 0,1970 (0,1189 a 0,3084) | 0,2459 (0,1780 a 0,3293) |
| Tasa base, todos los usuarios (IC de Wilson 95 %) | 0,1748 (57 de 326; 0,1375 a 0,2198) | 0,2030 (123 de 606; 0,1729 a 0,2368) |
| Lift: diferencia de tasas (IC 95 %, bootstrap) | 0,0221 (−0,0655 a 0,1100) | no aplica |
| Lift: razón de tasas (IC 95 %, bootstrap) | 1,127 (0,617 a 1,646) | no aplica |
| Conversiones esperadas en 200 usuarios, grupo objetivo (IC 95 % del valor esperado) | 39,4 (23,8 a 61,7) | 49,2 (35,6 a 65,9) |
| Conversiones esperadas en 200 usuarios, grupo al azar (IC 95 % del valor esperado) | 35,0 (27,5 a 44,0) | no aplica |
| Conversiones incrementales (grupo objetivo − grupo al azar) | 4,4 | no aplica |
| Intervalo predictivo 95 % de las conversiones reales, grupo objetivo | 20 a 64 | no aplica |
| Intervalo predictivo 95 % de las conversiones reales, grupo al azar | 23 a 49 | no aplica |
| Intervalo predictivo 95 % de las conversiones incrementales (grupos anidados) | −17 a 29 (media 5,0) | no aplica |
| IC 95 % del valor esperado de la diferencia, N(p₁ − p₀) | −10,9 a 22,9 (media 5,0) | no aplica |
:::

::: figura m3-campana
Título: Campaña de Jaipur City: tasa de conversión (IC de Wilson 95 %) y conversiones esperadas y predictivas entre 200 usuarios del grupo objetivo, de un grupo al azar y su diferencia
Fuente: Elaboración propia a partir de results/data/m3/negocio/campana.json (`estimacion_validacion`, con `intervalo_predictivo`, y `comprobacion_en_prueba`); datos generados de [@mehra2024].
![Panel (a): barras de la tasa de conversión del grupo objetivo y de la tasa base con intervalos de Wilson, en validación y, rayadas, en la comprobación en prueba; panel (b): conversiones entre 200 usuarios del grupo objetivo (39,4), de un grupo al azar (35,0) y su diferencia (4,4, con grupos anidados), con una línea negra para el IC 95 % del valor esperado (Wilson por N; para la diferencia, el del valor esperado N(p₁ − p₀) con grupos anidados) y una banda ancha para el intervalo predictivo 95 % de las conversiones reales; la barra de la diferencia es la de las tasas observadas](figures/m3/campana_m3.png)
:::

**Lectura.** Con los 66 usuarios del grupo en validación, la tasa del grupo objetivo (0,197) es algo mayor que la tasa base (0,175), pero el IC del lift (−0,066 a 0,110) **incluye el 0**: la estimación es compatible con que el grupo no convierta más que uno al azar. En conversiones, el IC 95 % del valor esperado del grupo objetivo va de 23,8 a 61,7 y el del grupo al azar de 27,5 a 44,0; pero lo que una campaña real obtendría de un grupo de 200 usuarios varía más: el intervalo predictivo 95 % es de 20 a 64 conversiones para el grupo objetivo y de 23 a 49 para uno al azar, y el de las conversiones incrementales (con los grupos anidados) va de −17 a 29, y el IC 95 % del valor esperado de la diferencia, de −10,9 a 22,9; es decir que una campaña dirigida podría rendir tanto menos como más que una al azar (lectura nuestra del intervalo). **Comprobación en prueba (chequeo secundario; no es la estimación):** el 20 % superior de los 606 usuarios de prueba (122 usuarios) convierte a 0,246 frente a una tasa base de 0,203; apunta en la misma dirección que la estimación, pero, como los grupos están anidados (el grupo es parte de la población), no es una prueba independiente de ventaja y solo se usa para verificar que el procedimiento no se contradice.

**Supuestos.**

- Conversión = la siguiente interacción del usuario es con ese lugar (los 1 000 ids son 5 lugares; un id suelto no tiene tasa medible).
- Horizonte = una interacción por usuario («este mes»).
- La campaña no tiene efecto propio: el grupo objetivo se comporta como en los datos observados (no se estima uplift causal).
- La tasa se mide en los usuarios de validación (todos con >= 3 interacciones); la población objetivo incluye usuarios con pocas interacciones y los sin historial, cuyo puntaje sale de sus preferencias: la tasa de ellos puede ser distinta.
- La validación influyó en la parada temprana de la red y en la búsqueda de hiperparámetros (20 ensayos por NDCG@5 de validación que eligieron la configuración final): la tasa en validación es algo optimista.
- El puntaje no se convierte en probabilidad con σ(puntaje): la red se entrenó con negativos muestreados, así que σ(s) no es una probabilidad calibrada de conversión.
- Datos generados: la conversión mide coincidencia con un reparto casi uniforme al azar, no gusto de turistas reales.

**Veredicto de H-M3-7, H-M3-8 y H-M3-9.**

Las tres hipótesis que el análisis descriptivo dejó abiertas se cierran con la **misma regla de veredicto** de H-M3-1 a H-M3-6 (efecto mínimo 0,003, que es aproximadamente el NDCG@5 esperado del azar y se usa también para el acierto; $\alpha = 0{,}05$; permutación y *bootstrap* de usuarios; ajuste de Holm sobre una familia aparte de 11 pruebas, *«modelado»*) sobre la métrica de cada usuario promediada en las 30 semillas; las pruebas complementarias no entran al ajuste ni al veredicto. H-M3-7 se invierte: «cumple» (la red supera a la popularidad) la **refuta**. El IC es el de la media entre semillas por usuario y no incluye la variación de reentrenar, que está en la desviación entre semillas. La [[tab:m3-veredictos-modelado]] reúne los resultados y la [[tab:m3-veredictos]] los resume junto con los de H-M3-1 a H-M3-6.

::: tabla m3-veredictos-modelado
Título: Veredicto de H-M3-7, H-M3-8 y H-M3-9 con la regla del análisis descriptivo, el criterio propio de cada hipótesis y la cifra clave
Fuente: `results/data/m3/negocio/hipotesis_modelado.json`, `hipotesis.<id>` (`veredicto`, `regla_de_jj2`, `criterio_propio`, `resultado`) y `pruebas[*]` (`estadistico`, `efecto.ic95`, `efecto.minimo`, `p_crudo`, `p_ajustado`, `veredicto_de_la_prueba`); las mismas filas, con el mismo texto, están en `results/data/m3/eda/hipotesis.json`. Familia «modelado» con Holm (m = 11), α = 0,05, efecto mínimo 0,003, 10 000 permutaciones y 2 000 réplicas de bootstrap. Tres decimales salvo cuando la diferencia lo exige.

| Hipótesis | Veredicto con la regla del descriptivo | Criterio propio | Cifra clave | Advertencias |
|---|---|---|---|---|
| **H-M3-7**: la red con contenido no supera a la popularidad por más que la variabilidad entre semillas (NDCG@5) | **confirmada** (la prueba «red supera a popularidad» da «refuta») | confirmada: diferencia de medias 0,00095 frente a una desviación de la red entre semillas de 0,00099 | NDCG@5 de la red − popularidad = 0,0010 (IC 95 % −0,0009 a 0,0023; p crudo 0,166; p ajustado 0,499; mínimo 0,003) | La marca «en el límite» no se aplica a estas hipótesis (su tolerancia, 0,005, supera el efecto mínimo, 0,003). El criterio propio es sensible a un margen mínimo (0,00095 frente a 0,00099). **El veredicto depende del mínimo elegido**: con 0,001 la prueba daría «indeterminada» y la hipótesis quedaría «no concluyente» (sensibilidad medida). El mínimo se decidió el 29-nov con los resultados de prueba de la red ya conocidos (se ancla al azar analítico, no a esos resultados). La red supera a la popularidad en 24 de 30 semillas (1 igual), con error estándar de la diferencia entre semillas de 0,00019: ventaja consistente pero menor que el mínimo. |
| **H-M3-8**: el acierto por lugar (5) es mucho mayor que por `destino_id` (1 000) en todos los modelos | **confirmada** (8 de 8 pruebas «cumple»; p ajustado 0,0011 en todas) | confirmada: el acierto por lugar es mayor que por destino en los cuatro modelos con $K = 1$ y $K = 3$ | Lugar con $K = 1$: 0,198 a 0,205, frente a destino de 0,000 a 0,001; con $K = 3$: lugar 0,231 a 0,506, frente a destino 0,002 a 0,003 | **Se confirma por construcción** (5 clases frente a 1 000: acertar el lugar es más fácil incluso al azar). La comparación informativa es con la línea base: red con $K = 3$, −0,258 (IC −0,267 a −0,248); factorización con $K = 3$, +0,018 (IC 0,006 a 0,031); el resto incluye el 0. |
| **H-M3-9**: los usuarios con pocas interacciones (1 a 2) obtienen menor NDCG@5 que los de muchas (3 o más) en popularidad y en la red | **refutada** (popularidad: «refuta», red: «refuta»; p ajustado 1,000 y 1,000) | refutada: el NDCG@5 de «pocas» es mayor o igual que el de «muchas» en los dos modelos | NDCG@5 «pocas» frente a «muchas»: popularidad 0,0035 y 0,0000; red 0,0035 y 0,0017. «Muchas» − «pocas»: −0,0035 (IC −0,0088 a 0,0000) y −0,0018 (IC −0,0044 a 0,0000) | **La popularidad descansa en 2 usuarios con algún acierto@5 en las 30 semillas** (de 280 «pocas»; ninguno de 326 «muchas»); en la red son 29 y 22. Los IC 95 % llegan a 0 por arriba (excluyen «muchas» − «pocas» ≥ 0,003); no se afirma que «pocas» supere a «muchas». La factorización (13 y 13 usuarios con acierto; diferencia −0,0007) y el aleatorio (34 y 49; +0,0004) son pruebas complementarias, fuera del veredicto. |
:::

**Lectura.** **H-M3-7.** «Confirmada» es aquí más fuerte que «no se refuta»: según la regla del análisis descriptivo la prueba «la red supera a la popularidad» da «refuta» solo si el IC 95 % de la diferencia excluye una ventaja de 0,003 o más, y su límite superior es 0,00235. Pero el veredicto **depende del mínimo elegido** (con 0,001 sería «no concluyente»), y ese mínimo se decidió el 29-nov con los resultados de prueba de la red ya conocidos: se ancla al azar analítico y no a esos resultados, pero no fue una decisión ciega. La red supera a la popularidad en 24 de 30 semillas (error estándar de la diferencia entre semillas de 0,00019): es una ventaja consistente pero menor que el mínimo declarado, y tampoco supera al error muestral de la prueba (véase «Red neuronal de dos torres»). **H-M3-8** es cierta por construcción, y lo informativo es que la red con $K = 3$ queda por debajo de la línea base del azar (véase «Acierto por lugar»). **H-M3-9** queda refutada en el sentido de que el IC 95 % excluye «muchas» − «pocas» ≥ 0,003 en la popularidad y en la red; pero con 2 usuarios con acierto en la popularidad, el resultado no dice nada sobre el efecto de la actividad. Todo esto vale para estos datos generados.

### Discusión y aprendizajes de M3

El enunciado pregunta qué aportó la red neuronal frente al modelo de referencia y pide responder con base en las métricas, su variabilidad entre semillas, el costo de cómputo, la interpretabilidad y las consecuencias para el negocio, además de un listado de aprendizajes. Esta subsección responde cada punto con las cifras de las subsecciones anteriores. Lo que se concluye vale para estos datos generados, no para turistas reales.

**Respuesta corta.** Con estos datos, la red **no aportó una mejora de acierto medible**: su Recall@10 (0,0098 ± 0,0034) y su NDCG@5 (0,0026 ± 0,0010) quedan alrededor de lo que daría el azar (0,0100 y 0,0030), y ninguna diferencia de Recall@5 o Recall@10 de la red con las referencias permite distinguirlas: la mayor, frente a la popularidad en Recall@10, es de 0,55 errores estándar con el error binomial de una evaluación (que supone independencia), y el IC 95 % de la diferencia red − popularidad en NDCG@5 (−0,0009 a 0,0023; [[tab:m3-veredictos-modelado]]) incluye el 0. A cambio, cuesta unas 7 veces los parámetros y 3,4 veces el tiempo de la factorización, y, como la popularidad, concentra sus recomendaciones en pocos lugares. Lo que sí deja el trabajo es el **método**: una comparación justa (misma partición con huella, mismo presupuesto de 20 ensayos para las dos familias con hiperparámetros, 30 semillas y número de parámetros reportados), una partición sin fuga y verificaciones que detectaron errores a tiempo.

**Dónde está la fundamentación del módulo.** Las cuatro piezas que pide el enunciado están en estas subsecciones:

- *Factorización de matrices.* La formulación (pérdida con confianza $c_{ui} = 1 + \alpha\, r_{ui}$, actualizaciones cerradas por mínimos cuadrados alternados y la cota que evita la solución nula) está en «Modelos de referencia».
- *Arquitectura de dos torres.* Las entradas, las torres de usuario y de destino, el puntaje $s_{ui} = \langle u, v_i \rangle + b_i$, las dimensiones y los parámetros están en «Red neuronal de dos torres», apartado «Arquitectura».
- *Función de pérdida.* La derivación de la entropía cruzada binaria con negativos muestreados y de BPR desde sus modelos probabilísticos (verosimilitud, menos logaritmo, signo $s^{+} - s^{-}$ y por qué no son equivalentes) está en «Red neuronal de dos torres», apartado «Pérdidas derivadas de su modelo probabilístico».
- *Métricas.* Precision, Recall, NDCG y cobertura, su simplificación con un único relevante y sus valores esperados bajo el azar están en «Métricas de evaluación».

La fundamentación común a los tres módulos (neurona artificial, funciones de activación, retropropagación, Adam y regularización) está en «Fundamentos comunes».

**Qué aportó la red frente a las referencias.**

*Métricas y variabilidad entre semillas.* La [[tab:m3-sintesis]] resume la comparación; las 30 semillas de NDCG@5 y Recall@10 están en la [[fig:m3-cajas]] y el detalle, en la [[tab:m3-resultados-red]].

::: tabla m3-sintesis
Título: Síntesis de la comparación en prueba: acierto, concentración, parámetros y tiempo de los cuatro modelos (media ± desviación entre 30 semillas)
Fuente: `results/data/m3/summary.json`, `modelos.<modelo>` (`metricas.ndcg@5`, con `mejor` y `peor`; `metricas.recall@10`; `metricas.cobertura@5`; `metricas.acierto_por_lugar@3`; `concentracion.hhi@5`; `n_parametros` y `tiempo_total_s`) y `linea_base_aleatoria_analitica.global` (esperado del azar). 606 usuarios de prueba. «Mejor» y «peor» son el máximo y el mínimo de NDCG@5 entre las 30 semillas. Cuatro decimales; el tiempo, a dos. Las mismas cifras están en la [[tab:m3-resultados-red]], la [[tab:m3-exposiciones]] y la [[tab:m3-concentracion-modelos]].

| Modelo | NDCG@5 | NDCG@5: mejor / peor semilla | Recall@10 | Cobertura@5 | HHI@5 | Acierto por lugar, K = 3 | Parámetros | Tiempo total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularidad | 0,0016 ± 0,0002 | 0,0021 / 0,0013 | 0,0069 ± 0,0020 | 0,0183 ± 0,0015 | 0,1972 ± 0,0000 | 0,4756 ± 0,0093 | 1 000 | 4,70 |
| Factorización por ALS | 0,0024 ± 0,0015 | 0,0064 / 0,0006 | 0,0105 ± 0,0043 | 0,0677 ± 0,0035 | 0,0305 ± 0,0016 | 0,5063 ± 0,0241 | 7 432 | 29,06 |
| Aleatorio | 0,0029 ± 0,0022 | 0,0082 / 0,0000 | 0,0096 ± 0,0040 | 0,9523 ± 0,0067 | 0,0013 ± 0,0000 | 0,4876 ± 0,0219 | 0 | 4,53 |
| **Red de dos torres** | 0,0026 ± 0,0010 | 0,0045 / 0,0008 | 0,0098 ± 0,0034 | 0,0160 ± 0,0061 | 0,1081 ± 0,0350 | 0,2308 ± 0,0457 | 52 192 | 100,08 |
| Esperado del azar | 0,0030 | no aplica | 0,0100 | 0,9521 | no aplica | 0,4883 | no aplica | no aplica |
:::

En NDCG@5 la red queda por encima de la popularidad y de la factorización, y por debajo del aleatorio y del esperado del azar. Su ventaja sobre la popularidad es de 0,00095 (IC 95 % de −0,0009 a 0,0023; p ajustado 0,499): es consistente (la red gana en 24 de las 30 semillas) pero menor que el efecto mínimo de 0,003, de modo que H-M3-7 («la red no supera a la popularidad por más que la variabilidad entre semillas») queda confirmada, y esa confirmación depende del mínimo elegido (con 0,001 sería «no concluyente»; [[tab:m3-veredictos-modelado]]). La desviación entre semillas de la red es menor que la de la factorización y la del aleatorio (0,0010 frente a 0,0015 y 0,0022), aunque mayor que la de la popularidad (0,0002), que solo refleja el desempate de empates; entre su mejor y su peor semilla (0,0045 y 0,0008) cae el esperado del azar. Pero lo que limita las conclusiones no es esa desviación sino el error muestral de los 606 usuarios de prueba: el Recall@10 de la red (0,0098, unos 5,9 aciertos de 606) tiene un error estándar de 0,0040 (unos 2,4 aciertos), y la mayor diferencia con una referencia (frente a la popularidad) es de 0,55 errores estándar con el error binomial de una evaluación (0,0029 frente a 0,0052, suponiendo independencia); en NDCG@5, el IC 95 % de la diferencia red − popularidad en NDCG@5 (−0,0009 a 0,0023; [[tab:m3-veredictos-modelado]]) incluye el 0.

*Costo de cómputo.* La red es el modelo más costoso por cualquier medida ([[tab:m3-presupuesto]], [[tab:m3-sintesis]]): 52 192 parámetros entrenables (unas 7 veces los 7 432 de la factorización y 52 veces los 1 000 de la popularidad; el 94,0 % son *embeddings* de id) y 100,08 s en total en CPU, de los cuales 38,47 s son de la búsqueda de 20 configuraciones y 61,62 s de las 30 corridas finales. La factorización tarda 29,06 s (16,01 s de búsqueda y 13,05 s de corridas), la popularidad 4,70 s y el aleatorio 4,53 s: la red tarda unas 3,4, 21 y 22 veces más, respectivamente. Con 1 066 interacciones de entrenamiento son unos 49 parámetros por interacción (unos 7 en la factorización). Los tiempos son de una sola ejecución y no se registró el hardware, así que sirven como orden de magnitud. Ese costo adicional no se tradujo en acierto.

*Interpretabilidad.* La popularidad es lo más interpretable: un conteo de entrenamiento por destino y la misma lista para todos, con los empates al azar. La factorización puntúa con $f = 4$ factores latentes por usuario y por destino que no tienen nombre ni se ligan a atributos: se explica cómo se calcula el puntaje, no por qué se recomienda un destino. La red es intermedia. Su torre de usuario es una MLP de las cinco preferencias (5 → 64 → 32), la misma que usa la aplicación para un perfil nuevo, y cada destino tiene un vector $v_i$ y un sesgo $b_i$ que se pueden inspeccionar; la proyección en dos dimensiones ([[fig:m3-embeddings-2d]]) muestra cinco grupos que coinciden con los cinco lugares, porque el tipo es su única variable de contenido. Pero esa legibilidad no se traduce en listas más sensatas: los usuarios 19 (sin historial) y 1, que declaran las mismas preferencias, reciben la misma lista de cinco Taj Mahal ([[tab:m3-ejemplos]]), y la lista cambia mucho con la semilla: en 4 de las 30, todos los usuarios de validación reciben el mismo destino en el primer puesto ([[tab:m3-red-diagnosticos]]).

*Cómo distingue la red dos copias del mismo lugar.* Los 1 000 destinos son 5 lugares repetidos 200 veces y la torre de destino solo ve el tipo, que es función del lugar. Dos destinos del mismo lugar (por ejemplo, dos «Taj Mahal») tienen entonces la misma parte de contenido y solo se distinguen por su *embedding* de id $E_I[k(i)]$ y por su sesgo $b_i$: las filas de $E_I$ arrancan en cero y se aprenden con muy pocas interacciones (un destino tiene a lo sumo 7 en todo el conjunto). Los 345 destinos sin interacciones de entrenamiento usan el índice 0 y tienen **el mismo $v_i$ y el mismo sesgo dentro de su lugar**: la red no puede distinguirlos entre sí. La red decide el lugar por contenido y la copia dentro del lugar casi solo por ruido de muestreo, y sus primeros destinos suelen ser del mismo lugar: el top-3 cubre 1,16 lugares distintos en promedio (2,44 en el aleatorio) y su acierto por lugar con $K = 3$ es 0,2308 frente a 0,4883 del azar ([[tab:m3-lugar-modelos]]). Esta explicación es coherente con el diseño y con esas medidas; la norma de los *embeddings* no se midió.

*Consecuencias para el negocio.*

- **Concentración de la demanda.** La red de la aplicación (semilla 0) pone el 49,9 % del top-5 en Taj Mahal, 2,61 veces su demanda de prueba, y nada en Jaipur City; y en las 30 semillas de la red algún lugar supera 1,5 veces su demanda observada, igual que con la popularidad (en ninguna semilla con la factorización ni con el aleatorio; [[tab:m3-reparto-lugar]] y [[tab:m3-holguras]]). El conjunto no trae capacidades físicas, así que no se puede decir si un lugar «se saturaría», pero seguir sin control las recomendaciones de la red llevaría a muchos clientes al mismo lugar.
- **Usuarios nuevos.** Ninguna estrategia se distingue del azar: el acierto@10 va de 0,0067 a 0,0123 frente a 0,0100 esperado, con un error muestral de 0,0099 por repetición ([[tab:m3-usuarios-nuevos-estrategias]]). La red sin id solo entrega 3 listas distintas. Recomendar «contenido + popularidad» es una decisión de diseño (coherencia con lo que el cliente declara y más cobertura que la popularidad sola), no un resultado medido. Lo único que la red hace y la factorización no puede es puntuar con un modelo entrenado a un cliente sin historial a partir de sus preferencias; esa capacidad no se tradujo en acierto, y la regla de contenido más popularidad hace algo parecido sin entrenar.
- **Campaña.** Promocionar Jaipur City a 200 usuarios daría 39,4 conversiones esperadas frente a 35,0 de un grupo al azar (4,4 más), pero el lift (0,022; IC 95 % de −0,066 a 0,110) incluye el 0 y el intervalo predictivo de las conversiones incrementales va de −17 a 29 ([[tab:m3-campana-resultados]]): los datos no permiten decir que el grupo elegido convierta más que uno al azar.
- **Lectura de conjunto.** Con estas medidas, el costo adicional de la red no se paga en acierto y su concentración, como la de la popularidad, es un riesgo. Si el producto saliera con datos reales, habría que volver a medir todo esto con ellos.

**Qué muestra el trabajo aunque la red no gane.** (i) *Comparación justa:* misma partición por usuario, con la huella SHA-256 `b35cd70b…58e8b8` en todos los resultados, 20 ensayos de búsqueda para la factorización y para la red, 30 semillas, número de parámetros y tiempo de cada modelo ([[tab:m3-presupuesto]]). (ii) *Partición sin fuga:* ninguna interacción de prueba entra al entrenamiento, y toda estadística sale solo del entrenamiento, con pruebas automáticas de fuga. (iii) *Piso aleatorio con esperado analítico*, que permite leer cada métrica contra lo que daría el azar. (iv) *Verificación:* al comprobar la pérdida de la factorización se detectó su colapso a la solución nula.

**Limitaciones.**

- **Datos generados.** Con 999 usuarios, 1 000 destinos y 1 998 interacciones, y como en las hipótesis H-M3-1 a H-M3-6 no se detectó ningún efecto del tamaño mínimo declarado, no se sabe si la red habría ganado con datos que sí tengan patrón: no se probó el método sobre datos con estructura conocida.
- **1 000 ids son 5 lugares.** `tipo`, `estado` y `mejor_epoca` son función del lugar, y los 999 usuarios tienen solo 3 combinaciones de preferencias.
- **Validación.** Solo tiene los 326 usuarios con 3 o más interacciones, cada uno con un único destino relevante, y se usó para la parada temprana y para la búsqueda de 20 ensayos: la selección es optimista (NDCG@5 de validación de 0,01015 para la factorización y de 0,006726 para la red, frente a 0,0024 y 0,0026 en prueba) y sesgada hacia el grupo «muchas».
- **Prueba.** Con 606 usuarios y un destino relevante por usuario, el error estándar del Recall@10 de una sola evaluación es de unas 4 milésimas (el promedio de 30 semillas tiene un error menor, pero el IC de la diferencia red − popularidad en NDCG@5 sigue incluyendo el 0): no se pueden detectar diferencias de ese tamaño. Además se usó una sola partición (semilla 2026): las 30 semillas varían el entrenamiento y los empates, no la partición.
- **La aplicación.** Exporta la red de la semilla 0. En los datos solo existen 3 combinaciones de preferencias, y el perfil nuevo permite elegir cualquiera de las cinco opciones de `Preferences`: para cualquier otra combinación, la red **extrapola**, como lo declara el aviso del contrato de la aplicación.
- **Usuarios nuevos y campaña.** La configuración de la red salió de una búsqueda que vio el entrenamiento y la validación de todos los usuarios, incluidos los «nuevos» simulados (nunca su prueba), y la tasa de la campaña se mide en validación, que también influyó en la parada temprana.

**Lista de aprendizajes.**

- **Una búsqueda puede elegir una solución degenerada sin que las métricas avisen.** La primera búsqueda de la factorización permitía $\lambda$ hasta 100 y eligió $X = Y = 0$ (factores del orden de 1e-23), con listas que salían del residuo numérico. Se detectó al verificar la pérdida. La condición $\lambda \ge (1 + \alpha)\,\sigma_{\max}$, con $\sigma_{\max} = 2{,}871$ y $\alpha \ge 1$ (cota 5,742), llevó a topar $\lambda$ en 5,0 y a una guarda de tres condiciones; hoy hay 0 ensayos degenerados.
- **Un piso aleatorio con esperado analítico evita leer ruido como mérito.** El aleatorio da Recall@10 0,0096 ± 0,0040 frente a un esperado de 0,0100, y valida el código de las métricas. La factorización (0,0105) y la popularidad (0,0069) parecen muy distintas, pero su diferencia (0,0036) es menor que su error estándar binomial (0,0053, suponiendo independencia).
- **La desviación entre semillas no es el error de la prueba.** La desviación del Recall@10 de la red es 0,0034, pero su error estándar por los 606 usuarios es 0,0040, y ninguna diferencia de Recall@5 o Recall@10 de la red con las referencias se distingue de 0 (la mayor, frente a la popularidad: 0,55 errores estándar binomiales; en NDCG@5 el IC de esa diferencia incluye el 0). Reportar 30 semillas no basta cuando hay pocos aciertos.
- **Fijar el efecto mínimo y reportar su sensibilidad.** H-M3-7 es «confirmada» con un mínimo de 0,003 y «no concluyente» con 0,001; la red gana en 24 de 30 semillas, pero por 0,00095. El mínimo se fijó el 29-nov con los resultados de prueba de la red ya conocidos (anclado al azar analítico, no a esos resultados), y por eso se reporta también el criterio propio de la hipótesis.
- **La concentración de la red explica su acierto por lugar bajo el azar.** Su top-3 cubre 1,16 lugares distintos (2,44 el aleatorio) y en 85,0 % de los pares (semilla, usuario) los tres destinos son de un solo lugar; con el mismo número de lugares, acierta lo que acertaría el azar (diferencia −0,0005). El HHI@1 de la red va de 0,2221 a 0,9901 entre semillas: la media no basta.
- **Los destinos fríos son un tercio de la prueba y ningún modelo los recomienda.** Son 345 de los 1 000 destinos (34,5 %) y el objetivo de 205 de los 606 usuarios de prueba (33,8 %). La popularidad (techo de acierto 0,6617), la factorización y la red nunca ponen uno en su lista; la red les da puntaje por su tipo y (medido con la semilla 0) superan a muchos destinos con entrenamiento, pero ninguno entra al top-10 en las 30 semillas. Sin contenido más rico o sin exploración, un tercio de la evaluación no tiene señal.
- **Una sola semilla no representa a la red.** En 4 de las 30 semillas (8, 10, 13 y 16) todos los usuarios de validación reciben el mismo top-1, y en promedio el 0,5562 de ellos lo comparte (de 0,3344 a 1,0000). La aplicación y la campaña usan la semilla 0 (fracción 0,3436; 133 listas top-10 distintas), que no es una de esas cuatro.
- **La validación sobrestima.** El mejor ensayo de la red acierta 4 de 326 usuarios (NDCG@5 de 0,006726) y la curva de validación se mueve en saltos de uno o dos aciertos; en prueba, con 30 semillas, el NDCG@5 es 0,0026. El máximo de 20 ensayos ruidosos es optimista por construcción.
- **El descriptivo anticipó el resultado.** La concentración de las interacciones es la del azar (Gini 0,383 frente a 0,386), la popularidad de la fuente no se relaciona con ellas ($\rho = -0{,}011$) y las preferencias elevan la coincidencia con el tipo solo 0,023 (mínimo declarado, 0,050). Con esos datos, que todos los modelos queden en el azar era lo esperable, y diferencias de menos de dos aciertos sobre 606 usuarios (la de la popularidad con el azar en Recall@10: 0,0031 × 606 ≈ 1,9) no son hallazgos.
- **El perfil nuevo se reduce a pocas listas.** La red sin id entrega 3 listas distintas en 100 usuarios (una por combinación de preferencias) y una cobertura@10 de 0,0219, frente a 0,0674 de «contenido + popularidad» y 0,0173 de la popularidad. Personalizar con 3 combinaciones de preferencias es repartir a los clientes en 3 grupos.
- **El promedio esconde el caso malo.** La sobrecarga media por lugar de la red (de 0,25 a 1,33) parece moderada, pero en cuatro de los cinco lugares hay una semilla con todo el top-5 en ese lugar, y en el 100 % de las semillas algún lugar supera 1,5 veces su demanda.
- **Medir antes de afirmar.** La idea de que el acierto por lugar era trivial porque el historial ya traería el lugar no se sostuvo: 204 de 606 usuarios de prueba (33,7 %) tienen otro id del mismo lugar en su historial conocido, frente a 198,0 esperados por azar con 5 lugares.
