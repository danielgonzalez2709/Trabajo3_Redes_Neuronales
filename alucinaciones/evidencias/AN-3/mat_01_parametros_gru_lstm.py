"""Puntos 1, 2 y 4: parámetros, ecuaciones GRU/LSTM (doc. PyTorch 2.15) y softplus_inversa. Uso: .venv/bin/python <este archivo>"""
import itertools, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import mpmath as mp, numpy as np, torch
from src.m1_demanda import redes as R, perdidas as P

print("torch", torch.__version__)
# ---------- 1. Conteo propio (sin usar código del repo): Linear = d*u + u; celda = G*(d*u + u*u) + G*2u
def mio(tipo, L, capas, u, emb, dec, rutas):
    lin = lambda a, b: a * b + b
    total = 0
    for l in range(capas):
        d = (L * 4 if tipo == "mlp" else 4) if l == 0 else u
        total += lin(d, u) if tipo == "mlp" else {"gru": 3, "lstm": 4}[tipo] * (u * d + u * u + u + u)
    return total + lin(u + emb + 1 + 13 + 1, dec) + lin(dec, 5) + rutas * emb + rutas
n = malos = 0
for t, L, c, u, e, d, r in itertools.product(R.TIPOS, (1, 14, 28), (1, 2, 3), (1, 8, 33, 64), (1, 3, 8), (1, 8, 32), (1, 4, 6)):
    m = dict(tipo=t, ventana=L, capas=c, unidades=u, dim_embedding=e, unidades_decodificador=d)
    red = R.RedDemanda(m, 0.1, [10.0] * r, 0.0, 1.0)
    nn_ = sum(p.numel() for p in red.parameters() if p.requires_grad)
    n += 1; malos += not (nn_ == R.n_parametros(red) == R.parametros_teoricos(m, r) == mio(t, L, c, u, e, d, r))
print(f"1. rejilla: {n} configuraciones, {malos} discrepancias")
print("   MLP 2x64:", mio("mlp", 28, 2, 64, 3, 32, 6), " GRU 1x32:", mio("gru", 28, 1, 32, 3, 32, 6), " LSTM 1x32:", mio("lstm", 28, 1, 32, 3, 32, 6))
print("   desglose MLP", [112*64+64, 64*64+64, 82*32+32, 33*5, 18, 6], "desglose GRU", [3*(32*4+32*32+64), 50*32+32, 165, 18, 6])
print("   GRU con UN solo sesgo (error típico):", mio("gru", 28, 1, 32, 3, 32, 6) - 3 * 32)

# ---------- 2. Recurrencias a mano, 1..3 capas, pesos leídos por nombre oficial (filas: r|z|n en GRU; i|f|g|o en LSTM)
sig = lambda x: 1 / (1 + np.exp(-x))
def a_mano(net, x, variante=None):
    for l in range(net.num_layers):
        W, H, b, g = (getattr(net, f"{k}_l{l}").detach().numpy() for k in ("weight_ih", "weight_hh", "bias_ih", "bias_hh"))
        u = net.hidden_size; s = lambda M, i: M[i * u:(i + 1) * u]
        h = np.zeros((x.shape[0], u)); c = np.zeros_like(h); sal = []
        A = lambda i, xt, h: xt @ s(W, i).T + s(b, i) + h @ s(H, i).T + s(g, i)
        for t in range(x.shape[1]):
            xt = x[:, t]
            if isinstance(net, torch.nn.GRU):
                r, z = sig(A(0, xt, h)), sig(A(1, xt, h))
                if variante == "cho":  # r antes de W_hn y sesgo fuera
                    nt = np.tanh(xt @ s(W, 2).T + s(b, 2) + (r * h) @ s(H, 2).T + s(g, 2))
                else:
                    nt = np.tanh(xt @ s(W, 2).T + s(b, 2) + r * (h @ s(H, 2).T + s(g, 2)))
                h = z * nt + (1 - z) * h if variante == "z_al_reves" else (1 - z) * nt + z * h
            else:
                i, f, gg, o = sig(A(0, xt, h)), sig(A(1, xt, h)), np.tanh(A(2, xt, h)), sig(A(3, xt, h))
                if variante == "i_f_cambiadas": i, f = f, i
                c = f * c + i * gg; h = o * np.tanh(c)
            sal.append(h)
        x = np.stack(sal, 1)
    return x
torch.manual_seed(1)
for tipo, capas in itertools.product(("gru", "lstm"), (1, 2, 3)):
    cod = R.CodificadorRecurrente(tipo, capas, 7, 0.3).double().eval()
    x = torch.randn(5, 28, 4, dtype=torch.float64)
    ref = cod(x).detach().numpy()
    f = lambda v=None: np.abs(a_mano(cod.recurrente, x.numpy(), v)[:, -1] - ref).max()
    otras = {v: f"{f(v):.2e}" for v in (("cho", "z_al_reves") if tipo == "gru" else ("i_f_cambiadas",))}
    _, hn = cod.recurrente(x); hn = hn[0] if tipo == "lstm" else hn
    print(f"2. {tipo} capas={capas}: max|a mano - torch| = {f():.1e}; c = h_n[-1]: {bool(torch.equal(hn[-1], cod(x)))}; variantes erróneas: {otras}")
for tipo in ("gru", "lstm"):  # dropout: entre capas sí, en la salida de la última no
    for capas in (1, 2):
        cod = R.CodificadorRecurrente(tipo, capas, 64, 0.5).train(); x = torch.randn(1, 28, 4)
        a, b = cod(x), cod(x)
        print(f"   {tipo} capas={capas} en train(): ¿dos pasadas iguales? {bool(torch.equal(a, b))}; ceros exactos en c: {int((a == 0).sum())}")

# ---------- 4. softplus_inversa frente a mpmath
mp.mp.dps = 60
ks = np.geomspace(1e-6, 1e6, 2001)
th = R.softplus_inversa(torch.tensor(ks, dtype=torch.float64))
ex = [mp.log(mp.expm1(mp.mpf(float(k)))) for k in ks]
abs64 = max(abs(float(mp.mpf(float(t)) - e)) for t, e in zip(th, ex))
sp = lambda t: mp.log1p(mp.exp(mp.mpf(float(t))))
def peor(ts):
    r = [abs(float(sp(t) / mp.mpf(float(k)) - 1)) for t, k in zip(ts, ks)]
    j = int(np.argmax(r)); return f"{r[j]:.2e} en k={ks[j]:.3g}"
print("4. error abs máx de theta (float64):", f"{abs64:.1e}", "| k recuperada exacta(theta64):", peor(th), "| theta -> float32:", peor(th.float()))
k32 = P.tasa_positiva(th.float()).double().numpy()
rel = np.abs(k32 / ks - 1); rel_sin_eps = np.abs((torch.nn.functional.softplus(th.float()).double().numpy()) / ks - 1)
for lo, hi in ((1e-6, 1e-5), (1e-5, 1e-3), (1e-3, 1), (1, 1e3), (1e3, 1e6)):
    q = (ks >= lo) & (ks <= hi)
    print(f"   k en [{lo:g},{hi:g}]: tasa_positiva float32 err rel {rel[q].max():.2e}; softplus float32 sin EPS {rel_sin_eps[q].max():.2e}")
k = torch.tensor([1e-6, 1e-3, 30., 800., 1e6], dtype=torch.float64)
print("   forma ingenua log(exp(k)-1):", torch.log(torch.exp(k) - 1).tolist(), "\n   forma estable:            ", R.softplus_inversa(k).tolist())
print("   en float32 la estable (entrada float32):", max(abs(float(sp(t) / mp.mpf(float(kk)) - 1)) for t, kk in zip(R.softplus_inversa(torch.tensor(ks, dtype=torch.float32)), torch.tensor(ks, dtype=torch.float32))))
