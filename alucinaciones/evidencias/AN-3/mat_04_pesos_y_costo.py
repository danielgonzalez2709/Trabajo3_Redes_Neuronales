"""Complemento 5-7: norma del gradiente NLL vs pinball, recorte, peso por ruta y costo en NLL de mover k. Sin prueba (<= fin_busqueda)."""
import sys, copy
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ))
import numpy as np, pandas as pd, torch
from scipy import stats
from src.comun.config import load_config
from src.m1_demanda import redes as R, ventanas as V, evaluacion as ev
torch.set_num_threads(2)
cfg = load_config(str(RAIZ / "configs/m1/base.yaml")); part = ev.construir_particion(cfg)
s = V.leer_serie(pd.read_parquet(RAIZ / "data/processed/m1/demanda_diaria.parquet")); cal = pd.read_parquet(RAIZ / "data/processed/m1/calendario.parquet")
for fam in R.FAMILIAS:
    c = copy.deepcopy(cfg); c["perdida"]["familia"] = fam
    en = R._preparar_entrenador(c, s, cal, part.fin_busqueda, 2026); red, ex = en.red, en.ejemplos
    normas = []
    orig = en._paso
    def paso(p):
        en.optimizador.zero_grad(); p.backward(); n = float(torch.nn.utils.clip_grad_norm_(red.parameters(), 1.0)); normas.append(n); en.optimizador.step()
    en._paso = paso
    def grad(w_nll, w_pin):
        red.zero_grad(); sal = red(*(ex[k] for k in R.CLAVES_ENTRADA))
        a = R.perdida_total(sal, ex["y"], ex["escala"], fam, cfg["cuantiles"], 0.); b = R.perdida_total(sal, ex["y"], ex["escala"], fam, cfg["cuantiles"], 1.) - a
        (w_nll * a + w_pin * b).backward(); return float(torch.sqrt(sum((p.grad ** 2).sum() for p in red.codificador.parameters() if p.grad is not None)))
    for ep in (0, 5, 24):
        while len(normas) < ep * 44: en.epoca()
        red.eval(); print(f"{fam:18s} época {ep:2d}: |grad codificador| NLL={grad(1, 0):.3g} pinball={grad(0, 1):.3g}")
    print(f"   pasos {len(normas)}; con norma > 1 (recortados): {np.mean(np.array(normas) > 1):.1%}; norma mediana {np.median(normas):.3g}")
    if fam == "binomial_negativa":
        red.eval()
        with torch.no_grad(): sal = red(*(ex[k] for k in R.CLAVES_ENTRADA))
        ru = ex["ruta"].numpy(); mu = sal["mu"].double().numpy(); y = ex["y"].double().numpy(); k = sal["k"].double().numpy()
        for j in range(6):
            o = ~np.isnan(y) & (ru == j)[:, None]; kk = k[ru == j][0]; nl = lambda q: -stats.nbinom.logpmf(y[o], q, q / (q + mu[o])).mean()
            pw = np.abs((mu[o] - y[o]) * kk / (kk + mu[o])).mean()
            print(f"   ruta {j}: k={kk:.1f} |dNLL/dlog mu| medio={pw:.2f}; NLL(k)={nl(kk):.4f} NLL(k/2)={nl(kk/2):.4f} NLL(20)={nl(20):.4f} NLL(0,693)={nl(.693):.4f}")
