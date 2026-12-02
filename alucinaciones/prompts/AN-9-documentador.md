# AN-9 — prompt a `documentador`, 2026-12-01

## Prompt

Cierra AN-9 (Andrés) en los documentos; no redactes contenido técnico nuevo ni decidas nada.
1. `docs/spec/PLAN.md` y `docs/spec/partes/andres.md` §4: AN-9 pasa a ✅ (1-dic). Anota que el Anexo E está pendiente de la línea
   `--8<-- "secciones/anexos/E-m1-redes.md"` en `blog/docs/index.md` (archivo de Daniel).
2. `alucinaciones/registro.md`: agrega los candidatos de AN-9 en el formato existente. Evidencia en `alucinaciones/evidencias/AN-9/`
   (`cazador.md`, `vm_*_salida.txt`), prompts en `alucinaciones/prompts/AN-9-*.md`. Candidatos (todos M1, menores, ya corregidos):
   VM-E1 «las redes ganan en P50 y P75» (Matemáticas, redactor); VM-E2 ventaja por tramo «menor que una desviación» generalizada sin
   calcular (Matemáticas, redactor); VM-E3 «log y! se omite al entrenar» (Código/Conceptos, docstring de `perdidas.nll_poisson` AN-2);
   VM-M1 «Cho no lleva sesgos» (Bibliografía, **prompt del orquestador** AN-9-redactor-tecnico.md); VM-M4 dos lecturas de «opción más
   barata» (Matemáticas, `valor_pronostico_m1.md`); L = 28 en lugar de 56 (Datos, **prompt del orquestador**, corregido por el redactor);
   H1 «apéndice A.1» no está en la versión del DOI, solo en arXiv (Bibliografía); H2 «un solo origen pronostica del 26 al 31-dic» era
   25 al 31, h = 24 a 30 (Datos; texto de A7 escrito por la sesión orquestadora el 29-nov, SIN PROMPT guardado; corregido en blog y spec);
   H3 «el error cuadrático supone ruido simétrico» (Conceptos, redactor); H4 «las verosimilitudes no están en la misma escala» frente a
   la Poisson completa comparable (Conceptos; prompts AN-4.md l.38–39 y AN-4d.md; sin corregir en el docstring de `hpo.py` ni en la
   spec S1: dilo); H5/H6 afirmaciones sin medir (redactor, quitadas); H7 CPU de la búsqueda no registrado (Datos, redactor).
3. `docs/MEMORIA.md` (≤ 150 líneas; hoy tiene 150): condensa lo necesario para agregar (a) una línea AN-9 ✅ en «Estado» tras la de AN-6
   (sección 04 y Anexo E; 7 referencias nuevas verificadas en `references.bib` —parciales: hyndman2006, koenker1978, salinas2020,
   cameron2013, gneiting2011b—; GRU en la convención de `torch.nn.GRU`; 3 tablas del anexo con RMSE y MAE por ruta; pendientes para
   Daniel: la línea del anexo en `index.md`; para Andrés: 4 marcas `revisar: Andrés` y `TODO(cita)` de la binomial negativa con k),
   (b) una línea nueva arriba de la bitácora, (c) candidatos de AN-9 en «Cacería» → M1, (d) en «Pendientes» de Andrés, quitar AN-9
   (queda AN-10). No borres decisiones vigentes; condensa bitácora antigua o redundante.
Reporta qué condensaste. No hagas commit.
