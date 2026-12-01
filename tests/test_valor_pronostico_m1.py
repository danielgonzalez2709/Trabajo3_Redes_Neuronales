"""AN-7: valor del pronóstico (negocio 3; spec de Andrés §3.5, G1–G12 [DECIDIDO, Andrés, 1-dic]).

Definiciones (o = origen/plan, r = ruta, c = corredor, d = fecha, f = fraccion_origen, ρ_r = min(1, ρ · m_r)):
    plan       = dimensionar() con el pronóstico recortado a 0; necesidad = dimensionar() con y (una llamada por origen)
    sin atender B = Σ_{o,r,d} max(0, f·y − despachos · cap_ef · ρ_r)      (pasajeros que suben en origen)
    sin atender A = Σ_{o,r,d} max(0, f·y − despachos · cap_ef)            (pasajeros sin silla, bus lleno)
    sobrantes = Σ_{o,c,d} max(0, veh_plan − veh_nec);  faltantes = Σ max(0, veh_nec − veh_plan)   (una vez por corredor)
    costo(r) = r · sin atender B + sobrantes (vehículos-día); los faltantes se reportan y NO entran.

Las pruebas con cuentas a mano usan el par A-B / B-A de `test_operacion_m1` con f = 0,5 y 1,0 y m = 1 y 0,5 (ρ_r = 0,8 y
0,4); su cuenta está en el comentario de cada prueba. Las de datos reales usan una copia pequeña (3 orígenes, 2 semillas) de
`results/data/m1/` para que el archivo corra en segundos. Ninguna usa internet ni torch.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import operacion as op
from src.m1_demanda import valor_pronostico as vp

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "m1" / "valor_pronostico.yaml"
M1 = ROOT / "results" / "data" / "m1"
OPCIONES = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]
TRAMOS = [[1, 7], [8, 14], [15, 30]]


# ----------------------------------------------------------------------------------------- caso a mano (sin datos)

def _params() -> dict:
    """Par A-B / B-A: cap_ef 30 y 24; ρ = 0,8; f = 0,5 y 1,0; m = 1,0 y 0,5 → ρ_r = 0,8 y 0,4; v = 18 / 9 = 2."""
    g = {
        "ocupacion_objetivo": 0.8, "cuantil": 0.9, "horas_operacion_h": 18.0, "jornada_efectiva_h": 7.0,
        "jornada_max_diaria_h": 8.0, "jornada_max_semanal_h": 42.0, "ausentismo": 0.09,
        "umbral_segundo_conductor_h": 8.0, "dias_descanso_semana": 1,
        "costo_pasajero_sin_atender": 1.0, "costo_vehiculo_dia_sobrante": 1.0,
    }
    base = {"tiempo_ciclo_h": 9.0, "tiempo_recorrido_h": 4.0}
    return {
        "globales": g,
        "por_ruta": {"A-B": {**base, "fraccion_demanda_en_origen": 0.5, "multiplicador_ocupacion": 1.0},
                     "B-A": {**base, "fraccion_demanda_en_origen": 1.0, "multiplicador_ocupacion": 0.5}},
        "por_clase": {"BUS": {"capacidad_pasajeros": 30.0}, "MICROBUS": {"capacidad_pasajeros": 18.0}},
        "composicion_clases": {"A-B": {"BUS": 1.0, "MICROBUS": 0.0}, "B-A": {"BUS": 0.5, "MICROBUS": 0.5}},
        "ruta_regreso": {"A-B": "B-A", "B-A": "A-B"},
    }


# (ruta, fecha, h, y, punto); q0.9 = y (plan = necesidad); h = días desde el origen 2023-01-01
_CASO = [
    ("A-B", "2023-01-02", 1, 100, 80), ("B-A", "2023-01-02", 1, 150, 130),
    ("A-B", "2023-01-09", 8, 40, 20), ("B-A", "2023-01-09", 8, 20, -5),
    ("A-B", "2023-01-16", 15, 10, 200), ("B-A", "2023-01-16", 15, 10, 100),
]


def _pred(filas=_CASO, origen: str = "2023-01-01") -> pd.DataFrame:
    d = pd.DataFrame(filas, columns=["ruta_id", "fecha", "h", "y", "punto"])
    d.insert(0, "origen", origen)
    d["q0.5"] = d["punto"].astype(float)
    d["q0.75"] = d["punto"].astype(float)
    d["q0.9"] = d["y"].astype(float)
    d["q0.95"] = d["punto"].astype(float)
    d["punto"] = d["punto"].astype(float)
    d["y"] = d["y"].astype(float)
    return vp.normalizar_pred(d, OPCIONES)


def _evaluar(pred: pd.DataFrame, opcion: str, params: dict | None = None):
    params = params or _params()
    return vp.evaluar_opcion(pred, opcion, params, vp.calcular_necesidad(pred, params))


def test_caso_a_mano_punto_sin_atender_sobrantes_y_faltantes():
    # Necesidad (despachos = ⌈f·y / (cap_ef·ρ_r)⌉; A-B: 24 útiles por 0,5·y → 0,5·y/24; B-A: y/9,6):
    #   d1: A-B ⌈50/24⌉ = 3, B-A ⌈150/9,6⌉ = 16 → veh ⌈16/2⌉ = 8;  d2: 1 y 3 → 2;  d3: 1 y 2 → 1       Σ veh_nec = 11
    # Plan con el punto (B-A de d2 = −5 → 0):
    #   d1: A-B ⌈40/24⌉ = 2, B-A ⌈130/9,6⌉ = 14 → 7;  d2: A-B ⌈10/24⌉ = 1, B-A 0 → ⌈1/2⌉ = 1;  d3: 5 y 11 → 6   Σ veh_plan = 14
    # sobrantes = max(0, 7−8) + max(0, 1−2) + max(0, 6−1) = 5;  faltantes = 1 + 1 + 0 = 2
    # sin atender B: d1 A-B 50 − 2·30·0,8 = 2; B-A 150 − 14·24·0,4 = 15,6; d2 A-B 20 − 24 → 0; B-A 20 − 0 = 20;
    #                d3 A-B 5 − 120 → 0; B-A 10 − 105,6 → 0                                           → B = 37,6
    # sin atender A (sin ρ): d1 50 − 60 → 0, 150 − 336 → 0; d2 20 − 24 → 0, 20 − 0 = 20; d3 0           → A = 20
    ev = _evaluar(_pred(), "punto")
    r = vp.resumir(ev, TRAMOS)
    t = r.total
    assert t["sin_atender_B"] == pytest.approx(37.6)
    assert t["sin_atender_A"] == pytest.approx(20.0)
    assert t["sobrantes"] == 5 and t["faltantes"] == 2
    assert t["vehiculos_dia_plan"] == 14 and t["vehiculos_dia_necesarios"] == 11
    assert t["pasajeros_origen_real"] == pytest.approx(255.0)       # 0,5·(100+40+10) + 1,0·(150+20+10)
    assert t["demanda_real"] == pytest.approx(330.0)
    assert ev.recortes == 1


def test_caso_a_mano_por_tramo_de_h():
    # d1 (h = 1) → tramo 1-7; d2 (h = 8) → 8-14; d3 (h = 15) → 15-30
    r = vp.resumir(_evaluar(_pred(), "punto"), TRAMOS)
    assert r.tramos["1-7"]["sin_atender_B"] == pytest.approx(17.6)
    assert (r.tramos["1-7"]["sobrantes"], r.tramos["1-7"]["faltantes"]) == (0, 1)
    assert r.tramos["8-14"]["sin_atender_B"] == pytest.approx(20.0)
    assert r.tramos["8-14"]["sin_atender_A"] == pytest.approx(20.0)
    assert (r.tramos["8-14"]["sobrantes"], r.tramos["8-14"]["faltantes"]) == (0, 1)
    assert r.tramos["15-30"]["sin_atender_B"] == pytest.approx(0.0)
    assert (r.tramos["15-30"]["sobrantes"], r.tramos["15-30"]["faltantes"]) == (5, 0)
    assert (r.tramos["1-7"]["vehiculos_dia_plan"], r.tramos["8-14"]["vehiculos_dia_plan"],
            r.tramos["15-30"]["vehiculos_dia_plan"]) == (7, 1, 6)


def test_el_tramo_se_decide_por_h_y_no_por_la_fecha():
    # La fecha 2023-01-02 es origen + 1 (tramo 1-7) pero h = 20: manda h (núcleo §5.3), el tramo es 15-30.
    filas = [(a, "2023-01-02", 20, y, p) if i < 2 else (a, f, h, y, p) for i, (a, f, h, y, p) in enumerate(_CASO)]
    r = vp.resumir(_evaluar(_pred(filas), "punto"), TRAMOS)
    assert r.tramos["1-7"]["sin_atender_B"] == pytest.approx(0.0) and r.tramos["1-7"]["faltantes"] == 0
    assert r.tramos["15-30"]["sin_atender_B"] == pytest.approx(17.6)


def test_el_corredor_se_cuenta_una_sola_vez():
    # Las dos rutas de A-B / B-A repiten flota: contar filas de ruta daría 2 · 5 = 10 sobrantes y 2 · 14 = 28 vehículos-día.
    ev = _evaluar(_pred(), "punto")
    assert len(ev.filas_corredor) == 3 and len(ev.filas_ruta) == 6
    t = vp.resumir(ev, TRAMOS).total
    assert t["sobrantes"] == 5 and t["vehiculos_dia_plan"] == 14


def test_sin_atender_usa_f_por_y_y_no_y():
    # Con y en vez de f·y, d1 A-B daría 100 − 48 = 52 (no 2): B = 2 + 15,6 + 20 + … ≠ 37,6; por ruta A-B = 2 (no 52)
    r = vp.resumir(_evaluar(_pred(), "punto"), TRAMOS)
    assert r.por_ruta.loc["A-B", "sin_atender_B"] == pytest.approx(2.0)
    assert r.por_ruta.loc["B-A", "sin_atender_B"] == pytest.approx(35.6)
    # pasajeros que suben en origen: f · y, A-B 0,5·(100+40+10) = 75; B-A 1,0·(150+20+10) = 180
    assert r.por_ruta.loc["A-B", "pasajeros_origen_real"] == pytest.approx(75.0)
    assert r.por_ruta.loc["B-A", "pasajeros_origen_real"] == pytest.approx(180.0)


def test_rho_es_el_de_cada_ruta_y_no_el_global():
    # ρ_r = min(1, 0,8 · m_r): 0,8 en A-B y 0,4 en B-A. Con ρ global 0,8 en B-A, d1 daría 150 − 14·24·0,8 < 0 → 0 (no 15,6).
    r = vp.resumir(_evaluar(_pred(), "punto"), TRAMOS)
    assert r.por_ruta.loc["A-B", "rho_r"] == pytest.approx(0.8)
    assert r.por_ruta.loc["B-A", "rho_r"] == pytest.approx(0.4)
    assert r.por_ruta.loc["B-A", "sin_atender_B"] == pytest.approx(35.6)   # 15,6 + 20
    # la definición A (bus lleno) no usa ρ_r
    assert r.por_ruta.loc["B-A", "sin_atender_A"] == pytest.approx(20.0)
    # con m = 1 en las dos rutas el multiplicador desaparece: ρ_r = 0,8 también en B-A
    p = _params()
    p["por_ruta"]["B-A"]["multiplicador_ocupacion"] = 1.0
    r2 = vp.resumir(_evaluar(_pred(), "punto", p), TRAMOS)
    assert r2.por_ruta.loc["B-A", "rho_r"] == pytest.approx(0.8)


def test_rho_tiene_tope_1():
    p = _params()
    p["por_ruta"]["A-B"]["multiplicador_ocupacion"] = 2.0       # 0,8 · 2 = 1,6 → 1
    r = vp.resumir(_evaluar(_pred(), "punto", p), TRAMOS)
    assert r.por_ruta.loc["A-B", "rho_r"] == pytest.approx(1.0)


def test_plan_igual_a_la_demanda_real_no_deja_sobrantes_ni_faltantes_ni_sin_atender():
    # q0.9 de la caja = y: plan = necesidad. Como ⌈x − 1e-9⌉ del plan, B puede quedar en ~1e-9 (no más).
    r = vp.resumir(_evaluar(_pred(), "q0.9"), TRAMOS)
    t = r.total
    assert t["sobrantes"] == 0 and t["faltantes"] == 0
    assert t["vehiculos_dia_plan"] == t["vehiculos_dia_necesarios"] == 11
    assert t["sin_atender_B"] == pytest.approx(0.0, abs=1e-6)
    assert t["sin_atender_A"] == pytest.approx(0.0, abs=1e-6)


def test_la_opcion_se_empareja_con_su_columna():
    # «punto» y «q0.9» de la misma tabla dan resultados distintos; cada etiqueta usa SU columna
    p = _pred()
    a = vp.resumir(_evaluar(p, "punto"), TRAMOS).total
    b = vp.resumir(_evaluar(p, "q0.9"), TRAMOS).total
    assert a["sobrantes"] == 5 and b["sobrantes"] == 0
    assert vp.resumir(_evaluar(p, "q0.5"), TRAMOS).total == a      # q0.5 = punto en este caso


def test_pronosticos_negativos_se_recortan_a_cero_y_se_cuentan():
    # B-A de d2 = −5 → 0 (un recorte); con −5 sin recortar, f·D/(cap·ρ) < 0 y max(0, ·) → 0 también, pero el conteo manda
    p = _pred()
    assert _evaluar(p, "punto").recortes == 1
    assert _evaluar(p, "q0.9").recortes == 0
    # recortar = max(0, x): el plan con −5 es el de 0
    cero = p.copy()
    cero.loc[cero["punto"] < 0, "punto"] = 0.0
    assert vp.resumir(_evaluar(p, "punto"), TRAMOS).total == vp.resumir(_evaluar(cero, "punto"), TRAMOS).total


def test_el_conteo_de_recortes_suma_todas_las_celdas_negativas():
    otro = _pred()
    otro.loc[otro["ruta_id"] == "A-B", "punto"] = -1.0
    assert _evaluar(otro, "punto").recortes == 4


def test_dos_origenes_con_las_mismas_fechas_no_chocan_y_suman():
    # En la prueba real las fechas se repiten entre orígenes: una llamada a dimensionar() por origen (rechaza repetidas)
    uno = _pred()
    dos = pd.concat([uno, _pred(origen="2023-01-08")], ignore_index=True)
    dos = vp.normalizar_pred(dos, OPCIONES)
    t1 = vp.resumir(_evaluar(uno, "punto"), TRAMOS)
    t2 = vp.resumir(_evaluar(dos, "punto"), TRAMOS)
    assert t2.n_planes == 2 and t1.n_planes == 1
    assert t2.total["sobrantes"] == 2 * t1.total["sobrantes"] == 10
    assert t2.total["sin_atender_B"] == pytest.approx(2 * t1.total["sin_atender_B"])
    assert list(t2.por_origen["origen"]) == ["2023-01-01", "2023-01-08"]


def test_la_necesidad_usa_la_misma_y_para_todas_las_opciones():
    p = _pred()
    nec = vp.calcular_necesidad(p, _params())
    a = vp.evaluar_opcion(p, "punto", _params(), nec)
    b = vp.evaluar_opcion(p, "q0.9", _params(), nec)
    assert a.filas_ruta["y"].tolist() == b.filas_ruta["y"].tolist() == [100, 150, 40, 20, 10, 10]
    assert a.filas_corredor["veh_nec"].tolist() == b.filas_corredor["veh_nec"].tolist() == [8, 2, 1]


def test_normalizar_pred_rechaza_y_con_nan_y_columnas_faltantes():
    d = _pred().copy()
    d.loc[0, "y"] = np.nan
    with pytest.raises(ValueError, match="y"):
        vp.normalizar_pred(d, OPCIONES)
    with pytest.raises(ValueError, match="q0.9"):
        vp.normalizar_pred(_pred().drop(columns=["q0.9"]), OPCIONES)


def test_y_comun_a_todos_los_modelos():
    base = _pred()
    vp.verificar_y_comun({"a": base, "b": base.copy()})
    otra = base.copy()
    otra.loc[2, "y"] = 41.0
    with pytest.raises(ValueError, match="b"):
        vp.verificar_y_comun({"a": base, "b": otra})
    corta = base.iloc[:-2].reset_index(drop=True)
    with pytest.raises(ValueError, match="c"):
        vp.verificar_y_comun({"a": base, "c": corta})


def test_pred_test_de_la_red_debe_ser_la_semilla_0():
    base = _pred()
    vp.verificar_semilla(base, base.copy(), "red_x")
    otra = base.copy()
    otra.loc[0, "punto"] += 1e-6
    with pytest.raises(ValueError, match="red_x"):
        vp.verificar_semilla(base, otra, "red_x")


# ------------------------------------------------------------------------------------------------- costo y cruces

def test_costo_es_r_por_sin_atender_mas_sobrantes_y_no_incluye_faltantes():
    assert vp.costo(0.5, 40.0, 7) == pytest.approx(27.0)
    assert vp.costo(0.0, 40.0, 7) == pytest.approx(7.0)
    # los faltantes no entran: la firma ni siquiera los recibe, y el costo del caso a mano es r · 37,6 + 5
    t = vp.resumir(_evaluar(_pred(), "punto"), TRAMOS).total
    assert vp.costo(2.0, t["sin_atender_B"], t["sobrantes"]) == pytest.approx(2 * 37.6 + 5)


def test_r_defecto_es_la_razon_de_operacion_yaml():
    g = {"costo_pasajero_sin_atender": 1.0, "costo_vehiculo_dia_sobrante": 1.0}
    assert vp.r_defecto(g) == pytest.approx(1.0)
    assert vp.r_defecto({"costo_pasajero_sin_atender": 2.0, "costo_vehiculo_dia_sobrante": 4.0}) == pytest.approx(0.5)
    with pytest.raises(ValueError, match="costo_vehiculo_dia_sobrante"):
        vp.r_defecto({"costo_pasajero_sin_atender": 2.0, "costo_vehiculo_dia_sobrante": 0.0})
    real = load_config(ROOT / "configs" / "m1" / "operacion.yaml")["operacion"]
    assert vp.r_defecto(real) == pytest.approx(real["costo_pasajero_sin_atender"] / real["costo_vehiculo_dia_sobrante"])


def test_rejilla_logaritmica_de_r():
    r = vp.rejilla_r({"r_min": 1e-3, "r_max": 10, "n_puntos": 200})
    assert len(r) == 200 and r[0] == pytest.approx(1e-3) and r[-1] == pytest.approx(10.0)
    razones = r[1:] / r[:-1]
    assert np.allclose(razones, razones[0])                       # logarítmica: razón constante
    with pytest.raises(ValueError):
        vp.rejilla_r({"r_min": 0.0, "r_max": 10, "n_puntos": 200})


def test_cruce_exacto_a_mano():
    # a = (sobrantes 10, sin atender 50) → 10 + 50 r;  b = (30, 20) → 30 + 20 r;  iguales en r* = (30 − 10) / (50 − 20) = 2/3
    c = vp.cruce((10, 50), (30, 20), "a", "b")
    assert c["relacion"] == "cruce"
    assert c["r_estrella"] == pytest.approx(2 / 3)
    assert c["opcion_menos_sobrantes"] == "a" and c["opcion_menos_sin_atender"] == "b"
    assert vp.costo(c["r_estrella"], 50, 10) == pytest.approx(vp.costo(c["r_estrella"], 20, 30))
    # el orden de los argumentos no cambia el resultado
    c2 = vp.cruce((30, 20), (10, 50), "b", "a")
    assert c2["r_estrella"] == pytest.approx(2 / 3) and c2["opcion_menos_sobrantes"] == "a"


def test_cruce_coincide_con_el_cambio_de_opcion_en_la_rejilla():
    a, b = (10.0, 50.0), (30.0, 20.0)
    c = vp.cruce(a, b, "a", "b")
    rejilla = vp.rejilla_r({"r_min": 1e-3, "r_max": 10, "n_puntos": 200})
    gana_a = [vp.costo(r, a[1], a[0]) < vp.costo(r, b[1], b[0]) for r in rejilla]
    cambios = [i for i in range(1, len(rejilla)) if gana_a[i] != gana_a[i - 1]]
    assert len(cambios) == 1
    assert rejilla[cambios[0] - 1] < c["r_estrella"] <= rejilla[cambios[0]]
    assert gana_a[0] and not gana_a[-1]                            # r → 0: gana a (menos sobrantes)


def test_si_una_opcion_domina_no_hay_cruce_y_se_dice_quien():
    c = vp.cruce((10, 20), (30, 50), "a", "b")                      # a es mejor en ambas
    assert c["r_estrella"] is None and c["relacion"] == "domina" and c["domina"] == "a"
    c = vp.cruce((30, 50), (10, 20), "a", "b")
    assert c["r_estrella"] is None and c["domina"] == "b"
    c = vp.cruce((10, 20), (10, 50), "a", "b")                      # empate en sobrantes, a menos sin atender
    assert c["r_estrella"] is None and c["domina"] == "a"
    c = vp.cruce((10, 20), (30, 20), "a", "b")                      # empate en sin atender, a menos sobrantes
    assert c["r_estrella"] is None and c["domina"] == "a"


def test_empate_exacto_se_declara():
    c = vp.cruce((10, 20), (10, 20), "a", "b")
    assert c["relacion"] == "empate" and c["r_estrella"] is None and c["domina"] is None


def test_con_r_tendiendo_a_cero_gana_la_opcion_con_menos_sobrantes():
    # (no «menos vehículos»): mismas curvas, cambia el criterio en r → 0
    puntos = {"a": (10.0, 50.0), "b": (30.0, 20.0), "c": (20.0, 80.0)}
    chico = 1e-9
    costos = {k: vp.costo(chico, s, v) for k, (v, s) in puntos.items()}
    assert min(costos, key=costos.get) == "a"
    assert vp.envolvente(puntos)[0]["opcion"] == "a"
    # y con vehículos_dia_plan distinto del orden de sobrantes: a tiene MÁS vehículos-día pero MENOS sobrantes
    env = vp.envolvente({"x": (0.0, 90.0), "y": (3.0, 10.0)})
    assert env[0]["opcion"] == "x"


def test_costo_es_monotono_creciente_en_r():
    rejilla = vp.rejilla_r({"r_min": 1e-3, "r_max": 10, "n_puntos": 200})
    c = [vp.costo(r, 37.6, 5) for r in rejilla]
    assert all(b >= a for a, b in zip(c, c[1:], strict=False))
    assert all(b > a for a, b in zip(c, c[1:], strict=False))     # sin atender > 0: estrictamente creciente


def test_envolvente_a_mano_y_coincide_con_la_rejilla():
    # (sobrantes, sin atender): p0 (0,100), p1 (5,60), p2 (10,50) nunca óptima, p3 (20,10), p4 (40,0)
    # cruces: p0→p1 en 5/40 = 0,125; p1→p3 en 15/50 = 0,3 (p1→p2 en 0,5 queda después); p3→p4 en 20/10 = 2
    puntos = {"p0": (0.0, 100.0), "p1": (5.0, 60.0), "p2": (10.0, 50.0), "p3": (20.0, 10.0), "p4": (40.0, 0.0)}
    env = vp.envolvente(puntos)
    assert [e["opcion"] for e in env] == ["p0", "p1", "p3", "p4"]
    assert [e["desde_r"] for e in env] == [0.0, pytest.approx(0.125), pytest.approx(0.3), pytest.approx(2.0)]
    assert [e["hasta_r"] for e in env] == [pytest.approx(0.125), pytest.approx(0.3), pytest.approx(2.0), None]
    rejilla = vp.rejilla_r({"r_min": 1e-3, "r_max": 10, "n_puntos": 200})
    for r in rejilla:
        mejor = min(puntos, key=lambda k: vp.costo(r, puntos[k][1], puntos[k][0]))
        en = next(e for e in env if e["desde_r"] <= r and (e["hasta_r"] is None or r < e["hasta_r"]))
        assert en["opcion"] == mejor, f"r = {r}"


def test_envolvente_con_puntos_identicos_declara_el_empate():
    env = vp.envolvente({"a": (0.0, 10.0), "b": (0.0, 10.0), "c": (5.0, 0.0)})
    assert env[0]["opcion"] == "a" and env[0]["empates"] == ["b"]
    assert env[-1]["opcion"] == "c"


def test_envolvente_si_una_domina_a_las_demas_es_la_unica():
    env = vp.envolvente({"a": (0.0, 0.0), "b": (3.0, 4.0), "c": (1.0, 9.0)})
    assert [e["opcion"] for e in env] == ["a"] and env[0]["hasta_r"] is None


# ------------------------------------------------------------------------------------- frontera e interpolación

def test_interpolacion_lineal_de_la_frontera_de_la_referencia():
    f = vp.frontera_ordenada({"a": (30.0, 20.0), "b": (0.0, 100.0), "c": (10.0, 60.0)})
    assert f == [(0.0, 100.0), (10.0, 60.0), (30.0, 20.0)]
    assert vp.interpolar(f, 5.0) == pytest.approx(80.0)
    assert vp.interpolar(f, 20.0) == pytest.approx(40.0)
    assert vp.interpolar(f, 0.0) == pytest.approx(100.0)          # los extremos están dentro
    assert vp.interpolar(f, 30.0) == pytest.approx(20.0)


def test_interpolacion_fuera_del_rango_es_nula():
    f = vp.frontera_ordenada({"a": (0.0, 100.0), "b": (30.0, 20.0)})
    assert vp.interpolar(f, -0.1) is None and vp.interpolar(f, 30.1) is None


def test_frontera_con_x_repetido_toma_el_menor_y():
    f = vp.frontera_ordenada({"a": (10.0, 70.0), "b": (10.0, 50.0), "c": (0.0, 100.0)})
    assert f == [(0.0, 100.0), (10.0, 50.0)]


def test_cuantas_semillas_quedan_por_debajo_de_la_frontera():
    f = vp.frontera_ordenada({"a": (0.0, 100.0), "b": (30.0, 20.0)})        # y(x) = 100 − (8/3) x
    semillas = [(15.0, 59.0), (15.0, 61.0), (45.0, 0.0), (15.0, 60.0)]      # y(15) = 60; la tercera está fuera de rango
    n_dentro, n_debajo = vp.por_debajo(f, semillas)
    assert (n_dentro, n_debajo) == (3, 1)                                   # 59 < 60; 61 no; 60 = 60 no (estricto)


def test_comparacion_con_la_referencia_misma_opcion_y_mejor_opcion_de_cada_una():
    ref = {"punto": (5.0, 40.0), "q0.9": (30.0, 10.0)}                      # costo(0,1): 9 y 31; costo(1): 45 y 40
    red = [{"punto": (5.0, 30.0), "q0.9": (35.0, 10.0)},                   # costo(0,1): 8 y 36
           {"punto": (6.0, 50.0), "q0.9": (28.0, 12.0)}]                   # costo(0,1): 11 y 29,2
    c = vp.comparar_con_referencia(red, ref, 0.1)
    assert c["misma_opcion"] == {"punto": 1, "q0.9": 1}                    # punto: 8<9, 11>9 ; q0.9: 36>31, 29,2<31
    # mejor opción de cada una: ref min(9, 31) = 9; red 1: min(8, 36) = 8 < 9; red 2: min(11, 29,2) = 11 > 9
    assert c["mejor_opcion_de_cada_una"]["n_menor"] == 1
    assert c["mejor_opcion_de_cada_una"]["optimista"] is True
    c1 = vp.comparar_con_referencia(red, ref, 1.0)                          # costo(1): ref 45 y 40; red1 35 y 45; red2 56 y 40
    assert c1["misma_opcion"] == {"punto": 1, "q0.9": 0}
    assert c1["mejor_opcion_de_cada_una"]["n_menor"] == 1                  # ref min 40; red1 35 < 40; red2 40 no (estricto)


def test_estadisticos_usan_desviacion_muestral_ddof_1():
    e = vp.estadisticos([1.0, 2.0, 4.0])
    assert e["media"] == pytest.approx(7 / 3)
    assert e["desviacion"] == pytest.approx(np.std([1.0, 2.0, 4.0], ddof=1))
    assert e["desviacion"] != pytest.approx(np.std([1.0, 2.0, 4.0], ddof=0))
    assert (e["mejor"], e["peor"]) == (1.0, 4.0)                           # mínimo y máximo
    assert vp.estadisticos([3.0])["desviacion"] is None


def test_opcion_de_la_regresion_con_la_cobertura_mas_cercana():
    cob = {"q0.5": 0.40, "q0.75": 0.66, "q0.9": 0.877, "q0.95": 0.93}
    assert vp.opcion_cobertura_mas_cercana(cob, 0.968) == "q0.95"
    assert vp.opcion_cobertura_mas_cercana(cob, 0.88) == "q0.9"
    assert vp.opcion_cobertura_mas_cercana(cob, 0.10) == "q0.5"


# ----------------------------------------------------------------------------------- mejor red y carpeta de salida

def test_la_mejor_red_se_lee_de_mejor_red_json(tmp_path):
    a = tmp_path / "mejor_red.json"
    a.write_text(json.dumps({"modelo": "red_gru"}), encoding="utf-8")
    assert vp.leer_mejor_red(a) == "red_gru"
    a.write_text(json.dumps({"modelo": "red_mlp"}), encoding="utf-8")
    assert vp.leer_mejor_red(a) == "red_mlp"
    a.write_text(json.dumps({}), encoding="utf-8")
    with pytest.raises(ValueError, match="modelo"):
        vp.leer_mejor_red(a)


@pytest.mark.parametrize("carpeta", ["results/data/m1/negocio", "results/data/m1/valor_pronostico/otra",
                                     "results/data/m1/negocio/valor_pronostico", "results/data/m1", "x/valor"])
def test_carpeta_de_salida_distinta_de_valor_pronostico_es_error(carpeta):
    with pytest.raises(ValueError, match="valor_pronostico"):
        vp.validar_carpeta_salida(Path(carpeta))


def test_carpeta_de_salida_valida(tmp_path):
    vp.validar_carpeta_salida(Path("results/data/m1/valor_pronostico"))
    vp.validar_carpeta_salida(tmp_path / "valor_pronostico")


def test_main_rechaza_otra_carpeta_antes_de_calcular(tmp_path):
    cfg = apply_overrides(load_config(CONFIG), [f"salida.carpeta={tmp_path / 'negocio'}"])
    with pytest.raises(ValueError, match="valor_pronostico"):
        vp.main(cfg)
    assert not (tmp_path / "negocio").exists()


def test_cli_imprime_la_config_resuelta(tmp_path, capsys):
    with pytest.raises(ValueError):
        vp._cli(["--config", str(CONFIG), "--set", f"salida.carpeta={tmp_path / 'negocio'}"])
    salida = capsys.readouterr().out
    assert salida.startswith("---") and "salida:" in salida and "negocio" in salida


def test_el_modulo_y_las_figuras_no_importan_torch():
    codigo = ("import sys; import src.m1_demanda.valor_pronostico, src.viz.figs_m1_valor; "
              "print([m for m in sys.modules if m.split('.')[0] in ('torch', 'optuna')])")
    env = {"PYTHONPATH": str(ROOT), "PATH": ""}
    out = subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]", out.stdout


# ------------------------------------------------------------------------------------------- con los datos reales

def _recortar(origen: Path, destino: Path, origenes: list) -> None:
    d = pd.read_parquet(origen)
    d = d[d["origen"].isin(origenes)].reset_index(drop=True)
    destino.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(destino, index=False)


def montar(tmp: Path, mejor_red: str = "red_gru", n_origenes: int = 3, n_semillas: int = 2) -> dict:
    """Copia pequeña de results/data/m1/ (los últimos `n_origenes` orígenes de la prueba y las semillas 0..n−1) y la config
    que apunta a ella. Los parámetros de operación y su calibración son los reales."""
    real = load_config(CONFIG)
    ref = pd.read_parquet(M1 / "pred_test_regresion_calendario.parquet")
    origenes = sorted(ref["origen"].unique())[-n_origenes:]
    modelos = ["regresion_calendario", "ingenuo_estacional", "red_mlp", "red_gru"]
    for m in modelos:
        _recortar(M1 / f"pred_test_{m}.parquet", tmp / f"pred_test_{m}.parquet", origenes)
    for m in ("red_mlp", "red_gru"):
        for k in range(n_semillas):
            _recortar(M1 / "semillas" / "pred" / f"{m}_seed{k}.parquet", tmp / "semillas" / f"{m}_seed{k}.parquet", origenes)
    ev = load_config(ROOT / "configs" / "m1" / "evaluacion.yaml")
    ev["particion"]["prueba"]["n_origenes"] = n_origenes
    ev["particion"]["prueba"]["ultimo_origen"] = str(origenes[-1])
    import yaml
    (tmp / "evaluacion.yaml").write_text(yaml.safe_dump(ev, allow_unicode=True), encoding="utf-8")
    (tmp / "mejor_red.json").write_text(json.dumps({"modelo": mejor_red}), encoding="utf-8")
    return apply_overrides(real, [
        f"datos.evaluacion={tmp / 'evaluacion.yaml'}", f"datos.mejor_red={tmp / 'mejor_red.json'}",
        f"datos.pred_test={tmp / 'pred_test_{modelo}.parquet'}",
        f"datos.pred_semilla={tmp / 'semillas' / '{modelo}_seed{run_id}.parquet'}",
        f"semillas.n={n_semillas}", f"salida.carpeta={tmp / 'salida' / 'valor_pronostico'}",
    ])


@pytest.fixture(autouse=True)
def _desde_la_raiz(monkeypatch):
    """Las rutas de las configs son relativas a la raíz del repositorio (como en run.py)."""
    monkeypatch.chdir(ROOT)


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("vp")
    cfg = montar(tmp)
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(ROOT)
        assert vp.main(cfg) == 0
    carpeta = Path(cfg["salida"]["carpeta"])
    return {"tmp": tmp, "cfg": cfg, "carpeta": carpeta, "resumen": json.loads((carpeta / "resumen.json").read_text("utf-8")),
            "tabla": pd.read_csv(carpeta / "tabla.csv"), "semillas": pd.read_csv(carpeta / "semillas.csv"),
            "origen": pd.read_csv(carpeta / "por_origen.csv"), "ruta": pd.read_csv(carpeta / "por_ruta.csv"),
            "curva": pd.read_csv(carpeta / "curva_costo.csv")}


def _params_reales(cfg: dict) -> dict:
    return vp.parametros_operacion(load_config(cfg["datos"]["operacion"]))


def test_la_y_de_los_cuatro_parquet_reales_es_la_misma():
    preds = {m: vp.normalizar_pred(pd.read_parquet(M1 / f"pred_test_{m}.parquet"), OPCIONES)
             for m in ("regresion_calendario", "ingenuo_estacional", "red_mlp", "red_gru")}
    vp.verificar_y_comun(preds)
    for m in ("red_mlp", "red_gru"):
        s0 = vp.normalizar_pred(pd.read_parquet(M1 / "semillas" / "pred" / f"{m}_seed0.parquet"), OPCIONES)
        vp.verificar_semilla(preds[m], s0, m)


def test_salidas_esperadas_y_solo_en_la_carpeta(corrida):
    esperadas = {"tabla.csv", "por_origen.csv", "por_ruta.csv", "curva_costo.csv", "semillas.csv", "resumen.json"}
    assert {p.name for p in corrida["carpeta"].iterdir()} == esperadas
    assert {p.relative_to(corrida["tmp"] / "salida").parts[0] for p in (corrida["tmp"] / "salida").rglob("*")} == {"valor_pronostico"}


def test_la_mejor_red_del_resumen_sale_de_mejor_red_json(corrida, tmp_path):
    assert corrida["resumen"]["mejor_red"] == "red_gru"
    cfg = montar(tmp_path, mejor_red="red_mlp")
    assert vp.main(cfg) == 0
    r = json.loads((Path(cfg["salida"]["carpeta"]) / "resumen.json").read_text("utf-8"))
    assert r["mejor_red"] == "red_mlp"
    assert r["roles"]["red_mlp"] == "mejor_red" and r["roles"]["red_gru"] == "otra_red"
    assert corrida["resumen"]["roles"]["red_gru"] == "mejor_red"


def test_la_mejor_red_debe_estar_en_la_lista_de_redes(tmp_path):
    cfg = montar(tmp_path)
    (tmp_path / "mejor_red.json").write_text(json.dumps({"modelo": "red_x"}), encoding="utf-8")
    with pytest.raises(ValueError, match="red_x"):
        vp.main(cfg)


def test_la_suma_de_y_de_la_tabla_coincide_con_la_de_los_parquet(corrida):
    cfg = corrida["cfg"]
    t = corrida["tabla"]
    esperada = pd.read_parquet(str(cfg["datos"]["pred_test"]).format(modelo="regresion_calendario"))["y"].sum()
    filas = t[t["ambito"] == "total"]
    assert len(filas) > 0
    assert np.allclose(filas["demanda_real"], esperada)
    assert esperada > 0


def test_la_tabla_no_pierde_modelos_ni_opciones_ni_fuentes(corrida):
    t = corrida["tabla"]
    assert set(t["opcion"]) == set(OPCIONES)
    assert set(t.loc[t["modelo"] == "red_gru", "fuente"]) == {"semilla_0", "media_2"}
    assert set(t.loc[t["modelo"] == "regresion_calendario", "fuente"]) == {"determinista"}
    assert set(t["ambito"]) == {"total", "promedio_por_plan", "tramo_1-7", "tramo_8-14", "tramo_15-30"}
    tot = t[(t["ambito"] == "total") & (t["modelo"] == "regresion_calendario") & (t["opcion"] == "punto")].iloc[0]
    por_plan = t[(t["ambito"] == "promedio_por_plan") & (t["modelo"] == "regresion_calendario") & (t["opcion"] == "punto")].iloc[0]
    assert por_plan["sin_atender_B"] == pytest.approx(tot["sin_atender_B"] / 3)
    tramos = t[(t["modelo"] == "regresion_calendario") & (t["opcion"] == "punto") & t["ambito"].str.startswith("tramo_")]
    assert tramos["sin_atender_B"].sum() == pytest.approx(tot["sin_atender_B"])
    assert tramos["sobrantes"].sum() == pytest.approx(tot["sobrantes"])


def test_la_fila_de_la_semilla_k_usa_el_archivo_de_la_semilla_k(corrida):
    # recalculo directo de (red_gru, semilla 1, q0.9) y de (red_mlp, semilla 1, punto) contra semillas.csv
    cfg = corrida["cfg"]
    params = _params_reales(cfg)
    for modelo, opcion in (("red_gru", "q0.9"), ("red_mlp", "punto"), ("red_gru", "q0.5")):
        pred = vp.normalizar_pred(pd.read_parquet(str(cfg["datos"]["pred_semilla"]).format(modelo=modelo, run_id=1)), OPCIONES)
        t = vp.resumir(vp.evaluar_opcion(pred, opcion, params, vp.calcular_necesidad(pred, params)), TRAMOS).total
        fila = corrida["semillas"].query("modelo == @modelo and run_id == 1 and opcion == @opcion")
        assert len(fila) == 1
        assert fila["sin_atender_B"].iloc[0] == pytest.approx(t["sin_atender_B"])
        assert fila["sobrantes"].iloc[0] == t["sobrantes"]
    # y la semilla 0 no es la 1
    a = corrida["semillas"].query("modelo == 'red_gru' and opcion == 'q0.9'")["sin_atender_B"]
    assert a.iloc[0] != a.iloc[1]


def test_semillas_csv_tiene_una_fila_por_modelo_semilla_y_opcion(corrida):
    s = corrida["semillas"]
    assert len(s) == 2 * 2 * 5 and set(s["modelo"]) == {"red_mlp", "red_gru"} and set(s["run_id"]) == {0, 1}
    assert not s.duplicated(["modelo", "run_id", "opcion"]).any()


def test_la_desviacion_del_resumen_es_ddof_1_de_las_semillas(corrida):
    s = corrida["semillas"].query("modelo == 'red_gru' and opcion == 'q0.9'")
    e = corrida["resumen"]["semillas"]["red_gru"]["opciones"]["q0.9"]["sin_atender_B"]
    assert e["media"] == pytest.approx(s["sin_atender_B"].mean())
    assert e["desviacion"] == pytest.approx(s["sin_atender_B"].std(ddof=1))
    assert e["mejor"] == pytest.approx(s["sin_atender_B"].min()) and e["peor"] == pytest.approx(s["sin_atender_B"].max())


def test_la_fila_media_es_el_promedio_de_las_semillas(corrida):
    t = corrida["tabla"]
    m = t[(t["modelo"] == "red_gru") & (t["fuente"] == "media_2") & (t["opcion"] == "q0.9") & (t["ambito"] == "total")].iloc[0]
    s = corrida["semillas"].query("modelo == 'red_gru' and opcion == 'q0.9'")
    assert m["sin_atender_B"] == pytest.approx(s["sin_atender_B"].mean())
    assert m["sobrantes"] == pytest.approx(s["sobrantes"].mean())


def test_conteos_de_semillas_con_menor_costo_coinciden_con_los_csv(corrida):
    res = corrida["resumen"]["comparacion_con_referencia"]["red_gru"]
    s = corrida["semillas"].query("modelo == 'red_gru'")
    t = corrida["tabla"]
    ref = t[(t["modelo"] == "regresion_calendario") & (t["ambito"] == "total")].set_index("opcion")
    bloque = res["r_0.1"]
    r = bloque["r"]
    assert r == pytest.approx(0.1)
    for opcion in OPCIONES:
        costos = r * s.query("opcion == @opcion")["sin_atender_B"] + s.query("opcion == @opcion")["sobrantes"]
        c_ref = r * ref.loc[opcion, "sin_atender_B"] + ref.loc[opcion, "sobrantes"]
        assert bloque["misma_opcion"][opcion] == int((costos < c_ref).sum())
    assert bloque["n_semillas"] == 2


def test_r_estrella_de_la_referencia_y_de_las_semillas(corrida):
    r = corrida["resumen"]
    t = corrida["tabla"]
    reg = t[(t["modelo"] == "regresion_calendario") & (t["ambito"] == "total")].set_index("opcion")
    a, b = reg.loc["punto"], reg.loc["q0.9"]
    esperado = vp.cruce((a["sobrantes"], a["sin_atender_B"]), (b["sobrantes"], b["sin_atender_B"]), "punto", "q0.9")
    got = r["cruces"]["regresion_calendario"]["determinista"]["punto_a_q0.9"]
    assert got["r_estrella"] == (pytest.approx(esperado["r_estrella"]) if esperado["r_estrella"] is not None else None)
    sem = r["semillas"]["red_gru"]["r_estrella_punto_q0.9"]
    assert sem["n_semillas"] == 2 and sem["n_sin_cruce"] + sem["n_con_cruce"] == 2
    assert len(sem["valores"]) == 2


def test_la_frontera_guarda_cinco_puntos_por_modelo_y_fuente(corrida):
    f = corrida["resumen"]["frontera"]
    assert set(f["red_gru"]) == {"semilla_0", "media_2"} and set(f["regresion_calendario"]) == {"determinista"}
    assert set(f["red_gru"]["semilla_0"]) == set(OPCIONES)
    assert set(f["red_gru"]["semilla_0"]["punto"]) == {"sobrantes", "sin_atender_B"}
    cmp_ = corrida["resumen"]["comparacion_igual_sobrantes"]["red_gru"]
    assert "interpolacion_lineal_descriptiva" in cmp_["nota"] or "interpolación lineal" in cmp_["nota"]
    assert set(cmp_["semillas"]) == set(OPCIONES)
    assert all(v["n_semillas"] == 2 for v in cmp_["semillas"].values())
    assert all(0 <= v["n_por_debajo"] <= v["n_dentro_de_rango"] <= 2 for v in cmp_["semillas"].values())


def test_cobertura_mas_cercana_se_lee_de_summary(corrida):
    c = corrida["resumen"]["comparacion_cobertura_mas_cercana"]["red_gru"]
    summary = json.loads((M1 / "summary.json").read_text("utf-8"))["modelos"]
    cob_red = summary["red_gru"]["TODAS"]["cobertura_q0.9"]["media"]
    assert c["cobertura_red_q0.9"] == pytest.approx(cob_red)
    cobs = {o: summary["regresion_calendario"]["TODAS"][f"cobertura_{o}"]["media"] for o in OPCIONES if o != "punto"}
    assert c["opcion_referencia"] == vp.opcion_cobertura_mas_cercana(cobs, cob_red)
    assert c["cobertura_referencia"] == pytest.approx(cobs[c["opcion_referencia"]])


def test_el_ultimo_origen_es_el_de_la_particion_y_va_aparte(corrida):
    r = corrida["resumen"]
    ev = load_config(corrida["cfg"]["datos"]["evaluacion"])
    assert r["ultimo_origen"] == ev["particion"]["prueba"]["ultimo_origen"] == r["origenes"][-1]
    o = r["ultimo_origen_plan"]["regresion_calendario"]["determinista"]["punto"]
    ultimo = r["ultimo_origen"]
    po = corrida["origen"].query("modelo == 'regresion_calendario' and opcion == 'punto' and origen == @ultimo")
    assert len(po) == 1 and o["sin_atender_B"] == pytest.approx(po["sin_atender_B"].iloc[0])


def test_origen_que_no_es_el_ultimo_de_la_particion_da_error(tmp_path):
    cfg = montar(tmp_path)
    ev = load_config(cfg["datos"]["evaluacion"])
    ev["particion"]["prueba"]["ultimo_origen"] = "2023-11-24"
    import yaml
    (tmp_path / "evaluacion.yaml").write_text(yaml.safe_dump(ev, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="último origen"):
        vp.main(cfg)


def test_n_origenes_distinto_del_de_la_particion_da_error(tmp_path):
    cfg = montar(tmp_path)
    ev = load_config(cfg["datos"]["evaluacion"])
    ev["particion"]["prueba"]["n_origenes"] = 40
    import yaml
    (tmp_path / "evaluacion.yaml").write_text(yaml.safe_dump(ev, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="40"):
        vp.main(cfg)


def test_las_huellas_estan_en_el_resumen(corrida):
    h = corrida["resumen"]["huellas"]
    cfg = corrida["cfg"]

    def sha(p) -> str:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()

    assert h["operacion_yaml"] == sha(cfg["datos"]["operacion"])
    assert h["mejor_red_json"] == sha(cfg["datos"]["mejor_red"])
    op_cfg = load_config(cfg["datos"]["operacion"])
    assert h["calibracion"]["detalle"] == sha(op_cfg["datos"]["detalle"])
    assert h["calibracion"]["diaria"] == sha(op_cfg["datos"]["diaria"])
    assert h["calibracion"]["rutas"] == sha(op_cfg["datos"]["rutas"])
    for m in ("regresion_calendario", "ingenuo_estacional", "red_mlp", "red_gru"):
        assert h["pred_test"][m] == sha(str(cfg["datos"]["pred_test"]).format(modelo=m))
    assert h["pred_semilla"]["red_gru"]["1"] == sha(str(cfg["datos"]["pred_semilla"]).format(modelo="red_gru", run_id=1))
    assert len(h["pred_semilla"]["red_mlp"]) == 2
    assert h["summary_json"] == sha(cfg["datos"]["summary"]) and h["presupuesto_json"] == sha(cfg["datos"]["presupuesto"])


def test_tabla_g9_se_lee_de_summary_y_presupuesto(corrida):
    g9 = corrida["resumen"]["g9"]
    s = json.loads((M1 / "summary.json").read_text("utf-8"))["modelos"]
    p = json.loads((M1 / "referencia" / "presupuesto.json").read_text("utf-8"))["modelos"]
    assert g9["red_gru"]["n_parametros"] == s["red_gru"]["n_parametros"]
    assert g9["red_gru"]["tiempo_busqueda_s"] == pytest.approx(s["red_gru"]["tiempo_busqueda_s"])
    assert g9["red_gru"]["tiempo_un_entrenamiento_s"] == pytest.approx(s["red_gru"]["tiempo_total_s"] / s["red_gru"]["n_validas"])
    assert g9["red_gru"]["tiempo_total_semillas_s"] == pytest.approx(s["red_gru"]["tiempo_total_s"])
    assert g9["red_gru"]["mase"]["media"] == pytest.approx(s["red_gru"]["TODAS"]["mase"]["media"])
    assert g9["regresion_calendario"]["n_parametros"] == p["regresion_calendario"]["n_parametros"]
    assert g9["regresion_calendario"]["tiempo_total_s"] == pytest.approx(p["regresion_calendario"]["tiempo_total_s"])


def test_recortes_y_sin_registro_estan_en_el_resumen(corrida):
    r = corrida["resumen"]
    assert set(r["recortes"]) >= {"regresion_calendario", "red_gru"}
    assert set(r["recortes"]["regresion_calendario"]) == set(OPCIONES)
    assert r["sin_registro_prueba"]["dias_ruta_sin_registro"] == 0


CLAVES_PROHIBIDAS = {"perf_counter", "generado", "timestamp", "fecha_corrida", "fecha_generacion", "tiempo_corrida",
                     "duracion_s", "segundos_corrida", "hora"}


def _claves(obj) -> set[str]:
    if isinstance(obj, dict):
        return set(obj) | {c for v in obj.values() for c in _claves(v)}
    if isinstance(obj, list):
        return {c for v in obj for c in _claves(v)}
    return set()


def test_no_se_escriben_tiempos_ni_fechas_de_corrida(corrida):
    """Ni el resumen ni las columnas de los CSV traen claves de tiempo o fecha de corrida (el tiempo solo se imprime)."""
    assert not (_claves(corrida["resumen"]) & CLAVES_PROHIBIDAS)
    for nombre in ("tabla.csv", "por_origen.csv", "por_ruta.csv", "curva_costo.csv", "semillas.csv"):
        columnas = set(pd.read_csv(corrida["carpeta"] / nombre, nrows=0).columns)
        assert not (columnas & CLAVES_PROHIBIDAS), nombre


def test_punto_y_costo_de_un_resultado():
    p = vp.Punto(sobrantes=5.0, sin_atender_B=37.6)
    assert (p.sobrantes, p.sin_atender_B) == (5.0, 37.6) and tuple(p) == (5.0, 37.6)
    assert vp.costo_de(2.0, p) == pytest.approx(2 * 37.6 + 5)
    assert vp.costo_de(2.0, (5.0, 37.6)) == pytest.approx(vp.costo_de(2.0, p))       # una tupla (sobrantes, sin atender) vale igual
    res = vp.resumir(_evaluar(_pred(), "punto"), TRAMOS)
    assert vp.punto_de(res) == vp.Punto(5.0, pytest.approx(37.6))
    assert vp.costo_resultado(0.5, res) == pytest.approx(0.5 * 37.6 + 5)


def test_dos_corridas_dan_los_mismos_bytes(corrida, tmp_path, capsys):
    cfg = montar(tmp_path)
    assert vp.main(cfg) == 0
    salida = capsys.readouterr().out
    assert "Tiempo total" in salida
    for nombre in ("tabla.csv", "por_origen.csv", "por_ruta.csv", "curva_costo.csv", "semillas.csv", "resumen.json"):
        assert (Path(cfg["salida"]["carpeta"]) / nombre).read_bytes() == (corrida["carpeta"] / nombre).read_bytes(), nombre


def test_curva_de_costo_es_monotona_y_marca_el_minimo(corrida):
    c = corrida["curva"]
    g = c.query("modelo == 'regresion_calendario' and opcion == 'punto'").sort_values("r")
    assert len(g) == 200 and (g["costo"].diff().dropna() > 0).all()
    uno = c.query("modelo == 'regresion_calendario' and fuente == 'determinista'")
    for _, gr in uno.groupby("r"):
        assert gr["es_minimo"].sum() == 1
        assert gr.loc[gr["es_minimo"], "costo"].iloc[0] == pytest.approx(gr["costo"].min())


def test_por_ruta_trae_rho_y_por_corredor_sobrantes(corrida):
    r = corrida["ruta"]
    rutas = r[r["unidad"] == "ruta"]
    corr = r[r["unidad"] == "corredor"]
    assert rutas["ruta_id"].notna().all() and corr["ruta_id"].isna().all()
    assert rutas["sobrantes"].isna().all() and corr["sin_atender_B"].isna().all()
    cfg = load_config(corrida["cfg"]["datos"]["operacion"])
    params = _params_reales(corrida["cfg"])
    for _, f in rutas.drop_duplicates("ruta_id").iterrows():
        esperado = op.ocupacion_ruta(cfg["operacion"]["ocupacion_objetivo"], params["por_ruta"][f["ruta_id"]]["multiplicador_ocupacion"])
        assert f["rho_r"] == pytest.approx(esperado)
    # el total por ruta suma al total de la tabla
    t = corrida["tabla"].query("modelo == 'regresion_calendario' and opcion == 'punto' and ambito == 'total'").iloc[0]
    una = rutas.query("modelo == 'regresion_calendario' and opcion == 'punto'")
    assert una["sin_atender_B"].sum() == pytest.approx(t["sin_atender_B"])
    assert corr.query("modelo == 'regresion_calendario' and opcion == 'punto'")["sobrantes"].sum() == pytest.approx(t["sobrantes"])


def test_el_resumen_no_trae_rutas_del_equipo_ni_la_carpeta_de_salida(corrida):
    texto = (corrida["carpeta"] / "resumen.json").read_text("utf-8")
    assert str(corrida["tmp"]) not in texto and "/home/" not in texto


def test_config_real_apunta_a_archivos_que_existen():
    cfg = load_config(CONFIG)
    for clave in ("operacion", "evaluacion", "mejor_red", "summary", "presupuesto"):
        assert (ROOT / cfg["datos"][clave]).is_file(), clave
    assert cfg["salida"]["carpeta"].endswith("valor_pronostico")
    assert cfg["costo"]["n_puntos"] == 200 and cfg["costo"]["r_min"] == pytest.approx(1e-3)
    assert math.isclose(cfg["costo"]["r_max"], 10)


# ------------------------------------------------------------------------------------------------------------ figuras

def test_figuras_sin_resultados_devuelven_lista_vacia(tmp_path):
    from src.viz import figs_m1_valor as fv

    assert fv.generar(tmp_path / "no_hay", tmp_path / "fig") == []
    assert not (tmp_path / "fig").exists()


def _textos_de_las_figuras(monkeypatch) -> dict[str, list[str]]:
    """Intercepta `guardar_figura` y devuelve, por nombre de archivo, todos los textos de la figura (títulos, ejes, leyendas,
    anotaciones)."""
    import matplotlib.text

    from src.viz import figs_m1_valor as fv

    textos: dict[str, list[str]] = {}
    original = fv.guardar_figura

    def espia(fig, ruta, *args, **kwargs):
        textos[Path(ruta).name] = [t.get_text() for t in fig.findobj(matplotlib.text.Text) if t.get_text()]
        return original(fig, ruta, *args, **kwargs)

    monkeypatch.setattr(fv, "guardar_figura", espia)
    return textos


def test_figuras_se_dibujan_desde_los_resultados(corrida, tmp_path, monkeypatch):
    from PIL import Image

    from src.viz import figs_m1_valor as fv

    textos = _textos_de_las_figuras(monkeypatch)
    rutas = fv.generar(corrida["carpeta"], tmp_path / "fig")
    assert [p.name for p in rutas] == ["m1_valor_curva_costo.png", "m1_valor_frontera.png"]
    for p in rutas:
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"                       # firma PNG
        with Image.open(p) as im:
            im.verify()                                                          # el archivo se decodifica
        with Image.open(p) as im:
            assert im.width > 400 and im.height > 300
    resumen = corrida["resumen"]
    curva = textos["m1_valor_curva_costo.png"]
    todo = "\n".join(curva)
    assert "Costo de planear con el pronóstico puntual o con el P90 según el valor de r" in curva
    assert "supuesto, sin cifra oficial" in todo                                  # r por defecto marcado
    for modelo in (resumen["referencia_principal"], resumen["mejor_red"]):
        fuente = fv._fuente_de(modelo, resumen["roles"], resumen)
        r = resumen["cruces"][modelo][fuente]["punto_a_q0.9"]["r_estrella"]
        assert f"r* {f'{r:.3f}'.replace('.', ',')}" in todo                     # cada r* con coma decimal, leído de resumen.json
    assert any("r = costo de un pasajero sin atender" in t for t in curva)
    frontera = textos["m1_valor_frontera.png"]
    assert "Frontera entre vehículos-día sobrantes y pasajeros sin atender" in frontera
    assert {"puntual", "P50", "P75", "P90", "P95"} <= set(frontera)               # leyenda de opciones
    assert any("pasajeros sin atender en los 40 planes" in t or "pasajeros sin atender en los" in t for t in frontera)


def test_la_curva_deja_margen_arriba_para_los_rotulos_de_r_estrella(corrida, tmp_path, monkeypatch):
    """El techo del eje y queda por encima de la curva más alta (FACTOR_MARGEN_SUPERIOR) para que «r* …» no toque el borde."""
    from src.viz import figs_m1_valor as fv

    limites = {}
    original = fv.guardar_figura

    def espia(fig, ruta, *args, **kwargs):
        limites[Path(ruta).name] = fig.axes[0].get_ylim()
        return original(fig, ruta, *args, **kwargs)

    monkeypatch.setattr(fv, "guardar_figura", espia)
    fv.generar(corrida["carpeta"], tmp_path / "fig")
    curva = pd.read_csv(corrida["carpeta"] / "curva_costo.csv")
    maximo = curva.loc[curva["modelo"].isin([corrida["resumen"]["referencia_principal"], corrida["resumen"]["mejor_red"]]), "costo"].max()
    techo = limites["m1_valor_curva_costo.png"][1]
    assert techo >= maximo * fv.FACTOR_MARGEN_SUPERIOR / 2


def test_main_rechaza_modelos_con_distinta_y(tmp_path):
    cfg = montar(tmp_path)
    ruta = tmp_path / "pred_test_ingenuo_estacional.parquet"
    d = pd.read_parquet(ruta)
    d.loc[d.index[0], "y"] += 1
    d.to_parquet(ruta, index=False)
    with pytest.raises(ValueError, match="ingenuo_estacional"):
        vp.main(cfg)
