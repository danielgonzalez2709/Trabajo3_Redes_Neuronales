# MEMORIA — estado del Trabajo 3 (≤ 150 líneas)

## Estado
- Spec v0.8. `main` protegida (ruleset `proteger-main`: PR + Code Owners + check `pruebas`; Daniel fusiona). Ramas `dev/*`.
- Blog publicado en GitHub Pages: https://danielgonzalez2709.github.io/Trabajo3_Redes_Neuronales/ (esqueleto).
- Daniel en `main`: DA-1 infraestructura (PR #1); DA-2/3/4 series reales de M1 en `data/processed/m1/` (6 series, 2021–2023, marcas de anómalos; `run.py m1-datos` desde `data/raw/m1/`, PR #2); DA-5
  app en https://trabajo3-redes-neuronales.vercel.app/ (Vercel, Root Directory `app`, producción desde `main`; contratos en `app/lib/contratos.ts`); DA-5c/DA-7/DA-11 (PR #5).
- M3 en `main` (Juan José): JJ-1..JJ-3 (PR #6: datos de Kaggle `amanmehra23/travel-recommendation-dataset`, 999 usuarios,
  1 000 destinos en 5 lugares, 1 998 interacciones; descriptivo con 9 hipótesis; partición 1 066 / 326 / 606, huella `b35cd70b…`,
  SIN FUGA) y JJ-4/JJ-5 (PR #9: popularidad, MF-ALS, aleatorio y red de dos torres; 20 ensayos y 30 semillas; todos al nivel
  del azar, p. ej. Recall@10 ≈ 0,010 frente a 0,0100 esperado; métricas también por lugar). Demo `configs/m3/demo.yaml` (< 2 min). Detalle en `juanjose.md` y `results/data/m3/summary.json`.
- JJ-7 en PR #11: `run.py export` (`src/m3_recomendacion/exportar.py`, red de la semilla 0 sin reentrenar) escribe los 4 JSON reales de
  `app/public/model/m3/` (1,10 MB) y `results/data/m3/embeddings_2d.json`; 14 casos de paridad; SIN FUGA (auditor-fugas).
- M1 en `main` (Camila, PR #7): CA-1..CA-4 ✅ y CA-5 🟨. CA-3: `run.py m1-operacion` escribe `results/data/m1/operacion/` (incl. `nomina_semanal.csv`); m_r por ruta (por corredor como sensibilidad,
  `calibracion.multiplicador`).
- M1 (Andrés): AN-1 ✅ (arnés `src/m1_demanda/evaluacion.py`, resultados en `results/data/m1/evaluacion/`) y AN-2 ✅ (`src/m1_demanda/perdidas.py`). MASE de prueba: ingenuo 1,357; regresión 1,099. Guía:
  `src/m1_demanda/README_evaluacion.md`. AN-3 ✅ (`ventanas.py`, `redes.py`, guía `README_redes.md`): MASE de validación GRU 1,067 y MLP 1,102 (optimista) frente a regresión 1,221 e ingenuo 1,368; cobertura del P90 en 11001-15759 ≈ 0,50.
- M2 en `main` (José, PR #8): JO-1 (`run.py m2-datos`; 7 276 imágenes 224×224 versionadas, 10 ilegibles) y JO-3 (`configs/m2/particion.yaml`: 341 grupos; 5 095 / 1 091 / 1 090; 0 pares cruzan; huella `e0a6b55a…`; fuga residual por conductor declarada). Detalle en `jose.md` §3.1–§3.2.
- M2 en `dev/jose`, pendientes de PR (José): JO-2 (`run.py m2-eda --config configs/m2/eda.yaml`: balance 16,3–23,1 %, brillo, muestra anotada de 100 con κ ángulo 0,72, H-M2-1…7, blog 06) y JO-4 (`run.py m2 --config configs/m2/referencia.yaml`: logística sobre ResNet-18 congelada; C* = 1e-4 de 1e-7…1e2, interior; prueba exactitud 0,543, F1 macro 0,521; 2 565 parámetros; `results/data/m2/summary.json`).
- Adelantado: blog 01, 03, 08, 11 y 13; guion del video (`video/guion.md`, 2:30). Entrega: mar 1-dic-2026 (hora por confirmar).

## Decisiones vigentes
- App en Vercel (Next.js estático). Blog en MkDocs Material + hook del Trabajo 2.
- Plantilla común de análisis descriptivo para los 3 módulos (núcleo §5.12); veredicto `pendiente` hasta modelar.
- M1: conjunto `eh75-8ah6` (Supertransporte); DIVIPOLA DANE `gdxc-w37w` (corte 30-dic-2024).
- M1: rutas 11001↔76001 (Bogotá–Cali), 11001↔15759 (Bogotá–Sogamoso), 52001↔52356 (Pasto–Ipiales); periodo 2021–2023 (2024 casi vacío y 2020 sin datos en la fuente); `pasajeros` = origen + tránsito;
  flota con despachos de ORIGEN.
- M1: mayo de 2021 casi vacío → serie completa con marcas; los modelos entrenan desde el 2021-06-01 (`datos.inicio_entrenamiento`).
- M1: reglas contra fuga del arnés (núcleo §5.3): lista blanca de columnas; test sin excluir anómalos; ventanas desde 2021-06-01; rejilla de orígenes anclada al 2023-12-01 para cubrir el fin de año;
  composición por clase solo con train.
- M1 negocio (CA-6) [DECIDIDO, Camila, 27-nov]: se implementa con la mejor red de Andrés (AN-5), no con las referencias; «próximos 30 días» = origen 2023-12-01; temporada alta = días `fin_de_anio` del
  horizonte frente a una semana normal sin festivos, puentes ni vacaciones escolares. Opciones de flota [DECIDIDO, 27-nov, tras CA-6a y su verificación]: propia = propia o vinculada hasta la capacidad
  máxima fijada (≤ mínima + 20 %, Dec. 1079 art. 2.2.1.4.7.2); arrendada = contrato con servicio especial en alta demanda (art. 2.2.1.6.3.5 mod. Dec. 1048/2026; Res. 264/2020); convenio = figura
  estable (≤ 2 años, ruta completa). Sin costos en pesos con fuente oficial: comparación cualitativa.
- M1 calendario [DECIDIDO, Camila, 27-nov]: `fin_de_anio` = 10-dic a 15-ene (Res. 264/2020 MinTransporte, art. 8); antes supuesto 15-dic. Cambia `calendario.parquet` (aviso a Andrés).
- M1 [DECIDIDO, Andrés, 28–29-nov; `andres.md` §3.1–§3.2]: D1–D7 y A1–A7. Búsqueda ≤ 2022-09-30 con 9 orígenes de validación (2022-10-06 … 2022-12-01); prueba = 40 orígenes de Camila (huella
  `7b248080…`); `ajustar()` sin `sin_registro` (NaN en `pasajeros`); `mase_12m`; los 2 anómalos de train sí entran en la pérdida; el arnés exige `modelo.fin` (núcleo §5.3, regla 6); regla 0.9 =
  conocible en el origen (declararlo en el blog). Redes: R1–R12 y B1–B8 (`andres.md` §3.3): modelo global con embedding, k₀ por ruta desde train y sin weight decay, parada temprana fuera de `ajustar()`, `hilos: 1`.
- Serie sintética: códigos ficticios del departamento `00`. JSON de juguete de la app: en DA-5.
- M3 [DECIDIDO, Juan José, 25-nov; `docs/spec/partes/juanjose.md` §3.1]: interacción = unión de Reviews y UserHistory
  como implícita (no comparten pares); destino = los 1 000 `DestinationID`, con `lugar` (5 lugares) para el análisis
  complementario; partición por usuario (JJ-3; `VisitDate` solo descriptiva: 3 valores ligados al número de fila, 2 de ellos
  (666 de 999 filas) posteriores a la creación de la versión 1 en Kaggle, 2024-01-23); datos generados según la fuente («generated for educational and research purposes»);
  licencia MIT del campo formal con contradicción documentada; `Name`, `Email` y `ReviewText` no pasan a procesados ni a resultados.
- M3 [DECIDIDO, Juan José, 26-nov; `juanjose.md` §3.1, D8–D10]: una sola partición en la columna `split` del parquet para
  todos los modelos, con su huella en la `evidencia`; HPO y parada temprana con validación, modelos finales solo con train y
  una evaluación en prueba; toda estadística de interacciones solo con train (`popularidad_train`); candidatos = catálogo
  menos historial conocido (prueba: train ∪ validación; validación: train); clave de una interacción = `(origen, id_origen)`.
- M2 [DECIDIDO, José, 27-nov; `docs/spec/partes/jose.md` §3.1]: D1 se versionan las 7 276 imágenes legibles en `data/processed/m2/imagenes/` (~112 MB) y los 10 ilegibles se excluyen y registran en `calidad.csv`; D2 224×224 estirado, bilineal (PIL), RGB, JPEG calidad 85 (la app no recomprime: diferencia declarada en `ficha.json`); D3 orientación EXIF antes de redimensionar (113 imágenes); D4 `ancho`/`alto` originales tras EXIF, sin `tipo_vehiculo` (la fuente no lo trae), trazabilidad en `origen.csv`; D5 ids `m2_NNNNN` por posición en el .zip y `n_variables` = 2.
- M2 [DECIDIDO, José, 27–28-nov; `jose.md` §3.2] JO-3 (D1–D9): pHash 64 bits con espejo (d_H ≤ 2) o ResNet-18 ImageNet congelada (coseno ≥ 0,95), umbrales = los más permisivos que no superan la guarda del 15 %; arista por marca de tiempo ≤ 10 s (D9); estratificación por conteo de clases del grupo; semilla 2026; pares entre clases = misma escena, otra acción (no se corrigen); fuga por conductor declarada (D5, sin id de conductor).
- M2 [DECIDIDO, José, 28-nov; `jose.md` §3.1, D6–D9] JO-2: muestra de 100 (20 por clase, una por grupo) anotada en ángulo y vehículo; pre-anotación IA revisada por José (no ciega a la clase; `*_humano` es la verdad); partir `eda.py` pospuesto.
- M2 [DECIDIDO por la sesión principal por delegación de José, 29-nov; `jose.md` §3.3, D1–D6] JO-4: GAP de la caché de JO-3; escalador y logística solo con train; C por F1 macro de validación (rejilla ampliada por óptimo en el borde); determinista (una corrida).
- M3 [DECIDIDO, Juan José, 27-nov; `juanjose.md` §3.2–§3.3, D11–D14]: referencias = popularidad de train (empates al azar), MF
  implícita por ALS (Hu, Koren y Volinsky, 2008 [VERIFICAR en JJ-9]) y aleatorio con esperado analítico; Recall@K = acierto@K y
  Precision@K = acierto@K/K (1 relevante por usuario); cobertura /1 000; Gini y HHI de exposiciones; acierto por lugar solo
  K ∈ {1, 3} con línea base; búsqueda 20 ensayos NDCG@5 en validación; 30 semillas. λ ≥ (1 + α)σ_max(P_train) ⇔ X = Y = 0 es el
  único mínimo (tope λ ≤ 5,0 y guarda de degeneración de tres condiciones).
- M3 [DECIDIDO, Juan José, 27-nov; `juanjose.md` §3.2, D15–D19]: red de dos torres (usuario: 5 preferencias one-hot + id opcional;
  destino: `tipo` one-hot + id opcional; MLP con ReLU; ids sumados a la salida, índice 0 = «sin id» para perfiles nuevos y destinos
  fríos, «dropout de id»); ninguna popularidad en la red; pérdida `bce` o `bpr` (la búsqueda eligió BCE); negativos uniformes sobre
  catálogo − train; d ∈ {4, 8, 16, 32}; parada temprana por NDCG@5 de validación; la red lee los bloques
  `modelo/perdida/entrenamiento/regularizacion` y en `_presupuesto` «config» gana a `ejecutar_en_experimento`; guarda `AJUSTES_SIN_PRUEBA`; `contenido.py` solo lee destinos y usuarios.
- M3 [DECIDIDO, Juan José, 28-nov; `juanjose.md` §3.3b, D20–D25]: se exporta la red de la semilla 0; perfil nuevo = 5 preferencias
  one-hot en el orden del entrenamiento con la MLP de usuario sin id; `destinos.json` con v_i, b_i, `atributos {tipo, lugar}` y
  t-SNE (perplexity 30, PCA, `random_state` 2026); usuarios «Usuario <id>» con historial train ∪ validación (`origen` y `nombre`
  como campos extra) y top-10 de la red sin el historial; `k_defecto` 5, `k_max` 10, desempate por id como texto (el de
  `recomendar.ts`); 14 casos de paridad sin caso «ninguna» (el contrato exige ≥ 1 opción).
- [PROPUESTO por el analista, pendiente de Juan José] umbral de actividad pocas ≤ 2 / muchas ≥ 3; efectos mínimos y criterio de
  veredicto en `configs/m3/eda.yaml`; emparejamiento léxico preferencia→tipo (Beaches→Beach, etc.); K = 5 por defecto y
  K ∈ {1, 3, 5, 10}; diagnósticos de `resumen.json`, guardas `AJUSTES_SOLO_TRAIN` para JJ-4/JJ-5 y `particion.semilla` = 2026.

## Avisos para el equipo
- Windows: clonar en una ruta corta (p. ej. `C:\proy\`); en rutas profundas `pip install` falla por el límite de 260 caracteres. Usar siempre `.venv\Scripts\python` (el `python` del PATH puede ser 3.13).
- M1 (Camila, Andrés): `sin_registro` vale 0 pero no es demanda (enmascarar); `anomalo` nunca como entrada; salto del tránsito en 11001-15759 desde nov-2022; 2021 muy por debajo de 2022–2023. Ver
  `docs/investigacion/DA-3_auditoria_fugas.md`.
- M1 operación (Camila → Daniel, 27-nov): `dimensionar()` de Python (CA-3d) usa ρ_r = min(1, ρ·m_r) con m_r por ruta calibrado en train, tripulación k = max(k_norma, ⌈t/J_ef⌉), conductores por piernas
  y nómina semanal N\*; los parámetros por ruta llevan `multiplicador_ocupacion`. `app/lib/dimensionar.ts` sigue con la fórmula de juguete de DA-5: los casos de paridad (CA-8) fallarán hasta que DA-6
  la actualice.
- M1 (Andrés → Camila): CA-5 ya se puede cerrar con `metricas_desde_archivo`; por hablar: 48 orígenes de prueba (primero 2023-01-06). AN-4: `n_jobs=1` y `particion_oficial`. Daniel/Juan José: la suite reescribe `app/public/model/m3/*.json` (`test_no_network` corre
  `export` sin redirigir). Las dos `pinball` (evaluación y pérdidas) tienen orden opuesto de argumentos.
- M2: el artículo declara 400×600 y «October 2024», pero lo medido es 640×480 en el 91 % y fechas de 2019 y septiembre de 2024 (hallazgos de datos para el blog de M2). El entrenamiento de M2 usa JPEG
  85 y la app no recomprime (diferencia declarada).
- M2: la máquina de José no tiene GPU NVIDIA (afecta JO-6).
- M2 (JO-3): `m2-datos` con `datos.yaml` vacía `grupo_duplicado` y `split`; correr después la partición con `particion.yaml`.
- M2 (JO-4): la demo con `--set` pisa lo versionado; redirigir `salida.carpeta`, `salida.summary` y `salida.modelo` a `results/data/m2_demo/` y `models/m2_demo/`, o restaurar con `git checkout -- results/data/m2 models/m2`.
- M3: la demo en vivo con otra semilla debe redirigir las salidas a `results/data/m3_demo/` (orden en `configs/m3/datos.yaml`); sin redirigir se pisan archivos versionados.
- M3/JJ-5: la red se agrega con una entrada en `referencias.MODELOS`, una en `hpo.BUSQUEDAS` y un bloque `<nombre>:` en la config,
  sin tocar `experimento.py`; su `diagnosticos()` debe traer `degenerado`; el bloque `busqueda:` es de la MF y la red tiene el suyo.
- M3: `base.yaml` usa `hiperparametros_desde: config` (mejor ensayo); si se repite `m3-hpo`, volver a copiarlo (lo vigilan
  pruebas). Máquina de Juan José: ~0,8 GB libres; un solo proceso con torch a la vez.
- M3/JJ-7 (Daniel, DA-8): los 4 JSON de `app/public/model/m3/` ya son reales; solo hay 3 combinaciones de preferencias en los
  datos (las otras son extrapolación, lo dice el `aviso`); nombres repetidos con `nombresParaMostrar`; `historial[].origen` y
  `historial[].nombre` son extras que el contrato ignora. Regenerar con `run.py export` (≈ 12 s).

## Pendientes
1. Hora de la entrega y fecha de la sustentación; GPU para las 30 semillas de M2.
2. Daniel: DA-6 (espera AN-5), DA-7 con el ONNX real (JO-7/JO-9), DA-8 (M3 ya real), DA-9/DA-10/DA-12; celdas de DA-11.
3. Juan José:
   - Confirmar columnas de `interacciones.parquet` frente a §5.7 (`fecha_visita`, `id_origen`, `origen`); si se confirman, PR dedicado al núcleo.
   - Decidir lo [PROPUESTO]: JJ-2 (umbral, efectos mínimos, `en_el_limite`); JJ-3 (diagnósticos, guardas, nombre de la semilla);
     JJ-4 (rangos, tope λ = 5,0, tolerancia 1e-8, semilla del sampler 2026, `n_parametros` = 1 000 conteos, respaldo MF
     16/0,1/10/10, grupo vacío `{"n_usuarios": 0}`). Lo [PROPUESTO] de JJ-5 ya es [DECIDIDO, 27-nov].
   - Alcance de D10 sobre los 141 usuarios sin interacciones (sin verdad de terreno; los nuevos de la pregunta de negocio 1 se
     simulan en JJ-6 y deben reentrenar sin sus interacciones: poner índice 0 no oculta el historial, auditor-fugas).
   - JJ-4/JJ-5: registrar cada ajuste en `AJUSTES_SOLO_TRAIN` y copiar la huella a `evidencia`; reportar el acierto por lugar
     frente al azar (K = 3: red 0,2308 frente a 0,4883); JJ-4: guarda de auditor-fugas en `test_fuga_m3.py` y `Aleatorio` en
     `AJUSTES_SOLO_TRAIN`; menores N1 (precedencia de `ejecutar_en_experimento` frente a `hiperparametros_desde`), N3
     (`diagnosticos["degenerado"]` obligatorio), N5, N6–N8; el mejor λ quedó cerca del límite inferior (1e-3).
   - JJ-5, no bloqueante (no se aplican por ahora): R-1 a R-19 del revisor-calidad, 2.ª vuelta (`juanjose.md` §3.2).
   - JJ-7, no bloqueante: hallazgos 2–5 y 9–20 del revisor-calidad (partir `exportar()`, duplicación con `generar_juguetes_app.py`,
     miembros privados de `RedDosTorres`, mensaje si falta `red.pt`); texto de `aviso`/`modelo` de los JSON y «141 usuarios» a mano en `usuarios.json["modelo"]` (auditor-fugas O1).
   - JJ-9: verificar Bergsma (2013), Romano et al. (2006), Hu et al. (2008; DOI 10.1109/ICDM.2008.22 según el verificador),
     Rendle et al. (2009; BPR, `TODO(cita)`) y la cifra de páginas; `torch.optim.Adam` a la bibliografía si JJ-8 la cita.
4. José: PR de JO-2 + JO-4; resolver los 5 `<!-- revisar: José -->` del blog 06; lo [PROPUESTO] de JO-2; siguiente JO-5 (CNN propia + ajuste fino); en el blog, que la logística es determinista; ética (C-6, Zenodo frente a CC BY 4.0, rostros) para JO-11; GPU para JO-6.
5. Andrés: confirmar los candidatos de AN-1/AN-2/AN-3; AN-4 (búsqueda) y AN-5; `TODO(cita)` de MASE, pinball, Poisson y binomial negativa; blog (A7).

## Cacería
- Hallazgos confirmados: 0 / meta ≥ 5 (≥ 3 categorías, ≥ 1 por módulo). Candidatos: H-01 (Código, común: la marca `\bibliografia` del blog guardada con un backspace por el agente de DA-1b; evidencia y
  pruebas listas).
- Candidatos de M3 (sin número; evidencia en `alucinaciones/evidencias/JJ-<n>/`):
  - JJ-1 (Datos): «las tres licencias piden citar la fuente»; «Preferences y Type no comparten vocabulario».
  - JJ-2 (3): método de los p e IC mal descrito en el blog (Matemáticas); regla de veredicto distinta de la implementada (Código,
    menor); «no son umbrales de la literatura» (Conceptos, condicionado a fuente primaria).
  - JJ-3 (2): «acierto por lugar trivial» (Matemáticas; premisa humana convertida en hecho por orquestador e implementador-experto
    Opus; 204 observados frente a 198,0 por azar); «los 3 valores de VisitDate son posteriores» (Datos, menor).
  - JJ-4 (3): «la mejor MF era X = Y = 0» (Matemáticas; origen en el prompt del orquestador Opus); «la tolerancia 1e-8 detecta el
    colapso / la cota es suficiente, no necesaria» (Código, menor); afirmaciones numéricas del redactor.
  - JJ-5 (3): «personalización = desviación entre usuarios de s_ui» (Matemáticas; origen en el prompt del orquestador Opus);
    «la fracción es 0 si S es constante / está en [0, 1]» en punto flotante (Código, menor); «los fríos quedan por debajo de los destinos con train» (Conceptos, menor).
  - JJ-7 (2): `__main__` de `exportar.py` descartaba las opciones y escribía en lo versionado (Código, menor; implementador);
    salto de prueba atribuido a datos crudos faltantes (Código, menor; revisor-spec).
- Candidatos de M1 (sin número): AN-1 (Código, menor: prueba de perturbación); AN-2 (Código: gradiente en k = 1e4; 3 menores de docstring); AN-3 (Código: «bit a bit en CPU»; 3 menores). Evidencia en `alucinaciones/evidencias/AN-{1,2,3}/`.
- Candidatos de M2 (8, sin número; evidencia en `alucinaciones/evidencias/JO-<n>/`): JO-1 ×1 (JPEG 85 «coherente con la app», Código); JO-2 ×3 (conteo 74/26 frente a 70/30; 19 de 100 corregidas; «casi con certeza el mismo conductor»); JO-3 ×3 (ráfagas entre splits; «2 / 0,95 los más estrictos»; «el auditor no encontró versiones rotadas»); JO-4 ×1 (`--set` con clave inexistente «se ignora sin error», Código, menor).
- Ver `alucinaciones/registro.md`.
- Las inconsistencias del diccionario de M1 son hallazgos de datos para el blog, no alucinaciones, salvo que una IA haya afirmado lo contrario con prompt literal guardado.

## Bitácora (más reciente arriba)
- 2026-11-29 · José · JO-4 ✅: logística sobre ResNet-18 congelada (F1 macro 0,521 en prueba), D1–D6; 1 candidato. Merge de `main` en `dev/jose`.
- 2026-11-29 · Andrés · AN-1 y AN-2 ✅ (suite 2055 en verde); núcleo v0.8 (`modelo.fin`); candidatos en el registro; AN-3 ✅ (redes y pruebas contra fuga). Daniel fusiona #12 y #13.
- 2026-11-28 · Juan José · JJ-7 ✅: exportación de M3 a la app (4 JSON reales, paridad 1e-9, t-SNE); D20–D25; 2 candidatos.
- 2026-11-28 · Daniel · PR #6, #10, #7, #9 y #8 fusionados y conflictos resueltos; arreglos de CI (torchvision de CPU), `.gitattributes` (CSV byte a byte)
  y `test_no_network`. Clones de Windows: borrar `results/` y `tests/fixtures/` y luego `git checkout -- results tests/fixtures`.
- 2026-11-28 · José · JO-3 ✅ (partición sin fuga de M2, 341 grupos, huella `e0a6b55a…`, D1–D9; 3 candidatos) y JO-2 ✅ (descriptivo de M2, muestra de 100 revisada, 7 hipótesis, blog 06; D6–D9; 3 candidatos).
- 2026-11-27 · Juan José JJ-4/JJ-5 ✅ (D11–D19, 6 candidatos) · Camila CA-1..CA-4 ✅, CA-5 🟨, CA-6/CA-6a y CA-1c (2 candidatos) ·
  José JO-1 ✅ (7 276 imágenes, D1–D5, 1 candidato).
- 2026-11-23..26 · Spec v0.1–v0.7; Daniel DA-1..DA-5c, DA-7 (CAM) y DA-11 (PR #1–#5); Juan José JJ-1..JJ-3 (PR #6, 27-nov). Detalle en `git log` y en la sección Estado.
