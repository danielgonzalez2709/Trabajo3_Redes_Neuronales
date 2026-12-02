"""AN-9 verificador-matematico: puntos 4-6. Recalcula desde data/processed/m1 y los parquet de pronóstico, sin importar
el código del repo (solo pandas/numpy). Ejecutar desde la raíz del repo."""
import glob, json, re
from datetime import date, timedelta
import numpy as np, pandas as pd

R = "results/data/m1/"
part = json.load(open(R + "evaluacion/particion.json"))
INI, FB, FE = (pd.Timestamp(part[k]) for k in ("inicio_entrenamiento", "fin_busqueda", "fin_entrenamiento"))
dd = pd.read_parquet("data/processed/m1/demanda_diaria.parquet")
dd["fecha"] = pd.to_datetime(dd["fecha"])
dd["y"] = dd["pasajeros"].where(~dd["sin_registro"]).astype(float)
RUTAS = sorted(dd.ruta_id.unique())
print("sin_registro desde 2021-06-01:", int(dd.loc[dd.fecha >= INI, "sin_registro"].sum()))

def escala(r, fin):
    s = dd[(dd.ruta_id == r) & (dd.fecha >= INI) & (dd.fecha <= fin)].set_index("fecha")["y"]
    s = s.reindex(pd.date_range(INI, fin))
    dif = (s - s.shift(7)).abs().dropna()
    return dif.mean(), len(dif)
ESC = {r: escala(r, FE)[0] for r in RUTAS}
print("escala MASE (train hasta fin_entrenamiento):", {r: round(v, 2) for r, v in ESC.items()})

# dispersión y k0
print("\n=== dispersion.json recalculado ===")
for r in RUTAS:
    s = dd[(dd.ruta_id == r) & (dd.fecha >= INI) & (dd.fecha <= FE)].set_index("fecha")["y"].reindex(pd.date_range(INI, FE))
    dif = (s - s.shift(7)).dropna()
    m = s.mean(); razon = dif.var(ddof=1) / (2 * m)
    den = dif.var(ddof=1) / 2 - m
    k0 = min(1000.0, m * m / den) if den > 0 else 1000.0
    print(f"{r}: dias {s.notna().sum()} media {m:.1f} pares {len(dif)} razon {razon:.1f}  k0(fin_entrenamiento) {k0:.2f}")

y_true = dd.set_index(["ruta_id", "fecha"])["y"]

def metricas(p):
    p = p.copy(); p["fecha"] = pd.to_datetime(p["fecha"])
    yy = y_true.reindex(pd.MultiIndex.from_frame(p[["ruta_id", "fecha"]])).to_numpy()
    assert np.allclose(yy, p["y"].to_numpy(), equal_nan=True), "y del parquet ≠ datos"
    p["yv"] = yy
    p = p[~np.isnan(p.yv)]
    out = {}
    def mets(g):
        e = g.yv - g.punto
        d = {"mae": e.abs().mean()}
        for q in (0.5, 0.75, 0.9, 0.95):
            u = g.yv - g[f"q{q}"]
            d[f"pin{q}"] = np.maximum(q * u, (q - 1) * u).mean()
            d[f"cob{q}"] = (g.yv <= g[f"q{q}"]).mean()
        return d
    por = {r: mets(g) | {"mase": (g.yv - g.punto).abs().mean() / ESC[r]} for r, g in p.groupby("ruta_id")}
    tod = mets(p) | {"mase": np.mean([por[r]["mase"] for r in RUTAS])}
    tr = {}
    for nom, (a, b) in {"1-7": (1, 7), "8-14": (8, 14), "15-30": (15, 30)}.items():
        g = p[(p.h >= a) & (p.h <= b)]
        tr[nom] = np.mean([(gg.yv - gg.punto).abs().mean() / ESC[r] for r, gg in g.groupby("ruta_id")])
    hh = {h: np.mean([(gg.yv - gg.punto).abs().mean() / ESC[r] for r, gg in p[p.h == h].groupby("ruta_id")]) for h in (1, 7)}
    return tod, por, tr, hh, p

s = json.load(open(R + "summary.json"))
print("\n=== referencias (deterministas) ===")
ref = {}
for m in ("regresion_calendario", "ingenuo_estacional"):
    tod, por, tr, hh, _ = metricas(pd.read_parquet(R + f"pred_test_{m}.parquet"))
    ref[m] = (tod, por, tr, hh)
    print(m, {k: round(v, 3) for k, v in tod.items()}, "tramos", {k: round(v, 3) for k, v in tr.items()}, "h1/h7", {k: round(v, 3) for k, v in hh.items()})
    print("   por ruta MASE", {r: round(por[r]["mase"], 3) for r in RUTAS})
    print("   por ruta cob0.9", {r: round(por[r]["cob0.9"], 3) for r in RUTAS})
    print("   summary MASE", s["modelos"][m]["TODAS"]["mase"]["media"] if isinstance(s["modelos"][m]["TODAS"]["mase"], dict) else s["modelos"][m]["TODAS"]["mase"])

print("\n=== redes: 30 semillas desde semillas/pred ===")
reg_mase = ref["regresion_calendario"][0]["mase"]; reg_por = ref["regresion_calendario"][1]
reg_pin90 = ref["regresion_calendario"][0]["pin0.9"]
for red in ("red_gru", "red_mlp"):
    archivos = sorted(glob.glob(R + f"semillas/pred/{red}_seed*.parquet"), key=lambda f: int(re.search(r"seed(\d+)", f).group(1)))
    filas, porr, tram, hs = [], [], [], []
    for f in archivos:
        tod, por, tr, hh, p = metricas(pd.read_parquet(f))
        filas.append(tod); porr.append(por); tram.append(tr); hs.append(hh)
        if f.endswith("seed0.parquet"):
            amp = (p["q0.95"] - p["q0.5"]).mean()
    T = pd.DataFrame(filas)
    print(red, "n =", len(T))
    for c in ("mase", "mae", "pin0.5", "pin0.75", "pin0.9", "pin0.95", "cob0.5", "cob0.75", "cob0.9", "cob0.95"):
        print(f"   {c}: media {T[c].mean():.4f} desv {T[c].std(ddof=1):.4f} min {T[c].min():.4f} max {T[c].max():.4f}")
    print("   semillas MASE < regresión:", int((T.mase < reg_mase).sum()), "; pinball P90 > regresión:", int((T["pin0.9"] > reg_pin90).sum()))
    print("   sin run_id 0..4:", round(T.mase[5:].mean(), 4), round(T.mase[5:].std(ddof=1), 4))
    print("   semilla 0: MASE", round(T.mase[0], 4), "MAE", round(T.mae[0], 2), "cob0.9", round(T["cob0.9"][0], 4), "cob0.95", round(T["cob0.95"][0], 4))
    for r in RUTAS:
        v = np.array([pp[r]["mase"] for pp in porr]); c9 = np.array([pp[r]["cob0.9"] for pp in porr])
        print(f"   {r}: MASE {v.mean():.3f} ± {v.std(ddof=1):.3f}  mediana {np.median(v):.3f}  mejores que regresión {int((v < reg_por[r]['mase']).sum())}  cob0.9 media {c9.mean():.3f} semilla0 {c9[0]:.3f}")
    TR = pd.DataFrame(tram); print("   tramos media", TR.mean().round(3).to_dict())
    H = pd.DataFrame(hs); print("   h1/h7 media", H.mean().round(3).to_dict())

print("\n=== amplitud P95 − P50 (media de filas, media de semillas) ===")
for m in ("red_gru", "red_mlp"):
    a = [ (lambda p: (p["q0.95"] - p["q0.5"]).mean())(pd.read_parquet(f)) for f in glob.glob(R + f"semillas/pred/{m}_seed*.parquet")]
    print(m, "media de semillas", round(np.mean(a), 1), "; semilla 0", round((lambda p: (p['q0.95'] - p['q0.5']).mean())(pd.read_parquet(R + f'semillas/pred/{m}_seed0.parquet')), 1))
p = pd.read_parquet(R + "pred_test_regresion_calendario.parquet"); print("regresión", round((p["q0.95"] - p["q0.5"]).mean(), 1))

print("\n=== estructura de la prueba ===")
p = pd.read_parquet(R + "pred_test_red_gru.parquet"); p["fecha"] = pd.to_datetime(p["fecha"]); p["origen"] = pd.to_datetime(p["origen"])
print("filas", len(p), "orígenes", p.origen.nunique(), "días de la semana de los orígenes", p.origen.dt.day_name().unique().tolist(),
      "pares por ruta", p.groupby("ruta_id").size().unique().tolist(), "fechas distintas", p.fecha.nunique())
cnt = p[p.ruta_id == RUTAS[0]].groupby("fecha").size(); print("orígenes por fecha min/max", cnt.min(), cnt.max())
ult = p[p.fecha >= "2023-12-26"]; print("26–31 dic: orígenes", sorted(ult.origen.dt.date.unique()), "h", sorted(ult.h.unique()))
print("anómalos de prueba:", dd[(dd.anomalo) & (dd.fecha >= "2023-01-01")][["ruta_id", "fecha"]].values.tolist())
print("anómalos de train:", dd[(dd.anomalo) & (dd.fecha >= INI) & (dd.fecha <= FE)][["ruta_id", "fecha"]].values.tolist())

print("\n=== temporada alta: fecha >= 2023-12-10, semilla 0 ===")
for m in ("red_gru", "red_mlp", "regresion_calendario", "ingenuo_estacional"):
    p = pd.read_parquet(R + f"pred_test_{m}.parquet"); p["fecha"] = pd.to_datetime(p["fecha"])
    t = p[p.fecha >= "2023-12-10"]
    cal = pd.read_parquet("data/processed/m1/calendario.parquet"); cal["fecha"] = pd.to_datetime(cal["fecha"])
    fda = set(cal.loc[cal.fin_de_anio, "fecha"])
    t2 = p[p.fecha.isin(fda)]
    print(f"{m}: filas {len(t)} (fin_de_anio: {len(t2)}) fechas {t.fecha.nunique()} orígenes {t.origen.nunique()}  MAE fin de año {(t.y - t.punto).abs().mean():.1f}  MAE total {(p.y - p.punto).abs().mean():.1f}  cob P90 {(t.y <= t['q0.9']).mean():.3f}  sesgo {(t.punto - t.y).mean():.1f}  r(total) {np.corrcoef(p.y, p.punto)[0,1]:.3f}")

print("\n=== peores (origen, ruta) de la GRU semilla 0 por MAE ===")
p = pd.read_parquet(R + "pred_test_red_gru.parquet")
w = p.assign(e=(p.y - p.punto).abs()).groupby(["origen", "ruta_id"]).e.mean().sort_values(ascending=False).head(4); print(w)
o = p[(p.origen.astype(str) == "2023-12-01") & (p.ruta_id == "11001-15759")]; print("días sobre P95 en 11001-15759 desde 2023-12-01:", int((o.y > o["q0.95"]).sum()), "de", len(o))

print("\n=== curvas: mejores épocas ===")
for red in ("red_gru", "red_mlp"):
    eps = [json.load(open(f))["mejor_epoca"] for f in glob.glob(R + f"semillas/{red}_seed*.json")]
    c0 = json.load(open(R + f"semillas/{red}_seed0.json"))
    print(red, "min", min(eps), "max", max(eps), "n", len(eps), "semilla0 mejor", c0["mejor_epoca"], "parada", c0["epoca_parada"],
          "tiempo suma", round(sum(json.load(open(f))["tiempo_s"] for f in glob.glob(R + f"semillas/{red}_seed*.json")), 1))
