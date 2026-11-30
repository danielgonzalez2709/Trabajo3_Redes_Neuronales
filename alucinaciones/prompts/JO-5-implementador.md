# JO-5 — prompt literal de la sesión principal (Opus 5.5) al implementador (Sonnet), 2026-11-29

Tarea JO-5 del Trabajo 3 (M2, conducción distractiva): **CNN propia + ajuste fino de ResNet-18 + búsqueda Optuna** (sin las 30
semillas, que son JO-6, y sin tocar prueba). Rama `dev/jose`, repo en el directorio actual (Windows). Python:
`.venv/Scripts/python` (3.12; torch 2.15.0+cu132 con CUDA disponible en una RTX 3050 Ti de 4 GB; torchvision 0.29.2+cpu, solo
se usan sus modelos y transformaciones). Idioma del proyecto: español neutro en código, comentarios, nombres y textos (sin
voseo). **PRUEBA PRIMERO (TDD).** Los experimentos no usan internet.

## Lee antes de empezar (y nada de otras partes)
- `docs/spec/SPEC.md` §0, §3 (filas «Redes», «Búsqueda», «GPU», «Interpretabilidad M2»), §4.1, §5.5, §5.6 (la red debe poder
  exportar `logits` y `mapas` de la última conv y `pesos_cabeza`: deja la arquitectura preparada, NO exportes ONNX), §5.9, §6
  y del Anexo: «Módulo 2 → Tareas» (tarea 5) y la «Regla de comparación justa».
- `docs/spec/partes/jose.md` §3.3 completo: las decisiones **D1–D9 de JO-5 son el contrato de esta tarea** (y D1 de JO-4 para
  los pesos locales de ResNet-18). No las cambies; si algo no se puede cumplir, detente y repórtalo.
- Código a reutilizar (no duplicar): `src/m2_conduccion/referencia.py` (lectura de `indice.csv`, clases, splits, evidencia,
  escritura en `summary.json`/resultados), `src/m2_conduccion/duplicados.py` (`cargar_resnet18`, validación del SHA-256 de los
  pesos), `src/m2_conduccion/experimento.py` (despacho por `etapa`), `configs/m2/referencia.yaml` (secciones `entrada` y
  `caracteristicas`), `src/comun/{seeds,torch_utils,results,config,cli}.py`. Patrón de búsqueda y de
  `hiperparametros_desde: config` ya resuelto en M3: `src/m3_recomendacion/hpo.py`, `configs/m3/base.yaml` (léelos solo como
  patrón; no importes de M3).

## Qué construir
1. `configs/m2/cnn_propia.yaml` y `configs/m2/ajuste_fino.yaml` con `etapa: busqueda`; TODO parámetro en la config: entrada,
   pesos (ruta + SHA-256), espacio de búsqueda con los rangos de D2–D6 (incluidos los de lr condicionados al optimizador),
   aumentos `suave`/`fuerte` de D4 con sus magnitudes, épocas máximas, paciencia, `n_ensayos`, semilla del sampler (2026),
   `device: auto`, `amp: true`, salidas, y un bloque de hiperparámetros elegidos con `hiperparametros_desde: config` que la
   búsqueda llena (para JO-6). Comentarios que citen D1–D9.
2. Módulos pequeños en `src/m2_conduccion/` (funciones cortas y explicables en una sustentación), por ejemplo:
   - `redes.py`: `CNNPropia` (D2) y `ResNet18Ajuste` (D3), ambas con cabeza GAP + dropout + lineal(5), un método que devuelva
     (logits, mapas de la última conv) y acceso a los pesos de la lineal; `n_parametros` (entrenables y totales); descripción
     de capas para `arquitectura/<modelo>.json` (capas, formas de entrada/salida, activaciones, parámetros).
   - `aumentos.py`: aumentos de D4 aplicados en el dispositivo y SOLO en train (validación sin aumento); normalización de
     ImageNet después del aumento; volteo horizontal incluido en `suave` y `fuerte`.
   - `entrenamiento.py`: carga de train/validación en memoria como uint8 (D1; prueba NO se carga); bucle con
     `CrossEntropyLoss` sobre logits, AdamW o SGD(momento 0,9), lr de cabeza = factor × lr de base en el ajuste fino, AMP en
     CUDA, parada temprana por F1 macro de validación con paciencia, curvas por época (pérdida train/val, F1 val) y
     `epoca_parada`; congelado/descongelado de ResNet-18 según D3.
   - `busqueda.py`: Optuna TPE con semilla; `main(cfg)` de la etapa `busqueda`; registra por ensayo los hiperparámetros, F1
     macro y exactitud de validación, época de parada, tiempo, dispositivo; escribe `results/data/m2/hpo_ensayos.json`
     (una clave por familia, `cnn_propia` y `ajuste_fino`, sin borrar la otra), `results/data/m2/arquitectura/<modelo>.json` y
     `results/data/m2/curvas/<modelo>.json` del mejor ensayo, y copia los mejores hiperparámetros a la config; marca los
     hiperparámetros continuos cuyo mejor valor cae en el 10 % extremo (en log) de su rango («en_borde»).
   - Agrega `busqueda` al despacho de `experimento.py` sin romper `referencia`.
3. Evidencia (D7): huella de la partición (`results/data/m2/particion/resumen.json`) y del preprocesamiento
   (`results/data/m2/eda/procesado.json`) en `hpo_ensayos.json`; `n_configuraciones_busqueda` y `tiempo_total_s` por familia.
4. Semillas con `src/comun/seeds.py`; `cudnn.deterministic=True`, `benchmark=False` (D8).

## Pruebas (primero) — rápidas, en CPU, con imágenes sintéticas pequeñas en `tmp_path`
- Las formas de salida (logits 5, mapas de la última conv) y la equivalencia GAP+lineal: logits == lineal(media espacial de
  los mapas).
- Que los aumentos no se aplican en validación y que la normalización usa la media/desviación de la config.
- Que prueba no se carga ni se usa en la búsqueda (guarda de fuga: ningún id de prueba llega a entrenamiento ni a validación).
- Que el congelado de D3 deja entrenables exactamente las capas indicadas.
- Que la misma semilla da los mismos ensayos en CPU (2 ensayos, 1–2 épocas, imágenes de 32×32).
- Que `hpo_ensayos.json` tiene las claves de §5.9 y que una familia no borra a la otra; que la mejor config se copia.
- Que `CrossEntropyLoss` recibe logits (sin softmax previo).
- Que un SHA-256 de pesos incorrecto falla con un mensaje claro.
- La suite completa (`.venv/Scripts/python -m pytest -q`) debe seguir en verde.

## Cierre
- Corre una búsqueda de humo real en GPU por familia (`--set` con 2 ensayos y 2 épocas) redirigiendo TODAS las salidas a
  `results/data/m2_demo/` y una copia de la config en ese directorio, para no pisar lo versionado; reporta el tiempo por época
  medido en GPU de cada familia y la memoria máxima (`torch.cuda.max_memory_allocated`). NO lances la búsqueda completa.
- Commits frecuentes en convencional (`feat(m2): ...`, `test(m2): ...`), SIN líneas de coautoría ni atribución a IA. No hagas
  push.
- Reporta: archivos creados o cambiados, cómo se cumple cada D1–D9, tiempos medidos, cualquier cosa que no se pudo cumplir y
  toda suposición. No inventes datos, citas ni resultados; si algo falta, `TODO(dato-faltante)` y repórtalo.
