"""Puntos 5, 6 y 7: escalado y cuantiles, pérdida por época y total, L2 sobre theta_ruta (datos reales <= fin_busqueda)."""
import sys, copy
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ))
import numpy as np, pandas as pd, torch
from scipy import stats, optimize, special
from src.comun.config import load_config, apply_overrides
from src.m1_demanda import redes as R, perdidas as P, ventanas as V, evaluacion as ev
torch.set_num_threads(4)
QS = [.5, .75, .9, .95]
cfg = load_config(str(RAIZ / "configs/m1/base.yaml"))
serie = pd.read_parquet(RAIZ / "data/processed/m1/demanda_diaria.parquet"); cal = pd.read_parquet(RAIZ / "data/processed/m1/calendario.parquet")
part = ev.construir_particion(cfg)

# ---------------------------------------------------------------- 5a no cruce
g = torch.Generator().manual_seed(0); nc = [0] * 4; total = 0
for mag in (1e-3, 1, 10, 1e2, 1e4, 1e6, 1e8):
    base = torch.randn(200_000, generator=g) * mag; inc = torch.randn(200_000, 3, generator=g) * mag
    e = torch.exp(torch.rand(200_000, generator=g) * 12)
    q = e[:, None] * P.cuantiles_monotonos(base, inc); total += q.shape[0]
    for j, v in enumerate((q, q / e[:, None], np.maximum(0., q.double().numpy()), torch.as_tensor(np.maximum(0., q.double().numpy())) / e[:, None].double())):
        d = np.diff(np.asarray(v), axis=-1); nc[j] += int((d < 0).sum())
print(f"5a. cruces en {total} filas: e*q {nc[0]}; /e {nc[1]}; max(0)+float64 {nc[2]}; luego /e float64 {nc[3]}")
# ---------------------------------------------------------------- 5b ida y vuelta q*e/e en float32
y = torch.tensor([2075.]); 
base = torch.randn(10**6, generator=g); e = torch.exp(torch.rand(10**6, generator=g) * 9)
print("   |q*e/e - q|/|q| máx (float32):", float((((base * e) / e - base).abs() / base.abs()).max()))
# ---------------------------------------------------------------- 5c población del cuantil
rng = np.random.default_rng(7)
def minimiza(y, e, q):  # constante c que minimiza media rho_q(y/e - c) (modelo c*e)
    r = np.sort(y / e); return r[int(np.ceil(q * len(r))) - 1]
y0 = rng.gamma(4, 500, 200_001)
for q in QS:
    s = np.sort(y0); cand = np.quantile(y0, q); f = lambda c, e: np.mean(np.maximum(q * (y0 - c) / e, (q - 1) * (y0 - c) / e))
    cs = np.linspace(cand * .9, cand * 1.1, 401); print(f"5c. q={q}: cuantil {cand:.1f}; argmin pinball en pasajeros {cs[np.argmin([f(c, 1) for c in cs])]:.1f}; en unidades de e=700 {cs[np.argmin([f(c, 700.) for c in cs])]:.1f}")
# mezcla de 2 rutas con escalas 300/3000 y CV distintos; un modelo c*e, sin saber la ruta
e = np.r_[np.full(100_000, 300.), np.full(100_000, 3000.)]
y = np.r_[300 * rng.gamma(1 / .1**2, .1**2, 100_000), 3000 * rng.gamma(1 / .5**2, .5**2, 100_000)]
for q in QS:
    c = minimiza(y, e, q); cob = [(y[:100_000] <= c * 300).mean(), (y[100_000:] <= c * 3000).mean()]
    # alternativa: q̂ = c*e optimizada en PASAJEROS (pesos e): cuantil ponderado por e
    r = y / e; o = np.argsort(r); w = np.cumsum(e[o]) / e.sum(); cp = r[o][np.searchsorted(w, q)]
    print(f"   mezcla q={q}: c(escala)={c:.3f} cobertura conjunta={(y <= c * e).mean():.3f} por ruta CV .1/.5 = {cob[0]:.3f}/{cob[1]:.3f} | pérdida en pasajeros: c={cp:.3f} conjunta={(y <= cp * e).mean():.3f}")
for sel, cv in ((slice(0, 100_000), .1), (slice(100_000, None), .5)):
    pp = np.mean([np.mean(np.maximum(q * (u := (y[sel] / e[sel] - np.quantile(y[sel] / e[sel], q))), (q - 1) * u)) for q in QS])
    print(f"   pinball óptima en unidades de e, ruta CV={cv}: {pp:.4f}")

# ---------------------------------------------------------------- 6 pérdida total contra scipy
def total_scipy(sal, y, e, fam, w):
    mu, k, q, y, e = (a.detach().double().numpy() for a in (sal["mu"], sal["k"], sal["cuantiles"], y, e))
    ob = ~np.isnan(y); K = np.broadcast_to(k[:, None], mu.shape)[ob]; E = np.broadcast_to(e[:, None], mu.shape)[ob]; m, Y, Q = mu[ob], y[ob], q[ob]
    nll = -stats.poisson.logpmf(Y, m).mean() if fam == "poisson" else -stats.nbinom.logpmf(Y, K, K / (K + m)).mean()
    d = (Y[:, None] - Q) / E[:, None]; pin = np.maximum(np.array(QS) * d, (np.array(QS) - 1) * d).mean()
    return nll + w * pin, nll, pin, ob.sum()
tabla = V.tabla_calendario(cal); s = V.leer_serie(serie)
ex_np = V.construir_ejemplos(s, tabla, 28, part.inicio_entrenamiento, part.fin_busqueda); ex = R.a_tensores(ex_np, "cpu")
print(f"\n6. ejemplos={len(ex['ruta'])} (por ruta {np.bincount(ex_np['ruta']).tolist()}), objetivos observados={int((~torch.isnan(ex['y'])).sum())} "
      f"(a mano 6*sum min(30, 487-28-i) = {6 * sum(min(30, 459 - i) for i in range(459))})")
k0 = V.dispersion_por_ruta(s, part.inicio_entrenamiento, part.fin_busqueda, 1000)
torch.manual_seed(3); red = R.RedDemanda(cfg["modelo"], .1, list(k0.values()), *R._estandarizacion(ex_np["escala"])).eval()
ex2 = {c: t.clone() for c, t in ex.items()}; ex2["y"][torch.rand(ex2["y"].shape) < .2] = torch.nan
for fam in R.FAMILIAS:
    for w in (0., 1., 2.5):
        sal = red(*(ex2[c] for c in R.CLAVES_ENTRADA)); t = R.perdida_total(sal, ex2["y"], ex2["escala"], fam, QS, w).item(); r = total_scipy(sal, ex2["y"], ex2["escala"], fam, w)
        print(f"   {fam:18s} w={w}: repo={t:.6f} scipy={r[0]:.6f} dif rel={abs(t/r[0]-1):.1e} (NLL {r[1]:.4f}, pinball {r[2]:.4f})")
# media por época: lr despreciable y dropout 0 => debe ser la media global; y con medias simples por lote no
c0 = copy.deepcopy(cfg); c0["regularizacion"].update(dropout=0., weight_decay=0.); c0["entrenamiento"]["lr"] = 1e-30
red0 = R.RedDemanda(cfg["modelo"], 0., list(k0.values()), *R._estandarizacion(ex_np["escala"]))
ent = R.Entrenador(red0, ex2, c0, 1); ep = ent.epoca(); glob = R.perdida_de(red0, ex2, c0).item(); orc = total_scipy(red0(*(ex2[c] for c in R.CLAVES_ENTRADA)), ex2["y"], ex2["escala"], "binomial_negativa", 1.)[0]
ord_ = torch.randperm(len(ex2["ruta"]), generator=torch.Generator().manual_seed(1)); simple = np.mean([R._perdida_lote(red0, {c: t[i] for c, t in ex2.items()}, c0).item() for i in ord_.split(64)])
print(f"   época(lr=1e-30, dropout 0)={ep:.7f}; todos juntos={glob:.7f}; scipy float64={orc:.7f}; media simple de lotes={simple:.7f}")

# ---------------------------------------------------------------- 7 L2 sobre theta
print("\n7. base: entreno con la config por defecto (fin_busqueda) y miro k; luego perfil de k con mu fija")
sig = lambda t: special.expit(t); sp = lambda t: np.logaddexp(0, t); spi = lambda k: k + np.log(-np.expm1(-k))
def entrena(epocas, wd, k_ini=None, tipo=None):
    c = copy.deepcopy(cfg); c["regularizacion"]["weight_decay"] = wd
    if tipo: c["modelo"].update(tipo=tipo, capas=1, unidades=32)
    R.fijar_semillas(2026); kk = list(k0.values()) if k_ini is None else [k_ini] * 6
    r = R.RedDemanda(c["modelo"], .1, kk, *R._estandarizacion(ex_np["escala"])); en = R.Entrenador(r, ex, c, 2026)
    for _ in range(epocas): en.epoca()
    return r.eval()
def k_de(r): return R.P_tasa(r) if hasattr(R, "P_tasa") else P.tasa_positiva(r.theta_ruta).detach().numpy()
curva = R.curva_de_aprendizaje(cfg, serie, cal, part, 2026); print("   curva por defecto MLP: mejor_epoca", curva["mejor_epoca"], "parada", curva["epoca_parada"], "val", round(min(curva["perdida_val"]), 4))
NEP = curva["mejor_epoca"]
print("   k0        :", np.round(list(k0.values()), 2))
modelos = {}
for wd in (0., 1e-5, 1e-4, 1e-3, 1e-2):
    modelos[wd] = entrena(NEP, wd); print(f"   entrenado {NEP} ép. wd={wd:g}: k =", np.round(k_de(modelos[wd]), 2))
r69 = entrena(200, 1e-4, np.log(2.)); print("   k_inicial=0,693, 200 épocas (motivo de B1: 'solo llega a 6,7'): k =", np.round(k_de(r69), 2))
def perfil(r, datos, nom):
    with torch.no_grad(): sal = r(*(datos[c] for c in R.CLAVES_ENTRADA))
    mu = sal["mu"].double().numpy(); yy = datos["y"].double().numpy(); ru = datos["ruta"].numpy(); ntot = (~np.isnan(yy)).sum(); rutas = list(k0)
    print(f"   perfil {nom}: k_MV(mu fija) y punto estacionario de  n_r/n*NLL_r(k) + wd/2*theta^2")
    for j, rt in enumerate(rutas):
        ob = ~np.isnan(yy) & (ru == j)[:, None]; Y, M = yy[ob], mu[ob]; peso = len(Y) / ntot
        uy, inv = np.unique(Y, return_inverse=True)
        def dn(k):  # d NLL media /dk
            return -(special.digamma(Y + k) - special.digamma(k) + np.log(k / (k + M)) + (M - Y) / (k + M)).mean()
        f = lambda th, wd: peso * dn(sp(th)) * sig(th) + wd * th
        sol = {}
        for wd in (0., 1e-5, 1e-4, 1e-3, 1e-2):
            # raíz más alta (la que se alcanza bajando desde k0); barrido
            grid = np.geomspace(1e-2, 2000, 400); th = spi(grid); val = np.array([f(x, wd) for x in th])
            idx = [i for i in range(len(th) - 1) if val[i] < 0 <= val[i + 1]]
            sol[wd] = [float(sp(optimize.brentq(lambda x: f(x, wd), th[i], th[i + 1]))) for i in idx]
        kk = k0[rt]; tk = spi(kk)
        print(f"     {rt}: peso={peso:.3f} " + "; ".join(f"wd={w:g}: k={','.join(f'{v:.2f}' for v in vs) or 'ninguno'}" for w, vs in sol.items())
              + f" | en k0={kk:.1f}: grad NLL={peso * dn(kk) * sig(tk):+.2e}, grad L2(1e-4)={1e-4 * tk:+.2e}")
perfil(modelos[0.], ex, "con mu de la red wd=0, TRAIN")
val = R.a_tensores(R.ejemplos_de_validacion(cfg, serie, cal, part), "cpu"); perfil(modelos[0.], val, "con mu de la red wd=0, VALIDACIÓN")
print("   caso ideal (BN con k verdadera, mu=2000, peso 1/6): k de equilibrio por cuadratura (esperanza exacta con muestra 2e5) y aprox. dk = -6*wd*k*2k^2 (Fisher 1/(2k^2), mu>>k)")
for kt in (5., 10., 20., 35., 60., 80.):
    Y = rng.poisson(rng.gamma(kt, 2000 / kt, 200_000)).astype(float)
    dn = lambda k: -(special.digamma(Y + k) - special.digamma(k) + np.log(k / (k + 2000)) + (2000 - Y) / (k + 2000)).mean()
    out = []
    for wd in (1e-5, 1e-4, 1e-3, 1e-2):
        kk = optimize.brentq(lambda k: dn(k) / 6 * sig(spi(k)) + wd * spi(k), .3, 3 * kt); out.append(f"wd={wd:g}: k={kk:.2f} ({kk/kt-1:+.1%}; aprox {-12*wd*kt**2:+.1%})")
    print(f"     k={kt:g}: " + "; ".join(out))
print("   softplus(0) =", np.log(2), "= límite de k si domina la L2")
print("   pinball en unidades de e por ruta (train, red wd=0):")
with torch.no_grad(): sal = modelos[0.](*(ex[c] for c in R.CLAVES_ENTRADA))
for j, rt in enumerate(k0):
    s_ = ex["ruta"] == j; r = total_scipy({a: b[s_] for a, b in sal.items()}, ex["y"][s_], ex["escala"][s_], "binomial_negativa", 1.)
    ycov = [(ex["y"][s_] <= sal["cuantiles"][s_][..., i])[~torch.isnan(ex["y"][s_])].double().mean().item() for i in range(4)]
    print(f"     {rt}: pinball/e={r[2]:.4f} NLL={r[1]:.3f} n={r[3]} cobertura train {np.round(ycov, 3).tolist()} media y/e={float((ex['y'][s_]/ex['escala'][s_][:,None]).nanmean()):.3f}")
