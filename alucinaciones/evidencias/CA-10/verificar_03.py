"""CA-10 cazador: contraste de cifras de blog/secciones/03-m1-datos-descriptivo.md (Variable objetivo..Veredicto)."""
from pathlib import Path
import numpy as np, pandas as pd, json
R = Path(__file__).resolve().parents[3]
E = R / "results/data/m1/eda"
s = pd.read_parquet(E / "serie_marcada.parquet")
s["fecha"] = pd.to_datetime(s["fecha"])
print("== Ceros y sin_registro ==")
print("dias-ruta:", len(s), " ceros:", int((s.pasajeros == 0).sum()), f"({(s.pasajeros==0).mean()*100:.2f} %)")
sr = s[s.sin_registro]
print("sin_registro:", len(sr), " meses:", sorted(sr.fecha.dt.strftime('%Y-%m').unique()), " max fecha:", sr.fecha.max().date())
z = s[(s.pasajeros == 0) & ~s.sin_registro]
print("ceros con despachos:", z[["ruta_id", "fecha", "despachos"]].to_string(index=False))
print("anomalos:", int(s.anomalo.sum()), " anomalos con pasajeros==0:", int((s.anomalo & (s.pasajeros == 0)).sum()),
      " anomalos con caida_robusta:", int((s.anomalo & s.caida_robusta).sum()))
print("\n== Tendencia MSTL Bogota->Cali (log1p) ==")
d = pd.read_parquet(E / "descomposicion.parquet")
t = d[d.ruta_id == "11001-76001"].tendencia
print(f"min {t.min():.3f}  max {t.max():.3f}  n {len(t)}")
print("obs por ruta:", d.groupby("ruta_id").size().to_dict())
print("\n== Perfil mensual (anios completos) ==")
m = pd.read_csv(E / "perfil_mensual.csv")
m = m[m.anio_completo]
dic = m[m.mes == 12]; ene = m[m.mes == 1]
print("dic > 1:", int((dic.razon_vs_media_anual > 1).sum()), "de", len(dic))
print("ene rango:", round(ene.razon_vs_media_anual.min(), 3), round(ene.razon_vs_media_anual.max(), 3))
print("dic promedio anios:", dic.groupby("ruta_id").razon_vs_media_anual.mean().round(3).to_dict())
print("ene promedio anios:", ene.groupby("ruta_id").razon_vs_media_anual.mean().round(3).to_dict())
print("\n== Semanal pico/valle ==")
p = pd.read_csv(E / "perfil_semanal.csv")
for r, g in p.groupby("ruta_id"):
    mx = g.loc[g.razon_vs_media_semanal.idxmax()]; mn = g.loc[g.razon_vs_media_semanal.idxmin()]
    print(r, mx.dia, round(mx.razon_vs_media_semanal, 3), mn.dia, round(mn.razon_vs_media_semanal, 3),
          "pico/valle", round(mx.razon_vs_media_semanal / mn.razon_vs_media_semanal, 3))
print("\n== Calendario: promedio ponderado de razon_mediana ==")
c = pd.read_csv(E / "efectos_calendario.csv")
c["tipo"] = c.columna.str.replace(r"_\d+$", "", regex=True)
for k, g in c.groupby("tipo"):
    print(k, "rango", round(g.razon_mediana.min(), 2), round(g.razon_mediana.max(), 2),
          "pond.", round(np.average(g.razon_mediana, weights=g.n_dias), 3), "n", sorted(g.n_dias.unique()))
print("\n== Objetivo ==")
o = pd.read_csv(E / "objetivo_por_ruta.csv")
print("total", o.pasajeros_total.sum(), " ceros", o.ceros.sum(), " sin_reg", o.sin_registro.sum(),
      " con_desp", o.ceros_con_despachos.sum(), " anomalos", o.anomalos.sum())
print("razon media max/min:", round(o.media_diaria.max() / o.media_diaria.min(), 3))
h = json.load(open(E / "hallazgos.json"))
e = h["escala_entre_rutas"]["por_ruta"]
print("jun-dic 2023 max/min:", round(max(e.values()) / min(e.values()), 3),
      " Bog->Cali - Cali->Bog:", round(e["11001-76001"] - e["76001-11001"], 1))
