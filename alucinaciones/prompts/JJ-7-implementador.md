# JJ-7 — prompt del orquestador (Opus 5.5) al implementador (Sonnet), 2026-11-28

Tarea JJ-7 del Trabajo 3 (M3, dueño Juan José; rama `dev/juanjose`): exportar el recomendador de dos torres YA ENTRENADO a la
app (núcleo §5.8) con casos de paridad. Repositorio: `C:\Repositorios\Trabajo3_Redes_Neuronales`. Idioma: español (código,
docstrings, mensajes).

## Reglas
- NO commits, NI push, NI PR. Siempre `.venv\Scripts\python` (o `.venv/Scripts/python` en Bash). Prueba primero, luego código.
- NO reentrenes nada: se carga `models/m3/red.pt` (state_dict) + `models/m3/red.json`. Sin internet.
- Solo puedes crear/editar: `tests/test_export_m3.py`, `src/m3_recomendacion/exportar.py`, `src/m3_recomendacion/README.md`
  (sección de exportación), los 4 JSON de `app/public/model/m3/` (hoy son el juguete; se reemplazan) y
  `results/data/m3/embeddings_2d.json`. NO toques `app/lib/`, `app/tests/`, `src/comun/`, `run.py`, `docs/spec/`,
  `scripts/`, `red.py`, `contenido.py` ni otras pruebas. Si crees que hace falta tocar algo de eso, DETENTE y repórtalo.
- Prohibido inventar datos, constantes o resultados. Toda cifra que reportes sale de una ejecución real.

## Contexto que ya verifiqué (no lo re-derives; úsalo)
- `run.py export` (núcleo §4.1) NO recibe `--config`: `src/comun/cli.py::_export` importa `src.m3_recomendacion.exportar` y
  llama `main(None)`; debe devolver 0.
- Contrato ejecutable: `app/lib/contratos.ts` (`validarDestinos`, `validarUsuarios`, `validarPerfilNuevo`, `validarCasosM3`,
  `validarCoherenciaM3`) y la lógica de la app: `app/lib/recomendar.ts`. Léelos ENTEROS (sección M3 desde la línea ~737) y
  el formato completo de ejemplo en `app/tests/fixtures/juguete/m3/*.json` y `scripts/generar_juguetes_app.py::generar_m3`
  (funciones `codificar_seleccion`, `torre_usuario`, `puntuar`, `_escribir`). Puntos clave:
  - Encabezado de cada archivo: `version` (usa 2, el `VERSION` del esquema), `juguete: false`, `aviso` (texto).
  - Codificación: one-hot por opción, preferencias en el orden de la lista y opciones en el orden de la lista.
  - Torre: capas `{W (salida × entrada, como nn.Linear.weight), b, activacion: "relu" | "ninguna"}`; `h = W·h + b`.
  - Puntaje = ⟨u, v_d⟩ + sesgo_d; top-K de mayor a menor; **empate: `destino_id` ascendente COMO TEXTO** (comparación de
    cadenas de JS: "10" < "9"); si `excluir_vistos`, sin los vistos. En Python: `sorted(key=lambda f: (-puntaje, destino_id_str))`.
  - `validarCasosM3` exige al menos una opción elegida (la selección vacía NO es válida: no hay caso «ninguna»), `len(top_k) == k`
    y ningún vistos en el top-K. `validarUsuarios` exige `top_k` ≥ `k_max`, ninguno del historial, `calificacion` entera 1..5,
    `nombre` no vacío, ids únicos. El top-K debe venir no creciente.
  - `app/tests/servido.test.ts` (sobre `app/public/model/`) reproduce cada caso de paridad con `recomendarPerfil` en float64 y
    exige `toBeCloseTo(…, 9)` en el vector y en los puntajes y los mismos ids en el mismo orden. Por eso **`vector_usuario` y
    los `puntaje` de `casos_paridad.json` se calculan en float64 a partir de los números EXACTOS que quedan escritos en
    `perfil_nuevo.json` y `destinos.json`** (como `generar_m3`), no del tensor float32.
  - `tests/test_juguetes_app.py` exige que los 4 JSON servidos de m3 tengan el mismo valor de `juguete` (todos `false`).
- Red (`src/m3_recomendacion/red.py`, léelo: docstring, `TorreUsuario`, `TorreDestino`, `DosTorres`, `capas_de_mlp`,
  `RedDosTorres.vector_usuario_sin_id`, `capas_torre_usuario`, `puntuar`, `_preparar_train`, `guardar`,
  `medidas_personalizacion`, `diagnostico_degeneracion`; y `contenido.py`):
  - `models/m3/red.json`: `semilla: 0`, hiperparámetros (d = 32, 1 capa oculta de 64 en usuario y 16 en destino, ids de
    usuario y destino activos), `columnas_usuario` = `pref_adventure, pref_beaches, pref_city, pref_historical, pref_nature`
    (orden alfabético: ESE es el orden de la codificación), `columnas_destino` = `tipo=Adventure..tipo=Nature`, `mapa_ids`
    (usuario: 858 ids → 1..858; destino: 655 ids → 1..655; los ausentes usan el índice 0 = «sin id», vector nulo fijo),
    `evidencia` (huella de la partición).
  - Claves del state_dict: `torre_usuario.mlp.0.{weight,bias}` (64×5), `torre_usuario.mlp.3.{weight,bias}` (32×64),
    `torre_usuario.embedding.weight` (859×32), `torre_destino.mlp.0.*` (16×5), `torre_destino.mlp.3.*` (33×16),
    `torre_destino.embedding.weight` (656×33). Se reconstruye con `TorreUsuario(5, 1, 64, 32, dropout, 858, True)`,
    `TorreDestino(5, 1, 16, 32, dropout, 655, True)`, `DosTorres(...)`, `load_state_dict`, `.eval()` (lee las formas de
    `red.json`, no las fijes a mano).
  - Los ids de embedding se SUMAN a la salida de la MLP (no se concatenan): la torre del perfil nuevo = la MLP de usuario tal
    cual (Linear 5→64, ReLU, [Dropout, inactivo en eval], Linear 64→32) = `capas_de_mlp(torre_usuario.mlp)` → 2 capas
    (`relu`, `ninguna`).
  - Para usar `vector_usuario_sin_id` / `capas_torre_usuario` / `puntuar` sin `ajustar`, puedes construir un `RedDosTorres`
    con los hiperparámetros de `red.json` y el contenido de `contenido.cargar_contenido`, y asignar los atributos que esas
    funciones usan (`red`, `catalogo`, `n_catalogo`, `mapa_usuarios`, `indice_destinos`, `_idx_u_contenido`, `_Xu`, `_Xi`),
    calculando `mapa_usuarios`/`indice_destinos` con `red.indices_de_id(inter, catalogo)` (solo train) y comprobando que
    coinciden EXACTAMENTE con `red.json["mapa_ids"]` (si no, error claro: el modelo no corresponde a la partición). Esto va en
    `exportar.py` (no edites `red.py`).
- MEDIDO por mí: si los pesos de la torre se redondean a 6 decimales, el vector difiere de `vector_usuario_sin_id` hasta
  3,0e-6 (> 1e-6 exigido). Con la representación más corta que reproduce el float32 (`float(str(np.float32(x)))`, ≤ 9 cifras
  significativas) la diferencia máxima en las 31 selecciones es 6,2e-8. Por eso: **pesos de la torre, embeddings y sesgos de
  destinos se escriben con la representación float32 más corta (NO 6 decimales)**; `json.dumps(float(np.float32(x)))` NO
  sirve (da 17 cifras). Los `puntaje` precomputados de `usuarios.json` sí pueden ir a 6 decimales (la app no los recalcula;
  el redondeo es monótono y el orden se decide con el puntaje sin redondear). Los de `casos_paridad.json` van completos
  (float64), como el juguete.
- Datos: `data/processed/m3/interacciones.parquet` (`usuario_id, destino_id, origen ∈ {resena, historial}, id_origen,
  calificacion (int 1..5, sin nulos), fecha_visita, split ∈ {train, validacion, prueba}`: 1 066 / 326 / 606),
  `usuarios.parquet` (999; `usuario_id, preferencias, pref_*`, demografía; sin nombre ni correo), `destinos.parquet` (1 000;
  `destino_id, nombre, lugar, estado, tipo, mejor_epoca, popularidad`). Solo hay 3 combinaciones de preferencias en los
  999 usuarios: {Beaches, Historical}, {Adventure, Nature}, {City, Historical} (333 cada una). 141 usuarios no tienen
  interacciones.
- Guardas de fuga existentes que tu archivo debe respetar (`tests/test_fuga_m3.py`): `exportar.py` NO puede contener ninguna
  de las cadenas de `PROHIBIDAS_PARA_MODELOS` (p. ej. `results/data/m3/eda`, `interacciones_por_destino`, `items_frios`,
  `grupo_actividad`, `concentracion.json`…; léela) ni leer salidas de evaluación (`summary.json`, `semillas/`,
  `recomendaciones_prueba`, `metricas_por_*`). Las interacciones de PRUEBA no se usan para nada de lo exportado: descártalas al
  leer (`inter[inter.split != "prueba"]`) antes de cualquier otra cosa.

## Decisiones de Juan José (D20–D25) que implementas
- D20. Se exporta `models/m3/red.pt` (semilla 0 según `red.json`; no es de las casi degeneradas 8, 10, 13, 16). Comprobación
  de identidad: con el modelo cargado, `diagnostico_degeneracion` + `medidas_personalizacion` sobre la matriz de puntajes de
  los usuarios de validación (los mismos que usa `RedDosTorres._calcular_diagnosticos`: `sorted(particion.candidatos(inter,
  catalogo, "validacion"))`, con su índice de id) deben reproducir los diagnósticos guardados de la semilla 0
  (`listas_top10_distintas` = 133, `fraccion_mismo_top1` = 0.34355828220858897, `rango_max_por_usuario` ≈ 0.3991152048,
  `personalizacion` ≈ 0.0397655057). Esta comprobación va SOLO en la prueba (copia esas cifras como constantes en el test con
  un comentario de dónde salen: `results/data/m3/semillas/red_seed0.json` → `diagnosticos`); `exportar.py` no lee `semillas/`.
- D21. `perfil_nuevo.json`: una preferencia `{"id": "tipos_destino", "etiqueta": "Tipos de destino que te interesan",
  "opciones": [...]}` con las 5 opciones EN EL ORDEN DE `columnas_usuario`: ids `adventure, beaches, city, historical, nature`
  (el valor de `Preferences` de Kaggle en minúsculas), etiquetas `Aventura`, `Playas`, `Ciudad`, `Historia`, `Naturaleza`, y
  `descripcion` = «Preferences = <valor original> en el conjunto de Kaggle» (nada inventado). Sin demografía.
  `codificacion` = `one_hot_por_opcion`, dimensión 5, descripción del orden. `torre_usuario` = las 2 capas de la MLP de
  usuario. `modelo` y `aviso`: digan que es la red de dos torres de JJ-5 (semilla 0, d = 32), que el perfil nuevo usa la torre
  de usuario sin id (dropout de id), que los datos son generados según la fuente («generated for educational and research
  purposes») y que **en los datos solo existen 3 combinaciones de preferencias ({Playas, Historia}, {Aventura, Naturaleza},
  {Ciudad, Historia}): cualquier otra combinación es una extrapolación de la red**.
- D22. `destinos.json`: los 1 000 destinos en orden ascendente de `destino_id`, `id` = texto (`"178"`), `nombre` (de
  `destinos.parquet`, tal cual), `embedding` = v_i (32) y `sesgo` = b_i de la torre de destinos con su índice de id (0 si no
  tiene train), `embedding_2d` = t-SNE de scikit-learn 1.9.1 sobre los v_i (32-d): `TSNE(n_components=2, perplexity=30,
  learning_rate="auto", init="pca", max_iter=1000, metric="euclidean", random_state=2026, method="barnes_hut", angle=0.5)`;
  coordenadas redondeadas a 4 decimales; `atributos: {"tipo", "lugar"}` (opcional en el contrato; inclúyelo). Los mismos
  números en `results/data/m3/embeddings_2d.json` con: parámetros de t-SNE declarados, versión de sklearn, semilla del modelo,
  qué se proyectó (v_i, sin el sesgo), y por destino `destino_id` (int), `x`, `y`, `tipo`, `lugar`, `con_train` (bool: tiene
  índice de id > 0, calculado solo con train), y la `evidencia` de `red.json`. Si dos corridas seguidas de t-SNE no dan los
  mismos bytes, dilo (y prueba `method="exact"`).
- D23. `usuarios.json`: `modelo` (texto), `k_max` = 10, `aviso`, y los 999 usuarios en orden ascendente de `usuario_id`:
  `id` = texto, `nombre` = `"Usuario <id>"` (nunca nombre ni correo), `historial` = interacciones de train ∪ validación del
  usuario ordenadas por `destino_id`, cada una `{"destino_id": "<id>", "calificacion": <int>, "origen": "resena"|"historial",
  "nombre": "<nombre del destino>"}` (`origen` y `nombre` son campos extra que el validador ignora; dilo en el README),
  `top_k` = 10 con la red: puntajes de `DosTorres` con el índice de id del usuario (0 si no tiene train, que es exactamente la
  torre sin id con sus preferencias), excluyendo su historial (train ∪ validación), orden (−puntaje, id texto) con el puntaje
  float64 sin redondear, y el `puntaje` escrito con 6 decimales. Los 141 sin interacciones salen con historial vacío.
- D24. `k_defecto` = 5, `k_max` = 10, `puntaje.tipo` = `producto_punto_mas_sesgo`, `excluir_vistos` = true, y la descripción
  del desempate (id ascendente como texto, igual que `app/lib/recomendar.ts::puntuar`).
- D25. `casos_paridad.json`: al menos 14 casos: las 3 combinaciones reales, cada preferencia sola (5), las 5 juntas, 2
  combinaciones no reales de 2 o 3 opciones, y ≥ 3 casos con `vistos` no vacío (p. ej. los 3 primeros del top de esa misma
  selección, para que excluir cambie el resultado); `k` ∈ {1, 5, 10} todos presentes. `vector_usuario` y `top_k` en float64
  desde los números escritos (réplica de `generar_m3`: `torre_usuario` y `puntuar`). Sin caso «ninguna» (el contrato lo
  prohíbe).

## Qué construir
X1. `tests/test_export_m3.py` (primero; verlo fallar). Usa `tmp_path` para exportar a carpetas temporales (la función
principal debe aceptar las rutas de salida); además pruebas sobre los archivos reales versionados en `app/public/model/m3/`.
  - Réplica en Python de las reglas de los 4 validadores y de `validarCoherenciaM3` (no se pueden llamar desde Python; el
    chequeo real lo hace `npm --prefix app test`), incluido `juguete is False`.
  - La torre exportada (float64 desde el JSON) reproduce `vector_usuario_sin_id` (el modelo cargado) con |Δ| ≤ 1e-6 en las 31
    selecciones no vacías y en cada caso de paridad.
  - El `top_k` de cada caso de paridad = el que calcula la red de Python (puntajes de `DosTorres` con índice 0, mismos
    vistos, desempate por id texto). Si en algún caso difiere, la prueba solo lo acepta si los puntajes de la red de los
    destinos intercambiados difieren < 1e-6 (casi empate) — y que eso quede explícito en el mensaje.
  - Recalcular desde los JSON escritos: `vector_usuario` y `puntaje` de cada caso con |Δ| ≤ 1e-9 y mismos ids (lo mismo que
    hará la app).
  - Ningún `top_k` (usuarios y casos) incluye vistos; el top-K de usuarios excluye EXACTAMENTE train ∪ validación del usuario
    (contra el parquet) y el historial no contiene ninguna interacción de prueba.
  - Los 141 usuarios sin interacciones: historial vacío y top-K = el del perfil nuevo con sus preferencias (casi empate
    tolerado como arriba).
  - Sin nombres ni correos: ninguna clave `email`/`correo`/`Name`, ningún `@` en ningún JSON, y ningún valor de las columnas
    `Name`/`Email` de la fuente (si `data/raw/m3/Final_Updated_Expanded_Users.csv` o el archivo de usuarios crudo existe, lee
    sus nombres y correos y comprueba que no aparecen; si no existe, `pytest.skip` con motivo).
  - Determinismo: dos exportaciones a carpetas distintas → mismos bytes en los 5 archivos.
  - Identidad del modelo (D20) con las constantes de `red_seed0.json`.
  - `embeddings_2d.json` y `destinos.json` tienen las mismas coordenadas por id.
  - Tamaño total de los 4 JSON ≤ 3 MB (y repórtalo).
  - Que `exportar.py` respete las guardas de `test_fuga_m3.py` (ya lo vigilan; solo corre ese archivo también).
  Si alguna prueba es lenta (> ~15 s), márcala `@pytest.mark.lento` pero deja en el conjunto rápido al menos una exportación
  completa con sus validaciones (usa un fixture de módulo para exportar una sola vez).
X2. `src/m3_recomendacion/exportar.py`: docstring que explique el flujo; `exportar(...)` con rutas parametrizables (por
  defecto `models/m3/`, `data/processed/m3/`, `app/public/model/m3/`, `results/data/m3/embeddings_2d.json`, relativas a la
  raíz del repo) y `main(argv=None) -> int` que la llama, imprime los archivos escritos con su tamaño, la semilla exportada y
  cuántos top-5 distintos da el perfil nuevo en las 31 selecciones, y devuelve 0. JSON con `ensure_ascii=False`,
  `allow_nan=False`, compactos (`separators=(",", ":")`), `\n` final, UTF-8 y LF. Determinista (fija lo necesario; no toques
  el azar global de forma persistente: usa `torch.random.fork_rng` si hiciera falta).
X3. Ejecuta: `.venv\Scripts\python run.py export` dos veces y compara los bytes (hash); `npm --prefix app ci` y
  `npm --prefix app test` (Node 22 está instalado); `.venv\Scripts\python -m pytest -q tests/test_export_m3.py
  tests/test_fuga_m3.py tests/test_juguetes_app.py` y luego `.venv\Scripts\python -m pytest -q -m "not lento"`.
X4. `src/m3_recomendacion/README.md`: agrega `exportar.py` (JJ-7) a la lista de módulos, el comando `run.py export` y una
  sección «Exportación a la app (JJ-7)» breve: qué archivo sale de qué, la precisión de los números, el desempate, los campos
  extra del historial, la advertencia de las 3 combinaciones y la t-SNE con sus parámetros.

## Entrega (tu respuesta final)
Archivos creados/modificados con tamaño en bytes; salida real (pegada) de los comandos de X3 (resumida si es muy larga, pero
con las líneas de resultado); número de top-5 distintos en las 31 selecciones; máxima |Δ| torre vs `vector_usuario_sin_id`;
si hubo casi empates en la paridad; tamaño total de los JSON; cualquier cosa que no pudiste hacer o que contradiga algo de
este prompt (dilo explícitamente; no lo resuelvas por tu cuenta si toca el contrato o archivos de otros).
