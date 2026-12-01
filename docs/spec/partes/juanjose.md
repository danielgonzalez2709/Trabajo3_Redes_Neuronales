# Spec de Juan José — M3: recomendación, fundamentación común, bibliografía y clon limpio

| | |
|---|---|
| Responsable | **Juan José** |
| Rama | `dev/juanjose` |
| Archivos propios | `src/m3_recomendacion/`, `configs/m3/`, `data/processed/m3/`, `data/fuentes.md` (M3), `results/data/m3/`, `models/m3/`, `src/viz/figs_m3.py`, `notebooks/05_m3.py`, `app/public/model/m3/`, `blog/references.bib`, blog: M3, fundamentación común |
| Lee del núcleo | §0, §1.2, §3, §4.1, §5.7–§5.10, §5.12, §6, §7.1. **Anexo:** M3 completo; Entregable 1 (fundamentación común, APA); Entregable 3 (clon limpio); Regla de comparación justa; Discusión |
| Dependencias | **Ninguna para avanzar en M3.** Para la fundamentación común necesitas, el vie 27, qué activaciones, optimizador y regularización usó cada uno; para la bibliografía, las referencias que te pidan; para el clon limpio, todo en `main` el lun 30 |

## 1. Lo que pide el enunciado
- Datos: usuarios, destinos, interacciones, escala de calificaciones, densidad, variables de usuarios y destinos; **¿real o
  sintético según la fuente?** y qué implica.
- Tareas 1–6: caso de uso (momento, canal, K, información disponible); descriptivo (interacciones por usuario y destino,
  concentración, usuarios con pocas interacciones, hipótesis); partición sin interacciones de prueba en train; popularidad y
  filtrado colaborativo clásico; recomendador neuronal con **al menos una variable de contenido**, justificando dimensión de
  embeddings, muestreo de negativos y pérdida; Precision, Recall, NDCG@K, cobertura, pocos vs. muchos, 5 usuarios explicados.
- Negocio: usuarios nuevos (≥ 2 estrategias simuladas), concentración de la demanda, campaña de un destino con supuestos.
- Fundamentación de M3: factorización de matrices y arquitectura; derivación de la pérdida (BCE con negativos o BPR); métricas.
- **Fundamentación común:** neurona artificial, cada activación usada, backpropagation, ecuaciones del optimizador usado,
  formulación de cada regularización usada.
- **Bibliografía APA 7**: toda referencia existe, es verificable y está citada.
- **Clon limpio** en una máquina distinta a la de desarrollo.

## 2. Consumo / Entrego
| Consumo | De | Cuándo |
|---|---|---|
| Activaciones, optimizador y regularización usados | Andrés, José, Camila | vie 27 |
| Referencias por verificar | todos | continuo |
| Todo en `main` | Daniel | lun 30 |

| Entrego | A | Cuándo |
|---|---|---|
| Ficha y descriptivo de M3 (plantilla §5.12) | blog | mié 25 |
| Exportación del recomendador (§5.8) | Daniel | **sáb 28, noche** |
| Fundamentación común | blog | dom 29, 8 p. m. |
| `references.bib` verificado | blog | dom 29, 8 p. m. |
| Informe del clon limpio | Daniel | lun 30 |

## 3. Especificación

### 3.0 Contrato con la app (aviso de Daniel, 24-nov, DA-5)
La app recomienda a un **perfil nuevo** con un formato de **dos torres lineal/MLP** (núcleo §5.8): selección de preferencias
→ one-hot por opción → capas de la `torre_usuario` (`W` con forma salida × entrada, como `torch.nn.Linear.weight`) → puntaje
⟨u, embedding del destino⟩ + sesgo. Diseña la red de JJ-5 de modo que su torre de usuario se pueda exportar así (o ajusta una
torre lineal sobre las preferencias para el perfil nuevo). Valida tus JSON con `app/lib/contratos.ts`; ejemplo completo en
`app/public/model/m3/` y `scripts/generar_juguetes_app.py`. La «lista de preferencias para elegir» del enunciado sale de
`preferencias` en `perfil_nuevo.json`: defínela con las variables reales del conjunto de Kaggle.

### 3.1 Datos, descriptivo y partición (JJ-1 a JJ-3)
Descarga manual desde Kaggle el 2026-11-25 (`archive.zip` + 4 CSV en `data/raw/m3/`; no se versiona la clave). Inventario,
fuente y verificación: `docs/investigacion/JJ-1_fuentes_m3.md` (fase A) y `JJ-1_verificacion_A3.md`. `test_fuga_m3.py`:
ninguna interacción de test en train ni en el cálculo de popularidad.

Decisiones [DECIDIDO, Juan José, 25-nov], con la justificación medida en la fase A (cifras de `JJ-1_fuentes_m3.md`):
- **D1. Interacción = unión de Reviews y UserHistory, como retroalimentación implícita (sí/no).** Los dos archivos no comparten
  ningún par (usuario, destino); la intersección está vacía. La unión da 1 998 interacciones de 858 usuarios (mediana 2 por
  usuario, frente a 1 en cada archivo por separado) y deja 606 usuarios con ≥ 2 interacciones (269 con solo Reviews, 258 con
  solo UserHistory). `Rating` y `ExperienceRating` (las dos de 1 a 5, compatibles con la uniforme y sin escala documentada) se
  conservan como atributo `calificacion` con su `origen`; el objetivo de los modelos es la interacción, no la calificación.
- **D2. Destino = los 1 000 `DestinationID`** (catálogo de la fuente). `Name`, `State`, `Type`, `BestTimeToVisit` y `Popularity`
  son variables de contenido del destino. Problema de calidad documentado: los 1 000 ids son 5 lugares (nombre, estado, tipo y
  temporada idénticos) repetidos 200 veces cada uno, en ciclo `DestinationID mod 5`. Se agrega `lugar` (los 5 lugares) para un
  análisis complementario de «acierto por lugar» en la evaluación.
- **D3. Partición por usuario, no por tiempo (la implementa JJ-3).** `VisitDate` solo existe en UserHistory, tiene 3 valores
  que dependen de `HistoryID mod 3` y 666 de 999 son posteriores a la creación de la versión 1 en Kaggle (2024-01-23): no es una fecha
  real y queda solo descriptiva. Prueba = 1 interacción al azar de cada usuario con ≥ 2; validación = 1 más de cada usuario con
  ≥ 3; el resto, entrenamiento; los usuarios con 1 interacción quedan solo en entrenamiento; semilla fija. Con la unión hay 606
  usuarios en prueba y 326 en validación, y el grupo «pocas interacciones» existe en prueba.
- **D4. Real o sintético.** Se cita literal la fuente («generated for educational and research purposes», «enriched with
  gender diversity»), se aclara que no usa la palabra «synthetic» y se listan las señales medidas (5 lugares en 1 000 ids, 3
  textos de reseña sin relación con el destino, 3 valores de `VisitDate` de los que 2 —666 de 999 filas— son posteriores a
  la creación de la versión 1 en Kaggle (2024-01-23), 20 nombres para 999 usuarios, preferencias periódicas en el id). Conclusión: datos generados; las conclusiones valen para el método, no para el
  comportamiento real de turistas.
- **D5. Licencia.** Se cita la MIT del campo formal de Kaggle (`licenses`) y se documenta la contradicción con la descripción
  («CC0: Public Domain» y «free to use for non-commercial purposes») para la sección de ética.
- **D6. Privacidad.** `Name` y `Email` de los usuarios no pasan a `data/processed/` ni a `results/`. `ReviewText` tampoco pasa a
  lo procesado (3 textos sin relación con el destino); se describe en el diccionario.
- **D7.** El candidato débil de A1 («las variables son independientes») no se registra en la cacería.

Decisiones de la partición (JJ-3) [DECIDIDO, Juan José, 26-nov], que concretan D3:
- **D8. Dónde vive la partición.** La calcula `run.py m3-datos` (bloque `particion` de `configs/m3/datos.yaml`, con su
  semilla) y queda en la columna `split` ∈ {`train`, `validacion`, `prueba`} de `data/processed/m3/interacciones.parquet`
  (núcleo §5.7). Es **una sola partición para todos los modelos de M3** (referencias y red); su SHA-256 y el de una huella de
  la tabla (`usuario_id, destino_id, split` ordenada) quedan en `results/data/m3/particion/resumen.json` y van en la
  `evidencia` de cada JSON de resultados (núcleo §5.9, §6).
- **D9. Uso de los conjuntos.** La búsqueda de hiperparámetros y la parada temprana usan validación; los modelos finales
  (referencias y red, y las 30 semillas) se entrenan **solo con train** y se evalúan una vez en prueba. Toda estadística
  derivada de las interacciones (popularidad, conteos por destino, negativos por popularidad, umbrales de actividad usados
  como variable) se calcula **solo con train**.
- **D10. Candidatos al evaluar.** Para cada usuario de prueba se rankean todos los destinos del catálogo **excepto** su
  historial conocido (los de train y validación); en validación, excepto los de train. Un destino ya visto nunca cuenta como
  acierto. Los usuarios sin interacciones (141 de 999) no se evalúan en prueba; sirven después para el escenario de usuario
  nuevo (JJ-6).
- Nota de JJ-3: `id_origen` no es único entre orígenes (ReviewID e HistoryID se solapan); la clave de una interacción es
  `(origen, id_origen)`.
- [PROPUESTO por el orquestador de JJ-3, 26-nov; pendiente de Juan José] `resumen.json` trae además `diagnosticos` medidos
  para leer la evaluación (no son entrada de ningún modelo): destinos de prueba y validación sin interacciones en train
  («fríos») y usuarios con otro id del mismo lugar en su historial conocido, con su `esperado_por_azar` (204 frente a 198,0
  en prueba: coincidencia esperable con 5 lugares, no un atajo). `tests/test_fuga_m3.py` trae guardas para JJ-4/JJ-5
  (`AJUSTES_SOLO_TRAIN`, prohibición de leer estadísticas calculadas con todas las interacciones), propuestas por el
  auditor-fugas.

Salidas de JJ-1 (`run.py m3-datos`) [DECIDIDO, Juan José, 25-nov]:
- `interacciones.parquet` trae `usuario_id, destino_id, origen, id_origen, calificacion, fecha_visita`. Frente al núcleo §5.7
  (`usuario_id, destino_id, calificacion, [fecha], split`): `origen` lo pide D1; `id_origen` (ReviewID o HistoryID) da
  trazabilidad a la fila cruda; la fecha se llama `fecha_visita` porque no es una fecha real (D3); `split` lo agrega JJ-3.
  Pendiente: Daniel decide si actualiza §5.7 del núcleo (avisado por Juan José).
- `ficha.json` trae, además de las 10 claves de §5.12, dos claves de primer nivel que no son conteos: `real_o_sintetico`
  (D4) y `licencia` (D5). `validar_ficha` las admite.

### 3.2 Modelos (JJ-4, JJ-5) [PROPUESTO]
- Popularidad (calculada solo con train) y factorización de matrices (o KNN por ítems).

Decisiones de las referencias (JJ-4) [DECIDIDO, Juan José, 27-nov]:
- **D11. Referencias.** (a) **Popularidad** = conteo de interacciones por destino **solo en train**
  (`particion.popularidad_train`; nunca la columna `popularidad` de la fuente), empates rotos al azar con la semilla de la
  corrida. (b) **Factorización de matrices implícita por ALS** (Hu, Koren y Volinsky, 2008; `hu2008`,
  verificada en JJ-9): confianza c = 1 + α·r, regularización λ, f factores; implementada con numpy/scipy, actualizaciones cerradas y
  determinista dada la semilla de inicialización. (c) **Aleatorio** como piso de referencia, con su valor esperado analítico.
- **D13. Búsqueda.** Optuna (TPE con semilla fija) con **20 ensayos** para la factorización (mismo presupuesto que la red de
  JJ-5, núcleo §6), objetivo **NDCG@5 en validación**, espacio declarado en `configs/m3/hpo.yaml` (f, λ, α, iteraciones).
  Popularidad y aleatorio: 0 hiperparámetros, `n_configuraciones_busqueda` = 1. Tiempos medidos.
- **D14. Corridas finales.** Entrenadas **solo con train** (D9), evaluadas una vez en prueba, con `base_seed + 0…29`
  (`semillas.n` = 30) para las tres referencias; `summary.json` con media, desviación, mejor y peor. Destinos sin ninguna
  interacción en train (205 de las 606 interacciones de prueba): se reporta cuántos aciertos son posibles para cada modelo y
  cómo los trata (la popularidad los pone al final; la MF no tiene información de ellos).
- **Valores de JJ-4** [DECIDIDO, Juan José, 27-nov] (antes [PROPUESTO] por la tarea): espacio de búsqueda de `configs/m3/hpo.yaml`
  (factores 4–64, λ 1e-3–5,0, α 1–100, iteraciones 5–30); tope λ = 5,0 < (1 + α_min)·σ_max(P_train) (si λ ≥ (1 + α)σ_max el único
  mínimo es X = Y = 0); tolerancia de degeneración 1e-8 (una de las tres condiciones de la guarda); semilla del sampler 2026;
  `n_parametros` de la popularidad = 1 000 conteos; respaldo de la MF (16, 0,1, 10, 10); grupo vacío como `{"n_usuarios": 0}`.
  El mejor λ (≈ 0,0021, ensayo 19) quedó cerca del borde inferior del rango (1e-3); **no se amplió**, porque los datos no tienen
  patrón (todos los modelos quedan al nivel del azar) y ampliar el rango no cambiaría esa conclusión.

Decisiones de la red (JJ-5) [DECIDIDO, Juan José, 27-nov]. Medido antes de decidir (`data/processed/m3/`): en el catálogo
`tipo`, `estado` y `mejor_epoca` son función de `lugar` (cada lugar tiene un solo valor de cada uno: la misma variable de 5
categorías); los 999 usuarios tienen solo 3 combinaciones de preferencias; **345 destinos no tienen ninguna interacción en
train** (y 205 de los 606 usuarios de prueba tienen un objetivo frío, D14).
- **D15. Dos torres** (`nn.Module`, estilo del curso). Torre de destinos: `tipo` one-hot (5 columnas; no se agregan `lugar`,
  `estado` ni `mejor_epoca` porque repetirían la misma información) más un embedding de `destino_id` opcional
  (`modelo.usar_id_destino`) → MLP → (v_i, b_i): vector de dimensión d y sesgo del destino. **Ninguna popularidad** entra a la
  red (ni el atributo `Popularity` de la fuente, ρ = −0,011 con las interacciones en H-M3-3, ni el conteo de train: el sesgo y el
  embedding de id ya aprenden la frecuencia de train; D11 sigue igual). Torre de usuarios: las 5 preferencias one-hot
  (+ demografía one-hot si `modelo.usar_demografia`) más un embedding de `usuario_id` opcional (`modelo.usar_id_usuario`) →
  MLP con ReLU (el contrato de la app solo admite `relu` y `ninguna`, núcleo §5.8) → u de dimensión d. Puntaje = ⟨u, v_i⟩ + b_i.
  Los embeddings de id se suman a la salida de su MLP; el índice 0 es «sin id» (vector nulo fijo): lo reciben un perfil nuevo,
  los usuarios y destinos sin interacciones en train (calculado solo con train) y, con probabilidad `modelo.dropout_id`, cada
  ejemplo de entrenamiento («dropout de id»). Así un perfil nuevo se evalúa solo con las preferencias (se exporta la MLP de
  usuario tal cual, §3.0) y los 345 destinos sin train reciben puntaje por su tipo.
- **D16. Pérdida:** las dos, con `perdida.tipo` ∈ {`bce`, `bpr`}, ambas sobre logits: BCE con negativos muestreados
  (verosimilitud Bernoulli de «interactuó / no interactuó», σ(s)) y BPR (verosimilitud de que el positivo se prefiera al
  negativo, σ(s⁺ − s⁻)). La final la decide la búsqueda.
- **D17. Negativos:** uniformes sobre los destinos que el usuario no tiene en train, `modelo.negativos_por_positivo` por cada
  positivo, re-muestreados en cada época con el generador sembrado. El muestreo por popularidad no aportaría: la concentración
  observada es la del azar (H-M3-5: Gini por destino 0,383 frente a 0,386 bajo reparto uniforme, IC 95 % [0,370; 0,401]).
- **D18. Dimensión:** d ∈ {4, 8, 16, 32} dentro de la búsqueda; se justifica con el resultado en validación, la relación
  parámetros / interacciones de train (1 066) y la MF elegida (f = 4).
- **D19. Entrenamiento:** Adam, weight decay (L2) y dropout; parada temprana por NDCG@5 en validación con paciencia de la config
  (se guardan `epoca_parada` y la mejor época). Búsqueda Optuna de 20 ensayos (mismo presupuesto que la MF), objetivo NDCG@5 en
  validación, espacio propio de la red en `configs/m3/hpo.yaml`. Configuración final entrenada solo con train (validación solo
  para la parada temprana, D9), `base_seed + 0…29`, una evaluación en prueba. Determinismo de `src/comun/torch_utils.py`; CPU.
- Implementación de JJ-5 [DECIDIDO, Juan José, 27-nov]: (a) la red lee sus hiperparámetros de los bloques de primer nivel
  `modelo`, `perdida`, `entrenamiento` y `regularizacion` (las claves en vivo del núcleo §4.1); con
  `red.hiperparametros_desde: hpo` el mejor ensayo se superpone a ellos, y la demo usa `config`. En
  `experimento._presupuesto`, `hiperparametros_desde: config` gana a `busqueda.ejecutar_en_experimento` (reordenamiento de 3
  líneas; cierra el menor N1 de JJ-4). (b) Guarda de fuga: la red entera va a una guarda nueva `AJUSTES_SIN_PRUEBA` (invariante
  a prueba; validación solo para la parada temprana); sus piezas sin parada temprana (negativos, entrenamiento a épocas
  fijas) van a `AJUSTES_SOLO_TRAIN`. (c) Las variables de contenido las lee `src/m3_recomendacion/contenido.py`, que solo abre
  `destinos.parquet` y `usuarios.parquet` (los archivos de modelo no pueden abrir archivos; guardas en `test_fuga_m3.py`).
- [DECIDIDO, Juan José, 27-nov] (antes [PROPUESTO] por el orquestador de JJ-5; no lo pide D15–D19): fijos `max_epocas` 100,
  `paciencia` 10, `tam_lote` 256, `dropout_id` 0,2 y `usar_demografia` false; rangos del espacio de la red en `hpo.yaml`; guarda de
  degeneración de la red (puntajes no finitos, rango por usuario < `red.tolerancia_degenerado` = 1e-6 por float32, o
  max‖u‖·max‖v‖ bajo esa tolerancia; el arnés exige `degenerado`); diagnósticos de personalización del ranking que se reportan y
  no declaran degenerada la corrida (`personalizacion` sobre la interacción doble centrada, `fraccion_varianza_interaccion`,
  `listas_top10_distintas`, `fraccion_mismo_top1`, sobre los usuarios de validación); `capas_torre_usuario` y
  `vector_usuario_sin_id` en `red.py` adelantan la exportación de JJ-7 (hoy solo las usan las pruebas).
- Configuración final [DECIDIDO, Juan José, 27-nov]: `configs/m3/base.yaml` usa `hiperparametros_desde: config` para la red y la
  MF, con los valores copiados exactos del mejor ensayo (red: 18; MF: 19), de modo que las claves en vivo del núcleo §4.1 cambian
  el modelo también con `base.yaml`. Mientras la config sea exactamente el mejor ensayo de `hpo_ensayos.json` (misma partición),
  `summary.json` reporta el presupuesto real de la búsqueda (20 ensayos y su tiempo; `hiperparametros_origen` = «config (igual al
  mejor ensayo de hpo)», núcleo §6); si un `--set` la cambia, 1 configuración y 0 s. La demo sigue buscando la MF en vivo.
- Las recomendaciones R-1 a R-19 del revisor-calidad (2.ª vuelta de JJ-5) no se aplican [DECIDIDO, Juan José, 27-nov]: quedan
  como pendientes no bloqueantes.

### 3.3 Evaluación y negocio (JJ-6)
Métricas @K para K ∈ {1, 3, 5, 10} [PROPUESTO], cobertura, Gini o HHI de las exposiciones, desempeño por grupo de actividad,
5 usuarios explicados, t-SNE o UMAP de los embeddings de destinos. Usuarios nuevos simulados ocultando su historial en test
(popularidad vs. contenido/preferencias). Campaña: grupo objetivo y conversiones esperadas con supuestos explícitos.

- **D12. Evaluación** [DECIDIDO, Juan José, 27-nov]. Candidatos de D10 (catálogo menos el historial conocido). Como hay 1
  destino de prueba por usuario, **Recall@K = acierto@K** y **Precision@K = acierto@K / K** (se dice explícito). NDCG@K binario
  con un relevante (1/log2(rango + 1) si está en el top-K; IDCG = 1). Cobertura del catálogo = destinos distintos recomendados en
  algún top-K / 1 000. Concentración de las recomendaciones: Gini y HHI de las exposiciones en el top-K (pregunta de negocio 2).
  Resultados por grupo de actividad (pocas ≤ 2, muchas ≥ 3). «Acierto por lugar» solo para K ∈ {1, 3} y siempre junto a su línea
  base del azar. K ∈ {1, 3, 5, 10} (`evaluacion.k`).

Decisiones de la evaluación de negocio (JJ-6) [DECIDIDO, Juan José, 29-nov]. Medido antes de decidir: el destino_id con más
interacciones de validación tiene 4 (de 326); la popularidad de train tiene empates en los cortes del 1, 5 y 10 % (1 destino con
6, 4 con 5, 20 con 4 y 77 con 3 interacciones); el top-3 de la red cubre 1,16 lugares distintos en promedio (aleatorio 2,44); la
red pone el 5 % de su top-5 en Jaipur City (media de las 30 semillas; la semilla 0 de la app, la que usa D28, pone 0 %), frente al
18,4 % de la demanda de train.
- **Estructura.** El negocio es una etapa de `run.py m3` (no se toca `run.py`): bloque `negocio:` con `ejecutar: true` en
  `base.yaml` (corre después del experimento) y `false` en `demo.yaml`; `configs/m3/negocio.yaml` (hereda de `base.yaml`) con
  `experimento.ejecutar: false` corre SOLO el negocio sobre los modelos y resultados guardados, después de comprobar la huella de
  la partición. Salidas en `results/data/m3/negocio/`.
- **D26. Usuarios nuevos (negocio 1).** Por repetición r = 0…29: se eligen con `make_rng(base_seed, r)` 100 de los 606 usuarios de
  prueba (muestreo simple sin reemplazo; ≈ 1/6 de prueba, se quita ≈ 13 % de train, así que la configuración final sigue siendo
  válida sin nueva búsqueda) y se borran TODAS sus interacciones de train **y de validación** (la parada temprana de la red no
  puede verlos; `_datos_validacion` exige train). Popularidad y regla de contenido se recalculan con el train reducido; la red se
  reentrena con la configuración final y la semilla base_seed + r, y los nuevos reciben el índice de id 0 (solo preferencias). Se
  evalúa su interacción de prueba con candidatos = todo el catálogo. Estrategias: (a) popularidad de train; (b) red con la torre
  de usuario sin id; (c) contenido: destinos cuyo tipo empareja con las preferencias declaradas, ordenados por popularidad de
  train (empates al azar), y después el resto; (d) aleatorio. Media ± desviación entre repeticiones, frente al esperado
  analítico del azar y al error muestral binomial con n = 100. La MF no aplica (un usuario sin train no tiene factores). La configuración final
  de la red salió de una búsqueda que vio el train y la validación de esos usuarios (información de segundo orden, nunca su
  prueba; rehacer la búsqueda en cada repetición no cabe en el presupuesto): se declara (auditor-fugas, H3).
- **D26c.** El emparejamiento léxico preferencia → tipo de `configs/m3/eda.yaml` (Beaches→Beach, Historical→Historical,
  City→City, Adventure→Adventure, Nature→Nature) pasa de [PROPUESTO] a [DECIDIDO]; la fuente no documenta la correspondencia.
- **D27. Concentración (negocio 2).** Con el top-K de prueba de cada modelo (`recomendaciones_prueba.parquet`, 30 semillas):
  cobertura, Gini, HHI y cuota de las recomendaciones que va al 1 %, 5 % y 10 % de destinos más populares (popularidad de train).
  En los cortes con empate, el grupo empatado entra con peso = cupos restantes / tamaño del grupo (pertenencia fraccional, igual
  al esperado con desempate al azar). Reparto por lugar frente a la demanda observada; sobrecarga relativa por lugar = cuota
  recomendada / cuota observada. Sin capacidades físicas: si hace falta, una holgura paramétrica de la config, declarada como
  supuesto.
- **D28. Campaña (negocio 3).** Se promociona un LUGAR (los 1 000 ids son 5 lugares; un solo id no tiene tasa medible). Puntaje de
  un usuario para el lugar = el máximo s_ui de la red (semilla 0, la de la app) entre sus ids no vistos. Criterio de elección, que
  no usa resultados de validación (evita la sobreestimación por elegir al ganador): el lugar que la red menos recomienda en el
  top-5 frente a su demanda de train. Grupo objetivo = el 20 % de los 999 usuarios con mayor puntaje. Conversiones esperadas =
  tasa empírica en el 20 % superior de los 326 usuarios de VALIDACIÓN (IC de Wilson 95 %) × N, frente a la tasa base de
  validación × N (grupo al azar del mismo tamaño). No se usa σ(puntaje): con negativos muestreados no es una probabilidad
  calibrada. Supuestos: conversión = la siguiente interacción del usuario es con ese lugar; horizonte = una interacción por
  usuario («este mes»); la campaña no tiene efecto propio; validación solo tiene usuarios con ≥ 3 interacciones e influyó en la
  parada temprana y en la búsqueda de hiperparámetros de la red (tasa algo optimista; auditor-fugas, H2).
- **D29. Cinco usuarios de ejemplo** con un criterio declarado: entre los cinco, las 3 combinaciones de preferencias, uno con
  muchas interacciones, uno con una sola, uno sin historial (de los 141) y uno cuyo destino de prueba sea frío. Para cada uno:
  preferencias, historial (nombre, tipo, origen), top-5 de la red (el mismo de la app) y de la mejor referencia (la de mayor
  NDCG@5 medio en prueba, sin contar el aleatorio; para un usuario sin train, la popularidad), si acertó el de prueba (no aplica a
  los que no están en prueba) y una explicación de por qué tiene o no sentido.
- **D30. H-M3-7, H-M3-8 y H-M3-9** se cierran en JJ-6 con la regla de veredicto de JJ-2 (`configs/m3/eda.yaml`,
  `regla_de_veredicto`): IC 95 % por bootstrap de usuarios de la diferencia (métrica media sobre las 30 semillas) y efecto mínimo
  de NDCG@5 = 0,003 (≈ NDCG@5 esperado del azar: duplicar el azar), fijado el 29-nov con los resultados de prueba de JJ-5 ya
  conocidos (no fue una decisión ciega; con 0,001 H-M3-7 sería «no concluyente»). Se reporta además lo que daría el criterio propio de cada
  hipótesis (`evidencia_esperada` de JJ-2) y se dice si no coinciden. Acierto por lugar solo K ∈ {1, 3} y frente a su línea base;
  se explica que la red queda por debajo del azar con K = 3 por su concentración (lugares distintos en el top-3).
- [PROPUESTO por el analista y el orquestador de JJ-6, 29-nov; pendiente de Juan José] (no lo fijan D26–D30): puntaje de la
  regla de contenido = 1[tipo emparejado]·(máx. popularidad + 1) + popularidad de train; cada estrategia de D26 con una generadora
  nueva `make_rng(base_seed, r)`; comprobaciones de consistencia antes del negocio (huella en `summary.json`, `red.json` y
  `mf_als.json`); cuota por grupo de popularidad de train (0, 1, 2, 3, 4, 5+) para la figura; holguras aplicadas con la demanda de
  prueba y de train; desempate de la campaña por `usuario_id` ascendente; bootstrap del lift re-eligiendo el 20 % superior; IC de la
  razón de tasas; **comprobación de la campaña en prueba** (rotulada aparte, no entra en la estimación; la pidió el orquestador como
  opcional, D28 no la pide); quinto usuario de relleno «dos interacciones con prueba no fría»; efecto mínimo 0,003 también para el
  acierto (H-M3-8); en H-M3-9 MF y aleatorio como complementarias (fuera de Holm y del veredicto); `run_id` de azar 100–105.
  Después de las revisiones (29-nov): intervalo predictivo beta-binomial de las conversiones (posterior de Jeffreys, grupos
  anidados: los 66 dentro de los 326; `campana.n_simulaciones_predictivo` 100 000, `run_id` 104), además del IC del valor esperado
  (Wilson × N); IC bootstrap de observado − esperado del acierto por lugar@3 (`concentracion.n_bootstrap` 2 000, `run_id` 105);
  sensibilidad de H-M3-7 al efecto mínimo (`hipotesis.efecto_minimo_ndcg5_sensibilidad` 0,001); holgura 1,0 marcada «por
  construcción» (las cuotas suman 1); `negocio.validar_config`, que `experimento.main` llama antes del arnés.
  Estrategia candidata para usuarios nuevos «contenido + popularidad» en el blog: criterio no medido (interpretabilidad, costo,
  cobertura), es decisión de negocio de Juan José.
- **[DECIDIDO, Juan José, 29-nov] (cierra el [PROPUESTO] anterior, en JJ-10):**
  - Todo lo [PROPUESTO] del párrafo anterior queda decidido tal cual: regla de contenido (1[tipo emparejado]·(máx. popularidad + 1)
    + popularidad de train); generadoras, comprobaciones de consistencia, grupos de popularidad, holguras, desempates, bootstrap
    del lift, IC de la razón, intervalo predictivo y bootstrap de observado − esperado; `run_id` de azar 100–105; efecto mínimo
    0,003 también para el acierto (H-M3-8); MF y aleatorio complementarios en H-M3-9.
  - **Comprobación de la campaña en prueba: solo chequeo secundario.** La cifra principal es la de validación (D28); la de prueba
    se rotula aparte y no entra en ninguna estimación ni decisión.
  - **Quinto usuario de relleno** («dos interacciones con prueba no fría»): se conserva; el blog dice qué criterio de D29 no se pudo
    cumplir con cuatro roles y por qué se agregó.
  - **Usuarios nuevos: «contenido + popularidad» como DECISIÓN DE DISEÑO**, no como resultado medido: ninguna estrategia supera al
    azar en acierto; se elige por coherencia con lo que el cliente declara y porque reparte la demanda (más cobertura que la
    popularidad sola). El blog lo dice así.
  - **`en_el_limite` no se aplica a H-M3-7..9:** la tolerancia de JJ-2 (0,005) supera el efecto mínimo (0,003) y la marca no
    informa. En su lugar se reporta la sensibilidad ya medida (con mínimo 0,001, H-M3-7 pasa de «confirmada» a «no concluyente»).
    `hipotesis.json`, `hipotesis_modelado.json` y `eda.yaml` lo reflejan de forma coherente y se regeneran con `run.py m3-eda` +
    `run.py m3 --config configs/m3/negocio.yaml`. La marca sigue vigente para H-M3-1..6 (familia confirmatoria de JJ-2).
  - **Acierto por lugar de la factorización con K = 3:** se citan las dos cifras (0,9 errores estándar con una semilla; IC
    bootstrap del promedio de 30 semillas por usuario que excluye el 0), aclarando que son unidades distintas.
- **[DECIDIDO, Juan José, 30-nov] (cierre de JJ-10):**
  - Los 3 comentarios `revisar` que quedaban en el blog 07 (canal y momento del caso de uso; efectos mínimos y criterio de
    veredicto de JJ-2; diagnósticos de la partición y semilla 2026 de JJ-3) y los 5 de `docs/aportes/etica_m3.md` se aceptan tal
    como están escritos: se eliminan los comentarios sin cambiar el texto.
  - Se acepta describir la forma de los correos (`<nombre>@example.com`, dominio reservado para ejemplos): no revela datos
    personales y muestra que son ficticios (D6 sigue: ni nombres ni correos pasan a procesados ni a resultados).
  - El blog no publica las cifras del bootstrap pareado de R3 (1,25 y 1,54 errores estándar), que no salen de `results/`; queda la
    conclusión que sí está en `results/` (IC de la diferencia red − popularidad en NDCG@5 de H-M3-7, que incluye el 0).

### 3.3b Exportación a la app (JJ-7)
`run.py export` → `src/m3_recomendacion/exportar.py::main(None)` (sin `--config`, núcleo §4.1): carga `models/m3/red.{pt,json}`
sin reentrenar, descarta prueba al leer `interacciones.parquet` y escribe los 4 JSON de `app/public/model/m3/` (núcleo §5.8,
`juguete: false`) y `results/data/m3/embeddings_2d.json`. Decisiones [DECIDIDO, Juan José, 28-nov]:
- **D20. Modelo exportado:** `models/m3/red.pt`, semilla 0 (no es de las casi degeneradas 8, 10, 13, 16: `fraccion_mismo_top1`
  0,344 y 133 listas top-10 distintas en validación; la prueba reproduce esos diagnósticos con el modelo cargado). El exportador
  recalcula los índices de id solo con train y exige que coincidan con `red.json["mapa_ids"]`.
- **D21. Perfil nuevo:** una preferencia «Tipos de destino que te interesan» con las 5 opciones de `Preferences` en el orden del
  entrenamiento (`columnas_usuario`: Aventura, Playas, Ciudad, Historia, Naturaleza; ids `adventure … nature`), one-hot, sin
  demografía. `torre_usuario` = la MLP de usuario (5→64 ReLU→32; el id se suma a la salida, así que con índice 0 la torre es la
  MLP sola). Pesos con la representación float32 más corta (con 6 decimales el vector se desviaba 3,0e-6; así, 6,2e-8 frente a
  `vector_usuario_sin_id`). En los datos solo hay 3 combinaciones de preferencias: el `aviso` dice que cualquier otra es una
  extrapolación de la red.
- **D22. `destinos.json`:** 1 000 destinos (id texto, `nombre`, v_i, b_i, `atributos {tipo, lugar}`); `embedding_2d` = t-SNE de
  scikit-learn 1.9.1 sobre los v_i (perplexity 30, `init="pca"`, `learning_rate="auto"`, 1 000 iteraciones, Barnes-Hut,
  `random_state` 2026), redondeado a 4 decimales; las mismas coordenadas en `results/data/m3/embeddings_2d.json` para JJ-6.
- **D23. `usuarios.json`:** 999 usuarios «Usuario <id>» (D6), historial = train ∪ validación con `origen` y `nombre` del
  destino como campos extra (el contrato los ignora), `top_k` = 10 con la red y el índice de id del usuario, sin el historial;
  los 141 sin interacciones, historial vacío y top-K de la torre sin id (sus preferencias). Puntajes a 6 decimales.
- **D24.** `k_defecto` 5, `k_max` 10, puntaje ⟨u, v⟩ + b, `excluir_vistos` true; desempate por id ascendente comparado como
  texto, el de `app/lib/recomendar.ts::puntuar` (leído del código).
- **D25. `casos_paridad.json`:** 14 casos (3 combinaciones reales, 5 preferencias solas, las 5 juntas, 2 combinaciones no
  reales, 3 con vistos; K ∈ {1, 5, 10}); sin caso «ninguna», que el contrato prohíbe (`validarCasosM3` exige ≥ 1 opción).
  Vector y puntajes en float64 desde los números escritos (paridad a 1e-9 con la app).

### 3.4 Fundamentación común (JJ-8) y bibliografía (JJ-9)
Lista cerrada el vie 27 a partir de las configs finales de todos. Cada ecuación revisada por el `verificador-matematico`.
`references.bib` solo con BibTeX oficial del DOI contrastado con Crossref (`investigador-fuentes` + `cazador-alucinaciones`).
**Cierre (1-dic):** inventario medido en el código (`alucinaciones/evidencias/JJ-8/inventario_F1.md`; M1 desde `origin/dev/andres`
`d4e4ab9`): ReLU, sigmoide y tanh (GRU de M1), softplus (salida de M1), softmax (M2), identidad; SGD con momento + L2 (M1 MLP),
Adam + L2 acoplado (M1 GRU, M3), AdamW (M2); dropout, dropout de id (M3), parada temprana, BN y aumento (M2), recorte de
gradiente (M1). Sección 02 aprobada por verificador-matematico (2 pasadas), cazador y revisor-spec. Bibliografía: 42 entradas,
todas citadas y verificadas (`docs/investigacion/JJ-9_verificacion_bibliografia*.md`); quedan `TODO(cita)` de Gini/HHI y
Recall@K (M3), de las pruebas de M2 (José) y de la vigencia de la Res. 264 (Camila).

- **[DECIDIDO, Juan José, 1-dic] (merge de `origin/main` en `dev/juanjose` tras JJ-8/JJ-9):**
  (a) Gini/HHI y Recall@K quedan **sin cita**: son definiciones estándar escritas con su fórmula en el blog 07 (Gini y HHI
  de la concentración; Recall@K = Acierto@K con un relevante por usuario); se quitan sus dos `TODO(cita)`. (b) Se acepta
  `dane2024` con año 2025 (fecha de publicación; la clave se conserva) y `mineducacion2021` como **una sola entrada**
  (no se separan las páginas de 2022–2024 que proponía la parte B). (c) Los comentarios `[VERIFICAR en JJ-9]` del código de
  M3 (`red.py`, `referencias.py`, `eda_estadistica.py`) pasan a las claves verificadas `rendle2009`, `hu2008` y
  `bergsma2013`. (d) La sección 02 deja de decir «rama de AN-4 y AN-5, aún no en `main`»: AN-5 ya está en `main` y las 42
  comprobaciones de sus tablas siguen OK con M1 leído de `main` `d19bc2c`
  (`alucinaciones/evidencias/JJ-8/r1_verificar_tablas_main_salida.txt`). (e) Las coordenadas t-SNE de `embeddings_2d` pueden
  variar entre sistemas operativos (la biblioteca numérica); embeddings, puntajes y recomendaciones son idénticos (clon
  limpio en Linux: diferencia 0,0 en los embeddings); se declara en el README de M3 y en el blog 07. (f) Las 7 entradas que
  trae `main` sin verificación de JJ-9 (JO-11) se verifican en la parte C de `JJ-9_verificacion_bibliografia.md`.

## 4. Tareas
| ID | Tarea | Fecha | Agente (modelo) | + Verificador | Aceptación | Estado |
|---|---|---|---|---|---|---|
| JJ-1 | Descarga y ficha; real o sintético | mar 24 | curador-datos (Sonnet) + investigador-fuentes (Sonnet) | cazador-alucinaciones (Opus) | `ficha.json` con densidad y escala medidas | ✅ 25-nov |
| JJ-2 | Descriptivo M3 (plantilla §5.12) + caso de uso | mié 25 | analista-experimentos (Sonnet) | revisor-spec (Sonnet) | `hipotesis.json`; figura de cola larga | ✅ 26-nov |
| JJ-3 | Partición sin fuga | mié 25 | implementador-experto (Opus) 🧠 | auditor-fugas (Opus) | `test_fuga_m3.py` en verde | ✅ 26-nov |
| JJ-4 | Popularidad + FC clásico + métricas @K | jue 26 | implementador (Sonnet) | verificador-matematico (Opus) | Métricas contra cálculo a mano | ✅ 27-nov |
| JJ-5 | Red con contenido, negativos, pérdida, búsqueda, 30 semillas | jue 26–vie 27 | implementador-experto (Opus) 🧠 | verificador-matematico (Opus) | `summary.json` completo | ✅ 27-nov |
| JJ-6 | Negocio, 5 usuarios, embeddings 2D | sáb 28 | analista-experimentos (Sonnet) | revisor-spec (Sonnet) | Tablas y figuras mínimas de M3 | ✅ 29-nov |
| JJ-7 | Exportación para la app + paridad | sáb 28, noche | implementador (Sonnet) | revisor-spec (Sonnet) | Top-K igual en Python y en los casos de paridad | ✅ 28-nov |
| JJ-8 | Fundamentación matemática común | mié 25–dom 29 | redactor-tecnico (Sonnet) | verificador-matematico (Opus) | Cubre todo lo usado por los tres módulos | ✅ 1-dic |
| JJ-9 | Bibliografía APA 7 verificada | continuo–dom 29 | investigador-fuentes (Sonnet) | cazador-alucinaciones (Opus) | Toda entrada con DOI o URL que resuelve y citada en el texto | ✅ 1-dic |
| JJ-10 | Demo < 2 min, notebook 05, blog M3 | dom 29 | implementador (Sonnet) + redactor-tecnico (Sonnet) | auditor-entregables (Haiku) | Corre en CPU < 2 min | ✅ 30-nov |
| JJ-11 | Clon limpio en otra máquina | lun 30 | auditor-reproducibilidad (Haiku) | — | Tabla requisito / resultado / evidencia | ⬜ |

## 5. Puntos calientes de alucinación
- Si el conjunto de Kaggle es real o sintético, y sus columnas (la IA suele describir otro conjunto de viajes).
- NDCG con la ganancia o el descuento mal definidos; Recall@K con el denominador equivocado.
- BPR con el signo invertido; «la BCE con negativos es equivalente a BPR».
- Popularidad calculada con todas las interacciones (fuga).
- Referencias de NCF, BPR, Adam o Grad-CAM con año, autores o DOI equivocados.

## 6. Definición de terminado
Mis tareas ✅; M3 en la app; fundamentación común y bibliografía cerradas; clon limpio aprobado; ≥ 1 hallazgo propio; video
individual grabado.
