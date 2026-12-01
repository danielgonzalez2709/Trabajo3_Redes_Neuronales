# JJ-9 B2, parte B — Verificación de bibliografía

## Parte B — entradas existentes, datos y normas

Verificador: investigador-fuentes (Sonnet). Prompt literal: `alucinaciones/prompts/JJ-8-9-investigador-fuentes-B.md`.
Fecha de consulta de **todas** las fuentes: **2026-11-30**. No se editó `blog/references.bib` ni ninguna otra entrada del
repositorio; este archivo es el único producto. Las entradas BibTeX de abajo son **propuestas** para que Juan José las aplique.

Cómo se verificó: cada URL se volvió a abrir hoy con `curl` (código HTTP y URL final); los DOI se contrastaron con Crossref
(`api.crossref.org/works/<doi>`), DataCite (`api.datacite.org/dois/<doi>`) y el BibTeX oficial del DOI
(`Accept: application/x-bibtex`); las normas se leyeron en la fuente oficial (Senado, Función Pública, Diario Oficial,
SISJUR/Alcaldía de Bogotá, Procuraduría/Cancillería); los PDF escaneados se abrieron como imagen. Escala de confianza:
alta = campo leído en la fuente primaria o en el registro del DOI; media = confirmado en una fuente oficial secundaria o por
inferencia declarada; baja = no se pudo confirmar.

## Resumen

| Clave | Estado | DOI / URL verificada |
|---|---|---|
| `supertransporte2026` | VERIFICADA, sin cambios | https://www.datos.gov.co/d/eh75-8ah6 |
| `dane2024` | CORREGIDA (año 2024 → 2025) | https://www.datos.gov.co/d/gdxc-w37w |
| `mehra2024` | VERIFICADA, sin cambios | https://www.kaggle.com/datasets/amanmehra23/travel-recommendation-dataset |
| `mcnaughton1959` | VERIFICADA, sin cambios | https://doi.org/10.1287/mnsc.6.1.1 |
| `congreso2021` | VERIFICADA, sin cambios | http://www.secretariasenado.gov.co/senado/basedoc/ley_2101_2021.html |
| `congreso2025` | VERIFICADA, sin cambios | http://www.secretariasenado.gov.co/senado/basedoc/ley_2466_2025.html |
| `mintransporte2013` | VERIFICADA, sin cambios | https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=51704 |
| `mintransporte2020` | CORREGIDA (fecha 11-feb-2020 añadida; cierra el `TODO(cita)`) | https://bogota.gov.co/sites/default/files/inline-files/resolucion-264-de-2020.pdf |
| `presidencia2015` | VERIFICADA, sin cambios (con nota de vigencia) | https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=77889 |
| `presidencia2026` | CORREGIDA (se añade Diario Oficial No. 53.580, 6-ago-2026) | https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/5_DECRETOS/DECRETOS%202026/DECRETO%201048%20DE%202026.PDF |
| `congreso1983` | VERIFICADA, sin cambios (título contrastado literalmente) | https://apps.procuraduria.gov.co/gd_1952/docs/l0051_83.htm |
| `mineducacion2021` | CORREGIDA (año 2024; título literal; se propone separar por año) | https://www.mineducacion.gov.co/1780/w3-article-402903.html |
| `hyndman2021` | CORREGIDA (año 2021, ciudad; cierra el `TODO(cita)`) | https://otexts.com/fpp3/ |
| `afridi2024` | VERIFICADA (alta nueva) | https://doi.org/10.17632/mzb4b6dff3.1 |
| `afridi2025` | VERIFICADA (alta nueva) | https://doi.org/10.1016/j.dib.2025.111529 |
| `tomczak2014` | VERIFICADA (alta nueva; sin DOI; fórmula confirmada en el texto) | https://www.wbc.poznan.pl/dlibra/publication/413565/edition/325867/content |
| `mintrabajo2023` | VERIFICADA con límite (año 2023; día y mes no legibles) | https://www.mintrabajo.gov.co/documents/20147/74864900/05EE2023120300000060943+++REDUCCI%C3%93N+JORNADA++-TURNOS+DE+TRABAJO.pdf/0be54879-6e2f-a25f-a0cb-29b5c0668437 |
| `mintrabajo2026` | VERIFICADA (alta nueva) | https://www.mintrabajo.gov.co/a-partir-de-hoy-la-jornada-laboral-m%C3%A1xima-en-colombia-queda-en-42-horas-semanales |

Todas las claves cumplen `[a-z]+\d{4}[a-z]?`. Las existentes se conservan.

---

## 1. Entradas existentes de `blog/references.bib`

### 1.1 `supertransporte2026` — VERIFICADA, sin cambios

- Campos verificados contra `https://www.datos.gov.co/api/views/eh75-8ah6.json` (la URL `/d/eh75-8ah6` responde 200 y redirige a
  `.../Transporte/Operaci-n-de-pasajeros-y-despacho-de-veh-culos-en-/eh75-8ah6`): `name` = «Operación de pasajeros y despacho de
  vehículos en la modalidad de transporte de pasajeros por carretera» (coincide); `attribution` = «Superintendencia de Transporte -
  SUPERTRANSPORTE, Bogotá D.C.»; `rowsUpdatedAt` = 2026-05-03 (coincide con la nota «Filas actualizadas el 3 de mayo de 2026»);
  `publicationDate` = 2021-03-19; `viewLastModified` = 2026-05-18; licencia `CC_40_BY_SA`.
- El año 2026 es el de la última actualización de las filas (el conjunto se publicó en 2021). Es una elección de formato, coherente
  con `dane2024`/`dane2025` (ver 1.2).
- Consulta: 2026-11-30. Confianza: alta.

### 1.2 `dane2024` — CORREGIDA: el año de publicación es 2025

- Campos verificados contra `https://www.datos.gov.co/api/views/gdxc-w37w.json`: `name` = «DIVIPOLA- Códigos municipios»
  (coincide, con el espacio tras el guion); `attribution` = «Departamento Administrativo Nacional de Estadística - DANE»;
  descripción = «Código de la división Político Administrativa del país, Actualización a corte 30 diciembre 2024.»;
  **`publicationDate` = 2025-01-24 y `rowsUpdatedAt` = 2025-01-24**; `viewLastModified` = 2026-09-24; licencia `CC_40_BY_SA`.
- Qué cambia y por qué: el proyecto pone `year = {2024}` tomando el **corte** de los datos (30-dic-2024), pero la publicación del
  conjunto en el portal y la última actualización de sus filas son del **24-ene-2025**. Con el mismo criterio que usa
  `supertransporte2026` (fecha de actualización de las filas) el año es 2025. El corte queda en `note`. La clave `dane2024` se
  conserva (la regla pide conservarlas), aunque el año del campo sea 2025; si se prefiere una clave coherente, `dane2025`
  exige cambiar `[@dane2024]` en `blog/secciones/03-m1-datos-descriptivo.md` línea 20. Decisión de Juan José/Camila.
- Consulta: 2026-11-30. Confianza: alta.

```bibtex
@dataset{dane2024,
  author       = {{Departamento Administrativo Nacional de Estadística}},
  year         = {2025},
  title        = {DIVIPOLA- Códigos municipios},
  type         = {Conjunto de datos},
  publisher    = {Datos Abiertos Colombia},
  url          = {https://www.datos.gov.co/d/gdxc-w37w},
  urldate      = {2026-11-30},
  note         = {Actualización a corte 30 de diciembre de 2024; filas actualizadas el 24 de enero de 2025},
}
```

### 1.3 `mehra2024` — VERIFICADA, sin cambios

- Página `https://www.kaggle.com/datasets/amanmehra23/travel-recommendation-dataset` responde 200. El JSON-LD de la página dice:
  nombre «Travel Recommendation Dataset», `version` 1, autor «Aman Mehra» (`https://www.kaggle.com/amanmehra23`),
  `dateModified` = 2024-01-23T17:07:26.487, `contentSize` 34 679 bytes. Coincide con la ficha de
  `docs/investigacion/JJ-1_fuentes_m3.md` §1 y con `JJ-1_kaggle_metadata.json` (`titleNullable`/`title` «Travel Recommendation
  Dataset»; archivos de 60 768, 33 710 y 24 683 bytes). No hay DOI.
- Límite conocido (no es discrepancia nueva): la licencia es contradictoria entre el campo formal (MIT) y el texto
  (JJ-1_fuentes_m3 §3.2).
- Consulta: 2026-11-30. Confianza: alta.

### 1.4 `mcnaughton1959` — VERIFICADA, sin cambios

- `https://doi.org/10.1287/mnsc.6.1.1` redirige a `pubsonline.informs.org` (el editor responde 403 a `curl`; el registro del DOI
  sí resuelve). Crossref y el BibTeX oficial coinciden con la entrada: autor Robert McNaughton; título «Scheduling with Deadlines
  and Loss Functions»; *Management Science* 6(1); páginas 1–12; octubre de 1959; editor INFORMS; ISSN 1526-5501.
- Consulta: 2026-11-30. Confianza: alta.

### 1.5 `congreso2021` — VERIFICADA, sin cambios

- Senado (`ley_2101_2021.html`, responde 200, «Última actualización: 15 de noviembre de 2026»): «LEY 2101 DE 2021 (julio 15) Diario
  Oficial No. 51.736 de 15 de julio de 2021 … Por medio de la cual se reduce la jornada laboral semanal de manera gradual, sin
  disminuir el salario de los trabajadores y se dictan otras disposiciones.» Coincide con título, número de Diario Oficial y fecha.
- Vigencia: no figura derogada en Senado ni en Función Pública (`Vigencias(0)`, CA-2_verificacion §1). El art. 161 del CST que
  fijó su art. 2 fue sustituido después por el art. 11 de la Ley 2466 de 2025 (el texto de Senado de la 2466 lo dice:
  «modificado por la Ley 2101 de 2021 …»), por lo que los arts. 2–3 deben citarse con ese matiz.
- Consulta: 2026-11-30. Confianza: alta.

### 1.6 `congreso2025` — VERIFICADA, sin cambios

- Senado (`ley_2466_2025.html`, 200): «LEY 2466 DE 2025 (junio 25) Diario Oficial No. 53.160 de 25 de junio de 2025 … Por medio de
  la cual se modifica parcialmente normas laborales y se adopta una Reforma Laboral para el trabajo decente y digno en Colombia.»
  Coincide con la entrada.
- Consulta: 2026-11-30. Confianza: alta.

### 1.7 `mintransporte2013` — VERIFICADA, sin cambios

- SISJUR/Alcaldía de Bogotá (`Norma1.jsp?i=51704`, 200): «Resolución 315 de 2013 … Fecha de Expedición: 06/02/2013 … Fecha de
  Entrada en Vigencia: 07/02/2013 … Medio de Publicación: Diario Oficial No. 48697 del 07 de febrero de 2013», encabezado
  «Por la cual se adoptan unas medidas para garantizar la seguridad en el transporte público terrestre automotor y se dictan otras
  disposiciones». Coincide.
- Vigencia: el art. 9.2.1 de la Resolución 20223040045295 de 2022 (Resolución Única de Tránsito; texto en
  `alucinaciones/evidencias/CA-2/res_20223040045295_art_9.2.1_derogatoria.txt`) enumera las resoluciones derogadas; la 315 de 2013
  no figura en esa lista, y cierra con «Las demás resoluciones que no hayan sido objeto de la derogatoria establecida en el
  presente artículo mantendrán su vigencia». La fuente de la lista no es un normograma de MinTransporte (límite).
- Consulta: 2026-11-30. Confianza: alta para los campos; media para la vigencia.

### 1.8 `mintransporte2020` — CORREGIDA: se encuentra la fecha, 11 de febrero de 2020

- El PDF de `bogota.gov.co` (200) es un escaneo firmado de 8 páginas. El texto OCR no trae la fecha, pero **la imagen de la
  primera y la última página muestra el sello «000264 … 11 … 2020»**: el día «11» y el año «2020» se leen; el mes está
  parcialmente tapado por el sello. Tres fuentes oficiales independientes completan el mes:
  1. Circular Conjunta Externa de la Superintendencia de Transporte y la Dirección de Transporte y Tránsito del Ministerio de
     Transporte (`https://www.supertransporte.gov.co/documentos/2020/Noviembre/Juridica_18/Circular-Conjunta-Temporada-Alta.docx`):
     «se procede a emitir instrucciones para efectuar la vigilancia y correcta aplicación de lo previsto en la **Resolución 264 del
     11 de febrero de 2020**».
  2. La Terminal de Transporte (Bogotá) aloja la misma resolución con el nombre de archivo `resolucion_0000264_del_11-02-2020.pdf`
     (`https://www.terminaldetransporte.gov.co/wp-content/uploads/2023/12/resolucion_0000264_del_11-02-2020.pdf`, 200; mismo
     escaneo; listada en `https://www.terminaldetransporte.gov.co/normatividad/normograma/`).
  3. Coherencia interna: los considerandos citan memorandos «del 6 de febrero de 2020», así que el acto es posterior a esa fecha.
- Título, artículo 13 y firma: «Por la cual se establecen los requisitos para la autorización de los convenios de colaboración
  empresarial que suscriban las empresas habilitadas para el servicio público de transporte terrestre automotor de pasajeros por
  carretera, o empresas habilitadas para el servicio público de transporte terrestre automotor mixto de radio de acción nacional,
  se dictan medidas para la formalización de los contratos con empresas de transporte especial para suplir las necesidades de
  parque automotor de las empresas de transporte de pasajeros por carretera en periodos de alta demanda y se dictan otras
  disposiciones» (el OCR trae el error «tos»/«lá», que no se copia); art. 13: «La presente resolución rige a partir de su
  publicación y deroga todas las disposiciones que le sean contrarias, en especial las Resoluciones 2657 de 2008, 1736 de 2009 y
  1018 de 2009»; firma de la Ministra Ángela María Orozco Gómez. La entrada del proyecto coincide.
- Vigencia: **no se encontró un normograma de MinTransporte** con notas de vigencia. Lo que sí está abierto: el Decreto 1048 de
  2026 (Diario Oficial No. 53.580, 6-ago-2026), art. 7, remite a «la Resolución 264 de 2020 del Ministerio de Transporte, o la
  norma que la modifique o sustituya»; esto es evidencia de que seguía invocada en agosto de 2026, no una constancia de
  vigencia. Número de Diario Oficial de la Resolución 264: **NO VERIFICADO** (el escaneo no lo trae); no se propone.
- Consulta: 2026-11-30. Confianza: alta para la fecha (tres fuentes más el sello); media para la vigencia.

```bibtex
@misc{mintransporte2020,
  author       = {{Ministerio de Transporte}},
  year         = {2020},
  title        = {Resolución 264 de 2020: Por la cual se establecen los requisitos para la autorización de los convenios de colaboración empresarial que suscriban las empresas habilitadas para el servicio público de transporte terrestre automotor de pasajeros por carretera, o empresas habilitadas para el servicio público de transporte terrestre automotor mixto de radio de acción nacional, se dictan medidas para la formalización de los contratos con empresas de transporte especial para suplir las necesidades de parque automotor de las empresas de transporte de pasajeros por carretera en periodos de alta demanda y se dictan otras disposiciones},
  howpublished = {Expedida el 11 de febrero de 2020; copia escaneada firmada (la fecha consta en el sello y en la Circular Conjunta Externa de la Superintendencia de Transporte y el Ministerio de Transporte)},
  url          = {https://bogota.gov.co/sites/default/files/inline-files/resolucion-264-de-2020.pdf},
  urldate      = {2026-11-30},
}
```

### 1.9 `presidencia2015` — VERIFICADA, sin cambios (nota de vigencia)

- Función Pública (`norma.php?i=77889`, 200): «DECRETO 1079 DE 2015 (Mayo 26) VERSIÓN INTEGRADA CON SUS MODIFICACIONES (Adicionado y
  modificado por el Decreto 1017 de 2025) … ÚLTIMA FECHA DE ACTUALIZACIÓN: 21 DE SEPTIEMBRE DE 2025 «Por medio del cual se expide
  el Decreto Único Reglamentario del Sector Transporte.»»; «Fecha de Expedición: 26 de mayo de 2015». Coincide con título,
  año y nota de la entrada.
- Nota: esa versión integrada es **anterior** (21-sep-2025) al Decreto 1048 de 2026 (5-ago-2026), que modifica artículos del
  Capítulo 6; quien cite el art. 2.2.1.6.3.5 debe citar también `presidencia2026` (ya lo hace el blog).
- Consulta: 2026-11-30. Confianza: alta.

### 1.10 `presidencia2026` — CORREGIDA: se añade la publicación en el Diario Oficial

- Fuente primaria hallada: copia del **Diario Oficial, Edición 53.580, jueves 6 de agosto de 2026** alojada por la Rama Judicial
  (`https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/5_DECRETOS/DECRETOS%202026/DECRETO%201048%20DE%202026.PDF`,
  200; PDF de 7 páginas). Texto leído: «DECRETO NÚMERO 1048 DE 2026 (agosto 5) por el cual se modifican y derogan unos artículos del
  Capítulo 6 del Título 1 de la Parte del Libro 2 del Decreto número 1079 de 2015, Único Reglamentario del Sector Transporte, en
  lo relacionado con el Servicio Público de Transporte Terrestre Automotor Especial» y, al final, «Dado a 5 de agosto de 2026.»
  Firma: Gustavo Petro Urrego; Ministra de Transporte, María Fernanda Rojas Mantilla.
- Segunda fuente (SISJUR/Alcaldía de Bogotá, `Norma1.jsp?i=193979`, 200): «Fecha de Expedición: 05/08/2026»; «Fecha de Entrada en
  Vigencia:» y «Medio de Publicación:» vacíos. Esa ficha escribe «Parte 2» (la del Diario Oficial dice «Parte del Libro 2», una
  omisión del original); la entrada del proyecto copió la versión de SISJUR.
- Qué cambia: se añade el Diario Oficial (No. 53.580, 6-ago-2026), que no estaba. El art. 7 contiene la remisión a la Res. 264/2020.
- No se pudo abrir la copia de la Presidencia (dapre): límite; el Diario Oficial es la publicación oficial.
- Consulta: 2026-11-30. Confianza: alta.

```bibtex
@misc{presidencia2026,
  author       = {{Presidencia de la República de Colombia}},
  year         = {2026},
  title        = {Decreto 1048 de 2026: Por el cual se modifican y derogan unos artículos del Capítulo 6 del Título 1 de la Parte 2 del Libro 2 del Decreto 1079 de 2015, Único Reglamentario del Sector Transporte, en lo relacionado con el Servicio Público de Transporte Terrestre Automotor Especial},
  howpublished = {Expedido el 5 de agosto de 2026; Diario Oficial No. 53.580, 6 de agosto de 2026},
  url          = {https://sidn.ramajudicial.gov.co/SIDN/NORMATIVA/TEXTOS_COMPLETOS/5_DECRETOS/DECRETOS%202026/DECRETO%201048%20DE%202026.PDF},
  urldate      = {2026-11-30},
  note         = {Copia en SISJUR: https://sisjur.bogotajuridica.gov.co/sisjur/normas/Norma1.jsp?i=193979},
}
```

### 1.11 `congreso1983` — VERIFICADA, sin cambios (el título ya se contrastó)

- Título literal en tres copias: Procuraduría (`apps.procuraduria.gov.co/gd_1952/docs/l0051_83.htm`, 200): «LEY 51 DE 1983
  (diciembre 22) Diario Oficial No. 36.428 del 30 de diciembre de 1983 **Por la cual se traslada el descanso remunerado de algunos
  días festivos**»; Cancillería (`ley_0051_1983.htm`, 200): idéntico; Función Pública (`norma.php?i=4954`, 200, `Vigencias(0)`):
  «LEY 51 DE 1983 (Diciembre 6) "Por la cual se traslada el descanso remunerado de algunos días festivos"». Coincide con la
  entrada; el comentario de la entrada («no se contrastó literalmente») queda obsoleto.
- Las dos fechas (6-dic = «Dada en» y expedición en la ficha de Función Pública/Bogotá; 22-dic = sanción y encabezado del Diario
  Oficial) ya las explicó `CA-1_verificacion.md` fila 1.4; la entrada usa la correcta (sanción 22-dic, D. O. 36.428, 30-dic-1983).
- Límite: las copias de la Procuraduría y la Cancillería son de Avance Jurídico, no la imagen del Diario Oficial; la de Senado no
  existe (`ley_0051_1983.html` devuelve 404).
- Consulta: 2026-11-30. Confianza: alta.

### 1.12 `mineducacion2021` — CORREGIDA: el año es 2024 y el título no es el de las páginas

- Las cuatro URL responden 200 y redirigen a (títulos `<title>` literales):
  - 2021: `.../Jornada-Escolar-2021/Calendario-Academico-2021/402903:Calendario-Academico-2021` — «Calendario Académico 2021 | Ministerio
    de Educación Nacional».
  - 2022: `.../Jornada-Escolar-2022/408776:Calendario-Academico-2022` — «Calendario Académico 2022».
  - 2023: `.../Matriculas-2023/413526:Calendario-Academico-2023` — «Calendario Académico 2023».
  - 2024: `.../Matriculas-2024/419296:Calendario-Escolar` — «Calendario Escolar» (el listado de resoluciones lleva el encabezado
    «Resoluciones Calendario Académico 2023» y fechas de inicio de enero de 2024).
- **Las cuatro páginas muestran «Actualizado: 08 de marzo de 2024»** (metadato `iso8601-20240308…`). Por eso la entrada sin `year`
  debe llevar **2024** (fecha de la versión consultada), no `n.d.`. El título actual («Calendarios académicos de las entidades
  territoriales certificadas, años lectivos 2021 a 2024») es una **etiqueta compuesta por el proyecto**, no el título de una
  página; y `howpublished` mezcla cuatro URL.
- Propuesta: mantener la clave `mineducacion2021` para la página de 2021 (clave conservada aunque el año del campo sea 2024) y dar
  de alta tres claves hermanas para los otros años, de modo que cada afirmación cite la página que la respalda. El texto de
  `blog/secciones/03-m1-datos-descriptivo.md` (línea 485) cita `[@mineducacion2021]` para los cuatro años: habría que cambiarlo
  a `[@mineducacion2021; @mineducacion2022; @mineducacion2023; @mineducacion2024]`. Con el mismo autor y año 2024, pandoc-citeproc
  agrega los sufijos a, b, c, d (el año en las claves es solo un mnemónico).
- Consulta: 2026-11-30. Confianza: alta (título y fecha leídos en las páginas).

```bibtex
@misc{mineducacion2021,
  author       = {{Ministerio de Educación Nacional}},
  year         = {2024},
  title        = {Calendario académico 2021},
  howpublished = {Resoluciones de las entidades territoriales certificadas; actualizado el 8 de marzo de 2024},
  url          = {https://www.mineducacion.gov.co/portal/micrositios-preescolar-basica-y-media/Jornada-Escolar-2021/Calendario-Academico-2021/402903:Calendario-Academico-2021},
  urldate      = {2026-11-30},
}

@misc{mineducacion2022,
  author       = {{Ministerio de Educación Nacional}},
  year         = {2024},
  title        = {Calendario académico 2022},
  howpublished = {Semanas de receso y resoluciones de las entidades territoriales certificadas; actualizado el 8 de marzo de 2024},
  url          = {https://www.mineducacion.gov.co/portal/micrositios-preescolar-basica-y-media/Jornada-Escolar-2022/408776:Calendario-Academico-2022},
  urldate      = {2026-11-30},
}

@misc{mineducacion2023,
  author       = {{Ministerio de Educación Nacional}},
  year         = {2024},
  title        = {Calendario académico 2023},
  howpublished = {Resoluciones de las entidades territoriales certificadas; actualizado el 8 de marzo de 2024},
  url          = {https://www.mineducacion.gov.co/portal/micrositios-preescolar-basica-y-media/Matriculas-2023/413526:Calendario-Academico-2023},
  urldate      = {2026-11-30},
}

@misc{mineducacion2024,
  author       = {{Ministerio de Educación Nacional}},
  year         = {2024},
  title        = {Calendario escolar},
  howpublished = {Micrositio Matrículas 2024; resoluciones de las entidades territoriales certificadas; actualizado el 8 de marzo de 2024},
  url          = {https://www.mineducacion.gov.co/portal/micrositios-preescolar-basica-y-media/Matriculas-2024/419296:Calendario-Escolar},
  urldate      = {2026-11-30},
}
```

### 1.13 `hyndman2021` — CORREGIDA: año 2021, Melbourne; sección 4.3 confirmada

- Año de la 3.ª edición: el **Prefacio** (`https://otexts.com/fpp3/preface.html`, 200) firma «Rob J Hyndman and George Athanasopoulos
  May 2021» y da la cita oficial: «Hyndman, R.J., & Athanasopoulos, G. (2021) Forecasting: principles and practice, 3rd edition,
  OTexts: Melbourne, Australia. OTexts.com/fpp3.»; «This online version of the book was last updated on 19 November 2026. The print
  version of the book (available from Amazon) was last updated on 31 May 2021.» El *changelog* habla de «the last print edition
  (2021)». Cierra el `TODO(cita)`: año **2021**.
- Editorial/ciudad: OTexts, Melbourne, Australia (misma cita del prefacio). La página principal (`https://otexts.com/fpp3/`)
  rotula «Forecasting: Principles and Practice (3rd ed)».
- Sección 4.3: `https://otexts.com/fpp3/stlfeatures.html` redirige a `https://otexts.com/fpp3/features.html#sec-stlfeatures`. El índice
  del capítulo 4 («Time series features») lista «4.3 STL Features», y su texto define la fuerza de tendencia
  «F_T = max(0, 1 − Var(R_t)/Var(T_t + R_t))» y la de estacionalidad «F_S = max(0, 1 − Var(R_t)/Var(S_t + R_t))», que se calculan
  «using the feat_stl() function». Confirma que 4.3 es la de «STL features».
- Nota: el libro en línea cambia («Modified 30 November 2026»); la fecha de consulta importa.
- Consulta: 2026-11-30. Confianza: alta.

```bibtex
@book{hyndman2021,
  author       = {Hyndman, Rob J. and Athanasopoulos, George},
  year         = {2021},
  title        = {Forecasting: Principles and Practice},
  edition      = {3},
  publisher    = {OTexts},
  address      = {Melbourne, Australia},
  url          = {https://otexts.com/fpp3/},
  urldate      = {2026-11-30},
  note         = {Versión en línea; la sección 4.3 («STL features») es https://otexts.com/fpp3/features.html\#sec-stlfeatures},
}
```

(En BibLaTeX el campo es `location`; `address` lo acepta pandoc. El citado en el texto lleva `[@hyndman2021, sec. 4.3]`, así que
`howpublished = {Sección 4.3}` se retira.)

---

## 2. Conjunto de datos de M2 y su artículo

### 2.1 `afridi2024` — VERIFICADA (alta nueva)

- DataCite (`https://api.datacite.org/dois/10.17632/mzb4b6dff3.1`): `publicationYear` 2024; `dates` Issued 2024-11-15T13:41:07Z;
  `publisher` «Mendeley Data»; `titles` «Multi-Class Driver Behavior Image Dataset»; `url`
  `https://data.mendeley.com/datasets/mzb4b6dff3/1` (200); licencia CC BY 4.0; `version` es `null` en DataCite, pero el DOI y la
  URL terminan en `.1`/`/1` (versión 1), y `relatedIdentifiers` marca `IsVersionOf` 10.17632/mzb4b6dff3.
- Autores y orden (DataCite = BibTeX de doi.org): 1) «Sahin Afridi, Arafat», 2) «Kafy, Arafath», 3) «Nessa Moon, Ms. Nazmun»,
  4) «Shakil, Md. Shahriar». El orden coincide con la entrada del enunciado (Afridi, Kafy, Moon, Shakil). Afiliación: Daffodil
  International University.
- **Discrepancia de forma del nombre:** DataCite pone como apellidos «Sahin Afridi» y «Nessa Moon» (y «Ms.» dentro del nombre de
  pila); Crossref, para el **artículo** de los mismos autores (con ORCID), da `family` = «Afridi», `given` = «Arafat Sahin», y
  `family` = «Moon», `given` = «Ms. Nazmun Nessa». La entrada propuesta usa la forma de Crossref/artículo, que da «Afridi, A. S.» (decisión de
  formato ya anotada en `JO-1_fuentes_m2.md` F-3) y es la misma persona (ORCID 0009-0008-9188-7220). Para la tercera autora la
  fuente trae «Ms.» dentro del nombre de pila: con `Ms. Nazmun Nessa` un estilo APA imprimiría «Moon, M. N. N.», mientras que el
  enunciado y el blog escriben «Moon, N. N.»; ver la nota bajo el BibTeX.
  Un lector que busque «Sahin Afridi» en Mendeley encuentra al mismo autor.
- Año: 2024 es el del conjunto en Mendeley; el artículo es de 2025 (el enunciado dice «Afridi et al., 2024» para el conjunto).
- Consulta: 2026-11-30. Confianza: alta.

```bibtex
@dataset{afridi2024,
  author       = {Afridi, Arafat Sahin and Kafy, Arafath and Moon, Ms. Nazmun Nessa and Shakil, Md. Shahriar},
  year         = {2024},
  title        = {Multi-class driver behavior image dataset},
  version      = {1},
  type         = {Data set},
  publisher    = {Mendeley Data},
  doi          = {10.17632/mzb4b6dff3.1},
  url          = {https://doi.org/10.17632/mzb4b6dff3.1},
  urldate      = {2026-11-30},
}
```

(Decisión humana pendiente: la fuente escribe «Ms. Nazmun Nessa» como nombre de pila. Si se deja así, APA imprime «Moon, M. N. N.»;
si se escribe `Moon, Nazmun Nessa` se imprime «Moon, N. N.», que es la forma ya usada en el enunciado y en el blog. Cambiarlo es
una edición del nombre respecto de la fuente: no se aplica sin decisión de Juan José.)

---

### 2.2 `afridi2025` — VERIFICADA (alta nueva)

- Crossref (`https://api.crossref.org/works/10.1016/j.dib.2025.111529`) y el BibTeX oficial del DOI: `title` «A multi-class driver
  behavior dataset for real-time detection and road safety enhancement»; `container-title` «Data in Brief»; `volume` 60; `page`
  y `article-number` 111529; `published-print` 2025-06 (año 2025, junio); `publisher` Elsevier BV; ISSN 2352-3409; autores en
  orden Afridi (Arafat Sahin), Kafy (Arafath), Moon (Ms. Nazmun Nessa), Shakil (Md. Shahriar). Crossref **no** trae `issue`.
  Licencia de la versión de registro: CC BY 4.0 (inicio 2025-03-26).
- El DOI redirige (302) a `https://linkinghub.elsevier.com/retrieve/pii/S2352340925002616` (200). El texto completo de acceso abierto
  está en PMC12019831 (`JO-1_fuentes_m2.md` fila A).
- Coincide con la cita APA del proyecto «*Data in Brief, 60*, Article 111529». Nota: el artículo declara como repositorio de los
  datos Zenodo (10.5281/zenodo.14908802) y no cita el DOI de Mendeley (`JO-1_fuentes_m2.md` C-1; Crossref lista una referencia
  «Multi-class driver behavior image dataset, Zenodo, 2025»).
- Consulta: 2026-11-30. Confianza: alta.

```bibtex
@article{afridi2025,
  author       = {Afridi, Arafat Sahin and Kafy, Arafath and Moon, Ms. Nazmun Nessa and Shakil, Md. Shahriar},
  year         = {2025},
  title        = {A multi-class driver behavior dataset for real-time detection and road safety enhancement},
  journal      = {Data in Brief},
  volume       = {60},
  number       = {111529},
  pages        = {111529},
  doi          = {10.1016/j.dib.2025.111529},
  url          = {https://doi.org/10.1016/j.dib.2025.111529},
}
```

(Para que APA 7 imprima «Article 111529» sin número de fascículo, algunos estilos CSL usan `number`; `blog/apa.csl` debe
probarse con esta entrada. Si imprime «60(111529)», quitar `number` y dejar solo `pages`.)

---

## 3. Estimador ε² de Kruskal-Wallis — `tomczak2014` VERIFICADA (alta nueva)

- Fuente: Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited. An overview of some recommended
  measures of effect size. *Trends in Sport Sciences, 21*(1), 19–25. Se leyó el **PDF completo** (7 páginas, copia de la
  biblioteca digital de Poznań, `https://www.wbc.poznan.pl/Content/325867/download/`; objeto
  `https://www.wbc.poznan.pl/dlibra/publication/413565/edition/325867/content`, 200). Encabezado del PDF: «TRENDS in Sport
  Sciences 2014; 1(21): 19-25. ISSN 2299-9590 … MACIEJ TOMCZAK, EWA TOMCZAK»; pies de página «Vol. 1(21) TRENDS IN SPORT SCIENCES
  … March 2014».
- Fragmento literal, p. 23–24: «For the Kruskal-Wallis H-test … In addition, once the Kruskal-Wallis H-test has been computed, the
  epsilon-squared estimate of effect size can be calculated, where [1]: E²_R = H / [(n² − 1)/(n + 1)]; H — the value obtained in
  the Kruskal-Wallis test …; n — the total number of observations; E²_R — coefficient assumes the value from 0 (indicating no
  relationship) to 1 (indicating a perfect relationship)». (La fórmula salió del PDF como fracción con numerador H y denominador
  (n² − 1)/(n + 1).)
- **Equivalencia con `H/(n−1)` (confirmada algebraicamente):** (n² − 1)/(n + 1) = (n − 1)(n + 1)/(n + 1) = n − 1, así que
  E²_R = H/(n − 1) para n ≥ 2. Es el estimador de `src/m2_conduccion/eda.py::epsilon_cuadrado`. El artículo atribuye la fórmula a su
  referencia [1] (King y Minium, 2009, en polaco, no consultada); lo verificado es que **aparece en Tomczak y Tomczak**. En
  la misma página trae otro estimador distinto, η²_H = (H − k + 1)/(n − k) [26: Cohen, 2008]; no confundirlos.
- **Discrepancias menores de la fuente:** (a) la página del editor
  (`https://tss.awf.poznan.pl/The-need-to-report-effect-size-estimates-revisited-An-overview-of-some-recommended,188960,0,2.html`,
  200) lista los autores como «Ewa Tomczak, Maciej Tomczak» y no da páginas ni DOI; el PDF y la biblioteca digital dan
  «Maciej Tomczak; Ewa Tomczak» y páginas 19–25. Se sigue el PDF (el artículo mismo) y la biblioteca. (b) **No hay DOI:** Crossref no
  tiene la revista (`/journals/2299-9590` devuelve «Resource not found»; la búsqueda por título no la devuelve); por eso la
  entrada lleva `url`.
- Alcance: solo cubre el ε² de Kruskal-Wallis. Las demás pruebas del blog de M2 (Brown-Forsythe, V de Cramér, Fisher, κ de Cohen)
  siguen sin referencia (aviso del propio `TODO(cita)`); no se verificaron aquí.
- Consulta: 2026-11-30. Confianza: alta (fórmula y metadatos leídos en el PDF); media para el orden de autores en el sitio del
  editor, que contradice al PDF.

```bibtex
@article{tomczak2014,
  author       = {Tomczak, Maciej and Tomczak, Ewa},
  year         = {2014},
  title        = {The need to report effect size estimates revisited. An overview of some recommended measures of effect size},
  journal      = {Trends in Sport Sciences},
  volume       = {21},
  number       = {1},
  pages        = {19--25},
  issn         = {2299-9590},
  url          = {https://www.wbc.poznan.pl/dlibra/publication/413565/edition/325867/content},
  urldate      = {2026-11-30},
}
```

---

## 4. Documentos del Ministerio del Trabajo (operación de M1, CA-2 §1)

### 4.1 `mintrabajo2023` — VERIFICADA con límite: año 2023; día y mes no legibles

- PDF oficial (`mintrabajo.gov.co/documents/20147/74864900/05EE2023120300000060943+++REDUCCI%C3%93N+JORNADA++-TURNOS+DE+TRABAJO.pdf/0be54879-6e2f-a25f-a0cb-29b5c0668437`, 200, `application/pdf`, 13 páginas): encabezado con el
  logo del Ministerio del Trabajo; «Bogotá, Colombia,» **sin fecha**; número «08SE20231203000000048585»; «ASUNTO: Respuesta Radicado
  No. 05EE2023120300000060943 — Reducción Jornada Laboral – Turnos de Trabajo»; «Alcance de los conceptos emitidos por esta Oficina
  Asesora Jurídica»; firma «(FIRMADO EN EL ORIGINAL) Marisol Porras Mendez, Coordinadora, Grupo de Atención de Consultas en Materia
  Laboral, Oficina Asesora Jurídica».
- Fragmento que usa el blog (tabla de reducción de jornada, `alucinaciones/evidencias/CA-2/mintrabajo_concepto_08SE20231203000000048585.txt`;
  se reconfirmó la línea «máxima legal desde el 15 de julio del 2023 y el 14 …» en el PDF actual).
- **Fecha:** el documento no trae fecha legible. El año **2023** se apoya en los prefijos «2023» del número del concepto y del
  radicado de entrada y en que la fecha de creación del archivo PDF es 2023-11-10 (metadato del archivo, no del acto). El día y el
  mes quedan **NO VERIFICADOS**: no se propone «10 de noviembre de 2023». No se hizo inferencia sobre el «1203» del número.
- Autor para APA: Ministerio del Trabajo, Oficina Asesora Jurídica (autor institucional; la firmante va en `note`).
- Consulta: 2026-11-30. Confianza: alta para título, número y autor; media para el año; baja para la fecha completa.

```bibtex
@misc{mintrabajo2023,
  author       = {{Ministerio del Trabajo, Oficina Asesora Jurídica}},
  year         = {2023},
  title        = {Concepto 08SE20231203000000048585: Respuesta al radicado No. 05EE2023120300000060943, Reducción jornada laboral – turnos de trabajo},
  type         = {Concepto jurídico},
  howpublished = {Firmado por Marisol Porras Mendez, Coordinadora del Grupo de Atención de Consultas en Materia Laboral; el documento no trae fecha legible},
  url          = {https://www.mintrabajo.gov.co/documents/20147/74864900/05EE2023120300000060943+++REDUCCI%C3%93N+JORNADA++-TURNOS+DE+TRABAJO.pdf/0be54879-6e2f-a25f-a0cb-29b5c0668437},
  urldate      = {2026-11-30},
}
```

### 4.2 `mintrabajo2026` — VERIFICADA (alta nueva)

- Página oficial (`https://www.mintrabajo.gov.co/a-partir-de-hoy-la-jornada-laboral-m%C3%A1xima-en-colombia-queda-en-42-horas-semanales`,
  200; la URL con `/web/guest/` también resuelve): título «A partir de hoy, la jornada laboral máxima en Colombia queda en 42 horas
  semanales» (`og:title`, `<title>`); «Fecha de publicación: 2026-07-15»; texto: «Bogotá, 15 de julio de 2026. Desde hoy entra en
  vigor la última etapa de la Ley 2101 de 2021, con la cual la jornada laboral máxima semanal en Colombia se reduce de 44 a 42
  horas». Autor: Ministerio del Trabajo (la página no firma a una persona en el fragmento leído).
- Consulta: 2026-11-30. Confianza: alta.

```bibtex
@misc{mintrabajo2026,
  author       = {{Ministerio del Trabajo}},
  year         = {2026},
  title        = {A partir de hoy, la jornada laboral máxima en Colombia queda en 42 horas semanales},
  type         = {Comunicado de prensa},
  howpublished = {Bogotá, 15 de julio de 2026},
  url          = {https://www.mintrabajo.gov.co/a-partir-de-hoy-la-jornada-laboral-m%C3%A1xima-en-colombia-queda-en-42-horas-semanales},
  urldate      = {2026-11-30},
}
```

---

## 5. Discrepancias entre lo que estaba en el proyecto y la fuente (candidatos a la cacería)

Solo es candidato lo que una IA afirmó distinto a la fuente (con prompt literal guardado); lo demás son límites de datos o
formato. Se marcan las dos clases.

1. **`dane2024`, año.** Proyecto: `year = 2024` (el corte). Fuente: `publicationDate` y `rowsUpdatedAt` = 2025-01-24; el propio
   `DA-2_fuentes_m1.md` ya anotaba «Publicado / filas actualizadas 2025-01-24» y el `.bib` usó 2024. Evidencia: API de datos.gov.co.
   CANDIDATO A HALLAZGO (Datos, menor; origen: DA-2 / agente de DA-1b que copió el bib).
2. **`mintransporte2020`, «la fecha del acto no es legible».** El `.bib` y `CA-6_verificacion.md` V-7 dicen «NO VERIFICABLE». El
   sello del escaneo muestra día «11» y año «2020», y dos fuentes oficiales dan 11-feb-2020 (Circular Conjunta Externa; archivo
   `resolucion_0000264_del_11-02-2020.pdf`). La lectura solo por OCR no veía el sello. No es alucinación (el verificador lo declaró
   honestamente); es un hallazgo de **método** (leer el escaneo como imagen). Cerrar el `TODO(cita)` de
   `blog/secciones/05-m1-operacion.md` línea 388 con la fecha; la vigencia sigue sin normograma.
3. **`mineducacion2021`, título y año.** Proyecto: título «Calendarios académicos de las entidades territoriales certificadas, años
   lectivos 2021 a 2024» y sin año. Fuente: ese título no existe en las páginas (son cuatro con títulos propios; la de 2024 se llama
   «Calendario Escolar») y las cuatro dicen «Actualizado: 08 de marzo de 2024». CANDIDATO A HALLAZGO (Datos/Conceptos, menor): un
   título inventado por el agente que compiló `data/fuentes.md`.
4. **`congreso1983`, comentario «no se contrastó literalmente».** Ya se contrastó: el título es literal en Procuraduría,
   Cancillería y Función Pública. No es error; el comentario del `.bib` queda obsoleto.
5. **`hyndman2021`, `TODO(cita)` de año.** Resuelto: 2021 (Prefacio, mayo de 2021). El `.bib` tenía además `howpublished =
   {Sección 4.3}` mezclado con la editorial; se retira y la sección va en el localizador.
6. **`presidencia2026`, Diario Oficial.** La entrada citaba SISJUR (`Medio de Publicación` vacío) y no traía el Diario Oficial.
   Diario Oficial No. 53.580, 6-ago-2026, con «Dado a 5 de agosto de 2026». Diferencia menor de texto: el Diario Oficial dice
   «Parte del Libro 2» (omisión del original) y SISJUR «Parte 2».
7. **`afridi2024`, forma del nombre.** Mendeley/DataCite («Sahin Afridi, Arafat»; «Nessa Moon, Ms. Nazmun») frente a Crossref/artículo
   («Afridi, Arafat Sahin»; «Moon, Ms. Nazmun Nessa»). Límite de datos, no alucinación. El año del conjunto (2024) y el del
   artículo (2025) son correctos; la cita del enunciado «Afridi et al., 2024» es del conjunto.
8. **`tomczak2014`, orden de autores y DOI.** La página del editor lista «Ewa Tomczak, Maciej Tomczak» y no da páginas; el PDF y la
   biblioteca digital dan «Maciej Tomczak; Ewa Tomczak» y páginas 19–25. La sugerencia del prompt («Tomczak y Tomczak, 2014 …
   21(1)») coincide con el PDF. Sin DOI; quien la cite no debe inventar uno.
9. **`mintrabajo2023`, fecha.** El documento no trae fecha; cualquier fecha exacta que alguien escriba en el blog es inventada. La
   entrada propuesta solo pone el año 2023 (apoyado en el número del concepto y el radicado).
10. **Sin discrepancias** en `supertransporte2026`, `mehra2024`, `mcnaughton1959`, `congreso2021`, `congreso2025`,
    `mintransporte2013`, `presidencia2015`: autor, año, título, número de Diario Oficial y fecha coinciden con la fuente.

## 6. Pendientes que esta parte no cierra

- Vigencia de la Res. 264/2020 en un normograma de MinTransporte: **no encontrado**; solo la remisión del Decreto 1048/2026, art. 7.
- Número de Diario Oficial de la Res. 264/2020 y fecha exacta del concepto de MinTrabajo: **NO VERIFICADOS**.
- Referencias de las demás pruebas del blog de M2 (Brown-Forsythe, V de Cramér, Fisher, κ de Cohen) y de la parte A/C de JJ-9 (M3):
  fuera de esta parte.
- Probar que `blog/apa.csl` imprime bien `@dataset`, `afridi2025` (número de artículo) y los autores institucionales con coma en
  `{{…, Oficina Asesora Jurídica}}` antes de fusionar.
