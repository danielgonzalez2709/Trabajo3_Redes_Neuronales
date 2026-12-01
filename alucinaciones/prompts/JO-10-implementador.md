# JO-10 — prompt de la sesión principal a `implementador` (Sonnet), 2026-12-01

Mensaje de José que lo origina: «arranca» (empezar JO-10 por la demo de M2, que destraba la celda M2 de DA-11).

## Prompt

Tarea: JO-10, parte 1 de 3 — demo de M2 en CPU en menos de 2 minutos: `configs/m2/demo.yaml` para
`python run.py m2 --config configs/m2/demo.yaml` (rama `dev/jose`; no hagas commits ni push). El notebook 04 y las figuras
comunes son partes posteriores: NO las hagas. Idioma: español neutro y profesional en código, comentarios y mensajes (sin
voseo ni regionalismos). Todo en CPU (`device: cpu`).

### Lee antes de empezar
- `CLAUDE.md` (reglas: prueba primero, nada inventado, parámetros por config, semillas con `src/comun/seeds.py`).
- `docs/spec/partes/jose.md`: fila de JO-10 de la tabla de tareas, §3.3 (JO-5 D1–D10 y JO-6 D11–D16).
- `docs/spec/SPEC.md` §4.1 (comandos; «DEMO < 2 min, CPU») y la fila «Demo < 2 min» de los criterios de reproducibilidad.
- El patrón de etapas de M2: `src/m2_conduccion/experimento.py` (despacho por `etapa` y herencia con `hereda`),
  `src/m2_conduccion/semillas.py`, `src/m2_conduccion/entrenamiento.py` (`submuestrear`, `entrada.max_por_clase`),
  `configs/m2/semillas_cnn_propia.yaml`, `configs/m2/semillas_ajuste_fino.yaml`, `configs/m2/cnn_propia.yaml`,
  `configs/m2/ajuste_fino.yaml` y `configs/m2/referencia.yaml`.
- Referencia de cómo lo resolvieron otros módulos: `configs/m3/demo.yaml` y `configs/m1/demo.yaml` (solo como patrón).
- Cómo la llama el notebook 00: `notebooks/00_sustentacion.py` (celda M2, `SET_M2`), `configs/notebooks/00_sustentacion.yaml`
  (entrada `m2`) y `src/comun/notebooks.py` (`correr_demo`, `salida_temporal`, `timeout_s=115`).
- `tests/test_no_network.py` (la demo no puede usar internet ni escribir en lo versionado).
- `results/data/m2/summary.json` (resultados de referencia contra los que se contrasta la demo).

### Qué debe hacer la demo (propuesta; márcala [PROPUESTO] para José donde decidas algo)
- Mostrar en vivo las dos redes de M2 (CNN propia y ajuste fino de ResNet-18) con los hiperparámetros ya elegidos en la
  búsqueda (sin búsqueda nueva), entrenadas sobre un submuestreo pequeño de train con `entrada.max_por_clase`, pocas épocas
  y 1–2 semillas (`base_seed + run_id`), y la regresión logística como referencia si cabe en el tiempo (si no, leída del
  `summary.json` guardado, declarándolo).
- Evaluar con F1 macro (la métrica principal de M2) y, si la prueba completa no cabe en el tiempo, sobre un submuestreo de
  prueba declarado como tal; imprimir al final una tabla corta: métrica de la demo frente a la de `results/data/m2/summary.json`,
  aclarando que la demo no reemplaza ni se compara en igualdad con los resultados reales.
- Reutilizar las etapas existentes (`semillas`, `referencia`, …). Si hace falta orquestar varias en una sola corrida, agrega lo
  mínimo (p. ej. una etapa `demo` que encadene las existentes) en `src/m2_conduccion/`, sin duplicar lógica ni tocar
  `src/comun/`, `run.py` ni archivos de otros integrantes.
- Que `--set` funcione sobre claves útiles para la sustentación (p. ej. lr, épocas, `semillas.n_corridas`, `max_por_clase`) y
  documentarlas en el encabezado del YAML, como hace `configs/m3/demo.yaml`.
- Escribir SOLO en `results/data/m2_demo/` y `models/m2_demo/` (verifica que estén en `.gitignore`); nunca pisar
  `results/data/m2/`, `models/m2/`, las configs versionadas (`config_destino: null`) ni figuras del blog. Toda la salida debe
  redirigirse con una sola clave de carpeta si es posible, para que `salida_temporal` del notebook 00 pueda mandarla a una
  carpeta temporal.
- Sin internet: los pesos de ImageNet se leen del archivo local que ya usan las etapas; si faltan, error claro que remita a
  `scripts/descargar_pesos_m2.py`.

### Pruebas primero
- Prueba de que la config de demo carga, hereda bien y que todas sus rutas de salida están bajo `*_demo`.
- Prueba de que la demo no escribe fuera de su carpeta de salida (con una carpeta temporal) y respeta `--set`.
- Si agregas una etapa, sus pruebas unitarias con datos mínimos (fixtures existentes de M2).

### Aceptación
- Mide 3 veces el tiempo de pared de `python run.py m2 --config configs/m2/demo.yaml` en CPU (desde el arranque del proceso)
  y reporta las tres cifras: todas < 120 s (objetivo ≤ 100 s, porque `correr_demo` corta a 115 s).
- Corre `pytest` de M2 y `tests/test_no_network.py`; reporta pasadas/fallidas.
- `git status` limpio fuera de tus archivos nuevos/modificados (nada en `results/data/m2/`, `models/m2/`, `configs/m2/` salvo
  `demo.yaml`).

### No hagas
- No toques `configs/notebooks/00_sustentacion.yaml` (es de Daniel): si la entrada `m2` necesita `salida_temporal`, dime
  la línea exacta en el reporte.
- No inventes cifras; toda cifra del reporte sale de una corrida.
- Si algo contradice una decisión de `jose.md`, DETENTE y repórtalo.

### Reporte
Archivos creados/modificados, decisiones [PROPUESTO], tiempos medidos, resultados de las pruebas, claves de `--set`
recomendadas para `SET_M2` y la línea de `salida_temporal` para Daniel.
