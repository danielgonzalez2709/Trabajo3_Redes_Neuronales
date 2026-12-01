"""Auditor AN-3, 2.ª vuelta: fragilidad de «la tramposa elige otra época» (R9) según semilla, lr y número de épocas, y versiones alternativas.
Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_6_r9.py"""
import os, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(RAIZ), str(RAIZ / "tests"), str(RAIZ / "scripts")]; os.chdir(RAIZ)
import numpy as np, pandas as pd, torch
torch.set_num_threads(1)
import test_fuga_m1 as tf
rd, P, ev = tf.rd, tf.PARTICION, tf.ev
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")
F = pd.to_datetime(S["fecha"]) > pd.Timestamp(tf.FIN_PARADA)
def escalada(k):
    def f(s, filas):
        s = s.copy(); s.loc[filas, "pasajeros"] = (s.loc[filas, "pasajeros"] * k).round().astype(int); return s
    f.__name__ = f"x{k}"; return f
PERT = [tf.por_mil, tf.aleatoria, escalada(0.3), escalada(3)]
def cfg(lr, n): return tf.apply_overrides(tf.CFG_RED, [f"entrenamiento.max_epocas={n}", f"entrenamiento.paciencia={n}", f"entrenamiento.lr={lr}"])
def curva(c, s, sem): return rd.curva_de_aprendizaje(c, s, C, P, sem)
for lr, n in ((0.03, 4), (0.01, 4), (0.01, 8), (0.03, 12), (0.03, 25)):
    filas = {q.__name__: [] for q in PERT}; tr = []
    for sem in range(2026, 2031):
        b = curva(cfg(lr, n), S, sem)
        for q in PERT:
            a = curva(cfg(lr, n), q(S, F), sem)
            filas[q.__name__].append((b["mejor_epoca"], a["mejor_epoca"])); tr.append(a["perdida_train"][:1] == b["perdida_train"][:1] and a["perdida_val"] != b["perdida_val"])
    print(f"lr={lr} max_epocas={n}: " + " | ".join(f"{k}: {sum(x != y for x, y in v)}/5 {v}" for k, v in filas.items()) + f" || mismo train y distinta perdida_val: {sum(tr)}/{len(tr)}", flush=True)
print("\nPropuesta robusta: la tramposa restaura los pesos de la época elegida, pero el pronóstico depende también de perdida_val: basta comparar perdida_val y forzar el argmin")
# Versión robusta: se sustituye el resumen de la curva por un futuro que fuerza el argmin: pesos EMA entre épocas ponderados por perdida_val (continua)
class RedQuePromediaPorValidacion(rd.RedM1):
    """Rompe R9 de forma CONTINUA: escala log_escala con perdida_val (todo lo que dependa de validación mueve el pronóstico)."""
    def ajustar(self, serie, calendario):
        v = rd.curva_de_aprendizaje(self.cfg, serie, calendario, P, self.semilla)["perdida_val"]
        super().ajustar(serie, calendario)
        self.red.media_log_escala.add_(float(v[0]) * 1e-3)
for sem in range(2026, 2031):
    r = [tf.cambia(lambda fin: RedQuePromediaPorValidacion(cfg(0.01, 1), fin, 2, sem), tf.FIN_PARADA, S, C, tf.FIN_PARADA, q) for q in (tf.por_mil, tf.aleatoria)]
    print("tramposa continua, semilla", sem, "detectada:", r)
