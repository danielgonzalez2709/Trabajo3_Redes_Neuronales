## Ética

<!-- Consolida: Camila (CA-10). Cada dueño aporta la ética de su módulo (núcleo §2, «Obligaciones de todos»). Solo se escribe lo que el repo documenta; lo que falta queda como «pendiente» o TODO(cita). -->

El enunciado pide una sección sobre el manejo de datos, la privacidad de conductores y usuarios, los sesgos de los conjuntos y los riesgos de cada sistema si se implementara (`docs/spec/SPEC.md`, Anexo, requisitos del reporte). Esta sección responde a eso sistema por sistema y cierra con los riesgos que comparten.

### Principios y alcance

Los tres sistemas son ejercicios académicos entrenados con datos públicos. Ninguno opera sobre personas reales en producción. Aun así, cada uno se parece a un sistema que sí podría desplegarse, y por eso se evalúa el daño que podría causar. Tres principios guían la sección:

1. **Decir qué es cada dato.** Un conjunto agregado, uno con fotos de personas y uno generado por programa plantean riesgos distintos, y el texto no los mezcla.
2. **No afirmar de más.** Donde la fuente no documenta algo (por ejemplo, si los usuarios de M3 son reales), se dice que no está documentado.
3. **Marcar lo que decide una persona.** Una licencia contradictoria o una condición de uso ambigua no la resuelve el código ni una IA, sino el equipo.


### M1: demanda de pasajeros y operación de flota

**Datos y privacidad.** La fuente es el conjunto de despachos de las terminales de transporte terrestre de la Superintendencia de Transporte [@supertransporte2026]. Cada registro es un agregado por terminal, clase de vehículo, nivel de servicio, ruta, fecha, hora y tipo de despacho, y no un viaje individual (`results/data/m1/eda/ficha.json`, campo `unidad_de_observacion`; sección de análisis descriptivo de M1). Los datos no traen nombres, documentos ni identificadores de pasajeros o de conductores. Por eso el riesgo de reidentificación es bajo. El módulo no mide el comportamiento de ningún conductor concreto.
La licencia del conjunto es CC BY-SA 4.0, que exige atribución y compartir igual (`docs/investigacion/DA-2_fuentes_m1.md`, §1 y nota final). Los derivados que se publiquen (series procesadas, figuras) se atribuyen a la fuente y a los divipola del DANE [@dane2024].

**Cómo se usaría el pronóstico.** El resultado de M1 es un número de pasajeros, vehículos y conductores por ruta y fecha. Las decisiones que se tomarían con él afectan a dos grupos.

- **Conductores.** Un pronóstico bajo lleva a programar menos conductores de los necesarios, y el riesgo es que los que hay hagan más horas. Un pronóstico alto lleva a contratar de más. La investigación normativa de la tarea CA-2 no encontró ninguna norma colombiana que fije horas máximas de conducción continua o diaria ni pausas para el transporte público de pasajeros. Lo único primario es el artículo 6 de la Resolución 315 de 2013, que habla de «descansos necesarios» sin cifra y de un segundo conductor en recorridos de más de 8 horas [@mintransporte2013, art. 6] (verificación en `docs/investigacion/CA-2_verificacion.md`, §3 y §5). La búsqueda no pretende ser exhaustiva. Por eso las cifras de jornada del modelo operativo no se presentan como obligación legal, y cualquier tope de horas que figure en blogs o salga de una IA no tiene fuente primaria hallada (ibíd., §1.6). El tope de 10 horas del Decreto 1393 de 1970 aparece citado por una sentencia, pero su vigencia no se comprobó y no se usa como valor de jornada (ibíd., §1.5).
- **Pasajeros.** Un pronóstico bajo deja gente sin servicio en temporadas altas. El análisis de flota (propia, arrendada o convenio) se apoya en un marco legal que se leyó en fuente primaria [@presidencia2015; @mintransporte2020, art. 8] (`docs/investigacion/CA-6_verificacion.md`).

**Sesgos y límites del conjunto.** Son los del enunciado y están documentados en el análisis descriptivo.

- *Demanda censurada por la oferta.* La serie cuenta a quienes abordaron, no a quienes quisieron viajar. Si faltaron sillas, esa demanda no aparece (`docs/spec/SPEC.md`, limitaciones de M1). Un modelo entrenado así tiende a **subestimar** los picos y, si se usara para dimensionar flota, reproduciría la escasez pasada (inferencia nuestra, no medida).
- *Solo abordaje en terminal.* No se ve a quien sube en la vía (ibíd.).
- *Días sin registro.* Mayo de 2021 está casi vacío: 82 de los 186 días-ruta (6 series × 31 días) sin registro, con el 0 como imputación y no como observación (`data/processed/m1/resumen_datos.json`: `regla_sin_registro` y `por_ruta.*.dias_sin_registro`; columna `sin_registro` de `demanda_diaria.parquet`). Tratar ese 0 como demanda enseñaría al modelo una caída que no ocurrió, y el protocolo exige enmascararlo.
- *Cobertura.* Son seis series de tres corredores y el periodo 2021–2023. No representan a todo el país ni a otras empresas.

**Qué pasa si se programa con el pronóstico puntual.** En la evaluación ex post del horizonte de prueba (30 días desde el origen 2023-12-01), el pronóstico puntual de la GRU deja la flota por debajo de lo que la demanda observada habría exigido en los tres corredores. Los valores son el pico diario de vehículos y de conductores de nómina diaria (`results/data/m1/negocio/resumen.json`, `contraste_observado`):

::: tabla m1-etica-contraste
Título: Pico diario de vehículos y de conductores por corredor en los 30 días de prueba: pronóstico puntual, demanda q0,9 y demanda observada
Fuente: `results/data/m1/negocio/resumen.json`, `contraste_observado.corredores` (campos `punto`, `q0.9` y `observado`; `vehiculos_max` y `conductores_max`). Los porcentajes y el TOTAL de lo observado son cálculo propio (déficit = 1 − punto / observado; TOTAL = suma de los corredores). Es una evaluación ex post: la demanda observada del horizonte no se conoce el día del origen.

| Corredor | Vehículos: punto / q0,9 / observado | Conductores: punto / q0,9 / observado | Déficit del puntual (vehículos) |
|---|---:|---:|---:|
| Bogotá–Sogamoso | 80 / 115 / 139 | 408 / 590 / 711 | 42,4 % |
| Bogotá–Cali | 99 / 123 / 118 | 416 / 513 / 493 | 16,1 % |
| Pasto–Ipiales | 35 / 46 / 38 | 116 / 152 / 126 | 7,9 % |
| TOTAL | 214 / 284 / 295 | 940 / 1 255 / 1 330 | 27,5 % |
:::

[[tab:m1-etica-contraste]] muestra que el puntual se queda corto en las tres rutas: 214 vehículos frente a 295 observados (el total del puntual es de `totales.punto`; el observado, suma propia) y 940 conductores frente a 1 330. Las consecuencias recaen en dos grupos. Los pasajeros se quedan sin silla en los días de pico, y esa demanda no atendida no deja rastro en la serie, porque la serie solo cuenta a quienes abordaron. A los conductores les tocaría cubrir el pico con la nómina del puntual, es decir, con más horas por persona que las de la jornada efectiva supuesta (7 h; `configs/m1/operacion.yaml`). Esa jornada es un supuesto del equipo sin norma primaria (véase arriba), de modo que el exceso no puede medirse contra un tope legal. La sobrecarga de los conductores es una inferencia del modelo operativo, no una medición de jornadas reales.

**Ni el cuantil 0,9 alcanza siempre.** En Bogotá–Sogamoso la flota con q0,9 es de 115 vehículos frente a 139 observados, y los conductores son 590 frente a 711 (misma tabla). La cobertura del q0,9 en la ruta 11001-15759 en prueba es 0,723 con la semilla 0 de la GRU, que es la que dimensiona la flota y sirve la app (cálculo propio sobre `results/data/m1/pred_test_red_gru.parquet`), y 0,887 en la media de 30 semillas (`results/data/m1/summary.json`, `modelos.red_gru.por_ruta.11001-15759.cobertura_q0.9.media`); en la ruta inversa 15759-11001 la media es 0,988. En Bogotá–Cali y Pasto–Ipiales el q0,9 sí cubre el pico observado (123 frente a 118 y 46 frente a 38 vehículos). Por eso el blog muestra los cuantiles en lugar de un solo número y presenta la elección del cuantil como una decisión de negocio, que pondera el costo de un pasajero sin atender frente al de un vehículo sobrante; esos costos no tienen fuente oficial (sección «M1 — Operación y dimensionamiento», parámetros operativos).

**Qué significa «flota con q0,9».** Es la flota que atiende la demanda del cuantil 0,9 de cada día, y no una flota con «90 % de confianza» de que alcance durante los 30 días: el cuantil se aplica día a día, y aun día a día la cobertura medida en prueba queda por debajo del 0,90 nominal en Bogotá→Sogamoso (0,723 con la semilla 0). Presentarla como «90 % de seguridad» induciría una falsa tranquilidad.

**La recomendación de arriendo depende de supuestos.** La recomendación de arrendar flota en temporada alta (10 a 31 de diciembre de 2023; 47 vehículos adicionales con q0,9, `resumen.json`, `adicionales`) es cualitativa. Descansa en tiempos de recorrido y de ciclo, en una ocupación objetivo de 0,61, en una jornada efectiva de 7 h y en un ausentismo de 0,09, todos supuestos del equipo sin fuente oficial, y en una comparación cualitativa, porque no hay costos en pesos con fuente oficial (`docs/investigacion/CA-6_costos_flota.md`; sección «M1 — Operación y dimensionamiento», parámetros y respuesta a la pregunta 4). La sensibilidad del blog indica que un error de ±10 % en la demanda o en la ocupación mueve la flota total entre 9 y 11 %. No es una optimización de costos ni debe usarse para contratar sin revisar esos supuestos con datos de la empresa.

**Qué hace el proyecto para mitigar.** Los cuantiles se reportan junto al valor puntual para que quien decida vea la incertidumbre (variante principal q0,9, con el puntual como contexto), la evaluación contra lo observado se declara ex post y no como criterio de decisión, y la política de flota se discute contra las preguntas de negocio y la sensibilidad, no contra una sola cifra. Se enlaza con la sección «M1 — Operación y dimensionamiento».

### M2 — Conducción distractiva (imágenes)

M2 clasifica fotografías de conductores en cinco comportamientos (conducción segura, hablar por teléfono, escribir en el teléfono,
giro y otras actividades). Es el módulo con mayor riesgo para las personas: las imágenes muestran a personas reales y el uso natural
del clasificador es vigilar a conductores. Dos resultados condicionan todo lo que sigue. Primero, el mejor modelo (ResNet-18 con
ajuste fino) obtiene un F1 macro de prueba de 0,735 ± 0,027 en 30 semillas, y la CNN propia, 0,382 ± 0,070; el rendimiento es
útil pero lejos de perfecto. Segundo, esas cifras pueden ser optimistas: la fuente no trae identificador de conductor y la partición
no puede separar al mismo conductor en otra pose (véase «Sesgos del conjunto»).

#### Manejo de datos

Los datos provienen del «Multi-Class Driver Behavior Image Dataset» de Mendeley Data, versión 1 [@afridi2024], descrito en
[@afridi2025]. Se descargó el 27 de noviembre de 2026 y se registró el SHA-256 del archivo comprimido (el que empieza por
427fec9d). El archivo contiene 7 286 imágenes; 10 no pudieron leerse y quedan registradas en la tabla de calidad, de modo que se
usan 7 276 (other_activities 1 184, safe_driving 1 679, talking_phone 1 513, texting_phone 1 561, turning 1 339). Las imágenes
procesadas (224 × 224 píxeles) se versionan en el repositorio para que ninguna ejecución dependa de internet; las originales de
alta resolución no se versionan, con una excepción que se describe en la siguiente subsección.

La partición en entrenamiento, validación y prueba (5 095 / 1 091 / 1 090 imágenes) se hace por grupos de casi duplicados, no por
imagen, para que ráfagas casi idénticas no queden en conjuntos distintos. La fuente no trae metadatos por imagen: solo la imagen y
su clase (la carpeta). Por eso tipo de vehículo, iluminación y ángulo no son variables del conjunto; lo que se sabe de ellos sale
de una muestra anotada a mano de 100 imágenes.

Fuente: `results/data/m2/eda/ficha.json` (`fuente`, `fecha_descarga`, `sha256`, `conteos.total_en_zip`, `conteos.ilegibles`,
`conteos.por_clase_legibles`, `conteos.variables_que_la_fuente_no_trae`); `results/data/m2/eda/balance_clases.csv` (`n_train`,
`n_validacion`, `n_prueba`); `docs/spec/partes/jose.md` §3.1 (D1–D5).

#### Privacidad de los conductores

El artículo del conjunto declara en su «Ethics Statement» que todos los participantes dieron consentimiento informado y que no se
recogió información identificable o personal. Sin embargo, las imágenes muestran rostros. El `DATA USE AGREEMENT.docx` del
depósito de Zenodo dice que el conjunto contiene imágenes de alta resolución de conductores, «some of which include visible faces»,
y prohíbe intentar identificar o reidentificar a las personas. Que el artículo hable de «ninguna información identificable» y que
las fotos muestren caras no es lo mismo, y esta sección no lo resuelve a favor de ninguna de las dos lecturas.

Qué se muestra de las imágenes en este trabajo, según lo que hay en el repositorio:

- *Blog.* Las galerías de aciertos y errores, los mapas Grad-CAM, la figura de ejemplos por clase y la de pares casi duplicados
  usan imágenes de 224 × 224 del conjunto procesado, y cada figura lo declara en su pie («Contiene rostros visibles de
  conductores»). Al abrir la figura de aciertos y la de ejemplos por clase se ven rostros de varios conductores con claridad.
- *Aplicación web.* La carpeta del modelo de M2 incluye 5 imágenes de ejemplo y 3 casos de paridad. Son fotografías de prueba tomadas
  de los originales de 640 × 480 del archivo crudo, no de las versiones de 224 × 224. Al abrir las cinco se ven rostros de
  conductores. Por tanto, la aplicación pública sí muestra rostros, y lo hace con
  resolución mayor que la del repositorio procesado. El equipo decidió mantener estos cinco ejemplos (José, 1-dic-2026): es un riesgo reconocido y no
  mitigado, que queda sujeto a la decisión sobre la redistribución de las imágenes descrita en la licencia.
- *Resultados numéricos.* Las tablas y archivos de resultados no contienen imágenes; la galería se identifica por `id` de imagen
  (`m2_NNNNN`).


Lo siguiente es recomendación, no algo implementado: para cualquier uso fuera de lo académico, difuminar o recortar los rostros en
toda figura publicada, obtener el consentimiento de las personas fotografiadas para cada uso nuevo (el consentimiento descrito
por la fuente cubre la recolección, no necesariamente su publicación en un repositorio público), y limitar el acceso a las imágenes
a quien las necesite. Lo que sí es cierto hoy: no se intenta identificar a nadie, no se usa el nombre del archivo original como
variable y la trazabilidad al archivo de origen se guarda en un archivo aparte del que usa el modelo.

La normativa colombiana de protección de datos personales aplicaría si el sistema se desplegara con conductores de una empresa:
una imagen del rostro de una persona identificable es un dato personal. TODO(cita): identificar la norma vigente y citarla desde su
fuente oficial; no se cita aquí de memoria.

Fuente: `docs/investigacion/JO-1_fuentes_m2.md` (F-19 y C-6: Ethics Statement y Data Use Agreement); `app/public/model/m2/ejemplos/`
(5 PNG de 640 × 480) y `app/public/model/m2/meta.json` (`ejemplos`, `casos_paridad`); `results/data/m2/exportar/resumen.json`
(`casos`, `ejemplos_bytes`); `blog/docs/figures/m2/` (`galeria_aciertos.png`, `ejemplos_por_clase.png`); `docs/spec/partes/jose.md`
§3.4 (D13–D15) y §3.1 (D4).

#### Licencia contradictoria

La licencia declarada en Mendeley y en Zenodo es CC BY 4.0, que permite compartir y modificar con atribución. Pero el mismo depósito
de Zenodo incluye un `DATA USE AGREEMENT.docx` con otras condiciones: uso académico y no comercial; no intentar identificar a las
personas; y «shall not redistribute, sell, or otherwise share the Dataset with third parties without explicit written permission
from DIU». Las dos condiciones se contradicen en lo que toca a compartir. El acuerdo es una plantilla con campos en blanco, y la
investigación de fuentes no pudo determinar si aplica a quien descarga desde Mendeley (`TODO(dato-faltante)`).

Lo que hace el proyecto hoy: el repositorio es público y versiona las 7 276 imágenes procesadas de 224 × 224 (decisión D1 de la
spec de José, porque el enunciado exige los datos procesados en el repositorio), y la aplicación pública sirve 5 imágenes de
640 × 480. Esto es compatible con CC BY 4.0 (con la atribución a [@afridi2024]) y no lo es con la condición del acuerdo de Zenodo si
este aplica. La contradicción sigue abierta y no hay una mitigación aplicada: no se adoptó la lectura más restrictiva. El uso es
solo académico y no comercial, que es lo que ambas declaraciones permiten. Una empresa de transporte usaría el conjunto con fines
comerciales: antes de usar estos datos para un producto, la lectura prudente es la más restrictiva (permiso escrito del titular).
<!-- pendiente: Daniel (JO-11 D1): decide la redistribución de las imágenes (retirarlas del repositorio y su historial, o hacerlo privado); es el dueño del repositorio -->

Fuente: `docs/investigacion/JO-1_fuentes_m2.md` (F-8, F-10, F-11 y C-6); `docs/spec/partes/jose.md` §3.1 (D1) y §3.6 (JO-11 D1);
`results/data/m2/eda/ficha.json` (`cita`, `url`).

#### Sesgos del conjunto

Lo siguiente es lo que se midió o declara la fuente sobre el origen de las imágenes; la hipótesis que el borrador anterior dejaba
sin confirmar («un solo contexto») queda matizada.

- *Participantes.* El artículo declara 178 conductores de 20 a 50 años, fotografiados durante unos 30 días. Es una cifra de la
  fuente, no medida por nosotros: el conjunto no trae identificador de conductor. No se conoce su distribución por género, origen
  ni tono de piel: la fuente no los documenta (`TODO(dato-faltante)`) y este trabajo no los infirió de las imágenes.
- *Dispositivos.* La fuente declara dos teléfonos (un iPhone 11 y un Moto Edge 50 Fusion). El EXIF medido solo existe en 436 de
  las 7 276 imágenes: 404 del motorola edge 50 fusion y 32 del iPhone 11. Para las demás no hay forma de comprobar el dispositivo.
- *Vehículos.* La fuente declara carros particulares y buses públicos. En la muestra anotada de 100 imágenes (20 por clase), 30 son
  bus y 70 automóvil, y la proporción de bus cambia con la clase: 9 de 20 en `safe_driving` y 4 de 20 en `turning`. El conjunto no es
  entonces de un solo contexto, pero sí de un lugar y época: Ashulia/Savar (Dhaka, Bangladesh), según la fuente.
- *Fechas.* La fuente declara «October 2024». Lo medido en el archivo incluye fechas de 2024-09 (EXIF) y 183 nombres de archivo con
  fecha 2019-04-24; el periodo declarado no coincide del todo con lo medido.
- *Fuga residual por conductor.* En prueba, 1 026 de 1 090 imágenes (94 %) tienen en entrenamiento un vecino con coseno entre
  0,90 y 0,95, ninguna lo tiene a coseno ≥ 0,95, y 75 de 155 fotos con marca de tiempo tienen una de entrenamiento a 60 segundos o
  menos (ninguna a 10 s o menos). Sin identificador de conductor no se puede saber cuántas son el mismo conductor en otra pose.
  Consecuencia: el desempeño en prueba puede sobrestimar el de conductores nuevos.
- *Robustez fuera de contexto.* No se midió: no hay datos de otra cámara, otro vehículo ni otras condiciones de luz, y el conjunto
  no trae etiqueta de iluminación. Lo limitan, además, la fuga residual descrita arriba (cualquier prueba hecha con este mismo
  conjunto hereda el optimismo) y el hecho de que, según declara la fuente, hay solo dos teléfonos y un país (no verificado para
  las imágenes de 640 × 480, que son la mayoría y no traen EXIF). No se afirma ningún resultado fuera de este
  contexto.
- *Balance de clases.* Cada clase pesa entre 16,3 % y 23,1 % del conjunto; las proporciones se conservan en las tres particiones.

Fuente: `docs/investigacion/JO-1_fuentes_m2.md` (F-12 a F-18, F-42); `results/data/m2/eda/ficha.json`
(`conteos.exif.marca`, `conteos.exif.modelo`, `conteos.fechas_medidas`, `conteos.variables_que_la_fuente_no_trae`);
`results/data/m2/eda/anotacion/cruce_clase_x_vehiculo.csv` (`n_bus`, `n_automovil`); `results/data/m2/particion/resumen.json`
(`fuga_residual.prueba.vecino_en_train_coseno_0_90_a_0_95`, `.vecino_en_train_coseno_ge_umbral`, `.fotos_con_marca`,
`.fotos_con_marca_y_una_de_train_a_le_60_s`, `.fotos_con_marca_y_una_de_train_a_le_10_s`); `results/data/m2/eda/balance_clases.csv`
(`pct`).

#### Riesgos del sistema si se implementara

La [[tab:m2-etica-riesgos]] resume lo medido. Todo es sobre el conjunto de prueba (1 090 imágenes) con el ajuste fino de la semilla 0
(F1 macro 0,727; exactitud 0,720). Las cifras por clase salen de la matriz de confusión; el umbral de alerta es el de la política
de JO-8 (agrupación: «sin alerta» = conducción segura y giro).

::: tabla m2-etica-riesgos
Título: Riesgos medidos de implementar el clasificador de M2 y su consecuencia (conjunto de prueba, ajuste fino semilla 0)
Fuente: `results/data/m2/interpretabilidad/metricas_prueba.json`, `results/data/m2/alertas/resumen.json`, `results/data/m2/particion/resumen.json` y `results/data/m2/summary.json`; elaboración propia.

| Riesgo | Lo que se midió | Consecuencia si se implementara |
|---|---|---|
| Falsa alarma: alertar a un conductor atento | Con el umbral 0,20 hay 224 falsas alarmas (205,5 por 1.000 imágenes) y el sistema alerta en el 77,4 % de las imágenes, aunque el 58,4 % son distracciones. La sensibilidad de `safe_driving` es 0,417: de 252 imágenes de conducción segura, 121 se predicen como `other_activities` (el error más frecuente) | Aviso injusto y desconfianza; si se usara para sancionar, sanciones injustas |
| Distracción no detectada | Con el umbral 0,20 hay 17 distracciones sin alerta (15,6 por 1.000 imágenes). Por clase, de 233 imágenes de `texting_phone`, 75 no se predicen como esa clase (67 como `other_activities`); en `other_activities` 35 de 177 | Seguridad que no existe; un menor costo de falsas alarmas se paga en distracciones perdidas |
| Umbral sensible al costo supuesto | El umbral va de 0,84 (c = 1) a 0,05 (c = 10); con c = 1 hay 72,5 falsas alarmas y 77,1 distracciones no detectadas por 1.000 imágenes | La política de la empresa decide quién paga el error; el costo c = 5 es un supuesto, no un dato |
| Prevalencia distinta a la del conjunto | Escenarios hipotéticos con la sensibilidad (0,973) y la especificidad (0,506) medidas: si las distracciones fueran el 10 % de las imágenes, el 82,1 % de las alertas serían falsas; si fueran el 5 %, el 90,6 % | Una alerta aislada casi no informa; alerta crónica y fatiga de alertas |
| Rendimiento optimista con conductores nuevos | El F1 macro de prueba va de 0,683 a 0,788 entre semillas (media 0,735); 1 026 de 1 090 imágenes de prueba tienen un vecino cercano en entrenamiento | Menos aciertos en la operación que en la prueba |
| Modelo débil si se usa la CNN propia | F1 macro 0,382 ± 0,070 en 30 semillas (de 0,260 a 0,563); la sensibilidad de `safe_driving` de la semilla 0 es 0,016 | Casi ninguna imagen de conducción segura se reconoce como tal; no es una alternativa al ajuste fino |
:::

Una alerta aislada, entonces, no es evidencia de una distracción: el modelo alerta en el 76,2 % de las imágenes de
`safe_driving` de prueba (192 de 252). Los errores del ajuste fino se concentran en la frontera entre actividades (la confusión
`safe_driving` → `other_activities` y `texting_phone` → `other_activities`).

Qué dice Grad-CAM sobre dónde mira el modelo (descripción cualitativa del blog de M2; no hay métrica de «mira al conductor» porque
el conjunto no trae anotación de dónde está el conductor, el teléfono o el fondo): en el ajuste fino los mapas de la mayoría de los aciertos se
concentran en la zona del conductor (excepción: en m2_01031 el mapa cae sobre el parabrisas) (tronco, brazos, manos y cabeza) y en las imágenes de teléfono sobre la mano que lo sostiene; en
los errores el mapa sigue sobre el conductor y no sobre el fondo. Los mapas de la CNN propia son menos consistentes y en varias
imágenes caen sobre la ventana o el fondo. La rejilla es de 7 × 7 (ajuste fino) y 14 × 14 (CNN propia), así que el mapa no
distingue entre teléfono y mano y no debe leerse como una explicación causal. El hecho de que el modelo mire al conductor es una
señal razonable, no una garantía de que decida por los motivos correctos: puede apoyarse en el encuadre, el vehículo o el
dispositivo, lo que no se midió.

Fuente: `results/data/m2/interpretabilidad/metricas_prueba.json` (`modelos.ajuste_fino.matriz_confusion`, `por_clase`,
`exactitud`, `f1_macro`; `modelos.cnn_propia.por_clase.safe_driving.sensibilidad`); `results/data/m2/alertas/resumen.json`
(`costo_principal.prueba` (VP, FP, VN, FN, `fa_por_1000`, `nd_por_1000`, `sensibilidad`, `especificidad`, `tasa_alertas_prueba`),
`umbral_por_costo.{1,2,10}`); `results/data/m2/summary.json` (`ajuste_fino.metricas.f1_macro`, `cnn_propia.metricas.f1_macro`);
`results/data/m2/particion/resumen.json` (`fuga_residual.prueba`); `results/data/m2/interpretabilidad/resumen.json`
(`cam_vs_grad_cam.*.rejilla`, `nota`); `docs/investigacion/JO-8_negocio.md` (58,4 % de distracciones; 192 de 252 = 76,2 %; escenarios
de prevalencia 10 % y 5 %: 82,1 % y 90,6 % de alertas falsas; cálculos del equipo a partir de la sensibilidad y la especificidad);
`blog/secciones/06-m2-conduccion.md` (lectura de Grad-CAM). Las cuentas por clase (35, 75, 67) son sumas de filas de la matriz de
confusión (filas = verdad, columnas = predicción).

#### Uso responsable

Lo siguiente es recomendación, no algo implementado en este trabajo (la decisión D8 de JO-11 fija el diseño evaluado):

- *Qué hace una alerta.* Un aviso en cabina para el conductor y un registro para el despachador. La alerta nunca debe desencadenar
  una sanción automática: con el umbral elegido, el sistema alerta en más de tres de cada cuatro imágenes de conducción segura.
- *Qué se mide antes de usarlo.* Antes de desplegar, un piloto con consentimiento de los conductores, con datos propios de la
  empresa anotados, separados por conductor, y con falsas alarmas y distracciones no detectadas medidas con el umbral elegido. Las
  cifras de este trabajo vienen de un conjunto que, según declara la fuente, es de otro país y de otros teléfonos (la cámara de la empresa se supone como la del
  conjunto; es un supuesto, no una medición).
- *Prevalencia.* No hay una cifra de prevalencia de distracción en la flota (`TODO(dato-faltante)`). Los porcentajes de alertas
  falsas por escenario (5 %, 10 %, 20 %) son hipotéticos y se rotulan como tales. Con la sensibilidad y la especificidad de la
  [[tab:m2-etica-riesgos]], un 20 % de prevalencia daría 395,6 falsas alarmas y 5,3 distracciones no detectadas por 1.000
  imágenes (cálculo del equipo con la misma fórmula del borrador de JO-8; no es una estimación).
- *Qué se registra y quién lo ve.* Definir con los trabajadores qué se guarda, por cuánto tiempo, quién ve las imágenes y cómo se
  corrige un error, porque un clasificador por cámara puede pasar de ayuda a control continuo de los trabajadores.
- *Medidas que no dependen del modelo.* La OMS señala que los empleadores pueden limitar la exposición a distracciones mediante
  políticas y capacitación [@oms2011]; las empresas con flotas de más de diez unidades deben tener un Plan Estratégico de Seguridad
  Vial (Ley 1503 de 2011, art. 12), y la Resolución 40595 de 2022 incluye entre sus programas mínimos uno de prevención de la
  distracción [@mintransporte2022]; y el Código Nacional de Tránsito prohíbe el uso del
  celular al conducir salvo manos libres [@congreso2002]. La misma fuente de la OMS advierte que la eficacia de estas medidas sobre
  siniestros no está adecuadamente documentada, así que no se afirma que reduzcan siniestros.

Fuente: `docs/spec/partes/jose.md` §3.6 (JO-11 D6, D7, D8 y D9); `docs/investigacion/JO-11_fuentes_preventivas.md` (M-1 a M-6 y
salvedad de la OMS); `results/data/m2/alertas/resumen.json` (`costo_principal.prueba.sensibilidad` 0,973, `.especificidad` 0,506;
la cuenta de 20 % de prevalencia es cálculo propio: FA = 1.000 · 0,8 · (1 − 0,506) y ND = 1.000 · 0,2 · (1 − 0,973)).

### M3: recomendación de destinos turísticos

**Datos generados, no observados.** La fuente describe el conjunto como «generated for educational and research purposes» y no dice con qué método ni si parte de datos reales (`docs/investigacion/JJ-1_fuentes_m3.md`, §3.1). El análisis descriptivo concluye que son datos generados y no observados, con base en señales medidas (`results/data/m3/eda/ficha.json`, `real_o_sintetico.conclusion`). La consecuencia ética es que ningún resultado de M3 describe a viajeros reales ni debe presentarse como si lo hiciera. La fuente no documenta si las personas del conjunto son reales (ibíd., §5, punto 11).

**Licencia contradictoria.** El campo formal de Kaggle dice MIT. La descripción dice, en su sección «License», CC0 (dominio público), y en «Usage», uso no comercial y citar la fuente. MIT y CC0 permiten el uso comercial y «Usage» lo restringe (ibíd., §3.2). Para este trabajo académico no comercial las tres declaraciones permiten el uso. El proyecto cita la fuente [@mehra2024] y documenta la contradicción (decisión D5, `docs/spec/partes/juanjose.md`). **Un despliegue comercial requeriría resolver la contradicción con el titular del conjunto.**

**Privacidad: campos que no se usan.** `Users` trae `Name` y `Email`. Los 999 correos tienen la forma `<nombre>@example.com`, un dominio reservado para ejemplos (JJ-1, §2 y §5). Aun así, el proyecto aplica la decisión D6: `Name`, `Email` y `ReviewText` no pasan a `data/processed/` ni a `results/`, y la aplicación muestra «Usuario <id>» (`docs/spec/partes/juanjose.md`, D6 y D23). Es privacidad por diseño: lo que no entra al repo no se puede filtrar. El modelo final no usa la demografía: la torre de usuario recibe solo las cinco preferencias (`models/m3/red.json`, `columnas_usuario`); género, número de adultos y número de niños son una opción de la búsqueda (`modelo.usar_demografia`, `src/m3_recomendacion/red.py`) que no quedó en la configuración final. <!-- revisar: Juan José — confirmar; no hay prueba de equidad en el repo. -->

**Sesgo de popularidad y burbujas.** El enunciado pide mirar la concentración en destinos populares. En estos datos, la concentración observada no supera a la del azar: Gini de 0,383 frente a 0,386 del reparto uniforme a nivel de `destino_id`, y la popularidad de la fuente no se asocia con las interacciones (ρ de Spearman = −0,011) (el Gini sale de `results/data/m3/eda/concentracion.json`; el ρ de Spearman, de `results/data/m3/eda/hipotesis.json`, H-M3-3; sección 07, tabla de concentración y veredictos H-M3-3 y H-M3-5). Es decir, **no hay en este conjunto un sesgo de popularidad que un recomendador pueda amplificar**, pero eso vale solo para datos generados (D4), no para turistas reales. En un despliegue con datos reales la pregunta se reabre: un recomendador que premie lo ya popular daría más exposición a unos pocos destinos, y los demás perderían visibilidad. Por eso la sección 07 reporta Gini y HHI de las recomendaciones, y no solo la exactitud. <!-- revisar: Juan José — revisar el párrafo contra los resultados finales de los modelos (concentración de las listas recomendadas, `summary.json`). -->

### Riesgos transversales y mitigaciones

- **Experimentos sin internet.** Los experimentos no usan la red y los datos procesados viven en el repositorio (`docs/spec/SPEC.md`, §4 y regla de arquitectura). Se verifica con `test_no_network.py`. Así no se envían datos a servicios externos durante el entrenamiento.
- **Partición sin fuga.** M1 usa solo información conocible 30 días antes, M2 particiona por grupos de casi duplicados y M3 no deja interacciones de prueba en el entrenamiento (`CLAUDE.md`, reglas del proyecto). La fuga no es solo un error técnico: infla las métricas y hace creer que un sistema es más seguro de lo que es. Por eso se audita con `auditor-fugas` (`docs/investigacion/DA-3_auditoria_fugas.md`).
- **Uso de IA con cacería de alucinaciones.** Una IA produjo errores en fórmulas, datos, normas y referencias. Cada prompt se guarda literal y cada error detectado se registra. Un ejemplo documentado en esta misma área: la fase A de la investigación de M3 afirmó que las tres declaraciones de licencia piden citar la fuente, y era falso (`docs/investigacion/JJ-1_fuentes_m3.md`, §3.2). Los detalles están en las secciones de uso de IA y de cacería.
- **Normas y variables solo de su fuente oficial.** Ninguna norma ni definición de variable proviene de una IA (`CLAUDE.md`). Donde no hay fuente primaria, el texto lo dice: por ejemplo, los topes de jornada de M1.
- **Transparencia.** Datos, ficha de cada conjunto con su licencia y SHA-256, y código se entregan con el reporte (sección de reproducibilidad), de modo que otra persona puede revisar los datos y los resultados.

### Resumen por sistema

::: tabla etica-resumen
Título: Riesgos éticos por sistema y mitigación en el proyecto
Fuente: Elaboración propia a partir de docs/investigacion/ (DA-2, JO-1, JJ-1, CA-2, CA-6) y de las secciones 03, 05 y 07 del blog. El único «pendiente» que queda es una decisión humana (la redistribución de las imágenes de M2), no un resultado por escribir.

| Sistema | Riesgo | Mitigación en el proyecto | Estado |
|---|---|---|---|
| M1 (demanda) | Subestimar la demanda en picos porque la serie está censurada por la oferta | Reportar cuantiles (q0,9 como variante principal) junto al puntual; discutir la limitación; no presentar el pronóstico como demanda latente ni la flota q0,9 como «90 % de confianza» | Documentado; el q0,9 no cubre el pico observado en Bogotá–Sogamoso (115 frente a 139 vehículos) |
| M1 (conductores) | Sobrecarga de conductores si se programa con un pronóstico bajo; topes de jornada sin norma primaria hallada | No usar cifras de jornada sin fuente primaria; declarar los `TODO(cita)` de CA-2; mostrar el déficit del puntual frente a lo observado (940 frente a 1 330 conductores) | Documentado, con `TODO(cita)` abiertos |
| M1 (datos) | Reidentificación | Datos agregados sin personas; licencia CC BY-SA 4.0 atribuida | Bajo riesgo, documentado |
| M2 (conducción) | Rostros visibles, redistribución prohibida por el Data Use Agreement frente a CC BY 4.0 | Ninguna aplicada aún: el repositorio público versiona las 7 276 imágenes 224×224 (D1); no se publican las originales ni se reidentifica | Riesgo reconocido y no mitigado; decisión pendiente de Daniel (dueño del repositorio) sobre la redistribución de las imágenes |
| M2 (alertas) | Falsos positivos (sanción injusta) y falsos negativos (falsa seguridad); vigilancia laboral | Reportar errores por clase y con el umbral de la política de alertas; la alerta no debe desencadenar una sanción automática; definir con los trabajadores qué se registra antes de desplegar | Documentado: con el umbral 0,20 hay 205,5 falsas alarmas y 15,6 distracciones no detectadas por 1.000 imágenes de prueba (sección «Riesgos del sistema»); no medido fuera de contexto |
| M3 (datos) | Datos generados presentados como viajeros reales; licencia contradictoria | Declarar «generados»; citar la fuente; documentar MIT / CC0 / uso no comercial | Documentado |
| M3 (privacidad) | Exposición de nombre, correo y texto de reseña | `Name`, `Email` y `ReviewText` no pasan a lo procesado; «Usuario <id>» en la app | Aplicado (D6) |
| M3 (popularidad) | Amplificar los destinos más populares | Medir Gini y HHI de las recomendaciones; en estos datos la concentración no supera al azar | Documentado para datos generados |
| Transversal | Fuga que infla las métricas; errores de la IA | Particiones sin fuga y auditoría; guardado de prompts y registro de cacería | Aplicado |
:::

La [[tab:etica-resumen]] es un resumen, y el detalle y las fuentes de cada fila están en las subsecciones anteriores.
