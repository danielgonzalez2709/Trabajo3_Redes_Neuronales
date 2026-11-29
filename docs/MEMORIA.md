# MEMORIA — estado del Trabajo 3 (≤ 150 líneas)

## Estado
- Spec v0.7. `main` protegida (ruleset `proteger-main`: PR + Code Owners + check `pruebas`; Daniel fusiona). Ramas `dev/*`.
- Blog publicado en GitHub Pages: https://danielgonzalez2709.github.io/Trabajo3_Redes_Neuronales/ (esqueleto).
- DA-1 (infraestructura) en `main` (PR #1): `src/comun/`, `run.py` con 17 subcomandos, blog, serie sintética, CI.
- DA-2/DA-3/DA-4 terminados el mar 24 (PR #2): series reales de M1 en `data/processed/m1/` (6 series, 2021-01-01..2023-12-31),
  detalle por tipo de despacho y clase de vehículo, marcas de anómalos, ficha/calidad/diccionario en `results/data/m1/eda/`.
  Revisados por revisor-spec (APROBADO), auditor-fugas (sin fuga activa) y revisor-calidad. `run.py m1-datos` regenera todo desde
  `data/raw/m1/` (no versionado; `scripts/descargar_m1.py`).
- DA-5 (app) en `main` (PR #3) y publicada en https://trabajo3-redes-neuronales.vercel.app/ (Vercel, cuenta
  danielgonzalez2709, Root Directory = `app`; producción desde `main`, vistas previas por rama): Next.js 16.4.6 estático,
  4 páginas con datos de juguete, ONNX de juguete con onnxruntime-web servido desde la app, contratos en
  `app/lib/contratos.ts` (núcleo §5.4, §5.6, §5.8, v0.6).
- JJ-1 (datos de M3) terminado en `dev/juanjose` el mié 25, pendiente de PR: `run.py m3-datos` construye
  `data/processed/m3/{destinos,usuarios,interacciones}.parquet` y `results/data/m3/eda/{ficha,calidad,diccionario}`
  desde `data/raw/m3/` (Kaggle `amanmehra23/travel-recommendation-dataset`, descarga manual del 25-nov; no versionado).
  999 usuarios, 1 000 destinos (5 lugares), 1 998 interacciones (999 reseñas + 999 historial), densidad 0,20 %.
  Revisado por revisor-spec y revisor-calidad (aprobados en la 2.ª vuelta) y cazador-alucinaciones (0 afirmaciones
  incorrectas vigentes). Investigación: `docs/investigacion/JJ-1_fuentes_m3.md`. Rótulo de fecha: «creación de la versión 1 en Kaggle (2024-01-23)».
- JJ-2 (descriptivo de M3 + caso de uso) terminado en `dev/juanjose` el jue 26, pendiente de PR junto con JJ-1: `run.py m3-eda --config configs/m3/eda.yaml` escribe en `results/data/m3/eda/` las tablas de actividad, concentración, calificaciones, coincidencia preferencia–tipo, pruebas e `hipotesis.json` (9 hipótesis: H-M3-1 y H-M3-4 no concluyentes, H-M3-2/3/5/6 refutadas, H-M3-7/8/9 pendientes para JJ-10); `run.py figures` genera 4 figuras en `blog/docs/figures/m3/` (cola larga, Lorenz, preferencias × tipo, calificaciones); blog 07 con caso de uso y las 7 subsecciones. Las interacciones se parecen a un reparto uniforme al azar (sin cola larga más allá del azar). Revisado por revisor-spec (aprobado), verificador-matematico (aprobado en la 2.ª vuelta), revisor-calidad (2 vueltas; el último bloqueante lo corrigió la sesión principal) y cazador-alucinaciones.
- JJ-3 (partición sin fuga de M3) terminado en `dev/juanjose` el jue 26, pendiente de PR junto con JJ-1 y JJ-2: `run.py m3-datos`
  agrega `split` ∈ {train, validacion, prueba} a `interacciones.parquet` (semilla `particion.semilla` = 2026) y escribe
  `results/data/m3/particion/resumen.json` (conteos, diagnósticos, SHA-256 del parquet y huella `b35cd70b…58e8b8`). 1 066 train /
  326 validación / 606 prueba; 858 usuarios con interacciones, 141 no evaluables. `src/m3_recomendacion/particion.py`
  (`asignar_split`, `popularidad_train`, `historial_conocido`, `candidatos`); `tests/test_fuga_m3.py` (53 pruebas; mutantes
  detectados). Revisado por auditor-fugas (SIN FUGA), revisor-spec (aprobado en la 2.ª vuelta) y revisor-calidad (aprobado en la
  2.ª vuelta, más un ajuste de la sesión principal). Blog 07: subsección «Partición».
- JO-1 (datos de M2) terminado en `dev/jose` el vie 27, pendiente de PR: `run.py m2-datos --config configs/m2/datos.yaml` lee
  `data/raw/m2/` (Mendeley, un .zip; se baja con `scripts/descargar_m2.py`, que verifica SHA-256; no versionado) y escribe
  `data/processed/m2/{imagenes/,indice.csv,origen.csv}` y `results/data/m2/eda/{ficha.json,calidad.csv,diccionario.json,procesado.json}`.
  7 286 imágenes en el .zip, 10 ilegibles, 7 276 procesadas a 224×224. Fuentes: `docs/investigacion/JO-1_fuentes_m2.md`. Revisado por
  revisor-spec (aprobado con observaciones), revisor-calidad (aprobado en la 2.ª vuelta) y cazador-alucinaciones (39/39 cifras recalculadas).
- JO-3 (partición sin fuga de M2) terminado en `dev/jose` el sáb 28, pendiente de PR (junto con JO-1): `run.py m2-datos --config configs/m2/particion.yaml`
  llena `grupo_duplicado` y `split` de `data/processed/m2/indice.csv` y escribe `results/data/m2/particion/{resumen.json,pares_cercanos.csv,frontera.csv}`
  y `blog/docs/figures/m2/frontera_duplicados.png`. Grupos = pHash con espejo (d_H ≤ 2) o ResNet-18 congelada (coseno ≥ 0,95) o marca de
  tiempo ≤ 10 s (598 fotos): 341 grupos (mayor 444, 6,1 %); 5 095 / 1 091 / 1 090 (70/15/15 por clase); 0 pares cruzan splits; huella `e0a6b55a…747370`.
  Pesos con `scripts/descargar_pesos_m2.py` a `data/raw/m2/pesos/`; caché en `data/processed/m2/cache/` (ambos no versionados). Fuga residual
  declarada en `resumen.json` (`fuga_residual`): ~94 % de validación y prueba tiene en train un vecino a coseno 0,90–0,95 (mismo conductor, D5);
  75 fotos de prueba tienen una de train a ≤ 60 s. Pruebas: `tests/test_fuga_m2.py`, `tests/test_fuga_m2_auditoria.py`, `tests/test_descargar_pesos_m2.py` (112).
  Revisado por revisor-spec (aprobado con observaciones), revisor-calidad (3 vueltas, aplicadas) y auditor-fugas (fuga residual declarada; encontró las ráfagas → D9).
- JO-2 (descriptivo de M2) terminado en `dev/jose` el sáb 28, pendiente de PR (junto con JO-1 y JO-3): `python run.py m2-eda --config configs/m2/eda.yaml`
  escribe en `results/data/m2/eda/` (balance, resolución, brillo, duplicados, `hipotesis.json` con H-M2-1…7, `anotacion/`) y 4 figuras en
  `blog/docs/figures/m2/`. Balance 16,3–23,1 % (razón 1,42); brillo Kruskal-Wallis p = 3,0e-39 con todas las imágenes pero p = 0,081 con una por
  (grupo, clase); muestra anotada de 100 (pre-anotación IA + revisión de José): acuerdo vehículo 1,00, ángulo 0,81 (κ 0,72, 19 correcciones);
  vehículo × ángulo asociado (V 0,43, p 0,0001), clase × vehículo y clase × ángulo no significativos; 7 hipótesis en `pendiente` (par más difícil
  `talking_phone`–`texting_phone`, 5 895 de 17 952 pares casi duplicados entre clases). Revisado por revisor-spec (aprobado con observaciones,
  aplicadas) y revisor-calidad (aprobado con observaciones; 2 y 3 aplicadas, partición del archivo pospuesta). Blog 06: «Análisis descriptivo» y «Partición».
- Adelantado: blog 01, 03 (ficha y calidad), 11 (metodología de IA) y 13; guion del video (`video/guion.md`, 2:30).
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
- M2 [DECIDIDO, José, 28-nov; `jose.md` §3.1] JO-2 (D6–D9): muestra de 100 imágenes (20 por clase, una por grupo) anotada en ángulo y
  vehículo con libro de códigos, pre-anotación IA revisada por José (no ciega a la clase; `*_humano` es la verdad); partir `eda.py` pospuesto.
- [PROPUESTO por el analista, pendiente de Juan José] umbral de actividad pocas ≤ 2 / muchas ≥ 3; efectos mínimos y criterio de
  veredicto en `configs/m3/eda.yaml` (convención nuestra); emparejamiento léxico preferencia→tipo (Beaches→Beach, etc.); K = 5 por
  defecto y K ∈ {1, 3, 5, 10}; diagnósticos de `resumen.json` (destinos fríos, coincidencia de lugar con su esperado por azar),
  guardas `AJUSTES_SOLO_TRAIN` para JJ-4/JJ-5 y nombre `particion.semilla` = 2026.

## Avisos para el equipo
- Windows: clonar en una ruta corta (p. ej. `C:\proy\`); en rutas profundas `pip install` falla por el límite de 260 caracteres.
- Usar siempre `.venv\Scripts\python` (el `python` del PATH puede ser 3.13).
- M1 (Camila, Andrés): `sin_registro` vale 0 pero no es demanda (enmascarar); `anomalo` nunca como entrada; salto del tránsito
  en 11001-15759 desde nov-2022; 2021 muy por debajo de 2022–2023. Ver `docs/investigacion/DA-3_auditoria_fugas.md`.
- M3: para que la CI pase, el PR de JJ-1 debe incluir `configs/m3/datos.yaml`, `docs/investigacion/JJ-1_kaggle_metadata.json`
  y `tests/fixtures/m3/` (las pruebas los leen). El PR debe incluir también `results/data/m3/particion/resumen.json`
  (las pruebas reales de `test_fuga_m3.py` lo leen).
- M3: la demo en vivo con otra semilla debe redirigir las salidas a `results/data/m3_demo/` (orden en `configs/m3/datos.yaml`);
  sin redirigir se pisan archivos versionados.
- M2: el artículo declara 400×600 y «October 2024», pero lo medido es 640×480 en el 91 % y fechas de 2019 y septiembre de 2024
  (hallazgos de datos para el blog de M2). El entrenamiento de M2 usa JPEG 85 y la app no recomprime (diferencia declarada).
- M2: para que la CI pase, el PR de JO-1 debe incluir `data/processed/m2/`, `results/data/m2/eda/`, `configs/m2/datos.yaml` y
  `tests/fixtures/m2/`. La máquina de José no tiene GPU NVIDIA (afecta JO-6).
- Daniel: `tests/test_no_network.py` corre `run.py figures` en la raíz y reescribe las figuras versionadas de M3; debería escribir en un
  directorio temporal. Tras la suite: `git checkout -- blog/docs/figures/m3/`.
- M2 (JO-2): el PR debe incluir `configs/m2/eda.yaml` y `results/data/m2/eda/` (con `anotacion/`), que las pruebas leen. Las citas de Afridi
  (conjunto y artículo) no están en `blog/references.bib` (`TODO(cita)` en el blog 06); el `.bib` es compartido → PR o coordinar con Juan José.
- M2 (JO-3): `m2-datos` con `datos.yaml` vacía `grupo_duplicado` y `split`; correr después la partición con `particion.yaml`. El PR de JO-3
  debe incluir `results/data/m2/particion/` y `configs/m2/particion.yaml` (las pruebas los leen).

## Pendientes
1. Hora de la entrega y fecha de la sustentación.
2. GPU para las 30 semillas de M2.
3. Daniel: DA-11 (notebook 00), DA-6/DA-7/DA-8 cuando lleguen las exportaciones reales (sáb 28), grabación del video.
4. Juan José: PR de JJ-1 + JJ-2 + JJ-3 (incluir `results/data/m3/eda/*` y `blog/docs/figures/m3/*`, que la CI necesita); confirmar las
   columnas de `interacciones.parquet` frente a §5.7 (`fecha_visita`, `id_origen`, `origen`) y, si se confirman, PR dedicado al
   núcleo; confirmar umbral, efectos mínimos y criterio de `en_el_limite` de JJ-2; en JJ-9 verificar Bergsma (2013) y Romano et al.
   (2006) antes de citarlos; decidir lo [PROPUESTO] de JJ-3 (diagnósticos, guardas, nombre de la semilla) y el alcance de D10
   sobre los 141 usuarios sin interacciones (sin verdad de terreno: solo ejemplos; los usuarios nuevos de la pregunta de negocio 1
   se simulan en JJ-6 con usuarios de prueba); en JJ-4/JJ-5 registrar cada ajuste en `AJUSTES_SOLO_TRAIN` y copiar la huella a
   `evidencia`; reportar el acierto por lugar frente a su línea base del azar.
5. José: PR de JO-1 y JO-3; resolver los 5 comentarios `<!-- revisar: José -->` del blog 06; decidir lo [PROPUESTO] del análisis de JO-2; partir `eda.py` si sobra tiempo; siguiente tarea JO-4; ética (C-6: acuerdo de uso de Zenodo frente a CC BY 4.0 de Mendeley, rostros visibles) para JO-11; GPU para JO-6.

## Cacería
- Hallazgos confirmados: 0 / meta ≥ 5 (≥ 3 categorías, ≥ 1 por módulo). Candidatos: H-01 (Código, común: la marca
  `\bibliografia` del blog guardada con un backspace por el agente de DA-1b; evidencia y pruebas listas); 2 candidatos de M3 (JJ-1b, sin número,
  Datos del mundo real): «las tres licencias piden citar la fuente» (orquestador Opus + implementador Sonnet) y «Preferences
  y Type no comparten vocabulario» (implementador Sonnet); 3 candidatos de M3 de JJ-2 (sin número): método de los p e IC mal descrito en el blog (redactor Sonnet,
  Matemáticas); regla de veredicto escrita distinta de la implementada (analista Sonnet, Código, menor); «no son umbrales de la
  literatura» (redactor Sonnet, Conceptos, condicionado a fuente primaria); evidencia en `alucinaciones/evidencias/JJ-2/`; 2 candidatos de M3 de JJ-3 (sin número): «acierto por lugar trivial»
  (Matemáticas; premisa del prompt humano convertida en hecho por el orquestador Opus y el implementador-experto Opus; 204 observados
  frente a 198,0 por azar) y «los 3 valores de VisitDate son posteriores» (Datos del mundo real, menor; MEMORIA → orquestador →
  redactor Sonnet); evidencia en `alucinaciones/evidencias/JJ-3/`; 1 candidato de M2 de JO-1 (sin número, Código, menor; orquestador Opus): «coherente con el preprocesado fijo de la app» omitía la
  recompresión JPEG (evidencia en `alucinaciones/evidencias/JO-1/`); ver `alucinaciones/registro.md`.
  3 candidatos de M2 de JO-3 (sin número): «la partición elimina las ráfagas casi iguales entre splits» (Datos del mundo real; implementador-experto Opus; lo detectó auditor-fugas); «2 / 0,95 son los umbrales más estrictos que no superan la guarda del 15 %» (Conceptos, menor; orquestador Opus, sin prompt literal); «el auditor no encontró versiones rotadas o recortadas cruzando splits» (Datos del mundo real, menor; orquestador Opus → implementador-experto); evidencia en `alucinaciones/evidencias/JO-3/`.
  3 candidatos de M2 de JO-2 (sin número): «74 automóviles y 26 buses…» frente a 70/30 del CSV (Matemáticas o Código, menor; analista Sonnet); pre-anotación de ángulo de la IA corregida en 19 de 100 (Datos del mundo real; analista Sonnet; el comité decide si cuenta); «casi con certeza el mismo conductor» (Conceptos, menor; redactor Sonnet); evidencia en `alucinaciones/evidencias/JO-2/`.
- Las inconsistencias del diccionario de M1 son hallazgos de datos para el blog, no alucinaciones, salvo que una IA haya afirmado lo contrario con prompt literal guardado.

## Bitácora (más reciente arriba)
- 2026-11-28 · José · JO-2 ✅: descriptivo de M2 (balance, brillo con y sin duplicados, muestra de 100 pre-anotada por IA y revisada, 7 hipótesis), blog 06 descriptivo + partición; D6–D9; 3 candidatos a la cacería.
- 2026-11-28 · José · JO-3 ✅: partición sin fuga de M2 (341 grupos, 70/15/15 por clase, huella `e0a6b55a…`, 0 pares cruzados), D1–D9 en `jose.md` §3.2; fuga residual por conductor declarada; 3 candidatos a la cacería.
- 2026-11-27 · José · JO-1 ✅: descarga verificada (SHA-256), 7 276 imágenes 224×224 versionadas, ficha/calidad/diccionario de M2, D1–D5; 1 candidato.
- 2026-11-26 · Juan José · JJ-3 ✅: partición sin fuga de M3 (1 066 / 326 / 606, semilla 2026), `test_fuga_m3.py`, blog 07 «Partición»; D8–D10; 2 candidatos.
- 2026-11-26 · Juan José · JJ-2 ✅: descriptivo de M3 (9 hipótesis, 4 figuras, blog 07); corrección del rótulo de fecha de JJ-1; 3 candidatos.
- 2026-11-26 · Daniel · DA-7 CAM en la app y CAM ≡ Grad-CAM verificado; DA-11 esqueleto del notebook 00; borrador del blog 08; ONNX real en la spec de José.
- 2026-11-26 · Daniel · DA-5c: juguete como fixture (`app/tests/fixtures/juguete/`), nombres repetidos de M3 como «Nombre (#id)»; Spec v0.7 (§5.7).
- 2026-11-25 · Juan José · JJ-1 ✅ (A y B): fuente de M3 verificada, datos procesados, ficha/calidad/diccionario, D1–D7; 2 candidatos.
- 2026-11-24 · Daniel · PR #3 fusionado; app publicada en Vercel (DA-5 ✅); URL en README, blog y guion.
- 2026-11-24 · Daniel · DA-5 app con contratos (Spec v0.6) y PR #3; blog 01/03/11/13 y guion del video adelantados; H-01.
- 2026-11-24 · Daniel · DA-2/DA-3/DA-4 (series reales de M1) en PR #2; Spec v0.3–v0.5; Pages activo; check `pruebas` obligatorio en `main`.
- 2026-11-24 · Daniel · DA-1 fusionado en `main` (PR #1); Spec v0.2.
- 2026-11-23 · Daniel · Spec v0.1, PLAN, agentes y plantillas del Trabajo 3.
