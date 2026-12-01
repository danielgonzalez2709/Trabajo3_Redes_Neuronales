# Error estándar de las diferencias de Recall@K entre modelos: binomial independiente (el del blog) frente a
# bootstrap pareado de usuarios sobre el acierto de cada usuario promediado en las 30 semillas (el método de H-M3-7).
import numpy as np, pandas as pd
R = 'C:/Repositorios/Trabajo3_Redes_Neuronales/'
r = pd.read_parquet(R + 'results/data/m3/recomendaciones_prueba.parquet')
it = pd.read_parquet(R + 'data/processed/m3/interacciones.parquet')
obj = it[it.split == 'prueba'].set_index('usuario_id').destino_id
r['hit'] = r.destino_id.values == obj.loc[r.usuario_id].values
n = 606
for K in (5, 10):
    hk = r[r.rango <= K].groupby(['modelo', 'semilla', 'usuario_id']).hit.any().astype(float)
    hb = hk.groupby(['modelo', 'usuario_id']).mean().unstack('modelo')          # acierto por usuario, promedio de 30 semillas
    hs = hk.unstack('semilla')                                                 # por semilla
    for a, b in [('red', 'popularidad'), ('red', 'mf_als'), ('red', 'aleatorio'), ('mf_als', 'popularidad')]:
        pa, pb = hb[a].mean(), hb[b].mean()
        se_bin = np.sqrt(pa*(1-pa)/n + pb*(1-pb)/n)
        d = hb[a] - hb[b]; se_par = d.std(ddof=1)/np.sqrt(n)
        rng = np.random.default_rng(2026); bs = d.values[rng.integers(0, n, (5000, n))].mean(1)
        ps = (hs.loc[a] - hs.loc[b]); se_seed = (ps.std(ddof=1)/np.sqrt(n)).mean()
        print(f'Recall@{K} {a}-{b}: dif {d.mean():.5f} | SE binomial indep. {se_bin:.5f} (x{d.mean()/se_bin:.2f}) '
              f'| SE pareado por semilla (media) {se_seed:.5f} | SE pareado promedio 30 semillas {se_par:.5f} (x{d.mean()/se_par:.2f}) '
              f'IC95 bootstrap [{np.percentile(bs,2.5):.5f}, {np.percentile(bs,97.5):.5f}]')
