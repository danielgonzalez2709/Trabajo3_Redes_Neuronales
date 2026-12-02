"""AN-9 verificador-matematico: puntos 1-3 (GRU, pinball, Poisson/BN, k0) con cálculo propio.
Ejecutar desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-9/vm_01_fundamentos.py"""
import json, math
import numpy as np, torch
from scipy import stats, integrate, special
torch.manual_seed(0); np.random.seed(0)
torch.set_default_dtype(torch.float64)

print("=== 1. GRU: ecuación (8) a mano vs nn.GRU (2 capas, d=4, u=32, L=56) ===")
d, u, L, B = 4, 32, 56, 3
gru = torch.nn.GRU(d, u, num_layers=2, batch_first=True)
x = torch.randn(B, L, d)
out, _ = gru(x)
def capa(xs, l):
    Wi = getattr(gru, f"weight_ih_l{l}"); Wh = getattr(gru, f"weight_hh_l{l}")
    bi = getattr(gru, f"bias_ih_l{l}"); bh = getattr(gru, f"bias_hh_l{l}")
    Wir, Wiz, Win = Wi.chunk(3); Whr, Whz, Whn = Wh.chunk(3)
    bir, biz, bin_ = bi.chunk(3); bhr, bhz, bhn = bh.chunk(3)
    h = torch.zeros(xs.shape[0], u); hs = []
    for t in range(xs.shape[1]):
        xt = xs[:, t]
        r = torch.sigmoid(xt@Wir.T + bir + h@Whr.T + bhr)
        z = torch.sigmoid(xt@Wiz.T + biz + h@Whz.T + bhz)
        n = torch.tanh(xt@Win.T + bin_ + r*(h@Whn.T + bhn))       # reinicio DESPUÉS de W_hn (ec. 8)
        h = (1-z)*n + z*h
        hs.append(h)
    return torch.stack(hs, 1)
mano = capa(capa(x, 0), 1)
print("max|mano - nn.GRU| =", float((mano-out).abs().max()))
# variante Cho 2014: r antes de W_hn, sin sesgo hn dentro
def capa_cho(xs, l):
    Wi = getattr(gru, f"weight_ih_l{l}"); Wh = getattr(gru, f"weight_hh_l{l}")
    bi = getattr(gru, f"bias_ih_l{l}"); bh = getattr(gru, f"bias_hh_l{l}")
    Wir, Wiz, Win = Wi.chunk(3); Whr, Whz, Whn = Wh.chunk(3)
    bir, biz, bin_ = bi.chunk(3); bhr, bhz, bhn = bh.chunk(3)
    h = torch.zeros(xs.shape[0], u); hs = []
    for t in range(xs.shape[1]):
        xt = xs[:, t]
        r = torch.sigmoid(xt@Wir.T + bir + h@Whr.T + bhr)
        z = torch.sigmoid(xt@Wiz.T + biz + h@Whz.T + bhz)
        n = torch.tanh(xt@Win.T + bin_ + (r*h)@Whn.T + bhn)
        h = (1-z)*n + z*h; hs.append(h)
    return torch.stack(hs, 1)
print("max|variante Cho - nn.GRU| (debe ser > 0) =", float((capa_cho(capa_cho(x,0),1)-out).abs().max()))
# Cho 2014 ec. (5)-(8): h_t = z h_{t-1} + (1-z) h~ ; mismo papel de z que en torch
print("--- código del repo (CodificadorRecurrente) contra nn.GRU con los mismos pesos ---")
from src.m1_demanda import redes
cod = redes.CodificadorRecurrente("gru", 2, 32, 0.0).double()
cod.recurrente.load_state_dict(gru.state_dict())
print("max|repo c - h_L mano| =", float((cod(x) - mano[:, -1]).abs().max()))
def p_gru(d, u): return 3*(u*d + u*u + 2*u)
print("3(ud+u²+2u): d=4 ->", p_gru(4,32), "; d=32 ->", p_gru(32,32), "; suma", p_gru(4,32)+p_gru(32,32),
      "; numel nn.GRU =", sum(p.numel() for p in gru.parameters()))
dec_in = 32+4+1+13+1
dec = (dec_in+1)*16 + (16+1)*5
gru_tot = p_gru(4,32)+p_gru(32,32) + dec + 6*4 + 6
mlp_enc = (56*4+1)*32 + (32+1)*32
mlp_tot = mlp_enc + dec + 6*4 + 6
print(f"decodificador entradas={dec_in}, oculta={(dec_in+1)*16}, salida={(16+1)*5}")
print("total GRU a mano =", gru_tot, " total MLP a mano =", mlp_tot, " MLP primera capa =", (56*4+1)*32, " segunda =", (32+1)*32)
for n in ("red_gru", "red_mlp"):
    a = json.load(open(f"results/data/m1/arquitectura/{n}.json"))
    print(n, "n_parametros json =", a["n_parametros"], "; capas:", [(c["nombre"], c["parametros"]) for c in a["capas"]])
    print("   config_modelo:", a["config_modelo"])
# instanciar red real y contar
for n in ("red_gru","red_mlp"):
    a = json.load(open(f"results/data/m1/arquitectura/{n}.json"))
    red = redes.RedDemanda(a["config_modelo"], 0.1, [10.0]*6, 0.0, 1.0)
    print(n, "numel instanciado =", redes.n_parametros(red), "; parametros_teoricos =", redes.parametros_teoricos(a["config_modelo"], 6))

print("\n=== 2. Pinball: minimizador del pinball esperado ===")
def rho(uu, t): return (t - (uu < 0))*uu
for t in (0.5, 0.75, 0.9, 0.95):
    # identidad (τ − 1[u<0])u = max(τu,(τ−1)u)
    uu = np.linspace(-5,5,1001); assert np.allclose(rho(uu,t), np.maximum(t*uu,(t-1)*uu))
    # continuo: lognormal
    dist = stats.lognorm(s=0.6, scale=1000)
    ys = dist.rvs(size=400000, random_state=1)
    qs = np.linspace(dist.ppf(0.3), dist.ppf(0.99), 2001)
    Lq = [rho(ys-q, t).mean() for q in qs[::20]]
    qmin = qs[::20][int(np.argmin(Lq))]
    # derivada L'(q) = F(q) - τ: diferencias finitas sobre la esperanza exacta por integración
    def Lexact(q):
        f = lambda y: rho(y-q,t)*dist.pdf(y)
        return integrate.quad(f, 0, q, limit=200)[0] + integrate.quad(f, q, np.inf, limit=200)[0]
    q0 = dist.ppf(0.7); hh = 1e-2
    der = (Lexact(q0+hh)-Lexact(q0-hh))/(2*hh)
    print(f"τ={t}: argmin muestral {qmin:.1f} vs cuantil {dist.ppf(t):.1f}; L'(q0) FD {der:.6f} vs F(q0)-τ {0.7-t:.6f}")
# discreto (conteos): NB con media 50, k=3
nb = stats.nbinom(3, 3/(3+50.0))
ysup = np.arange(0, 2000)
pm = nb.pmf(ysup)
for t in (0.5, 0.9, 0.95):
    qgrid = np.arange(0, 300)
    EL = np.array([(rho(ysup-q, t)*pm).sum() for q in qgrid])
    qmins = qgrid[np.isclose(EL, EL.min(), rtol=0, atol=1e-9)]
    print(f"discreto τ={t}: argmin entero {qmins} ; cuantil inf{{q: F(q)>=τ}} = {int(nb.ppf(t))}; F en él {nb.cdf(nb.ppf(t)):.4f}")
    # derivada lateral derecha en q (real, no entero) = F(q) - τ
    q = nb.ppf(t) - 0.5; e = 1e-4
    dr = ((rho(ysup-(q+e),t)*pm).sum() - (rho(ysup-q,t)*pm).sum())/e
    print(f"   pendiente en q={q} : {dr:.6f} vs F(q)-τ {nb.cdf(q)-t:.6f}")
# empate: subgradiente de torch
for t in (0.5, 0.9):
    qh = torch.tensor([3.0], requires_grad=True); yv = torch.tensor([3.0])
    e_ = yv - qh; torch.maximum(t*e_, (t-1)*e_).sum().backward()
    print(f"grad torch en empate τ={t}: {qh.grad.item():.4f} ; (1-2τ)/2 = {(1-2*t)/2:.4f}")
# Laplace asimétrica: densidad integra 1 y P(Y<=q)=τ
for t in (0.25, 0.9):
    sig, qq = 2.0, 1.0
    f = lambda y: t*(1-t)/sig*np.exp(-rho(np.array((y-qq)/sig), t))
    tot = integrate.quad(f, -np.inf, qq)[0] + integrate.quad(f, qq, np.inf)[0]
    print(f"ALD τ={t}: ∫f = {tot:.6f}, P(Y<=q) = {integrate.quad(f,-np.inf,qq)[0]:.6f}")

print("\n=== 3. Poisson y binomial negativa ===")
from src.m1_demanda import perdidas
for y in (0, 7, 250, 3000):
    mu = 0.8*y + 3
    mine = mu - y*math.log(mu) + math.lgamma(y+1)
    print(f"Poisson y={y}: ec.(4) {mine:.10f}  -logpmf scipy {-stats.poisson.logpmf(y, mu):.10f}  repo {perdidas.nll_poisson(torch.tensor([mu]), torch.tensor([float(y)]), completa=True).item():.10f}")
def ec6(mu, k, y):
    G = math.lgamma(k+y) - math.lgamma(k) - y*math.log(k)
    return math.lgamma(y+1) - G - y*math.log(mu) + (k+y)*math.log1p(mu/k)
for (mu, k, y) in [(50, 3, 60), (2290, 22.0, 1800), (5, 0.5, 0), (1000, 1e3, 1200)]:
    p = k/(k+mu)
    sc = -stats.nbinom.logpmf(y, k, p)
    rep = perdidas.nll_binomial_negativa(torch.tensor([float(mu)]), torch.tensor([float(k)]), torch.tensor([float(y)])).item()
    print(f"BN μ={mu},k={k},y={y}: ec.(6) {ec6(mu,k,y):.10f}  scipy {sc:.10f}  repo {rep:.10f}")
    # mezcla Gamma-Poisson integrando numéricamente (forma k, tasa k/μ)
    g = stats.gamma(a=k, scale=mu/k)
    mix = integrate.quad(lambda lam: stats.poisson.pmf(y, lam)*g.pdf(lam), 0, g.ppf(1-1e-13)+5*y+50, limit=1000, points=[mu, y])[0]
    print(f"   ∫ Poisson·Gamma dλ = {mix:.6e} ; pmf BN = {math.exp(-sc):.6e}")
    m_, v_ = stats.nbinom.stats(k, p)
    print(f"   E={float(m_):.4f} (μ={mu}) Var={float(v_):.4f}  μ+μ²/k={mu+mu*mu/k:.4f}")
# límite k→∞
for k in (1e2, 1e4, 1e6):
    print(f"k={k:g}: ec.(6) {ec6(50,k,60):.6f} vs Poisson completa {50-60*math.log(50)+math.lgamma(61):.6f}")
# derivada en μ: FD vs (k+y)/(k+μ) - y/μ
mu, k, y, hh = 40.0, 3.0, 60, 1e-5
fd = (ec6(mu+hh,k,y)-ec6(mu-hh,k,y))/(2*hh)
print(f"∂/∂μ FD {fd:.8f} vs (k+y)/(k+μ)-y/μ {(k+y)/(k+mu)-y/mu:.8f}")
ys = np.array([3, 60, 12, 80, 41.])
from scipy.optimize import minimize_scalar
r = minimize_scalar(lambda m: sum(ec6(m,k,yy) for yy in ys), bounds=(1,200), method="bounded")
print(f"argmin_μ Σ ec.(6) con k fijo = {r.x:.5f} ; media = {ys.mean():.5f}")
# DeepAR (Salinas et al. 2020, ec. de la BN): Var = μ + μ²α ; k = 1/α
alpha = 0.25; kk = 1/alpha; mu = 30.0
# pmf DeepAR: Γ(z+1/α)/(Γ(z+1)Γ(1/α)) (1/(1+αμ))^{1/α} (αμ/(1+αμ))^z
z = 17
deepar = math.exp(math.lgamma(z+1/alpha)-math.lgamma(z+1)-math.lgamma(1/alpha)) * (1/(1+alpha*mu))**(1/alpha) * (alpha*mu/(1+alpha*mu))**z
print(f"DeepAR pmf α=0.25 μ=30 z=17: {deepar:.8e} ; ec.(6) con k=1/α: {math.exp(-ec6(mu,kk,z)):.8e}")

print("\n=== 3b. k0 y razón de dispersion.json recomputados desde data/processed/m1 ===")
import pandas as pd
dd = pd.read_parquet("data/processed/m1/demanda_diaria.parquet")
print("columnas:", list(dd.columns)[:20])
