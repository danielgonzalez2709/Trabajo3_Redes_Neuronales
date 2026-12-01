"""CA-10 cazador: ¿«el máximo de BUS, 40, lo fija un solo día alto» (blog 05:276)? Reproduce capacidad_observada
(src/m1_demanda/operacion.py): pasajeros/despachos por fila ORIGEN con despachos > 0, train 2021-06-01..2022-12-31."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
import pandas as pd
from src.m1_demanda.operacion import ORIGEN
d = pd.read_parquet(R / "data/processed/m1/demanda_detalle.parquet")
d["fecha"] = pd.to_datetime(d["fecha"])
o = d[(d.tipo_despacho == ORIGEN) & (d.despachos > 0) & (d.fecha >= "2021-06-01") & (d.fecha <= "2022-12-31")]
b = o[o.clase_vehiculo == "BUS"].assign(ppd=lambda x: x.pasajeros / x.despachos)
print("filas BUS ORIGEN en train:", len(b), " maximo:", b.ppd.max())
top = b.sort_values("ppd", ascending=False).head(10)[["ruta_id", "fecha", "pasajeros", "despachos", "ppd"]]
print(top.to_string(index=False))
print("filas con ppd == 40:", int((b.ppd == 40).sum()), " con ppd >= 35:", int((b.ppd >= 35).sum()),
      " p99:", round(b.ppd.quantile(0.99), 2), " segundo mayor valor distinto:", sorted(b.ppd.unique())[-2])
