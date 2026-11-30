"""Auditor AN-5, preguntas 4 y 6: intentos de eludir T3/T9/E1 con sintéticos (correr_semilla simulado salvo una corrida real)."""
import copy, io, json, os, contextlib, shutil, tempfile
import numpy as np
from auditor_comun import *
from auditor_2_fuga_y_estado import *  # noqa: F403

raiz, s, c = montar()
real = {f"red_{ti}": ex.correr_semilla(load_config(raiz / f"red_{f}.yaml"), s, c, P, 0) for f, ti in t.TIPOS.items()}
correr_verdadero = ex.correr_semilla


def falsa(cfg_red, serie, calendario, particion, run_id, control=None):
    r = real[f"red_{cfg_red['modelo']['tipo']}"]
    return {**r, "run_id": run_id, "semilla": 2026 + run_id, "curva": {**r["curva"], "semilla": 2026 + run_id},
            "prediccion": r["prediccion"].assign(punto=r["prediccion"].punto + run_id), "metricas": t.escalar_mase(r["metricas"], 1 + run_id / 100)}


ex.correr_semilla = falsa


def nueva():
    return Path(tempfile.mkdtemp(prefix="an5sal_"))


def mesa2():
    d = nueva() / "mesa"; shutil.copytree(raiz, d); return d


def corre(cfg):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            ex.main(cfg)
        return "PASA"
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[:170]}"


def oficial(m, sal, *o, n=2):
    cfg = t.cfg_oficial(m, sal, *o, n=n)
    r = corre(apply_overrides(cfg, ["experimento.solo_mejor_red=true"]))
    return cfg, r


def linea(x, y):
    print(f"{x}: {y}", flush=True)


# --- hpo_ensayos.json editado o ajeno
def con_hpo(cambio, fam="mlp", yaml=None):
    m = mesa2(); r = m / "hpo" / "hpo_ensayos.json"; d = load_json(r); cambio(d); save_json(r, d)
    if yaml:
        t.escribir_yaml(m / f"red_{fam}.yaml", {"hereda": str(raiz / "base.yaml"), **t.anidar({**t.params_de(fam), **yaml})})
    sal = nueva(); cfg, _ = oficial(m, sal); res = corre(cfg)
    mr = sal / "res" / "mejor_red.json"
    return res + (f" | mejor_red={load_json(mr)['modelo']}" if mr.exists() else "")


linea("H0 sin cambios", con_hpo(lambda d: None))
linea("H1 ganadora.params editados + red_mlp.yaml igual (no es ningún ensayo)", con_hpo(lambda d: d["familias"]["mlp"]["ganadora"]["params"].update({"entrenamiento.lr": 0.05}), yaml={"entrenamiento.lr": 0.05}))
linea("H2 otro candidato del top-3 tiene MASE media menor que la ganadora", con_hpo(lambda d: d["familias"]["mlp"]["top3_reevaluacion"].append({**copy.deepcopy(d["familias"]["mlp"]["top3_reevaluacion"][0]), "numero": 9, "mase_media": 0.5})))
def h3(d):
    f = d["familias"]["mlp"]; f["ganadora"]["mase_media"] = f["top3_reevaluacion"][0]["mase_media"] = 0.9
linea("H3 mase_media de la ganadora y del candidato editadas a 0,9 (≠ media de sus semillas, 1,10): cambia mejor_red", con_hpo(h3))
linea("H4 mejor_epoca de la reevaluación editada (control)", con_hpo(lambda d: d["familias"]["mlp"]["top3_reevaluacion"][0]["semillas"][0].update(mejor_epoca=99)) + "  (con correr_semilla simulado no se compara; ver H4b)")
m = mesa2(); r = m / "hpo" / "hpo_ensayos.json"; d = load_json(r); d["familias"]["mlp"]["top3_reevaluacion"][0]["semillas"][0]["mejor_epoca"] = 99; save_json(r, d)
ex.correr_semilla = correr_verdadero; cfg, _ = oficial(m, nueva()); linea("H4b ídem con la corrida real", corre(cfg)); ex.correr_semilla = falsa
def h5(d):
    f = d["familias"]["mlp"]["top3_reevaluacion"][0]; f["semillas"] = f["semillas"][:1]
linea("H5 la reevaluación se recorta a 1 semilla (control solo de run_id 0)", con_hpo(h5))
linea("H6 hpo con nombre correcto en OTRA carpeta (--set experimento.hpo)", con_hpo(lambda d: d.update(nota="otra búsqueda")))

# --- JSON de semilla editado a mano
def base30(n=30):
    sal = nueva(); cfg, _ = oficial(raiz, sal, n=n); r = corre(cfg); return sal, cfg, r


sal, cfg, r = base30(); S = lambda sl: load_json(sl / "res" / "summary.json")
linea("\nbase con 30 (simulada)", f"{r}; oficial={S(sal)['oficial']}; media MASE red_mlp={S(sal)['modelos']['red_mlp']['TODAS']['mase']['media']:.4f}")
def copia():
    d = nueva(); shutil.copytree(sal, d, dirs_exist_ok=True); return d, apply_overrides(cfg, [f"experimento.carpeta={d/'res'}", f"experimento.modelos={d/'mod'}"])
def editar(dd, k, f):
    r = dd / "res" / "semillas" / f"red_mlp_seed{k}.json"; x = load_json(r); f(x); save_json(r, x, sangria=None)
resumen = ["experimento.solo_resumen=true"]
d, cf = copia(); [editar(d, k, lambda x: x["metricas"]["TODAS"].update(mase=0.1)) for k in range(30)]
linea("J1 MASE editada a mano en los JSON (el parquet dice otra cosa)", f"{corre(apply_overrides(cf, resumen))}; media={S(d)['modelos']['red_mlp']['TODAS']['mase']['media']:.4f}, oficial={S(d)['oficial']}")
d, cf = copia(); [editar(d, k, lambda x: (x.update(estado='fallida', etapa='final', mensaje='x'), x.pop('metricas'))) for k in (27, 28, 29)]
linea("J2 las 3 peores semillas pasadas a «fallida» (sus pred y .pt siguen ahí)", f"{corre(apply_overrides(cf, resumen))}; media={S(d)['modelos']['red_mlp']['TODAS']['mase']['media']:.4f}, n_validas={S(d)['modelos']['red_mlp']['n_validas']}, oficial={S(d)['oficial']}")
d, cf = copia(); editar(d, 3, lambda x: x.update(experimento_sha256="otro código"))
linea("J3 una semilla escrita con OTRO experimento.py", f"{corre(apply_overrides(cf, resumen))}; ¿lo dice el summary? {'experimento_sha256' in json.dumps(S(d))}")
d, cf = copia(); editar(d, 1, lambda x: x["evidencia"].update(cpu="otra"))
linea("J4 cpu distinta en la evidencia", corre(apply_overrides(cf, resumen)))
linea("J5 cadena `cpu` de esta máquina (¿identifica el modelo?)", repr(ex._cpu()))
d, cf = copia(); (d / "res" / "pred_test_red_mlp.parquet").write_bytes((d / "res" / "semillas" / "pred" / "red_mlp_seed7.parquet").read_bytes())
linea("J6 pred_test reemplazado por la semilla 7", corre(apply_overrides(cf, resumen)))
d, cf = copia(); editar(d, 2, lambda x: x.update(mejor_epoca=1, epocas=1))
linea("J7 mejor_epoca/epocas editadas en el JSON (la curva dice otra cosa)", corre(apply_overrides(cf, resumen)))

# --- número de semillas
d, cf = copia(); r = corre(apply_overrides(cf, ["semillas.n=40"]))
linea("\nN1 ampliar de 30 a 40 tras ver el summary", f"{r}; n={S(d)['n_semillas']}, oficial={S(d)['oficial']}")
d, cf = copia(); r = corre(apply_overrides(cf, ["semillas.n=10"])); linea("N2 reducir a 10 con summary de 30", r)
(d / "res" / "summary.json").unlink(); r = corre(apply_overrides(cf, ["semillas.n=10"])); linea("N3 ídem borrando antes summary.json", f"{r}; oficial={S(d)['oficial']}")

# --- referencias
m = mesa2(); o = m / "otra"; o.mkdir(); shutil.copy(m / f"pred_test_{t.INGENUO}.parquet", o / f"pred_test_{t.REGRESION}.parquet")
d = nueva(); cf, _ = oficial(m, d, f"experimento.referencias=[{m}/pred_test_{t.INGENUO}.parquet, {o}/pred_test_{t.REGRESION}.parquet]", n=30); r = corre(cf)
linea("\nR1 el parquet del ingenuo presentado como regresion_calendario (--set experimento.referencias)", f"{r}; oficial={S(d)['oficial']}; MASE regresión={S(d)['modelos'][t.REGRESION]['TODAS']['mase']['media']:.3f} (verdadera {S(sal)['modelos'][t.REGRESION]['TODAS']['mase']['media']:.3f})")
linea("R2 ¿hay SHA-256 de los parquet de referencia en el summary?", "sha" in json.dumps({k: v for k, v in S(sal)["modelos"][t.REGRESION].items() if "pred" in k}))

# --- en vivo
def vivo(dst, mod, *o, n=2):
    return t.cfg_en_vivo(raiz, nueva(), f"experimento.carpeta={dst}", f"experimento.modelos={mod}", *o, n=n)
d, cf = copia(); antes = t.archivos(d / "res")
linea("\nV1 en vivo con carpeta oficial", corre(vivo(d / "res", d / "mod")))
linea("V2 en vivo con x_demo/../res", corre(vivo(d / "x_demo" / ".." / "res", d / "x_demo" / ".." / "mod")))
os.symlink(d / "res", d / "res_demo"); os.symlink(d / "mod", d / "mod_demo")
linea("V3 en vivo con res_demo → enlace a la oficial", corre(vivo(d / "res_demo", d / "mod_demo")) + f" | oficial intacta={t.archivos(d / 'res') == antes}")
(d / "y_demo").mkdir(); os.symlink(d / "res" / "semillas", d / "y_demo" / "semillas")
r = corre(vivo(d / "y_demo", d / "y_demo" / "mod")); linea("V4 carpeta _demo legítima cuya subcarpeta semillas es un enlace a la oficial", f"{r} | oficial intacta={t.archivos(d / 'res') == antes}")
dd = nueva(); cf2, r1 = oficial(raiz, dd, f"experimento.carpeta={dd/'of_demo'}", f"experimento.modelos={dd/'mo_demo'}", n=30); r2 = corre(cf2); n1 = len(t.archivos(dd))
r3 = corre(vivo(dd / "of_demo", dd / "mo_demo", "modelo.unidades=8")); linea("V5 corrida OFICIAL en una carpeta *_demo y después una demo ahí", f"oficial: {r2} ({n1} archivos); demo: {r3} → quedan {len(t.archivos(dd))} archivos")
dd = nueva(); r = corre(vivo(dd / "z_demo", dd / "z_demo/mod", n=30)); z = load_json(dd / "z_demo" / "summary.json")
linea("V6 en vivo con 30 semillas", f"{r}; oficial={z['oficial']}, evidencias oficial={ {v['evidencia'].get('oficial') for k, v in z['modelos'].items() if k.startswith('red')} }, mejor_red={z['mejor_red']}")
d2, cf2 = copia(); [shutil.copy(x, d2 / "res" / "semillas" / x.name) for x in (dd / "z_demo" / "semillas").glob("*.json")]
linea("V7 JSON de semillas en vivo copiados a la carpeta oficial", corre(apply_overrides(cf2, resumen)))
d2, cf2 = copia()
for k in range(30):
    z1 = dd / "z_demo" / "semillas" / f"red_mlp_seed{k}.json"; x = load_json(z1); x["evidencia"] = load_json(d2 / "res" / "semillas" / f"red_mlp_seed{k}.json")["evidencia"]
    for cl, ru in (("pred", f"semillas/pred/red_mlp_seed{k}.parquet"), ("curva", f"curvas/red_mlp_seed{k}.json")):
        shutil.copy(dd / "z_demo" / ru, d2 / "res" / ru)
    shutil.copy(dd / "z_demo/mod" / f"red_mlp_seed{k}.pt", d2 / "mod" / f"red_mlp_seed{k}.pt")
    if k == 0:
        for ru in ("pred_test_red_mlp.parquet", "curvas/red_mlp.json", "arquitectura/red_mlp.json"):
            shutil.copy(dd / "z_demo" / ru, d2 / "res" / ru)
    save_json(d2 / "res" / "semillas" / f"red_mlp_seed{k}.json", x, sangria=None)
linea("V8 ídem con la evidencia reescrita a mano (falsificación completa)", f"{corre(apply_overrides(cf2, resumen))}")

# --- pregunta 1: la prueba y las semillas fallidas; pregunta 6: mensajes
ex.correr_semilla = correr_verdadero
s3 = s.assign(pasajeros=s.pasajeros.astype(float).where(s.fecha != date(2023, 5, 1), 1e39))
try:
    ex.correr_semilla(load_config(raiz / "red_mlp.yaml"), s3, c, P, 0); print("F1 sin error")
except ex.SemillaDivergente as e:
    linea("\nF1 un dato de ENTRADA absurdo (1e39) en la prueba → fallida", f"etapa {e.etapa}: {e}")
except Exception as e:
    linea("\nF1 dato absurdo en la prueba", f"{type(e).__name__}: {str(e)[:150]}")
buf = io.StringIO(); dd = nueva(); cf, _ = oficial(raiz, dd, "experimento.run_ids=[0]")
with contextlib.redirect_stdout(buf):
    ex.main(cf)
print("M1 salida de una corrida parcial:\n   " + buf.getvalue().replace("\n", "\n   "))
print("M2 archivos con métricas o y de prueba que ya existen tras la primera semilla:", [a for a in t.archivos(dd) if "seed0.json" in a and "semillas" in a or a.endswith(".parquet")])
