"""AN-9: las ecuaciones de la LSTM del anexo E (convención de torch.nn.LSTM) frente a nn.LSTM, a mano. Ejecutar con PYTHONPATH=."""
import torch
torch.manual_seed(0)
d, u, L, B = 4, 8, 12, 3
m = torch.nn.LSTM(d, u, num_layers=1, batch_first=True).double()
x = torch.randn(B, L, d, dtype=torch.double)
W_ih, W_hh, b_ih, b_hh = m.weight_ih_l0, m.weight_hh_l0, m.bias_ih_l0, m.bias_hh_l0
Wi, Wf, Wg, Wo = W_ih.chunk(4); Ui, Uf, Ug, Uo = W_hh.chunk(4)
bi, bf, bg, bo = (b_ih + 0).chunk(4); ci, cf, cg, co = b_hh.chunk(4)
h = torch.zeros(B, u, dtype=torch.double); c = torch.zeros_like(h); hs = []
for t in range(L):
    xt = x[:, t]
    i = torch.sigmoid(xt @ Wi.T + bi + h @ Ui.T + ci)
    f = torch.sigmoid(xt @ Wf.T + bf + h @ Uf.T + cf)
    g = torch.tanh(xt @ Wg.T + bg + h @ Ug.T + cg)
    o = torch.sigmoid(xt @ Wo.T + bo + h @ Uo.T + co)
    c = f * c + i * g; h = o * torch.tanh(c); hs.append(h)
ref, _ = m(x)
print("max |a mano - nn.LSTM| =", float((torch.stack(hs, 1) - ref).abs().max()))
n = sum(p.numel() for p in m.parameters())
print("parámetros nn.LSTM =", n, "; 4(u d + u² + 2u) =", 4 * (u * d + u * u + 2 * u))
