# AN-4 — prompt literal de Andrés a la sesión principal (Opus 5.5), 2026-11-29

Listo ahora vamos con la AN-4

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos a cerrar **AN-4** (búsqueda de hiperparámetros con Optuna) de
`docs/spec/partes/andres.md`, dejando listo lo que AN-5 (30 semillas y prueba) va a leer. Soy principiante: explícame en
español, con palabras simples, cada decisión antes de implementarla y al cerrar cada paso. La entrega es el **martes 1-dic**.
**La prioridad es la calidad**: no recortes pruebas, revisiones ni el presupuesto de la búsqueda para ganar tiempo; yo me
encargo del tiempo.

## 0. Preparación (antes de escribir código)
1. Lee completos `docs/spec/SPEC.md` (incluido el Anexo), `docs/spec/partes/andres.md` (sobre todo §3.1 y §3.3),
   `docs/MEMORIA.md`, `src/m1_demanda/README_redes.md`, `src/m1_demanda/redes.py`, `src/m1_demanda/evaluacion.py`
   (`Particion`, `construir_particion`, `evaluar_origen_rodante`, `metricas`), `configs/m1/{evaluacion,base,demo}.yaml`,
   `tests/test_fuga_m1.py`, `src/comun/{seeds,config,results,cli}.py` y, como patrón de búsqueda, `src/m3_recomendacion/hpo.py`
   (solo `_sugerir`, `_correr_ensayos` y el formato de `hpo_ensayos.json`; **no importes nada de M3**).
2. Actualiza `dev/andres` desde `main` con merge (no rebase, no force push). AN-3 ya está en `main` (PR #16). No hagas push
   hasta que yo lo diga. Nunca toques `main`.
3. Si algo de este prompt contradice el Spec o el código de AN-1/AN-2/AN-3, **detente y pregúntame**.

## 1. Contexto mínimo
- `run.py m1-hpo --config configs/m1/hpo.yaml` ya está registrado en `src/comun/cli.py` y llama `src/m1_demanda/hpo.py:main`
  (el archivo no existe todavía). No toques `cli.py` ni `run.py`.
- AN-3 dejó: `fabrica_red(cfg, fin, epocas, semilla)`, `curva_de_aprendizaje(cfg, serie, calendario, particion, semilla)`
  (parada temprana con los orígenes **diarios** de validación; devuelve `mejor_epoca`, `epoca_parada`, curvas y `tiempo_s`),
  `particion_oficial(cfg)`, `hilos_fijos(cfg)`, `validar_config(cfg)`, `arquitectura(...)`, y en `main()` el recorrido
  completo de un ensayo: curva → red **nueva** con `mejor_epoca` → `evaluar_origen_rodante` en los 9 orígenes de validación →
  `metricas(..., fin_escala=fin_busqueda)` (`_evaluar_en_validacion`). **Un ensayo de AN-4 es exactamente ese recorrido**:
  reutilízalo, no lo reescribas.
- Medido en AN-3 (validación, config por defecto, semilla 2026): ingenuo MASE 1,368; regresión 1,221; red_mlp 2×64 1,102
  (14 237 parámetros, ~18 s); red_gru 1×32 1,067 (5 469 parámetros, ~55 s). La mejor época de la MLP pasó de 24 a 11 **solo
  con otro orden de lotes**: el ruido entre semillas es del mismo tamaño que las diferencias que vamos a buscar.
- La MASE de validación es optimista (la época se elige con esos mismos días): sirve para **ordenar** configuraciones entre
  sí, no para compararlas con las referencias. La comparación válida es la de prueba (AN-5).

## 2. Decisiones [DECIDIDO, Andrés, 29-nov] (impleméntalas tal cual)
- **S1 Método.** Optuna `TPESampler(seed=busqueda.semilla_sampler)` (2026), en memoria (sin `.db`), `n_jobs=1`, sin podado
  (*pruner*): el podado compara pérdidas por época y la NLL de Poisson y la de la binomial negativa no están en la misma
  escala. Número de ensayos de arranque aleatorio = el valor por defecto de la versión instalada de Optuna: **léelo del código
  instalado** y escríbelo en `hpo_ensayos.json` (no lo afirmes de memoria). Cita del método: Bergstra et al. (2011) y Akiba et
  al. (2019) como `TODO(cita)` [VERIFICAR]; nunca inventes una cita.
- **S2 Dos estudios independientes**, uno por familia, con el mismo presupuesto: `mlp` (25 ensayos) y `secuencial` (25
  ensayos; la celda GRU o LSTM es un hiperparámetro más). Se puede correr una sola familia con
  `--set busqueda.familias=[mlp]` para lanzar las dos en paralelo en dos terminales (cada una con `hilos: 1`).
- **S3 Objetivo = MASE agregada «TODAS»** de `metricas(..., fin_escala=particion.fin_busqueda)` sobre los **9 orígenes de
  validación**, a minimizar. No se elige con la pérdida (Poisson y binomial negativa no son comparables, y el negocio mide
  pasajeros). Cada ensayo registra además `mase_12m`, MAE, RMSE, pinball y cobertura de los 4 cuantiles (TODAS y por ruta),
  `mejor_epoca`, `epoca_parada`, `n_parametros` y `tiempo_s`.
- **S4 Semilla de los ensayos.** Todos los ensayos usan `semillas.base_seed` (2026): solo cambian los hiperparámetros.
- **S5 Reevaluación contra el ruido.** Al terminar los 25 ensayos de una familia, los **3 mejores** (por S3, sin contar
  fallidos) se reentrenan con **5 semillas** (`base_seed + run_id`, `run_id` = 0..4, con `src/comun/seeds.py`), cada una con
  su propia curva y su propia `mejor_epoca`. **Ganadora = menor MASE media** de las 5; se reportan media, desviación, mejor y
  peor. La semilla `run_id = 0` debe reproducir **exactamente** el valor del ensayo (R10): compruébalo con un `assert` y una
  prueba. Esos 15 entrenamientos extra cuentan en el presupuesto declarado (`n_entrenamientos`) y en el tiempo.
- **S6 Espacio de búsqueda** (en `configs/m1/hpo.yaml`, claves con punto iguales a las de `base.yaml` para que cada ensayo sea
  un `apply_overrides`; rangos elegidos por nosotros, no de la literatura):

  | Clave | Común | MLP | Secuencial |
  |---|---|---|---|
  | `modelo.ventana` | {14, 28, 56} | | |
  | `modelo.dim_embedding` | {2, 3, 4} | | |
  | `modelo.unidades_decodificador` | {16, 32, 64} | | |
  | `regularizacion.dropout` | real [0; 0,3] | | |
  | `regularizacion.weight_decay` | real [1e-6; 1e-2], log | | |
  | `entrenamiento.optimizador` | {adam, sgd} | | |
  | `entrenamiento.lr` | condicional: adam [1e-4; 3e-3] log; sgd [1e-3; 1e-1] log | | |
  | `perdida.familia` | {binomial_negativa, poisson} | | |
  | `modelo.tipo` | | mlp (fijo) | {gru, lstm} |
  | `modelo.capas` | | {1, 2, 3} | {1, 2} |
  | `modelo.unidades` | | {16, 32, 64, 128} | {16, 32, 64} |

  Fijos (no se buscan): `peso_cuantiles` 1,0, `tam_lote` 64, `max_epocas` 200, `paciencia` 15, `recorte_gradiente` 1,0,
  `k_inicial_maximo` 1000, `hilos` 1, `device` cpu. El lr de SGD es condicional porque con momento 0,9 y lr de Adam no
  aprendería en 200 épocas y gastaría ensayos y horas. El weight decay sigue sin tocar θ_ruta (B8).
- **S7 Ensayo fallido.** Si un ensayo lanza `ValueError` por pérdida no finita (u otra divergencia), se registra con
  `estado: "fallido"` y el mensaje, cuenta en el presupuesto, se marca como podado en Optuna y nunca puede ser el mejor
  (igual que los degenerados de M3). Cualquier otra excepción **sí** detiene la búsqueda.
- **S8 Sin fuga** (lista del auditor-fugas, andres.md §3.1 y §3.3): `particion_oficial(cfg)` al inicio y una sola
  `Particion`; entrenar y pronosticar solo con `curva_de_aprendizaje`, `fabrica_red`/`ajustar` y `pronosticar`; nada de la
  prueba: **el resultado de la búsqueda debe ser idéntico si se alteran o eliminan todos los datos posteriores a
  `fin_entrenamiento`** (prueba de perturbación con config diminuta); la escala de MASE corta en `fin_busqueda`;
  `mejor_epoca` y la configuración ganadora quedan congeladas en `hpo_ensayos.json` antes de que AN-5 mire la prueba.
- **S9 Huella propia de la búsqueda.** `particion.huella()` solo cubre la prueba. Agrega en `hpo_ensayos.json` →
  `evidencia.busqueda_sha256` = SHA-256 de un JSON canónico con `inicio_entrenamiento`, `fin_busqueda`, `fin_entrenamiento`,
  `origenes_validacion`, `horizonte` y `cuantiles`; además `particion_sha256`, `demanda_diaria_sha256`,
  `calendario_sha256`, `hpo_yaml_sha256` (del espacio resuelto), versiones de torch y Optuna, hilos y device.
- **S10 Salidas.** `results/data/m1/hpo_ensayos.json` (núcleo §5.9):
  `{evidencia, presupuesto: {mlp: {n_configuraciones, n_entrenamientos, tiempo_total_s}, secuencial: …},
  familias: {mlp: {sampler, n_ensayos_arranque, ensayos: [{numero, params, valor, estado, metricas…, mejor_epoca,
  epoca_parada, n_parametros, tiempo_s}], top3_reevaluacion: [{numero, semillas: […], mase_media, desviacion, mejor, peor,
  mejores_epocas: […]}], ganadora: {numero, params, overrides: ["clave=valor", …], mase_media, desviacion}}, secuencial: …},
  nota}`. La `nota` dice que la MASE de validación es optimista y no se compara con las referencias. Si el archivo existe con
  la misma `busqueda_sha256`, conserva la familia que no se corrió (para las dos terminales en paralelo); si la huella es
  otra, lo reemplaza. Mientras corre, escribe `hpo_ensayos.parcial_<familia>.json` después de cada ensayo (por si la máquina
  se apaga) y bórralo al terminar.
- **S11 Configuraciones ganadoras para AN-5.** Al terminar, escribe **a mano** (tú, no el código) `configs/m1/red_mlp.yaml`
  y `configs/m1/red_secuencial.yaml` (`hereda: base.yaml` + los valores de `ganadora.params`), con un comentario que diga de
  qué ensayo salen. Una prueba compara esos YAML con `hpo_ensayos.json` y falla si alguien repite la búsqueda sin copiarlos.
  Agrega las dos ganadoras a `FABRICAS` de `test_fuga_m1.py` con `entrenamiento.epocas: 2` (su ventana, capas y celda reales).
- **S12 Archivos (R12 de AN-3, ampliada):** `src/m1_demanda/hpo.py`, `configs/m1/hpo.yaml` (`hereda: base.yaml`; bloque
  `busqueda: {familias, n_ensayos, semilla_sampler, top_reevaluar: 3, semillas_reevaluar: 5, objetivo: mase, espacio:
  {comun, mlp, secuencial}}`), `configs/m1/hpo_demo.yaml` (2 ensayos por familia, `top_reevaluar: 1`, `semillas_reevaluar:
  2`, `max_epocas: 3`, unidades pequeñas, salida en `results/data/m1_demo/`; < 2 min), `tests/test_hpo_m1.py`, y después de
  correr: `configs/m1/red_mlp.yaml`, `configs/m1/red_secuencial.yaml`. Agrega `hpo.py` y los YAML a la lista de archivos
  propios de mi spec.

## 3. Interfaz (`src/m1_demanda/hpo.py`)
```python
FAMILIAS = ("mlp", "secuencial"); ARCHIVO = "hpo_ensayos.json"
def sugerir(trial, espacio_familia: dict) -> dict[str, object]       # {"modelo.ventana": 28, ...}; lr condicional (S6)
def cfg_del_ensayo(cfg_base: dict, params: dict) -> dict              # apply_overrides + validar_config
def evaluar_ensayo(cfg: dict, serie, calendario, particion, semilla: int) -> dict
    # curva → fabrica_red(fin_busqueda, mejor_epoca, semilla) → 9 orígenes → metricas(fin_escala=fin_busqueda)
    # → {"valor": MASE TODAS, "metricas": {...}, "mejor_epoca", "epoca_parada", "n_parametros", "tiempo_s"}
def buscar_familia(cfg: dict, familia: str, serie, calendario, particion) -> dict   # 25 ensayos + top-3 × 5 semillas
def huella_busqueda(particion, cfg) -> str                             # S9
def main(cfg: dict) -> int                                             # imprime la config resuelta (como redes.main)
```
Una función = un paso; ninguna de más de ~40 líneas; docstrings en español; errores con mensaje que diga cómo arreglarlo.

## 4. Pruebas primero (TDD; todas con config diminuta y datos reales recortados o sintéticos; en segundos)
- `sugerir`: devuelve exactamente las claves de la familia; MLP nunca trae `gru`/`lstm`; secuencial nunca trae capas 3; lr
  dentro del rango de su optimizador (pruébalo con `optuna.trial.FixedTrial`); valores categóricos dentro de su lista.
- `cfg_del_ensayo`: cambia solo las claves del ensayo; una clave inexistente falla (no se ignora); `validar_config` pasa.
- Mismo `semilla_sampler` ⇒ mismos `params` en el mismo orden; otra semilla ⇒ distintos.
- `evaluar_ensayo` con config diminuta: `valor` == MASE TODAS recalculada a mano desde `metricas`; misma semilla ⇒ idéntico.
- **Fuga:** el `hpo_ensayos.json` de una búsqueda de 2 ensayos es idéntico (salvo tiempos) si se alteran ×10 o se eliminan
  todas las filas con fecha > `fin_entrenamiento`; y **sí cambia** si se altera un día de validación (control).
- Ensayo fallido (fuerza un lr enorme o simula la `ValueError`): queda `fallido`, cuenta en el presupuesto y no es el mejor.
- Reevaluación: `run_id = 0` reproduce exactamente el `valor` del ensayo; la ganadora es la de menor media, no la del mejor
  ensayo individual (caso construido donde difieren).
- `huella_busqueda` cambia si cambia `fin_busqueda` o un origen de validación, y no si cambia la prueba.
- Prueba que compara `configs/m1/red_*.yaml` con `ganadora.params` (se marca `skip` solo si no existe `hpo_ensayos.json`).
- `test_no_network.py` sigue en verde (`m1-hpo` sin config no debe escribir en `results/`).

## 5. Flujo de subagentes (CLAUDE.md, protocolo del orquestador)
1. Guarda **literal** cada prompt antes de enviarlo: este como `alucinaciones/prompts/AN-4.md`, y los de subagentes como
   `AN-4a.md`, `AN-4b.md`, …
2. Código → **`implementador`** (Sonnet) con TDD → `revisor-spec` → `revisor-calidad` (hasta aprobar, como en AN-3) → **`auditor-fugas`** solo sobre S8/S9 y la prueba de perturbación. Corrida → **`analista-experimentos`**
   (Sonnet), que además vigila que la comparación sea justa y señala resultados sospechosos (ganadora en el borde del
   rango, muchos fallidos, una familia que siempre elige Poisson…).
3. Contexto de cada subagente (núcleo §10.2): §0, §3, §4.1, §5.3, §5.9, §6, mi §3.1 y §3.3–§3.4, el Anexo de M1 (tarea 6,
   regla de comparación justa, figura de la búsqueda) y esta interfaz. Nada de otros módulos.
4. Todo error de un subagente que se detecte (método mal descrito, cita inventada, valor por defecto de Optuna afirmado sin
   leerlo, fuga) → candidato en `alucinaciones/registro.md`, evidencia en `alucinaciones/evidencias/AN-4/`. Vigila en
   particular: «TPE usa un proceso gaussiano»; «`weight_decay` de Adam es AdamW»; elegir entre familias por la pérdida de
   validación; usar la escala de MASE hasta `fin_entrenamiento` en validación; que el podado de Optuna se cuele por defecto.

## 6. Corrida y cierre
1. Corre `configs/m1/hpo_demo.yaml` y muéstrame el tiempo (debe ser < 2 min, núcleo §7.1). Luego **mide un ensayo** de la
   configuración más cara del espacio (secuencial, LSTM 2×64, ventana 56) y dime cuánto estimas que tardará la búsqueda
   completa, para que yo sepa a qué hora revisar. El presupuesto no se baja: 25 + 25 ensayos y 15 + 15 de reevaluación.
2. Lanza la búsqueda real en segundo plano con mi aprobación: dos procesos, `--set busqueda.familias=[mlp]` y
   `--set busqueda.familias=[secuencial]`, cada uno con su log en `results/data/m1/hpo_<familia>.log` (no versionado).
3. Al terminar: tabla de los 25 ensayos por familia (MASE, cobertura P90, parámetros, épocas, tiempo), los top-3 con media ±
   desviación de las 5 semillas, la ganadora y en qué se diferencia de la config por defecto de AN-3. Explícame en 5 líneas qué
   significa, incluido si alguna ganadora quedó en el borde de un rango.
4. Escribe `configs/m1/red_mlp.yaml` y `configs/m1/red_secuencial.yaml` (S11) y corre las pruebas de fuga con las ganadoras.
5. Actualiza §3.4 de mi spec con S1–S12 como [DECIDIDO, Andrés, 29-nov] y los resultados, la tabla de tareas (AN-4 ✅,
   agente implementador + analista-experimentos) y `docs/spec/PLAN.md`; `documentador` actualiza `docs/MEMORIA.md`.
6. Borrador del PR con `.github/pull_request_template.md` y hueco para la «Explicación del autor» (la escribo yo). **Espera mi
   orden para el push y el PR.**
7. Commits pequeños y frecuentes en `dev/andres`, en español.

---

## Respuestas de Andrés a las preguntas del orquestador (modo plan, 2026-11-29)

La pregunta va resumida; la respuesta es la opción que Andrés eligió, literal.

| | Pregunta (resumen) | Respuesta literal |
|---|---|---|
| C1 | S8 congela `mejor_epoca`, pero S10 no trae épocas y S5 da 5: ¿qué épocas usa AN-5? | Cada semilla su curva |
| C2 | Misma `busqueda_sha256` pero otros datos, espacio, hilos o versiones | Error antes de empezar (Recomendado) |
| C3 | AN-4 reutiliza ayudas privadas de `redes.py`, que no está en S12 | Hacerlas públicas (Recomendado) |
