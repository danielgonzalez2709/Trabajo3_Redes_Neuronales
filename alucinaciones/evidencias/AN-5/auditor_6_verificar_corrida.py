"""Auditor AN-5: verificador INDEPENDIENTE para DESPUÉS de la corrida real (solo lectura). Desde la raíz:
   .venv/bin/python alucinaciones/evidencias/AN-5/auditor_6_verificar_corrida.py [config.yaml] [--pronosticar]
Sin argumentos usa configs/m1/experimento.yaml. NO correr antes de que estén las 30 semillas. Con --pronosticar recarga cada .pt y
repite los 40 orígenes con la serie TRUNCADA en cada origen. Con --autoprueba usa una mesa de juguete y planta falsificaciones."""
import json, re, sys
import numpy as np, torch
from auditor_comun import *
from auditor_3_metricas import comparar, leer, recalcular

Q = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]


def verificar(cfg, pronosticar=False):
    e, problemas = cfg["experimento"], []
    car, mod = Path(e["carpeta"]), Path(e["modelos"])
    s, c = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
    f, fc = pd.to_datetime(s["fecha"]), pd.to_datetime(c["fecha"])
    part, res, hpo = ev.construir_particion(cfg), load_json(car / "summary.json"), load_json(e["hpo"])
    P_ = problemas.append
    n, refs, codigos = res["n_semillas"], {}, set()
    for ruta in e["referencias"]:
        nom = Path(ruta).stem.removeprefix("pred_test_"); refs[nom] = recalcular(pd.read_parquet(ruta), s)[0]
        for m in ("mase", "mae", "pinball_q0.9", "cobertura_q0.9"):
            if not np.isclose(refs[nom]["total", "TODAS", m], res["modelos"][nom]["TODAS"][m]["media"], rtol=1e-9): P_(f"{nom}: {m} no es la de su parquet")
    print("referencias recalculadas (MASE TODAS):", {k: round(float(v["total", "TODAS", "mase"]), 4) for k, v in refs.items()})
    for fam, d in hpo["familias"].items():
        nombre = f"red_{d['ganadora']['params']['modelo.tipo']}"
        ctrl = next(x for x in d["top3_reevaluacion"] if x["numero"] == d["ganadora"]["numero"])
        if not np.isclose(np.mean([x["valor"] for x in ctrl["semillas"]]), d["ganadora"]["mase_media"], rtol=1e-12): P_(f"hpo {fam}: mase_media no es la media de sus semillas")
        if min(x["mase_media"] for x in d["top3_reevaluacion"] if x.get("mase_media") is not None) < d["ganadora"]["mase_media"]: P_(f"hpo {fam}: la ganadora no es el mínimo")
        mases = []
        for k in range(n):
            j = load_json(car / "semillas" / f"{nombre}_seed{k}.json"); codigos.add(j["experimento_sha256"])
            pq, pt, cu = car / "semillas" / "pred" / f"{nombre}_seed{k}.parquet", mod / f"{nombre}_seed{k}.pt", car / "curvas" / f"{nombre}_seed{k}.json"
            if j["semilla"] != 2026 + k: P_(f"{nombre} {k}: semilla {j['semilla']}")
            if j["estado"] == "fallida":
                if any(x.exists() for x in (pq, pt, cu)): P_(f"{nombre} {k}: «fallida» pero tiene pred/.pt/curva: ¿descartada a mano?")
                continue
            pred, curva, cont = pd.read_parquet(pq), load_json(cu), torch.load(pt, map_location="cpu", weights_only=True)
            (peor, clave), _, _ = comparar(j["metricas"], pred, s)
            if peor > 1e-9: P_(f"{nombre} {k}: las métricas del JSON no son las de su parquet ({clave}: {peor:.2e})")
            arg = int(np.argmin(curva["perdida_val"])) + 1
            if not (arg == curva["mejor_epoca"] == j["mejor_epoca"] == j["epocas"] == cont["epocas"]): P_(f"{nombre} {k}: épocas incoherentes argmin {arg}, curva {curva['mejor_epoca']}, JSON {j['mejor_epoca']}/{j['epocas']}, .pt {cont['epocas']}")
            if curva["epoca_parada"] != len(curva["perdida_val"]) or curva["fin"] != str(part.fin_busqueda) or cont["fin"] != str(part.fin_entrenamiento) or not cont["semilla"] == curva["semilla"] == 2026 + k: P_(f"{nombre} {k}: curva/.pt con otro fin o semilla")
            if k < len(ctrl["semillas"]) and (j["mejor_epoca"], j["epoca_parada"]) != (ctrl["semillas"][k]["mejor_epoca"], ctrl["semillas"][k]["epoca_parada"]): P_(f"{nombre} {k}: épocas distintas de AN-4")
            if sorted({str(x) for x in pred.origen}) != [str(o) for o in part.origenes_prueba]: P_(f"{nombre} {k}: orígenes")
            mases.append(float(recalcular(pred, s)[0]["total", "TODAS", "mase"]))
            if k == 0 and not pred.equals(pd.read_parquet(car / f"pred_test_{nombre}.parquet")): P_(f"{nombre}: pred_test no es run_id 0")
            if pronosticar:
                for o in part.origenes_prueba:
                    m = ex.cargar_modelo(pt, s[f <= pd.Timestamp(o)], c[fc <= pd.Timestamp(o) + pd.Timedelta(days=30)])
                    if not np.array_equal(m.pronosticar(o, 30, cfg["cuantiles"])[Q].to_numpy(), pred[pred.origen == o][Q].to_numpy()): P_(f"{nombre} {k}: el .pt con la serie truncada en {o} no da el parquet"); break
        r, b = res["modelos"][nombre], res["comparacion"]["redes"][nombre]["TODAS"]
        reg = refs["regresion_calendario"]["total", "TODAS", "mase"]
        ok = (np.isclose(r["TODAS"]["mase"]["media"], np.mean(mases)) and np.isclose(r["TODAS"]["mase"]["desviacion"], np.std(mases, ddof=1) if len(mases) > 1 else 0)
              and r["n_validas"] == len(mases) and b["n_semillas_mejores"] == sum(x < reg for x in mases) and np.isclose(b["diferencia_media"], np.mean(mases) - reg))
        if not ok: P_(f"{nombre}: el resumen no es el de sus parquet (recalculado {np.mean(mases):.4f}, summary {r['TODAS']['mase']['media']:.4f})")
        if len(set(np.round(mases, 12))) != len(mases): P_(f"{nombre}: dos semillas con la misma MASE")
    if load_json(car / "mejor_red.json") != res["mejor_red"]: P_("mejor_red.json ≠ summary")
    vmin = min(hpo["familias"].values(), key=lambda d: d["ganadora"]["mase_media"])
    if res["mejor_red"]["modelo"] != f"red_{vmin['ganadora']['params']['modelo.tipo']}": P_("mejor_red no es el argmin de validación")
    if len(codigos) > 1: P_(f"semillas escritas con {len(codigos)} versiones de experimento.py")
    if res["oficial"] and n != 30: P_(f"oficial con n = {n} ≠ 30")
    sobran = [p.name for p in (car / "semillas").glob("*.json") if int(re.search(r"seed(\d+)", p.name).group(1)) >= n]
    if sobran: P_(f"sobran semillas {sobran}")
    return problemas


if __name__ == "__main__":
    if "--autoprueba" in sys.argv:
        import contextlib, io, shutil, tempfile
        raiz, s, c = montar(); sal = Path(tempfile.mkdtemp(prefix="an5ver_")); cfg = t.cfg_oficial(raiz, sal, n=2)
        with contextlib.redirect_stdout(io.StringIO()):
            ex.main(apply_overrides(cfg, ["experimento.solo_mejor_red=true"])); ex.main(cfg)
        print("limpia:", verificar(cfg, True))
        for nom, fn in {"MASE editada": lambda j: j["metricas"]["TODAS"].update(mase=0.1), "pinball de h=5 editada": lambda j: j["metricas"]["por_dia"]["TODAS"]["pinball_q0.9"].__setitem__(4, 0.0),
                        "fallida a mano": lambda j: j.update(estado="fallida"), "épocas editadas": lambda j: j.update(epocas=1 + j["epocas"]), "otro código": lambda j: j.update(experimento_sha256="z")}.items():
            d = Path(tempfile.mkdtemp(prefix="an5ver_")); shutil.copytree(sal, d, dirs_exist_ok=True); r = d / "res/semillas/red_mlp_seed1.json"; j = load_json(r); fn(j); save_json(r, j)
            print(f"{nom}:", [x[:110] for x in verificar(apply_overrides(cfg, [f"experimento.carpeta={d/'res'}", f"experimento.modelos={d/'mod'}"]))])
        raise SystemExit
    arg = [a for a in sys.argv[1:] if not a.startswith("--")]
    p = verificar(load_config(arg[0] if arg else "configs/m1/experimento.yaml"), "--pronosticar" in sys.argv)
    print("SIN PROBLEMAS" if not p else "\n".join(p)); raise SystemExit(bool(p))
