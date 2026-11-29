"""M2 — experimento (``python run.py m2 --config ...``; núcleo §4). Despacha por la clave ``etapa`` de la config.

Hoy solo existe ``referencia`` (JO-4: características de ResNet-18 congelada + regresión logística). JO-6 agregará las etapas
de las redes sobre este mismo despacho, sin tocar ``run.py``.
"""
from __future__ import annotations

ETAPAS = {"referencia": "src.m2_conduccion.referencia"}


def main(cfg: dict) -> int:
    """Ejecuta la etapa indicada por ``cfg["etapa"]``; una etapa ausente o desconocida es un error claro."""
    etapa = cfg.get("etapa")
    if etapa not in ETAPAS:
        raise ValueError(f"etapa {etapa!r} desconocida en la config de m2; etapas disponibles: {sorted(ETAPAS)}")
    import importlib

    return importlib.import_module(ETAPAS[etapa]).main(cfg)
