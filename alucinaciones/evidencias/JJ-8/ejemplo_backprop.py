"""JJ-8 F2: verifica con autograd el ejemplo numerico de retropropagacion del blog (02-fundamentos-comunes).

L = (w x + b - t)^2 con w = 1,5, x = 2, b = 0,5, t = 7; un paso de descenso por gradiente con eta = 0,05.
Se compara el calculo a mano (derivadas analiticas) con autograd de PyTorch.
"""
import torch

x, t, eta = 2.0, 7.0, 0.05

# Calculo a mano
w0, b0 = 1.5, 0.5
y0 = w0 * x + b0
L0 = (y0 - t) ** 2
dw_mano = 2 * (y0 - t) * x
db_mano = 2 * (y0 - t)
w1, b1 = w0 - eta * dw_mano, b0 - eta * db_mano
y1 = w1 * x + b1
L1 = (y1 - t) ** 2
print(f"A mano: y={y0}, L={L0}, dL/dw={dw_mano}, dL/db={db_mano}")
print(f"Paso eta={eta}: w={w1}, b={b1}, y={y1}, L={L1}")

# Autograd
w = torch.tensor(1.5, requires_grad=True)
b = torch.tensor(0.5, requires_grad=True)
loss = (w * x + b - t) ** 2
loss.backward()
print(f"Autograd: L={loss.item()}, w.grad={w.grad.item()}, b.grad={b.grad.item()}")
assert abs(w.grad.item() - dw_mano) < 1e-12 and abs(b.grad.item() - db_mano) < 1e-12

with torch.no_grad():
    w -= eta * w.grad
    b -= eta * b.grad
    L_nueva = ((w * x + b - t) ** 2).item()
print(f"Autograd tras el paso: w={w.item()}, b={b.item()}, L={L_nueva}")
assert abs(L_nueva - L1) < 1e-12
print("OK: autograd coincide con el calculo a mano")
