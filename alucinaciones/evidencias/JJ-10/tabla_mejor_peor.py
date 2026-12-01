import json,re
R='C:/Repositorios/Trabajo3_Redes_Neuronales/'
s=json.load(open(R+'results/data/m3/summary.json',encoding='utf-8'))
L=open(R+'blog/secciones/07-m3-recomendacion.md',encoding='utf-8').read().splitlines()
mp={'Precision':'precision','Recall (= acierto)':'recall','NDCG':'ndcg','Cobertura':'cobertura','Acierto por lugar':'acierto_por_lugar'}
mods=['popularidad','mf_als','aleatorio','red']
f=lambda x: ('%.4f'%x).replace('.',',')
bad=0
for i in range(1143,1161):
    c=[x.strip() for x in L[i].strip('|').split('|')]
    met=mp[c[0]];K=c[1]
    for j,m in enumerate(mods):
        d=s['modelos'][m]['metricas']['%s@%s'%(met,K)]
        exp='%s / %s'%(f(d['mejor']),f(d['peor']))
        if exp!=c[2+j]: bad+=1; print('MISMATCH',i+1,c[0],K,m,c[2+j],exp)
print('mismatches',bad)
