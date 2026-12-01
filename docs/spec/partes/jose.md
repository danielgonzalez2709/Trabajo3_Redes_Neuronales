# Spec de José — M2: conducción distractiva

| | |
|---|---|
| Responsable | **José** |
| Rama | `dev/jose` |
| Archivos propios | `src/m2_conduccion/`, `configs/m2/`, `data/processed/m2/`, `data/fuentes.md` (M2), `results/data/m2/`, `models/m2/`, `src/viz/figs_m2.py`, `notebooks/04_m2.py`, `app/public/model/m2/`, blog: M2 completo |
| Lee del núcleo | §0, §1.2, §3, §4.1, §5.5, §5.6, §5.9, §5.10, §5.12, §6. **Anexo:** M2 completo; Regla de comparación justa; Discusión; figuras comunes |
| Dependencias | **Ninguna para avanzar.** Entregas a Daniel (app), a Juan José (lista de activaciones/optimizador/regularización) y al blog |

## 1. Lo que pide el enunciado
- Datos: imágenes por clase y resolución; cómo se construyó el conjunto según el artículo, **incluido el aumento previo**.
- Tareas 1–7: caso de uso (quién recibe la alerta, cuándo, qué acción, restricciones de cámara, cómputo y latencia);
  descriptivo (balance, iluminación, ángulo, tipo de vehículo, duplicados y casi duplicados, hipótesis de clases difíciles);
  **partición sin fuga demostrada**; logística multinomial sobre características congeladas; CNN propia y ajuste fino con
  búsqueda justificada; exactitud, F1 macro, precisión y sensibilidad por clase, matriz de confusión, 10 aciertos y 10 errores
  explicados; Grad-CAM (u otro método citado).
- Negocio: política de alertas (agrupación, umbral, falsas alarmas y no detectadas por 1.000 imágenes, costo relativo),
  generalización a una flota colombiana y cómo validarla, medidas preventivas.
- Fundamentación: convolución, pooling, normalización por lotes; softmax y entropía cruzada desde la verosimilitud
  multinomial; ajuste fino y aumentos usados; métricas y método de interpretabilidad.
- Figuras mínimas del módulo y comunes por red final.

## 2. Consumo / Entrego
| Entrego | A | Cuándo |
|---|---|---|
| Ficha y descriptivo (plantilla §5.12) | blog | mié 25 |
| Partición sin fuga + `test_fuga_m2.py` | todos (es evidencia) | mié 25, noche |
| Activación, optimizador y regularización usados | Juan José | vie 27 |
| `modelo.onnx` + `meta.json` con casos de paridad (§5.6) | Daniel | **sáb 28, noche** |
| Sección del blog de M2 | Daniel | dom 29, 8 p. m. |

## 3. Especificación

### 3.0 Contrato con la app (aviso de Daniel, 24-nov, DA-5)
La app ya corre un ONNX de juguete con la forma de tu modelo (`app/public/model/m2/`). Para exportar el real (JO-9) sigue el
núcleo §5.6 y valida tu `meta.json` con `app/lib/contratos.ts`. **Importante para entrenar:** el preprocesado de la app es
fijo — redimensionar **estirando** con interpolación **bilineal** (como PIL `Image.BILINEAR`), RGB, escala 0–1 y luego
media/desviación. Entrena y evalúa con ese mismo preprocesado. Salidas del ONNX: `logits` (5) y `mapas` (última
convolución); cabeza GAP + lineal (sus pesos van en `pesos_cabeza` y `sesgo_cabeza`). Referencia: `scripts/generar_juguetes_app.py`.

**CAM ≡ Grad-CAM en la app (DA-7, verificado el 26-nov con el juguete).** Para que la equivalencia valga con tu modelo real:
(1) la salida `mapas` del ONNX es exactamente el tensor al que se aplica el GAP (si hay BN o ReLU al final, exporta su
salida); (2) la cabeza es solo GAP (media) + una única `nn.Linear` sobre los logits previos al softmax; (3) `pesos_cabeza` =
`cabeza.weight` (clases × canales, filas en el orden de `clases`) y `sesgo_cabeza` = `cabeza.bias`; (4) en cada caso de
paridad `logits ≈ W·mean(mapas) + b` (atol 1e-4); (5) forma NCHW `[1, C, H, W]` con C = columnas de W, exportado en `eval()`;
(6) repite con tu modelo la prueba `test_m2_cam_coincide_con_grad_cam` de `tests/test_juguetes_app.py` (gradiente constante =
w/(H·W) y H·W·Grad-CAM = ReLU(CAM)).

### 3.1 Datos y descriptivo (JO-1, JO-2)
Descarga desde Mendeley (DOI 10.17632/mzb4b6dff3.1) [VERIFICAR estructura de carpetas y conteos]; lectura del artículo de Data in
Brief (DOI 10.1016/j.dib.2025.111529) con `investigador-fuentes`. Imágenes redimensionadas y comprimidas en el repo (§5.5).
Plantilla común §5.12 completa; sección 4 con iluminación (brillo medio), ángulo y tipo de vehículo (si la fuente lo
etiqueta [VERIFICAR]; si no, muestra anotada a mano y declarada).

**[DECIDIDO, José, 27-nov] (JO-1).** Fuente medida: un .zip de Mendeley (SHA-256 `427fec9d…af41c8c`, 2 556 850 881 B) con 7 286
imágenes en 5 carpetas (`other_activities`, `safe_driving`, `talking_phone`, `texting_phone`, `turning`); 10 ilegibles; la fuente
**no** etiqueta tipo de vehículo, iluminación ni ángulo (`docs/investigacion/JO-1_fuentes_m2.md`, F-42). Decisiones:
- D1. Se versionan las **7 276 imágenes legibles** procesadas en `data/processed/m2/imagenes/` (~112 MB): el Anexo exige los datos
  procesados en el repositorio. Los 10 ilegibles se excluyen y se registran en `results/data/m2/eda/calidad.csv`.
- D2. **224×224**, estirado, bilineal (PIL), RGB, **JPEG calidad 85**. La recompresión JPEG no existe en la app: diferencia
  medida y declarada en `ficha.json` (`conteos.diferencias_con_app`) y en el blog (limitación).
- D3. Se aplica la orientación EXIF antes de redimensionar (113 imágenes).
- D4. `ancho`/`alto` de `indice.csv` = dimensiones **originales** tras EXIF; sin `tipo_vehiculo` (la fuente no lo trae).
  Trazabilidad en `data/processed/m2/origen.csv`; huellas en `results/data/m2/eda/procesado.json`.
- D5. Ids `m2_NNNNN` por posición en el .zip (con huecos para los ilegibles); `n_variables` = 2 (imagen y clase).
- Pendiente de ética (JO-11): el `DATA USE AGREEMENT` del depósito en Zenodo prohíbe redistribuir y menciona rostros visibles,
  frente a CC BY 4.0 en Mendeley (C-6 de `JO-1_fuentes_m2.md`).

**[DECIDIDO, José, 28-nov] (JO-2).**
- D6. Ángulo y tipo de vehículo (la fuente no los etiqueta, F-42): muestra de 100 imágenes, 20 por clase, una por
  `grupo_duplicado` y sin grupos compartidos entre clases, semilla 2026 (`configs/m2/eda.yaml`, `muestra`).
- D7. Libro de códigos (`results/data/m2/eda/anotacion/libro_codigos.json`): `vehiculo` ∈ {bus, automovil, no_determinable};
  `angulo` ∈ {lateral, diagonal, frontal, no_determinable}, con los criterios del archivo.
- D8. Pre-anotación por IA (a ciegas respecto a la clase) revisada por José; la revisión no fue ciega a la clase (hojas
  agrupadas por clase). Las columnas `*_humano` de `muestra.csv` son la verdad del análisis; acuerdo y κ en `acuerdo.json`.
  Limitaciones declaradas en el blog: anclaje, sin segundo anotador, marginales no representativos, n = 100 exploratorio.
- D9. Partir `src/m2_conduccion/eda.py` (1 042 líneas) como M3 queda pospuesto (observación 1 de revisor-calidad).

**[PROPUESTO por el analista, pendiente de José]** chi² por permutación (20 000, semilla 2026 + run_id 2), V de Cramér sin
corrección, Fisher para contrastes 2×2 (uno de ellos, `safe_driving` × bus, post hoc y declarado), Brown-Forsythe para la
dispersión del brillo, luminancia BT.601; `TODO(cita)` para ε² de Kruskal-Wallis y para las pruebas.

Comando y salidas: `python run.py m2-eda --config configs/m2/eda.yaml` → `results/data/m2/eda/` (balance, resolución, brillo,
duplicados, `hipotesis.json` con H-M2-1…7, `anotacion/`) y figuras `blog/docs/figures/m2/{balance_clases,brillo_por_clase,
ejemplos_por_clase,cruces_clase_angulo_vehiculo}.png`.

### 3.2 Partición sin fuga (JO-3) 🧠
Hash perceptual (pHash/dHash) + similitud coseno de características de la red congelada → grafo de casi duplicados →
componentes conexas = `grupo_duplicado`. Partición estratificada **por grupo** (70/15/15). Umbrales justificados con ejemplos
visuales en la frontera. `test_fuga_m2.py`: ningún grupo en dos particiones y ningún par por debajo del umbral cruzado.

**[DECIDIDO, José, 27-nov] (JO-3).** Motivo: el artículo declara imágenes aumentadas guardadas junto a las originales sin decir
cuáles (F-36, C-4 de `JO-1_fuentes_m2.md`) y 178 conductores fotografiados durante 30 días (ráfagas casi iguales).
- D1. pHash de 64 bits (`imagehash`) de cada imagen **y de su espejo horizontal** (el artículo menciona volteos); distancia de
  Hamming = mínimo entre la imagen y el espejo de la otra. Se calcula sobre las 224×224 versionadas (reproducible sin el .zip).
- D2. Características de **ResNet-18 ImageNet** (torchvision) congelada, vector GAP de 512, similitud coseno. Los pesos se bajan
  una sola vez con un script que verifica su huella; los experimentos corren sin internet. Las características quedan en caché
  (no versionada) y JO-4 las reutiliza.
- D3. Arista si Hamming ≤ umbral **o** coseno ≥ umbral; grupos = componentes conexas. Umbrales en la config, propuestos con la
  distribución y una figura de pares en la frontera, aprobados por José. Si un grupo supera el **15 %** de las imágenes se
  detiene y se decide con José.
- D4. 70/15/15 por grupo, estratificada por clase, semilla en la config, huella SHA-256 en `results/data/m2/particion/resumen.json`.
  Casi duplicados de clases distintas no se corrigen: se registran como hallazgo de datos (misma escena, otra acción: el mismo
  conductor segundos después; revisado a ojo en la figura de la frontera, no son etiquetas mal puestas).
- D5. Limitación declarada: no se elimina la fuga por identidad del conductor (la fuente no trae id de conductor); va al blog.

**[DECIDIDO, José, 28-nov] (JO-3, tras la figura de la frontera).**
- D6. Umbrales `umbral_hamming` = 2 y `umbral_coseno` = 0,95: los más permisivos (los que agrupan más) que no superan la guarda del 15 % (con 4 / 0,94
  el grupo mayor llega a 35,8 % / 28,6 % por encadenamiento). Los pares justo fuera siguen siendo el mismo conductor (D5).
- D7. Estratificación por el **conteo de clases de cada grupo** (no por su clase mayoritaria), para que cada clase quede en 70/15/15.
- D8. `particion.semilla` = 2026 (la misma de M3).
- D9. (Tras auditor-fugas.) Arista adicional por **marca de tiempo de la cámara** (nombre original `IMG_AAAAMMDD_HHMMSSmmm` en
  `origen.csv`, 404 fotos): dos fotos a ≤ 10 s se unen. Es metadato, no la clase. Se mantiene la guarda del 15 %. Lo que queda se
  declara con cifras en el blog: ráfagas sin marca de tiempo por debajo de los umbrales y el mismo conductor en otra pose (D5);
  la protección contra rotaciones y recortes del rango del artículo es empírica (búsqueda con variantes), no propia del criterio.
  Ampliación (José, 28-nov): la misma regla de ≤ 10 s se aplica a los otros dos formatos de nombre con hora que registra JO-1
  (`PATRONES_NOMBRE` de `datos.py`: 183 PNG `AAAA-MM-DDhh-mm-ss` y 11 `photo_AAAA-MM-DD_hh-mm-ss`, resolución de segundos).

### 3.3 Modelos (JO-4, JO-5, JO-6) [DECIDIDO]
- Referencia: características de una red preentrenada **congelada** (en caché) + regresión logística multinomial (C con búsqueda
  pequeña, contada en el presupuesto).
  **[DECIDIDO, sesión principal por delegación de José, 29-nov] (JO-4).**
  - D1. Características = vector GAP de 512 de **ResNet-18 ImageNet congelada** de la caché de JO-3
    (`data/processed/m2/cache/caracteristicas_resnet18.npz`), validada con `cache_valida` (ids, huella de imágenes, SHA-256 de
    pesos, red, media, desviación); si no vale, se recalcula sin internet con los pesos locales. Mismas imágenes 224×224 y
    normalización de ImageNet que usarán las redes (mismo preprocesamiento, §6).
  - D2. `StandardScaler` ajustado **solo con train** + `LogisticRegression` multinomial (lbfgs, L2), `max_iter` en la config,
    `class_weight` = ninguno (razón de balance 1,42, JO-2). Se registra si convergió.
  - D3. Búsqueda: rejilla de C = 10^-4 … 10^2 (7 valores, log), criterio **F1 macro en validación** (empate → C menor, más
    regularizado). `n_configuraciones_busqueda` = 7.
    **Corrección (sesión principal, 29-nov):** con esa rejilla el mejor C (10^-4) cayó en el borde inferior y el F1 de
    validación bajaba al subir C, así que la búsqueda no encerraba el óptimo. La rejilla pasa a C = 10^-7 … 10^2 (10 valores,
    log); `n_configuraciones_busqueda` = 10 (se reportan los 10). Si el mejor vuelve a quedar en un borde, se declara.
  - D4. Modelo final reajustado **solo con train** con el C elegido (misma regla que las redes: validación solo para elegir);
    una sola evaluación en prueba. Es determinista: una corrida (`n_corridas` = 1, desviación 0), declarado; las 30 semillas
    son para las redes (§6).
  - D5. `n_parametros` = entrenables de la logística (5 × 512 + 5); los de la ResNet-18 congelada (sin `fc`) y las 2 × 512
    estadísticas del escalador se reportan aparte. Tiempo: búsqueda + ajuste final medido, y extracción de características
    (tiempo medido de JO-3) aparte; `tiempo_total_s` = suma.
  - D6. Comando `python run.py m2 --config configs/m2/referencia.yaml` (`etapa: referencia`; JO-6 extiende `experimento.py`).
    Salidas: `results/data/m2/summary.json` (clave `logistica`, sin borrar otros modelos), `results/data/m2/referencia/`
    (búsqueda, métricas de prueba con matriz de confusión, predicciones de prueba con probabilidades para JO-7/JO-8) y
    `models/m2/logistica.npz` (sin pickle).
- CNN propia: bloques conv–BN–ReLU–pool, cabeza **GAP + lineal**.
- Ajuste fino: red base ligera (coherente con el cómputo del vehículo; p. ej. MobileNetV3 o ResNet-18) con cabeza **GAP +
  lineal** para que CAM ≡ Grad-CAM en la app (núcleo §3).
- Búsqueda Optuna: CNN propia 15 y ajuste fino 10 ensayos [PROPUESTO]; 30 semillas finales en GPU; resolución y épocas fijadas
  para que quepa en el tiempo (se reporta).

  **[DECIDIDO, José, 29-nov] (JO-5; Anexo M2, tarea 5: «optimicen arquitectura, aumento de datos, regularización, optimizador
  y tasa de aprendizaje»).** Cómputo: RTX 3050 Ti Laptop de José (4 GB), torch 2.15.0+cu132.
  - D1. Entrada: las 224×224 versionadas, RGB, escala 0–1, media/desviación de ImageNet (el `preprocesado` de `MetaM2`, el mismo
    de la logística). Train/validación precargados una vez en memoria como uint8; aumentos en el dispositivo; `num_workers` = 0.
  - D2. CNN propia: bloques conv3×3–BN–ReLU–maxpool 2×2; se buscan bloques ∈ {3, 4, 5} y ancho base ∈ {16, 32} (se duplica por
    bloque); cabeza **GAP + dropout + lineal(5)**; la última conv queda accesible (mapas del ONNX en JO-9, CAM en JO-7).
  - D3. Ajuste fino: ResNet-18 ImageNet con los pesos locales de JO-3/JO-4 (ruta y SHA-256 validados, sin internet); `fc` →
    dropout + lineal(5) (el GAP ya es el de la red); se busca qué se descongela ∈ {`layer4`, `layer3+layer4`, `todo`}.
  - D4. Aumento como hiperparámetro, **solo en train** (validación y prueba sin aumento): `aumento` ∈ {`ninguno`, `suave`,
    `fuerte`}; `suave` = volteo horizontal + recorte redimensionado (escala 0,8–1) + rotación ±10° + brillo/contraste ±0,2;
    `fuerte` = volteo + escala 0,6–1 + rotación ±20° + brillo/contraste ±0,4. El volteo se incluye (José): el artículo declara
    volteos en el propio conjunto y `turning` no distingue lado; se declara que crea cabinas con volante a la derecha.
  - D5. `CrossEntropyLoss` sobre logits (sin softmax previo); sin pesos por clase (razón 1,42, como JO-4). `optimizador` ∈
    {`adamw`, `sgd` con momento 0,9}; en el ajuste fino, lr de la cabeza = factor × lr de la base (factor buscado).
  - D6. Optuna TPE, `seed` = 2026; 15 ensayos (CNN propia) y 10 (ajuste fino) = `n_configuraciones_busqueda`. Criterio: **F1
    macro de validación** (como JO-4). Rangos de lr **condicionados al optimizador** (corrección de la sesión principal: SGD
    necesita un lr mayor): AdamW CNN log [1e-4, 3e-3], base del ajuste fino log [1e-5, 1e-3]; SGD CNN log [1e-3, 3e-2], base log
    [1e-4, 1e-2]; factor del lr de la cabeza (ajuste fino) log [1, 10] (José, 29-nov: la cabeza nueva aprende más rápido que la
    base preentrenada; < 1 no tiene sentido y el 1 se incluye para poder descubrir que no hace falta diferenciar);
    `weight_decay` log [1e-6, 1e-3]; dropout [0, 0,5]; lote ∈ {32, 64}. Épocas máximas fijas (30 CNN, 15 ajuste
    fino) con parada temprana por F1 macro de validación (paciencia 5). Todos los rangos en la config; si el mejor valor de un
    hiperparámetro continuo queda en el borde, se declara.
  - D7. Pesos ajustados solo con train; validación solo para elegir y para la parada temprana; **prueba no se toca en JO-5** (una
    evaluación en JO-6/JO-7). Huella de la partición y del preprocesamiento en la `evidencia`.
  - D8. Semillas con `src/comun/seeds.py`; `cudnn.deterministic` = True, `benchmark` = False; `device: auto`; AMP (fp16) en CUDA
    para caber en 4 GB. Se registran dispositivo y tiempo (`tiempo_total_s` de la búsqueda).
  - D9. `python run.py m2 --config configs/m2/cnn_propia.yaml` y `configs/m2/ajuste_fino.yaml` (`etapa: busqueda` en el despacho
    de `experimento.py`). Salidas: `results/data/m2/hpo_ensayos.json` (§5.9; ambas familias), `arquitectura/<modelo>.json` y
    `curvas/<modelo>.json` del mejor ensayo; la mejor configuración se copia a la config (`hiperparametros_desde: config`, patrón
    de M3) para que JO-6 la consuma.
  - D10. [DECIDIDO, José, 29-nov, tras la ronda 1] Ronda 1 (15 ensayos): CNN propia mejor F1 macro de validación 0,520 con lr de
    SGD en el borde superior (0,027 de 3e-2), dropout en el piso natural (0) y la arquitectura mayor del espacio; ajuste fino
    0,826 sin bordes. Ronda 2 solo para la CNN propia (15 ensayos más): lr de SGD log [1e-3, **1e-1**], `ancho_base` ∈ {16, 32,
    **64**}, `epocas_max` **40**; dropout y bloques sin cambio (0 es piso natural; con 6 bloques el mapa final sería de 3×3,
    demasiado grueso para el CAM). Presupuesto declarado de la CNN = **30 configuraciones** (15 + 15) frente a 10 del ajuste
    fino; la ronda 1 se conserva en `results/data/m2/hpo_ensayos_cnn_propia_ronda1.json` y `{arquitectura,curvas}/cnn_propia_ronda1.json`.
    Que la CNN esté «limitada por capacidad» es hipótesis (también caben datos escasos, entrenamiento corto u optimización).

  **[DECIDIDO, José, 30-nov] (JO-6; Anexo, Regla de comparación justa: «al menos 30 semillas distintas … media, desviación
  estándar, mejor y peor valor de cada métrica»).** Medido en `hpo_ensayos.json`: mejor ensayo CNN ≈ 65 s/corrida (962 MB, mejor
  época 3), ajuste fino ≈ 170 s/corrida (688 MB); 30 + 30 corridas ≈ 2–4 h en la RTX 3050 Ti.
  - D11. Etapa `semillas` en el despacho de `experimento.py`; `configs/m2/semillas_cnn_propia.yaml` y
    `configs/m2/semillas_ajuste_fino.yaml` toman los hiperparámetros de la búsqueda (`hiperparametros_desde: config`, desde
    `cnn_propia.yaml` / `ajuste_fino.yaml`); sin búsqueda nueva.
  - D12. Semilla efectiva `base_seed + run_id`, run_id = 0…29 (`src/comun/seeds.py`). Cada corrida: pesos solo con train,
    validación solo para la parada temprana (restaurando la mejor época), **una** evaluación en prueba: exactitud, F1 macro,
    precisión y sensibilidad por clase, matriz de confusión.
  - D13. Salidas: `results/data/m2/semillas/<modelo>_seed<k>.json` (30 por red: métricas de prueba y de validación, época de
    parada, épocas corridas, dispositivo, tiempo, memoria, huellas); bloque de cada red en `summary.json` (media, desviación,
    mejor, peor de cada métrica; `n_parametros`; `n_configuraciones_busqueda` = 30 CNN / 10 ajuste fino; `tiempo_total_s` =
    búsqueda + 30 semillas, con ambos desgloses; `device`; `evidencia`), sin borrar `logistica` ni el otro modelo.
    [DECIDIDO, José, 30-nov, tras revisor-spec] Desviación **muestral** (ddof = 1, como M3; `None` con una sola corrida, la
    logística determinista conserva 0,0); tiempo de búsqueda de la CNN = ronda 1 + ronda 2 (D10: 4 761 s); `curvas/<modelo>.json`
    y `arquitectura/<modelo>.json` pasan a ser los de la semilla 0 y los de la búsqueda se conservan como
    `<modelo>_busqueda.json`. Campos extra del bloque (`metricas_por_clase`, `epocas`, `memoria_max_cuda_mb`,
    `n_parametros_congelados`, `tiempo`) aceptados. La semilla del run_id 0 (2026) coincide con la del ensayo 0 de la búsqueda:
    no es fuga (la búsqueda solo usó validación); se aclara en el blog.
  - Resultado (30-nov, RTX 3050 Ti, `results/data/m2/summary.json`): F1 macro de prueba CNN propia 0,382 ± 0,070 [0,260;
    0,563], ajuste fino 0,735 ± 0,027 [0,683; 0,788], logística 0,521; semilla 0: 0,361 y 0,727. Validación de la búsqueda
    (0,554 / 0,826) por encima de prueba: selección del máximo sobre validación y posible dificultad de prueba (declarar).
  - D14. Modelo final de cada red = **semilla 0** (run_id 0), fijada antes de ver resultados (como D20 de M3); nunca se elige por
    prueba. Solo sus pesos se guardan en `models/m2/<modelo>.pt` (`state_dict`); las otras 29 no se guardan.
  - D15. Del modelo final se guardan las predicciones de prueba con probabilidades (para JO-7/JO-8), como en la logística.
  - D16. Reanudable: una semilla cuyo JSON existe con la misma huella (config, partición, preprocesamiento) no se repite.

### 3.4 Evaluación, interpretabilidad y alertas (JO-7, JO-8)
Métricas sobre test; galería de 10 aciertos y 10 errores; Grad-CAM (Selvaraju et al., cita verificada) sobre aciertos y errores;
agrupación sin alerta / con alerta justificada; curva de falsas alarmas y no detectadas por 1.000 imágenes vs. umbral; umbral
elegido según costo relativo (en `configs/m2/alertas.yaml`).

**[DECIDIDO, José, 30-nov] (JO-7; Anexo M2, tareas 6 y 7; figuras mínimas «matriz de confusión del mejor modelo» y «mapas de
interpretabilidad sobre aciertos y errores»).**
- D1. Sin reentrenar: se usan los modelos finales (semilla 0) de `models/m2/{ajuste_fino,cnn_propia}.pt`. Mejor modelo =
  ajuste fino (por la media de F1 macro de VALIDACIÓN de las 30 semillas; la logística, su F1 de validación con el C
  elegido; no por la semilla 0). [Corregido, José, 30-nov, JO-8 D12(c): antes se elegía con la media de PRUEBA; el modelo
  elegido no cambia.] Todo en CPU.
- D2. Grad-CAM (Selvaraju et al., `TODO(cita)` hasta JO-9/JO-11) sobre la salida de `mapas()` (el tensor al que se aplica el
  GAP), respecto al logit de la clase predicha (antes del softmax), con ReLU final; se calcula con autograd y se contrasta
  con CAM (Σ w_c·mapa con `cabeza.weight`).
- D3. Galerías del mejor modelo, selección reproducible (semilla 2026), a lo sumo una imagen por `grupo_duplicado`: 10 aciertos
  (2 por clase) y 10 errores repartidos entre los pares (verdadera → predicha) más frecuentes de su matriz de confusión. Las
  mismas 20 imágenes se muestran con el mapa de las dos redes, lado a lado.
- D4. Prueba automática CAM ≡ Grad-CAM con los dos modelos reales (condición (6) de §3.0): H·W·Grad-CAM = ReLU(CAM), todas
  las clases, float64.
- D5. Sin métrica cuantitativa de «mira al conductor» (no hay anotación de su ubicación): análisis cualitativo, declarado.
  Las explicaciones de los errores las escribe o revisa José (blog).
- D6. `python run.py m2 --config configs/m2/interpretabilidad.yaml` (`etapa: interpretabilidad`); datos en
  `results/data/m2/interpretabilidad/`; figuras (matriz de confusión, galerías, mapas) en `src/viz/figs_m2.py` vía
  `run.py figures`.
- D7. [DECIDIDO, José, 30-nov, tras los revisores] (a) `verificacion.atol_probabilidad` = 0,01 y `exigir_misma_clase` = false:
  en CPU float32 la CNN propia cambia de clase en `m2_00193` frente a JO-6 (GPU, AMP fp16; margen 0,0016; |Δp| máx. 4,4e-3);
  métricas y clase de Grad-CAM salen siempre del CSV oficial de JO-6 y cada cambio queda en
  `resumen.json["reproduccion_jo6"]`; se declara que el umbral se fijó después de medir. (b) `errores_por_par` = 2 (5 pares
  × 2: muestra la variedad de errores, no solo el par dominante). (c) Grad-CAM pintado con viridis (el de la app, DA-7).
- Resultado (30-nov, CPU ≈ 50 s): ajuste fino exactitud 0,720, F1 macro 0,727; CNN propia 0,425 / 0,361 (sensibilidad de
  `safe_driving` 0,016). Error dominante del mejor modelo: `safe_driving` → `other_activities` (121). CAM vs. Grad-CAM:
  diferencia relativa ≤ 7,2e-16. Cita verificada: Selvaraju et al. (2019/2020), IJCV, DOI 10.1007/s11263-019-01228-7
  (arXiv:1610.02391v4).

**[DECIDIDO, José, 30-nov] (JO-8; Anexo M2, preguntas de negocio 1–3; figura mínima «falsas alarmas y distracciones no
detectadas por debajo del umbral de alerta»).**
- D8. Agrupación: «sin alerta» = `safe_driving`, `turning`; «con alerta» = `texting_phone`, `talking_phone`,
  `other_activities`. Justificación: la fuente define `turning` como «the driver is turning the car, requiring full attention»
  (`results/data/m2/eda/procesado.json`), una maniobra legítima; alertarla causaría fatiga de alertas. Costo declarado: una
  distracción que el modelo toma por giro no alerta. Cambia `grupo_alerta` de `meta.json` en JO-9 (avisar a Daniel).
- D9. Puntaje P(con alerta) = Σ probabilidades de las clases «con alerta»; hay alerta si P ≥ umbral (contrato
  `app/lib/contratos.ts`). Unidad = imagen: el conjunto no trae secuencias, así que no hay agrupación temporal (se declara).
- D10. Modelo: el mejor (ajuste fino, semilla 0; JO-7 D1), sin reentrenar. El umbral se elige con predicciones de
  VALIDACIÓN (calculadas en CPU para esta tarea); la prueba se evalúa una sola vez y se reporta (CSV oficial de JO-6).
- D11. Criterio: minimizar FA + c·ND por 1.000 imágenes, con c = 5 (una distracción no detectada cuesta 5 falsas alarmas),
  fijado antes de ver resultados; sensibilidad con c ∈ {1, 2, 10}. Parámetros en `configs/m2/alertas.yaml`.
- D12 [DECIDIDO, José, 30-nov] (JO-8, tras revisor-spec y auditor-fugas): (a) rejilla de umbrales 0,01…0,99 paso 0,01;
  empate de costo → umbral mayor (tolerancia relativa 1e-9); `tabla_blog` = 0,1…0,9. (b) `atol_f1_validacion` y
  `atol_exactitud_validacion` = 0,01 para la reproducción en CPU de la validación de JO-6 (medido: coincide, 0,81830).
  (c) JO-7 D1 eligió el mejor modelo por F1 macro de PRUEBA y JO-8 lo hereda; por validación gana el mismo (ajuste fino
  0,8155 frente a CNN propia 0,4410 y logística 0,5295; `test_fuga_el_mejor_modelo_tambien_gana_por_validacion`): el
  criterio de JO-7 D1 pasa a VALIDACIÓN (ver D1). (d) El diagnóstico «mínimo en prueba 0,11» de `JO-8_negocio.md` no se usa
  para cambiar el umbral.
- Resultado (30-nov, CPU ≈ 26 s): c = 5 → umbral 0,20; prueba: 205,5 falsas alarmas y 15,6 no detectadas por 1.000
  imágenes; alerta en el 77,4 % de las imágenes (58,4 % son distracciones) y en el 76 % de `safe_driving` (error dominante
  `safe_driving` → `other_activities`). c = 1 → 0,84 (72,5 / 77,1); c = 2 → 0,65 (118,3 / 46,8); c = 10 → 0,05 (248,6 / 0,0).
  Revisado por revisor-spec (APROBADO, 3 menores) y auditor-fugas (SIN FUGA; 4 pruebas nuevas, 29 en verde).

**[DECIDIDO, José, 1-dic] (JO-9).**
- D13. Se exporta el ajuste fino ResNet-18 semilla 0 (sin reentrenar, SHA-256 verificado) en float32 sin cuantizar
  (`modelo.onnx` 44,7 MB, opset 17, un solo archivo; entrada [1,3,224,224], salidas `logits` [1,5] y `mapas` [1,512,7,7] =
  salida de `layer4` tras su ReLU). Etapa `run.py m2 --config configs/m2/exportar.yaml` (CPU, ≈ 5 s); también la corre
  `run.py export`. Salidas: `app/public/model/m2/` y `results/data/m2/exportar/resumen.json`.
- D14. Ids de clase = los del conjunto (orden del entrenamiento); etiquetas: Otras actividades, Conducción segura, Hablar por
  teléfono, Escribir en el teléfono, Giro. `grupo_alerta` desde `configs/m2/alertas.yaml` (D8) y `umbral_por_defecto` 0,20
  desde `results/data/m2/alertas/resumen.json`; `grupo_alerta_provisional: false` (el contrato exige el campo).
- D15. 5 ejemplos (uno por clase) y 3 casos de paridad (clases distintas) de PRUEBA, semilla 2026, a lo sumo uno por
  `grupo_duplicado`, solo de originales de 640×480 (filtro antes del sorteo); el PNG servido es el ORIGINAL del zip crudo
  (SHA-256 contra `origen.csv`, EXIF, RGB, sin redimensionar) para que la app ejercite su redimensionado. La etapa necesita el
  zip crudo y falla antes de escribir si falta. Ejemplos: m2_00612, m2_01850, m2_03607, m2_04869, m2_06908 (≈ 2 MB).
- Resultados (1-dic): paridad ONNX Runtime vs. PyTorch (CPU) prob ≤ 3,0e-7, mapas ≤ 1,9e-5, W·mean(mapas)+b ≤ 7,6e-7
  (atol 1e-4); en la app (onnxruntime-web) 199/199 pruebas; redimensionado app vs. PIL ≤ 1 nivel; prob desde archivo ≤ 1,7e-3
  (tol 0,01). Revisado por revisor-spec (2 pasadas, APROBADO CON MENORES), verificador-matematico (CORRECTO, 5/5) y
  revisor-calidad (2 pasadas, APROBADO). Pendientes no bloqueantes: N1 `_sha256_texto` triplicada
  (exportar/alertas/interpretabilidad); N2 `datos._a_rgb` e `interpretabilidad._cargar_modelo` privadas usadas desde
  `exportar.py`; doble comprobación de `casos.n` (validar y `elegir_imagenes`); `_armar_resumen` con 14 parámetros.

### 3.5 Demo, notebook y figuras (JO-10)

**[DECIDIDO, José, 1-dic] (JO-10, parte 1: demo).** `run.py m2 --config configs/m2/demo.yaml` (etapa `demo`,
`src/m2_conduccion/demo.py`, encadena la etapa `semillas` de JO-6 con los hiperparámetros elegidos en la búsqueda, sin búsqueda
nueva; semilla `base_seed + run_id`).
- D1. Toda la salida (incluidos los pesos, en `<salida.carpeta>/modelos/`) cuelga de una sola clave, `salida.carpeta`
  (por defecto `results/data/m2_demo/`, ignorada por git), para que `salida_temporal` del notebook 00 la redirija entera; no
  se usa `models/m2_demo/`. `validar` se niega a escribir sobre lo versionado (`results/data/m2`, sus subcarpetas, `results`, `.`).
- D2. La logística no se recalcula (necesita la caché de características, no versionada): se lee de
  `results/data/m2/summary.json` y la salida lo declara.
- D3. La demo no reanuda: borra los JSON por semilla de su propia carpeta antes de correr, para que el tiempo sea siempre el de
  una corrida completa.
- D4. Un único `entrada.max_por_clase` para train, validación y prueba; la prueba de la demo es un submuestreo declarado y la
  tabla final aclara que no se compara en igualdad con los resultados reales.
- D5. Por defecto 10 imágenes por clase, hasta 3 épocas, 2 semillas (con 20 / 4 / 2 tardaba 136 s, sobre el corte de 115 s
  de `correr_demo`); ≈ 11 s por semilla de la CNN propia y ≈ 14 s del ajuste fino en CPU.
- Resultados (1-dic, CPU de 12 núcleos): 55–65 s de pared; sin red (`unshare -rn`) igual; dos corridas con métricas idénticas;
  desde `correr_demo` con 1 semilla 32 s. F1 macro de la demo: CNN propia 0,081, ajuste fino 0,349 (reales 0,382 y 0,735).
  Requiere los pesos de ImageNet locales (`scripts/descargar_pesos_m2.py`). Revisado por revisor-spec (APROBADO, 3 menores),
  revisor-calidad (CAMBIOS → aplicados) y auditor-reproducibilidad (APROBADO). Para Daniel: añadir
  `salida_temporal: salida.carpeta` a la entrada `m2` de `configs/notebooks/00_sustentacion.yaml`.

**[DECIDIDO, José, 1-dic] (JO-10, partes 2 y 3: notebook 04 y figuras comunes).**
- D6. `notebooks/04_m2.py` (+ `.ipynb`, 435 KB, ≈ 56 s) solo lee `results/` vía `src/m2_conduccion/notebook.py` (sin torch) y
  corre la demo con `correr_demo` en carpeta temporal; figuras embebidas como JPEG de 600 px, calidad 80.
- D7. El notebook recorre las secciones 1, 3, 4 y 7 de la plantilla común; las 2, 5 y 6 remiten al blog 06.
- D8. La demo imprime `RESUMEN_DEMO=<ruta>` (constante en `src/m2_conduccion/marca_demo.py`, sin torch) y el notebook la busca
  por esa marca.
- D9. Figuras comunes (`src/viz/figs_m2.py`, `python -m src.viz.figs_m2`; también `run.py figures`) en `blog/docs/figures/m2/`:
  `arquitectura_{cnn_propia,ajuste_fino}`, `curvas_{cnn_propia,ajuste_fino}` (semilla 0), `busqueda_hpo`,
  `cajas_f1_semillas`. Mejor época = `epoca_parada` contada desde 1 (CNN 8, ajuste fino 10; fin = mejor + paciencia 5);
  ResNet-18 por bloques (tallo, layer1–4, cabeza) sin tamaños de kernel ni número de bloques (no están en el JSON); búsqueda de
  la CNN con las dos rondas en secuencia (1–15, 16–30) y color distinto; logística como rombo sin caja; desviación con
  ddof = 1; nombre del conjunto leído de `eda/ficha.json`.
- Revisado por revisor-spec (2 APROBADO) y revisor-calidad (2 × CAMBIOS → aplicados). En la 2.ª vuelta de figuras las pruebas
  nuevas se escribieron después del código (declarado). 1 candidato de cacería (nombre del conjunto inventado).

### 3.6 Blog y fundamentación de M2 (JO-11)

**[DECIDIDO, José, 1-dic] (JO-11).**
- D1. Redistribución de las imágenes en el repositorio público (acuerdo de Zenodo frente a CC BY 4.0, C-6): la decide **Daniel**,
  dueño del repositorio. El blog 06 y la sección de ética lo atribuyen a Daniel; el blog no da la contradicción por resuelta.
- D2. La diferencia de preprocesado con la app (JPEG 85 en entrenamiento; la app no recomprime, confirmado en JO-9) se mantiene
  como limitación declarada, sin corregir.
- D3. H-M2-1 y H-M2-2 se asumen como hipótesis de José y se cierran con los resultados de JO-6/JO-7 con el criterio de
  «evidencia esperada» de `hipotesis.json`; si los datos las refutan, se reportan refutadas.
- D4. La subsección «Implicaciones para el modelado» (b) y (c) deja de ser [PROPUESTO] y remite a lo decidido en JO-5
  (§3.3: aumento elegido por la búsqueda, volteo, 224 estirado).
- D5. El párrafo del auditor de fugas sobre la partición anterior a D9 queda como está.
- D6. Generalización (pregunta de negocio 2): sin dato de cámara ni de montaje de la empresa; se declara el supuesto (cámara de
  cabina con encuadre como el del conjunto) y el cambio de cámara como limitación. Requisito antes de desplegar: datos propios
  anotados (piloto con consentimiento, libro de códigos de JO-2, separación por conductor, FA y ND por 1.000 con el umbral 0,20).
- D7. Prevalencia: no se inventa una cifra; se muestran escenarios hipotéticos (5 %, 10 %, 20 %), rotulados como tales, con la
  sensibilidad y la especificidad medidas en el umbral 0,20.
- D8. Acción de la alerta: aviso en cabina al conductor y registro para el despachador; nunca sanción automática (la alerta se
  dispara en el 76 % de las imágenes de `safe_driving` con el umbral 0,20).
- D9. Medidas preventivas no basadas en el modelo: solo con fuente verificada (investigador-fuentes); sin fuente, se omiten.
- Resultado: blog 06 completado (caso de uso, modelos, 30 semillas, evaluación, Grad-CAM, cierre de H-M2-1…7, 3 preguntas de
  negocio, fundamentación, limitaciones) y anexo D (`blog/secciones/anexos/D-m2.md`); 10 referencias verificadas y 3 de medidas
  preventivas en `blog/references.bib` (`docs/investigacion/JO-11_fuentes_preventivas.md`); H-M2-1 y H-M2-3 refutadas, las otras
  cinco no concluyentes; `results/data/m2/eda/hipotesis.json` sigue con `pendiente` (sincronizarlo es código, pendiente).
  Revisado por verificador-matematico (CON ERRORES, 4 menores → corregidos). Lecturas de galería y Grad-CAM confirmadas a la vista
  por la sesión principal (7 de 10 errores son cabinas de bus).

## 4. Tareas
| ID | Tarea | Fecha | Agente (modelo) | + Verificador | Aceptación | Estado |
|---|---|---|---|---|---|---|
| JO-1 | Descarga, ficha y lectura del artículo | mar 24 | curador-datos (Sonnet) + investigador-fuentes (Sonnet) | cazador-alucinaciones (Opus) | `ficha.json`; conteos por clase y resolución medidos | ✅ 27-nov |
| JO-2 | Descriptivo M2 (plantilla §5.12) | mié 25 | analista-experimentos (Sonnet) | revisor-spec (Sonnet) | `hipotesis.json` con clases difíciles | ✅ 28-nov |
| JO-3 | Casi duplicados y partición por grupos (§3.2) | mié 25 | implementador-experto (Opus) 🧠 | auditor-fugas (Opus) | `test_fuga_m2.py` en verde; figura de pares en la frontera | ✅ 28-nov |
| JO-4 | Características congeladas + logística | jue 26 | implementador (Sonnet) | revisor-spec (Sonnet) | `summary.json` con presupuesto y parámetros | ✅ 29-nov |
| JO-5 | CNN propia + ajuste fino + búsqueda | jue 26–vie 27 | implementador (Sonnet) | revisor-calidad (Haiku) | Parámetros desde config; `hpo_ensayos.json` | ✅ 29-nov |
| JO-6 | 30 semillas (GPU) | vie 27–sáb 28 | analista-experimentos (Sonnet) | revisor-spec (Sonnet) | 30 archivos por red; dispositivo y tiempo registrados | ✅ 30-nov |
| JO-7 | Evaluación + Grad-CAM + galerías | sáb 28 | implementador-experto (Opus) 🧠 | verificador-matematico (Opus) | Grad-CAM verificado; CAM ≡ Grad-CAM con la cabeza usada | ✅ 30-nov |
| JO-8 | Política de alertas, generalización, medidas preventivas | sáb 28 | analista-experimentos (Sonnet) | revisor-spec (Sonnet) | Tabla por 1.000 imágenes y umbral justificado | ✅ 30-nov |
| JO-9 | Exportación ONNX + `meta.json` + paridad | sáb 28, noche | implementador (Sonnet) | revisor-spec (Sonnet) | Paridad ONNX vs. PyTorch (probabilidades y mapa) | ✅ 1-dic |
| JO-10 | Demo < 2 min, notebook 04, figuras | dom 29 | implementador (Sonnet) | auditor-reproducibilidad (Haiku) | Corre en CPU < 2 min | ✅ 1-dic |
| JO-11 | Blog M2 + fundamentación de M2 | dom 29, 8 p. m. | redactor-tecnico (Sonnet) | verificador-matematico (Opus) | Figuras mínimas numeradas y citadas | ✅ 1-dic |

## 5. Puntos calientes de alucinación
- Número de imágenes, clases y aumento previo del conjunto (leer el artículo, no la IA).
- Partición aleatoria por imagen «sin fuga» cuando hay aumentos de la misma foto.
- Grad-CAM con el gradiente respecto a la entrada (eso es un mapa de saliencia) o sin la ReLU final.
- Entropía cruzada aplicada sobre softmax dos veces (`CrossEntropyLoss` ya incluye log-softmax).
- Normalización de ImageNet olvidada al exportar a ONNX.

## 6. Definición de terminado
Mis tareas ✅; fuga demostrada ausente; ONNX funcionando en la app; ≥ 1 hallazgo propio; video individual grabado.
