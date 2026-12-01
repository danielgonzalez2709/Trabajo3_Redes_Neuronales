"""CA-10 cazador: contraste de cifras de blog/secciones/05-m1-operacion.md con results/data/m1/operacion/."""
from pathlib import Path
import math, json
import pandas as pd
R = Path(__file__).resolve().parents[3]
O = R / "results/data/m1/operacion"
f = pd.read_csv(O / "flota_por_corredor.csv", parse_dates=["fecha"])
dim = pd.read_csv(O / "dimensionamiento_ejemplo.csv", parse_dates=["fecha"])
f["semana"] = f.fecha - pd.to_timedelta(f.fecha.dt.dayofweek, unit="D")
print("== Vehiculos maximos por semana (lunes) ==")
print(f.pivot_table(index="corredor", columns=f.semana.dt.strftime("%m-%d"), values="vehiculos", aggfunc="max").to_string())
print("\n== Maximos diarios ==")
print(f.groupby("corredor")[["vehiculos", "conductores_servicio", "conductores"]].max().to_string())
print("\n== Dias en que manda la ida (despachos_ida >= despachos_regreso) y sumas del mes ==")
for c, g in f.groupby("corredor"):
    print(c, "ida>=regreso:", int((g.despachos_ida >= g.despachos_regreso).sum()), "de", len(g),
          " empates:", int((g.despachos_ida == g.despachos_regreso).sum()),
          " suma ida:", int(g.despachos_ida.sum()), " suma regreso:", int(g.despachos_regreso.sum()))
print("\n== Bogota-Cali 23, 24, 25 y 31 de diciembre ==")
bc = f[f.corredor.str.startswith("11001-76001")].set_index("fecha")
print(bc.loc[["2022-12-23", "2022-12-24", "2022-12-25", "2022-12-31"], ["despachos_ida", "despachos_regreso", "vehiculos"]].to_string())
print("\n== Demanda observada 23 vs 24/25/31 dic por ruta (dimensionamiento_ejemplo.demanda) ==")
p = dim.pivot_table(index="fecha", columns="ruta_id", values="demanda")
print(p.loc[["2022-12-22", "2022-12-23", "2022-12-24", "2022-12-25", "2022-12-30", "2022-12-31"]].to_string())
print("\n== Ejemplo de tripulacion (5a): Bogota-Cali 2022-12-01 ==")
t, J, H, T = 10, 7, 18, 22
k = max(2 if t > 8 else 1, math.ceil(t / J)); h = t / k; L = math.floor(J / h)
r = bc.loc["2022-12-01"]; P = 2 * max(r.despachos_ida, r.despachos_regreso)
print(f"k={k} h={h} L={L} P={P} C_serv={math.ceil(k*P/L)} (csv {r.conductores_servicio}); veh=ceil({max(r.despachos_ida, r.despachos_regreso)}/{H/T:.4f})={math.ceil(max(r.despachos_ida, r.despachos_regreso)/(H/T))} (csv {r.vehiculos})")
for nombre, t in [("Sogamoso", 4), ("Pasto", 1.5)]:
    k = max(2 if t > 8 else 1, math.ceil(t / J)); h = t / k; print(nombre, "k", k, "h", h, "L", math.floor(J / h))
print("\n== Variaciones de N* (5-11 vs 19-25 dic) ==")
n = pd.read_csv(O / "nomina_semanal.csv")
for c, g in n.groupby("corredor"):
    a = g[g.semana_inicio == "2022-12-05"].nomina_semanal.iloc[0]; b = g[g.semana_inicio == "2022-12-19"].nomina_semanal.iloc[0]
    print(c, a, "->", b, f"{(b/a-1)*100:+.1f} %")
print("\n== Sensibilidad analitica: +10 % en rho ->", f"{(1/1.1-1)*100:.1f} %", "; redondear v=0,818 a 1 ->", f"{(1-18/22)*100:.1f} %")
