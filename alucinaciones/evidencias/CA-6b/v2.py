import pickle, math, copy, json
import pandas as pd, numpy as np
from fractions import Fraction
R='/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales'
P,reg=pickle.load(open('params.pkl','rb'))
pred=pd.read_parquet(R+'/results/data/m1/pred_test_red_gru.parquet')
pred['origen']=pd.to_datetime(pred['origen']); pred['fecha']=pd.to_datetime(pred['fecha'])
E=1e-9
ceil=lambda x: math.ceil(x-E); floor=lambda x: math.floor(x+E)
NEAR=[]
def cap_ef(r,P):
    return sum(P['composicion_clases'][r][c]*P['por_clase'][c]['capacidad_pasajeros'] for c in P['composicion_clases'][r])
def dim(dem, P, dmult=1.0):
    """dem: dict (ruta, fecha)->D ; returns per corredor/fecha dict"""
    g=P['globales']; out={}
    desp={}
    for (r,f),D in dem.items():
        pr=P['por_ruta'][r]; rho=min(1, g['ocupacion_objetivo']*pr['multiplicador_ocupacion'])
        x=pr['fraccion_demanda_en_origen']*D*dmult/(cap_ef(r,P)*rho)
        if abs(x-round(x))<1e-6 and round(x)!=0: NEAR.append(('desp',r,f,x))
        desp[(r,f)]=max(0,ceil(x))
    for (r,f) in dem:
        rr=reg[r]; c=' | '.join(sorted((r,rr)))
        if r!=sorted((r,rr))[0]: continue
        pr=P['por_ruta'][r]
        a,b=desp[(r,f)],desp[(rr,f)]
        v=g['horas_operacion_h']/pr['tiempo_ciclo_h']
        veh=ceil(max(a,b)/v)
        t=pr['tiempo_recorrido_h']; J=g['jornada_efectiva_h']
        k=max(2 if t>g['umbral_segundo_conductor_h'] else 1, ceil(t/J))
        h=t/k; assert h<=J+E
        L=floor(J/h); Pn=2*max(a,b)
        cs=ceil(k*Pn/L)
        s=g['dias_descanso_semana']; aus=g['ausentismo']
        cn=ceil(cs/(1-aus)*7/(7-s))
        out[(c,f)]=dict(ida=r,regreso=rr,desp_ida=a,desp_reg=b,v=v,veh=veh,k=k,L=L,P=Pn,cs=cs,cn=cn)
    return out
def demanda(origen, col, ini=None, fin=None):
    s=pred[pred.origen==pd.Timestamp(origen)]
    if ini: s=s[(s.fecha>=ini)&(s.fecha<=fin)]
    return {(r,f):v for r,f,v in zip(s.ruta_id,s.fecha,s[col])}, s
res={}
for var,col in [('punto','punto'),('q0.9','q0.9'),('obs','y')]:
    dem,s=demanda('2023-12-01',col)
    if var=='punto': print('horizonte h', s.h.min(), s.h.max(), s.fecha.min(), s.fecha.max(), len(s), 'NaN y', s.y.isna().sum())
    res[var]=dim(dem,P)
fl=pd.read_csv(R+'/results/data/m1/negocio/flota_30d.csv',parse_dates=['fecha'])
# compare row by row
bad=0
for _,row in fl.iterrows():
    o=res[row.variante][(row.corredor,row.fecha)]
    if row.ruta_id==o['ida']: dp=o['desp_ida']
    else: dp=o['desp_reg']
    if (dp,o['veh'],o['cs'],o['cn'])!=(row.despachos,row.vehiculos,row.conductores_servicio,row.conductores): bad+=1; print('DIFF',row.to_dict(),o)
# demand also equal?
dpunto,_=demanda('2023-12-01','punto'); dq,_=demanda('2023-12-01','q0.9')
dd=max(abs(r.demanda-(dpunto if r.variante=='punto' else dq)[(r.ruta_id,r.fecha)]) for r in fl.itertuples())
print('filas',len(fl),'discrepancias',bad,'max |demanda diff|',dd)
print('NEAR integer desp', NEAR[:5], len(NEAR))
# maxima
def maxs(o, ini=None, fin=None):
    df=pd.DataFrame([dict(corredor=c,fecha=f,**v) for (c,f),v in o.items()])
    if ini: df=df[(df.fecha>=ini)&(df.fecha<=fin)]
    return df.groupby('corredor')[['veh','cs','cn']].max(), df
for var in res:
    m,_=maxs(res[var]); print(var); print(m, m.sum().to_dict())
pickle.dump(res,open('res.pkl','wb'))
