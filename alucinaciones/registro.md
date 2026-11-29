# Registro de la Cacería de la alucinación

Meta: ≥ 5 hallazgos genuinos, ≥ 3 categorías (Matemáticas, Código, Datos del mundo real, Bibliografía, Conceptos),
≥ 1 por módulo (M1, M2, M3) y ≥ 1 por persona. Consolida: Andrés. **Nunca inventar:** un hallazgo sin prompt literal o sin
evidencia no cuenta.

## Cobertura
| Módulo / categoría | Matemáticas | Código | Datos del mundo real | Bibliografía | Conceptos |
|---|---|---|---|---|---|
| M1 | | | | | |
| M2 | 1 candidato menor sin número (JO-2a, analista) | 1 candidato menor sin número (JO-1, orquestador) | 1 candidato sin número (JO-3a, implementador-experto) · 1 candidato menor sin número (JO-3c, orquestador) · 1 candidato sin número (JO-2b, pre-anotación IA) | | 1 candidato menor sin número (JO-3b, orquestador; sin prompt literal) · 1 candidato menor sin número (JO-2c, redactor) |
| M3 | 1 candidato sin número (JJ-2, redactor) · 1 candidato sin número (JJ-3, implementador-experto + orquestador) | 1 candidato menor sin número (JJ-2, analista) | 2 candidatos sin número (JJ-1b) · 1 candidato menor sin número (JJ-3, orquestador + redactor) | | 1 candidato condicionado a fuente primaria (JJ-2, redactor) |
| Común | | H-01 (candidato) | | | |

## Hallazgos

### H-01 — La marca `\bibliografia` del blog se guardó con un carácter de control
- **Módulo / categoría / quién lo encontró:** Común (blog) / **Código** / Daniel (lo detectó el subagente `redactor-tecnico`
  de DA-9a al citar la primera referencia; lo confirmó Daniel con los bytes del commit).
- **1. Prompt literal:** `alucinaciones/prompts/DA-1b.md` (subagente `implementador`, Sonnet, 24-nov-2026), que pedía portar
  `blog/docs/index.md` del Trabajo 2 con la marca de bibliografía.
- **2. Respuesta relevante de la IA:** el archivo `blog/docs/index.md` del commit `ba19487` contiene los bytes
  `\n\x08ibliografia` (backspace, 0x08) donde debía ir `\bibliografia`, y el agente reportó «`mkdocs build --strict` termina con
  código 0 … No hay WARNING ni ERROR».
- **3. Cómo se sospechó:** en DA-9a, al agregar la primera cita (`[@supertransporte2026]`), el build estricto falló con
  «citas sin marca de bibliografía»; el agente encontró el byte 0x08 al inspeccionar la marca.
- **4. Evidencia:** `alucinaciones/evidencias/H-01_backspace/verificar.py` y `salida.txt`: en `ba19487` la marca es
  `b'\n\x08ibliografia'` (contiene 0x08: True); en el árbol corregido es `b'\\bibliografia'` (0x08: False). El build pasaba
  porque el hook solo exige la marca cuando hay citas, y en DA-1b el blog no tenía ninguna.
- **5. Corrección:** se reescribió la marca como `\bibliografia` (DA-9a) y se agregaron dos pruebas en `tests/test_blog.py`
  (`test_fuentes_del_blog_sin_caracteres_de_control`, `test_la_marca_de_bibliografia_esta_bien_escrita`) que fallan con la
  versión de `ba19487` y pasan con la corregida.
- **6. Lección aprendida:** «el build pasa» no prueba que una marca funcione si el caso que la ejercita no existe todavía.
  Una prueba con una cita de prueba (o que busque caracteres de control) lo habría atrapado en DA-1. Al escribir archivos con
  barras invertidas desde código (`"\b"` en Python es backspace), usar cadenas crudas o verificar los bytes.
- **Estado:** candidato (falta revisión de Andrés como consolidador). Nota: es un error de escritura de código de la IA, no
  una afirmación falsa; Andrés decide si cuenta en la categoría Código.

### H-?? (JJ-1b) — «Las tres licencias del conjunto de Kaggle piden citar la fuente»
- **Módulo / categoría / quién lo encontró:** M3 / **Datos del mundo real** (licencia del conjunto) / lo detectó el
  `revisor-spec` (Sonnet) en la revisión 1 de JJ-1b (bloqueante B-1); lo verificó de forma independiente el
  `cazador-alucinaciones` (Opus) en R3. Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-1a.md` (sesión orquestadora, Opus, fase A: redactar
  `docs/investigacion/JJ-1_fuentes_m3.md` con la licencia «con citas literales») y `alucinaciones/prompts/JJ-1b-implementador.md`
  (implementador, Sonnet, fase B: «licencia con la contradicción (D5)»).
- **2. Respuesta relevante de la IA:** la orquestadora escribió en `JJ-1_fuentes_m3.md` §3.2 (fase A): «Para este trabajo
  académico no comercial las tres permiten el uso, y todas coinciden en pedir que se cite la fuente.» El implementador lo
  copió y lo amplió en la clave `fuente.lectura_licencia` de `configs/m3/datos.yaml` («Para este trabajo académico no
  comercial las tres declaraciones permiten el uso y todas piden citar la fuente»), que el código copiaba a
  `ficha.json` (`licencia.contradiccion`) y a `data/fuentes.md`; en su informe lo describió como «el texto de §3.2»
  (`alucinaciones/evidencias/JJ-1b/respuesta-implementador.md` §4, punto 1). Un posible origen: la respuesta de A2
  (`alucinaciones/evidencias/JJ-1a/respuesta-investigador-fuentes.md`, línea 118) termina con «Pide citar la fuente.», sin
  sujeto explícito.
- **3. Cómo se sospechó:** el `revisor-spec` vio una afirmación normativa que D5 no pedía y que nadie había contrastado
  (A3 solo había verificado que MIT y CC0 permiten el uso comercial): `alucinaciones/evidencias/JJ-1b/respuesta-revisor-spec-1.md`, B-1.
- **4. Evidencia:** (a) fuente del conjunto: `alucinaciones/evidencias/JJ-1b/licencia_citar/verificar.py` → `salida.txt`
  y `alucinaciones/evidencias/JJ-1b/verificar_R3.py` §4 → `verificar_R3_salida.txt`: en la respuesta cruda de Kaggle solo la
  sección «Usage» contiene «cite»; la sección «License» («CC0: Public Domain - … can be used without restrictions.») no
  contiene cite, citation, attribution ni credit. (b) Textos oficiales (fragmentos literales con URL y hora de consulta en
  `alucinaciones/evidencias/JJ-1b/licencias_fragmentos.md`; `verificar_R3.py` §7): el código legal de CC0 no tiene ninguna
  condición de cita ni de atribución (0 apariciones de esas palabras en el texto legal) y su renuncia abarca los «moral
  rights retained by the original author(s)» y «any purpose whatsoever, including without limitation commercial»; la
  escritura (deed) dice «all without asking permission». La única condición de la MIT es «The above copyright notice and this
  permission notice shall be included in all copies or substantial portions of the Software.»: conservar un aviso en las
  copias, no citar la fuente en un trabajo. Conclusión: de las tres declaraciones, solo «Usage» pide citar. **Límite de la
  evidencia:** los archivos de las fases A y B no estaban versionados, así que el texto original solo consta en la nota de
  corrección de `JJ-1_fuentes_m3.md` §3.2, en el informe literal del revisor (B-1) y en `licencia_citar/README.md`.
- **5. Corrección:** `JJ-1_fuentes_m3.md` §3.2 corregido por la orquestadora (con nota de procedencia); `lectura_licencia`
  eliminada del YAML y del código, y fila Licencia de `data/fuentes.md` corregida por el implementador
  (`alucinaciones/prompts/JJ-1b-implementador-2.md`); `licencia.contradiccion` ahora es solo la plantilla del código más las
  citas leídas del JSON, con una prueba que exige que no aparezcan «piden citar» ni «permiten» (`tests/test_datos_m3.py`).
  R3 comprobó que el texto vigente coincide exactamente con esa plantilla.
- **6. Lección aprendida:** una afirmación sobre lo que *exige* una licencia es normativa: se contrasta cláusula por cláusula
  con el texto legal oficial, no con un resumen. Verificar que «las tres permiten el uso comercial» no verifica que «las tres
  piden citar». Un `grep` de cite/attribution en la sección «License» y en el código legal de CC0 lo habría atrapado en la
  fase A. Y lo que una IA escribe en un archivo de configuración se propaga a todas las salidas: mejor que el código solo
  emita citas leídas de la fuente.
- **Estado:** candidato (lo numera y lo decide Andrés).

### H-?? (JJ-1b) — «Las opciones de Preferences y los valores de Type no comparten vocabulario»
- **Módulo / categoría / quién lo encontró:** M3 / **Datos del mundo real** (característica del conjunto; el texto estaba
  fijo en el código) / lo detectó el `revisor-spec` (Sonnet) en la revisión 1 de JJ-1b (bloqueante B-2); el
  `cazador-alucinaciones` (Opus, R3) reprodujo la medición. Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-1b-implementador.md` (implementador, Sonnet), que pedía documentar
  «vocabularios distintos entre las opciones de `Preferences` y los valores de `Type` (diferencia de conjuntos medida)».
- **2. Respuesta relevante de la IA:** en `src/m3_recomendacion/datos.py` (líneas 418-419 de esa versión) el implementador
  escribió como texto fijo la `descripcion` de la inconsistencia `vocabularios_preferencias_vs_type`, que pasaba a
  `results/data/m3/eda/diccionario.json`: «Las opciones de Preferences y los valores de Type **no comparten vocabulario**»
  (cita literal del revisor, `alucinaciones/evidencias/JJ-1b/respuesta-revisor-spec-1.md`, B-2). En su informe el
  implementador confirma que «El campo `descripcion` de cada inconsistencia es texto fijo; `se_presenta` es el que dice si
  la medición la confirma» (`respuesta-implementador.md` §4, punto 2).
- **3. Cómo se sospechó:** el revisor comparó la frase con el bloque `medido` de la misma entrada, que mostraba 4 de 5
  opciones en común.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-1b/verificar_R3.py` §4 → `verificar_R3_salida.txt`, recalculado desde los
  CSV: opciones de `Preferences` = {Adventure, Beaches, City, Historical, Nature}; valores de `Type` = {Adventure, Beach,
  City, Historical, Nature}; en ambos: Adventure, City, Historical y Nature; solo difieren `Beaches` ↔ `Beach`. «No comparten
  vocabulario» es falso. **Límite de la evidencia:** `datos.py` y `diccionario.json` no estaban versionados; el texto
  original solo consta en la cita literal del revisor (la versión de `diccionario.json` con SHA-256 `9856d778…`, que reporta
  `respuesta-implementador.md`, ya no existe).
- **5. Corrección:** la `descripcion` se deriva ahora de lo medido («4 de 5 opciones de Preferences coinciden con valores de
  Type; solo en Preferences: Beaches; solo en Type: Beach. …»), con prueba en las dos formas
  (`alucinaciones/prompts/JJ-1b-implementador-2.md`, `respuesta-implementador-2.md`). R3 comprobó que la frase vigente
  coincide con su medición.
- **6. Lección aprendida:** un texto descriptivo fijo junto a una medición puede contradecirla sin que falle nada. Si la frase
  se deriva de los números (o una prueba compara la frase con `medido`), el error es imposible. La consigna del prompt
  («vocabularios distintos») era correcta; la IA la exageró al pasarla a una frase absoluta.
- **Estado:** candidato menor (lo numera y lo decide Andrés; puede contarse como Datos del mundo real o como Código).

### H-?? (JJ-2) — «Los p de H-M3-1 a H-M3-4 son por permutación entre usuarios … los intervalos son por remuestreos de usuarios»
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (descripción del método de inferencia: cómo se calculan
  los p y los IC; Andrés puede reclasificarlo como Código) / lo detectó el `verificador-matematico` (Opus) en R2, 1.ª vuelta
  (bloqueante B2); lo reprodujo el `cazador-alucinaciones` (Opus) en R4. Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-2-redactor-tecnico.md` (redactor-tecnico, Sonnet, 26-nov-2026). El prompt
  obligaba a sacar cada cifra y método de `results/data/m3/eda/`, incluido `pruebas_hipotesis.json`.
- **2. Respuesta relevante de la IA:** primera versión de `blog/secciones/07-m3-recomendacion.md` (herramienta Write del
  redactor, 2026-11-26T07:01:19Z; l. 302-304 de esa versión): «Los p de H-M3-1 a H-M3-4 son por permutación entre usuarios
  (10 000 permutaciones, …); los de H-M3-5, por simulación del reparto uniforme (2 000); los intervalos son por percentiles
  de 2 000 remuestreos de usuarios (o de destinos en H-M3-3) (`pruebas_hipotesis.json`, `metodo_p`, …)». Hay dos errores y
  una omisión: (a) H-M3-3 no permuta entre usuarios; (b) los IC de H-M3-5 no son remuestreos; (c) no dice que los p de
  H-M3-6 son asintóticos. La frase cita como fuente el mismo archivo que la contradice.
- **3. Cómo se sospechó:** R2 recalculó cada prueba con código propio y comparó la frase con `metodo_p` y `metodo_ic` de
  cada entrada.
- **4. Evidencia** (reproducible; en `alucinaciones/evidencias/JJ-2/`, copiada por la sesión principal desde el scratchpad
  de R4):
  - `blog_07_redactor_v1.md` es la primera versión del blog, sacada sin cambios de la llamada Write del transcript del
    subagente (SHA-256 `40c16854…cdae42`). El blog no estaba versionado: `HEAD` solo tiene el esqueleto.
  - `verificar_R4.py` §4 → `verificar_R4_salida.txt`. En `results/data/m3/eda/pruebas_hipotesis.json`:
    - `H3_spearman_popularidad.descripcion` = «Permutación de la popularidad entre los destinos».
    - `H5_*.efecto.metodo_ic` = «observado menos los percentiles de 2000 simulaciones … no es un bootstrap».
    - `H6_*.metodo_p` = «asintótica (χ²)» y «asintótica con corrección por empates».
  - Informe de R2: B2 y «candidato a hallazgo 1».
- **5. Corrección:** el redactor la reescribió siguiendo `alucinaciones/prompts/JJ-2-redactor-tecnico-2.md` (punto 1). El
  blog vigente (l. 312-324) da el método de cada hipótesis por separado: H-M3-1, H-M3-2 y H-M3-4 permutan entre usuarios;
  H-M3-3 entre destinos; H-M3-5 usa simulación con IC por inversión; H-M3-6 usa p asintóticos. R2 lo aprobó en su 2.ª vuelta
  y R4 lo comprobó.
- **6. Lección aprendida:** generalizar un método a un rango («de H-M3-1 a H-M3-4») suena bien pero es falso cuando una sola
  prueba difiere. La verificación que lo habría evitado es generar esa lista desde `metodo_p` y `metodo_ic` (o comparar la
  frase con esas claves en una prueba), en vez de resumirla a mano.
- **Estado:** candidato (lo numera y lo decide Andrés).

### H-?? (JJ-2) — La regla de veredicto escrita en `pruebas_hipotesis.json` no era la que aplicaba el código
- **Módulo / categoría / quién lo encontró:** M3 / **Código** (la salida documenta una regla distinta de la implementada) /
  lo detectó el `verificador-matematico` (Opus) en R2, 1.ª vuelta (bloqueante B1); lo reprodujo el `cazador-alucinaciones`
  (Opus) en R4. Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-2-analista-experimentos.md` (analista-experimentos, Sonnet, 26-nov-2026),
  E4: «define el criterio en la config y en el `resultado` … "Refutada" solo si … el efecto es compatible con cero con un
  intervalo estrecho».
- **2. Respuesta relevante de la IA:** en `src/m3_recomendacion/eda.py`, el analista escribió como texto fijo la clave
  `criterio_de_veredicto.regla` de `pruebas_hipotesis.json`: «refuta si p ajustado >= alfa y el IC 95 % del efecto queda
  dentro de ±mínimo». Así lo muestran la llamada Write de 06:50:19Z y la copia `pr_antes.json` de las 02:21 hora local
  (SHA-256 `64fba6e8…96fee8`).
  - En la primera versión, la función `veredicto_de_prueba` también decía eso (`estrecho = hi < minimo` en las pruebas
    «mayor»).
  - A las 06:53 el propio analista cambió la función, su docstring y `configs/m3/eda.yaml` para exigir además que el IC
    contenga el 0. **No actualizó el texto fijo.**
  - En su informe dijo: «La regla de «refuta» exige que el IC contenga el 0. La primera versión no lo exigía y declaraba
    refutada H-M3-1». Eso era cierto para el código, pero no para la regla publicada en el JSON.
- **3. Cómo se sospechó:** R2 aplicó la regla escrita a las 10 pruebas. En H-M3-1 daba un veredicto distinto del guardado.
- **4. Evidencia** (en `alucinaciones/evidencias/JJ-2/`):
  - `verificar_R4.py` §3 → `verificar_R4_salida.txt`, con `pr_antes.json`, `hip_antes.json` y `eda_analista_v1.py`.
  - Valores de H1: p ajustado 0,19998 ≥ 0,05; IC [0,000599; 0,046898] ⊂ (−0,05; 0,05).
  - Con esos valores, la regla escrita da «refuta», o sea H-M3-1 «refutada».
  - `veredicto_de_prueba` da «indeterminada», y `hip_antes.json` guarda «no concluyente».
  - Informe de R2: B1 y «candidato a hallazgo 2».
- **5. Corrección:** `alucinaciones/prompts/JJ-2-analista-experimentos-3.md`, punto 1. Ahora el texto se lee de
  `configs/m3/eda.yaml` (`regla_de_veredicto`), que es la única fuente, y una prueba fija el caso de H-M3-1. R2 (2.ª vuelta)
  y R4 (`verificar_R4.py` §2) comprobaron que las 10 pruebas dan, con la función vigente, los criterios guardados en
  `hipotesis.json`.
- **6. Lección aprendida:** si una regla existe en dos lugares (código y texto fijo), cambiar uno deja el otro desactualizado
  sin que falle nada. Una sola fuente para el texto y una prueba que aplique la regla escrita a un caso límite lo habrían
  atrapado.
- **Estado:** candidato **menor**. Es un cambio a medias, no una afirmación inventada sobre el mundo; Andrés decide si cuenta
  en Código, igual que H-01.

### H-?? (JJ-2) — «Los efectos mínimos … no son umbrales de la literatura» (CONDICIONADO: falta fuente primaria)
- **Módulo / categoría / quién lo encontró:** M3 / **Conceptos** (afirmación sobre la literatura estadística; podría ser
  Bibliografía) / lo detectó el `verificador-matematico` (Opus) en R2, 1.ª vuelta (tabla de fórmulas, fila «Mínimo de
  δ = 0,147»); lo evaluó el `cazador-alucinaciones` (Opus) en R4.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-2-redactor-tecnico.md` (redactor-tecnico, Sonnet), punto 6: «Declara el
  criterio de veredicto y los efectos mínimos como **convención nuestra** …, sin presentarlos como norma de la literatura».
  El prompt pedía no *presentarlos* como norma. La IA lo convirtió en la afirmación de que *no son* umbrales de la
  literatura.
- **2. Respuesta relevante de la IA:** primera versión del blog (`blog_07_redactor_v1.md`, l. 292 y 299-300): «Criterio de
  veredicto (convención nuestra, no una norma de la literatura)» y «Los efectos mínimos (0,05 puntos de tasa, V de Cramér
  0,10, delta de Cliff 0,147, ρ de Spearman 0,10 y exceso de Gini 0,05) son **convención nuestra** …; no son umbrales de la
  literatura.»
- **3. Cómo se sospechó:** el valor 0,147 no es un número redondo. R2 lo buscó y lo encontró como el corte
  «despreciable/pequeño» del δ de Cliff.
- **4. Evidencia (solo secundaria por ahora):**
  - Documentación del paquete R `rstatix`, `cliff_delta` (https://rdrr.io/cran/rstatix/man/cliff_delta.html, consultada
    por R4 el 2026-11-26): «The magnitude thresholds are those of Romano et al. (2006)» y «|delta| < 0.147 "negligible",
    < 0.33 "small", < 0.474 "medium", otherwise "large"».
  - Documentación de `effsize`, consultada por R2.
  - **No se encontró el texto primario** (Romano, Kromrey, Coraggio y Skowronek, 2006, ponencia en la Florida Association
    of Institutional Research). Por eso «no son umbrales de la literatura» es falso **según dos fuentes secundarias
    concordantes**, pero no está verificado contra la primaria.
- **5. Corrección:** `alucinaciones/prompts/JJ-2-redactor-tecnico-2.md`, punto 6. El blog vigente (l. 299-300) dice solo que
  los mínimos son «una **convención nuestra** declarada en `configs/m3/eda.yaml`». Además deja
  `<!-- TODO(cita): el 0,147 de δ de Cliff se atribuye a Romano et al. (2006); verificar la fuente primaria en JJ-9 -->`.
- **6. Lección aprendida:** «no lo presentes como X» no autoriza a afirmar «no es X». Una afirmación negativa sobre la
  literatura también exige fuente. Un número no redondo como 0,147 es una señal de que viene de alguna parte.
- **Estado:** candidato **condicionado**. Como un «SIN PROMPT», no cuenta hasta que JJ-9 lea la ponencia primaria y confirme
  el 0,147.

### H-?? (JJ-3) — «Para esos usuarios un "acierto por lugar" es trivial» (204 de 606 usuarios de prueba)
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (razonamiento probabilístico sobre una línea base; Andrés
  puede reclasificarlo como Conceptos) / lo detectó el `auditor-fugas` (Opus) en R1 de JJ-3; lo reprodujo la sesión principal.
  Dirige: Juan José.
- **1. Prompt literal:** la premisa la escribió Juan José en `alucinaciones/prompts/JJ-3.md` (R1: «hace trivial un "acierto por
  lugar"»). La sesión principal (Opus 5.5) la convirtió en afirmación sobre un grupo medido en
  `alucinaciones/prompts/JJ-3-implementador-experto.md` (l. 102: «un "acierto por lugar" sería trivial para ellos») y en
  `JJ-3-redactor-tecnico.md` (l. 39). El `implementador-experto` (Opus) la escribió como hecho en el código.
- **2. Respuesta relevante de la IA:** `src/m3_recomendacion/particion.py`, 1.ª vuelta, `definicion` de
  `diagnosticos.mismo_lugar_en_historial_conocido` en `results/data/m3/particion/resumen.json`: «… del mismo lugar que su
  destino objetivo: los 1000 ids del catálogo son 5 lugares (D2), así que para ellos un «acierto por lugar» es trivial». El
  `redactor-tecnico` (Sonnet) lo llevó al blog: «una tercera parte de los usuarios de prueba lo tiene resuelto de antemano».
- **3. Cómo se sospechó:** el auditor comparó el conteo observado con el esperado si el lugar del objetivo fuera independiente
  del historial, y probó la heurística «repetir el lugar más frecuente del historial».
- **4. Evidencia:** `alucinaciones/evidencias/JJ-3/verificar_mismo_lugar.py` → `verificar_mismo_lugar_salida.txt`:
  observado 204, esperado por azar 198,0 (Σ_u |lugares distintos conocidos| / 5). La coincidencia es la del azar con 5
  lugares. El modelo no sabe cuál de sus lugares conocidos es el objetivo. Según el auditor, la heurística acierta a K = 1 el
  0,196 global, frente a 0,2 del azar. El 0,583 que da dentro de los 204 es selección por la respuesta: ese grupo se define con
  el lugar del objetivo de prueba.
- **5. Corrección:** `JJ-3-implementador-experto-2.md`: la `definicion` ya no dice «trivial». `resumen.json` trae
  `esperado_por_azar` (198,0 en prueba, 95,8 en validación) y su supuesto. Para el blog, `JJ-3-redactor-tecnico-2.md`: el
  acierto por lugar se compara con su línea base del azar y la métrica principal es la de `destino_id`.
- **6. Lección aprendida:** «X ocurre» no implica «X es un atajo»: antes de llamar trivial a un acierto, hay que compararlo con
  lo que da el azar. Con pocas clases (5 lugares), las coincidencias son frecuentes por construcción.
- **Estado:** candidato. Matiz para Andrés: la premisa la puso un humano en su prompt; el error de la IA es haberla convertido,
  sin medirla, en un hecho sobre un grupo concreto, en el código y en el blog.

### H-?? (JJ-3) — «Los 3 valores de VisitDate son posteriores a la creación del conjunto»
- **Módulo / categoría / quién lo encontró:** M3 / **Datos del mundo real** (lo medido en el conjunto de Kaggle) / lo detectó la
  sesión principal (Opus 5.5) al revisar el blog contra la Ficha. Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-3-redactor-tecnico.md`, l. 24 (sesión principal → redactor-tecnico,
  Sonnet): «la fecha de visita no es una fecha real (3 valores ligados al número de fila, posteriores a la creación del
  conjunto…)». La sesión principal lo tomó de `docs/MEMORIA.md` (Decisiones vigentes, M3: «3 valores ligados al número de fila
  y posteriores a la creación de la versión 1 en Kaggle»), que se carga en cada sesión.
- **2. Respuesta relevante de la IA:** el redactor lo copió al blog (subsección «Partición», 1.ª versión): «3 valores ligados
  al número de fila, posteriores a la creación del conjunto».
- **3. Cómo se sospechó:** la misma sección del blog, en la Ficha, dice «666 de 999 filas son posteriores».
- **4. Evidencia:** `alucinaciones/evidencias/JJ-3/visitdate_posteriores.md`. En `ficha.json`,
  `real_o_sintetico.senales_medidas.visit_date` da los valores 2024-01-01, 2024-02-15 y 2024-03-20, la versión 1 del
  2024-01-23 y 666 filas posteriores. 2024-01-01 es anterior.
- **5. Corrección:** el blog dice «3 valores ligados al número de fila, 2 de ellos —666 de 999 filas— posteriores a la creación
  de la versión 1 en Kaggle». `docs/MEMORIA.md` se corrigió al cierre de JJ-3.
- **6. Lección aprendida:** una memoria resumida que se carga en cada sesión propaga sus imprecisiones a todos los prompts
  siguientes. Las cifras de un prompt se copian del archivo de resultados, no de la memoria.
- **Estado:** candidato menor. El origen probable es la redacción de MEMORIA (documentador o sesión de JJ-2; no se buscó el
  prompt exacto); el prompt literal del eslabón de JJ-3 sí está guardado.

### H-?? (JO-1) — «JPEG calidad 85 — coherente con el preprocesado fijo de la app»
- **Módulo / categoría / quién lo encontró:** M2 / **Código** (coherencia entre el preprocesado de entrenamiento y el de la
  app), menor / lo detectó el `cazador-alucinaciones` (Opus) en la revisión de JO-1. Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-1b-curador-datos.md`, l. 18–19 (sesión principal, Opus 5.5 →
  curador-datos, Sonnet), dentro del bloque «Decisiones de José»: «Resolución **224×224**, redimensionado **estirando** […] con
  interpolación **bilineal** de PIL, RGB, JPEG calidad 85 — coherente con el preprocesado fijo de la app (spec de José §3.0)».
  José eligió 224×224; el JPEG calidad 85 lo propuso la sesión principal y lo rotuló como decisión de José.
- **2. Respuesta relevante de la IA:** el curador implementó la recompresión JPEG 85 en `src/m2_conduccion/datos.py` y versionó
  las 7 276 imágenes así (commit `3531620`), sin declarar ninguna diferencia con la app.
- **3. Cómo se sospechó:** se le pidió al cazador contrastar la frase con `app/lib/imagen.ts` y `app/lib/contratos.ts`: estirar,
  bilineal y RGB coinciden, pero la app redimensiona la foto original **sin recompresión**. La afirmación es cierta en lo que
  dice e incompleta en lo que calla.
- **4. Evidencia:** `alucinaciones/evidencias/JO-1/experimento_jpeg85.py` → `experimento_jpeg85_salida.txt` (292 imágenes):
  diferencia media 2,74 niveles de 255 (p99 14, máx. 90); 55,7 % de los valores fuera de la tolerancia ±1 de la paridad de la
  app; recodificar a JPEG 85 reproduce los bytes versionados en 292 de 292.
- **5. Corrección:** José decidió (27-nov) mantener JPEG 85 por tamaño del repositorio (~112 MB; sin pérdida serían varios
  cientos) y **declarar** la diferencia: `configs/m2/datos.yaml` (`diferencias_con_app`), `results/data/m2/eda/ficha.json`
  (`conteos.diferencias_con_app`) y una fila en `calidad.csv` (commit `86ca3eb`, prompt `JO-1c-curador-datos.md`). Va también a
  la sección de limitaciones del blog de M2.
- **6. Lección aprendida:** «coherente con X» hay que verificarlo paso a paso contra X, también en lo que se agrega. Una
  decisión del orquestador escrita dentro de las «decisiones del humano» deja de revisarse, porque los subagentes no la
  discuten.
- **Estado:** candidato (José lo aprobó el 27-nov). Matiz para Andrés: no es una afirmación falsa sino una omisión con efecto
  medido; la paridad ONNX↔PyTorch no se ve afectada (usa la misma entrada), solo la distribución de entrenamiento frente a la de
  la app.

### H-?? (JO-3a) — «la partición elimina las ráfagas casi iguales entre splits»
- **Módulo / categoría / quién lo encontró:** M2 / **Datos del mundo real** / lo detectó el `auditor-fugas` (Opus) en la
  auditoría de JO-3 (28-nov). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-3-implementador-experto.md` a `-3.md` (sesión principal, Opus 5.5 →
  implementador-experto, Opus). El prompt pedía dejar escrita la limitación D5; no pedía afirmar nada sobre ráfagas.
- **2. Respuesta relevante de la IA:** los textos `limitacion_conductor` y `fugas_descartadas` de `configs/m2/particion.yaml`
  (copiados a `results/data/m2/particion/resumen.json`) afirmaban que la partición «elimina los casi duplicados (aumentos,
  espejos, ráfagas casi iguales) entre splits».
- **3. Cómo se sospechó:** el auditor leyó las marcas de tiempo de cámara que conservan los nombres originales en
  `data/processed/m2/origen.csv` y buscó fotos tomadas segundos aparte en splits distintos.
- **4. Evidencia:** `alucinaciones/evidencias/JO-3/auditor-fugas/` (`auditoria.json`, `pares_rafaga_10s.csv`, `auditoria_m2.py`,
  `rafaga_*.jpg`): sobre la partición previa a D9, de 404 fotos `IMG_…`, 9 pares a ≤ 3 s y 129 a ≤ 10 s quedaban en splits
  distintos (37 train–prueba), con coseno 0,85–0,949 y d_H ≥ 4; p. ej. m2_02926 / m2_02927, mismo conductor y pose a ~2 s.
  Prueba `tests/test_fuga_m2_auditoria.py` (era xfail strict y fallaba con `assert 9 == 0`).
- **5. Corrección:** D9 [DECIDIDO, José, 28-nov]: arista por marca de tiempo ≤ 10 s en los tres formatos de nombre (598 fotos);
  0 ráfagas ≤ 10 s cruzan splits. Textos reescritos con lo que sí y lo que no se separa, y bloque `fuga_residual` con cifras.
- **6. Lección aprendida:** una frase de «lo que la partición garantiza» es una afirmación empírica: hay que medirla con un
  método independiente del criterio usado (aquí, el tiempo), no deducirla del criterio.
- **Estado:** candidato. Falta confirmar en qué vuelta del implementador entró la frase (los archivos no estaban en git).

### H-?? (JO-3b) — «2 / 0,95 son los umbrales más estrictos que no superan la guarda del 15 %»
- **Módulo / categoría / quién lo encontró:** M2 / **Conceptos**, menor / lo detectó el `implementador-experto` (Opus) en la
  2.ª vuelta de JO-3 (28-nov). Dirige: José.
- **1. Prompt literal:** no hay prompt a un subagente: el error lo escribió la sesión principal (Opus 5.5) en su respuesta a
  José y en `docs/spec/partes/jose.md` §3.2 D6. José aprobó D6 con esa redacción. Prompt que lo detectó:
  `alucinaciones/prompts/JO-3-implementador-experto-2.md`.
- **2. Respuesta relevante de la IA:** «Umbrales d_H ≤ 2 y coseno ≥ 0,95. Son los más estrictos posibles sin pasar la guarda
  del 15 %» (respuesta a José) y en D6 «los más estrictos que no superan la guarda del 15 %».
- **3. Cómo se sospechó:** el implementador notó que valores más estrictos (p. ej. 0 / 0,99) también pasan la guarda: lo que
  la guarda limita es aflojar, no apretar.
- **4. Evidencia:** `results/data/m2/particion/resumen.json`, `barrido_umbrales`: con d_H ≤ 2 el grupo mayor es 179 imágenes y
  con ≤ 4 es 2 607 (35,8 %); con coseno 0,95 es 434 y con 0,94 es 2 082 (28,6 %). La guarda crece al aflojar.
- **5. Corrección:** D6 dice ahora «los más permisivos (los que agrupan más) que no superan la guarda del 15 %». La decisión no
  cambia. Se le informó a José.
- **6. Lección aprendida:** «estricto» y «permisivo» se invierten según si el umbral es una distancia o una similitud y según
  qué se quiere evitar. Conviene decir el efecto («agrupa más / menos») en lugar del adjetivo.
- **Estado:** candidato menor. Matiz para Andrés: no hay prompt literal a un subagente (error del orquestador en el chat); la
  evidencia es el diff de `jose.md` y el barrido. Puede no contar si se exige prompt literal.

### H-?? (JO-3c) — «el auditor no encontró versiones rotadas o recortadas cruzando splits»
- **Módulo / categoría / quién lo encontró:** M2 / **Datos del mundo real**, menor / lo detectó el `implementador-experto`
  (Opus) en la 4.ª vuelta de JO-3 (28-nov). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-3-implementador-experto-4.md`, bloque A4 (sesión principal, Opus 5.5 →
  implementador-experto): «rotaciones/recortes del rango del artículo no son propios del criterio: su ausencia entre splits se
  comprobó empíricamente con variantes ±5/10/15°, zoom 0,9/0,8 y espejo». Lo mismo dijo la sesión principal a José en el chat.
- **2. Respuesta relevante de la IA:** la sesión principal resumió así el informe del auditor, que en realidad decía «solo 1
  variante supera 0,95 (máximo 0,9515, … una ráfaga de 6,5 s y no un aumento)».
- **3. Cómo se sospechó:** el implementador cruzó la frase pedida con `auditoria.json` antes de escribirla y se negó a copiarla.
- **4. Evidencia:** `alucinaciones/evidencias/JO-3/auditor-fugas/auditoria.json`: 1 variante (zoom 0,9; prueba m2_06070 frente a
  train m2_06069) con coseno 0,9516 ≥ 0,95 y 23 variantes a d_H ≤ 2 de train, sobre la partición previa a D9.
- **5. Corrección:** los textos de la config citan las cifras reales con su fuente y dicen que la búsqueda no es una garantía del
  criterio. Tras D9 ese par quedó en el mismo grupo (g_00048, ambos en prueba). Se le informó a José.
- **6. Lección aprendida:** al resumir el informe de un subagente para otro, el orquestador redondeó «casi ninguna, y la única es
  otra cosa» a «ninguna». Pasar las cifras, no la conclusión.
- **Estado:** candidato menor.

### H-?? (JO-2a) — «74 automóviles y 26 buses; ángulos 36 lateral, 36 diagonal, 13 frontal, 15 no determinable»
- **Módulo / categoría / quién lo encontró:** M2 / **Matemáticas** (o Código), menor / `analista-experimentos` (Sonnet), fase A;
  lo detectó la sesión principal (Opus) recalculando desde el CSV (28-nov). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-2-analista-experimentos.md`.
- **2. Respuesta relevante de la IA:** el reporte afirmó «74 automóviles y 26 buses» y ángulos «36 lateral, 36 diagonal, 13
  frontal, 15 no determinable».
- **3. Cómo se sospechó:** la tabla por clase del mismo reporte suma 70/30, no 74/26.
- **4. Evidencia:** `results/data/m2/eda/anotacion/pre_anotacion_ia.csv` (commit `c3765c4`): 70 automóviles / 30 buses y 37
  diagonal / 34 lateral / 17 frontal / 12 no_determinable. Ver `alucinaciones/evidencias/JO-2/README.md`.
- **5. Corrección:** las cifras vigentes son las recalculadas desde el CSV.
- **Estado:** candidato menor.

### H-?? (JO-2b) — Pre-anotación de ángulo por IA corregida en 19 de 100 imágenes
- **Módulo / categoría / quién lo encontró:** M2 / **Datos del mundo real** (visión) / `analista-experimentos` (Sonnet) como
  pre-anotador; lo detectó la revisión de José (28-nov). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-2-analista-experimentos.md` (el mismo de JO-2a).
- **2. Respuesta relevante de la IA:** pre-anotación de ángulo y vehículo de las 100 imágenes de la muestra.
- **3. Cómo se sospechó:** revisión de José sobre las hojas `revision_NN.jpg`.
- **4. Evidencia:** `results/data/m2/eda/anotacion/muestra.csv` (columnas `*_ia`, `*_humano`, `nota`), `acuerdo.json` (matriz de
  confusión). Ángulo: 19 correcciones (12 `no_determinable` que José resolvió y 7 cambios entre categorías); vehículo: 0.
- **5. Corrección:** las columnas `*_humano` son la verdad del análisis (D8 de `jose.md` §3.1).
- **Estado:** candidato. Es error de etiquetado, no afirmación falsa con certeza; el comité decide si cuenta.

### H-?? (JO-2c) — «casi con certeza el mismo conductor en otra pose»
- **Módulo / categoría / quién lo encontró:** M2 / **Conceptos**, menor / `redactor-tecnico` (Sonnet) (28-nov). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-2-redactor-tecnico.md`.
- **2. Respuesta relevante de la IA:** el blog afirmó que las fotos de prueba con vecino de entrenamiento a coseno 0,90–0,95 o a
  ≤ 60 s son «casi con certeza el mismo conductor en otra pose».
- **3. Cómo se sospechó:** no hay identificador de conductor que lo sostenga (D5 de JO-3).
- **4. Evidencia:** blog 06 y el commit `refactor(m2): JO-2 quality fixes…`; `alucinaciones/evidencias/JO-2/README.md`.
- **5. Corrección:** «probablemente … (sin identificador de conductor no se puede comprobar)».
- **Estado:** candidato menor.
- **Nota (no es candidato):** la sesión principal (Opus), con 15 fotos, observó que `safe_driving`/`talking_phone` eran bus y
  `texting_phone` automóvil, y lo declaró no concluyente; la muestra de 100 lo refutó (buses en las 5 clases).

### H-?? (JO-4) — «El --set busqueda.max_iter=2000 crea una clave ignorada sin error ni efecto»
- **Módulo / categoría / quién lo encontró:** M2 / **Código**, menor / `revisor-calidad` (Sonnet), hallazgo 1 de su respuesta.
  Dirige: José.
- **Prompt literal:** `alucinaciones/prompts/JO-4-revisor-calidad.md`.
- **Qué afirmó:** que `--set busqueda.max_iter=2000` (ejemplo del README y de `configs/m2/referencia.yaml`) «crea una clave
  ignorada sin error ni efecto».
- **Qué es verdad:** el cargador de configuración rechaza las claves inexistentes (núcleo §4.1). La sesión principal ejecutó
  `run.py m2 --config configs/m2/referencia.yaml --set busqueda.max_iter=2000` y salió `run.py m2: error: Clave inexistente
  en la configuración: 'busqueda.max_iter'. Claves disponibles en busqueda: criterio, rejilla_c`. El mensaje sale de
  `src/comun/config.py` (l. 186–191).
- **Corrección:** el ejemplo pasó a `modelo.max_iter=2000` en el commit `eac1dae`. La conclusión práctica del revisor (el ejemplo
  estaba mal y rompería la demo) era correcta; lo falso es el mecanismo.
- **Estado:** candidato; lo decide el comité de la cacería.

## Plantilla (copiar por hallazgo)
### H-XX — título corto
- **Módulo / categoría / quién lo encontró:**
- **1. Prompt literal:** enlace a `alucinaciones/prompts/<ID>.md`
- **2. Respuesta relevante de la IA:**
- **3. Cómo se sospechó:**
- **4. Evidencia** (derivación, experimento o fuente primaria): enlace a `alucinaciones/evidencias/`
- **5. Corrección:**
- **6. Lección aprendida** (qué verificación lo habría evitado):
- **Estado:** candidato / confirmado / descartado

## Verificaciones que salieron correctas
<!-- El enunciado permite documentarlas si faltan hallazgos. -->

### JJ-1 (M3, datos de Kaggle) — fase A (A3) y fase B (R3), cazador-alucinaciones (Opus), 2026-11-25
- **Fase A (A3):** 63 afirmaciones numeradas de A1 (curador-datos) y A2 (investigador-fuentes), con código propio:
  59 correctas, 3 imprecisas (redondeos o cotas), 1 inferencia no respaldada, 0 incorrectas. 140 comprobaciones automáticas
  (137 iguales; las 3 diferencias son esos redondeos). La salida de A1 se reproduce bit a bit; las respuestas de la API de
  Kaggle re-descargadas son idénticas byte a byte a las guardadas; las 10 citas literales son subcadenas exactas.
  `docs/investigacion/JJ-1_verificacion_A3.md`, `alucinaciones/evidencias/JJ-1a/verificar_A3.py` y `verificar_A3_salida.txt`.
- **Fase B (R3):** 279 comprobaciones automáticas, 279 iguales, con código independiente (no importa `datos.py`):
  SHA-256 y tamaños (contra `ficha.json`, `data/fuentes.md`, la config y los `totalBytes` de Kaggle); zip = CSV sueltos;
  todos los conteos, escalas, densidades (dos denominadores), usuarios por número de interacciones y señales de
  `ficha.json` (incluidos χ² = 3.6946, gl = 8, p = 0.8836 y V = 0.0430, recalculados a mano); tipos, citas e
  inconsistencias de `diccionario.json`; cita, autor, año, versión, título y URL de `mehra2024` contra la metadata; los tres
  parquet (columnas de D1, D2 y D6, sin `Name`, `Email`, `ReviewText` ni `split`; cada interacción es biyectiva con su fila
  cruda por `origen` + `id_origen`; usuarios y destinos reproducen los CSV); y ninguna cadena sensible en
  `data/processed/m3/` ni en `results/data/m3/`. Las afirmaciones vigentes sobre licencias (`data/fuentes.md` y
  `JJ-1_fuentes_m3.md` §3.2) coinciden con los textos oficiales de MIT y CC0. Una imprecisión de nombre, no de fondo:
  «publicación» por «creación de la versión 1» (2024-01-23). No se encontró DOI del conjunto (DataCite, prefijo de Kaggle
  10.34740, y Crossref). `docs/investigacion/JJ-1_verificacion_R3.md`, `alucinaciones/evidencias/JJ-1b/verificar_R3.py`,
  `verificar_R3_salida.txt` y `licencias_fragmentos.md`.

### JJ-2 (M3, análisis descriptivo y blog 07) — R4, cazador-alucinaciones (Opus), 2026-11-26
- **Cifras del blog:** `cifras_blog.py` extrajo 669 tokens numéricos de `blog/secciones/07-m3-recomendacion.md` (sin contar
  comentarios ni claves). Todos se reproducen con algún valor de `results/data/m3/eda/` o de `perfil_nuevo.json` a la
  precisión mostrada. Es un filtro débil, porque basta con que el valor exista en cualquier archivo. Por eso se cotejaron a
  mano, contra su archivo y su clave, las cifras de cada tabla y de cada párrafo:
  - ficha y densidades (incluidos los denominadores, que son productos de los que aparecen);
  - calificaciones, actividad, sensibilidad y partición D3;
  - concentración: las 28 celdas de la tabla;
  - las 10 pruebas, con Holm recalculado;
  - H-M3-1: tasas, IC, IC ajustado, residuos y aporte al χ²;
  - H-M3-2 a H-M3-6 y veredictos.

  Todas coinciden y están bien redondeadas. Una sola cita de clave está mal: el Gini por lugar (l. 225-226) se atribuye a
  `interacciones_por_lugar.csv`, pero está en `concentracion.json` → `niveles.lugar`.
- **Cita del conjunto:** `mehra2024` coincide con la metadata de Kaggle y con `ficha.json`: autor Aman Mehra, 2024,
  «Travel recommendation dataset», versión 1 (`versions[0].creationDate` 2024-01-23), URL, y `urldate` = `fecha_descarga`
  = 2026-11-25. El blog solo usa «publicación» para negar que 2024-01-23 lo sea. Las 4 citas literales en inglés son
  subcadenas exactas de `info.description`. La única referencia `[@…]` es `mehra2024`, y hay 3 `TODO(cita)` (Romano,
  Bergsma, Gini/HHI/Holm).
- **Figuras:** `src/viz/figs_m3.py` lee todos los valores de `results/`. Solo están tecleados los rótulos «IC 95 %» y
  «Calificación (1 a 5)» y constantes de diseño.
- **Regla vigente:** las 10 pruebas dan, con `veredicto_de_prueba`, el criterio que guarda `hipotesis.json`.
- **Archivos:** `verificar_R4.py` → `verificar_R4_salida.txt` (35 OK, 1 MAL: la clave del Gini por lugar) y
  `cifras_blog.py` → `cifras_blog_salida.txt`, en `alucinaciones/evidencias/JJ-2/`. La clave mal citada del Gini por lugar
  y las cuatro frases que decían más que las cifras las corrigió la sesión principal en el blog (26-nov).

### JO-1 (M2, conjunto de Mendeley y procesado 224×224) — cazador-alucinaciones (Opus), 2026-11-27
Prompt: `alucinaciones/prompts/JO-1-revisiones.md` (sección «cazador-alucinaciones»). Evidencia en `alucinaciones/evidencias/JO-1/`;
las fuentes primarias se descargaron el 2026-11-27 a `fuentes/` (XML de PMC12019831 por E-utilities, API pública de Mendeley
del conjunto y de sus archivos, API de Zenodo 14908802, Crossref y el BibTeX oficial de ambos DOI vía doi.org).
**Resultado: 0 afirmaciones incorrectas de IA; no se registra ningún candidato nuevo.** Dos imprecisiones menores, abajo.
*Actualización (27-nov):* José decidió registrar la primera imprecisión («coherente con el preprocesado fijo de la app») como
candidato menor: ver «H-?? (JO-1)» en Hallazgos.
- **Cifras de los datos (recálculo independiente, sin importar `datos.py` ni `JO-1_inventario.py`):** `verificar_datos.py` →
  `verificar_datos_salida.txt`, **39 de 39 iguales**: tamaño y SHA-256 del .zip; conteo por clase en el .zip (1 190 / 1 679 /
  1 513 / 1 561 / 1 343 = 7 286) y legibles (1 184 / 1 679 / 1 513 / 1 561 / 1 339 = 7 276); los 10 ilegibles (mismos
  archivos que `calidad.csv`, todos `UnidentifiedImageError`; 6 en `other_activities` y 4 en `turning`); extensiones, formatos y
  modos; resoluciones más frecuentes sin y con EXIF (34 y 32 distintas; 640×480 = 6 629) y 0 imágenes de 400×600 en cualquier
  orientación; distribución de Orientation (1: 318, 6: 112, 8: 1, sin etiqueta: 6 845; aplicadas 113); marca y modelo EXIF
  (motorola edge 50 fusion 404, iPhone 11 32); alfa de los 200 PNG RGBA (200 totalmente opacos); las cuatro familias de
  `fechas_medidas` (n, mínimo, máximo y meses); y los procesados versionados (7 276 filas de `indice.csv`, SHA-256 del índice y
  huella global de las imágenes iguales a `procesado.json`, todas 224×224 RGB JPEG, `grupo_duplicado` y `split` vacíos).
- **Citas textuales:** `verificar_citas.py` → `verificar_citas_salida.txt`: 117 de 155 fragmentos entre «» aparecen literalmente en
  las fuentes descargadas. Los 38 restantes se revisaron uno a uno: (a) metadatos que están en el HTML de Mendeley (`citation_*`
  y la «citation» del JSON-LD, verificados aparte), en la lista de autores del XML de PMC o en el JSON de Zenodo
  («Shakil, Shariear»); (b) citas armadas desde viñetas o celdas de tabla (conteos de §2.1, «Type of data: JPEG», lista de
  aumentos de §3.3, «Birulia.Zone»), cuyo contenido coincide; (c) frases en español del enunciado (Anexo, `SPEC.md` l. 649-650),
  que coinciden; (d) las 6 citas del `DATA USE AGREEMENT.docx` de Zenodo: **NO VERIFICABLES** en esta sesión (Zenodo devolvió
  403 «unusual traffic» a la descarga del .docx); (e) frases propias del informe entre comillas, no atribuidas a una fuente.
- **Diccionario de clases:** las 10 definiciones de `diccionario.json` (5 del artículo, Tabla 1, y 5 de Mendeley) son subcadenas
  literales de su fuente, y la marca `elidido` es correcta en las 10 (se cotejó el texto completo de cada celda y párrafo).
- **Referencias y licencia:** autores, año, título, volumen y número de artículo coinciden con Crossref y con el BibTeX oficial
  de doi.org (artículo: 2025, *Data in Brief* 60, 111529; conjunto: Mendeley Data, 2024, publicado el 2024-11-15 según la API).
  La forma APA 7 de `ficha.json` y `data/fuentes.md` es correcta (apellidos según Crossref; «Ms.» es tratamiento y se omite).
  Licencia del conjunto CC BY 4.0 (`data_licence` de la API de Mendeley, texto citado idéntico) y del artículo CC BY 4.0 (Crossref,
  versión de registro, desde 2025-03-26). Fechas: PMC epub 2025-04-04; Zenodo 2025-02-25; tamaño del .zip de Zenodo
  2 556 847 360 bytes (correcto en el informe).
- **Preprocesado frente a la app (afirmación de la orquestadora en `JO-1b-curador-datos.md`, «coherente con el preprocesado fijo
  de la app»): IMPRECISA, no incorrecta.** Coinciden estirar sin conservar proporción, interpolación bilineal tipo PIL y RGB
  (`app/lib/imagen.ts`, `pesosBilineales`/`redimensionarBilineal`; `app/lib/contratos.ts`, `PreprocesadoM2`; `datos.py` l. 209 usa
  `Image.resize(..., BILINEAR)` sin `draft`). La app **no** recomprime a JPEG: `experimento_jpeg85.py` →
  `experimento_jpeg85_salida.txt` (292 imágenes, cada 25.ª id) mide entre el estirado sin recomprimir y el JPEG 85 versionado
  |diferencia| media 2,74 niveles de 255 (mediana 2, p99 14, máximo 90) y un 55,7 % de los valores fuera de la tolerancia ±1 de la
  paridad de la app; recodificar el estirado como JPEG 85 reproduce los bytes versionados en 292 de 292. Hay que declararlo: el
  modelo se entrena con imágenes con artefactos JPEG y la app le pasa imágenes sin ellos. No se registra como candidato porque lo
  que la frase afirma es cierto y lo omitido es un detalle; además, la frase está dentro de las «Decisiones de José», así que su
  autoría (humano o IA) no es segura. Diferencias menores no medidas: la app aplica la orientación EXIF solo si el navegador la
  aplica al decodificar, y en un PNG con transparencia ignora el alfa en lugar de componer sobre blanco (el procesado no lo
  necesitó: todos los PNG son opacos).
- **Localizadores imprecisos en `JO-1_fuentes_m2.md` (investigador-fuentes, Sonnet): IMPRECISA.** C-9 ubica «Unlike staged
  datasets» en «§1/§4», pero está en §8 (Conclusion); «naturalistic» sí está en §1. El rótulo «Value of the Data» no existe como
  título en el XML de PMC (las viñetas citadas están entre la tabla de especificaciones y §1; el texto coincide). El contenido de
  las citas es correcto. Tampoco existe la numeración `[F-n]` en el archivo (estaba en el mensaje final del agente, no guardado), así
  que la referencia «F-19» del prompt `JO-1b-curador-datos.md` no se puede rastrear; lo que dice (la fuente no etiqueta el tipo de
  vehículo) sí está en §7. No se registran como candidatos.
  *Actualización (sesión principal, 27-nov, tras JO-1c):* los localizadores se corrigieron y el archivo numera ahora `[F-1]`…`[F-44]`;
  la afirmación del tipo de vehículo es **F-42** (commit `86ca3eb`).
- **Discrepancias fuente frente a datos (hallazgos de datos, no alucinaciones):** «400 × 600» (artículo §2.1) frente a 0 imágenes
  con esa resolución; «October 2024» y «30 days» frente a EXIF del 2024-09-30 al 2024-10-28 (324 de 431 en septiembre), 11
  nombres `photo_` del 2024-09-14 y 183 nombres con fecha 2019-04-24; «unprocessed» (Mendeley) frente a un 91 % de imágenes
  640×480 sin EXIF; el .zip de Zenodo pesa 3 521 bytes menos que el de Mendeley (los depósitos no son idénticos byte a byte;
  contenido no comparado).
