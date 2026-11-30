"""CA-10 cazador: dos afirmaciones sobre la MSTL de eda.descomposicion, contrastadas con ruido blanco.
(a) «con ruido blanco y sin ciclo anual, la fuerza anual da ~0,4» (comentario de src/m1_demanda/eda.py, citado en el blog 03:376).
(b) «el componente anual se estima como periódico» (blog 03:361-362 y pies de figura 03:396, 03:402).
Reproduce la llamada de eda.descomposicion: periodos (7, 365), windows (11, 100001), iterate=2, seasonal_deg=0, robust=True.
Serie: ruido blanco gaussiano N(8, 0,2^2) de 944 días (sin ciclo anual ni semanal). Semillas 0..19. Se repite con robust=False.
También mide la periodicidad del componente anual guardado en results/data/m1/eda/descomposicion.parquet."""
from pathlib import Path
import warnings
import numpy as np, pandas as pd
from statsmodels.tsa.seasonal import MSTL
import statsmodels
warnings.filterwarnings("ignore")
R = Path(__file__).resolve().parents[3]

def fuerza(c, r):
    return max(0.0, 1 - np.var(r) / np.var(c + r))

def no_periodico(a):
    return float(np.abs(a[:-365] - a[365:]).max())

print("statsmodels", statsmodels.__version__)
for robust in (True, False):
    fa, fs, np_ = [], [], []
    for seed in range(20):
        rng = np.random.default_rng(seed)
        y = pd.Series(rng.normal(8.0, 0.2, 944), index=pd.date_range("2021-06-01", periods=944, freq="D"))
        res = MSTL(y, periods=[7, 365], windows=[11, 100001], iterate=2,
                   stl_kwargs={"robust": robust, "seasonal_deg": 0}).fit()
        r = np.asarray(res.resid); a = res.seasonal["seasonal_365"].to_numpy()
        fa.append(fuerza(a, r)); fs.append(fuerza(res.seasonal["seasonal_7"].to_numpy(), r)); np_.append(no_periodico(a))
    fa, fs, np_ = map(np.array, (fa, fs, np_))
    print(f"robust={robust}: fuerza anual media {fa.mean():.3f} [min {fa.min():.3f}, max {fa.max():.3f}]; "
          f"fuerza semanal media {fs.mean():.3f}; semillas con anual NO periódico (max|a(t)-a(t+365)|>1e-9): "
          f"{int((np_ > 1e-9).sum())}/20")

print("\nComponente anual guardado (results/data/m1/eda/descomposicion.parquet), max|a(t) - a(t+365)| en log1p:")
d = pd.read_parquet(R / "results/data/m1/eda/descomposicion.parquet")
for ruta, g in d.groupby("ruta_id"):
    a = g.sort_values("fecha").anual.to_numpy()
    print(f"  {ruta}: {no_periodico(a):.3f}  (desv. est. del componente {a.std():.3f}; anómalos en ventana: ver descomposicion_resumen.csv)")

print("\nDías donde el componente anual se aparta de su valor un año antes/después (|dif| > 0,05) y efecto en la fuerza anual:")
for ruta, g in d.groupby("ruta_id"):
    g = g.sort_values("fecha").reset_index(drop=True); a = g.anual.to_numpy(); r = g.residuo.to_numpy()
    dif = np.abs(a[:-365] - a[365:])
    idx = sorted(set(np.r_[np.where(dif > 0.05)[0], np.where(dif > 0.05)[0] + 365]))
    malos = [i for i in idx if abs(a[i] - np.median(a[[j for j in (i - 365, i + 365) if 0 <= j < len(a)]])) > 0.05] if idx else []
    mask = np.ones(len(a), bool); mask[malos] = False
    print(f"  {ruta}: días apartados {[str(g.fecha[i].date()) for i in malos]}; fuerza anual {fuerza(a, r):.3f}"
          f" -> sin esos días {fuerza(a[mask], r[mask]):.3f}")
