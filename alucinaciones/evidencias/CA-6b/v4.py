exec(open('v2.py').read().split("res={}")[0])
dem,_=demanda('2023-12-01','q0.9')
def tot(o):
    df=pd.DataFrame([dict(corredor=c,fecha=f,**v) for (c,f),v in o.items()])
    m=df.groupby('corredor')[['veh','cn']].max(); return int(m.veh.sum()),int(m.cn.sum()),m
def valida(P):
    g=P['globales']
    if g['jornada_efectiva_h']*(7-g['dias_descanso_semana'])>g['jornada_max_semanal_h']+E: return 'J_ef*(7-s)=%.2f>42'%(g['jornada_efectiva_h']*6)
    if g['jornada_efectiva_h']>g['jornada_max_diaria_h']: return 'J_ef>Jmax'
    for r,p in P['por_ruta'].items():
        if p['tiempo_ciclo_h']<2*p['tiempo_recorrido_h']: return f'{r} ciclo {p["tiempo_ciclo_h"]:.2f}<2t={2*p["tiempo_recorrido_h"]}'
        if min(1,g['ocupacion_objetivo']*p['multiplicador_ocupacion'])>=1: pass
    return ''
rows=[('base',0.0,*tot(dim(dem,P))[:2],'')]
for v in (-0.1,0.1): rows.append(('demanda',v,*tot(dim(dem,P,1+v))[:2],''))
detail={}
for par in ['ocupacion_objetivo','horas_operacion_h','jornada_efectiva_h','ausentismo','umbral_segundo_conductor_h','tiempo_ciclo_h','tiempo_recorrido_h','capacidad_pasajeros']:
    for v in (-0.1,0.1):
        Q=copy.deepcopy(P)
        if par in Q['globales']: Q['globales'][par]*=1+v
        elif par=='capacidad_pasajeros':
            for c in Q['por_clase']: Q['por_clase'][c][par]*=1+v
        else:
            for r in Q['por_ruta']: Q['por_ruta'][r][par]*=1+v
        w=valida(Q)
        if w: rows.append((par,v,None,None,w)); continue
        a,b,m=tot(dim(dem,Q)); rows.append((par,v,a,b,'')); detail[(par,v)]=m
    if par=='ocupacion_objetivo':
        print('rho_r max con +10%:', max(1.1*0.61*p['multiplicador_ocupacion'] for p in P['por_ruta'].values()))
for r in rows: print(r)
sc=pd.read_csv(R+'/results/data/m1/negocio/sensibilidad.csv')
mine=pd.DataFrame(rows,columns=['parametro','variacion','vt','ct','av'])
mm=sc.merge(mine,on=['parametro','variacion'])
print('mismatch:', mm[(mm.vehiculos_total.fillna(-1)!=mm.vt.fillna(-1))|(mm.conductores_total.fillna(-1)!=mm.ct.fillna(-1))])
print('aviso rows', mm[mm.aviso.notna()][['parametro','variacion','av']].to_string())
# per-corredor tie detail
for v in (-0.1,0.1):
    print(v); print(pd.concat({p:detail[(p,v)] for p in ['ocupacion_objetivo','horas_operacion_h','capacidad_pasajeros']},axis=1))
# per-day tie occupation vs horas vehicles
for v in (-0.1,0.1):
    Qo=copy.deepcopy(P); Qo['globales']['ocupacion_objetivo']*=1+v
    Qh=copy.deepcopy(P); Qh['globales']['horas_operacion_h']*=1+v
    Qc=copy.deepcopy(P)
    for c in Qc['por_clase']: Qc['por_clase'][c]['capacidad_pasajeros']*=1+v
    o1,o2,o3=dim(dem,Qo),dim(dem,Qh),dim(dem,Qc)
    nd=sum(o1[k]['veh']!=o2[k]['veh'] for k in o1); nc=sum(o1[k]['veh']!=o3[k]['veh'] or o1[k]['cn']!=o3[k]['cn'] for k in o1)
    print(v,'dias donde veh(ocup)!=veh(horas):',nd,'de',len(o1),'; ocup vs cap distintos:',nc)
    for k in o1:
        if o1[k]['veh']!=o2[k]['veh']: print('   ',k,o1[k]['veh'],o2[k]['veh'],o1[k]['desp_ida'],o1[k]['desp_reg'],o2[k]['desp_ida'],o2[k]['desp_reg'])
