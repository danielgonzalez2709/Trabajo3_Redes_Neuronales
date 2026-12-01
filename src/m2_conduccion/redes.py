"""M2 — redes de JO-5 (docs/spec/partes/jose.md §3.3, D2 y D3; núcleo §5.6): CNN propia y ResNet-18 con ajuste fino.

Las dos tienen la misma cabeza, **GAP + dropout + lineal(K)**:

    mapas = extractor(x) ∈ R^{B×C×h×w}          (el tensor que entra al GAP: ResNet-18, salida de layer4 tras su ReLU;
                                                 CNN propia, salida del último bloque tras su maxpool)
    z = media espacial de los mapas ∈ R^{B×C}   (GAP)
    logits = W · dropout(z) + b,  W ∈ R^{K×C}

En evaluación (dropout = identidad) logits = W · GAP(mapas) + b, así que CAM(c) = Σ_k W[c, k]·mapas_k es exactamente la
parte espacial de los logits (núcleo §3, fila «Interpretabilidad M2»). ``con_mapas`` devuelve (logits, mapas): lo que
exportará el ONNX de JO-9 (salidas ``logits`` y ``mapas``) y lo que usará el CAM de JO-7; ``pesos_cabeza`` entrega W y b
(``pesos_cabeza`` del meta.json). Aquí NO se exporta ONNX.

CNN propia (D2): bloques conv3×3 (relleno 1, sin sesgo) – BatchNorm – ReLU – maxpool 2×2; el ancho del bloque b (desde 0)
es ``ancho_base · 2^b``. Los mapas son la salida del último bloque, ya con su maxpool.

ResNet-18 (D3): ``conv1, bn1, relu, maxpool, layer1…layer4`` de torchvision con los pesos locales (ruta y SHA-256 validados
en ``duplicados.cargar_resnet18``); la ``fc`` original se sustituye por la cabeza de arriba. Se entrena solo lo que indica
``descongelar`` y la cabeza. Supuesto declarado: las capas CONGELADAS quedan en modo evaluación también durante el
entrenamiento (sus BatchNorm usan las estadísticas de ImageNet y no se actualizan).
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path

import torch
from torch import nn

from src.m2_conduccion import duplicados

DESCONGELAR = {
    "layer4": ("layer4",),
    "layer3+layer4": ("layer3", "layer4"),
    "todo": ("conv1", "bn1", "layer1", "layer2", "layer3", "layer4"),
}
BLOQUES_RESNET = ("conv1", "bn1", "relu", "maxpool", "layer1", "layer2", "layer3", "layer4")
SIN_PARAMETROS = ("relu", "maxpool")


def _contar(modulo: nn.Module | None, solo_entrenables: bool = False) -> int:
    if modulo is None:
        return 0
    return int(sum(p.numel() for p in modulo.parameters() if p.requires_grad or not solo_entrenables))


class RedGAP(nn.Module):
    """Cabeza GAP + dropout + lineal y utilidades comunes. Las subclases definen ``mapas`` y ``capas_descritas``."""

    lineal: nn.Linear
    dropout: nn.Dropout

    def mapas(self, x: torch.Tensor) -> torch.Tensor:
        raise NotImplementedError

    def capas_descritas(self) -> list[tuple[str, nn.Module | None, str]]:
        """[(nombre, módulo, activación)] en orden de ejecución; el módulo es None para el GAP (no tiene parámetros)."""
        raise NotImplementedError

    def con_mapas(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """(logits (B, K), mapas de la última conv (B, C, h, w))."""
        m = self.mapas(x)
        return self.lineal(self.dropout(m.mean(dim=(2, 3)))), m

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.con_mapas(x)[0]

    def pesos_cabeza(self) -> tuple[torch.Tensor, torch.Tensor]:
        """(W (K × C), b (K)) de la lineal, para el CAM."""
        return self.lineal.weight, self.lineal.bias

    def n_parametros(self) -> dict:
        """Parámetros entrenables y totales (los congelados cuentan solo en los totales)."""
        return {"entrenables": _contar(self, True), "totales": _contar(self)}

    def describir(self, forma_entrada: tuple[int, int, int]) -> dict:
        """Capas, formas de entrada/salida, activaciones y parámetros (núcleo §5.9, ``arquitectura/<modelo>.json``).

        Las formas se miden con un paso hacia adelante de una imagen en CPU (modo evaluación, sin gradiente)."""
        capas = self.capas_descritas()
        formas: dict[str, list[int]] = {}
        enganches = [m.register_forward_hook(lambda _m, _e, salida, n=n: formas.__setitem__(n, list(salida.shape[1:])))
                     for n, m, _ in capas if m is not None]
        estaba_entrenando = self.training
        dispositivo = next(self.parameters()).device
        try:
            self.eval()
            with torch.no_grad():
                logits, mapas = self.con_mapas(torch.zeros(1, *forma_entrada, device=dispositivo))
        finally:
            for e in enganches:
                e.remove()
            self.train(estaba_entrenando)
        formas["gap"] = [int(mapas.shape[1])]
        return {"tipo": type(self).__name__, "entrada": list(forma_entrada), "salida": list(logits.shape[1:]),
                "forma_mapas": list(mapas.shape[1:]),
                "capas": [{"nombre": n, "tipo": type(m).__name__ if m is not None else "AdaptiveAvgPool2d(1)",
                           "forma_salida": formas[n], "activacion": act, "parametros": _contar(m),
                           "entrenables": _contar(m, True)} for n, m, act in capas],
                "n_parametros": self.n_parametros()}


class CNNPropia(RedGAP):
    """D2: ``bloques`` × (conv3×3 – BN – ReLU – maxpool 2×2), ancho ``ancho_base · 2^b``; cabeza GAP + dropout + lineal(K)."""

    def __init__(self, n_clases: int, bloques: int, ancho_base: int, dropout: float, canales_entrada: int = 3):
        super().__init__()
        if bloques < 1 or ancho_base < 1:
            raise ValueError(f"bloques y ancho_base deben ser >= 1 (recibido {bloques}, {ancho_base})")
        capas, previo = OrderedDict(), canales_entrada
        for b in range(int(bloques)):
            ancho = int(ancho_base) * 2 ** b
            capas[f"conv{b + 1}"] = nn.Conv2d(previo, ancho, kernel_size=3, padding=1, bias=False)
            capas[f"bn{b + 1}"] = nn.BatchNorm2d(ancho)
            capas[f"relu{b + 1}"] = nn.ReLU()
            capas[f"pool{b + 1}"] = nn.MaxPool2d(2)
            previo = ancho
        self.extractor = nn.Sequential(capas)
        self.dropout = nn.Dropout(float(dropout))
        self.lineal = nn.Linear(previo, int(n_clases))

    def mapas(self, x: torch.Tensor) -> torch.Tensor:
        return self.extractor(x)

    def capas_descritas(self):
        activaciones = {"ReLU": "relu"}
        capas = [(f"extractor.{n}", m, activaciones.get(type(m).__name__, "ninguna")) for n, m in self.extractor.named_children()]
        return capas + [("gap", None, "ninguna"), ("dropout", self.dropout, "ninguna"), ("lineal", self.lineal, "ninguna")]


def cargar_base(ruta_pesos, sha256_esperado: str) -> nn.Module:
    """ResNet-18 con los pesos ImageNet del archivo local (``fc`` = identidad); falla claro si el SHA-256 no coincide."""
    return duplicados.cargar_resnet18(Path(ruta_pesos), sha256_esperado)


class ResNet18Ajuste(RedGAP):
    """D3: ResNet-18 (``base`` con ``fc`` = identidad) + cabeza GAP + dropout + lineal(K); ``descongelar`` fija qué se entrena."""

    def __init__(self, base: nn.Module, n_clases: int, dropout: float, descongelar: str):
        super().__init__()
        if descongelar not in DESCONGELAR:
            raise ValueError(f"descongelar debe ser uno de {list(DESCONGELAR)}; se recibió {descongelar!r}")
        self.base = base
        self.descongelar = descongelar
        self.dropout = nn.Dropout(float(dropout))
        self.lineal = nn.Linear(512, int(n_clases))
        entrenables = DESCONGELAR[descongelar]
        for nombre in BLOQUES_RESNET:
            for p in getattr(self.base, nombre).parameters():
                p.requires_grad_(nombre in entrenables)
        self.congelados = tuple(n for n in BLOQUES_RESNET if n not in entrenables and n not in SIN_PARAMETROS)
        self.train(True)

    def train(self, mode: bool = True):
        """Las capas congeladas se quedan en modo evaluación (BatchNorm con las estadísticas de ImageNet)."""
        super().train(mode)
        if mode:
            for nombre in self.congelados:
                getattr(self.base, nombre).eval()
        return self

    def mapas(self, x: torch.Tensor) -> torch.Tensor:
        for nombre in BLOQUES_RESNET:
            x = getattr(self.base, nombre)(x)
        return x

    def capas_descritas(self):
        activaciones = {"relu": "relu", "layer1": "relu", "layer2": "relu", "layer3": "relu", "layer4": "relu"}
        capas = [(f"base.{n}", getattr(self.base, n), activaciones.get(n, "ninguna")) for n in BLOQUES_RESNET]
        return capas + [("gap", None, "ninguna"), ("dropout", self.dropout, "ninguna"), ("lineal", self.lineal, "ninguna")]


def construir_red(cfg: dict, hp: dict, n_clases: int) -> RedGAP:
    """La red de la familia ``cfg['familia']`` con los hiperparámetros ``hp``."""
    familia = cfg["familia"]
    if familia == "cnn_propia":
        return CNNPropia(n_clases, hp["bloques"], hp["ancho_base"], hp["dropout"])
    if familia == "ajuste_fino":
        m = cfg["modelo"]
        return ResNet18Ajuste(cargar_base(m["pesos"], m["sha256_pesos"]), n_clases, hp["dropout"], hp["descongelar"])
    raise ValueError(f"familia {familia!r} desconocida; opciones: cnn_propia, ajuste_fino")
