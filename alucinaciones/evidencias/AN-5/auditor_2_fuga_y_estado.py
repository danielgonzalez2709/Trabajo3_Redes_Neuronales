"""Auditor AN-5, preguntas 1, 2 y 5 (sintéticos). .venv/bin/python alucinaciones/evidencias/AN-5/auditor_2_fuga_y_estado.py"""
import json, random, subprocess, sys
import numpy as np, torch
from auditor_comun import *

COLS = ["origen", "ruta_id", "h", "punto", "q0.5", "q0.75", "q0.9", "q0.95"]


def pesos_iguales(a, b):
    sa, sb = a["red"].red.state_dict(), b["red"].red.state_dict()
    return all(torch.equal(sa[k], sb[k]) for k in sa)


def curva(c):
    return {k: v for k, v in c["curva"].items() if not k.startswith("tiempo")}


def huella(c):
    import hashlib
    b = b"".join(v.numpy().tobytes() for v in c["red"].red.state_dict().values())
    return hashlib.sha256(b + c["prediccion"][COLS[3:]].to_numpy().tobytes() + json.dumps([curva(c), c["metricas"]]).encode()).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) > 1:  # otro proceso: <carpeta mesa> <tipo> <run_id> <hilos iniciales>
        raiz, tipo, k, hilos = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        torch.set_num_threads(hilos)
        s, c = serie_y_calendario()
        cfg = apply_overrides(load_config(raiz / "red_mlp.yaml"), [f"modelo.tipo={tipo}"])
        print(huella(ex.correr_semilla(cfg, s, c, P, k)))
        raise SystemExit
    raiz, s, c = montar()
    f = pd.to_datetime(s["fecha"]); fin = pd.Timestamp(P.fin_entrenamiento); d = f > fin
    fc = pd.to_datetime(c["fecha"]); dc = fc > fin
    print("columnas serie:", list(s.columns), "| calendario:", list(c.columns), "| anómalos en la prueba:", int(s.loc[d, "anomalo"].sum()) if "anomalo" in s else "-")
    rng = np.random.default_rng(1)
    pert = {
        "prueba x10": (s.assign(pasajeros=s.pasajeros.where(~d, s.pasajeros * 10)), c),
        "prueba = 0": (s.assign(pasajeros=s.pasajeros.where(~d, 0)), c),
        "prueba permutada": (s.assign(pasajeros=s.pasajeros.where(~d, pd.Series(rng.permutation(s.pasajeros.to_numpy()), s.index))), c),
        "prueba sin_registro alterado": (s.assign(sin_registro=s.sin_registro | (d & (rng.random(len(s)) < .5))), c),
        "demás columnas numéricas de la serie x7 (todas las fechas)": (s.assign(**{k: s[k] * 7 for k in s.select_dtypes("number").columns if k != "pasajeros"}), c),
        "anomalo invertido (todas las fechas)": (s.assign(anomalo=~s.anomalo) if "anomalo" in s else s, c),
        "calendario > fin: todos los bool invertidos": (s, c.assign(**{k: c[k] ^ dc for k in c.select_dtypes("bool").columns})),
        "filas de la serie barajadas": (s.sample(frac=1, random_state=3).reset_index(drop=True), c),
        "la primera ruta, 2023 entero en NaN de registro": (s.assign(sin_registro=s.sin_registro | (d & (s.ruta_id == s.ruta_id.min()))), c),
    }
    ref = {}
    for tipo in ("mlp", "gru", "lstm"):
        cfg = apply_overrides(load_config(raiz / "red_mlp.yaml"), [f"modelo.tipo={tipo}"])
        b = ref[tipo] = ex.correr_semilla(cfg, s, c, P, 0)
        for nombre, (s2, c2) in pert.items():
            try:
                o = ex.correr_semilla(cfg, s2, c2, P, 0)
                print(f"{tipo:4} | {nombre}: curva igual={curva(o) == curva(b)}, pesos iguales={pesos_iguales(o, b)}, respaldo igual={o['red']._respaldo == b['red']._respaldo}, "
                      f"pronóstico igual={np.array_equal(o['prediccion'][COLS[3:]], b['prediccion'][COLS[3:]])}", flush=True)
            except Exception as e:
                print(f"{tipo:4} | {nombre}: {type(e).__name__}: {str(e)[:150]}", flush=True)
        # (2) cada origen con la serie truncada en el origen, con la red CARGADA del .pt
        pt = raiz / f"{tipo}.pt"; ex.guardar_modelo(b["red"], pt); peor = 0
        for o in P.origenes_prueba:
            m = ex.cargar_modelo(pt, s[f <= pd.Timestamp(o)], c[fc <= pd.Timestamp(o) + pd.Timedelta(days=30)])
            p = m.pronosticar(o, 30, cfg["cuantiles"])
            a = b["prediccion"][b["prediccion"].origen == o]
            peor = max(peor, float(np.abs(p[COLS[3:]].to_numpy() - a[COLS[3:]].to_numpy()).max()))
        print(f"{tipo:4} | red del .pt con la serie TRUNCADA en cada uno de los {len(P.origenes_prueba)} orígenes: diferencia máxima = {peor}")
        r = ex.cargar_modelo(pt, s, c)
        for o in (date(2022, 12, 30), date(2022, 9, 30)):
            try:
                r.pronosticar(o, 30, cfg["cuantiles"]); print(f"{tipo:4} | RedGuardada pronosticó desde {o} < fin")
            except ValueError as e:
                print(f"{tipo:4} | RedGuardada origen {o}: rechaza ({str(e)[:60]}…)")
    # RedGuardada con serie de OTRA forma (¿silencio?)
    cfg = load_config(raiz / "red_mlp.yaml"); b = ref["mlp"]; pt = raiz / "mlp.pt"
    o = P.origenes_prueba[0]; a = b["prediccion"][b["prediccion"].origen == o][COLS[3:]].to_numpy()
    for nombre, s2 in {"serie sin la columna sin_registro": s.drop(columns="sin_registro"), "serie barajada": s.sample(frac=1, random_state=1)}.items():
        p = ex.cargar_modelo(pt, s2, c).pronosticar(o, 30, cfg["cuantiles"])[COLS[3:]].to_numpy()
        print(f"RedGuardada, {nombre}: igual={np.array_equal(p, a)}")
    # (5) estado
    print("\n--- estado: semilla 2 sola, después de otras, RNG movido, hilos distintos, otro proceso")
    for tipo in ("mlp", "gru"):
        cfg = apply_overrides(load_config(raiz / "red_mlp.yaml"), [f"modelo.tipo={tipo}"])
        h = {"sola": huella(ex.correr_semilla(cfg, s, c, P, 2))}
        ex.correr_semilla(cfg, s, c, P, 0); ex.correr_semilla(load_config(raiz / "red_secuencial.yaml"), s, c, P, 1)
        h["después de otras dos"] = huella(ex.correr_semilla(cfg, s, c, P, 2))
        torch.manual_seed(999); np.random.seed(5); random.seed(7); torch.rand(1000); torch.set_num_threads(6)
        h["RNG global movido y 6 hilos globales"] = huella(ex.correr_semilla(cfg, s, c, P, 2))
        torch.use_deterministic_algorithms(False); torch.set_num_threads(1)
        h["deterministic False antes"] = huella(ex.correr_semilla(cfg, s, c, P, 2))
        for hilos in (1, 8):
            r = subprocess.run([sys.executable, __file__, str(raiz), tipo, "2", str(hilos)], capture_output=True, text=True)
            h[f"otro proceso, {hilos} hilos iniciales"] = (r.stdout.strip().splitlines() or [r.stderr[-200:]])[-1]
        print(tipo, {k: v[:12] for k, v in h.items()}, "IGUALES" if len(set(h.values())) == 1 else "DISTINTAS", flush=True)
