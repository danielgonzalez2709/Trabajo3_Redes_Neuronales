"""Auditor AN-4, ataque 2 (preguntas 1, 2, 4 y 5) con los datos REALES y redes reales del espacio (pocas épocas).
Desde la raíz: .venv/bin/python -B alucinaciones/evidencias/AN-4/auditor_2_perturbacion_y_estado.py"""
import copy, io, json, sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ))
import numpy as np, pandas as pd, torch
from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev, hpo as hp, redes as rd, ventanas as ve
HPO = load_config(RAIZ / "configs/m1/hpo.yaml")
P = ev.construir_particion(HPO); FB, FE = P.fin_busqueda, P.fin_entrenamiento
S = pd.read_parquet(RAIZ / HPO["datos"]["diaria"]); C = pd.read_parquet(RAIZ / HPO["datos"]["calendario"])
S0, C0 = S.copy(deep=True), C.copy(deep=True)
def res(nombre, ok, extra=""): print(f"{'OK   ' if ok else 'FALLA'} | {nombre} {extra}", flush=True)
def limpio(o):
    if isinstance(o, dict): return {k: limpio(v) for k, v in o.items() if not k.startswith("tiempo")}
    return [limpio(x) for x in o] if isinstance(o, list) else o
def cfg_peq(n=4, fam="secuencial", top=2, sem=2, epocas=4, *o):
    c = apply_overrides(HPO, [f"entrenamiento.max_epocas={epocas}", "entrenamiento.paciencia=1", f"busqueda.n_ensayos={n}", f"busqueda.top_reevaluar={top}",
                              f"busqueda.semillas_reevaluar={sem}", f"busqueda.familias=[{fam}]", *o])
    c["busqueda"]["espacio"][fam]["modelo.unidades"]["valores"] = [16]
    c["busqueda"]["espacio"]["comun"]["modelo.ventana"]["valores"] = [14, 28, 56]
    return c
def busca(c, fam, s, cal):
    with redirect_stdout(io.StringIO()): return limpio(hp.buscar_familia(c, fam, s, cal, P))
desp, calfut = S["fecha"] > FE, pd.to_datetime(C["fecha"]) > pd.Timestamp(FE)

print("== 1. perturbación de lo posterior a fin_entrenamiento (top 2 x 2 semillas, 4 ensayos, espacio real de ventanas y pérdidas)")
rng = np.random.default_rng(0)
def revuelta(s):
    s = s.copy(); s.loc[desp, "pasajeros"] = rng.integers(0, 10**6, int(desp.sum())); s.loc[desp, "sin_registro"] = rng.random(int(desp.sum())) < .5; s.loc[desp, "anomalo"] = True; return s
cal_rev = C.copy()
for c in ("festivo", "puente", "semana_santa", "jueves_viernes_santo", "fin_de_anio"): cal_rev.loc[calfut, c] = ~cal_rev.loc[calfut, c]
for c in [c for c in C if c.startswith("vacaciones") and not c.endswith("conocible_desde")]: cal_rev.loc[calfut, c] = True
for c in [c for c in C if c.endswith("conocible_desde")]: cal_rev.loc[calfut, c] = pd.Timestamp("2020-01-01")
for fam, n in (("mlp", 6), ("secuencial", 4)):
    base = busca(cfg_peq(n, fam), fam, S, C)
    print("   ", fam, "ensayos:", [(e["params"]["modelo.tipo"], e["params"]["modelo.ventana"], e["params"]["perdida.familia"][:3], e["params"]["entrenamiento.optimizador"], e.get("mejor_epoca"), round(e["valor"], 4) if e["valor"] else e["estado"]) for e in base["ensayos"]],
          "| épocas top:", [c["mejores_epocas"] for c in base["top3_reevaluacion"]], "| ganadora", base["ganadora"]["numero"])
    for nom, s, c in (("serie > FE aleatoria con sin_registro al azar", revuelta(S), C), ("serie > FE borrada", S[~desp], C),
                      ("calendario > FE invertido y vacaciones conocibles desde 2020", S, cal_rev), ("calendario > FE borrado", S, C[~calfut]),
                      ("serie y calendario barajados por filas", S.sample(frac=1, random_state=1), C.sample(frac=1, random_state=1)),
                      ("marcas anomalo y despachos cambiados en TODA la serie", S.assign(anomalo=True, despachos=-7), C)):
        res(f"{fam}: {nom}", busca(cfg_peq(n, fam), fam, s, c) == base)
    if fam == "mlp":
        dia = S["fecha"] == FE
        res("control: cambiar SOLO el último día de validación (2022-12-31) sí cambia", busca(cfg_peq(n, fam), fam, S.assign(pasajeros=S["pasajeros"].where(~dia, S["pasajeros"] * 5)), C) != base)
        dia = S["fecha"] == pd.Timestamp("2023-01-01").date()
        res("control: cambiar SOLO 2023-01-01 no cambia", busca(cfg_peq(n, fam), fam, S.assign(pasajeros=S["pasajeros"].where(~dia, 10**7)), C) == base)

print("== 1b. MASE recalculada sin usar el módulo de evaluación (escala a mano hasta fin_busqueda)")
CE = hp.cfg_del_ensayo(cfg_peq(1, "mlp"), {"modelo.ventana": 28, "perdida.familia": "poisson", "entrenamiento.optimizador": "sgd", "entrenamiento.lr": 0.01, "modelo.tipo": "mlp", "modelo.capas": 2, "modelo.unidades": 32})
sal = hp.evaluar_ensayo(CE, S, C, P, 2027)
red = rd.fabrica_red(CE, FB, sal["mejor_epoca"], 2027)
hist = S.assign(pasajeros=S["pasajeros"].astype(float).mask(S["sin_registro"]))[["ruta_id", "fecha", "pasajeros"]]
red.ajustar(hist, C); pred = pd.concat([red.pronosticar(o, 30, HPO["cuantiles"]) for o in P.origenes_validacion]).merge(hist, on=["ruta_id", "fecha"])
def mase_mano(fin):
    v = []
    for r, g in pred.groupby("ruta_id"):
        y = hist[(hist["ruta_id"] == r) & (hist["fecha"] >= date(2021, 6, 1)) & (hist["fecha"] <= fin)].sort_values("fecha")["pasajeros"].to_numpy()
        v.append((g["punto"] - g["pasajeros"]).abs().mean() / np.nanmean(np.abs(y[7:] - y[:-7])))
    return float(np.mean(v))
res("valor == MASE a mano con escala hasta fin_busqueda", abs(sal["valor"] - mase_mano(FB)) < 1e-12, f"{sal['valor']:.6f}; con escala a fin_entrenamiento sería {mase_mano(FE):.6f}")

print("== 2. el ENTRENAMIENTO no usa objetivos > fin_busqueda")
def estado(s, c, fin=FB, sem=2026, ep=3, cfg=CE):
    r = rd.fabrica_red(cfg, fin, ep, sem); r.ajustar(s, c); return {k: v.clone() for k, v in r.red.state_dict().items()}, r._respaldo, r.perdida_train
def igual(a, b): return all(torch.equal(a[0][k], b[0][k]) for k in a[0]) and a[1:] == b[1:]
post = S["fecha"] > FB
h = hist; ph = h.assign(pasajeros=h["pasajeros"].mask(post.to_numpy(), 999999.0))
CG = hp.cfg_del_ensayo(cfg_peq(1), {"modelo.ventana": 56, "perdida.familia": "binomial_negativa", "entrenamiento.optimizador": "adam", "modelo.tipo": "lstm", "modelo.capas": 2, "modelo.unidades": 16})
for nom, cfg in (("mlp poisson sgd", CE), ("lstm 2 capas nb adam v56", CG)):
    b = estado(h, C, cfg=cfg)
    res(f"{nom}: pesos, k, normalización, respaldo y pérdida de train iguales si > fin_busqueda vale 999999", igual(b, estado(ph, C, cfg=cfg)))
    res(f"{nom}: ídem borrando > fin_busqueda", igual(b, estado(h[~post.to_numpy()], C, cfg=cfg)))
    d = h.assign(pasajeros=h["pasajeros"].mask((S["fecha"] == FB).to_numpy(), 999999.0))
    res(f"{nom}: control, cambiar SOLO el día fin_busqueda sí cambia", not igual(b, estado(d, C, cfg=cfg)))
    a1, a2 = (rd.curva_de_aprendizaje(cfg, s, C, P, 2026) for s in (S, S.assign(pasajeros=S["pasajeros"].where(~post, 10))))
    m = min(len(a1["perdida_train"]), len(a2["perdida_train"]))
    res(f"{nom}: perdida_train de la curva igual (épocas comunes {m}), perdida_val distinta", a1["perdida_train"][:m] == a2["perdida_train"][:m] and a1["perdida_val"][:m] != a2["perdida_val"][:m])

print("== 4. estado entre ensayos")
CT = cfg_peq(4, "mlp"); fam = busca(CT, "mlp", S, C); cfgs = [(e, hp.cfg_del_ensayo(CT, e["params"])) for e in fam["ensayos"]]
def solo(e, c):
    v = limpio(hp.evaluar_ensayo(c, S, C, P, 2026)); return all(v[k] == e[k] for k in ("valor", "metricas", "mejor_epoca", "epoca_parada", "n_parametros"))
res("cada ensayo corrido solo, en orden inverso, da lo mismo", all(solo(e, c) for e, c in reversed(cfgs)))
def ensucia():
    torch.manual_seed(int(rng.integers(1e6))); np.random.seed(int(rng.integers(1e6))); import random; random.seed(1); torch.rand(1000); torch.set_num_threads(5); torch.use_deterministic_algorithms(False)
    with torch.no_grad(): rd.fabrica_red(CG, FB, 1, 5).ajustar(h, C)
try: ensucia()
except RuntimeError as err: print("    (no_grad rompe el entrenamiento, como se esperaba):", str(err)[:60])
res("tras ensuciar RNG globales, 5 hilos y determinismo apagado", all(solo(e, c) for e, c in cfgs[:2]), f"hilos fuera={torch.get_num_threads()}")
torch.set_num_threads(1)
prev = hp.validar_busqueda(HPO); c1 = copy.deepcopy(CT); busca(CT, "mlp", S, C)
res("la config, la serie y el calendario no se mutan", CT == c1 and S.equals(S0) and C.equals(C0))
res("segunda búsqueda en el mismo proceso == primera", busca(CT, "mlp", S, C) == fam)
res("buscar las dos familias juntas == cada una sola", busca(cfg_peq(2), "secuencial", S, C) == busca(cfg_peq(2), "secuencial", S, C))
import subprocess, os
cod = ("import sys,json;sys.path.insert(0,'.');import pandas as pd;from src.m1_demanda import hpo as hp,evaluacion as ev;"
       "c,p=json.load(sys.stdin);P=ev.construir_particion(c);S=pd.read_parquet(c['datos']['diaria']);C=pd.read_parquet(c['datos']['calendario']);"
       "print(repr(hp.evaluar_ensayo(hp.cfg_del_ensayo(c,p),S,C,P,2026)['valor']))")
for nom, env in (("proceso nuevo", {}), ("OMP_NUM_THREADS=7", {"OMP_NUM_THREADS": "7"}), ("PYTHONHASHSEED=123", {"PYTHONHASHSEED": "123"}),
                 ("ATEN_CPU_CAPABILITY=default (simula otra CPU)", {"ATEN_CPU_CAPABILITY": "default"}), ("MKL_CBWR=COMPATIBLE (simula otra CPU)", {"MKL_CBWR": "COMPATIBLE"})):
    out = subprocess.run([sys.executable, "-B", "-c", cod], input=json.dumps([CT, fam["ensayos"][-1]["params"]]), cwd=RAIZ, env={**os.environ, **env}, capture_output=True, text=True)
    res(f"último ensayo en {nom} da el mismo valor", out.stdout.strip() == repr(fam["ensayos"][-1]["valor"]), f"{out.stdout.strip()} vs {fam['ensayos'][-1]['valor']!r} {out.stderr[-200:]}")

print("== 5. C1: recorrido de AN-5 (curva con fin_busqueda -> modelo final hasta fin_entrenamiento) para 5 semillas")
def an5(s, c, cal):
    r = []
    for sem in range(2026, 2031):
        ep = rd.curva_de_aprendizaje(c, s, cal, P, sem)["mejor_epoca"]
        hs = s.assign(pasajeros=s["pasajeros"].astype(float).mask(s["sin_registro"]))[["ruta_id", "fecha", "pasajeros"]]
        r.append((ep, estado(hs, cal, FE, sem, ep, c)))
    return r
C5 = apply_overrides(CE, ["entrenamiento.max_epocas=12", "entrenamiento.paciencia=2"])
x = an5(S, C5, C)
for nom, s, c in (("prueba aleatoria", revuelta(S), C), ("prueba borrada", S[~desp], C), ("calendario de prueba invertido", S, cal_rev)):
    y = an5(s, C5, c)
    res(f"C1: mejor_epoca y pesos finales iguales con {nom}", all(a[0] == b[0] and igual(a[1], b[1]) for a, b in zip(x, y)), f"épocas {[a[0] for a in x]}")
