# AN-10 — prompt a `redactor-tecnico` (Sonnet), 2026-12-01

## Prompt

Ejecuta AN-10 (cacería consolidada) en la rama `dev/andres-an10`. Fuente de la selección y de los textos de explicación/justificación/
decisión: `/tmp/claude-1000/-home-andy-Documentos-Estudio-Universidad-SeptimoSemestre-RedesNeuronales-Trabajo-3-Trabajo3-Redes-Neuronales/5e603997-ea86-41ea-a49f-21865c0e0de5/scratchpad/AN-10_caceria_seleccion.md`
(§1 criterio, §2 tabla de los 9, §3 texto por hallazgo, §4 patrones). Prompt del consolidador: `alucinaciones/prompts/AN-10.md`.
Español. No hagas commit ni push. No toques `src/`.

A. `alucinaciones/registro.md`:
 1. Numera H-01…H-09 como la tabla §2. La actual «H-01» (marca `\bibliografia`) pasa a H-09. Cada entrada confirmada cambia su «Estado» a
    **confirmado** y recibe tres puntos al final: «7. Explicación», «8. Justificación de la decisión» y «9. Decisión del consolidador»,
    con el texto de §3 (sin recortarlo). Orden de entradas: déjalas donde están; solo cambia el título a «H-0N — …».
 2. La entrada «H-?? (AN-7, dos candidatos)» se divide: H-06 queda solo con «La red mejora la frontera operativa» (caso (a)), con sus 6
    puntos reescritos solo para ese caso; el otro caso pasa SIN cambios de contenido a una entrada aparte «H-?? (AN-7)» con estado candidato.
 3. Actualiza la tabla «Cobertura» (y su encabezado/conteos) con los 9 confirmados. No borres ningún candidato.
 4. NO conviertas en hallazgos ni menciones como candidatos de la selección los 13 candidatos de «H-?? (AN-9 …)»; déjalos como están.
B. `blog/secciones/12-caceria.md`: reemplaza `<!-- pendiente … -->` por: criterio de selección (§1), tabla de los 9 (§2), un resumen de 5–8
   líneas por hallazgo con los 6 puntos del enunciado (prompt, respuesta, sospecha, evidencia, corrección, lección) y enlaces al prompt y a la
   evidencia en el repositorio (mira cómo enlazan otras secciones al repo, p. ej. 11-uso-ia.md o 13-reproducibilidad.md), los patrones (§4) y
   «Verificaciones que salieron correctas» (las que consten en el registro: p. ej. Bergsma, Hu y Rendle de JJ-9, JJ-9 R2 con 41 entradas, etc.).
   Sin figuras ni tablas huérfanas: la tabla de los 9 es `::: tabla` con Título y Fuente y se cita con `[[tab:…]]`; sigue el formato de 05 y del Anexo D.
C. **Verificación previa obligatoria.** Mientras escribes, compara cada número, ruta, línea y cita de §3 con `alucinaciones/registro.md` y con la
   evidencia. Si algo no coincide, NO lo corrijas: déjalo tal como la fuente del registro lo dice, márcalo en el texto con
   `<!-- DISCREPANCIA: … -->` y repórtalo al final con la cifra de §3, la del registro/evidencia y el archivo. Ejemplos a revisar: el gradiente
   «−2,69e-02 / −1,0e-05» de H-02 (no lo encontré en `alucinaciones/evidencias/AN-2/*.txt` con ese formato), «405 pruebas y 27 mutaciones»,
   «6 fallaban antes y 0 después (30 casos)», «129 pares a ≤ 10 s, 37 entre train y prueba», «8 de 20 ensayos», «1,003 en r ≈ 0,212»,
   números de línea del registro (~428, ~847, ~300, ~1102, ~1045, ~1442, ~39, ~951, ~17) que cambian al editar.
Al terminar, lista: archivos tocados, figuras/tablas con su id y dónde se citan, y todas las discrepancias. Después de tu informe se despachan
`cazador-alucinaciones` y `revisor-spec`; no los despaches tú.
