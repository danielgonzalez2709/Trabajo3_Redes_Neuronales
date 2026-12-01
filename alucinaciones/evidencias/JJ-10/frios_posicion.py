# Reproduce (semilla 0, modelo guardado, sin reentrenar) la posición de los destinos fríos frente a los que tienen train.
import sys, numpy as np, pandas as pd
R = 'C:/Repositorios/Trabajo3_Redes_Neuronales'
sys.path.insert(0, R)
from src.m3_recomendacion import exportar
c = exportar.cargar_modelo(R + '/models/m3', R + '/data/processed/m3')
inter = pd.read_parquet(R + '/data/processed/m3/interacciones.parquet')
tr = set(inter[inter.split == 'train'].destino_id.astype(int))
prueba = sorted(inter[inter.split == 'prueba'].usuario_id.astype(int).unique())
S = c.modelo.puntuar(prueba)
cat = [int(x) for x in c.modelo.catalogo]
frio = np.array([d not in tr for d in cat])
conocido = inter[inter.split.isin(['train', 'validacion'])].groupby('usuario_id').destino_id.apply(lambda s: set(map(int, s))).to_dict()
frac, rk, top10 = [], [], 0
for r, u in enumerate(prueba):
    m = np.array([d not in conocido.get(u, set()) for d in cat])
    s = S[r, m]; f = frio[m]
    frac.append(np.mean(s[~f] < s[f].max()))
    orden = np.argsort(-s, kind='stable'); rango = np.empty(len(s), int); rango[orden] = np.arange(1, len(s) + 1)
    rk.append(rango[f].min()); top10 += int(f[orden[:10]].sum())
frac = np.array(frac); rk = np.array(rk)
print('usuarios de prueba', len(prueba), 'fríos', int(frio.sum()))
print('fracción de destinos con train por debajo del mejor frío: min %.3f mediana %.3f max %.3f' % (frac.min(), np.median(frac), frac.max()))
print('mejor posición de un frío: min', rk.min(), 'mediana', np.median(rk))
print('fríos en el top-10 (orden estable):', top10)
