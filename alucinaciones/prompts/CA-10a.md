# Prompt CA-10a — redactor-tecnico (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/redactor-tecnico.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. **Prohibido `git add`, `git commit`, `git push`,
`git stash`, `git checkout`, `git merge`.** En paralelo otro redactor escribe `blog/secciones/10-etica.md`: no lo toques.

## Tarea (CA-10, parte M1): redactar el descriptivo de M1 (secciones 3–7) y la sección de operación
Archivos tuyos: `blog/secciones/03-m1-datos-descriptivo.md` (**solo** las subsecciones «Variable objetivo», «Estructura y
heterogeneidad», «Hipótesis explícitas», «Implicaciones para el modelado» y «Veredicto de las hipótesis»; la «Ficha del conjunto» y
«Diccionario y calidad» son de Daniel: no las toques), `blog/secciones/05-m1-operacion.md` y `blog/references.bib` (agregar
entradas; también recibirás al final una lista de entradas que necesita el redactor de ética).

Lee primero: `blog/README.md` (sintaxis de figuras, tablas, citas; `mkdocs build --strict`); núcleo `docs/spec/SPEC.md` §5.12
(plantilla de las 7 secciones) y el Anexo («Módulo 1»: tareas 1–4, preguntas de negocio 1, 2 y 4, limitaciones que deben discutir,
figuras mínimas; y los requisitos del reporte: figuras y tablas numeradas con título y fuente, todas citadas en el texto, APA 7);
`docs/spec/partes/camila.md` §3.1–§3.6; `docs/MEMORIA.md` (decisiones vigentes de M1).

**Fuentes de los números (no inventes nada; todo número sale de un archivo y se cita su ruta en «Fuente:»):**
- Descriptivo: `results/data/m1/eda/` (`hipotesis.json` con 10 hipótesis, `perfil_semanal.csv`, `perfil_mensual.csv`,
  `descomposicion_resumen.csv`, `efectos_calendario.csv`, `tendencia_anual.csv`, `transito_*`, `clases_por_ruta_anio.csv`,
  `implicaciones.json`, `hallazgos.json`, `objetivo_por_ruta.csv`); figuras en `blog/docs/figures/m1/` (`m1_series_rutas.png`,
  `m1_descomposicion_*.png`, `m1_perfil_semanal.png`, `m1_perfil_mensual.png`, `m1_tendencia_anual.png`, `m1_transito_*.png`,
  `m1_clases_rutas.png`); `src/m1_demanda/eda.py` y `eda_hipotesis.py` (cómo se calculó cada cosa); `data/fuentes.md` y
  `docs/investigacion/CA-1_*.md` (calendario exógeno y fuentes).
- Veredicto: las 10 hipótesis siguen en `pendiente` hasta modelar (regla del núcleo §5.12). Escribe la tabla con id, enunciado
  corto, resultado descriptivo y veredicto «pendiente», y un comentario `<!-- pendiente: Camila (cerrar con AN-5/CA-6) -->`.
- Operación: `src/m1_demanda/operacion.py` (encabezado con las ecuaciones (1)–(5b) y su función), `configs/m1/operacion.yaml` (cada
  parámetro con su fuente o `supuesto: true`, y las notas con las decisiones y cifras de validación),
  `results/data/m1/operacion/resumen.json`, `nomina_semanal.csv`, `flota_por_corredor.csv`; figura
  `blog/docs/figures/m1/m1_flota_conductores_ejemplo.png` (es EJEMPLO con demanda observada, dic-2022: dilo así en el título);
  normativa en `docs/investigacion/CA-2_normativa_operacion.md` y `CA-2_verificacion.md` (usa la versión corregida: lee la «Fe de
  erratas» al inicio del informe); marco legal de flota en `docs/investigacion/CA-6_costos_flota.md` (con su «Fe de erratas») y
  `CA-6_verificacion.md`.

**Contenido de `05-m1-operacion.md`:** (a) caso de uso y qué decide la operación; (b) fundamentación matemática de flota y conductores:
cada ecuación (1)–(5b) en LaTeX con la justificación de cada término (capacidad efectiva, ocupación objetivo y multiplicador por ruta,
vueltas fraccionarias, ida y regreso, tripulación por la Res. 315/2013, piernas, jornada efectiva y descanso, ausentismo, nómina diaria
y semanal mínima N* con el argumento de McNaughton); (c) calibración solo con train y validación fuera de ventana (cifras del YAML y de
`resumen.json`); (d) normativa de jornada citada desde su fuente; (e) tabla de parámetros con fuente o supuesto; (f) la figura de
ejemplo; (g) subsecciones de las preguntas de negocio 1, 2 y 4, y de limitaciones (las tres del enunciado: pasajeros que suben en la vía,
sentido de regreso, demanda limitada por la oferta), con lo que ya se puede decir con datos y un comentario
`<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) -->` donde van los resultados de los 30 días, la sensibilidad y la
temporada alta. Marco legal de la pregunta 4: el mapeo decidido por Camila (propia = propia o vinculada hasta la capacidad máxima
fijada; arrendada = contrato con servicio especial en alta demanda, art. 2.2.1.6.3.5 mod. Decreto 1048/2026 y Res. 264/2020; convenio
= figura estable), sin cifras de costo en pesos (no hay fuente oficial).

**Citas:** solo referencias verificadas en `docs/investigacion/` (normas con su URL oficial y fecha de consulta; McNaughton 1959 solo
con los datos bibliográficos confirmados). Normas como `@legislation` o `@misc` según el estilo de las entradas existentes. Lo que no
tenga fuente verificada: `TODO(cita)` en comentario, no se cita. **Prohibido escribir referencias de memoria.**

Al final: `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml` debe pasar (repórtalo); `.venv/bin/python -m pytest -q tests/test_blog.py`.
Reporta: qué escribiste por subsección, figuras y tablas numeradas, entradas nuevas del .bib, `TODO` abiertos y salida del build.
