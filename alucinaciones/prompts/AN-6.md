# AN-6 — prompt literal de Andrés a la sesión orquestadora (Opus 5.5), 2026-12-01

Mensaje que lo acompaña: «Listo, ahora vamos con la AN-6, lo relacionado a la cacería lo hacemos cuando estemos en AN-10, allí tomaré las decisiones correspondientes, actualicemos el núcleo en esta PR junto con AN-6 y puedes borrar t3-an7, te adjunto el prompt de AN-6»

---

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos con **AN-6** (figuras de las redes de M1) de `docs/spec/partes/andres.md`. Soy principiante:
explícame en español, con palabras simples, cada decisión antes de implementarla y al cerrar cada paso. **La prioridad es la
calidad**: no recortes pruebas ni revisiones. La entrega es hoy, así que avísame si algo bloquea.

## 0. Preparación
1. AN-4, AN-5, AN-7 (PR #34) y AN-8 (PR #30) ya están en `main`. En la carpeta principal del repo: `git fetch origin`,
   `git switch main`, `git pull` y `git switch -c dev/andres-an6`. Usa el Python del `.venv` de esa carpeta. Si alguna otra
   sesión mía sigue abierta en esa carpeta, detente y pregúntame antes de cambiar de rama. Nada de `push` hasta que yo lo diga.
2. **Antes de enviar cualquier prompt a un subagente**, guarda este prompt literal en `alucinaciones/prompts/AN-6.md`
   (protocolo, paso 3) y luego cada prompt que mandes, igual que en AN-4, AN-5 y AN-8.
3. Lee completos: `docs/spec/SPEC.md` (incluido el Anexo: «Figuras mínimas del módulo» de M1, «Figuras mínimas comunes»,
   reporte técnico: figuras numeradas, con título y fuente, sin figuras huérfanas), `docs/spec/partes/andres.md` (§1, §3.3,
   §3.4, §3.4b y §4), `docs/MEMORIA.md`, núcleo §4.1 y §5.9, `src/viz/{estilo,paleta,figs_m1_datos,figs_m1_operacion}.py` y
   sus pruebas `tests/test_figs_m1_{datos,operacion}.py` (de Camila: patrón y nombres/colores de ruta), `src/viz/figs_m3.py`
   (solo como patrón de las figuras comunes: `fig_red_arquitectura`, `fig_red_curvas`, `fig_busqueda`, `fig_cajas`; **no
   importes nada de M3**), `src/comun/cli.py` (`_figures`), `tests/test_no_network.py` (`figuras_a_temporal`),
   `src/m1_demanda/experimento.py` (qué escribe en `semillas/`, `curvas/`, `arquitectura/`, `pred_test_*`, `por_dia`) y
   `src/m1_demanda/redes.py` (`curva_de_aprendizaje`: qué pérdida exacta se guarda en `perdida_train` y `perdida_val`), el
   bloque de la figura `m3-red-curvas` en `blog/secciones/07-m3-recomendacion.md` (formato `::: figura`) y
   `blog/hooks/reporte.py` (cómo numera las figuras).
4. Mira los datos reales antes de proponer nada: `results/data/m1/{summary,mejor_red,hpo_ensayos}.json`,
   `arquitectura/red_{gru,mlp}.json`, `curvas/red_{gru,mlp}_seed0.json`, `semillas/red_gru_seed0.json`, las columnas de
   `pred_test_*.parquet` y de `evaluacion/metricas_*.parquet`, y las columnas de `data/processed/m1/calendario.parquet`.
5. Si algo de este prompt contradice el Spec, lo que decidí en AN-4/AN-5 o el código, **detente y pregúntame**.

## 1. Reglas que no se negocian
- **No toques** nada de AN-4/AN-5 ni de AN-8: `src/m1_demanda/**`, `configs/m1/**`, `data/processed/m1/*`,
  `results/data/m1/**`, `models/m1/*`, `app/**`, `notebooks/**`, `run.py`, `src/comun/`. Tampoco los archivos de Camila
  (`src/viz/figs_m1_{datos,operacion}.py` y sus pruebas) ni `src/viz/figs_m1_valor.py` (AN-7): se importan, no se modifican.
  Única excepción: los archivos **nuevos** de F12 (`src/m1_demanda/sensibilidad_red.py`, su prueba y
  `results/data/m1/sensibilidad_red.json`); ningún archivo existente cambia.
- AN-6 **no entrena y no recalcula ninguna métrica**; `figs_m1_redes.py` no recarga `.pt` ni importa torch (solo F12a carga
  el `.pt` de la semilla 0, en su propio módulo). Solo lee `results/` y dibuja. Las
  únicas cuentas permitidas son de presentación (media y mínimo–máximo de las 30 semillas, pegar bloques en F1b).
- Usa `arquitectura/` y `curvas/` del nivel superior de `results/data/m1/` (AN-5). **Nunca** `results/data/m1/redes/` (es de
  AN-3, otra red).
- No inventes cifras, nombres de municipios ni textos: todo sale de los archivos. Si falta algo: `TODO(dato-faltante)` y me lo
  dices.
- **No corras `python run.py figures` para generar**: reescribe las figuras de M2, M3 y de `results/figures/m1/` (aviso de
  JJ-10 en la MEMORIA). Genera solo las tuyas con
  `python -c "from src.viz import figs_m1_redes as f; print(f.generar())"`. Antes de cada commit, `git status`: si cambió algo
  que no es tuyo, `git checkout -- <eso>` y dímelo.
- Prueba primero, luego código. Commits frecuentes en `dev/andres-an6`.

## 2. Decisiones [DECIDIDO, Andrés, 1-dic] (impleméntalas tal cual)
Archivo: `src/viz/figs_m1_redes.py`, una función `fig_<nombre>(carpeta, destino) -> Path` por figura y
`generar(carpeta_resultados=None, carpeta_figuras=None) -> list[Path]` (sin argumentos: `results/data/m1/` y
`blog/docs/figures/m1/`). PNG en `blog/docs/figures/m1/m1_redes_<nombre>.png`. Estilo con `aplicar_estilo`/`guardar_figura` y
`paleta`; nombres y colores de ruta con `figs_m1_datos.NOMBRES` y `color_ruta`. Títulos y ejes en español, coma decimal. Cada
figura lleva un pie corto con «Fuente: …» y las advertencias que se indican.

- **F1 Pronóstico vs. real** (`m1_redes_pronostico_vs_real.png`). Modelo = `mejor_red.json["modelo"]` (hoy `red_gru`), no
  escrito en el código. Origen = el último origen de prueba de `evaluacion/particion.json` (2023-12-01), leído, no a mano. Un
  panel por ruta (6, en el orden de `ruta_id`): 60 días de demanda real antes del origen (de `data/processed/m1/demanda_diaria.parquet`,
  sin los días `sin_registro`), y en los 30 días pronosticados: lo real (`y` del parquet), el `punto`, la banda entre `q0.5` y
  `q0.9`, `q0.95` como línea fina y el `punto` de la regresión con calendario como línea punteada. Sombrea los días con
  `fin_de_anio` de `calendario.parquet`. Pie: semilla 0 fijada antes de ver resultados; su MASE de prueba frente a la media de
  30 semillas y a la regresión (de `semillas/<modelo>_seed0.json` y `summary.json`); P90 y P95 altos y anchos.
- **F1b (opcional; hazla solo después de F1–F6 y dime el tiempo)** `m1_redes_prueba_completa.png`: para las 6 rutas, pega los
  días h = 1…7 de cada uno de los 40 orígenes semanales (comprueba primero que los orígenes son semanales y que los bloques no se
  traslapan ni dejan huecos; si no, detente y dímelo), con real, punto y banda q0.5–q0.9 de la mejor red.
- **F2 Error por horizonte** (`m1_redes_error_horizonte.png`). MASE de prueba por día h = 1…30 de los 4 modelos. Redes: media
  de las 30 semillas de `semillas/<red>_seed<k>.json` → `metricas.por_dia.TODAS.mase` y banda mínimo–máximo. Referencias:
  `evaluacion/metricas_<ref>.parquet` con `agrupacion == "h"`, `ruta_id == "TODAS"`, `metrica == "mase"` (ordena `h` como
  número: viene como texto). Líneas verticales en los cortes de tramo 7 y 14. **Antes** de dibujar, una prueba confirma con los
  archivos reales que las cifras por día de cada referencia son coherentes con `summary.json` y con
  `evaluacion/metricas_resumen.json` (por ejemplo, los valores de `por_tramo` o el total recalculados desde las filas de `pred_test`
  con la función de `evaluacion.py`, sin modificarla). Si no cuadran, **detente y dime la diferencia**.
- **F3 Arquitectura** (`m1_redes_arquitectura_{gru,mlp}.png`, una por red): desde `arquitectura/<red>.json`: entradas con sus
  formas (`formas.entrada`), cada capa en orden con su tipo, forma de salida y parámetros, las salidas (`formas.salida`), las
  activaciones (`activaciones`) y el total de parámetros en el título. Comprueba que la suma de `parametros` de las capas es
  `n_parametros`; si no, dímelo (no ajustes la figura para que cuadre).
- **F4 Curvas** (`m1_redes_curvas_{gru,mlp}.png`, una por red): panel 1, semilla 0: pérdida de train y de validación por época,
  línea discontinua en `mejor_epoca` y punteada en `epoca_parada`, con la paciencia en la leyenda. Panel 2: las 30 curvas de
  validación en líneas finas con un punto en la `mejor_epoca` de cada una, y el rango de `mejor_epoca` en el título del panel.
  Eje y con el nombre exacto de la pérdida según `redes.curva_de_aprendizaje`. Pie (T1 de AN-5): la curva es de la corrida con
  datos hasta `fin` (2022-09-30, del JSON) y 9 orígenes de validación; el modelo final se reentrena desde cero hasta
  `fin_entrenamiento` con `mejor_epoca` épocas y sin validación.
- **F5 Búsqueda** (`m1_redes_busqueda.png`): un panel por familia (`mlp`, `secuencial`) desde `hpo_ensayos.json`: MASE de
  validación de cada ensayo en el orden de Optuna (en `secuencial`, color distinto para `gru` y `lstm` según
  `params["modelo.tipo"]`), escalón «mejor hasta este ensayo», los 3 de `top3_reevaluacion` con media ± desviación de sus 5
  semillas y la `ganadora` con una estrella; título del panel con `n_configuraciones` y `tiempo_total_s` de `presupuesto`.
  Ensayos no completados (si los hubiera) se marcan aparte, no se borran. Pie: «La MASE de validación es optimista (la época y
  la configuración se eligen con esos días): ordena configuraciones, no se compara con la prueba.»
- **F6 Cajas de 30 semillas** (`m1_redes_cajas_semillas.png`): dos paneles, MASE y pinball del P90 de prueba
  (`metricas.TODAS.mase` y `metricas.TODAS["pinball_q0.9"]` de cada `semillas/<red>_seed<k>.json`). Cajas de GRU y MLP con los
  30 puntos encima; regresión e ingenuo como líneas horizontales rotuladas (deterministas) con su valor de `summary.json`.
  Comprueba que la media de tus 30 valores es la de `summary.json` (tolerancia 1e-9). Título del panel 2 que diga, con cifras
  leídas, que en el P90 las redes quedan por encima (peor) que la regresión.
- **F7 (opcional; después de F1b)** `m1_redes_mase_por_ruta.png`: cajas de MASE por ruta para las dos redes con la regresión
  como marca.
- **F11 Predichos frente a observados** (como en el notebook de regresión lineal de clase; `m1_redes_predichos_vs_observados.png`):
  dispersión de `punto` (eje x) frente a `y` (eje y) de los 40 orígenes de prueba, un panel para la mejor red y otro para la
  regresión con calendario, color por ruta (`color_ruta`), recta y = x y en cada panel la correlación de Pearson y el MAE
  calculados de esas mismas filas. Solo prueba: no hay predicciones de train guardadas y **no se recalculan** (no se carga
  torch). Pie: semilla 0; cada punto es un día y un origen (los días se repiten entre orígenes que se traslapan).
- **F12 Sensibilidad de la red al calendario** (como el «análisis de sensibilidad» de clase: cambiar una entrada y dejar las
  demás fijas). Es la única pieza que ejecuta la red, así que va en **dos pasos separados** (los modelos no dibujan):
  (a) módulo nuevo `src/m1_demanda/sensibilidad_red.py` (archivo nuevo; no modifica los existentes) con un comando
  `python -m src.m1_demanda.sensibilidad_red` que carga `models/m1/<mejor_red>_seed0.pt` con `experimento.cargar_modelo`,
  pronostica desde el último origen de prueba con la serie truncada en ese origen (igual que el arnés) y repite el pronóstico
  apagando, de una en una, las entradas de calendario que la red realmente recibe (lee en `ventanas.py` cuáles son; como mínimo
  `fin_de_anio` y `festivo` si existen como entradas; no inventes columnas); escribe
  `results/data/m1/sensibilidad_red.json` (archivo nuevo) con, por ruta y día, el `punto` y el `q0.9` base y los de cada
  escenario, más la evidencia (SHA-256 del `.pt` y del calendario); (b) `fig_sensibilidad_calendario` en `figs_m1_redes.py`
  (`m1_redes_sensibilidad_calendario.png`) que solo lee ese JSON: un panel por ruta con el pronóstico base y el de cada
  escenario, y la diferencia total en pasajeros en la leyenda. **Prueba de guarda, antes del código:** el escenario base debe
  reproducir el `pred_test` de la semilla 0 (tolerancia relativa 1e-5); si no, **detente y dime la diferencia**. Pie: «muestra lo
  que la red aprendió del calendario; no es un efecto causal». Hazla después de F1–F6 y F11; si a las 2 h de empezar AN-6 no está
  lista, déjala fuera y dímelo.
- **F13 Los peores pronósticos** (como los «ejemplos mal clasificados» de clase; `m1_redes_peores_pronosticos.png`): de
  `pred_test` de la mejor red, los 3 pares (origen, ruta) con mayor MAE de sus 30 días, un panel cada uno con real, punto y
  banda q0.5–q0.9, y el MAE en el título. Sin cálculos nuevos más allá de ese MAE de presentación.
- **F8 Pruebas** en `tests/test_figs_m1_redes.py`, **antes del código**: con archivos falsos pequeños en `tmp_path` (misma
  estructura que los reales): cada función genera su PNG (también F11, F12 con un JSON falso y F13); los números del título y del pie son los de los archivos (cambia un
  número en el falso y comprueba que cambia el texto); la mejor red sale de `mejor_red.json`; el origen sale de
  `particion.json`; nunca se lee `redes/`; si falta un archivo, `FileNotFoundError` con el comando que lo genera; el módulo no
  importa torch. Con los archivos reales: `generar()` devuelve todas las rutas esperadas y las comprobaciones de F2, F3 y F6.
  Después corre también `tests/test_no_network.py` (la redirección `figuras_a_temporal` debe capturar tus figuras: comprueba que
  `run.py figures` dentro de esa prueba no escribe en `blog/docs/figures/`) y `tests/test_figs_m1_*.py` de Camila. Al final la
  suite completa de pytest; si falla algo que no es tuyo, dime cuál y no lo arregles.
- **F9 Revisión visual.** Abre cada PNG (léela como imagen) y revisa: textos que no se cortan, leyendas que no tapan datos,
  coma decimal, nombres de ruta legibles, el sombreado de temporada alta donde debe. Dime qué ajustaste.
- **F10 Pies para el blog** en `docs/aportes/figuras_m1_redes.md`: por cada figura, un bloque listo para pegar en
  `blog/secciones/04-m1-redes.md` con el formato del blog 07 (`::: figura m1-redes-<nombre>`, `Título:`, `Fuente:`, la imagen con
  texto alternativo que describa lo que se ve con 1–2 cifras reales) y una frase de lectura para el texto. **No edites** la
  sección 04 (es AN-9).

## 3. Revisión (protocolo, pasos 5–8)
1. `revisor-spec` (Anexo: figuras mínimas de M1 que son mías y figuras comunes por cada red final; F1–F10; nada más ni menos) →
   corrige y repite si falla.
2. `revisor-calidad` → ídem.
3. `auditor-entregables` (el verificador de AN-6 en la spec): recorre el Anexo y confirma, figura por figura, que existen las
   seis exigencias mías para **cada** red final y dónde están; que cada cifra de títulos y pies coincide con `results/`.
4. Todo error de un subagente que se detecte (cifra, archivo equivocado, como usar `redes/` de AN-3) → candidato en
   `alucinaciones/registro.md` con su evidencia en `alucinaciones/evidencias/AN-6/`.

## 4. Cierre
- `andres.md`: nueva §3.7 «Figuras de las redes (AN-6)» con F1–F10 como [DECIDIDO, Andrés, 1-dic] y la lista de PNG; AN-6 ✅
  en §4 y en `PLAN.md`.
- `documentador` actualiza `docs/MEMORIA.md` (estado, aviso: «`figs_m1_redes.generar()` solo; `run.py figures` reescribe las
  de otros», bitácora).
- Prepárame el texto del PR hacia `main` con la plantilla del repo: lista de figuras, que no cambia ningún resultado, y el aviso para AN-9 de dónde están los pies. No hagas push ni abras el PR hasta que yo lo diga.

---

## Aclaraciones de Andrés antes de implementar (2026-12-01, respuestas a preguntas del orquestador)

- **G1 (F4, pie):** la pérdida de validación de la curva usa orígenes DIARIOS (2022-09-30 … 2022-12-01; 378 ejemplos = `n_val` del JSON),
  no los 9 orígenes; el pie lo dice así y añade que train (con dropout, media durante la época) y validación no son directamente
  comparables. Los 9 orígenes son de la MASE de la búsqueda (F5).
- **G2 (F12):** las entradas de calendario se apagan solo en los 30 días futuros (fecha > origen); el pasado queda igual.
- **G3 (núcleo):** se omite aquí; la actualización del núcleo va en otro PR, antes de AN-10.
