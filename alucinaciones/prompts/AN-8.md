# AN-8 — prompt literal de Andrés a la sesión orquestadora (Opus 5.5), 2026-11-30

Mensaje que lo acompaña: «Listo, ahora vamos con la AN-8»

---

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos con **AN-8** (exportación de M1 a la app + demo + notebook 02) de
`docs/spec/partes/andres.md`. Soy principiante: explícame en español, con palabras simples, cada decisión antes de
implementarla y al cerrar cada paso. **La prioridad es la calidad**: no recortes pruebas ni revisiones. Camila (CA-8) y
Daniel (DA-6, DA-11) dependen de esta tarea y la entrega es hoy, así que avísame si algo bloquea.

## 0. Preparación
1. Crea la rama `dev/andres-an8` desde `dev/andres` (ahí están AN-4 y AN-5; el PR #24 sigue en revisión de Daniel: no
   le agregues commits a `dev/andres`). Nada de `push` hasta que yo lo diga.
2. **Antes de enviar cualquier prompt a un subagente**, guarda este prompt literal en `alucinaciones/prompts/AN-8.md`
   (protocolo, paso 3) y luego cada prompt que mandes, igual que en AN-4/AN-5.
3. Lee completos: `docs/spec/SPEC.md` (incluido el Anexo: «Todo debe correr en vivo», «Aplicación web», Sustentación),
   `docs/spec/partes/andres.md` (§3.4b y §4), `docs/MEMORIA.md`, núcleo §5.4 y §5.10, `app/lib/contratos.ts`
   (`validarPronosticos`, `validarCoherenciaM1`), `app/tests/servido.test.ts`, `app/tests/ayuda.ts`,
   `src/m1_demanda/exportar.py` y `tests/test_export_m1.py` (de Camila), `tests/test_no_network.py` y
   `tests/test_juguetes_app.py` (de Daniel), `src/m1_demanda/experimento.py` (`cargar_modelo`, `main`, modo en vivo),
   `configs/m1/{demo,experimento}.yaml`, `results/data/m1/{mejor_red,summary}.json`, `results/data/m1/semillas/red_gru_seed0.json`,
   `src/comun/notebooks.py`, `src/m1_demanda/notebooks_m1.py`, `notebooks/0{1,3}_m1_*.py`, `tests/test_notebooks_m1.py`,
   `configs/notebooks/00_sustentacion.yaml`, y como patrón `src/m3_recomendacion/exportar.py` + `tests/test_export_m3.py`
   (solo la estructura; **no importes nada de M3**).
4. Si algo de este prompt contradice el Spec, lo que decidí en AN-4/AN-5 o el código, **detente y pregúntame**.

## 1. Reglas que no se negocian
- **No toques** `src/m1_demanda/{hpo,redes,ventanas,perdidas,evaluacion,experimento}.py`, `configs/m1/{evaluacion,base,hpo,
  experimento,red_mlp,red_secuencial}.yaml`, `data/processed/m1/*`, `results/data/m1/**` (lo de AN-4/AN-5), `models/m1/*`,
  `run.py`, `src/comun/`. AN-8 **no entrena ni reevalúa nada** de la corrida oficial.
- Archivos de otros: en `src/m1_demanda/exportar.py` y `tests/test_export_m1.py` (Camila) y `tests/test_no_network.py`
  (Daniel) solo el cambio mínimo de X8/X9, y me dejas escrito el aviso para ellos. `configs/notebooks/00_sustentacion.yaml`,
  `app/**` y `notebooks/00_*`: **no se tocan** (son de Daniel).
- No inventes nombres de municipios, cifras ni textos: todo sale de los archivos. Si falta algo: `TODO(dato-faltante)` y me lo
  dices.
- Prueba primero, luego código. Commits frecuentes en `dev/andres-an8`.

## 2. Decisiones [DECIDIDO, Andrés, 1-dic] (impleméntalas tal cual)
- **X1 Fuente.** `pronosticos.json` se arma leyendo `results/data/m1/pred_test_<modelo>.parquet` (= semilla 0, T4 de AN-5),
  filas con `origen == fecha_origen`. No reentrena y no necesita torch. Una prueba recarga `models/m1/<modelo>_seed0.pt` con
  `experimento.cargar_modelo` (serie truncada en `fecha_origen`, calendario que cubra el horizonte, como el arnés) y comprueba
  que `punto` y los cuantiles coinciden con el parquet (tolerancia relativa 1e-5; si no coinciden, **detente y dime la
  diferencia**: no ajustes la tolerancia para que pase).
- **X2 Modelo** = `mejor_red.json["modelo"]` (hoy `red_gru`), sin escribirlo en el código. Campo `modelo` = «<modelo> (semilla 0)».
- **X3 `fecha_origen`** = último origen de prueba de la partición oficial (2023-12-01, igual que CA-6), leído de la
  partición o la config, no a mano; prueba que lo verifica. `horizonte` = 30 del arnés.
- **X4 `historia`** = 90 días ≤ `fecha_origen` de `data/processed/m1/demanda_diaria.parquet`, sin los días `sin_registro`;
  pasajeros enteros; el último día debe ser `fecha_origen` (si fuera `sin_registro`, error con mensaje).
- **X5 Lugares** `{codigo, nombre}` y `ruta_regreso_id` desde los datos (`data/processed/m1/rutas.yaml` o `divipola.csv`;
  usa el mismo que ya use el código de M1).
- **X6** `cuantiles` = los del parquet, en orden; `punto` = `punto`; `q` = `q<c>` en el orden de `cuantiles`. Valores
  negativos, NaN o `q` decreciente → `ValueError` con mensaje (no se corrige en silencio). Floats tal cual del parquet (sin
  redondear), para que el archivo sea idéntico en cualquier máquina. Orden de rutas: el de `ruta_id`.
- **X7** `version` = la de `exportar.VERSION_ESQUEMA`; `juguete: false`; `aviso` en español sencillo, **armado con cifras
  leídas** de `semillas/<modelo>_seed0.json` y `summary.json` (formato con coma decimal): red y semilla; entrenada con datos
  hasta `fin_entrenamiento`; los 30 días son de diciembre de 2023 y ya ocurrieron (los datos terminan el 31-dic-2023); MASE
  de prueba de la semilla 0 frente a la media de 30 semillas y a la regresión; cobertura de P90 y P95 de la semilla 0 (P90 y
  P95 altos y anchos: planear con ellos tiende a sobrar flota); Bogotá→Sogamoso subestimada. Que quepa en ~4 líneas de la app.
  Una prueba comprueba que cada número del aviso es el de los archivos.
- **X8 Código.** Módulo nuevo `src/m1_demanda/exportar_pronosticos.py` con `construir(cfg) -> dict` y
  `exportar(cfg, carpeta) -> Path`. En `exportar.py` de Camila, lo mínimo: `exportar_pronosticos(cfg, carpeta)` llama a tu
  módulo y `main` escribe **primero** `pronosticos.json` y **después** `operacion.json` (su guarda de juguete queda intacta;
  `--forzar` sigue funcionando). La config que necesites (rutas de `mejor_red.json`, `pred_test`, `demanda_diaria`, número de
  días de historia) va en un bloque nuevo `pronosticos:` de `configs/m1/operacion.yaml` **solo si** Camila lo acepta; si no
  quieres tocar su YAML, usa constantes de módulo con nombre claro (como `APP_DIR` en M3) y dímelo para elegir. En
  `tests/test_export_m1.py` solo cambia `test_exportar_no_llama_exportar_pronosticos` a su versión nueva (sí la llama, y en ese
  orden). Escríbeme el mensaje para Camila.
- **X9** En `tests/test_no_network.py`, `exportes_a_temporal` redirige también `APP_DIR` de `src.m1_demanda.exportar` (y
  devuelve `"m1"`), como el comentario del archivo pide. Escríbeme el mensaje para Daniel.
- **X10 Pruebas** en `tests/test_exportar_pronosticos_m1.py` (nuevas, antes del código): las reglas de `validarPronosticos` y
  de `validarCoherenciaM1` reproducidas en Python contra el `operacion.json` real de Camila; X1–X7 una a una; el archivo
  versionado = una exportación nueva (byte a byte); `main(None)` sin red y escribiendo en carpeta temporal; un `pred_test`
  manipulado (q cruzados, negativo, falta un h) da error. Luego regenera con `python run.py export`, revisa con `git diff` que
  cambiaron solo `app/public/model/m1/{pronosticos,operacion}.json` (si cambian los de M3, **restáuralos** con
  `git checkout -- app/public/model/m3 results/data/m3/embeddings_2d.json`: aviso de la MEMORIA del 30-nov) y corre
  `npm --prefix app test` y `npm --prefix app run build` (el validador real de la app). Después, la suite completa de pytest.
- **X11 Demo con la mejor configuración por defecto y todo modificable.** Hoy `configs/m1/demo.yaml` hereda `base.yaml`
  (la red por defecto de AN-3) y la achica: eso cambia.
  - *X11a* `configs/m1/demo.yaml` → `hereda: red_mlp.yaml` (la MLP ganadora de AN-4) + el bloque `experimento` en vivo
    (`redes: null`, referencias, carpetas `*_demo`) + `semillas.n: 1`. **Ningún hiperparámetro se redefine**: todo lo que el
    profe no cambie con `--set` es el de la ganadora. Razón (medida en AN-5, semilla 0): MLP ≈ 78 s; GRU ≈ 252 s (curva 134 +
    final 117), no cabe en 2 min. En prueba empatan (MASE 1,056 y 1,057).
  - *X11b* `configs/m1/demo_gru.yaml` → `hereda: red_secuencial.yaml` + el mismo bloque en vivo + `semillas.n: 1` + el único
    cambio por tiempo: `entrenamiento.max_epocas` (y, si hace falta, `paciencia`) con el valor más alto que quepa en < 100 s
    en mi máquina (mídelo; proponme el número). Comentario en el YAML: «más corta que la oficial; no reproduce su resultado».
    Ojo: fijar `entrenamiento.epocas` NO ahorra tiempo (la curva corre igual en `correr_semilla`) y saltar la curva exigiría
    tocar `experimento.py` (cambia la huella de AN-5): no se hace.
  - *X11c* Fijos en la demo (no son hiperparámetros de la red): fechas de la partición, `cuantiles`, `horizonte`, `hilos`,
    `device`. Si el profe pide «cambiar el cuantil», es `operacion.cuantil` en `run.py m1-operacion` (Camila).
  - *X11d* **Prueba de la garantía** (`tests/test_demo_m1.py`, antes del código): (1) la config resuelta de `demo.yaml` es igual a
    la de `red_mlp.yaml` en `modelo`, `perdida`, `regularizacion` y `entrenamiento` (y la de `demo_gru.yaml` igual a
    `red_secuencial.yaml` salvo las claves declaradas en X11b); (2) parametrizada sobre **cada** hiperparámetro
    (`modelo.{tipo, ventana, capas, unidades, dim_embedding, unidades_decodificador}`, `perdida.familia`,
    `regularizacion.{dropout, weight_decay}`, `entrenamiento.{optimizador, lr, tam_lote, epocas, max_epocas, paciencia,
    recorte_gradiente}`, `semillas.{base_seed, n}`): un `--set` con un valor distinto llega a la red construida (en la config
    que guarda la red, `n_parametros`, el optimizador o la pérdida, según la clave), con red diminuta y datos sintéticos; (3) una
    clave mal escrita o un valor inválido (p. ej. `modelo.tipo=xyz`) da error claro antes de entrenar. Si alguna clave no llega
    a la red, **detente y dímelo**.
  - *X11e* Mide tres veces en CPU `python run.py m1 --config configs/m1/demo.yaml` (sin `--set`), `demo_gru.yaml` y el cambio
    de ejemplo del notebook; reporta los tiempos. Meta < 100 s (el notebook corta a los 115 s). Comprueba que `demo.yaml` sin
    `--set` reproduce la MASE oficial de `red_mlp` semilla 0 (1,0799) en mi máquina; si no, dime la diferencia. La demo escribe
    solo en carpetas `*_demo` (`.gitignore`) y `git status` queda limpio. Escríbeme la línea para Daniel en
    `configs/notebooks/00_sustentacion.yaml` (`salida_temporal: experimento.carpeta`), verificando antes que esa clave es la
    carpeta de salida en vivo, y una tabla «cambio del profe → comando exacto» para la sustentación (incluye cómo correr la GRU).
- **X12 Notebook** `notebooks/02_m1_redes.py` (formato percent de jupytext, como 01 y 03) y su `.ipynb` ejecutado (< 1 MB),
  con la estructura del núcleo §5.10: celda 1 `CONFIG = "configs/m1/demo.yaml"` y `SET = {}` con un ejemplo comentado
  (p. ej. `{"modelo.unidades": 64}`; proponme el más claro para la sustentación) y una línea que diga que `CONFIG =
  "configs/m1/demo_gru.yaml"` corre la GRU; celda 2 resuelve e imprime solo los bloques `modelo`,
  `entrenamiento`, `perdida` y `experimento`; markdown «Predicción antes de ejecutar» (qué cambio, qué espero y por qué,
  contra qué comparo); la demo en carpeta temporal y su MASE; la tabla oficial de `summary.json` (GRU, MLP, regresión,
  ingenuo: MASE media ± desviación, cobertura P90) rotulada como «corrida oficial, 30 semillas», aclarando que la demo es UNA semilla
  (la MLP por defecto debe dar la MASE de su semilla 0 oficial, 1,0799) y que una semilla sola no basta para decir que un
  cambio mejora o empeora (desviación entre semillas ≈ 0,048); el pronóstico exportado de una ruta (30 días: fecha, punto, P90 y lo real
  `y` del parquet). Cero lógica: las ayudas van en `src/m1_demanda/notebooks_redes.py` (nuevo, tuyo; puede importar de
  `notebooks_m1.py` sin modificarlo) con sus pruebas en `tests/test_notebooks_redes_m1.py`. Debe pasar también
  `tests/test_notebooks_m1.py`. Genera y ejecuta **solo** el 02 (no regeneres los notebooks de otros).

## 3. Revisión (protocolo, pasos 5–8)
1. `revisor-spec` (contrato §5.4, X1–X12, nada más ni menos) → corrige y repite si falla.
2. `revisor-calidad` → ídem.
3. `auditor-reproducibilidad` (el verificador de AN-8 en la spec): clon limpio de la rama en una carpeta temporal, entorno
   del `requirements.txt`, `python run.py export` reproduce los JSON byte a byte, demo < 2 min sin internet, notebook 02 corre.
4. Todo error de un subagente que se detecte (dato, cifra, código) → candidato en `alucinaciones/registro.md` con su
   evidencia en `alucinaciones/evidencias/AN-8/`.

## 4. Cierre
- `andres.md`: nueva §3.6 «Exportación, demo y notebook (AN-8)» con X1–X12 como [DECIDIDO, Andrés, 1-dic], tiempos de la
  demo y lo que se avisó a Camila y Daniel; AN-8 ✅ en §4 y en `PLAN.md`; `[PENDIENTE, AN-5/AN-8] perdida.cuantil` de §3.3:
  dime qué quedó y lo decidimos.
- `documentador` actualiza `docs/MEMORIA.md` (estado, aviso a Camila/Daniel, bitácora).
- Prepárame el texto del PR hacia `main` con la plantilla del repo, incluyendo: (1) que debe fusionarse **después** de #24;
  (2) **riesgo**: si se fusiona antes de DA-6, la app pública calcula la flota con la fórmula de juguete de
  `app/lib/dimensionar.ts` sobre los parámetros reales de Camila → pedir a Daniel que lo fusione junto con DA-6; (3) los
  avisos a Camila (X8) y Daniel (X9, X11). No hagas push ni abras el PR hasta que yo lo diga.

---

## Respuestas de Andrés antes de empezar (2026-11-30)
| Pregunta | Respuesta |
|---|---|
| F1 (X8): ¿cambiar las tres pruebas de `test_export_m1.py` que rompe el nuevo orden? | Sí, las tres |
| F2 (X11e): `salida_temporal` no funciona con E1 (la carpeta temporal no termina en `_demo`) | No poner salida_temporal |
| F3 (X8): ¿dónde van los ajustes del exportador? | Constantes de módulo |
| F4 (X7): la semilla 0 (MASE 1,116) no le gana a la regresión y en Bogotá→Sogamoso su P90 cubre 0,72 | Decir ambas cosas |

Plan aprobado el mismo día (pasos, hallazgos y verificación).

Durante la tarea: `max_epocas` de la demo GRU = 19; ejemplo del notebook `{"modelo.unidades": 64}`; y, tras el revisor-spec: «Sí, agrega regularizacion a los bloques impresos» (X12 pedía cuatro bloques; ahora son cinco).
