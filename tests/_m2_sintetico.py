"""Ayudante de pruebas de M2: un proyecto diminuto (imágenes sintéticas de 32×32, CPU, sin red) para las etapas de semillas y demo."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torchvision
from PIL import Image

from src.comun import config

RAIZ = Path(__file__).resolve().parents[1]
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
LADO = 32


def cfg_sintetico(tmp_path: Path, familia: str = "cnn_propia", n_corridas: int = 3, n_por_clase: int = 12) -> dict:
    """Config real de semillas (hereda de la búsqueda) apuntando a un proyecto diminuto en ``tmp_path``."""
    rng = np.random.default_rng(0)
    cfg = config.load_config(RAIZ / "configs" / "m2" / f"semillas_{familia}.yaml")
    carpeta = tmp_path / "procesado"
    filas, n = [], 0
    for c, clase in enumerate(CLASES):
        for i in range(n_por_clase):
            n += 1
            archivo = f"imagenes/{clase}/m2_{n:05d}.jpg"
            (carpeta / archivo).parent.mkdir(parents=True, exist_ok=True)
            pix = np.clip(rng.normal(60 + 35 * c, 25, size=(LADO, LADO, 3)), 0, 255).astype(np.uint8)
            Image.fromarray(pix).save(carpeta / archivo, quality=90)
            split = "train" if i < 8 else ("validacion" if i < 10 else "prueba")
            filas.append({"id": f"m2_{n:05d}", "archivo": archivo, "clase": clase, "grupo_duplicado": f"g_{n:05d}",
                          "split": split, "ancho": LADO, "alto": LADO})
    pd.DataFrame(filas).to_csv(carpeta / "indice.csv", index=False)
    cfg["entrada"].update(carpeta=str(carpeta), procesado=None, resumen_particion=None, tamano=LADO)
    cfg["device"] = "cpu"
    cfg["entrenamiento"].update(epocas_max=2, paciencia=1, amp=False)
    cfg["semillas"]["n_corridas"] = n_corridas
    if familia == "cnn_propia":
        cfg["hiperparametros"].update(bloques=2, ancho_base=4, aumento="suave")
    else:
        cfg["hiperparametros"].update(descongelar="layer4", aumento="ninguno")
        pesos = tmp_path / "pesos.pth"
        torch.manual_seed(0)
        torch.save(torchvision.models.resnet18(weights=None).state_dict(), pesos)
        cfg["modelo"]["pesos"] = str(pesos)
        cfg["modelo"]["sha256_pesos"] = hashlib.sha256(pesos.read_bytes()).hexdigest()
    hpo, ronda1 = tmp_path / "hpo.json", tmp_path / "ronda1.json"
    hpo.write_text(json.dumps({familia: {"n_configuraciones_busqueda": 15 if familia == "cnn_propia" else 10, "tiempo_total_s": 100.0}}), encoding="utf-8")
    ronda1.write_text(json.dumps({familia: {"n_configuraciones_busqueda": 15, "tiempo_total_s": 50.0}, "nota": "x"}), encoding="utf-8")
    cfg["busqueda_previa"] = {"hpo": str(hpo), "rondas_anteriores": [{"archivo": str(ronda1), "clave": familia}] if familia == "cnn_propia" else []}
    cfg["salida"].update(carpeta=str(tmp_path / "res"), summary=str(tmp_path / "res" / "summary.json"), modelo=str(tmp_path / "modelos" / f"{familia}.pt"))
    return cfg
