# JJ-9 B4 + R2 de JJ-8/JJ-9 — informe del cazador-alucinaciones (Opus), 30-nov / 1-dic-2026

Prompt: `alucinaciones/prompts/JJ-8-9-cazador-alucinaciones.md` y su reanudación `-2.md`. Sin cambios en blog, `.bib` ni código.
Toda consulta web: 2026-11-30. Guiones y salidas en esta carpeta.

## Veredictos
- **Bibliografía (`blog/references.bib`, 41 entradas): APROBADO CON CAMBIOS.** Las 41 existen, resuelven y sus campos coinciden con
  el registro (11 DOI contra Crossref/DataCite; 30 URL abiertas). Ninguna referencia inexistente ni DOI roto. Cambios: uno de
  contenido (la frase del 0,147 del blog 07, que atribuye a Romano et al. una equivalencia falsa), uno de renderizado (la lista se
  inserta 3 veces) y menores de formato.
- **Sección 02 (afirmaciones sobre código, PyTorch y literatura): APROBADO CON CAMBIOS** (solo uno menor: la cita de Sutskever
  et al. sobre la forma de PyTorch). 17 de 17 comprobaciones de PyTorch 2.15.0 pasan (`r2_pytorch_salida.txt`).

## Evidencia producida
| Archivo | Qué prueba |
|---|---|
| `r2_dois.py` → `r2_dois_salida.txt` | handle de doi.org (responseCode 1) y Crossref/DataCite campo a campo para las 11 entradas con DOI |
| `r2_urls.py` → `r2_urls_salida.txt` | HTTP, URL final, `<title>` y metaetiquetas `citation_*` de las 30 entradas sin DOI |
| `r2_pytorch.py` → `r2_pytorch_salida.txt` | ReLU'(0), SGD/Adam/AdamW contra las ecuaciones del blog, dropout invertido, CE, BCE, recorte, GradScaler, BN |
| `r2_romano_delta.py` → `r2_romano_delta_salida.txt` | δ de Cliff exacto y U1 de Cohen para d = 0,2/0,5/0,8 |
| `romano2006_fragmentos.txt`, `romano_salida_ia.txt` | texto primario (pp. 1, 14–15, 19; SHA-256 del PDF) y la salida de la IA |
| `bergsma2013_editor.txt`, `holm1979_registros.txt`, `rendle2009_pmlr.txt`, `tomczak2014_pdf.txt` | puntos abiertos de la parte A/B |
| `loshchilov2019_fragmentos.txt`, `ioffe_sutskever_fragmentos.txt` | respaldo de las afirmaciones de la sección 02 |
| `mintrabajo_fragmentos.txt`, `mineducacion_divipola.txt`, `decreto1075_funcionpublica.txt` | normas y datos de M1 |

## R2.a — tabla por entrada
DOI/URL: «resuelve» = handle de doi.org con responseCode 1, o HTTP 200 en la página. Campos: autores (orden), año, título, revista o
actas, volumen, número, páginas.

| Clave | DOI / URL resuelve | Campos coinciden | La cita respalda lo afirmado |
|---|---|---|---|
| supertransporte2026 | sí (200) | sí (título; filas 2026-05-03, parte B) | sí (03, 10) |
| dane2024 | sí (200) | sí con 2025 (API: publicación 2025-01-24) | sí |
| afridi2024 | sí (DataCite) | sí; forma de nombres de Crossref, sin «Ms.» (decisión declarada) | sí (06) |
| afridi2025 | sí (Crossref) | sí (60, art. 111529, 2025) | sí |
| mehra2024 | sí (200) | sí | sí (07, 10) |
| osi0000 | sí (200, «The MIT License») | sí, s. f. | sí (07, licencia MIT) |
| creativecommons0000 | sí (200, «Legal Code - CC0 1.0 Universal») | sí, s. f. | sí (07, CC0) |
| hyndman2021 | sí (200) | sí (2021, 3.ª ed.; parte B) | sí (03, §4.3 STL features) |
| mcnaughton1959 | sí (Crossref) | sí | sí (05) |
| congreso2021, congreso2025 | sí (200) | sí (parte B) | sí (05) |
| mintransporte2013 | sí (200) | sí | sí (05, 10) |
| mintransporte2020 | sí (200, PDF) | sí (11-feb-2020, parte B) | sí (03, 05, 10) |
| presidencia2015, presidencia2026 | sí (200) | sí (parte B) | sí (05, 10) |
| mintrabajo2023 | sí (200, PDF) | sí (solo año) | sí: la tabla del concepto da los cortes del 15-jul-2023…2026 (`mintrabajo_fragmentos.txt`) |
| mintrabajo2026 | sí (200) | sí | sí: «Bogotá, 15 de julio de 2026 … se reduce de 44 a 42 horas» |
| congreso1983 | sí (200) | sí | sí (03) |
| mineducacion2021 | sí con curl (200 tras redirección; `urllib` recibió 500 una vez) | sí tras la corrección (2024, «Calendario académico 2021») | sí, para 2021; ver M-3 |
| tomczak2014 | sí con UA de navegador (con UA genérico, «High Load - Verifying Browser»); PDF 200 | sí (Maciej, Ewa; 21(1), 19–25) | sí: E²_R = H/[(n²−1)/(n+1)] = H/(n−1) (p. 23) = `eda.py::epsilon_cuadrado` |
| romano2006 | sí (Wayback 200; original 404) | sí (4 autores, título completo, FAIR 1–3 feb 2006) | **no del todo**: ver C-1 |
| bergsma2013 | sí (Crossref) | sí; **título con V y T confirmado en la página del editor** (Springer: `citation_title` «A bias-correction for Cramér’s V and Tschuprow’s T»; 42(3), 323–328; 2013/09). Cierra el `TODO(cita)` del título | sí: «la V de Cramér se corrige por sesgo como propone» Bergsma. La fórmula de `v_corregida_por_lotes` coincide término a término con la de Wikipedia («Bias correction», que cita a Bergsma); **el PDF del editor no se pudo abrir (paywall)**: la fórmula queda verificada solo con fuente secundaria |
| holm1979 | JSTOR: «Client Challenge» (no se pudo leer) | sí en registros secundarios: OpenAlex (6, 65–70) y Wikidata Q88646612 (6(2), 65–70, JSTOR 4615733). **Ojo:** el DOI que da OpenAlex, 10.2307/4615733, **no existe** (doi.org responseCode 100; Crossref 404): bien que el `.bib` no lo lleve | sí (ajuste de Holm) |
| jarvelin2002 | sí | sí | sí (NDCG; el blog usa la versión binaria) |
| ge2010 | sí | sí | sí (cobertura del catálogo, §2, parte A) |
| hu2008 | sí | sí | sí (p_ui, c_ui = 1 + α r_ui) |
| rendle2009 | sí (PMLR 200) | sí con el BibTeX oficial de PMLR: 460–469, «Reissued by PMLR on 04 October 2026». La paginación AUAI 452–461 sigue NO VERIFICADA (dblp con desafío anti-bots) | sí (BPR) |
| akiba2019 | sí | sí | sí (Optuna) |
| bergstra2011 | sí (200; `citation_*`) | sí, sin páginas (oficial) | sí (TPE) |
| vandermaaten2008 | sí | sí (9, 2579–2605) | sí (t-SNE) |
| wilson1927 | sí | sí (22(158), 209–212) | sí (intervalo de Wilson; la fórmula del blog es la de Wilson) |
| rumelhart1986 | sí | sí | sí |
| goodfellow2016 | sí (200) | sí (2016, página de los autores) | sí |
| paszke2019 | sí (200; 21 autores en orden) | sí | sí (autograd) |
| kingma2015, loshchilov2019 | sí (arXiv) | sí | sí; Loshchilov: «weights x with large typical gradient magnitude s are regularized by a smaller relative amount» (`loshchilov2019_fragmentos.txt`) |
| sutskever2013 | sí (PMLR) | sí (28(3), 1139–1147) | **imprecisa**: ver M-1 |
| srivastava2014 | sí | sí | sí (el blog dice que la forma invertida es la de PyTorch) |
| ioffe2015 | sí | sí | sí: «dramatically accelerates the training … Furthermore, batch normalization regularizes the model» respalda «papel principal estabilizar; regularizador secundario» |
| prechelt1998 | sí | sí | sí |
| pascanu2013 | sí | sí | sí (recorte por norma) |

Lista renderizada (APA 7, `mkdocs build --strict` en carpeta temporal, código 0): autores, año, títulos en mayúscula de oración,
cursivas y DOI como URL correctos; «(s. f.)» y «Recuperado … de» en las licencias; 21 autores de Paszke con «…». Defectos en M-2 a M-5.

## R2.b — sección 02
Comprobado contra el código (M2 y M3 en el árbol; M1 en `origin/dev/andres` `d4e4ab9`) y PyTorch 2.15.0+cpu:
- ReLU'(0) = 0 (`torch.relu` y `nn.ReLU`); SGD con momento: v₁ = g₁ (fuente: `buf = grad.detach().clone()`) y ecuaciones idénticas
  a PyTorch (diferencia 0); Adam con L2 acoplado idéntico (0); AdamW θ(1 − ηλ) y paso de Adam (2e-16); SGD sin momento: L2 =
  desacoplado con el mismo λ (1e-16); betas/eps por defecto (0,9; 0,999; 1e-8) en las cuatro redes con Adam/AdamW (ninguna los pasa).
- `nn.Dropout(0,25)`: valores {0; 1,3333} en entrenamiento e identidad en evaluación; `CrossEntropyLoss()` sin pesos ni suavizado,
  gradiente (p − y)/B; BCE con logits (σ(s) − y)/N; `clip_grad_norm_` con c = 1; `GradScaler.step` desescala antes del paso; BN en
  evaluación usa estadísticas móviles.
- Código: M2 AdamW un grupo (CNN) o dos (cabeza × 4,602; 1,890e-4 → 8,696e-4), λ igual en ambos; parada por F1 macro estricta,
  P = 5, máx. 40/15; aumento «fuerte» con fracción de ÁREA U(0,6; 1) (`aumentos.py`); M3 Adam con λ sobre todos los parámetros,
  P = 10, máx. 100, mejora estricta, restaura; M1 Adam/SGD (μ = 0,9 en código), θ_r sin λ, recorte 1,0 entre `backward` y `step`,
  P = 15, máx. 200, `perdida < mejor` estricta, reentrena con e*.
- Literatura: Loshchilov y Hutter respaldan «con L2 en Adam los pesos con gradiente grande se regularizan menos»; Ioffe y Szegedy
  respaldan lo de la BN.
- La imprecisión de softplus/dispersión que había anotado ya está corregida en el texto actual (l. 52 y 86).

## Correcciones exactas propuestas
**C-1 (blog 07, M3; candidato registrado).** `blog/secciones/07-m3-recomendacion.md` l. 263-264:
- Actual: «El 0,147 es el δ de Cliff que corresponde a un d de Cohen de 0,20 entre dos distribuciones normales [@romano2006];»
- Propuesto: «El 0,147 es el corte entre efecto despreciable y pequeño que proponen @romano2006, quienes lo derivan de la no
  superposición de dos distribuciones normales con un d de Cohen de 0,20 (para ese d, el δ de Cliff exacto sería ≈ 0,11);»
- Igual en `docs/investigacion/JJ-9_verificacion_bibliografia.md` l. 112-113 y 599-601 («son la equivalencia de los d de Cohen …
  bajo dos normales» → «Romano et al. los presentan como la equivalencia …; en realidad coinciden con la no superposición U1 de
  Cohen, no con el δ de dos normales (0,112 / 0,276 / 0,428)»).

**M-1 (sección 02, l. 156).** Actual: «**SGD con momento** [@sutskever2013]. Con amortiguamiento $0$ y sin Nesterov, que es la
configuración usada:». Propuesto: añadir al final del párrafo que sigue a las ecuaciones: «Sutskever et al. escriben el momento
con la tasa dentro de la velocidad ($v_{t+1} = \mu v_t - \eta\nabla f$, $\theta_{t+1} = \theta_t + v_{t+1}$); la documentación de
PyTorch advierte que su forma difiere. Con $\eta$ constante, como aquí, las dos son equivalentes ($v^{\text{Sutskever}} = -\eta\,v$).»
Evidencia: `ioffe_sutskever_fragmentos.txt` y punto 12 de `r2_pytorch_salida.txt`.

**M-2 (renderizado, común; no es candidato: no hay prompt literal de DA-12).** El hook (`blog/hooks/reporte.py`, `texto.replace(
MARCA_BIBLIOGRAFIA, …)`) sustituye TODAS las apariciones de `\bibliografia`, incluidas las dos en código de
`blog/secciones/11-uso-ia.md` (l. 110, celda de la tabla, y l. 192). Resultado medido en el `index.html` construido: 3 bloques
`apa-referencias` (3 veces `id="refs"`, ids duplicados), dos de ellos incrustados en la tabla y en una viñeta de la sección 11.
Propuesta (PR dedicado, dueño Daniel): sustituir solo una línea que sea exactamente la marca, p. ej.
`re.sub(r"(?m)^\\bibliografia\s*$", …, count=1)`, y una prueba en `tests/test_blog.py` que exija un único `apa-referencias`.

**M-3 (`.bib`, `mineducacion2021`).** El `howpublished` imprime en APA una lista de identificadores internos («w3-article-408776…»).
Propuesto: aplicar la propuesta de la parte B (cuatro entradas `mineducacion2021…2024`, citadas juntas en el 03, l. 485) o dejar
`howpublished = {Actualizado el 8 de marzo de 2024}` y citar el resto de años solo por su URL en `data/fuentes.md`.

**M-4 (`blog/apa.csl`, formato).** Con `lang: es-ES` los rangos de páginas salen con guion («1-12»); con `en-US`, con raya
(«1–12»), que es lo que pide APA 7. Comprobado con pypandoc 3.9. Propuesto: en `<locale xml:lang="es">` de `apa.csl`, añadir
`<terms><term name="page-range-delimiter">–</term></terms>`.

**M-5 (`.bib`, menores).** `afridi2025`: `pages = {Article 111529}` se imprime en inglés en una lista en español → `{Artículo 111529}`.
`bergsma2013`: comentario de que el título con V y T se confirmó en Springer (cierra el `TODO(cita)` de la parte A).
`rendle2009`: opcional `note = {Reedición de PMLR, 2026}`. `holm1979`: no añadir el DOI 10.2307/4615733 que dan OpenAlex u otros
(no existe). Docstring de `src/m3_recomendacion/eda_estadistica.py::v_corregida_por_lotes` (l. 178): cambiar el `TODO(cita)` por
«Bergsma (2013), doi 10.1016/j.jkss.2012.10.002 (metadatos verificados en JJ-9; fórmula contrastada con fuente secundaria)».

## R2.c — Decreto 1075 de 2015 (VERIFICADO en Función Pública)
`https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=77913` (200): «DECRETO 1075 DE 2015 (Mayo 26) … "Por medio del
cual se expide el Decreto Único Reglamentario del Sector Educación"»; «Fecha de Expedición: 26 de mayo de 2015»; «NOTA: Publicado en
el Diario Oficial 49.523 de 26 de mayo de 2015»; versión integrada, «ÚLTIMA FECHA DE ACTUALIZACIÓN: 29 DE ABRIL DE 2024»; contiene el
«ARTÍCULO 2.4.3.4.1. Calendario académico» (Libro 2, Parte 4, Título 3, Capítulo 4) con el parágrafo «… será fijado antes del 1 de
noviembre de cada año para el calendario A …». La Secretaría del Senado no tiene copia (404). Evidencia:
`decreto1075_funcionpublica.txt`.

```bibtex
@misc{presidencia2015b,
  author       = {{Presidencia de la República de Colombia}},
  year         = {2015},
  title        = {Decreto 1075 de 2015: Por medio del cual se expide el Decreto Único Reglamentario del Sector Educación},
  howpublished = {Expedido el 26 de mayo de 2015; Diario Oficial No. 49.523, 26 de mayo de 2015; versión integrada con sus modificaciones, actualización al 29 de abril de 2024; Libro 2, Parte 4, Título 3, Capítulo 4},
  url          = {https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=77913},
  urldate      = {2026-11-30},
}
```
En el 03, l. 485: «bajo el marco del art. 2.4.3.4.1 del Decreto 1075 de 2015 [@presidencia2015b, art. 2.4.3.4.1]» y quitar el
`TODO(cita)` (sección de Camila: avisarle).

## B4 — cacería
**Registrados en `alucinaciones/registro.md`** (al final de «Hallazgos»):
1. H-?? (JJ-9) — «El 0,147 es el δ de Cliff de d = 0,20 bajo dos normales» — M3, **Matemáticas** — investigador-fuentes (Sonnet, parte A)
   lo propuso y la orquestadora (Opus) lo escribió en el blog 07.
2. H-?? (JJ-9) — título inexistente de `mineducacion2021` — M1, **Bibliografía**, menor — redactor-tecnico (Sonnet) de CA-10c, commit `d2867a6`.
3. H-?? (JJ-9) — año 2024 de `dane2024` — M1, **Bibliografía**, menor y discutible — investigador-fuentes (Sonnet) de DA-2a, copiado en DA-5.
4. JJ-2 condicionado («no son umbrales de la literatura»): **confirmado** con la ponencia primaria (pp. 14–15 y 19); actualizados
   solo su punto 4 y su estado.

Tabla «Cobertura»: actualicé solo la columna Bibliografía. Para Andrés: el candidato 1 va en Matemáticas de M3 y la celda de
Conceptos de M3 todavía dice «condicionado» para JJ-2 (ya está confirmado).

**Verificaciones que salieron correctas (no son hallazgos):**
- JJ-2 (`JJ-2-analista-experimentos-3.md`, orquestador): Bergsma (2013), JKSS 42(3), 323–328, doi 10.1016/j.jkss.2012.10.002 —
  correcto (Crossref y Springer).
- JJ-2: atribución del 0,147 a Romano et al. (2006) — correcta (texto primario).
- JJ-4 (`JJ-4-documentador.md`): Hu et al. (2008), DOI 10.1109/ICDM.2008.22 «según el verificador» — correcto (resuelve a IEEE 4781121; Crossref).
- JJ-5 (`JJ-5-implementador-experto.md`): Rendle et al. (2009) para BPR — existe, autores y año correctos.
- Datos «de memoria» del orquestador en `JJ-8-9-investigador-fuentes-A.md` y `-B.md`: sin discrepancias materiales. Todos los
  autores, años, revistas, volúmenes y DOI dados eran correctos; solo estaban incompletos (Wilson sin número ni páginas, Romano con
  título abreviado, Rendle sin páginas), lo que no es un error.
- `hyndman2021`: el `TODO(cita)` del año en CA-10c era una abstención honesta, no un error. `mintransporte2020`: «fecha no legible»
  también (límite del OCR, no alucinación).

**Cobertura de la cacería con estos candidatos** (contando candidatos sin numerar del registro): Matemáticas, Código, Datos del
mundo real, Bibliografía y Conceptos tienen al menos uno; M1, M2 y M3 tienen al menos uno. Bibliografía: 2 (M1); M2 y M3: 0 en
Bibliografía. Ninguno está confirmado por Andrés todavía.

## Lo que no se pudo verificar
- Fórmula de Bergsma en la fuente primaria (paywall; solo secundaria concordante).
- Holm (1979) en JSTOR (desafío JS); solo registros secundarios concordantes.
- Paginación AUAI 452–461 de Rendle et al. (dblp bloqueado); se usa la de PMLR, verificada.
- El libro de Cohen (1988): la identificación de los valores de Romano con U1 es por la fórmula, no por su tabla.

## Segunda pasada (1-dic-2026; prompt `JJ-8-9-cazador-alucinaciones-3.md`)
Revisado: `git diff -- blog/` en lo que toca a C-1, M-1, M-3, M-5 y `presidencia2015b`, y la «Nota del orquestador tras R2» de
`docs/investigacion/JJ-9_verificacion_bibliografia.md`. Construcción estricta en una carpeta temporal: código 0.

**Veredicto: APROBADO.** El texto nuevo es correcto y lo respalda la evidencia. No hay errores que corregir.

- **C-1 (blog 07, l. 263-266).** Las tres afirmaciones están respaldadas:
  - «quienes lo presentan como el δ de Cliff de un d de Cohen de 0,20 entre dos normales» sale de `romano2006_fragmentos.txt`, pp. 14–15.
  - «2Φ(0,2/√2) − 1 ≈ 0,112»: el valor recalculado es 0,11246.
  - «0,147 coincide … con la U1 de Cohen para d = 0,20»: la U1 vale 0,14756 (`r2_romano_delta_salida.txt`).
  - Precisión opcional, no es error: redondeada a tres decimales la U1 da 0,148. Romano et al. escriben 0,147 porque truncan, igual que la tabla de Cohen (14,7 %). Si se quiere exactitud total: «coincide (U1 = 0,1476)».
  - La nota del orquestador repite estas cifras correctamente (0,1125; 0,1476; 0,3297; 0,4743).
- **M-1 (sección 02, l. 167-169).** La forma de Sutskever et al. es la de su ec. (1)–(2): v ← μv − ε∇f y θ ← θ + v (`ioffe_sutskever_fragmentos.txt`).
  - Con η constante, v^Sutskever = −η·v^PyTorch y la trayectoria es la misma.
  - En el proyecto ninguna red usa programador de lr (inventario F1).
- **M-3 (`mineducacion2021`).** El `howpublished` ya no lleva identificadores internos. La fecha «actualizado el 8 de marzo de 2024» está en `mineducacion_divipola.txt`.
- **M-5.**
  - `afridi2025` se imprime «*Data in Brief*, *60*, Artículo 111529».
  - El comentario de `bergsma2013` remite a `bergsma2013_editor.txt`.
- **`presidencia2015b`.** Las cifras coinciden con `decreto1075_funcionpublica.txt` y la cita del blog 03 (l. 485) resuelve.
  - Para los autores: APA desambigua por título. El Decreto 1075 se imprime «(2015a)» y el Decreto 1079 (`presidencia2015`) pasa a «(2015b)» en la lista y en todas sus citas del texto.
  - Es correcto, pero la letra no coincide con la de la clave `presidencia2015b`.
- **Sin cambios por ser archivos de Daniel (pendientes):** M-2 (lista de referencias triplicada por el hook) y M-4 (raya en los rangos de páginas en `apa.csl`).
