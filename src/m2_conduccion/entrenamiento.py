"""M2 — carga de imágenes y bucle de entrenamiento de JO-5 (docs/spec/partes/jose.md §3.3, D1, D5, D6, D7 y D8).

Formulación del bucle (una época):
  1. orden aleatorio de las imágenes de TRAIN (``torch.randperm``, semilla fijada por ``seeds.fijar_semillas``);
  2. por lote: uint8 → dispositivo → aumento (solo aquí, D4) → normalización → logits = red(x);
     L = CrossEntropyLoss(logits, y) = −(1/B) Σ_i log softmax(logits_i)[y_i]   (sobre LOGITS, sin softmax previo; sin pesos por clase, D5);
     paso del optimizador (AdamW o SGD con momento; en el ajuste fino la cabeza usa lr = factor × lr de la base);
     un lote de una sola imagen se omite (BatchNorm no puede entrenar con una);
  3. validación sin aumento: pérdida, F1 macro y exactitud; **parada temprana**: se guarda la época con mayor F1 macro de
     validación (``epoca_parada``, contada desde 1; empate → la primera) y se corta tras ``paciencia`` épocas sin superarla.
     De esa época se guarda una copia en CPU de los pesos (``estado_mejor``) y, con ``restaurar_mejor``, se cargan al terminar
     (JO-6 reentrena con 30 semillas y los necesita; la búsqueda no los guarda en disco).

Dónde podría colarse una fuga: ``cargar_imagenes`` lee SOLO las filas train y validación (la prueba no se abre ni se carga, D7);
los pesos se ajustan con train; validación solo elige la época y los hiperparámetros.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import accuracy_score, f1_score
from torch import nn

from src.comun import seeds
from src.m2_conduccion import aumentos, duplicados, referencia

NOMBRES_SPLIT = ("train", "validacion", "prueba")
OPTIMIZADORES = ("adamw", "sgd")


class Particion(NamedTuple):
    """Un split cargado: ids, etiquetas (índice en las clases de la config) e imágenes uint8 (N, 3, H, W)."""
    ids: list[str]
    etiquetas: torch.Tensor
    imagenes: torch.Tensor
    archivos: list[str]


@dataclass
class Imagenes:
    """Train y validación en memoria como uint8 (N, 3, H, W) con sus etiquetas. Sin prueba."""
    x_train: torch.Tensor
    y_train: torch.Tensor
    x_val: torch.Tensor
    y_val: torch.Tensor
    ids_train: list[str]
    ids_val: list[str]
    indice: pd.DataFrame            # el índice COMPLETO (solo metadatos: para la huella de la partición, sin imágenes de prueba)
    huella_imagenes: str            # SHA-256 de los bytes de las imágenes REALMENTE cargadas (train y luego validación)


def amp_activo(cfg: dict, dispositivo: torch.device) -> bool:
    """AMP (fp16) solo si la config lo pide Y el dispositivo es CUDA (D8)."""
    return bool(cfg["entrenamiento"]["amp"]) and dispositivo.type == "cuda"


# --------------------------------------------------------------------------- D1: carga (sin prueba)
def validar_splits(cfg: dict, indice: pd.DataFrame) -> None:
    ent = cfg["entrada"]
    esperados = [ent["splits"][k] for k in NOMBRES_SPLIT]
    fuera = sorted(set(indice["split"]) - set(esperados))
    if fuera:
        raise ValueError(f"filas con split fuera de {esperados}: {fuera} (¿falta correr la partición de JO-3?)")


def submuestrear(filas: pd.DataFrame, clases: list[str], max_por_clase: int | None, rng: np.random.Generator) -> pd.DataFrame:
    """Hasta ``max_por_clase`` filas por clase, elegidas al azar con ``rng`` y devueltas en su orden original; None = todas.
    Se aplica ANTES de leer ningún archivo (solo demo en CPU; la búsqueda real usa None)."""
    if max_por_clase is None:
        return filas
    if isinstance(max_por_clase, bool) or not isinstance(max_por_clase, int) or max_por_clase < 1:
        raise ValueError(f"entrada.max_por_clase debe ser null o un entero >= 1; se recibió {max_por_clase!r}")
    elegidas = []
    for clase in clases:
        posiciones = np.flatnonzero((filas["clase"] == clase).to_numpy())
        if len(posiciones) > max_por_clase:
            posiciones = np.sort(rng.choice(posiciones, size=max_por_clase, replace=False))
        elegidas.extend(posiciones.tolist())
    return filas.iloc[sorted(elegidas)]


def cargar_uint8(carpeta: Path, archivos: list[str], lado: int) -> torch.Tensor:
    """Imágenes RGB (lado × lado) como uint8 (N, 3, lado, lado); reserva el arreglo completo para no duplicar memoria."""
    salida = np.empty((len(archivos), 3, lado, lado), dtype=np.uint8)
    for k, archivo in enumerate(archivos):
        with Image.open(carpeta / archivo) as img:
            pixeles = np.asarray(img.convert("RGB"), dtype=np.uint8)
        if pixeles.shape != (lado, lado, 3):
            raise ValueError(f"{archivo} mide {pixeles.shape[1]}×{pixeles.shape[0]} y la config pide entrada.tamano = {lado}")
        salida[k] = pixeles.transpose(2, 0, 1)
    return torch.from_numpy(salida)


def _cargar_split(cfg: dict, indice: pd.DataFrame, nombre: str, rng: np.random.Generator) -> Particion:
    ent = cfg["entrada"]
    clases = list(ent["clases"])
    filas = indice[indice["split"] == ent["splits"][nombre]]
    if filas.empty:
        raise ValueError(f"el split {ent['splits'][nombre]!r} está vacío")
    filas = submuestrear(filas, clases, ent["max_por_clase"], rng)
    etiquetas = torch.tensor([clases.index(c) for c in filas["clase"]], dtype=torch.int64)
    archivos = filas["archivo"].tolist()
    return Particion(ids=filas["id"].tolist(), etiquetas=etiquetas,
                     imagenes=cargar_uint8(Path(ent["carpeta"]), archivos, int(ent["tamano"])), archivos=archivos)


def cargar_imagenes(cfg: dict) -> Imagenes:
    """Lee solo las imágenes de train y validación (D1, D7), tras el submuestreo opcional. Falla si falta una clase en train
    o un split está vacío."""
    ent = cfg["entrada"]
    clases = list(ent["clases"])
    indice = referencia.leer_indice(ent)
    validar_splits(cfg, indice)
    desconocidas = sorted(set(indice["clase"]) - set(clases))
    if desconocidas:
        raise ValueError(f"clases del índice que no están en la config: {desconocidas}")
    rng = seeds.make_rng(cfg["semillas"]["base_seed"], 0)
    train = _cargar_split(cfg, indice, "train", rng)
    validacion = _cargar_split(cfg, indice, "validacion", rng)
    ausentes = sorted(set(range(len(clases))) - set(train.etiquetas.tolist()))
    if ausentes:
        raise ValueError(f"train no contiene las clases {[clases[i] for i in ausentes]}")
    huella = duplicados.huella_imagenes(Path(ent["carpeta"]), train.archivos + validacion.archivos)
    return Imagenes(x_train=train.imagenes, y_train=train.etiquetas, x_val=validacion.imagenes, y_val=validacion.etiquetas,
                    ids_train=train.ids, ids_val=validacion.ids, indice=indice, huella_imagenes=huella)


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
        ids_cabeza = {id(p) for p in cabeza}
        grupos = [{"params": [p for p in entrenables if id(p) not in ids_cabeza], "lr": lr},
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
    ent, lote = cfg["entrada"], int(cfg["entrenamiento"]["lote_evaluacion"])
    amp = amp_activo(cfg, dispositivo)
    perdida = crear_perdida()
    red.to(dispositivo).eval()
    suma, predicciones = 0.0, []
    with torch.no_grad():
        for ini in range(0, len(x_uint8), lote):
            x = aumentos.preparar_lote(x_uint8[ini:ini + lote].to(dispositivo), ent["media"], ent["desviacion"], None)
            objetivo = y[ini:ini + len(x)].to(dispositivo)
            with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
                logits = red(x)
            suma += float(perdida(logits.float(), objetivo)) * len(x)
            predicciones.append(logits.argmax(dim=1).cpu())
    prediccion = torch.cat(predicciones).numpy()
    return {"perdida": suma / len(x_uint8),
            "f1_macro": float(f1_score(y.numpy(), prediccion, labels=list(range(len(ent["clases"]))), average="macro", zero_division=0)),
            "exactitud": float(accuracy_score(y.numpy(), prediccion))}


# --------------------------------------------------------------------------- bucle
def _copia_en_cpu(red: nn.Module) -> dict:
    return {nombre: tensor.detach().cpu().clone() for nombre, tensor in red.state_dict().items()}


def _epoca_de_entrenamiento(red, imagenes: Imagenes, hp: dict, cfg: dict, dispositivo, perdida, optimizador, escalador, aumento) -> float:
    """Una pasada por train con aumento; devuelve la pérdida media (el acumulado es un tensor: una sola conversión al final)."""
    ent = cfg["entrada"]
    amp = amp_activo(cfg, dispositivo)
    n, lote = len(imagenes.x_train), int(hp["lote"])
    red.train()
    orden = torch.randperm(n)
    suma = torch.zeros((), device=dispositivo)
    vistos = 0
    for ini in range(0, n, lote):
        idx = orden[ini:ini + lote]
        if len(idx) < 2:                                      # BatchNorm no entrena con una sola imagen
            continue
        x = aumentos.preparar_lote(imagenes.x_train[idx].to(dispositivo), ent["media"], ent["desviacion"], aumento,
                                   cfg["aumentos"]["relleno"])
        y = imagenes.y_train[idx].to(dispositivo)
        with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
            logits = red(x)
        error = perdida(logits.float(), y)
        optimizador.zero_grad(set_to_none=True)
        escalador.scale(error).backward()
        escalador.step(optimizador)
        escalador.update()
        suma += error.detach() * len(idx)
        vistos += len(idx)
    return float(suma) / vistos


def entrenar(red: nn.Module, imagenes: Imagenes, hp: dict, cfg: dict, dispositivo: torch.device, restaurar_mejor: bool = False) -> dict:
    """Entrena con train y para por F1 macro de validación. Devuelve las métricas de validación de la época elegida
    (``f1_macro_validacion``, ``exactitud_validacion``), ``epoca_parada``, ``epocas_corridas``, las curvas por época, los
    tiempos, la memoria máxima de la GPU (MB; None en CPU) y ``estado_mejor`` (``state_dict`` de la mejor época, en CPU).
    Con ``restaurar_mejor`` la red queda con esos pesos."""
    e = cfg["entrenamiento"]
    red.to(dispositivo)
    perdida = crear_perdida()
    optimizador = crear_optimizador(red, hp, cfg)
    escalador = torch.amp.GradScaler("cuda", enabled=amp_activo(cfg, dispositivo))
    aumento = aumentos.resolver(hp["aumento"], cfg["aumentos"])
    curvas = {"perdida_train": [], "perdida_val": [], "f1_macro_val": [], "exactitud_val": []}
    mejor, mejor_epoca, estado_mejor, sin_mejora = None, 0, None, 0
    if dispositivo.type == "cuda":
        torch.cuda.reset_peak_memory_stats(dispositivo)
    t0 = time.perf_counter()
    for epoca in range(1, int(e["epocas_max"]) + 1):
        curvas["perdida_train"].append(
            _epoca_de_entrenamiento(red, imagenes, hp, cfg, dispositivo, perdida, optimizador, escalador, aumento))
        val = evaluar(red, imagenes.x_val, imagenes.y_val, cfg, dispositivo)
        curvas["perdida_val"].append(val["perdida"])
        curvas["f1_macro_val"].append(val["f1_macro"])
        curvas["exactitud_val"].append(val["exactitud"])
        if mejor is None or val["f1_macro"] > mejor["f1_macro"]:
            mejor, mejor_epoca, sin_mejora = val, epoca, 0
            estado_mejor = _copia_en_cpu(red)
        else:
            sin_mejora += 1
            if sin_mejora >= int(e["paciencia"]):
                break
    segundos = time.perf_counter() - t0
    if restaurar_mejor:
        red.load_state_dict(estado_mejor)
    corridas = len(curvas["perdida_train"])
    memoria = float(torch.cuda.max_memory_allocated(dispositivo)) / 2 ** 20 if dispositivo.type == "cuda" else None
    return {"f1_macro_validacion": mejor["f1_macro"], "exactitud_validacion": mejor["exactitud"], "epoca_parada": mejor_epoca,
            "epocas_corridas": corridas, "curvas": {**curvas, "epoca_parada": mejor_epoca}, "estado_mejor": estado_mejor,
            "tiempo_s": segundos, "tiempo_por_epoca_s": segundos / corridas, "memoria_max_cuda_mb": memoria}
