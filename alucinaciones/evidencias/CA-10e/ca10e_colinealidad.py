"""CA-10e verificación independiente: re-ajusta la regresión con calendario (Ridge alpha=1, forma cerrada en numpy, sin
importar veredictos.py ni referencia.py) con fechas <= fin_entrenamiento y compara con veredictos.json."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, yaml

R = Path("/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales")
cfg = yaml.safe_load(open(R / "configs/m1/referencia.yaml"))
ini, fin = pd.Timestamp(cfg["datos"]["inicio_entrenamiento"]), pd.Timestamp(cfg["datos"]["fin_entrenamiento"])
alpha = cfg["regresion_calendario"]["alpha"]; H = 30
s = pd.read_parquet(R / cfg["datos"]["diaria"])
cal = pd.read_parquet(R / cfg["datos"]["calendario"]); cal["fecha"] = pd.to_datetime(cal["fecha"]); cal = cal.set_index("fecha")
s["fecha"] = pd.to_datetime(s["fecha"]); s = s[s.fecha >= ini].copy()
s["y"] = s["pasajeros"].astype(float); s.loc[s["sin_registro"].astype(bool), "y"] = np.nan
eje = pd.date_range(ini, s.fecha.max())
nfin = (fin - ini).days
BASE = ["festivo", "puente", "semana_santa", "jueves_viernes_santo", "fin_de_anio"]
ver = {v["id"]: v for v in json.load(open(R / "results/data/m1/eda/veredictos.json"))["veredictos"]}
coefs = {}; DIS = {}
corrs = {}
for r, g in s.groupby("ruta_id"):
    v = g.set_index("fecha")["y"].reindex(eje).to_numpy()[: nfin + 1]
    lv = np.log1p(v)
    filas = []
    for t0 in range(27, nfin):
        mc = np.nanmean(lv[max(0, t0 - 6): t0 + 1]) if np.isfinite(lv[max(0, t0 - 6): t0 + 1]).any() else np.nan
        ml = np.nanmean(lv[max(0, t0 - 27): t0 + 1]) if np.isfinite(lv[max(0, t0 - 27): t0 + 1]).any() else np.nan
        for h in range(1, H + 1):
            T = t0 + h
            if T > nfin: break
            k = -(-h // 7)
            idx = [T - 7 * k - 7 * j for j in range(4)]
            vals = [lv[i] for i in idx if i >= 0]
            md = np.nanmean(vals) if np.isfinite(vals).any() else np.nan
            fT = ini + pd.Timedelta(days=T); fo = ini + pd.Timedelta(days=t0)
            dow = fT.day_of_week
            c = cal.loc[fT]
            vac_col = "vacaciones_escolares_" + r.split("-")[0]
            vac = c[vac_col]
            vac = np.nan if pd.isna(vac) else float(vac)
            cd = c[vac_col + "_conocible_desde"]
            if pd.notna(cd) and cd > fo: vac = 0.0
            x = [mc, ml, md] + [float(dow == d) for d in range(1, 7)] + [float(c[b]) for b in BASE] + [vac, h / H]
            filas.append((x, lv[T], fT))
    X = np.array([f[0] for f in filas]); z = np.array([f[1] for f in filas])
    ok = np.isfinite(X).all(1) & np.isfinite(z); X, z = X[ok], z[ok]
    Xm, zm = X.mean(0), z.mean()
    Xc, zc = X - Xm, z - zm
    b = np.linalg.solve(Xc.T @ Xc + alpha * np.eye(X.shape[1]), Xc.T @ zc)
    names = ["m_corta", "m_larga", "m_dia"] + [f"dia_{d}" for d in range(1, 7)] + BASE + ["vac", "h"]
    coefs[r] = dict(zip(names, b)); DIS[r] = (X, z, names)
    # correlaciones de las columnas de calendario en las fechas objetivo de train (únicas)
    fechas = pd.date_range(ini, fin)
    cc = cal.loc[fechas, BASE + [vac_col]].astype(float)
    cc.columns = BASE + ["vac"]
    corrs[r] = cc.corr()
    # correlación en la matriz de diseño (filas repetidas por h), incluyendo m_dia
    corrs[r + " (diseño)"] = pd.DataFrame(X, columns=names)[["m_dia", "festivo", "puente", "fin_de_anio", "vac", "semana_santa", "jueves_viernes_santo"]].corr()

print("== coeficientes independientes vs veredictos.json (max |dif|)")
mapa = {"H-M1-3": "vac", "H-M1-4": "semana_santa", "H-M1-5": "fin_de_anio"}
maxd = 0
for r, c in coefs.items():
    pares = [("festivo", ver["H-M1-2"]["b_modelado"]["variables"]["festivo"]["coeficientes"][r]),
             ("puente", ver["H-M1-2"]["b_modelado"]["variables"]["puente"]["coeficientes"][r])]
    pares += [(mapa[h], ver[h]["b_modelado"]["coeficientes"][r]) for h in mapa]
    pares += [("jueves_viernes_santo", ver["H-M1-4"]["b_modelado"]["jueves_viernes_santo_contexto"][r])]
    e = [0.0] + [c[f"dia_{d}"] for d in range(1, 7)]
    rz = np.exp(max(e) - min(e))
    print(r, " ".join(f"{n}={c[n]:+.4f}(json {j:+.4f})" for n, j in pares),
          f"| dias={[round(x,3) for x in e]} razon={rz:.3f} (json {ver['H-M1-1']['b_modelado']['por_ruta'][r]['razon_efectos_dia']}) m_dia={c['m_dia']:.3f}")
    for n, j in pares: maxd = max(maxd, abs(round(c[n], 4) - j))
    print("    SS total jue/vie = ss+jvs =", round(c["semana_santa"] + c["jueves_viernes_santo"], 4), "; resto SS =", round(c["semana_santa"], 4))
print("max |dif| redondeada:", maxd)
print("\n== signos por variable")
for n in ["festivo", "puente", "vac", "semana_santa", "fin_de_anio"]:
    sg = [np.sign(coefs[r][n]) for r in coefs]
    print(n, sg)
print("\n== correlaciones (fechas de train 2021-06-01..fin, sin repetir)")
r0 = "11001-15759"
for r in ["11001-15759", "52001-52356", "11001-76001"]:
    print(r); print(corrs[r].round(3))
print("\n== correlaciones en la matriz de diseño (con m_dia)")
for r in ["11001-15759", "11001-76001"]:
    print(r); print(corrs[r + " (diseño)"].round(3))
# contenciones
fechas = pd.date_range(ini, fin); cc = cal.loc[fechas]
print("\npuente ⊂ festivo:", bool((~cc.puente | cc.festivo).all()), "| n puente", int(cc.puente.sum()), "n festivo", int(cc.festivo.sum()), "puente&festivo", int((cc.puente & cc.festivo).sum()))
print("jvs ⊂ semana_santa:", bool((~cc.jueves_viernes_santo | cc.semana_santa).all()), "jvs&festivo", int((cc.jueves_viernes_santo & cc.festivo).sum()), "n jvs", int(cc.jueves_viernes_santo.sum()))
for k in ["11001", "76001", "15759", "52001", "52356"]:
    vc = cc["vacaciones_escolares_" + k].astype("boolean").fillna(False)
    print(f"fin_de_anio ⊂ vac_{k}:", f"{int((cc.fin_de_anio & vc).sum())}/{int(cc.fin_de_anio.sum())}", "festivo&fin", int((cc.festivo & cc.fin_de_anio).sum()))

print("\n== sensibilidad del signo de fin_de_anio y festivo a quitar columnas colineales (mismo Ridge alpha=1)")
def fit(X, z, keep):
    Xk = X[:, keep]; Xc = Xk - Xk.mean(0); zc = z - z.mean()
    return np.linalg.solve(Xc.T @ Xc + alpha * np.eye(len(keep)), Xc.T @ zc)
for r, (X, z, names) in DIS.items():
    i = {n: k for k, n in enumerate(names)}
    sin_vac = [k for n, k in i.items() if n != "vac"]
    b1 = fit(X, z, sin_vac); f1 = b1[sin_vac.index(i["fin_de_anio"])]
    sin_m = [k for n, k in i.items() if n not in ("m_corta", "m_larga", "m_dia")]
    b2 = fit(X, z, sin_m); f2 = b2[sin_m.index(i["fin_de_anio"])]
    sin_p = [k for n, k in i.items() if n != "puente"]
    b3 = fit(X, z, sin_p); f3 = b3[sin_p.index(i["festivo"])]
    print(f"{r}: fin_de_anio sin vac {f1:+.4f} | fin_de_anio sin m_* {f2:+.4f} | festivo sin puente {f3:+.4f}")
    cm = np.corrcoef(X[:, [i['m_corta'], i['m_larga'], i['m_dia'], i['fin_de_anio']]].T)[-1, :3]
    print("    corr(fin_de_anio, m_corta/m_larga/m_dia) =", np.round(cm, 3))
