# AN-2 — prompt literal al `verificador-matematico` (Opus), 2026-11-29

Verifica de forma independiente la matemática de `src/m1_demanda/perdidas.py` (solo lectura en `src/` y `tests/`; guarda scripts y salidas en
`alucinaciones/evidencias/AN-2/`). Contexto: `docs/spec/partes/andres.md` §3.2 (D7, A3) y Anexo M1 (tarea 7 y fundamentación) de `docs/spec/SPEC.md`.
1. Deriva a mano, sin mirar el código: NLL Poisson desde su pmf; NLL binomial negativa (media μ, dispersión k, Var = μ + μ²/k) desde su pmf; pinball
   desde la Laplace asimétrica (con su constante de normalización); gradientes. Compara con los docstrings, línea por línea.
2. Numérico: contra scipy y mpmath (alta precisión) en rejilla con y ∈ {0, 1, …, 8000}, k de 1e-6 a 1e12, float32 y float64, y ambos lados de
   UMBRAL_STIRLING (¿salto en valor o gradiente en k ≈ 1e4?). Cota de error de la serie de Stirling truncada. Gradientes vs. diferencias finitas.
3. ¿La pinball minimiza en el cuantil? ¿pinball_multiple es lo que dice? ¿EPSILON_TASA sesga con tasas reales (~1000–4000)? ¿cuantiles_monotonos no cruza en
   float32? ¿Las afirmaciones del docstring (límites k→∞, precisión medida, subgradiente en el empate) son ciertas?
4. A3: el factor 2 de la dispersión en `src/m1_demanda/evaluacion.py` (`diagnostico_dispersion`).
Salida: tabla afirmación | derivación o prueba | veredicto. Bloqueante o no. CANDIDATO A HALLAZGO (Matemáticas) solo con evidencia: en particular signo o peso de
la pinball, p de la NB y todo lo que el docstring afirme y sea falso. No uses comandos que esperen entrada por teclado.
