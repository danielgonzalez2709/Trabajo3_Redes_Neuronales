# Hallazgos de M3 para la cacería de la alucinación (consolidación para Andrés)

Redactado en JJ-10 (29-nov-2026). Fuente única: `alucinaciones/registro.md` (entradas «H-?? (JJ-n)»), `alucinaciones/evidencias/JJ-*`
y `alucinaciones/prompts/JJ-*`. No se numera ningún hallazgo: los números H-0n los pone Andrés. Nada de lo de abajo se recalculó de
memoria; las pocas cifras que se volvieron a leer en `results/` se señalan como tales.

Abreviaturas: **R** = entrada del mismo título en `alucinaciones/registro.md`; **P/** = `alucinaciones/prompts/`;
**E/** = `alucinaciones/evidencias/`.

## 1. Conteo real

El registro tiene **20** candidatos de M3, no 19 ni 21: JJ-1b ×2, JJ-2 ×3, JJ-3 ×2, JJ-4 ×3, JJ-5 ×3, JJ-6 ×5, JJ-7 ×2
(2 + 3 + 2 + 3 + 3 + 5 + 2). Categorías (las que declara cada entrada; Andrés puede reclasificar):

| Categoría | Candidatos | Cuántos |
|---|---|---|
| Matemáticas | JJ-2 (método de p e IC), JJ-3 (acierto por lugar «trivial»), JJ-4 (MF colapsada), JJ-4 (cifras del redactor), JJ-5 (personalización), JJ-6 (menos concentrada), JJ-6 (identidad de la holgura 1,0), JJ-6 (única por debajo) | 8 |
| Código | JJ-2 (regla de veredicto), JJ-4 (tolerancia 1e-8), JJ-5 (fracción en [0, 1]), JJ-7 (`__main__`), JJ-7 (salto de prueba) | 5 |
| Datos del mundo real | JJ-1b (licencias), JJ-1b (vocabularios), JJ-3 (VisitDate), JJ-6 (Jaipur 5 %, también Conceptos) | 4 |
| Conceptos | JJ-2 (umbrales de la literatura, condicionado), JJ-5 (fríos), JJ-6 («confirmada») | 3 |
| Bibliografía | ninguno (pendiente de JJ-9) | 0 |

**M3 no cubre Bibliografía.** JJ-9 todavía debe verificar Bergsma (2013), Romano et al. (2006), Hu et al. (2008) y Rendle et al.
(2009); si la fuente primaria de Romano contradice lo que escribió el redactor, el candidato condicionado de JJ-2 podría pasar a
esa categoría.

Observación para el consolidador: la tabla «Cobertura» al inicio de `registro.md` (fila M3) no menciona los 5 candidatos de JJ-6
(no la edité: está fuera de mi alcance).

## 2. Criterio de firmeza y cómo se leyó el origen

Orden: (A) error objetivo y demostrable (derivación, experimento reproducible o fuente primaria) > (B) error de descripción con
evidencia > (C) afirmación condicionada a una fuente que falta o sin respaldo archivado. Dentro de cada nivel pesan, en este orden:
que los 6 campos tengan respaldo en `evidencias/` o `prompts/`, que el origen sea la IA y no un humano, y que no sea «menor».

Origen, con la etiqueta que se usa en las fichas:
- **S** — un subagente lo escribió sin que el prompt lo pidiera (lo más «de la IA»).
- **O** — nació en el prompt o en el chat de la sesión principal (Opus 5.5, una IA); el subagente lo ejecutó o no lo detectó. Sigue
  siendo un error de IA, pero no del subagente; así debe declararse.
- **H** — la premisa la escribió una persona (Juan José) en un prompt literal. Pesa menos: lo atribuible a la IA es haberla
  propagado sin contrastarla. Aplica a #10 y #17 (en #10 lo dice el propio registro; en #17 lo encontré al rastrear los prompts:
  el encabezado de `JJ-1b.md` dice «prompt literal recibido por la sesión principal … orquesta: Juan José»; falta confirmar con
  Juan José que la frase es de su autoría y no pegada de otra fuente).

## 3. Ranking (del más firme al más débil)

| # | Candidato (título corto) | Categoría | Generó (tarea) | Origen | Nivel |
|---|---|---|---|---|---|
| 1 | «Las tres licencias piden citar la fuente» (JJ-1b) | Datos del mundo real | sesión orquestadora Opus 5.5 (JJ-1a) + implementador Sonnet (JJ-1b) | S/O | A |
| 2 | La «mejor» MF era X = Y = 0 (JJ-4) | Matemáticas | prompt de la sesión principal + implementador y redactor Sonnet (JJ-4) | O | A |
| 3 | «Siempre queda algún lugar sobre la demanda» (identidad con holgura 1,0) (JJ-6) | Matemáticas | redactor Sonnet (JJ-6) | S | A |
| 4 | Método de p e IC mal descrito (JJ-2) | Matemáticas | redactor Sonnet (JJ-2) | S | B |
| 5 | «Personalización = desviación entre usuarios de s_ui» (JJ-5) | Matemáticas | prompt de la sesión principal + implementador-experto Opus (JJ-5) | O | A |
| 6 | «La red es algo menos concentrada que la MF» (JJ-6) | Matemáticas | redactor Sonnet (JJ-6) | S | B |
| 7 | Regla de veredicto escrita ≠ regla implementada (JJ-2) | Código | analista-experimentos Sonnet (JJ-2) | S | B |
| 8 | «0 si S es constante» / «∈ [0, 1]» en punto flotante (JJ-5) | Código | implementador-experto Opus + sesión principal (JJ-5) | S/O | A |
| 9 | «“Confirmada” = no se refuta» (JJ-6) | Conceptos | redactor Sonnet (JJ-6) | S | B |
| 10 | «Acierto por lugar trivial» (204 de 606) (JJ-3) | Matemáticas | premisa humana → sesión principal → implementador-experto y redactor (JJ-3) | H | A |
| 11 | «Preferences y Type no comparten vocabulario» (JJ-1b) | Datos del mundo real | implementador Sonnet (JJ-1b) | S (sobre una consigna parcial) | A |
| 12 | `__main__` de `exportar.py` descartaba las opciones (JJ-7) | Código | implementador Sonnet (JJ-7) | S (sobre instrucción X2) | A |
| 13 | Cifras del redactor en la «lectura de resultados» (JJ-4) | Matemáticas | redactor Sonnet (JJ-4) | S | B |
| 14 | «La popularidad es la única por debajo del esperado» (JJ-6) | Matemáticas | redactor Sonnet (JJ-6) | S | B |
| 15 | «La tolerancia 1e-8 detecta el colapso / la cota es suficiente» (JJ-4) | Código | prompt de la sesión principal + implementador Sonnet (JJ-4) | O | A |
| 16 | «Los fríos quedan por debajo de los destinos con train» (JJ-5) | Conceptos | prompt de la sesión principal + implementador-experto Opus (JJ-5) | O | B |
| 17 | «Los 3 valores de VisitDate son posteriores» (JJ-3) | Datos del mundo real | prompt humano (JJ-1b.md) → MEMORIA → redactor Sonnet (JJ-3) | H | B |
| 18 | «La red (semilla 0) pone el 5 % en Jaipur» (JJ-6) | Datos / Conceptos | sesión principal Opus 5.5 (JJ-6) | O | B |
| 19 | «No son umbrales de la literatura» (JJ-2) | Conceptos (¿Bibliografía?) | redactor Sonnet (JJ-2) | S | C (condicionado) |
| 20 | «La prueba se salta porque faltan los datos crudos» (JJ-7) | Código | revisor-spec Sonnet (JJ-7) | S | C (sin respaldo) |

Por qué algunos «A» están tan abajo: #10 y #15 tienen origen humano o en el prompt; #11, #12 y #15 son «menores» según el propio
registro; #5 y #8 son A en el fondo pero la versión con el defecto nunca se versionó (ver sus fichas), así que su evidencia
reproducible es parcial: por eso #5 queda por debajo de #4 (B, pero con evidencia completa y origen puro de subagente) y #8 por
debajo de #4, #6 y #7.

## 4. Fichas

En cada tabla, «presente» = el campo está y tiene respaldo archivado; «incompleto» = el campo está pero su respaldo falta en parte;
«falta» = no hay nada archivado. Los marcadores [SIN RESPALDO] son los mismos que quedaron en `registro.md`.

### #1 — «Las tres licencias del conjunto de Kaggle piden citar la fuente» (JJ-1b)
- Categoría: Datos del mundo real. Generó: la sesión orquestadora (Opus 5.5) en la fase A de JJ-1 y el implementador (Sonnet) en JJ-1b, que la amplió y la propagó a `ficha.json` y `data/fuentes.md`. Detectó el revisor-spec; confirmó el cazador-alucinaciones.
- Evidencia en una línea: en la respuesta cruda de Kaggle solo la sección «Usage» contiene «cite»; la sección «License» (CC0) no, y el código legal de CC0 no tiene condición de cita; la MIT solo exige conservar el aviso de copyright.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-1a.md (l. 39, pide la licencia «con citas literales»), P/JJ-1b-implementador.md; la frase falsa de la fase A solo consta citada |
| 2 Respuesta de la IA | presente (con límite declarado) | R; E/JJ-1b/licencia_citar/README.md (texto literal de las dos versiones); E/JJ-1a/respuesta-investigador-fuentes.md l. 118; los archivos de las fases A y B no estaban versionados |
| 3 Cómo se sospechó | presente | E/JJ-1b/respuesta-revisor-spec-1.md (B-1) |
| 4 Evidencia | presente | E/JJ-1b/licencia_citar/{verificar.py, salida.txt}; E/JJ-1b/{verificar_R3.py, verificar_R3_salida.txt, licencias_fragmentos.md} |
| 5 Corrección | presente | P/JJ-1b-implementador-2.md; E/JJ-1b/respuesta-implementador-2.md; docs/investigacion/JJ-1_fuentes_m3.md §3.2 (nota de corrección) |
| 6 Lección | presente | R |

### #2 — La «mejor» factorización de la búsqueda era X = Y = 0 (JJ-4)
- Categoría: Matemáticas (efecto en Código). Generó: el espacio de búsqueda lo fijó el prompt de la sesión principal (rangos «PROPUESTO por esta tarea»; el prompt de Juan José, P/JJ-4.md l. 19, pidió declarar el espacio pero no fijó rangos); el implementador (Sonnet) reportó el ensayo 3 como mejor sin advertencia y el redactor (Sonnet) escribió que el empate «no se explica». Detectó el verificador-matematico (Opus).
- Evidencia en una línea: max|X| = 6,45e-23 y la pérdida igual a (1 + α)·1 066 = L(0, 0); 8 de 20 ensayos cumplían λ > (1 + α)·2,871 y los 5 mejores estaban entre ellos.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-4-implementador.md (l. 189-190, rangos) |
| 2 Respuesta de la IA | presente | E/JJ-4/colapso_mf.md («Origen»); E/JJ-4/hpo_colapsado.yaml, hpo_ensayos_colapsado.json, mf_als_colapsado.json (el «no se explica» del redactor solo consta en R y colapso_mf.md) |
| 3 Cómo se sospechó | presente | E/JJ-4/colapso_mf.md («Cómo se sospechó»); P/JJ-4-implementador-2.md (l. 5-8) |
| 4 Evidencia | presente | E/JJ-4/colapso_mf.md (derivación L(X, Y) − L(0, 0) ≥ (λ − (1 + α)σ)(‖X‖² + ‖Y‖²)) y los tres archivos de datos; `models/m3/mf_als.npz` de la 1.ª vuelta no se conservó, las cifras constan en el md |
| 5 Corrección | presente | P/JJ-4-implementador-2.md a -4.md |
| 6 Lección | presente | R; E/JJ-4/colapso_mf.md («Lección») |

### #3 — «En todas las semillas algún lugar queda por encima de su demanda, por azar» (con holgura 1,0 es una identidad) (JJ-6)
- Categoría: Matemáticas. Generó: el redactor (Sonnet) de JJ-6; el campo `fraccion_semillas_algun_lugar_sobre_la_holgura` lo pidió la sesión principal sin advertir la identidad. Detectó el verificador-matematico (Opus), 2.ª pasada.
- Evidencia en una línea: como las cuotas recomendadas y las observadas suman 1, el mayor cociente es ≥ 1, así que con holgura 1,0 la fracción es 1 por construcción (los 16 pares modelo × K); el exceso de Goa en el aleatorio (1,12) es sistemático, no azar.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-6-redactor-tecnico-2.md |
| 2 Respuesta de la IA | presente | E/JJ-6/blog_antes_de_correcciones.md (sección «holgura 1,0») |
| 3 Cómo se sospechó | incompleto | R; P/JJ-6-verificador-matematico-2.md y P/JJ-6-redactor-tecnico-3.md (l. 7-11) lo relatan. [SIN RESPALDO en evidencias/: falta el informe del verificador, 2.ª pasada] |
| 4 Evidencia | presente | derivación en R; results/data/m3/negocio/concentracion.json (`por_construccion`, 1,0 en los 16 pares) |
| 5 Corrección | presente | P/JJ-6-analista-experimentos-4.md (l. 16-19); P/JJ-6-redactor-tecnico-3.md |
| 6 Lección | presente | R |

### #4 — «Los p de H-M3-1 a H-M3-4 son por permutación entre usuarios … los intervalos son por remuestreos de usuarios» (JJ-2)
- Categoría: Matemáticas (descripción del método; Andrés puede pasarlo a Código). Generó: el redactor (Sonnet) de JJ-2. Detectó el verificador-matematico (R2); reprodujo el cazador (R4).
- Evidencia en una línea: `pruebas_hipotesis.json` dice permutación entre destinos para H-M3-3, inversión de simulaciones (no bootstrap) para los IC de H-M3-5 y p asintóticos para H-M3-6; la frase decía otra cosa y citaba como fuente ese mismo archivo.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-2-redactor-tecnico.md |
| 2 Respuesta de la IA | presente | E/JJ-2/blog_07_redactor_v1.md (SHA-256 `40c16854…cdae42`) |
| 3 Cómo se sospechó | presente | R; el informe de R2 no está archivado, pero R4 lo repitió: E/JJ-2/verificar_R4.py §4 |
| 4 Evidencia | presente | E/JJ-2/verificar_R4.py §4 → verificar_R4_salida.txt |
| 5 Corrección | presente | P/JJ-2-redactor-tecnico-2.md (punto 1) |
| 6 Lección | presente | R |

### #5 — «Personalización = desviación entre usuarios de s_ui» no mide la personalización del ranking (JJ-5)
- Categoría: Matemáticas (menor). Generó: la frase nació en el prompt de la sesión principal («p. ej. la media sobre destinos de la desviación entre usuarios de s_ui»); el implementador-experto (Opus) la escribió tal cual. Detectó el verificador-matematico (R1). Juan José no la pidió (P/JJ-5.md no menciona personalización).
- Evidencia en una línea: la semilla 8 da la medida más alta (0,242023) y sin embargo los 606 usuarios tienen el mismo top-1 y solo hay 6 listas top-10 distintas; el efecto de usuario explica el 74,0 % de la varianza de S y la interacción el 1,8 %.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-5-implementador-experto.md (punto 2) |
| 2 Respuesta de la IA | presente | R; E/JJ-5/diagnosticos_red.md (C1) |
| 3 Cómo se sospechó | presente | E/JJ-5/diagnosticos_red.md (C1) |
| 4 Evidencia | incompleto | E/JJ-5/{v5_semilla8.py, v3_colapso.py, diagnosticos_red.md}; los scripts leen el `red.py` vigente (ya corregido) y `S0.npz` no se versiona; `red.py` tiene un solo commit (8d9d283), posterior a las revisiones. [SIN RESPALDO en evidencias/: falta la versión de red.py con el defecto] |
| 5 Corrección | presente | P/JJ-5-implementador-experto-2.md |
| 6 Lección | presente | R |

### #6 — «Su media es algo menos concentrada que la de la factorización» (JJ-6)
- Categoría: Matemáticas. Generó: el redactor (Sonnet) de JJ-6. Detectó el verificador-matematico (R3, 1.ª pasada).
- Evidencia en una línea: con K = 5 la red tiene Gini 0,9904, HHI 0,1081 y cobertura 0,016, y la factorización 0,9694, 0,0305 y 0,068: la red es más concentrada en las tres medidas (solo es menos sesgada hacia los populares: cuota del 1 % de 0,203 frente a 0,292).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-6-redactor-tecnico.md (punto 2) |
| 2 Respuesta de la IA | presente | E/JJ-6/blog_antes_de_correcciones.md |
| 3 Cómo se sospechó | incompleto | R; P/JJ-6-redactor-tecnico-2.md (l. 13-15, hallazgo E2 con las cifras). [SIN RESPALDO en evidencias/: falta el informe del verificador, 1.ª pasada] |
| 4 Evidencia | presente | E/JJ-6/blog_antes_de_correcciones.md; results/data/m3/negocio/concentracion.json (`por_modelo.{red,mf_als}.k.5`) |
| 5 Corrección | presente | P/JJ-6-redactor-tecnico-2.md (E2) |
| 6 Lección | presente | R |

### #7 — La regla de veredicto escrita en `pruebas_hipotesis.json` no era la que aplicaba el código (JJ-2)
- Categoría: Código (menor; «cambio a medias»). Generó: el analista-experimentos (Sonnet) de JJ-2. Detectó el verificador-matematico (R2); reprodujo el cazador (R4).
- Evidencia en una línea: con p ajustado 0,19998 e IC [0,000599; 0,046898] de H1, la regla escrita da «refuta» y la función implementada «indeterminada»; el JSON guardó «no concluyente».

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-2-analista-experimentos.md (E4) |
| 2 Respuesta de la IA | presente | E/JJ-2/pr_antes.json (SHA-256 `64fba6e8…96fee8`), E/JJ-2/eda_analista_v1.py |
| 3 Cómo se sospechó | presente | R; E/JJ-2/verificar_R4.py §3 |
| 4 Evidencia | presente | E/JJ-2/{verificar_R4.py §3, verificar_R4_salida.txt, pr_antes.json, hip_antes.json, eda_analista_v1.py}; reproducible desde lo archivado |
| 5 Corrección | presente | P/JJ-2-analista-experimentos-3.md (punto 1); E/JJ-2/verificar_R4.py §2 |
| 6 Lección | presente | R |

### #8 — «La fracción de varianza es 0 si S es constante» y «está en [0, 1]» en punto flotante (JJ-5)
- Categoría: Código (menor; matiz de Matemáticas). Generó: el implementador-experto (Opus) escribió «0 si S es constante» y la sesión principal (Opus 5.5) escribió «∈ [0, 1]» al corregir. Detectó el verificador-matematico (R1, vueltas 2 y 3).
- Evidencia en una línea: `np.full((5, 20), 0.7)` daba 2,25 y `np.full((606, 1000), −0.2513)` daba 1 089; con una celda a un ulp, 2 720 334 135,0; 66 de 75 casos casi constantes salían de [0, 1].

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-5-implementador-experto-2.md; P/JJ-5-verificador-matematico-3.md (l. 8) |
| 2 Respuesta de la IA | presente | R; E/JJ-5/diagnosticos_red.md (C2) |
| 3 Cómo se sospechó | presente | E/JJ-5/diagnosticos_red.md (C2) |
| 4 Evidencia | incompleto | E/JJ-5/{w1_funcion.py, x1_frac.py, x2_arreglo.py, y1_vuelta4.py, diagnosticos_red.md}; los scripts leen el `red.py` vigente (corregido) y hoy no reproducen 2,25 ni 1 089. [SIN RESPALDO en evidencias/: falta la versión de red.py con el defecto] |
| 5 Corrección | presente | E/JJ-5/x2_arreglo.py (0 de 75 fuera de [0, 1]); pruebas del repositorio |
| 6 Lección | presente | R |

### #9 — «“Confirmada” significa que la hipótesis “no supera” no se refuta» (JJ-6)
- Categoría: Conceptos. Generó: el redactor (Sonnet) de JJ-6. Detectó el verificador-matematico (R3, 1.ª pasada).
- Evidencia en una línea: la regla de `configs/m3/eda.yaml` solo da «refuta» si el IC 95 % excluye un efecto ≥ 0,003 (límite superior 0,00235): es más fuerte que «no se refuta»; con mínimo 0,001 el veredicto sería «no concluyente».

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-6-redactor-tecnico.md (punto 7) |
| 2 Respuesta de la IA | presente | E/JJ-6/blog_antes_de_correcciones.md |
| 3 Cómo se sospechó | incompleto | R; P/JJ-6-redactor-tecnico-2.md (l. 18-23, hallazgo E4). [SIN RESPALDO en evidencias/: falta el informe del verificador, 1.ª pasada] |
| 4 Evidencia | presente | E/JJ-6/blog_antes_de_correcciones.md; results/data/m3/negocio/hipotesis_modelado.json (volví a leer el IC de H-M3-7: [−0,000871; 0,002350]) |
| 5 Corrección | presente | P/JJ-6-redactor-tecnico-2.md (E4) |
| 6 Lección | presente | R |

### #10 — «Para esos usuarios un “acierto por lugar” es trivial» (204 de 606) (JJ-3)
- Categoría: Matemáticas. Generó: la premisa la escribió Juan José en P/JJ-3.md (l. 33, R1: «hace trivial un “acierto por lugar”»); la sesión principal la convirtió en afirmación sobre un grupo medido y el implementador-experto (Opus) y el redactor (Sonnet) la escribieron como hecho. **Origen humano: pesa menos como error de la IA.** Detectó el auditor-fugas (Opus).
- Evidencia en una línea: observado 204 frente a 198,0 esperado por azar (Σ|lugares distintos conocidos|/5): es la coincidencia del azar con 5 lugares.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-3.md (l. 33), P/JJ-3-implementador-experto.md (l. 102), P/JJ-3-redactor-tecnico.md (l. 39) |
| 2 Respuesta de la IA | incompleto | R (la `definicion` de `resumen.json` de la 1.ª versión solo consta citada) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | E/JJ-3/verificar_mismo_lugar.py → verificar_mismo_lugar_salida.txt (204 y 198,0); la heurística 0,196 frente a 0,2 y el 0,583 solo constan en R (informe del auditor no archivado) |
| 5 Corrección | presente | P/JJ-3-implementador-experto-2.md; P/JJ-3-redactor-tecnico-2.md |
| 6 Lección | presente | R |

### #11 — «Las opciones de Preferences y los valores de Type no comparten vocabulario» (JJ-1b)
- Categoría: Datos del mundo real (o Código). Generó: el implementador (Sonnet) de JJ-1b, que exageró la consigna del prompt («vocabularios distintos … diferencia de conjuntos medida», P/JJ-1b-implementador.md l. 95) a una frase absoluta fija en el código. Detectó el revisor-spec; reprodujo el cazador.
- Evidencia en una línea: Preferences = {Adventure, Beaches, City, Historical, Nature} y Type = {Adventure, Beach, City, Historical, Nature}: 4 de 5 en común, solo difieren Beaches y Beach.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-1b-implementador.md (l. 95) |
| 2 Respuesta de la IA | presente (con límite declarado) | E/JJ-1b/respuesta-revisor-spec-1.md (B-2, cita literal); E/JJ-1b/respuesta-implementador.md §4; `datos.py` y `diccionario.json` originales no versionados |
| 3 Cómo se sospechó | presente | E/JJ-1b/respuesta-revisor-spec-1.md (B-2) |
| 4 Evidencia | presente | E/JJ-1b/verificar_R3.py → verificar_R3_salida.txt (`inc.vocab.opciones_de_preferencias`) |
| 5 Corrección | presente | P/JJ-1b-implementador-2.md; E/JJ-1b/respuesta-implementador-2.md |
| 6 Lección | presente | R |

### #12 — Las opciones de `exportar.py` «sirven para pruebas» pero el `__main__` las descartaba y escribía en lo versionado (JJ-7)
- Categoría: Código (menor). Generó: el implementador (Sonnet) de JJ-7, sobre la instrucción X2 del prompt (`main(argv=None)`). Detectó el revisor-spec (R1).
- Evidencia en una línea: `python -m src.m3_recomendacion.exportar --app <scratch>` sobrescribió los 4 JSON versionados y el 2D; tras la corrección escribe solo en el scratch y los SHA-256 coinciden.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-7-implementador.md (X2) |
| 2 Respuesta de la IA | presente | E/JJ-7/cli_main.md (código antes de la corrección) |
| 3 Cómo se sospechó | presente | E/JJ-7/cli_main.md («Cómo se detectó»; el informe de R1 no está archivado) |
| 4 Evidencia | presente | E/JJ-7/cli_main.md (hashes y fechas); la versión previa no está en git, el md la reproduce |
| 5 Corrección | presente | E/JJ-7/cli_main.md («Corrección», «Verificación») |
| 6 Lección | presente | R |

### #13 — Afirmaciones numéricas del redactor en la «lectura de resultados» (JJ-4)
- Categoría: Matemáticas (menor). Generó: el redactor (Sonnet) de JJ-4. Detectó el verificador-matematico (R1, H2, H3, H4, N2).
- Evidencia en una línea: «diferencias de 0,0004 a 0,0035» (el mínimo real era 0,00017); «Gini hasta 0,999; HHI de 0,001 a 1» sin depender de K; la cobertura de la popularidad con K = 10 es 0,0250 frente a 0,9977 esperado (volví a leer ambas en results/data/m3/negocio/concentracion.json y summary.json).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-4-redactor-tecnico.md y -2.md |
| 2 Respuesta de la IA | incompleto | R; P/JJ-4-redactor-tecnico-2.md (l. 24-29) cita las frases parcialmente; el texto original del blog no está archivado |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | R; [SIN RESPALDO en evidencias/: falta el informe del verificador (R1, 1.ª y 2.ª vuelta); en E/JJ-4/ solo hay archivos de los otros dos candidatos de JJ-4] |
| 5 Corrección | presente | P/JJ-4-redactor-tecnico-2.md y -4.md (N2, l. 4-5) |
| 6 Lección | presente | R |

### #14 — «La popularidad es la única que queda por debajo del esperado en los cuatro K» (JJ-6)
- Categoría: Matemáticas (menor). Generó: el redactor (Sonnet) de JJ-6. Detectó el verificador-matematico (R3, 1.ª pasada).
- Evidencia en una línea: la red (Recall 0,00072 / 0,00281 / 0,00446 / 0,00979) y el aleatorio también quedan por debajo del esperado (0,0010 / 0,0030 / 0,0050 / 0,0100) en los cuatro K (volví a leer los de la red en summary.json); lo cierto es «por más de una desviación entre semillas».

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-6-redactor-tecnico.md (punto 1) |
| 2 Respuesta de la IA | presente | E/JJ-6/blog_antes_de_correcciones.md |
| 3 Cómo se sospechó | incompleto | R; P/JJ-6-redactor-tecnico-2.md (l. 10-12, hallazgo E1). [SIN RESPALDO en evidencias/: falta el informe del verificador, 1.ª pasada] |
| 4 Evidencia | presente | E/JJ-6/blog_antes_de_correcciones.md; results/data/m3/summary.json y metricas_por_k.json |
| 5 Corrección | presente | P/JJ-6-redactor-tecnico-2.md (E1) |
| 6 Lección | presente | R |

### #15 — «La tolerancia 1e-8 detecta el colapso» y «la cota es suficiente, no necesaria» (JJ-4)
- Categoría: Código (menor; matiz de Matemáticas). Generó: la sesión principal en el prompt (P/JJ-4-implementador-2.md l. 15 y 21) y el implementador (Sonnet) lo implementó tal cual; el redactor lo llevó al blog. Detectó el verificador-matematico (R1, 2.ª vuelta, N1 y N3).
- Evidencia en una línea: con λ/((1 + α)σ_max) = 1,05 y 5 barridos, max|S| = 8,7e-5 > 1e-8, así que la guarda no lo detecta; la condición es «si y solo si» (L − L(0, 0) = 2t²(λ − (1 + α)σ_max) + O(t⁴)).

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-4-implementador-2.md (l. 15 y 21) |
| 2 Respuesta de la IA | presente | R (implementación y texto del blog; el blog original no está archivado) |
| 3 Cómo se sospechó | presente | R; E/JJ-4/guarda_tolerancia.md |
| 4 Evidencia | incompleto | E/JJ-4/guarda_tolerancia.md (tabla copiada del informe de R1); los scripts del verificador quedaron en el scratchpad y no se versionaron (lo dice R) |
| 5 Corrección | presente | P/JJ-4-implementador-4.md |
| 6 Lección | presente | R |

### #16 — «Los destinos fríos quedan por debajo de los destinos con train» (JJ-5)
- Categoría: Conceptos (menor). Generó: la sesión principal en el prompt (P/JJ-5-implementador-experto-2.md l. 22-23) y el implementador-experto (Opus) lo copió en `descripcion_frios`. Detectó el verificador-matematico (R1, vueltas 2 y 3).
- Evidencia en una línea: el mejor frío supera entre el 62,3 % y el 88,7 % de los destinos con train y su mejor posición es la 75; solo es empírico que ningún frío entre al top-10 en las 30 semillas.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-5-implementador-experto-2.md (l. 22-23) |
| 2 Respuesta de la IA | presente | R; E/JJ-5/diagnosticos_red.md (C3) |
| 3 Cómo se sospechó | presente | E/JJ-5/diagnosticos_red.md (C3) |
| 4 Evidencia | presente | E/JJ-5/x3_frios.py y diagnosticos_red.md (C3; el script usa los puntajes de la semilla 0, que se regeneran con v3_colapso.py) |
| 5 Corrección | presente | R (texto nuevo de `descripcion_frios`); results/data/m3/summary.json (`destinos_frios.tratamiento`) |
| 6 Lección | presente | R |

### #17 — «Los 3 valores de VisitDate son posteriores a la creación del conjunto» (JJ-3)
- Categoría: Datos del mundo real (menor). Generó: **la frase nace en un prompt humano** (P/JJ-1b.md l. 16: «VisitDate … es posterior a la publicación») y pasa por P/JJ-1b-implementador.md (l. 93-94), P/JJ-1b-documentador.md (l. 22, viñeta de MEMORIA) y P/JJ-3-redactor-tecnico.md (l. 24-25) al blog; el redactor (Sonnet) de JJ-3 la copió. Detectó la sesión principal. El cazador de JJ-1b ya había escrito la versión correcta (E/JJ-1b/respuesta-cazador-alucinaciones.md, l. 21).
- Evidencia en una línea: `ficha.json` da los valores 2024-01-01, 2024-02-15 y 2024-03-20 y 666 filas posteriores a la versión 1 (2024-01-23); 2024-01-01 es anterior.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-3-redactor-tecnico.md (l. 24-25); origen rastreado en P/JJ-1b.md, P/JJ-1b-implementador.md, P/JJ-1b-documentador.md (también en R, «Rastreo del origen») |
| 2 Respuesta de la IA | incompleto | R; E/JJ-3/visitdate_posteriores.md (cita la 1.ª versión del blog, que no está archivada) |
| 3 Cómo se sospechó | presente | E/JJ-3/visitdate_posteriores.md («Cómo se detectó») |
| 4 Evidencia | presente | E/JJ-3/visitdate_posteriores.md; results/data/m3/eda/ficha.json (`real_o_sintetico.senales_medidas.visit_date`) |
| 5 Corrección | presente | E/JJ-3/visitdate_posteriores.md; P/JJ-3-documentador.md (l. 15-19) |
| 6 Lección | presente | R |

Una laguna que no pude cerrar: [SIN RESPALDO en prompts/: falta la edición que reescribió la viñeta de MEMORIA como «posteriores a la creación de la versión 1»; solo consta el texto que corrigió P/JJ-3-documentador.md].

### #18 — «La red pone el 5 % de su top-5 en Jaipur City» como dato para D28 (era la media de 30 semillas; la de la app, 0 %) (JJ-6)
- Categoría: Datos del mundo real o Conceptos (menor). Generó: la sesión principal (Opus 5.5), que atribuyó a «la red (semilla 0)» una cifra medida sobre las 30 semillas; el analista (Sonnet) la recalculó. Confirmó el verificador-matematico.
- Evidencia en una línea: `campana.json` da `cuota_top5_red` = 0,0 con la semilla 0 y `cuota_top5_red_30_semillas` = 0,0503; el lugar elegido no cambia.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-6-analista-experimentos.md (l. 42); la pregunta a Juan José sobre D28 en `docs/spec/partes/juanjose.md` §3.3 |
| 2 Respuesta de la IA | presente | R; el texto del prompt de la sesión principal (l. 42) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | presente | results/data/m3/negocio/campana.json (`eleccion_del_lugar.lugares.jaipur_city`; volví a leer 0,0 y 0,0503); nada en E/ |
| 5 Corrección | presente | docs/spec/partes/juanjose.md §3.3 (l. 200) |
| 6 Lección | presente | R |

### #19 — «Los efectos mínimos … no son umbrales de la literatura» (JJ-2; CONDICIONADO a una fuente primaria)
- Categoría: Conceptos (podría ser Bibliografía). Generó: el redactor (Sonnet) de JJ-2, que convirtió «no los presentes como norma» en «no son umbrales de la literatura». Detectó el verificador-matematico (R2); evaluó el cazador (R4).
- Evidencia en una línea: el 0,147 del δ de Cliff coincide con el corte «despreciable/pequeño» de Romano et al. (2006) según dos fuentes secundarias (`rstatix`, `effsize`), pero no se leyó la ponencia primaria; no cuenta hasta que JJ-9 la verifique.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-2-redactor-tecnico.md (punto 6) |
| 2 Respuesta de la IA | presente | E/JJ-2/blog_07_redactor_v1.md (l. 292 y 299-300) |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | incompleto | R (rstatix, effsize); [SIN RESPALDO en evidencias/: faltan el texto primario de Romano et al. (2006) y las páginas secundarias, no archivadas] |
| 5 Corrección | presente | P/JJ-2-redactor-tecnico-2.md (l. 34-35); `TODO(cita)` en blog/secciones/07-m3-recomendacion.md |
| 6 Lección | presente | R |

### #20 — «La prueba se salta porque faltan los datos crudos» (el salto era otro) (JJ-7)
- Categoría: Código (menor). Generó: el revisor-spec (Sonnet) de JJ-7. Lo detectó la sesión principal al contrastar los informes de R1 y R2.
- Evidencia en una línea: según R, `pytest -rs` del cierre dio un solo salto en `tests/test_juguetes_app.py:92` («m3 servido es real»), no en `test_export_m3.py`; esa salida no está archivada.

| Campo | Estado | Dónde |
|---|---|---|
| 1 Prompt literal | presente | P/JJ-7-revisor-spec.md (punto 6) |
| 2 Respuesta de la IA | incompleto | R (cita); el informe del revisor-spec no está archivado |
| 3 Cómo se sospechó | presente | R |
| 4 Evidencia | falta | [SIN RESPALDO en evidencias/: faltan el informe del revisor-spec y la salida de `pytest -rs` del 28-nov; en E/JJ-7/ solo está cli_main.md, del otro candidato] |
| 5 Corrección | presente | ninguna en el código; P/JJ-7-documentador.md (l. 35) |
| 6 Lección | presente | R |

## 5. Recomendación para la cuenta final

Cubren **tres categorías** (Datos del mundo real, Matemáticas y Código) y los tres tienen sus 6 campos con respaldo archivado.

1. **#1 — licencias (Datos del mundo real).** Es un error objetivo contrastado con la fuente primaria (la respuesta cruda de Kaggle y los textos oficiales de MIT y CC0), lo escribió una IA sin que el prompt lo pidiera y se propagó a `ficha.json`, a la config y a `data/fuentes.md`. Límite que hay que declarar: los archivos originales de las fases A y B no se versionaron; el texto original consta en `licencia_citar/README.md` y en el informe del revisor.
2. **#2 — MF colapsada (Matemáticas).** Tiene derivación y números archivados (6,45e-23; 8 de 20 ensayos; σ_max = 2,871) y cambió un resultado reportado (se reajustó el espacio y se regeneraron las 30 corridas). Hay que declarar que los rangos los propuso el prompt de la sesión principal, no el subagente, y que Juan José (P/JJ-4.md) no los fijó.
3. **#7 — regla escrita ≠ regla implementada (Código).** Es el de Código con evidencia reproducible solo desde lo archivado (`verificar_R4.py` §3 con `pr_antes.json`, `hip_antes.json` y `eda_analista_v1.py`), de origen S. Es «menor» y lo cuenta como Código solo si Andrés acepta que una regla documentada distinta de la implementada es un error de implementación. Alternativas: #8 (fracción fuera de [0, 1], una métrica mal calculada con valores como 2,25 y 1 089, pero la versión defectuosa no está en git) y #12 (el `__main__`, ejecutado de verdad, pero menor).

Respaldo si alguno cae: #3 (Matemáticas, derivación limpia, solo le falta archivar el informe del verificador) y #4 (Matemáticas/Código, evidencia completa y reproducible). Para Conceptos, el mejor de M3 es #9, pero es B y le falta el informe del verificador; no lo pondría entre los tres.

Otros descartes y salvedades que Andrés debería conocer: #10 y #17 parten de premisas escritas por una persona en un prompt; #19 queda fuera hasta que JJ-9 lea la fuente primaria; #20 no tiene respaldo archivado; #5 y #8 tienen la evidencia del defecto en un informe y no en un artefacto reproducible.

También hay verificaciones correctas que apoyan la sección (no son hallazgos): JJ-1 (A3 y R3: 63 afirmaciones y 279 comprobaciones) y JJ-2 (R4: 669 cifras del blog), en `registro.md`, «Verificaciones que salieron correctas». Sirven si el comité pide ver el esfuerzo de verificación de M3.

## 6. Mensaje para Andrés (listo para pegar)

> Andrés: M3 deja 20 candidatos (JJ-1b ×2, JJ-2 ×3, JJ-3 ×2, JJ-4 ×3, JJ-5 ×3, JJ-6 ×5, JJ-7 ×2) en `alucinaciones/registro.md`, sin numerar. Los ordené del más firme al más débil en `docs/aportes/hallazgos_m3.md`, con una tabla de los 6 campos por candidato. Mis tres para la cuenta final: las licencias de JJ-1b (Datos), la MF colapsada de JJ-4 (Matemáticas) y la regla de veredicto de JJ-2 (Código, menor; alternativas en el archivo). M3 cubre cuatro categorías y no cubre Bibliografía (pendiente de JJ-9). Dos candidatos nacen de premisas humanas (JJ-3 «trivial» y VisitDate; el segundo lo rastreé hasta `JJ-1b.md`) y uno es condicionado (JJ-2, 0,147 de Romano). En `registro.md` solo agregué notas de respaldo y marcadores «[SIN RESPALDO en evidencias/]»; no cambié ningún campo ni numeré nada. La tabla «Cobertura» de arriba no incluye los 5 de JJ-6; eso lo ajustas tú. Faltan por archivar: los informes del verificador de JJ-4 (cifras del redactor) y de JJ-6, y la salida de `pytest -rs` de JJ-7.
