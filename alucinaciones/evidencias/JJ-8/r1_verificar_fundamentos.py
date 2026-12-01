"""JJ-8 R1 (verificador-matematico): comprobaciones numericas independientes de blog/secciones/02-fundamentos-comunes.md.

Uso (desde la raiz del repo): .venv/Scripts/python alucinaciones/evidencias/JJ-8/r1_verificar_fundamentos.py
Sin internet. No toca el blog ni el codigo. Cada bloque imprime OK/FALLA y la cifra medida.
"""
from fractions import Fraction as Fr
import inspect
import math
import sys

import torch
from torch import nn
import torch.nn.functional as F

torch.manual_seed(0)
D = torch.float64
fallas = []


def ok(cond, msg):
    print(("OK    " if cond else "FALLA ") + msg)
    if not cond:
        fallas.append(msg)


print("torch", torch.__version__, "python", sys.version.split()[0])

# ------------------------------------------------------------------ 1. activaciones y derivadas
print("\n== 1. Activaciones")
z = torch.tensor([-2.0, -1e-3, 0.0, 1e-3, 3.0], dtype=D, requires_grad=True)
torch.relu(z).sum().backward()
ok(z.grad.tolist() == [0.0, 0.0, 0.0, 1.0, 1.0], f"ReLU' (torch.relu) en [-2,-1e-3,0,1e-3,3] = {z.grad.tolist()} (en 0 vale 0)")
z.grad = None
nn.ReLU()(z).sum().backward()
ok(z.grad[2].item() == 0.0, f"ReLU' (nn.ReLU) en 0 = {z.grad[2].item()}")

x = torch.linspace(-6, 6, 101, dtype=D, requires_grad=True)
for nombre, f, dmano in [
    ("sigmoide", torch.sigmoid, lambda t: torch.sigmoid(t) * (1 - torch.sigmoid(t))),
    ("tanh", torch.tanh, lambda t: 1 - torch.tanh(t) ** 2),
    ("softplus", F.softplus, torch.sigmoid),
]:
    x.grad = None
    f(x).sum().backward()
    err = (x.grad - dmano(x.detach())).abs().max().item()
    ok(err < 1e-14, f"derivada de {nombre} = formula del blog; error max {err:.2e}")
xs = x.detach()
ok((torch.sigmoid(xs) - 1 / (1 + torch.exp(-xs))).abs().max() < 1e-15, "sigmoide = 1/(1+e^-z)")
ok((torch.tanh(xs) - (torch.exp(xs) - torch.exp(-xs)) / (torch.exp(xs) + torch.exp(-xs))).abs().max() < 1e-14, "tanh = (e^z-e^-z)/(e^z+e^-z)")
ok((F.softplus(xs) - torch.log1p(torch.exp(xs))).abs().max() < 1e-14, "softplus = ln(1+e^z)")

zk = torch.randn(5, dtype=D)
J = torch.autograd.functional.jacobian(lambda t: torch.softmax(t, 0), zk)
p = torch.softmax(zk, 0)
Jmano = torch.diag(p) - torch.outer(p, p)
ok((J - Jmano).abs().max() < 1e-15, f"jacobiano de softmax = p_i(d_ij - p_j); error {(J - Jmano).abs().max():.1e}")

zz = torch.randn(4, 5, dtype=D, requires_grad=True)
y = torch.tensor([0, 3, 1, 4])
F.cross_entropy(zz, y).backward()
Y = F.one_hot(y, 5).to(D)
g_mano = (torch.softmax(zz.detach(), 1) - Y) / 4
ok((zz.grad - g_mano).abs().max() < 1e-15, "dL/dz de CrossEntropyLoss (media de B=4) = (p - y)/B")
s = torch.randn(7, dtype=D, requires_grad=True)
yb = torch.tensor([1, 0, 0, 1, 0, 1, 0], dtype=D)
F.binary_cross_entropy_with_logits(s, yb, reduction="sum").backward()
ok((s.grad - (torch.sigmoid(s.detach()) - yb)).abs().max() < 1e-15, "dL/ds de BCE con logits (suma) = sigma(s) - y")
sd = s.detach()
bce_mano = -(yb * torch.log(torch.sigmoid(sd)) + (1 - yb) * torch.log(1 - torch.sigmoid(sd))).mean()
ok(abs(bce_mano - F.binary_cross_entropy_with_logits(sd, yb)) < 1e-14, "BCE con logits = -[y ln sigma + (1-y) ln(1-sigma)]")

# ------------------------------------------------------------------ 2. retropropagacion en red densa
print("\n== 2. Retropropagacion (red densa 6-8-7-4, ReLU; salida softmax+CE y salida lineal+MSE)")
torch.manual_seed(1)
B, dims = 5, [6, 8, 7, 4]
Ws = [torch.randn(dims[l + 1], dims[l], dtype=D, requires_grad=True) for l in range(3)]
bs = [torch.randn(dims[l + 1], dtype=D, requires_grad=True) for l in range(3)]
X = torch.randn(B, 6, dtype=D)
yc = torch.tensor([0, 2, 3, 1, 2])
T = torch.randn(B, 4, dtype=D)


def adelante(salida):
    a, zs, as_ = X, [], [X]
    for l in range(3):
        zl = a @ Ws[l].T + bs[l]
        zs.append(zl)
        a = torch.relu(zl) if l < 2 else zl
        as_.append(a)
    if salida == "ce":
        return F.cross_entropy(a, yc), zs, as_
    return ((a - T) ** 2).sum(1).mean(), zs, as_


for salida in ("ce", "mse"):
    for t in Ws + bs:
        t.grad = None
    L, zs, as_ = adelante(salida)
    L.backward()
    with torch.no_grad():
        aL = as_[-1]
        if salida == "ce":
            delta = torch.softmax(aL, 1) - F.one_hot(yc, 4).to(D)
        else:
            delta = 2 * (aL - T) * 1.0
        gW, gb = [None] * 3, [None] * 3
        for l in (2, 1, 0):
            gW[l] = (delta.T @ as_[l]) / B
            gb[l] = delta.mean(0)
            if l > 0:
                delta = (delta @ Ws[l]) * (zs[l - 1] > 0).to(D)
        err = max(max((gW[l] - Ws[l].grad).abs().max().item(), (gb[l] - bs[l].grad).abs().max().item()) for l in range(3))
    ok(err < 1e-12, f"salida {salida}: delta^(L), delta^(l) = (W^T delta) * ReLU'(z), dL/dW = delta a^T, dL/db = delta (promedio del minilote) = backward(); error max {err:.1e}")

# ------------------------------------------------------------------ 3. ejemplo numerico (exacto)
print("\n== 3. Ejemplo numerico (aritmetica exacta con fracciones)")
w, xv, b, t, eta = Fr(3, 2), Fr(2), Fr(1, 2), Fr(7), Fr(1, 20)
yhat = w * xv + b
L0 = (yhat - t) ** 2
dw, db = 2 * (yhat - t) * xv, 2 * (yhat - t)
w1, b1 = w - eta * dw, b - eta * db
y1 = w1 * xv + b1
L1 = (y1 - t) ** 2
print(f"   yhat={yhat}, L={L0}, dL/dyhat={2 * (yhat - t)}, dL/dw={dw}, dL/db={db}, w1={w1}, b1={b1}, y1={y1}, L1={L1}")
ok((yhat, L0, dw, db) == (Fr(7, 2), Fr(49, 4), Fr(-14), Fr(-7)), "yhat 3,5; L 12,25; dL/dw -14; dL/db -7")
ok((w1, b1, y1, L1) == (Fr(11, 5), Fr(17, 20), Fr(21, 4), Fr(49, 16)), "w 2,2; b 0,85; yhat 5,25; L 3,0625 (= 49/16)")
wt = torch.tensor(1.5, requires_grad=True)
bt = torch.tensor(0.5, requires_grad=True)
((wt * 2.0 + bt - 7.0) ** 2).backward()
ok((wt.grad.item(), bt.grad.item()) == (-14.0, -7.0), f"fragmento de codigo del blog: autograd da {wt.grad.item()} {bt.grad.item()}")

# ------------------------------------------------------------------ 4. optimizadores: a mano vs torch.optim
print("\n== 4. Optimizadores (5 pasos, float64; tolerancia 1e-7; se reporta el error real)")
TH0 = [1.0, -2.0, 0.3, 0.8]


def grad_fn(th, k):
    g0 = torch.tensor([3.0, -0.02, 0.5, 40.0], dtype=D)
    return 0.7 * th + g0 * (1 + 0.1 * k)


def correr_torch(opt_cls, kw, pasos=5):
    th = torch.tensor(TH0, dtype=D, requires_grad=True)
    opt = opt_cls([th], **kw)
    for k in range(pasos):
        opt.zero_grad()
        th.grad = grad_fn(th.detach(), k).clone()
        opt.step()
    return th.detach()


def sgd_mano(lr, mu, lam, pasos=5):
    th = torch.tensor(TH0, dtype=D)
    v = torch.zeros_like(th)
    for k in range(pasos):
        g = grad_fn(th, k) + lam * th
        v = mu * v + g
        th = th - lr * v
    return th


def adam_mano(lr, b1, b2, eps, lam, desacoplado, pasos=5):
    th = torch.tensor(TH0, dtype=D)
    m = torch.zeros_like(th)
    v = torch.zeros_like(th)
    for t_ in range(1, pasos + 1):
        g = grad_fn(th, t_ - 1)
        if desacoplado:
            th_p = th * (1 - lr * lam)
        else:
            g = g + lam * th
            th_p = th
        m = b1 * m + (1 - b1) * g
        v = b2 * v + (1 - b2) * g * g
        mh, vh = m / (1 - b1 ** t_), v / (1 - b2 ** t_)
        th = th_p - lr * mh / (torch.sqrt(vh) + eps)
    return th


for foreach in (False, True):
    e1 = (correr_torch(torch.optim.SGD, dict(lr=7.2e-3, momentum=0.9, weight_decay=0.05, foreach=foreach)) - sgd_mano(7.2e-3, 0.9, 0.05)).abs().max().item()
    ok(e1 < 1e-7, f"SGD momento 0,9 + L2 (foreach={foreach}): error {e1:.1e}")
    e2 = (correr_torch(torch.optim.Adam, dict(lr=3e-3, weight_decay=0.05, foreach=foreach)) - adam_mano(3e-3, 0.9, 0.999, 1e-8, 0.05, False)).abs().max().item()
    ok(e2 < 1e-7, f"Adam + L2 acoplado (foreach={foreach}): error {e2:.1e}")
    e3 = (correr_torch(torch.optim.AdamW, dict(lr=3e-3, weight_decay=0.05, foreach=foreach)) - adam_mano(3e-3, 0.9, 0.999, 1e-8, 0.05, True)).abs().max().item()
    ok(e3 < 1e-7, f"AdamW desacoplado (foreach={foreach}): error {e3:.1e}")


def adam_eps_dentro(lr, lam, pasos=5, eps=0.5):
    th = torch.tensor(TH0, dtype=D)
    m = torch.zeros_like(th)
    v = torch.zeros_like(th)
    for t_ in range(1, pasos + 1):
        g = grad_fn(th, t_ - 1) + lam * th
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * g * g
        th = th - lr * (m / (1 - 0.9 ** t_)) / torch.sqrt(v / (1 - 0.999 ** t_) + eps)
    return th


e4 = (correr_torch(torch.optim.Adam, dict(lr=3e-3, weight_decay=0.05, eps=0.5)) - adam_eps_dentro(3e-3, 0.05)).abs().max().item()
e4b = (correr_torch(torch.optim.Adam, dict(lr=3e-3, weight_decay=0.05, eps=0.5)) - adam_mano(3e-3, 0.9, 0.999, 0.5, 0.05, False)).abs().max().item()
ok(e4 > 1e-5 and e4b < 1e-7, f"control: con eps=0,5, eps DENTRO de la raiz difiere de torch ({e4:.1e}); FUERA coincide ({e4b:.1e})")
e5 = (correr_torch(torch.optim.AdamW, dict(lr=3e-3, weight_decay=0.05)) - adam_mano(3e-3, 0.9, 0.999, 1e-8, 0.05, False)).abs().max().item()
ok(e5 > 1e-6, f"control: AdamW y Adam+L2 dan trayectorias distintas (dif {e5:.1e})")

th = torch.tensor([1.0], dtype=D, requires_grad=True)
o = torch.optim.SGD([th], lr=0.1, momentum=0.9)
th.grad = torch.tensor([2.0], dtype=D)
o.step()
ok(o.state[th]["momentum_buffer"].item() == 2.0, "SGD: buffer tras el paso 1 = g_1 (equivale a v_0 = 0 con dampening 0)")

print("\n== 4b. AdamW con dos grupos (M2 ajuste fino: lr cuerpo 1,890e-4, cabeza x4,602; lambda 6,172e-5)")
lr_c = 0.00018896081802686018
fac = 4.60207454799237
lam_af = 6.172344607295385e-05
print(f"   lr cabeza = {lr_c * fac:.6e}")
ok(f"{lr_c * fac:.3e}" == "8.696e-04", "lr de la cabeza redondeado = 8,696e-4 (tabla del blog)")
a = torch.tensor([1.0], dtype=D, requires_grad=True)
h = torch.tensor([1.0], dtype=D, requires_grad=True)
o = torch.optim.AdamW([{"params": [a], "lr": lr_c}, {"params": [h], "lr": lr_c * fac}], lr=lr_c, weight_decay=lam_af)
a.grad = torch.zeros(1, dtype=D)
h.grad = torch.zeros(1, dtype=D)
o.step()
print(f"   cuerpo: theta = 1 - {1 - a.item():.6e}; cabeza: theta = 1 - {1 - h.item():.6e}; razon {(1 - h.item()) / (1 - a.item()):.4f}")
ok(abs((1 - h.item()) / (1 - a.item()) - fac) < 1e-6,
   "el encogimiento de la cabeza es 4,602 veces el del cuerpo: (1 - eta*lambda) depende del eta de cada grupo")
ok(o.param_groups[0]["weight_decay"] == o.param_groups[1]["weight_decay"] == lam_af, "el mismo lambda en los dos grupos (default del constructor)")

print("\n== 4c. Adam + L2 frente a AdamW: encogimiento debido a lambda con gradiente de la perdida chico o grande (mismo theta)")


def efecto_lambda(opt_cls, gmag, lam=1e-2, lr=1e-3, pasos=50):
    out = []
    for l in (0.0, lam):
        th = torch.tensor([1.0], dtype=D, requires_grad=True)
        o = opt_cls([th], lr=lr, weight_decay=l)
        gen = torch.Generator().manual_seed(3)
        for _ in range(pasos):
            th.grad = gmag * torch.randn(1, dtype=D, generator=gen)
            o.step()
        out.append(th.item())
    return out[0] - out[1]


for cls in (torch.optim.Adam, torch.optim.AdamW):
    chico, grande = efecto_lambda(cls, 1e-3), efecto_lambda(cls, 10.0)
    print(f"   {cls.__name__}: encogimiento por lambda con |g|~1e-3: {chico:.3e}; con |g|~10: {grande:.3e}")
    if cls is torch.optim.Adam:
        ok(grande < chico / 100, "Adam+L2: con gradientes grandes el decaimiento efectivo es mucho menor (se regulariza menos)")
    else:
        ok(abs(grande - chico) / chico < 0.05, "AdamW: el encogimiento por lambda casi no depende del tamano del gradiente")

print("\n== 4d. SGD sin momento: L2 == (1 - eta*lambda) theta - eta grad")
th = torch.tensor([0.7, -1.3], dtype=D, requires_grad=True)
o = torch.optim.SGD([th], lr=0.05, weight_decay=0.2)
th.grad = torch.tensor([0.4, 2.0], dtype=D)
o.step()
ref = torch.tensor([0.7, -1.3], dtype=D) * (1 - 0.05 * 0.2) - 0.05 * torch.tensor([0.4, 2.0], dtype=D)
ok((th.detach() - ref).abs().max() < 1e-15, "SGD (momento 0) con weight_decay = encogimiento (1 - eta*lambda) + paso de gradiente")

print("   firmas:", inspect.signature(torch.optim.Adam.__init__))
print("          ", inspect.signature(torch.optim.AdamW.__init__))
print("          ", inspect.signature(torch.optim.SGD.__init__))
sa = inspect.signature(torch.optim.Adam.__init__).parameters
sw = inspect.signature(torch.optim.AdamW.__init__).parameters
ss = inspect.signature(torch.optim.SGD.__init__).parameters
ok(sa["betas"].default == (0.9, 0.999) and sa["eps"].default == 1e-8 and sw["betas"].default == (0.9, 0.999) and sw["eps"].default == 1e-8,
   "Adam y AdamW: betas (0,9; 0,999) y eps 1e-8 por defecto")
ok(ss["dampening"].default == 0 and ss["nesterov"].default is False, "SGD: dampening 0 y nesterov False por defecto")

# ------------------------------------------------------------------ 5. regularizacion
print("\n== 5. Regularizacion")
th = torch.randn(6, dtype=D, requires_grad=True)
(0.37 / 2 * (th ** 2).sum()).backward()
ok((th.grad - 0.37 * th.detach()).abs().max() < 1e-15, "grad de (lambda/2)||theta||^2 = lambda theta")

torch.manual_seed(5)
d = nn.Dropout(0.25)
xx = torch.ones(200000)
d.train()
yy = d(xx)
vals = sorted(set(round(v, 6) for v in yy.unique().tolist()))
ok(vals == [0.0, round(1 / 0.75, 6)], f"nn.Dropout(p=0,25) en entrenamiento: valores {vals} (1/(1-p) = 1,333333)")
frac0 = (yy == 0).double().mean().item()
ok(abs(frac0 - 0.25) < 0.005 and abs(yy.mean().item() - 1) < 0.01, f"fraccion apagada {frac0:.4f}, media {yy.mean().item():.4f} (esperanza conservada)")
d.eval()
ok(torch.equal(d(xx), xx), "nn.Dropout en evaluacion = identidad")

torch.manual_seed(6)
bn = nn.BatchNorm2d(3).double()
with torch.no_grad():
    bn.weight.copy_(torch.tensor([1.5, 0.5, 2.0]))
    bn.bias.copy_(torch.tensor([0.1, -0.2, 0.3]))
xb = torch.randn(4, 3, 5, 5, dtype=D) * 2 + 1
bn.train()
yb_ = bn(xb)
mu = xb.mean((0, 2, 3))
var_b = xb.var((0, 2, 3), unbiased=False)
v4 = lambda t: t.view(1, -1, 1, 1)  # noqa: E731
ymano = v4(bn.weight) * (xb - v4(mu)) / torch.sqrt(v4(var_b) + bn.eps) + v4(bn.bias)
ok((yb_ - ymano).abs().max() < 1e-12, f"BN en entrenamiento = gamma (x - mu_B)/sqrt(sigma_B^2 + eps) + beta (varianza sesgada; eps={bn.eps}, momento={bn.momentum})")
rm = 0.1 * mu
rv = 0.9 * 1 + 0.1 * xb.var((0, 2, 3), unbiased=True)
ok((bn.running_mean - rm).abs().max() < 1e-12 and (bn.running_var - rv).abs().max() < 1e-12,
   "estadisticas moviles: r <- 0,9 r + 0,1 estadistico del lote (la varianza movil usa la insesgada)")
bn.eval()
ye = bn(xb)
yemano = v4(bn.weight) * (xb - v4(rm)) / torch.sqrt(v4(rv) + bn.eps) + v4(bn.bias)
ok((ye - yemano).abs().max() < 1e-12, "BN en evaluacion usa las estadisticas moviles")

for escala in (0.3, 5.0, 1e-7):
    ps = [torch.zeros(3, dtype=D, requires_grad=True), torch.zeros(2, 2, dtype=D, requires_grad=True)]
    gs = [torch.tensor([1.0, -2.0, 0.5], dtype=D) * escala, torch.tensor([[0.3, 4.0], [-1.0, 2.0]], dtype=D) * escala]
    for p_, g_ in zip(ps, gs):
        p_.grad = g_.clone()
    tn = nn.utils.clip_grad_norm_(ps, 1.0)
    norma = math.sqrt(sum((g_ ** 2).sum().item() for g_ in gs))
    blog = [g_ * min(1.0, 1.0 / norma) for g_ in gs]
    dif = max((p_.grad - b_).abs().max().item() for p_, b_ in zip(ps, blog))
    nuevo = math.sqrt(sum((p_.grad ** 2).sum().item() for p_ in ps))
    print(f"   ||g|| = {norma:.4g} -> norma tras recortar {nuevo:.10f}; |torch - formula del blog| = {dif:.1e}")
    ok(dif < 1e-6, f"clip_grad_norm_ = g min(1, c/||g||) salvo el 1e-6 del denominador (||g|| = {norma:.3g})")
    ok(abs(tn.item() - norma) < 1e-12, "clip_grad_norm_ devuelve la norma 2 total ANTES de recortar")

print("\n== 5b. Parada temprana (reglas copiadas del codigo de M1, M2 y M3 sobre una serie sintetica)")
serie = [0.30, 0.25, 0.25, 0.27, 0.20, 0.21, 0.22, 0.20, 0.23, 0.24, 0.26, 0.19, 0.30]


def m1(perd, P):  # ParadaTemprana, origin/dev/andres:src/m1_demanda/redes.py:649-669 (menor es mejor)
    lim, mejor, me, ep = max(P, 1), math.inf, 0, 0
    for v in perd:
        ep += 1
        if v < mejor:
            mejor, me = v, ep
        if ep - me >= lim:
            return me, ep
    return me, ep


def m2m3(metr, P):  # src/m2_conduccion/entrenamiento.py:220-233 y src/m3_recomendacion/red.py:548-566 (mayor es mejor)
    mejor, me, sm, ep = None, 0, 0, 0
    for ep, v in enumerate(metr, 1):
        if mejor is None or v > mejor:
            mejor, me, sm = v, ep, 0
        else:
            sm += 1
            if sm >= P:
                return me, ep
    return me, ep


r1 = m1(serie, 3)
r2 = m2m3([-v for v in serie], 3)
print(f"   P=3: M1 (e*, epoca de parada) = {r1}; M2/M3 = {r2}")
ok(r1 == r2 == (5, 8), "e* = 5 (el empate 0,20 de la epoca 8 no mejora); para en la epoca 8 = e* + P")

# ------------------------------------------------------------------ 6. aumento "fuerte" de M2 (rangos reales del codigo)
print("\n== 6. Aumento fuerte de M2: rangos muestreados con src/m2_conduccion/aumentos.parametros_afines")
sys.path.insert(0, ".")
from src.m2_conduccion import aumentos  # noqa: E402

fuerte = {"prob_volteo": 0.5, "escala_min": 0.6, "rotacion_grados": 20, "brillo": 0.4, "contraste": 0.4}
torch.manual_seed(7)
theta, br, co = aumentos.parametros_afines(200000, fuerte, "cpu")
det = theta[:, 0, 0] * theta[:, 1, 1] - theta[:, 0, 1] * theta[:, 1, 0]
area = det.abs()
volteo = (det < 0).double().mean().item()
ang = torch.rad2deg(torch.atan2(theta[:, 1, 0] * torch.sign(det), theta[:, 1, 1]))
print(f"   area s^2 en [{area.min():.4f}, {area.max():.4f}]; volteo {volteo:.4f}; rotacion en [{ang.min():.2f}, {ang.max():.2f}] grados;"
      f" brillo en [{br.min():.4f}, {br.max():.4f}]; contraste en [{co.min():.4f}, {co.max():.4f}]")
ok(area.min() >= 0.6 - 1e-6 and area.max() <= 1 + 1e-6, "fraccion de area del recorte en [0,6; 1]")
ok(abs(volteo - 0.5) < 0.005, "volteo horizontal con probabilidad 0,5")
ok(ang.abs().max() <= 20 + 1e-4, "rotacion dentro de +-20 grados")
ok(br.min() >= 0.6 and br.max() <= 1.4 and co.min() >= 0.6 and co.max() <= 1.4,
   "brillo y contraste: FACTORES multiplicativos en [0,6; 1,4] (no sumandos de +-0,4)")

print("\nRESUMEN:", "TODO OK" if not fallas else f"{len(fallas)} FALLAS: {fallas}")
