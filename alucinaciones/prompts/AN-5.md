# AN-5 — prompt literal de Andrés a la sesión principal (Opus 5.5), 2026-11-30

Listo, ya tengo el prompt de AN-5 empecemos con la planificación mientras termina la optimización de la secuencial

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos con **AN-5** (30 semillas de cada red final + pronósticos de prueba) de
`docs/spec/partes/andres.md`. Soy principiante: explícame en español, con palabras simples, cada decisión antes de
implementarla y al cerrar cada paso. **La prioridad es la calidad**: no recortes pruebas ni revisiones.

**Situación especial: la búsqueda de AN-4 (`run.py m1-hpo`) está corriendo en otras terminales.** Vamos a implementar AN-5
mientras termina, con estas reglas que no se negocian:
- **No toques** (ni ahora ni después de AN-4: sus huellas están en la evidencia de la búsqueda):
  `src/m1_demanda/{hpo,redes,ventanas,perdidas,evaluacion}.py`, `configs/m1/{evaluacion,base,hpo}.yaml` (de ahí sale
  `hpo_yaml_sha256`: una clave nueva en `base.yaml` hace fallar la prueba que ata el JSON a la config), `data/processed/m1/*`,
  `results/data/m1/hpo_ensayos*.json`, los logs y el `.lock` de la búsqueda, los `pred_test_*` de las referencias, `run.py` y
  `src/comun/`. Una ayuda nueva va en `experimento.py`. Si AN-5 necesita cambiar algo de esa lista, **detente y dímelo**.
- No cambies de rama, no hagas `git checkout`, `stash`, `reset` ni `merge` de `main` hasta que yo te diga que la búsqueda
  terminó. Los commits de archivos nuevos sí se pueden: los procesos ya cargaron su código.
- **Nada de prueba real antes de tiempo.** Mientras la búsqueda corre, AN-5 solo se ejecuta con datos sintéticos o con
  configs diminutas en carpetas temporales, y **nunca** genera ni lee métricas de los orígenes de prueba con datos reales. Si
  miráramos la prueba con una config provisional antes de congelar la ganadora, la elección dejaría de ser limpia. Los datos
  de 2023 se evalúan solo cuando `hpo_ensayos.json` y los `red_*.yaml` estén **en un commit**; ni una corrida «para ver si
  funciona» con las ganadoras antes de eso.
- Las pruebas usan `hilos: 1` y configs diminutas (unidades 8, 2 épocas): le quitan un poco de CPU a la búsqueda pero no
  cambian sus resultados.

## 0. Preparación
1. Lee completos `docs/spec/SPEC.md` (incluido el Anexo: tareas 6–8 de M1, regla de comparación justa, figuras comunes),
   `docs/spec/partes/andres.md` (§3.1, §3.3, §3.4 y §3.5), `docs/MEMORIA.md`, `src/m1_demanda/README_redes.md`,
   `src/m1_demanda/{redes,hpo,evaluacion}.py` (solo para usarlos), `configs/m1/{base,hpo,demo}.yaml`, `tests/test_fuga_m1.py`,
   `src/comun/{seeds,config,results,cli}.py`, el formato de `results/data/m1/hpo_ensayos.parcial_*.json` que ya existe, y
   como patrón de arnés con 30 semillas `src/m3_recomendacion/experimento.py` (solo la estructura; **no importes nada de M3**).
2. Si algo de este prompt contradice el Spec, lo que decidí en AN-4 o el código, **detente y pregúntame**.

## 1. Contexto mínimo
- `run.py m1 --config …` ya está registrado en `src/comun/cli.py` y llama `src/m1_demanda/experimento.py:main` (no existe
  todavía). No toques `cli.py` ni `run.py`. **Choque con el núcleo §4.1**, que dice `run.py m1 --config configs/m1/base.yaml`
  (M1 completo) y `--config configs/m1/demo.yaml` (demo < 2 min): `base.yaml` ya no se puede cambiar. Se resuelve en T8.
- AN-4 deja `results/data/m1/hpo_ensayos.json` (con `evidencia.busqueda_sha256`, la ganadora de cada familia y las mejores
  épocas de su reevaluación) y, a mano, `configs/m1/red_mlp.yaml` y `configs/m1/red_secuencial.yaml` (`hereda: base.yaml`,
  `entrenamiento.epocas: null`).
- **Épocas [DECIDIDO, Andrés, AN-4]:** cada semilla corre su propia `curva_de_aprendizaje` (`fin` = `fin_busqueda`) y la red
  final usa la `mejor_epoca` de esa curva, igual que en la reevaluación de AN-4. Lo congelado es la regla y la config.
- Referencias de Camila ya evaluadas en prueba: `results/data/m1/pred_test_{ingenuo_estacional,regresion_calendario}.parquet`
  (MASE 1,357 y 1,099). No se reajustan: se leen con `metricas_desde_archivo`.
- Consumidores: Camila (CA-6, negocio con la **mejor red**, origen 2023-12-01), Daniel (DA-6, app de M1), y mis tareas AN-6
  (figuras), AN-7 (valor del pronóstico) y AN-8 (exportación a la app y demo).

## 2. Decisiones [DECIDIDO, Andrés, 30-nov] (impleméntalas tal cual)
- **T1 Una corrida = una semilla.** Para cada red y cada `run_id` = 0..29 (`semilla = base_seed + run_id`, con
  `src/comun/seeds.py`): `curva_de_aprendizaje(cfg, …, semilla)` con `fin_busqueda` → `fabrica_red(cfg,
  particion.fin_entrenamiento, epocas=curva["mejor_epoca"], semilla)` (red **nueva**, entrena hasta `fin_entrenamiento`) →
  `evaluar_origen_rodante` en los **40 orígenes de prueba** → `metricas(...)` con la escala de MASE hasta `fin_entrenamiento`
  (A2). Se usa la misma época aunque el entrenamiento final tenga 3 meses más de datos: se declara en el blog.
- **T2 Redes evaluadas.** Las dos ganadoras de AN-4 (`configs/m1/red_mlp.yaml` y `configs/m1/red_secuencial.yaml`); el
  nombre del modelo sale de la config (`red_mlp`, `red_gru` o `red_lstm`, R11). Se puede correr una sola red con
  `--set experimento.redes=[red_mlp]` para lanzar las dos en paralelo; los resultados se combinan como en S10 de AN-4 (si la
  evidencia difiere: error antes de empezar).
- **T3 Guardas antes de entrenar** (error con mensaje claro si falla alguna): `hpo_ensayos.json` existe y es final (no
  `parcial`); su `busqueda_sha256` coincide con la de la partición actual; cada `red_*.yaml` resuelto coincide con
  `ganadora.params` de su familia; `particion_oficial(cfg)`; `hilos: 1`. **Control de reproducibilidad entre tareas:** las
  corridas `run_id` = 0..4 (semillas 2026–2030) deben dar exactamente las mismas `mejor_epoca` que la reevaluación de AN-4
  (misma máquina y `hilos: 1`); si alguna difiere, se detiene y me lo dice (R10).
- **T3b Semilla que diverge.** Si una corrida lanza `ValueError` por pérdida no finita, se registra en
  `semillas/<modelo>_seed<k>.json` con `estado: "fallida"` y el mensaje; **no se reemplaza** por otra semilla. `summary.json`
  resume las válidas y declara `n_validas` y `n_fallidas`. Si falla `run_id = 0` (la de T4) o más de 3 de 30, se detiene y me
  pregunta. Cualquier otra excepción detiene todo.
- **T4 Archivo de prueba por red.** `results/data/m1/pred_test_<modelo>.parquet` (contrato núcleo §5.3) = la corrida
  `run_id = 0` (semilla base), la misma que se exporta a la app (como M3). Las 30 corridas quedan en
  `results/data/m1/semillas/pred/<modelo>_seed<k>.parquet`.
- **T5 Mejor red para CA-6 y la app, elegida SIN mirar la prueba:** la familia con menor MASE media de validación en la
  reevaluación de AN-4 (está en `hpo_ensayos.json`). Se escribe en `summary.json` → `mejor_red` con el criterio, **antes**
  de evaluar la prueba. Que en prueba gane la otra se reporta y se discute, no cambia la elección.
- **T6 Salidas (núcleo §5.9)** en `results/data/m1/`: `semillas/<modelo>_seed<k>.json` (métricas TODAS, por ruta, por tramo
  y día a día; `mejor_epoca`, `epoca_parada`, `tiempo_s`, semilla); `curvas/<modelo>.json` (la de `run_id = 0`, con
  `mejor_epoca` y `epoca_parada`) y `curvas/<modelo>_seed<k>.json` (las 30); `arquitectura/<modelo>.json`; modelos en
  `models/m1/<modelo>_seed<k>.pt` (`state_dict` + config resuelta + lo necesario para pronosticar sin reentrenar:
  estandarización de log-escala, rutas y k).
- **T7 `summary.json`** por modelo, **incluidas las dos referencias** (leídas de sus parquet, `n_semillas` = 1,
  `desviacion` 0, `n_configuraciones_busqueda` 1): para MASE, `mase_12m`, MAE, RMSE, pinball y cobertura de cada cuantil,
  TODAS y por ruta: `media, desviacion, mejor, peor` (y mediana); además por tramo (1–7, 8–14, 15–30) la media. Por modelo:
  `n_parametros`, `n_configuraciones_busqueda`, `n_entrenamientos_busqueda`, `tiempo_busqueda_s` (de `hpo_ensayos.json`),
  `tiempo_total_s` (30 semillas), `device`, `hilos`, `semillas`. Comparación: diferencia de MASE media contra la regresión
  con su desviación y **cuántas de las 30 semillas** tienen MASE menor que la regresión (por ruta y TODAS). `evidencia`:
  `particion_sha256`, `busqueda_sha256`, `demanda_diaria_sha256`, `calendario_sha256`, `hpo_ensayos_sha256`, versiones.
  `mejor_red` (T5). `notas`: la época del modelo final viene de la curva con `fin_busqueda` (T1); las referencias se
  ajustaron una vez y las redes se eligieron entre 25 configuraciones (núcleo §6).
- **T8 Config.** Archivo nuevo `configs/m1/experimento.yaml` (`hereda: base.yaml`) con el bloque `experimento: {redes:
  [configs/m1/red_mlp.yaml, configs/m1/red_secuencial.yaml], referencias: [...parquet de Camila], n_semillas: 30, run_ids:
  null, carpeta: results/data/m1, modelos: models/m1}`; `base.yaml` no se toca. Comando del M1 completo: `run.py m1 --config
  configs/m1/experimento.yaml`. Eso cambia el núcleo §4.1: prepara el cambio del núcleo (subir versión, línea en el
  historial; también para la clave pendiente `perdida.cuantil`, que tiene el mismo problema y queda fuera de `base.yaml`) para
  un PR propio y avisar a Daniel; **no lo subas sin mi orden**. `configs/m1/demo.yaml` no está en la lista de AN-4: agrégale el
  bloque `experimento` con 2 semillas, red diminuta y salida en `results/data/m1_demo/` y `models/m1_demo/` (< 2 min);
  comprueba que `python -m src.m1_demanda.redes --config configs/m1/demo.yaml` siga funcionando.
- **T8b Paralelismo por procesos, nunca subiendo hilos** (el resultado depende de los hilos): `--set
  experimento.run_ids=[0,1,…,14]` corre solo esas semillas, de modo que se pueden lanzar varios procesos por red; cada
  semilla escribe su propio archivo y `summary.json` se arma cuando están las 30 (`--set experimento.solo_resumen=true`).
- **T9 Reanudación.** Cada semilla se escribe al terminar, con su evidencia. Al relanzar, una semilla cuyo JSON ya existe con
  la misma evidencia se salta; con otra evidencia, error antes de empezar (no mezcla ni borra en silencio). `summary.json` se
  escribe al final, con todas.
- **T10 Archivos:** `src/m1_demanda/experimento.py`, `tests/test_experimento_m1.py`, los bloques de config de T8, y la
  fábrica de pronóstico desde `.pt` si hace falta (en `experimento.py`, sin tocar `redes.py`; si no se puede, dímelo).

## 3. Interfaz (`src/m1_demanda/experimento.py`)
```python
def verificar_hpo(cfg, particion) -> dict                    # T3: guardas; devuelve las ganadoras y la mejor red (T5)
def correr_semilla(cfg_red, serie, calendario, particion, run_id) -> dict   # T1: curva → red final → 40 orígenes → métricas
def resumir(corridas: list[dict]) -> dict                      # media, desviación, mejor, peor, mediana (T7)
def resumen_referencia(ruta_parquet, serie, particion, cfg) -> dict
def main(cfg: dict) -> int                                     # imprime la config resuelta, como redes.main
```
Una función = un paso; ninguna de más de ~40 líneas; docstrings en español; errores con mensaje que diga cómo arreglarlo.

## 4. Pruebas primero (TDD; datos sintéticos o reales recortados, config diminuta, carpetas temporales)
- `correr_semilla`: misma semilla ⇒ resultado idéntico; otra semilla ⇒ distinto; la red final declara `fin` =
  `fin_entrenamiento`; la curva usa `fin_busqueda`; la época de la red final = `mejor_epoca` de su curva.
- **Fuga:** las `mejor_epoca` de las curvas no cambian si se alteran o eliminan los datos posteriores a `fin_entrenamiento`
  (la curva nunca ve la prueba); `mejor_red` (T5) se escribe sin leer ninguna fila de prueba (perturbar la prueba no la
  cambia).
- Guardas T3: falla con `hpo_ensayos.json` ausente o parcial, con otra `busqueda_sha256` y con un `red_*.yaml` distinto de la
  ganadora.
- `resumir`: media, desviación (declara si es muestral, ddof = 1), mejor y peor contra cálculo a mano en 3 casos;
  «mejor» de la MASE es el mínimo y de la cobertura es la más cercana al cuantil nominal (dilo en el docstring).
- Referencias: `resumen_referencia` reproduce exactamente las métricas de `metricas_desde_archivo`.
- `pred_test_<modelo>.parquet` cumple el contrato del núcleo §5.3 (columnas, 40 orígenes, h = 1..30, sin cuantiles cruzados,
  cuantiles ≥ 0) y es la corrida `run_id = 0`.
- Reanudación (T9): con 2 de 3 semillas escritas, solo corre la que falta y el resultado es idéntico al de una corrida limpia;
  con un JSON de otra evidencia, error antes de entrenar.
- `run_ids` (T8b): dos procesos con grupos distintos + `solo_resumen` dan el mismo `summary.json` que un solo proceso.
- Semilla que diverge (T3b): queda `fallida`, no se reemplaza y `summary.json` declara `n_validas`/`n_fallidas`.
- Modelo guardado: cargar `models/…/<modelo>_seed0.pt` y pronosticar da exactamente lo mismo que la red en memoria.
- `test_no_network.py` sigue en verde (`m1` sin config no escribe en `results/`).

## 5. Flujo de subagentes (CLAUDE.md, protocolo del orquestador)
1. Guarda **literal** cada prompt antes de enviarlo: este como `alucinaciones/prompts/AN-5.md`, y los de subagentes como
   `AN-5a.md`, `AN-5b.md`, …
2. Código → **`implementador-experto`** (Opus) con TDD (cambio frente a la tabla de mi spec, que dice analista-experimentos;
   actualiza la tabla) → `revisor-spec` → `revisor-calidad` (hasta aprobar) → **`auditor-fugas`** (Opus; es el verificador de
   AN-5 en mi spec) sobre T1, T3, T5 y las pruebas de fuga. Corrida real → **`analista-experimentos`**, que vigila la
   comparación justa y señala lo sospechoso (desviación enorme, semillas que divergen, una ruta donde la red siempre pierde).
3. Contexto de cada subagente (núcleo §10.2): §0, §3, §4.1, §5.3, §5.9, §6, mi §3.1 y §3.3–§3.5, el Anexo de M1 (tareas 6–8,
   comparación justa, figuras comunes) y esta interfaz. Nada de otros módulos.
4. Todo error de un subagente que se detecte → candidato en `alucinaciones/registro.md`, evidencia en
   `alucinaciones/evidencias/AN-5/`. Vigila en particular: escala de MASE de prueba cortada en `fin_busqueda`; elegir la
   mejor red por la prueba; desviación poblacional sin declararlo; promediar MASE por ruta de forma distinta a D5 de AN-1;
   «la red es significativamente mejor» sin una prueba que lo respalde.

## 6. Corrida y cierre (solo cuando yo te diga que la búsqueda terminó)
1. Merge de `main` en `dev/andres` si hace falta; comprueba que `red_*.yaml` existan y pasen T3.
2. Corre `configs/m1/demo.yaml` y muéstrame el tiempo (< 2 min). Mide una semilla de cada red real y dime cuánto tardarán
   las 30; propón cuántos procesos lanzar por red según los núcleos libres (T8b) y lanza con mi aprobación (logs en
   `results/data/m1/an5_<modelo>_<grupo>.log`, no versionados).
3. Al terminar: tabla de prueba con las dos redes y las dos referencias (MASE media ± desviación, mejor y peor, `mase_12m`,
   MAE, cobertura del P90, parámetros, tiempo de búsqueda y de las 30 semillas), cuántas semillas le ganan a la regresión,
   la tabla por ruta y por tramo. Explícame en 5 líneas qué significa, incluida la ruta 11001-15759.
4. Avisa a Camila (CA-6) y a Daniel (DA-6) qué archivo leer (`pred_test_<mejor_red>.parquet`, `summary.json` → `mejor_red`).
5. Actualiza §3.4 de mi spec con T1–T10 como [DECIDIDO, Andrés, 30-nov] y los resultados, la tabla de tareas (AN-5 ✅) y
   `docs/spec/PLAN.md`; `documentador` actualiza `docs/MEMORIA.md`.
6. Borrador del PR con `.github/pull_request_template.md` y hueco para la «Explicación del autor». **Espera mi orden para el
   push y el PR.** Si AN-4 aún no tiene PR, pregúntame si van juntos o separados.
7. Commits pequeños y frecuentes en `dev/andres`, en español (sin `git checkout` mientras corra algo).

---

## Respuestas de Andrés a las preguntas del orquestador (modo plan, 2026-11-30)

La pregunta va resumida; la respuesta es la opción que Andrés eligió, literal.

| | Pregunta (resumen) | Respuesta literal |
|---|---|---|
| E1 | T3 exige la ganadora y la demo (T8) usa una red diminuta; además los `--set modelo.*` no harían nada | Modo en vivo (Recomendado) |
| E2 | T5 escribe `mejor_red` antes de la prueba y T9 escribe `summary.json` al final | Archivo aparte (Recomendado) |
| E3 | Configuraciones de búsqueda de las referencias: 1 (T7) o 0 (archivo de Camila) | El de Camila: 0 (Recomendado) |

### Respuestas antes de lanzar (2026-11-30)
| Pregunta (resumen) | Respuesta literal |
|---|---|
| ¿Sondeo de bordes antes de mirar la prueba? | No, no lo haremos |
| Aviso formal de que la búsqueda terminó (§6) | La búsqueda terminó (no tengo más procesos de shell ejecutandose en segundo plano) |
| ¿PR de AN-4 y AN-5 juntos o separados? | Juntos |
