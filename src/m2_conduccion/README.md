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
