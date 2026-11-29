# MEMORIA — estado del Trabajo 3 (≤ 150 líneas)

## Estado
- Spec v0.7. `main` protegida (ruleset `proteger-main`: PR + Code Owners + check `pruebas`; Daniel fusiona). Ramas `dev/*`.
- Blog en GitHub Pages (esqueleto): https://danielgonzalez2709.github.io/Trabajo3_Redes_Neuronales/
- DA-1 en `main` (PR #1): `src/comun/`, `run.py` con 17 subcomandos, blog, serie sintética, CI.
- DA-2/DA-3/DA-4 (PR #2): series reales de M1 en `data/processed/m1/` (6 series, 2021-01-01..2023-12-31), detalle, marcas de
  anómalos, ficha/calidad/diccionario en `results/data/m1/eda/`. Revisados (revisor-spec APROBADO, auditor-fugas sin fuga activa,
  revisor-calidad). `run.py m1-datos` regenera desde `data/raw/m1/` (no versionado; `scripts/descargar_m1.py`).
- DA-5 en `main` (PR #3), publicada en https://trabajo3-redes-neuronales.vercel.app/ (Vercel, Root Directory `app`; producción desde
  `main`): Next.js 16.4.6 estático, datos y ONNX de juguete; contratos en `app/lib/contratos.ts` (núcleo §5.4, §5.6, §5.8, v0.6).
- JJ-1, JJ-2, JJ-3 (M3, `dev/juanjose`, pendientes de PR juntos): `run.py m3-datos` construye `data/processed/m3/*.parquet` y
  `results/data/m3/{eda,particion}/` desde `data/raw/m3/` (Kaggle `amanmehra23/travel-recommendation-dataset`, descarga manual del
  25-nov; no versionado). 999 usuarios, 1 000 destinos (5 lugares), 1 998 interacciones, densidad 0,20 %. Partición (semilla 2026,
  columna `split`): 1 066 train / 326 validación / 606 prueba; 141 usuarios no evaluables; huella `b35cd70b…58e8b8`;
  `tests/test_fuga_m3.py` (53). `run.py m3-eda --config configs/m3/eda.yaml`: 9 hipótesis (H-M3-1 y H-M3-4 no concluyentes;
  H-M3-2/3/5/6 refutadas; H-M3-7/8/9 pendientes para JJ-10); `run.py figures`: 4 figuras en `blog/docs/figures/m3/`; blog 07.
  Revisados por revisor-spec, revisor-calidad, verificador-matematico, auditor-fugas (SIN FUGA) y cazador-alucinaciones. Rótulo de
  fecha: «creación de la versión 1 en Kaggle (2024-01-23)». Investigación: `docs/investigacion/JJ-1_fuentes_m3.md`.
- JO-1 (27-nov), JO-2 (28-nov), JO-3 (28-nov) y JO-4 (29-nov), todas en `dev/jose`, pendientes de PR:
  - JO-1: `run.py m2-datos --config configs/m2/datos.yaml` sobre el .zip de Mendeley (`scripts/descargar_m2.py` verifica SHA-256;
    no versionado): 7 286 imágenes, 10 ilegibles, 7 276 a 224×224 en `data/processed/m2/`; ficha/calidad/diccionario en
    `results/data/m2/eda/`. Fuentes: `docs/investigacion/JO-1_fuentes_m2.md`.
  - JO-2: `run.py m2-eda --config configs/m2/eda.yaml` → `results/data/m2/eda/` (balance 16,3–23,1 %; brillo; muestra anotada de
    100: ángulo κ 0,72 con 19 correcciones; `hipotesis.json` H-M2-1…7) y 4 figuras en `blog/docs/figures/m2/`; blog 06.
  - JO-3: `run.py m2-datos --config configs/m2/particion.yaml`: 341 grupos (mayor 6,1 %); 5 095 / 1 091 / 1 090 por split; 0 pares
    cruzan; huella `e0a6b55a…747370`; fuga residual por conductor declarada en `resumen.json`. Pesos con
    `scripts/descargar_pesos_m2.py` (no versionados). Pruebas `tests/test_fuga_m2*.py`, `tests/test_descargar_pesos_m2.py` (112).
  - JO-4: `python run.py m2 --config configs/m2/referencia.yaml` (`etapa: referencia`): ResNet-18 congelada (caché de JO-3) +
    escalador y logística ajustados solo con train. Rejilla C 1e-7…1e2 (10 valores; con 1e-4…1e2 el óptimo quedaba en el borde);
    C* = 1e-4 por F1 macro de validación (`c_en_borde` = false). Prueba: exactitud 0,543, F1 macro 0,521 (other_activities F1 0,20;
    safe_driving→texting_phone 86 confusiones). 2 565 parámetros entrenables; 245 s con la extracción. Salidas:
    `results/data/m2/summary.json` (`logistica`), `results/data/m2/referencia/`, `models/m2/logistica.npz`. Pruebas
    `tests/test_referencia_m2.py`; suite 810 en verde. Revisados por revisor-spec y revisor-calidad (observaciones aplicadas).
- Adelantado: blog 01, 03 (ficha y calidad), 11 (metodología de IA) y 13; guion del video (`video/guion.md`, 2:30).
- Entrega: mar 1-dic-2026 (hora por confirmar).

## Decisiones vigentes
- Git: solo Daniel fusiona a `main` por PR; cada quien en `dev/<nombre>`; push permitido a otras ramas, nunca a `main`.
- App en Vercel (Next.js estático). Blog en MkDocs Material + hook del Trabajo 2.
- Plantilla común de análisis descriptivo para los 3 módulos (núcleo §5.12); veredicto `pendiente` hasta modelar.
- M1: conjunto `eh75-8ah6` (Supertransporte); DIVIPOLA DANE `gdxc-w37w` (corte 30-dic-2024); rutas 11001↔76001, 11001↔15759 y
  52001↔52356; periodo 2021–2023 (2024 casi vacío, 2020 sin datos en la fuente); `pasajeros` = origen + tránsito; flota con despachos
  de ORIGEN; mayo de 2021 casi vacío → serie completa con marcas y modelos desde `datos.inicio_entrenamiento` (2021-06-01).
- M1: reglas contra fuga del arnés (núcleo §5.3): lista blanca de columnas; test sin excluir anómalos; ventanas desde 2021-06-01;
  rejilla de orígenes anclada al 2023-12-01; composición por clase solo con train.
- Serie sintética: códigos ficticios del departamento `00`. JSON de juguete de la app: en DA-5.
- M3 [DECIDIDO, Juan José, 25-nov; `docs/spec/partes/juanjose.md` §3.1]: interacción = unión de Reviews y UserHistory como implícita
  (no comparten pares); destino = los 1 000 `DestinationID`, con `lugar` (5) para el análisis complementario; partición por usuario;
  `VisitDate` solo descriptiva (3 valores ligados al número de fila; 666 de 999 filas posteriores a la versión 1 de Kaggle,
  2024-01-23); datos generados según la fuente; licencia MIT del campo formal con contradicción documentada; `Name`, `Email` y
  `ReviewText` fuera de procesados y resultados.
- M3 [DECIDIDO, Juan José, 26-nov; `juanjose.md` §3.1, D8–D10]: una partición (`split`) para todos los modelos, con su huella en
  `evidencia`; HPO y parada temprana con validación, modelos finales solo con train, una evaluación en prueba; estadísticas de
  interacciones solo con train (`popularidad_train`); candidatos = catálogo menos historial conocido; clave = `(origen, id_origen)`.
- M2 [DECIDIDO, José, 27-nov; `jose.md` §3.1, D1–D5]: se versionan las 7 276 imágenes legibles en `data/processed/m2/imagenes/`
  (~112 MB; los 10 ilegibles, en `calidad.csv`); 224×224 estirado, bilineal (PIL), RGB, JPEG 85 (la app no recomprime: diferencia
  declarada en `ficha.json`); orientación EXIF antes de redimensionar (113); `ancho`/`alto` originales; ids `m2_NNNNN`.
- M2 [DECIDIDO, José, 27–28-nov; `jose.md` §3.2, D1–D9] JO-3: pHash 64 bits con espejo (d_H ≤ 2) o ResNet-18 congelada (coseno ≥
  0,95), umbrales = los más permisivos que no superan la guarda del 15 %; arista por marca de tiempo ≤ 10 s (D9); estratificación por
  conteo de clases del grupo; semilla 2026; casi duplicados entre clases no se corrigen; fuga por conductor declarada (D5).
- M2 [DECIDIDO, José, 28-nov; `jose.md` §3.1, D6–D9] JO-2: muestra de 100 (20 por clase, una por grupo) anotada en ángulo y vehículo;
  pre-anotación IA revisada por José (no ciega a la clase; `*_humano` es la verdad); partir `eda.py` pospuesto.
- M2 [DECIDIDO por la sesión principal por delegación de José, 29-nov; `jose.md` §3.3, D1–D6] JO-4: GAP de 512 de la caché de JO-3
  (validada con `cache_valida`); `class_weight` ninguno; rejilla de C corregida el 29-nov; una sola evaluación en prueba; determinista
  (una corrida, declarado); `n_parametros` = 2 565 (la ResNet congelada y el escalador, aparte).
- [PROPUESTO por el analista, pendiente de Juan José] umbral de actividad pocas ≤ 2 / muchas ≥ 3; efectos mínimos y criterio de
  veredicto en `configs/m3/eda.yaml` (convención nuestra); emparejamiento léxico preferencia→tipo; K = 5 (K ∈ {1, 3, 5, 10});
  diagnósticos de `resumen.json`; guardas `AJUSTES_SOLO_TRAIN`; `particion.semilla` = 2026.

## Avisos para el equipo
- Windows: clonar en una ruta corta (p. ej. `C:\proy\`; `pip install` falla por el límite de 260 caracteres); usar `.venv\Scripts\python`
  (el `python` del PATH puede ser 3.13).
- M1 (Camila, Andrés): `sin_registro` vale 0 pero no es demanda (enmascarar); `anomalo` nunca como entrada; salto del tránsito en
  11001-15759 desde nov-2022; 2021 muy por debajo de 2022–2023. Ver `docs/investigacion/DA-3_auditoria_fugas.md`.
- M3 (CI y pruebas): el PR de JJ-1 debe incluir `configs/m3/datos.yaml`, `docs/investigacion/JJ-1_kaggle_metadata.json`,
  `tests/fixtures/m3/`, `results/data/m3/particion/resumen.json`, `results/data/m3/eda/*` y `blog/docs/figures/m3/*`. La demo con otra
  semilla redirige a `results/data/m3_demo/` (orden en `configs/m3/datos.yaml`); sin redirigir se pisan archivos versionados.
- M2 (CI): el PR de JO-1 debe incluir `data/processed/m2/`, `results/data/m2/eda/`, `configs/m2/datos.yaml` y `tests/fixtures/m2/`;
  el de JO-2, `configs/m2/eda.yaml` y `results/data/m2/eda/` (con `anotacion/`); el de JO-3, `results/data/m2/particion/` y
  `configs/m2/particion.yaml`; el de JO-4, `configs/m2/referencia.yaml`, `results/data/m2/` y `models/m2/`.
- M2 (JO-4): la demo con `--set` pisa los resultados versionados; redirigir con `--set salida.carpeta=results/data/m2_demo/referencia
  --set salida.summary=results/data/m2_demo/summary.json --set salida.modelo=models/m2_demo/logistica.npz` o restaurar con
  `git checkout -- results/data/m2 models/m2`.
- M2: el artículo declara 400×600 y «October 2024», pero lo medido es 640×480 en el 91 % y fechas de 2019 y 2024-09 (hallazgos de
  datos para el blog). Las citas de Afridi no están en `blog/references.bib` (`TODO(cita)` en blog 06; el `.bib` es compartido →
  PR o coordinar con Juan José). La máquina de José no tiene GPU NVIDIA (afecta JO-6).
- Daniel: `tests/test_no_network.py` corre `run.py figures` en la raíz y reescribe las figuras versionadas de M3; debería escribir en
  un directorio temporal. Tras la suite: `git checkout -- blog/docs/figures/m3/`.

## Pendientes
1. Hora de la entrega y fecha de la sustentación. GPU para las 30 semillas de M2 (JO-6).
2. Daniel: DA-11 (notebook 00), DA-6/DA-7/DA-8 cuando lleguen las exportaciones reales, grabación del video.
3. Juan José: PR de JJ-1 + JJ-2 + JJ-3; confirmar las columnas de `interacciones.parquet` frente a §5.7 (`fecha_visita`,
   `id_origen`, `origen`) y, si se confirman, PR dedicado al núcleo; confirmar umbral, efectos mínimos y `en_el_limite` de JJ-2;
   en JJ-9 verificar Bergsma (2013) y Romano et al. (2006); decidir lo [PROPUESTO] de JJ-3 y el alcance de D10 sobre los 141 usuarios
   sin interacciones; en JJ-4/JJ-5 registrar cada ajuste en `AJUSTES_SOLO_TRAIN` y copiar la huella a `evidencia`; reportar el acierto
   por lugar frente a su línea base del azar.
4. José: PR de JO-1 a JO-4 (en `dev/jose`, sin fusionar); resolver los 5 comentarios `<!-- revisar: José -->` del blog 06; decidir lo
   [PROPUESTO] del análisis de JO-2; partir `eda.py` si sobra tiempo; siguiente tarea JO-5 (CNN propia + ajuste fino); mencionar en el
   blog que la logística es determinista (una corrida); ética (C-6: acuerdo de uso de Zenodo frente a CC BY 4.0 de Mendeley, rostros
   visibles) para JO-11; GPU para JO-6.

## Cacería
- Confirmados: 0 / meta ≥ 5 (≥ 3 categorías, ≥ 1 por módulo). Detalle y evidencia en `alucinaciones/registro.md`.
- Común: H-01 (Código): la marca `\bibliografia` del blog guardada con un backspace (DA-1b).
- M3 (7): JJ-1b ×2 (Datos del mundo real: licencias «piden citar la fuente»; «no comparten vocabulario»); JJ-2 ×3 (método de los p e IC,
  Matemáticas; regla de veredicto distinta de la implementada, Código; «no son umbrales de la literatura», Conceptos, condicionado);
  JJ-3 ×2 («acierto por lugar trivial», Matemáticas; «3 valores de VisitDate posteriores», Datos, menor).
- M2 (8): JO-1 ×1 (JPEG 85 «coherente con la app», Código, menor); JO-2 ×3 (conteo 74/26 frente a 70/30; 19 de 100 corregidas;
  «casi con certeza el mismo conductor»); JO-3 ×3 (ráfagas entre splits; «2 / 0,95 los más estrictos»; «auditor no encontró
  versiones rotadas»); JO-4 ×1 (`--set busqueda.max_iter=2000` «crea una clave ignorada sin error», Código, menor).
- Las inconsistencias del diccionario de M1 son hallazgos de datos, no alucinaciones, salvo que una IA lo haya afirmado con prompt
  literal guardado.

## Bitácora (más reciente arriba)
- 2026-11-29 · José · JO-4 ✅: logística multinomial sobre ResNet-18 congelada (C* = 1e-4, F1 macro 0,521 en prueba), D1–D6; 1 candidato.
- 2026-11-28 · José · JO-2 ✅: descriptivo de M2 (balance, brillo, muestra de 100 pre-anotada y revisada, 7 hipótesis), blog 06; D6–D9; 3 candidatos.
- 2026-11-28 · José · JO-3 ✅: partición sin fuga de M2 (341 grupos, 70/15/15 por clase, 0 pares cruzados), D1–D9; fuga residual declarada; 3 candidatos.
- 2026-11-27 · José · JO-1 ✅: descarga verificada (SHA-256), 7 276 imágenes 224×224 versionadas, ficha/calidad/diccionario de M2, D1–D5; 1 candidato.
- 2026-11-26 · Juan José · JJ-3 ✅ (partición de M3, 1 066 / 326 / 606, `test_fuga_m3.py`, D8–D10; 2 candidatos) y JJ-2 ✅ (descriptivo de M3, 9 hipótesis; 3 candidatos).
- 2026-11-26 · Daniel · DA-7 CAM en la app (CAM ≡ Grad-CAM verificado); DA-5c juguete como fixture; DA-11 esqueleto; Spec v0.7 (§5.7).
- 2026-11-25 · Juan José · JJ-1 ✅ (A y B): fuente de M3 verificada, datos procesados, D1–D7; 2 candidatos.
- 2026-11-24 · Daniel · PR #3 (DA-5, Spec v0.6) fusionado y app en Vercel; PR #2 (DA-2/3/4, Spec v0.3–v0.5); PR #1 (DA-1, Spec v0.2).
- 2026-11-23 · Daniel · Spec v0.1, PLAN, agentes y plantillas del Trabajo 3.
