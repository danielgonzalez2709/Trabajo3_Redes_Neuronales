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

El detalle de esta subsección (unidad de observación, densidad, frecuencias de calificación y licencia) está en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

#### Diccionario y calidad

**La fuente no documenta ninguna columna**: la revisión de los metadatos de Kaggle encontró 0 columnas documentadas y solo una descripción narrativa de cada componente. Por eso el significado de **cada** variable aparece en el
diccionario como «no documentado por la fuente», y la correspondencia entre archivos y componentes de la descripción es inferencia nuestra. La [[tab:m3-diccionario]] lista las variables y el nombre con
que pasan a los archivos procesados.

**Faltantes y duplicados.** Las tres tablas procesadas no tienen filas duplicadas por clave ni faltantes, salvo `fecha_visita`, que
no existe en las reseñas: 999 de 1 998 interacciones (50,0 %) no la tienen, y las demás toman 3 valores distintos.

Las inconsistencias del diccionario son seis: 1 000 ids para 5 lugares, `Type` sin «mountain», `VisitDate` con 3 valores, `ReviewText` con 3 valores, vocabularios distintos de `Preferences` y `Type`, y una licencia con declaraciones distintas. `Name`, `Email` y `ReviewText` no pasan a lo procesado (D6). El diccionario completo y el detalle de cada inconsistencia están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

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

Las figuras y tablas de las calificaciones por origen están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

#### Estructura y heterogeneidad

Para medir la concentración se usan el Gini, el HHI y la cuota del 10 % y del 20 % más popular; sus definiciones están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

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

Se llama «pocas» a **1 o 2 interacciones** y «muchas» a 3 o más; los usuarios con 0 interacciones no son un grupo evaluable y se reportan aparte.

Con el umbral elegido, **532 usuarios (53,3 % de los 999, o 62,0 % de los 858 que aparecen en alguna interacción)** tienen pocas interacciones. Es la mayoría: un recomendador colaborativo tendrá poca información
sobre más de la mitad de los usuarios. El umbral es una decisión nuestra (D12): con `pocas_max` entre 1 y 4, «pocas» va del 25,2 % al 80,7 % de los usuarios.

La curva de Lorenz y la sensibilidad del umbral de «pocas interacciones» están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

#### Hipótesis explícitas

Se formulan nueve hipótesis sobre qué explica las preferencias y cómo se comportarán los modelos. Las seis primeras se prueban aquí
con los datos; las tres últimas se cerraron al modelar, en la subsección «Evaluación y preguntas de negocio». Los enunciados, justificaciones y evidencias esperadas están en la [[tab:m3-hipotesis]].

**Criterio de veredicto (convención nuestra).** Se aplica a las 10 pruebas confirmatorias de H-M3-1 a H-M3-6, con ajuste de Holm y $\alpha = 0{,}05$. «Refutada» significa que el efecto es compatible con cero y que se excluye un efecto del tamaño mínimo declarado, no que se haya demostrado que no existe ningún efecto; y «no concluyente» significa que los datos no permiten ni confirmar ni descartar un efecto de ese tamaño.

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

**H-M3-1.** La tasa de coincidencia observada es 0,423 (846 de 1 998 interacciones), frente a una línea base de azar exacta de 0,400; la diferencia es 0,023 y el p ajustado por Holm es 0,200. Con estos datos no se puede ni afirmar que las preferencias expliquen el tipo ni descartar un efecto del tamaño mínimo: la hipótesis queda **no concluyente**, y el resultado está marcado «en el límite», de modo que no debe leerse como hallazgo.

**H-M3-2 a H-M3-6.** H-M3-2, H-M3-3, H-M3-5 y H-M3-6 se refutan y H-M3-4 queda no concluyente: la popularidad de la fuente no acompaña a la demanda (ρ de Spearman = −0,011), no se detectó asociación de la demografía con el tipo de destino, la concentración no supera a la del azar y reseñas e historial no difieren en más que un efecto pequeño. Todo esto vale para estos datos generados, no para turistas reales.

Las hipótesis completas ([[tab:m3-hipotesis]]), el método del p y los resultados de las 10 pruebas ([[tab:m3-pruebas]]) están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

#### Implicaciones para el modelado

De las cinco implicaciones para el modelado, (a) la partición por usuario (D3), (c) las variables de contenido disponibles (D2) y (d) que los 1 000 ids son 5 lugares están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle); aquí van (b) y (e).

**(b) Negativos: uniformes frente a por popularidad.** Un muestreo de negativos por popularidad tiene sentido si unos pocos destinos
concentran las interacciones: así los negativos «difíciles» son los populares que el usuario no tocó. Aquí la concentración **no supera
a la del azar**: Gini 0,383 frente a 0,386 y cuota del 10 % más popular 0,236 frente a 0,238 a nivel de `destino_id`
([[tab:m3-concentracion]]), y la popularidad de la fuente tiene ρ = −0,011 con las interacciones. Por lo tanto, muestrear negativos
por popularidad (sea por conteo de entrenamiento o por `Popularity`) es de esperar que aporte poco frente a hacerlo de forma uniforme: la «popularidad» que
un modelo estimaría con 1 066 interacciones de entrenamiento sería sobre todo ruido de muestreo. La elección debe justificarse con
esta medida y no con la intuición de que los datos de consumo suelen ser de cola larga.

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

**Una sola partición para todos los modelos (D8).** La partición se calcula una vez y se guarda en la columna `split`, con su huella SHA-256. **Cómo se usa cada conjunto (D9):** la validación sirve solo para elegir hiperparámetros y para parar el entrenamiento, y los modelos finales se entrenan solo con entrenamiento y se evalúan una vez en prueba. **Qué se ordena al evaluar (D10):** para cada usuario, todos los destinos del catálogo excepto los que ya conoce.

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

Se midieron dos hechos sobre la partición, los destinos fríos y la coincidencia de lugar con el historial conocido ([[tab:m3-particion-diagnosticos]]).

Dos consecuencias para leer los resultados. Primera, un tercio de la prueba (destinos fríos) no tiene señal en las interacciones
de entrenamiento. Segunda, todo acierto por lugar debe compararse con su línea base del azar, y la métrica principal es la de
`destino_id`.

Como la validación solo tiene usuarios de «muchas», los hiperparámetros se eligen con ese grupo: es un sesgo de selección que hay
que tener en cuenta al comparar los grupos «pocas» y «muchas» en prueba.

El detalle de la partición (D8 a D10 y los diagnósticos) está en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

### Métricas de evaluación

El enunciado pide métricas @K, cobertura del catálogo, concentración de las recomendaciones y desempeño por grupo de actividad.
Esta subsección define cada una con la misma fórmula que usa el código; los resultados se leen en «Modelos de referencia». Los
candidatos de cada usuario y la partición son los de la subsección «Partición».

Las métricas por usuario son Acierto@$K$, Precision@$K$, Recall@$K$ y NDCG@$K$ binario, y se promedian sobre los usuarios evaluados en cada una de las 30 semillas; la cobertura, las exposiciones y su concentración (Gini y HHI) se calculan sobre todas las listas de una corrida. Las fórmulas están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

**Con un único relevante.** Como cada usuario de prueba tiene exactamente un destino relevante, las fórmulas generales se
simplifican: $\text{Recall@}K(u) = \text{Acierto@}K(u)$, $\text{Precision@}K(u) = \text{Acierto@}K(u)/K$ e $\text{IDCG@}K(u) = 1$.
Por eso Precision@$K$ **tiene techo $1/K$** (0,1 con $K = 10$, aunque el usuario acierte siempre) y Recall@$K$ coincide con el
acierto. Siguen siendo tres métricas porque las fórmulas generales son las del enunciado y el módulo no cambia si algún día hay más
de un relevante. Con un relevante en el rango $r_u$, NDCG@$K$ vale $1/\log_2(r_u+1)$ si $r_u \le K$ y 0 si no (por ejemplo, 1 en el
rango 1, 0,631 en el 2, 0,387 en el 5 y 0,289 en el 10).

El acierto por lugar se calcula para $K = 1$ y $K = 3$ y **siempre junto a su línea base del azar**, porque con 5 lugares acertar uno por casualidad es fácil. El recomendador aleatorio es el piso, con valores esperados de forma cerrada: una métrica cercana a su esperado aleatorio no muestra nada que el azar no explique.

**Valores de $K$.** $K \in \{1, 3, 5, 10\}$ (`evaluacion.k`, D12); $K = 5$ es el valor por defecto del caso de uso (el que muestra la
aplicación) y $K = 10$ es el máximo del contrato.

**Resultados por grupo de actividad.** El grupo de un usuario se define con el **total** de sus interacciones (entrenamiento,
validación y prueba): «pocas» es 1 a 2 y «muchas» es 3 o más (véase «Partición»). Se reporta cada métrica por grupo, con los
usuarios de prueba de cada uno (280 y 326), **solo para estratificar**: el grupo no es entrada de ningún modelo. La cobertura por grupo no se reporta: se calcula solo con las listas de ese grupo y no es comparable con la global. La validación solo tiene usuarios de «muchas», así que los hiperparámetros de la factorización y de la red se eligieron con ese grupo.

Las fórmulas, la notación, la concentración alcanzable y los esperados del aleatorio están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

### Modelos de referencia

El enunciado pide comparar la red con al menos dos modelos de referencia bajo el mismo preprocesamiento y la misma partición. Los tres
de esta subsección usan la partición única (huella `b35cd70b…58e8b8`, la misma en todos los resultados),
se ajustan **solo con entrenamiento**, se evalúan una vez en prueba con las 30 semillas $0, \dots, 29$ (`semillas.base_seed` =
0 y `semillas.n` = 30) y reciben los mismos candidatos. La [[tab:m3-presupuesto]] resume su presupuesto y su costo.

**Popularidad (D11 a).** El puntaje es el conteo de interacciones del destino en entrenamiento, igual para todos los usuarios; los empates se rompen al azar. La columna `popularidad` de la fuente no se usa (H-M3-3, ρ de Spearman = −0,011). Reporta 1 000 parámetros.

**Factorización de matrices implícita por ALS (D11 b).** Sigue la formulación de Hu, Koren y Volinsky (2008) para retroalimentación implícita: cada usuario y cada destino tiene un factor, el modelo minimiza una pérdida de mínimos cuadrados con confianza sobre todos los pares usuario × destino más una regularización $\lambda$, y se resuelve por mínimos cuadrados alternados con actualizaciones cerradas. Tiene 7 432 parámetros (6 052 con datos) con $f = 4$.

**Aleatorio.** Piso de referencia: el top-$K$ entre los candidatos es un subconjunto uniforme sin reemplazo. No estima nada (0 parámetros) y su valor esperado es analítico.

**Búsqueda declarada (comparación justa).** Solo la factorización tiene hiperparámetros que buscar. Se usa Optuna con el muestreador
TPE (semilla 2026), **20 ensayos** (el mismo presupuesto de la red, núcleo §6) y por objetivo el **NDCG@5 medio en
validación** (326 usuarios, candidatos = catálogo menos entrenamiento). Cada ensayo ajusta el modelo solo con entrenamiento, y en
todos el modelo y el desempate usan la misma semilla de corrida (la semilla 0), así que solo cambian los hiperparámetros. La
búsqueda no lee prueba. El espacio es elección del equipo, no de la literatura ([[tab:m3-hpo-espacio]]). Popularidad y aleatorio
tienen 0 hiperparámetros y 1 configuración. Recuérdese el sesgo anotado en «Partición»: como la
validación solo contiene usuarios de «muchas», la configuración elegida optimiza para ese grupo.

<!-- TODO(cita): Optuna y el muestreador TPE necesitan referencia verificada en blog/references.bib (JJ-9). -->

**Por qué se acota $\lambda$: la solución nula.** En una primera corrida el espacio permitía $\lambda$ hasta 100 y la búsqueda eligió la solución nula $X = Y = 0$; sus listas salían del residuo numérico y no de lo aprendido. Se detectó al verificar la pérdida de los factores. Por eso el tope de $\lambda$ es **5,0**, por debajo de 5,742, y un ajuste se marca como degenerado con una guarda de tres condiciones; en la búsqueda actual hay 0 ensayos degenerados. La mejor configuración (ensayo 19) tiene $f = 4$, $\lambda = 0{,}002104$, $\alpha = 1{,}485$ y 9 barridos, con NDCG@5 de validación de 0,01015.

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

Los resultados por K ([[tab:m3-resultados-k]]), el detalle por grupo de actividad ([[tab:m3-resultados-grupo]]), la concentración de las exposiciones y el acierto por lugar ([[tab:m3-exposiciones]]) y los destinos fríos ([[tab:m3-frios-modelos]]) están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

**Lectura de los resultados.** Todo lo que sigue es interpretación nuestra de las tablas; los errores estándar y las multiplicaciones por el número de usuarios son cálculos propios con las medias entre semillas, no cifras de un archivo de resultados.

1. **Los tres modelos quedan en torno al piso del azar.** En Recall@10 la factorización alcanza 0,0105, el aleatorio 0,0096 y el
   esperado del aleatorio es 0,0100; la popularidad, 0,0069. En NDCG@10 las medias son 0,0043, 0,0044 y 0,0028 frente a un esperado
   de 0,0046. En Recall@$K$ la factorización queda por debajo del esperado con $K = 1, 3, 5$ (por 0,0003, 0,0009 y 0,0006) y por
   encima con $K = 10$ (por 0,0005); la popularidad queda por debajo en los cuatro $K$ (por 0,0010, 0,0013, 0,0017 y 0,0031). La mayor
   diferencia con el esperado **en Recall@$K$** de la [[tab:m3-resultados-k]] es la de la popularidad con $K = 10$ (0,0069 frente a 0,0100) y equivale a
   **menos de dos aciertos** sobre 606 usuarios (0,0031 × 606 ≈ 1,9); las demás son de un acierto o menos (la popularidad con
   $K = 5$, ≈ 1,0). Como Precision@$K$ tiene techo $1/K$ y su esperado es 0,001, lo que se ve es el mismo hecho: acertar con un
   destino de 1 000 por casualidad ocurre rara vez.

2. **La desviación entre semillas no es la incertidumbre de la prueba.** Recoge solo lo que cambia con la semilla, con la prueba fija; **no** recoge que los 606 usuarios de prueba son una muestra. Con estos datos **no se puede decir que algún modelo supere o quede por debajo del azar**, ni ordenar la factorización y la popularidad entre sí: ninguna diferencia de Recall@5 o Recall@10 entre modelos o con el esperado supera su error estándar.

3. **Lo que ya sabíamos del descriptivo.** El descriptivo mostró que las interacciones se parecen a un reparto uniforme al azar: la
   concentración no supera a la del azar y la popularidad de la fuente no se relaciona con ellas. Una popularidad calculada con
   1 066 interacciones de entrenamiento sería sobre todo ruido de muestreo, y una factorización con 858 usuarios y esas mismas
   interacciones tiene poco que aprender. Los resultados son los esperables de ese hecho, y las medias del aleatorio coinciden con su
   esperado analítico dentro de la desviación entre semillas. Esto no se contrastó con una corrida sobre datos que sí tengan estructura, y vale para estos datos generados, no para turistas reales.

5. **Los destinos fríos no explican el resultado.** La popularidad no puede acertar el tercio de usuarios con objetivo frío (techo 0,6617), pero entre los 401 con objetivo no frío su acierto con $K = 10$ es 0,0105, muy por debajo de ese techo y del mismo orden que el del aleatorio en ese subgrupo (0,0101).

6. **Concentración.** Frente a los máximos alcanzables de la [[tab:m3-exposiciones]], la popularidad está casi en el tope con $K = 5$ (Gini 0,9949, máximo 0,995; HHI 0,1972, máximo 0,200); la factorización queda en medio (con $K = 5$, Gini 0,9694, HHI 0,0305 y cobertura 0,0677) y el aleatorio, que no tiene criterio, expone casi todo el catálogo (cobertura 0,9523 con $K = 5$).

7. **Costo.** La factorización cuesta 7 432 parámetros (6 052 con datos) y 29,06 s en total, frente a 1 000 parámetros y 4,70 s de la popularidad. Su valor de validación (NDCG@5 = 0,01015) es mayor que su NDCG@5 en prueba (0,0024 ± 0,0015), pero es de una sola semilla, de otra población y el máximo de 20 ensayos, así que es optimista por la propia selección.

Estos resultados son solo de los tres modelos de referencia: la red se describe y se evalúa en la subsección siguiente, y ninguna de las hipótesis H-M3-7 a H-M3-9 se cierra aquí (se cierran en «Evaluación y preguntas de negocio»).

La formulación completa de la factorización, la derivación de la cota de $\lambda$, la guarda y el espacio de búsqueda están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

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

**Entradas.** La torre de usuario recibe solo sus preferencias (cinco, en one-hot) y la de destino solo el `tipo`; ninguna popularidad entra a la red. El índice 0 de los *embeddings* de id significa «**sin id**»: lo reciben los destinos fríos, los usuarios sin interacciones de entrenamiento y los perfiles nuevos.

**Parámetros.** La red elegida tiene 52 192 parámetros entrenables: 3 121 en las capas lineales de las dos torres (384 + 2 080 en la
de usuario y 96 + 561 en la de destino) y 49 071 en los *embeddings* de id (27 456 de usuario y 21 615 de destino), es decir, el
94,0 % del total.

**Pérdidas derivadas de su modelo probabilístico.** Se entrena con un minilote de positivos de entrenamiento y, para cada uno, $m$ destinos **negativos** muestreados uniformemente entre los que el usuario no tiene en entrenamiento. La búsqueda decide entre dos pérdidas, la entropía cruzada binaria (BCE) con negativos muestreados y la preferencia por pares (BPR); no son equivalentes, porque la BPR solo mira **diferencias** entre puntajes y la BCE fija además el nivel absoluto del puntaje.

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

**Búsqueda de hiperparámetros y entrenamiento.**

La búsqueda usa Optuna con el muestreador TPE (semilla 2026), **20 ensayos** (el mismo presupuesto que la factorización, núcleo
§6) y por objetivo el **NDCG@5 medio en validación** (326 usuarios, candidatos = catálogo menos entrenamiento). Cada ensayo entrena
solo con entrenamiento, usa validación únicamente para la parada temprana y se evalúa con los pesos de su mejor época; la búsqueda
no lee prueba. Se buscan 12 hiperparámetros ([[tab:m3-hpo-red]]) en 20 ensayos, de modo que el espacio se explora poco; el
espacio es elección del equipo, no de la literatura. En los 20 ensayos hay 0 degenerados. La búsqueda tarda **38,47 s** en CPU. La
[[fig:m3-busqueda]] muestra el desempeño de cada ensayo junto con el de la factorización.

**Entrenamiento y parada temprana.** Se optimiza con Adam, con *weight decay* $\lambda$ (L2 acoplado al gradiente) y *dropout* en
las capas ocultas; la fundamentación de estas piezas es común a los tres módulos y no se desarrolla aquí. La parada temprana
mira el NDCG@5 de validación con **paciencia de 10 épocas** (`entrenamiento.paciencia`), se queda con los pesos de la mejor época
y detiene el entrenamiento 10 épocas después. La [[fig:m3-red-curvas]] muestra una corrida (la semilla 0).

En la semilla 0, la pérdida BCE de **entrenamiento** baja de 0,6421 (época 1) a 0,6190 (época 20), mientras la de **validación** no baja (de 0,6384 a 0,6420); el NDCG@5 de validación sube hasta 0,006726 en la **época 10** y la **parada** ocurre en la época 20.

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

**Lectura frente al error muestral.** Las desviaciones de la tabla recogen solo lo que cambia con la semilla, con la prueba fija; no recogen que los 606 usuarios de prueba son una muestra. **Ninguna diferencia de Recall@5 o Recall@10 de la red con las referencias o con el esperado supera su error estándar**; la mayor, frente a la popularidad en Recall@10, es de 0,55 errores estándar. La pregunta «¿qué aportó la red?» se responde en «Discusión y aprendizajes de M3».

La red es el modelo más costoso: 52 192 parámetros frente a 7 432 de la factorización y 100,08 s en total (38,47 s de búsqueda y
61,62 s de las 30 corridas finales), unas 3,4 veces los 29,06 s de la factorización. Su cobertura@10 es 0,0284, parecida a la de
la popularidad (0,0250) y muy lejos de la del aleatorio (0,9974): entre todas sus listas aparece una fracción pequeña del catálogo.

**Destinos fríos.** Como la popularidad y la factorización, la red **no acierta ningún objetivo frío** y **no mete ningún destino frío en sus listas**.

**Acierto por lugar.** Con $K = 1$ la red acierta el lugar en 0,1982 ± 0,0133 (línea base del azar, 0,2000) y con $K = 3$ en
**0,2308 ± 0,0457**, frente a una línea base del azar de 0,4883, que alcanzan el aleatorio (0,4876) y la factorización (0,5063).
Con $K = 3$ la red queda 0,2575 por debajo de la línea base, unos 12,7 errores estándar (0,0203), a diferencia de las demás
comparaciones de esta subsección. Esto es coherente con que las 3 recomendaciones de la red suelan ser de un mismo lugar, que se mide en «Evaluación y preguntas de negocio» (top-3 con 1,16 lugares distintos en promedio).

**Diagnósticos de la red.** Ninguna de las 30 semillas es degenerada. Pero **en 4 de las 30 semillas (8, 10, 13 y 16) todos los usuarios de validación reciben el mismo top-1**, y en promedio solo el 20,3 % de la varianza de los puntajes es interacción usuario × destino ([[tab:m3-red-diagnosticos]]).

La respuesta a si la red aporta algo frente a las referencias está en «Discusión y aprendizajes de M3»; las hipótesis H-M3-7 a H-M3-9 se cierran en «Evaluación y preguntas de negocio». Todo lo anterior vale para estos datos generados, no para turistas reales.

La arquitectura en detalle, las derivaciones de las pérdidas, el espacio de búsqueda, las curvas de aprendizaje, el mejor y el peor valor por semilla y los diagnósticos de la red están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

### Evaluación y preguntas de negocio

Esta subsección evalúa los cuatro modelos en función de $K$, mide qué tan concentradas y variadas son sus recomendaciones, mira el acierto por lugar, muestra cinco usuarios concretos, proyecta los *embeddings* de los destinos, responde las tres preguntas de negocio del enunciado y cierra H-M3-7, H-M3-8 y H-M3-9. Todo usa la partición única, los mismos candidatos y las 30 semillas; la pregunta de usuarios nuevos reajusta los modelos con un entrenamiento reducido y las demás leen lo ya guardado. Los datos son generados: lo que sigue describe cómo se comportan los métodos sobre este conjunto, no cómo se comportarían turistas reales. Las cinco piezas de negocio son baratas de calcular: la simulación de usuarios nuevos fue la más lenta (30 repeticiones con reajuste de los modelos; menos de un minuto en CPU) y cada una de las otras tardó pocos segundos (menos de 4 s). <!-- fuente: tiempo_s de usuarios_nuevos.json, concentracion.json, campana.json, usuarios_ejemplo.json e hipotesis_modelado.json; tiempos de una sola ejecución -->

**Métricas en función de K.**

La [[fig:m3-metricas-k]] muestra Precision@$K$, Recall@$K$ y NDCG@$K$ de los cuatro modelos con $K \in \{1, 3, 5, 10\}$ y el esperado analítico del azar. Las cifras de popularidad, factorización y aleatorio están en la [[tab:m3-resultados-k]] y las de la red con $K = 5$ y $K = 10$, en la [[tab:m3-resultados-red]].

::: figura m3-metricas-k
Título: Precision, Recall y NDCG en función de K en prueba para los cuatro modelos (media ± desviación entre 30 semillas) y esperado analítico del azar
Fuente: Elaboración propia a partir de results/data/m3/metricas_por_k.json (las mismas cifras de results/data/m3/summary.json, `modelos.<modelo>.metricas` y `linea_base_aleatoria_analitica.global`); datos generados de [@mehra2024].
![Tres paneles con Precision, Recall y NDCG en prueba para K igual a 1, 3, 5 y 10, con una curva por modelo (popularidad, factorización, aleatorio y red), barras de una desviación entre semillas y una línea discontinua con el esperado del azar](figures/m3/metricas_k_m3.png)
:::

Ningún modelo se despega del azar con ningún $K$ (lectura nuestra de la comparación de las medias con el esperado, no una prueba).

**Concentración y cobertura de las recomendaciones.**

La [[fig:m3-concentracion-cobertura]] muestra la cobertura por $K$ y dónde caen las exposiciones del top-5 según cuántas interacciones de entrenamiento tiene cada destino; la [[tab:m3-concentracion-modelos]] da las cifras con $K = 5$ y $K = 1$.

::: figura m3-concentracion-cobertura
Título: Cobertura@K de los cuatro modelos y cuota de las exposiciones del top-5 según las interacciones de entrenamiento de cada destino
Fuente: Elaboración propia a partir de results/data/m3/negocio/concentracion.json (`por_modelo.<modelo>.k.<K>.cobertura` y `cuota_por_grupo_popularidad`; `grupos_popularidad`); 606 usuarios de prueba y 30 semillas; datos generados de [@mehra2024].
![Panel (a): barras de la cobertura del catálogo por K y modelo; panel (b): cuota de las exposiciones del top-5 por grupo de popularidad de entrenamiento (0, 1, 2, 3, 4 y 5 o más interacciones) frente a la fracción del catálogo en cada grupo](figures/m3/concentracion_m3.png)
:::

Con $K = 5$ la popularidad está en el tope alcanzable (Gini 0,9949, HHI 0,1972); la factorización queda en medio (cobertura 0,0677) y el aleatorio reparte como el catálogo (cobertura 0,9523). La red es **más concentrada que la factorización** (Gini 0,9904 frente a 0,9694, HHI 0,1081 frente a 0,0305 y cobertura 0,0160 frente a 0,0677), pero **la media esconde una dispersión grande entre semillas**. Los destinos sin ninguna interacción en entrenamiento no reciben **ninguna** exposición con la popularidad, la factorización ni la red.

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

**La caída de la red por debajo del azar se explica entera por su concentración en un lugar, sin que haya habilidad (ni desventaja) por lugar**: lo que cambia el promedio es en cuántos lugares reparte la lista, no qué lugares elige.

**Cinco usuarios de ejemplo.**

La [[tab:m3-ejemplos]] muestra cinco usuarios elegidos por roles, con las listas de la red de la aplicación (semilla 0) y de la mejor referencia, que es la factorización. Con cinco destinos por lista y cinco usuarios, **nada de lo que sigue permite comparar modelos**: son ilustraciones de lo que ya se midió en agregado.

**Proyección 2D de los embeddings de destinos.**

La [[fig:m3-embeddings-2d]] proyecta a dos dimensiones los vectores $v_i$ de la torre de destino de la red de la aplicación (semilla 0). Salen **cinco grupos y coinciden con los cinco lugares**: el contenido que ve la red separa lugares, no destinos.

**Usuarios nuevos.**

**Ninguna estrategia se distingue del azar en exactitud (acierto@K y NDCG@K) con estos datos, así que la exactitud no decide; se recomienda «contenido + popularidad» como decisión de diseño, no como resultado medido: es coherente con lo que el cliente declara y reparte mejor la demanda (más cobertura que la popularidad sola).** El acierto@10 de las cuatro queda entre 0,0067 y 0,0123 frente a 0,0100 esperado, con un error muestral binomial de 0,0099 por repetición de 100 usuarios.

La [[fig:m3-usuarios-nuevos]] y la [[tab:m3-usuarios-nuevos-estrategias]] dan los resultados de las 30 repeticiones. La red sin id entrega **3 listas distintas** en los 100 usuarios, mientras que la popularidad y el contenido entregan 100 porque desempatan al azar.

::: figura m3-usuarios-nuevos
Título: Usuarios nuevos simulados: acierto@10 y NDCG@10 de las cuatro estrategias en 30 repeticiones, con el esperado del azar y el error muestral de una repetición
Fuente: Elaboración propia a partir de results/data/m3/negocio/usuarios_nuevos.json (`por_repeticion[*].estrategias`, `estrategias`, `azar_analitico` y `error_muestral_binomial`); datos generados de [@mehra2024].
![Dos paneles con un punto por repetición para popularidad, red con índice de id 0, contenido más popularidad y aleatorio: acierto@10 con una banda gris de más o menos el error muestral de una repetición alrededor del esperado 0,0100, y NDCG@10 con su esperado 0,0045; rombos con la media y barras de una desviación](figures/m3/usuarios_nuevos_m3.png)
:::

**Qué se recomienda: una decisión de diseño.** La exactitud no decide entre las cuatro, así que la elección no es un resultado medido y se dice como tal. Se elige **«contenido + popularidad»** por dos razones: es coherente con lo que el cliente declara al registrarse (sus listas solo traen destinos de los tipos que dijo preferir y se explican con eso) y reparte mejor la demanda que la popularidad sola (cobertura@10 de 0,0674 frente a 0,0173, lo único medido en esta lista); además no necesita entrenar una red. Su costo es que reparte sus listas en pocos lugares (acierto por lugar con $K = 3$ por debajo del azar), cosa inherente a mostrar solo lo que el cliente dice preferir. La popularidad es la más simple, pero reparte sus listas en muy pocos destinos (cobertura@10 de 0,0173 aquí y, con el entrenamiento completo, casi todas sus exposiciones del top-5 en 5 destinos; véase «Concentración de la demanda»). La red cuesta más de ajustar y, sin id, entrega solo tres listas. No se afirma ninguna ventaja de exactitud de ninguna de ellas.

**Concentración de la demanda.**

**Sí, con la popularidad y con la red de la aplicación; con la factorización depende de la holgura que se acepte (algún lugar supera 1,2 veces su demanda observada en algo más de la mitad de las semillas y 1,5 veces en ninguna), y con el aleatorio no.** Si la empresa mostrara las listas de la popularidad, dos lugares recibirían cerca del 40 % de las exposiciones cada uno (Jaipur City, 39,8 %, y Kerala Backwaters, 39,7 %; 1,96 y 1,85 veces su demanda observada en prueba) y Goa Beaches y Leh Ladakh casi nada. Con la red de la aplicación (la semilla 0, el modelo que sirve la app), con $K = 5$ el 49,9 % de los top-5 iría a Taj Mahal (2,61 veces su demanda de prueba; 2,41 frente a la de entrenamiento) y ninguno a Jaipur City, y con $K = 1$ el 48,0 % (2,51 veces). La factorización reparte, en media, entre 0,87 y 1,10 veces la demanda observada de cada lugar, pero la media esconde lo que pasa en cada semilla ([[tab:m3-holguras]]).

La [[tab:m3-reparto-lugar]] da el reparto por lugar con $K = 5$ y la [[tab:m3-holguras]] cuántas semillas superarían una capacidad supuesta; cómo se mide (D27) y los supuestos están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

**Campaña.**

**Se promovería Jaipur City a un grupo de 200 usuarios (el 20 % de los 999 con mayor puntaje para ese lugar), con 39,4 conversiones esperadas frente a 35,0 de un grupo al azar de 200 usuarios, una diferencia de 4,4 que los datos de validación no permiten distinguir de cero** (lift de 0,022 en la tasa, IC 95 % de −0,066 a 0,110).

**El lugar (D28).** Se promociona el lugar que la red de la aplicación **menos recomienda frente a su demanda de entrenamiento**; sale Jaipur City (0,00), y también con el promedio de las 30 semillas (0,27). El criterio usa solo las listas de la red y el entrenamiento: **no usa tasas de conversión de validación ni etiquetas de prueba**. La tasa se mide en los 326 usuarios de **validación** (intervalo de Wilson al 95 %), y el intervalo predictivo suma la variación binomial de 200 usuarios a la incertidumbre de la tasa. La [[tab:m3-campana-resultados]] y la [[fig:m3-campana]] dan los resultados.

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

**Lectura.** Con los 66 usuarios del grupo en validación, la tasa del grupo objetivo (0,197) es algo mayor que la tasa base (0,175), pero el IC del lift (−0,066 a 0,110) **incluye el 0**: la estimación es compatible con que el grupo no convierta más que uno al azar. En conversiones, el IC 95 % del valor esperado del grupo objetivo va de 23,8 a 61,7 y el del grupo al azar de 27,5 a 44,0; pero lo que una campaña real obtendría de un grupo de 200 usuarios varía más: el intervalo predictivo 95 % es de 20 a 64 conversiones para el grupo objetivo y de 23 a 49 para uno al azar, y el de las conversiones incrementales (con los grupos anidados) va de −17 a 29, y el IC 95 % del valor esperado de la diferencia, de −10,9 a 22,9; es decir que una campaña dirigida podría rendir tanto menos como más que una al azar (lectura nuestra del intervalo). **Comprobación en prueba (chequeo secundario; no es la estimación):** el 20 % superior de los 606 usuarios de prueba (122 usuarios) convierte a 0,246 frente a una tasa base de 0,203; apunta en la misma dirección que la estimación, pero, como los grupos están anidados (el grupo es parte de la población), no es una prueba independiente de ventaja y solo se usa para verificar que el procedimiento no se contradice.

Los supuestos (conversión = la siguiente interacción del usuario es con ese lugar, la campaña no tiene efecto propio y los datos son generados) están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

**Veredicto de H-M3-7, H-M3-8 y H-M3-9.**

Las tres hipótesis que el análisis descriptivo dejó abiertas se cierran con la **misma regla de veredicto** de H-M3-1 a H-M3-6 (efecto mínimo 0,003, que es aproximadamente el NDCG@5 esperado del azar y se usa también para el acierto; $\alpha = 0{,}05$; permutación y *bootstrap* de usuarios; ajuste de Holm sobre una familia aparte de 11 pruebas, *«modelado»*) sobre la métrica de cada usuario promediada en las 30 semillas; las pruebas complementarias no entran al ajuste ni al veredicto. H-M3-7 se invierte: «cumple» (la red supera a la popularidad) la **refuta**. El IC es el de la media entre semillas por usuario y no incluye la variación de reentrenar, que está en la desviación entre semillas. La [[tab:m3-veredictos-modelado]] reúne los resultados y la [[tab:m3-veredictos]] los resume junto con los de H-M3-1 a H-M3-6.

**Lectura.** **H-M3-7.** «Confirmada» es aquí más fuerte que «no se refuta»: según la regla del análisis descriptivo la prueba «la red supera a la popularidad» da «refuta» solo si el IC 95 % de la diferencia excluye una ventaja de 0,003 o más, y su límite superior es 0,00235. Pero el veredicto **depende del mínimo elegido** (con 0,001 sería «no concluyente»), y ese mínimo se decidió el 29-nov con los resultados de prueba de la red ya conocidos: se ancla al azar analítico y no a esos resultados, pero no fue una decisión ciega. La red supera a la popularidad en 24 de 30 semillas (error estándar de la diferencia entre semillas de 0,00019): es una ventaja consistente pero menor que el mínimo declarado, y tampoco supera al error muestral de la prueba (véase «Red neuronal de dos torres»). **H-M3-8** es cierta por construcción, y lo informativo es que la red con $K = 3$ queda por debajo de la línea base del azar (véase «Acierto por lugar»). **H-M3-9** queda refutada en el sentido de que el IC 95 % excluye «muchas» − «pocas» ≥ 0,003 en la popularidad y en la red; pero con 2 usuarios con acierto en la popularidad, el resultado no dice nada sobre el efecto de la actividad. Todo esto vale para estos datos generados.

Los resultados completos de H-M3-7 a H-M3-9 ([[tab:m3-veredictos-modelado]]), las tablas de concentración por modelo y de acierto por lugar según los lugares distintos, los cinco usuarios de ejemplo, la proyección de los *embeddings*, los usuarios nuevos y el diseño de la campaña están en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).

### Discusión y aprendizajes de M3

El enunciado pregunta qué aportó la red neuronal frente al modelo de referencia y pide responder con base en las métricas, su variabilidad entre semillas, el costo de cómputo, la interpretabilidad y las consecuencias para el negocio, además de un listado de aprendizajes. Esta subsección responde cada punto con las cifras de las subsecciones anteriores. Lo que se concluye vale para estos datos generados, no para turistas reales.

**Respuesta corta.** Con estos datos, la red **no aportó una mejora de acierto medible**: su Recall@10 (0,0098 ± 0,0034) y su NDCG@5 (0,0026 ± 0,0010) quedan alrededor de lo que daría el azar (0,0100 y 0,0030), y ninguna diferencia de Recall@5 o Recall@10 de la red con las referencias permite distinguirlas: la mayor, frente a la popularidad en Recall@10, es de 0,55 errores estándar con el error binomial de una evaluación (que supone independencia), y el IC 95 % de la diferencia red − popularidad en NDCG@5 (−0,0009 a 0,0023; [[tab:m3-veredictos-modelado]]) incluye el 0. A cambio, cuesta unas 7 veces los parámetros y 3,4 veces el tiempo de la factorización, y, como la popularidad, concentra sus recomendaciones en pocos lugares. Lo que sí deja el trabajo es el **método**: una comparación justa (misma partición con huella, mismo presupuesto de 20 ensayos para las dos familias con hiperparámetros, 30 semillas y número de parámetros reportados), una partición sin fuga y verificaciones que detectaron errores a tiempo.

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

El detalle de la fundamentación del módulo y de cómo distingue la red dos copias del mismo lugar está en el [Anexo G](#anexo-g-m3-recomendacion-de-destinos-en-detalle).
