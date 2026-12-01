"""R2 (JJ-9), cazador-alucinaciones: comprueba con la versión instalada de PyTorch las afirmaciones técnicas de
blog/secciones/02-fundamentos-comunes.md que dependen de PyTorch (no de la matemática, que revisa el verificador-matematico).
Uso: .venv\\Scripts\\python alucinaciones/evidencias/JJ-9/r2_pytorch.py > alucinaciones/evidencias/JJ-9/r2_pytorch_salida.txt
Sin red, sin escribir archivos."""
import inspect
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(0)
print("torch", torch.__version__)
OK = []


def chequeo(nombre, cond, detalle=""):
    OK.append(bool(cond))
    print(f"[{'OK' if cond else 'FALLA'}] {nombre} {detalle}")


# 1. ReLU en 0: derivada que usa autograd
z = torch.tensor([-1.0, 0.0, 1.0], requires_grad=True)
torch.relu(z).sum().backward()
chequeo("1 ReLU'(0) = 0 con torch.relu", z.grad.tolist() == [0.0, 0.0, 1.0], f"grad={z.grad.tolist()}")
z2 = torch.tensor([0.0], requires_grad=True)
nn.ReLU()(z2).sum().backward()
chequeo("1b ReLU'(0) = 0 con nn.ReLU", z2.grad.item() == 0.0, f"grad={z2.grad.item()}")


# Utilidad: un problema cuadrático pequeño con gradiente conocido
def problema():
    torch.manual_seed(1)
    A = torch.randn(5, 4, dtype=torch.float64)
    y = torch.randn(5, dtype=torch.float64)
    th0 = torch.randn(4, dtype=torch.float64)
    return A, y, th0


def grad(A, y, th):
    th = th.clone().requires_grad_(True)
    ((A @ th - y) ** 2).mean().backward()
    return th.grad.detach()


def correr(opt_fn, pasos=4):
    A, y, th0 = problema()
    p = th0.clone().requires_grad_(True)
    opt = opt_fn([p])
    for _ in range(pasos):
        opt.zero_grad()
        ((A @ p - y) ** 2).mean().backward()
        opt.step()
    return p.detach()


# 2. SGD con momento, L2 acoplado, dampening 0, sin Nesterov: g = ∇L + λθ; v = μv + g (v1 = g1); θ -= ηv
eta, mu, lam = 0.05, 0.9, 0.01
A, y, th = problema()
v = torch.zeros(4, dtype=torch.float64)
for t in range(4):
    g = grad(A, y, th) + lam * th
    v = mu * v + g          # con v0 = 0, v1 = g1
    th = th - eta * v
pt = correr(lambda ps: torch.optim.SGD(ps, lr=eta, momentum=mu, weight_decay=lam))
chequeo("2 SGD momento = ecuaciones del blog (v0 = 0 equivale a v1 = g1)", torch.allclose(th, pt, atol=1e-12, rtol=0),
        f"max|dif|={float((th - pt).abs().max()):.2e}")
import importlib
src_sgd = inspect.getsource(importlib.import_module("torch.optim.sgd"))
chequeo("2b fuente de SGD (camino sin foreach): el primer paso clona el gradiente en el búfer", "buf = grad.detach().clone()" in src_sgd)

# 3. Adam con L2 acoplado (forma del blog)
b1, b2, eps = 0.9, 0.999, 1e-8
A, y, th = problema()
m = torch.zeros(4, dtype=torch.float64); s = torch.zeros(4, dtype=torch.float64)
for t in range(1, 5):
    g = grad(A, y, th) + lam * th
    m = b1 * m + (1 - b1) * g
    s = b2 * s + (1 - b2) * g * g
    mh, sh = m / (1 - b1 ** t), s / (1 - b2 ** t)
    th = th - eta * mh / (sh.sqrt() + eps)
pt = correr(lambda ps: torch.optim.Adam(ps, lr=eta, weight_decay=lam))
chequeo("3 Adam (L2 acoplado) = ecuaciones del blog", torch.allclose(th, pt, atol=1e-12, rtol=0),
        f"max|dif|={float((th - pt).abs().max()):.2e}")
sig = inspect.signature(torch.optim.Adam.__init__)
chequeo("3b Adam por defecto betas=(0.9, 0.999), eps=1e-8",
        sig.parameters["betas"].default == (0.9, 0.999) and sig.parameters["eps"].default == 1e-8,
        f"betas={sig.parameters['betas'].default} eps={sig.parameters['eps'].default}")

# 4. AdamW: θ' = θ(1 − ηλ), luego el paso de Adam con ∇L (sin λ)
A, y, th = problema()
m = torch.zeros(4, dtype=torch.float64); s = torch.zeros(4, dtype=torch.float64)
for t in range(1, 5):
    g = grad(A, y, th)
    th = th * (1 - eta * lam)
    m = b1 * m + (1 - b1) * g
    s = b2 * s + (1 - b2) * g * g
    mh, sh = m / (1 - b1 ** t), s / (1 - b2 ** t)
    th = th - eta * mh / (sh.sqrt() + eps)
pt = correr(lambda ps: torch.optim.AdamW(ps, lr=eta, weight_decay=lam))
chequeo("4 AdamW = ecuaciones del blog", torch.allclose(th, pt, atol=1e-12, rtol=0), f"max|dif|={float((th - pt).abs().max()):.2e}")
sigw = inspect.signature(torch.optim.AdamW.__init__)
chequeo("4b AdamW por defecto betas=(0.9, 0.999), eps=1e-8 (weight_decay por defecto 0.01, aquí siempre explícito)",
        sigw.parameters["betas"].default == (0.9, 0.999) and sigw.parameters["eps"].default == 1e-8,
        f"weight_decay={sigw.parameters['weight_decay'].default}")

# 5. SGD sin momento: L2 acoplado == desacoplado con el MISMO λ (forma de PyTorch, decaimiento ηλ)
A, y, th = problema()
for t in range(4):
    th = (1 - eta * lam) * th - eta * grad(A, y, th)
pt = correr(lambda ps: torch.optim.SGD(ps, lr=eta, weight_decay=lam))
chequeo("5 SGD sin momento: (1−ηλ)θ − η∇L = SGD con weight_decay", torch.allclose(th, pt, atol=1e-12, rtol=0),
        f"max|dif|={float((th - pt).abs().max()):.2e}")

# 6. Dropout invertido
d = nn.Dropout(p=0.25)
x = torch.ones(100000)
d.train(); yv = d(x)
vals = sorted(set(round(float(v), 6) for v in yv.unique()))
chequeo("6 nn.Dropout(0.25) en train: valores {0, 1/(1−p)}", vals == [0.0, round(1 / 0.75, 6)], f"valores={vals}, media={float(yv.mean()):.4f}")
d.eval()
chequeo("6b nn.Dropout en eval = identidad", torch.equal(d(x), x))

# 7. Entropía cruzada: gradiente respecto de los logits = (p − y)/B; nn.CrossEntropyLoss() sin argumentos
B, K = 6, 5
lg = torch.randn(B, K, dtype=torch.float64, requires_grad=True)
yy = torch.randint(0, K, (B,))
nn.CrossEntropyLoss()(lg, yy).backward()
esperado = (torch.softmax(lg.detach(), 1) - F.one_hot(yy, K).double()) / B
chequeo("7 CE: dL/dz = (p − y)/B", torch.allclose(lg.grad, esperado, atol=1e-12), "")
ce = nn.CrossEntropyLoss()
chequeo("7b CrossEntropyLoss() por defecto: label_smoothing 0 y sin pesos", ce.label_smoothing == 0.0 and ce.weight is None)

# 8. BCE con logits (forma funcional, reducción media): dL/ds = (σ(s) − y)/N
s = torch.randn(7, dtype=torch.float64, requires_grad=True)
yb = torch.randint(0, 2, (7,)).double()
F.binary_cross_entropy_with_logits(s, yb).backward()
chequeo("8 BCE con logits: dL/ds = (σ(s) − y)/N", torch.allclose(s.grad, (torch.sigmoid(s.detach()) - yb) / 7, atol=1e-12))

# 9. Recorte por norma: g ← g·min(1, c/‖g‖)
p1 = torch.zeros(3, requires_grad=True); p2 = torch.zeros(2, requires_grad=True)
p1.grad = torch.tensor([3.0, 4.0, 0.0]); p2.grad = torch.tensor([0.0, 12.0])
norma = math.sqrt(9 + 16 + 144)
tn = nn.utils.clip_grad_norm_([p1, p2], 1.0)
g = torch.cat([p1.grad, p2.grad])
chequeo("9 clip_grad_norm_(c=1): norma total devuelta y nueva norma ≈ 1 (PyTorch usa c/(‖g‖+1e-6))",
        abs(float(tn) - norma) < 1e-5 and abs(float(g.norm()) - 1.0) < 1e-5, f"antes={float(tn):.4f} después={float(g.norm()):.6f}")

# 10. GradScaler: step() desescala antes del paso (fuente) y omite el paso con inf/NaN
src_gs = inspect.getsource(importlib.import_module("torch.amp.grad_scaler").GradScaler.step)
chequeo("10 GradScaler.step desescala si no se llamó unscale_ (docstring y código)",
        "Internally invokes ``unscale_(optimizer)``" in src_gs and "self.unscale_(optimizer)" in src_gs)

# 11. BatchNorm en eval usa estadísticas móviles
bn = nn.BatchNorm2d(3)
xb = torch.randn(8, 3, 4, 4) * 3 + 2
bn.train(); bn(xb)
bn.eval(); ye = bn(xb)
esperado = (xb - bn.running_mean.view(1, -1, 1, 1)) / torch.sqrt(bn.running_var.view(1, -1, 1, 1) + bn.eps)
chequeo("11 BatchNorm2d en eval usa running_mean/var (γ=1, β=0 iniciales)", torch.allclose(ye, esperado, atol=1e-6),
        f"momentum={bn.momentum} eps={bn.eps}")

# 12. Nota de la documentación de SGD sobre Sutskever et al.
doc = torch.optim.SGD.__doc__ or ""
i = doc.find("Sutskever")
print("12 docstring de torch.optim.SGD alrededor de 'Sutskever':", repr(doc[max(0, i - 200): i + 400]) if i >= 0 else "(no aparece)")

print(f"\nResumen: {sum(OK)} de {len(OK)} comprobaciones OK")
