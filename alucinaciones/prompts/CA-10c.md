# Prompt CA-10c — redactor-tecnico (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/redactor-tecnico.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. **Prohibido `git add`, `git commit`, `git push`,
`git stash`, `git checkout`, `git merge`.** No corras `run.py export/figures/notebooks` ni la suite completa.

Correcciones de los borradores de CA-10 tras tres verificaciones. Lee primero los informes y aplica **solo** lo que dicen:
- `docs/investigacion/CA-10_verificacion.md` (cazador-alucinaciones; candidatos H-CA10-1 y H-CA10-2 y menores M-1…M-9;
  evidencia en `alucinaciones/evidencias/CA-10/`);
- el resumen de las otras dos verificaciones, abajo.
Archivos tuyos: `blog/secciones/03-m1-datos-descriptivo.md` (solo subsecciones «Variable objetivo» a «Veredicto»),
`blog/secciones/05-m1-operacion.md`, `blog/secciones/10-etica.md`, `blog/references.bib` (agregar entradas) y el comentario
(docstring) de `src/m1_demanda/eda.py` ~349-353 (solo el texto, no el código). **No borres** lo que fue IA y luego se corrige: el
registro de la cacería lo lleva la orquestadora; tú solo corriges el texto.

## Decisiones de Camila (29-nov) que debes reflejar
- Tope de 42 h: el blog 05 dice explícitamente que J_ef·(7−s) = 42 acota solo las horas **de conducción** y que depende del supuesto
  de que el relevo a bordo no consume jornada (en Bogotá–Cali cada conductor va 10 h a bordo: 5 al volante y 5 de relevo; si el
  relevo contara, serían 10 h/día y 60 h/semana). Junto a eso, la nota de la hora de pausa: el supuesto se mantiene y, si la pausa
  contara, la jornada efectiva debería bajar (6 h + 1 h = 42 h); se trata como sensibilidad en CA-6. Ver la nota de
  `jornada_efectiva_h` en `configs/m1/operacion.yaml`.
- Cali 2023: se mantiene 2023-01-30 = receso (`data/fuentes.md`, punto 5b).

## Correcciones
1. **H-CA10-1 (fuerza anual MSTL)**: la cifra «con ruido blanco ~0,4» y que el componente anual es «periódico» son falsas (con
   `robust=True` el ruido blanco da 0,15 en promedio, 0,07–0,22; el componente anual absorbe días atípicos, p. ej. Sogamoso→Bogotá
   2023-05-21, y sin ellos la fuerza anual de esa ruta baja de 0,836 a 0,377). Corrige el docstring de `eda.py` y el blog 03 (~361-362,
   ~374-376, pies ~396 y ~402) con las cifras y archivos del informe del cazador; la conclusión «no leer la fuerza anual como
   estacionalidad confirmada» se mantiene con la razón correcta. Precisión: el modelo es multiplicativo en la escala de 1+y.
2. **H-CA10-2 (ética M2)**: `10-etica.md` ~46 y la tabla ~86 afirman que el proyecto aplica la condición más restrictiva y «no
   redistribuye»; es falso: el repo es público y en `main` están las 7 276 imágenes 224×224 (decisión D1 de `docs/spec/partes/jose.md`).
   Reescribe con la verdad verificable: las imágenes están versionadas en un repositorio público, el Data Use Agreement de Zenodo
   prohíbe compartir el conjunto, la contradicción está abierta y la decide José/Daniel (JO-11) — con un `<!-- pendiente: José,
   Daniel (JO-11): retirar imágenes o repo privado -->`. Nada de afirmar una mitigación que no existe.
3. Menores del cazador M-1…M-9 (aplícalos todos según su §4); en particular M-6 (4 656 vs 3 602 son modelados; observados 4 106 vs
   3 632), M-1, M-3 (ventana del salto del tránsito: describe la correcta y deja `<!-- revisar: Camila — implicaciones.json describe
   mal la ventana -->`), M-4 (definición de puente igual a `data/fuentes.md`), M-8 (cita el archivo que sí contiene el ρ de Spearman o
   quita la cifra).
4. Del verificador matemático: N* deja «al menos s» días libres; con ausentismo N* es aproximación (la demostración vale con a = 0; en
   los datos cambia una semana, Bogotá–Cali del 12-dic, 368 frente a 369) — dilo; ρ* es promedio **ponderado por O_r**
   (ΣA/ΣO = Σ (O_r/ΣO)(A_r/O_r)); en la sensibilidad, los despachos no dependen de T_ciclo ni de H (solo los vehículos); la marca
   «revisar» sobre McNaughton se queda (no se leyó el artículo) y la cita queda narrativa: «McNaughton (1959)».
5. Del auditor de entregables:
   - «Fuente:» de las 10 figuras: la ruta correcta es `blog/docs/figures/m1/…` (ya no `results/figures/m1/`).
   - Res. 264/2020 en el 05 (~371-373): Semana Santa y «5 de junio a 31 de julio» son periodos distintos (art. 8; ver
     `docs/investigacion/CA-6_verificacion.md`, V-7). Cítala con `[@mintransporte2020, art. 8]`, también en el 03 (~543).
   - Fuentes primarias del calendario en el 03 (~484-503): Ley 51 de 1983, Decreto 1075 de 2015 art. 2.4.3.4.1 y los calendarios
     escolares (listados MEN). Agrega entradas al `.bib` **solo** con los datos y URL que están en `data/fuentes.md` y
     `docs/investigacion/CA-1_*.md` (sigue el estilo de las normas ya agregadas) y cítalas.
   - Hipótesis de Semana Santa: acota el enunciado o la lectura a lo analizado (el patrón de salida y regreso no se analizó).
   - Ética M1: usa `[@mintransporte2013]`/`[@presidencia2015]` en vez de nombrar el archivo; ética M2: «cabinas, cámaras e
     iluminación de un solo contexto» sin fuente → márcalo como hipótesis o cítalo desde `docs/investigacion/JO-1_fuentes_m2.md`.
   - `TODO(cita)` de la «fuerza» (03 ~369): el verificador leyó Hyndman y Athanasopoulos, *Forecasting: Principles and Practice*
     (3.ª ed.), §4.3, https://otexts.com/fpp3/stlfeatures.html, consultado el 29-nov-2026. Agrega la entrada con esos datos (formato
     `@book` en línea, editorial OTexts, año 2021 solo si lo confirma `docs/investigacion/CA-10_verificacion.md`; si no, deja el año
     como `TODO(cita)` en comentario y cita el capítulo por su URL).

Al final: `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml`, `.venv/bin/python -m pytest -q tests/test_blog.py tests/test_eda_m1.py`.
Reporta los cambios por punto, entradas nuevas del .bib con su fuente, y lo que no pudiste aplicar.
