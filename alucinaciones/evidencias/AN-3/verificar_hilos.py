"""¿«Mismo cfg, serie y semilla ⇒ mismo pronóstico bit a bit en CPU»? Curva de 3 épocas de la MLP y la GRU con 1 y 8 hilos."""
import sys
sys.path.insert(0, ".")
import pandas as pd
import torch
from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev, redes

base = load_config("configs/m1/base.yaml")
iguales = True
for tipo in (["modelo.tipo=mlp"], ["modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=32"]):
    cfg = apply_overrides(base, [*tipo, "entrenamiento.max_epocas=3"])
    serie, cal = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
    perdidas = []
    for hilos in (1, 8):
        torch.set_num_threads(hilos)
        perdidas.append(redes.curva_de_aprendizaje(cfg, serie, cal, ev.construir_particion(cfg), 2026)["perdida_val"])
        print(tipo[0], hilos, "hilo(s):", [f"{p:.17g}" for p in perdidas[-1]])
    iguales = iguales and perdidas[0] == perdidas[1]
print("-> no depende de los hilos" if iguales else "-> DEFECTO: el resultado depende del número de hilos")
