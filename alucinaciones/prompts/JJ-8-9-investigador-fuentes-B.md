# Prompt literal — JJ-9 B2 (parte B: entradas existentes, datos y normas), investigador-fuentes (Sonnet), 2026-11-30

Tarea JJ-9, paso B2, parte B (Trabajo 3; te dirige Juan José). Verifica referencias bibliográficas contra fuente primaria o
registro bibliográfico confiable. NO edites ningún archivo del repositorio salvo el que se te pide escribir; sin commits.

## Reglas (núcleo §0 y enunciado)
- El enunciado exige bibliografía APA 7 en la que «todas las referencias deben existir, ser verificables y estar citadas en el
  texto. Una referencia inexistente se penaliza». Prohibido inventar autores, años, títulos, números, páginas, fechas o DOI. Lo
  que no confirmes en la fuente queda `NO VERIFICADO` y no se propone. Normas colombianas: solo desde su fuente oficial
  (Secretaría del Senado, Función Pública, Diario Oficial, normograma del ministerio, alcaldías/SISJUR).
- Fuentes válidas: página del editor, DOI que resuelve, Crossref (`https://api.crossref.org/works/<doi>`), BibTeX oficial del DOI
  (`curl -sL -H "Accept: application/x-bibtex" https://doi.org/<doi>`), DataCite para DOI de conjuntos de datos
  (`https://api.datacite.org/dois/<doi>`), portales oficiales. Una búsqueda web sola no basta.
- Los documentos previos del proyecto (`docs/investigacion/*.md`) ya registran verificaciones; úsalos como punto de partida,
  pero vuelve a abrir cada URL (¿resuelve hoy?) y compara cada campo de la entrada BibTeX con la fuente.

## Referencias a verificar (parte B)
1. Las 13 entradas que ya están en `blog/references.bib` (léelo): `supertransporte2026`, `dane2024`, `mehra2024`,
   `mcnaughton1959`, `congreso2021`, `congreso2025`, `mintransporte2013`, `mintransporte2020`, `presidencia2015`,
   `presidencia2026`, `congreso1983`, `mineducacion2021`, `hyndman2021`. Para cada una: ¿la URL/DOI resuelve hoy?, ¿autor,
   año, título, número de Diario Oficial / fecha, editorial coinciden con la fuente? Puntos abiertos conocidos:
   - `hyndman2021`: confirmar el año de la 3.ª edición de *Forecasting: Principles and Practice* (OTexts), la ciudad/editorial y
     que la sección 4.3 sea la de «STL features» (fuerza de tendencia y estacionalidad). Comentario actual: `TODO(cita): año`.
   - `mintransporte2020`: la fecha del acto de la Resolución 264 de 2020 no era legible en la copia; búscala en el normograma
     de MinTransporte u otra fuente oficial (`docs/investigacion/CA-6_verificacion.md`, V-7). Si no se encuentra, dilo.
   - `congreso1983`: el título de la Ley 51 de 1983 no se contrastó literalmente (`docs/investigacion/CA-1_verificacion.md`).
   - `mineducacion2021`: no tiene año (`year`); determina qué año corresponde o si debe ir `n.d.`.
2. Conjunto de datos de M2 y su artículo (marca `TODO(cita)` en la sección de M2; datos de `docs/investigacion/JO-1_fuentes_m2.md`):
   - `afridi2024`: Afridi, A. S., Kafy, A., Moon, N. N., & Shakil, M. S. (2024). *Multi-class driver behavior image dataset*
     (Version 1) [Data set]. Mendeley Data. https://doi.org/10.17632/mzb4b6dff3.1 — verificar en DataCite/Mendeley (autores
     y su orden, año de publicación, versión).
   - `afridi2025`: Afridi, A. S., Kafy, A., Moon, N. N., & Shakil, M. S. (2025). A multi-class driver behavior dataset for
     real-time detection and road safety enhancement. *Data in Brief, 60*, Article 111529. https://doi.org/10.1016/j.dib.2025.111529
     — verificar en Crossref (autores, año, volumen, número de artículo).
3. Marca `TODO(cita)` de la sección de M2: «el estimador ε² = H/(n−1) de Kruskal-Wallis necesita una referencia verificada».
   Propón como máximo una referencia verificable donde aparezca ese estimador (p. ej. Tomczak y Tomczak, 2014, «The need to
   report effect size estimates revisited…», Trends in Sport Sciences, 21(1)); confirma en el texto de la fuente que la fórmula
   equivale a H/(n−1). Si no la confirmas, NO VERIFICADA.
4. Marca `TODO(cita)` de la sección de operación de M1: «agregar a references.bib el concepto 08SE20231203000000048585 y el
   comunicado de MinTrabajo del 15-jul-2026 (CA-2_verificacion.md §1)». Lee `docs/investigacion/CA-2_verificacion.md` §1 y
   verifica en la fuente oficial (sitio del Ministerio del Trabajo) autor, fecha, título y URL de cada documento.

## Qué entregar
Escribe `docs/investigacion/JJ-9_verificacion_bibliografia_parteB.md` (en español), con encabezado «Parte B — entradas
existentes, datos y normas» y, por cada referencia: clave (apellido o autor institucional en minúsculas sin tildes ni espacios
+ año, expresión `[a-z]+\d{4}[a-z]?`; conserva las claves existentes), estado (VERIFICADA / CORREGIDA: qué campo cambia y por
qué / NO VERIFICADA: por qué), campos verificados, URL(s) consultadas con fecha de consulta (2026-11-30) y el BibTeX propuesto
(BibLaTeX para pandoc-citeproc + APA 7: `@article`, `@dataset`, `@book`, `@misc` con `author`, `year`, `title`, … y `doi` o
`url` obligatorio). Para las entradas existentes sin cambios basta «sin cambios» y la evidencia. Termina con una lista de
discrepancias entre lo que estaba en el proyecto y la fuente (candidatos a la cacería). En tu mensaje final da el resumen:
tabla clave → estado → DOI/URL, y discrepancias.
