# Hallazgos de M2 para la cacería de la alucinación (consolidación para Andrés)

Redactado en JO-13 (1-dic-2026). Fuentes: `alucinaciones/registro.md` (entradas «H-?? (JO-n)» y la fila M2 de «Cobertura»),
`alucinaciones/evidencias/JO-*`, `alucinaciones/prompts/JO-*`, `docs/MEMORIA.md` (línea «Candidatos M2») y, para los tres de JO-12,
el encargo de JO-13. No se numera ningún hallazgo: los números H-0n los pone Andrés. No se editó `registro.md` ni ningún otro
archivo. Las cifras que se volvieron a leer en `results/` se señalan como tales; nada se recalculó.

Abreviaturas: **R** = entrada del mismo título en `alucinaciones/registro.md`; **P/** = `alucinaciones/prompts/`;
**E/** = `alucinaciones/evidencias/`.

## 1. Conteo real

El registro tiene **18** candidatos de M2, no 17: JO-1 ×1, JO-2 ×3, JO-3 ×3, JO-4 ×1, JO-5 ×2, JO-7 ×1, JO-8 ×1, JO-9 ×1, JO-10 ×1,
JO-11 ×4 (1 + 3 + 3 + 1 + 2 + 1 + 1 + 1 + 1 + 4 = 18). Es el mismo desglose por tarea que da `MEMORIA.md`; lo que falla en MEMORIA es
la suma («17»). A ellos se suman **3 de JO-12 aún no registrados** (rotulados «aún no en el registro»): total **21**.
Categorías (las que declara cada entrada; Andrés puede reclasificar):

| Categoría | Registrados | Cuántos | JO-12 (aún no en el registro) |
|---|---|---|---|
| Matemáticas | JO-2a (o Código), JO-11 (desglose de las 17; también Conceptos), JO-11 (74 falsas alarmas), JO-11 (validación frente a prueba) | 4 | 0 |
| Código | JO-1 (JPEG 85), JO-4 (`--set`), JO-7 (docstring; también Conceptos) | 3 | 0 |
| Datos del mundo real | JO-2b (pre-anotación), JO-3a (ráfagas), JO-3c (versiones rotadas), JO-10 (nombre del conjunto) | 4 | 1 (H-1) |
| Datos/Código (dual) | JO-9 (script de descarga) | 1 | 0 |
| Conceptos | JO-2c (mismo conductor), JO-3b (umbrales «estrictos»), JO-5 (lr común), JO-5 (capacidad), JO-8 (selección con prueba), JO-11 (parada temprana) | 6 | 2 (H-2, H-3) |
| Bibliografía | ninguno | 0 | 0 (H-2 podría reclasificarse; ver abajo) |
| **Total** | | **18** | **3** |

Por tarea: JO-1 ×1, JO-2 ×3, JO-3 ×3, JO-4 ×1, JO-5 ×2, JO-7 ×1, JO-8 ×1, JO-9 ×1, JO-10 ×1, JO-11 ×4, JO-12 ×3 (sin registrar).
JO-6 no tiene candidatos.

**M2 cubre cuatro de las cinco categorías (Matemáticas, Código, Datos del mundo real y Conceptos). No cubre Bibliografía.**
Sobre las dos categorías que ayudan al grupo:
- *Datos del mundo real:* M2 aporta 4 registrados (más JO-9 dual y H-1), con dos de los más firmes del módulo (JO-3a y JO-10).
- *Bibliografía:* ningún registrado. Dos posibles, ninguno confirmado: (a) H-2 de JO-12 atribuye al PESV un programa que sale de otra
  norma (error de atribución de una fuente que el texto cita con `[@mintransporte2022]`); hoy es Conceptos/normativa y su texto original
  no es recuperable (ver ficha); (b) en R, sección «JO-1 … cazador-alucinaciones» (l. 1132-1139), el cazador halló **localizadores
  imprecisos** en `docs/investigacion/JO-1_fuentes_m2.md` (investigador-fuentes, Sonnet: «Unlike staged datasets» ubicado en «§1/§4»
  y está en §8; «Value of the Data» no existe como título en el XML de PMC; numeración `[F-n]` inexistente en el archivo) y decidió
  «no se registran como candidatos». Es el único material de M2 con sabor a Bibliografía (cita mal localizada, contenido correcto);
  Andrés y José deciden si se registra. Su prompt sería `P/JO-1a-investigador-fuentes.md` y las fuentes primarias están en
  `E/JO-1/fuentes/` (`pmc.xml`).

## 2. Diferencias entre MEMORIA y el registro

1. **La cuenta:** MEMORIA dice «17» y su propio desglose suma 18; el registro tiene 18 entradas y coinciden una a una por tarea
   (JO-1 ×1, JO-2 ×3, JO-3 ×3, JO-4 ×1, JO-5 ×2, JO-7 ×1, JO-8 ×1, JO-9 ×1, JO-10 ×1, JO-11 ×4). No hay candidatos en MEMORIA que falten
   en el registro ni al revés (salvo los 3 de JO-12, que no están en ninguno de los dos).
2. **Tabla «Cobertura», fila M2 (`registro.md` l. 11):** lista 11 candidatos (JO-2a, JO-1, JO-4, JO-3a, JO-3c, JO-2b, JO-3b, JO-2c,
   JO-5 ×2, JO-8). **Faltan 7:** JO-7, JO-9, JO-10 y los cuatro de JO-11. Ajustarla es de Andrés (no se editó).
3. **MEMORIA dice «evidencia en `alucinaciones/evidencias/JO-<n>/`»:** solo existen carpetas para JO-1, JO-2, JO-3, JO-5 y JO-12. No
   existen para JO-4, JO-7, JO-8, JO-9, JO-10 ni JO-11: su respaldo está en el texto de R, en pruebas del repositorio, en
   `results/` y en commits (se detalla en cada ficha). No hay informe archivado del verificador/auditor de JO-4, JO-7, JO-8, JO-10 ni
   JO-11 en `evidencias/`; solo sus prompts (`P/JO-8-auditor-fugas.md`, `P/JO-11-verificador-matematico.md`, …).
4. **R, JO-11 «la parada temprana…» (l. 1024):** cita `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv` como evidencia
   de `epoca_parada`. Volví a leer ese archivo: su cabecera es `id,clase,prediccion,p_*` y **no tiene `epoca_parada`**. El campo está
   en `results/data/m2/semillas/ajuste_fino_seed<k>.json` y `cnn_propia_seed<k>.json` (clave `epoca_parada`) y se define en
   `src/m2_conduccion/semillas.py` (l. 221-222). Además, el encargo de corrección (`P/JO-11-redactor-tecnico-2.md`, E4) habla de la
   CNN propia («6 de 30»; ajuste fino «4 de 30»), cosa que R no dice.
5. **Prompts:** todos los prompts que cita R para los 18 existen en `P/`. Salvedades: JO-3b no tiene prompt a un subagente (el error
   lo escribió la sesión principal en el chat; R lo declara); JO-7 no tiene el prompt confirmado (R: «candidato más probable»,
   `TODO(dato-faltante)`); JO-5 (dos) están en `E/JO-5/afirmaciones_orquestador.md`, no en un prompt a subagente.
6. **JO-12:** `E/JO-12/` solo tiene `verificar_etica_m2.py` y `salida_verificacion.txt` (54 comprobaciones de cifras: 53 correctas y 1
   «FALLA»: «fuga % 94,1284 frente a 94»). Esa falla es un artefacto de tolerancia del script (0,051 frente a una diferencia de
   0,13; el texto dice «94 %» en `etica_m2.md` l. 112, que es el redondeo de 94,13), no un error. El script no cubre H-1, H-2
   ni H-3; el texto original y el hallazgo de cada uno están archivados en `E/JO-12/texto_original_y_hallazgos.md`. Además, `e3cb6e2` es el **primer** commit de `docs/aportes/etica_m2.md`
   (`git log --follow` solo da `e3cb6e2` y `0286ca3`), y ya trae la versión corregida; el texto anterior a la corrección (leído por la sesión principal antes del commit)
   está transcrito literal en `E/JO-12/texto_original_y_hallazgos.md`.

## 3. Criterio de firmeza y origen

Mismo criterio que `hallazgos_m3.md`: (A) error objetivo y demostrable (derivación, experimento reproducible, fuente primaria o
recuento de un archivo) > (B) error de descripción con evidencia > (C) afirmación sin respaldo archivado, o que no es una afirmación
falsa. Dentro de cada nivel pesan: que los 6 campos tengan respaldo, que el origen sea la IA y no un humano, y que no sea «menor»
(casi todos los de M2 lo son).

Origen:
- **S** — un subagente lo escribió sin que el prompt lo pidiera.
- **O** — nació en el prompt o en el chat de la sesión principal (Opus 5.5, una IA); el subagente lo ejecutó o no lo detectó.
  Sigue siendo error de IA, pero no del subagente, y así se declara. Cuando José lo aprobó («dale», «apruebo») sigue siendo O: lo
  propuso la IA y el humano aprobó.
- **H** — la premisa la escribió una persona. **Ningún candidato de M2 es H**: JO-1 (JPEG 85) y JO-8 (D1) venían rotulados como
  decisiones de José o aprobados por él, pero los propuso la sesión principal (R lo dice para JO-1: «el JPEG calidad 85 lo propuso
  la sesión principal y lo rotuló como decisión de José»).

## 4. Ranking (del más firme al más débil)

| # | Candidato (título corto) | Categoría | Generó (tarea) | Origen | Nivel |
|---|---|---|---|---|---|
| 1 | «La partición elimina las ráfagas casi iguales entre splits» (JO-3a) | Datos del mundo real | implementador-experto Opus (JO-3) | S | A |
| 2 | Nombre del conjunto «Driver Distraction (Mendeley)» inventado en el pie de figuras (JO-10) | Datos del mundo real | implementador Sonnet (JO-10) | S | A |
| 3 | Mejor modelo = mayor media de F1 de PRUEBA (JO-8, D1 de JO-7) | Conceptos | sesión principal Opus (JO-7), aprobado por José | O | A (efecto nulo) |
| 4 | «14 de las 17 no detectadas son de other_activities y 3 de texting_phone» (JO-11) | Matemáticas | redactor Sonnet (JO-11) | S | A |
| 5 | «74 falsas alarmas alertan solo porque el umbral es bajo» (JO-11) | Matemáticas | redactor Sonnet (JO-11) | S | A |
| 6 | «`--set busqueda.max_iter=2000` crea una clave ignorada sin error» (JO-4) | Código | revisor-calidad Sonnet (JO-4) | S | A |
| 7 | «El auditor no encontró versiones rotadas o recortadas cruzando splits» (JO-3c) | Datos del mundo real | sesión principal Opus (JO-3) | O | A/B |
| 8 | «JPEG calidad 85 coherente con el preprocesado de la app» (JO-1) | Código | sesión principal Opus (JO-1b) | O | B |
| 9 | Docstring de `redes.py:5`: mapas «tras su ReLU» (JO-7) | Código / Conceptos | implementador Sonnet (JO-5) sobre un prompt de la sesión principal | S/O | A (prompt no confirmado) |
| 10 | «La validación queda por encima de prueba solo en el ajuste fino» (JO-11) | Matemáticas | redactor Sonnet (JO-11) | S | B |
| 11 | «74 automóviles y 26 buses; 36/36/13/15 por ángulo» (JO-2a) | Matemáticas (o Código) | analista-experimentos Sonnet (JO-2) | S | A (menor) |
| 12 | «El rango de lr [1e-4, 3e-3] sirve para AdamW y SGD» (JO-5) | Conceptos | sesión principal Opus (JO-5) | O | B |
| 13 | «La CNN desde cero está limitada por la capacidad» (JO-5) | Conceptos | sesión principal Opus (JO-5) | O | B |
| 14 | «La parada temprana actuó en las épocas 1 a 3» (JO-11) | Conceptos | redactor Sonnet sobre un prompt/MEMORIA de la sesión principal | O (probable) | B |
| 15 | «Casi con certeza el mismo conductor en otra pose» (JO-2c) | Conceptos | redactor Sonnet (JO-2) | S | B |
| 16 | «Los mapas Grad-CAM de los aciertos se concentran en el conductor» (JO-12, H-3; aún no en el registro) | Conceptos | redactor Sonnet (JO-12) | S (¿heredado del blog 06?) | B (texto original no recuperable) |
| 17 | «`ajuste_fino.pt` se obtiene con `descargar_pesos_m2.py`» (JO-9) | Datos/Código | sesión principal Opus (JO-9) | O | B |
| 18 | Pre-anotación de ángulo por IA corregida en 19 de 100 (JO-2b) | Datos del mundo real | analista-experimentos Sonnet (JO-2) | S | C (error de etiquetado, no afirmación) |
| 19 | «2 / 0,95 son los umbrales más estrictos» (JO-3b) | Conceptos | sesión principal Opus (chat) | O | C (sin prompt a subagente) |
| 20 | PESV «exige a flotas de más de diez vehículos un programa de prevención de la distracción» (JO-12, H-2; aún no en el registro) | Conceptos/normativa (¿Bibliografía?) | redactor Sonnet (JO-12) | S | C (texto original no recuperable) |
| 21 | «Solo hay dos teléfonos y un país» como hechos (JO-12, H-1; aún no en el registro) | Datos del mundo real | redactor Sonnet (JO-12) | S | C (texto original no recuperable) |

Por qué algunos quedan donde quedan: #3 es el de mayor consecuencia metodológica del módulo (selección con la partición de prueba)
pero el efecto fue nulo, lo propuso la sesión principal y el informe del auditor no está archivado (sí la prueba contrafactual);
#9 es objetivo y verificable en dos commits, pero su prompt de origen no está confirmado; #16, #20 y #21 bajan porque no están
en el registro, el texto previo a la corrección no está en git (solo transcrito en `E/JO-12/texto_original_y_hallazgos.md`).

## 5. Fichas

«Presente» = el campo está y tiene respaldo archivado; «incompleto» = el campo está pero su respaldo falta en parte; «falta» = no hay
nada archivado. Los verificadores (cazador, auditor, verificador-matematico) son de Opus.

### #1 — «La partición elimina los casi duplicados (aumentos, espejos, ráfagas casi iguales) entre splits» (JO-3a)
- Categoría: Datos del mundo real. Generó: el implementador-experto (Opus) de JO-3, en `limitacion_conductor` y `fugas_descartadas` de `configs/m2/particion.yaml`; el prompt de la sesión principal pedía dejar escrita la limitación D5, no afirmar nada sobre ráfagas (S). Detectó el auditor-fugas.
- Evidencia en una línea: sobre la partición previa a D9, de 404 fotos `IMG_…`, 9 pares a ≤ 3 s y 129 a ≤ 10 s quedaban en splits distintos (37 train–prueba); p. ej. m2_02926 / m2_02927, ~2 s de diferencia (cifras de R).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-3-implementador-experto.md a -3.md |
| 2 Respuesta de la IA | incompleto | R (texto citado); la versión previa de `particion.yaml` no está en git (R: «los archivos no estaban en git») |
| 3 Cómo se sospechó | presente | R (marcas de tiempo en `data/processed/m2/origen.csv`) |
| 4 Evidencia | presente | E/JO-3/auditor-fugas/{auditoria.json, pares_rafaga_10s.csv, auditoria_m2.py, rafaga_*.jpg}; tests/test_fuga_m2_auditoria.py (era xfail strict) |
| 5 Corrección | presente | D9 [DECIDIDO, José, 28-nov] y bloque `fuga_residual` (R); no identifiqué el prompt exacto que implementó D9 |
| 6 Lección | presente | R |

### #2 — «El conjunto de M2 se llama “Driver Distraction (Mendeley)”» (JO-10)
- Categoría: Datos del mundo real (menor). Generó: el implementador (Sonnet) de JO-10 en `PIE_FUENTE` de `src/viz/figs_m2.py`; el prompt `JO-10-implementador-5.md` no menciona el nombre (S). Detectaron la sesión principal y el revisor-spec.
- Evidencia en una línea: `results/data/m2/eda/ficha.json`, campo `fuente`: «Multi-Class Driver Behavior Image Dataset (Mendeley Data), versión 1» (lo volví a leer); «Driver Distraction» no está en la ficha.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-10-implementador-5.md (prueba por ausencia: no pide ese nombre) |
| 2 Respuesta de la IA | presente | R: commit 86366a1 (existe en git) con `PIE_FUENTE`; R dice que el reporte atribuyó el nombre a MEMORIA y esa atribución no está archivada |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | `ficha.json` (`fuente`); no hay E/JO-10/; MEMORIA solo contiene hoy el nombre dentro de la descripción de este candidato (l. 109) |
| 5 Corrección | presente | `pie_fuente()` y la aserción en tests/test_figuras_modelos_m2.py (l. 160, la vi) |
| 6 Lección | presente | R |

### #3 — JO-7 D1: «mejor modelo = el de mayor media de F1 macro de PRUEBA» (JO-8)
- Categoría: Conceptos (fuga de información en la selección de modelo; menor). Generó: la sesión principal (Opus) en D1 de `jose.md` §3.4 y en el paso 3 del prompt a implementador-experto; José aprobó («dale»): origen O, no del subagente. Detectó el auditor-fugas en JO-8; el revisor-spec y el verificador de JO-7 no lo vieron porque D1 venía [DECIDIDO].
- Evidencia en una línea: por validación gana el mismo modelo (ajuste fino 0,8155; logística 0,5295; CNN propia 0,4410; leídos de `results/data/m2/interpretabilidad/resumen.json`, `medias_validacion_f1_macro`), así que el efecto fue nulo.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-7.md (mensaje 4); prompt que lo detectó: P/JO-8-auditor-fugas.md |
| 2 Respuesta de la IA | presente | R (texto de D1 y `interpretabilidad.py::_cargar_modelos`) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | tests/test_alertas_m2.py::test_fuga_el_mejor_modelo_tambien_gana_por_validacion (existe, l. 409) y `resumen.json`; el informe del auditor no está archivado; no hay E/JO-8/ |
| 5 Corrección | presente | P/JO-8-implementador.md; JO-8 D12(c); `interpretabilidad.medias_validacion` |
| 6 Lección | presente | R |

### #4 — «14 de las 17 no detectadas que el modelo toma por giro son de other_activities y 3 de texting_phone» (JO-11)
- Categoría: Matemáticas/Conceptos (menor). Generó: el redactor (Sonnet) de JO-11. Detectó el verificador-matematico.
- Evidencia en una línea: de las 17 no detectadas, el modelo predice `turning` en 7 y `safe_driving` en 10; el desglose 14 + 3 es el de todas las no detectadas (cifras de R y de P/JO-11-redactor-tecnico-2.md, E1; no las recontó JO-13).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-11-redactor-tecnico.md |
| 2 Respuesta de la IA | incompleto | R; el texto original del blog no está archivado (la frase aparece reportada en P/JO-11-redactor-tecnico-2.md, E1) |
| 3 Cómo se sospechó | presente | R; P/JO-11-verificador-matematico.md (el informe no está archivado) |
| 4 Evidencia | incompleto | results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv (existe; columnas `clase`, `prediccion`, `p_*`); informe del verificador no archivado; no hay E/JO-11/ |
| 5 Corrección | presente | P/JO-11-redactor-tecnico-2.md (E1) |
| 6 Lección | presente | R |

### #5 — «Las 74 falsas alarmas alertan solo porque el umbral es bajo» (JO-11)
- Categoría: Matemáticas (menor). Generó: el redactor (Sonnet) de JO-11. Detectó el verificador-matematico.
- Evidencia en una línea: 7 de las 74 tienen P(con alerta) ≥ 0,5; solo 67 dependen del umbral (R; P/JO-11-redactor-tecnico-2.md, E2).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-11-redactor-tecnico.md |
| 2 Respuesta de la IA | incompleto | R (paráfrasis); texto original del blog no archivado |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | el mismo CSV de #4 (tiene las probabilidades); informe del verificador no archivado |
| 5 Corrección | presente | P/JO-11-redactor-tecnico-2.md (E2) |
| 6 Lección | presente | R |

### #6 — «`--set busqueda.max_iter=2000` crea una clave ignorada sin error ni efecto» (JO-4)
- Categoría: Código (menor). Generó: el revisor-calidad (Sonnet) de JO-4 (S). Lo refutó la sesión principal ejecutando el comando. La conclusión práctica del revisor (el ejemplo estaba mal) era correcta; lo falso es el mecanismo.
- Evidencia en una línea: `run.py m2 --config configs/m2/referencia.yaml --set busqueda.max_iter=2000` sale con «Clave inexistente en la configuración» (mensaje de `src/comun/config.py` l. 186-191, según R).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-4-revisor-calidad.md |
| 2 Respuesta de la IA | presente | R (cita la afirmación); el informe del revisor no está archivado |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | R (salida del comando copiada); es reproducible ejecutando el comando; no hay E/JO-4/ |
| 5 Corrección | presente | commit `eac1dae` (existe): el ejemplo pasa a `modelo.max_iter=2000` |
| 6 Lección | falta | R no tiene campo 6 ni lección en este candidato |

### #7 — «El auditor no encontró versiones rotadas o recortadas cruzando splits» (JO-3c)
- Categoría: Datos del mundo real (menor). Generó: la sesión principal (Opus), que resumió el informe del auditor («solo 1 variante supera 0,95, máx. 0,9515, una ráfaga de 6,5 s») como «ninguna» (O). Lo detectó el implementador-experto, que se negó a copiarlo.
- Evidencia en una línea: `auditoria.json`: 1 variante (zoom 0,9; prueba m2_06070 frente a train m2_06069) con coseno 0,9516 ≥ 0,95 y 23 variantes a d_H ≤ 2.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-3-implementador-experto-4.md (bloque A4) |
| 2 Respuesta de la IA | presente | R (resumen de la sesión principal frente al informe del auditor) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | E/JO-3/auditor-fugas/auditoria.json, cruce_tta_1_m2_06070_m2_06069.jpg |
| 5 Corrección | presente | textos de la config con cifras reales (R); par en el mismo grupo g_00048 tras D9 |
| 6 Lección | presente | R |

### #8 — «JPEG calidad 85, coherente con el preprocesado fijo de la app» (JO-1)
- Categoría: Código (menor). Generó: la sesión principal (Opus) en el bloque «Decisiones de José» de `JO-1b-curador-datos.md` (O); el curador (Sonnet) lo implementó. Detectó el cazador. R lo califica como «omisión con efecto medido», no afirmación falsa.
- Evidencia en una línea: diferencia media 2,74 niveles de 255 (p99 14, máx. 90) y 55,7 % de los valores fuera de ±1 frente a la app (292 imágenes; salida archivada).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-1b-curador-datos.md (l. 18-19) |
| 2 Respuesta de la IA | presente | R (commit 3531620, existe) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | E/JO-1/experimento_jpeg85.py → experimento_jpeg85_salida.txt |
| 5 Corrección | presente | P/JO-1c-curador-datos.md; commit 86ca3eb (existe); `datos.yaml` `diferencias_con_app`, `ficha.json` |
| 6 Lección | presente | R |

### #9 — Docstring de `redes.py:5`: mapas «la última capa convolucional, tras su ReLU» (JO-7)
- Categoría: Código (también Conceptos; menor). Generó: el implementador de JO-5 en el commit `0ad3fc1`; el prompt `JO-5-implementador.md` (l. 29-30) pide «mapas de la última conv», lo que lo hace probable O/S pero R deja `TODO(dato-faltante)` sobre cuál prompt generó la línea exacta. Detectó el verificador-matematico.
- Evidencia en una línea: contradicción interna con las l. 14-15 del mismo archivo («la salida del último bloque, ya con su maxpool») y con `CNNPropia.mapas()`.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | incompleto | P/JO-5-implementador.md (candidato más probable; `TODO(dato-faltante)` en R) |
| 2 Respuesta de la IA | presente | commit 0ad3fc1 (existe) y texto exacto en `269472e^` (R) |
| 3 Cómo se sospechó | presente | R (equivalencia CAM ≡ Grad-CAM) |
| 4 Evidencia | presente | el propio archivo en dos commits; no hay E/JO-7/ |
| 5 Corrección | presente | commit 269472e (existe) |
| 6 Lección | presente | R |

### #10 — «La validación queda por encima de prueba solo en el ajuste fino» (JO-11)
- Categoría: Matemáticas (menor). Generó: el redactor (Sonnet). Detectó el verificador-matematico.
- Evidencia en una línea: queda por encima en las dos redes (0,441 frente a 0,382; 0,8155 frente a 0,735) y faltaba la causa (la validación eligió la época); validación leída de `interpretabilidad/resumen.json` (0,8155 y 0,4410, confirmadas), prueba según R de `summary.json` (no releída).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-11-redactor-tecnico.md |
| 2 Respuesta de la IA | incompleto | R (paráfrasis) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | results/data/m2/interpretabilidad/resumen.json, summary.json; informe del verificador no archivado |
| 5 Corrección | presente | P/JO-11-redactor-tecnico-2.md (E3) |
| 6 Lección | presente | R |

### #11 — «74 automóviles y 26 buses; ángulos 36 lateral, 36 diagonal, 13 frontal, 15 no determinable» (JO-2a)
- Categoría: Matemáticas (o Código; menor). Generó: el analista-experimentos (Sonnet), fase A (S). Lo detectó la sesión principal: la tabla por clase del mismo reporte suma 70/30.
- Evidencia en una línea: `results/data/m2/eda/anotacion/pre_anotacion_ia.csv` (commit `c3765c4`, existe) da 70/30 y 37 diagonal / 34 lateral / 17 frontal / 12 no_determinable (cifras de R y de `E/JO-2/README.md`, C1; no las recontó JO-13).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-2-analista-experimentos.md |
| 2 Respuesta de la IA | incompleto | R y E/JO-2/README.md citan la frase; el reporte original no está archivado |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | `pre_anotacion_ia.csv` (recontable) |
| 5 Corrección | presente | «las cifras vigentes son las recalculadas desde el CSV» (R); sin prompt de corrección archivado |
| 6 Lección | falta | R no tiene campo 6 en este candidato |

### #12 — «El rango de lr log [1e-4, 3e-3] sirve para los dos [AdamW y SGD]» (JO-5)
- Categoría: Conceptos (menor). Generó: la sesión principal (Opus) en el chat, antes de escribir la spec; José aprobó con esa frase delante (O). La detectó la propia sesión.
- Evidencia en una línea: el mejor ensayo de la ronda 1 de la CNN fue SGD con lr = 0,0268, ~9 veces el techo del rango común (`results/data/m2/hpo_ensayos_cnn_propia_ronda1.json`; cifra de R, no releída). La premisa general «SGD con momento necesita un lr del orden de 10 veces el de Adam(W)» consta sin fuente: `TODO(cita)` si se usa como argumento.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | incompleto | no es un prompt a un subagente: frase literal a José en E/JO-5/afirmaciones_orquestador.md §1; contexto en P/JO-5.md |
| 2 Respuesta de la IA | presente | E/JO-5/afirmaciones_orquestador.md §1 |
| 3 Cómo se sospechó | presente | ídem (la propia sesión) |
| 4 Evidencia | presente | `hpo_ensayos_cnn_propia_ronda1.json` (existe) |
| 5 Corrección | presente | jose.md §3.3 D6 (rangos condicionados) |
| 6 Lección | falta | R no tiene campo 6 en este candidato |

### #13 — «La CNN desde cero está limitada por la capacidad» (JO-5)
- Categoría: Conceptos (menor). Generó: la sesión principal (Opus) al responder una pregunta de José (O). La reconoció ante la pregunta de José.
- Evidencia en una línea: un solo patrón en 15 ensayos no separa capacidad de datos escasos u optimización; en la ronda 2 ninguno de los mejores usa `ancho_base` 64 (mejor #9: 4 bloques, ancho 32; `results/data/m2/hpo_ensayos.json`, no releído).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | incompleto | frase literal en E/JO-5/afirmaciones_orquestador.md §2; no es un prompt a subagente |
| 2 Respuesta de la IA | presente | ídem |
| 3 Cómo se sospechó | presente | pregunta de José («¿por qué?») |
| 4 Evidencia | presente | `hpo_ensayos.json` (existe) |
| 5 Corrección | presente | D10 lo registra como hipótesis, no como hecho (R) |
| 6 Lección | falta | R no tiene campo 6 en este candidato |

### #14 — «La parada temprana actuó en las épocas 1 a 3 en 6 de 30» (JO-11)
- Categoría: Conceptos (menor). Generó: el redactor (Sonnet); el prompt `JO-11-redactor-tecnico.md` (l. 34) ya decía «paradas en épocas 1–3: verifica la cifra en `semillas/`» y MEMORIA lo decía sin verificar: origen probable en el orquestador (O). Detectó el verificador-matematico.
- Evidencia en una línea: `epoca_parada` es la época elegida (la mejor); la parada actúa 5 épocas después (paciencia 5). Ojo con la cita de R (ver §2, punto 4): el campo no está en el CSV que R cita, sino en `results/data/m2/semillas/*_seed<k>.json`.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-11-redactor-tecnico.md (l. 34) |
| 2 Respuesta de la IA | incompleto | R (paráfrasis) |
| 3 Cómo se sospechó | presente | R (el verificador leyó la definición de `epoca_parada`) |
| 4 Evidencia | incompleto | R cita un archivo que no contiene `epoca_parada`; sí está en `semillas/*_seed<k>.json` y `src/m2_conduccion/semillas.py` l. 221-222 |
| 5 Corrección | presente | P/JO-11-redactor-tecnico-2.md (E4: «la mejor época fue 1–3 en 6 de 30 de la CNN, 4 de 30 del ajuste fino») |
| 6 Lección | presente | R |

### #15 — «Casi con certeza el mismo conductor en otra pose» (JO-2c)
- Categoría: Conceptos (menor). Generó: el redactor (Sonnet) de JO-2 (S). Detectó la sesión principal: no hay identificador de conductor (D5 de JO-3).
- Evidencia en una línea: el conjunto no trae identificador de conductor; el blog 06 pasó a «probablemente … (sin identificador de conductor no se puede comprobar)».

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-2-redactor-tecnico.md |
| 2 Respuesta de la IA | incompleto | R y E/JO-2/README.md (C3) citan la frase; el blog original no está archivado |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | argumento por ausencia de identificador (D5); commit «refactor(m2): JO-2 quality fixes…» sin hash en R |
| 5 Corrección | presente | blog 06 |
| 6 Lección | falta | R no tiene campo 6 en este candidato |

### #16 — «Los mapas Grad-CAM de los aciertos se concentran en el conductor» (JO-12, H-3; aún no en el registro)
- Categoría: Conceptos. Generó: el redactor-tecnico (Sonnet) de JO-12 en `etica_m2.md`; el prompt le pedía describir solo lo que reportan `interpretabilidad/resumen.json` y el blog 06. Origen probable: el propio blog 06 (l. 789-791), que dice lo mismo sin excepción (S, heredado de otra IA). Detectó el cazador.
- Evidencia en una línea: miré `blog/docs/figures/m2/gradcam_aciertos.png`: en m2_01031 (acierto del ajuste fino, p = 1,00) el mapa más intenso cae sobre el parabrisas y no sobre el conductor; el CSV `results/data/m2/interpretabilidad/galeria.csv` lo marca como acierto del ajuste fino. **El blog 06 sigue diciendo «los mapas de los aciertos se concentran en la zona del conductor» sin esa excepción** (revisar: José; no lo edité).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-12-redactor-tecnico-etica.md (regla de Grad-CAM); P/JO-12-cazador-alucinaciones.md (punto 4, rostros y figuras) |
| 2 Respuesta de la IA | incompleto | texto original transcrito en `E/JO-12/texto_original_y_hallazgos.md` (no en git: `e3cb6e2` ya trae la corrección) |
| 3 Cómo se sospechó | incompleto | el encargo dice que el cazador abrió la figura; su informe no está archivado |
| 4 Evidencia | incompleto | `gradcam_aciertos.png` y `galeria.csv` (existen y confirman el contraejemplo); nada en E/JO-12/ |
| 5 Corrección | presente | commit e3cb6e2, `etica_m2.md` l. 156 |
| 6 Lección | falta | sin registro |

### #17 — «`models/m2/ajuste_fino.pt` se obtiene con `scripts/descargar_pesos_m2.py`» (JO-9)
- Categoría: Datos/Código (menor). Generó: la sesión principal (Opus) en el encargo (O). Lo detectó el implementador al compararlo con el script.
- Evidencia en una línea: el script solo trae los pesos ImageNet de ResNet-18; `ajuste_fino.pt` lo escribe JO-6 y está versionado (según R; no releí las l. 5 y 35-39 del script).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-9-implementador-4.md (punto 3) |
| 2 Respuesta de la IA | presente | R (el propio encargo) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | el prompt y `scripts/descargar_pesos_m2.py` (existe) |
| 5 Corrección | incompleto | R no la describe |
| 6 Lección | falta | sin lección en R |

### #18 — Pre-anotación de ángulo por IA corregida en 19 de 100 imágenes (JO-2b)
- Categoría: Datos del mundo real (visión). Generó: el analista-experimentos (Sonnet) como pre-anotador (S). Lo detectó la revisión de José. R: «error de etiquetado, no afirmación falsa con certeza; el comité decide si cuenta».
- Evidencia en una línea: ángulo, 19 correcciones (12 `no_determinable` resueltas y 7 cambios entre categorías); vehículo, 0 (`results/data/m2/eda/anotacion/muestra.csv`, `acuerdo.json`).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JO-2-analista-experimentos.md |
| 2 Respuesta de la IA | presente | columnas `*_ia` de `muestra.csv` |
| 3 Cómo se sospechó | presente | R (hojas `revision_NN.jpg`) |
| 4 Evidencia | presente | `muestra.csv`, `acuerdo.json` |
| 5 Corrección | presente | columnas `*_humano` como verdad (D8 de jose.md §3.1) |
| 6 Lección | falta | R no tiene campo 6 en este candidato |

### #19 — «2 / 0,95 son los umbrales más estrictos que no superan la guarda del 15 %» (JO-3b)
- Categoría: Conceptos (menor). Generó: la sesión principal (Opus) en el chat y en `jose.md` §3.2 D6; José aprobó con esa redacción (O). **No hay prompt a un subagente.** Lo detectó el implementador-experto.
- Evidencia en una línea: la guarda crece al aflojar el umbral, no al apretarlo; con d_H ≤ 2 el mayor grupo es 179 imágenes y con ≤ 4 es 2 607 (35,8 %) (`results/data/m2/particion/resumen.json`, `barrido_umbrales`, cifras de R).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | falta | R: «no hay prompt a un subagente»; solo el prompt que lo detectó: P/JO-3-implementador-experto-2.md |
| 2 Respuesta de la IA | incompleto | R (cita de la respuesta a José); sin archivo |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | `particion/resumen.json` (existe) |
| 5 Corrección | presente | D6 reformulado en jose.md |
| 6 Lección | presente | R |

### #20 — «El PESV exige a flotas de más de diez vehículos un programa de prevención de la distracción» (JO-12, H-2; aún no en el registro)
- Categoría: Conceptos/normativa (¿Bibliografía si Andrés acepta que atribuir a una norma lo que dice otra es un error de cita?). Generó: el redactor-tecnico (Sonnet) de JO-12 (S). Mezcla la Ley 1503 de 2011, art. 12 (obligación del PESV) con el programa mínimo de la Resolución 40595 de 2022. Detectó el cazador. No hay informe archivado.
- Evidencia en una línea: `docs/investigacion/JO-11_fuentes_preventivas.md` (l. 41-46) transcribe el art. 12 («flota superior a diez unidades, o que contrate o administre personal de conductores, deberá diseñar e implementar …») y el texto vigente de `etica_m2.md` (l. 190-192) los separa; el texto previo está transcrito en `E/JO-12/texto_original_y_hallazgos.md`.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente (por ausencia) | P/JO-12-redactor-tecnico-etica.md: pide fuentes de `JO-11_fuentes_preventivas.md` y no la frase |
| 2 Respuesta de la IA | incompleto | texto original transcrito en `E/JO-12/texto_original_y_hallazgos.md` (no en git) |
| 3 Cómo se sospechó | falta | informe del cazador no archivado |
| 4 Evidencia | incompleto | `JO-11_fuentes_preventivas.md` (fuente secundaria de proyecto, ya verificada por JO-11); no se contrastó con el Diario Oficial |
| 5 Corrección | presente | commit e3cb6e2 |
| 6 Lección | falta | sin registro |

### #21 — «Solo hay dos teléfonos y un país» / «un conjunto de otro país con otros teléfonos» como hechos (JO-12, H-1; aún no en el registro)
- Categoría: Datos del mundo real (menor). Generó: el redactor-tecnico (Sonnet) de JO-12 (S). Convierte en hecho lo que declara la fuente, sin verificar para el 91 % de imágenes de 640 × 480 sin EXIF. Detectó el cazador.
- Evidencia en una línea: el EXIF existe en 436 de 7 276 imágenes (404 motorola, 32 iPhone; confirmado por el script de JO-12, 54 comprobaciones, 53 correctas); para el resto no hay forma de comprobar el dispositivo ni el país. Esas comprobaciones no cubren la frase en cuestión.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente (por ausencia) | P/JO-12-redactor-tecnico-etica.md |
| 2 Respuesta de la IA | incompleto | texto original transcrito en `E/JO-12/texto_original_y_hallazgos.md` (no en git) |
| 3 Cómo se sospechó | falta | informe no archivado |
| 4 Evidencia | incompleto | E/JO-12/verificar_etica_m2.py y salida_verificacion.txt (solo cifras de EXIF); `results/data/m2/eda/ficha.json` |
| 5 Corrección | presente | e3cb6e2 (l. 130 y 193 ya con «según declara la fuente»; l. 118-119 con «no verificado para las imágenes de 640 × 480») |
| 6 Lección | falta | sin registro |

## 6. Recomendación para la cuenta final

M2 cubre **cuatro categorías**. Propuesta de cinco para la cuenta final (con respaldo archivado y, entre paréntesis, la salvedad):

1. **#1 — ráfagas (JO-3a, Datos del mundo real).** Error objetivo, de subagente sin que el prompt lo pidiera, con evidencia reproducible archivada (`E/JO-3/auditor-fugas/`, prueba xfail strict que fallaba con `9 == 0`) y consecuencia real (se rehízo la partición con D9). Salvedad: la versión previa de la config no está en git.
2. **#2 — nombre del conjunto (JO-10, Datos del mundo real).** Inventado por un subagente, el prompt no lo menciona, se contrasta con `ficha.json` y hay una prueba que lo prohíbe. Salvedad: sin E/JO-10/ ni informe del revisor-spec archivado. Alternativa de Datos: #7 (JO-3c, origen O).
3. **#3 — selección con prueba (JO-8, Conceptos).** El de mayor consecuencia metodológica y con prueba contrafactual en el repositorio. Salvedad: lo propuso la sesión principal (O), José lo aprobó, el efecto fue nulo y el informe del auditor no está archivado. Alternativa de Conceptos: #12 o #13 (JO-5, también O).
4. **#4 — desglose de las 17 no detectadas (JO-11, Matemáticas).** Error numérico de subagente, recontable con `ajuste_fino_predicciones_prueba.csv`. Salvedad: el informe del verificador no está archivado (su resumen está en `P/JO-11-redactor-tecnico-2.md`). Respaldo: #5 (74 falsas alarmas).
5. **#6 — `--set` (JO-4, Código).** Error de subagente reproducible ejecutando un comando, con commit de corrección. Es menor y falta el campo 6. Alternativas: #9 (JO-7, objetivo pero con prompt no confirmado) y #8 (JO-1, omisión más que falsedad).

Con 1, 2, 3 y 4 se cubren tres categorías; con el 5, cuatro. **Bibliografía queda sin cubrir por M2**: la única opción es registrar los localizadores imprecisos de `JO-1_fuentes_m2.md` (R, l. 1132-1139) o aceptar la reclasificación de #20, y ambas están flojas (el contenido de las citas era correcto; #20 no tiene texto previo). Conviene que el grupo la cubra desde M1 o desde los pendientes de JJ-9.

Descartes y salvedades que Andrés debería conocer: #16, #20 y #21 no están en el registro y no cuentan hasta registrarlos con su texto previo (no existe en git); #19 no tiene prompt a subagente; #18 no es una afirmación falsa; los candidatos O (#3, #7, #8, #12, #13, #14, #17, #19) son error de IA pero de la sesión principal, no del subagente. También hay verificaciones correctas que apoyan la sección (no son hallazgos): JO-1 (39 de 39 cifras de datos iguales y 117 de 155 citas literales verificadas, R l. 1096-1111) y JO-12 (53 de 54 cifras correctas, `E/JO-12/salida_verificacion.txt`).

## 7. Mensaje para Andrés (listo para pegar)

> Andrés: M2 deja **18** candidatos en `alucinaciones/registro.md` (JO-1 ×1, JO-2 ×3, JO-3 ×3, JO-4 ×1, JO-5 ×2, JO-7 ×1, JO-8 ×1, JO-9 ×1, JO-10 ×1, JO-11 ×4), no 17 como dice MEMORIA (su desglose suma 18), más 3 de JO-12 aún sin registrar (21 en total, sin numerar). Los ordené del más firme al más débil en `docs/aportes/hallazgos_m2.md`, con la tabla de los 6 campos por candidato. Mis cinco para la cuenta final: las ráfagas de JO-3a (Datos), el nombre inventado del conjunto de JO-10 (Datos), la selección del mejor modelo con prueba de JO-8 (Conceptos; origen en la sesión principal), el desglose de las 17 no detectadas de JO-11 (Matemáticas) y el `--set` de JO-4 (Código, menor). M2 cubre cuatro categorías y **no cubre Bibliografía** (hay un material dudoso: los localizadores imprecisos de `JO-1_fuentes_m2.md`, que el cazador decidió no registrar). Ningún candidato de M2 nace de una premisa humana; ocho nacen en el prompt o el chat de la sesión principal. Cosas que debes ajustar tú: la tabla «Cobertura» de `registro.md` omite 7 candidatos de M2 (JO-7, JO-9, JO-10 y los cuatro de JO-11); la entrada JO-11 de la parada temprana cita como evidencia un CSV que no tiene `epoca_parada` (está en `results/data/m2/semillas/*_seed<k>.json`); y solo hay carpetas de evidencia para JO-1, 2, 3, 5 y 12 (faltan informes archivados de verificadores/auditores de JO-4, 7, 8, 10 y 11). No edité `registro.md`.
