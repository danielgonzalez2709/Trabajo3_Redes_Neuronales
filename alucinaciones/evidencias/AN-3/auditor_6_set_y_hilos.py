"""Auditor AN-3, 2.ª vuelta: `--set` hostiles por la CLI real, API con particiones ajenas y caminos fuera de `hilos_fijos`.
Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_6_set_y_hilos.py   (salida en carpeta temporal)"""
import contextlib, io, os, sys, tempfile
from dataclasses import replace
from datetime import date
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ)); os.chdir(RAIZ)
import pandas as pd, torch
from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev, redes as rd, ventanas as ve
TMP = Path(tempfile.mkdtemp()); entrenos = []; orig = rd._preparar_entrenador
rd._preparar_entrenador = lambda *a: entrenos.append(1) or orig(*a)
DIM = ["modelo.unidades=8", "entrenamiento.tam_lote=1024", "entrenamiento.max_epocas=1"]
Q = {"control (sin fechas)": [], "ultimo_origen": ["particion.validacion.ultimo_origen='2023-06-01'"], "fin_busqueda=2022-12-31": ["datos.fin_busqueda='2022-12-31'"],
     "fin_busqueda=2022-12-01": ["datos.fin_busqueda='2022-12-01'"], "fin_ent+ultimo": ["datos.fin_entrenamiento='2023-12-31'", "particion.validacion.ultimo_origen='2023-12-01'"],
     "fin_ent 2023-03-03": ["datos.fin_entrenamiento='2023-03-03'", "particion.validacion.ultimo_origen='2023-02-01'"],
     "4 claves": ["datos.fin_entrenamiento='2023-12-01'", "datos.fin_busqueda='2023-06-30'", "particion.validacion.ultimo_origen='2023-11-01'", "particion.prueba.n_origenes=1"],
     "inicio 2021-01-01": ["datos.inicio_entrenamiento='2021-01-01'"], "paso_dias=1": ["particion.validacion.paso_dias=1"], "fecha sin comillas": ["datos.fin_busqueda=2022-09-29"],
     "misma fecha sin comillas": ["datos.fin_busqueda=2022-09-30"], "fecha equivalente 20220930 (entero)": ["datos.fin_busqueda=20220930"], "fecha equivalente '30-09-2022'": ["datos.fin_busqueda='30-09-2022'"],
     "paso_dias=7.9 (int() lo trunca)": ["particion.validacion.paso_dias=7.9"], "n_origenes=48": ["particion.prueba.n_origenes=48"], "horizonte=14": ["particion.horizonte=14"],
     "hilos=8": ["hilos=8"], "hilos='1'": ["hilos='1'"], "diaria alterada (otra serie)": [f"datos.diaria={TMP / 'otra.parquet'}"]}
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")
S.assign(fecha=[(pd.Timestamp(f) - pd.Timedelta(days=364)).date() for f in S["fecha"]]).to_parquet(TMP / "otra.parquet")
print("== A. CLI con --set hostil")
for i, (n, x) in enumerate(Q.items()):
    entrenos.clear(); d = TMP / f"o{i}"; arg = ["--config", "configs/m1/base.yaml"]
    for o in [*DIM, f"salida.carpeta={d}", *x]: arg += ["--set", o]
    try:
        with contextlib.redirect_stdout(io.StringIO()): rd._cli(arg)
        r = "CORRE  "
    except Exception as e: r = f"RECHAZA {type(e).__name__}: {str(e)[:120]}"
    print(f"{n:38s} entrenó={bool(entrenos)!s:5s} archivos={len(list(d.rglob('*.json'))) if d.exists() else 0} {r}")
print("\n== B. API: curva con otra partición")
CFG = apply_overrides(load_config("configs/m1/base.yaml"), DIM); P = ev.construir_particion(CFG)
otra = apply_overrides(CFG, Q["4 claves"])
for n, c, p in (("partición ajena a la cfg", CFG, replace(P, fin_entrenamiento=date(2023, 12, 31))), ("cfg y partición movidas JUNTAS (API, sin main)", otra, ev.construir_particion(otra))):
    try: k = rd.curva_de_aprendizaje(c, S, C, p, 1); print(f"ACEPTA {n}: fin={k['fin']} n_val={k['n_val']}")
    except Exception as e: print(f"RECHAZA {n}: {str(e)[:100]}")
print("\n== C. ¿Qué forward/paso corre fuera de hilos_fijos? (proceso con 5 hilos, cfg hilos=1; se anota cada forward de RedDemanda y cada paso)")
torch.set_num_threads(5); vistos = {}; pila = []
import traceback
def anota(que):
    q = [f.name for f in traceback.extract_stack() if f.filename.endswith("redes.py") and f.name not in ("_llamada", "forward", "_entradas_decodificador", "_perdida_lote")]
    vistos.setdefault((que, torch.get_num_threads(), " > ".join(q[:4])), 0); vistos[(que, torch.get_num_threads(), " > ".join(q[:4]))] += 1
fw, ps = rd.RedDemanda.forward, rd.Entrenador._paso
rd.RedDemanda.forward = lambda self, *a: anota("forward") or fw(self, *a)
rd.Entrenador._paso = lambda self, p: anota("paso") or ps(self, p)
ini = rd.RedDemanda.__init__
def nuevo(self, *a): anota("crear pesos"); ini(self, *a)
rd.RedDemanda.__init__ = nuevo
with contextlib.redirect_stdout(io.StringIO()): rd.main(apply_overrides(CFG, [f"salida.carpeta={TMP / 'c'}"]))
for k, v in sorted(vistos.items(), key=str): print(f"  {k[0]:11s} hilos={k[1]} ×{v}  {k[2]}")
print("hilos del proceso al terminar:", torch.get_num_threads())
print("perdida_de llamada directamente (API pública):", end=" "); vistos.clear()
s = ve.leer_serie(S); e = rd._preparar_entrenador(CFG, s, C, P.fin_busqueda, 1); rd.perdida_de(e.red, e.ejemplos, CFG); e.epoca(); print({k[:2] for k in vistos})
print("\n== D. Dos hilos de Python (p. ej. Optuna n_jobs=2): hilos_fijos es estado GLOBAL del proceso")
import threading, time
torch.set_num_threads(5); salida = []
def uno(h, t0, t1):
    time.sleep(t0)
    with rd.hilos_fijos({"hilos": h}): time.sleep(t1); salida.append((h, torch.get_num_threads()))
hs = [threading.Thread(target=uno, args=a) for a in ((1, 0, .2), (3, .1, .3))]; [h.start() for h in hs]; [h.join() for h in hs]
print("(hilos pedidos, hilos vistos):", salida, "| hilos del proceso al terminar (era 5):", torch.get_num_threads())
