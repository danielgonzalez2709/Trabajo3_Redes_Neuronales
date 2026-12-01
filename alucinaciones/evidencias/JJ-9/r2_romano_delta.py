"""R2 (JJ-9), cazador-alucinaciones: ¿0,147 / 0,33 / 0,474 son el δ de Cliff de dos normales con d de Cohen 0,20 / 0,50 / 0,80?

Romano et al. (2006, pp. 14–15) lo afirman («with two normal distributions, a difference in means that represents a d effect size
of 0.20 will have of delta value of 0.147 …») apoyándose en la no superposición de Cohen (1988). El blog 07 lo repite como hecho.
Aquí se calcula:
  (a) el δ de Cliff exacto de dos normales de igual varianza: δ = P(X > Y) − P(X < Y) = 2Φ(d/√2) − 1  (X − Y ~ N(d, 2));
  (b) la medida de no superposición U1 de Cohen: U1 = (2Φ(d/2) − 1) / Φ(d/2);
  (c) una simulación de Monte Carlo de δ con 2 000 000 de pares por d (semilla 2026).
Uso: .venv\\Scripts\\python alucinaciones/evidencias/JJ-9/r2_romano_delta.py > alucinaciones/evidencias/JJ-9/r2_romano_delta_salida.txt
"""
import numpy as np
from scipy.stats import norm

rng = np.random.default_rng(2026)
print(f"{'d':>5} {'Romano':>7} {'δ exacto 2Φ(d/√2)−1':>21} {'δ Monte Carlo':>14} {'U1 de Cohen':>12}")
for d, romano in [(0.20, 0.147), (0.50, 0.33), (0.80, 0.474)]:
    delta = 2 * norm.cdf(d / np.sqrt(2)) - 1
    u1 = (2 * norm.cdf(d / 2) - 1) / norm.cdf(d / 2)
    n = 2_000_000
    x = rng.normal(d, 1, n)
    y = rng.normal(0, 1, n)
    mc = np.mean(x > y) - np.mean(x < y)
    print(f"{d:5.2f} {romano:7.3f} {delta:21.4f} {mc:14.4f} {u1:12.4f}")
print("\nd de Cohen para el que el δ exacto vale 0,147: d =", round(float(np.sqrt(2) * norm.ppf((1 + 0.147) / 2)), 4))
print("Lectura: los valores de Romano coinciden con U1 (no superposición), no con el δ de Cliff de dos normales.")
