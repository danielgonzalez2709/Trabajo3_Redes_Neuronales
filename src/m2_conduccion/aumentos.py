"""M2 — aumento de datos y normalización en el dispositivo (JO-5; docs/spec/partes/jose.md §3.3, D1 y D4).

Formulación (todo por imagen, con el azar del generador global de torch fijado por ``seeds.fijar_semillas``):

  x ∈ [0, 1]^{3×H×W}  (uint8 / 255)
  geometría: se muestrea f ∈ {−1, +1} (volteo horizontal, con probabilidad ``prob_volteo`` de la config), a ~ U(escala_min, 1) (fracción de ÁREA del
      recorte; el recorte es cuadrado, así que su lado relativo es s = √a), r ~ U(−R, R) (rotación en radianes) y
      (tx, ty) ~ U(−(1 − s), 1 − s). La salida en la coordenada normalizada (u, v) ∈ [−1, 1]² lee la entrada en
          (x, y)ᵀ = s · Rot(r) · (f·u, v)ᵀ + (tx, ty)ᵀ        con Rot(r) = [[cos r, −sin r], [sin r, cos r]]
      que es un recorte redimensionado (zoom bilineal) de lado s, girado r y volteado; ``F.affine_grid`` + ``F.grid_sample``.
  color: brillo b ~ U(1 − B, 1 + B), contraste c ~ U(1 − C, 1 + C):  x' = clip( c·(b·x − m) + m, 0, 1 ),  con m = media de
      b·x sobre los píxeles y los tres canales de cada imagen.
  normalización (SIEMPRE, también sin aumento): (x − μ)/σ con μ y σ de la config (ImageNet).

Solo se aplica en train: validación y prueba pasan por ``preparar_lote`` con ``cfg_aumento=None``.
"""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F


def resolver(nombre: str, cfg_aumentos: dict) -> dict | None:
    """Parámetros del aumento ``nombre`` (``ninguno`` → None). Un nombre que no es ``ninguno`` ni está en la config es un error."""
    if nombre == "ninguno":
        return None
    if nombre not in cfg_aumentos or not isinstance(cfg_aumentos[nombre], dict):
        raise ValueError(f"aumento {nombre!r} desconocido; opciones: ninguno, "
                         f"{sorted(k for k, v in cfg_aumentos.items() if isinstance(v, dict))}")
    return cfg_aumentos[nombre]


def _uniforme(n: int, minimo: float, maximo: float, dispositivo) -> torch.Tensor:
    return minimo + (maximo - minimo) * torch.rand(n, device=dispositivo)


def parametros_afines(n: int, a: dict, dispositivo) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """(theta (n, 2, 3), brillo (n,), contraste (n,)) muestreados según ``a`` (ver la formulación del módulo)."""
    volteo = torch.where(torch.rand(n, device=dispositivo) < float(a["prob_volteo"]), -1.0, 1.0)
    s = torch.sqrt(_uniforme(n, float(a["escala_min"]), 1.0, dispositivo))
    r = _uniforme(n, -1.0, 1.0, dispositivo) * math.radians(float(a["rotacion_grados"]))
    holgura = 1.0 - s
    tx = _uniforme(n, -1.0, 1.0, dispositivo) * holgura
    ty = _uniforme(n, -1.0, 1.0, dispositivo) * holgura
    c, sn = torch.cos(r), torch.sin(r)
    theta = torch.stack([torch.stack([s * c * volteo, -s * sn, tx], dim=1),
                         torch.stack([s * sn * volteo, s * c, ty], dim=1)], dim=1)
    brillo = _uniforme(n, 1.0 - float(a["brillo"]), 1.0 + float(a["brillo"]), dispositivo)
    contraste = _uniforme(n, 1.0 - float(a["contraste"]), 1.0 + float(a["contraste"]), dispositivo)
    return theta, brillo, contraste


def aumentar(x: torch.Tensor, a: dict, relleno: str = "reflection") -> torch.Tensor:
    """Aumento de un lote ``x`` (N, 3, H, W) float en [0, 1]; devuelve un lote de la misma forma y rango."""
    theta, brillo, contraste = parametros_afines(x.shape[0], a, x.device)
    rejilla = F.affine_grid(theta, list(x.shape), align_corners=False)
    y = F.grid_sample(x, rejilla, mode="bilinear", padding_mode=relleno, align_corners=False)
    y = y * brillo.view(-1, 1, 1, 1)
    media = y.mean(dim=(1, 2, 3), keepdim=True)
    y = (y - media) * contraste.view(-1, 1, 1, 1) + media
    return y.clamp(0.0, 1.0)


def normalizar(x: torch.Tensor, media, desviacion) -> torch.Tensor:
    """(x − μ)/σ por canal con μ y σ de la config."""
    mu = torch.as_tensor(media, dtype=x.dtype, device=x.device).view(1, -1, 1, 1)
    sd = torch.as_tensor(desviacion, dtype=x.dtype, device=x.device).view(1, -1, 1, 1)
    return (x - mu) / sd


def preparar_lote(x_uint8: torch.Tensor, media, desviacion, cfg_aumento: dict | None, relleno: str = "reflection") -> torch.Tensor:
    """uint8 (N, 3, H, W) → float 0–1 → aumento (solo si ``cfg_aumento``; train) → normalización. El orden es el de D1/D4."""
    x = x_uint8.float() / 255.0
    if cfg_aumento is not None:
        x = aumentar(x, cfg_aumento, relleno)
    return normalizar(x, media, desviacion)
