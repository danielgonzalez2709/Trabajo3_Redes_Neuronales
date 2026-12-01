# Prompt CA-10b — redactor-tecnico (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/redactor-tecnico.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. **Prohibido `git add`, `git commit`, `git push`,
`git stash`, `git checkout`, `git merge`.** En paralelo otro redactor escribe `blog/secciones/03-…` y `05-…` y es el único que edita
`blog/references.bib`: **no edites el .bib**; en tu reporte lista las entradas que necesitas, con la fuente verificada de cada una
(ruta del archivo de `docs/investigacion/` donde está), y en el texto usa la clave propuesta.

## Tarea (CA-10, parte ética): `blog/secciones/10-etica.md`, sección de ética consolidada de los tres sistemas
Requisito del enunciado (núcleo `docs/spec/SPEC.md`, Anexo, requisitos del reporte): «Sección de ética: manejo de datos, privacidad
de conductores y usuarios, sesgos de los conjuntos de datos y riesgos de cada sistema» (lee el texto literal). Camila consolida;
cada dueño aporta la ética de su módulo (núcleo §2, «Obligaciones de todos», y el cronograma del dom 29).

Lee: `blog/README.md` (sintaxis); `docs/MEMORIA.md`; las secciones de los módulos `blog/secciones/03-…`, `04-…`, `06-m2-conduccion.md`,
`07-m3-recomendacion.md`; las specs `docs/spec/partes/{camila,jose,juanjose,andres}.md` (busca «ética», licencias, privacidad);
fuentes: `docs/investigacion/DA-2_fuentes_m1.md`, `JO-1_fuentes_m2.md` (y lo que haya de M2: el DATA USE AGREEMENT de Zenodo que
prohíbe redistribuir y menciona rostros visibles), `JJ-1_fuentes_m3.md` (licencia contradictoria MIT / CC0 / «non-commercial»;
`Name`, `Email`, `ReviewText` no pasan a procesados), `CA-2_*.md` (jornada y fatiga de conductores), `CA-6_*.md`.

Estructura sugerida: (1) principios y alcance; (2) M1 (demanda): datos agregados sin personas, uso del pronóstico para decidir flota y
conductores (riesgo de sobrecargar conductores o de dejar pasajeros sin servicio; demanda censurada por la oferta; cumplimiento de
jornada y descanso); (3) M2 (conducción distractiva): imágenes de personas, consentimiento y licencia del conjunto, prohibición de
redistribuir, falsos positivos y negativos de las alertas, vigilancia laboral, sesgos de las imágenes; (4) M3 (recomendación): datos
generados, licencia contradictoria, privacidad (campos que se eliminaron), sesgo de popularidad y burbujas; (5) riesgos transversales
y mitigaciones del proyecto (sin internet en experimentos, partición sin fuga, uso de IA con cacería de alucinaciones); (6) tabla
resumen sistema × riesgo × mitigación. Todo con base en lo que el repo documenta: **prohibido inventar** datos, normas o
afirmaciones sobre los conjuntos. Donde la ética de un módulo dependa de su dueño y aún no esté escrita en el repo, deja un
comentario `<!-- pendiente: <dueño> (<ID>) -->` y escribe solo lo verificable. Normas o artículos solo si están citados en
`docs/investigacion/`; si no, `TODO(cita)` en comentario.

Al final: `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml` (si falla solo por las claves que el otro redactor aún no agregó al .bib,
dilo explícitamente) y reporta: estructura, afirmaciones con su fuente en el repo, claves .bib que necesitas y pendientes por dueño.
