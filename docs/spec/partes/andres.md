# Spec de Andrés — M1: redes neuronales, evaluación y valor del pronóstico

| | |
|---|---|
| Responsable | **Andrés** |
| Rama | `dev/andres` |
| Archivos propios | `src/m1_demanda/{evaluacion,perdidas,ventanas,redes,hpo,experimento}.py`, `configs/m1/{base,demo,hpo,hpo_demo,evaluacion,experimento,red_mlp,red_secuencial}.yaml`, `src/m1_demanda/README_{evaluacion,redes}.md`, `tests/test_{evaluacion,perdidas,fuga,ventanas,redes,hpo,experimento}_m1.py`, `results/data/m1/`, `models/m1/`, `src/viz/figs_m1_redes.py`, `notebooks/02_m1_redes.py`, exportación de pronósticos a `app/public/model/m1/`, blog: redes de M1 y fundamentación de M1, cacería (consolidación) |
| Lee del núcleo | §0, §1.2, §3, §4.1, §5.1–§5.4, §5.9, §5.10, §6, §9. **Anexo:** M1 tareas 1, 6, 7, 8; negocio 3; fundamentación y figuras de M1; Regla de comparación justa; Discusión; Cacería |
| Arranque | Desde el martes con la serie sintética (§5.11); al llegar las reales (mié 25, 2 p. m.) solo cambia `datos.ruta` |

## 1. Lo que pide el enunciado (de lo mío)
- Tarea 6: **MLP con ventanas de rezagos** y **al menos una arquitectura secuencial** (LSTM, GRU o CNN 1D); optimizar ventana,
  capas, unidades, regularización, optimizador y tasa de aprendizaje; justificar el método de búsqueda y **global vs. por ruta**.
- Tarea 7: pérdida justificada por la naturaleza de **conteo**; además del punto, **al menos un cuantil alto (P90)**.
- Tarea 8: particiones temporales, **origen rodante** a 30 días; MAE, RMSE, MASE por ruta y agregados; error por horizonte
  (1–7, 8–14, 15–30); cobertura y pérdida cuantílica; pronóstico vs. real con **al menos una temporada alta en prueba**.
- Negocio 3: punto vs. cuantil alto; pasajeros sin atender y vehículos-día sobrantes con la mejor red y el mejor modelo de
  referencia; cómo cambia la decisión según el costo relativo; ¿justifica la red su complejidad?
- Fundamentación: ecuaciones de la arquitectura secuencial; derivación de la pérdida de conteo y de la cuantílica desde un
  modelo probabilístico; definición de MASE, cobertura y pérdida cuantílica.
- Figuras: pronóstico vs. real con banda del cuantil; error por horizonte (días 1 a 30) por modelo; figuras comunes de cada red
  final (arquitectura, curvas con parada temprana, búsqueda, cajas de 30 semillas).
- Consolidar la Cacería de la alucinación (≥ 5 hallazgos, ≥ 3 categorías, ≥ 1 por módulo).

## 2. Consumo / Entrego
| Consumo | De | Cuándo |
|---|---|---|
| Serie sintética | Daniel | mar 24, mediodía |
| Series reales (§5.1) | Daniel | **mié 25, 2 p. m.** |
| Calendario (§5.2) | Camila | mié 25 |
| `dimensionar()` (§5.4) | Camila | jue 26 |
| Hallazgos de la cacería de todos | todos | dom 29, 8 p. m. |

| Entrego | A | Cuándo |
|---|---|---|
| Arnés `evaluar_origen_rodante` + métricas + partición temporal (§5.3) | Camila | **mié 25, noche** |
| Pronósticos de test con cuantiles (mejor red y mejor referencia) | Camila, Daniel | **sáb 28, mediodía** |
| Pronósticos de los próximos 30 días por ruta para la app | Daniel | sáb 28, noche |
| Activación, optimizador y regularización usados | Juan José | vie 27 |

## 3. Especificación

### 3.0 Datos reales (DA-3, aviso de Daniel, 24-nov)
Series de 2021-01-01 a 2023-12-31 (6 series: 11001↔76001, 11001↔15759, 52001↔52356). **Entrenar desde el 2021-06-01**
(`datos.inicio_entrenamiento`): mayo de 2021 está casi vacío. Los días `sin_registro` valen 0 pero no son demanda: enmascararlos
en la pérdida y en la escala de MASE, y no interpolarlos con valores futuros. Las marcas `anomalo` miran la serie completa:
nunca como variable de entrada. Ojo con el salto de nivel del tránsito en 11001-15759 desde nov-2022. Detalle en
`data/processed/m1/resumen_datos.json`.

### 3.1 Partición, origen rodante y métricas (AN-1) 🧠 [DECIDIDO, Andrés, 28-nov]
- **D1 Partición.** `inicio_entrenamiento` = 2021-06-01.
  - *Búsqueda:* entrenar con objetivos ≤ `fin_busqueda` = 2022-09-30; validar con orígenes cada 7 días anclados al final, el
    último 2022-12-01 (último objetivo 2022-12-31) y el primero ≥ 2022-09-30: 9 orígenes, 2022-10-06 … 2022-12-01. Incluye el
    inicio del fin de año 2022 y el cambio de régimen de 11001-15759.
  - *Modelo final:* se reentrena con objetivos ≤ `fin_entrenamiento` = 2022-12-31 (igual que Camila), con las épocas que eligió
    la validación.
  - *Prueba:* exactamente los 40 orígenes de Camila (2023-03-03 … 2023-12-01); `sha256_particion` coincide con
    `results/data/m1/referencia/presupuesto.json` (prueba).
  - Las entradas de un origen usan cualquier dato ≤ origen; lo prohibido es que un **objetivo** de entrenamiento caiga en
    validación o prueba.
  - [PROPUESTO, hablar con Camila; no se implementa] ampliar a **48** orígenes (primero 2023-01-06). El prompt decía 47, pero con
    47 el primero es 2023-01-13.
- **D2 Sin reentrenar por origen** (igual que las referencias): se ajusta una vez; en cada origen solo entra la historia ≤ origen.
- **D3 Máscara.** Los días `sin_registro` son NaN en `y` y quedan fuera de las métricas, las pérdidas y la escala de MASE. Los días
  `anomalo` **sí** se evalúan (núcleo §5.3, regla 2). Medido: desde 2021-06-01 hay 0 días `sin_registro` y 5 anómalos (2021-06-01
  en 11001-76001 y 76001-11001, en train; 2023-01-01 en 52356-52001, ni en train ni en prueba; 2023-05-21 y 22 en 15759-11001, en
  prueba). El código igual maneja y prueba los `sin_registro`.
  - *A1.* `ajustar()` recibe solo `ruta_id, fecha, pasajeros` + calendario: los `sin_registro` llegan como NaN en `pasajeros`, sin
    la columna (núcleo §5.3, regla 1).
  - *A5.* Los 2 días anómalos de train (2021-06-01) **sí** entran en la pérdida de entrenamiento: la única máscara es
    `sin_registro` (Camila también los usa y las marcas `anomalo` miran el futuro).
- **D4 Escala de MASE.** Media de |y_t − y_{t−7}| sobre los pares de train con ambos valores observados, por ruta, desde
  `inicio_entrenamiento`. Escala 0 o sin pares → error explícito.
  - *A2.* Se corta en `fin_busqueda` al evaluar la validación y en `fin_entrenamiento` al evaluar la prueba.
  - *`mase_12m`* (adopta la regla 5 del núcleo §5.3). *A4:* ventana cerrada, los dos valores del par dentro de los últimos 365
    días de train (358 pares).
- **D5 Agregación.** Por ruta y «TODAS». MAE, RMSE, pinball y cobertura agregados = sobre todas las filas juntas (MAE, RMSE y
  pinball en pasajeros); MASE agregada = promedio simple de las MASE por ruta. Por tramo (1–7, 8–14, 15–30), total y día a día
  (h = 1..30).
- **D6 Cobertura** unilateral: fracción de días con y ≤ q̂_q por cuantil (ideal q). Pinball por cuantil.

- **A6 `modelo.fin`** [DECIDIDO, Andrés, 29-nov]: el arnés exige que cada modelo declare hasta dónde entrenó y que coincida con la
  partición (núcleo §5.3, regla 6).
- **A7 Regla 0.9** [DECIDIDO, Andrés, 29-nov]: «conocible 30 días antes» se lee como «conocible en el origen del pronóstico», igual
  que Camila (CA-5). Para h < 30 admite datos fijados con menos de 30 días de antelación; medido: solo 3 días de vacaciones de
  52001 en train (2022-01-03..05). **Se declara en el blog** (AN-9, sección 04, junto con la poca evidencia del fin de año en
  prueba: del 25 al 31-dic-2023 (h = 24 a 30) lo pronostica un solo origen; corregido el 1-dic, antes decía 26 al 31).

Toda variable usada en el origen t se conoce en t (rezagos ≤ t; calendario sí, porque es conocible). `test_fuga_m1.py` lo prueba.

**Lista del auditor-fugas para AN-3/AN-4** [PROPUESTO; evidencia en `alucinaciones/evidencias/AN-1/`]: cada red en `FABRICAS` de
`test_fuga_m1.py` con perturbación en origen = `fin` de las dos fases (es lo único que detecta un `fin` mentiroso); `fin` inmutable y
usado para cortar las ventanas; prueba de caja blanca de las ventanas; nada anterior a 2021-06-01; rellenos solo con el pasado; `eval()` al
pronosticar; sin cachés globales ni lecturas de disco; una sola `Particion` desde la config; `pred_test_*` generados con el arnés, con su
`fin` anotado. AN-4: elegir solo con `metricas(..., fin_escala=fin_busqueda)` sobre los 9 orígenes; modelo final nuevo; huella
propia de la búsqueda (la de la partición no cubre `fin_busqueda` ni los orígenes de validación).

### 3.2 Pérdidas (AN-2) 🧠 [DECIDIDO, Andrés, 28-nov]
- **D7.** Poisson y binomial negativa (media μ, dispersión k, Var = μ + μ²/k) como NLL enmascaradas; pinball para
  q ∈ {0.5, 0.75, 0.9, 0.95}; cuantiles sin cruce por construcción (q0.5 = base; cada siguiente = anterior +
  softplus(incremento)). Poisson o binomial negativa se elige en la búsqueda, con la razón varianza/media condicional
  (`diagnostico_dispersion`) como evidencia.
  - *A3.* Razón de los residuos del ingenuo de 7 días = Var(y_t − y_{t−7}) / (2·media); Poisson ideal = 1 (el 2 supone
    independencia y la misma media en t y t−7).
- Derivaciones (NLL desde su pmf; pinball desde la Laplace asimétrica) verificadas por el `verificador-matematico` (gradiente vs.
  diferencias finitas).

### 3.3 Redes (AN-3) 🧠 [DECIDIDO, Andrés, 29-nov]
Prompt literal y respuestas: `alucinaciones/prompts/AN-3.md`. R1–R12 salen del prompt; B1–B7 las precisan y mandan donde difieren.
- **R1 Modelo global** para las 6 rutas con embedding de ruta: en la búsqueda cada ruta aporta 487 − 28 = 459 ventanas; una red por
  ruta tendría 459 ejemplos y la global, 2 754.
- **R2 Escala por ventana** = max(1, media de los observados de la ventana). Entradas = y/escala; μ = escala·softplus(z_μ). Entra
  además log(escala) estandarizado con media y desviación de las ventanas de entrenamiento. Idea: DeepAR, Salinas et al. (2020)
  `TODO(cita)` [VERIFICAR en JJ-9].
- **R3 Entrada.** L días (28) × 4 variables: y/escala, sin y cos de 2π·dow/7, `especial` (festivo ∨ puente ∨ semana_santa ∨
  fin_de_anio). Huecos: último observado anterior dentro de la ventana; si el primer día es NaN, la escala.
  - *B2.* Ventana sin ningún observado: al pronosticar, escala = max(1, media de train ≤ `fin` de la ruta) y relleno con ella (así
    la prueba de 35 días de AN-1 queda intacta); al entrenar se descarta.
- **R4 Ejemplos.** Uno por (ruta, origen t), t de `inicio_entrenamiento + L − 1` a `fin − 1`; objetivos y_{t+1..t+30}; los que caen
  después de `fin` o son `sin_registro` van enmascarados. `ajustar()` corta la serie en `fin` antes que nada.
  - *B5.* La regla 3 del núcleo §5.3 dice «2021-06-01 + longitud de ventana»; se usa + L − 1 porque la ventana incluye el día del
    origen (igual que la referencia). No entra nada anterior al 2021-06-01.
- **R5 Calendario del objetivo** (13 por h): día de la semana one-hot (7), `festivo`, `puente`, `semana_santa`, `jueves_viernes_santo`,
  `fin_de_anio` y la vacación del municipio de origen, anulada si su `_conocible_desde` es posterior al origen (= la referencia).
- **R6 Arquitectura.** Codificador (MLP sobre la ventana aplanada, o GRU/LSTM: último estado oculto de la última capa) +
  decodificador compartido por horizonte con `[c, embedding, log-escala, calendario_h, h/30]` → 5 salidas: z_μ, z_base, z_inc1..3. Cuantiles =
  escala·`cuantiles_monotonos`. k por ruta = softplus(θ_ruta). `punto` = μ (media), distinto de `q0.5` (cabeza de cuantiles). Idea:
  MQ-RNN, Wen et al. (2017) `TODO(cita)` [VERIFICAR].
  - *B1.* k inicial por ruta con train ≤ `fin`: k₀ = m² / (Var(y_t − y_{t−7})/2 − m), de Var = μ + μ²/k y A3; si el denominador es
    ≤ 0, `modelo.k_inicial_maximo`. θ sigue siendo aprendible. Motivo (medido): desde 0,69 Adam solo llega a 6,7 en 200 épocas y la
    parada temprana no se activa.
  - *B7.* Al pronosticar, cuantiles = max(0, q); no toca la pérdida.
- **R7 Pérdida** = NLL (binomial negativa por defecto, o Poisson completa) + `peso_cuantiles` (1,0, fijo) · pinball en unidades de escala.
- **R8 Entrenamiento.** Adam o SGD (momento 0,9), lr, weight decay, lote, dropout, recorte de gradiente y número fijo de épocas.
  - *B8.* El weight decay **no** se aplica a θ_ruta (k mide el ruido de los datos, no es un peso de la red). Medido: con 1e-4 y θ incluida,
    el equilibrio llevaría k a 18–25 en todas las rutas (`alucinaciones/evidencias/AN-3/mat_03_escalado_perdida_l2.txt`).
- **R9 La parada temprana no vive en `ajustar()`** sino en `curva_de_aprendizaje` (`fin` = `fin_busqueda`; orígenes diarios de validación
  de `fin_busqueda` a 2022-12-01; objetivos ≤ `fin_entrenamiento`). El modelo evaluado es una red nueva.
  - *B4.* `mejor_epoca` = la de menor pérdida de validación (con ella se reentrena); `epoca_parada` = última corrida (como M3).
- **R10 Reproducibilidad exacta:** mismo cfg y serie ⇒ pronóstico idéntico bit a bit; reentrenar `mejor_epoca` épocas reproduce la curva. Vale
  en la misma máquina y versión de torch: depende del número de hilos, que fija la config (`hilos: 1`; auditor-fugas, 29-nov).
- **R11 Nombres** `red_mlp`, `red_gru`, `red_lstm`. **R12 Archivos**: ver la cabecera.
- *B3.* Claves del núcleo §4.1: `modelo.tipo: mlp|gru|lstm`, `regularizacion.{dropout, weight_decay}`, `semillas.{base_seed, n}`.
  [PENDIENTE, AN-5/AN-8] `perdida.cuantil`.
- *B6.* Prueba de sobreajuste: MAE del punto y pinball bajan ≥ 50 % (la NLL tiene un piso que no depende de la red).
- **Declaración:** al planear se miraron en validación 4 configuraciones de un prototipo (MLP y GRU, k₀ = 0,69 y 30). Como la época se
  elige con la validación, la MASE de validación de las redes es optimista frente a las referencias; la comparación válida es la de prueba.

- **Resultados de validación (AN-3; 9 orígenes, `fin` = `fin_busqueda`, config por defecto, semilla 2026; `results/data/m1/redes/`):**

| Modelo | Parámetros | Mejor / parada | MASE | mase_12m | MAE | Cob. P90 | Curva + ajuste |
|---|---|---|---|---|---|---|---|
| Ingenuo estacional | — | — | 1,368 | 1,224 | 516,5 | 0,827 | — |
| Regresión con calendario | — | — | 1,221 | 1,087 | 457,7 | 0,785 | — |
| red_mlp 2×64 | 14 237 | 11 / 26 | 1,102 | 0,983 | 412,3 | 0,895 | 18 s |
| red_gru 1×32 | 5 469 | 23 / 38 | 1,067 | 0,953 | 405,4 | 0,883 | 55 s |

  El P90 agregado esconde un problema: en 11001-15759 (cambio de régimen de nov-2022) cubre 0,51 (MLP) y 0,50 (GRU), y en las otras cinco
  0,91–1,00. La regresión gana a las dos redes en 11001-76001 y en 52356-52001. La mejor época de la MLP pasó de 24 a 11 solo con otro orden de lotes: en AN-4 no elegir con una sola
  semilla diferencias pequeñas.
- **Para AN-4/AN-5 (auditor-fugas y verificador):** `particion_oficial(cfg)` al inicio; mismo `hilos` en todo, `n_jobs=1` en Optuna; entrenar y
  pronosticar solo por `ajustar`, `curva_de_aprendizaje` y `pronosticar`; huella propia de la búsqueda; `mejor_epoca` congelada antes de la
  prueba; la configuración ganadora en `FABRICAS`; cobertura por ruta y tramo. Con Poisson el recorte de gradiente actúa en el 100 % de
  los pasos (42 % con binomial negativa; medido antes de B8): declararlo al comparar familias. k casi no se mueve al entrenar (|k − k₀| ≤ 0,6).
- [PROPUESTO, pendiente de Andrés] presupuesto de AN-4: 25 + 25 ensayos caben (extrapolado: ~8 min MLP y ~23 min GRU por defecto; redes más
  grandes tardan más).

### 3.4 Búsqueda (AN-4) [DECIDIDO, Andrés, 29-nov]
Prompt literal y respuestas: `alucinaciones/prompts/AN-4.md`. S1–S12 salen del prompt; C1–C3 las precisan y mandan donde difieren.
- **S1 Método.** Optuna `TPESampler(seed=busqueda.semilla_sampler)` (2026), en memoria, `n_jobs=1`, sin podado (la NLL de Poisson y la de la
  binomial negativa no están en la misma escala). Los ensayos de arranque se leen del código instalado y van en `hpo_ensayos.json`.
  Bergstra et al. (2011) y Akiba et al. (2019): `TODO(cita)` [VERIFICAR].
- **S2 Dos estudios**, `mlp` y `secuencial` (GRU o LSTM es un hiperparámetro), 25 ensayos cada uno; una sola con `busqueda.familias`.
- **S3 Objetivo:** MASE «TODAS» de `metricas(..., fin_escala=fin_busqueda)` en los 9 orígenes de validación. No se elige con la pérdida.
- **S4** Todos los ensayos usan `semillas.base_seed` (2026).
- **S5 Reevaluación contra el ruido:** los 3 mejores de cada familia con 5 semillas (`run_id` 0..4), cada una con su curva y su
  `mejor_epoca`. Ganadora = menor MASE **media**. `run_id = 0` debe reproducir exactamente el ensayo. 25 + 15 entrenamientos por familia.
- **S6 Espacio** (`configs/m1/hpo.yaml`; rangos nuestros, no de la literatura). Común: ventana {14, 28, 56}, `dim_embedding` {2, 3, 4},
  `unidades_decodificador` {16, 32, 64}, dropout [0; 0,3], weight decay [1e-6; 1e-2] log, optimizador {adam, sgd} con lr
  condicional (adam [1e-4; 3e-3], sgd [1e-3; 1e-1], log), pérdida {binomial_negativa, poisson}. MLP: capas {1, 2, 3}, unidades
  {16, 32, 64, 128}. Secuencial: tipo {gru, lstm}, capas {1, 2}, unidades {16, 32, 64}. Lo demás, fijo en `base.yaml`.
- **S7 Ensayo fallido** (pérdida no finita u otra divergencia): se registra, cuenta en el presupuesto y nunca gana; cualquier otro error detiene.
- **S8 Sin fuga:** `particion_oficial` y una sola `Particion`; el resultado es idéntico si se altera o se borra todo lo posterior a
  `fin_entrenamiento` (prueba); la escala de MASE corta en `fin_busqueda`; configuración ganadora congelada antes de mirar la prueba. La búsqueda recibe la serie
  recortada en `fin_entrenamiento`. Qué cubre cada prueba: docstring de `hpo.py`; con datos reales y las dos familias lo auditó `auditor-fugas`
  (`alucinaciones/evidencias/AN-4/`).
- **S9 Huella propia** `busqueda_sha256`, además de las de partición, datos, calendario y espacio, versiones, hilos, device y código (`codigo_sha256`).
- **S10 Salida** `results/data/m1/hpo_ensayos.json` (núcleo §5.9); conserva la familia que no se corrió; parciales por ensayo.
- **S11** `configs/m1/red_{mlp,secuencial}.yaml` a mano desde las ganadoras, vigilados por una prueba; ganadoras en `FABRICAS`.
- **S12 Archivos:** ver la cabecera.
- *C1* (precisa S8 y S10): en AN-5 cada una de las 30 semillas corre su propia curva y usa su `mejor_epoca`; se congela la regla
  (`ganadora.regla_epocas`), no un número. *C2* (precisa S10): misma `busqueda_sha256` pero otros datos, espacio, hilos o versiones →
  error antes de entrenar. *C3*: las ayudas de `redes.py` que usa `hpo.py` pasan a ser públicas, sin cambiar cálculos.
- **Aviso:** la MASE de validación es optimista (la época y la configuración se eligen con esos días): ordena configuraciones, no se compara
  con las referencias.

- **Resultados (validación, 30-nov; `results/data/m1/hpo_ensayos.json`).** 25 + 25 ensayos y 15 + 15 reevaluaciones, 0 fallidos, ninguno agotó 200 épocas; 32 min (MLP) y
  97 min (secuencial). Reentrenar desde los YAML con la semilla 2026 reproduce exactamente los dos valores.

| Red (5 semillas) | Configuración | Parámetros | MASE media ± desv. | Sin `run_id` 0 | Mejor / peor | Cob. P90 | Cob. P50 |
|---|---|---|---|---|---|---|---|
| **MLP, ensayo 24** | 2×32, ventana 56, emb. 4, dec. 16, SGD 7,2e-3, dropout 0,184, NB | 9 203 | 1,104 ± 0,013 | 1,109 | 1,084 / 1,117 | 0,901 | 0,392 |
| MLP, ensayo 1 | 2×32, ventana 56, SGD 1,4e-2, NB | 10 115 | 1,107 ± 0,019 | 1,111 | 1,089 / 1,129 | 0,899 | — |
| MLP, ensayo 20 | 1×64, ventana 14, Adam 2,3e-4, NB | 5 085 | 1,118 ± 0,023 | 1,125 | 1,091 / 1,154 | 0,878 | — |
| **Secuencial, ensayo 24** | GRU 2×32, ventana 56, emb. 4, dec. 16, Adam 3,0e-3, dropout 0,288, Poisson | 10 931 | 1,065 ± 0,021 | 1,066 | 1,046 / 1,096 | 0,932 | 0,319 |
| Secuencial, ensayo 11 | GRU 2×64, ventana 28, Adam 2,8e-3, Poisson | 41 283 | 1,068 ± 0,039 | 1,070 | 1,008 / 1,107 | 0,870 | — |
| Secuencial, ensayo 23 | GRU 2×32, ventana 56, Adam 2,8e-3, Poisson | 11 843 | 1,124 ± 0,029 | 1,136 | 1,079 / 1,156 | 0,984 | — |
| Config de AN-3, MLP / GRU (a pedido de Andrés, fuera de la búsqueda) | 2×64 / 1×32 | 14 237 / 5 469 | 1,102 ± 0,019 / 1,096 ± 0,022 | 1,102 / 1,103 | 1,070–1,120 / 1,067–1,123 | 0,870 / 0,866 | — |

  - Las ganadoras superan a su segunda por 0,003, menos que el ruido entre semillas (3 de 5 semillas en las dos familias): son «las elegidas», no «las mejores». La MLP no mejoró a la
    de AN-3; la secuencial sí bajó (≈ 0,03).
  - **Bordes:** las dos en ventana 56, embedding 4 y decodificador 16; la secuencial además en 2 capas, lr 2,97e-3 (tope 3e-3) y dropout 0,288 (tope 0,3): el óptimo puede estar fuera.
    [DECIDIDO, Andrés, 30-nov, antes de mirar la prueba] no se amplía el espacio: se declara en el blog.
  - **Calibración:** en 11001-15759 el P90 cubre 0,52 (MLP) y 0,61 (GRU), y 0,95–1,00 en las otras cinco; el P50 agregado cubre 0,39 y 0,32 (debería ser 0,5). Poisson, Adam y GRU
    van confundidos en los ensayos: no se concluye cuál es mejor.
  - Configuraciones ya miradas en validación antes de la búsqueda: 4 del prototipo y 2 de AN-3.

### 3.4b Semillas y prueba (AN-5) 🧠 [DECIDIDO, Andrés, 30-nov]
Prompt literal y respuestas: `alucinaciones/prompts/AN-5.md`. T1–T10 salen del prompt; E1–E3 las precisan y mandan donde difieren.
- **T1** Una corrida = una semilla (`run_id` 0..29): curva hasta `fin_busqueda` → red **nueva** hasta `fin_entrenamiento` con su `mejor_epoca` → 40 orígenes de
  prueba → métricas con la escala hasta `fin_entrenamiento`. La época viene de una curva con 3 meses menos de datos: se declara en el blog.
- **T2** Redes = las dos ganadoras de AN-4 (`configs/m1/red_{mlp,secuencial}.yaml`); se puede correr una sola (`experimento.redes`).
- **T3** Guardas antes de entrenar: `hpo_ensayos.json` final y de la misma búsqueda (más datos, código, versiones, hilos y device), `red_*.yaml` = ganadora,
  partición oficial, `hilos: 1`. `run_id` 0..4 deben repetir la `mejor_epoca` de AN-4. **T3b** Una semilla que diverge queda `fallida` y no se reemplaza; si falla
  `run_id` 0 o más de 3 de 30, se detiene.
- **T4** `pred_test_<modelo>.parquet` = `run_id` 0 (la misma que se exporta a la app); las 30 en `semillas/pred/`.
- **T5** Mejor red para CA-6 y la app = menor MASE media de validación en AN-4, **sin mirar la prueba**. *E2:* se escribe en `mejor_red.json`, con commit antes de
  lanzar; `summary.json` lo copia.
- **T6** Salidas del núcleo §5.9 más `curvas/<modelo>_seed<k>.json` y `models/m1/<modelo>_seed<k>.pt` (pronosticar sin reentrenar).
- **T7** `summary.json` con las dos redes y las dos referencias: media, desviación (ddof = 1), mejor, peor y mediana; cuántas semillas ganan a la regresión.
  *E3:* el presupuesto de las referencias sale de `referencia/presupuesto.json` (0 configuraciones).
- **T8** Config `configs/m1/experimento.yaml` (no `base.yaml`, atada a AN-4) → cambio del núcleo §4.1 en PR propio. *E1:* modo en vivo (`experimento.redes: null`) para la
  demo y los cambios en vivo: entrena la red de la propia config, sin guardas de AN-4, solo en carpetas `*_demo` y con `oficial: false`. **T8b** Paralelismo por procesos
  (`experimento.run_ids`, `solo_resumen`), nunca subiendo hilos.
- **T9** Reanudación por semilla con la misma evidencia; con otra, error antes de empezar. **T10** Archivos: `experimento.py`, `test_experimento_m1.py` y configs de T8.

- **Resultados de prueba (30 semillas, 0 fallidas, 40 orígenes; `results/data/m1/summary.json`; media ± desviación muestral entre semillas):**

| Modelo | Parámetros | MASE [mejor; peor] | mase_12m | MAE | Cob. P50 / P90 / P95 | Pinball P90 / P95 | Semillas con MASE < regresión |
|---|---|---|---|---|---|---|---|
| red_gru (mejor red por validación) | 10 931 | 1,057 ± 0,045 [0,976; 1,146] | 0,985 | 407,5 | 0,340 / 0,968 / 0,998 | 123,6 / 112,2 | 24 de 30 |
| red_mlp | 9 203 | 1,056 ± 0,048 [0,976; 1,157] | 0,984 | 419,5 | 0,348 / 0,958 / 0,997 | 129,2 / 118,1 | 24 de 30 |
| Regresión con calendario | 102 | 1,099 | 1,030 | 440,8 | 0,475 / 0,877 / 0,939 | 109,6 / 69,1 | — |
| Ingenuo estacional | 0 | 1,357 | 1,276 | 547,7 | 0,533 / 0,871 / 0,934 | 137,3 / 85,8 | — |

  MASE por ruta (GRU / MLP / regresión): 11001-15759 1,482 / 1,737 / 1,630; 11001-76001 0,732 / 0,747 / 0,819; 15759-11001 1,124 / 1,135 / 1,395; 52001-52356 1,183 / 0,960 / 0,993;
  52356-52001 0,904 / 0,906 / 0,868; 76001-11001 0,914 / 0,852 / 0,891. Por tramo (GRU / MLP / regresión): 1–7 1,007 / 1,010 / 1,055; 8–14 1,030 / 1,038 / 1,082; 15–30 1,090 / 1,084 / 1,126.
  Sin las semillas 2026–2030: GRU 1,050 ± 0,042 y MLP 1,055 ± 0,049. Tiempo (suma de procesos): búsqueda 97 y 32 min; 30 semillas 119 y 21 min.
- **Lectura:** las redes superan a la regresión en MASE, MAE y RMSE en promedio (24 de 30 semillas o más); GRU y MLP empatan en MASE (la ventaja de validación, 1,065 frente a 1,104, no se repite).
  **En los cuantiles altos pierden frente a la regresión** (pinball P90: 6 de 30 semillas de la MLP y 0 de la GRU la superan; P95: 1 y 0): P90 y P95 quedan muy altos y anchos (q0,95 − q0,5: 2 570 MLP,
  2 472 GRU, 917 regresión) y el P50 queda bajo. Afecta a CA-6 y AN-7. La causa no se ha establecido. [DECIDIDO, Andrés, 30-nov] no se recalibra después de ver la prueba: los resultados quedan como están y el problema se declara.
  11001-15759: la GRU subestima 470 pasajeros por día de 4 092 (regresión: 552) y su P90 cubre 0,887; las redes y la regresión la subestiman en los 10 meses de prueba, el ingenuo en 7.
  `red_mlp` semilla 0 (la que sirve de `pred_test`) tiene el mejor pinball P95 de las 30 (63,7; media 118,1): no es representativa.
- **Verificado:** métricas recalculadas desde los 60 pronósticos y 60 `.pt` recargados con la serie truncada en cada origen (`alucinaciones/evidencias/AN-5/auditor_6_verificar_corrida.py`: SIN PROBLEMAS);
  cifras del analista recalculadas (`verificar_analista.py`).

### 3.5 Valor del pronóstico (AN-7) [DECIDIDO, Andrés, 1-dic]
Para cada opción (punto, P90) y cada modelo (mejor red, mejor referencia): pasajeros sin atender = Σ max(0, y − capacidad
ofrecida) y vehículos-día sobrantes, usando `dimensionar()` de Camila. Curva de costo total vs. razón costo_corto/costo_sobra.
Prompt literal y respuestas: `alucinaciones/prompts/AN-7.md`. Código `src/m1_demanda/valor_pronostico.py`
(`python -m src.m1_demanda.valor_pronostico --config configs/m1/valor_pronostico.yaml`, ≈ 7 min); salidas en `results/data/m1/valor_pronostico/`; texto del blog en `docs/aportes/valor_pronostico_m1.md`.
- **G1** mejor red = `mejor_red.json`; mejor referencia = regresión (sin búsqueda ni selección en validación); además P50, P75, P95, MLP e ingenuo. **G2–G3** 40 planes de 30 días (total, por plan, por tramo y el de
  2023-12-01); las fechas se repiten hasta en cinco planes.
- **G4 (aclaración de unidades)** B = Σ max(0, f·y − despachos · cap_ef · ρ_r), en pasajeros que suben en origen: es la fórmula «Σ max(0, y − capacidad)» de esta spec con las unidades puestas. A = sin ρ_r («sin silla»), dato aparte.
- **G5** sobrantes y faltantes por corredor y día con `flota_por_corredor` (una vez por corredor). **G6** costo = r·B + sobrantes; los faltantes no entran; r* exacto; si una opción domina no hay cruce; con r → 0 gana la de menos sobrantes.
- **G7** frontera con las 5 opciones de cada modelo. **G8** 30 semillas (ddof = 1). **G9** separar el costo de elegir la red del de mantenerla. **G10–G12** archivos propios; nada de Camila se modifica; `por_ruta.csv`.

| Promedio por plan | Sin atender (B) | Sin silla (A) | Sobrantes | Faltantes |
|---|---|---|---|---|
| GRU puntual (media de 30 semillas) | 15 820 | 63 | 242 | 411 |
| GRU P90 (media de 30 semillas) | 863 | 0 | 1 666 | 36 |
| Regresión puntual | 20 845 | 86 | 245 | 474 |
| Regresión P90 | 3 789 | 1 | 1 041 | 76 |

- r* punto→P90: regresión 0,047; GRU 0,095 (0,098 ± 0,021 por semilla). Opción más barata de la GRU: P75 para 0,037 < r < 0,212 y P90 para 0,212 < r < 2,19. Cada una con su mejor opción, la GRU cuesta menos en 30 de 30 semillas para r = 0,047, 0,1 y 1,
  pero en 22 de 30 en r ≈ 0,16: alrededor del P90 de la regresión la ventaja casi desaparece.
- Verificado: recálculos independientes del orquestador y del verificador-matematico (`alucinaciones/evidencias/AN-7/`). Si Camila cambia `operacion.yaml`, volver a correr (su SHA-256 está en `resumen.json`).

### 3.6 Exportación, demo y notebook (AN-8) [DECIDIDO, Andrés, 1-dic]
Prompt literal y respuestas: `alucinaciones/prompts/AN-8.md`. X1–X12 salen del prompt; F1–F4 los precisan y mandan donde difieren.
- **X1–X6 `pronosticos.json`:** de `pred_test_<modelo>.parquet` (semilla 0), filas con `origen == fecha_origen`; sin reentrenar ni torch; el modelo sale de `mejor_red.json`; `fecha_origen` =
  último origen de prueba (2023-12-01, horizonte 30); `historia` = 90 días sin `sin_registro`; lugares y regreso de `rutas.yaml`; floats sin redondear; datos inválidos → `ValueError`. Una prueba
  recarga el `.pt` y da lo mismo (rtol 1e-5). Guarda añadida: la huella del parquet es la de `semillas/<modelo>_seed0.json`.
- **X7 `aviso`** armado con cifras leídas. *F4:* dice que la semilla 0 de la GRU (MASE 1,116) se equivoca más que la regresión (1,099; media de 30 semillas 1,057) y que en Bogotá→Sogamoso su P90 cubre 0,723
  (puede faltar flota), aunque en conjunto P90 (0,933) y P95 (0,994) tienden a sobrar.
- **X8 Código:** `src/m1_demanda/exportar_pronosticos.py`; en `exportar.py` (Camila), lo mínimo: `main` escribe `pronosticos.json` y luego `operacion.json`, con su guarda de juguete intacta. *F1:* tres pruebas de
  `test_export_m1.py`. *F3:* constantes de módulo, sin tocar `operacion.yaml`. **X9** `exportes_a_temporal` redirige M1. **X10** pruebas (validadores de la app reproducidos en Python).
- **X11 Demos:** `demo.yaml` hereda `red_mlp.yaml` sin redefinir nada, con `semillas.n: 1`; `demo_gru.yaml` hereda `red_secuencial.yaml` con `max_epocas: 19` (elegido solo por tiempo). `tests/test_demo_m1.py`: las
  18 claves de X11d llegan de verdad al entrenamiento y una clave o valor inválido da error antes de entrenar. *F2:* sin `salida_temporal` en `00_sustentacion.yaml` (la carpeta de `correr_demo` no termina en `_demo`).
  Tiempos (CPU, 30-nov, `alucinaciones/evidencias/AN-8/tiempos_demo.txt`): MLP 72–77 s y MASE 1,0799 (= semilla 0 oficial); GRU 80–85 s; `modelo.unidades=64` 30–38 s; `modelo.tipo=gru` sobre `demo.yaml` 297 s sin tope (usar
  `demo_gru.yaml`). `operacion.cuantil` todavía no actúa en `run.py m1-operacion` (falta CA-6).
- **X12 Notebook 02** (`notebooks/02_m1_redes.py`, ≈ 75 s, 27 KB; ayudas en `notebooks_redes.py`); imprime también `regularizacion` (Andrés).
- **Avisado a Camila y Daniel:** archivos que cambiaron y que la semilla exportada no es la media. DA-6 (fórmula real en `app/lib/dimensionar.ts`) ya está en `main`, así que los parámetros reales no rompen
  `/demanda`. Daniel hizo que `correr_demo` acepte subcarpetas `_demo` (`salida_temporal` como dict): F2 ya no aplica. Queda en sus archivos: el texto del notebook 00 (aún dice «diminuta, 3 épocas, 2 semillas, 15 s»).

### 3.7 Figuras de las redes (AN-6) [DECIDIDO, Andrés, 1-dic]
Prompt literal y aclaraciones: `alucinaciones/prompts/AN-6.md`. F1–F13 salen del prompt; G1–G3 los precisan y mandan donde difieren. `src/viz/figs_m1_redes.py` solo lee `results/` (y demanda y calendario
procesados); no importa torch, no entrena ni recalcula métricas; cifras, mejor red y origen, leídos. Nunca lee `results/data/m1/redes/`. Pies listos para AN-9: `docs/aportes/figuras_m1_redes.md`.
- **F1** `m1_redes_pronostico_vs_real.png` (mejor red, semilla 0, último origen, 6 rutas, banda P50–P90, P95, regresión, `fin_de_anio` sombreado) · **F1b** `m1_redes_prueba_completa.png` (días 1–7 de los 40
  orígenes) · **F2** `m1_redes_error_horizonte.png` (los orígenes son todos viernes: h y día de la semana van juntos) · **F3** `m1_redes_arquitectura_{gru,mlp}.png` · **F4** `m1_redes_curvas_{gru,mlp}.png`
  (*G1:* la pérdida de validación usa 378 ejemplos con orígenes diarios, no los 9 orígenes) · **F5** `m1_redes_busqueda.png` · **F6** `m1_redes_cajas_semillas.png` (pinball del P90 peor que la regresión en 30 de 30
  semillas de la GRU y 24 de 30 de la MLP) · **F7** `m1_redes_mase_por_ruta.png` · **F11** `m1_redes_predichos_vs_observados.png` · **F13** `m1_redes_peores_pronosticos.png` (los tres son de Bogotá→Sogamoso).
- **F12** `python -m src.m1_demanda.sensibilidad_red` → `results/data/m1/sensibilidad_red.json` (recarga la GRU de la semilla 0; el base reproduce `pred_test` con diferencia 0) y `m1_redes_sensibilidad_calendario.png`.
  *G2:* las entradas de calendario se apagan solo en los 30 días futuros. Muestra lo que la red aprendió; no es causal. Añadido en la revisión: `dias_fuera_de_train` por escenario y ruta;
  con «sin vacaciones», 22 de 28 días (5 de 21 en Cali→Bogotá) son combinaciones que no existen en train (la red extrapola) y el pie lo dice.
- **F8** `tests/test_figs_m1_redes.py` y `tests/test_sensibilidad_red_m1.py`. **F9** las 13 PNG se miraron una por una. **F10** pies con cifras y su origen. *G3:* el núcleo no se toca en esta tarea.
- **Generar:** `python -c "from src.viz import figs_m1_redes as f; f.generar()"`; `run.py figures` también las genera, pero reescribe las de otros.

## 4. Tareas
| ID | Tarea | Fecha | Agente (modelo) | + Verificador | Aceptación | Estado |
|---|---|---|---|---|---|---|
| AN-1 | Partición, origen rodante y métricas (§3.1) | mar 24–mié 25 | implementador-experto (Opus) 🧠 | auditor-fugas (Opus) | Métricas contra cálculo a mano; `test_fuga_m1.py` en verde | ✅ (29-nov) |
| AN-2 | Pérdidas Poisson y pinball (§3.2) | mié 25 | implementador-experto (Opus) 🧠 | verificador-matematico (Opus) | Gradientes vs. diferencias finitas; cuantiles sin cruce | ✅ (29-nov) |
| AN-3 | MLP y red secuencial (§3.3) | mié 25–jue 26 | implementador-experto (Opus) 🧠 | auditor-fugas (Opus) + verificador-matematico (Opus) | Entrenan sobre sintéticos; parámetros desde config | ✅ (29-nov) |
| AN-4 | Búsqueda Optuna (§3.4) | dom 29 | implementador (Sonnet) + analista-experimentos (Sonnet) | revisor-spec (Sonnet) + auditor-fugas (Opus) | `hpo_ensayos.json` con presupuesto y tiempo | ✅ (30-nov) |
| AN-5 | 30 semillas + pronósticos de test (§3.4b) 🧠 | lun 30 | implementador-experto (Opus) + analista-experimentos (Sonnet) | auditor-fugas (Opus) | 30 archivos por red; `pred_test_*.parquet` según §5.3 | ✅ |
| AN-6 | Figuras de redes de M1 | sáb 28 | implementador (Sonnet) | auditor-entregables (Haiku) | Figuras mínimas de M1 y comunes por red | ✅ (1-dic) |
| AN-7 | Negocio 3: valor del pronóstico (§3.5) | sáb 28 | analista-experimentos (Sonnet) | verificador-matematico (Opus) | Tabla punto vs. P90 × red vs. referencia; curva de costo | ✅ |
| AN-8 | Exportación a la app + demo + notebook 02 | sáb 28–dom 29 | implementador (Sonnet) | auditor-reproducibilidad (Haiku) | Demo < 2 min; JSON según contrato | ✅ |
| AN-9 | Blog: redes de M1 y fundamentación de M1 (incluye las aclaraciones de A7) | dom 29, 8 p. m. | redactor-tecnico (Sonnet) | verificador-matematico (Opus) | Ecuaciones LSTM/GRU, derivaciones, definiciones | ✅ (1-dic). Pendiente de Daniel: la línea `--8<-- "secciones/anexos/E-m1-redes.md"` en `blog/docs/index.md` |
| AN-10 | Cacería consolidada | dom 29–lun 30 | cazador-alucinaciones (Opus) | — | ≥ 5 hallazgos, ≥ 3 categorías, ≥ 1 por módulo, plantilla de 6 puntos | ✅ (1-dic; 9 confirmados) |

## 5. Puntos calientes de alucinación
- MASE con la escala equivocada (escala en test en vez de train, o ingenuo no estacional).
- Pérdida pinball con el signo o el peso invertido; «la pinball es la NLL de una normal».
- Fuga por normalizar con toda la serie o por usar rezagos dentro del horizonte (h > 1 con rezagos que aún no se conocen).
- Ecuaciones de LSTM/GRU con compuertas intercambiadas.
- «La LSTM siempre supera a SARIMA» u otras afirmaciones sin evidencia.

## 6. Definición de terminado
Mis tareas ✅; comparación justa completa en `summary.json`; negocio 3 respondido; cacería consolidada; ≥ 1 hallazgo propio;
video individual grabado.
