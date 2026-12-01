# Prompt CA-6b — analista-experimentos (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/analista-experimentos.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Python: `.venv/bin/python`.
**Prohibido `git add`, `git commit`, `git push`, `git stash`, `git checkout`.** Prueba primero.
**No corras** `run.py export`, `run.py figures`, `run.py m1`, `run.py m2*`, `run.py m3*` ni la suite completa: regeneran
artefactos de otros módulos. Corre solo las pruebas de M1 que se indican. No edites `run.py`, `src/comun/`, el blog,
`docs/MEMORIA.md`, `docs/spec/` ni `alucinaciones/registro.md`. No toques archivos de Andrés (`src/m1_demanda/experimento.py`,
`hpo.py`, `redes.py`, `evaluacion.py`, `results/data/m1/{summary.json,mejor_red.json,semillas,curvas,...}`).

## Tarea CA-6 (spec de Camila §3.6; enunciado, Anexo del núcleo, Módulo 1, preguntas de negocio 1, 2 y 4)
Con los pronósticos de prueba de la mejor red de Andrés (AN-5): flota y conductores por ruta y día durante 30 días;
sensibilidad; temporada alta frente a semana normal (vehículos y conductores adicionales). La recomendación
propia/arrendada/convenio y las limitaciones las redacta luego el blog: tú entregas los números que las sostienen.

Lee antes: `docs/spec/partes/camila.md` §3.3 y §3.6; `src/m1_demanda/operacion.py` (encabezado, `dimensionar`,
`flota_por_corredor`, `nomina_semanal`, `calibrar`, `parametros_desde_config`, `main`); `configs/m1/operacion.yaml`;
el docstring de `src/viz/figs_m1_operacion.py` (esquema de entrada [DECIDIDO]); `results/data/m1/mejor_red.json`
(`modelo` = `red_gru`); `results/data/m1/pred_test_red_gru.parquet` (columnas `origen, ruta_id, fecha, h, y, punto,
q0.5, q0.75, q0.9, q0.95`; 40 orígenes semanales de 2023-03-03 a 2023-12-01); `data/processed/m1/calendario.parquet`.

## Decisiones de Camila [DECIDIDO]
- D1. Modelo = el de `mejor_red.json` (leerlo, no fijar «red_gru» a mano); archivo `pred_test_<modelo>.parquet`.
- D2. «Próximos 30 días» = origen 2023-12-01, h = 1..30 (2023-12-02 … 2023-12-31). Variantes `punto` y `q0.9`
  (la de `operacion.cuantil`; leerla de la config, columna `q<cuantil>`, error si no existe).
- D3. Parámetros = los mismos de `run.py m1-operacion`: `calibrar` + `parametros_desde_config` sobre train (m_r por
  ruta). Reutiliza esas funciones; no dupliques la calibración. Nada de prueba entra en la calibración.
- D4. Temporada alta = días con `fin_de_anio` en el horizonte del origen 2023-12-01 (2023-12-10 … 2023-12-31).
  Semana normal = 2023-11-20 … 2023-11-26 (lunes a domingo; sin festivo, puente ni vacaciones escolares en ninguna de
  las 5 ciudades; compruébalo con el calendario en una prueba) pronosticada desde el origen **2023-11-17** (h = 3..9).
  Ambas fechas y orígenes en la config, no en el código.
- D5. Adicionales = máximo frente a máximo, por corredor y en total, variante q0.9 (y `punto` como contexto):
  vehículos = máx. diario de `vehiculos` en alta − máx. diario en la semana normal; conductores = máx. N\* de las semanas
  completas (lunes–domingo) de la alta − N\* de la semana normal (usa `nomina_semanal`; indica qué semanas son completas);
  también la diferencia de máx. diario de `conductores` (nómina diaria) y de `conductores_servicio`.
- D6. Sensibilidad (camila.md §3.6): variante q0.9, horizonte 30 días del origen 2023-12-01. Fila `base` (variación 0);
  `demanda` ±0,1 (demanda × (1 + v)); cada parámetro escalar de `operacion.*` que entra en `dimensionar` ±0,1
  (multiplicativo). `vehiculos_total` = Σ por corredor del máx. diario de vehículos; `conductores_total` = Σ por corredor
  del máx. diario de `conductores` (nómina diaria). Los parámetros enteros (`dias_descanso_semana`) o que no entran en
  la fórmula (`cuantil`, costos, `jornada_max_*` si no se usan) se omiten y se listan con el motivo en el resumen. Si
  un ±10 % deja un parámetro fuera de rango (`validar_parametros`), registra la fila con un aviso en vez de fallar.
  Indica en el resumen el parámetro más influyente (mayor cambio relativo de vehículos y de conductores).
- D7. Contraste con lo observado (para limitaciones): dimensiona también la demanda observada `y` del mismo horizonte y
  reporta por corredor máx. vehículos y conductores con `y`, `punto` y `q0.9`. Es una evaluación ex post: rotúlala así.

## Qué entregar
1. `src/m1_demanda/negocio.py` con funciones puras (leer pronóstico → demanda en formato `ruta_id, fecha, demanda`;
   temporada alta; sensibilidad) y `main(argv)` con `--config` y `--set` (como `src/m1_demanda/exportar.py`), invocable
   como `.venv/bin/python -m src.m1_demanda.negocio --config configs/m1/negocio.yaml`.
2. `configs/m1/negocio.yaml` (hereda o referencia `configs/m1/operacion.yaml`; origen, semana normal, variantes, salida).
3. `tests/test_negocio_m1.py` primero: esquema de salidas; horizonte de 30 días por ruta y ambos sentidos; ninguna fila
   de origen ≠ 2023-12-01 en `flota_30d.csv`; la semana normal limpia según el calendario; base de sensibilidad =
   máximos de `flota_30d` q0.9; demanda +10 % no reduce vehículos; adicionales = diferencia de máximos (caso a mano con
   datos sintéticos pequeños); la calibración no lee fechas > fin de train.
4. Salidas en `results/data/m1/negocio/`: `flota_30d.csv` (esquema [DECIDIDO]: `corredor, ruta_id, fecha, h, demanda,
   despachos, vehiculos, conductores_servicio, conductores, variante` ∈ {`punto`, `q0.9`}), `nomina_semanal.csv` (columnas
   de `operacion/nomina_semanal.csv` + `variante`), `sensibilidad.csv` (`parametro, variacion, vehiculos_total,
   conductores_total` + opcionales), `temporada_alta.csv` (por corredor y total: periodo, variante, máximos y
   adicionales) y `resumen.json` (modelo, origen, variantes, fechas, totales, adicionales, parámetro más influyente,
   omitidos, contraste observado, SHA-256 del parquet de pronósticos y del calendario).
5. Corre el módulo, luego `.venv/bin/python -c "from src.viz.figs_m1_operacion import generar; generar()"` para
   regenerar las dos figuras de CA-7 (`blog/docs/figures/m1/m1_flota_conductores_30d.png` y la de sensibilidad), y
   `.venv/bin/python -m pytest -q tests/test_negocio_m1.py tests/test_operacion_m1.py tests/test_figs_m1_operacion.py
   tests/test_export_m1.py`.

Reporta: archivos creados; tabla de máximos por corredor (punto/q0.9/observado); temporada alta vs. semana normal
(adicionales); sensibilidad ordenada; parámetro más influyente; avisos; salida de pytest; `TODO` nuevos. No inventes
cifras: todo número del reporte sale de un archivo escrito.
