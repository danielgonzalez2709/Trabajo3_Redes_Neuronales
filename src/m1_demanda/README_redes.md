# Guía de lectura — redes de M1 (`ventanas.py` y `redes.py`, AN-3)

```
 últimos 28 días de la ruta                       CODIFICADOR (lo único que cambia)
 pasado (lote, 28, 4)  ────────────────────────►  MLP: aplana → 2×[Linear 64, ReLU, Dropout]  ─┐
 [y/escala, sin, cos, especial]                   GRU/LSTM: día por día → último estado h      │ c (lote, unidades)
                                                                                               ▼
 embedding de ruta (3) · log-escala (1) · CALENDARIO del día h (13) · h/30 (1) ──► [ c | … ]  (lote, 30, entradas)
                                                                                               │ DECODIFICADOR: la misma
                                                                                               │ red para los 30 días
 μ = escala·softplus(z_μ)  ◄── `punto`                                                         ▼
 q0.5…q0.95 = escala·cuantiles_monotonos(…)  ◄──────────────────────────────────── z (lote, 30, 5)
 k = softplus(θ_ruta)  (una por ruta; solo la usa la pérdida)
```

| Pregunta | Dónde | Qué prueba lo verifica |
|---|---|---|
| ¿Cómo se escala y rellena la ventana? (R2, R3, B2) | `ventanas.py:158`, `:170` | `test_escala_a_mano`, `test_relleno_a_mano` |
| **¿Dónde entra el calendario?** (R5, regla 0.9) | se arma en `ventanas.py:271`; entra a la red en `redes.py:322` | `test_mismo_calendario_que_la_regresion_de_referencia` |
| ¿Qué ejemplos se entrenan? (R4: 459 por ruta) | `ventanas.py:339`, `:364` | `test_numero_de_ejemplos_a_mano`, `test_caja_blanca_…` |
| ¿De dónde sale k? (B1) | `ventanas.py:400`, `redes.py:279` | `test_dispersion_a_mano`, `test_la_red_arranca_en_el_k_inicial_de_cada_ruta` |
| MLP · GRU/LSTM · decodificador · red completa (R6) | `redes.py:223` · `:237` · `:266` · `:304` | `test_ecuaciones_de_la_gru_del_docstring_contra_pytorch` |
| Pérdida (R7) | `redes.py:424` | `test_perdida_total_a_mano_con_un_dia_enmascarado` |
| Entrenamiento de una época (R8) · `ajustar()` · `pronosticar()` | `redes.py:503` · `:571` · `:610` | `test_fuga_m1.py` (fábricas `red_mlp`, `red_gru`) |
| ¿Dónde está la parada temprana? (R9, B4) | `redes.py:691`, **fuera** de `ajustar()` | tramposa `RedQueValidaEnAjustar` en `test_fuga_m1.py` |
| ¿Por qué da siempre lo mismo? (R10) | `hilos_fijos`, `redes.py:174`; semillas, `:528` | `test_el_resultado_no_depende_de_los_hilos_de_fuera` |

**¿Cuántos parámetros y cómo lo sé?** `parametros_teoricos` (`redes.py:356`) los calcula a mano y `test_n_parametros_es_la_formula_a_mano`
exige que coincidan con PyTorch. Para 6 rutas (Linear: (entradas + 1)·salidas; GRU: 3·(u·d + u² + 2u), con **dos** sesgos por compuerta):

| Pieza | MLP 2×64 | GRU 1×32 |
|---|---|---|
| Codificador | (112+1)·64 + (64+1)·64 = 11 392 | 3·(32·4 + 32² + 2·32) = 3 648 |
| Decodificador (c + 3 + 1 + 13 + 1 entradas → 32 → 5) | (82+1)·32 + 33·5 = 2 821 | (50+1)·32 + 33·5 = 1 797 |
| Embedding 6·3 + θ 6 | 24 | 24 |
| **Total** | **14 237** | **5 469** |

```python
import pandas as pd
from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev, redes
cfg = apply_overrides(load_config("configs/m1/base.yaml"), ["modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=32"])
serie, calendario = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
p = ev.construir_particion(cfg)
curva = redes.curva_de_aprendizaje(cfg, serie, calendario, p, semilla=2026)      # elige mejor_epoca
red = redes.fabrica_red(cfg, p.fin_busqueda, epocas=curva["mejor_epoca"])        # red NUEVA
pred = ev.evaluar_origen_rodante(red, serie, calendario, p.origenes_validacion, particion=p)
print(curva["mejor_epoca"], red.n_parametros(), len(pred))                       # 23 5469 1620
```
Comando: `python -m src.m1_demanda.redes --config configs/m1/base.yaml` (MLP, ~20 s) o con los tres `--set` de arriba (GRU, ~1 min).
`punto` (la media μ) y `q0.5` (la mediana) son números distintos: salen de cabezas distintas. Solo evalúa validación; la prueba es AN-5.
