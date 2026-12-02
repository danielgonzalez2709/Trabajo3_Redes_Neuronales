"""AN-9, cazador-alucinaciones: comprobaciones reproducibles (sin internet, solo lee results/ y src/).

1. Qué orígenes pronostican cada fecha de fin de año 2023 (afirmación «del 26 al 31-dic lo pronostica un solo origen»).
2. La NLL de Poisson COMPLETA y la de la binomial negativa están en la misma escala (nats por día del mismo y):
   con k grande la BN coincide con la Poisson completa (afirmación «las verosimilitudes no están en la misma escala»).
3. Hardware: qué archivo registra el CPU de la búsqueda (hpo_ensayos.json) y el de las 30 semillas (summary.json).

Uso: .venv/bin/python -I alucinaciones/evidencias/AN-9/caz_01_comprobaciones.py  (desde la raíz del repo)
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import torch

RAIZ = Path.cwd()
sys.path.insert(0, str(RAIZ))
from src.m1_demanda import perdidas  # noqa: E402

print("== 1. Orígenes por fecha, fin de año 2023 (pred_test_red_gru.parquet) ==")
p = pd.read_parquet(RAIZ / "results/data/m1/pred_test_red_gru.parquet")
q = p[p["ruta_id"] == sorted(p["ruta_id"].unique())[0]]
q = q[pd.to_datetime(q["fecha"]) >= pd.Timestamp("2023-12-20")]
g = q.groupby("fecha").agg(n_origenes=("origen", "nunique"), origenes=("origen", lambda s: sorted({str(x) for x in s})),
                           h=("h", lambda s: sorted(set(int(x) for x in s))))
print(g.to_string())
solo_uno = [str(f) for f, n in g["n_origenes"].items() if n == 1]
print("fechas con un solo origen:", solo_uno[0], "...", solo_uno[-1], f"({len(solo_uno)} fechas)")

print("\n== 2. Escala de las NLL (nats por día) ==")
torch.manual_seed(0)
y = torch.poisson(torch.full((1000,), 300.0)).double()
mu = torch.full_like(y, 300.0)
pois = perdidas.nll_poisson(mu, y, completa=True).item()
pois_sin = perdidas.nll_poisson(mu, y, completa=False).item()
for k in (1.0, 10.0, 1e3, 1e6, 1e9):
    bn = perdidas.nll_binomial_negativa(mu, torch.full_like(y, k), y).item()
    print(f"k = {k:>8.0e}: NLL BN = {bn:.6f}")
print(f"Poisson completa = {pois:.6f}; Poisson sin log y! = {pois_sin:.6f}")

print("\n== 3. CPU registrado ==")
hpo = json.loads((RAIZ / "results/data/m1/hpo_ensayos.json").read_text())
summ = json.loads((RAIZ / "results/data/m1/summary.json").read_text())
print("hpo_ensayos.json evidencia: cpu =", hpo["evidencia"].get("cpu", "NO REGISTRADO"),
      "| hilos =", hpo["evidencia"].get("hilos"), "| device =", hpo["evidencia"].get("device"))
print("summary.json evidencia: cpu =", summ["evidencia"].get("cpu", "NO REGISTRADO"))
print("summary.json claves con 'rmse' en TODAS de red_gru:",
      [k for k in summ["modelos"]["red_gru"]["TODAS"] if "rmse" in k])
print("fecha:", dt.date.today())
