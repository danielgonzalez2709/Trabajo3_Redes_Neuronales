"""AN-9: razón de costo medio GRU/regresión en r ∈ [0,15; 0,25] con dos lecturas: (a) opción más barata de cada semilla;
(b) opción más barata de la curva media (fija para todas las semillas). Ejecutar desde la raíz."""
import numpy as np, pandas as pd
R = "results/data/m1/valor_pronostico/"
tab = pd.read_csv(R + "tabla.csv"); sem = pd.read_csv(R + "semillas.csv")
reg = tab[(tab.modelo == "regresion_calendario") & (tab.ambito == "total")].set_index("opcion")
g = sem[sem.modelo == "red_gru"]; ops = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]
gm = g.groupby("opcion")[["sin_atender_B", "sobrantes"]].mean()
rs = np.linspace(0.15, 0.25, 1001); a, b = [], []
for r in rs:
    cr = min(r * reg.loc[o, "sin_atender_B"] + reg.loc[o, "sobrantes"] for o in ops)
    cb = min(r * gm.loc[o, "sin_atender_B"] + gm.loc[o, "sobrantes"] for o in ops)
    ca = np.mean([min(r * x.loc[o, "sin_atender_B"] + x.loc[o, "sobrantes"] for o in ops) for _, x in ((i, g[g.run_id == i].set_index("opcion")) for i in range(30))]) if abs(r*1000 % 10) < 1e-9 else np.nan
    a.append(ca / cr); b.append(cb / cr)
a = np.array(a); b = np.array(b)
print("(a) mejor opción por semilla: min %.4f max %.4f" % (np.nanmin(a), np.nanmax(a)))
print("(b) opción fija de la media:  min %.4f max %.4f ; en r=0,215 %.4f ; r del máximo %.4f" % (b.min(), b.max(), b[np.argmin(abs(rs-0.215))], rs[b.argmax()]))
