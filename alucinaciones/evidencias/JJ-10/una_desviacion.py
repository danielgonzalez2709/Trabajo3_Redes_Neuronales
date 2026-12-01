# ¿Algún modelo supera al esperado del azar por más de una desviación entre semillas? (afirmación de docs/aportes/etica_m3.md)
# Recorre todas las métricas de acierto de summary.json (todas menos cobertura) de los cuatro modelos.
import json
R = 'C:/Repositorios/Trabajo3_Redes_Neuronales/'
s = json.load(open(R + 'results/data/m3/summary.json', encoding='utf-8'))
az = s['linea_base_aleatoria_analitica']['global']
n = 0
for m, d in s['modelos'].items():
    for k, v in d['metricas'].items():
        if k.startswith('cobertura'):
            continue
        n += 1
        dif = v['media'] - az[k]
        if dif > v['desviacion']:
            print(f'{m} {k}: media {v["media"]:.5f}, azar {az[k]:.5f}, diferencia {dif:.5f} > desviación {v["desviacion"]:.5f}')
print('métricas revisadas:', n)
h = json.load(open(R + 'results/data/m3/negocio/hipotesis_modelado.json', encoding='utf-8'))
for x in h['hipotesis']['H-M3-8']['frente_al_azar']:
    if x['modelo'] == 'popularidad' and x['k'] == 1:
        print('IC 95 % de esa diferencia (bootstrap de usuarios, hipotesis_modelado.json):', [round(v, 4) for v in x['ic95']])
