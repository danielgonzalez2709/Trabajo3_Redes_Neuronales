# M2 — Clasificación de conducción distractiva

- **Dueño (núcleo §1.1):** José (`datos.py`, `duplicados.py`, `particion.py`, `eda.py`, `referencia.py`, `redes.py`,
  `gradcam.py`, `alertas.py`, `hpo.py`, `experimento.py`, `exportar.py`).
- **Comandos:** `m2-datos`, `m2-eda`, `m2`, `m2-hpo`, `m2-alertas` (ver `python run.py --help` y la tabla de
  `src/comun/cli.py`).
- **Configs:** `configs/m2/{datos,base,demo,hpo,alertas}.yaml` — pendiente.
- **Datos:** `data/processed/m2/` (imágenes procesadas, núcleo §5.5) — pendiente.
- **Resultados:** `results/data/m2/` y `results/tables/` (núcleo §5.9) — pendiente.
- **Notebook:** `notebooks/04_m2` — pendiente.
- **Código:** pendiente (los módulos `.py` los agrega el dueño; mientras no existan, el comando imprime «pendiente»).

## JO-4 — modelo de referencia (regresión logística sobre ResNet-18 congelada)

- **Comando:** `.venv/bin/python run.py m2 --config configs/m2/referencia.yaml` (`etapa: referencia`; admite `--set`, p. ej.
  `--set modelo.max_iter=2000` o `--set 'busqueda.rejilla_c=[0.01,1.0]'`; la búsqueda completa de 10 valores de C tarda ≈ 1,5 min en CPU y esa rejilla la acorta). Usa la caché de características de JO-3 (`data/processed/m2/cache/`, no versionada); si no
  vale, la recalcula con los pesos locales, sin internet.
- **Código:** `referencia.py` (escalador solo con train, búsqueda de C con validación, reajuste con train, una evaluación en
  prueba) y `experimento.py` (despacho por `etapa`; JO-6 lo extiende).
- **Salidas:** `results/data/m2/summary.json` (clave `logistica`; no borra otros modelos),
  `results/data/m2/referencia/{busqueda.json,metricas_prueba.json,predicciones_prueba.csv}` y `models/m2/logistica.npz`
  (sin pickle: coef, intercepto, media y escala del escalador, clases, C).
- **Pruebas:** `tests/test_referencia_m2.py` (sintéticas; la que usa la caché real lleva la marca `lento`).

## JO-5 — CNN propia y ajuste fino de ResNet-18 (búsqueda Optuna)

- **Decisiones:** D1–D10 de `docs/spec/partes/jose.md` §3.3 (JO-5). Solo busca con validación; la prueba no se carga (las 30
  semillas y la evaluación en prueba son JO-6).
- **Comandos** (`etapa: busqueda`; admiten `--set`):
  - `.venv/Scripts/python run.py m2 --config configs/m2/cnn_propia.yaml`
  - `.venv/Scripts/python run.py m2 --config configs/m2/ajuste_fino.yaml` (necesita los pesos locales de ResNet-18,
    `scripts/descargar_pesos_m2.py`, con SHA-256 validado).
- **Demo en CPU** (≈ 20–30 s con `device=cpu`): `--set device=cpu --set entrada.max_por_clase=20 --set busqueda.n_ensayos=2
  --set entrenamiento.epocas_max=2`. `max_por_clase` (null en lo versionado) solo es para la demo.
- **No pisar lo versionado:** redirigir `salida.carpeta` (p. ej. `results/data/m2_demo`) **y** `salida.config_destino` (una copia de
  la config en esa carpeta; si no, la búsqueda reescribe el bloque `hiperparametros` de `configs/m2/*.yaml`).
- **Código:** `redes.py` (CNN propia y ResNet-18 con cabeza GAP + dropout + lineal), `aumentos.py`, `entrenamiento.py`,
  `busqueda.py`; `referencia.py` aporta la lectura del índice, la validación de splits y la evidencia comunes.
- **Salidas:** `results/data/m2/hpo_ensayos.json` (una clave por familia; no borra la otra), `arquitectura/<modelo>.json`,
  `curvas/<modelo>.json` del mejor ensayo y el bloque `hiperparametros` de la config (`hiperparametros_desde: config`, para JO-6).
  La CNN conserva su ronda 1 en `hpo_ensayos_cnn_propia_ronda1.json` (D10).
- **Lo medido** (de esos JSON; F1 macro de validación): CNN propia, ronda 1: 15 ensayos, mejor ensayo 1 con 0,520 (lr y dropout
  en el borde del rango), 1 342 s en GPU; ronda 2: 15 ensayos más, mejor ensayo 9 con 0,555 (sin bordes), 3 420 s; ajuste fino: 10
  ensayos, mejor ensayo 7 con 0,826 (sin bordes), 1 002 s. Con `ancho_base` 64 la VRAM de 4 GB se desborda (aviso en la config).
- **Pruebas:** `tests/test_redes_m2.py` (CPU, imágenes sintéticas de 32×32; no necesita GPU ni los pesos de ImageNet).

