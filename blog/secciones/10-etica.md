## Ética

<!-- Consolida: Camila (CA-10). Cada dueño aporta la ética de su módulo (núcleo §2, «Obligaciones de todos»). Solo se escribe lo que el repo documenta; lo que falta queda como «pendiente» o TODO(cita). -->

El enunciado pide una sección sobre el manejo de datos, la privacidad de conductores y usuarios, los sesgos de los conjuntos y los riesgos de cada sistema si se implementara (`docs/spec/SPEC.md`, Anexo, requisitos del reporte). Esta sección responde a eso sistema por sistema y cierra con los riesgos que comparten.

### Principios y alcance

Los tres sistemas son ejercicios académicos entrenados con datos públicos. Ninguno opera sobre personas reales en producción. Aun así, cada uno se parece a un sistema que sí podría desplegarse, y por eso se evalúa el daño que podría causar. Tres principios guían la sección:

1. **Decir qué es cada dato.** Un conjunto agregado, uno con fotos de personas y uno generado por programa plantean riesgos distintos, y el texto no los mezcla.
2. **No afirmar de más.** Donde la fuente no documenta algo (por ejemplo, si los usuarios de M3 son reales), se dice que no está documentado.
3. **Marcar lo que decide una persona.** Una licencia contradictoria o una condición de uso ambigua no la resuelve el código ni una IA, sino el equipo.

<!-- revisar: Camila — los tres principios son redacción nuestra, no una norma ni una referencia. -->

### M1: demanda de pasajeros y operación de flota

**Datos y privacidad.** La fuente es el conjunto de despachos de las terminales de transporte terrestre de la Superintendencia de Transporte [@supertransporte2026]. Cada registro es un agregado por terminal, clase de vehículo, nivel de servicio, ruta, fecha, hora y tipo de despacho, y no un viaje individual (`results/data/m1/eda/ficha.json`, campo `unidad_de_observacion`; sección de análisis descriptivo de M1). Los datos no traen nombres, documentos ni identificadores de pasajeros o de conductores. Por eso el riesgo de reidentificación es bajo. El módulo no mide el comportamiento de ningún conductor concreto.
La licencia del conjunto es CC BY-SA 4.0, que exige atribución y compartir igual (`docs/investigacion/DA-2_fuentes_m1.md`, §1 y nota final). Los derivados que se publiquen (series procesadas, figuras) se atribuyen a la fuente y a los divipola del DANE [@dane2024].

**Cómo se usaría el pronóstico.** El resultado de M1 es un número de pasajeros, vehículos y conductores por ruta y fecha. Las decisiones que se tomarían con él afectan a dos grupos.

- **Conductores.** Un pronóstico bajo lleva a programar menos conductores de los necesarios, y el riesgo es que los que hay hagan más horas. Un pronóstico alto lleva a contratar de más. La investigación normativa de la tarea CA-2 no encontró ninguna norma colombiana que fije horas máximas de conducción continua o diaria ni pausas para el transporte público de pasajeros. Lo único primario es el artículo 6 de la Resolución 315 de 2013, que habla de «descansos necesarios» sin cifra y de un segundo conductor en recorridos de más de 8 horas [@mintransporte2013, art. 6] (verificación en `docs/investigacion/CA-2_verificacion.md`, §3 y §5). La búsqueda no pretende ser exhaustiva. Por eso las cifras de jornada del modelo operativo no se presentan como obligación legal, y cualquier tope de horas que figure en blogs o salga de una IA no tiene fuente primaria hallada (ibíd., §1.6). El tope de 10 horas del Decreto 1393 de 1970 aparece citado por una sentencia, pero su vigencia no se comprobó y no se usa como valor de jornada (ibíd., §1.5).
- **Pasajeros.** Un pronóstico bajo deja gente sin servicio en temporadas altas. El análisis de flota (propia, arrendada o convenio) se apoya en un marco legal que se leyó en fuente primaria [@presidencia2015; @mintransporte2020, art. 8] (`docs/investigacion/CA-6_verificacion.md`).

**Sesgos y límites del conjunto.** Son los del enunciado y están documentados en el análisis descriptivo.

- *Demanda censurada por la oferta.* La serie cuenta a quienes abordaron, no a quienes quisieron viajar. Si faltaron sillas, esa demanda no aparece (`docs/spec/SPEC.md`, limitaciones de M1). Un modelo entrenado así tiende a **subestimar** los picos y, si se usara para dimensionar flota, reproduciría la escasez pasada. <!-- revisar: Camila — la consecuencia («reproduciría la escasez») es una inferencia nuestra, no una medición. -->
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

[[tab:m1-etica-contraste]] muestra que el puntual se queda corto en las tres rutas: 214 vehículos frente a 295 observados (el total del puntual es de `totales.punto`; el observado, suma propia) y 940 conductores frente a 1 330. Las consecuencias recaen en dos grupos. Los pasajeros se quedan sin silla en los días de pico, y esa demanda no atendida no deja rastro en la serie, porque la serie solo cuenta a quienes abordaron. A los conductores les tocaría cubrir el pico con la nómina del puntual, es decir, con más horas por persona que las de la jornada efectiva supuesta (7 h; `configs/m1/operacion.yaml`). Esa jornada es un supuesto del equipo sin norma primaria (véase arriba), de modo que el exceso no puede medirse contra un tope legal. <!-- revisar: Camila — la consecuencia para los conductores («más horas por persona») es una inferencia del modelo operativo, no una medición de jornadas reales. -->

**Ni el cuantil 0,9 alcanza siempre.** En Bogotá–Sogamoso la flota con q0,9 es de 115 vehículos frente a 139 observados, y los conductores son 590 frente a 711 (misma tabla). La cobertura del q0,9 de la GRU en la ruta 11001-15759 en prueba es 0,887 (`results/data/m1/summary.json`, `modelos.red_gru.por_ruta.11001-15759.cobertura_q0.9.media` = 0,8868, media de 30 semillas), por debajo del 0,90 nominal; en la ruta inversa 15759-11001 es 0,988. En Bogotá–Cali y Pasto–Ipiales el q0,9 sí cubre el pico observado (123 frente a 118 y 46 frente a 38 vehículos). Por eso el blog muestra los cuantiles en lugar de un solo número y presenta la elección del cuantil como una decisión de negocio, que pondera el costo de un pasajero sin atender frente al de un vehículo sobrante; esos costos no tienen fuente oficial (sección «M1 — Operación y dimensionamiento», parámetros operativos). <!-- revisar: Camila — confirmar que «0,887» es la cobertura en prueba de la GRU y no la de validación; el valor sale de `summary.json`, `modelos.red_gru`. -->

**Qué significa «flota con q0,9».** Es la flota que atiende la demanda del cuantil 0,9 de cada día, y no una flota con «90 % de confianza» de que alcance durante los 30 días: el cuantil se aplica día a día, y aun día a día la cobertura medida en prueba queda por debajo del 0,90 nominal en Bogotá→Sogamoso (0,887). Presentarla como «90 % de seguridad» induciría una falsa tranquilidad.

**La recomendación de arriendo depende de supuestos.** La recomendación de arrendar flota en temporada alta (10 a 31 de diciembre de 2023; 47 vehículos adicionales con q0,9, `resumen.json`, `adicionales`) es cualitativa. Descansa en tiempos de recorrido y de ciclo, en una ocupación objetivo de 0,61, en una jornada efectiva de 7 h y en un ausentismo de 0,09, todos supuestos del equipo sin fuente oficial, y en una comparación cualitativa, porque no hay costos en pesos con fuente oficial (`docs/investigacion/CA-6_costos_flota.md`; sección «M1 — Operación y dimensionamiento», parámetros y respuesta a la pregunta 4). La sensibilidad del blog indica que un error de ±10 % en la demanda o en la ocupación mueve la flota total entre 9 y 11 %. No es una optimización de costos ni debe usarse para contratar sin revisar esos supuestos con datos de la empresa.

**Qué hace el proyecto para mitigar.** Los cuantiles se reportan junto al valor puntual para que quien decida vea la incertidumbre (variante principal q0,9, con el puntual como contexto), la evaluación contra lo observado se declara ex post y no como criterio de decisión, y la política de flota se discute contra las preguntas de negocio y la sensibilidad, no contra una sola cifra. Se enlaza con la sección «M1 — Operación y dimensionamiento». <!-- revisar: Camila — confirmar la redacción de la mitigación. -->

### M2: conducción distractiva (imágenes)

M2 clasifica fotos de conductores según su comportamiento. Es el módulo con mayor riesgo para las personas, porque las fotos muestran a personas reales y el uso natural del clasificador es vigilar a conductores.

**Consentimiento, privacidad y licencia del conjunto.** Lo que documenta la investigación de fuentes (`docs/investigacion/JO-1_fuentes_m2.md`):

- El artículo del conjunto declara en su «Ethics Statement» que todos los participantes dieron consentimiento informado y que no se recogió información identificable o personal (ibíd., F-19).
- El depósito de Zenodo incluye un `DATA USE AGREEMENT.docx` que dice que el conjunto contiene imágenes de alta resolución de conductores, algunas con rostros visibles. Ese mismo documento prohíbe intentar identificar o reidentificar a las personas, pide uso académico y no comercial, y dice que el receptor no debe redistribuir, vender ni compartir el conjunto con terceros sin permiso escrito del titular (ibíd., F-10 y contradicción C-6).
- La licencia declarada en Mendeley y en Zenodo es CC BY 4.0, que sí permite compartir con atribución (ibíd., F-8 y F-10). **Las dos condiciones se contradicen**, y el propio archivo señala que no se sabe si el acuerdo aplica a quien descarga desde Mendeley (`TODO(dato-faltante)` en ibíd., F-10).

Lo que el proyecto hace hoy con las imágenes: el repositorio es **público** y versiona las 7 276 imágenes procesadas, redimensionadas a 224×224, en `data/processed/m2/imagenes/` (decisión D1 de `docs/spec/partes/jose.md`, porque el Anexo exige los datos procesados en el repositorio; `git ls-files data/processed/m2`, rama `main`). Esto es compatible con la licencia CC BY 4.0, pero no con la condición del Data Use Agreement de Zenodo, que prohíbe compartir el conjunto sin permiso escrito del titular, si ese acuerdo aplica a quien descarga desde Mendeley. **La contradicción sigue abierta y no hay una mitigación aplicada:** no se ha aplicado la condición más restrictiva. Lo que sí es cierto es que no se publican las imágenes originales de alta resolución y que no se intenta identificar a nadie. La decisión (retirar las imágenes del repositorio y de su historial, o hacerlo privado) es de José y Daniel (JO-11). <!-- pendiente: José, Daniel (JO-11): retirar imágenes o repo privado --> <!-- revisar: José — qué se muestra de las imágenes en la app y en el blog, y si hay ejemplos con rostros (núcleo §5.5). -->

**Riesgos del sistema si se implementara.** Lo siguiente sale del tipo de tarea y no de un resultado medido, y por eso queda para validar por el dueño.

- *Falso positivo:* alertar a un conductor atento. El costo es una sanción o una desconfianza injustas.
- *Falso negativo:* no alertar sobre una distracción real, y dar una seguridad que no existe.
- *Vigilancia laboral:* un clasificador por cámara puede pasar de ayuda a control continuo de los trabajadores, y por eso conviene definir con ellos qué se registra y quién ve las imágenes.
- *Sesgos de las imágenes:* es posible que los conductores, las cabinas, las cámaras y la iluminación sean de un solo contexto (hipótesis: no está confirmada en `docs/investigacion/JO-1_fuentes_m2.md`). Cualquier diferencia de rendimiento con otras condiciones debe medirse antes de usar el modelo fuera de ellas.

<!-- pendiente: José (JO-2/JO-3) — cifras de falsos positivos y negativos por clase (matriz de confusión), dispositivos y número de conductores del conjunto (JO-1 los registra), prueba de robustez fuera del contexto y qué dice el análisis de interpretabilidad (Grad-CAM) sobre dónde mira el modelo. Hasta entonces esta subsección no afirma ninguna cifra de M2. -->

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
Fuente: Elaboración propia a partir de docs/investigacion/ (DA-2, JO-1, JJ-1, CA-2, CA-6) y de las secciones 03, 05 y 07 del blog. Las celdas con «pendiente» dependen de resultados aún no escritos en el repositorio.

| Sistema | Riesgo | Mitigación en el proyecto | Estado |
|---|---|---|---|
| M1 (demanda) | Subestimar la demanda en picos porque la serie está censurada por la oferta | Reportar cuantiles (q0,9 como variante principal) junto al puntual; discutir la limitación; no presentar el pronóstico como demanda latente ni la flota q0,9 como «90 % de confianza» | Documentado; el q0,9 no cubre el pico observado en Bogotá–Sogamoso (115 frente a 139 vehículos) |
| M1 (conductores) | Sobrecarga de conductores si se programa con un pronóstico bajo; topes de jornada sin norma primaria hallada | No usar cifras de jornada sin fuente primaria; declarar los `TODO(cita)` de CA-2; mostrar el déficit del puntual frente a lo observado (940 frente a 1 330 conductores) | Documentado, con `TODO(cita)` abiertos |
| M1 (datos) | Reidentificación | Datos agregados sin personas; licencia CC BY-SA 4.0 atribuida | Bajo riesgo, documentado |
| M2 (conducción) | Rostros visibles, redistribución prohibida por el Data Use Agreement frente a CC BY 4.0 | Ninguna aplicada aún: el repositorio público versiona las 7 276 imágenes 224×224 (D1); no se publican las originales ni se reidentifica | Decisión humana pendiente (JO-11, José y Daniel; JO-1, C-6) |
| M2 (alertas) | Falsos positivos (sanción injusta) y falsos negativos (falsa seguridad); vigilancia laboral | Reportar errores por clase; definir qué se registra antes de desplegar | Pendiente: José (JO-2) |
| M3 (datos) | Datos generados presentados como viajeros reales; licencia contradictoria | Declarar «generados»; citar la fuente; documentar MIT / CC0 / uso no comercial | Documentado |
| M3 (privacidad) | Exposición de nombre, correo y texto de reseña | `Name`, `Email` y `ReviewText` no pasan a lo procesado; «Usuario <id>» en la app | Aplicado (D6) |
| M3 (popularidad) | Amplificar los destinos más populares | Medir Gini y HHI de las recomendaciones; en estos datos la concentración no supera al azar | Documentado para datos generados |
| Transversal | Fuga que infla las métricas; errores de la IA | Particiones sin fuga y auditoría; guardado de prompts y registro de cacería | Aplicado |
:::

La [[tab:etica-resumen]] es un resumen, y el detalle y las fuentes de cada fila están en las subsecciones anteriores.
