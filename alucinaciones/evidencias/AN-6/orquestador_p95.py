"""Evidencia AN-6: días del último origen en que lo observado supera el P95 (y el P90) de la semilla 0, y cobertura por ruta."""
import json
import pandas as pd
R = "results/data/m1/"
modelo = json.load(open(R + "mejor_red.json"))["modelo"]
p = pd.read_parquet(f"{R}pred_test_{modelo}.parquet")
u = p[p["origen"] == p["origen"].max()]
print("origen", u["origen"].iloc[0])
print(u.assign(sobre_p95=u["y"] > u["q0.95"], sobre_p90=u["y"] > u["q0.9"]).groupby("ruta_id")[["sobre_p95", "sobre_p90"]].sum())
m = json.load(open(f"{R}semillas/{modelo}_seed0.json"))["metricas"]
print("semilla 0, TODAS:", m["TODAS"]["cobertura_q0.9"], m["TODAS"]["cobertura_q0.95"])
print("semilla 0, P90 por ruta:", {r: round(v["cobertura_q0.9"], 4) for r, v in m["por_ruta"].items()})
s = json.load(open(R + "summary.json"))["modelos"][modelo]["TODAS"]
print("media de 30:", s["cobertura_q0.9"]["media"], s["cobertura_q0.95"]["media"])
