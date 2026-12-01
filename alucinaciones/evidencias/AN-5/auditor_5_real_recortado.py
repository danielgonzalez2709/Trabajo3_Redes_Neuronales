"""Auditor AN-5: datos reales SOLO <= 2022-12-31 (curvas de validación) y guardas T3 reales (solo huellas). Nunca evalúa la prueba."""
import subprocess
import numpy as np
from auditor_comun import *

cfg = load_config("configs/m1/experimento.yaml")
plan = ex.preparar(cfg); ex.comprobar_referencias(plan)
print("T3 real pasa en esta máquina:", [r.nombre for r in plan.redes], "| oficial", plan.oficial, "| semillas", plan.n_semillas, "| mejor_red", plan.mejor_red["modelo"])
print("evidencia:", {k: (v[:8] if isinstance(v, str) and len(v) == 64 else v) for k, v in plan.redes[0].evidencia.items()})
print("git status de hpo y red_*.yaml:", repr(subprocess.run(["git", "status", "--short", "results/data/m1/hpo_ensayos.json", "configs/m1", "src", "results"], capture_output=True, text=True).stdout))
print("¿mejor_red.json / semillas / summary reales ya existen?", [p for p in ("mejor_red.json", "semillas", "summary.json") if (Path("results/data/m1") / p).exists()])
doc = load_json("results/data/m1/hpo_ensayos.json")
for f, d in doc["familias"].items():
    g = d["ganadora"]; top = [x for x in d["top3_reevaluacion"] if x.get("mase_media") is not None]
    e = next(x for x in d["ensayos"] if x["numero"] == g["numero"])
    cand = next(x for x in top if x["numero"] == g["numero"])
    validos = sorted((x for x in d["ensayos"] if x["estado"] == "completado"), key=lambda x: (x["valor"], x["numero"]))[:3]
    print(f"{f}: params ganadora == ensayo {g['numero']}: {e['params'] == g['params']}; media = media de sus semillas: {np.isclose(np.mean([s['valor'] for s in cand['semillas']]), g['mase_media'], rtol=1e-12)}; "
          f"es el argmin del top-3: {min(top, key=lambda x: (x['mase_media'], x['numero']))['numero'] == g['numero']}; top-3 = 3 mejores ensayos: {sorted(x['numero'] for x in validos) == sorted(x['numero'] for x in d['top3_reevaluacion'])}; "
          f"desviación de las semillas (ddof=1): {np.std([s['valor'] for s in cand['semillas']], ddof=1):.4f}")
s, c = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
s = s[pd.to_datetime(s["fecha"]) <= "2022-12-31"].reset_index(drop=True); c = c[pd.to_datetime(c["fecha"]) <= "2022-12-31"].reset_index(drop=True)
for r, ks in ((plan.redes[0], (0, 1, 2, 3, 4)), (plan.redes[1], (1,))):
    for k in ks:
        o = rd.curva_de_aprendizaje(r.cfg, ex._hasta(s, P.fin_entrenamiento), c, P, ex.semilla_de(r.cfg, k))
        print(f"{r.nombre} run_id {k}: ahora {o['mejor_epoca']}/{o['epoca_parada']}, AN-4 {r.control[k]}, igual={ {x: o[x] for x in ('mejor_epoca', 'epoca_parada')} == r.control[k]}, {o['tiempo_s']:.0f} s, val mínima {min(o['perdida_val']):.4f}, última {o['perdida_val'][-1]:.4f}", flush=True)
