# AN-5a — prompt literal del orquestador (Opus 5.5) al `implementador-experto`, 2026-11-30

Eres el implementador-experto de **AN-5** (30 semillas de cada red final y pronósticos de prueba de M1). Dirige Andrés, rama `dev/andres` (ya activa). Responde en español.
Python: `.venv/bin/python`. Sin internet. **No hagas commits, push, checkout, stash, reset ni merge.** Si algo contradice el Spec, AN-4 o el código, detente en ese punto y repórtalo.
Temporales con `mktemp -d` o Write; nada de `cat > /tmp/...`.

## Contexto que debes leer (nada de M2; de M3 solo lo que se dice)
- `docs/spec/SPEC.md`: §0, §3, §4.1, §5.3, §5.9, §6; del Anexo, Módulo 1 tareas 6–8, comparación justa y figuras comunes.
- `docs/spec/partes/andres.md` §3.1, §3.3–§3.5 (T1–T10 y E1–E3 son [DECIDIDO]) y `alucinaciones/prompts/AN-5.md`: **§2, §3 y §4 son tu especificación literal**; ganan E1–E3 y las
  precisiones de abajo. `alucinaciones/evidencias/AN-4/auditor_*` (lista para AN-5 en `alucinaciones/prompts/AN-4f.md` y andres.md §3.1).
- `src/m1_demanda/{redes,hpo,evaluacion,ventanas}.py` (solo para usarlos), `configs/m1/{evaluacion,base,hpo,demo,red_mlp,red_secuencial}.yaml`, `results/data/m1/hpo_ensayos.json` (formato),
  `results/data/m1/referencia/presupuesto.json`, `tests/test_{hpo,redes,fuga}_m1.py`, `src/comun/{seeds,config,results,cli}.py`. Patrón de estructura (no importes M3):
  `src/m3_recomendacion/experimento.py`.

## Archivos
Crear: `src/m1_demanda/experimento.py`, `tests/test_experimento_m1.py`, `configs/m1/experimento.yaml`. Editar: `configs/m1/demo.yaml` (solo agregar el bloque `experimento`).
**Prohibido tocar:** `src/m1_demanda/{hpo,redes,ventanas,perdidas,evaluacion}.py`, `configs/m1/{evaluacion,base,hpo,hpo_demo,red_*}.yaml`, `data/processed/`, `results/` (todo), `run.py`,
`src/comun/`, `tests/test_{hpo,redes,fuga}_m1.py`, núcleo y specs. Si necesitas cambiar algo de ahí, detente y dilo.
**PROHIBIDO evaluar la prueba real:** nunca generes ni leas métricas de los orígenes de prueba con `data/processed/m1/`. Todo con sintéticos (patrón de fixtures de `tests/test_hpo_m1.py`:
`data/sintetico/m1/demanda_diaria.parquet` 2021–2023 + `calendario_juguete`), config diminuta (unidades 8, 2 épocas, `hilos: 1`) y carpetas temporales. NO corras
`run.py m1` con `demo.yaml` ni `experimento.yaml` sobre los datos reales: la demo real la corre el orquestador. No corras la suite completa.

## Precisiones
1. **Config** `experimento.yaml` (`hereda: base.yaml`): `experimento: {redes: [configs/m1/red_mlp.yaml, configs/m1/red_secuencial.yaml], referencias: [...], presupuesto_referencias:
   results/data/m1/referencia/presupuesto.json, hpo: results/data/m1/hpo_ensayos.json, n_semillas: null, run_ids: null, solo_resumen: false, solo_mejor_red: false, carpeta:
   results/data/m1, modelos: models/m1}`. `redes` acepta rutas o nombres (`red_mlp` → `configs/m1/red_mlp.yaml`), y `--set experimento.redes=[red_mlp]` corre una. `n_semillas: null` = `semillas.n`
   (así `--set semillas.n=…` funciona, núcleo §4.1). Los `--set` de bloques de red (`modelo.*`, `perdida.*`…) sobre la corrida OFICIAL no pueden ignorarse en silencio: si un bloque de red de
   la config resuelta difiere de `base.yaml`, error que explique el modo en vivo.
2. **E1 modo en vivo** (`redes: null`): entrena la red de la propia config; épocas = `entrenamiento.epocas` o la `mejor_epoca` de la curva; sin T3 de AN-4 ni `mejor_red`; `carpeta` y
   `modelos` deben terminar en `_demo` o estar dentro de una carpeta así (error si no); `oficial: false` en todo. Conserva `particion_oficial`. Las referencias sí entran en el resumen.
   `demo.yaml`: bloque con `redes: null`, 2 semillas, `results/data/m1_demo` y `models/m1_demo`; `redes.main` con `demo.yaml` debe seguir igual (prueba con espía, sin entrenar con reales).
   La corrida oficial exige `entrenamiento.epocas: null`.
3. **T3** (`verificar_hpo`): familias `mlp` y `secuencial` presentes; sin `hpo_ensayos.parcial_*` ni `.lock` en la carpeta del JSON; evidencia del JSON igual a la actual en `busqueda_sha256`, `particion_sha256`,
   `demanda_diaria_sha256`, `calendario_sha256`, `codigo_sha256` (`hpo.huella_codigo`), versiones, hilos y device; `red_<familia>.yaml` resuelto == `cfg_del_ensayo(base, ganadora.params)` en TODAS
   las claves de red; `particion_oficial`; `hilos == 1`. Error con la lista completa de diferencias y qué hacer. No lee la demanda salvo su hash.
4. **T5/E2:** `mejor_red` sale SOLO de `hpo_ensayos.json`. `solo_mejor_red: true` escribe `mejor_red.json` (modelo, familia, criterio, MASE media y desviación de las dos familias, `hpo_ensayos_sha256`) y
   termina sin abrir la demanda. La corrida oficial exige que exista y que coincida (si falta: error que diga cómo crearlo y que va en un commit antes); `summary.json` lo copia.
5. **T1** `correr_semilla(cfg_red, serie, calendario, particion, run_id)` = curva → (control T3 de `mejor_epoca` **y** `epoca_parada` para los `run_id` de la reevaluación, antes de evaluar nada; pásalo como
   argumento opcional) → `fabrica_red(cfg_red, fin_entrenamiento, mejor_epoca, semilla)` → `evaluar_origen_rodante(origenes_prueba)` → `metricas` (escala por defecto: `fin_entrenamiento`). La
   semilla sale de `seeds_for_runs`. Devuelve métricas TODAS, por ruta, por tramo y por día, la predicción, la red, la curva y los tiempos.
6. **Escritura por semilla:** primero `pred`, `.pt`, `curvas/<modelo>_seed<k>.json` (y los de `run_id` 0: `curvas/<modelo>.json`, `arquitectura/<modelo>.json`, `pred_test_<modelo>.parquet`), todos de forma atómica
   (temporal + `os.replace`), y el JSON de la semilla **al final**: su existencia significa «semilla completa». k = `run_id`. JSON de semilla compacto (`sangria=None`). Incluye SHA-256 de los
   archivos que acompañan a la semilla; al saltarla se comprueban (si falta uno o cambió: error).
7. **T9 evidencia por semilla:** partición, búsqueda, datos, calendario, `hpo_ensayos_sha256`, huella de la config de red resuelta, `codigo_sha256`, versiones (torch, numpy, pandas, python), hilos, device, CPU
   (`platform.processor()/machine()`, sin nombre de equipo ni usuario), `oficial`. Todo se compara al reanudar. Aparte, `experimento_sha256` informativo (no bloquea). Las comprobaciones de TODAS las
   semillas existentes se hacen antes de entrenar la primera.
8. **T3b:** reutiliza `hpo.es_divergencia`. Fallida → JSON con `estado: "fallida"`, mensaje, etapa (curva o final), sin métricas; no se reemplaza ni se reintenta al reanudar. Falla `run_id` 0 → se registra y se detiene con
   mensaje. Más de 3 (10 % de `n_semillas`, constante con nombre; con `n_semillas` pequeño, > 0) contando los archivos ya escritos → se detiene. Otra excepción detiene todo.
9. **Procesos (T8b):** dos procesos con `run_ids` distintos no comparten archivos de escritura, salvo carpetas. Dos procesos con el MISMO `run_id` y red: candado por semilla (puedes reutilizar el patrón de `hpo.candado`, en
   `experimento.py`) o error claro. `run_ids` validados (enteros en 0..n−1, sin repetir). `summary.json` solo con todas las semillas de las redes pedidas; si faltan, dice cuáles y no lo escribe. Una corrida con una sola red no borra la
   otra del `summary.json`: el resumen se arma siempre desde los archivos de las redes de la config, y si falta alguna, no se escribe.
10. **`resumir`**: sobre las semillas válidas, por métrica: media, desviación muestral (ddof = 1; una semilla → 0,0), mediana, mejor y peor (mínimo/máximo en error y pinball; en cobertura, la más cercana y la más lejana del
    nominal), `n_validas`, `n_fallidas`. Estructura: `{TODAS: {...}, por_ruta: {...}, por_tramo: media}`. NaN/None explícitos, nunca silenciosos.
11. **Referencias:** `resumen_referencia` usa `metricas_desde_archivo`; `n_semillas` 1, desviación 0; presupuesto, parámetros, tiempo y device de `presupuesto.json` (E3), y comprueba que su evidencia (partición, demanda, calendario) sea
    la actual.
12. **Comparación con la regresión:** diferencia media y su desviación (ddof 1) entre semillas, y conteo de semillas válidas con MASE estrictamente menor, TODAS y por ruta. Nada de «significativo». `summary.json` incluye también el
    presupuesto de búsqueda de cada red (`n_configuraciones_busqueda`, `n_entrenamientos_busqueda`, `tiempo_busqueda_s`), `tiempo_total_s`, `n_parametros`, `notas`, `evidencia`, `mejor_red`, `oficial`.
13. **Modelo guardado:** `.pt` con `torch.save` de `{state_dict, config (dict plano), modelo, semilla, epocas, fin, rutas, respaldo, media y desviación de log-escala ya en el state_dict, version_torch}`; se carga con
    `torch.load(weights_only=True)` y `cargar_modelo(ruta, serie, calendario)` devuelve un `Pronosticador` (subclase de `RedM1` en `experimento.py`) que pronostica EXACTAMENTE igual, también con origen posterior al último de prueba si la serie
    lo cubre. Su `ajustar()` da error (no se reentrena).
14. **Fuga:** las pruebas de §4 más: la red final y la curva con `fin` correctos (espía); escala de prueba a `fin_entrenamiento`; `mejor_epoca` invariante a la prueba ×10, borrada y al calendario posterior; pesos finales
    (state_dict) idénticos si se altera la prueba; `mejor_red.json` sin abrir la demanda (espía de `read_parquet`); las épocas usadas == `mejor_epoca` y ≠ `epoca_parada` en un caso construido donde difieren; las 30
    semillas tienen curvas propias (no una para todas).
15. `main` no repite la config (la imprime `run.py`). Avance por semilla en una línea con `flush=True` SIN métricas de prueba (solo época, tiempo, estado), para no mirar la prueba mientras corre. Una función = un paso
    (≤ ~40 líneas), docstrings en español y ciertos, errores que digan cómo arreglarlo, sin números mágicos. Docstring del módulo: qué hace, sin fuga, qué cubren las pruebas. No inventes citas.
16. Planta mutaciones en copias temporales y pega su salida: red final hasta `fin_busqueda`; escala hasta `fin_busqueda`; `epoca_parada`; una curva para todas; `mejor_red` por prueba; omitir o reemplazar una fallida; saltar una
    semilla con otra evidencia; `.pt` sin respaldo; ddof = 0; JSON de semilla escrito antes que sus archivos; `run_id` 0 no usado en `pred_test`; control T3 de épocas desactivado.

## Entrega
Formulación breve, archivos, salida real de `pytest tests/test_experimento_m1.py` con tiempos, tabla de mutaciones con su salida, tamaño estimado de los archivos por semilla (medido con sintéticos), riesgos residuales y todo lo que hayas
decidido tú. No afirmes nada que no hayas corrido.
