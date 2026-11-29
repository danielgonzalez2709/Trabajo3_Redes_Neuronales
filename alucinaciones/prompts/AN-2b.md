# AN-2b — prompt literal al `implementador-experto` (Opus): correcciones tras revisor-calidad y verificador-matematico, 2026-11-29

Reglas de AN-2a (sin commits). Editas solo `src/m1_demanda/perdidas.py`, `tests/test_perdidas_m1.py` y, en `src/m1_demanda/evaluacion.py`,
ÚNICAMENTE el docstring de `diagnostico_dispersion` (punto 5). Evidencia: `alucinaciones/evidencias/AN-2/`.
1. BLOQUEANTE (reproducido por el orquestador): ∂NLL_BN/∂k errónea en k = UMBRAL_STIRLING exacto, porque `clamp(min=...)` tiene derivada 0 en el
   empate. Prueba primero (k = 1e4 exacto y sus vecinos con nextafter, float32 y float64, contra la derivada exacta con digamma de alta
   precisión o scipy, no contra el propio código); muestra el rojo. Arreglo: entrada segura con `torch.where`, sin depender del empate de `clamp`.
   Revisa si hay el mismo problema de empate en OTRO punto del módulo (clamp, where, maximum) y dilo.
2. Docstrings falsos: «Entradas float64: ≤ 1e-11» (contraejemplo 1,19e-11) → la cota medida; «pierde todas las cifras» desde k ≥ 1e4 → en 1e4
   conserva ~11; −850,7: nombra qué variante de la resta lo da.
3. `cuantiles_monotonos`: el motivo «no con cumsum» no está demostrado (en CPU cumsum tampoco cruzó; GPU no probada). Deja la propiedad (x + s ≥ x con
   redondeo si s ≥ 0) y quita la afirmación sobre cumsum.
4. Derivación de la NB: reescribe «−log p = … y −log(1−p) = …» para que la conjunción no parezca la variable y. Quita «decidida por el
   orquestador». `_conteo_observado` no reasigna su parámetro. Pruebas: la aserción `a > b > c > d or d < 1e-5` pasa a dos aserciones; nombres
   `t`, `p`, `m` de ayudantes de módulo → explícitos.
5. `diagnostico_dispersion`: «los cambios de media (…, tendencia, …) la suben» es falso si la tendencia es LINEAL (y_t − y_{t−7} le suma una
   constante y la varianza no cambia) → «tendencia no lineal» con esa explicación breve.
Informe: rojo→verde real, pytest de `test_perdidas_m1.py` y `test_evaluacion_m1.py`, salida de `alucinaciones/evidencias/AN-2/verificar_umbral.py` con
el código corregido (debe salir 0), SHA-256 de `results/data/m1/evaluacion/*` sin cambios y lo que no hiciste.
