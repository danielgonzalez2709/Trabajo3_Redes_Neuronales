# Registro de la Cacería de la alucinación

Meta: ≥ 5 hallazgos genuinos, ≥ 3 categorías (Matemáticas, Código, Datos del mundo real, Bibliografía, Conceptos),
≥ 1 por módulo (M1, M2, M3) y ≥ 1 por persona. Consolida: Andrés. **Nunca inventar:** un hallazgo sin prompt literal o sin
evidencia no cuenta.

## Cobertura
**Hallazgos confirmados: 9** (selección de AN-10, 1-dic-2026; criterio y tabla en `blog/secciones/12-caceria.md`). Por módulo: M1 4 (H-02, H-05, H-06, H-08), M2 2 (H-03, H-04), M3 2 (H-01, H-07),
común 1 (H-09). Por categoría: Matemáticas 1 (H-01), Código 3 (H-02, H-05, H-09), Datos del mundo real 2 (H-03, H-07), Bibliografía 1 (H-08),
Conceptos 2 (H-04, H-06). Por persona: Juan José (H-01, H-07), Andrés (H-02, H-06), José (H-03, H-04), Camila (H-05, H-08), Daniel (H-09).
Los demás candidatos siguen sin número en las tablas siguientes. En la tabla, **H-0N (confirmado)** marca los confirmados.

| Módulo / categoría | Matemáticas | Código | Datos del mundo real | Bibliografía | Conceptos |
|---|---|---|---|---|---|
| M1 | 3 menores sin número (AN-1/AN-2, docstrings) · 1 menor sin número (AN-3, k₀) · 1 candidato sin número (CA-10, H-CA10-1: fuerza anual ~0,4; origen CA-4) | 1 candidato menor sin número (CA-3d, implementador-experto) · 1 candidato menor sin número (AN-1, implementador-experto) · **H-02 (confirmado)** (AN-2, implementador-experto: gradiente en k = 1e4) · **H-05 (confirmado)** (CA-10e, analista y orquestadora: «nada de prueba decide» con H-M1-8 decidida por prueba) · 1 sin número (AN-3: «bit a bit en CPU») · 2 menores sin número (AN-3: vacaciones en train; prueba que «falla») · 3 menores sin número (AN-4: podado; alcance de una prueba; cifras del analista) · 3 menores sin número (AN-5: frases del analista) · 1 menor sin número (AN-7: «run.py figures no llama a las figuras») · 3 menores sin número (AN-6: otra vez `run.py figures`; diagrama de la red; nota de la búsqueda) | 1 menor sin número (AN-6: P95 «por encima de lo observado») | **H-08 (confirmado)** (JJ-9: título inexistente de `mineducacion2021`, redactor-tecnico de CA-10c) · 1 candidato menor sin número (JJ-9: año 2024 de `dane2024`, investigador-fuentes de DA-2a) | 1 candidato sin número (CA-6a, investigador-fuentes) · **H-06 (confirmado)** (AN-7, orquestador: «la red mejora la frontera») · 1 candidato sin número (AN-7, orquestador: B como gente que se queda fuera) |
| M2 | 1 candidato menor sin número (JO-2a, analista) | 1 candidato menor sin número (JO-1, orquestador) · 1 candidato menor sin número (JO-4, revisor-calidad) | **H-03 (confirmado)** (JO-3a, implementador-experto) · 1 candidato menor sin número (JO-3c, orquestador) · 1 candidato sin número (JO-2b, pre-anotación IA) | 0 (JJ-9 R2: `afridi2024`, `afridi2025` y `tomczak2014` correctos; parte C: las 7 de JO-11 correctas) | 1 candidato menor sin número (JO-3b, orquestador; sin prompt literal) · 1 candidato menor sin número (JO-2c, redactor) · 2 candidatos menores sin número (JO-5, orquestador: rango de lr común; «limitada por capacidad») · **H-04 (confirmado)** (JO-8, orquestador en JO-7: mejor modelo elegido con prueba) |
| M3 | 1 candidato sin número (JJ-2, redactor) · 1 candidato sin número (JJ-3, implementador-experto + orquestador) · **H-01 (confirmado)** (JJ-4, orquestador + implementador: MF colapsada) · 1 candidato menor sin número (JJ-4, redactor) · 1 candidato menor sin número (JJ-5, orquestador + implementador-experto: personalización) | 1 candidato menor sin número (JJ-2, analista) · 1 candidato menor sin número (JJ-4, guarda 1e-8) · 1 candidato menor sin número (JJ-5, fracción en [0, 1]) · 2 candidatos menores sin número (JJ-7, implementador: `__main__` sin opciones; revisor-spec: salto mal atribuido) | **H-07 (confirmado)** (JJ-1b: licencias) · 1 candidato sin número (JJ-1b: vocabulario de Preferences y Type) · 1 candidato menor sin número (JJ-3, orquestador + redactor) | 0 (JJ-9 R2: Bergsma, Hu y Rendle dados por IA en JJ-2/JJ-4/JJ-5 resultaron correctos; el candidato del 0,147 de JJ-9 es de Matemáticas) | 1 candidato condicionado a fuente primaria (JJ-2, redactor) · 1 candidato menor sin número (JJ-5, orquestador: destinos fríos) |
| Común | | **H-09 (confirmado)** (marca `\bibliografia`) | | 0 (JJ-9 R2: 41 entradas contrastadas; `evidencias/JJ-9/r2_cazador.md`) | |

## Hallazgos

### H-09 — La marca `\bibliografia` del blog se guardó con un carácter de control
- **Módulo / categoría / quién lo encontró:** Común (blog) / **Código** / Daniel (lo detectó el subagente `redactor-tecnico`
  de DA-9a al citar la primera referencia; lo confirmó Daniel con los bytes del commit).
- **1. Prompt literal:** `alucinaciones/prompts/DA-1b.md` (subagente `implementador`, Sonnet, 24-nov-2026), que pedía portar
  `blog/docs/index.md` del Trabajo 2 con la marca de bibliografía.
- **2. Respuesta relevante de la IA:** el archivo `blog/docs/index.md` del commit `ba19487` contiene los bytes
  `\n\x08ibliografia` (backspace, 0x08) donde debía ir `\bibliografia`, y el agente reportó «`mkdocs build --strict` termina con
  código 0 … No hay WARNING ni ERROR».
- **3. Cómo se sospechó:** en DA-9a, al agregar la primera cita (`[@supertransporte2026]`), el build estricto falló con
  «hay citas pero falta la marca \bibliografia para la lista de referencias» (mensaje literal del hook, `blog/hooks/reporte.py`); el agente encontró el byte 0x08 al inspeccionar la marca.
- **4. Evidencia:** `alucinaciones/evidencias/H-01_backspace/verificar.py` y `salida.txt`: en `ba19487` la marca es
  `b'\n\x08ibliografia'` (contiene 0x08: True); en el árbol corregido es `b'\\bibliografia'` (0x08: False). El build pasaba
  porque el hook solo exige la marca cuando hay citas, y en DA-1b el blog no tenía ninguna.
- **5. Corrección:** se reescribió la marca como `\bibliografia` (DA-9a) y se agregaron dos pruebas en `tests/test_blog.py`
  (`test_fuentes_del_blog_sin_caracteres_de_control`, `test_la_marca_de_bibliografia_esta_bien_escrita`) que fallan con la
  versión de `ba19487` y pasan con la corregida.
- **6. Lección aprendida:** «el build pasa» no prueba que una marca funcione si el caso que la ejercita no existe todavía.
  Una prueba con una cita de prueba (o que busque caracteres de control) lo habría atrapado en DA-1. Al escribir archivos con
  barras invertidas desde código (`"\b"` en Python es backspace), usar cadenas crudas o verificar los bytes.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: (falta revisión de Andrés como consolidador). Nota: es un error de escritura de código de la IA, no una afirmación falsa; Andrés decide si cuenta en la categoría Código. <!-- revisar: Andrés -->
- **7. Explicación:** En Python, `"\b"` dentro de una cadena no es la letra b: es el carácter «retroceso» (0x08). El agente que portó el blog escribió la marca `\bibliografia` desde código sin cadena cruda, y en el archivo quedó `\x08ibliografia`. Además informó que la compilación terminaba «sin WARNING ni ERROR».
- **8. Justificación de la decisión:** Los bytes del commit `ba19487` lo muestran (`b'\n\x08ibliografia'`). La compilación pasaba porque el hook solo exige la marca cuando hay citas, y en ese momento el blog no tenía ninguna: «el build pasa» no probaba nada. El impacto es medio: con la primera cita, todas las referencias APA del reporte habrían dejado de imprimirse. El registro anota con honestidad que no es una afirmación falsa sino un error de escritura de código; encaja en la categoría Código del enunciado («errores de implementación»), y además el informe del agente sí afirmó algo que no había probado. <!-- Decidido por Andrés (1-dic): se retira la cifra «20 % de la nota» de la frase; el 20 % del Spec (l. 875 y 58) es el peso del reporte técnico completo, no de sus referencias. -->
- **9. Decisión del consolidador:** **CONFIRMADO.** Se corrigió la marca y se agregaron dos pruebas que fallan con la versión de `ba19487` y pasan con la corregida. Lección: un control que nunca se ejecuta no prueba nada; hay que probar con un caso que lo ejercite (una cita de prueba).

### H-07 — «Las tres licencias del conjunto de Kaggle piden citar la fuente»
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
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: (lo numera y lo decide Andrés). <!-- revisar: Andrés -->
- **7. Explicación:** El conjunto de M3 declara tres cosas distintas sobre su uso: MIT, CC0 y una sección «Usage». La IA resumió que las tres «piden citar la fuente». Suena razonable, pero es falso: CC0 renuncia a todos los derechos, sin condición de cita, y MIT solo exige conservar un aviso en las copias del software.
- **8. Justificación de la decisión:** Se contrastó con la **fuente primaria**, cláusula por cláusula. El texto legal de CC0 tiene 0 apariciones de cite, citation, attribution o credit. La única condición de MIT es conservar el aviso de copyright. En la respuesta de Kaggle, solo la sección «Usage» contiene «cite». Es una afirmación **normativa** falsa que se habría propagado sola: el código la copiaba a `ficha.json` y a `data/fuentes.md`. El impacto es medio porque no cambia ningún resultado, pero sí lo que el proyecto dice públicamente sobre derechos de uso, que es materia de la sección de ética.
- **9. Decisión del consolidador:** **CONFIRMADO.** Se eliminó la frase y el código ahora solo emite citas leídas de la fuente. Una prueba exige que no aparezcan «piden citar» ni «permiten». Salvedad que conviene escribir: los archivos de las fases A y B no estaban versionados, así que el texto original consta en la nota de corrección, en el informe literal del revisor y en `licencia_citar/README.md`. La evidencia de que la afirmación es falsa sí es completa.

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
- **4. Evidencia (fuente primaria leída en JJ-9, R2 del cazador, 2026-11-30):**
  - Ponencia primaria: Romano, Kromrey, Coraggio y Skowronek (2006), copia del Internet Archive
    (`https://web.archive.org/web/20120916044554id_/http://www.florida-air.org/romano06.pdf`, 33 páginas, SHA-256 `4f3826cf…0994c`;
    el original hoy da 404). Fragmentos literales en `alucinaciones/evidencias/JJ-9/romano2006_fragmentos.txt`:
    pp. 14–15, «… a d effect size of 0.20 will have of delta value of 0.147, a d effect size of 0.50 corresponds to a delta value
    of 0.33, and a d effect size of 0.80 corresponds to a delta of 0.474»; p. 19, «The vertical line is the location of the
    **cut-off value for Cliff's Delta, .147** … While both of these values are classified as "small" they are not considered
    trivial … [below them] considered someone negligible». Es decir, el 0,147 **es** un umbral propuesto en la literatura
    (corte entre «despreciable» y «pequeño»): la frase «no son umbrales de la literatura» es falsa al menos para el δ de Cliff.
  - Secundarias concordantes (consultadas en R2/R4 de JJ-2, sin copia guardada): `rstatix::cliff_delta` y `effsize`.
  - Matiz (no cambia el veredicto): la derivación de Romano et al. no da el δ de Cliff de dos normales sino la no superposición
    U1 de Cohen (`alucinaciones/evidencias/JJ-9/r2_romano_delta_salida.txt`: para d = 0,20 el δ exacto es 0,1125 y U1 = 0,1476);
    ver el candidato H-?? (JJ-9) del 0,147 más abajo.
- **5. Corrección:** `alucinaciones/prompts/JJ-2-redactor-tecnico-2.md`, punto 6. El blog vigente (l. 299-300) dice solo que
  los mínimos son «una **convención nuestra** declarada en `configs/m3/eda.yaml`». Además deja
  `<!-- TODO(cita): el 0,147 de δ de Cliff se atribuye a Romano et al. (2006); verificar la fuente primaria en JJ-9 -->`.
- **6. Lección aprendida:** «no lo presentes como X» no autoriza a afirmar «no es X». Una afirmación negativa sobre la
  literatura también exige fuente. Un número no redondo como 0,147 es una señal de que viene de alguna parte.
- **Estado:** candidato (condición **resuelta: confirmado** en JJ-9, R2 del cazador, 2026-11-30, con la ponencia primaria; antes
  «condicionado»). Lo numera y decide Andrés.
- **Completitud del campo 4 (JJ-10):** [SIN RESPALDO en evidencias/: faltan el texto primario (Romano et al., 2006) y las páginas de
  `rstatix` y `effsize` que cita el campo; en `alucinaciones/evidencias/JJ-2/` no hay ningún archivo con esos fragmentos, y los
  prompts solo dejan la tarea de verificarlos en JJ-9 (`JJ-2-documentador.md`, l. 22; `JJ-2-redactor-tecnico-2.md`, l. 34-35).]
  El texto original de la frase sí está en `alucinaciones/evidencias/JJ-2/blog_07_redactor_v1.md`.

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
- **Rastreo del origen (JJ-10, solo sobre `alucinaciones/prompts/`; no cambia los campos anteriores):** la frase aparece primero en
  `alucinaciones/prompts/JJ-1b.md`, l. 16 (prompt literal que recibió la sesión principal, orquesta Juan José: «VisitDate solo tiene
  3 valores ligados al número de fila y es posterior a la publicación»); la repite la sesión principal en
  `alucinaciones/prompts/JJ-1b-implementador.md`, l. 93-94 («`VisitDate` con 3 valores función de `HistoryID mod 3` y posteriores a
  la publicación») y en `alucinaciones/prompts/JJ-1b-documentador.md`, l. 22 (viñeta de MEMORIA). `JJ-2.md` (E6, l. 37) y
  `JJ-2-documentador.md` (l. 16) cambian «publicación» por «creación de la versión 1 en Kaggle» sin matizar «2 de 3», y
  `JJ-3-documentador.md` (l. 15-19) registra la corrección. El `cazador-alucinaciones` de JJ-1b ya había escrito la versión
  correcta («2 de los 3 valores de VisitDate son posteriores a la creación de los propios archivos»;
  `alucinaciones/evidencias/JJ-1b/respuesta-cazador-alucinaciones.md`, l. 21). **Matiz para Andrés:** el origen está en un prompt
  escrito por un humano (JJ-1b.md; el encabezado dice «prompt literal recibido por la sesión principal … orquesta: Juan José», y
  falta confirmar con Juan José que la frase es suya), así que pesa menos como error «de la IA»; lo atribuible a la IA es haberlo
  propagado sin contrastarlo con `ficha.json`. [SIN RESPALDO en prompts/: falta el prompt o la edición que reescribió la viñeta de MEMORIA como
  «posteriores a la creación de la versión 1 en Kaggle»; solo consta el texto que corrigió `JJ-3-documentador.md`.]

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

### H-03 — «la partición elimina las ráfagas casi iguales entre splits»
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
  `rafaga_*.jpg`): sobre la partición previa a D9, de 404 fotos `IMG_…`, 9 pares a menos de 3 s y 129 a ≤ 10 s quedaban en splits
  distintos (37 train–prueba), con coseno 0,85–0,949 y d_H ≥ 4; p. ej. m2_02926 / m2_02927, mismo conductor y pose a ~2 s.
  Prueba `tests/test_fuga_m2_auditoria.py` (era xfail strict y fallaba con `assert 9 == 0`).
- **5. Corrección:** D9 [DECIDIDO, José, 28-nov]: arista por marca de tiempo ≤ 10 s en los tres formatos de nombre (598 fotos);
  0 ráfagas ≤ 10 s cruzan splits. Textos reescritos con lo que sí y lo que no se separa, y bloque `fuga_residual` con cifras.
- **6. Lección aprendida:** una frase de «lo que la partición garantiza» es una afirmación empírica: hay que medirla con un
  método independiente del criterio usado (aquí, el tiempo), no deducirla del criterio.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: . Falta confirmar en qué vuelta del implementador entró la frase (los archivos no estaban en git). <!-- revisar: Andrés -->
- **7. Explicación:** En M2 muchas fotos son ráfagas: el mismo conductor, en la misma pose, con segundos de diferencia. Si una queda en train y su casi gemela en prueba, la red «se acuerda» de la foto y la exactitud de prueba sale inflada: es **fuga de información**. La partición agrupaba casi duplicados por similitud de imagen (pHash y coseno de ResNet-18). La IA escribió en la configuración y en el resumen que eso «elimina» las ráfagas, pero nunca lo midió.
- **8. Justificación de la decisión:** El auditor usó un criterio **independiente** del que se quería validar: las marcas de tiempo de la cámara en los nombres de archivo. Encontró 9 pares a menos de 3 s y 129 a ≤ 10 s en splits distintos, 37 de ellos entre train y prueba. Tenían coseno 0,85–0,949, justo por debajo del umbral, así que el criterio de imagen no podía verlos. La prueba de fuga fallaba con `assert 9 == 0`. Es de alto impacto porque afecta la validez de **todas** las métricas de prueba de M2 y el enunciado pide partición por grupos de casi duplicados. Va en «Datos del mundo real» porque la afirmación falsa es sobre una característica del conjunto (cómo se tomaron las fotos). <!-- Decidido por Andrés (1-dic): el límite de «9 pares» es estricto (< 3 s). `pares_rafaga_10s.csv` confirma 129 pares que cruzan y 37 entre train y prueba, y trae 10 pares con ≤ 3,0 s (uno de 3,00 s exactos). -->
- **9. Decisión del consolidador:** **CONFIRMADO.** D9 [DECIDIDO, José, 28-nov] agregó una arista por marca de tiempo ≤ 10 s: ahora 0 ráfagas cruzan los splits. El texto se reescribió con lo que sí y lo que no se separa, y la fuga que queda por conductor se declara con cifras (`fuga_residual`). Hay una salvedad honesta que conviene escribir: el registro dice que no se sabe en qué vuelta del implementador entró la frase, porque esos archivos no estaban versionados. No cambia el hallazgo: la frase estaba en archivos que el código copiaba a `resumen.json`, y la prueba que la desmiente es reproducible.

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

### H-?? (JO-5) — «El rango de lr log [1e-4, 3e-3] sirve para los dos [AdamW y SGD]»
- **Módulo / categoría / quién lo encontró:** M2 / **Conceptos**, menor / la propia sesión principal (Opus 5.5) antes de
  escribir la spec. Dirige: José.
- **Prompt literal / afirmación:** frase textual a José en `alucinaciones/evidencias/JO-5/afirmaciones_orquestador.md` §1;
  contexto en `alucinaciones/prompts/JO-5.md` (mensaje 7 y nota posterior).
- **Qué afirmó:** que al buscar el optimizador ∈ {adamw, sgd} bastaba un solo rango de lr para ambos. José lo aprobó así.
- **Qué es verdad:** SGD con momento suele necesitar un lr del orden de 10 veces el de Adam(W); con un rango común la búsqueda
  compara a SGD en desventaja. Evidencia empírica: el mejor ensayo de la ronda 1 de la CNN fue SGD con lr = 0,0268, unas 9
  veces el techo (3e-3) del rango común propuesto (`results/data/m2/hpo_ensayos_cnn_propia_ronda1.json`).
- **Corrección:** rangos condicionados al optimizador (`jose.md` §3.3, D6), avisado a José antes de implementar.
- **Estado:** candidato; lo decide el comité de la cacería.

### H-?? (JO-5) — «La CNN desde cero está limitada por la capacidad»
- **Módulo / categoría / quién lo encontró:** M2 / **Conceptos**, menor / la sesión principal (Opus 5.5) al responder una
  pregunta de José. Dirige: José.
- **Afirmación:** textual en `alucinaciones/evidencias/JO-5/afirmaciones_orquestador.md` §2 («es un hallazgo honesto para el
  blog: la CNN desde cero está limitada por la capacidad»).
- **Qué es verdad:** un solo patrón en 15 ensayos (gana la arquitectura mayor con el lr más alto) no distingue capacidad de
  datos escasos (5 095 imágenes), entrenamiento corto u optimización. En la ronda 2 (D10) se añadió `ancho_base` = 64 y ninguno
  de los mejores ensayos lo usa (mejor #9: 4 bloques, ancho 32; `results/data/m2/hpo_ensayos.json`).
- **Corrección:** la sesión lo reconoció ante la pregunta de José; D10 lo registra como hipótesis y no como hecho.
- **Estado:** candidato; lo decide el comité de la cacería.

### H-01 — La «mejor» factorización de la búsqueda era la solución trivial X = Y = 0
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (con efecto en Código) / lo detectó el
  `verificador-matematico` (Opus) en R1 de JJ-4; lo confirmó la sesión principal con numpy. Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-4-implementador.md`, C5 (sesión principal, Opus 5.5 → implementador, Sonnet):
  «Rangos [PROPUESTO por esta tarea …]: factores 4–64, λ 1e-3–1e2, α 1–100, iteraciones 5–30».
- **2. Respuesta relevante de la IA:** el implementador declaró ese espacio, corrió 20 ensayos y reportó como mejor el ensayo 3
  (f = 8, λ = 29,542, α = 1,248; NDCG@5 en validación 0,0101) sin advertencia; el redactor (Sonnet) escribió que el empate de los
  ensayos 3, 14 y 18 «no se explica» y presentó la fila de la MF como una factorización normal.
- **3. Cómo se sospechó:** el verificador recalculó la pérdida de los factores guardados y dio exactamente (1 + α)·1 066, la
  pérdida en X = Y = 0.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-4/colapso_mf.md` (+ `hpo_ensayos_colapsado.json`, `mf_als_colapsado.json`,
  `hpo_colapsado.yaml`): max|X| = 6,45e-23, max|Y| = 1,31e-23; σ_max(P_train) = 2,871; derivación
  L(X, Y) − L(0, 0) ≥ (λ − (1 + α)σ_max)(‖X‖² + ‖Y‖²); 8 de 20 ensayos (los 5 mejores entre ellos) con λ > (1 + α)·2,871.
- **5. Corrección:** λ ≤ 5,0 < (1 + α_min)σ_max = 5,742 (calculado solo con train y escrito en `hpo_ensayos.json`), guarda de
  degeneración, búsqueda y 30 corridas regeneradas (0 degenerados; mejor ensayo 19). Prompts `JJ-4-implementador-2.md` a `-4.md`.
- **6. Lección aprendida:** con datos casi aleatorios una búsqueda puede premiar una solución degenerada que empata con el azar;
  hay que mirar la norma de los factores (o la pérdida frente a L(0, 0)) del mejor ensayo y acotar la regularización con la
  escala de los datos antes de declarar el espacio.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: . Origen en el prompt del orquestador (Opus); el implementador y el redactor (Sonnet) no lo detectaron. <!-- revisar: Andrés -->
- **7. Explicación:** La factorización de matrices (MF) aprende un vector X para cada usuario y un vector Y para cada destino. Su pérdida tiene dos partes: el error de ajuste y una penalización λ(‖X‖² + ‖Y‖²) que castiga los vectores grandes. Si λ es demasiado grande, lo más barato es no aprender nada: X = Y = 0. El prompt del orquestador propuso un rango de λ hasta 100 sin compararlo con la escala de los datos. La búsqueda eligió justo un modelo colapsado (máx |X| = 6,45e-23) y el redactor lo presentó como una MF normal. El empate de los ensayos 3, 14 y 18, que el redactor dijo que «no se explica», era la firma del colapso: los tres modelos eran el mismo modelo vacío.
- **8. Justificación de la decisión:** La evidencia es una derivación, no una opinión: L(X, Y) − L(0, 0) ≥ (λ − (1 + α)σ_max)(‖X‖² + ‖Y‖²). Si λ > (1 + α)σ_max, cualquier X o Y distinto de cero empeora la pérdida, así que el único mínimo es el trivial. Con σ_max(P_train) = 2,871 se puede comprobar cuáles ensayos cumplían la condición: 8 de 20, entre ellos los 5 mejores. Además el verificador recalculó la pérdida guardada y dio exactamente (1 + α)·1 066, la pérdida en X = Y = 0. Es el hallazgo de mayor impacto: la **comparación justa** entre la red y la referencia clásica se habría hecho contra una referencia que no funcionaba, y la red habría «ganado» sin mérito.
- **9. Decisión del consolidador:** **CONFIRMADO.** La corrección ataca la causa y no el síntoma. El tope λ ≤ 5,0 se calcula solo con train (sin fuga) y queda por debajo de (1 + α_min)σ_max = 5,742. Se agregó una guarda de degeneración y se repitieron la búsqueda y las 30 corridas (0 degenerados). Se registra que el error nació en el **prompt del orquestador (Opus)** y que el implementador y el redactor (Sonnet) no lo vieron. Es un ejemplo de manual de que un modelo puede empatar con el azar por una razón matemática que nadie revisa si solo se mira la métrica.

### H-?? (JJ-4) — «La tolerancia 1e-8 detecta el colapso» y «la cota es suficiente, no necesaria»
- **Módulo / categoría / quién lo encontró:** M3 / **Código** (menor; con un matiz de Matemáticas) / `verificador-matematico`
  (Opus), R1 2.ª vuelta (N1 y N3).
- **1. Prompt literal:** `alucinaciones/prompts/JJ-4-implementador-2.md` (sesión principal → implementador): «una guarda marca
  como degenerado todo ajuste con max|x_uᵀy_i| < tolerancia … nunca puede ser el mejor» y «la cota es suficiente, no necesaria».
- **2. Respuesta relevante de la IA:** el implementador (Sonnet) lo implementó tal cual y el redactor lo escribió en el blog
  («la búsqueda nunca elige un ensayo degenerado»).
- **3. Cómo se sospechó:** el verificador probó ajustes justo encima de la cota con pocos barridos.
- **4. Evidencia:** informe de R1 (2.ª vuelta): con λ/((1 + α)σ_max) = 1,05 y 5 barridos, max|S| = 8,7e-5 > 1e-8 (no detectado);
  además, en la dirección de los primeros vectores singulares, L − L(0, 0) = 2t²(λ − (1 + α)σ_max) + O(t⁴): la condición es «si y
  solo si», no solo suficiente (lo suficiente es solo el tope del espacio). Tabla en
  `alucinaciones/evidencias/JJ-4/guarda_tolerancia.md` (los scripts del verificador quedaron en el scratchpad, no versionados).
- **5. Corrección:** regla exacta de tres condiciones (λ ≥ (1 + α)σ_max, pérdida ≥ L(0, 0), o max|S| < tolerancia) con pruebas de
  cada motivo (`JJ-4-implementador-4.md`); texto corregido en YAML, docstrings y blog.
- **6. Lección aprendida:** un umbral numérico absoluto no sustituye a la condición teórica cuando ésta se conoce.
- **Estado:** candidato menor (origen compartido orquestador Opus + implementador Sonnet).

### H-?? (JJ-4) — Afirmaciones numéricas del redactor en la «lectura de resultados»
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor) / `verificador-matematico` (Opus), R1 (H2, H3, H4, N2).
- **1. Prompt literal:** `alucinaciones/prompts/JJ-4-redactor-tecnico.md` y `-2.md` (sesión principal → redactor, Sonnet).
- **2. Respuesta relevante de la IA:** «diferencias de 0,0004 a 0,0035» (el mínimo real era 0,00017); «Gini hasta 0,999; HHI de
  0,001 a 1» sin depender de K; «de 1 a 3 aciertos por grupo» (eran 0,97 a 3,33); «la mayor diferencia con el esperado en la tabla
  es la de la popularidad con K = 10» (falso en esa tabla: la cobertura se aleja mucho más).
- **3. Cómo se sospechó:** recálculo independiente de cada cifra del texto contra los JSON.
- **4. Evidencia:** informes de R1 (1.ª y 2.ª vuelta): con listas de K destinos distintos, Gini ≤ 1 − K/n y HHI ≤ 1/K; cobertura de
  la popularidad 0,0250 frente a 0,9977 esperado con K = 10.
- **5. Corrección:** texto reescrito con las cifras recalculadas (`JJ-4-redactor-tecnico-2.md` y `-4.md`).
- **6. Lección aprendida:** toda frase comparativa («la mayor», «de a … b») se recalcula sobre todas las filas de la tabla.
- **Estado:** candidato menor.
- **Respaldo de los campos 2-3 (JJ-10, solo sobre `alucinaciones/prompts/`):** los hallazgos se comunicaron al redactor en
  `alucinaciones/prompts/JJ-4-redactor-tecnico-2.md`, l. 24-29 (H2 «de 0,0004 a …», H3 «Gini hasta 0,999; HHI de 0,001 a 1», H4
  «de 1 a 3 aciertos por grupo») y en `alucinaciones/prompts/JJ-4-redactor-tecnico-4.md`, l. 4-5 (N2 «la mayor diferencia … es la de
  la popularidad con K = 10»). **[SIN RESPALDO en evidencias/: falta el informe del `verificador-matematico` (R1, 1.ª y 2.ª vuelta)
  con los recálculos del campo 4 (0,00017; 0,0250 frente a 0,9977; 0,97 a 3,33) y el texto original del blog de esas frases; en
  `alucinaciones/evidencias/JJ-4/` solo hay archivos de los otros dos candidatos de JJ-4.]**

### H-?? (JJ-5) — «Personalización = desviación entre usuarios de s_ui» no mide la personalización del ranking
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor) / `verificador-matematico` (Opus), R1 de JJ-5.
  Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-5-implementador-experto.md`, punto 2 (sesión principal, Opus 5.5 →
  implementador-experto, Opus): «una medida de personalización, p. ej. la media sobre destinos de la desviación entre usuarios de
  s_ui».
- **2. Respuesta relevante de la IA:** el implementador la implementó con el comentario «b_i no aporta: es común a todos» y la
  reportó entre semillas (media 0,091, máximo 0,242 en la semilla 8) como medida de personalización.
- **3. Cómo se sospechó:** el verificador descompuso S en efectos de usuario, de destino e interacción y comparó con las listas.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-5/diagnosticos_red.md` (C1), `v5_semilla8.py`, `v3_colapso.py`: la semilla con la
  medida más alta da el mismo top-1 a los 606 usuarios y solo 6 listas top-10 distintas; el desplazamiento ⟨u, v̄⟩ de cada usuario
  infla la desviación sin cambiar ningún orden.
- **5. Corrección:** interacción doble centrada y tres diagnósticos de listas (`JJ-5-implementador-experto-2.md`); pruebas con una
  matriz aditiva (personalización 0) y una de interacción pura (cálculo a mano).
- **6. Lección aprendida:** una medida de «cuánto difieren los usuarios» debe ser invariante a lo que no cambia el orden
  (desplazamientos por usuario); se comprueba con un caso aditivo puro.
- **Estado:** candidato menor. Origen en el prompt del orquestador (Opus); el implementador (Opus) no lo detectó.
- **Nota de reproducibilidad (JJ-10, comprobada con el historial de git):** `src/m3_recomendacion/red.py` tiene un solo commit
  (`8d9d283`), posterior a las revisiones; los scripts de `alucinaciones/evidencias/JJ-5/` leen el `red.py` vigente (ya corregido)
  y no reproducen hoy la medida errónea. Las cifras del defecto (0,242023 en la semilla 8; 74,0 % y 1,8 %) constan en
  `alucinaciones/evidencias/JJ-5/diagnosticos_red.md` (C1), copiadas del informe del verificador. [SIN RESPALDO en evidencias/: falta
  la versión de `red.py` con el defecto.]

### H-?? (JJ-5) — «La fracción de varianza es 0 si S es constante» y «está en [0, 1]» (punto flotante)
- **Módulo / categoría / quién lo encontró:** M3 / **Código** (menor; matiz de Matemáticas) / `verificador-matematico` (Opus), R1
  2.ª y 3.ª vuelta.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-5-implementador-experto-2.md` (orquestador → implementador: «`fraccion_varianza_
  interaccion` (‖E‖²/‖S − S.mean()‖²)»); la garantía «∈ [0, 1]» la escribió el orquestador al corregir (registrado en
  `JJ-5-verificador-matematico-3.md`).
- **2. Respuesta relevante de la IA:** docstring «(0 si S es constante)» con la guarda `total > 0`; luego «∈ [0, 1]; 0 si S es
  constante» con la guarda `ptp == 0`.
- **3. Cómo se sospechó:** el verificador probó matrices constantes y casi constantes.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-5/diagnosticos_red.md` (C2), `w1_funcion.py`, `x1_frac.py`: 2,25 y 1 089 con S
  constante; hasta 2,7e9 con una celda a un ulp; 66 de 75 casos casi constantes fuera de [0, 1].
- **5. Corrección:** denominador por la descomposición ortogonal y guarda `ptp == 0` (`x2_arreglo.py`; 0 de 75 fuera de [0, 1]);
  pruebas de S constante y casi constante. No cambió ningún resultado (ninguna semilla real tiene S casi constante).
- **6. Lección aprendida:** un cociente de sumas de cuadrados centradas no hereda en punto flotante las cotas de la matemática
  exacta; se prueba con entradas a pocos ulp.
- **Estado:** candidato menor (implementador Opus + orquestador Opus).
- **Nota de reproducibilidad (JJ-10, comprobada con el historial de git):** igual que el candidato anterior de JJ-5, los scripts
  `w1_funcion.py` y `x1_frac.py` leen el `red.py` vigente (ya corregido) y hoy no reproducen 2,25, 1 089 ni 2 720 334 135,0; esas
  cifras constan en `alucinaciones/evidencias/JJ-5/diagnosticos_red.md` (C2). [SIN RESPALDO en evidencias/: falta la versión de
  `red.py` con el defecto.]

### H-?? (JJ-5) — «Los destinos fríos quedan por debajo de los destinos con train»
- **Módulo / categoría / quién lo encontró:** M3 / **Conceptos** (menor) / `verificador-matematico` (Opus), R1 2.ª y 3.ª vuelta.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-5-implementador-experto-2.md`, punto 2 (orquestador → implementador): «que diga
  que los fríos reciben puntaje solo por su tipo … y que en la práctica quedan por debajo de los destinos con train».
- **2. Respuesta relevante de la IA:** el implementador lo copió en `descripcion_frios` (también en `summary.json`); el
  orquestador lo reescribió como «pueden superar a destinos con train, pero no a los mejor puntuados de cada usuario».
- **3. Cómo se sospechó:** el verificador midió la posición del mejor frío en la lista de cada usuario.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-5/diagnosticos_red.md` (C3), `x3_frios.py`: el mejor frío supera entre el 62,3 % y
  el 88,7 % de los destinos con train; posición mínima 75. Solo es empírico que ningún frío entre al top-10 (30 semillas).
- **5. Corrección:** «Pueden superar a destinos con train; si entran o no al top-K depende del entrenamiento, así que se MIDE en
  `frios_por_lista`.»
- **6. Lección aprendida:** no convertir un resultado de una corrida (0 fríos en el top-10) en una propiedad del modelo.
- **Estado:** candidato menor (orquestador Opus; el implementador lo copió).

### H-?? (JJ-7) — «Las opciones de `exportar.py` sirven para pruebas» (el `__main__` las descartaba y escribía en lo versionado)
- **Módulo / categoría / quién lo encontró:** M3 / **Código** (menor) / `revisor-spec` (Sonnet), R1 de JJ-7.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-7-implementador.md`, X2 (orquestador → implementador: «`main(argv=None) -> int`
  que la llama»).
- **2. Respuesta relevante de la IA:** el implementador escribió `parse_args([] if argv is None else argv)` con el docstring «las
  opciones sirven para pruebas» y `if __name__ == "__main__": raise SystemExit(main())`: por la línea de comandos las opciones
  `--app`, `--datos`, `--modelo` y `--embeddings-2d` se descartaban en silencio.
- **3. Cómo se sospechó:** R1 corrió `python -m src.m3_recomendacion.exportar --app <scratch>` y se sobrescribieron los 4 JSON de
  `app/public/model/m3/` y `embeddings_2d.json` (mismo contenido: la exportación es determinista).
- **4. Evidencia:** `alucinaciones/evidencias/JJ-7/cli_main.md` (código antes y después, hashes y fechas).
- **5. Corrección:** `main(sys.argv[1:])` en `__main__`; `main(None)` sigue sin leer `sys.argv` (`run.py export`). R1 lo confirmó.
- **6. Lección aprendida:** probar la ruta de línea de comandos que el docstring anuncia, no solo la función.
- **Estado:** candidato menor (implementador Sonnet).

### H-?? (JJ-7) — «La prueba se salta porque faltan los datos crudos» (el salto era otro)
- **Módulo / categoría / quién lo encontró:** M3 / **Código** (menor) / orquestador (Opus), al contrastar los informes de R1 y R2.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-7-revisor-spec.md`, punto 6 (correr `pytest -q tests/test_export_m3.py
  tests/test_fuga_m3.py tests/test_juguetes_app.py`).
- **2. Respuesta relevante de la IA:** «133 pasados, 1 saltado, 60 s. El salto es de `test_export_m3.py:488`, porque faltan los
  datos crudos no versionados (`data/raw`)».
- **3. Cómo se sospechó:** `data/raw/m3/Final_Updated_Expanded_Users.csv` existe en la máquina; el implementador y el
  auditor-fugas informaron que esa prueba corrió.
- **4. Evidencia:** salida real de `pytest -q -m "not lento" -rs` del cierre (28-nov): `SKIPPED [1] tests/test_juguetes_app.py:92:
  m3 servido es real (juguete: false): no se compara con el fixture`, el único salto; `pytest -k correos` → 4 passed, 0 skipped.
- **5. Corrección:** ninguna en el código (la prueba estaba bien); el informe de R1 no se usa como evidencia de ese salto.
- **6. Lección aprendida:** pedir `-rs` y citar la línea de `SKIPPED` en lugar de inferir el motivo.
- **Estado:** candidato menor (revisor-spec Sonnet); débil, sin consecuencia en el código.
- **Completitud (JJ-10):** el prompt está en `alucinaciones/prompts/JJ-7-revisor-spec.md`, punto 6 (correr `pytest` sobre tres
  archivos); la corrección figura en `alucinaciones/prompts/JJ-7-documentador.md`, l. 35. **[SIN RESPALDO en evidencias/: faltan el
  informe del `revisor-spec` con la frase original («133 pasados, 1 saltado … porque faltan los datos crudos») y la salida de
  `pytest -rs` del cierre del 28-nov (`SKIPPED [1] tests/test_juguetes_app.py:92`); en `alucinaciones/evidencias/JJ-7/` solo hay
  `cli_main.md`, que es del otro candidato de JJ-7.]**

### H-?? (CA-3d) — «R1: 15,5 / 0,6 · … ≠ 31» en el comentario de una prueba (la carga real es 16,5)
- **Módulo / categoría / quién lo encontró:** M1 / **Código** (cifra falsa en el comentario de una prueba; menor) / lo señaló
  el `revisor-calidad` (Sonnet) en la 1.ª vuelta de CA-3d como comentario ilegible (C10); el `implementador-experto` de CA-3e
  (Opus) al reescribirlo encontró que la cifra estaba mal; lo verificó la sesión orquestadora con un script propio. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-3d.md` (subagente `implementador-experto`, Opus, 27-nov-2026), que pedía
  calibrar m_r y probar con «el caso a mano en el comentario».
- **2. Respuesta relevante de la IA:** en el commit `1a27df7`, `tests/test_operacion_m1.py:747`
  (`test_multiplicadores_reproducen_cada_ruta`): «# con ρ* global solo el total coincide (R1: 15,5 / 0,6 · … ≠ 31).»
- **3. Cómo se sospechó:** C10 de `alucinaciones/prompts/CA-3e.md` pidió escribir el cálculo completo; al hacerlo, el
  implementador de CA-3e obtuvo 16,5 y no 15,5.
- **4. Evidencia:** `alucinaciones/evidencias/CA-3d/verificar_comentario_R1.py` → `salida_comentario_R1.txt` (no importa
  `src/`; lee el comentario del commit `1a27df7` con `git show`): con los datos de la propia prueba, Σ f·D/cap_ef de R1 =
  0,5·(400+260)/20 = **16,5**; ρ* = 21,5/36 = 0,5972; 16,5/0,6 = 27,5 y 16,5/ρ* = 27,63, ambos ≠ 31. Con la cifra del comentario
  saldría 15,5/0,6 = 25,83. La conclusión (≠ 31) era cierta; el número que la sostenía, no.
- **5. Corrección:** CA-3e reescribió el comentario con el cálculo completo (`tests/test_operacion_m1.py:736-744` y `:770-772`:
  16,5 / 0,5972 = 27,63 ≠ 31); la 2.ª vuelta de `revisor-calidad` lo verificó.
- **6. Lección aprendida:** un «caso a mano» en un comentario no lo ejecuta nadie: si la prueba no aserta ese número, puede
  estar mal sin que nada falle. Escribir el cálculo completo con los datos de la prueba, o convertirlo en aserción.
- **Estado:** candidato (menor: no afectó ningún resultado; Andrés decide si cuenta en la categoría Código).

### H-?? (CA-6a) — «Arrendar en vez de comprar mueve ~un tercio de la estructura de costos»
- **Módulo / categoría / quién lo encontró:** M1 / **Conceptos** (interpretación de un índice de costos) / cazador-alucinaciones
  (Opus) en la verificación CA-6, 27-nov-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-6a.md` (investigador-fuentes, Sonnet, 27-nov-2026), sección «Entrega»: «una
  sección "Qué se puede concluir con esto" que diga qué comparación de costos es defendible y cuál no».
- **2. Respuesta relevante de la IA:** `docs/investigacion/CA-6_costos_flota.md` §8, «Defendible (con cita)», punto 3:
  «Estructura relativa de costos: combustible ~31 %, costos fijos ~33 % (incluye conductores), peajes y terminales ~20 %. Permite
  argumentar, por ejemplo, que una opción que reduzca costos fijos (arrendar, no comprar) mueve ~un tercio de la estructura».
- **3. Cómo se sospechó:** la misma frase reconoce que los costos fijos «incluye[n] conductores»; arrendar un vehículo no elimina
  el salario del conductor, así que el «tercio» no puede atribuirse a la decisión comprar/arrendar.
- **4. Evidencia:** DANE, metodología DSO-ICTIP-MET-001 v2 (2018): «costos fijos (parqueaderos, seguros, costo del vehículo,
  impuestos y mano de obra)» (`alucinaciones/evidencias/CA-6/ictip_met_v2.txt`). DANE, boletín ICTIP III-2026 (22-oct-2026),
  Tabla 3: «Costos fijos 32,99 14,07 4,83» y Tabla 4: «Mano de obra conductor(es) y ayudante(s) 22,11 4,72»
  (`ictip_bol_IIItrim2026.txt`): de los 4,83 p.p. que aportó el grupo en el año corrido, 4,72 vienen de la mano de obra.
  `verificar.py` → `salida.txt` (fragmentos CF, C-2c, C-2cf).
- **5. Corrección:** «Arrendar en vez de comprar sustituye solo el componente de capital ("Costo del vehículo y su
  apalancamiento"), cuyo peso no está en el boletín (T-9); conductores, combustible, peajes y seguros se mantienen. No se puede
  cuantificar el ahorro con el 32,99 %».
- **6. Lección aprendida:** un grupo de un índice de precios no es una palanca de decisión: antes de decir qué «mueve» una
  opción, bajar al nivel de clase de costo y comprobar qué componentes cambia realmente.
- **Estado:** candidato. Detalle: `docs/investigacion/CA-6_verificacion.md` (V-20). Es un error de razonamiento, no un dato inventado:
  Andrés decide si cuenta en la categoría Conceptos.

### H-?? (JJ-6) — «La red es algo menos concentrada que la factorización» (la misma tabla dice lo contrario)
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (concentración: Gini, HHI, cobertura) / `verificador-matematico`
  (Opus), R3 de JJ-6.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-6-redactor-tecnico.md`, punto 2 («Concentración y cobertura»).
- **2. Respuesta relevante de la IA (redactor-tecnico, Sonnet):** «Su media es algo menos concentrada que la de la factorización
  (con K = 5, 20,3 % al 1 % más popular y 78,0 % al 10 %) y su cobertura es muy baja…».
- **3. Cómo se sospechó:** la tabla `m3-concentracion-modelos` del mismo párrafo da para la red Gini 0,9904, HHI 0,1081 y cobertura
  0,016, y para la factorización 0,9694, 0,0305 y 0,068: la red es MÁS concentrada en las tres medidas.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md` (texto original) y
  `results/data/m3/negocio/concentracion.json` (`por_modelo.{red,mf_als}.k.5.{gini,hhi,cobertura,cuota_top}`). La afirmación confunde
  «concentración» con «sesgo hacia los populares» (cuota del 1 % más popular: red 0,203 frente a 0,292).
- **5. Corrección:** el párrafo dice que la red es más concentrada y solo menos sesgada hacia los populares (2.ª vuelta del redactor).
- **6. Lección aprendida:** cuando un texto compara «más/menos concentrado», contrastarlo con todas las medidas de la tabla que
  acompaña, no con una sola.
- **Estado:** candidato (redactor Sonnet).
- **Respaldo de los campos 3 y 5 (JJ-10, solo sobre `alucinaciones/prompts/`):** el hallazgo E2 del verificador, con las cifras, se
  le pasó al redactor en `alucinaciones/prompts/JJ-6-redactor-tecnico-2.md`, l. 13-15; el prompt de la verificación es
  `alucinaciones/prompts/JJ-6-verificador-matematico.md`. **[SIN RESPALDO en evidencias/: falta el informe del
  `verificador-matematico` (R3, 1.ª pasada); el texto original está en `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md`.]**

### H-?? (JJ-6) — «“Confirmada” significa que la hipótesis “no supera” no se refuta» (regla de veredicto mal descrita)
- **Módulo / categoría / quién lo encontró:** M3 / **Conceptos** (prueba de hipótesis, regla de veredicto de JJ-2) /
  `verificador-matematico` (Opus), R3 de JJ-6.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-6-redactor-tecnico.md`, punto 7.
- **2. Respuesta relevante de la IA (redactor-tecnico, Sonnet):** «“confirmada” significa que la hipótesis “no supera” no se refuta,
  no que la red sea peor»; y para H-M3-9, «no hay evidencia de que…».
- **3. Cómo se sospechó:** la regla de `configs/m3/eda.yaml` (`regla_de_veredicto`) solo da «refuta» si el IC 95 % excluye un efecto
  ≥ mínimo (aquí, límite superior 0,00235 < 0,003): es más fuerte que «no se refuta» (ausencia de evidencia).
- **4. Evidencia:** `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md` (texto original), `results/data/m3/negocio/hipotesis_modelado.json`
  (IC y sensibilidad: con mínimo 0,001 el veredicto sería «no concluyente»; la red supera a la popularidad en 24 de 30 semillas).
- **5. Corrección:** la «Lectura» explica que «confirmada» exige excluir una ventaja ≥ 0,003, que depende del mínimo elegido el
  29-nov y que la ventaja es consistente pero menor que el mínimo; H-M3-9: «el IC 95 % excluye muchas − pocas ≥ 0,003».
- **6. Lección aprendida:** describir un veredicto con la regla literal (qué excluye el IC), nunca como «no se rechaza».
- **Estado:** candidato (redactor Sonnet).
- **Respaldo de los campos 3 y 5 (JJ-10, solo sobre `alucinaciones/prompts/`):** el hallazgo E4 del verificador (el límite superior
  0,00235 < 0,003; con 0,001 sería «no concluyente»; 24 de 30 semillas) se le pasó al redactor en
  `alucinaciones/prompts/JJ-6-redactor-tecnico-2.md`, l. 18-23; el prompt de la verificación es
  `alucinaciones/prompts/JJ-6-verificador-matematico.md`. **[SIN RESPALDO en evidencias/: falta el informe del
  `verificador-matematico` (R3, 1.ª pasada); el texto original está en `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md`.]**

### H-?? (JJ-6) — «En todas las semillas algún lugar queda por encima de su demanda, por azar» (con holgura 1,0 es una identidad)
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** / `verificador-matematico` (Opus), 2.ª pasada de R3 de JJ-6.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-6-redactor-tecnico-2.md` (agregar `fraccion_semillas_algun_lugar_sobre_la_holgura`).
- **2. Respuesta relevante de la IA (redactor-tecnico, Sonnet):** titular «siempre queda algún lugar por encima de la demanda
  observada» y «el aleatorio solo supera la holgura de 1,0 (en todas las semillas algún lugar queda unas décimas por encima de su
  demanda, por azar)»; su comentario `revisar` lo atribuyó «al azar del muestreo».
- **3. Cómo se sospechó:** la columna 1,0 de la fila «Algún lugar» valía 1,00 en los cuatro modelos, incluido el aleatorio.
- **4. Evidencia:** derivación: Σ_l c_l = Σ_l o_l = 1 ⇒ max_l c_l / o_l ≥ 1 (= 1 solo si los repartos son idénticos), así que la
  fracción con holgura 1,0 es 1 por construcción; `results/data/m3/negocio/concentracion.json`
  (`fraccion_semillas_algun_lugar_sobre_la_holgura.*.1.0` = 1,0 en los 16 pares modelo × K; ahora con `por_construccion`). El exceso
  de Goa en el aleatorio (1,12) es sistemático (demanda de prueba 0,178 < 0,2), no azar. Texto original en
  `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md`.
- **5. Corrección:** el blog marca la columna 1,0 como «por construcción» y apoya el titular en las holguras 1,2 y 1,5; el JSON
  declara `por_construccion` (4.ª vuelta del analista, 3.ª del redactor).
- **6. Lección aprendida:** antes de leer un «siempre» como hallazgo, comprobar si no es una identidad de la definición (cocientes de
  dos repartos que suman 1).
- **Estado:** candidato (redactor Sonnet; el campo lo pidió el orquestador sin advertir la identidad).
- **Respaldo de los campos 3 y 5 (JJ-10, solo sobre `alucinaciones/prompts/`):** el prompt de la 2.ª pasada de verificación es
  `alucinaciones/prompts/JJ-6-verificador-matematico-2.md` (pide revisar la fila «Algún lugar» de `m3-holguras`); el hallazgo se le
  pasó al redactor en `alucinaciones/prompts/JJ-6-redactor-tecnico-3.md`, l. 7-11 («Con holgura 1,0, “algún lugar supera la demanda”
  es una IDENTIDAD») y al analista en `alucinaciones/prompts/JJ-6-analista-experimentos-4.md`, l. 16-19 (`por_construccion`).
  **[SIN RESPALDO en evidencias/: falta el informe del `verificador-matematico` (R3, 2.ª pasada); el texto original está en
  `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md`, sección «holgura 1,0».]**

### H-?? (JJ-6) — «La popularidad es la única que queda por debajo del esperado en los cuatro K»
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor) / `verificador-matematico` (Opus), R3 de JJ-6.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-6-redactor-tecnico.md`, punto 1.
- **2. Respuesta relevante de la IA (redactor-tecnico, Sonnet):** «La popularidad es la única que queda por debajo del esperado en
  los cuatro K (Recall@10 de 0,0069 frente a 0,0100)…».
- **3. Cómo se sospechó:** en `summary.json` la red (Recall 0,00072 / 0,00281 / 0,00446 / 0,00979) y el aleatorio también quedan por
  debajo del esperado (0,0010 / 0,0030 / 0,0050 / 0,0100) en los cuatro K.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md` y `results/data/m3/metricas_por_k.json`.
- **5. Corrección:** «la única que queda por debajo por más de una desviación entre semillas» (comprobado en las 12 combinaciones).
- **6. Lección aprendida:** una afirmación «la única que…» exige revisar todas las celdas, no la columna que se tiene a la vista.
- **Estado:** candidato menor (redactor Sonnet).
- **Respaldo de los campos 3 y 5 (JJ-10, solo sobre `alucinaciones/prompts/`):** el hallazgo E1 del verificador se le pasó al
  redactor en `alucinaciones/prompts/JJ-6-redactor-tecnico-2.md`, l. 10-12 («la red y el aleatorio también quedan por debajo en
  media»); el prompt de la verificación es `alucinaciones/prompts/JJ-6-verificador-matematico.md`. **[SIN RESPALDO en evidencias/:
  falta el informe del `verificador-matematico` (R3, 1.ª pasada); el texto original está en
  `alucinaciones/evidencias/JJ-6/blog_antes_de_correcciones.md`.]**

### H-?? (JJ-6) — «La red pone el 5 % de su top-5 en Jaipur City» como dato para D28 (era la media de 30 semillas; la de la app, 0 %)
- **Módulo / categoría / quién lo encontró:** M3 / **Datos del mundo real** o **Conceptos** (menor) / `analista-experimentos`
  (Sonnet) al implementar D28; lo confirmó el verificador-matematico.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-6-analista-experimentos.md` («Hechos medidos que ya conoces… la red (semilla 0)
  pone el 5 % de su top-5 en jaipur_city») y la pregunta del orquestador a Juan José sobre D28 (registrada en `juanjose.md` §3.3).
- **2. Respuesta relevante de la IA (orquestador, Opus):** atribuyó a «la red (semilla 0)» el 5 % que había medido sobre las 30
  semillas del parquet de recomendaciones.
- **3. Cómo se sospechó:** el analista recalculó la cuota con la semilla 0, la que pide D28: 0,0; con las 30 semillas, 0,0503.
- **4. Evidencia:** `results/data/m3/negocio/campana.json` (`eleccion_del_lugar.lugares.jaipur_city.cuota_top5_red` = 0,0 y
  `cuota_top5_red_30_semillas` = 0,0503).
- **5. Corrección:** `juanjose.md` §3.3 rotula la cifra como media de 30 semillas y dice que la semilla 0 pone 0 %; el lugar elegido
  no cambia (Jaipur City en los dos casos).
- **6. Lección aprendida:** al citar una cifra medida, anotar sobre qué semillas o qué modelo se midió.
- **Estado:** candidato menor (orquestador Opus); sin consecuencia en el resultado.

### H-?? (JJ-10) — «La red les da puntaje por su tipo, pero [los destinos fríos] quedan por debajo de los que tienen entrenamiento» (reaparece el error de JJ-5)
- **Módulo / categoría / quién lo encontró:** M3 / **Conceptos** (menor) / `cazador-alucinaciones` (Opus), R3 de JJ-10.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-10-redactor-tecnico-blog.md`, punto (a), «Lista de aprendizajes» («los destinos
  fríos que nadie recomienda (345 del catálogo; 205 usuarios de prueba con objetivo frío)»). El prompt no pide la frase falsa.
- **2. Respuesta relevante de la IA (redactor-tecnico, Sonnet):** `blog/secciones/07-m3-recomendacion.md`, l. 1580: «la red les da
  puntaje por su tipo, pero quedan por debajo de los que tienen entrenamiento». La copió de la l. 1181 del mismo blog («en la
  práctica quedan por debajo de los que tienen entrenamiento»), que viene de JJ-5 y no se corrigió cuando se corrigió
  `descripcion_frios` (`git show HEAD:blog/secciones/07-m3-recomendacion.md`, l. 1251).
- **3. Cómo se sospechó:** la frase es la misma del candidato «Los destinos fríos quedan por debajo de los destinos con train» (JJ-5).
- **4. Evidencia:** `alucinaciones/evidencias/JJ-10/frios_posicion.py` → `frios_posicion_salida.txt` (modelo guardado de la semilla
  0, sin reentrenar): el mejor frío supera entre el 62,3 % y el 88,7 % de los destinos con train (mediana 77,2 %), mejor posición 75;
  0 fríos en el top-10. Reproduce `evidencias/JJ-5/diagnosticos_red.md` (C3). Detalle en `evidencias/JJ-10/cazador_R3.md` (C1).
- **5. Corrección:** en las l. 1181 y 1580, «aunque les da puntaje por su tipo, en las 30 semillas ninguno entra al top-10 (superan a
  muchos destinos con train, pero no a los primeros de cada usuario)», como `summary.json` (`destinos_frios.tratamiento.red`).
  El «superan a muchos» está medido solo con la semilla 0 (el único modelo guardado); conviene decirlo. Aplicada por la sesión
  principal (29-nov) y verificada por R3, 2.ª vuelta.
- **6. Lección aprendida:** al corregir una frase falsa, buscarla en todos los archivos donde se copió (aquí, el blog), no solo en el
  artefacto donde se detectó.
- **Estado:** candidato menor (redactor Sonnet; S). Es una **recurrencia** del candidato de JJ-5: no contarlo como hallazgo aparte.

### H-?? (JJ-10) — «El error estándar del Recall@10 de la red es 0,0040 (unos 5,9 aciertos)»
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor) / `cazador-alucinaciones` (Opus), R3 de JJ-10.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-10-redactor-tecnico-blog.md`, punto (a) («el error muestral de 606 usuarios (las
  cifras de error estándar ya están en «Red neuronal de dos torres»; no inventes nuevas»). **Autor por confirmar:** la sesión
  principal declara haber corregido a mano, después de R2, la segunda mitad de esta frase («0,55 errores estándar de la diferencia
  (0,0052)»); el paréntesis pudo escribirlo el redactor o la sesión principal.
- **2. Respuesta relevante de la IA:** `blog/secciones/07-m3-recomendacion.md`, l. 1547: «el error estándar del Recall@10 de la red es
  0,0040 (unos 5,9 aciertos)».
- **3. Cómo se sospechó:** al recalcular: 0,0040 × 606 = 2,4, no 5,9.
- **4. Evidencia:** 5,9 es la media de aciertos, 0,00979 × 606 = 5,93 (`results/data/m3/summary.json`,
  `modelos.red.metricas.recall@10.media`); la frase de origen (l. 1165) dice bien «p̂ = 0,0098, unos 5,9 aciertos sobre 606».
  `alucinaciones/evidencias/JJ-10/cazador_R3.md` (C2).
- **5. Corrección:** «el Recall@10 de la red (0,0098, unos 5,9 aciertos de 606) tiene un error estándar de 0,0040 (unos 2,4
  aciertos)».
- **6. Lección aprendida:** al mover un paréntesis de una frase a otra, comprobar a qué cifra queda pegado.
- **Estado:** candidato menor; autor (redactor Sonnet o sesión principal Opus) por confirmar con Juan José.

### H-?? (JJ-10) — «Ninguna diferencia de Recall@5 o Recall@10 de la red con las referencias supera el error estándar de esa diferencia (0,55)»
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor; imprecisa, la conclusión se sostiene) /
  `cazador-alucinaciones` (Opus), R3 de JJ-10.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-10.md` (E1 a: «su variabilidad entre semillas (y el error muestral de 606
  usuarios)») y `alucinaciones/prompts/JJ-10-redactor-tecnico-blog.md`, punto (a) (remite a las cifras de «Red neuronal de dos
  torres»). Las tres frases las reescribió a mano la sesión principal (Opus) después de R2 (anexo de
  `alucinaciones/prompts/JJ-10-cazador-alucinaciones.md`).
- **2. Respuesta relevante de la IA:** `blog/secciones/07-m3-recomendacion.md`, l. 1519 («ninguna diferencia … supera el error
  estándar de esa diferencia (la mayor … es de 0,55 errores estándar)»), l. 1547 («es de 0,55 errores estándar de la diferencia
  (0,0052)»), l. 1577 («la mayor, 0,0029 frente a 0,0052: 0,55») —las tres, según el anexo, reescritas por la sesión principal— y, con la
  misma fórmula, l. 1576 (factorización − popularidad, «0,0036 es menor que su error estándar (0,0053)»), que no está entre las 5
  frases de la sesión principal y es, por tanto, del redactor (Sonnet) de JJ-10. La fórmula √(p̂(1 − p̂)/606) con independencia viene de JJ-5 (l. 1165-1172), que
  sí declaraba «supone independencia entre los modelos»; la discusión lo afirma sin esa salvedad y como el error de la media de 30
  semillas.
- **3. Cómo se sospechó:** el mismo párrafo (l. 1547) cita el IC de H-M3-7 (−0,0009 a 0,0023 para una diferencia de 0,00095), que
  equivale a ≈ 1,2 errores estándar; y la subsección de negocio (l. 1373) llama a √(p(1 − p)/n) la «cota alta».
- **4. Evidencia:** `alucinaciones/evidencias/JJ-10/error_estandar_diferencias.py` → `_salida.txt` (lee
  `recomendaciones_prueba.parquet`): con el bootstrap pareado de usuarios sobre la métrica de cada usuario promediada en las 30
  semillas (el método de H-M3-7), red − popularidad en Recall@10 = 0,00286 con error estándar 0,00230 (**1,25**; IC 95 % −0,0020 a
  0,0069) y factorización − popularidad = 0,00358 con 0,00232 (**1,54**; IC −0,0012 a 0,0078). El 0,55 solo vale para el error
  binomial de una sola evaluación con independencia (pareado por semilla, 0,00481: 0,59). `evidencias/JJ-10/cazador_R3.md` (C3).
- **5. Corrección:** decir de qué error se habla: «con el error estándar binomial de una sola evaluación (0,0052, que supone
  independencia), la diferencia es de 0,55; con el bootstrap pareado de usuarios del promedio de 30 semillas, el de H-M3-7, es de
  1,25 (IC 95 % de −0,0020 a 0,0069), que sigue incluyendo el 0». Igual para factorización − popularidad (1,54; IC −0,0012 a
  0,0078) y para «unas 4 milésimas» (l. 1569: para la media de 30 semillas, entre 0,7 y 2,7 milésimas según el modelo; 1,2 la red). Aplicada
  por la sesión principal (29-nov) en l. 1519, 1547, 1576 y 1577 y verificada por R3, 2.ª vuelta; l. 1569 sigue sin la salvedad.
  Nota de la sesión principal (30-nov): en l. 1569 se agregó solo «de una sola evaluación»; la cifra «0,7 a 2,7 milésimas» NO se
  publicó porque no está en evidencias/JJ-10/ (el script imprime los errores estándar de las diferencias, no los de cada modelo)
  [SIN RESPALDO en evidencias/]. *Resuelto por R3, 3.ª vuelta (30-nov):* la cifra ya tiene respaldo en
  `alucinaciones/evidencias/JJ-10/error_estandar_modelos.py` → `_salida.txt` (Recall@10, error de la media de 30 semillas: aleatorio
  0,00069, red 0,00123, factorización 0,00180, popularidad 0,00265; binomial de una evaluación, 0,0034 a 0,0041). La frase publicada
  en l. 1570 («el promedio de 30 semillas tiene un error menor, pero el de las diferencias entre modelos sigue sin excluir el 0») es
  cierta con esa salida y con `error_estandar_diferencias_salida.txt` (los 8 IC de las diferencias incluyen el 0).
- **6. Lección aprendida:** el error estándar se calcula para la cantidad que se reporta (aquí, una media de 30 semillas sobre los
  mismos usuarios), no para una evaluación suelta; y una salvedad («supone independencia») no se pierde al resumir.
- **Estado:** candidato menor (sesión principal Opus en l. 1519, 1547 y 1577; redactor Sonnet de JJ-10 en l. 1576; fórmula del
  redactor de JJ-5). Débil como «alucinación»: la cifra es
  correcta para un supuesto que el texto ya no declara.

### H-?? (JJ-10) — «Ningún modelo supera al azar por más de una desviación entre semillas» (aporte de ética de M3)
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor) / `cazador-alucinaciones` (Opus), R3 de JJ-10.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-10-redactor-tecnico-aportes.md` (E4, «Cifras solo de results/»). El prompt no pide
  esa frase.
- **2. Respuesta relevante de la IA (redactor-tecnico, Sonnet):** `docs/aportes/etica_m3.md`, l. 18 («ningún modelo supera al azar
  por más de una desviación entre semillas en el conjunto de prueba») y l. 126 (la repite).
- **3. Cómo se sospechó:** una afirmación universal se comprueba en todas las celdas.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-10/una_desviacion.py` → `_salida.txt`: de 72 métricas de acierto de
  `summary.json`, la popularidad con acierto por lugar K = 1 queda 0,00167 por encima de la línea base (0,20165 frente a 0,19998)
  con una desviación entre semillas de 0,00067; su IC 95 % frente a la línea base es −0,030 a 0,033
  (`negocio/hipotesis_modelado.json`). Detalle en `evidencias/JJ-10/cazador_R3.md` (C4).
- **5. Corrección:** restringir a lo medido: «ningún modelo acierta el destino mejor que el azar (en Precision, Recall y NDCG
  quedan alrededor del esperado; la red obtiene un Recall@10 de 0,0098 ± 0,0034 frente a 0,0100)». La primera redacción que propuso
  R3 («los intervalos incluyen el esperado») era falsa: ver el candidato siguiente.
- **6. Lección aprendida:** «por más de una desviación entre semillas» no sirve de vara para un modelo casi determinista (la
  desviación de la popularidad solo refleja empates); usar el intervalo de la diferencia.
- **Estado:** candidato menor (redactor Sonnet; S); sin efecto en la conclusión.

### H-?? (JJ-10) — «Ningún modelo se distingue del azar (los intervalos incluyen el esperado)» (corrección propuesta por el propio cazador)
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (menor) / `cazador-alucinaciones` (Opus), R3 de JJ-10, 2.ª vuelta
  (autodetectado).
- **1. Prompt literal:** `alucinaciones/prompts/JJ-10-cazador-alucinaciones.md` («Para cada error encontrado: … corrección»).
- **2. Respuesta relevante de la IA (cazador-alucinaciones, Opus, 1.ª vuelta):** propuso para `docs/aportes/etica_m3.md` l. 18 y 126
  «ningún modelo se distingue del azar (los intervalos incluyen el esperado)»; la sesión principal la aplicó tal cual.
- **3. Cómo se sospechó:** al verificar la corrección aplicada se contrastó con todos los IC frente al azar que hay en `results/`.
- **4. Evidencia:** `results/data/m3/negocio/hipotesis_modelado.json`, `hipotesis.H-M3-8.frente_al_azar`: acierto por lugar con
  K = 3, factorización +0,018 (IC 95 % 0,0056 a 0,0311) y red −0,2575 (IC −0,2668 a −0,2484): dos intervalos excluyen el esperado.
  Además no hay en `results/` intervalos frente al azar para Precision, Recall y NDCG, así que «los intervalos incluyen» afirma algo
  no medido.
- **5. Corrección:** «ningún modelo acierta el destino mejor que el azar (en Precision, Recall y NDCG quedan alrededor del esperado;
  la red obtiene un Recall@10 de 0,0098 ± 0,0034 frente a 0,0100)»; si se quiere mencionar el lugar: «por lugar, la factorización
  queda apenas por encima (+0,018) y la red, por debajo».
- **6. Lección aprendida:** una corrección es una afirmación nueva y se verifica con la misma regla (todas las celdas) que el error.
- **Estado:** candidato menor (cazador Opus; S).

### H-?? (AN-1) — «Un modelo que estime parámetros con datos posteriores al entrenamiento queda descubierto» por la perturbación
- **Módulo / categoría / quién lo encontró:** M1 / **Código** (menor) / lo detectó el `auditor-fugas` (Opus) en AN-1. Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-1a.md` (`implementador-experto`, Opus, 28-nov-2026). Pedía la prueba de
  perturbación con orígenes ≥ fin de train; no pedía afirmar que cubre los parámetros.
- **2. Respuesta relevante de la IA:** commit `e448da8`, docstring de `tests/test_fuga_m1.py`: «Incluye el origen = último día de
  train: ahí la perturbación cubre también los parámetros (un modelo que los estime con fechas > fin_entrenamiento queda
  descubierto)». El de `src/m1_demanda/evaluacion.py` repite la idea.
- **3. Cómo se sospechó:** el auditor escribió 17 modelos tramposos nuevos para intentar escapar de la batería.
- **4. Evidencia:** `alucinaciones/evidencias/AN-1/ataque_2_tramposos.py` → `salida_2.txt`, línea 8: `ReentrenaEnCadaOrigen`, que
  reestima en cada origen con datos > fin de train, «ESCAPA».
- **5. Corrección:** los dos docstrings dicen qué detecta la perturbación y qué no; prueba nueva con un tramposo que reentrena por
  origen (`entre_train_y_la_ventana`, commits `e409980` y `f8bdc25`).
- **6. Lección aprendida:** lo que una prueba «garantiza» se comprueba con un contraejemplo construido para escapar de ella; que
  detecte tres tramposos no prueba que detecte todos.
- **Comentario de Andrés (literal, 29-nov):** «Lo detectó el subagente auditor-fugas al revisar AN-1; yo lo verifiqué corriendo la
  prueba de evidencia.» (Andrés corrió `verificar.sh` el 29-nov y obtuvo `ReentrenaEnCadaOrigen  ESCAPA`.)
- **Cómo correr la evidencia** (desde la raíz, ~2–5 min): `sh alucinaciones/evidencias/AN-1/verificar.sh`. Usa todo el código de
  `e448da8` en una copia temporal. Debe salir `ReentrenaEnCadaOrigen            ESCAPA`. La sesión orquestadora la corrió el 29-nov
  con salida idéntica a `salida_2.txt`. (La primera orden que se le dio a Andrés ejecutaba las pruebas de `e448da8` con el
  `evaluacion.py` vigente; Andrés la corrió y falló con `TypeError` porque AN-1c agregó `particion`.)
- **Estado:** candidato, **pendiente de confirmación definitiva de Andrés** (puede cambiarlo o agregar otro).

### H-02 — Gradiente erróneo de la binomial negativa en k = 1e4 por `clamp`
- **Módulo / categoría / quién lo encontró:** M1 / **Código** [decidido por Andrés, 29-nov] / lo detectó el `verificador-matematico`
  (Opus) en AN-2. Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-2a.md` (`implementador-experto`, Opus, 29-nov-2026): pedía la NLL «en espacio log, estable»;
  no pedía `clamp` ni umbral.
- **2. Respuesta relevante de la IA:** commit `128f1e6`, `src/m1_demanda/perdidas.py`: rama de Stirling con `k.clamp(min=UMBRAL_STIRLING)`
  y `>=`. El informe reportó 405 pruebas en verde y 27 mutaciones plantadas, sin
  advertir el problema en el umbral.
- **3. Cómo se sospechó:** el verificador comparó ∂NLL/∂k con mpmath a ambos lados del umbral y en el umbral exacto.
- **4. Evidencia:** `sh alucinaciones/evidencias/AN-2/verificar.sh` (código congelado) termina en «-> DEFECTO»: con y = μ = 2500 el gradiente
  es −2,6856e-02 y el exacto −1,0000e-05; con (60, 50) y (8000, 5000) sale con el signo contrario. La sesión orquestadora lo reprodujo contra
  diferencias finitas. Causa medida: `clamp(min=U)` tiene derivada 0 en k = U en torch 2.15.
- **5. Corrección:** entrada segura y resultado elegidos con la misma condición vía `torch.where`; 30 casos de prueba en el umbral y sus
  vecinos (6 en rojo antes, 0 después); `verificar_umbral.py` con el código corregido da «-> correcto».
- **6. Lección aprendida:** si una fórmula cambia de rama, el gradiente se prueba en la frontera exacta; que el valor sea correcto y el
  gradiente sea finito no prueba que el gradiente sea correcto.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: , pendiente de confirmación definitiva de Andrés. <!-- revisar: Andrés -->
- **7. Explicación:** Para que la pérdida de la binomial negativa no se vuelva inestable cuando la dispersión k es muy grande, el código cambia de fórmula (aproximación de Stirling) a partir de k = 1e4. La IA hizo ese cambio con `k.clamp(min=U)`. El valor de la pérdida quedaba bien, pero en PyTorch la derivada de `clamp` justo en k = U es 0, así que el **gradiente** que usa backpropagation quedaba mal. En algunos casos salía incluso con el **signo contrario**. El implementador reportó 405 pruebas en verde y 27 mutaciones plantadas: ninguna probaba el gradiente en la frontera. <!-- Decidido por Andrés (1-dic): 405 pruebas y 27 mutaciones se atribuyen al informe del implementador; no constan en la evidencia. -->
- **8. Justificación de la decisión:** Se comparó ∂NLL/∂k con un cálculo de alta precisión (mpmath) y con diferencias finitas. Con y = μ = 2 500, el gradiente de la IA era −2,6856e-02 y el exacto −1,0000e-05. Con (60, 50) y (8 000, 5 000) el signo salía invertido. Un gradiente con el signo invertido empuja al optimizador en la dirección equivocada: es un error de entrenamiento, no de presentación. Por eso su impacto es alto aunque ocurra solo en una región. La categoría es Código y no Matemáticas porque la fórmula era correcta; lo que fallaba era su implementación con autograd. <!-- Decidido por Andrés (1-dic): el gradiente usa la forma del registro (−2,6856e-02 / −1,0000e-05; evidencia −2.685645e-02 y −1.000030e-05, `verificar_umbral.txt`). -->
- **9. Decisión del consolidador:** **CONFIRMADO.** Se cambió a `torch.where` con la misma condición para la entrada y para el resultado, y se agregaron 30 casos de prueba en el umbral y sus vecinos: 6 fallaban antes de corregir y 0 después. Lección para el blog: cuando una fórmula tiene ramas, el gradiente se prueba en la frontera exacta. Que el valor sea correcto y el gradiente sea finito no prueba que el gradiente sea correcto. <!-- Decidido por Andrés (1-dic): «6 antes, 0 después (30 casos)» se atribuye al informe del implementador; no consta en la evidencia de AN-2. -->

### H-?? (AN-2, menores) — Afirmaciones falsas en docstrings
- **Módulo / categoría / quién lo encontró:** M1 / **Matemáticas** (menores) / `verificador-matematico` (Opus). Dirige: Andrés.
- **1. Prompt literal:** (a) y (b) `alucinaciones/prompts/AN-2a.md`; (c) `alucinaciones/prompts/AN-1a.md` (pedía documentar el 2 y que es una
  aproximación).
- **2. Respuesta relevante de la IA:** (a) «Entradas float64: ≤ 1e-11»; (b) la resta de lgamma «pierde todas las cifras» desde k ≥ 1e4 (commit
  `128f1e6`); (c) «los cambios de media (festivos, tendencia, cambio de régimen) la suben» (commit `e448da8`, `diagnostico_dispersion`).
- **3. Cómo se sospechó:** el verificador comprobó cada afirmación numérica del docstring.
- **4. Evidencia:** `alucinaciones/evidencias/AN-2/02_umbral_y_afirmaciones.txt` ((a) 1,19e-11; (b) error relativo 7,6e-12 en k = 1e4) y
  `03_pinball_tasa_cuantiles_A3.txt` ((c) con tendencia lineal la razón es 1,000 ± 0,003).
- **5. Corrección:** los tres docstrings (AN-2b). La cota medida pasó a 1,4e-11.
- **6. Lección aprendida:** una cota escrita como «≤» debe ser un máximo medido con su rejilla, o una demostración.
- **Estado:** candidatos menores, pendientes de Andrés.

<!-- Copiados de docs/investigacion/CA-10_verificacion.md §5 (cazador-alucinaciones, 29-nov). H-CA10-1 lo confirmó por separado el verificador-matematico (media 0,152 con ruido blanco). -->
### H-?? (CA-10, H-CA10-1) — «Con ruido blanco la fuerza anual daría ~0,4» y «el componente anual es periódico» (MSTL de M1)
- **Módulo / categoría / quién lo encontró:** M1 / **Matemáticas** (Andrés decide si va en Código, porque el error está en un
  comentario de código que el blog repite) / cazador-alucinaciones (Opus), verificación CA-10, 29-nov-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-4a.md` (analista-experimentos, Sonnet, 26-nov-2026: «descomposición STL o MSTL
  con periodos 7 y 365 … justifica cómo los tratas») y `alucinaciones/prompts/CA-4b.md` (correcciones de la misma tarea). El
  comentario entró en el commit `3a1c6ee` (26-nov-2026), que reúne las dos corridas. Ningún prompt guardado dicta «0,4»,
  «periódico» ni `seasonal_deg` (búsqueda en `alucinaciones/prompts/`). **Falta confirmar con Camila cuál de las dos corridas lo
  escribió y si la orquestadora lo editó**: no hay respuesta guardada de CA-4. El redactor de CA-10a (`CA-10a.md`) lo copió al blog
  atribuyéndolo («según el comentario de `eda.descomposicion`»).
- **2. Respuesta relevante de la IA:** docstring de `eda.descomposicion` (`src/m1_demanda/eda.py:349-353`): «El componente anual es
  PERIÓDICO (`VENTANAS_MSTL`, grado 0) … la "fuerza anual" sale sesgada hacia arriba (con ruido blanco y sin ciclo anual, ~0,4)».
  En el blog: `03-m1-datos-descriptivo.md:361-362` («El componente anual se estima como periódico»), `:374-376` («con ruido blanco
  y sin ciclo anual daría cerca de 0,4») y los pies de figura `:396` y `:402` («El componente anual es periódico»).
- **3. Cómo se sospechó:** el «~0,4» es justo la cuenta teórica para un componente periódico **sin** pesos robustos
  (1 − (1 − 1/2,6) ≈ 0,38), pero la llamada usa `robust=True`. Una media periódica de 2–3 puntos tampoco debería dar una fuerza
  anual de 0,84 en una sola ruta.
- **4. Evidencia:** `alucinaciones/evidencias/CA-10/experimento_mstl_ruido.py` → `experimento_mstl_ruido_salida.txt`
  (statsmodels 0.15.0). Reproduce la llamada exacta (periodos 7 y 365, `windows=(11, 100001)`, `iterate=2`, `seasonal_deg=0`)
  sobre ruido blanco de 944 días, con 20 semillas:
  - con `robust=True` (la del código), la fuerza anual media es **0,154** (entre 0,073 y 0,216);
  - con `robust=False`, es 0,390 (entre 0,333 y 0,436): el «~0,4» vale solo sin pesos robustos;
  - en los datos reales, el componente anual guardado (`descomposicion.parquet`) **no es periódico en 5 de 6 rutas**:
    max|a(t) − a(t + 365)| llega a 8,176 en log(1 + y) en Sogamoso→Bogotá;
  - el 2023-05-21 de esa ruta (0 pasajeros con 214 despachos, marcado como anómalo) quedó **dentro del componente anual**
    (anual = −8,195, residuo ≈ −0,01), mientras el mismo día de 2022 vale −0,019;
  - si se quitan los días en que el componente anual se aparta de su valor del año anterior o siguiente, la fuerza anual de
    Sogamoso→Bogotá baja de **0,836 a 0,377**. En las demás rutas el efecto es menor (por ejemplo, Bogotá→Cali pasa de 0,487 a
    0,427). Solo 11001-15759, la única ruta sin anómalos en la ventana, queda exactamente periódica;
  - un STL simple sobre la misma entrada, con `seasonal_deg=0` y `robust=False`, da un componente periódico; con `robust=True`, no.
    La periodicidad se rompe por los pesos robustos.
- **5. Corrección:**
  - en `eda.py` y en el blog, cambiar «~0,4» por «con ruido blanco y esta configuración (robusta), ~0,15; sin pesos robustos,
    ~0,4»;
  - quitar «periódico», o reportar que con pesos robustos el componente anual absorbe días atípicos;
  - leer la fuerza anual de 0,84 de Sogamoso→Bogotá como efecto de un día atípico (2023-05-21), no como estacionalidad;
  - opciones para el código: tratar los días marcados como faltantes antes de MSTL, como ya se hace con `sin_registro`, o usar
    `robust=False` con el periodo anual;
  - regenerar `descomposicion_resumen.csv` y la tabla m1-descomposicion. La conclusión cualitativa del blog («no leer la fuerza
    anual como estacionalidad confirmada») sigue en pie, pero por otra razón.
- **6. Lección aprendida:** una cifra de referencia («con ruido blanco daría X») es una afirmación empírica, y sale de correr la
  misma llamada, con los mismos parámetros, sobre ruido. Lo mismo vale para una propiedad («periódico»): se comprueba sobre la
  salida (a(t) = a(t + 365)), no se deduce de los parámetros. Los pesos robustos de STL cambian ambas cosas.
- **Estado:** candidato. Prompt identificado (CA-4a/CA-4b), falta confirmar la corrida. Lo numera y decide Andrés.

### H-?? (JJ-9) — «El 0,147 es el δ de Cliff que corresponde a un d de Cohen de 0,20 entre dos distribuciones normales» (es la no superposición U1, no el δ)
- **Módulo / categoría / quién lo encontró:** M3 / **Matemáticas** (con arista de Bibliografía: la cita a Romano et al. respalda la
  frase, pero la frase es falsa; la fuente comete el error y la IA lo dio por hecho) / `cazador-alucinaciones` (Opus) en R2 de JJ-9.
  Dirige: Juan José.
- **1. Prompt literal:** `alucinaciones/prompts/JJ-8-9-investigador-fuentes-A.md` (investigador-fuentes, Sonnet, punto 3: «confirma
  que el umbral 0,147 aparece en él») y `alucinaciones/prompts/JJ-8-9.md` (sesión orquestadora, Opus, paso B3: reemplazar las marcas
  `TODO(cita)` por las claves verificadas).
- **2. Respuesta relevante de la IA:** el investigador escribió en `docs/investigacion/JJ-9_verificacion_bibliografia.md` (l. 112-113
  y 599-602): «0,147 / 0,33 / 0,474 no son umbrales empíricos propios de Romano et al.: son la equivalencia de los d de Cohen
  (0,20 / 0,50 / 0,80) bajo dos normales. Conviene redactarlo así.»; la orquestadora lo pasó al blog
  (`blog/secciones/07-m3-recomendacion.md`, l. 263-264, árbol de trabajo sin commit): «El 0,147 es el δ de Cliff que corresponde a
  un d de Cohen de 0,20 entre dos distribuciones normales [@romano2006]». Copia con SHA-256 en
  `alucinaciones/evidencias/JJ-9/romano_salida_ia.txt`.
- **3. Cómo se sospechó:** el δ de Cliff de dos normales tiene forma cerrada, δ = P(X > Y) − P(X < Y) = 2Φ(d/√2) − 1; para d = 0,20
  da ≈ 0,11, no 0,147. Además Romano et al. dicen que el puente sale de la «non-overlap» de Cohen (1988), que es otra medida.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-9/r2_romano_delta.py` → `r2_romano_delta_salida.txt` (forma cerrada y Monte Carlo
  con 2 000 000 de pares, semilla 2026): d = 0,20 → δ exacto 0,1125 (MC 0,1131), U1 = 0,1476; d = 0,50 → δ 0,2763, U1 0,3297;
  d = 0,80 → δ 0,4284, U1 0,4743. Los tres valores de Romano (0,147 / 0,33 / 0,474) coinciden con U1 = (2Φ(d/2) − 1)/Φ(d/2), no con
  el δ. El δ exacto vale 0,147 con d ≈ 0,262. Texto primario: `alucinaciones/evidencias/JJ-9/romano2006_fragmentos.txt` (pp. 14–15).
  Límite: no se consultó el libro de Cohen (1988); la identificación con U1 es por la fórmula, no por su tabla.
- **5. Corrección (propuesta; la aplica Juan José):** en el blog 07, «El 0,147 es el corte entre efecto despreciable y pequeño que
  proponen @romano2006, quienes lo derivan de la no superposición de dos normales con un d de Cohen de 0,20 (para ese d, el δ de
  Cliff exacto sería ≈ 0,11)»; y en `JJ-9_verificacion_bibliografia.md` §3, la misma precisión. El umbral sigue siendo una
  convención declarada; ningún veredicto cambia.
- **6. Lección aprendida:** citar una fuente no verifica la afirmación matemática que hace la fuente. Cuando una cita trae una
  equivalencia con forma cerrada («corresponde a … bajo dos normales»), se recalcula antes de escribirla como hecho.
- **Estado:** candidato. Lo numera y decide Andrés.

### H-08 — Título inexistente en `mineducacion2021`: «Calendarios académicos de las entidades territoriales certificadas, años lectivos 2021 a 2024»
- **Módulo / categoría / quién lo encontró:** M1 / **Bibliografía** (menor: título de la referencia que no existe en la fuente,
  y sin año aunque la página lo declara) / lo detectó el `investigador-fuentes` (Sonnet) en JJ-9 parte B (§1.12 y §5.3); lo
  confirmó el `cazador-alucinaciones` (Opus) en R2. Dirige: Camila (dueña de la sección 03); registro desde JJ-9.
- **1. Prompt literal:** `alucinaciones/prompts/CA-10c.md` (redactor-tecnico, Sonnet, 29-nov), punto 5: «Agrega entradas al `.bib`
  **solo** con los datos y URL que están en `data/fuentes.md` y `docs/investigacion/CA-1_*.md`».
- **2. Respuesta relevante de la IA:** commit `d2867a6` (`blog/references.bib`): `@misc{mineducacion2021, … title = {Calendarios
  académicos de las entidades territoriales certificadas, años lectivos 2021 a 2024}, …}`, sin `year`.
- **3. Cómo se sospechó:** el título no aparece en `data/fuentes.md` ni en `CA-1_fuentes_calendario.md` (que solo dan las URL); al
  abrir las páginas, ninguna se llama así.
- **4. Evidencia:** `alucinaciones/evidencias/JJ-9/mineducacion_divipola.txt` (consulta del 2026-11-30): las cuatro URL responden
  200 con los títulos «Calendario Académico 2021», «Calendario Académico 2022», «Calendario Académico 2023» y «Calendario Escolar»,
  las cuatro con «Actualizado: 08 de marzo de 2024»; la cadena «años lectivos 2021 a 2024» aparece 0 veces en su HTML. Coincide con
  `docs/investigacion/JJ-9_verificacion_bibliografia_parteB.md` §1.12.
- **5. Corrección:** ya aplicada en JJ-9 (árbol de trabajo): `title = {Calendario académico 2021}`, `year = {2024}`; queda
  propuesto (parte B) separar las páginas de 2022–2024 en entradas propias.
- **6. Lección aprendida:** una etiqueta descriptiva no es un título: si la fuente no da uno, APA usa una descripción entre
  corchetes; y «solo con los datos de X» obliga a que cada campo se pueda señalar en X.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: . Lo numera y decide Andrés. <!-- revisar: Andrés -->
- **7. Explicación:** El redactor tenía que crear la referencia «solo con los datos de `data/fuentes.md`», que daba únicamente las URL. Inventó un título de apariencia oficial («Calendarios académicos de las entidades territoriales certificadas, años lectivos 2021 a 2024») que no aparece en ninguna de las páginas, y no puso el año.
- **8. Justificación de la decisión:** Se abrieron las cuatro URL. Sus títulos reales son «Calendario Académico 2021», «2022», «2023» y «Calendario Escolar», todas con «Actualizado: 08 de marzo de 2024», y la cadena inventada aparece 0 veces en el HTML. El impacto es bajo-medio: la fuente existe y la URL es correcta, pero el enunciado penaliza las referencias con datos equivocados, y es el **único hallazgo de Bibliografía con evidencia completa**. Los de Bergsma, Hu y Rendle resultaron correctos al verificarlos, y eso también se reporta. Sin este hallazgo la categoría quedaría vacía, aunque ya se cumplan las 3 categorías mínimas.
- **9. Decisión del consolidador:** **CONFIRMADO como hallazgo menor.** Se corrigió a `title = {Calendario académico 2021}`, `year = {2024}`. Lección: una etiqueta descriptiva no es un título; si la fuente no da uno, APA usa una descripción entre corchetes. Una instrucción «solo con los datos de X» obliga a que cada campo se pueda señalar en X.

### H-?? (JJ-9) — Año 2024 en la cita APA del DIVIPOLA (`dane2024`): el conjunto se publicó el 24-ene-2025
- **Módulo / categoría / quién lo encontró:** M1 / **Bibliografía** (menor y discutible: año de la referencia) / lo detectó el
  `investigador-fuentes` (Sonnet) en JJ-9 parte B (§1.2 y §5.1); lo confirmó el `cazador-alucinaciones` (Opus) en R2. Dirige: Daniel.
- **1. Prompt literal:** `alucinaciones/prompts/DA-2a.md` (investigador-fuentes, Sonnet, 24-nov): «Nada de memoria: todo dato con
  URL abierta por ti … y citas APA 7».
- **2. Respuesta relevante de la IA:** `docs/investigacion/DA-2_fuentes_m1.md` §6 (commit `8ceed418`): «Departamento Administrativo
  Nacional de Estadística. (2024). *DIVIPOLA- Códigos municipios* [Conjunto de datos; actualización a corte 30 de diciembre de
  2024]…», mientras la tabla del mismo informe (§ DIVIPOLA) dice «Publicado / filas actualizadas | 2025-01-24 / 2025-01-24». DA-5
  (commit `53d1360e`) copió `year = {2024}` al `.bib`.
- **3. Cómo se sospechó:** contradicción interna del informe y criterio distinto al de `supertransporte2026` (año de la
  actualización de las filas, 2026).
- **4. Evidencia:** `alucinaciones/evidencias/JJ-9/mineducacion_divipola.txt`, API `https://www.datos.gov.co/api/views/gdxc-w37w.json`
  (2026-11-30): `publicationDate` = 2025-01-24T20:13:44Z, `rowsUpdatedAt` = 2025-01-24T20:44:32Z, `description` «Actualización a
  corte 30 diciembre 2024». Límite: es una elección entre el año del corte y el de la publicación; el error es usar el corte
  contra el criterio de la otra entrada y contra el propio dato de publicación.
- **5. Corrección:** ya aplicada en JJ-9: `year = {2025}` con el corte en `note`; la clave se conserva.
- **6. Lección aprendida:** el año de una referencia es el de la publicación de la versión consultada, no el periodo que
  cubren los datos; y un mismo criterio para todas las entradas de un tipo.
- **Estado:** candidato menor (discutible). Lo numera y decide Andrés.

### H-?? (CA-6b) — «ocupación, horas de operación y capacidad entran como un solo cociente en (2)–(4)» (sensibilidad de M1)
- **Módulo / categoría / quién lo encontró:** M1 / **Matemáticas** (menor) / verificador-matematico (Opus), verificación de
  CA-6b, 1-dic-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-6b.md` (analista-experimentos, Sonnet, D6: «indica el parámetro más
  influyente»). El prompt no dice nada sobre por qué empatan los parámetros.
- **2. Respuesta relevante de la IA:** reporte final del analista (no quedó en archivos del repo): «Parámetro más influyente:
  `ocupacion_objetivo` … empata con `horas_operacion_h` y `capacidad_pasajeros` … Los tres entran como un solo cociente en las
  ecuaciones (2)–(4)». La orquestadora lo repitió a Camila en el chat («porque los tres entran en la misma división») sin verificarlo.
- **3. Cómo se sospechó:** las horas H entran en (3) (vueltas = H/T) y no en (2); entre (2) y (4) hay un redondeo hacia arriba, así
  que H no puede combinarse con cap_ef·ρ_r en un mismo cociente.
- **4. Evidencia:** `alucinaciones/evidencias/CA-6b/v4.py` (+ `v2.py`; corre desde el scratchpad del verificador, que guardaba
  los parámetros resueltos en un pickle) → `v4_salida.txt`. Vehículos con horas ±10 %: ⌈⌈x⌉·T/(H(1+v))⌉; con ocupación:
  ⌈⌈x/(1+v)⌉·T/H⌉. Difieren en ±1 vehículo en 20 de 90 días-corredor (−10 %) y 18 de 90 (+10 %) (p. ej., Bogotá–Sogamoso
  2023-12-03 a −10 %: 103 frente a 104); los máximos por corredor coinciden (128/136/51 y 105/112/42) por casualidad.
  Ocupación y capacidad sí empatan por identidad (despachos dependen de cap_ef·ρ_r; el tope min(1,·) no actúa).
- **5. Corrección:** nota en `resumen.json` (`parametro_mas_influyente.nota`) y en el blog 05: ocupación = capacidad por identidad;
  las horas solo coinciden en los máximos de vehículos y dan 0 % en conductores.
- **6. Lección aprendida:** un empate numérico no prueba una equivalencia algebraica; comprobarlo día a día (o con otra
  variación) antes de explicarlo. La orquestadora no debe repetir la explicación de un agente sin verificarla.
- **Estado:** candidato.

### H-?? (CA-10d) — «El +10 % del tiempo de ciclo deja el ciclo de Bogotá–Cali en exactamente 2t» (blog 05)
- **Módulo / categoría / quién lo encontró:** M1 / **Matemáticas** (media-baja) / cazador-alucinaciones (Opus), verificación de
  CA-10d, 1-dic-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-10d.md` (redactor-tecnico, Sonnet), precisión 3: «El +10 % del **recorrido**
  deja el ciclo de Bogotá–Cali en exactamente 2t». El prompt estaba bien.
- **2. Respuesta relevante de la IA:** `blog/secciones/05-m1-operacion.md` (versión del redactor, líneas ~403–404): «El +10 % del
  tiempo de ciclo deja el ciclo de Bogotá–Cali en exactamente 2t (sin alistamiento)».
- **3. Cómo se sospechó:** subir el ciclo lo aleja de 2t, no lo iguala.
- **4. Evidencia:** `alucinaciones/evidencias/CA-10d/ver.py` → `ver_salida.txt`: con +10 % en el ciclo, T = 24,2 h > 2t = 20 h;
  con +10 % en el recorrido, t = 11 h y 2t = 22 h = T (configs/m1/operacion.yaml: ciclo 22 h, recorrido 10 h).
- **5. Corrección:** el blog dice ahora «el +10 % del tiempo de recorrido deja el ciclo de Bogotá–Cali (22 h) en exactamente
  2t = 22 h, sin alistamiento».
- **6. Lección aprendida:** al reescribir una precisión del prompt, conservar la variable exacta; el verificador debe contrastar
  frase por frase con el prompt y con la config.
- **Estado:** candidato.

### H-?? (CA-10d) — «TOTAL sobreestima la flota simultánea si los picos no coinciden (23-dic, 30-dic, 9-dic)» (blog 05)
- **Módulo / categoría / quién lo encontró:** M1 / **Matemáticas** (menor) / cazador-alucinaciones (Opus), verificación de
  CA-10d, 1-dic-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-10d.md` (redactor-tecnico, Sonnet): «TOTAL = suma de los máximos por corredor:
  sobreestima la flota simultánea si los picos no coinciden». No daba fechas.
- **2. Respuesta relevante de la IA:** pie de la tabla `m1-flota-30d` del blog 05: «sobreestima la flota simultánea si los picos no
  coinciden (el de Bogotá–Sogamoso es el 23-dic, el de Bogotá–Cali el 30-dic y el de Pasto–Ipiales el 9-dic en q0,9)», lo que
  sugiere picos en días distintos.
- **3. Cómo se sospechó:** con máximos repetidos, la fecha «del pico» no es única.
- **4. Evidencia:** `alucinaciones/evidencias/CA-10d/ver_salida.txt` (líneas 48–49) y `results/data/m1/negocio/flota_30d.csv`: los
  115 vehículos de Bogotá–Sogamoso se repiten el 23 y el 30-dic; los 46 de Pasto–Ipiales el 9, 15, 22 y 29-dic. El pico
  simultáneo es 283 vehículos y 1 249 conductores el 30-dic (q0,9) frente a 284 y 1 255 de la suma; 213 el 9-dic con el puntual.
- **5. Corrección:** pie reescrito con el pico simultáneo (283 / 1 249) y la sobreestimación de 1 vehículo.
- **6. Lección aprendida:** con argmax, revisar empates antes de citar «la» fecha; cuantificar la advertencia (pico simultáneo) en
  vez de dejarla genérica.
- **Estado:** candidato.

### H-05 — «Nada de prueba decide el veredicto» mientras el MASE de prueba decidía H-M1-8 (veredictos de M1)
- **Módulo / categoría / quién lo encontró:** M1 / **Código** (Conceptos; moderada) / cazador-alucinaciones (Opus), verificación de
  CA-10e, 1-dic-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-10e.md` (analista-experimentos, Sonnet). **El origen es una contradicción del
  prompt de la orquestadora:** la línea 23 pone el «MASE de prueba por ruta» como evidencia (b) de H-M1-8, y las líneas 27–28
  dicen «Nada de prueba entra en (b) salvo como contraste rotulado».
- **2. Respuesta relevante de la IA:** `src/m1_demanda/veredictos.py` (versión del analista, docstring, línea 28: la prueba «no
  cambia el veredicto») y el blog 03, sección 7 (línea ~594: «Nada de prueba decide»). Pero `combinar()` sí usaba el estado de (b)
  de H-M1-8, calculado con el MASE de prueba de `results/data/m1/summary.json`.
- **3. Cómo se sospechó:** el verificador leyó qué entradas recibe `combinar()` y no solo el docstring.
- **4. Evidencia:** `alucinaciones/evidencias/CA-10e/ca10e_h8_prueba_decide.py` → `.out`: con datos reales, (b) = apoya → confirmada;
  al cambiar en memoria SOLO el MASE de prueba de 52001-52356 a 9,9, (b) = mixta → **no concluyente**.
- **5. Corrección:** decisión de Camila (1-dic): el MASE de prueba y el contraste de CA-6 salen de la regla y quedan como
  `contexto_prueba` rotulado. El veredicto de H-M1-8 sale de (a), y queda confirmada. `tests/test_veredictos_m1.py` tiene una
  prueba contrafactual: cambiar el MASE de prueba de 5,0 a 0,1 no mueve el veredicto.
- **6. Lección aprendida:** un prompt con dos instrucciones incompatibles produce código que cumple una y un texto que proclama la
  otra. Una regla del tipo «X no decide» se prueba con un contrafactual sobre X, no leyendo el docstring.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). <!-- revisar: Andrés -->
- **7. Explicación:** Los veredictos de las hipótesis de M1 deben salir de la evidencia del análisis, no de la prueba. El docstring del código y el blog 03 decían «nada de prueba decide», pero la función `combinar()` sí leía el MASE de prueba para H-M1-8. El texto y el código decían cosas opuestas. El origen fue una contradicción en el prompt de la orquestadora: una línea ponía el MASE de prueba como evidencia y otra decía que la prueba no entraba.
- **8. Justificación de la decisión:** Se demostró con un **contrafactual**: con los datos reales H-M1-8 sale confirmada, y al cambiar en memoria solo el MASE de prueba de una ruta (a 9,9) pasa a «no concluyente». Si cambiar la prueba cambia el veredicto, la prueba decide, diga lo que diga el docstring. Es Código porque el defecto está en lo que la función hace; el impacto es medio-alto porque toca la plantilla común del análisis descriptivo y la regla de no usar la prueba.
- **9. Decisión del consolidador:** **CONFIRMADO.** Camila (1-dic) sacó el MASE de prueba de la regla y lo dejó como `contexto_prueba` rotulado. H-M1-8 sigue confirmada, ahora por la evidencia correcta, y una prueba contrafactual (cambiar el MASE de prueba de 5,0 a 0,1 no mueve el veredicto) evita que vuelva a pasar. Lección: una regla del tipo «X no decide» se prueba cambiando X, no leyendo la documentación.

### H-?? (CA-10e) — H-M1-5 juzgada por el signo aislado de `fin_de_anio`, anidada en las vacaciones escolares (veredictos de M1)
- **Módulo / categoría / quién lo encontró:** M1 / **Conceptos** (Matemáticas; moderada) / cazador-alucinaciones (Opus),
  verificación de CA-10e, 1-dic-2026. Dirige: Camila.
- **1. Prompt literal:** `alucinaciones/prompts/CA-10e.md`, línea 20. **La regla la escribió la orquestadora:** «signo del coeficiente
  de la variable de calendario correspondiente en la `regresion_calendario`», sin pedir que se revisara la colinealidad. El
  analista (Sonnet) la aplicó tal cual.
- **2. Respuesta relevante de la IA:** `results/data/m1/eda/veredictos.json` y el blog 03 (primera versión de CA-10e). Para H-M1-5,
  (b) = mixta porque el coeficiente de `fin_de_anio` es positivo en 4 rutas y negativo en 2 (−0,021 y −0,016), así que H-M1-5
  quedó «no concluyente». El blog lo atribuía a que las medias recientes «pueden absorber diciembre (no se verificó)».
- **3. Cómo se sospechó:** diciembre está dentro de las vacaciones escolares, así que un coeficiente parcial de `fin_de_anio`
  mide el efecto ADICIONAL sobre vacaciones, no el de fin de año.
- **4. Evidencia:** `alucinaciones/evidencias/CA-10e/ca10e_colinealidad.py` → `.out` y `ca10e_recalculo.out`. En train,
  `fin_de_anio` cae dentro de vacaciones en 59 de 59 días en 4 ciudades y en 57 de 59 en Cali (correlación 0,60). El efecto total
  vacaciones + fin_de_anio es positivo en las 6 rutas (+0,03 a +0,23). Sin la columna de vacaciones, `fin_de_anio` sale positivo en
  las 6 (+0,026 a +0,193). La causa dominante es el anidamiento, no las medias recientes.
- **5. Corrección:** decisión de Camila (1-dic): (b) de H-M1-5 = efecto total vacaciones + fin_de_anio, con lo que queda
  **confirmada**. El blog explica la colinealidad, y los coeficientes se presentan como efectos parciales sobre log1p, condicionados
  y sin error estándar válido.
- **6. Lección aprendida:** antes de leer el signo de un coeficiente como «el efecto» de una variable, revisar si está anidada o
  correlacionada con otras (tabla de co-ocurrencia en train) y leer la combinación que corresponde al enunciado.
### H-?? (JO-7) — Docstring de `redes.py:5` dice que los mapas son «la última capa convolucional, tras su ReLU» (en la CNN propia son la salida del último maxpool)
- **Módulo / categoría / quién lo encontró:** M2 / **Código** (también Conceptos), menor / `verificador-matematico` (Opus), en JO-7.
  Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-5-implementador.md` (línea 29-30 pide «mapas de la última conv»), que es el
  candidato más probable; `TODO(dato-faltante)`: no hay respuesta guardada de JO-5 que permita confirmar cuál prompt generó la
  línea exacta del docstring.
- **2. Respuesta relevante de la IA:** docstring de `src/m2_conduccion/redes.py:5`, introducido en el commit `0ad3fc1` (JO-5;
  `git log -S"tras su ReLU"`). Texto exacto en `269472e^`: «mapas = extractor(x) ∈ R^{B×C×h×w}          (activaciones de la
  ÚLTIMA capa convolucional, tras su ReLU)».
- **3. Cómo se sospechó:** al verificar la equivalencia CAM ≡ Grad-CAM de JO-7, el tensor que entra al GAP de la CNN propia no es
  el de una ReLU sino el del maxpool que la sigue.
- **4. Evidencia:** contradicción interna con las l.14-15 del mismo archivo («Los mapas son la salida del último bloque, ya con su
  maxpool») y con `CNNPropia.mapas()`.
- **5. Corrección:** commit `269472e`.
- **6. Lección aprendida:** en una red con GAP, lo que importa es el tensor que entra al GAP; los docstrings deben decir
  exactamente cuál es.
- **Estado:** candidato.

### H-04 — JO-7 D1: «mejor modelo = el de mayor media de F1 macro de PRUEBA» (la selección debe hacerse con validación)
- **Módulo / categoría / quién lo encontró:** M2 / **Conceptos** (fuga de información en la selección de modelo), menor /
  `auditor-fugas` (Opus), en JO-8. Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-7.md`, mensaje 4 («dale», aprueba D1–D6 «propuestos por la sesión
  principal») y paso 3 del prompt a `implementador-experto` («Evaluación del mejor modelo (ajuste fino; D1)»).
- **2. Respuesta relevante de la IA:** D1 de `docs/spec/partes/jose.md` §3.4 redactado por la sesión principal (Opus): «Mejor
  modelo = ajuste fino (por la media de F1 macro de prueba de las 30 semillas, no por la semilla 0)», y su implementación en
  `src/m2_conduccion/interpretabilidad.py::_cargar_modelos` (comparaba con `summary.json`, que solo tiene métricas de prueba).
- **3. Cómo se sospechó:** al auditar la fuga de JO-8, cuyo umbral se alimenta del «mejor modelo» de JO-7.
- **4. Evidencia:** `alucinaciones/prompts/JO-8-auditor-fugas.md` y la prueba contrafactual
  `tests/test_alertas_m2.py::test_fuga_el_mejor_modelo_tambien_gana_por_validacion`: por validación gana el mismo modelo
  (ajuste fino 0,8155; logística 0,5295; CNN propia 0,4410), así que el efecto fue nulo.
- **5. Corrección:** JO-8 D12(c) [DECIDIDO, José, 30-nov]: D1 pasa a la media de F1 macro de validación;
  `interpretabilidad.medias_validacion` y pruebas en `tests/test_interpretabilidad_m2.py` (`alucinaciones/prompts/JO-8-implementador.md`).
- **6. Lección aprendida:** «mejor modelo» es una decisión de selección y va con validación aunque las 30 semillas de prueba se
  reporten; el revisor-spec y el verificador de JO-7 no lo detectaron porque D1 venía [DECIDIDO]: auditar la fuga también de
  las decisiones aprobadas.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). <!-- revisar: Andrés -->
- **7. Explicación:** El conjunto de prueba sirve para **medir** al final, una sola vez. Si se usa para **elegir** (el modelo, un umbral, una época), deja de ser una medición independiente y el resultado sale optimista. La sesión principal propuso escoger el «mejor modelo» de M2 por la media de F1 macro de prueba de las 30 semillas, y ese modelo alimentaba después el umbral de alertas de JO-8.
- **8. Justificación de la decisión:** Es una confusión conceptual entre evaluar y seleccionar, que es justo lo que el enunciado llama fuga de información. Su impacto **real fue nulo**, y hay que decirlo así: por validación gana el mismo modelo (ajuste fino 0,8155, logística 0,5295, CNN propia 0,4410). La prueba contrafactual lo demuestra. Aun así se confirma, porque el error es genuino y tiene evidencia, y porque el registro muestra algo valioso: el revisor-spec y el verificador no lo vieron porque la decisión venía marcada como [DECIDIDO]. Lo detectó el auditor de fugas de la tarea siguiente. <!-- Decidido por Andrés (1-dic): el impacto de H-04 se presenta como «conceptual; efecto nulo en los resultados» (la selección decía «Alto (conceptual; efecto nulo)»; el registro lo clasificaba como «menor»). -->
- **9. Decisión del consolidador:** **CONFIRMADO, con impacto declarado como nulo en los resultados.** D1 pasó a usar la media de validación (JO-8 D12(c)) y quedó una prueba que lo vigila. Lección: también se audita la fuga en las decisiones ya aprobadas.

### H-?? (JO-9) — «`models/m2/ajuste_fino.pt` se obtiene con `scripts/descargar_pesos_m2.py`»
- **Módulo / categoría / quién lo encontró:** M2 / **Datos/Código**, menor / `implementador` (Sonnet), en JO-9. Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-9-implementador-4.md`, punto 3.
- **2. Respuesta relevante de la IA:** el orquestador escribió en el encargo que `models/m2/ajuste_fino.pt` se obtiene con
  `scripts/descargar_pesos_m2.py`; ese script solo trae los pesos ImageNet de ResNet-18; `ajuste_fino.pt` lo escribe JO-6 y
  está versionado.
- **3. Cómo se sospechó:** el implementador comparó el encargo con el script.
- **4. Evidencia:** `alucinaciones/prompts/JO-9-implementador-4.md` punto 3 y `scripts/descargar_pesos_m2.py` l. 5 y 35-39.
- **Estado:** candidato.

### H-?? (JO-10) — «el conjunto de M2 se llama “Driver Distraction (Mendeley)”»
- **Módulo / categoría / quién lo encontró:** M2 / **Datos**, menor / `implementador` (Sonnet) lo escribió en JO-10 (parte 3);
  lo detectaron la sesión principal y `revisor-spec`. Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-10-implementador-5.md` (no menciona el nombre del conjunto).
- **2. Respuesta relevante de la IA:** `src/viz/figs_m2.py` (commit 86366a1 previo a la corrección) definía
  `PIE_FUENTE = "Datos: Driver Distraction (Mendeley), …"` en el pie de las figuras de curvas, búsqueda y cajas; el reporte
  dijo que el nombre venía de MEMORIA.
- **3. Cómo se sospechó:** la sesión principal buscó el rótulo en el código y lo contrastó con la ficha; `revisor-spec` lo
  marcó como bloqueante por su cuenta.
- **4. Evidencia:** `results/data/m2/eda/ficha.json`, campo `fuente`: «Multi-Class Driver Behavior Image Dataset (Mendeley
  Data), versión 1»; «Driver Distraction» no aparece en MEMORIA ni en la ficha.
- **5. Corrección:** `pie_fuente()` lee el nombre de la ficha; prueba en `tests/test_figuras_modelos_m2.py` que lo fija y
  prohíbe «Driver Distraction».
- **6. Lección aprendida:** todo rótulo de fuente en una figura se lee de la ficha, no se escribe a mano.
- **Estado:** candidato.

### H-?? (JO-11) — «14 de las 17 no detectadas que el modelo toma por giro son de other_activities y 3 de texting_phone»
- **Módulo / categoría / quién lo encontró:** M2 / **Matemáticas/Conceptos**, menor / `redactor-tecnico` (Sonnet) lo escribió en JO-11;
  lo detectó `verificador-matematico` (Opus). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-11-redactor-tecnico.md`.
- **2. Respuesta relevante de la IA:** el desglose «14 de `other_activities` y 3 de `texting_phone`» se atribuyó a las 17 no
  detectadas que el modelo toma por giro; es el desglose de TODAS las no detectadas.
- **3. Cómo se sospechó:** el verificador recontó desde las predicciones de prueba.
- **4. Evidencia:** informe del verificador-matematico (JO-11) y `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv`:
  de las 17 no detectadas, el modelo predice `turning` en 7 y `safe_driving` en 10.
- **5. Corrección:** corregido en `dev/jose` (blog 06).
- **6. Lección aprendida:** un desglose se recuenta sobre el subconjunto exacto que la frase nombra.
- **Estado:** candidato.

### H-?? (JO-11) — «74 falsas alarmas alertan solo porque el umbral es bajo»
- **Módulo / categoría / quién lo encontró:** M2 / **Matemáticas**, menor / `redactor-tecnico` (Sonnet); lo detectó
  `verificador-matematico` (Opus). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-11-redactor-tecnico.md`.
- **2. Respuesta relevante de la IA:** las 74 falsas alarmas se describen como alertas que ocurren solo porque el umbral es bajo.
- **3. Cómo se sospechó:** el verificador recalculó P(con alerta) por imagen.
- **4. Evidencia:** informe del verificador-matematico y `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv`: 7 tienen
  P(con alerta) ≥ 0,5; solo 67 dependen del umbral.
- **5. Corrección:** corregido en `dev/jose` (blog 06).
- **6. Lección aprendida:** «solo por el umbral» exige comprobar que la probabilidad queda por debajo del punto de corte natural.
- **Estado:** candidato.

### H-?? (JO-11) — «la validación queda más cerca de prueba pero todavía por encima solo en el ajuste fino»
- **Módulo / categoría / quién lo encontró:** M2 / **Matemáticas**, menor / `redactor-tecnico` (Sonnet); lo detectó
  `verificador-matematico` (Opus). Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-11-redactor-tecnico.md`.
- **2. Respuesta relevante de la IA:** afirmó que la validación queda por encima de la prueba solo en el ajuste fino, y omitió la causa.
- **3. Cómo se sospechó:** el verificador comparó las medias de validación y de prueba de las dos redes.
- **4. Evidencia:** informe del verificador-matematico y `results/data/m2/interpretabilidad/resumen.json` (`medias_validacion_f1_macro`) frente a `results/data/m2/summary.json`: queda por encima en las dos redes (0,441 frente
  a 0,382; 0,8155 frente a 0,735); faltaba la causa: la validación eligió la época.
- **5. Corrección:** corregido en `dev/jose` (blog 06).
- **6. Lección aprendida:** una comparación entre dos modelos se revisa en ambos, no solo en el que motiva la frase.
- **Estado:** candidato.

### H-?? (JO-11) — «la parada temprana actuó en las épocas 1 a 3 en 6 de 30»
- **Módulo / categoría / quién lo encontró:** M2 / **Conceptos**, menor / `redactor-tecnico` (Sonnet); lo detectó
  `verificador-matematico` (Opus). Origen probable en el orquestador. Dirige: José.
- **1. Prompt literal:** `alucinaciones/prompts/JO-11-redactor-tecnico.md`; MEMORIA y el prompt ya decían «paradas en épocas 1–3».
- **2. Respuesta relevante de la IA:** el blog dice que la parada temprana actuó en las épocas 1 a 3 en 6 de 30 corridas.
- **3. Cómo se sospechó:** el verificador leyó la definición de `epoca_parada`.
- **4. Evidencia:** informe del verificador-matematico y `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv` (origen indicado
  en el encargo): `epoca_parada` es la época elegida (la mejor); la parada actúa 5 épocas después (paciencia 5).
- **5. Corrección:** corregido en `dev/jose` (blog 06 y MEMORIA: «mejor época en 1–3 en 6 de 30 corridas»).
- **6. Lección aprendida:** un nombre de campo se lee en su definición antes de usarlo en una frase.
- **Estado:** candidato.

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

### CA-10g (M1, atribución de la regla de N* a McNaughton, 1959) — cazador-alucinaciones (Opus), 2026-12-01
- Prompt: `alucinaciones/prompts/CA-10g-mcnaughton.md`. Afirmación del blog 05: N* = ⌈max(max C_d, ΣC_d/(7 − s))⌉ por la regla envolvente
  de McNaughton (1959), Management Science 6(1):1–12, DOI 10.1287/mnsc.6.1.1.
- Resultado: **atribución correcta.** Crossref confirma los metadatos; arXiv 2210.05543 y 2309.12031 atribuyen a [McNaughton 1959] el
  algoritmo envolvente con T = max{p_max, W/m} (consultados el 1-dic-2026). El texto completo no se pudo leer (INFORMS 403).
- Fórmula: `alucinaciones/evidencias/CA-10g/mcn.py` (200 000 semanas al azar, semilla 0): N* factible y N* − 1 no, 0 fallos.
- Precisión: la correspondencia correcta es día ↔ trabajo, conductor ↔ instante, 7 − s ↔ máquinas (no conductores ↔ máquinas, como
  sugería el prompt de la orquestadora, que lo planteaba como hipótesis). El blog la enuncia así desde el 1-dic.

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

### JJ-10 (M3, discusión y aprendizajes del blog 07, ética y hallazgos) — R3, cazador-alucinaciones (Opus), 2026-11-29
Fuentes locales (sin internet): `results/data/m3/`, `data/processed/m3/`, `models/m3/` (solo lectura), `app/public/model/m3/`,
`alucinaciones/evidencias/` y `alucinaciones/prompts/`. Scripts y salidas en `alucinaciones/evidencias/JJ-10/`. Los 4 errores
encontrados están arriba como «H-?? (JJ-10)»; lo demás salió correcto:
- **Tabla `m3-sintesis`:** las 36 celdas numéricas (NDCG@5 con mejor / peor, Recall@10, cobertura@5, HHI@5, acierto por lugar K = 3,
  parámetros y tiempos de los 4 modelos, y el esperado del azar) coinciden con `summary.json`. **Tabla `m3-mejor-peor`:** 72 de 72
  celdas iguales (`tabla_mejor_peor.py`). **`m3-resultados-grupo`:** las 16 celdas (media, desviación, mejor y peor) de los 4 modelos, incluida la red, y el esperado
  por grupo coinciden con `metricas_por_grupo.json`. **`m3-veredictos-modelado`:** IC, p crudo y ajustado, m = 11, 24/1/5 semillas,
  0,00019, sensibilidad 0,001 → «no concluyente», rangos de H-M3-8 (0,198–0,205; 0,231–0,506), −0,258 [−0,267; −0,248], +0,018
  [0,006; 0,031], y los usuarios con acierto de H-M3-9 (2/0, 29/22, 13/13, 34/49, recontados en el parquet) coinciden con
  `negocio/hipotesis_modelado.json`.
- **Cocientes y diferencias de la discusión:** 52 192 / 7 432 = 7,02; 52 192 / 1 000 = 52; 100,08 / 29,06 = 3,44; / 4,70 = 21,3;
  / 4,53 = 22,1; 38,47 + 61,62 = 100,08 (redondeo); 94,0 % de embeddings (27 456 + 21 615 de 52 192, `arquitectura/red.json`);
  49 y 7 parámetros por interacción; 0,00095 de ventaja en NDCG@5 (recontada por semilla: 24 mayores, 1 igual); 0,0029 / 0,0052 =
  0,55 y 0,0036 / 0,0053 (aritmética correcta; ver el candidato del error estándar); 85,0 % (15 452 de 18 180 pares con un solo
  lugar) y −0,0005; 1,16 y 2,44 lugares; 0,0031 × 606 = 1,9 (es la brecha de la popularidad con el azar en Recall@10; las de los
  demás modelos son de menos de un acierto); 205 / 606 = 33,8 %; 204 / 606 = 33,7 % frente a 198,0; HHI@1 0,2221–0,9901; semillas
  8, 10, 13 y 16 con fracción 1; semilla 0 con 0,3436 y 133 listas; validación 0,01015 y 0,006726 (4 de 326 aciertos@5).
- **Afirmaciones conceptuales:** los 345 fríos tienen el mismo $v_i$ y $b_i$ dentro de su lugar (diferencia máxima 0,0 en
  `destinos.json` de la app; índice 0 = `padding_idx` y filas de $E_I$ iniciadas en cero en `red.py`); tipo, estado y temporada son
  función del lugar (1 valor por lugar); a lo sumo 7 interacciones por destino; 3 combinaciones de 333 usuarios; validación solo con
  usuarios de 3 a 7 interacciones; la proyección 2D forma 5 grupos = 5 lugares (k-medias con 5 grupos: 200/200/200/200/200;
  silueta por lugar 0,76); la factorización no usa atributos; λ ≥ (1 + α)σ_max ⇔ X = Y = 0 único mínimo es exacta para
  interacciones binarias (r_ui ∈ {0, 1}, máximo 1 por par; derivación de `hpo_ensayos.json`, `cota_solucion_nula`, rehecha:
  suficiente por ‖Z‖_* ≤ ½(‖X‖² + ‖Y‖²), necesaria por la dirección del primer vector singular), σ_max = 2,871, cota 5,742,
  λ ≤ 5,0 y 0 ensayos degenerados; «la desviación entre semillas no es el error de la prueba» es correcta como concepto.
- **Las 5 frases que corrigió a mano la sesión principal:** «igual que con la popularidad» (concentración: popularidad y red con
  algún lugar > 1,5 veces su demanda en el 100 % de las semillas; factorización y aleatorio en 0 %) y «como la de la popularidad»
  (lectura de conjunto) son correctas; las tres de «0,55 errores estándar» tienen la aritmética bien pero el supuesto sin declarar
  (candidato arriba).
- **Negocio en la discusión:** 49,9 %, 2,61, Jaipur 0 %; sobrecargas medias 0,25–1,33 y top-5 entero en un lugar en 4 de 5 lugares;
  usuarios nuevos 0,0067–0,0123, error 0,0099, 3 listas, cobertura@10 0,0219 / 0,0674 / 0,0173; campaña 39,4 / 35,0 / 4,4, lift 0,022
  [−0,066; 0,110], predictivo de incrementales [−17; 29]; usuarios 19 y 1 con la misma lista de 5 Taj Mahal; huella `b35cd70b…`
  en todos los JSON de modelado y negocio (no en los de `eda/`, que no dependen de la partición).
- **`docs/aportes/etica_m3.md`:** las 4 citas literales de la fuente («generated for educational and research purposes»,
  «enriched with gender diversity», «CC0: Public Domain …», «This dataset is free to use …») son idénticas a `ficha.json`; la cita
  de la MIT es subcadena exacta de `evidencias/JJ-1b/licencias_fragmentos.md` y es su única condición; CC0 y MIT permiten el uso
  comercial (mismos fragmentos); 0 apariciones de «copyright» en `docs/investigacion/JJ-1_kaggle_metadata.json` (consultado
  2026-11-25 23:16 UTC; propietario `amanmehra23`, creador Aman Mehra, licencia «MIT»); SHA-256 `117e3135…`; 999 / 1 000 / 1 998
  (999 + 999), 0,20 %, 141 sin interacciones; 20 nombres y 20 correos (`diccionario.json`); 3 textos de 333, V 0,043, p 0,884;
  Female 496 y Male 503; 2 y 3 valores de adultos y niños; calificaciones 404/427/386/399/382; 666 de 999 fechas posteriores al
  2024-01-23; descarga manual sin clave de API (`data/fuentes.md`); el preparado se detiene si un SHA-256 no coincide
  (`datos.py`); la prueba de privacidad de `tests/test_export_m3.py` (l. 808) se omite sin los CSV crudos; las tres tablas
  procesadas están versionadas; la red no usa demografía y la búsqueda no la incluye. Tabla de riesgos: 49,9 % y 19,1 %, 99,3 % en
  5 destinos, coberturas 1,6 / 1,8 / 6,8 %, Taj Mahal de 0 % a 100 % (media 25,4 %), usuarios 6 y 3 (0 % de su tipo, 40 % del
  catálogo), grupo de la campaña 185 / 15 / 0 y 47 sin historial, 345 fríos y 205 usuarios: todo coincide.
- **`docs/aportes/hallazgos_m3.md` y adiciones de JJ-10 al registro:** 20 candidatos de M3 (2 + 3 + 2 + 3 + 3 + 5 + 2) y categorías
  8 / 5 / 4 / 3 / 0 correctas; unas 40 referencias a archivo y línea de `prompts/` y `evidencias/`, comprobadas una por una, existen y dicen lo que se les
  atribuye (incluidos los SHA-256 `40c16854…cdae42` y `64fba6e8…96fee8`, el único commit `8d9d283` de `red.py`, `JJ-1b.md` l. 16,
  `JJ-1b-cazador` l. 21, `JJ-4-redactor-tecnico-2.md` l. 24-29, `JJ-6-redactor-tecnico-2.md` l. 10-23, `JJ-6-redactor-tecnico-3.md`
  l. 7-11, `JJ-6-analista-experimentos-4.md` l. 16-19 y `tests/test_juguetes_app.py:92`); los marcadores «[SIN RESPALDO…]» señalan
  faltas reales y no se agregó contenido sin respaldo. Las cifras de las fichas (0,242023, 74,0 %, 1,8 %, 66 de 75, 0,19998,
  [0,000599; 0,046898], 0,203 frente a 0,292, recall de la red por K) coinciden con evidencias y `results/`.
- **2.ª vuelta de R3 (correcciones aplicadas por la sesión principal, 29-nov):** correctas las de los fríos (l. 1181 y 1580), los
  5,9 / 2,4 aciertos (l. 1548), el error estándar con su supuesto y el bootstrap pareado (l. 1519, 1548, 1577 y 1578: 0,55 / 0,0052,
  1,25 / 0,0023 [−0,0020; 0,0069], 1,54 [−0,0012; 0,0078]), la brecha 0,0031 × 606 (l. 1584) y la mitigación de `etica_m3.md`
  (l. 166-168). Quedan: (a) `etica_m3.md` l. 18 y 126 con la redacción que propuso R3, que era falsa (nuevo candidato arriba);
  (b) el comentario `<!-- fuente: … -->` de la l. 1520 dice que el script «lee results/data/m3/semillas/», pero lee
  `results/data/m3/recomendaciones_prueba.parquet` y `data/processed/m3/interacciones.parquet` (imprecisión de trazabilidad en un
  comentario invisible; no se registra como candidato); (c) no bloqueantes: «superan a muchos destinos con entrenamiento» (l. 1181
  y 1581) solo está medido con la semilla 0, y l. 1570 («unas 4 milésimas») sigue sin decir que es el error de una evaluación.

### H-?? (AN-3) — «Mismo cfg, serie y semilla ⇒ mismo pronóstico bit a bit en CPU»
- **Módulo / categoría / quién lo encontró:** M1 / **Código** / `auditor-fugas` (Opus) en AN-3. Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-3.md`, R10 («mismo `cfg` + misma serie ⇒ pronóstico idéntico bit a bit») y
  `alucinaciones/prompts/AN-3a.md` (`implementador-experto`, Opus, 29-nov-2026). **Origen:** la premisa ya venía en el prompt de Andrés;
  según Andrés (29-nov) la añadió una IA mientras refinaba ese prompt (`TODO(dato-faltante)`: qué IA y esa conversación). El agente la convirtió en una garantía («en CPU») sin probarla con otro número de hilos.
- **2. Respuesta relevante de la IA:** commit `366645d`, docstring de `RedM1`: «Mismo cfg, serie y semilla ⇒ mismo pronóstico bit a bit en CPU (R10)».
- **3. Cómo se sospechó:** el auditor repitió el entrenamiento con 1, 4 y 8 hilos de torch.
- **4. Evidencia:** `sh alucinaciones/evidencias/AN-3/verificar.sh` (código congelado de `74571fc`, ~1 min) termina en «-> DEFECTO»: con 1 y 8 hilos, la pérdida
  de validación de la MLP difiere en la época 3. Corrida completa (`auditor_salida_5.txt`): la mejor época de la GRU pasa de 23 a 33 con 8
  hilos. La sesión orquestadora reprodujo `verificar.sh`.
- **5. Corrección:** `hilos: 1` en la config y `hilos_fijos`; el docstring ya no promete nada entre máquinas. Con el código actual,
  `verificar_hilos.py` da «-> no depende de los hilos».
- **6. Lección aprendida:** fijar la semilla no basta: sumar decimales en otro orden cambia la última cifra y el entrenamiento la amplifica.
- **Estado:** candidato, pendiente de Andrés.

### H-?? (AN-3, menores) — Tres afirmaciones de agentes
- **Módulo / categoría / quién lo encontró:** M1 / (a) **Matemáticas**, `verificador-matematico` (Opus); (b) **Código**, `auditor-fugas` (Opus);
  (c) **Código**, la sesión orquestadora. Dirige: Andrés.
- **1. Prompt literal:** (a) y (b) `alucinaciones/prompts/AN-3a.md` (`implementador-experto`, Opus; pedía documentar «media estable e independencia entre t
  y t−7»); (c) `alucinaciones/prompts/AN-3c-revisiones.md` (`revisor-calidad`, Haiku; decía «no corras pruebas»).
- **2. Respuesta relevante de la IA:** (a) commit `1b4b1a4`, `dispersion_inicial`: basta que y_t e y_{t−7} tengan «la MISMA media μ»; (b) mismo commit,
  `ventanas.py`: las vacaciones aún no fijadas las descarta la «prueba contra la referencia»; (c) «la primera aserción […] falla» (bloqueante
  B1 sobre `test_serie_constante_desviacion_uno_y_log_escala_cero`).
- **3. Cómo se sospechó:** (a) derivación propia; (b) mutación que aplica `conocible_desde` con el último origen del conjunto; (c) la prueba había pasado.
- **4. Evidencia:** (a) `alucinaciones/evidencias/AN-3/mat_02_k0.txt`, bloque (b): media idéntica en t y t−7, k = 30 y k₀ = 18,5 (CV 0,8);
  (b) `auditor_salida_3.txt`, mutante 21: SOBREVIVE a las tres suites; (c) en `a3026a9`, `pytest tests/test_redes_m1.py -k serie_constante` da
  «1 passed»: el revisor midió con 2 000 ventanas de otra forma de calcular y no ejecutó la prueba (sí era frágil: dependía del redondeo).
- **5. Corrección:** (a) docstring con el supuesto completo y k/(1 + CV²); (b) prueba nueva en `test_fuga_m1.py`, sección 6; (c) prueba sin
  dependencia del redondeo.
- **6. Lección aprendida:** un supuesto se prueba con un contraejemplo que lo cumpla; decir «la prueba X lo descarta» exige plantar el error y verla fallar;
  y nadie debe declarar que una prueba falla sin ejecutarla.
- **Estado:** candidatos menores, pendientes de Andrés.

### H-?? (AN-4, menores) — Afirmaciones de agentes en la búsqueda de M1
- **Módulo / categoría / quién lo encontró:** M1 / **Código** / (a) `revisor-calidad` (Haiku); (b) `auditor-fugas` (Opus); (c) la sesión orquestadora (Opus). Dirige: Andrés.
- **1. Prompt literal:** (a) y (b) `alucinaciones/prompts/AN-4a.md` (`implementador`, Sonnet; S1 venía en el prompt de Andrés: «el podado compara pérdidas por época»);
  (c) `alucinaciones/prompts/AN-4g-analista.md` (`analista-experimentos`, Sonnet).
- **2. Respuesta relevante de la IA:** (a) commit `c236fdc`, docstring de `hpo.py`: «el defecto de Optuna, `MedianPruner`, compararía pérdidas por época»; (b) mismo commit: «nada posterior a
  `fin_entrenamiento` influye (prueba de perturbación en `test_hpo_m1.py`)»; (c) «Ningún ensayo llegó a 0,9 de P90 en esa ruta: el máximo es 0,900 en MLP y 0,904 en secuencial»;
  «[las 4 paradas en <= 5 épocas] todos son de lr alto o inestable»; «los 5 mejores secuenciales [con Adam] … n.º 11, 21, 23, 24 y 12».
- **3. Cómo se sospechó:** (a) el código nunca llama a `trial.report`; (b) mutaciones plantadas; (c) la frase se contradice sola y las cifras se recalcularon desde el JSON.
- **4. Evidencia:** (a) sin valores intermedios `MedianPruner` no poda (`optuna/pruners/_percentile.py`, 5.1.0: `last_step` es None); (b) `alucinaciones/evidencias/AN-4/auditor_salida_1_mutaciones.txt`:
  «ganadora entre candidatos por MAE de PRUEBA» sobrevivía; (c) `python alucinaciones/evidencias/AN-4/verificar_analista.py`: dos ensayos llegan a 0,9; el ensayo 4 secuencial paró en la época
  4 con lr 8,9e-4; entre los cinco mejores con Adam está el 0 y no el 12.
- **5. Corrección:** (a) docstring con el motivo real y `NopPruner` explícito; (b) pruebas nuevas y docstring exacto (AN-4f); (c) cifras recalculadas antes de llevarlas a la spec.
- **6. Lección aprendida:** un resumen de resultados hecho por una IA se recalcula cifra por cifra desde los datos, aunque la tabla esté bien.
- **Estado:** candidatos menores, pendientes de Andrés.

### H-?? (AN-5, menores) — Afirmaciones del analista sobre los resultados de prueba de M1
- **Módulo / categoría / quién lo encontró:** M1 / **Código** / la sesión orquestadora (Opus). Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-5f-analista.md` (`analista-experimentos`).
- **2. Respuesta relevante de la IA:** (a) «solo la MLP en semilla `run_id` 14 baja a 63,667»; (b) las redes son mejores «en MASE, MAE, RMSE y pinball q0,75 de 24 de 30 semillas o más»;
  (c) «En 11001-15759 todos los modelos subestiman en los 10 meses de prueba».
- **3. Cómo se sospechó:** (b) y (c) contradicen las tablas del propio informe; (a) se recalculó desde los pronósticos.
- **4. Evidencia:** `alucinaciones/evidencias/AN-5/verificar_analista_salida.txt`: (a) la semilla es `run_id` 0; (b) la MLP gana en 23 de 30 en pinball q0,75; (c) el ingenuo sobreestima en mayo, julio y septiembre.
- **5. Corrección:** cifras recalculadas antes de llevarlas a la spec.
- **6. Lección aprendida:** las frases de síntesis de una IA contradicen a veces su propia tabla; se comprueban contra ella.
- **Estado:** candidatos menores, pendientes de Andrés.

### H-06 — «La red mejora la frontera operativa» frente a la regresión
- **Módulo / categoría / quién lo encontró:** M1 / **Conceptos** / `verificador-matematico` (Opus). Lo redactó la sesión orquestadora (Opus). Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-7.md` (§2.4, texto del blog); verificación con `alucinaciones/prompts/AN-7b-revisiones.md`.
- **2. Respuesta relevante de la IA:** primera versión de `docs/aportes/valor_pronostico_m1.md` (copia en `alucinaciones/evidencias/AN-7/valor_pronostico_m1_v1_c7738a9.md`): «En estos datos la red mejora la frontera operativa».
- **3. Cómo se sospechó:** al comparar también al revés (regresión sobre la frontera de la GRU) y en toda la rejilla de r, no solo en tres valores.
- **4. Evidencia:** `alucinaciones/evidencias/AN-7/verificador_recalculo.py` y su salida: en el P90 de la regresión solo 19 de 30 semillas quedan por debajo y en r ≈ 0,163 son 22 de 30 (razón de costos medios hasta 1,003 en r ≈ 0,212 y 0,998 en r = 0,215, con la opción más barata de la curva media de la GRU; se reproduce en `alucinaciones/evidencias/AN-9/vm_04_razon_costo_salida.txt`, no en la evidencia de AN-7).
- **5. Corrección:** texto reescrito; cifras recalculadas por la sesión orquestadora.
- **6. Lección aprendida:** comparar en tres puntos elegidos no describe una frontera completa.
- **Estado:** **confirmado** (selección de AN-10, 1-dic-2026). Nota previa del registro: candidatos, pendientes de Andrés (el segundo caso pasó a la entrada «H-?? (AN-7)» siguiente). <!-- revisar: Andrés -->
- **7. Explicación:** La pregunta de negocio 3 compara cuánto cuesta planear con la red frente a la regresión, según cuánto vale un pasajero sin atender frente a un vehículo-día que sobra (la razón r). La sesión orquestadora escribió que la red «mejora la frontera», pero lo había mirado solo en tres valores de r y en una sola dirección. Es justo el tipo de afirmación que el enunciado pone en Conceptos: una afirmación falsa sobre el desempeño de una red frente a un método clásico.
- **8. Justificación de la decisión:** Al recorrer toda la rejilla de r y comparar también al revés, la afirmación no se sostiene: cerca de r ≈ 0,163 la red gana solo en 22 de 30 semillas, y en r ≈ 0,212 la razón de costos medios llega a 1,003 (0,998 en r = 0,215; opción más barata de la curva media, `alucinaciones/evidencias/AN-9/vm_04_razon_costo_salida.txt`), prácticamente un empate. «Mejora la frontera» exige que gane en todo el rango, no en tres puntos escogidos. El impacto es medio-alto porque es la respuesta a una pregunta de negocio del enunciado y la lee el docente. <!-- Decidido por Andrés (1-dic): la razón de 1,003 se reproduce con la evidencia de AN-9 (`alucinaciones/evidencias/AN-9/vm_04_razon_costo_salida.txt`: máximo 1,0027 en r = 0,2121; 0,9981 en r = 0,215), no con la de AN-7. -->
- **9. Decisión del consolidador:** **CONFIRMADO.** El texto se reescribió con lo que dicen los datos: con su mejor opción, la GRU cuesta menos en 30 de 30 semillas en r = 0,047, 0,1 y 1, pero en 22 de 30 en r ≈ 0,16 (cifras de la MEMORIA, AN-7). Lección: comparar en tres puntos elegidos no describe una frontera completa; una afirmación de superioridad se verifica en todo el rango y en las dos direcciones.

### H-?? (AN-7) — B leída como gente que se queda fuera
- **Módulo / categoría / quién lo encontró:** M1 / **Conceptos** / `verificador-matematico` (Opus). Los redactó la sesión orquestadora (Opus). Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-7.md` (§2.4, texto del blog); verificación con `alucinaciones/prompts/AN-7b-revisiones.md`.
- **2. Respuesta relevante de la IA:** primera versión de `docs/aportes/valor_pronostico_m1.md` (copia en `alucinaciones/evidencias/AN-7/valor_pronostico_m1_v1_c7738a9.md`): «Con el puntual quedan más pasajeros fuera» y «si perder un pasajero vale más que 1/10 de vehículo-día».
- **3. Cómo se sospechó:** el propio texto decía en Limitaciones que B no son personas que se quedan en la terminal.
- **4. Evidencia:** `alucinaciones/evidencias/AN-7/verificador_recalculo.py` y su salida: A es el 0,4 % de B y el cruce con A sería 22,5 (GRU) y 9,3 (regresión), no 0,095 y 0,047.
- **5. Corrección:** texto reescrito; cifras recalculadas por la sesión orquestadora.
- **6. Lección aprendida:** un nombre («sin atender») arrastra un significado que la fórmula no tiene.
- **Estado:** candidato, pendiente de Andrés.

### H-?? (AN-7, menor) — «`run.py figures` no llama a las figuras nuevas»
- **Módulo / categoría / quién lo encontró:** M1 / **Código** / la sesión orquestadora (Opus). Dirige: Andrés.
- **1. Prompt literal:** `alucinaciones/prompts/AN-7a.md` (`implementador`) y `AN-7b-revisiones.md` (`revisor-calidad`, `revisor-spec`).
- **2. Respuesta relevante de la IA:** «`run.py figures` no llama a `figs_m1_valor`, porque `run.py` es compartido»; los dos revisores repiten que hay que registrarlas en un PR.
- **3–4. Sospecha y evidencia:** `src/comun/cli.py:_figures` recorre con `pkgutil` todos los `src/viz/figs_*.py`.
- **5. Corrección:** aviso al implementador (AN-7c). **6. Lección aprendida:** tres agentes repitieron una afirmación sin leer el código que la decide.
- **Estado:** candidato menor, pendiente de Andrés.

### H-?? (AN-6, cuatro menores) — Textos de figuras que los datos o el código desmienten
- **Módulo / categoría / quién lo encontró:** M1 / (a) **Datos**, (b), (c) y (d) **Código** / (a) y (c) la sesión orquestadora (Opus; (c) también `revisor-spec`), (b) la sesión orquestadora y los dos
  revisores, (d) la sesión orquestadora. Dirige: Andrés.
- **1. Prompt literal:** (a) y (b) `alucinaciones/prompts/AN-6a.md` (`implementador`, Sonnet); (c) `AN-6c.md`, punto 5 (mismo agente); (d) `AN-4a.md` (`implementador`, Sonnet), repetido en el prompt `AN-6.md`, F4
  (falta que Andrés diga si esa frase la propuso una IA).
- **2. Respuesta relevante de la IA:** (a) texto alternativo de F1: «el P95 queda por encima de lo observado» (copia: `alucinaciones/evidencias/AN-6/figuras_m1_redes_v1.md`); (b) informe: «`run.py figures` no llama a `generar()` de
  este módulo» y docstring de `generar` «No se llama desde `run.py figures`», que siguió igual después de corregírselo en AN-6c; (c) diagrama de la red con las flechas hacia `mu` y `cuantiles` saliendo de
  `decodificador.activacion` y `decodificador.dropout`; (d) `hpo.py`, `NOTA` (y `hpo_ensayos.json`): «la época (parada temprana) y la configuración se eligen con esos mismos 9 orígenes».
- **3. Cómo se sospechó:** (a) al mirar la figura; (b) el mismo error de AN-7; (c) al mirar la figura contra `RedDemanda.forward`; (d) al contrastar el pie pedido con `n_val` = 378.
- **4. Evidencia:** (a) `alucinaciones/evidencias/AN-6/orquestador_p95_salida.txt`: en Bogotá→Sogamoso lo observado supera el P95 en 2 de los 30 días y el P90 en 9; (b) `src/comun/cli.py:_figures` recorre todos los `figs_*`;
  (c) `src/m1_demanda/redes.py`, `Decodificador.forward` y `RedDemanda.forward`: las cinco salidas son de `decodificador.salida`; figura errónea en el commit de «correcciones de figuras y pies (AN-6c)»;
  (d) `redes.ejemplos_de_validacion` (R9): orígenes DIARIOS, 63 × 6 rutas = 378; la época se elige con la pérdida de esos ejemplos y la MASE se mide en los 9 orígenes semanales.
- **5. Corrección:** (a)–(c) corregidas (AN-6c, AN-6e) y con pruebas; (d) el pie de F4 dice lo que hace el código (aclaración G1); la nota de AN-4 no se toca (archivo congelado): se aclara en el blog (AN-9).
- **6. Lección aprendida:** una figura se lee contra los datos y contra el código que representa; y una corrección no se da por hecha hasta ver desaparecer la frase de todos los archivos.
- **Estado:** candidatos menores, pendientes de Andrés (AN-10).

### H-?? (AN-9, 13 candidatos M1, sin número) — Afirmaciones de la sección 04 del blog, del anexo E y de la spec
- **Módulo / categoría / quién lo encontró:** M1 / Matemáticas, Código, Datos, Bibliografía y Conceptos (ver cada punto) / `verificador-matematico` (Opus; `alucinaciones/evidencias/AN-9/vm_01`–`vm_06`) y `cazador-alucinaciones` (Opus; `alucinaciones/evidencias/AN-9/cazador.md`). Dirige: Andrés.
- **1. Prompts literales:** `alucinaciones/prompts/AN-9-{redactor-tecnico,verificador-matematico,cazador-alucinaciones,investigador-fuentes}.md`. H2 (texto de A7) no tiene prompt guardado: lo escribió la sesión orquestadora el 29-nov (SIN PROMPT).
- **2. Candidatos (menores):**
  - VM-E1 (Matemáticas, redactor): «las redes ganan en P50 y P75». Corregido.
  - VM-E2 (Matemáticas, redactor): ventaja por tramo «menor que una desviación» generalizada sin calcular. Corregido.
  - VM-E3 (Código/Conceptos, docstring de `perdidas.nll_poisson`, AN-2): «log y! se omite al entrenar»; el anexo D1 entrena la Poisson completa. Corregido el 1-dic en `src/m1_demanda/perdidas.py` (solo el comentario; 865 pruebas en verde).
  - VM-M1 (Bibliografía, prompt del orquestador): «Cho no lleva sesgos». Corregido.
  - VM-M4 (Matemáticas, `docs/aportes/valor_pronostico_m1.md`): dos lecturas de «opción más barata». Corregido.
  - L = 28 en lugar de 56 (Datos, prompt del orquestador; corregido por el redactor).
  - H1 (Bibliografía): «apéndice A.1» de Cho et al. no está en la versión del DOI (solo en arXiv). Corregido.
  - H2 (Datos, SIN PROMPT): «un solo origen pronostica del 26 al 31-dic» era del 25 al 31, h = 24 a 30. Corregido en blog 04 (dos lugares) y `andres.md` A7.
  - H3 (Conceptos, redactor): «el error cuadrático supone ruido simétrico». Corregido.
  - H4 (Conceptos; prompts `AN-4.md` l. 38–39 y `AN-4d.md`): «las verosimilitudes no están en la misma escala» frente a la Poisson completa. Corregido en el blog; **sin corregir** en `andres.md` S1 (l. 170–171) ni en `src/m1_demanda/hpo.py:329`.
  - H5 y H6 (Conceptos, redactor): «el embedding comparte estructura» y «SGD necesita una tasa mayor», sin medir. Quitadas del blog.
  - H7 (Datos, redactor): CPU de la búsqueda no registrado. Corregido (`TODO(dato-faltante)` en blog 04).
- **Estado:** candidatos menores; Andrés decide si cuentan (numeración en AN-10). H4 queda sin corregir en la spec (`andres.md` S1) y en `hpo.py:329` por decisión de Andrés (1-dic): la huella de AN-4 vigila ese archivo y el blog ya está corregido. Las 4 marcas `revisar: Andrés` y el `TODO(cita)` de la binomial negativa con k quedaron resueltos el 1-dic (binomial en términos de α de DeepAR).
