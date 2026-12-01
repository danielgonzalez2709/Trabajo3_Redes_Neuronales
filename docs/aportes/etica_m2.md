<!--
APORTE DE ÉTICA DE M2 (JO-12, redactor-tecnico) — para Camila (CA-10)
Cómo usarlo: reemplazar la subsección «### M2: conducción distractiva (imágenes)» de `blog/secciones/10-etica.md` (de ese
encabezado hasta antes de «### M3») por el contenido de este archivo, desde el encabezado «### M2 — Conducción distractiva
(imágenes)» hasta el final. Este archivo NO forma parte del build del blog. La tabla de riesgos usa el id `m2-etica-riesgos` y se
cita en el texto con la sintaxis de tabla del blog; la numeración es automática.
Toda cifra sale de `results/data/m2/` (o de `docs/investigacion/` cuando se indica) y lleva su procedencia en la línea «Fuente:»
al final de cada subsección. Si una cifra cambia al volver a correr `run.py m2`, se actualiza aquí.
Las referencias `afridi2024`, `afridi2025`, `selvaraju2020`, `oms2011`, `mintransporte2022` y `congreso2002` ya existen en
`blog/references.bib` (verificadas en JO-11). La norma colombiana de protección de datos personales NO está: queda `TODO(cita)`.
Pendiente de revisión por José antes de pasar a Camila.
-->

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
  resolución mayor que la del repositorio procesado.
- *Resultados numéricos.* Las tablas y archivos de resultados no contienen imágenes; la galería se identifica por `id` de imagen
  (`m2_NNNNN`).

<!-- revisar: José — confirmé visualmente que las cinco imágenes de ejemplo de la app (`ejemplo_1.png` a `ejemplo_5.png`), la galería de aciertos y la figura de ejemplos por clase muestran rostros; NO abrí `galeria_errores.png`, `gradcam_aciertos.png`, `gradcam_errores.png` ni `frontera_duplicados.png` (sus pies ya dicen «Contiene rostros visibles»): confirmar visualmente que esas cuatro también los muestran, y confirmar que mostrar los 5 originales de 640 × 480 en la app pública es una decisión que quieren mantener. -->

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

<!-- revisar: José — (1) confirmar que mostrar rostros en la app pública (5 originales de 640 × 480) es aceptable o decidir con Daniel; (2) el escenario de prevalencia del 20 % es un cálculo agregado por el redactor (D7 pide 5, 10 y 20 %); (3) la descripción de la OMS, del PESV y del Código de Tránsito es la de JO-11, no se releyó la fuente primaria. -->
