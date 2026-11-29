"""Auditor AN-1, ataque 1: 49 orígenes (9 val + 40 prueba) + origen = fin, modelos de Camila, datos reales, 9 alteraciones.
Uso (raíz): PYTHONPATH=. .venv/bin/python alucinaciones/evidencias/AN-1/ataque_1_perturbacion_exhaustiva.py"""
import itertools, time
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
import numpy as np, pandas as pd
from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev, referencia as ref

S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet")
C = pd.read_parquet("data/processed/m1/calendario.parquet")
P = ev.construir_particion(load_config("configs/m1/evaluacion.yaml"))
F = pd.to_datetime(S["fecha"])
Q = [0.5, 0.75, 0.9, 0.95]

def modelo(nombre, fin):
    return ref.construir_modelos(apply_overrides(load_config("configs/m1/referencia.yaml"),
                                 [f"datos.fin_entrenamiento={fin}", f"modelos=[{nombre}]"]))[0]

def con(s, filas, f):
    s = s.copy(); s["pasajeros"] = s["pasajeros"].astype(float); s.loc[filas, "pasajeros"] = f(s.loc[filas, "pasajeros"]); return s

def alteradas(o):
    fut = F > pd.Timestamp(o)
    rng = np.random.default_rng(1)
    yield "x1000", con(S, fut, lambda x: x * 1000 + 1)
    yield "aleatoria", con(S, fut, lambda x: rng.integers(0, 20000, len(x)))
    yield "ceros", con(S, fut, lambda x: x * 0)
    yield "negativos", con(S, fut, lambda x: -x - 1)
    b = S.copy(); b.loc[fut, ["pasajeros", "sin_registro"]] = [0, True]; yield "sin_registro", b
    m = fut & (np.arange(len(S)) % 3 == 0); b = S.copy(); b.loc[m, "sin_registro"] = True; yield "NaN salpicado", b
    yield "truncada", S[~fut]
    sig = S.copy(); sig["fecha"] = [f + timedelta(days=1095) for f in sig["fecha"]]
    yield "filas 2024-26 añadidas", pd.concat([S, sig], ignore_index=True)
    yield "reordenada", S.sample(frac=1, random_state=3)
    yield "anterior a inicio x1000", con(S, F < pd.Timestamp(P.inicio_entrenamiento), lambda x: x * 1000 + 1)

def ajusta(nombre, fin, s, c=C):
    m = modelo(nombre, fin); m.ajustar(ev._entrada_de_ajustar(ev.mascara_observada(s)), c.copy()); return m

def iguales(a, b):
    return a.reset_index(drop=True).equals(b.reset_index(drop=True))

def trabajo(arg):
    nombre, fin, o = arg
    base = ajusta(nombre, fin, S); p0 = base.pronosticar(o, 30, Q); par0 = base.parametros()
    malos = []
    n = 0
    for et, s in alteradas(o):
        m = ajusta(nombre, fin, s); n += 1
        if not iguales(p0, m.pronosticar(o, 30, Q)): malos.append((nombre, str(fin), str(o), et, "pronóstico"))
        if any(not np.array_equal(par0[r][k], m.parametros()[r][k]) for r in par0 for k in par0[r]):
            malos.append((nombre, str(fin), str(o), et, "parámetros"))
    # control: ayer
    n_ctrl = int(not iguales(p0, ajusta(nombre, fin, con(S, F == pd.Timestamp(o), lambda x: x * 1000 + 1)).pronosticar(o, 30, Q)))
    return n, n_ctrl, malos

if __name__ == "__main__":
    t = time.time()
    casos = [(P.fin_busqueda, P.fin_busqueda)] + [(P.fin_busqueda, o) for o in P.origenes_validacion] + \
            [(P.fin_entrenamiento, P.fin_entrenamiento)] + [(P.fin_entrenamiento, o) for o in P.origenes_prueba]
    args = [(n, f, o) for n in ("ingenuo_estacional", "regresion_calendario") for f, o in casos]
    with ProcessPoolExecutor(6) as ex: res = list(ex.map(trabajo, args))
    print("casos (modelo, fin, origen):", len(args), "comparaciones:", sum(r[0] for r in res),
          "controles que sí cambian:", sum(r[1] for r in res), "/", len(res))
    malos = list(itertools.chain(*[r[2] for r in res]))
    print("DIFERENCIAS:", len(malos)); [print("  ", x) for x in malos[:20]]
    print(f"{time.time()-t:.0f} s")
