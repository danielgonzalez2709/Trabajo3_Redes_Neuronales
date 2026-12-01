"""CA-6 (prompt CA-6b): negocio 1, 2 y 4 de M1 (`src/m1_demanda/negocio.py`; spec de Camila §3.6).

Las pruebas con datos reales corren `main` UNA vez en una carpeta temporal (no tocan `results/`). Las de «adicionales» usan
tablas sintéticas pequeñas con la cuenta a mano en el comentario.
"""

from __future__ import annotations

import json
import socket
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import negocio as ng
from src.m1_demanda import operacion as op

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "m1" / "negocio.yaml"
COR_CALI = "11001-76001 | 76001-11001"
COR_SOG = "11001-15759 | 15759-11001"
COR_PASTO = "52001-52356 | 52356-52001"
ORIGEN = pd.Timestamp("2023-12-01")


@pytest.fixture(scope="module")
def corrida(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("negocio_m1")
    assert ng.main(["--config", str(CONFIG), "--set", f"salida.carpeta={carpeta.as_posix()}"]) == 0
    return carpeta


@pytest.fixture(scope="module")
def cfg():
    return load_config(CONFIG)


# ------------------------------------------------------------------------------------------------ esquema

def test_esquema_de_las_salidas(corrida):
    flota = pd.read_csv(corrida / "flota_30d.csv")
    assert list(flota.columns) == ["corredor", "ruta_id", "fecha", "h", "demanda", "despachos", "vehiculos",
                                   "conductores_servicio", "conductores", "variante"]
    assert set(flota["variante"]) == {"punto", "q0.9"}
    nomina = pd.read_csv(corrida / "nomina_semanal.csv")
    base = pd.read_csv(ROOT / "results" / "data" / "m1" / "operacion" / "nomina_semanal.csv")
    assert list(nomina.columns) == list(base.columns) + ["variante"]
    sens = pd.read_csv(corrida / "sensibilidad.csv")
    assert list(sens.columns[:4]) == ["parametro", "variacion", "vehiculos_total", "conductores_total"]
    alta = pd.read_csv(corrida / "temporada_alta.csv")
    assert {"corredor", "variante", "vehiculos_adicionales", "conductores_adicionales",
            "nomina_semanal_adicional"} <= set(alta.columns)
    resumen = json.loads((corrida / "resumen.json").read_text(encoding="utf-8"))
    assert {"modelo", "origen", "variantes", "totales", "adicionales", "parametro_mas_influyente", "omitidos",
            "contraste_observado", "sha256"} <= set(resumen)
    assert set(resumen["sha256"]) == {"pronosticos", "calendario"}
    assert resumen["modelo"] == json.loads((ROOT / "results/data/m1/mejor_red.json").read_text())["modelo"]


def test_horizonte_de_30_dias_por_ruta_y_origen_unico(corrida):
    flota = pd.read_csv(corrida / "flota_30d.csv", parse_dates=["fecha"])
    for variante, g in flota.groupby("variante"):
        assert g["ruta_id"].nunique() == 6, variante  # los dos sentidos de los tres corredores
        for ruta, r in g.groupby("ruta_id"):
            assert list(r["h"]) == list(range(1, 31)), (variante, ruta)
            assert r["fecha"].min() == pd.Timestamp("2023-12-02") and r["fecha"].max() == pd.Timestamp("2023-12-31")
    # ninguna fila de otro origen: fecha = origen + h días
    assert ((flota["fecha"] - ORIGEN).dt.days == flota["h"]).all()


def test_pronosticos_leidos_son_solo_del_origen(cfg):
    pred = ng.leer_pronostico(ROOT / "results/data/m1/pred_test_red_gru.parquet", date(2023, 12, 1), "q0.9")
    assert len(pred) == 6 * 30 and pred["h"].between(1, 30).all()
    assert list(pred.columns) == ["ruta_id", "fecha", "h", "demanda"]
    assert pred["fecha"].min() == pd.Timestamp("2023-12-02")


def test_columna_inexistente_es_error():
    with pytest.raises(ValueError, match="q0.7"):
        ng.leer_pronostico(ROOT / "results/data/m1/pred_test_red_gru.parquet", date(2023, 12, 1), "q0.7")


def test_origen_inexistente_es_error():
    with pytest.raises(ValueError, match="origen"):
        ng.leer_pronostico(ROOT / "results/data/m1/pred_test_red_gru.parquet", date(2023, 12, 2), "punto")


def test_variante_cuantil_sale_de_la_config(cfg):
    assert ng.columna_variante("cuantil", cfg["operacion"]["cuantil"]) == "q0.9"
    assert ng.columna_variante("punto", 0.9) == "punto"
    assert ng.columna_variante("cuantil", 0.75) == "q0.75"
    with pytest.raises(ValueError, match="variante"):
        ng.columna_variante("otra", 0.9)


def test_modelo_se_lee_de_mejor_red(cfg):
    assert ng.leer_modelo(ROOT / cfg["negocio"]["mejor_red"]) == "red_gru"


# --------------------------------------------------------------------------------------------- calendario

def test_semana_normal_limpia_y_alta_es_fin_de_anio(cfg):
    cal = pd.read_parquet(ROOT / cfg["datos"]["calendario"])
    n, a = cfg["negocio"]["normal"], cfg["negocio"]["alta"]
    ng.validar_periodos(cal, cfg["negocio"])  # no lanza
    c = cal.assign(fecha=pd.to_datetime(cal["fecha"])).set_index("fecha")
    semana = c.loc[n["inicio"]:n["fin"]]
    assert len(semana) == 7 and semana.index[0].day_of_week == 0 and semana.index[-1].day_of_week == 6
    columnas = [x for x in c.columns if x.startswith("vacaciones_escolares_") and "conocible" not in x]
    assert not semana[["festivo", "puente", "semana_santa", "vacaciones_escolares", "fin_de_anio"] + columnas]\
        .fillna(False).astype(bool).any().any()
    # la alta = exactamente los días fin_de_anio del horizonte
    horizonte = c.loc["2023-12-02":"2023-12-31"]
    assert list(horizonte.index[horizonte["fin_de_anio"]]) == list(pd.date_range(a["inicio"], a["fin"]))


def test_validar_periodos_rechaza_semana_con_festivo(cfg):
    cal = pd.read_parquet(ROOT / cfg["datos"]["calendario"])
    malo = {**cfg["negocio"], "normal": {"origen": "2023-11-03", "inicio": "2023-11-06", "fin": "2023-11-12"}}
    with pytest.raises(ValueError, match="semana normal"):
        ng.validar_periodos(cal, malo)  # 2023-11-06 es festivo (Todos los Santos trasladado)


def test_validar_periodos_rechaza_alta_fuera_de_fin_de_anio(cfg):
    cal = pd.read_parquet(ROOT / cfg["datos"]["calendario"])
    malo = {**cfg["negocio"], "alta": {"inicio": "2023-12-05", "fin": "2023-12-31"}}
    with pytest.raises(ValueError, match="alta"):
        ng.validar_periodos(cal, malo)


# --------------------------------------------------------------------------- sensibilidad (datos reales)

def _maximos_q09(corrida) -> tuple[int, int]:
    f = pd.read_csv(corrida / "flota_30d.csv")
    f = f[f["variante"] == "q0.9"].drop_duplicates(["corredor", "fecha"])
    g = f.groupby("corredor")
    return int(g["vehiculos"].max().sum()), int(g["conductores"].max().sum())


def test_base_de_sensibilidad_es_el_maximo_de_flota_30d(corrida):
    sens = pd.read_csv(corrida / "sensibilidad.csv")
    base = sens[sens["parametro"] == "base"]
    assert len(base) == 1 and base["variacion"].iloc[0] == 0
    veh, cond = _maximos_q09(corrida)
    assert int(base["vehiculos_total"].iloc[0]) == veh and int(base["conductores_total"].iloc[0]) == cond


def test_demanda_mas_10_no_reduce_vehiculos(corrida):
    sens = pd.read_csv(corrida / "sensibilidad.csv").set_index(["parametro", "variacion"])
    base = sens.loc[("base", 0.0)]
    alto, bajo = sens.loc[("demanda", 0.1)], sens.loc[("demanda", -0.1)]
    assert alto["vehiculos_total"] >= base["vehiculos_total"] >= bajo["vehiculos_total"]
    assert alto["conductores_total"] >= base["conductores_total"] >= bajo["conductores_total"]
    assert alto["vehiculos_total"] > bajo["vehiculos_total"]


def test_cada_parametro_tiene_ambas_variaciones(corrida):
    sens = pd.read_csv(corrida / "sensibilidad.csv")
    for p, g in sens[sens["parametro"] != "base"].groupby("parametro"):
        assert sorted(g["variacion"].round(6)) == [-0.1, 0.1], p
    resumen = json.loads((corrida / "resumen.json").read_text(encoding="utf-8"))
    omitidos = set(resumen["omitidos"])
    assert {"cuantil", "dias_descanso_semana", "costo_pasajero_sin_atender", "costo_vehiculo_dia_sobrante"} <= omitidos
    assert omitidos.isdisjoint(set(sens["parametro"]))


def test_ocupacion_objetivo_mayor_no_aumenta_vehiculos(corrida):
    s = pd.read_csv(corrida / "sensibilidad.csv").set_index(["parametro", "variacion"])
    assert s.loc[("ocupacion_objetivo", 0.1), "vehiculos_total"] <= s.loc[("ocupacion_objetivo", -0.1), "vehiculos_total"]
    assert s.loc[("ausentismo", 0.1), "conductores_total"] >= s.loc[("ausentismo", -0.1), "conductores_total"]


# -------------------------------------------------------------------- adicionales (cuenta a mano, sintético)

def _tabla(corredor, inicio, veh, serv, nom) -> pd.DataFrame:
    n = len(veh)
    return pd.DataFrame({"corredor": corredor, "fecha": pd.date_range(inicio, periods=n), "vehiculos": veh,
                         "conductores_servicio": serv, "conductores": nom})


def test_adicionales_son_diferencia_de_maximos_con_semanas_completas():
    # a = 0, s = 1 → N* = ⌈ max(max_d C, Σ C / 6) ⌉.
    # Corredor A. Normal (lun 2023-11-20, 7 días): veh máx 5; serv [10,12,8,6,6,4,2] → N* = max(12, 48/6 = 8) = 12;
    #   nómina diaria máx 15.
    normal = _tabla("A", "2023-11-20", [3, 4, 5, 4, 3, 2, 1], [10, 12, 8, 6, 6, 4, 2], [12, 15, 9, 7, 7, 5, 3])
    # Alta: domingo 2023-12-10 (semana INCOMPLETA: solo 1 día, serv 50) + lun 12-11..dom 12-24 (2 semanas completas).
    #   Semana 12-11..17: serv [10,20,30,10,10,10,10] → max 30, Σ 100 / 6 = 16,67 → N* = 30.
    #   Semana 12-18..24: serv [20]*7 → max 20, Σ 140 / 6 = 23,33 → N* = 24.
    #   N* alta = máx(30, 24) = 30 (la semana incompleta NO cuenta aunque tenga serv 50).
    veh = [9] + [4, 6, 5, 4, 4, 4, 4] + [7, 7, 7, 7, 7, 7, 7]
    serv = [50] + [10, 20, 30, 10, 10, 10, 10] + [20] * 7
    nom = [60] + [12, 24, 36, 12, 12, 12, 12] + [24] * 7
    alta = _tabla("A", "2023-12-10", veh, serv, nom)
    t = ng.temporada_alta(alta, normal, ausentismo=0.0, dias_descanso_semana=1, variante="q0.9")
    a = t[t["corredor"] == "A"].iloc[0]
    assert (a["vehiculos_max_alta"], a["vehiculos_max_normal"], a["vehiculos_adicionales"]) == (9, 5, 4)
    assert (a["conductores_max_alta"], a["conductores_max_normal"], a["conductores_adicionales"]) == (60, 15, 45)
    assert (a["servicio_max_alta"], a["servicio_max_normal"], a["servicio_adicionales"]) == (50, 12, 38)
    assert (a["nomina_semanal_alta"], a["nomina_semanal_normal"], a["nomina_semanal_adicional"]) == (30, 12, 18)
    assert a["semanas_completas_alta"] == "2023-12-11;2023-12-18"


def test_total_es_la_suma_de_los_corredores_y_puede_ser_negativo():
    # Cuentas con a = 0, s = 1, N* = max(max_d C, Σ C / 6) por semana completa.
    # A normal: serv [10]*7 → max 10, 70 / 6 = 11,67 → N* = 12; veh 5.  A alta (2 semanas): serv [20]*14 → cada semana
    #   max 20, 140 / 6 = 23,33 → 24; veh 8. Adicionales A: veh 8 − 5 = 3; N* 24 − 12 = 12.
    # B normal: serv [6]*7 → max 6, 42 / 6 = 7 → 7; veh 2. B alta: serv [5]*14 → max 5, 35 / 6 = 5,83 → 6; veh 1.
    #   Adicionales B: veh 1 − 2 = −1 (el máximo frente a máximo no se recorta a 0); N* 6 − 7 = −1.
    normal = pd.concat([_tabla("A", "2023-11-20", [5] * 7, [10] * 7, [12] * 7),
                        _tabla("B", "2023-11-20", [2] * 7, [6] * 7, [7] * 7)])
    alta = pd.concat([_tabla("A", "2023-12-11", [8] * 14, [20] * 14, [24] * 14),
                      _tabla("B", "2023-12-11", [1] * 14, [5] * 14, [6] * 14)])
    t = ng.temporada_alta(alta, normal, 0.0, 1, "punto").set_index("corredor")
    assert t.loc["A", "vehiculos_adicionales"] == 3 and t.loc["A", "nomina_semanal_adicional"] == 12
    assert t.loc["B", "vehiculos_adicionales"] == -1 and t.loc["B", "nomina_semanal_adicional"] == -1
    # TOTAL = suma por corredor: veh alta 8 + 1 = 9, normal 5 + 2 = 7; N* alta 24 + 6 = 30, normal 12 + 7 = 19.
    tot = t.loc["TOTAL"]
    assert tot["vehiculos_max_alta"] == 9 and tot["vehiculos_max_normal"] == 7 and tot["vehiculos_adicionales"] == 2
    assert tot["nomina_semanal_alta"] == 30 and tot["nomina_semanal_normal"] == 19 and tot["nomina_semanal_adicional"] == 11


def test_semana_normal_incompleta_es_error():
    normal = _tabla("A", "2023-11-20", [1] * 6, [1] * 6, [1] * 6)
    alta = _tabla("A", "2023-12-11", [1] * 7, [1] * 7, [1] * 7)
    with pytest.raises(ValueError, match="normal"):
        ng.temporada_alta(alta, normal, 0.0, 1, "punto")


def test_alta_sin_semana_completa_es_error():
    normal = _tabla("A", "2023-11-20", [1] * 7, [1] * 7, [1] * 7)
    alta = _tabla("A", "2023-12-10", [1] * 5, [1] * 5, [1] * 5)  # dom, lun..jue de dos semanas distintas
    with pytest.raises(ValueError, match="alta"):
        ng.temporada_alta(alta, normal, 0.0, 1, "punto")


def test_temporada_alta_real_coincide_con_flota_30d(corrida):
    alta = pd.read_csv(corrida / "temporada_alta.csv").set_index(["corredor", "variante"])
    f = pd.read_csv(corrida / "flota_30d.csv")
    f = f[(f["variante"] == "q0.9") & (f["fecha"] >= "2023-12-10")].drop_duplicates(["corredor", "fecha"])
    for cor, g in f.groupby("corredor"):
        assert alta.loc[(cor, "q0.9"), "vehiculos_max_alta"] == g["vehiculos"].max()
        assert alta.loc[(cor, "q0.9"), "conductores_max_alta"] == g["conductores"].max()
        assert (alta.loc[(cor, "q0.9"), "vehiculos_adicionales"]
                == alta.loc[(cor, "q0.9"), "vehiculos_max_alta"] - alta.loc[(cor, "q0.9"), "vehiculos_max_normal"])


# ------------------------------------------------------------------------------------------- sin fuga

def test_calibracion_no_lee_fechas_posteriores_al_fin_de_train(cfg):
    detalle = pd.read_parquet(ROOT / cfg["datos"]["detalle"])
    diaria = pd.read_parquet(ROOT / cfg["datos"]["diaria"])
    regresos = op.leer_regresos(ROOT / cfg["datos"]["rutas"])
    fin = pd.Timestamp(cfg["datos"]["fin_entrenamiento"])
    limpio, _ = ng.calibrar_parametros(cfg, detalle, diaria, regresos)

    def envenenar(t):
        t = t.copy()
        posterior = pd.to_datetime(t["fecha"]) > fin
        assert posterior.any()  # los datos reales sí llegan a 2023
        for c in t.select_dtypes("number").columns:
            if c not in ("anio", "mes"):
                t.loc[posterior, c] = t.loc[posterior, c] * 1000 + 7
        return t

    sucio, _ = ng.calibrar_parametros(cfg, envenenar(detalle), envenenar(diaria), regresos)
    assert sucio == limpio


# --------------------------------------------------------------------------------------------- contraste

def test_contraste_observado_rotulado_ex_post(corrida):
    r = json.loads((corrida / "resumen.json").read_text(encoding="utf-8"))
    c = r["contraste_observado"]
    assert "ex post" in c["nota"].lower()
    assert set(c["corredores"]) >= {COR_CALI, COR_SOG, COR_PASTO}
    for cor in (COR_CALI, COR_SOG, COR_PASTO):
        assert set(c["corredores"][cor]) == {"observado", "punto", "q0.9"}
        for v in c["corredores"][cor].values():
            assert set(v) == {"vehiculos_max", "conductores_max"}


def test_main_sin_red(monkeypatch, tmp_path):
    def sin_red(*a, **k):
        raise AssertionError("negocio no debe abrir sockets")

    monkeypatch.setattr(socket.socket, "connect", sin_red)
    assert ng.main(["--config", str(CONFIG), "--set", f"salida.carpeta={tmp_path.as_posix()}",
                    "--set", "negocio.variantes=[punto]"]) == 0
    assert set(pd.read_csv(tmp_path / "flota_30d.csv")["variante"]) == {"punto"}


def test_override_de_origen_invalido_falla(tmp_path):
    with pytest.raises(ValueError):
        ng.main(["--config", str(CONFIG), "--set", f"salida.carpeta={tmp_path.as_posix()}",
                 "--set", "negocio.origen=2023-12-02"])


def test_apply_overrides_funciona_con_la_config():
    c = apply_overrides(load_config(CONFIG), ["negocio.horizonte_dias=30"])
    assert c["negocio"]["horizonte_dias"] == 30


def test_resumen_dice_que_semanas_son_completas(corrida):
    import json
    r = json.loads((corrida / "resumen.json").read_text(encoding="utf-8"))
    sem = r["temporada"]["semanas_completas"]
    assert sem["alta"] == ["2023-12-11", "2023-12-18", "2023-12-25"]
    assert sem["normal"] == ["2023-11-20"]


def test_main_sin_argumentos_lee_sys_argv(monkeypatch, tmp_path):
    monkeypatch.setattr("sys.argv", ["negocio", "--config", str(CONFIG), "--set",
                                     f"salida.carpeta={tmp_path.as_posix()}"])
    assert ng.main() == 0
    assert (tmp_path / "resumen.json").exists()
