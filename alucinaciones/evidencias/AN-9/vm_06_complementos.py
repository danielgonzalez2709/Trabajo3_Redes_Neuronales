"""AN-9: complementos: épocas de los 50 ensayos, desviación por tramo, cuantiles sin cruce en los 60 parquet de semillas,
regla 0.9 (vacaciones conocibles a menos de 30 días en train) y ejemplos de validación de las curvas."""
import glob, json
import numpy as np, pandas as pd
R = "results/data/m1/"
h = json.load(open(R + "hpo_ensayos.json"))
par = [(f, e["numero"], e["epoca_parada"], e["estado"]) for f in ("mlp", "secuencial") for e in h["familias"][f]["ensayos"]]
print("épocas de parada de los 50 ensayos: max", max(p[2] for p in par), "; estados", {p[3] for p in par})
s = json.load(open(R + "summary.json"))
dd = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); dd["fecha"] = pd.to_datetime(dd["fecha"])
esc = {}
for r, g in dd[(dd.fecha >= "2021-06-01") & (dd.fecha <= "2022-12-31")].groupby("ruta_id"):
    y = g.set_index("fecha")["pasajeros"].astype(float); esc[r] = (y - y.shift(7)).abs().dropna().mean()
for m in ("red_gru", "red_mlp"):
    filas = []
    for f in glob.glob(R + f"semillas/pred/{m}_seed*.parquet"):
        p = pd.read_parquet(f)
        filas.append({t: np.mean([(g.y - g.punto).abs().mean() / esc[r] for r, g in p[(p.h >= a) & (p.h <= b)].groupby("ruta_id")])
                      for t, (a, b) in {"1-7": (1, 7), "8-14": (8, 14), "15-30": (15, 30)}.items()})
    T = pd.DataFrame(filas); print(m, "MASE por tramo, media", T.mean().round(3).to_dict(), "desv", T.std(ddof=1).round(3).to_dict())
cruces = 0; neg = 0
for f in glob.glob(R + "semillas/pred/*.parquet") + glob.glob(R + "pred_test_*.parquet"):
    p = pd.read_parquet(f); q = p[["q0.5", "q0.75", "q0.9", "q0.95"]].to_numpy()
    cruces += int((np.diff(q, axis=1) < 0).sum()); neg += int((q < 0).sum())
print("cruces de cuantiles en", len(glob.glob(R + 'semillas/pred/*.parquet')) + 4, "archivos:", cruces, "; cuantiles negativos:", neg)
cal = pd.read_parquet("data/processed/m1/calendario.parquet"); cal["fecha"] = pd.to_datetime(cal["fecha"])
for mun in ("11001", "76001", "15759", "52001", "52356"):
    c = cal[(cal.fecha >= "2021-06-01") & (cal.fecha <= "2022-12-31") & cal[f"vacaciones_escolares_{mun}"].fillna(False).astype(bool)]
    cd = pd.to_datetime(c[f"vacaciones_escolares_{mun}_conocible_desde"])
    tarde = c[cd > c.fecha - pd.Timedelta(days=30)]
    print(mun, "días de vacaciones en train conocibles con < 30 días:", tarde.fecha.dt.date.tolist())
c0 = json.load(open(R + "curvas/red_gru_seed0.json")); print("claves curva:", list(c0.keys()))
print({k: v for k, v in c0.items() if not isinstance(v, list)})
