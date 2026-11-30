"""Punto 3 (B1): k0 = m^2/(Var(y_t - y_{t-7})/2 - m). Teoría, simulación y datos reales."""
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ))
import numpy as np, pandas as pd
from src.m1_demanda.ventanas import dispersion_inicial
rng = np.random.default_rng(20261129); N = 487; B = 4000

def bn(mu, k, forma): return rng.poisson(rng.gamma(k, np.broadcast_to(mu, forma) / k))
def k0v(Y, kmax=1000.):  # implementación propia vectorizada
    d = Y[:, 7:] - Y[:, :-7]; m = Y.mean(1); den = d.var(axis=1, ddof=1) / 2 - m
    return np.where(den <= 0, kmax, np.minimum(kmax, m**2 / np.where(den <= 0, 1, den)))
Y = bn(300., 8., (50, N)).astype(float)
print("propia vs repo, máx dif rel:", np.abs(k0v(Y) / [dispersion_inicial(y, 1000.) for y in Y] - 1).max())

def poblacional(mu, k):
    """valor 'plug-in' con momentos esperados: V=E[var muestral de d] = (1/n)sum(s2_t+s2_{t-7}) + var muestral de E[d] (aprox. ignora cov)."""
    s2 = mu + mu**2 / k; dm = mu[7:] - mu[:-7]
    V = (s2[7:] + s2[:-7]).mean() + dm.var(ddof=1); m = mu.mean()
    return m**2 / (V / 2 - m), V
t = np.arange(N)
def fila(nom, mu, k):
    K = k0v(bn(mu, k, (B, N)).astype(float)); p, V = poblacional(np.broadcast_to(mu, N).astype(float), k)
    print(f"{nom:46s} k={k:<5g} mediana={np.median(K):7.2f} media={K.mean():7.2f} sesgo={K.mean()/k-1:+7.1%} CV={K.std()/K.mean():5.1%} "
          f"p5-p95=[{np.quantile(K,.05):.2f},{np.quantile(K,.95):.2f}] plug-in={p:.2f} tope={np.mean(K>=1000):.1%}  Var(d)={V:.0f}")
print("\n-- (a) supuestos exactos"); 
for m in (20., 100., 400., 2000.):
    for k in (2., 10., 30., 100.): fila(f"constante mu={m:g}", np.full(N, m), k)
print("\n-- (b) estacionalidad semanal; media IDÉNTICA en t y t-7 (cumple el supuesto escrito en el docstring)")
for cv in (.1, .3, .5, .8):
    pat = np.array([-1, -1, -1, 0, 1, 1, 1.]); pat = pat / pat.std() * cv
    for k in (10., 30.): fila(f"semanal CV={cv} -> k/(1+CV^2)={k/(1+cv**2):.2f}", 400 * (1 + pat[t % 7]), k)
print("\n-- (c) tendencia lineal (media total 400; +-g alrededor)")
for g in (.1, .3, .5, .9):
    for k in (10., 30.):
        mu = 400 * (1 + g * (2 * t / (N - 1) - 1)); fila(f"tendencia +-{g:.0%}: k/(1+CV^2)={k/(1+(mu.std()/mu.mean())**2):.2f}", mu, k)
print("\n-- (d) cambio de nivel en el día 300 (x1,5 / x2 / x3)")
for f in (1.5, 2., 3.):
    for k in (10., 30.): fila(f"nivel x{f}", np.where(t < 300, 300., 300. * f), k)
print("\n-- (e) media AR(1)/efecto que persiste 7 días (media latente lenta común a t y t-7): sube frente a la k MARGINAL")
for rho7 in (.3, .6, .9):
    phi = rho7 ** (1 / 7); k = 10.
    # factor Gamma marginal (media 1, var 1/k) autocorrelado por cópula gaussiana
    from scipy import stats
    z = np.zeros((1500, N)); z[:, 0] = rng.normal(size=1500)
    for i in range(1, N): z[:, i] = phi * z[:, i - 1] + np.sqrt(1 - phi**2) * rng.normal(size=1500)
    u = stats.gamma.ppf(stats.norm.cdf(z), k, scale=1 / k); K = k0v(rng.poisson(400 * u).astype(float))
    print(f"autocorrelación a 7 días ~{rho7}: k marginal=10, mediana k0={np.median(K):.2f} (10/(1-rho)={10/(1-rho7):.1f})")
print("\n-- (f) ¿'Var crece si la media cambia entre semanas'? contraejemplo: mismas medias, reordenadas")
k = 30.
mu = 400 * (1 + .5 * (2 * t / (N - 1) - 1))
print("  tendencia lineal: aporte de E[d] a la varianza =", (mu[7:] - mu[:-7]).var(ddof=1), "(d se CENTRA al usar var)")
perm = np.random.default_rng(0).permutation(mu)
print("  Var(d) tendencia:", poblacional(mu, k)[1], " mismas medias barajadas:", poblacional(perm, k)[1], " media constante:", poblacional(np.full(N, 400.), k)[1])
baja = mu.mean()
for nom, m_ in (("días altos y bajos dentro de semana", 400 * (1 + .5 * np.array([-1, -1, -1, 0, 1, 1, 1.])[t % 7])),):
    print("  solo estacionalidad (media NO cambia entre semanas): Var(d) =", poblacional(m_, k)[1], "k0 =", poblacional(m_, k)[0])

print("\n-- datos reales, 2021-06-01..2022-09-30 (parquet leído aquí, sin ventanas.py)")
df = pd.read_parquet(RAIZ / "data/processed/m1/demanda_diaria.parquet"); df["fecha"] = pd.to_datetime(df["fecha"])
for fin in ("2022-09-30", "2022-12-31"):
    for r, g in df[(df.fecha >= "2021-06-01") & (df.fecha <= fin)].sort_values("fecha").groupby("ruta_id"):
        y = np.where(g.sin_registro, np.nan, g.pasajeros.astype(float)); assert len(y) == (pd.Timestamp(fin) - pd.Timestamp("2021-06-01")).days + 1
        d = y[7:] - y[:-7]; V = np.nanvar(d, ddof=1); m = np.nanmean(y); k0 = m * m / (V / 2 - m)
        dw = pd.to_datetime(g.fecha).dt.day_of_week.to_numpy(); md = np.array([np.nanmean(y[dw == j]) for j in range(7)])[dw]
        ac = np.corrcoef((y - md)[7:], (y - md)[:-7])[0, 1]
        # corrección por heterogeneidad semanal: mean(mu^2)/m^2
        print(f"  fin={fin} {r}: n={len(y)} pares={d.size} m={m:8.2f} Var(d)/(2m)={V/2/m:7.2f} k0={k0:7.3f} repo={dispersion_inicial(y,1000.):7.3f} "
              f"CV semanal^2={md.var()/m**2:.3f} k0*(1+CV^2)={k0*(1+md.var()/m**2):.2f} acf7 sin día-sem={ac:.2f}  k por varianza marginal={m*m/(np.nanvar(y,ddof=1)-m):.2f}")
