"""CA-10e: recalcula (a) de las 10 hipótesis desde los CSV del descriptivo y (b) de H-M1-8 desde summary.json/negocio, sin importar veredictos.py."""
import json
from pathlib import Path
import pandas as pd
R = Path("/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales"); E = R / "results/data/m1/eda"
rd = lambda n: pd.read_csv(E / f"{n}.csv")
p = rd("perfil_semanal"); print(p.columns.tolist())
print("H1", p.groupby("ruta_id")["razon_vs_media_semanal"].agg(lambda s: round(s.max() / s.min(), 3)).to_dict())
d = rd("descomposicion_resumen"); print("H1 fuerza", d.set_index("ruta_id")["fuerza_semanal"].round(3).to_dict(), [c for c in d.columns])
e = rd("efectos_calendario"); print(e[["ruta_id", "columna", "razon_mediana"]].round(3).to_string())
m = rd("perfil_mensual"); m = m[m.anio_completo.astype(bool) & m.mes.isin([1, 12])]
print("H5", m.groupby(["ruta_id", "mes"])["razon_vs_media_anual"].mean().unstack().round(3).to_string())
t = rd("tendencia_anual"); print("H6/H10", t[["ruta_id", "anio", "variacion_pct_jun_dic", "media_jun_dic"]].to_string())
tr = rd("transito_por_ruta_anio"); print("H7", tr[["ruta_id", "anio", "pct_transito"]].to_string())
tm = rd("transito_mensual"); g = tm[tm.ruta_id == "11001-15759"].sort_values("mes").set_index("mes")
a = g.loc["2022-05":"2022-10"]; b = g.loc["2022-12":"2023-05"]
print("H8 meses", list(a.index), list(b.index))
print("H8 razon transito", round(b.pasajeros_dia_transito.mean() / a.pasajeros_dia_transito.mean(), 3),
      "origen", round(b.pasajeros_dia_origen.mean() / a.pasajeros_dia_origen.mean(), 3))
c = rd("clases_por_ruta_anio"); print(c.columns.tolist())
print("H9", c[(c.ruta_id == "11001-76001") & (c.clase_vehiculo == "MICROBUS")].to_string())
print(c[(c.ruta_id.isin(["52001-52356", "52356-52001"])) & (c.anio == 2023)].sort_values(["ruta_id", "pct"], ascending=[True, False]).to_string())
s = json.load(open(R / "results/data/m1/summary.json"))
for mo in ("red_gru", "regresion_calendario", "ingenuo_estacional"):
    v = {r: x["mase"]["media"] for r, x in s["modelos"][mo]["por_ruta"].items()}
    print("H8b", mo, sorted(((round(y, 3), r) for r, y in v.items()), reverse=True)[:2])
n = json.load(open(R / "results/data/m1/negocio/resumen.json"))["contraste_observado"]["corredores"]
for k, c in n.items():
    print("CA6", k, c["observado"]["vehiculos_max"], c["punto"]["vehiculos_max"], c["q0.9"]["vehiculos_max"])
