<!--
APORTE DE ÉTICA DE M3 (JJ-10, redactor-tecnico) — para Camila (CA-10)
Cómo usarlo: pegar desde el encabezado «### M3 — Recomendación de destinos» hasta el final en `blog/secciones/10-etica.md`, después
de las secciones de M1 y M2. Este archivo NO forma parte del build del blog. La tabla de riesgos usa el id `m3-etica-riesgos` y se
cita en el texto con la sintaxis de tabla del blog; la numeración es automática.
Toda cifra sale de `results/data/m3/` (o de `data/processed/m3/` si es un conteo) y lleva su procedencia en la línea «Fuente:»
al final de cada subsección. Si una cifra cambia al volver a correr `run.py m3`, se actualiza aquí.
Revisado y aceptado por Juan José (30-nov).
La referencia de Mehra (2024) ya existe en `blog/references.bib`. La licencia MIT y la CC0 no están en el archivo de referencias:
queda pendiente la cita de esos textos (ver el comentario de la subsección de licencia).
-->

### M3 — Recomendación de destinos

El sistema de M3 sugiere a cada cliente destinos de una nueva línea de turismo en India a partir de las preferencias que declara
y del historial de otros usuarios. Esta sección cubre el manejo de los datos, la privacidad de los usuarios, la licencia, los
sesgos del conjunto y los riesgos de implementar el sistema. Un resultado que va por delante de todo lo demás: los datos son
generados, no observados, y ningún modelo acierta el destino mejor que el azar en el conjunto de prueba (en Precision, Recall y NDCG quedan alrededor del
esperado; la red
de dos torres obtiene un Recall@10 de 0,0098 ± 0,0034 frente a 0,0100 del azar). Por eso las cifras de riesgo de abajo describen
cómo se comporta el método sobre estos datos, no cómo se comportarían turistas reales.

#### Manejo de datos

Los datos provienen del conjunto «Travel Recommendation Dataset», publicado en Kaggle por Aman Mehra [@mehra2024]. Uno de los
integrantes lo descargó a mano el 25 de noviembre de 2026 desde la página del conjunto, con su cuenta y sin clave de API. Se
registró el SHA-256 del archivo comprimido (el que empieza por 117e3135) y el de cada uno de los cuatro CSV que contiene; el
programa de preparación se detiene si alguno no coincide con el registrado, de modo que una descarga distinta no pasa
inadvertida. Los archivos crudos no se versionan en el repositorio. Sí se versionan las tres tablas procesadas (usuarios,
destinos e interacciones), que son las que usan los modelos, de modo que ninguna ejecución depende de internet.

El conjunto tiene 999 usuarios, 1 000 destinos y 1 998 interacciones (999 reseñas y 999 visitas registradas), una densidad de
0,20 % de la matriz usuario–destino, y 141 usuarios sin ninguna interacción.

Tres columnas no pasan a los datos procesados, ni a los resultados, ni a la aplicación: el nombre del usuario, su correo y el
texto de la reseña. Los nombres y los correos se describen solo con conteos: hay 20 nombres distintos y 20 correos distintos para
999 usuarios, y los 999 correos tienen la forma «nombre en minúsculas + dominio». Esa repetición es compatible con valores de
ejemplo y no con personas reales, pero igual no se publican, porque el procedimiento debe ser el mismo que se seguiría con datos
reales. En la aplicación cada usuario se muestra como «Usuario» seguido del identificador numérico del propio conjunto (por ejemplo, «Usuario 6»), y una
prueba automática comprueba que ninguna subcadena de nombres, correos o textos de reseña aparece en los archivos que genera la
exportación a la aplicación (la prueba necesita los CSV crudos, que no se versionan, y se omite si no están).
Los textos de reseña tampoco tienen valor para el modelado: son 3 textos distintos (333 reseñas cada uno) sin relación con el
destino reseñado (V de Cramér de 0,043; p = 0,884).


Fuente: `results/data/m3/eda/ficha.json` (`fuente`, `fecha_descarga`, `sha256`, `conteos`, `real_o_sintetico.senales_medidas`);
`results/data/m3/eda/diccionario.json` (`excluida_motivo` de `Name`, `Email` y `ReviewText`); `data/fuentes.md` (sección M3);
`app/public/model/m3/usuarios.json`; `tests/test_export_m3.py` (prueba de privacidad sobre los archivos de la app).
<!-- fuente: SHA-256 de archive.zip = 117e3135b2fb8ff1ecb1e3a2d4b57315273f7954520567bbb5663af2912d004d (ficha.json, sha256) -->

#### Privacidad de los usuarios

Para recomendar, la red de dos torres usa tres cosas. De cada usuario, las cinco preferencias declaradas (Aventura, Playas,
Ciudad, Historia y Naturaleza, codificadas como 0 o 1) y un vector propio por usuario, aprendido de su historial de entrenamiento.
De cada destino, su tipo y un vector propio por destino. No usa el género, el número de adultos ni el de niños: la opción que
incluiría la demografía está apagada y se dejó así por decisión, no por búsqueda. Tampoco usa nombre, correo, texto de reseña ni
fecha de visita (esta última solo se describe, porque tiene 3 valores ligados al número de fila y no es una fecha real). El
género, el número de adultos y el de niños sí están en la tabla de usuarios procesada, porque son variables documentadas del
conjunto y el análisis descriptivo las examina, pero no entran a la red.

Con datos reales, lo anterior no bastaría, por dos razones. Primero, las preferencias y el historial de viajes de una persona
identificable son datos personales. Segundo, un modelo con un vector por usuario guarda en sus pesos información de ese usuario:
el modelo mismo debe tratarse con el cuidado de los datos con los que se entrenó. Las siguientes son recomendaciones, no algo que
este trabajo haya implementado: pedir consentimiento informado para usar el historial en recomendaciones; recolectar solo lo que
el sistema necesita (las preferencias declaradas y las interacciones, sin demografía); definir cuánto tiempo se conserva el
historial y cómo se borra a petición del usuario (y con él, su vector en el modelo); separar el identificador del cliente de
cualquier dato personal en los archivos de análisis; y evaluar el sistema solo con interacciones que el modelo no vio al entrenar,
como se hizo aquí. La normativa colombiana de protección de datos personales aplicaría en ese caso. TODO(cita): identificar la norma
vigente y citarla desde su fuente oficial; no se cita aquí de memoria.


Fuente: `results/data/m3/arquitectura/red.json` (`modelo.usar_demografia` falso, `modelo.usar_id_usuario` verdadero,
`modelo.dim_embedding` 32); `configs/m3/base.yaml` (`usar_demografia`: decisión fija); `data/processed/m3/usuarios.parquet`
(columnas); `results/data/m3/eda/ficha.json` (`periodo`); `docs/spec/partes/juanjose.md` §3.1 (D6) y §3.3b (D21–D23).

#### Licencia contradictoria

La página del conjunto declara tres cosas distintas. El campo formal de licencia de Kaggle dice «MIT». La sección «License» de
la descripción dice «CC0: Public Domain - The dataset is in the public domain and can be used without restrictions.». La sección
«Usage» dice «This dataset is free to use for non-commercial purposes. For commercial use, please contact the dataset provider.
Remember to cite the source when using this dataset in your projects.». Esto es una contradicción real: CC0 y MIT permiten el uso
comercial, y «Usage» lo restringe.

Las tres piezas piden cosas diferentes. Solo «Usage» pide citar la fuente; la declaración CC0 no impone ninguna condición de cita
o atribución. La única condición de la licencia MIT es que «The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software»: conservar un aviso de derechos de autor en las copias, que no es
lo mismo que citar. En los metadatos de Kaggle que consultamos el 25 de noviembre de 2026 no aparece ningún aviso de derechos de
autor: solo figuran el propietario del conjunto (Aman Mehra) y el nombre de la licencia. Por eso no hay un aviso concreto que
conservar.

Qué hace el equipo: cita la fuente completa con su versión [@mehra2024], documenta la contradicción literalmente en la ficha del
conjunto y en el registro de fuentes del repositorio (los tres textos, sin interpretarlos como una sola licencia), y usa el
conjunto solo con fines académicos y no comerciales, que es lo que las tres declaraciones permiten. La empresa de transporte del
enunciado sí tendría fines comerciales: antes de usar estos datos en un producto, la lectura prudente es la más restrictiva
(«Usage»), que para uso comercial pide contactar al proveedor del conjunto.

<!-- TODO(cita): agregar a `blog/references.bib` (con verificación) el texto de la licencia MIT (https://opensource.org/license/mit) y el de CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/); hoy solo hay fragmentos literales guardados en la evidencia de JJ-1b (consulta del 2026-11-26) y no se puede citar con [@clave]. -->

Fuente: `results/data/m3/eda/ficha.json` (`licencia.campo_formal`, `licencia.en_la_descripcion`, `licencia.contradiccion`);
`docs/investigacion/JJ-1_fuentes_m3.md` §3.2; `docs/investigacion/JJ-1_kaggle_metadata.json` (respuestas de la API de Kaggle del
25-nov-2026; sin el término «copyright»); `alucinaciones/evidencias/JJ-1b/licencias_fragmentos.md` (texto de la MIT y del código
legal de CC0, consultados el 26-nov-2026 UTC); `data/fuentes.md` (fila «Licencia»).

#### Sesgos del conjunto de datos

La fuente describe el conjunto como «generated for educational and research purposes» y dice que fue «enriched with gender
diversity» (no usa la palabra «synthetic» ni dice con qué método). Las señales que medimos son compatibles con generación por
programa y no con registros de viajeros:

- Los 1 000 destinos son 5 lugares (Goa Beaches, Jaipur City, Kerala Backwaters, Leh Ladakh y Taj Mahal) repetidos 200 veces
  cada uno, con nombre, estado, tipo y temporada idénticos.
- Los 999 usuarios tienen solo 3 combinaciones de preferencias (Aventura y Naturaleza, Playas e Historia, Ciudad e Historia), 333
  usuarios cada una; el resto de las combinaciones posibles de las 5 opciones no existe en los datos.
- Las 999 reseñas tienen 3 textos distintos, y las 999 visitas tienen 3 fechas distintas, de las cuales 2 (666 de 999 filas)
  son posteriores a la creación de la versión 1 del conjunto en Kaggle (23 de enero de 2024). La fecha no es un dato observado.
- Hay solo dos categorías de género (Female y Male: 496 y 503 usuarios), a pesar de que la descripción habla de diversidad de
  género; y solo 2 valores en el número de adultos y 3 en el de niños.
- Las calificaciones de 1 a 5 son casi uniformes (404, 427, 386, 399 y 382 sobre 1 998), y la calificación no es mayor cuando el
  destino coincide con las preferencias declaradas (hipótesis H-M3-2, refutada).

Qué implica. Primero, el conjunto no representa a turistas reales ni a clientes de la empresa: el catálogo es de un solo país y de
cinco lugares, y las preferencias de los usuarios se reducen a tres combinaciones. Segundo, la concentración de la exposición que
se mide en la sección de riesgos no viene del conjunto: sus interacciones no están más concentradas que un reparto uniforme al
azar (hipótesis H-M3-5, refutada), así que la introducen los modelos al ordenar a partir de muy pocas interacciones (1 066 de
entrenamiento para 1 000 destinos). Tercero, como ningún modelo acierta el destino mejor que el azar (en Precision, Recall y NDCG quedan alrededor del esperado), ninguna
conclusión sobre «qué prefieren los viajeros» es válida. Las conclusiones valen para el método de recomendación (cómo se
particiona, se evalúa y se vigila la concentración), no para el negocio turístico.

Fuente: `results/data/m3/eda/ficha.json` (`real_o_sintetico`, `conteos.escala_calificacion`, `conteos.variables_de_contenido`);
`data/processed/m3/usuarios.parquet` (conteo de `genero`); `results/data/m3/negocio/campana.json`
(`poblacion_objetivo.por_combinacion_de_preferencias`: 333 usuarios por combinación); `results/data/m3/eda/hipotesis.json`
(H-M3-2); `results/data/m3/summary.json` (Recall@10 de la red y línea base aleatoria analítica).

#### Riesgos del sistema si se implementara

La [[tab:m3-etica-riesgos]] resume los riesgos medidos. Todos son sobre el conjunto de prueba (606 usuarios), con la red de la
aplicación (semilla 0) o con el promedio de las 30 semillas, según se indica.

::: tabla m3-etica-riesgos
Título: Riesgos medidos de implementar el recomendador de M3 y su consecuencia (K = 5, conjunto de prueba, datos generados)
Fuente: `results/data/m3/negocio/{concentracion,campana,usuarios_nuevos,usuarios_ejemplo}.json`, `results/data/m3/summary.json` y `app/public/model/m3/perfil_nuevo.json`; elaboración propia.

| Riesgo | Lo que se midió | Consecuencia si se implementara |
|---|---|---|
| Concentración de la demanda | La red de la aplicación pone 49,9 % de su top-5 en Taj Mahal, 2,61 veces su demanda de prueba (19,1 %). La popularidad pone 99,3 % de las exposiciones en 5 destinos de 1 000. En el 100 % de las 30 semillas de la red algún lugar recibe más de 1,5 veces su demanda. Cobertura del catálogo: red 1,6 %, popularidad 1,8 %, factorización 6,8 % | Saturar pocos destinos y operadores, y dejar vacíos los demás |
| Inestabilidad al reentrenar | La cuota de Taj Mahal en el top-5 de la red va de 0 % a 100 % según la semilla (media 25,4 %) | Cambiar qué destino se promueve solo por reentrenar |
| Recomendaciones que no siguen las preferencias | El Usuario 6 declara Ciudad e Historia y su top-5 es 2 Goa Beaches y 3 Kerala Backwaters (0 % de destinos de esos tipos; el 40 % del catálogo lo es). Al Usuario 3, con las mismas preferencias, la red le da 5 Kerala Backwaters | Cliente que ve que se ignoró lo que declaró, y que ignora las siguientes recomendaciones |
| Perfil nuevo que extrapola | Solo existen 3 combinaciones de preferencias en los datos. Acierto@10 con usuarios nuevos: red 0,0123, contenido 0,0120, popularidad 0,0103, aleatorio 0,0067, frente a 0,0100 del azar (error muestral 0,0099) | Recomendar con apariencia de precisión sin evidencia; la aplicación avisa que cualquier otra combinación es una extrapolación |
| Campañas sin valor demostrado | Para Jaipur City, 200 de 999 usuarios: 39,4 conversiones esperadas (IC 95 % 23,8 a 61,7; predictivo 20 a 64) frente a 35,0 con un grupo al azar; diferencia de tasa de 0,022 con IC 95 % de −0,066 a 0,110, que incluye el 0 | Gastar en una campaña cuyo efecto no se distingue de cero |
| Grupo objetivo de la campaña sesgado | De los 200 usuarios elegidos, 185 declaran Ciudad e Historia, 15 Playas e Historia y ninguno Aventura y Naturaleza (cada combinación tiene 333 usuarios); 47 no tienen historial | Excluir sistemáticamente a un segmento de clientes |
| Destinos fríos que nunca se muestran | 345 destinos (34,5 %) no tienen interacciones de entrenamiento y no aparecen en ningún top-K (K de 1, 3, 5 y 10) de popularidad, factorización ni red; 205 de 606 usuarios de prueba tienen justo uno de ellos como destino objetivo | Un destino o un operador nuevo nunca sería visible: un círculo en que lo popular se vuelve más popular |
:::

La concentración y la inestabilidad son los riesgos más relevantes para la capacidad de las rutas: si la empresa siguiera las
listas de la red, una parte de sus clientes se concentraría en un solo lugar y esa parte cambiaría de un entrenamiento a otro. El
perfil nuevo y la campaña muestran que, con estos datos, ninguna cifra de acierto o de conversión justifica una decisión de
negocio. Las recomendaciones que ignoran lo declarado y el perfil nuevo afectan al cliente directamente, porque, como señala el
enunciado, una mala recomendación hace que el cliente ignore las siguientes.

Mitigaciones propuestas. Ninguna fue evaluada en este trabajo, salvo el aviso de extrapolación, que ya está en la aplicación, y
la decisión de no usar demografía en la red.

- Limitar la exposición: aplicar un tope por lugar y por destino a las listas (con capacidades reales, que el conjunto no trae) y
  vigilar la cuota por lugar, el Gini, el HHI y la cobertura en cada reentrenamiento.
- Dar visibilidad a los destinos nuevos: reservar un cupo de exploración para destinos sin historial y usar su tipo como
  contenido, en lugar de dejarlos fuera de las listas (la popularidad los pone al final; la red y la factorización nunca los
  incluyen en el top-10).
- Estimar el efecto de una campaña con un grupo de control aleatorio en producción, porque la diferencia medida aquí compara
  grupos observados y no estima un efecto causal.
- Mostrar al cliente por qué se le recomienda un destino (preferencia declarada, historial) y permitirle corregirlo, y avisar
  cuando su perfil está fuera de lo observado.
- Volver a medir con datos reales y con consentimiento antes de cualquier uso: comprobar que el sistema supera la línea base de
  popularidad y el azar, y revisar si hay segmentos de clientes sistemáticamente peor atendidos.


Fuente: `results/data/m3/negocio/concentracion.json` (`por_modelo.red.k.5.semilla_app.por_lugar.prueba.taj_mahal`,
`por_modelo.popularidad.k.5.cuota_por_grupo_popularidad`, `por_modelo.*.k.5.cobertura`,
`por_modelo.red.k.5.fraccion_semillas_algun_lugar_sobre_la_holgura`, `por_modelo.red.k.5.por_lugar.prueba.taj_mahal`,
`por_modelo.*.k.*.cuota_por_grupo_popularidad.0`); `results/data/m3/negocio/campana.json` (`estimacion_validacion`,
`poblacion_objetivo`); `results/data/m3/negocio/usuarios_nuevos.json` (`estrategias.*.acierto@10`, `azar_analitico`,
`error_muestral_binomial`); `results/data/m3/negocio/usuarios_ejemplo.json` (usuarios 6 y 3, `hechos`);
`results/data/m3/summary.json` (`destinos_frios`: 345 destinos sin entrenamiento y 205 usuarios de prueba con objetivo frío);
`app/public/model/m3/perfil_nuevo.json` (`aviso`).
