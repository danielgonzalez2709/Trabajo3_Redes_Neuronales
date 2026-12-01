"""JO-12: recalcula las cifras de docs/aportes/etica_m2.md desde results/data/m2/. Solo lee."""
import json, csv
R = "results/data/m2/"
J = lambda p: json.load(open(R + p))
ok = []
def chk(nombre, obtenido, esperado, tol=0.051):
    bien = abs(obtenido - esperado) <= tol
    ok.append(bien)
    print(("OK   " if bien else "FALLA"), nombre, round(obtenido, 4), "vs", esperado)

m = J("interpretabilidad/metricas_prueba.json")["modelos"]["ajuste_fino"]
M = m["matriz_confusion"]; cl = m["orden_clases"]; i = {c: k for k, c in enumerate(cl)}
sd, ta, ot, tx = i["safe_driving"], i["talking_phone"], i["other_activities"], i["texting_phone"]
chk("safe -> other", M[sd][ot], 121, 0)
chk("texting no-texting", sum(M[tx]) - M[tx][tx], 75, 0)
chk("texting -> other", M[tx][ot], 67, 0)
chk("other no-other", sum(M[ot]) - M[ot][ot], 35, 0)
chk("n texting", sum(M[tx]), 233, 0); chk("n other", sum(M[ot]), 177, 0)
chk("sens safe_driving", M[sd][sd] / sum(M[sd]), 0.417, 0.001)
chk("exactitud", m["exactitud"], 0.720, 0.001); chk("F1 macro", m["f1_macro"], 0.727, 0.001)
cp = J("alertas/resumen.json")["costo_principal"]; a = cp["prueba"]
chk("FP", a["FP"], 224, 0); chk("FN", a["FN"], 17, 0)
chk("FA/1000", a["fa_por_1000"], 205.5); chk("ND/1000", a["nd_por_1000"], 15.6)
chk("tasa alertas %", 100 * cp["tasa_alertas_prueba"], 77.4)
chk("distracciones %", 100 * (a["VP"] + a["FN"]) / a["n"], 58.4)
se, es = a["sensibilidad"], a["especificidad"]
chk("sens", se, 0.973, 0.001); chk("esp", es, 0.506, 0.001)
for pi, fa, nd, pf in [(0.20, 395.6, 5.3, None), (0.10, 445.0, 2.7, 82.1), (0.05, 469.8, 1.3, 90.6)]:
    FA = 1000 * (1 - pi) * (1 - es); ND = 1000 * pi * (1 - se)
    chk(f"prevalencia {pi} FA", FA, fa, 0.1); chk(f"prevalencia {pi} ND", ND, nd, 0.06)
    if pf: chk(f"prevalencia {pi} % alertas falsas", 100 * FA / (FA + 1000 * pi * se), pf, 0.06)
for c, u, fa, nd in [("1", .84, 72.5, 77.1), ("2", .65, None, None), ("10", .05, None, None)]:
    x = J("alertas/resumen.json")["umbral_por_costo"][c]
    chk(f"umbral c={c}", x["umbral"], u, 1e-9)
    if fa: chk("FA c=1", x["prueba"]["fa_por_1000"], fa); chk("ND c=1", x["prueba"]["nd_por_1000"], nd)
f = J("particion/resumen.json")["fuga_residual"]["prueba"]
chk("fuga 1026", f["vecino_en_train_coseno_0_90_a_0_95"], 1026, 0)
chk("fuga %", 100 * 1026 / 1090, 94)
chk("marca <=60 s", f["fotos_con_marca_y_una_de_train_a_le_60_s"], 75, 0); chk("marca", f["fotos_con_marca"], 155, 0)
s = J("summary.json")
chk("AF media", s["ajuste_fino"]["metricas"]["f1_macro"]["media"], 0.735, 0.001)
chk("AF sd", s["ajuste_fino"]["metricas"]["f1_macro"]["desviacion"], 0.027, 0.001)
chk("AF min", s["ajuste_fino"]["metricas"]["f1_macro"]["peor"], 0.683, 0.001)
chk("AF max", s["ajuste_fino"]["metricas"]["f1_macro"]["mejor"], 0.788, 0.001)
chk("CNN media", s["cnn_propia"]["metricas"]["f1_macro"]["media"], 0.382, 0.001)
chk("CNN min", s["cnn_propia"]["metricas"]["f1_macro"]["peor"], 0.260, 0.001)
chk("CNN max", s["cnn_propia"]["metricas"]["f1_macro"]["mejor"], 0.563, 0.001)
mc = J("interpretabilidad/metricas_prueba.json")["modelos"]["cnn_propia"]["por_clase"]["safe_driving"]["sensibilidad"]
chk("CNN sens safe", mc, 0.016, 0.001)
rows = list(csv.DictReader(open(R + "eda/anotacion/cruce_clase_x_vehiculo.csv")))
chk("buses", sum(int(r["n_bus"]) for r in rows), 30, 0); chk("autos", sum(int(r["n_automovil"]) for r in rows), 70, 0)
b = list(csv.DictReader(open(R + "eda/balance_clases.csv")))
chk("pct min", min(float(r["pct"]) for r in b), 16.3, 0.05); chk("pct max", max(float(r["pct"]) for r in b), 23.1, 0.05)
chk("train", sum(int(r["n_train"]) for r in b), 5095, 0); chk("val", sum(int(r["n_validacion"]) for r in b), 1091, 0); chk("test", sum(int(r["n_prueba"]) for r in b), 1090, 0)
fi = J("eda/ficha.json")["conteos"]
chk("EXIF motorola", fi["exif"]["marca"]["motorola"], 404, 0); chk("EXIF iPhone", fi["exif"]["marca"]["Apple"], 32, 0)
chk("legibles", fi["legibles"], 7276, 0); chk("zip", fi["total_en_zip"], 7286, 0)
chk("res 640x480", dict((k, v) for k, v in fi["resoluciones_tras_exif_mas_frecuentes"])["640x480"] / 7276 * 100, 91.1, 0.1)
print("\nRESULTADO:", sum(ok), "de", len(ok), "correctas")
