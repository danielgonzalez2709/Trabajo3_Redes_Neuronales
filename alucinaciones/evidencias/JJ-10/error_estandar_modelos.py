# Error estándar del Recall@K de cada modelo: binomial de una evaluación, sqrt(p(1-p)/606), frente al de la media de 30 semillas
# (desviación entre usuarios del acierto de cada usuario promediado en las 30 semillas / sqrt(606)). Solo lectura.
import numpy as np, pandas as pd
R = 'C:/Repositorios/Trabajo3_Redes_Neuronales/'
r = pd.read_parquet(R + 'results/data/m3/recomendaciones_prueba.parquet')
it = pd.read_parquet(R + 'data/processed/m3/interacciones.parquet')
obj = it[it.split == 'prueba'].set_index('usuario_id').destino_id
r['hit'] = r.destino_id.values == obj.loc[r.usuario_id].values
n = 606
for K in (5, 10):
    hb = (r[r.rango <= K].groupby(['modelo', 'semilla', 'usuario_id']).hit.any().astype(float)
          .groupby(['modelo', 'usuario_id']).mean().unstack('modelo'))
    for m in hb:
        p = hb[m].mean()
        print(f'Recall@{K} {m}: media {p:.5f} | SE binomial de una evaluación {np.sqrt(p*(1-p)/n):.5f} '
              f'| SE de la media de 30 semillas {hb[m].std(ddof=1)/np.sqrt(n):.5f}')
