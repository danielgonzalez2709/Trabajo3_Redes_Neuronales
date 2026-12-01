# AN-8a — prompt literal del orquestador (Opus 5.5) al `implementador`, 2026-11-30 (bloque A: exportación)

Tarea: **AN-8, bloque A (X1–X10)** de M1, en la rama `dev/andres-an8`. Lee primero, completos: `alucinaciones/prompts/AN-8.md` (§1, §2 X1–X10 y las respuestas F1–F4 del final, que mandan), `docs/spec/SPEC.md` §5.3 y §5.4,
`app/lib/contratos.ts` (`validarPronosticos`, `validarCoherenciaM1`), `app/tests/servido.test.ts`, `src/m1_demanda/exportar.py`, `tests/test_export_m1.py`, `tests/test_no_network.py`, `tests/test_juguetes_app.py`,
`src/m1_demanda/evaluacion.py` (`construir_particion`), `configs/m1/{experimento,operacion}.yaml`, `results/data/m1/{mejor_red,summary}.json`, `results/data/m1/semillas/red_gru_seed0.json`, `data/processed/m1/rutas.yaml`.
Otro implementador trabaja a la vez en el bloque B (demos y notebook): **no toques** `configs/m1/demo*.yaml`, `notebooks/`, `src/m1_demanda/notebooks_redes.py`, `tests/test_demo_m1.py`, `tests/test_notebooks_redes_m1.py`,
`tests/test_experimento_m1.py`, `tests/test_redes_m1.py`. Lista prohibida de AN-8.md §1 (incluye `experimento.py`, `results/data/m1/**`, `models/m1/*`, `src/comun/`, `app/**`, `run.py`): ni tocarla.
**No hagas commits, checkout, stash ni reset.** No corras `python run.py export` ni escribas en `app/public/` (lo hace el orquestador): usa carpetas temporales. Temporales con `mktemp -d`. Python: `.venv/bin/python`.

Qué haces, **pruebas primero** (que fallen) y luego el código:
1. `tests/test_exportar_pronosticos_m1.py` y `src/m1_demanda/exportar_pronosticos.py` con `construir(cfg) -> dict` y `exportar(cfg, carpeta) -> Path` (escribe `pronosticos.json`). `cfg` es la de `configs/m1/operacion.yaml` (de ahí
   salen `datos.diaria` y `datos.rutas`). Constantes de módulo (F3): la ruta de `configs/m1/experimento.yaml` y `DIAS_HISTORIA = 90`; carpeta de resultados = `experimento.carpeta` de ese YAML y partición =
   `evaluacion.construir_particion` de ese YAML. **No importes torch ni `experimento`, `redes`, `hpo`, ni nada de M3.** Rutas relativas a la raíz del repo, no al cwd. Reutiliza `referencia.nombre_cuantil`,
   `exportar.VERSION_ESQUEMA` (evita el import circular: `exportar` importa tu módulo dentro de la función o tu módulo importa dentro de la función; elige y explícalo), `results.load_json`.
   `origen`/`destino`: código `origen_divipola` y nombre `origen_municipio` de `rutas.yaml`, tal cual. `modelo` = «<modelo> (semilla 0)».
   Errores claros (`ValueError`): faltan filas, un `h` repetido o ausente, NaN, negativos, `q` decreciente, `fecha` ≠ origen + h, día de origen `sin_registro`, columnas de cuantil distintas de las de la partición, rutas del parquet ≠ `rutas.yaml`.
   Escribe con `write_bytes` (UTF-8, `\n`, JSON con `ensure_ascii=False`): mismos bytes en Windows y Linux. Enteros y floats nativos de Python, sin redondear.
2. `aviso` (X7 + F4): ≤ ~550 caracteres, español sencillo, coma decimal, armado SOLO con números leídos de `semillas/<modelo>_seed0.json`, `summary.json` y la partición. Debe decir: red y semilla; entrenada con datos hasta
   `fin_entrenamiento`; los 30 días son de diciembre de 2023 y ya ocurrieron (el fin de los datos se lee); MASE de prueba de la semilla 0, media de 30 semillas y de la regresión; que esta semilla queda por encima de la regresión **solo si lo
   está** (rama probada en los dos sentidos); cobertura de P90 y P95 de la semilla 0 y que, en conjunto, planear con ellos tiende a sobrar flota; en la ruta Bogotá→Sogamoso (id `11001-15759`, nombres leídos de `rutas.yaml`) la red subestima y
   su P90 cubre lo que diga el JSON (puede faltar flota). Las frases que dependen de un signo (subestima, sobra, puede faltar) se derivan de las cifras (p. ej. del sesgo de `pred_test`), no se escriben fijas: si la cifra dice lo contrario, la frase cambia o no sale.
   «Fuente de cada número» comprobada por prueba: se extraen los números del aviso y cada uno es el de su archivo con el redondeo declarado. Ninguna palabra como «significativo».
3. `src/m1_demanda/exportar.py` (Camila): cambio mínimo (X8, F1). `exportar_pronosticos(cfg, carpeta)` llama a tu módulo; `main`: carga cfg → `exportar_pronosticos` → guarda de juguete **intacta** → `exportar`. `exportar` y `construir` no cambian.
   Actualiza el docstring del módulo (el párrafo «Punto para Andrés (AN-8)»). En `tests/test_export_m1.py` cambian solo las tres pruebas de F1, con lo mínimo y sin perder lo que comprobaban; `--forzar` sigue probado.
4. `tests/test_no_network.py` (Daniel, X9): `exportes_a_temporal` redirige también `APP_DIR` de `src.m1_demanda.exportar` a `tmp_path/…/m1` y devuelve la clave `"m1"`. Solo eso.
5. Pruebas (X10): reglas de `validarPronosticos` y `validarCoherenciaM1` reproducidas en Python, contra `operacion.json` construido en temporal por el exportador de Camila; X1–X7 una a una; paridad con el `.pt` (X1):
   `experimento.cargar_modelo` con la serie truncada en `fecha_origen` y el calendario que cubra el horizonte, `rtol=1e-5` frente al parquet —si no coincide, **no subas la tolerancia**: detente y reporta la diferencia—;
   `importar exportar_pronosticos no carga torch` (en un subproceso); `main(None)` sin red a carpeta temporal; `pred_test` manipulado (q cruzados, negativo, NaN, falta un h, otra fecha) → ValueError; dos exportaciones iguales byte a byte;
   modelo no fijo (con un `mejor_red.json` que diga otra red de las que hay, sale esa red); `el archivo versionado = exportación nueva` (byte a byte; omitir con motivo solo mientras el servido sea de juguete, igual que la prueba de Camila).
   Planta tú mismo al menos estos errores y comprueba que alguna prueba falla: otra semilla, otro origen, cuantiles en otro orden, `historia` corrida un día, modelo escrito fijo, una cifra del aviso a mano, redondeo de floats.
6. Corre: `pytest tests/test_exportar_pronosticos_m1.py tests/test_export_m1.py tests/test_no_network.py tests/test_juguetes_app.py -q` y pega la salida real. Si una regla de X1–X10 no se puede cumplir, detente y explícalo.
Informe final (conciso): archivos, decisiones, texto exacto del aviso generado, salida de pytest, mutaciones probadas, dudas. No inventes datos ni cifras: `TODO(dato-faltante)` si falta algo.
