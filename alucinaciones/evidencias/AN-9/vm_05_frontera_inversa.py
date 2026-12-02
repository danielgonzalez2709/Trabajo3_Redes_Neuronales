"""AN-9: puntos de la regresión contra la frontera de cada semilla de la GRU (interpolación lineal en sobrantes,
sin extrapolar). Cuenta semillas en que la GRU queda por debajo (menos sin atender con los mismos sobrantes)."""
import numpy as np, pandas as pd
R = "results/data/m1/valor_pronostico/"
tab = pd.read_csv(R + "tabla.csv"); sem = pd.read_csv(R + "semillas.csv")
reg = tab[(tab.modelo == "regresion_calendario") & (tab.ambito == "total")].set_index("opcion")
g = sem[sem.modelo == "red_gru"]; ops = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]
for o in ops:
    n_rango = n_debajo = 0
    for i in range(30):
        x = g[g.run_id == i].sort_values("sobrantes")
        s, b = x.sobrantes.to_numpy(float), x.sin_atender_B.to_numpy(float)
        sr = reg.loc[o, "sobrantes"]
        if s.min() <= sr <= s.max():
            n_rango += 1; n_debajo += np.interp(sr, s, b) < reg.loc[o, "sin_atender_B"]
    print(f"regresión {o}: dentro del rango {n_rango}/30, GRU por debajo {n_debajo}/30")
