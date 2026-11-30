"""Auditor AN-3, ataque 2: curva, main (--set), calendario y respaldo. Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_2_curva_main_calendario.py"""
import contextlib, io, json, os, re, sys, tempfile
from datetime import date, timedelta
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ)); os.chdir(RAIZ)
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev, redes as rd, ventanas as ve
BASE = load_config("configs/m1/base.yaml"); P = ev.construir_particion(BASE)
DIM = ["modelo.unidades=8", "entrenamiento.tam_lote=1024", "entrenamiento.max_epocas=2", "entrenamiento.lr=0.03"]
S = pd.read_parquet("data/processed/m1/demanda_diaria.parquet"); C = pd.read_parquet("data/processed/m1/calendario.parquet")
F = pd.to_datetime(S["fecha"])
TMP = Path(tempfile.mkdtemp())


def correr(serie, cal, *extra):
    s, c, d = TMP / "s.parquet", TMP / "c.parquet", TMP / "out"
    serie.to_parquet(s, index=False); cal.to_parquet(c, index=False)
    cfg = apply_overrides(BASE, [*DIM, f"datos.diaria={s}", f"datos.calendario={c}", f"salida.carpeta={d}", *extra])
    with contextlib.redirect_stdout(io.StringIO()):
        rd.main(cfg)
    v = json.loads((d / f"validacion_red_{cfg['modelo']['tipo']}.json").read_text())
    k = json.loads((d / "curvas" / f"red_{cfg['modelo']['tipo']}.json").read_text())
    return {"met": v["metricas"], "mejor": v["mejor_epoca"], "n": v["n_parametros"], "huella": v["evidencia"]["particion_sha256"],
            **{x: k[x] for x in ("perdida_train", "perdida_val", "n_train", "n_val")}}


def alterada(filas, seed=0):
    s = S.copy(); s.loc[filas, "pasajeros"] = np.random.default_rng(seed).integers(0, 20000, int(filas.sum())); return s


print("== A. main de extremo a extremo con la prueba (> 2022-12-31) alterada o truncada")
base = correr(S, C)
print("alterada == base:", correr(alterada(F > "2022-12-31"), C) == base, "| truncada == base:", correr(S[F <= "2022-12-31"], C) == base)
print("calendario posterior a 2022-12-31 invertido == base:", end=" ")
c2 = C.copy(); filas = pd.to_datetime(C["fecha"]) > "2022-12-31"
for col in ("festivo", "puente", "semana_santa", "fin_de_anio"):
    c2.loc[filas, col] = ~c2.loc[filas, col].astype(bool)
print(correr(S, c2) == base)
print("control, validación alterada: mismo perdida_train:", (a := correr(alterada((F > "2022-09-30") & (F <= "2022-12-31")), C))["perdida_train"] == base["perdida_train"],
      "| distinta perdida_val:", a["perdida_val"] != base["perdida_val"])

print("\n== B. --set hostil: ¿main puede tocar la prueba?")
MAS = "data/processed/m1"
for nombre, extra in {
    "ultimo_origen=2023-06-01": ["particion.validacion.ultimo_origen=2023-06-01"],
    "fin_busqueda=2022-12-31": ["datos.fin_busqueda=2022-12-31"],
    "fin_busqueda=2022-12-01": ["datos.fin_busqueda=2022-12-01"],
    "fin_entrenamiento=2023-12-31 y ultimo_origen=2023-12-01": ["datos.fin_entrenamiento=2023-12-31", "particion.validacion.ultimo_origen=2023-12-01"],
    "fin_entrenamiento=2023-03-03 y ultimo_origen=2023-02-01": ["datos.fin_entrenamiento=2023-03-03", "particion.validacion.ultimo_origen=2023-02-01"],
    "TRES claves de partición + prueba.n_origenes=1": ["datos.fin_entrenamiento=2023-12-01", "datos.fin_busqueda=2023-06-30", "particion.validacion.ultimo_origen=2023-11-01", "particion.prueba.n_origenes=1"],
    "inicio_entrenamiento=2021-01-01": ["datos.inicio_entrenamiento=2021-01-01"],
    "validacion.paso_dias=1": ["particion.validacion.paso_dias=1"],
}.items():
    extra = [re.sub(r"=(\d{4}-\d\d-\d\d)$", r"='\1'", x) for x in extra]  # entre comillas: sin ellas YAML da `date`
    try:
        r = correr(S, C, *extra)
        ult = apply_overrides(BASE, extra); q = ev.construir_particion(ult)
        toca = q.origenes_validacion[-1] + timedelta(days=30) > P.origenes_prueba[0]
        print(f"CORRE   {nombre}: n_train={r['n_train']} n_val={r['n_val']} mase={r['met']['TODAS']['mase']:.7f} mae={r['met']['TODAS']['mae']:.4f} huella_oficial={r['huella'] == P.huella()} "
              f"objetivos de validación hasta {q.origenes_validacion[-1] + timedelta(days=30)} (¿dentro de la prueba? {toca})")
    except Exception as e:
        print(f"RECHAZA {nombre}: {type(e).__name__}: {str(e)[:110]}")

print("MASE de validación con la config oficial:", base["met"]["TODAS"]["mase"])
import shutil; shutil.rmtree(TMP / "out")  # carpeta limpia
try:
    correr(S, C, "datos.fin_busqueda=2022-09-29")
except Exception as e:
    print("SIN comillas, fin_busqueda=2022-09-29:", type(e).__name__, e, "| archivos ya escritos antes del error:", sorted(str(x.relative_to(TMP)) for x in (TMP / "out").rglob("*.json")))
print("\n== C. curva_de_aprendizaje llamada con una partición ajena a la config")
from dataclasses import replace
for nombre, q in {"fin_entrenamiento=2023-12-31 (replace)": replace(P, fin_entrenamiento=date(2023, 12, 31), origenes_validacion=(date(2023, 12, 1),)),
                  "fin_busqueda=2022-11-30 (replace)": replace(P, fin_busqueda=date(2022, 11, 30))}.items():
    try:
        k = rd.curva_de_aprendizaje(apply_overrides(BASE, DIM), S, C, q, 2026)
        print(f"ACEPTA  {nombre}: n_train={k['n_train']} n_val={k['n_val']} fin={k['fin']}")
    except Exception as e:
        print(f"RECHAZA {nombre}: {e}")

print("\n== D. Calendario posterior a fin: ¿influye en los PESOS? (objetivos > fin van enmascarados pero su calendario entra a la red)")
s3 = ev._entrada_de_ajustar(ev.mascara_observada(S)); fin = P.fin_busqueda
c3 = C.copy(); filas = pd.to_datetime(C["fecha"]) > pd.Timestamp(fin)
for col in ("festivo", "puente", "semana_santa", "jueves_viernes_santo", "fin_de_anio", "vacaciones_escolares_11001"):
    c3.loc[filas, col] = ~c3.loc[filas, col].fillna(False).astype(bool)
for tipo in ("mlp", "gru", "lstm"):
    reds = []
    for c in (C, c3):
        r = rd.fabrica_red(apply_overrides(BASE, [*DIM, f"modelo.tipo={tipo}"]), fin, 3); r.ajustar(s3, c); reds.append(r.red.state_dict())
    print(tipo, "pesos iguales bit a bit:", all(torch.equal(reds[0][k], reds[1][k]) for k in reds[0]),
          "| dif. máx.:", max((reds[0][k] - reds[1][k]).abs().max().item() for k in reds[0]))

print("\n== E. Regla 0.9 real: vacaciones anuladas en TRAIN y en el decodificador; especial de la ventana no usa vacaciones")
ej = ve.construir_ejemplos(s3, C, 28, P.inicio_entrenamiento, P.fin_entrenamiento)
t = ve.tabla_calendario(C); rutas = sorted(s3["ruta_id"].unique()); n_anul = 0; malas = 0; fechas = set()
cal = C.assign(f=pd.to_datetime(C["fecha"])).set_index("f")
for i in range(len(ej["ruta"])):
    m = rutas[ej["ruta"][i]].split("-")[0]; o = pd.Timestamp(ej["origen"][i]); dias = o + pd.to_timedelta(np.arange(1, 31), "D")
    v = cal.loc[dias, f"vacaciones_escolares_{m}"].fillna(False).astype(float).to_numpy(); k = cal.loc[dias, f"vacaciones_escolares_{m}_conocible_desde"].to_numpy()
    esp = np.where(k > np.datetime64(o), 0.0, v); malas += int((esp != ej["calendario"][i, :, 12]).any()); d = (v != esp) & (dias <= pd.Timestamp(P.fin_entrenamiento))
    n_anul += int(d.sum()); fechas |= {(m, str(x.date())) for x in dias[d]}
print(f"ejemplos={len(ej['ruta'])} con vacación distinta de la regla={malas}; celdas anuladas={n_anul} en {sorted(fechas)}")
print("vacación True con conocible_desde nulo en el calendario real:", {c: int((C[c].fillna(False).astype(bool) & C[c + '_conocible_desde'].isna()).sum()) for c in C if c.startswith('vacaciones') and not c.endswith('desde')})
inv = C.copy()
for c in [x for x in C if x.startswith("vacaciones") and not x.endswith("desde")]: inv[c] = ~inv[c]
e2 = ve.construir_ejemplos(s3, inv, 28, P.inicio_entrenamiento, P.fin_entrenamiento)
print("invertir vacaciones no cambia `pasado`:", np.array_equal(ej["pasado"], e2["pasado"]), "| sí cambia `calendario`:", not np.array_equal(ej["calendario"], e2["calendario"]))

print("\n== F. B1/B2/estandarización: solo <= fin; el respaldo nunca entra al entrenar")
for nombre, g in (("alterada > fin", alterada(F > pd.Timestamp(fin))), ("alterada < inicio", alterada(F < "2021-06-01"))):
    a, b = (ev._entrada_de_ajustar(ev.mascara_observada(x)) for x in (S, g)); rr = []
    for x in (a, b):
        r = rd.fabrica_red(apply_overrides(BASE, DIM), fin, 1); r.ajustar(x, C); rr.append(r)
    print(nombre, "| pesos, theta, m, s iguales:", all(torch.equal(rr[0].red.state_dict()[k], rr[1].red.state_dict()[k]) for k in rr[0].red.state_dict()),
          "| respaldo igual:", rr[0]._respaldo == rr[1]._respaldo, "| k0 igual:", ve.dispersion_por_ruta(a, P.inicio_entrenamiento, fin, 1000) == ve.dispersion_por_ruta(b, P.inicio_entrenamiento, fin, 1000))
hue = s3.copy(); hue.loc[hue["fecha"].between(date(2022, 2, 1), date(2022, 3, 31)), "pasajeros"] = np.nan  # ventanas enteras vacías en train
import unittest.mock as um
with um.patch.object(ve, "media_por_ruta", side_effect=lambda *a: {r: 1e7 for r in rutas}):
    r1 = rd.fabrica_red(apply_overrides(BASE, DIM), fin, 2); r1.ajustar(hue, C)
r2 = rd.fabrica_red(apply_overrides(BASE, DIM), fin, 2); r2.ajustar(hue, C)
print("respaldo falso (1e7) al ajustar con 59 días vacíos en train → mismos pesos:", all(torch.equal(r1.red.state_dict()[k], r2.red.state_dict()[k]) for k in r1.red.state_dict()))
e = ve.construir_ejemplos(hue, C, 28, P.inicio_entrenamiento, fin); print("ejemplos con hueco:", len(e["ruta"]), "| escala finita:", bool(np.isfinite(e["escala"]).all()), "| pasado finito:", bool(np.isfinite(e["pasado"]).all()))

print("\n== G. Validación: ¿influye en pesos, k0 o normalización? (R10) perdida_de consume RNG?")
cfg = apply_overrides(BASE, [*DIM, "entrenamiento.max_epocas=3"])
ent = rd._preparar_entrenador(cfg, ve.leer_serie(s3), C, fin, 2026); val = rd.a_tensores(rd.ejemplos_de_validacion(cfg, s3, C, P), "cpu")
st = torch.random.get_rng_state(); g = ent.generador.get_state(); rd.perdida_de(ent.red, val, cfg)
print("RNG global intacto:", torch.equal(st, torch.random.get_rng_state()), "| generador de lotes intacto:", torch.equal(g, ent.generador.get_state()), "| sin gradientes:", all(p.grad is None for p in ent.red.parameters()))
k1 = rd.curva_de_aprendizaje(cfg, S, C, P, 2026); k2 = rd.curva_de_aprendizaje(cfg, S.sample(frac=1, random_state=4), C.sample(frac=1, random_state=5), P, 2026)
print("curva con filas desordenadas igual:", {k: v for k, v in k1.items() if k != "tiempo_s"} == {k: v for k, v in k2.items() if k != "tiempo_s"})
print("orden de lotes con la misma semilla que el RNG global (init/dropout): randperm(5) global y propio ->", torch.randperm(5, generator=torch.manual_seed(1)).tolist(), torch.randperm(5, generator=torch.Generator().manual_seed(1)).tolist())
