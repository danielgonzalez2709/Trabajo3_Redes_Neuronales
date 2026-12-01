"""Orquestador AN-5: recalcula, sin usar el resumen, las afirmaciones clave del analista (AN-5f). Solo lectura; correr desde la raíz."""
import json, numpy as np, pandas as pd
R = "results/data/m1/"
L = lambda p: pd.read_parquet(R + p)
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); S["fecha"] = pd.to_datetime(S.fecha)
esc = {}
for r, g in S[(S.fecha >= "2021-06-01") & (S.fecha <= "2022-12-31")].groupby("ruta_id"):
    x = g.set_index("fecha").apply(lambda f: np.nan if f.sin_registro else f.pasajeros, axis=1); esc[r] = x.diff(7).abs().mean()
def met(d):
    e = (d.punto - d.y); o = dict(mae=e.abs().mean(), rmse=(e**2).mean()**.5, mase=(e.abs() / d.ruta_id.map(esc)).mean())
    for q in (.5, .75, .9, .95):
        u = d.y - d[f"q{q}"]; o[f"pin{q}"] = np.maximum(q*u, (q-1)*u).mean(); o[f"cob{q}"] = (d.y <= d[f"q{q}"]).mean()
    return o | {"ancho": (d["q0.95"] - d["q0.5"]).mean()}
ref = {n: L(f"pred_test_{n}.parquet") for n in ("regresion_calendario", "ingenuo_estacional")}
red = {n: [L(f"semillas/pred/{n}_seed{k}.parquet") for k in range(30)] for n in ("red_mlp", "red_gru")}
T = {n: pd.DataFrame([met(d) for d in v]) for n, v in red.items()}; B = {n: met(d) for n, d in ref.items()}
for n, t in T.items():
    print(n, "MASE", round(t.mase.mean(), 4), "semillas mejores que regresión:", {c: int((t[c] < B["regresion_calendario"][c]).sum()) for c in t if c[:3] != "cob" and c != "ancho"},
          "que ingenuo p95:", int((t["pin0.95"] < B["ingenuo_estacional"]["pin0.95"]).sum()), "ancho", round(t.ancho.mean()), "cob0.9>0.95:", int((t["cob0.9"] > .95).sum()))
    print("  min pin0.95", round(t["pin0.95"].min(), 3), "run_id", int(t["pin0.95"].idxmin()), "| segundo", round(t["pin0.95"].nsmallest(2).iloc[1], 3), "| peor-mejor cob0.5", round(t["cob0.5"].min(), 3), round(t["cob0.5"].max(), 3))
print("ancho refs", {n: round(v["ancho"]) for n, v in B.items()})
print("dif. pareada MASE", round((T["red_gru"].mase - T["red_mlp"].mase).mean(), 4), "corr", round(np.corrcoef(T["red_gru"].mase, T["red_mlp"].mase)[0, 1], 3), "RMSE GRU<MLP", int((T["red_gru"].rmse < T["red_mlp"].rmse).sum()))
def sesgo(ds):
    d = pd.concat(ds); d = d[d.ruta_id == "11001-15759"]; return (d.punto - d.y).groupby(pd.to_datetime(d.fecha).dt.strftime("%Y-%m")).mean().round(0)
print(pd.DataFrame({**{n: sesgo(v) for n, v in red.items()}, **{n: sesgo([d]) for n, d in ref.items()}}))
for nom, cond in (("sin 11001-15759", lambda d: d.ruta_id != "11001-15759"), ("sin diciembre", lambda d: pd.to_datetime(d.fecha).dt.month != 12)):
    print(nom, {n: round(np.mean([met(d[cond(d)])["mase"] for d in v]), 3) for n, v in red.items()}, {n: round(met(d[cond(d)])["mase"], 3) for n, d in ref.items()})
x = S[(S.ruta_id == "11001-15759") & (S.fecha >= "2022-06-01") & (S.fecha <= "2022-12-31")]; print(x.groupby(x.fecha.dt.strftime("%Y-%m")).pasajeros.mean().round(0).to_dict())
print(S[(S.fecha >= "2023-03-01") & S.anomalo][["ruta_id", "fecha", "pasajeros"]].to_string(), "\nescalas", {k: round(v, 1) for k, v in esc.items()})
