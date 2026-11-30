## Uso de IA

<!-- DA-9a (redactor-tecnico, Sonnet): metodología y revisiones de DA-1 y DA-3. DA-12 (sesión de Daniel, 29-nov): prompts principales e impacto, con cifras de alucinaciones/prompts/ y alucinaciones/registro.md. -->

El enunciado espera que se use inteligencia artificial y advierte que esta se equivoca, a veces con total seguridad. Este equipo
trabajó con Claude Code y organizó el uso de la IA como un proceso con reglas, no como una conversación suelta: un Spec que manda,
subagentes con tareas pequeñas y revisores que no son quien escribió. Esta sección explica el proceso, dónde queda la evidencia
y qué detectaron los revisores en las dos primeras tareas de datos de M1 (DA-1 y DA-3).

Esta misma sección la escribió primero el agente `redactor-tecnico` (Sonnet) con el prompt `alucinaciones/prompts/DA-9a.md`; la
sesión de Daniel la completó con los prompts principales y el impacto, a partir de lo que registran el repositorio y la cacería.

### Spec Driven y Subagent Driven Development

**Spec Driven.** Primero se escribe lo que hay que construir, y solo después se construye. La fuente de verdad es
`docs/spec/SPEC.md`: un núcleo con las reglas, los contratos entre módulos y la plantilla común de análisis descriptivo, y en su
Anexo el enunciado literal del trabajo. Cada integrante tiene además una spec personal en `docs/spec/partes/`, y el tablero
`docs/spec/PLAN.md` lleva una línea por tarea. Las reglas que más importan para el uso de IA son estas (núcleo §0):

- El Spec está por encima del código: si un subagente lo contradice, gana el Spec o se cambia el Spec de forma explícita
  (por pull request, subiendo la versión y con una línea en el historial).
- Los subagentes no cambian el Spec ni resuelven lo que está marcado como pendiente o propuesto: lo escalan a la persona que los dirige.
- **Prohibido inventar** datos, constantes, normas, significados de variables, códigos DIVIPOLA, referencias o resultados. Si falta
  algo se escribe `TODO(dato-faltante)` o `TODO(cita)` y se reporta: un dato inventado es peor que uno faltante.
- El significado de las variables sale del diccionario oficial de cada conjunto, nunca de una IA, y toda norma colombiana se cita
  desde su fuente oficial.
- Todo prompt enviado a una IA se guarda literal antes de enviarlo.

**Subagent Driven.** Cada integrante dirige su propia sesión de Claude Code (el orquestador, en el modelo más capaz) y esta reparte
el trabajo entre agentes especializados definidos en `.claude/agents/`. Cada subagente recibe el contexto mínimo y suficiente:
la tarea, su sección de la spec personal, las secciones del núcleo que consume o produce, los apartados del enunciado que cubre y
su prueba de aceptación, y nada de otras partes (núcleo §10.2). Escribir primero la prueba y después el código es otra regla fija
del proyecto.

### El flujo de cada tarea

```
Responsable (orquesta su sesión de Claude Code, Opus)
  → implementador (Sonnet) o implementador-experto (Opus, tareas difíciles)   [prueba primero]
  → revisor-spec (Sonnet) → revisor-calidad (Haiku)
  → verificador de la tarea (verificador-matematico / auditor-fugas / cazador-alucinaciones, Opus)
  → pull request del responsable → Daniel revisa y fusiona → documentador (Haiku) actualiza MEMORIA y PLAN
```

Ese es el flujo de núcleo §10.1. Dicho en prosa: el implementador escribe la prueba y el código; el `revisor-spec` comprueba si
cumple el Spec y el enunciado al pie de la letra; el `revisor-calidad` revisa claridad y pruebas, con prioridad en lo que alguien
del equipo tendría que explicar o modificar en vivo en la sustentación; y el verificador de la columna «+ Verificador» de la tarea
(matemático, de fugas o cazador de alucinaciones) intenta romper el resultado. Cada revisor recibe un prompt propio que dice qué
revisar y que **no modifica archivos**: solo informa. Si un revisor rechaza, la tarea vuelve al implementador con los hallazgos.
Todo error de un subagente que se detecta es candidato al registro de la Cacería de la alucinación
(`alucinaciones/registro.md`; ver la sección «Cacería de la alucinación»).

### Los agentes, su modelo y por qué

La regla de asignación (núcleo §10.3) es: Haiku para lo mecánico y fácil de verificar; Sonnet para implementación con una spec
clara; Opus para diseño, matemáticas, fugas y auditoría, donde un error suena convincente. La sesión principal (el orquestador)
corre en Opus ([[tab:uso-ia-agentes]]).

::: tabla uso-ia-agentes
Título: Agentes del proyecto, su modelo y para qué se usan
Fuente: `docs/spec/SPEC.md` §10.3 (agentes definidos en `.claude/agents/`). La columna «Por qué ese nivel» aplica la regla de asignación del mismo apartado.

| Agente | Modelo | Para qué | Por qué ese nivel |
|---|---|---|---|
| `implementador` | Sonnet | Una tarea de código Python estándar, prueba primero | Implementación con una spec clara |
| `implementador-experto` | Opus | Tareas difíciles: pérdidas, origen rodante, partición sin fuga, Grad-CAM/CAM, negativos y pérdida de M3, modelo de flota | Un error de diseño o matemático suena convincente |
| `implementador-web` | Sonnet | App Next.js y video Remotion | Implementación con una spec clara |
| `curador-datos` | Sonnet | Descarga, diccionario, conteos, fuentes, ficha | Implementación con una spec clara |
| `analista-experimentos` | Sonnet | Corre búsquedas y 30 semillas, vigila la comparación justa, señala resultados sospechosos | Ejecución guiada por la spec |
| `revisor-spec` | Sonnet | ¿Cumple exactamente el Spec y el enunciado? | Contraste contra un texto de referencia |
| `revisor-calidad` | Haiku | Claridad y pruebas del código (se explica en vivo) | Lo mecánico y fácil de verificar |
| `verificador-matematico` | Opus | Deriva y comprueba numéricamente cada fórmula (pérdidas, LSTM/GRU, softmax y entropía cruzada, CAM, métricas, flota) | Matemáticas: donde un error suena convincente |
| `cazador-alucinaciones` | Opus | Contrasta afirmaciones de IA con fuentes primarias o experimentos; registra hallazgos | Auditoría adversarial |
| `redactor-tecnico` | Sonnet | Secciones del blog con figuras y tablas numeradas y citadas | Redacción guiada por resultados ya generados |
| `tutor-sustentacion` | Sonnet | Fichas, preguntas probables, predicciones verificadas para cambios en vivo | Redacción guiada por la spec |
| `auditor-reproducibilidad` | Haiku | Clon limpio, demos de menos de 2 minutos, sin internet, un comando | Lista de chequeo mecánica |
| `documentador` | Haiku | MEMORIA, PLAN, README, pies de figura, registro de prompts | Lo mecánico y fácil de verificar |
| `auditor-fugas` | Opus | Auditoría adversarial de fuga en los tres módulos: variables de M1 no conocibles 30 días antes y ventanas que miran al futuro; casi duplicados de M2 entre particiones; interacciones de prueba de M3 en entrenamiento o en la popularidad. Escribe la prueba que lo demuestra | Fugas: un error es silencioso y suena convincente |
| `investigador-fuentes` | Sonnet (con web) | Busca y cita la fuente primaria de lo que no sale de los datos (normativa, DIVIPOLA, diccionarios, artículos). Entrega cita APA, URL y fecha de consulta | Búsqueda y cita con formato fijo; su resultado se contrasta |
| `auditor-entregables` | Haiku | Recorre el enunciado como lista de chequeo y reporta qué existe y qué falta | Lista de chequeo mecánica |
:::

<!-- revisar: Daniel — la columna «Por qué ese nivel» es una justificación del redactor basada en la regla de §10.3; para los agentes que §10.3 no justifica uno a uno (analista-experimentos, tutor-sustentacion, investigador-fuentes, redactor-tecnico) es una inferencia. Ajusta o confirma. -->

### Dónde quedan los prompts

Cada prompt que se envía a un subagente (incluidos los del orquestador) se guarda **literal** en
`alucinaciones/prompts/<ID>.md` **antes** de enviarlo (núcleo §0, regla 6, y §9). El identificador es el de la tarea más una
letra: `DA-1a`, `DA-1b`… son los prompts de implementación de la tarea DA-1; `DA-1d` es el de corrección a partir de la revisión;
`DA-1-revision.md` y `DA-3-revision.md` contienen los prompts de los revisores. La razón es doble: el enunciado exige el prompt
literal de cada hallazgo de la cacería, y un prompt que se reconstruye de memoria después deja de ser evidencia.

Los prompts se guardan por tarea y por agente: [`JJ-6`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-6.md) es el que el integrante escribió a su sesión principal y
`JJ-6-verificador-matematico.md` el que esa sesión envió al verificador. A la entrega hay 212 prompts literales: 102 de Juan José,
36 de José, 27 de Andrés, 27 de Camila y 20 de Daniel ([carpeta completa](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts)). La diferencia no mide quién usó más la IA:
mide cuántas vueltas de revisión necesitó cada tarea y cuánto se partió el trabajo entre agentes.

### Prompts principales

La [[tab:uso-ia-prompts]] reúne, por módulo, los prompts que produjeron las piezas centrales del trabajo. Se eligieron los que abren
cada tarea (el que escribe el integrante o el que envía su sesión al primer implementador) y, para cada uno, lo que salió y qué
error atrapó después un revisor. Los demás (correcciones, revisores, documentador) están en la misma carpeta con el mismo prefijo.

::: tabla uso-ia-prompts
Título: Prompts principales del trabajo, qué pedían y qué salió de ellos
Fuente: `alucinaciones/prompts/` (prompts literales) y `alucinaciones/registro.md` (candidatos de la cacería, con su evidencia). Los prompts de la sesión principal son mensajes del integrante; los demás, de la sesión principal a un subagente.

| Módulo | Integrante | Prompt | Lo recibe | Qué pedía | Qué salió y qué se corrigió |
|---|---|---|---|---|---|
| Común | Daniel | [`DA-1b`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/DA-1b.md) | `implementador` (Sonnet) | Portar del Trabajo 2 la infraestructura: configuración, CLI, semillas, pruebas, hook del blog | La infraestructura que usan los cinco; también el origen de H-01: la marca `\bibliografia` quedó guardada con un carácter de control |
| M1 | Daniel | [`DA-3a`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/DA-3a.md) | `curador-datos` (Sonnet) | Construir las 6 series diarias de M1 desde el crudo de datos.gov.co con la regla de anómalos y días sin registro | `demanda_diaria.parquet`; los revisores corrigieron un conteo y la fecha de descarga ([[tab:uso-ia-revisiones]]) |
| M1 | Camila | [`CA-3a`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/CA-3a.md) | `implementador-experto` (Opus) | `dimensionar()`: flota y conductores a partir del pronóstico y de los parámetros operativos con fuente | La operación de M1; en su continuación (CA-3d) una cifra falsa en el comentario de una prueba |
| M1 | Camila | [`CA-6a`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/CA-6a.md) | `investigador-fuentes` (Sonnet) | Buscar fuentes de costos de flota para la pregunta de negocio 4 | El `cazador-alucinaciones` encontró una conclusión que el índice citado no permite («arrendar mueve ~un tercio de los costos») |
| M1 | Andrés | [`AN-1`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/AN-1.md) | sesión principal (Opus) | Prompt de 202 líneas de Andrés: partición, origen rodante, métricas y pérdidas, explicado paso a paso | El arnés de evaluación; el `auditor-fugas` corrigió lo que el implementador afirmaba de la prueba de perturbación |
| M1 | Andrés | [`AN-2a`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/AN-2a.md) | `implementador-experto` (Opus) | Pérdidas binomial negativa y cuantílica «en espacio log, estable» | El `verificador-matematico` halló un gradiente erróneo en k = 10⁴ por un `clamp` que nadie pidió |
| M1 | Andrés | [`AN-3`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/AN-3.md) | sesión principal (Opus) | MLP, GRU y LSTM con parada temprana fuera de `ajustar()` | Las redes de M1; la premisa «bit a bit en CPU», que venía en el prompt y no se cumplía con otro número de hilos |
| M2 | José | [`JO-3`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JO-3.md) | sesión principal (Opus) | Tres mensajes cortos: arrancar JO-3 y aceptar las decisiones D1–D5 que propuso la sesión | La partición sin fuga de M2 (341 grupos); tres candidatos: uno del implementador que el `auditor-fugas` desmintió y dos de la propia sesión principal |
| M2 | José | [`JO-4`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JO-4.md) | sesión principal (Opus) | «Toma las decisiones que consideres adecuado»: la sesión decidió D1–D6 por delegación | La logística de referencia (F1 macro 0,521); el `revisor-calidad` afirmó un comportamiento del CLI que no existe |
| M3 | Juan José | [`JJ-3`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-3.md) | sesión principal (Opus) | Partición por usuario sin fuga, con la premisa humana de que un acierto por lugar «es trivial» | La partición de M3; el `auditor-fugas` mostró que el acierto observado (204) es el esperado por azar (198,0): la premisa no se sostenía |
| M3 | Juan José | [`JJ-4`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-4.md) | sesión principal (Opus) | Popularidad, factorización ALS y métricas @K, con rangos de búsqueda propuestos por la sesión | La «mejor» factorización era la solución trivial X = Y = 0; la detectó el `verificador-matematico` |
| M3 | Juan José | [`JJ-5`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-5.md) | sesión principal (Opus) | Red de dos torres, búsqueda de 20 ensayos y 30 semillas | La red de M3; una medida de «personalización» propuesta en el prompt que no mide la personalización del ranking |
| M3 | Juan José | [`JJ-6`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-6.md) | sesión principal (Opus) | Preguntas de negocio, cinco usuarios y figuras mínimas | En cuatro vueltas, el `verificador-matematico` corrigió cinco errores del blog 07 y el intervalo de la campaña |
:::

Hay dos formas de dirigir en la tabla. Andrés y Juan José escribieron prompts largos y estructurados (qué leer, reglas, criterios de
aceptación, qué decisiones siguen abiertas); José dio mensajes cortos y delegó decisiones en la sesión principal, que las dejó
escritas como «[DECIDIDO por la sesión principal por delegación de José]» en su spec. Las dos funcionaron porque las decisiones
quedan en el Spec, donde cualquiera las puede revisar, y no solo en la conversación.

### Qué detectaron los revisores en DA-1 y DA-3

Las dos tareas ya pasaron por todo el flujo. Los revisores no encontraron lo mismo que el implementador había dado por
terminado, y eso es lo que justifica tener el flujo ([[tab:uso-ia-revisiones]]).

::: tabla uso-ia-revisiones
Título: Ejemplos de lo que los revisores detectaron en DA-1 y DA-3
Fuente: `alucinaciones/prompts/DA-1-revision.md` y `DA-1d.md` (DA-1); `alucinaciones/prompts/DA-3-revision.md` y `DA-3c.md`, `docs/investigacion/DA-3_auditoria_fugas.md` y `alucinaciones/evidencias/DA-3_auditoria_fugas/` (DA-3); mensajes de commit de `git log` (9d54ae1, 8ceed41, aafdb4c).

| Tarea | Revisor (modelo) | Qué detectó | Qué se hizo |
|---|---|---|---|
| DA-1 | `revisor-spec` (Sonnet) | Aprobó: la infraestructura cumple el Spec | Nada que corregir |
| DA-1 | `revisor-calidad` y `auditor-reproducibilidad` (Haiku) | `correr_demo` en `src/comun/notebooks.py` no capturaba `TimeoutExpired`, así que la celda del notebook de sustentación terminaría en un traceback | Se captura y devuelve el estado `"timeout"` con un mensaje claro, con prueba |
| DA-1 | ídem | El README listaba como funcionando comandos con configs que aún no existían, y en Windows pedía instalar sin avisar que la ruta profunda rompe `pip install` (límite de 260 caracteres) ni que el `python` del PATH era 3.13 y no 3.12 | README con ruta corta, `.venv\Scripts\python` en todos los comandos y los comandos de §4.1 presentados como «se habilita cuando el dueño entrega su tarea» |
| DA-1 | `revisor-calidad` (Haiku) | Pruebas del CLI dependían de subcomandos reales que seguían pendientes: fallarían cuando los dueños los implementaran | Se reemplazan por un subcomando falso registrado en la prueba |
| DA-1 | ídem | Una conversión de fechas dividía por `86_400e9`, suponiendo nanosegundos | Se cambia por una resta con `pd.Timedelta`, exigiendo que el SHA-256 de la serie sintética no cambie |
| DA-3 | `revisor-spec` (Sonnet) | Aprobó, con una observación: el enunciado pide el número de registros y solo se reportaba el del conjunto completo y las filas descargadas | Se mide con `scripts/descargar_m1.py contar` el número de registros crudos de las 6 rutas (1 372 746) y se distinguen cuatro conteos |
| DA-3 | `revisor-calidad` (Haiku) | El conteo «pasajeros = 0 con despachos ≥ 1» contaba solo `pasajeros == 0`, sin filtrar despachos: el número y la frase decían cosas distintas | Se corrige el conteo (531 de 25 248 filas descargadas) y se prueba con una fila (0, 0) |
| DA-3 | ídem | La fecha de descarga de `ficha.json` se tomaba de la fecha de modificación de los archivos, no de la descarga | Se toma del registro de consultas (`consultas_log.jsonl`) y falla con un error claro si no existe |
| DA-3 | `auditor-fugas` (Opus) | Ninguna fuga activa, pero tres riesgos para el arnés de evaluación: usar `anomalo` como variable de entrada, excluir anómalos del test, y que con orígenes semanales desde el 2023-07-01 nadie pronosticaba del 26 al 31 de diciembre de 2023 | Entran al núcleo §5.3 (Spec v0.5): lista blanca de columnas, test sin excluir anómalos, última fecha de origen anclada al 2023-12-01 |
| DA-3 | ídem | Si se usara el `despachos` del día objetivo como entrada, el MAE de prueba bajaría de 281 a 109 (52001-52356) y de 856 a 531 (15759-11001): una fuga grave que hoy nadie comete | Se deja escrito en el Spec que `despachos` y el detalle solo entran como rezagos de 30 días o más |
:::

Dos aclaraciones sobre estos ejemplos. Primero, son defectos del código y de la documentación que generó la IA y que el flujo
atrapó antes de que otro integrante los consumiera; por sí solos no son «hallazgos de la cacería» hasta que tengan su prompt
literal, la respuesta de la IA y la evidencia, con las seis partes que pide el enunciado (a la entrega el registro tiene 36 candidatos y Andrés, que consolida la cacería, decide cuáles se numeran como hallazgos;
ver la sección «Cacería de la alucinación»). Segundo, las inconsistencias entre el diccionario de datos.gov.co
y los datos mismos, documentadas en la sección de datos de M1, son un hallazgo sobre los datos, no una alucinación, salvo que alguna
IA haya afirmado lo contrario con un prompt guardado.

<!-- revisar: Daniel — decide cuáles de estas filas pasan al registro de la cacería (alucinaciones/registro.md). El auditor-fugas (DA-3) declaró «candidatos a hallazgo: ninguno». -->

### Impacto en el resultado final

**Qué hizo la IA y qué hicieron las personas.** Casi todo el código, las pruebas y los borradores del blog los escribieron
subagentes. Las personas escribieron el Spec, tomaron las decisiones marcadas como [DECIDIDO] en cada spec personal, revisaron
cada pull request y decidieron qué se corregía. Cuando una decisión se delegó en la IA (JO-4, por ejemplo), quedó escrita como
delegada, con su justificación, para que el integrante la pueda defender.

**Lo que los revisores atraparon.** El registro de la cacería tiene 36 candidatos: 20 de M3, 8 de M2, 7 de M1 y 1 común
(`alucinaciones/registro.md`). En 25 de ellos el detector fue uno de los tres verificadores adversariales en Opus
(`verificador-matematico`, `auditor-fugas` o `cazador-alucinaciones`); el resto lo encontraron el `revisor-spec`, el
`revisor-calidad`, la propia sesión principal o un integrante. Sin esos verificadores habrían llegado al reporte, entre otros:

- una factorización «óptima» que era la solución trivial X = Y = 0 (JJ-4);
- un gradiente erróneo de la binomial negativa en k = 10⁴ (AN-2);
- una garantía de reproducibilidad «bit a bit» que no se cumplía al cambiar el número de hilos (AN-3);
- conclusiones del blog que la tabla de al lado contradice (JJ-6) y una interpretación de un índice de costos que la fuente no
  permite (CA-6a).

**Los errores también nacen en el prompt.** Varios candidatos no los inventó el agente que los escribió: venían como premisa en el
prompt (de una persona o de la sesión principal) y el agente los convirtió en un hecho. Pasó con «un acierto por lugar es trivial»
(JJ-3, premisa humana; lo observado era lo esperado por azar), con «bit a bit en CPU» (AN-3), con los rangos de búsqueda que
llevaron a X = Y = 0 (JJ-4) y con la medida de «personalización» (JJ-5). Por eso los verificadores reciben el criterio de
aceptación y no las conclusiones esperadas.

**El Spec cambió por la IA, a propósito.** El `auditor-fugas` de DA-3 llevó tres reglas al núcleo (v0.5: lista blanca de columnas,
prueba sin excluir anómalos y último origen anclado al 2023-12-01), y la verificación de AN-1 llevó a la v0.8 (`modelo.fin`
obligatorio y comprobado por el arnés). Son cambios que una persona aprobó por pull request, no decisiones silenciosas de un agente.

**Lo que ningún revisor atrapó.** Algunos defectos aparecieron después, al usar el trabajo:

- La marca `\bibliografia` del blog (H-01) pasó todos los builds hasta que alguien escribió la primera cita.
- `test_no_network` reescribía los JSON de M3 de la app en cada corrida de la suite desde que existió el exportador; lo reportaron
  Andrés y José al ver archivos modificados que no habían tocado.
- Una prueba de M1 usa `/tmp` como ruta absoluta: pasa en la integración continua (Linux) y falla en los computadores con Windows del equipo.

Los tres se corrigieron o están anotados, y los dos primeros llevan ahora una prueba que los detecta.

La prueba de H-01 ya sirvió: mientras se escribía esta misma sección, un script de la sesión de Daniel volvió a guardar la
marca con un carácter de retroceso, y esta vez `tests/test_blog.py` lo detectó antes del commit.

**Costo.** El flujo no es gratis: 212 prompts guardados, tareas con hasta seis vueltas de implementador (JO-3) y revisores que a
veces se equivocan (el `revisor-calidad` de JO-4 afirmó un comportamiento del CLI que no existe, y es un candidato más). No se
midió el tiempo que la IA ahorró ni qué proporción del código quedó tal como la escribió el primer implementador, así que este
reporte no da esas cifras.

**Lecciones.** La IA aceleró la escritura, y la verificación adversarial fue lo que hizo confiable el resultado. Las reglas que más
pesaron:

- prohibir inventar datos y exigir `TODO(dato-faltante)`;
- guardar cada prompt antes de enviarlo;
- separar a quien escribe de quien revisa;
- poner en Opus a los verificadores de matemáticas y de fugas, que son donde un error suena convincente.
