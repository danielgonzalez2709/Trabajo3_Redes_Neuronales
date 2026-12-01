"""Auditor AN-4, ataque 4 (pregunta 8): sesgo de selección de S5 por SIMULACIÓN (no son datos del proyecto; tau y sigma son supuestos).
Valor del ensayo c con la semilla s = mu_c + eps_cs; mu_c ~ N(0, tau²), eps ~ N(0, sigma²). 25 configuraciones, top 3 por la semilla 0, 5 semillas, menor media.
Sesgo = E[valor reportado − mu de la ganadora], en unidades de sigma (negativo = optimista). No incluye el optimismo de elegir la época."""
import numpy as np
rng = np.random.default_rng(0); R = 20000
for tau in (0.0, 0.5, 1.0, 2.0):
    mu = rng.normal(0, tau, (R, 25)); eps = rng.normal(0, 1, (R, 25, 5)); v = mu[..., None] + eps; i = np.arange(R)
    top = np.argsort(v[..., 0], axis=1)[:, :3]; media = v[i[:, None], top].mean(-1); g = top[i, media.argmin(1)]
    res = {"mejor ensayo individual": v[i, top[:, 0], 0] - mu[i, top[:, 0]], "media de 5 (S5, incluye run_id 0)": v[i, g].mean(-1) - mu[i, g],
           "media de run_id 1..4 de esa misma ganadora": v[i, g, 1:].mean(-1) - mu[i, g]}
    print(f"tau/sigma = {tau}:", "; ".join(f"{k} {x.mean():+.2f}" for k, x in res.items()), "| P(gana la mejor de las 25)", round(float((g == mu.argmin(1)).mean()), 2) if tau else "-")
