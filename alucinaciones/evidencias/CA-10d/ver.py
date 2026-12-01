import sys, json
from pathlib import Path
R=Path("/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales"); sys.path.insert(0,str(R))
import os; os.chdir(R)
import pandas as pd
from src.comun.config import load_config
from src.m1_demanda import negocio as ng, operacion as op
cfg=load_config(R/"configs/m1/negocio.yaml"); d=cfg["datos"]
det=pd.read_parquet(R/d["detalle"]); dia=pd.read_parquet(R/d["diaria"]); reg=op.leer_regresos(R/d["rutas"])
params,cal=ng.calibrar_parametros(cfg,det,dia,reg)
g=params["globales"]
print("rho",g["ocupacion_objetivo"])
for r,p in params["por_ruta"].items(): print(r, p, "rho_r", op.ocupacion_ruta(g["ocupacion_objetivo"],p["multiplicador_ocupacion"]))
pron=R/"results/data/m1/pred_test_red_gru.parquet"
d30=ng.leer_pronostico(pron,"2023-12-01","q0.9")
_,c=ng.dimensionar_corredores(d30,params)
for cor,gg in c.groupby("corredor"):
    i=gg["vehiculos"].idxmax(); j=gg["conductores"].idxmax()
    print(cor,"veh min-max",gg.vehiculos.min(),gg.vehiculos.max(),"fecha veh max",list(gg.loc[gg.vehiculos==gg.vehiculos.max(),"fecha"].dt.date),"cond max fechas",list(gg.loc[gg.conductores==gg.conductores.max(),"fecha"].dt.date))
dp=ng.leer_pronostico(pron,"2023-12-01","punto"); _,cp=ng.dimensionar_corredores(dp,params)
for cor,gg in cp.groupby("corredor"): print("punto",cor,gg.vehiculos.min(),gg.vehiculos.max(),list(gg.loc[gg.vehiculos==gg.vehiculos.max(),"fecha"].dt.date))
# horas vs ocupacion
for v in (-0.1,0.1):
    _,a=ng.dimensionar_corredores(d30,ng.aplicar_variacion(params,"ocupacion_objetivo",v))
    _,b=ng.dimensionar_corredores(d30,ng.aplicar_variacion(params,"horas_operacion_h",v))
    _,cc=ng.dimensionar_corredores(d30,ng.aplicar_variacion(params,"capacidad_pasajeros",v))
    diff=(a.vehiculos.values-b.vehiculos.values)
    print("v",v,"ocup vs horas veh difieren en",(diff!=0).sum(),"de",len(diff),"valores",sorted(set(diff)), "por corredor", a.assign(d=diff!=0).groupby("corredor").d.sum().to_dict())
    print("  ocup vs cap veh diff",(a.vehiculos.values!=cc.vehiculos.values).sum(),"cond diff",(a.conductores.values!=cc.conductores.values).sum())
    print("  maxes ocup",a.groupby("corredor").vehiculos.max().to_dict(),"horas",b.groupby("corredor").vehiculos.max().to_dict())
# recorrido
base=c.groupby("corredor")[["vehiculos","conductores"]].max()
for p in ("tiempo_recorrido_h","tiempo_ciclo_h","jornada_efectiva_h","ausentismo","umbral_segundo_conductor_h"):
  for v in (-0.1,0.1):
    try:
        _,x=ng.dimensionar_corredores(d30,ng.aplicar_variacion(params,p,v))
        print(p,v,(x.groupby("corredor")[["vehiculos","conductores"]].max()-base).to_dict())
    except ValueError as e: print(p,v,"ERR",str(e)[:80])
for r in params["por_ruta"]:
    t=params["por_ruta"][r]["tiempo_recorrido_h"]
    for f in (0.9,1,1.1):
        k=op.tripulacion(t*f,g["umbral_segundo_conductor_h"],g["jornada_efectiva_h"])
        print(r,f,t*f,"k",k,"L",op.piernas_por_conductor(t*f,k,g["jornada_efectiva_h"]) if hasattr(op,"piernas_por_conductor") else None)
for v in ("q0.9","punto"):
    dd=ng.leer_pronostico(pron,"2023-12-01",v); _,cc=ng.dimensionar_corredores(dd,params)
    s=cc.groupby("fecha")[["vehiculos","conductores"]].sum()
    print(v,"pico simultaneo veh",s.vehiculos.max(),s.vehiculos.idxmax().date(),"cond",s.conductores.max(),s.conductores.idxmax().date(),"suma maximos",cc.groupby("corredor").vehiculos.max().sum())
