"""Auditor AN-4, ataque 3 (preguntas 3 y 6): caminos por --set y por la config; huella S9 y C2. Entrenamiento simulado salvo donde se dice.
Desde la raíz: .venv/bin/python -B alucinaciones/evidencias/AN-4/auditor_3_set_y_huella.py"""
import copy, io, json, shutil, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ))
import pandas as pd
from src.comun.config import apply_overrides, load_config
from src.comun.results import load_json, save_json
from src.m1_demanda import evaluacion as ev, hpo as hp, redes as rd
HPO = load_config(RAIZ / "configs/m1/hpo.yaml"); P = ev.construir_particion(HPO); TMP = Path(tempfile.mkdtemp(prefix="an4set_")); N = [0]
real = hp.evaluar_ensayo; vistos = []
def falso(cfg, s, c, p, sem):
    vistos.append(cfg); return {"valor": 1 + cfg["regularizacion"]["dropout"], "metricas": {}, "mejor_epoca": 1, "epoca_parada": 2, "n_parametros": 1, "tiempo_s": 0.0}
hp.evaluar_ensayo = falso
def corre(*o, editar=None, carpeta=None):
    """Como run.py: hpo.yaml + --set -> main. Devuelve 'CORRE' o el error."""
    N[0] += 1; vistos.clear(); carpeta = carpeta or TMP / f"s{N[0]}"
    try:
        cfg = apply_overrides(HPO, ["busqueda.n_ensayos=2", "busqueda.top_reevaluar=1", "busqueda.semillas_reevaluar=1", "busqueda.familias=[mlp]", f"salida.carpeta={carpeta}", *o])
        if editar: editar(cfg)
        with redirect_stdout(io.StringIO()): hp.main(cfg)
        return "CORRE", load_json(carpeta / hp.ARCHIVO)["evidencia"]
    except Exception as e:
        return f"{type(e).__name__}: {str(e).splitlines()[0][:110]}", None
_, ev0 = corre()
def linea(que, r):
    campos = [] if r[1] is None else [k for k in ev0 if r[1][k] != ev0[k]]
    print(f"{que:<74} | {r[0]}" + (f" | cambia la evidencia: {campos}" if r[1] else ""), flush=True)
print("== 3a. --set")
for o in ("datos.fin_busqueda='2022-11-30'", "datos.fin_busqueda=2022-09-30", "datos.fin_busqueda='2022-09-30 23:00'", "datos.fin_entrenamiento='2023-06-30'", "datos.inicio_entrenamiento='2021-01-01'",
          "particion.validacion.ultimo_origen='2022-11-24'", "particion.validacion.paso_dias=1", "particion.prueba.n_origenes=48", "particion.prueba.ultimo_origen='2022-12-31'", "particion.horizonte=14",
          "horizontes.tramos=[[1, 30]]", "horizontes.tramos=[[1, 7]]", "cuantiles=[0.1, 0.2, 0.3, 0.4]", "entrenamiento.epocas=5", "entrenamiento.epocas=0", "entrenamiento.max_epocas=3", "entrenamiento.paciencia=200",
          "semillas.base_seed=7", "busqueda.semilla_sampler=7", "hilos=4", "device=auto", "busqueda.objetivo=pinball",
          "datos.diaria=data/sintetico/m1/demanda_diaria.parquet", f"datos.calendario={TMP/'cal.parquet'}", "busqueda.espacio.comun.modelo.ventana=[7]", "predicciones=[results/otra.parquet]"):
    if "cal.parquet" in o:
        c = pd.read_parquet(RAIZ / HPO["datos"]["calendario"]); c["festivo"] = True; c.to_parquet(TMP / "cal.parquet")
    linea("--set " + o.replace(str(TMP), "<tmp>"), corre(o))
print("== 3b. claves prohibidas dentro de busqueda.espacio (editando/heredando hpo.yaml); aquí el ensayo es REAL (2 épocas)")
hp.evaluar_ensayo = lambda c, *a: (vistos.append(c), real(c, *a))[1]
def con(clave, valor):
    def f(c):
        c["busqueda"]["espacio"]["comun"][clave] = {"tipo": "fijo", "valor": valor}
        c["entrenamiento"].update(max_epocas=2, tam_lote=512); c["busqueda"]["espacio"]["comun"]["modelo.ventana"]["valores"] = [14]
        c["busqueda"]["espacio"]["mlp"]["modelo.unidades"]["valores"] = [16]
    return f
for clave, valor in (("datos.fin_busqueda", "2022-12-01"), ("datos.fin_entrenamiento", "2023-06-30"), ("datos.inicio_entrenamiento", "2021-01-01"), ("particion.validacion.paso_dias", 1), ("particion.prueba.n_origenes", 48),
                     ("particion.horizonte", 30), ("cuantiles", [0.1, 0.2, 0.3, 0.4]), ("horizontes.tramos", [[1, 30]]), ("entrenamiento.epocas", 50), ("entrenamiento.max_epocas", 1),
                     ("datos.diaria", "data/sintetico/m1/demanda_diaria.parquet"), ("semillas.base_seed", 99), ("hilos", 3), ("device", "auto"), ("busqueda.n_ensayos", 1), ("salida.carpeta", "x")):
    r = corre(editar=con(clave, valor)); c = vistos[0] if vistos else {}
    linea(f"espacio.comun[{clave}] = fijo {valor}", r)
    if r[1] and clave in ("hilos", "cuantiles"): print(f"      -> el ensayo usó {clave} = {c[clave]}; la evidencia declara hilos = {r[1]['hilos']}; busqueda_sha256 {'IGUAL' if r[1]['busqueda_sha256'] == ev0['busqueda_sha256'] else 'distinta'}")
hp.evaluar_ensayo = falso
print("== 6a. C2: segunda corrida en la MISMA carpeta con algo cambiado")
def segunda(que, *o, editar=None, antes=None):
    d = TMP / f"c{N[0]}"; corre("busqueda.familias=[secuencial]", carpeta=d)
    if antes: antes()
    r = corre("busqueda.familias=[mlp]", *o, editar=editar, carpeta=d); doc = load_json(d / hp.ARCHIVO)
    print(f"{que:<74} | {r[0]} | familias en el archivo: {list(doc['familias'])}", flush=True)
cp = TMP / "diaria.parquet"; shutil.copy(RAIZ / HPO["datos"]["diaria"], cp)
segunda("control: nada cambia")
segunda("otra ruta de datos con los mismos bytes", f"datos.diaria={cp}")
segunda("hilos=2", "hilos=2"); segunda("device=auto", "device=auto"); segunda("semilla del sampler", "busqueda.semilla_sampler=1"); segunda("base_seed", "semillas.base_seed=1")
segunda("n_ensayos (presupuesto distinto por familia)", "busqueda.n_ensayos=3"); segunda("max_epocas", "entrenamiento.max_epocas=3")
segunda("tramos", "horizontes.tramos=[[1, 30]]"); segunda("cuantiles -> otra busqueda_sha256", "cuantiles=[0.1, 0.2, 0.3, 0.4]")
def esp(c): c["busqueda"]["espacio"]["secuencial"]["modelo.capas"]["valores"] = [1]
segunda("espacio de la OTRA familia", editar=esp)
v = rd.torch.__version__
class Otra(str): pass
orig = rd.entorno; rd.entorno = lambda cfg: {**orig(cfg), "version_torch": "9.9"}; d = TMP / "ver"
corre("busqueda.familias=[secuencial]", carpeta=d); rd.entorno = orig; print(f"{'versión de torch':<74} | {corre(carpeta=d)[0]}")
# datos cambiados en el mismo archivo
d = TMP / "dat"; corre("busqueda.familias=[secuencial]", f"datos.diaria={cp}", carpeta=d); s = pd.read_parquet(cp); s.loc[s["fecha"] == s["fecha"].max(), "pasajeros"] += 1; s.to_parquet(cp, index=False)
print(f"{'un pasajero más en el último día de la serie (mismo archivo)':<74} | {corre(f'datos.diaria={cp}', carpeta=d)[0]}")
print("== 6b. lo que la evidencia NO cubre")
print("campos de la evidencia:", hp.CAMPOS_EVIDENCIA)
d = TMP / "cod"; corre("busqueda.familias=[secuencial]", carpeta=d); guarda = hp.falso = hp.evaluar_ensayo
hp.evaluar_ensayo = lambda *a: {**falso(*a), "valor": falso(*a)["valor"] * 0.5}   # «otro código» (p. ej. otro commit de redes.py)
r = corre(carpeta=d); print(f"{'otro CÓDIGO de redes/hpo entre familias':<74} | {r[0]} | familias: {list(load_json(d/hp.ARCHIVO)['familias'])}"); hp.evaluar_ensayo = falso
import numpy, platform
for mod, attr in ((numpy, "__version__"), (pd, "__version__")):
    d = TMP / f"v{mod.__name__}"; corre("busqueda.familias=[secuencial]", carpeta=d); o = getattr(mod, attr); setattr(mod, attr, "0.0"); r = corre(carpeta=d); setattr(mod, attr, o)
    print(f"{'otra versión de ' + mod.__name__:<74} | {r[0]} | familias: {list(load_json(d/hp.ARCHIVO)['familias'])}")
d = TMP / "maq"; corre("busqueda.familias=[secuencial]", carpeta=d); o = platform.machine; platform.machine = lambda: "otra"; platform.processor = lambda: "otra"; r = corre(carpeta=d); platform.machine = o
print(f"{'otra máquina (arquitectura)':<74} | {r[0]} | familias: {list(load_json(d/hp.ARCHIVO)['familias'])}")
d = TMP / "dur"; cp2 = TMP / "dur.parquet"; shutil.copy(RAIZ / HPO["datos"]["diaria"], cp2); lee = hp.pd.read_parquet
def entre(ruta, *a, **k):
    s = lee(ruta, *a, **k)
    return s.assign(pasajeros=s["pasajeros"] * 2) if str(ruta) == str(cp2) else s
hp.pd.read_parquet = entre; r = corre(f"datos.diaria={cp2}", carpeta=d); hp.pd.read_parquet = lee
print(f"{'datos cambiados ENTRE la huella y la lectura (dos lecturas del disco)':<74} | {r[0]}")
print("== 6c. ¿alguna prueba ata el hpo_ensayos.json versionado a hpo.yaml y a los datos? (copia temporal con JSON y YAML falsos)")
import os, subprocess
w = TMP / "copia"; w.mkdir()
for c in ("src", "tests", "configs", "data/sintetico/m1", "data/processed/m1", "results/data/m1"):
    shutil.copytree(RAIZ / c, w / c, ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy(RAIZ / "pyproject.toml", w) if (RAIZ / "pyproject.toml").is_file() else None
esc = {"mlp": {**{"modelo.tipo": "mlp", "modelo.capas": 1, "modelo.unidades": 16}}, "secuencial": {"modelo.tipo": "gru", "modelo.capas": 1, "modelo.unidades": 16}}
doc = {"evidencia": {k: "FALSO" for k in hp.CAMPOS_EVIDENCIA}, "presupuesto": {f: {"n_configuraciones": 1, "n_entrenamientos": 1} for f in esc}, "nota": "",
       "familias": {f: {"ensayos": [{"numero": 0, "valor": 9.9}, {"numero": 1, "valor": 0.1}], "top3_reevaluacion": [{"numero": 1, "mase_media": 0.1}], "ganadora": {"numero": 0, "params": p, "mase_media": 9.9}} for f, p in esc.items()}}
save_json(w / "results/data/m1/hpo_ensayos.json", doc)
for f, p in esc.items():
    (w / f"configs/m1/red_{f}.yaml").write_text("hereda: base.yaml\nmodelo:\n" + "".join(f"  {k.split('.')[1]}: {v}\n" for k, v in p.items()), encoding="utf-8")
r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_hpo_m1.py", "-k", "yaml or huella or evidencia"], cwd=w, env={**os.environ, "PYTHONPATH": str(w)}, capture_output=True, text=True)
print("hpo_ensayos.json con evidencia FALSA, 1 ensayo de 25, y ganadora que NO es la de menor media:", r.stdout.strip().splitlines()[-1])
shutil.rmtree(TMP)
