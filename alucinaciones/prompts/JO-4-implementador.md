# JO-4 — prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Tarea JO-4 del Trabajo 3 (M2, conducción distractiva): modelo de referencia = regresión logística multinomial sobre
características de una red preentrenada congelada. Rama `dev/jose`, repo en el directorio actual. Python: `.venv/bin/python`.
Idioma del proyecto: español neutro en código, comentarios, nombres y textos (sin voseo). PRUEBA PRIMERO (TDD).

## Lee antes de empezar (y nada de otras partes)
- `docs/spec/SPEC.md` §0, §3, §4.1, §5.5, §5.9, §6 y del Anexo: «Módulo 2 → Tareas» (tarea 4) y «Regla de comparación justa».
- `docs/spec/partes/jose.md` §3.2 (contexto de la caché de JO-3) y §3.3 completo: las decisiones **D1–D6 de JO-4 son el
  contrato de esta tarea**. No las cambies; si algo no se puede cumplir, detente y repórtalo.
- Código a reutilizar (no duplicar): `src/m2_conduccion/particion.py` (`_caracteristicas`, lectura de `indice.csv`),
  `src/m2_conduccion/duplicados.py` (`cargar_resnet18`, `cache_valida`, `leer_cache`, `huella_imagenes`),
  `src/m2_conduccion/datos.py:main` (patrón de despacho por `etapa`), `src/comun/{results,seeds,config,cli}.py`,
  `configs/m2/particion.yaml` (sección `caracteristicas`), `results/data/m2/particion/resumen.json` (`huella_particion`),
  `results/data/m2/eda/procesado.json` (`sha256_imagenes`), `data/processed/m2/cache/caracteristicas_resnet18.npz.tiempos.json`.

## Qué construir
1. `configs/m2/referencia.yaml` con `etapa: referencia`; TODO parámetro aquí (entrada, sección de características igual a la
   de `particion.yaml` —puede reutilizarse por herencia o copiando los mismos valores—, rejilla de C, `max_iter`, criterio,
   salidas). Comentarios que citen D1–D6.
2. `src/m2_conduccion/referencia.py`: funciones puras y pequeñas (fáciles de explicar en una sustentación):
   - cargar características + `split` + `clase` alineados por id (falla si faltan ids o si algún split está vacío);
   - `StandardScaler` ajustado SOLO con train (D2) + `LogisticRegression` multinomial (lbfgs, L2, `class_weight=None`);
   - búsqueda de C (D3): F1 macro en validación, empate → C menor; registrar por C: f1 macro y exactitud de validación,
     iteraciones, si convergió, tiempo;
   - reajuste final solo con train con el C elegido y UNA evaluación en prueba (D4): exactitud, F1 macro, precisión,
     sensibilidad y F1 por clase, matriz de confusión (filas = verdad, columnas = predicción, orden de clases fijo y escrito);
   - `n_parametros` (D5): entrenables = coef + intercepto; aparte, los congelados de ResNet-18 sin `fc` contados
     construyendo `torchvision.models.resnet18(weights=None)` (sin internet) y las estadísticas del escalador;
   - `main(cfg)`.
3. `src/m2_conduccion/experimento.py` con `main(cfg)` que despacha por `etapa` (`referencia` → `referencia.main`; otra →
   error claro). JO-6 lo extenderá. `run.py m2` ya apunta a `src.m2_conduccion.experimento:main`; NO toques `run.py` ni
   `src/comun/`.
4. Salidas (D6):
   - `results/data/m2/summary.json` (§5.9): leer si existe y actualizar solo la clave del modelo `logistica` (no borrar otros
     modelos). Por métrica `{media, desviacion, mejor, peor}` (determinista: n_corridas = 1, desviación 0, declarado en un
     campo de nota), `n_parametros`, `n_parametros_congelados`, `n_configuraciones_busqueda`, `tiempo_total_s`
     (= búsqueda + ajuste final + extracción de características; cada parte también por separado; la extracción sale del
     `.tiempos.json` de la caché o del tiempo medido si se recalcula), `device`, parámetros elegidos (C y los fijos) y
     `evidencia` = {huella de la partición, SHA-256 de las imágenes procesadas, SHA-256 de los pesos, SHA-256 del índice}.
   - `results/data/m2/referencia/busqueda.json`, `metricas_prueba.json` y `predicciones_prueba.csv`
     (`id, clase, prediccion, p_<clase>…`).
   - `models/m2/logistica.npz` (coef, intercepto, media y escala del escalador, clases, C) — sin pickle ni joblib.
5. Pruebas en `tests/test_referencia_m2.py` con características SINTÉTICAS pequeñas (rápidas, sin la caché real), mínimo:
   escalador ajustado solo con train (cambiar valores de validación/prueba no cambia media/escala); C elegido solo con
   validación (alterar prueba no cambia C) y desempate hacia C menor; métricas iguales a las de sklearn; matriz de confusión
   con el orden de clases; `n_parametros` = K·D + K; `summary.json` conserva otros modelos y tiene el esquema §5.9;
   el `.npz` reproduce las probabilidades; determinismo (dos corridas → mismo resultado); `main` vía
   `src.comun.cli.main(["m2", "--config", ...])` con config temporal y `--set` en algún parámetro. Una prueba (marcada como
   lenta o que se omite si no existe la caché) que corra con la caché real.
6. Corre la tarea real: `.venv/bin/python run.py m2 --config configs/m2/referencia.yaml` y deja las salidas reales. Si la
   caché no vale, se recalcula con los pesos locales (sin internet); si faltan los pesos, detente y repórtalo.
7. `src/m2_conduccion/README.md`: agrega el comando y las salidas de JO-4.
8. Corre `.venv/bin/python -m pytest -q` completo; después `git checkout -- blog/docs/figures/m3/` (lo reescribe una prueba
   ajena). Commits pequeños con conventional commits en inglés, SIN líneas Co-Authored-By ni atribución a IA. No hagas push.

## Reglas
- Prohibido inventar datos, cifras o citas; nada de internet en los experimentos. Semillas (si hace falta alguna) con
  `src/comun/seeds.py`. Ninguna información de prueba entra en el ajuste ni en la elección de C.
- Trabaja solo en los archivos listados. No edites el Spec ni `docs/MEMORIA.md`.
- Si haces descubrimientos importantes o encuentras un problema, repórtalo (y guárdalo en engram con `mem_save`,
  project: 'trabajo3_redes_neuronales').

## Entrega (tu respuesta final)
Archivos creados/modificados, commits, salida real del comando (C elegido, métricas de validación por C, métricas de prueba,
tiempos, n_parametros), resultado de pytest (número de pruebas y fallos), y cualquier desviación de D1–D6 o duda.
