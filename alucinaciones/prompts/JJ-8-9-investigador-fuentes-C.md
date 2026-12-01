# Prompt literal — JJ-9 parte C (entradas nuevas que trae `main` en el merge del 1-dic), investigador-fuentes (Sonnet), 2026-12-01

Tarea JJ-9, parte C (Trabajo 3; te dirige Juan José). Al fusionar `origin/main` en `dev/juanjose`, `blog/references.bib` trae
7 entradas nuevas (de José, JO-11) que no están en la verificación de JJ-9. Verifícalas contra fuente primaria o registro
bibliográfico confiable con la misma regla de JJ-9. NO edites ningún archivo del repositorio salvo el que se te pide; sin commits.

## Reglas (núcleo §0 y enunciado)
- El enunciado exige bibliografía APA 7 en la que «todas las referencias deben existir, ser verificables y estar citadas en el
  texto. Una referencia inexistente se penaliza». Prohibido inventar autores, años, títulos, números, páginas, fechas o DOI. Lo
  que no confirmes en la fuente queda `NO VERIFICADO` y no se propone. Normas colombianas: solo desde su fuente oficial
  (Secretaría del Senado, Función Pública, Diario Oficial, normograma del ministerio, alcaldías/SISJUR).
- Fuentes válidas: página del editor, DOI que resuelve, Crossref (`https://api.crossref.org/works/<doi>`), BibTeX oficial del DOI
  (`curl -sL -H "Accept: application/x-bibtex" https://doi.org/<doi>`), DataCite, actas oficiales (PMLR, CVF Open Access,
  NeurIPS Proceedings), portales oficiales. Una búsqueda web sola no basta.
- `docs/investigacion/JO-11_fuentes_preventivas.md` registra la verificación previa de José: úsalo como punto de partida, pero
  vuelve a abrir cada URL/DOI hoy y compara CADA campo de la entrada con la fuente (autores y su orden, año, título literal,
  revista/actas, volumen, número, páginas, editorial, DOI, URL).
- Además de verificar la entrada, comprueba que la fuente respalda lo que el blog le atribuye en las líneas que la citan
  (abajo). Si no lo respalda, dilo como hallazgo (no corrijas el blog).

## Entradas a verificar (texto actual en `blog/references.bib`, bloque «Referencias de M2 (JO-11)»; léelo)
1. `selvaraju2020` — Grad-CAM, IJCV 128(2), 336–359, DOI 10.1007/s11263-019-01228-7. Citado en `blog/secciones/06-m2-conduccion.md`
   l. 778, 797, 803 (Grad-CAM sobre la entrada del GAP, respecto al logit antes del softmax, con ReLU final).
2. `zhou2016` — CAM, CVPR 2016, 2921–2929, DOI 10.1109/CVPR.2016.319. Citado en 06 l. 779 (con GAP + una lineal, Grad-CAM = CAM).
3. `he2016` — ResNet, CVPR 2016, 770–778, DOI 10.1109/CVPR.2016.90. Citado en 06 l. 561, 579, 588 (ResNet-18).
4. `deng2009` — ImageNet, CVPR 2009, 248–255, DOI 10.1109/CVPR.2009.5206848. Citado en 06 l. 557, 575, 588 (normalización de
   ImageNet; pesos preentrenados en ImageNet).
5. `oms2011` — OMS, *Mobile phone use: a growing problem of driver distraction*, ISBN 9789241500890. Citado en 06 l. 943–947
   (cita literal «has yet to be adequately documented» y lo que «la OMS dice»; compruébalo en el PDF) y en `blog/secciones/10-etica.md` l. 236.
6. `mintransporte2022` — Resolución 20223040040595 de 2022 (PESV), Diario Oficial No. 52.102 del 21-jul-2022, URL del normograma
   de MinTIC. Citado en 06 l. 945–949 (Ley 1503 de 2011 art. 12 transcrito; Anexo, Paso 8: programa de prevención de la
   distracción; control de jornada y descanso) y en 10 l. 235. Verifica título literal, fecha y número de Diario Oficial en una
   fuente oficial; di si el normograma de MinTIC es aceptable o si hay URL oficial de MinTransporte / Función Pública.
7. `congreso2002` — Ley 769 de 2002 (Código Nacional de Tránsito), art. 131 modificado por el art. 21 de la Ley 1383 de 2010,
   URL de SISJUR. Citado en 06 l. 947 (art. 131, C.38: usar el teléfono al conducir salvo manos libres) y en 10 l. 236. Verifica
   título literal y que el literal C.38 dice eso, en fuente oficial (Secretaría del Senado o SISJUR).

## Producto
Agrega al FINAL de `docs/investigacion/JJ-9_verificacion_bibliografia.md` una sección nueva
`## Parte C — entradas nuevas de main (merge del 1-dic-2026)` con: verificador, prompt literal
(`alucinaciones/prompts/JJ-8-9-investigador-fuentes-C.md`), fecha de consulta; una tabla resumen (clave | estado VERIFICADA /
CORREGIDA / NO VERIFICADO | DOI o URL); y por entrada: URL abiertas con código HTTP, campos comparados, discrepancias, si la
fuente respalda lo citado en el blog (con el fragmento literal que lo respalda), confianza (alta/media/baja) y la entrada BibTeX
propuesta (igual a la actual si no hay cambios). No toques otras partes del documento. Guarda los fragmentos literales que
uses como evidencia en `alucinaciones/evidencias/JJ-9/parteC_<clave>.txt`.

Al terminar, responde en ≤ 25 líneas: tabla de estados, cada corrección propuesta (campo: actual → propuesto) y cada hallazgo
de respaldo. Si alguna no se puede verificar, dilo claramente: no entra en la bibliografía y hay que avisar a José.
