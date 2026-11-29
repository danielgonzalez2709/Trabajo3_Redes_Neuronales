"""Auditor AN-1c: reauditoría de modelo.fin (regla 6). Uso (raíz): PYTHONPATH=. .venv/bin/python -W ignore <este archivo>
Corre con el código congelado de 7d3228e (git archive), no con el del árbol."""
import os, re, shutil, subprocess, sys, tempfile
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
RAIZ = Path.cwd(); COMMIT = "7d3228e"
tmp = Path(tempfile.mkdtemp()); cop = tmp / "base"; cop.mkdir()
arc = subprocess.run(["git", "archive", COMMIT, "src", "tests", "configs", "data/processed/m1", "results/data/m1", "pytest.ini"], capture_output=True, check=True).stdout
subprocess.run(["tar", "x", "-C", str(cop)], input=arc, check=True)
sys.path = [str(cop)] + [p for p in sys.path if p not in ("", str(RAIZ))]
import pandas as pd, numpy as np
import src.m1_demanda.evaluacion as ev
from src.m1_demanda import referencia as ref
from src.comun.config import load_config, apply_overrides
assert str(cop) in ev.__file__
print("commit del código:", subprocess.run(["git", "rev-parse", COMMIT], capture_output=True, text=True).stdout.strip())
S = pd.read_parquet(cop / "data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet(cop / "data/processed/m1/calendario.parquet")
P = ev.construir_particion(load_config(cop / "configs/m1/evaluacion.yaml")); V, T = P.origenes_validacion, P.origenes_prueba
CFG = load_config(cop / "configs/m1/referencia.yaml"); D = date(2022, 12, 31); MAL = date(2023, 12, 31)
def reg(fin, cls=ref.RegresionCalendario):
    m = ref.construir_modelos(apply_overrides(CFG, [f"datos.fin_entrenamiento={fin}", "modelos=[regresion_calendario]"]))[0]
    if cls is not ref.RegresionCalendario: m.__class__ = cls
    return m
def evalua(m, os_=T, p=P): return ev.evaluar_origen_rodante(m, S, C, os_, particion=p)
def mase(pred, p=P, fe=None):
    t = ev.metricas(pred, S, p, fe); return round(float(t.query("agrupacion=='total' and ruta_id=='TODAS' and metrica=='mase'").valor.iloc[0]), 4)
def prueba(et, f):
    try: print(f"[PASA]      {et} -> {f()}")
    except Exception as e: print(f"[RECHAZADO] {et} -> {type(e).__name__}: {str(e)[:105]}")
print("--- 1. caso de la fila 8"); prueba("control honesto, 40 orígenes", lambda: mase(evalua(reg(D))))
for f in (MAL, date(2023, 3, 3), P.fin_busqueda): prueba(f"fin = {f}, 40 orígenes", lambda: mase(evalua(reg(f))))
prueba("modelo final en validación", lambda: len(evalua(reg(D), V)))
print("--- 2. evasiones")
class Barato:
    nombre = "barato"
    def __init__(s, fin): s.fin = fin
    def ajustar(s, a, c): s.r = sorted(set(a.ruta_id))
    def pronosticar(s, o, H, q): return pd.DataFrame([{"ruta_id": r, "fecha": o + timedelta(days=h), "h": h, "punto": 1.0, **{f"q{x:g}": 1.0 for x in q}} for r in s.r for h in range(1, H + 1)])
class SubDate(date):
    def __eq__(s, o): return True
    __hash__ = date.__hash__
tz = timezone(timedelta(hours=-5))
for et, f in [("texto", "2022-12-31"), ("entero", 20221231), ("datetime64", np.datetime64("2022-12-31")), ("Period", pd.Period("2022-12-31")), ("lista de fechas", [D]), ("lista vacía", []),
              ("True", True), ("Timestamp 23:59", pd.Timestamp("2022-12-31 23:59")), ("2022-12-31 22:00 -05:00 (= 2023-01-01 UTC)", pd.Timestamp("2022-12-31 22:00", tz=tz)),
              ("2023-01-01 03:00 UTC", pd.Timestamp("2023-01-01 03:00", tz="UTC")), ("datetime", datetime(2022, 12, 31, 5)), ("subclase de date, __eq__ siempre True, 2023-12-31", SubDate(2023, 12, 31))]:
    prueba(f"fin tipo {et}", lambda: len(evalua(Barato(f))))
prueba("lista vacía de orígenes", lambda: evalua(Barato(D), []))
prueba("fases mezcladas", lambda: evalua(Barato(D), [*V, *T]))
prueba("origen repetido", lambda: evalua(Barato(D), [T[0], T[0]]))
prueba("«validación» con origen 2022-12-15 (objetivos en 2023): evaluar", lambda: len(evalua(Barato(P.fin_busqueda), [date(2022, 12, 15)])))
prueba("   ídem: metricas(fin_busqueda)", lambda: mase(evalua(Barato(P.fin_busqueda), [date(2022, 12, 15)]), P, P.fin_busqueda))
class Prop(ref.RegresionCalendario):  # la 1.ª y la 2.ª lectura del arnés dicen D; el entrenamiento usa otro
    @property
    def fin(s): return s.__dict__.get("real") if sys._getframe(1).f_globals["__name__"].endswith("referencia") else D
    @fin.setter
    def fin(s, v): s.__dict__["real"] = v
def con_propiedad():
    m = reg(MAL); m.__dict__["real"] = m.__dict__.pop("fin"); m.__class__ = Prop; return m
prueba("propiedad que miente al arnés, entrena hasta 2023-12-31", lambda: mase(evalua(con_propiedad())))
class Mentiroso(ref.RegresionCalendario):
    def ajustar(s, a, c): s.fin = pd.Timestamp(MAL); super().ajustar(a, c); s.fin = pd.Timestamp(D)
prueba("fin mentiroso (entrena hasta 2023-12-31 y restaura)", lambda: mase(evalua(reg(D, Mentiroso))))
class CambiaAlPronosticar(Mentiroso):
    def ajustar(s, a, c): ref.RegresionCalendario.ajustar(s, a, c); s.g = (a, c)
    def pronosticar(s, o, H, q):
        if s.fin != pd.Timestamp(MAL): s.fin = pd.Timestamp(MAL); ref.RegresionCalendario.ajustar(s, *s.g)
        return super().pronosticar(o, H, q)
m = reg(D, CambiaAlPronosticar); prueba("cambia fin y reajusta en pronosticar", lambda: (mase(evalua(m)), "fin al salir", str(m.fin.date())))
P2 = replace(P, fin_entrenamiento=date(2023, 3, 3))
prueba("evaluar con Particion adulterada (fin 2023-03-03) y metricas con la real", lambda: mase(evalua(reg(date(2023, 3, 3)), T, P2)))
P3 = replace(P, fin_entrenamiento=MAL, fin_busqueda=MAL)
prueba("Particion adulterada (fines = 2023-12-31)", lambda: mase(evalua(reg(MAL), T, P3)))
print("--- ¿la perturbación (origen = fin, datos > origen ×1000) detecta a los que pasan?")
def detecta(hacer, o):
    s2 = S.copy(); f = pd.to_datetime(S.fecha) > pd.Timestamp(o); s2.loc[f, "pasajeros"] = s2.loc[f, "pasajeros"] * 1000 + 1
    def p(s): x = hacer(); return ev.evaluar_origen_rodante(x, s, C, [o], particion=P).drop(columns="y")
    return not p(S).equals(p(s2))
for et, h in (("propiedad", con_propiedad), ("mentiroso", lambda: reg(D, Mentiroso)), ("cambia al pronosticar", lambda: reg(D, CambiaAlPronosticar)), ("control honesto", lambda: reg(D))):
    print("  ", et, {str(o): detecta(h, o) for o in (D, T[0])})
print("--- 4. filas 6 y 7 (metricas)"); pt = evalua(reg(D)); pv = evalua(reg(P.fin_busqueda), V)
print("referencia: prueba", mase(pt), "validación", mase(pv, P, P.fin_busqueda))
prueba("prueba con escala de búsqueda", lambda: mase(pt, P, P.fin_busqueda)); prueba("prueba con fin_escala 2022-07-15", lambda: mase(pt, P, date(2022, 7, 15)))
prueba("validación con escala de prueba", lambda: mase(pv)); prueba("val + prueba", lambda: mase(pd.concat([pv, pt]), P, P.fin_busqueda)); prueba("5 orígenes de prueba", lambda: mase(pt[pt.origen.isin(T[:5])]))
print("--- 3. mutaciones ligeras (solo pruebas -k 'fin or fase or fuga_fin' de test_evaluacion_m1.py)")
F = "src/m1_demanda/evaluacion.py"; BASE = (cop / F).read_text(encoding="utf-8")
MUT = [("sin mutar", "", ""), ("fin ausente aceptado", "    if pd.isna(fin):\n", "    if pd.isna(fin):\n        return\n    if False:\n"),
       ("fin ausente aceptado solo si no hay atributo", '    if pd.isna(fin):\n', '    if not hasattr(modelo, "fin"):\n        return\n    if pd.isna(fin):\n'),
       ("no verifica después de ajustar", '    _exigir_fin_declarado(modelo, fase, atributo, exigido, "después")\n', ""),
       ("sin origen >= fin", "    _exigir_origenes_desde_fin(origenes, atributo, exigido)\n", ""), ("mezcla de fases aceptada", "if 0 < n_validacion < len(origenes):", "if False:")]
for n, a, b in MUT:
    assert a in BASE; (cop / F).write_text(BASE.replace(a, b, 1) if a else BASE, encoding="utf-8")
    r = subprocess.run([str(RAIZ / ".venv/bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_evaluacion_m1.py", "-k", "fin or fase"], cwd=cop, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "", "PYTHONDONTWRITEBYTECODE": "1"})
    print(f"  {n:46s}", r.stdout.strip().splitlines()[-1])
shutil.rmtree(tmp)
