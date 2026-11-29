# AN-2a — prompt literal al `implementador-experto` (Opus), 2026-11-29

Eres el implementador-experto de **AN-2** (pérdidas de M1). Dirige Andrés, rama `dev/andres` (ya activa). Español. `.venv/bin/python`. Sin
internet, sin commits, push ni cambio de rama. Si algo contradice el Spec, detente y repórtalo.

Lee: `docs/spec/SPEC.md` §0, §3, §4.1, §5.1–§5.3, §6 y del Anexo M1 tareas 7 y 8 y «Fundamentación matemática del módulo»;
`docs/spec/partes/andres.md` §3.0–§3.2 (D7, A3, A5 [DECIDIDO]); `alucinaciones/prompts/AN-1.md` §3 (bloque `perdidas.py`), §4 (viñeta `perdidas`)
y §5 (código limpio): son tu especificación literal, salvo las precisiones. Para estilo: `src/m1_demanda/evaluacion.py` (no lo edites: otro
agente lo cambia a la vez, igual que sus pruebas).

Crear SOLO `src/m1_demanda/perdidas.py` y `tests/test_perdidas_m1.py`.

Precisiones
1. Máscara booleana: True = observado. `mascara=None` = todo observado. Reducción = media sobre los observados. Sin observados →
   ValueError. Formas distintas → ValueError. Un NaN en `y` (o en la predicción) enmascarado NO puede contaminar ni la pérdida ni el
   gradiente: se quitan los no observados ANTES de la fórmula. NaN observado → ValueError.
2. `nll_poisson`: tasa − y·log(tasa) [+ lgamma(y+1) si `completa`]. Comparar Poisson con binomial negativa exige `completa=True`: dilo en el
   docstring. `nll_binomial_negativa` siempre completa (media μ, dispersión k, Var = μ + μ²/k), en espacio log, estable con y ≈ 8 000,
   y = 0, k muy grande y muy pequeño, en float32 y float64; documenta la precisión medida en float32 con k grande.
   tasa, media y dispersión ≤ 0 → ValueError.
3. `pinball`: max(q·e, (q−1)·e), e = y − q̂; 0 < q < 1 o ValueError. `pinball_multiple`: cuantiles en la última dimensión de `qhats`; media
   sobre cuantiles (documentada).
4. `cuantiles_monotonos(base, incrementos)`: base (...), incrementos (..., n−1) → (..., n). No decreciente siempre (en float32
   softplus puede hacerse 0: q_{i+1} = q_i es válido).
5. `tasa_positiva(z, escala=1.0)` = escala·softplus(z) + EPSILON_TASA (constante con nombre): nunca 0, para que log(tasa) no sea −inf.
   Decisión del orquestador; docúmentala como desviación numérica de la fórmula literal del prompt. escala ≤ 0 → ValueError.
6. Cada docstring lleva la ecuación y la DERIVACIÓN corta desde su pmf o densidad (Poisson, binomial negativa, Laplace asimétrica), símbolos,
   unidades, NaN, errores y `TODO(cita)`. Tipos en todas las firmas. Sin funciones > 40 líneas.

Pruebas primero (muestra que fallan), ≥ 5 casos por función: las de la viñeta `perdidas` del prompt §4, completas, más: pinball torch =
`evaluacion.pinball` numpy en datos aleatorios; gradiente finito con y = NaN enmascarado; media(máscara) = media sobre el subconjunto;
gradcheck de todas; gradiente de cuantiles_monotonos y tasa_positiva con z = −200; signo del gradiente de pinball a cada lado; integral o
suma numérica de la pmf NB = 1 y varianza = μ + μ²/k; mutaciones plantadas (peso de pinball invertido, signo de e, p y 1−p de la NB, Var = μ + kμ²,
softplus sin sumar el anterior, máscara ignorada) que las pruebas detectan (en copia temporal).

Informe breve: formulación, archivos, rojo→verde real, mutaciones, dudas y riesgos.
