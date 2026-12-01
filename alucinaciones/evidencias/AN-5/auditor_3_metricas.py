"""Auditor AN-5, pregunta 3: recálculo INDEPENDIENTE (sin evaluacion.py) de las métricas de una semilla y de los resúmenes."""
import numpy as np
from auditor_comun import *


def recalcular(pred, serie, inicio=date(2021, 6, 1), fin=date(2022, 12, 31)):
    """{(nivel, ruta, métrica): valor} con numpy y pandas solamente. `y` sale de la serie, no de pred."""
    s = serie.assign(y=serie["pasajeros"].where(~serie["sin_registro"]).astype(float), f=pd.to_datetime(serie["fecha"]).dt.date)
    y = s.set_index(["ruta_id", "f"])["y"]
    esc = {}
    for r, g in s[(s.f >= inicio) & (s.f <= fin)].sort_values("f").groupby("ruta_id"):
        v = g["y"].to_numpy()
        assert len(v) == (fin - inicio).days + 1
        e = lambda x: np.nanmean(np.abs(x[7:] - x[:-7]))
        esc[r] = {"mase": e(v), "mase_12m": e(v[-365:])}
    p = pred.assign(y=[y[(r, pd.Timestamp(f).date())] for r, f in zip(pred.ruta_id, pred.fecha)])
    out = {}
    niveles = {"total": p.h > 0, "1-7": p.h <= 7, "8-14": (p.h > 7) & (p.h <= 14), "15-30": p.h > 14, **{f"h{i}": p.h == i for i in range(1, 31)}}
    for n, mk in niveles.items():
        q = p[mk]
        for r in [*esc, "TODAS"]:
            g = q if r == "TODAS" else q[q.ruta_id == r]
            g = g[g.y.notna()]
            er = (g.y - g.punto).to_numpy()
            out[n, r, "mae"], out[n, r, "rmse"] = np.abs(er).mean(), np.sqrt((er ** 2).mean())
            for c in (0.5, 0.75, 0.9, 0.95):
                d = (g.y - g[f"q{c:g}"]).to_numpy()
                out[n, r, f"pinball_q{c:g}"] = np.where(d >= 0, c * d, (c - 1) * d).mean()
                out[n, r, f"cobertura_q{c:g}"] = (d <= 0).mean()
        for m in ("mase", "mase_12m"):
            for r in esc:
                out[n, r, m] = out[n, r, "mae"] / esc[r][m]
            out[n, "TODAS", m] = np.mean([out[n, r, m] for r in esc])
    return out, esc


def leer(met, n, r, m):
    if n.startswith("h"):
        b = met["por_dia"]; b = b["TODAS"] if r == "TODAS" else b["por_ruta"][r]
        return b[m][int(n[1:]) - 1]
    b = met if n == "total" else met["por_tramo"][n]
    return (b["TODAS"] if r == "TODAS" else b["por_ruta"][r])[m]


def comparar(met, pred, serie):
    ref, esc = recalcular(pred, serie)
    peor = max((abs(leer(met, *k) - v) / max(abs(v), 1e-12), k) for k, v in ref.items())
    assert all(np.isfinite(v) for v in ref.values()) and all(np.isfinite(leer(met, *k)) for k in ref)  # sin NaN que escondan nada
    return peor, len(ref), esc


if __name__ == "__main__":
    raiz, s, c = montar()
    for fam in ("mlp", "secuencial"):
        for con_huecos in (False, True):
            s2 = s
            if con_huecos:  # huecos y anómalos en train y en prueba, para que la máscara importe
                rng = np.random.default_rng(0)
                s2 = s.assign(sin_registro=s.sin_registro | (rng.random(len(s)) < 0.05))
            r = ex.correr_semilla(load_config(raiz / f"red_{fam}.yaml"), s2, c, P, 0)
            peor, n, esc = comparar(r["metricas"], r["prediccion"], s2)
            print(f"{fam}, huecos={con_huecos}: {n} valores (total, 3 tramos, 30 días × rutas y TODAS × 12 métricas); peor diferencia relativa {peor}")
        mal, _ = recalcular(r["prediccion"], s2, fin=date(2022, 9, 30))  # control positivo: escala de fin_busqueda
        difieren = {k[2] for k, v in mal.items() if abs(leer(r["metricas"], *k) - v) > 1e-9 * abs(v)}
        print("  control con la escala hasta 2022-09-30: métricas que difieren =", sorted(difieren))
        k = next(iter(esc)); print("  escalas", k, esc[k], "| con fin_busqueda serían", ev.escalas_por_ruta(s2, P, P.fin_busqueda)[k])
    print("orígenes evaluados:", len(P.origenes_prueba), P.origenes_prueba[0], "…", P.origenes_prueba[-1], "| objetivos hasta", r["prediccion"].fecha.max())
