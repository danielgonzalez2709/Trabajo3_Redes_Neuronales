# Prompt CA-10-verificacion — auditor-entregables, verificador-matematico y cazador-alucinaciones — 2026-11-29 — orquesta: Camila

(Mismo texto para los tres; cada uno aplica su rol de `.claude/agents/<rol>.md`, que debe leer primero.)

Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Borradores de CA-10 (blog de Camila),
escritos por `redactor-tecnico` con los prompts literales `alucinaciones/prompts/CA-10a.md` y `CA-10b.md`:
- `blog/secciones/03-m1-datos-descriptivo.md` (solo las subsecciones «Variable objetivo» a «Veredicto de las hipótesis»; la ficha y el
  diccionario son de Daniel, fuera de alcance);
- `blog/secciones/05-m1-operacion.md` (operación: ecuaciones (1)–(5b), calibración, normativa, preguntas de negocio 1, 2 y 4,
  limitaciones);
- `blog/secciones/10-etica.md` (ética consolidada de M1, M2 y M3);
- 7 entradas nuevas de `blog/references.bib` (`mcnaughton1959`, `congreso2021`, `congreso2025`, `mintransporte2013`,
  `mintransporte2020`, `presidencia2015`, `presidencia2026`).
Lo marcado `<!-- pendiente: Camila (CA-6…) -->` espera los pronósticos de AN-5: no es un hallazgo. Contexto: núcleo `docs/spec/SPEC.md`
§5.12 y el Anexo (Módulo 1 y requisitos del reporte); `docs/spec/partes/camila.md`; `docs/MEMORIA.md`.

Roles:
- **auditor-entregables:** recorre el Anexo como lista de chequeo para lo que cubren estas tres secciones (plantilla de 7
  subsecciones, figuras mínimas de M1 que son de Camila, preguntas de negocio 1, 2 y 4, limitaciones, ética, figuras y tablas
  numeradas con título y fuente y citadas, APA). Reporta qué existe, dónde y qué falta, separando lo que falta por CA-6/AN-5.
- **verificador-matematico:** verifica de forma independiente las ecuaciones de `05-m1-operacion.md` contra
  `src/m1_demanda/operacion.py` y su justificación (incluido el argumento de McNaughton para N* y la cuenta de jornada semanal
  J_ef·(7−s) frente al tope de 42 h), y las fórmulas del 03 (fuerza de componentes MSTL, razón pico/valle). Recalcula con script
  propio 3–5 cifras de cada sección desde `results/`. APROBADO / APROBADO CON OBSERVACIONES / NO APROBADO.
- **cazador-alucinaciones:** contrasta con su fuente cada cifra de las tres secciones (archivo de `results/` o `data/` citado en
  «Fuente:» o en el texto), cada entrada nueva del .bib contra su fuente oficial o el registro del DOI, y cada afirmación normativa
  o sobre los conjuntos de datos contra `docs/investigacion/`. Marca lo que sea razonamiento del redactor presentado como hecho.
  Escribe tu informe en `docs/investigacion/CA-10_verificacion.md` y la evidencia en `alucinaciones/evidencias/CA-10/`; si hay
  afirmaciones falsas, redacta los candidatos con la plantilla de `alucinaciones/registro.md` dentro de tu informe (no edites el
  registro).

Todos: solo lectura sobre el repo salvo los archivos que tu rol indica arriba; no ejecutes git add/commit/stash/checkout/merge, ni
`run.py export/figures/notebooks` ni la suite completa. Puedes correr `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml`.
Reporta hallazgos con `archivo:línea` y severidad.
