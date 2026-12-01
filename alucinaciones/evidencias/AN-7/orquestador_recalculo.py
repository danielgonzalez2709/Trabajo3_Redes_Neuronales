"""Orquestador AN-7: recalcula B, A, sobrantes, faltantes y r* con numpy propio (sin valor_pronostico.py ni dimensionar). Correr desde la raíz."""
import json, numpy as np, pandas as pd
from src.m1_demanda import operacion as op
from src.m1_demanda.valor_pronostico import parametros_operacion
from src.comun.config import load_config
P = parametros_operacion(load_config("configs/m1/operacion.yaml")); g, pr = P["globales"], P["por_ruta"]
cap = {r: sum(v * P["por_clase"][c]["capacidad_pasajeros"] for c, v in P["composicion_clases"][r].items()) for r in pr}
rho = {r: min(1, g["ocupacion_objetivo"] * pr[r]["multiplicador_ocupacion"]) for r in pr}; f = {r: pr[r]["fraccion_demanda_en_origen"] for r in pr}
techo = lambda x: np.ceil(x - 1e-9)
def calc(d, col):
    d = d.assign(origen=d.origen.astype(str), fecha=d.fecha.astype(str)); R = d.ruta_id
    cp, rh, fr = R.map(cap), R.map(rho), R.map(f)
    dp, dn = techo(fr * d[col].clip(lower=0) / (cp * rh)), techo(fr * d.y / (cp * rh))
    B, A = (fr * d.y - dp * cp * rh).clip(lower=0).sum(), (fr * d.y - dp * cp).clip(lower=0).sum()
    d = d.assign(dp=dp, dn=dn, cor=[" | ".join(sorted((r, P["ruta_regreso"][r]))) for r in R], v=[g["horas_operacion_h"] / pr[r]["tiempo_ciclo_h"] for r in R])
    c = d.groupby(["origen", "fecha", "cor"]).agg(dp=("dp", "max"), dn=("dn", "max"), v=("v", "first"), n=("dp", "size")); assert (c.n == 2).all()
    vp, vn = techo(c.dp / c.v), techo(c.dn / c.v)
    return np.array([B, A, (vp - vn).clip(lower=0).sum(), (vn - vp).clip(lower=0).sum(), vp.sum()])
R = "results/data/m1/"; S = json.load(open(R + "valor_pronostico/resumen.json")); O = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]
K = ["sin_atender_B", "sin_atender_A", "sobrantes", "faltantes", "vehiculos_dia_plan"]
peor = 0.0
for m, fte, rutas in [("regresion_calendario", "determinista", [R + "pred_test_regresion_calendario.parquet"]), ("ingenuo_estacional", "determinista", [R + "pred_test_ingenuo_estacional.parquet"]),
                      ("red_gru", "media_30", [R + f"semillas/pred/red_gru_seed{k}.parquet" for k in range(30)]), ("red_mlp", "media_30", [R + f"semillas/pred/red_mlp_seed{k}.parquet" for k in range(30)])]:
    X = {o: np.mean([calc(pd.read_parquet(p), o) for p in rutas], axis=0) for o in O}
    for o in O:
        t = np.array([S["totales"][m][fte][o]["total"][k] for k in K]); peor = max(peor, float(np.max(np.abs(X[o] - t) / np.maximum(np.abs(t), 1))))
    a, b = X["punto"], X["q0.9"]; print(m, fte, "r*", round((b[2] - a[2]) / (a[0] - b[0]), 4), "resumen", round(S["cruces"][m][fte]["punto_a_q0.9"]["r_estrella"], 4), "| B,sobr punto", a[[0, 2]].round(0), "P90", b[[0, 2]].round(0))
print("peor diferencia relativa:", peor)
