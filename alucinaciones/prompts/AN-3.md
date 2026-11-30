# AN-3 — prompt literal de Andrés a la sesión principal (Opus 5.5), 2026-11-29

Empecemos con el plan de AN-3 

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos a cerrar **AN-3** (MLP y red secuencial) de `docs/spec/partes/andres.md`, dejando
listo lo que AN-4 (búsqueda) y AN-5 (30 semillas) van a llamar. Soy principiante: explícame en español, con palabras
simples, cada decisión antes de implementarla y al cerrar cada paso. La entrega es el **martes 1-dic** y AN-5 va
atrasado: prioriza terminar AN-3 hoy, sin recortar pruebas.

## 0. Preparación (antes de escribir código)
1. Lee completos `docs/spec/SPEC.md` (incluido el Anexo), `docs/spec/partes/andres.md`, `docs/MEMORIA.md`,
   `src/m1_demanda/evaluacion.py`, `src/m1_demanda/perdidas.py`, `src/m1_demanda/README_evaluacion.md`,
   `src/m1_demanda/referencia.py` (solo `_leer_serie`, `_leer_calendario` y `_variables_calendario`: la regla de
   vacaciones `_conocible_desde` se copia tal cual), `tests/test_fuga_m1.py`, `configs/m1/evaluacion.yaml`,
   `src/comun/{seeds,torch_utils,config}.py` y, como patrón de entrenamiento con parada temprana, `src/m3_recomendacion/red.py`
   (solo `train_loop`, `val_loop` y `contar_parametros`; no importes nada de M3).
2. Actualiza `dev/andres` desde `main` con merge (no rebase, no force push). No hagas push hasta que yo lo diga. Nunca
   toques `main`.
3. Si algo de este prompt contradice el Spec o el código de AN-1/AN-2, **detente y pregúntame**.

## 1. Contexto mínimo
- Datos: `data/processed/m1/demanda_diaria.parquet` (6 rutas; 0 días `sin_registro` desde 2021-06-01; 5 anómalos) y
  `data/processed/m1/calendario.parquet` (1 461 días, 2021-01-01 a 2024-12-31).
- AN-1 ya existe: `Particion`, `construir_particion`, `evaluar_origen_rodante(modelo, …, particion=…)` (llama `ajustar()`
  UNA vez con la serie completa y exige `modelo.fin` = `fin_busqueda` en validación y = `fin_entrenamiento` en prueba;
  **es el modelo quien corta en su `fin`**), `metricas(..., fin_escala=…)`.
- AN-2 ya existe: `nll_poisson`, `nll_binomial_negativa`, `pinball_multiple`, `cuantiles_monotonos`, `tasa_positiva`
  (tensores con máscara booleana; reducción = media sobre lo observado).
- Medido en train (`results/data/m1/evaluacion/dispersion.json`): razón de dispersión de los residuos 18–106 ⇒ la binomial
  negativa es la familia por defecto; Poisson queda como opción de la búsqueda.
- Referencias de Camila en prueba: MASE 1,357 (ingenuo) y 1,099 (regresión con calendario). Ese es el rival.
- Datos sintéticos: `data/sintetico/m1/demanda_diaria.parquet` (4 rutas, departamento `00`). **No tienen calendario**: las
  pruebas construyen uno de juguete en un fixture (día de la semana real y el resto de columnas en 0, con un festivo puesto a mano).

## 2. Decisiones [DECIDIDO, Andrés, 29-nov] (definitivas: impleméntalas tal cual)
- **R1 Modelo global.** Una sola red para las 6 rutas, con **embedding de ruta** (`nn.Embedding(n_rutas, dim_embedding)`).
  En la fase de búsqueda cada ruta aporta 487 − 28 = 459 ventanas: una red por ruta tendría 459 ejemplos; la global, 2 754.
- **R2 Escala por ventana** (sin parámetros ajustados, no puede filtrar el futuro): `escala = max(1, media de los valores
  observados de la ventana)`. Entradas = y / escala; la red predice en unidades de escala y se devuelve × escala:
  μ = escala · softplus(z_μ) (`tasa_positiva`). Además entra `log(escala)` **estandarizado con media y desviación de las
  ventanas de entrenamiento** (única normalización ajustada; solo con train). Resuelve las diferencias de nivel entre rutas
  y el salto de 11001-15759. Referencia de la idea: DeepAR, Salinas et al. (2020) `TODO(cita)` [VERIFICAR en JJ-9].
- **R3 Ventana de entrada.** Longitud L (config, por defecto 28). Por día pasado d, F = 4 variables:
  `[y_d / escala, sin(2π·dow_d/7), cos(2π·dow_d/7), especial_d]`, con `especial` = festivo ∨ puente ∨ semana_santa ∨
  fin_de_anio de ese día. Huecos (`sin_registro` = NaN): se rellenan con el último valor observado **anterior** dentro de
  la ventana; si el primer día es NaN, con la escala; si la ventana no tiene ningún valor observado, error explícito.
- **R4 Ejemplos de entrenamiento.** Un ejemplo por (ruta, origen t) con t desde `inicio_entrenamiento + L − 1` hasta
  `fin − 1`. Objetivos y_{t+1..t+30}; los que caen **después de `fin`** o son `sin_registro` van enmascarados (NaN). Ningún
  dato con fecha > `fin` entra en `ajustar()`: lo primero que hace es cortar la serie en `fin`.
- **R5 Calendario del día objetivo** (conocible, regla 0.9 = conocible en el origen): por cada h, 13 variables: día de la
  semana one-hot (7), `festivo`, `puente`, `semana_santa`, `jueves_viernes_santo`, `fin_de_anio` y
  `vacaciones_escolares_<municipio de origen>` anulada si su `_conocible_desde` es posterior al origen (misma regla y mismas
  columnas que `RegresionCalendario`: mismos datos que la referencia).
- **R6 Arquitectura = codificador + decodificador compartido por horizonte** (idea de MQ-RNN, Wen et al., 2017
  `TODO(cita)` [VERIFICAR]).
  - *Codificador* (lo único que cambia entre familias): **MLP** = aplana la ventana (L·F) → `capas` × [Linear → ReLU →
    Dropout] con `unidades` → contexto c. **Secuencial** = `nn.GRU` (o `nn.LSTM` con `modelo.celda: lstm`) de `capas` y
    `unidades`, `batch_first=True`, dropout entre capas si `capas > 1` → c = último estado oculto de la última capa.
  - *Decodificador* (idéntico en las dos familias): para cada h = 1..30, la MISMA MLP pequeña recibe
    `[c, embedding_ruta, log_escala_estandarizada, calendario_h (13), h/30]` → Linear → ReLU → Dropout → Linear → 5 salidas:
    `z_μ`, `z_base`, `z_inc1..3`. Se implementa con la forma (lote, 30, entradas) en una sola pasada.
  - *Salidas:* μ = escala·softplus(z_μ); cuantiles (q0.5, q0.75, q0.9, q0.95) = escala · `cuantiles_monotonos(z_base,
    z_inc)` (nunca se cruzan). Dispersión k de la binomial negativa: **un parámetro aprendible por ruta**, k = softplus(θ_ruta).
  - `punto` = μ (la media de la distribución); `q0.5` sale de la cabeza de cuantiles. Documentar que no son iguales.
- **R7 Pérdida.** L = NLL(familia; μ, k, y) + `peso_cuantiles` · pinball_multiple(q̂/escala, y/escala), ambas enmascaradas.
  `familia` ∈ {binomial_negativa, poisson} (por defecto binomial_negativa). La pinball en unidades de escala para que todas
  las rutas pesen igual; `peso_cuantiles` = 1,0 fijo en la config (no se busca).
- **R8 Entrenamiento.** `optimizador` ∈ {adam, sgd} (sgd con momento 0,9), `lr`, `weight_decay`, `tam_lote`, `dropout`,
  recorte de gradiente por norma (`recorte_gradiente`, 1,0) y **número fijo de `epocas`** dentro de `ajustar()`.
- **R9 La parada temprana NO vive en `ajustar()`.** La prueba de perturbación de `test_fuga_m1.py` reajusta con origen =
  `fin` y alterando todo lo posterior: si `ajustar()` mirara la validación, el modelo cambiaría y la prueba fallaría (con
  razón). Por eso hay una función aparte, `curva_de_aprendizaje(cfg, serie, calendario, particion)`, que entrena con
  `fin = fin_busqueda` hasta `max_epocas`, mide al final de cada época la misma pérdida sobre los **orígenes diarios de
  validación** (de `fin_busqueda` al último origen de validación, 2022-12-01; objetivos ≤ `fin_entrenamiento`) y para con
  `paciencia`. Devuelve `{perdida_train, perdida_val, epoca_parada, …}` (el formato de `curvas/<modelo>.json` del núcleo §5.9).
  El modelo que se evalúa (validación o prueba) es una red **nueva** con `epocas = epoca_parada`.
- **R10 Reproducibilidad exacta.** `ajustar()` llama `fijar_semillas(semilla)` y `activar_determinismo("cpu")` al
  empezar y baraja con un `torch.Generator` sembrado: mismo `cfg` + misma serie ⇒ pronóstico idéntico bit a bit (lo exige
  la prueba de perturbación, que compara con `equals`). La curva no consume números aleatorios al validar (`eval()` y
  `no_grad`), así que reentrenar con `epocas = epoca_parada` reproduce exactamente la época elegida (se prueba).
- **R11 Nombres.** `nombre` = `red_mlp` o `red_gru` (`red_lstm` si `celda: lstm`); salidas futuras
  `pred_test_red_<x>.parquet`.
- **R12 Archivos** (agregar `ventanas.py` a la lista de archivos propios de mi spec): `src/m1_demanda/ventanas.py`
  (numpy puro: ventanas, escala, relleno, calendario), `src/m1_demanda/redes.py` (torch: módulos, pérdida combinada,
  `RedM1` que cumple `Pronosticador`, `curva_de_aprendizaje`, `n_parametros`, `arquitectura`), `configs/m1/base.yaml`
  (`hereda: evaluacion.yaml`; una sola `Particion` desde la config), `tests/test_ventanas_m1.py`, `tests/test_redes_m1.py`
  y las nuevas fábricas en `tests/test_fuga_m1.py`.

## 3. Interfaz

`src/m1_demanda/ventanas.py` (sin torch; funciones puras)
```python
N_VARIABLES_PASADO = 4; N_VARIABLES_CALENDARIO = 13; HORIZONTE = 30
def escala_ventana(y_ventana: np.ndarray) -> float                     # max(1, media de observados); error si todo NaN
def rellenar_con_pasado(y_ventana: np.ndarray, escala: float) -> np.ndarray   # R3
def variables_pasado(y_ventana, fechas_ventana, calendario) -> np.ndarray     # (L, 4)
def variables_calendario_objetivo(fechas_objetivo, origen, municipio_origen, calendario) -> np.ndarray  # (30, 13), R5
def objetivos(y, fechas_objetivo, fin) -> np.ndarray                   # (30,), NaN si > fin o sin registro (R4)
def construir_ejemplos(serie, calendario, ventana, inicio, fin) -> dict[str, np.ndarray]
    # pasado (N, L, 4), calendario (N, 30, 13), ruta (N,), escala (N,), y (N, 30), origen (N,)
def ejemplo_de_origen(serie, calendario, ventana, inicio, origen) -> dict[str, np.ndarray]  # para pronosticar (sin y)
```

`src/m1_demanda/redes.py`
```python
class CodificadorMLP(nn.Module)          # (lote, L, 4) -> (lote, unidades)
class CodificadorRecurrente(nn.Module)   # celda gru|lstm -> último h de la última capa
class Decodificador(nn.Module)           # (lote, 30, entradas) -> (lote, 30, 5)
class RedDemanda(nn.Module)              # codificador + embedding + decodificador + θ_ruta; forward -> dict(mu, k, cuantiles)
def perdida_total(salida: dict, y: Tensor, escala: Tensor, familia: str, cuantiles, peso_cuantiles: float) -> Tensor  # R7
def n_parametros(modelo: nn.Module) -> int                                   # solo entrenables
def parametros_teoricos(cfg_modelo: dict, n_rutas: int) -> int               # fórmula a mano (prueba de igualdad)
def arquitectura(modelo: nn.Module, cfg: dict) -> dict                       # núcleo §5.9: capas, formas, activaciones, parámetros
class RedM1:                                   # cumple Pronosticador
    nombre: str; fin: date
    def __init__(self, cfg: dict, fin: date, epocas: int, semilla: int)
    def ajustar(self, serie, calendario) -> None                            # corta en fin; entrena `epocas` épocas
    def pronosticar(self, origen, horizonte, cuantiles) -> pd.DataFrame     # ruta_id, fecha, h, punto, q…; eval() + no_grad
def fabrica_red(cfg: dict, fin: date, epocas: int | None = None, semilla: int | None = None) -> RedM1
def curva_de_aprendizaje(cfg, serie, calendario, particion, semilla) -> dict  # R9
```
`configs/m1/base.yaml` (todo parámetro aquí; nada fijo en el código): `modelo.{familia_red: mlp|recurrente, celda,
ventana, capas, unidades, dim_embedding, unidades_decodificador, dropout}`, `perdida.{familia, peso_cuantiles}`,
`entrenamiento.{optimizador, lr, weight_decay, tam_lote, epocas, max_epocas, paciencia, recorte_gradiente}`,
`semillas.{base, n}`, `device: cpu`. Valores por defecto: ventana 28, MLP 2×64, GRU 1×32, embedding 3, decodificador 32,
dropout 0,1, adam, lr 1e-3, weight_decay 1e-4, lote 64, max_epocas 200, paciencia 15, recorte 1,0, semilla base 2026.
`configs/m1/demo.yaml` (hereda de base): sintéticos o reales con unidades 8 y 3 épocas, < 2 min en CPU.

## 4. Pruebas primero (TDD). Mínimo 5 casos por función, con extremos
- `ventanas`: escala a mano; escala con NaN; escala de ceros = 1; todo NaN ⇒ error; relleno solo hacia atrás (un valor
  futuro distinto no cambia el relleno); sin/cos del lunes y del domingo a mano; calendario: vacación anulada si
  `conocible_desde` > origen y no anulada si ≤; objetivos > `fin` = NaN; número de ejemplos = (días de train − L) por ruta, a mano (487 − 28 = 459 en la búsqueda);
  ningún ejemplo con origen > `fin − 1`; **caja blanca:** el máximo de fechas de entrada y de objetivos no enmascarados ≤ `fin`.
- `redes`: formas de salida para lote 1 y 7; cuantiles nunca cruzados con pesos aleatorios extremos; μ > 0 y k > 0 siempre;
  `n_parametros` == `parametros_teoricos` para MLP, GRU y LSTM con 2 configuraciones cada una (fórmulas en el docstring:
  Linear (n_in+1)·n_out; GRU 3(h·d + h² + 2h) por capa; LSTM 4(h·d + h² + 2h)); `perdida_total` a mano en un caso de 2 días con
  uno enmascarado; sobreajuste de un lote pequeño (la pérdida baja ≥ 50 % en 200 pasos); un solo día enmascarado no aporta
  gradiente.
- `RedM1`: cumple el contrato de `evaluar_origen_rodante` sobre sintéticos (columnas, h, fechas, sin cruces); mismo cfg y
  semilla ⇒ pronóstico idéntico (`equals`); otra semilla ⇒ distinto; error si `cuantiles` pedidos no son los entrenados, si
  `horizonte` > 30 o si se pronostica antes de `ajustar()`; cambiar `--set modelo.unidades` cambia `n_parametros` (parámetros
  desde config).
- `curva_de_aprendizaje`: `epoca_parada` ≤ `max_epocas`; longitud de las curvas; con `paciencia` = 0 para en la primera
  época sin mejora; **reentrenar con `epocas = epoca_parada` da la misma pérdida de train de esa época** (R10); los objetivos
  de validación ≤ `fin_entrenamiento` (nunca prueba).
- **`test_fuga_m1.py`:** agregar `red_mlp` y `red_gru` a `FABRICAS` con una config diminuta (unidades 8, 2 épocas, ventana 14)
  para que corra en segundos; deben pasar todas las parejas de `CASOS` (incluidas origen = `fin` de las dos fases), el control
  «alterar lo anterior sí cambia» y la prueba de independencia entre orígenes. Agregar un tramposo `RedQueValidaEnAjustar`
  (parada temprana dentro de `ajustar()` con datos > `fin`) y comprobar que la perturbación lo detecta: es la evidencia de R9.
- Sin internet en ninguna prueba.

## 5. Código limpio (para que pueda leer y explicar cualquier línea en la sustentación)
- Una función = un paso. `forward` de cada módulo ≤ 15 líneas; nada de más de ~40 líneas.
- Docstring en español con la ecuación en texto, la forma de cada tensor (`(lote, L, 4)`), qué hace con los NaN, qué
  errores lanza y la referencia (`TODO(cita)` si no está verificada; nunca inventar una cita). La GRU se documenta en la
  convención **de PyTorch** (`h_t = (1 − z_t) ⊙ n_t + z_t ⊙ h_{t−1}`; r multiplica a `W_hn h + b_hn`), sin afirmar nada sobre
  la convención de Cho et al. (2014) hasta verificarla.
- Nombres en español, *type hints*, constantes con nombre. Sin estado oculto ni lecturas de disco fuera de `main`.
- Errores explícitos con mensaje que diga cómo arreglarlo.
- **Guía de lectura:** `src/m1_demanda/README_redes.md` (≤ 1 página): un dibujo ASCII de la arquitectura con las formas de
  los tensores, qué función implementa cada pieza (archivo:línea), qué prueba la verifica, la tabla de parámetros de la
  config por defecto y un ejemplo de uso de 10 líneas. Debe permitirme responder en menos de un minuto «muéstrame dónde
  entra el calendario» y «cuántos parámetros tiene la GRU y cómo lo sabes».

## 6. Flujo de subagentes (CLAUDE.md, protocolo del orquestador)
1. Guarda **literal** cada prompt antes de enviarlo: `alucinaciones/prompts/AN-3a.md`, `AN-3b.md`, … (también este, como
   `AN-3.md`).
2. AN-3 → **`implementador-experto` (Opus)** (cambio frente a la tabla de mi spec, que decía Sonnet: la fuga y el
   determinismo son delicados; actualiza la tabla) → `revisor-spec` → `revisor-calidad` → **`auditor-fugas`** con su lista de
   §3.1 de mi spec (fábricas en `FABRICAS`, origen = `fin` en las dos fases, caja blanca de ventanas, nada antes de
   2021-06-01, rellenos solo con el pasado, `eval()` al pronosticar, sin cachés globales ni lecturas de disco, una sola
   `Particion` desde la config) → **`verificador-matematico`** solo para `parametros_teoricos` y las ecuaciones de la GRU
   y la LSTM del docstring frente a la documentación oficial de PyTorch.
3. Contexto de cada subagente según el núcleo §10.2: §0, §3, §4.1, §5.1–§5.3, §5.9, §6, mi §3.0–§3.4, el Anexo de M1
   (tareas 6–8, fundamentación, figuras comunes) y esta interfaz. Nada de otros módulos (el patrón de `red.py` de M3 lo
   resumes tú, no se lo pases).
4. Todo error que detecte un revisor o verificador sobre lo que generó otro agente → candidato en
   `alucinaciones/registro.md`, evidencia en `alucinaciones/evidencias/AN-3/`. Vigila en particular: compuertas de la GRU/LSTM
   intercambiadas, fórmula de parámetros sin el doble sesgo de PyTorch, normalizar con toda la serie, parada temprana dentro
   de `ajustar()`, rezagos dentro del horizonte.

## 7. Cierre
1. Entrena una vez cada familia con la config por defecto sobre los datos reales: `curva_de_aprendizaje` (fase de
   búsqueda) y luego la red final con `epocas = epoca_parada`, evaluada con `evaluar_origen_rodante` en los 9 orígenes de
   validación y `metricas(..., fin_escala=fin_busqueda)`. **No evalúes en prueba** (eso es AN-5). Muéstrame: parámetros,
   épocas, tiempo, MASE y cobertura del P90 de validación de cada red, junto a las dos referencias en esos mismos 9 orígenes
   (ajustadas con `fin = fin_busqueda`). Explícame en 5 líneas qué significan.
2. Mide el tiempo de una curva + un ajuste por familia y estima cuánto tardarían 25 ensayos (AN-4) y 30 semillas (AN-5).
   Si 25 + 25 ensayos no caben antes del lunes a mediodía, propón el presupuesto que sí cabe (se declara tal cual, núcleo §6).
3. Actualiza §3.3 de mi spec con R1–R12 como [DECIDIDO, Andrés, 29-nov], la tabla de tareas (AN-3 ✅, agente Opus) y
   `docs/spec/PLAN.md`; `documentador` actualiza `docs/MEMORIA.md`.
4. Borrador del PR con `.github/pull_request_template.md` y hueco para la «Explicación del autor» (la escribo yo). **Espera mi
   orden para el push y el PR.**
5. Commits pequeños y frecuentes en `dev/andres`, en español.

---

## Respuestas de Andrés a las preguntas del orquestador (modo plan, 2026-11-29)

La pregunta va resumida; la respuesta es la opción que Andrés eligió, literal. B1 a B4 venían en una tanda y B5 a B7 en otra.

| | Pregunta (resumen) | Respuesta literal |
|---|---|---|
| B1 | ¿Cómo iniciamos k (dispersión de la binomial negativa)? Desde 0,69 no se activa la parada temprana | Por ruta, desde train (Recomendado) |
| B2 | Ventana sin ningún valor observado: ¿error (R3) o respaldo? La prueba de 35 días de AN-1 exige pronosticar | Respaldo con la media de train |
| B3 | ¿Nombres de config del prompt o del núcleo §4.1? | Los del núcleo (Recomendado) |
| B4 | ¿Qué significa `epoca_parada`? | Dos campos, como M3 (Recomendado) |
| B5 | Primer origen: R4 (+ L − 1) o el texto literal de la regla 3 (+ L) | R4: + L − 1, 459 ventanas (Recomendado) |
| B6 | Prueba de sobreajuste: la NLL tiene un piso | Medir el error (Recomendado) |
| B7 | Cuantil negativo al pronosticar | Recortar en 0 al pronosticar (Recomendado) |
| B8 | ¿El weight_decay afecta también a k? (pregunta posterior a las revisiones, 29-nov) | Excluir k (Recomendado) |
