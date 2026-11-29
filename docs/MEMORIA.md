# MEMORIA — estado del Trabajo 3 (≤ 150 líneas)

## Estado
- Spec v0.7. `main` protegida (ruleset `proteger-main`: PR + Code Owners + check `pruebas`; Daniel fusiona). Ramas `dev/*`.
- Blog publicado en GitHub Pages: https://danielgonzalez2709.github.io/Trabajo3_Redes_Neuronales/ (esqueleto).
- DA-1 (infraestructura) en `main` (PR #1): `src/comun/`, `run.py` con 17 subcomandos, blog, serie sintética, CI.
- DA-2/DA-3/DA-4 terminados el mar 24 (PR #2): series reales de M1 en `data/processed/m1/` (6 series, 2021-01-01..2023-12-31),
  detalle por tipo de despacho y clase de vehículo, marcas de anómalos, ficha/calidad/diccionario en `results/data/m1/eda/`.
  Revisados por revisor-spec (APROBADO), auditor-fugas (sin fuga activa) y revisor-calidad (correcciones aplicadas).
  `run.py m1-datos` regenera todo desde `data/raw/m1/` (no versionado; se reconstruye con `scripts/descargar_m1.py`).
- DA-5 (app) en `main` (PR #3) y publicada en https://trabajo3-redes-neuronales.vercel.app/ (Vercel, cuenta
  danielgonzalez2709, Root Directory = `app`; producción desde `main`, vistas previas por rama): Next.js 16.4.6 estático,
  4 páginas con datos de juguete, ONNX de juguete con onnxruntime-web servido desde la app, contratos en
  `app/lib/contratos.ts` (núcleo §5.4, §5.6, §5.8, v0.6). DA-5c/DA-7/DA-11 en `main` (PR #5).
- JJ-1 (datos de M3) en `main` (PR #6, 27-nov): `run.py m3-datos` desde `data/raw/m3/` (Kaggle `amanmehra23/travel-recommendation-dataset`,
  no versionado). 999 usuarios, 1 000 destinos (5 lugares), 1 998 interacciones, densidad 0,20 %. Rótulo: «creación de la versión
  1 en Kaggle (2024-01-23)». Fuentes: `docs/investigacion/JJ-1_fuentes_m3.md`.
- JJ-2 (descriptivo + caso de uso) en `main` (PR #6): `run.py m3-eda`, `hipotesis.json` (9: 2 no concluyentes, 4 refutadas,
  3 pendientes para JJ-10); `run.py figures` (4 figuras en `blog/docs/figures/m3/`); blog 07. Interacciones ≈ reparto uniforme al azar.
- JJ-3 (partición sin fuga) en `main` (PR #6): `split` en `interacciones.parquet` (semilla 2026; huella `b35cd70b…58e8b8`):
  1 066 / 326 / 606; 141 usuarios no evaluables; `tests/test_fuga_m3.py` (53 pruebas; SIN FUGA).
- JJ-4 y JJ-5 en `main` (PR #9): `run.py m3-hpo` (Optuna TPE, 20 ensayos por modelo, NDCG@5 en validación) y
  `run.py m3 --config configs/m3/base.yaml` (popularidad, MF-ALS, red de dos torres y aleatorio; 30 semillas; demo
  `configs/m3/demo.yaml`, < 2 min). MF: colapso a X = Y = 0 detectado y corregido; mejor ensayo 19 (f = 4, λ ≈ 0,0021, α ≈ 1,485).
  Red: mejor ensayo 18, d = 32, BCE (`base.yaml`); prueba NDCG@5 0,0026 ± 0,0010, Recall@10 0,0098 ± 0,0034 (azar 0,0030
  y 0,0100), 52 192 parámetros: al nivel del azar. Recall@10: popularidad 0,0069, MF 0,0105, aleatorio 0,0096; cobertura@10
  0,025 / 0,101 / 0,997 (red 0,028); todos al nivel del azar (Recall@10 ≈ 0,010 frente a 0,0100 esperado); métricas también por lugar. `src/m3_recomendacion/{red,contenido}.py`, `tests/test_red_m3.py`;
  blog 07; revisado por verificador-matematico, auditor-fugas (SIN FUGA; 20/20 mutantes), revisor-spec y revisor-calidad.
  Detalle en `juanjose.md` y `results/data/m3/summary.json`.
- JJ-7 (exportación de M3 a la app) en `dev/juanjose`, pendiente de PR: `run.py export` → `src/m3_recomendacion/exportar.py`
  (sin `--config`; carga `models/m3/red.{pt,json}`, semilla 0, sin reentrenar; descarta prueba al leer) escribe los 4 JSON reales
  de `app/public/model/m3/` (`juguete: false`; 1,10 MB) y `results/data/m3/embeddings_2d.json` (t-SNE de los v_i, para JJ-6).
  Perfil nuevo: 5 preferencias en el orden del entrenamiento (Aventura, Playas, Ciudad, Historia, Naturaleza) con torre de usuario
  5→64→32 sin id (|Δ| 6,2e-8 frente a la red). 14 casos de paridad; 29 top-5 distintos en 31 selecciones. `tests/test_export_m3.py`
  (54 pruebas); npm 163 y pytest 757 pasadas. Revisado por revisor-spec, auditor-fugas (SIN FUGA) y revisor-calidad (3 de 20 aplicadas).
- M1 en `main` (Camila, PR #7): CA-1..CA-4 ✅ y CA-5 🟨. CA-3: `run.py m1-operacion` escribe `results/data/m1/operacion/`
  (incl. `nomina_semanal.csv`); m_r por ruta (por corredor como sensibilidad, `calibracion.multiplicador`).
- M2 en PR #8 (José): JO-1 (`run.py m2-datos`, Mendeley con SHA-256; 7 276 imágenes 224×224 versionadas, 10 ilegibles) y
  JO-3 (`configs/m2/particion.yaml`: pHash con espejo d_H ≤ 2, ResNet-18 coseno ≥ 0,95 o ráfaga ≤ 10 s → 341 grupos; 5 095 /
  1 091 / 1 090 estratificado; 0 pares cruzan; huella `e0a6b55a…`). Fuga residual por conductor declarada en `resumen.json`
  (`fuga_residual`). Pesos y caché no versionados (`scripts/descargar_pesos_m2.py`). Detalle en `jose.md` §3.1–§3.2.
- Adelantado: blog 01, 03 (ficha y calidad), 08, 11 (metodología de IA) y 13; guion del video (`video/guion.md`, 2:30).
- Entrega: mar 1-dic-2026 (hora por confirmar).

## Decisiones vigentes
- Git: solo Daniel fusiona a `main` por PR; cada quien en `dev/<nombre>`; push permitido a otras ramas, nunca a `main`.
- App en Vercel (Next.js estático). Blog en MkDocs Material + hook del Trabajo 2.
- Plantilla común de análisis descriptivo para los 3 módulos (núcleo §5.12); veredicto `pendiente` hasta modelar.
- M1: conjunto `eh75-8ah6` (Supertransporte); DIVIPOLA DANE `gdxc-w37w` (corte 30-dic-2024).
- M1: rutas 11001↔76001 (Bogotá–Cali), 11001↔15759 (Bogotá–Sogamoso), 52001↔52356 (Pasto–Ipiales); periodo 2021–2023
  (2024 casi vacío y 2020 sin datos en la fuente); `pasajeros` = origen + tránsito; flota con despachos de ORIGEN.
- M1: mayo de 2021 casi vacío → serie completa con marcas; los modelos entrenan desde el 2021-06-01 (`datos.inicio_entrenamiento`).
- M1: reglas contra fuga del arnés (núcleo §5.3): lista blanca de columnas; test sin excluir anómalos; ventanas desde
  2021-06-01; rejilla de orígenes anclada al 2023-12-01 para cubrir el fin de año; composición por clase solo con train.
- M1 negocio (CA-6) [DECIDIDO, Camila, 27-nov]: se implementa con la mejor red de Andrés (AN-5), no con las referencias;
  «próximos 30 días» = origen 2023-12-01; temporada alta = días `fin_de_anio` del horizonte frente a una semana normal sin
  festivos, puentes ni vacaciones escolares. Opciones de flota [DECIDIDO, 27-nov, tras CA-6a y su verificación]: propia =
  propia o vinculada hasta la capacidad máxima fijada (≤ mínima + 20 %, Dec. 1079 art. 2.2.1.4.7.2); arrendada = contrato con
  servicio especial en alta demanda (art. 2.2.1.6.3.5 mod. Dec. 1048/2026; Res. 264/2020); convenio = figura estable (≤ 2 años,
  ruta completa). Sin costos en pesos con fuente oficial: comparación cualitativa.
- M1 calendario [DECIDIDO, Camila, 27-nov]: `fin_de_anio` = 10-dic a 15-ene (Res. 264/2020 MinTransporte, art. 8); antes
  supuesto 15-dic. Cambia `calendario.parquet` (aviso a Andrés).
- Serie sintética: códigos ficticios del departamento `00`. JSON de juguete de la app: en DA-5.
- M3 [DECIDIDO, Juan José, 25-nov; `docs/spec/partes/juanjose.md` §3.1]: interacción = unión de Reviews y UserHistory
  como implícita (no comparten pares); destino = los 1 000 `DestinationID`, con `lugar` (5 lugares) para el análisis
  complementario; partición por usuario (JJ-3; `VisitDate` solo descriptiva: 3 valores ligados al número de fila, 2 de ellos
  (666 de 999 filas) posteriores a la creación de la versión 1 en Kaggle, 2024-01-23); datos generados según la fuente («generated for educational and research purposes»);
  licencia MIT del campo formal con contradicción documentada; `Name`, `Email` y `ReviewText` no pasan a procesados ni a
  resultados.
- M3 [DECIDIDO, Juan José, 26-nov; `juanjose.md` §3.1, D8–D10]: una sola partición en la columna `split` del parquet para
  todos los modelos, con su huella en la `evidencia`; HPO y parada temprana con validación, modelos finales solo con train y
  una evaluación en prueba; toda estadística de interacciones solo con train (`popularidad_train`); candidatos = catálogo
  menos historial conocido (prueba: train ∪ validación; validación: train); clave de una interacción = `(origen, id_origen)`.
- M2 [DECIDIDO, José, 27-nov; `docs/spec/partes/jose.md` §3.1]: D1 se versionan las 7 276 imágenes legibles en
  `data/processed/m2/imagenes/` (~112 MB) y los 10 ilegibles se excluyen y registran en `calidad.csv`; D2 224×224 estirado,
  bilineal (PIL), RGB, JPEG calidad 85 (la app no recomprime: diferencia declarada en `ficha.json`); D3 orientación EXIF antes de
  redimensionar (113 imágenes); D4 `ancho`/`alto` originales tras EXIF, sin `tipo_vehiculo` (la fuente no lo trae), trazabilidad en
  `origen.csv`; D5 ids `m2_NNNNN` por posición en el .zip y `n_variables` = 2.
- M2 [DECIDIDO, José, 27–28-nov; `jose.md` §3.2] JO-3 (D1–D9): pHash 64 bits con espejo (d_H ≤ 2) o ResNet-18 ImageNet congelada (coseno ≥ 0,95),
  umbrales = los más permisivos que no superan la guarda del 15 %; arista por marca de tiempo ≤ 10 s (D9); estratificación por conteo de clases del
  grupo; semilla 2026; pares entre clases = misma escena, otra acción (no se corrigen); fuga por conductor declarada (D5, sin id de conductor).
- M3 [DECIDIDO, Juan José, 27-nov; `juanjose.md` §3.2–§3.3, D11–D14]: referencias = popularidad de train (empates al azar), MF
  implícita por ALS (Hu, Koren y Volinsky, 2008 [VERIFICAR en JJ-9]) y aleatorio con esperado analítico; Recall@K = acierto@K y
  Precision@K = acierto@K/K (1 relevante por usuario); cobertura /1 000; Gini y HHI de exposiciones; acierto por lugar solo
  K ∈ {1, 3} con línea base; búsqueda 20 ensayos NDCG@5 en validación; 30 semillas. λ ≥ (1 + α)σ_max(P_train) ⇔ X = Y = 0 es el
  único mínimo (tope λ ≤ 5,0 y guarda de degeneración de tres condiciones).
- M3 [DECIDIDO, Juan José, 27-nov; `juanjose.md` §3.2, D15–D19]: red de dos torres (usuario: 5 preferencias one-hot + id opcional;
  destino: `tipo` one-hot + id opcional; MLP con ReLU; ids sumados a la salida, índice 0 = «sin id» para perfiles nuevos y destinos
  fríos, «dropout de id»); ninguna popularidad en la red; pérdida `bce` o `bpr` (la búsqueda eligió BCE); negativos uniformes sobre
  catálogo − train; d ∈ {4, 8, 16, 32}; parada temprana por NDCG@5 de validación; la red lee los bloques
  `modelo/perdida/entrenamiento/regularizacion` y en `_presupuesto` «config» gana a `ejecutar_en_experimento`; guarda
  `AJUSTES_SIN_PRUEBA`; `contenido.py` solo lee destinos y usuarios.
- M3 [DECIDIDO, Juan José, 28-nov; `juanjose.md` §3.3b, D20–D25]: se exporta la red de la semilla 0; perfil nuevo = 5 preferencias
  one-hot en el orden del entrenamiento con la MLP de usuario sin id; `destinos.json` con v_i, b_i, `atributos {tipo, lugar}` y
  t-SNE (perplexity 30, PCA, `random_state` 2026); usuarios «Usuario <id>» con historial train ∪ validación (`origen` y `nombre`
  como campos extra) y top-10 de la red sin el historial; `k_defecto` 5, `k_max` 10, desempate por id como texto (el de
  `recomendar.ts`); 14 casos de paridad sin caso «ninguna» (el contrato exige ≥ 1 opción).
- [PROPUESTO por el analista, pendiente de Juan José] umbral de actividad pocas ≤ 2 / muchas ≥ 3; efectos mínimos y criterio de
  veredicto en `configs/m3/eda.yaml`; emparejamiento léxico preferencia→tipo (Beaches→Beach, etc.); K = 5 por defecto y
  K ∈ {1, 3, 5, 10}; diagnósticos de `resumen.json`, guardas `AJUSTES_SOLO_TRAIN` para JJ-4/JJ-5 y `particion.semilla` = 2026.

## Avisos para el equipo
- Windows: clonar en una ruta corta (p. ej. `C:\proy\`); en rutas profundas `pip install` falla por el límite de 260 caracteres.
- Usar siempre `.venv\Scripts\python` (el `python` del PATH puede ser 3.13).
- M1 (Camila, Andrés): `sin_registro` vale 0 pero no es demanda (enmascarar); `anomalo` nunca como entrada; salto del tránsito
  en 11001-15759 desde nov-2022; 2021 muy por debajo de 2022–2023. Ver `docs/investigacion/DA-3_auditoria_fugas.md`.
- M1 operación (Camila → Daniel, 27-nov): `dimensionar()` de Python (CA-3d) usa ρ_r = min(1, ρ·m_r) con m_r por ruta
  calibrado en train, tripulación k = max(k_norma, ⌈t/J_ef⌉), conductores por piernas y nómina semanal N\*; los parámetros
  por ruta llevan `multiplicador_ocupacion`. `app/lib/dimensionar.ts` sigue con la fórmula de juguete de DA-5: los casos de
  paridad (CA-8) fallarán hasta que DA-6 la actualice.
- M1 calendario (Camila → Andrés, 27-nov): `fin_de_anio` empieza el 10-dic (Res. 264/2020); nuevo SHA-256 de
  `calendario.parquet` `c29dc412…ae2fb9` (antes `7478d74a…baecec6`). Reentrenar o reevaluar lo que lo use.
- M2: el artículo declara 400×600 y «October 2024», pero lo medido es 640×480 en el 91 % y fechas de 2019 y septiembre de 2024
  (hallazgos de datos para el blog de M2). El entrenamiento de M2 usa JPEG 85 y la app no recomprime (diferencia declarada).
- M2: la máquina de José no tiene GPU NVIDIA (afecta JO-6).
- M2 (JO-3): `m2-datos` con `datos.yaml` vacía `grupo_duplicado` y `split`; correr después la partición con `particion.yaml`.
- M3: el PR de JJ-1 debe incluir `configs/m3/datos.yaml`, `docs/investigacion/JJ-1_kaggle_metadata.json` y `tests/fixtures/m3/`
  (las pruebas los leen), `results/data/m3/particion/resumen.json` y `results/data/m3/eda/*` con `blog/docs/figures/m3/*` (la CI los necesita).
- M3: la demo en vivo con otra semilla debe redirigir las salidas a `results/data/m3_demo/` (orden en `configs/m3/datos.yaml`);
  sin redirigir se pisan archivos versionados.
- M3/JJ-5: la red se agrega con una entrada en `referencias.MODELOS`, una en `hpo.BUSQUEDAS` y un bloque `<nombre>:` en la config,
  sin tocar `experimento.py`; su `diagnosticos()` debe traer `degenerado`; el bloque `busqueda:` es de la MF y la red tiene el suyo.
- M3, PR de JJ-4 y JJ-5: incluir `results/data/m3/*`, `models/m3/*` (incl. `red.{pt,json}`) y las 4 figuras nuevas.
- M3: `base.yaml` usa `hiperparametros_desde: config` (mejor ensayo); si se repite `m3-hpo`, volver a copiarlo (lo vigilan
  pruebas). Máquina de Juan José: ~0,8 GB libres; un solo proceso con torch a la vez.
- M3/JJ-7 (Daniel, DA-8): los 4 JSON de `app/public/model/m3/` ya son reales; solo hay 3 combinaciones de preferencias en los
  datos (las otras son extrapolación, lo dice el `aviso`); nombres repetidos con `nombresParaMostrar`; `historial[].origen` y
  `historial[].nombre` son extras que el contrato ignora. Regenerar con `run.py export` (≈ 12 s).

## Pendientes
1. Hora de la entrega y fecha de la sustentación.
2. GPU para las 30 semillas de M2.
3. Daniel: DA-11 (notebook 00), DA-6/DA-7/DA-8 cuando lleguen las exportaciones reales (sáb 28), grabación del video.
4. Juan José:
   - PR de JJ-7 (incluir `src/m3_recomendacion/exportar.py`, `tests/test_export_m3.py`, `app/public/model/m3/*.json`,
     `results/data/m3/embeddings_2d.json`, README y `alucinaciones/evidencias/JJ-7/`).
   - Confirmar columnas de `interacciones.parquet` frente a §5.7 (`fecha_visita`, `id_origen`,
     `origen`); si se confirman, PR dedicado al núcleo.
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
5. José: JO-1 y JO-3 en PR #8; JO-2 (descriptivo de M2) como siguiente tarea (el blog de M2 reporta la fuga residual con las cifras de `fuga_residual`); ética (C-6: acuerdo de uso de Zenodo frente a CC BY 4.0 de Mendeley, rostros visibles) para JO-11; GPU para JO-6.

## Cacería
- Hallazgos confirmados: 0 / meta ≥ 5 (≥ 3 categorías, ≥ 1 por módulo). Candidatos: H-01 (Código, común: la marca
  `\bibliografia` del blog guardada con un backspace por el agente de DA-1b; evidencia y pruebas listas).
- Candidatos de M3 (sin número; evidencia en `alucinaciones/evidencias/JJ-<n>/`):
  - JJ-1 (Datos): «las tres licencias piden citar la fuente»; «Preferences y Type no comparten vocabulario».
  - JJ-2 (3): método de los p e IC mal descrito en el blog (Matemáticas); regla de veredicto distinta de la implementada (Código,
    menor); «no son umbrales de la literatura» (Conceptos, condicionado a fuente primaria).
  - JJ-3 (2): «acierto por lugar trivial» (Matemáticas; premisa humana convertida en hecho por orquestador e implementador-experto
    Opus; 204 observados frente a 198,0 por azar); «los 3 valores de VisitDate son posteriores» (Datos, menor).
  - JJ-4 (3): «la mejor MF era X = Y = 0» (Matemáticas; origen en el prompt del orquestador Opus); «la tolerancia 1e-8 detecta el
    colapso / la cota es suficiente, no necesaria» (Código, menor); afirmaciones numéricas del redactor.
  - JJ-5 (3): «personalización = desviación entre usuarios de s_ui» (Matemáticas; origen en el prompt del orquestador Opus);
    «la fracción es 0 si S es constante / está en [0, 1]» en punto flotante (Código, menor); «los fríos quedan por debajo de los
    destinos con train» (Conceptos, menor).
  - JJ-7 (2): `__main__` de `exportar.py` descartaba las opciones y escribía en lo versionado (Código, menor; implementador);
    salto de prueba atribuido a datos crudos faltantes (Código, menor; revisor-spec).
- Candidatos de M2 (sin número; evidencia en `alucinaciones/evidencias/JO-<n>/`):
  - JO-1 (Código, menor; orquestador Opus): «coherente con el preprocesado fijo de la app» omitía la recompresión JPEG.
  - JO-3 (3): «la partición elimina las ráfagas casi iguales entre splits» (Datos del mundo real; implementador-experto Opus; lo detectó auditor-fugas); «2 / 0,95 son los umbrales más estrictos que no superan la guarda del 15 %» (Conceptos, menor; orquestador Opus, sin prompt literal); «el auditor no encontró versiones rotadas o recortadas cruzando splits» (Datos del mundo real, menor; orquestador Opus → implementador-experto); evidencia en `alucinaciones/evidencias/JO-3/`.
- Ver `alucinaciones/registro.md`.
- Las inconsistencias del diccionario de M1 son hallazgos de datos para el blog, no alucinaciones, salvo que una IA haya
  afirmado lo contrario con prompt literal guardado.

## Bitácora (más reciente arriba)
- 2026-11-28 · Juan José · JJ-7 ✅: exportación de M3 a la app (4 JSON reales, semilla 0, paridad 1e-9, 29 top-5 distintos en
  31 selecciones, t-SNE en `embeddings_2d.json`); D20–D25; 2 candidatos a la cacería.
- 2026-11-28 · Daniel · PR #6, #10, #7 y #9 fusionados; conflictos de #7, #9 y #8 resueltos en sus ramas. Revisión de #7 y #8 → arreglos de infraestructura: CI con torchvision de
  CPU (fallaba el #8), `results/**` y `*.csv` byte a byte en `.gitattributes` (huellas SHA-256 en Windows) y `test_no_network`
  ya no reescribe las figuras versionadas. En clones de Windows existentes: borrar `results/` y `tests/fixtures/` y luego `git checkout -- results tests/fixtures`.
- 2026-11-28 · José · JO-3 ✅: partición sin fuga de M2 (341 grupos, 70/15/15 por clase, huella `e0a6b55a…`, 0 pares cruzados), D1–D9 en `jose.md` §3.2; fuga residual por conductor declarada; 3 candidatos a la cacería.
- 2026-11-27 · Juan José · JJ-4 ✅ (referencias @K; MF colapsada a X = Y = 0 detectada y corregida; D11–D14) y JJ-5 ✅ (red de
  dos torres, BCE/BPR, 20 ensayos y 30 semillas, al nivel del azar; D15–D19; [PROPUESTO] → [DECIDIDO]); blog 07; `base.yaml` con
  `config`; R-1..R-19 sin aplicar; 6 candidatos.
- 2026-11-27 · Camila · CA-1, CA-2, CA-3 (CA-3d/e: tripulación, m_r por ruta, nómina N\*) y CA-4 ✅; CA-5 🟨 (falta arnés AN-1);
  CA-6/CA-6a (horizonte, temporada alta, costos y marco legal) y CA-1c (`fin_de_anio` desde el 10-dic); 2 candidatos.
- 2026-11-27 · José · JO-1 ✅: descarga verificada (SHA-256), 7 276 imágenes 224×224 versionadas, ficha/calidad/diccionario de M2,
  D1–D5 en `jose.md` §3.1; 1 candidato a la cacería.
- 2026-11-26 · Juan José · JJ-3 ✅ y JJ-2 ✅: partición sin fuga de M3 (1 066 / 326 / 606; `test_fuga_m3.py`; D8–D10) y descriptivo
  (9 hipótesis, 4 figuras, blog 07); corrección del rótulo de fecha de JJ-1; 5 candidatos.
- 2026-11-26 · Daniel · DA-7 CAM pintado en la app y CAM ≡ Grad-CAM verificado (verificador-matematico: aprobado con
  observaciones, aplicadas); DA-11 esqueleto del notebook 00; borrador del blog 08; condiciones del ONNX real en la spec de José.
- 2026-11-26 · Daniel · DA-5c (aviso de Juan José): juguete como fixture (`app/tests/fixtures/juguete/`), pruebas de lo
  servido válidas para modelos reales, nombres repetidos de M3 como «Nombre (#id)»; Spec v0.7 (§5.7 columnas reales de M3).
- 2026-11-25 · Juan José · JJ-1 ✅ (fases A y B): inventario y fuente de M3, datos procesados, ficha/calidad/diccionario, D1–D7; 2 candidatos.
- 2026-11-24 · Daniel · PR #3 fusionado; app publicada en Vercel (DA-5 ✅); URL en README, blog y guion.
- 2026-11-24 · Daniel · DA-5 app con contratos (Spec v0.6) y PR #3; blog 01/03/11/13 y guion del video adelantados; H-01.
- 2026-11-24 · Daniel · DA-2/DA-3/DA-4 terminados (series reales de M1) y en PR #2; Spec v0.3–v0.5 (periodo, tránsito,
  mayo-2021, reglas contra fuga); Pages activo; check `pruebas` obligatorio en `main`.
- 2026-11-24 · Daniel · DA-1 fusionado en `main` (PR #1); Spec v0.2.
- 2026-11-23 · Daniel · Spec v0.1, PLAN, agentes y plantillas del Trabajo 3.
