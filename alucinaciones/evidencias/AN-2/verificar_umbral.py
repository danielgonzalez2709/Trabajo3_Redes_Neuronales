"""Reproduccion minima: dNLL_BN/dk en k = UMBRAL_STIRLING exacto. Sale 1 si el defecto existe, 0 si esta corregido."""
import os, sys
sys.path.insert(0, os.path.abspath(__file__).split("/alucinaciones")[0])
import mpmath as mp, torch
from src.m1_demanda import perdidas as pe
mp.mp.dps = 50
malo = False
for y, mu in ((60, 50), (2500, 2500), (8000, 5000)):
    k = torch.tensor([pe.UMBRAL_STIRLING], dtype=torch.float64, requires_grad=True)
    pe.nll_binomial_negativa(torch.tensor([float(mu)], dtype=torch.float64), k, torch.tensor([float(y)])).backward()
    K = mp.mpf(pe.UMBRAL_STIRLING)
    exacto = -(mp.digamma(y + K) - mp.digamma(K) + mp.log(K / (K + mu)) + 1 - (y + K) / (K + mu))
    malo |= abs(k.grad.item() - exacto) > 1e-5 * abs(exacto)
    print(f"y={y} mu={mu} k={pe.UMBRAL_STIRLING:g}: autograd={k.grad.item():.6e} exacto={float(exacto):.6e}")
print("torch", torch.__version__, "->", "DEFECTO" if malo else "correcto"); raise SystemExit(int(malo))
