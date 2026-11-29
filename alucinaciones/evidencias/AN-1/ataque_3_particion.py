"""Auditor AN-1, ataque 3: partición, A2, métricas y reglas 0.9/3. Uso: PYTHONPATH=. .venv/bin/python <este archivo>"""
from dataclasses import replace
from datetime import date, timedelta
import numpy as np, pandas as pd
from src.comun.config import load_config, apply_overrides
from src.m1_demanda import evaluacion as ev, referencia as ref
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")
P = ev.construir_particion(load_config("configs/m1/evaluacion.yaml")); U = pd.Timestamp
def modelo(nombre="regresion_calendario", fin=P.fin_entrenamiento):
    return ref.construir_modelos(apply_overrides(load_config("configs/m1/referencia.yaml"),
                                 [f"datos.fin_entrenamiento={fin}", f"modelos=[{nombre}]"]))[0]
def total(t, m="mase"): return round(float(t.query("agrupacion=='total' and ruta_id=='TODAS' and metrica==@m").valor.iloc[0]), 4)
def prueba(et, f):
    try: print(f"{et}: ACEPTADO -> {f()}")
    except Exception as e: print(f"{et}: RECHAZADO ({type(e).__name__}: {str(e)[:110]})")
obj = lambda os: {o + timedelta(days=h) for o in os for h in range(1, 31)}
V, T = obj(P.origenes_validacion), obj(P.origenes_prueba)
print("validación objetivos", min(V), max(V), "| prueba", min(T), max(T), "| cruce", len(V & T), "| huella", P.huella()[:12])
fa = set(pd.to_datetime(C.loc[C.fin_de_anio, "fecha"]).dt.date)
par = [(o, o + timedelta(days=h)) for o in P.origenes_prueba for h in range(1, 31)]
print("pares (origen, fecha) de prueba por ruta:", len(par), "; fin_de_anio:", sum(f in fa for _, f in par), "; fechas fin_de_anio:",
      len({f for _, f in par if f in fa}), "; orígenes con alguna:", len({o for o, f in par if f in fa}),
      "; pares 26-31 dic:", sum(f >= date(2023, 12, 26) for _, f in par), "; semana_santa:", int(C.set_index('fecha').semana_santa.reindex([f for _, f in par]).sum()))
print("prueba: fechas de 2023-01-01..", min(T), "sin evaluar:", (min(T) - date(2023, 1, 1)).days)
print("--- A2 / metricas()")
pv = ev.evaluar_origen_rodante(modelo(fin=P.fin_busqueda), S, C, P.origenes_validacion)
pt = ev.evaluar_origen_rodante(modelo(), S, C, P.origenes_prueba)
print("referencia: prueba/escala prueba", total(ev.metricas(pt, S, P)), " validación/escala búsqueda", total(ev.metricas(pv, S, P, P.fin_busqueda)))
prueba("validación con escala de prueba (defecto)", lambda: total(ev.metricas(pv, S, P)))
prueba("prueba con escala de búsqueda", lambda: total(ev.metricas(pt, S, P, P.fin_busqueda)))
prueba("prueba con fin_escala arbitrario 2022-07-15", lambda: total(ev.metricas(pt, S, P, date(2022, 7, 15))))
prueba("escala con fin_escala 2023-06-30", lambda: ev.escalas_por_ruta(S, P, date(2023, 6, 30)))
prueba("val + prueba mezcladas con escala de búsqueda", lambda: total(ev.metricas(pd.concat([pv, pt]), S, P, P.fin_busqueda)))
prueba("«validación» con origen 2022-12-15 (objetivos en 2023) y escala de búsqueda",
       lambda: total(ev.metricas(ev.evaluar_origen_rodante(modelo(fin=P.fin_busqueda), S, C, [date(2022, 12, 15)]), S, P, P.fin_busqueda)))
prueba("metricas() con solo 5 orígenes de prueba elegidos (los mejores)", lambda: total(ev.metricas(pt[pt.origen.isin(
       sorted(P.origenes_prueba, key=lambda o: (pt[pt.origen == o].y - pt[pt.origen == o].punto).abs().mean())[:5])], S, P)))
P2 = replace(P, fin_entrenamiento=date(2023, 6, 30))
prueba("Particion replace(fin_entrenamiento=2023-06-30) con prueba > esa fecha", lambda: total(ev.metricas(pt[pt.origen >= date(2023, 7, 1)], S, P2)))
prueba("  ídem con los 40 orígenes", lambda: total(ev.metricas(pt, S, P2)))
Sa = S.copy(); Sa.loc[Sa.anomalo, "sin_registro"] = True
prueba("serie con anomalo→sin_registro (regla 2) ", lambda: (total(ev.metricas(pt, Sa, P)), int(ev.metricas(pt, Sa, P).query("ruta_id=='TODAS' and agrupacion=='total'").n_dias.iloc[0]), "n_dias esperado", len(pt)))
print("--- el arnés no conoce el fin de train del modelo")
for f in (P.fin_entrenamiento, date(2023, 3, 3), date(2023, 12, 1), date(2023, 12, 31)):
    prueba(f"regresion_calendario con fin={f} evaluada en los 40 orígenes",
           lambda: (total(ev.metricas(ev.evaluar_origen_rodante(modelo(fin=f), S, C, P.origenes_prueba), S, P)), "mae", total(ev.metricas(ev.evaluar_origen_rodante(modelo(fin=f), S, C, P.origenes_prueba), S, P), "mae")))
print("--- huella: ¿cambia con horizonte / fin_busqueda / origenes_validacion?",
      [replace(P, horizonte=7).huella() != P.huella(), replace(P, fin_busqueda=date(2022, 6, 1)).huella() != P.huella(), replace(P, origenes_validacion=()).huella() != P.huella()])
print("--- calendario y regla 0.9")
for v in [c for c in C if c.startswith("vacaciones") and not c.endswith("desde")]:
    k = C[v + "_conocible_desde"]; f = pd.to_datetime(C.fecha); uso = C[v].notna() & f.between("2021-06-01", "2023-12-31")
    lead = (f - k).dt.days[uso]
    nv = [(o, o + timedelta(days=h)) for o in (*P.origenes_validacion, *P.origenes_prueba) for h in range(1, 31)]
    kk = k.copy(); kk.index = C.fecha
    print(v, "| NaT con valor", int((uso & k.isna()).sum()), "| días con antelación <30:", int((lead < 30).sum()),
          [str(x.date()) for x in f[uso][lead < 30].iloc[[0, -1]]] if (lead < 30).any() else "", "| pares val+prueba con conocible > origen:", sum(kk[T_] > U(o) for o, T_ in nv if pd.notna(kk[T_])))
print("--- columnas del calendario que llegan al modelo sin filtro:"); C2 = C.copy(); C2["y_futura"] = 1.0
class E_:
    def ajustar(s, a, b): s.c = list(b.columns); s.r = a
    def pronosticar(s, o, H, q): raise StopIteration
e = E_()
try: ev.evaluar_origen_rodante(e, S, C2, [P.origenes_prueba[0]])
except StopIteration: print("  y_futura llega:", "y_futura" in e.c, "| serie llega desde", min(e.r.fecha), "hasta", max(e.r.fecha))
