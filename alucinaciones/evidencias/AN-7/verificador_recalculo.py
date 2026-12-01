"""verificador-matematico, AN-7: recálculo independiente. NO importa valor_pronostico.py ni llama a dimensionar/flota_por_corredor.
De operacion.py solo usa leer_regresos, calibrar y parametros_desde_config (parámetros). Aritmética de (1)(2)(3)(4) propia, con
`fractions` en el caso fila a fila (lento) y numpy en los totales. Correr desde la raíz de la copia:  python <este archivo>"""
import itertools, json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd, yaml
sys.path.insert(0, ".")
from src.m1_demanda import operacion as op
from src.comun.config import load_config

R = Path("results/data/m1"); S = json.load(open(R / "valor_pronostico/resumen.json")); SUM = json.load(open(R / "summary.json"))
O = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]; REF = "regresion_calendario"
cfg = load_config("configs/m1/operacion.yaml"); d = cfg["datos"]
det, dia = pd.read_parquet(d["detalle"]), pd.read_parquet(d["diaria"]); reg = op.leer_regresos(Path(d["rutas"]))
P = op.parametros_desde_config(cfg, op.calibrar(cfg, det, dia, reg), reg); g = P["globales"]
rutas = sorted(P["por_ruta"])
CAP = {r: sum(w * P["por_clase"][c]["capacidad_pasajeros"] for c, w in P["composicion_clases"][r].items()) for r in rutas}
F = {r: P["por_ruta"][r]["fraccion_demanda_en_origen"] for r in rutas}
RHO = {r: min(1.0, g["ocupacion_objetivo"] * P["por_ruta"][r]["multiplicador_ocupacion"]) for r in rutas}
V = {r: g["horas_operacion_h"] / P["por_ruta"][r]["tiempo_ciclo_h"] for r in rutas}
CORR = {r: tuple(sorted((r, reg[r]))) for r in rutas}
fallos = []
def ok(nombre, cond, extra=""):
    print(("OK   " if cond else "FALLA"), nombre, extra)
    if not cond: fallos.append(nombre)
print("== parámetros"); [print(f"  {r} cap={CAP[r]:.3f} f={F[r]:.4f} rho={RHO[r]:.4f} v={V[r]:.4f}") for r in rutas]

# ---------- (a) bucles puros, fila a fila
def lento(df, op_, origenes):
    sal = {}
    for o in origenes:
        x = df[df.origen == o]; B = A = 0.0; veh = {}
        for _, f in x.iterrows():
            r = f.ruta_id
            k = math.ceil(F[r] * max(f[op_], 0) / (CAP[r] * RHO[r]) - 1e-9); kn = math.ceil(F[r] * f.y / (CAP[r] * RHO[r]) - 1e-9)
            B += max(0.0, F[r] * f.y - k * CAP[r] * RHO[r]); A += max(0.0, F[r] * f.y - k * CAP[r])
            p, n = veh.setdefault((CORR[r], f.fecha), ([], [])); p.append(k); n.append(kn)
        so = fa = vp = 0
        for (c, _), (p, n) in veh.items():
            assert len(p) == 2
            a, b = math.ceil(max(p) / V[c[0]] - 1e-9), math.ceil(max(n) / V[c[0]] - 1e-9)
            so += max(0, a - b); fa += max(0, b - a); vp += a
        sal[o] = np.array([B, A, so, fa, vp])
    return sal
# ---------- (b) vectorizado: (5 métricas) x origen
def leer(p):
    x = pd.read_parquet(p); x["origen"] = pd.to_datetime(x.origen).dt.strftime("%Y-%m-%d"); x["fecha"] = pd.to_datetime(x.fecha)
    return x.sort_values(["origen", "fecha", "ruta_id"], ignore_index=True)
def mets(x, q, porruta=False, c=None):
    """q: array de pronóstico. Filas: origen,fecha,ruta (6 rutas por bloque)."""
    n = len(x) // 6; rr = x.ruta_id.to_numpy().reshape(n, 6); assert (rr == np.array(rutas)).all()
    f, cp, rh = (np.array([D[r] for r in rutas]) for D in (F, CAP, RHO))
    y = x.y.to_numpy(float).reshape(n, 6); q = np.maximum(np.asarray(q, float).reshape(n, 6), 0)
    K, KN = np.ceil(f * q / (cp * rh) - 1e-9), np.ceil(f * y / (cp * rh) - 1e-9)
    B, A = np.maximum(0, f * y - K * cp * rh), np.maximum(0, f * y - K * cp)
    so = np.zeros(n); fa = np.zeros(n); vp = np.zeros(n); vn = np.zeros(n)
    for par in sorted(set(CORR.values())):
        i = [rutas.index(r) for r in par]
        a, b = np.ceil(K[:, i].max(1) / V[par[0]] - 1e-9), np.ceil(KN[:, i].max(1) / V[par[0]] - 1e-9)
        so += np.maximum(0, a - b); fa += np.maximum(0, b - a); vp += a; vn += b
    if porruta: return B.sum(0), A.sum(0), (f * y).sum(0)
    m = np.column_stack([B.sum(1), A.sum(1), so, fa, vp, vn, (f * y).sum(1)])
    return m.reshape(40, -1, 7).sum(1)          # 40 orígenes
DF = {REF: leer(R / f"pred_test_{REF}.parquet"), "ingenuo_estacional": leer(R / "pred_test_ingenuo_estacional.parquet")}
SEM = {red: [leer(R / f"semillas/pred/{red}_seed{k}.parquet") for k in range(30)] for red in ("red_gru", "red_mlp")}
orig = sorted(DF[REF].origen.unique())
ok("40 orígenes, 180 filas por plan, todos viernes", len(orig) == 40 and set(DF[REF].groupby("origen").size()) == {180} and all(pd.Timestamp(o).day_of_week == 4 for o in orig))
rep = DF[REF].groupby(["ruta_id", "fecha"]).size(); print("  veces que aparece una fecha:", dict(Counter(rep)), "fechas", DF[REF].fecha.nunique())
ok("y idéntica en los 62 archivos", all(np.array_equal(x.y, DF[REF].y) for l in SEM.values() for x in l))
ok("semilla 0 == pred_test", all(leer(R / f"pred_test_{m}.parquet")[O].equals(SEM[m][0][O]) for m in SEM))

print("== 1. bucle puro vs vectorizado vs resumen/por_origen.csv (3 orígenes × regresión y GRU semillas 0, 7, 19)")
po = pd.read_csv(R / "valor_pronostico/por_origen.csv"); tres = ["2023-03-03", "2023-08-11", "2023-12-01"]; peor = 0
KPO = ["sin_atender_B", "sin_atender_A", "sobrantes", "faltantes", "vehiculos_dia_plan"]
for nom, x in [(REF, DF[REF])] + [(f"gru{k}", SEM["red_gru"][k]) for k in (0, 7, 19)]:
    for o_ in ("punto", "q0.9"):
        L = lento(x, o_, tres); M = mets(x, x[o_])
        for o in tres:
            peor = max(peor, np.abs(L[o] - M[orig.index(o)][:5]).max())
            if nom in (REF, "gru0"):
                m, fu = (REF, "determinista") if nom == REF else ("red_gru", "semilla_0")
                e = po[(po.modelo == m) & (po.fuente == fu) & (po.opcion == o_) & (po.origen == o)].iloc[0][KPO].to_numpy(float)
                peor = max(peor, np.abs(L[o] - e).max()); print("  ", nom, o_, o, "B %.1f A %.1f sobr %d falt %d veh %d" % tuple(L[o]))
ok("bucle = vectorizado = por_origen.csv", peor < 1e-6, f"máx dif {peor:.1e}")

print("== 2. totales de todo (30 semillas × 2 redes × 5 opciones + referencias)")
T = {m: {o: mets(x, x[o])[None] for o in O} for m, x in DF.items()}
for red in SEM: T[red] = {o: np.stack([mets(x, x[o]) for x in SEM[red]]) for o in O}     # semillas × orígenes × 7
KT = KPO + ["vehiculos_dia_necesarios", "pasajeros_origen_real"]; peor = 0; peorS = 0; sc = pd.read_csv(R / "valor_pronostico/semillas.csv")
for m in T:
    for o in O:
        t = T[m][o].sum(1); fu = "media_30" if m in SEM else "determinista"
        e = np.array([S["totales"][m][fu][o]["total"][k] for k in KT]); peor = max(peor, (np.abs(t.mean(0) - e) / np.maximum(1, np.abs(e))).max())
        if m in SEM:
            z = sc[(sc.modelo == m) & (sc.opcion == o)].sort_values("run_id")[KT].to_numpy(float); peorS = max(peorS, (np.abs(z - t) / np.maximum(1, np.abs(t))).max())
            est = S["semillas"][m]["opciones"][o]
            for i, k in enumerate(KPO): peorS = max(peorS, abs(est[k]["desviacion"] - t[:, i].std(ddof=1)) / max(1, t[:, i].std(ddof=1)))
ok("totales = resumen", peor < 1e-9, f"{peor:.1e}"); ok("semillas.csv y sd ddof=1", peorS < 1e-9, f"{peorS:.1e}")
ok("plan = y ⇒ B=0 (≤1e-5), sobr=falt=0", (mets(DF[REF], DF[REF].y).sum(0)[[0, 2, 3]] <= 1e-5).all())

def pt(m, o, s=None):
    t = T[m][o].sum(1); t = t.mean(0) if s is None else t[s]; return t[2], t[0]          # (sobrantes, B)
print("== 3. r*, envolvente por fuerza bruta de rectas, monotonía")
rst = lambda a, b: (b[0] - a[0]) / (a[1] - b[1])
for m in T: ok(f"r* {m}", abs(rst(pt(m, "punto"), pt(m, "q0.9")) - S["cruces"][m]["media_30" if m in SEM else "determinista"]["punto_a_q0.9"]["r_estrella"]) < 1e-12, f"{rst(pt(m,'punto'), pt(m,'q0.9')):.6f}")
for m in SEM:
    v = np.array([rst(pt(m, "punto", s), pt(m, "q0.9", s)) for s in range(30)]); e = S["semillas"][m]["r_estrella_punto_q0.9"]
    ok(f"r* por semilla {m}", np.allclose(v, e["valores"], rtol=1e-12) and abs(v.mean() - e["media"]) < 1e-12 and abs(v.std(ddof=1) - e["desviacion"]) < 1e-12, f"media {v.mean():.4f} sd {v.std(ddof=1):.4f} min {v.min():.4f} max {v.max():.4f}; r* de la media {rst(pt(m,'punto'), pt(m,'q0.9')):.4f}")
def env(p):                                                                   # todos los cruces; argmin entre cortes
    cortes = sorted({rst(p[a], p[b]) for a, b in itertools.combinations(O, 2) if (p[a][1] != p[b][1]) and rst(p[a], p[b]) > 0})
    lim = [0.0] + cortes + [cortes[-1] * 2 + 1]; out = []
    for lo, hi in zip(lim, lim[1:]):
        r = (lo + hi) / 2; w = min(O, key=lambda o: p[o][0] + r * p[o][1])
        if not out or out[-1][0] != w: out.append([w, lo])
    return out
for m in T:
    for s, fu in [(None, "media_30" if m in SEM else "determinista")] + ([(0, "semilla_0")] if m in SEM else []):
        e = env({o: pt(m, o, s) for o in O}); z = S["cruces"][m][fu]["envolvente"]
        ok(f"envolvente {m} {fu}", [a for a, _ in e] == [q["opcion"] for q in z] and np.allclose([b for _, b in e], [q["desde_r"] for q in z], atol=1e-12), " ".join(f"{a}@{b:.4f}" for a, b in e))
cc = pd.read_csv(R / "valor_pronostico/curva_costo.csv"); mono = maxerr = 0; r0 = True
for (m, fu, o), x in cc.groupby(["modelo", "fuente", "opcion"]):
    p = pt(m, o, 0 if fu == "semilla_0" else None); maxerr = max(maxerr, np.abs(x.costo - (p[0] + x.r * p[1])).max()); mono += int((np.diff(x.sort_values("r").costo) < 0).any())
for (m, fu), x in cc.groupby(["modelo", "fuente"]):
    po_ = {o: pt(m, o, 0 if fu == "semilla_0" else None) for o in O}; gana = x[(x.r == x.r.min()) & x.es_minimo].opcion.iloc[0]; r0 &= gana == min(po_, key=lambda o: po_[o][0])
    z = x.pivot(index="r", columns="opcion", values="costo").min(axis=1); mono += int((np.diff(z) < 0).any())
ok("curva = r·B + sobr", maxerr < 1e-6, f"{maxerr:.1e}"); ok("monótona en r (cada opción y la envolvente)", mono == 0); ok("r=1e-3 gana menos sobrantes", r0)
grid = np.geomspace(1e-3, 10, 200); ok("rejilla", np.allclose(sorted(cc.r.unique()), grid, rtol=1e-9))

print("== 4. frontera: interpolación (np.interp) y recuentos")
fr = sorted(pt(REF, o) for o in O); fx, fy = map(np.array, zip(*fr))
for red in SEM:
    for o in O:
        ps = np.array([pt(red, o, s) for s in range(30)]); den = (ps[:, 0] >= fx[0]) & (ps[:, 0] <= fx[-1]); deb = den & (ps[:, 1] < np.interp(ps[:, 0], fx, fy))
        e = S["comparacion_igual_sobrantes"][red]["semillas"][o]; mp = S["comparacion_igual_sobrantes"][red]["puntos"]["media_30"][o]["sin_atender_B_referencia_interpolada"]; x = pt(red, o)[0]
        mio = None if not fx[0] <= x <= fx[-1] else float(np.interp(x, fx, fy))
        ok(f"frontera {red} {o}", (e["n_dentro_de_rango"], e["n_por_debajo"]) == (den.sum(), deb.sum()) and ((mio is None) == (mp is None)) and (mio is None or abs(mio - mp) < 1e-6), f"{den.sum()} dentro, {deb.sum()} debajo")
print("== 5. recuentos de semillas con menor costo")
rs = {"r_estrella_regresion": rst(pt(REF, "punto"), pt(REF, "q0.9")), "r_0.1": .1, "r_1": 1.0}; co = lambda p, r: p[0] + r * p[1]
for red in SEM:
    for k, r in rs.items():
        mis = {o: int(sum(co(pt(red, o, s), r) < co(pt(REF, o), r) for s in range(30))) for o in O}; cr = min(co(pt(REF, o), r) for o in O)
        mej = sum(min(co(pt(red, o, s), r) for o in O) < cr for s in range(30)); e = S["comparacion_con_referencia"][red][k]
        ok(f"recuento {red} {k}", e["misma_opcion"] == mis and e["mejor_opcion_de_cada_una"]["n_menor"] == mej, f"{mis} mejor={mej}")
print("\n================ ANÁLISIS DE INTERPRETACIÓN (no son 'resultados' de AN-7) ================")
print("-- I1. Sensibilidad a la elección por semilla: opción de la red FIJA = la del óptimo de la media (no la mejor por semilla)")
for red in SEM:
    for k, r in rs.items():
        of = min(O, key=lambda o: co(pt(red, o), r)); cr = min(co(pt(REF, o), r) for o in O)
        print("  ", red, k, of, sum(co(pt(red, of, s), r) < cr for s in range(30)), "de 30")
print("-- I1b. toda la rejilla de r: mínimo de semillas con GRU/MLP (mejor por semilla; opción fija) < regresión (mejor)")
for red in SEM:
    a, b, c_ = [], [], []
    for r in grid:
        cr = min(co(pt(REF, o), r) for o in O); of = min(O, key=lambda o: co(pt(red, o), r))
        a.append(sum(min(co(pt(red, o, s), r) for o in O) < cr for s in range(30))); b.append(sum(co(pt(red, of, s), r) < cr for s in range(30))); c_.append(min(co(pt(red, o), r) for o in O) / cr)
    a, b, c_ = map(np.array, (a, b, c_)); print("  ", red, "mejor por semilla: min", a.min(), "en r=%.3g" % grid[a.argmin()], "| fija: min", b.min(), "en r=%.3g" % grid[b.argmin()], "r con <30:", np.round(grid[b < 30][[0, -1]], 3) if (b < 30).any() else "-", "| razón costo medio red/reg: min %.3f max %.3f" % (c_.min(), c_.max()))
print("-- I2. Elección de la opción SIN mirar la prueba que se evalúa: elegir en los orígenes 1..20 y medir en 25..40 (sin fechas comunes: hueco ≥30 d)")
for red in ("red_gru",):
    for k, r in rs.items():
        def tot(m, o, i, s=None):
            t = T[m][o]; t = t.mean(0) if s is None else t[s]; t = t[i].sum(0); return t[2] + r * t[0]
        ia, ib = slice(0, 20), slice(24, 40)
        oref = min(O, key=lambda o: tot(REF, o, ia)); ored = min(O, key=lambda o: tot(red, o, ia)); n = sum(tot(red, ored, ib, s) < tot(REF, oref, ib) for s in range(30))
        print("  ", k, "elige reg", oref, "gru", ored, "| prueba 2.ª mitad: GRU media", round(tot(red, ored, ib)), "reg", round(tot(REF, oref, ib)), "| semillas", n, "de 30")
print("-- I3. Planes: en cuántos orígenes el costo medio GRU < regresión con opciones óptimas totales; y 8 planes no traslapados (cada 5.º origen)")
for k, r in rs.items():
    oref = min(O, key=lambda o: co(pt(REF, o), r)); of = min(O, key=lambda o: co(pt("red_gru", o), r))
    a = T["red_gru"][of].mean(0); b = T[REF][oref][0]; dlt = (a[:, 2] + r * a[:, 0]) - (b[:, 2] + r * b[:, 0])
    print("  ", k, of, oref, "orígenes con GRU<reg", int((dlt < 0).sum()), "de 40; por desfase (cada 5.º):", [int((dlt[i::5] < 0).sum()) for i in range(5)], "de 8")
print("-- I4. Sesgo de la cuerda: referencia con cuantil intermedio (mezcla lineal de pronósticos contiguos, w=0.05..0.95) frente a la cuerda")
x = DF[REF]; fin = []
ordq = sorted(O, key=lambda o: pt(REF, o)[0]); print("   orden por sobrantes:", ordq)
for a, b in zip(ordq, ordq[1:]):
    for w in np.linspace(0, 1, 21)[:-1]: t = mets(x, (1 - w) * x[a] + w * x[b]).sum(0); fin.append((t[2], t[0]))
fin.append(pt(REF, ordq[-1])); fin = sorted(fin); gx, gy = map(np.array, zip(*fin))
for o in ("punto", "q0.75", "q0.9"):
    ps = np.array([pt("red_gru", o, s) for s in range(30)]); den = (ps[:, 0] >= gx[0]) & (ps[:, 0] <= gx[-1]); print("  ", o, "dentro", den.sum(), "debajo de la curva fina", int((den & (ps[:, 1] < np.interp(ps[:, 0], gx, gy))).sum()), "| en la media: B GRU %.0f, cuerda %.0f, curva fina %.0f" % (pt("red_gru", o)[1], np.interp(pt("red_gru", o)[0], fx, fy), np.interp(pt("red_gru", o)[0], gx, gy)))
print("-- I5. Media de las 30 (promedio de resultados) NO es el resultado del pronóstico promedio (ensamble)")
for o in ("punto", "q0.9"):
    t = mets(SEM["red_gru"][0], np.mean([z[o].to_numpy(float) for z in SEM["red_gru"]], 0)).sum(0); print("  ", o, "media de resultados B %.0f sobr %.0f | ensamble B %.0f sobr %.0f" % (pt("red_gru", o)[1], pt("red_gru", o)[0], t[0], t[2]))
print("-- I6. r* si el 'sin atender' fuera A (bus lleno) en vez de B; y cuánto de B es A")
for m in (REF, "red_gru"):
    a, b = (T[m][o].sum(1).mean(0) for o in ("punto", "q0.9")); print("  ", m, "A/B punto %.4f" % (a[1] / a[0]), "r*_A = %.2f" % ((b[2] - a[2]) / (a[1] - b[1])))
print("-- I7. B por ruta (participación)")
for m, o in [(REF, "punto"), ("red_gru", "punto"), ("red_gru", "q0.9")]:
    l = [mets(z, z[o], True) for z in (SEM[m] if m in SEM else [DF[m]])]; B = np.mean([q[0] for q in l], 0); A = np.mean([q[1] for q in l], 0)
    print("  ", m, o, {r: (round(100 * b / B.sum(), 1), round(a_)) for r, b, a_ in zip(rutas, B, A)}, "(% de B, A)")
print("-- I8. ¿es f·y lo que subió de verdad en origen? (detalle, fechas de la prueba)")
print("   columnas detalle:", det.columns.tolist())
fe = pd.to_datetime(det.fecha); col = [c for c in det.columns if "nivel" in c or "tipo" in c]; print("  ", {c: det[c].unique()[:6].tolist() for c in col if det[c].nunique() < 10})
print("-- I9. cobertura parecida: r de equilibrio GRU P90 vs reg P95"); a, b = pt(REF, "q0.95"), pt("red_gru", "q0.9"); print("   r =", rst(a, b), [(k, round(co(b, r)), round(co(a, r))) for k, r in rs.items()])
print("-- I10. envolventes por semilla (GRU): desde_r del P75 y del P90, media±sd y rango")
E = [dict(env({o: pt("red_gru", o, s) for o in O})) for s in range(30)]
for o in O: v = np.array([e[o] for e in E if o in e]); print("  ", o, len(v), "semillas", "%.3f ± %.3f [%.3f, %.3f]" % (v.mean(), v.std(ddof=1), v.min(), v.max()))
print("-- I11. ocupación: P90 gana al P75 con r=1? mejores por r=1:", min(O, key=lambda o: co(pt("red_gru", o), 1)))
print("-- I12. la comparación al revés: los 5 puntos de la REGRESIÓN frente a la frontera de la GRU (cuerda)")
def frt(m, s=None): return map(np.array, zip(*sorted(pt(m, o, s) for o in O)))
for red in SEM:
    for o in O:
        rx, ry = pt(REF, o); gx_, gy_ = frt(red); n = sum((lambda a, b: float(np.interp(rx, a, b)) < ry)(*frt(red, s)) for s in range(30))
        print("  ", red, "reg", o, "sobr %.0f B %.0f | frontera media de la red %.0f | semillas con la red por debajo %d de 30" % (rx, ry, np.interp(rx, gx_, gy_), n))
print("-- I13. ídem, red con cuantiles intermedios (mezcla w=0, .1, …) en el P90 de la regresión")
rx, ry = pt(REF, "q0.9"); n = 0; vals = []
for s in range(30):
    z = SEM["red_gru"][s]; c_ = []
    for w in np.linspace(0, 1, 11): t = mets(z, (1 - w) * z["q0.75"] + w * z["q0.9"]).sum(0); c_.append((t[2], t[0]))
    a, b = map(np.array, zip(*sorted(c_))); v = float(np.interp(rx, a, b)); vals.append(v); n += v < ry
print("   GRU B media %.0f ± %.0f frente a regresión %.0f; por debajo %d de 30" % (np.mean(vals), np.std(vals, ddof=1), ry, n))
print("-- I14. r por r: recuentos y razón costo (GRU media, su mejor opción) / costo (reg, su mejor opción)")
for r in (.005, .02, .04, .0467, .07, .1, .13, .15, .17, .2, .215, .25, .3, .4, .6, 1, 2, 5, 10):
    cr = min(co(pt(REF, o), r) for o in O); of = min(O, key=lambda o: co(pt("red_gru", o), r))
    print("   r=%.4g reg %s gru %s razón %.3f | semillas: su mejor opción %d, opción fija %d" % (r, min(O, key=lambda o: co(pt(REF, o), r)), of, co(pt("red_gru", of), r) / cr, sum(min(co(pt("red_gru", o, s), r) for o in O) < cr for s in range(30)), sum(co(pt("red_gru", of, s), r) < cr for s in range(30))))
print("-- I15. con r=1, opción más barata:", {m: (o, round(co(pt(m, o), 1))) for m in T for o in [min(O, key=lambda o: co(pt(m, o), 1))]}, "| GRU por semilla:", dict(Counter(min(O, key=lambda o: co(pt("red_gru", o, s), 1)) for s in range(30))), "semilla 0:", min(O, key=lambda o: co(pt("red_gru", o, 0), 1)))
print("-- I8b. f·y contra los pasajeros ORIGEN reales en las fechas únicas de la prueba")
q = det[det.tipo_despacho.astype(str).eq("ORIGEN")].assign(fecha=lambda z: pd.to_datetime(z.fecha)).groupby(["ruta_id", "fecha"], observed=True).pasajeros.sum()
u = DF[REF].drop_duplicates(["ruta_id", "fecha"]); u = u.assign(real=[q.get((a, b), 0) for a, b in zip(u.ruta_id, u.fecha)], fy=u.y * u.ruta_id.map(F))
t = u.groupby("ruta_id")[["y", "fy", "real"]].sum(); t["fy/real"] = t.fy / t.real; t["f_prueba"] = t.real / t.y; t["f_train"] = pd.Series(F); print(t.round(3).to_string()); print("   total f·y / real: %.3f" % (t.fy.sum() / t.real.sum()))
print("-- cifras del texto (promedio por plan y plan 2023-12-01)")
for m in (REF, "red_gru"):
    for o in ("punto", "q0.9"):
        w = T[m][o]; print("  ", m, o, "por plan B %.1f A %.1f sobr %.1f falt %.1f veh_nec %.1f fy %.1f | total B %.0f±%.0f sobr %.0f±%.0f | 2023-12-01 B %.1f sobr %.1f" % (*(w.sum(1).mean(0) / 40)[[0, 1, 2, 3, 5, 6]], w.sum(1).mean(0)[0], w.sum(1)[:, 0].std(ddof=1) if len(w) > 1 else 0, w.sum(1).mean(0)[2], w.sum(1)[:, 2].std(ddof=1) if len(w) > 1 else 0, *w.mean(0)[-1][[0, 2]]))
print("-- I16. B si los buses de reposición (max de los dos sentidos, eq. 5a) también llevaran pasajeros; B por sentido ya planeado")
def Brep(x, q):
    n = len(x) // 6; f, cp, rh = (np.array([D[r] for r in rutas]) for D in (F, CAP, RHO)); y = x.y.to_numpy(float).reshape(n, 6); q = np.maximum(np.asarray(q, float).reshape(n, 6), 0)
    K = np.ceil(f * q / (cp * rh) - 1e-9); M = K.copy()
    for par in set(CORR.values()): i = [rutas.index(r) for r in par]; M[:, i] = K[:, i].max(1, keepdims=True)
    return np.maximum(0, f * y - M * cp * rh).sum()
for m in (REF, "red_gru"):
    for o in ("punto", "q0.9"): print("  ", m, o, "B %.0f  con reposición %.0f" % (pt(m, o)[1], np.mean([Brep(z, z[o]) for z in (SEM[m] if m in SEM else [DF[m]])])))
print("\nFALLOS NUMÉRICOS:", fallos or "ninguno")
