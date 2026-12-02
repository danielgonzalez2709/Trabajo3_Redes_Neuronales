## Cacería de alucinaciones

<!-- AN-10 (redactor-tecnico, Sonnet) para Andrés. Selección y textos de explicación, justificación y decisión: consolidación del 1-dic-2026 sobre alucinaciones/registro.md. Toda cifra sale del registro y de su evidencia (alucinaciones/evidencias/). -->
<!-- revisar: Andrés (confirma la selección de los 9 y la redacción de cada decisión; el consolidador es quien los confirma) -->

El enunciado pide al menos cinco hallazgos de alucinaciones de la IA, en al menos tres de las cinco categorías (matemáticas, código,
datos del mundo real, bibliografía y conceptos) y con al menos uno por módulo. Cada hallazgo debe traer el prompt literal, la respuesta de
la IA, cómo se sospechó, la evidencia, la corrección y la lección. El equipo guardó los prompts antes de enviarlos
([`alucinaciones/prompts/`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts)) y llevó un registro
con todos los candidatos ([`alucinaciones/registro.md`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/registro.md)).
Esta sección presenta los nueve que se confirmaron.

### Criterio de selección

El registro tiene entre 75 y 90 candidatos de los cinco integrantes, según cómo se cuenten las entradas que agrupan varios. Como un hallazgo sin evidencia se penaliza más que uno que falta, no se trató
de presentar muchos, sino los que resisten la revisión. Cada candidato se calificó con tres preguntas, en este orden:

1. **Impacto.** Si nadie lo hubiera detectado, ¿qué habría pasado? Alto: cambia un resultado, una comparación o la validez de la
   evaluación (una fuga, un modelo degenerado). Medio: una conclusión o un texto público queda mal. Bajo: un comentario o un docstring.
2. **Solidez de la evidencia.** Que el prompt literal esté guardado y que la evidencia sea reproducible: un script, una prueba que
   falla antes de corregir y pasa después, o una fuente primaria consultada.
3. **Cobertura.** Que entre todos queden cubiertos los tres módulos, las cinco categorías y las cinco personas.

Quedaron fuera los candidatos menores de redacción (frases del redactor o del analista corregidas antes de publicarse), los de docstrings y
los que repiten a otro. No se borraron del registro: siguen allí como candidatos sin número, que también es evidencia del proceso.

### Los nueve hallazgos

La [[tab:caceria-hallazgos]] resume los nueve. La numeración va aproximadamente por impacto (H-04 va por su valor conceptual: su efecto en los resultados fue nulo); la antigua «H-01» del registro (la marca de bibliografía) es ahora
H-09. Cubren M1 (4), M2 (2), M3 (2) y el trabajo común (1); las cinco categorías (matemáticas 1, código 3, datos del mundo real 2,
bibliografía 1, conceptos 2) y las cinco personas. Se cumplen la meta del enunciado y la del Spec (al menos uno por persona).

::: tabla caceria-hallazgos
Título: Hallazgos confirmados de la cacería de alucinaciones, con su módulo, categoría, persona, impacto y quién los detectó
Fuente: `alucinaciones/registro.md` (entradas H-01 a H-09 y tabla «Cobertura»). Impacto según la selección de AN-10.

| N.º | Hallazgo | Módulo | Categoría | Persona | Impacto | Lo detectó |
|---|---|---|---|---|---|---|
| H-01 | La «mejor» factorización de la búsqueda era la solución trivial X = Y = 0 | M3 | Matemáticas | Juan José | Alto | `verificador-matematico` |
| H-02 | Gradiente equivocado de la binomial negativa en la frontera k = 1e4 | M1 | Código | Andrés | Alto | `verificador-matematico` |
| H-03 | «La partición elimina las ráfagas casi iguales entre splits» | M2 | Datos del mundo real | José | Alto | `auditor-fugas` |
| H-04 | «Mejor modelo = el de mayor F1 macro de **prueba**» | M2 | Conceptos | José | Conceptual; efecto nulo en los resultados | `auditor-fugas` |
| H-05 | «Nada de prueba decide el veredicto», pero el MASE de prueba decidía H-M1-8 | M1 | Código | Camila | Medio-alto | `cazador-alucinaciones` |
| H-06 | «La red mejora la frontera operativa» frente a la regresión | M1 | Conceptos | Andrés | Medio-alto | `verificador-matematico` |
| H-07 | «Las tres licencias del conjunto de Kaggle piden citar la fuente» | M3 | Datos del mundo real | Juan José | Medio | `revisor-spec` y `cazador-alucinaciones` |
| H-08 | Título inexistente de una referencia (`mineducacion2021`) | M1 | Bibliografía | Camila | Bajo-medio | `investigador-fuentes` y `cazador-alucinaciones` |
| H-09 | La marca `\bibliografia` del blog guardada con un carácter de control | Común | Código | Daniel | Medio | `redactor-tecnico` (lo confirmó Daniel) |
:::

<!-- Decidido por Andrés (1-dic): el impacto de H-04 se presenta como «conceptual; efecto nulo en los resultados» (la selección decía «Alto (conceptual; efecto nulo)»; el registro lo clasificaba como «menor»). -->

Cada resumen sigue los seis puntos del enunciado: prompt, respuesta de la IA, sospecha, evidencia, corrección y lección. El texto completo, con la
explicación y la justificación de la decisión, está en la entrada del registro.

#### H-01 · La «mejor» factorización era la solución trivial (M3, matemáticas)

El [prompt del orquestador](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-4-implementador.md)
propuso para la factorización de matrices (MF) un rango de λ de 1e-3 a 1e2. El implementador corrió 20 ensayos y reportó como mejor el 3
(λ = 29,542) sin advertencia, y el redactor dijo que el empate de los ensayos 3, 14 y 18 «no se explica». El verificador recalculó la pérdida
de los factores guardados y dio exactamente (1 + α)·1 066, la pérdida en X = Y = 0. Con σ_max(P_train) = 2,871, la derivación
L(X, Y) − L(0, 0) ≥ (λ − (1 + α)σ_max)(‖X‖² + ‖Y‖²) muestra que 8 de los 20 ensayos, entre ellos los 5 mejores, tenían un único mínimo trivial
([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/JJ-4/colapso_mf.md)).
Se acotó λ ≤ 5,0 < 5,742 con solo train, se agregó una guarda de degeneración y se repitieron la búsqueda y las 30 corridas (0 degenerados).
**Lección:** con datos casi aleatorios, una búsqueda puede premiar una solución degenerada que empata con el azar; hay que mirar la norma de los
factores y acotar la regularización con la escala de los datos antes de declarar el espacio.

#### H-02 · Gradiente erróneo de la binomial negativa en k = 1e4 (M1, código)

El [prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/AN-2a.md) pedía la verosimilitud
negativa «en espacio log, estable»; no pedía `clamp` ni umbral. La IA cambió a la aproximación de Stirling con `k.clamp(min=UMBRAL)`: el valor
era correcto, pero en PyTorch la derivada de `clamp` en k = U es 0. Según el informe del implementador (cifra del registro; no consta en los archivos de evidencia), 405 pruebas en verde y 27 mutaciones plantadas, y ninguna
probaba el gradiente en la frontera. El verificador lo comparó con mpmath: con y = μ = 2 500 el gradiente era −2,6856e-02 y el exacto −1,0000e-05, y con
(60, 50) y (8 000, 5 000) el signo salía invertido ([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/AN-2/verificar.sh):
`sh verificar.sh` termina en «DEFECTO»). Se cambió a `torch.where` con la misma condición para la entrada y el resultado, y se agregaron 30 casos en el
umbral y sus vecinos (según el registro, 6 en rojo antes y 0 después; cifra que tampoco consta en la evidencia). **Lección:** si una fórmula cambia de rama, el gradiente se prueba en la frontera exacta; un valor correcto
y un gradiente finito no prueban que el gradiente sea correcto.
<!-- Decidido por Andrés (1-dic): 405/27 y 6→0 se atribuyen al informe del implementador; el gradiente usa la forma del registro (−2,6856e-02 / −1,0000e-05). -->

#### H-03 · «La partición elimina las ráfagas casi iguales entre splits» (M2, datos del mundo real)

El [prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JO-3-implementador-experto.md) pedía dejar
escrita la limitación del conductor; no pedía afirmar nada sobre ráfagas. Aun así, `configs/m2/particion.yaml` (copiado a `resumen.json`) decía que la
partición «elimina los casi duplicados (aumentos, espejos, ráfagas casi iguales) entre splits», sin haberlo medido. El auditor usó un criterio
independiente del que se quería validar, las marcas de tiempo de cámara de los nombres de archivo, y halló 9 pares a menos de 3 s y 129 a ≤ 10 s en splits
distintos, 37 de ellos entre train y prueba, con coseno 0,85–0,949, por debajo del umbral de 0,95 (el máximo, 0,949, justo debajo)
([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/JO-3/auditor-fugas) y
[`tests/test_fuga_m2_auditoria.py`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/tests/test_fuga_m2_auditoria.py),
que fallaba con `assert 9 == 0`). D9 agregó una arista por marca de tiempo ≤ 10 s: 0 ráfagas cruzan los splits, y la fuga que queda por conductor se declara
con cifras. **Lección:** una frase sobre lo que la partición garantiza es empírica y se mide con un método independiente del criterio usado. Salvedad: no se
sabe en qué vuelta del implementador entró la frase, porque esos archivos no estaban versionados.
<!-- Decidido por Andrés (1-dic): el límite es estricto (< 3 s); el CSV trae 10 pares con ≤ 3,0 s, uno de 3,00 s exactos. -->

#### H-04 · «Mejor modelo = el de mayor F1 macro de prueba» (M2, conceptos)

La sesión principal propuso, y el [prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JO-7.md) aprobó,
elegir el «mejor modelo» de M2 por la media de F1 macro de prueba de las 30 semillas, y ese modelo alimentaba el umbral de alertas de JO-8. Es una
confusión entre evaluar y seleccionar: la prueba mide al final, una sola vez. Lo detectó el `auditor-fugas` al auditar JO-8; el `revisor-spec` y el verificador de
JO-7 no lo vieron porque D1 venía marcada como [DECIDIDO]. La prueba contrafactual
[`test_fuga_el_mejor_modelo_tambien_gana_por_validacion`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/tests/test_alertas_m2.py)
muestra que por validación gana el mismo modelo (ajuste fino 0,8155; logística 0,5295; CNN propia 0,4410), así que el efecto fue nulo y se reporta como tal.
D1 pasó a la media de validación. **Lección:** «mejor modelo» es una decisión de selección y va con validación; también se audita la fuga en las decisiones ya aprobadas.

#### H-05 · «Nada de prueba decide el veredicto» (M1, código)

El [prompt de la orquestadora](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/CA-10e.md) era contradictorio:
una línea ponía el MASE de prueba por ruta como evidencia de H-M1-8 y otras decían que la prueba solo entra como contraste rotulado. El código cumplió una y el
texto proclamó la otra: el blog 03 decía «nada de prueba decide» y el docstring que la prueba «no cambia el veredicto», pero `combinar()` sí leía el MASE de prueba. El verificador leyó qué
entradas recibía la función, y un contrafactual lo demostró: con datos reales H-M1-8 sale confirmada, y al cambiar en memoria solo el MASE de prueba de
52001-52356 a 9,9 pasa a «no concluyente»
([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/CA-10e/ca10e_h8_prueba_decide.py)).
Camila sacó la prueba de la regla (queda como `contexto_prueba` rotulado) y una prueba contrafactual (5,0 a 0,1 no mueve el veredicto) vigila el cambio.
**Lección:** una regla del tipo «X no decide» se prueba cambiando X, no leyendo la documentación.

#### H-06 · «La red mejora la frontera operativa» (M1, conceptos)

La primera versión del texto de la pregunta de negocio 3 (el [prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/AN-7.md)
pedía el texto del blog) decía que «en estos datos la red mejora la frontera operativa». El verificador comparó también al revés (la regresión sobre la
frontera de la GRU) y en toda la rejilla de r, no solo en tres valores. En el P90 de la regresión solo 19 de 30 semillas quedan por debajo; en r ≈ 0,163 son 22
de 30, con una razón de costos medios de hasta 1,003 en r ≈ 0,212 (0,998 en r = 0,215) si se fija la opción más barata de la curva media de la GRU
([evidencia de AN-7](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/AN-7/verificador_recalculo.py); la razón de costos sale del [recálculo de AN-9](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/AN-9/vm_04_razon_costo_salida.txt)).
El texto se reescribió: con su mejor opción, la GRU cuesta menos en 30 de 30 semillas en r = 0,047, 0,1 y 1, pero en 22 de 30 en r ≈ 0,16.
**Lección:** comparar en tres puntos elegidos no describe una frontera completa; una afirmación de superioridad se verifica en todo el rango y en las dos direcciones.
<!-- Decidido por Andrés (1-dic): 1,003 se reproduce con la evidencia de AN-9 (máximo 1,0027 en r = 0,2121; 0,9981 en r = 0,215), no con la de AN-7. -->

#### H-07 · «Las tres licencias piden citar la fuente» (M3, datos del mundo real)

La orquestadora escribió en la fase A de JJ-1 ([prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-1a.md)) que
las tres declaraciones del conjunto (MIT, CC0 y «Usage») «coinciden en pedir que se cite la fuente»; el implementador
([prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/JJ-1b-implementador.md)) lo copió a la configuración, que el código
volcaba a `ficha.json` y a `data/fuentes.md`. El `revisor-spec` vio una afirmación normativa que nadie había contrastado, y el `cazador-alucinaciones` la verificó
contra la fuente primaria: el código legal de CC0 tiene 0 apariciones de cite, citation, attribution o credit; la única condición de MIT es conservar el aviso de copyright en
las copias; en la respuesta de Kaggle solo «Usage» contiene «cite»
([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/JJ-1b/licencia_citar)). Se eliminó la frase, el código solo emite citas
leídas de la fuente y una prueba exige que no aparezcan «piden citar» ni «permiten». **Lección:** una afirmación sobre lo que exige una licencia se contrasta cláusula por cláusula con el
texto legal; verificar que «las tres permiten el uso comercial» no verifica que «las tres piden citar». Salvedad: los archivos de las fases A y B no estaban versionados; el texto original consta en la nota de
corrección, en el informe del revisor y en `licencia_citar/README.md`.

#### H-08 · Título inexistente en `mineducacion2021` (M1, bibliografía)

El [prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/CA-10c.md) decía: «Agrega entradas al `.bib` **solo** con los datos y URL que están en
`data/fuentes.md`». Esa fuente da solo las URL, y el redactor inventó el título «Calendarios académicos de las entidades territoriales certificadas, años lectivos 2021 a 2024» y no puso el año. El
`investigador-fuentes` lo sospechó porque el título no estaba en ningún archivo de datos, y las cuatro URL responden 200 con los títulos «Calendario Académico 2021», «2022», «2023» y «Calendario Escolar»,
todas «Actualizado: 08 de marzo de 2024»; la cadena inventada aparece 0 veces en su HTML
([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/JJ-9/mineducacion_divipola.txt)). Se corrigió a `title = {Calendario académico 2021}` y
`year = {2024}`. **Lección:** una etiqueta descriptiva no es un título (APA usa una descripción entre corchetes), y «solo con los datos de X» obliga a que cada campo se pueda señalar en X. Es el único hallazgo de
bibliografía con evidencia completa; es menor.

#### H-09 · La marca `\bibliografia` guardada con un carácter de control (común, código)

El [prompt](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/prompts/DA-1b.md) pedía portar el `docs/index.md` del Trabajo 2, que contiene la marca de bibliografía. En Python, `"\b"` dentro de una
cadena es el carácter «retroceso» (0x08), no una letra: en el commit `ba19487` el archivo contenía `\n\x08ibliografia`, y el agente reportó, según el registro, que el build terminaba sin advertencias. Se sospechó en DA-9a,
cuando la primera cita hizo fallar el build estricto con «hay citas pero falta la marca \bibliografia para la lista de referencias». El build pasaba porque el hook solo exige la marca cuando hay citas y el blog no tenía ninguna
([evidencia](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/H-01_backspace/verificar.py)). Se reescribió la marca y se agregaron dos pruebas en `tests/test_blog.py`
que fallan con la versión de `ba19487` y pasan con la corregida. **Lección:** «el build pasa» no prueba que una marca funcione si el caso que la ejercita no existe todavía; hay que probar con una cita de prueba. El registro anota que no
es una afirmación falsa sino un error de escritura de código; encaja en «Código», y además el informe del agente sí afirmó algo que no había probado.
<!-- Decidido por Andrés (1-dic): se retira la cifra «20 % de la nota» de la frase; el 20 % del Spec es el peso del reporte técnico completo, no de sus referencias. -->

### Patrones

- **Varios errores nacieron en la sesión orquestadora (Opus): en su prompt (H-01, H-04, H-05) o en su propio texto (H-06)**: un rango de λ sin compararlo con la escala de los datos, una decisión de selección con la prueba, dos instrucciones incompatibles y una afirmación de superioridad mirada en tres puntos.
- **Los atraparon sobre todo verificadores independientes que recalculan**, más que los revisores que leen (en H-07 el primero en sospechar fue el `revisor-spec`): una derivación (H-01), mpmath y diferencias finitas (H-02), las marcas de tiempo de las fotos (H-03), un contrafactual (H-05; en H-04 midió el efecto, no detectó el error) y la fuente primaria (H-07, H-08). Lo que ya venía marcado como [DECIDIDO] pasó los revisores (H-04).
- **«Las pruebas pasan» o «el build pasa» no basta cuando el caso que falla todavía no existe** (H-02, H-09): ninguna prueba ejercía el gradiente en la frontera ni la marca de bibliografía con una cita.
- **No todo hallazgo cambia un resultado.** El de H-04 tuvo efecto nulo (por validación gana el mismo modelo) y se reporta igual, porque el error conceptual era real.

### Verificaciones que salieron correctas

Si faltan hallazgos, el enunciado permite documentar lo que se verificó y resultó correcto; aquí se hace además de los nueve.  Quedan en el registro, con su evidencia, entre otras:

- **Bibliografía (JJ-9, R2):** las 41 entradas que tenía `blog/references.bib` en la revisión R2 (30-nov) existen, resuelven y sus campos coinciden con el registro (11 DOI contra Crossref o DataCite y 30 URL abiertas), sin referencias inexistentes ni DOI rotos. Las referencias que la IA dio «de memoria» y se
  contrastaron resultaron correctas: Bergsma (2013, JKSS 42(3), 323–328), Hu, Koren y Volinsky (2008, DOI 10.1109/ICDM.2008.22) y Rendle et al. (2009), además de los autores, años, revistas, volúmenes y DOI de las fuentes de la parte B (solo
  estaban incompletos, no equivocados) ([`r2_cazador.md`](https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales/blob/main/alucinaciones/evidencias/JJ-9/r2_cazador.md)).
- **Datos de M3 (JJ-1, fase B):** 279 comprobaciones automáticas con código independiente, 279 iguales (SHA-256, conteos, densidades, diccionario, cita del conjunto, parquet sin `Name`, `Email` ni `ReviewText`).
- **Datos de M2 (JO-1):** 39 de 39 cifras de los datos iguales en un recálculo independiente (tamaño y SHA-256 del zip, conteos por clase, 10 imágenes ilegibles, resoluciones y EXIF), y ninguna afirmación incorrecta de IA en esas cifras (una imprecisa, el JPEG 85, quedó registrada como candidato menor).
- **Cifras de M3 (JJ-10):** las 36 celdas de la tabla `m3-sintesis` y las 72 de `m3-mejor-peor` coinciden con `summary.json`.
- **Fórmula de M1 (CA-10g):** la atribución de la regla de N* a McNaughton (1959) es correcta (Crossref; 200 000 semanas al azar sin fallos); la correspondencia correcta es día ↔ trabajo, conductor ↔ instante, 7 − s ↔ máquinas.
