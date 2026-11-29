"""M2 — carga de imágenes y bucle de entrenamiento de JO-5 (docs/spec/partes/jose.md §3.3, D1, D5, D6, D7 y D8).

Formulación del bucle (una época):
  1. orden aleatorio de las imágenes de TRAIN (``torch.randperm``, semilla fijada por ``seeds.fijar_semillas``);
  2. por lote: uint8 → dispositivo → aumento (solo aquí, D4) → normalización → logits = red(x);
     L = CrossEntropyLoss(logits, y) = −(1/B) Σ_i log softmax(logits_i)[y_i]   (sobre LOGITS, sin softmax previo; sin pesos por clase, D5);
     paso del optimizador (AdamW o SGD con momento; en el ajuste fino la cabeza usa lr = factor × lr de la base);
  3. validación sin aumento: pérdida, F1 macro y exactitud; **parada temprana**: se guarda la época con mayor F1 macro de
     validación (``epoca_parada``, contada desde 1; empate → la primera) y se corta tras ``paciencia`` épocas sin superarla.

Dónde podría colarse una fuga: ``cargar_imagenes`` lee SOLO las filas train y validación (la prueba no se abre ni se carga, D7);
los pesos se ajustan con train; validación solo elige la época y los hiperparámetros.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score
from torch import nn

from src.m2_conduccion import aumentos
from src.m2_conduccion.datos import sha256_archivo  # noqa: F401  (se reexporta para la evidencia de busqueda.py)

NOMBRES_SPLIT = ("train", "validacion", "prueba")
OPTIMIZADORES = ("adamw", "sgd")


@dataclass
class Imagenes:
    """Train y validación en memoria como uint8 (N, 3, H, W) con sus etiquetas (índice en ``clases``). Sin prueba."""
    x_train: torch.Tensor
    y_train: torch.Tensor
    x_val: torch.Tensor
    y_val: torch.Tensor
    ids_train: list[str]
    ids_val: list[str]
    clases: list[str]
    indice: pd.DataFrame            # el índice COMPLETO (solo metadatos: para la huella de la partición, sin imágenes de prueba)


# --------------------------------------------------------------------------- D1: carga (sin prueba)
def _leer_indice(cfg: dict) -> pd.DataFrame:
    ent = cfg["entrada"]
    indice = pd.read_csv(Path(ent["carpeta"]) / ent["indice"], dtype=str, keep_default_na=False)
    esperados = [ent["splits"][k] for k in NOMBRES_SPLIT]
    fuera = sorted(set(indice["split"]) - set(esperados))
    if fuera:
        raise ValueError(f"filas con split fuera de {esperados}: {fuera} (¿falta correr la partición de JO-3?)")
    return indice


def _cargar_uint8(carpeta: Path, archivos: list[str], lado: int) -> torch.Tensor:
    """Imágenes RGB (lado × lado) como uint8 (N, 3, lado, lado); reserva el arreglo completo para no duplicar memoria."""
    salida = np.empty((len(archivos), 3, lado, lado), dtype=np.uint8)
    for k, archivo in enumerate(archivos):
        with Image.open(carpeta / archivo) as img:
            pix = np.asarray(img.convert("RGB"), dtype=np.uint8)
        if pix.shape != (lado, lado, 3):
            raise ValueError(f"{archivo} mide {pix.shape[1]}×{pix.shape[0]} y la config pide entrada.tamano = {lado}")
        salida[k] = pix.transpose(2, 0, 1)
    return torch.from_numpy(salida)


def cargar_imagenes(cfg: dict) -> Imagenes:
    """Lee solo las imágenes de train y validación (D1, D7). Falla si falta una clase en train o un split está vacío."""
    ent = cfg["entrada"]
    carpeta, clases, lado = Path(ent["carpeta"]), list(ent["clases"]), int(ent["tamano"])
    indice = _leer_indice(cfg)
    desconocidas = sorted(set(indice["clase"]) - set(clases))
    if desconocidas:
        raise ValueError(f"clases del índice que no están en la config: {desconocidas}")
    partes = {}
    for nombre in ("train", "validacion"):
        filas = indice[indice["split"] == ent["splits"][nombre]]
        if filas.empty:
            raise ValueError(f"el split {ent['splits'][nombre]!r} está vacío")
        partes[nombre] = (filas["id"].tolist(), torch.from_numpy(np.array([clases.index(c) for c in filas["clase"]], dtype=np.int64)),
                          _cargar_uint8(carpeta, filas["archivo"].tolist(), lado))
    ausentes = sorted(set(range(len(clases))) - set(partes["train"][1].tolist()))
    if ausentes:
        raise ValueError(f"train no contiene las clases {[clases[i] for i in ausentes]}")
    return Imagenes(partes["train"][2], partes["train"][1], partes["validacion"][2], partes["validacion"][1],
                    partes["train"][0], partes["validacion"][0], clases, indice)


# --------------------------------------------------------------------------- D5: pérdida y optimizador
def crear_perdida() -> nn.CrossEntropyLoss:
    """Entropía cruzada que recibe LOGITS (aplica log-softmax por dentro); sin pesos por clase (razón de balance 1,42)."""
    return nn.CrossEntropyLoss()


def crear_optimizador(red: nn.Module, hp: dict, cfg: dict) -> torch.optim.Optimizer:
    """AdamW o SGD (momento ``entrenamiento.momento_sgd``) sobre lo entrenable. Con ``factor_lr_cabeza`` en ``hp`` (ajuste fino)
    la lineal usa lr = factor × lr de la base; ``weight_decay`` es el mismo en todos los grupos."""
    lr, wd = float(hp["lr"]), float(hp["weight_decay"])
    entrenables = [p for p in red.parameters() if p.requires_grad]
    if "factor_lr_cabeza" in hp:
        cabeza = list(red.lineal.parameters())
        ids = {id(p) for p in cabeza}
        grupos = [{"params": [p for p in entrenables if id(p) not in ids], "lr": lr},
                  {"params": cabeza, "lr": lr * float(hp["factor_lr_cabeza"])}]
    else:
        grupos = [{"params": entrenables, "lr": lr}]
    if hp["optimizador"] == "adamw":
        return torch.optim.AdamW(grupos, lr=lr, weight_decay=wd)
    if hp["optimizador"] == "sgd":
        return torch.optim.SGD(grupos, lr=lr, momentum=float(cfg["entrenamiento"]["momento_sgd"]), weight_decay=wd)
    raise ValueError(f"optimizador {hp['optimizador']!r} desconocido; opciones: {list(OPTIMIZADORES)}")


# --------------------------------------------------------------------------- evaluación (sin aumento)
def evaluar(red: nn.Module, x_uint8: torch.Tensor, y: torch.Tensor, cfg: dict, dispositivo: torch.device) -> dict:
    """Pérdida media, F1 macro y exactitud sobre (x, y) SIN aumento (solo normalización); la red queda en modo evaluación."""
    ent, e = cfg["entrada"], cfg["entrenamiento"]
    amp = bool(e["amp"]) and dispositivo.type == "cuda"
    perdida = crear_perdida()
    red.to(dispositivo).eval()
    suma, predicciones = 0.0, []
    with torch.no_grad():
        for ini in range(0, len(x_uint8), int(e["lote_evaluacion"])):
            x = aumentos.preparar_lote(x_uint8[ini:ini + int(e["lote_evaluacion"])].to(dispositivo), ent["media"], ent["desviacion"], None)
            objetivo = y[ini:ini + len(x)].to(dispositivo)
            with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
                logits = red(x)
            suma += float(perdida(logits.float(), objetivo)) * len(x)
            predicciones.append(logits.argmax(dim=1).cpu())
    pred = torch.cat(predicciones).numpy()
    verdad = y.numpy()
    return {"perdida": suma / len(x_uint8),
            "f1_macro": float(f1_score(verdad, pred, labels=list(range(len(cfg["entrada"]["clases"]))), average="macro", zero_division=0)),
            "exactitud": float(accuracy_score(verdad, pred))}


# --------------------------------------------------------------------------- bucle
def entrenar(red: nn.Module, imagenes: Imagenes, hp: dict, cfg: dict, dispositivo: torch.device) -> dict:
    """Entrena con train y para por F1 macro de validación. Devuelve las métricas de validación de la época elegida
    (``f1_macro_validacion``, ``exactitud_validacion``), ``epoca_parada``, ``epocas_corridas``, las curvas por época, los
    tiempos y la memoria máxima de la GPU (MB; None en CPU)."""
    ent, e = cfg["entrada"], cfg["entrenamiento"]
    amp = bool(e["amp"]) and dispositivo.type == "cuda"
    red.to(dispositivo)
    perdida = crear_perdida()
    optimizador = crear_optimizador(red, hp, cfg)
    escalador = torch.amp.GradScaler("cuda", enabled=amp)
    aumento = aumentos.resolver(hp["aumento"], cfg["aumentos"])
    relleno = cfg["aumentos"]["relleno"]
    n, lote = len(imagenes.x_train), int(hp["lote"])
    curvas = {"perdida_train": [], "perdida_val": [], "f1_macro_val": [], "exactitud_val": []}
    mejor, mejor_epoca, sin_mejora = None, 0, 0
    if dispositivo.type == "cuda":
        torch.cuda.reset_peak_memory_stats(dispositivo)
    t0 = time.perf_counter()
    for epoca in range(1, int(e["epocas_max"]) + 1):
        red.train()
        orden = torch.randperm(n)
        suma, vistos = 0.0, 0
        for ini in range(0, n, lote):
            idx = orden[ini:ini + lote]
            if len(idx) < 2:                                      # BatchNorm no entrena con una sola imagen
                continue
            x = aumentos.preparar_lote(imagenes.x_train[idx].to(dispositivo), ent["media"], ent["desviacion"], aumento, relleno)
            y = imagenes.y_train[idx].to(dispositivo)
            with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
                logits = red(x)
            error = perdida(logits.float(), y)
            optimizador.zero_grad(set_to_none=True)
            escalador.scale(error).backward()
            escalador.step(optimizador)
            escalador.update()
            suma += float(error.detach()) * len(idx)
            vistos += len(idx)
        val = evaluar(red, imagenes.x_val, imagenes.y_val, cfg, dispositivo)
        curvas["perdida_train"].append(suma / vistos)
        curvas["perdida_val"].append(val["perdida"])
        curvas["f1_macro_val"].append(val["f1_macro"])
        curvas["exactitud_val"].append(val["exactitud"])
        if mejor is None or val["f1_macro"] > mejor["f1_macro"]:
            mejor, mejor_epoca, sin_mejora = val, epoca, 0
        else:
            sin_mejora += 1
            if sin_mejora >= int(e["paciencia"]):
                break
    segundos = time.perf_counter() - t0
    corridas = len(curvas["perdida_train"])
    memoria = float(torch.cuda.max_memory_allocated(dispositivo)) / 2 ** 20 if dispositivo.type == "cuda" else None
    return {"f1_macro_validacion": mejor["f1_macro"], "exactitud_validacion": mejor["exactitud"], "epoca_parada": mejor_epoca,
            "epocas_corridas": corridas, "curvas": {**curvas, "epoca_parada": mejor_epoca},
            "tiempo_s": segundos, "tiempo_por_epoca_s": segundos / corridas, "memoria_max_cuda_mb": memoria}
