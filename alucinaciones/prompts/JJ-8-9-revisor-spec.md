# Prompt literal — JJ-8/JJ-9 R3, revisor-spec (Sonnet), 2026-11-30

Revisión R3 de las tareas JJ-8 (fundamentación matemática común) y JJ-9 (bibliografía APA 7) del Trabajo 3 (te dirige Juan
José; rama dev/juanjose). SOLO LECTURA: no modifiques ningún archivo; escribe solo tu informe en
`alucinaciones/evidencias/JJ-9/r3_revisor_spec.md`. Sin commits. Python: `.venv\Scripts\python`.

## Qué exige el enunciado (Anexo de `docs/spec/SPEC.md`, «Entregables», reporte técnico)
- «Bibliografía en formato APA (7.ª edición). Todas las referencias deben existir, ser verificables y estar citadas en el texto.
  Una referencia inexistente se penaliza.»
- «Fundamentación matemática común: definición de neurona artificial y de cada función de activación utilizada; el algoritmo de
  backpropagation y las ecuaciones de actualización del optimizador utilizado; la formulación de cada técnica de
  regularización. Además, la fundamentación propia de cada módulo.»
- «Figuras y tablas numeradas, con título y fuente, y todas citadas explícitamente en el texto.»
Spec de Juan José (`docs/spec/partes/juanjose.md` §3.4 y tabla de tareas): JJ-8 aceptación «Cubre todo lo usado por los tres
módulos»; JJ-9 aceptación «Toda entrada con DOI o URL que resuelve y citada en el texto»; «`references.bib` solo con BibTeX
oficial del DOI contrastado con Crossref». Núcleo §0 (reglas 4 y 7) y CLAUDE.md: prohibido inventar; sin rutas de archivos
dentro de las frases del blog; idioma español.

## Qué revisar
1. `blog/secciones/02-fundamentos-comunes.md`: que cubra los cuatro puntos (neurona; CADA activación usada; backpropagation;
   ecuaciones de CADA optimizador usado; formulación de CADA técnica de regularización) para las redes finales de los TRES
   módulos, contrastando con el inventario `alucinaciones/evidencias/JJ-8/inventario_F1.md` (lista medida en el código: M1 en
   la rama `origin/dev/andres`, M2 y M3 en el árbol). Señala cualquier activación, optimizador o técnica del inventario que
   falte en la sección, o cualquier cosa de la sección que no esté en el inventario. Que no repita la fundamentación propia de
   cada módulo (la enlaza), que las tablas tengan título, fuente y se citen antes, y que no haya rutas en las frases.
2. Bibliografía: `blog/references.bib` frente a las citas del blog (todas las entradas citadas y todas las citas con entrada:
   compruébalo con el hook `blog/hooks/reporte.py` — funciones `expandir_inclusiones`, `_COMENTARIO`, `_CITA`, `_CLAVE`,
   `claves_bib` — sobre `blog/docs/index.md`); cada entrada con `doi` o `url`; que cada entrada tenga evidencia de verificación en
   `docs/investigacion/JJ-9_verificacion_bibliografia.md` o `..._parteB.md` (o en un documento previo citado en el comentario de
   la entrada); formato APA 7 de la lista renderizada (construye el blog con
   `.venv\Scripts\python -m mkdocs build --strict -f blog/mkdocs.yml -d <carpeta temporal fuera del repo>` y lee la sección de
   referencias de `index.html`).
3. Reemplazos en secciones de otros dueños: `git diff -- blog/secciones/03-m1-datos-descriptivo.md blog/secciones/05-m1-operacion.md blog/secciones/06-m2-conduccion.md`
   — la regla de la tarea es que en las secciones de otros SOLO se reemplazan marcas `TODO(cita)` / `[VERIFICAR]` por la clave
   verificada, sin ningún otro cambio de texto. Dime si algún cambio excede esa regla. En `07-m3-recomendacion.md` (sección del
   propio Juan José) revisa el diff de las citas añadidas.
4. Marcas `TODO(cita)` / `[VERIFICAR]` que queden en `blog/secciones/*.md`: lístalas con su dueño.

## Informe
Veredicto APROBADO / APROBADO CON CAMBIOS / RECHAZADO, hallazgos numerados (bloqueante / menor) con archivo:línea y la
corrección exacta propuesta. En tu mensaje final: veredicto y hallazgos.
