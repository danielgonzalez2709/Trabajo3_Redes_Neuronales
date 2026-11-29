# Spec de Andrés — M1: redes neuronales, evaluación y valor del pronóstico

| | |
|---|---|
| Responsable | **Andrés** |
| Rama | `dev/andres` |
| Archivos propios | `src/m1_demanda/{evaluacion,perdidas,redes,hpo,experimento}.py`, `configs/m1/{base,demo,hpo,evaluacion}.yaml`, `src/m1_demanda/README_evaluacion.md`, `tests/test_{evaluacion,perdidas,fuga}_m1.py`, `results/data/m1/`, `models/m1/`, `src/viz/figs_m1_redes.py`, `notebooks/02_m1_redes.py`, exportación de pronósticos a `app/public/model/m1/`, blog: redes de M1 y fundamentación de M1, cacería (consolidación) |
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
  prueba: del 26 al 31-dic-2023 lo pronostica un solo origen).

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

### 3.3 Redes (AN-3) [PROPUESTO]
- **Modelo global** (una red para todas las rutas, con embedding de ruta) como opción principal; justificar contra por ruta
  con datos (pocas series, ~cientos de días cada una).
- MLP sobre ventana de rezagos + calendario del día objetivo; LSTM o GRU sobre la ventana; salida directa multihorizonte (30).
- Normalización por ruta ajustada solo con train.

### 3.4 Búsqueda y semillas (AN-4, AN-5)
Optuna TPE, semilla fija; presupuesto declarado (núcleo §6): MLP 25 y secuencial 25 ensayos [PROPUESTO]. Configuración final con
30 semillas; `summary.json`, `semillas/`, `curvas/`, `arquitectura/` según §5.9. Demo en `configs/m1/demo.yaml` < 2 min en CPU.

### 3.5 Valor del pronóstico (AN-7)
Para cada opción (punto, P90) y cada modelo (mejor red, mejor referencia): pasajeros sin atender = Σ max(0, y − capacidad
ofrecida) y vehículos-día sobrantes, usando `dimensionar()` de Camila. Curva de costo total vs. razón costo_corto/costo_sobra.

## 4. Tareas
| ID | Tarea | Fecha | Agente (modelo) | + Verificador | Aceptación | Estado |
|---|---|---|---|---|---|---|
| AN-1 | Partición, origen rodante y métricas (§3.1) | mar 24–mié 25 | implementador-experto (Opus) 🧠 | auditor-fugas (Opus) | Métricas contra cálculo a mano; `test_fuga_m1.py` en verde | ✅ (29-nov) |
| AN-2 | Pérdidas Poisson y pinball (§3.2) | mié 25 | implementador-experto (Opus) 🧠 | verificador-matematico (Opus) | Gradientes vs. diferencias finitas; cuantiles sin cruce | ✅ (29-nov) |
| AN-3 | MLP y red secuencial (§3.3) | mié 25–jue 26 | implementador (Sonnet) | revisor-spec (Sonnet) | Entrenan sobre sintéticos; parámetros desde config | ⬜ |
| AN-4 | Búsqueda Optuna | jue 26 | analista-experimentos (Sonnet) | revisor-spec (Sonnet) | `hpo_ensayos.json` con presupuesto y tiempo | ⬜ |
| AN-5 | 30 semillas + pronósticos de test | vie 27 (noche)–sáb 28, 12 m. | analista-experimentos (Sonnet) | auditor-fugas (Opus) | 30 archivos por red; `pred_test_*.parquet` según §5.3 | ⬜ |
| AN-6 | Figuras de redes de M1 | sáb 28 | implementador (Sonnet) | auditor-entregables (Haiku) | Figuras mínimas de M1 y comunes por red | ⬜ |
| AN-7 | Negocio 3: valor del pronóstico (§3.5) | sáb 28 | analista-experimentos (Sonnet) | verificador-matematico (Opus) | Tabla punto vs. P90 × red vs. referencia; curva de costo | ⬜ |
| AN-8 | Exportación a la app + demo + notebook 02 | sáb 28–dom 29 | implementador (Sonnet) | auditor-reproducibilidad (Haiku) | Demo < 2 min; JSON según contrato | ⬜ |
| AN-9 | Blog: redes de M1 y fundamentación de M1 (incluye las aclaraciones de A7) | dom 29, 8 p. m. | redactor-tecnico (Sonnet) | verificador-matematico (Opus) | Ecuaciones LSTM/GRU, derivaciones, definiciones | ⬜ |
| AN-10 | Cacería consolidada | dom 29–lun 30 | cazador-alucinaciones (Opus) | — | ≥ 5 hallazgos, ≥ 3 categorías, ≥ 1 por módulo, plantilla de 6 puntos | ⬜ |

## 5. Puntos calientes de alucinación
- MASE con la escala equivocada (escala en test en vez de train, o ingenuo no estacional).
- Pérdida pinball con el signo o el peso invertido; «la pinball es la NLL de una normal».
- Fuga por normalizar con toda la serie o por usar rezagos dentro del horizonte (h > 1 con rezagos que aún no se conocen).
- Ecuaciones de LSTM/GRU con compuertas intercambiadas.
- «La LSTM siempre supera a SARIMA» u otras afirmaciones sin evidencia.

## 6. Definición de terminado
Mis tareas ✅; comparación justa completa en `summary.json`; negocio 3 respondido; cacería consolidada; ≥ 1 hallazgo propio;
video individual grabado.
