"""Auditor AN-3, 2.ª vuelta: 20 semillas para tres configuraciones candidatas de CFG_RED_CURVA. Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_6_r9_20semillas.py"""
import os, sys, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(RAIZ), str(RAIZ / "tests"), str(RAIZ / "scripts")]; os.chdir(RAIZ)
import pandas as pd, torch
torch.set_num_threads(1)
import test_fuga_m1 as tf
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")
F = pd.to_datetime(S["fecha"]) > pd.Timestamp(tf.FIN_PARADA)
for lr, n in [(float(a), int(b)) for a, b in (x.split(":") for x in sys.argv[1:] or ("0.01:4", "0.01:8", "0.03:25"))]:
    c = tf.apply_overrides(tf.CFG_RED, [f"entrenamiento.max_epocas={n}", f"entrenamiento.paciencia={n}", f"entrenamiento.lr={lr}"]); r = {}; t = time.time()
    for sem in range(2026, 2046):
        b = tf.rd.curva_de_aprendizaje(c, S, C, tf.PARTICION, sem)["mejor_epoca"]
        for q in (tf.por_mil, tf.aleatoria):
            r.setdefault(q.__name__, []).append((b, tf.rd.curva_de_aprendizaje(c, q(S, F), C, tf.PARTICION, sem)["mejor_epoca"]))
    print(f"lr={lr} max_epocas={n}: " + " | ".join(f"{k}: {sum(x != y for x, y in v)}/20, separación mínima {min(abs(x - y) for x, y in v)}, semilla 2026 {v[0]}" for k, v in r.items()) + f" | {(time.time() - t) / 60:.2f} s por curva", flush=True)
