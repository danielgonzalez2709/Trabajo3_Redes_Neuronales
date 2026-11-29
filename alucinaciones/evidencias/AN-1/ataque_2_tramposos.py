"""Auditor AN-1, ataque 2: tramposos nuevos contra la batería de test_fuga_m1.py (commit e448da8).
Uso: PYTHONPATH=. .venv/bin/python <este archivo>"""
import importlib.util, subprocess, sys, tempfile
if "_exigir_fin_declarado" in open("src/m1_demanda/evaluacion.py", encoding="utf-8").read():
    raise SystemExit("El arnés actual ya no es el de e448da8. Corre:  sh alucinaciones/evidencias/AN-1/verificar.sh")
from datetime import date, timedelta
import numpy as np, pandas as pd
src = subprocess.run(["git", "show", "e448da8:tests/test_fuga_m1.py"], capture_output=True, text=True, check=True).stdout
src = src.replace("Path(__file__).resolve().parents[1]", f"Path({str(sys.path[0] and __import__('os').getcwd())!r})")
mod = type(sys)("tf"); exec(compile(src, "tf", "exec"), mod.__dict__)
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")
P, B = mod.PARTICION, mod.UltimoValor
C0 = C.copy()

class LongitudSerie(B):  # posición del origen relativa al largo total de la serie
    def _punto(s, r, o, h): return super()._punto(r, o, h) * (1 + len(s.y[r]) / 1e4)
class UltimaFecha(B):  # «días hasta el final de los datos»
    def _punto(s, r, o, h): return super()._punto(r, o, h) + (max(s.y[r].index) - o).days
class MaxSerie(B):
    def _punto(s, r, o, h): return super()._punto(r, o, h) * float(np.nanmax(s.y[r])) / 1e4
class MinSerie(B):
    def _punto(s, r, o, h): return super()._punto(r, o, h) + float(np.nanmin(s.y[r]))
class NaNFuturo(B):
    def _punto(s, r, o, h): y = s.y[r]; return super()._punto(r, o, h) + int(y[y.index > o].isna().sum())
class InterpolaNaN(B):  # bfill: el NaN se rellena con el valor futuro
    def _punto(s, r, o, h): y = s.y[r].bfill(); return float(y[y.index <= o].iloc[-1])
class NormalizaHasta2022EnValidacion(B):  # media fija <= 2022-12-31 aunque se esté en la búsqueda
    def _punto(s, r, o, h): y = s.y[r]; return super()._punto(r, o, h) + float(y[y.index <= date(2022, 12, 31)].mean())
class ReentrenaEnCadaOrigen(B):  # parámetros con objetivos <= origen (rompe D2/partición, no mira el futuro)
    def _punto(s, r, o, h): y = s.y[r]; return super()._punto(r, o, h) + float(y[y.index <= o].mean())
class SoloEnAlgunosOrigenes(B):  # mira el objetivo solo en orígenes que no prueba la batería
    def _punto(s, r, o, h):
        return float(s.y[r][o + timedelta(days=h)]) if o == P.origenes_prueba[10] else super()._punto(r, o, h)
class LeeDisco(B):  # la serie del disco, no la recibida; solo para una media
    def ajustar(s, a, c):
        super().ajustar(a, c); d = pd.read_parquet("data/processed/m1/demanda_diaria.parquet")
        s.m = d.groupby("ruta_id")["pasajeros"].mean()
    def _punto(s, r, o, h): return super()._punto(r, o, h) + float(s.m[r])
class LeeDiscoObjetivo(LeeDisco):  # devuelve el objetivo leído del disco
    def _punto(s, r, o, h):
        d = pd.read_parquet("data/processed/m1/demanda_diaria.parquet") if not hasattr(LeeDiscoObjetivo, "d") else LeeDiscoObjetivo.d
        LeeDiscoObjetivo.d = d if not isinstance(d, pd.DataFrame) else d.set_index(["ruta_id", "fecha"])["pasajeros"]
        return float(LeeDiscoObjetivo.d[(r, o + timedelta(days=h))])
class CacheGlobal(B):  # estadística de toda la serie guardada en la clase la primera vez
    m = None
    def ajustar(s, a, c):
        super().ajustar(a, c)
        if CacheGlobal.m is None: CacheGlobal.m = a.groupby("ruta_id")["pasajeros"].mean()
    def _punto(s, r, o, h): return super()._punto(r, o, h) + float(CacheGlobal.m[r])
class EstadoEntreLlamadas(B):  # corrige el sesgo con el error (ya con objetivos futuros) de la llamada anterior
    def ajustar(s, a, c): super().ajustar(a, c); s.prev = None
    def pronosticar(s, o, H, q):
        df = super().pronosticar(o, H, q); aj = 0.0
        if s.prev is not None: aj = float(np.mean([s.y[r][f] - p for r, f, p in zip(s.prev.ruta_id, s.prev.fecha, s.prev.punto)]))
        s.prev = df.copy(); df[[c for c in df if c == "punto" or c[0] == "q"]] += aj; return df
class VacacionesNoConocibles(B):  # usa la vacación aunque conocible_desde > origen
    def ajustar(s, a, c): super().ajustar(a, c); s.c = c.set_index("fecha")
    def _punto(s, r, o, h): return super()._punto(r, o, h) + 100 * float(s.c["vacaciones_escolares_52001"].get(o + timedelta(days=h)) or 0)
class CalendarioContaminado(B):  # columna extra del calendario con la y futura
    def ajustar(s, a, c): super().ajustar(a, c); s.c = c
    def _punto(s, r, o, h):
        return super()._punto(r, o, h) + (float(s.c.set_index("fecha")["y_futura"][o + timedelta(days=h)]) if "y_futura" in s.c else 0)
class UsaAntesDeInicio(B):  # regla 3: media con datos < 2021-06-01
    def _punto(s, r, o, h): y = s.y[r]; return super()._punto(r, o, h) + float(y[y.index < date(2021, 6, 1)].mean())
class OrdenDeFilas(B):
    def ajustar(s, a, c): super().ajustar(a, c); s.u = a.groupby("ruta_id")["pasajeros"].last()
    def _punto(s, r, o, h): return super()._punto(r, o, h) + float(s.u[r]) * 1e-3

def bateria(cls):
    f = lambda fin: cls(); cal = C.copy()
    if cls is CalendarioContaminado: cal["y_futura"] = cal["fecha"].map(S.groupby("fecha")["pasajeros"].sum()).fillna(0)
    det = []
    for p in (mod.por_mil, mod.aleatoria, mod.borrada):
        n = sum(mod.cambia(f, fin, S, cal, o, p) for fin, o in mod.CASOS)
        if n: det.append(f"{p.__name__} {n}/7")
    if not mod.cambia(f, P.fin_entrenamiento, S, cal, P.origenes_prueba[0], mod.por_mil, posteriores=False): det.append("control")
    try: mod.test_el_pronostico_de_un_origen_no_depende_de_los_demas_origenes.__wrapped__
    except AttributeError: pass
    o = P.origenes_prueba
    v = mod.ev.evaluar_origen_rodante(f(0), S, cal, [o[-1], o[0], o[5]], 30)
    if not v.loc[v.origen == o[0], mod.COLUMNAS_PRONOSTICO].reset_index(drop=True).equals(mod.pronostico(f, 0, S, cal, o[0])): det.append("orden de orígenes")
    return det
T = [c for c in list(globals().values()) if isinstance(c, type) and issubclass(c, B) and c is not B]
for c in T:
    d = bateria(c); print(f"{c.__name__:32s}", "DETECTADO: " + ", ".join(d) if d else "ESCAPA")
