# M1: arnés de evaluación (AN-1) y pérdidas (AN-2) — guía de lectura

`evaluacion.py` **juzga** (numpy/pandas); `perdidas.py` es lo que la red **minimiza** (PyTorch). Decisiones: `andres.md` §3.1–§3.2 y
núcleo §5.3. Las líneas son las del 29-nov-2026; si cambian, busca por nombre. Pruebas: `tests/test_{evaluacion,perdidas,fuga}_m1.py`.

| Qué | Fórmula | Función (línea) | Prueba que lo verifica |
|---|---|---|---|
| Partición | búsqueda ≤ 2022-09-30; final ≤ 2022-12-31; 9 y 40 orígenes | `construir_particion` (132) | `test_particion_huella_igual_a_la_de_presupuesto` |
| Máscara | y = NaN si `sin_registro` | `mascara_observada` (156) | `test_los_dias_sin_registro_llegan_como_nan_en_pasajeros` |
| MAE · RMSE | media \|y − ŷ\| · √media (y − ŷ)² | `mae` (205) · `rmse` (216) | `test_mae_caso_a_mano` · `test_metricas_reales_por_un_camino_independiente` |
| Escala de MASE | media \|y_t − y_{t−7}\| en train | `escala_mase` (227) | `test_escala_mase_caso_a_mano`, `test_la_escala_no_cambia_si_se_alteran_datos_posteriores_al_corte` |
| MASE | MAE / escala (TODAS = promedio de las rutas) | `mase` (246) | `test_mase_del_ingenuo_en_train_es_uno` |
| Pinball | media max(q·e, (q−1)·e), e = y − q̂ | `pinball` (258) | `test_pinball_quedarse_corto_con_p90_pesa_nueve_veces_mas` |
| Cobertura | fracción con y ≤ q̂ (ideal q) | `cobertura` (272) | `test_cobertura_los_empates_cuentan_como_cubiertos` |
| Origen rodante | `ajustar()` una vez, `pronosticar()` por origen | `evaluar_origen_rodante` (423) | `test_el_arnes_reproduce_los_pred_test_de_camila` |
| Tabla de métricas | ruta × {total, tramo, h} × métrica | `metricas` (578) | `test_metricas_mase_agregada_es_promedio_simple_por_ruta` |
| Fuga | alterar lo posterior al origen no cambia el pronóstico | (prueba) | `test_alterar_datos_posteriores_al_origen_no_cambia_el_pronostico` |
| Dispersión | Var(y_t − y_{t−7}) / (2·media); Poisson ≈ 1 | `diagnostico_dispersion` (638) | `test_dispersion_poisson_iid_da_uno_en_ambas` |
| NLL Poisson | λ − y·log λ [+ lgamma(y+1)] | `nll_poisson` (88) | `test_poisson_completa_es_menos_logpmf_de_scipy` |
| NLL binomial negativa | Var = μ + μ²/k, p = k/(k+μ) | `nll_binomial_negativa` (136) | `test_nb_tiende_a_poisson_completa_cuando_k_crece` |
| Pinball (torch) | la misma; **orden (qhat, y)**, opuesto al de `evaluacion` | `pinball` (175) | `test_pinball_es_igual_a_la_de_evaluacion_numpy` |
| Cuantiles sin cruce | q_{i+1} = q_i + softplus(inc_i) | `cuantiles_monotonos` (222) | `test_cuantiles_monotonos_nunca_cruzan` |

**«¿Dónde se calcula la MASE y cómo sabes que está bien?»** `escala_mase` (227) y `mase` (246): el ingenuo evaluado en su propio train da
exactamente 1; hay casos a mano y la escala no cambia si se alteran datos posteriores al corte.

**Qué NO garantiza.** `main` no ajusta modelos: lee los `pred_test_*` ya escritos. El arnés entrega la serie completa al modelo: no impide mirar el
futuro, lo detecta la perturbación en los casos probados. `modelo.fin` es lo que el modelo declara.

```python
import pandas as pd
from src.comun.config import load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda.referencia import construir_modelos
particion = ev.construir_particion(load_config("configs/m1/evaluacion.yaml"))
serie = pd.read_parquet("data/processed/m1/demanda_diaria.parquet")
calendario = pd.read_parquet("data/processed/m1/calendario.parquet")
modelo = construir_modelos(load_config("configs/m1/referencia.yaml"))[1]  # regresión con calendario
pred = ev.evaluar_origen_rodante(modelo, serie, calendario, particion.origenes_prueba, particion=particion)
print(ev.metricas(pred, serie, particion).query("ruta_id == 'TODAS' and agrupacion == 'total'"))
```
Todo: `python -m src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml` → `results/data/m1/evaluacion/`.
