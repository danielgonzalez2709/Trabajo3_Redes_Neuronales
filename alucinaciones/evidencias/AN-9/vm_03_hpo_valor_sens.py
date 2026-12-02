"""AN-9 verificador-matematico: tablas del anexo (50 ensayos, reevaluación), valor del pronóstico (cifras y cruces r*)
y sensibilidad. Cálculo propio desde results/data/m1/. Ejecutar desde la raíz."""
import json, itertools
import numpy as np, pandas as pd
R = "results/data/m1/"
h = json.load(open(R + "hpo_ensayos.json"))
print("=== 50 ensayos (para comparar con E-m1-redes.md l.42-99) ===")
for fam in ("mlp", "secuencial"):
    for e in h["familias"][fam]["ensayos"]:
        p = e["params"]
        print(f"{fam} {e['numero']:>2} {p['modelo.tipo']:<4} {p['modelo.capas']}x{p['modelo.unidades']:<3} L{p['modelo.ventana']} emb{p['modelo.dim_embedding']} dec{p['modelo.unidades_decodificador']} {p['entrenamiento.optimizador']} lr {p['entrenamiento.lr']:.2e} do {p['regularizacion.dropout']:.3f} wd {p['regularizacion.weight_decay']:.2e} {p['perdida.familia'][:3]} val {e['valor']:.3f} estado {e['estado']}")
# épocas: ¿alguno agotó 200?
paradas = [ (fam, e["numero"], e.get("epoca_parada", e.get("metricas", {}).get("epoca_parada"))) for fam in ("mlp","secuencial") for e in h["familias"][fam]["ensayos"]]
print("claves de un ensayo:", list(h["familias"]["mlp"]["ensayos"][0].keys()))
for fam in ("mlp","secuencial"):
    for t in h["familias"][fam]["top3_reevaluacion"]:
        print(fam, t["numero"], "paradas", [s["epoca_parada"] for s in t["semillas"]])

print("\n=== valor del pronóstico: promedio por plan desde tabla.csv / semillas.csv ===")
tab = pd.read_csv(R + "valor_pronostico/tabla.csv")
sem = pd.read_csv(R + "valor_pronostico/semillas.csv")
reg = tab[(tab.modelo == "regresion_calendario") & (tab.ambito == "total")].set_index("opcion")
for op in ("punto", "q0.9"):
    r_ = reg.loc[op]; print(f"regresión {op}: B {r_.sin_atender_B/40:.0f} A {r_.sin_atender_A/40:.0f} sobr {r_.sobrantes/40:.0f} falt {r_.faltantes/40:.0f}")
g = sem[sem.modelo == "red_gru"]
for op in ("punto", "q0.9"):
    x = g[g.opcion == op]
    print(f"GRU {op}: n {len(x)} B {x.sin_atender_B.mean()/40:.0f} A {x.sin_atender_A.mean()/40:.0f} sobr {x.sobrantes.mean()/40:.0f} falt {x.faltantes.mean()/40:.0f} | total B {x.sin_atender_B.mean():.0f} ± {x.sin_atender_B.std(ddof=1):.0f}  sobr {x.sobrantes.mean():.0f} ± {x.sobrantes.std(ddof=1):.0f}")
x0 = g[(g.run_id == 0)].set_index("opcion"); print("GRU semilla 0 total B punto", round(x0.loc["punto","sin_atender_B"]), "P90", round(x0.loc["q0.9","sin_atender_B"]))
print("necesarios por plan", reg.loc["punto","vehiculos_dia_necesarios"]/40, "pasajeros origen por plan", reg.loc["punto","pasajeros_origen_real"]/40)
gm = g.groupby("opcion")[["sin_atender_B","sobrantes"]].mean()
print("GRU 242/5188 =", round(gm.loc["punto","sobrantes"]/40 / (reg.loc['punto','vehiculos_dia_necesarios']/40) * 100, 2), "%")
print("Δ punto→P90 GRU por plan: B", round((gm.loc['punto','sin_atender_B']-gm.loc['q0.9','sin_atender_B'])/40), "sobr", round((gm.loc['q0.9','sobrantes']-gm.loc['punto','sobrantes'])/40))
def rstar(a, b):  # a: punto (menos sobrantes), b: P90
    return (b.sobrantes - a.sobrantes) / (a.sin_atender_B - b.sin_atender_B)
print("r* GRU (media 30)", round(rstar(gm.loc["punto"], gm.loc["q0.9"]), 4), " r* regresión", round(rstar(reg.loc["punto"], reg.loc["q0.9"]), 4))
rs = [rstar(g[(g.run_id==i)&(g.opcion=="punto")].iloc[0], g[(g.run_id==i)&(g.opcion=="q0.9")].iloc[0]) for i in range(30)]
print("r* por semilla: media", round(np.mean(rs),4), "desv", round(np.std(rs, ddof=1),4), " semilla 0", round(rs[0],4))
# envolvente inferior de las 5 opciones de la GRU (media)
ops = ["punto","q0.5","q0.75","q0.9","q0.95"]
rr = np.logspace(-3, 1, 20001)
cost = np.array([rr*gm.loc[o,"sin_atender_B"] + gm.loc[o,"sobrantes"] for o in ops])
best = np.array(ops)[cost.argmin(0)]
cambios = [(rr[i], best[i-1], best[i]) for i in range(1,len(rr)) if best[i]!=best[i-1]]
print("GRU media: opción más barata por r:", best[0], [(round(c[0],4), c[2]) for c in cambios])
# opción más barata en r=1 por semilla
best1 = []
for i in range(30):
    xi = g[g.run_id==i].set_index("opcion"); best1.append(min(ops, key=lambda o: xi.loc[o,"sin_atender_B"]*1+xi.loc[o,"sobrantes"]))
print("r=1: más barata por semilla", pd.Series(best1).value_counts().to_dict(), "semilla0", best1[0])
# cruce P90 por semilla (desde qué r gana el P90 en la envolvente)
desde = []
for i in range(30):
    xi = g[g.run_id==i].set_index("opcion")
    c = np.array([rr*xi.loc[o,"sin_atender_B"] + xi.loc[o,"sobrantes"] for o in ops]); b = np.array(ops)[c.argmin(0)]
    idx = np.where(b=="q0.9")[0]; desde.append(rr[idx[0]] if len(idx) else np.nan)
print("P90 más barata desde r (por semilla): media", round(np.nanmean(desde),3), "desv", round(np.nanstd(desde, ddof=1),3), "n", np.sum(~np.isnan(desde)))
# GRU (mejor opción) vs regresión (mejor opción) por semilla para r dados
regc = lambda r: min(r*reg.loc[o,"sin_atender_B"] + reg.loc[o,"sobrantes"] for o in ops)
for r in (0.047, 0.1, 0.16, 1.0, 0.215):
    n = 0; cg = []
    for i in range(30):
        xi = g[g.run_id==i].set_index("opcion"); c = min(r*xi.loc[o,"sin_atender_B"] + xi.loc[o,"sobrantes"] for o in ops); cg.append(c); n += c < regc(r)
    print(f"r={r}: GRU < regresión en {n}/30 ; costo medio GRU/regresión = {np.mean(cg)/regc(r):.4f}")
for r in np.linspace(0.15, 0.25, 11):
    cg = np.mean([min(r*g[(g.run_id==i)&(g.opcion==o)].sin_atender_B.iloc[0] + g[(g.run_id==i)&(g.opcion==o)].sobrantes.iloc[0] for o in ops) for i in range(30)])
    print(f"   r={r:.2f} razón {cg/regc(r):.4f}")

print("\n=== sensibilidad_red.json ===")
s = json.load(open(R + "sensibilidad_red.json"))
for r, d in s["diferencia_total_punto"].items():
    print(r, {k: round(v) for k, v in d.items()})
for e in s["escenarios"]:
    print(e["id"], "activos", e["dias_activos"], "fuera", e["dias_fuera_de_train"])
print("reproduccion_base", s["reproduccion_base"])
