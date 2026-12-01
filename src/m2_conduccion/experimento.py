"""M2 — experimento (``python run.py m2 --config ...``; núcleo §4). Despacha por la clave ``etapa`` de la config.

Etapas: ``referencia`` (JO-4: características de ResNet-18 congelada + regresión logística) y ``busqueda`` (JO-5: búsqueda
Optuna de la CNN propia y del ajuste fino, según ``familia``) y ``semillas`` (JO-6: 30 semillas de cada red, sobre este mismo
despacho y sin tocar ``run.py``) e ``interpretabilidad`` (JO-7: métricas de prueba, galerías y Grad-CAM de los modelos finales) y ``alertas`` (JO-8: política de alertas, umbral por costo y falsas
alarmas / no detectadas por 1.000 imágenes) y ``demo`` (JO-10: encadena ``semillas`` de las dos redes en CPU con un submuestreo).
"""
from __future__ import annotations

import importlib

ETAPAS = {"referencia": "src.m2_conduccion.referencia", "busqueda": "src.m2_conduccion.busqueda",
          "semillas": "src.m2_conduccion.semillas", "interpretabilidad": "src.m2_conduccion.interpretabilidad",
          "alertas": "src.m2_conduccion.alertas", "exportar": "src.m2_conduccion.exportar", "demo": "src.m2_conduccion.demo"}


def main(cfg: dict) -> int:
    """Ejecuta la etapa indicada por ``cfg["etapa"]``; una etapa ausente o desconocida es un error claro."""
    etapa = cfg.get("etapa")
    if etapa not in ETAPAS:
        raise ValueError(f"etapa {etapa!r} desconocida en la config de m2; etapas disponibles: {sorted(ETAPAS)}")
    return importlib.import_module(ETAPAS[etapa]).main(cfg)
