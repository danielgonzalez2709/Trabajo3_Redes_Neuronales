# AN-1 y AN-2 — prompt literal de Andrés a la sesión principal (Opus 5.5), 2026-11-28

Hola claude, necesito que me ayudes en el desarrollo del arnés de evaluación, la implementación de las métricas y pérdidas de M1, es decir, vamos a trabajar AN-1 y AN-2, para esto he desarrollado un prompt completo que necesito que sigas, además de las instrucciones para ello, incluye decisiones que necesito institucionalizar en mi spec, así que también necesito que me ayudes con eso antes de empezar. Vamos a empezar con el modo plan, necesito que me preguntas que cosas debo precisar de mi prompt antes de empezar, posterior a mi clarificación, podremos empezar con el desarrollo 

Soy Andrés (M1: redes, evaluación y valor del pronóstico). Actúa como el **orquestador** de mi sesión según el
protocolo de `CLAUDE.md`. Vamos a cerrar **AN-1** (partición, origen rodante y métricas) y **AN-2** (pérdidas de
conteo y cuantílicas) de `docs/spec/partes/andres.md`. Soy principiante: explícame en español, con palabras simples,
cada decisión antes de tomarla y al cerrar cada paso.

## 0. Preparación (antes de escribir código)
1. Lee completos `docs/spec/SPEC.md` (incluido el Anexo), `docs/spec/partes/andres.md`, `docs/spec/partes/camila.md`
   y `docs/MEMORIA.md`. Lee también `src/m1_demanda/referencia.py`, `tests/test_referencia_m1.py`,
   `configs/m1/referencia.yaml`, `results/data/m1/eda/implicaciones.json` y `docs/investigacion/DA-3_auditoria_fugas.md`.
2. Mi rama `dev/andres` está atrasada (24-nov). Actualízala desde `main` con merge (no rebase, no force push).
   No hagas push hasta que yo lo diga. Nunca toques `main`.
3. Si algo de este prompt contradice el Spec o el código de Camila, **detente y pregúntame**; no lo resuelvas tú.

## 1. Contexto mínimo
- Datos: `data/processed/m1/demanda_diaria.parquet` (6 rutas, 2021-01-01 a 2023-12-31; columnas del núcleo §5.1) y
  `data/processed/m1/calendario.parquet` (núcleo §5.2).
- Camila (CA-5) ya tiene `IngenuoEstacional` y `RegresionCalendario`, que cumplen el protocolo `Pronosticador`
  (núcleo §5.3). Ajustan una vez con datos hasta `fin_entrenamiento` = 2022-12-31 y pronostican 40 orígenes
  semanales (2023-03-03 … 2023-12-01, `rejilla_origenes`). Ya escribieron `results/data/m1/pred_test_<modelo>.parquet`,
  pero **les faltan las métricas: eso lo entrega mi arnés**. No modifiques sus archivos; si algo de su código
  estorba, lo anotas y me lo dices para hablarlo con ella.
- Reglas contra fuga del núcleo §5.3 (1–5), regla 0.9 (solo información conocible 30 días antes) y CLAUDE.md
  (preprocesamiento ajustado solo con train).

## 2. Decisiones [DECIDIDO, Andrés, 28-nov] (definitivas: impleméntalas tal cual)
- **D1 Partición.** `inicio_entrenamiento` = 2021-06-01.
  - Búsqueda de hiperparámetros: entrenar con objetivos ≤ `fin_busqueda` = 2022-09-30 y validar con orígenes semanales
    anclados al final, cuyo último origen sea 2022-12-01 (último objetivo 2022-12-31) y el primero ≥ 2022-09-30. La
    validación incluye el inicio del fin de año 2022 y el cambio de régimen de 11001-15759.
  - Modelo final: se reentrena con objetivos ≤ `fin_entrenamiento` = 2022-12-31 (igual que Camila), con las épocas que
    eligió la validación.
  - Prueba: **exactamente** los 40 orígenes de Camila. Prueba de igualdad: la huella `sha256_particion` debe coincidir
    con la de `results/data/m1/referencia/presupuesto.json`.
  - Las entradas de un origen pueden usar cualquier dato ≤ origen (se conoce el día de la decisión); lo único prohibido
    es que un **objetivo** de entrenamiento caiga en validación o prueba.
  - Orígenes de prueba: se mantienen los 40 de Camila. Ampliar a 47 (primer origen 2023-01-06) queda como propuesta
    para hablar con ella; no lo implementes sin mi orden.
- **D2 Sin reentrenar por origen** (igual que las referencias): se ajusta una vez y en cada origen solo entra la
  historia ≤ origen.
- **D3 Máscara.** Los días `sin_registro` son NaN en `y` y quedan fuera de todas las métricas, de las pérdidas y de la
  escala de MASE. Los días `anomalo` **sí** se evalúan (§5.3, regla 2). Hecho medido: desde 2021-06-01 no hay ningún día
  `sin_registro` y solo hay 5 anómalos (2021-06-01 en 11001-76001 y 76001-11001; 2023-01-01 en 52356-52001; 2023-05-21 y
  2023-05-22 en 15759-11001). Aun así, el código debe manejar y probar los días `sin_registro` por si cambian los datos.
- **D4 Escala de MASE.** Es la media de |y_t − y_{t−7}| sobre los pares de train (desde `inicio_entrenamiento` hasta
  `fin_entrenamiento`) con ambos valores observados, por ruta. Variante adicional `mase_12m`, con la escala de los últimos
  365 días de train (§5.3, regla 5: la adopto). Si la escala es 0 o no hay pares, se lanza un error explícito.
- **D5 Agregación.** Por ruta y "TODAS". MAE, RMSE y pinball agregados = sobre todas las filas juntas (en pasajeros);
  MASE agregado = promedio simple de las MASE por ruta; cobertura agregada = sobre todas las filas. Por tramo
  (1–7, 8–14, 15–30), "total" y día a día (h = 1..30).
- **D6 Cobertura.** Es unilateral: fracción de días con y ≤ q̂_q, para cada cuantil (la ideal es q). La pinball se
  calcula para cada cuantil.
- **D7 Pérdidas.** Poisson y binomial negativa (media μ, dispersión k, Var = μ + μ²/k) como NLL enmascaradas; pinball
  para q ∈ {0.5, 0.75, 0.9, 0.95}; cuantiles sin cruce por construcción (q0.5 = base y cada siguiente = anterior +
  softplus(incremento)). La elección Poisson frente a binomial negativa se decide en la búsqueda (Hilo C), con la razón
  varianza/media condicional como evidencia (la calcula este hilo en `diagnostico_dispersion`).

## 3. Interfaz (lo que Camila y mis redes van a usar). Cada función es pura, pequeña y probada por separado.

`src/m1_demanda/evaluacion.py` (AN-1)
```python
@dataclass(frozen=True)
class Particion:
    inicio_entrenamiento: date; fin_busqueda: date; fin_entrenamiento: date
    origenes_validacion: tuple[date, ...]; origenes_prueba: tuple[date, ...]; horizonte: int
    def huella(self) -> str: ...            # SHA-256 compatible con referencia.sha256_particion (prueba)

def construir_particion(cfg: dict) -> Particion
def mascara_observada(serie: pd.DataFrame) -> pd.DataFrame        # ruta_id, fecha, y (NaN si sin_registro)
def escala_mase(y_train: np.ndarray, m: int = 7) -> float          # NaN-aware; error si 0 o sin pares
# métricas elementales (np.ndarray; NaN = día enmascarado, se ignora en el par)
def mae(y, yhat) -> float
def rmse(y, yhat) -> float
def mase(y, yhat, escala: float) -> float
def pinball(y, qhat, q: float) -> float                            # media de max(q·e, (q−1)·e), e = y − qhat
def cobertura(y, qhat) -> float                                    # media de (y <= qhat)
def cuantiles_cruzados(pred: pd.DataFrame) -> int                  # filas con q_i > q_j para i < j
def evaluar_origen_rodante(modelo, serie, calendario, origenes, horizonte=30,
                           cuantiles=(0.5, 0.75, 0.9, 0.95)) -> pd.DataFrame
    # llama ajustar() UNA vez con la lista blanca de §5.3 (+ sin_registro solo para máscara) y pronosticar() por origen;
    # devuelve el contrato de §5.3: origen, ruta_id, fecha, h, y, punto, q0.5, q0.75, q0.9, q0.95 (y = NaN si sin_registro);
    # valida fecha == origen + h, h ∈ 1..horizonte, todas las rutas, sin duplicados y sin cuantiles cruzados (error)
def metricas(pred: pd.DataFrame, serie: pd.DataFrame, particion: Particion) -> pd.DataFrame
    # tabla ordenada: modelo?, ruta_id ("TODAS" incluida), agrupacion ("tramo" | "h" | "total"), valor_agrupacion,
    # metrica (mae, rmse, mase, mase_12m, pinball_q*, cobertura_q*), valor, n_dias
def metricas_desde_archivo(ruta_parquet, serie, particion) -> pd.DataFrame   # para los pred_test ya escritos por Camila
def diagnostico_dispersion(serie, particion) -> pd.DataFrame       # var/media por ruta: (a) cruda y (b) de los residuos
                                                                   # del ingenuo de 7 días en train
def main(cfg) -> int   # python -m src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml [--set …]
```
Salidas: `results/data/m1/evaluacion/metricas_<modelo>.parquet`, `metricas_resumen.json` (por modelo: MAE, RMSE,
MASE, MASE_12m y cobertura/pinball por cuantil, agregadas y por ruta), `particion.json` (fechas + huella) y
`dispersion.json`. Imprime la config resuelta y el tiempo total (núcleo §4.1). Config nueva: `configs/m1/evaluacion.yaml`
(todo parámetro va ahí; nada fijo en el código).

`src/m1_demanda/perdidas.py` (AN-2, PyTorch; tensores con máscara booleana; reducción = media sobre lo observado)
```python
def nll_poisson(tasa, y, mascara=None, completa=False) -> Tensor          # tasa − y·log(tasa) [+ lgamma(y+1)]
def nll_binomial_negativa(media, dispersion, y, mascara=None) -> Tensor    # log-espacio, estable con y grande
def pinball(qhat, y, q: float, mascara=None) -> Tensor
def pinball_multiple(qhats, y, cuantiles, mascara=None) -> Tensor          # suma o media (documentar)
def cuantiles_monotonos(base, incrementos) -> Tensor                       # q0.5 = base; q_{i+1} = q_i + softplus(inc_i)
def tasa_positiva(z, escala=1.0) -> Tensor                                 # escala · softplus(z)
```

## 4. Pruebas primero (TDD). Mínimo 5 casos por función, con extremos y datos difíciles
Escribe las pruebas **antes** del código en `tests/test_evaluacion_m1.py`, `tests/test_perdidas_m1.py` y
`tests/test_fuga_m1.py`, con fixtures pequeños (como `tests/test_referencia_m1.py`) y sin internet. Como guía:
- `mae`/`rmse`: caso a mano; pronóstico perfecto = 0; desplazamiento constante c ⇒ MAE = RMSE = c; RMSE ≥ MAE; NaN
  ignorados; todo NaN ⇒ NaN o error (documentar); entradas de distinta longitud ⇒ error.
- `escala_mase`/`mase`: caso a mano; el ingenuo estacional evaluado en su propio train da MASE = 1; serie constante ⇒
  error; los días `sin_registro` no entran en la escala; la escala no cambia si se alteran datos de prueba.
- `pinball`: caso a mano; q = 0,5 ⇒ MAE/2; asimetría (quedarse corto con q = 0,9 pesa 9 veces más que pasarse); su
  mínimo sobre una rejilla de q̂ cae en el cuantil empírico; ≥ 0.
- `cobertura`: casos a mano; 0 y 1 en los extremos; empates y = q̂ cuentan como cubiertos; NaN ignorados.
- `construir_particion`: 40 orígenes de prueba = los de Camila (lista literal); huella igual a la de su `presupuesto.json`;
  ningún objetivo de búsqueda > `fin_busqueda`; ningún objetivo de validación > `fin_entrenamiento`; orígenes cada 7 días.
- `evaluar_origen_rodante`: contrato de columnas; `fecha == origen + h`; NaN en `y` donde hay `sin_registro`; un modelo
  de juguete (constante) da las métricas esperadas a mano; error si hay cuantiles cruzados.
- **`test_fuga_m1.py`:** (1) prueba de perturbación con los dos modelos de Camila y un modelo de juguete: alterar
  (×1000) todos los pasajeros con fecha > origen no cambia `pronosticar(origen)`; (2) a `ajustar()` solo llegan las
  columnas de la lista blanca (con un DataFrame espía); (3) alterar datos de prueba no cambia la escala de MASE.
- `perdidas`: Poisson y binomial negativa contra `scipy.stats.poisson.logpmf` / `nbinom.logpmf` (n = k, p = k/(k+μ));
  `torch.autograd.gradcheck` en float64; el mínimo de la NLL Poisson en λ está en la media de y; la binomial negativa
  tiende a la Poisson cuando k → ∞; y = 0 y y ≈ 8 000 sin NaN ni inf; la máscara elimina la contribución de los días
  enmascarados; `cuantiles_monotonos` nunca cruza ni con incrementos muy negativos; gradiente de pinball vs.
  diferencias finitas fuera del punto de quiebre.

## 5. Código limpio (para que yo pueda leer y explicar cualquier definición en la sustentación)
- **Una función = una fórmula o un paso.** Las métricas y pérdidas elementales no hacen nada más que su fórmula; las
  funciones grandes (`evaluar_origen_rodante`, `metricas`, `main`) solo combinan las pequeñas. Sin funciones de más de
  ~40 líneas.
- **Cada fórmula con su docstring en español:** la ecuación en texto (p. ej. `MASE = MAE / escala`,
  `escala = media |y_t − y_{t−7}|` en train), el significado de cada símbolo, sus unidades, qué hace con los NaN, qué
  errores lanza y la referencia de donde sale (`TODO(cita)` si no está verificada; nunca inventar una cita).
- **Nombres en español y explícitos** (`escala_mase`, `origenes_prueba`, `y_observado`), sin abreviaturas crípticas;
  tipos (*type hints*) en todas las firmas; constantes con nombre en vez de números mágicos (`PERIODO_ESTACIONAL = 7`).
- **Sin estado oculto:** funciones puras (misma entrada → misma salida, sin leer archivos ni variables globales); la
  lectura de archivos y la configuración solo en `main`. Todo parámetro desde `configs/m1/evaluacion.yaml`.
- **Errores explícitos** con mensajes que digan qué pasó y cómo arreglarlo (escala 0, cuantiles cruzados, fechas fuera
  de la serie), en vez de devolver números silenciosamente raros.
- **Pruebas legibles:** un archivo por módulo, nombres que digan el caso (`test_mase_del_ingenuo_en_train_es_uno`) y
  un comentario con el cálculo a mano cuando el número esperado no sea obvio.
- **Guía de lectura:** al final, escribe `src/m1_demanda/README_evaluacion.md` (≤ 1 página) con un mapa de qué función
  implementa qué fórmula, en qué línea, qué prueba la verifica, y un ejemplo de uso de 10 líneas. Debe permitirme
  responder «muéstrame dónde se calcula la MASE y cómo sabes que está bien» en menos de un minuto.
- El `revisor-calidad` revisa estos puntos de forma explícita.

## 6. Flujo de subagentes (CLAUDE.md, protocolo del orquestador)
1. Guarda **literal** cada prompt antes de enviarlo: `alucinaciones/prompts/AN-1a.md`, `AN-2a.md`, etc. (también este).
2. AN-1 → `implementador-experto` (🧠) → `revisor-spec` → `revisor-calidad` → **`auditor-fugas`**.
3. AN-2 → `implementador-experto` (🧠) → `revisor-spec` → `revisor-calidad` → **`verificador-matematico`** (derivación
   de la NLL Poisson y binomial negativa desde su pmf y de la pinball desde la Laplace asimétrica; gradientes vs.
   diferencias finitas).
4. Contexto de cada subagente según el núcleo §10.2: solo §0, §3, §4.1, §5.1–§5.3, §6, mi §3.0–§3.2, el Anexo de M1
   (tareas 7 y 8, fundamentación) y esta interfaz. Nada de otros módulos.
5. Cualquier error que detecte un revisor o verificador sobre lo que generó otro agente (fórmula, signo, fuga, cita)
   → candidato en `alucinaciones/registro.md`, con evidencia en `alucinaciones/evidencias/AN-1/` o `AN-2/`. Anota en
   particular si alguien intercambia el signo o el peso de la pinball, usa la escala de MASE con test o escribe mal la
   pmf de la binomial negativa.

## 7. Cierre
1. Corre `metricas_desde_archivo` sobre los dos `pred_test` de Camila y muéstrame la tabla agregada y por tramo,
   además de `dispersion.json`. Explícame en 5 líneas qué significan.
2. Actualiza el estado de AN-1/AN-2 en `docs/spec/partes/andres.md` (marca las decisiones D1–D7 como
   [DECIDIDO, Andrés, 28-nov]) y en `docs/spec/PLAN.md`; `documentador` actualiza `docs/MEMORIA.md`.
3. Escribe el borrador del PR con `.github/pull_request_template.md` y déjame un hueco para la «Explicación del autor»
   (la escribo yo). **Espera mi orden para el push y el PR.**
4. Redacta un aviso corto para Camila: cómo llamar `evaluar_origen_rodante` / `metricas_desde_archivo` y qué devuelve
   cada columna (para que cierre CA-5).
5. Commits pequeños y frecuentes en `dev/andres`, en español.

---

# Aclaraciones previas (AskUserQuestion, modo plan, 2026-11-28)

Preguntas del orquestador (resumidas) y opción elegida por Andrés (literal):
1. ¿Qué recibe ajustar()? (el prompt pasa `sin_registro`; núcleo §5.3 regla 1 lo prohíbe) → «NaN en pasajeros, sin columna (Recomendado)»
2. ¿Escala de MASE al evaluar la validación? → «Hasta fin_busqueda (Recomendado)»
3. ¿Cómo se reporta la dispersión de los residuos del ingenuo de 7 días? → «Var(e)/(2·media), ideal 1 (Recomendado)»
4. ¿mase_12m usa pares con y_{t−7} en dic-2021? → «Ventana cerrada: 358 pares (Recomendado)»

Un segundo bloque (anómalos en la pérdida de entrenamiento, cambio del núcleo, reutilizar funciones de `referencia.py`, pausas) quedó
SIN respuesta. El plan con la opción prudente de cada uno (B1–B4) fue aprobado por Andrés después.

## Respuesta posterior de Andrés (literal, 2026-11-28)
«sí, deja los dos días anómalos en la pérdida.» → A5 en `andres.md` §3.1 (cierra B1).

## Respuesta de Andrés al cierre de AN-1 (literal, 2026-11-29)
«1. Sí, empecemos con AN-2, 2. Estoy de acuerdo, modifica el contrato para añadir modelo.fin, es super importante esa validación 3. Estoy
de acuerdo y debemos hacer esa aclaración en el blog también, 4. Es un buen candidato, añadelo con este comentario: "Lo detectó el subagente
auditor-fugas al revisar AN-1; yo lo verifiqué corriendo la prueba de evidencia.", explicame como correr la prueba de evidencia, también es
posible que lo pueda cambiar o añadir otro según considere, asi que dejamelo como pendiente a confirmar de forma definitiva»

## Respuesta de Andrés al cierre de AN-2 (literal, 2026-11-29; se omite la salida del TypeError pegada)
«1. Primero necesito que me expliques que hiciste en AN-1 y AN-2, luego yo te explico con mis propias palabras, revisas si efectivamente
estoy entendiendo, me ayudas a mejorar mi redacción, consolidamos mis explicaciones. Una vez tengas mis explicaciones validadas y correctas,
hacemos el cierre 2. Lamentablemente me sigue dando […] ese error 3. Dejémoslos así, no hay mucho problema siempre y cuando la interfaz lo
comunique correctamente 4. Añadamoslo como código, aunque necesito que me expliques más a fondo esta alucinación para la cacería»
