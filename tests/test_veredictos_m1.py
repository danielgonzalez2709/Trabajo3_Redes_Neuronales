"""Pruebas de `src/m1_demanda/veredictos.py` (CA-10e): regla de veredicto, (a) por hipótesis con datos sintéticos y el cierre
de `hipotesis.json` (solo cambian `veredicto` y `evidencia`)."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pandas as pd
import pytest

from src.comun.eda import VEREDICTOS, validar_hipotesis
from src.m1_demanda import veredictos as v

RAIZ = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------------------------- regla
@pytest.mark.parametrize("a,b,esperado", [
    ("cumple", "apoya", "confirmada"),
    ("cumple", "no_aplica", "confirmada"),
    ("cumple", "mixta", "no concluyente"),
    ("cumple", "contradice", "no concluyente"),
    ("mixta", "apoya", "no concluyente"),
    ("mixta", "no_aplica", "no concluyente"),
    ("no_cumple", "apoya", "no concluyente"),
    ("no_cumple", "mixta", "refutada"),
    ("no_cumple", "contradice", "refutada"),
    ("no_cumple", "no_aplica", "refutada"),
])
def test_combinar_tabla_completa(a, b, esperado):
    assert v.combinar(a, b) == esperado
    assert esperado in VEREDICTOS


def test_combinar_rechaza_estados_desconocidos():
    with pytest.raises(ValueError):
        v.combinar("quizá", "apoya")


def test_estado_celdas_y_cuantificador_universal():
    assert v.estado_celdas([True, True]) == "cumple"
    assert v.estado_celdas([False, False]) == "no_cumple"
    assert v.estado_celdas([True, False]) == "mixta"
    assert v.estado_celdas([True, False], universal=True) == "no_cumple"  # «en las seis rutas»: basta una que falle
    with pytest.raises(ValueError):
        v.estado_celdas([])


def test_estado_signos():
    assert v.estado_signos({"a": 0.1, "b": 2.0}) == "apoya"
    assert v.estado_signos({"a": -0.1, "b": -2.0}) == "contradice"
    assert v.estado_signos({"a": -0.1, "b": 2.0}) == "mixta"
    assert v.estado_signos({"a": -0.1, "b": -2.0}, esperado=-1) == "apoya"
    assert v.estado_signos({"a": 0.0, "b": 1.0}) == "mixta"  # coeficiente nulo no apoya


# ---------------------------------------------------------------------------------------------- (a) sintéticos
def test_a_semana_mixta_si_todas_superan_1_pero_alguna_no_llega_al_umbral():
    perfil = pd.DataFrame({
        "ruta_id": ["r1"] * 2 + ["r2"] * 2,
        "razon_vs_media_semanal": [1.5, 0.9, 1.2, 1.0],  # r1: 1,667; r2: 1,2 (> 1 pero no > 1,2)
    })
    desc = pd.DataFrame({"ruta_id": ["r1", "r2"], "fuerza_semanal": [0.5, 0.1]})
    a = v.a_semana(perfil, desc, 1.2, 1.0)
    assert a["por_ruta"]["r1"]["cumple"] is True
    assert a["por_ruta"]["r2"]["cumple"] is False
    assert a["estado"] == "mixta"


def test_a_semana_no_cumple_solo_con_perfil_plano_y_cumple_si_todas_superan():
    desc = pd.DataFrame({"ruta_id": ["r1", "r2"], "fuerza_semanal": [0.5, 0.1]})
    plano = pd.DataFrame({"ruta_id": ["r1"] * 2 + ["r2"] * 2, "razon_vs_media_semanal": [1.5, 0.9, 1.0, 1.0]})
    assert v.a_semana(plano, desc, 1.2, 1.0)["estado"] == "no_cumple"  # r2 plana (razón = 1)
    bien = pd.DataFrame({"ruta_id": ["r1"] * 2 + ["r2"] * 2, "razon_vs_media_semanal": [1.5, 0.9, 1.4, 1.0]})
    assert v.a_semana(bien, desc, 1.2, 1.0)["estado"] == "cumple"


def test_a_calendario_mixta_y_cumple():
    ef = pd.DataFrame({"ruta_id": ["r1", "r2", "r1", "r2"],
                       "columna": ["festivo", "festivo", "puente", "puente"],
                       "razon_mediana": [0.8, 1.2, 1.1, 1.3]})
    assert v.a_calendario(ef, {"festivo": "festivo", "puente": "puente"})["estado"] == "mixta"
    assert v.a_calendario(ef, {"puente": "puente"})["estado"] == "cumple"


def test_a_fin_de_anio_mayoria_y_solo_anios_completos():
    filas = []
    for r, dic, ene in [("r1", 1.3, 0.9), ("r2", 1.2, 0.8), ("r3", 0.9, 0.9)]:
        filas += [{"ruta_id": r, "anio": 2022, "mes": 12, "anio_completo": True, "razon_vs_media_anual": dic},
                  {"ruta_id": r, "anio": 2022, "mes": 1, "anio_completo": True, "razon_vs_media_anual": ene},
                  {"ruta_id": r, "anio": 2021, "mes": 12, "anio_completo": False, "razon_vs_media_anual": 9.0}]
    a = v.a_fin_de_anio(pd.DataFrame(filas))
    assert a["estado"] == "cumple"  # 2 de 3 rutas
    assert a["por_ruta"]["r3"]["cumple"] is False


def test_a_crecimiento_universal():
    t = pd.DataFrame({"ruta_id": ["r1"] * 3 + ["r2"] * 3, "anio": [2021, 2022, 2023] * 2,
                      "variacion_pct_jun_dic": [None, 10.0, 5.0, None, 10.0, -1.0]})
    a = v.a_crecimiento(t)
    assert a["por_ruta"]["r1"]["cumple"] and not a["por_ruta"]["r2"]["cumple"]
    assert a["estado"] == "no_cumple"


def test_a_transito_aplica_el_tope_pero_rebasarlo_no_cuenta_en_contra():
    t = pd.DataFrame({"ruta_id": ["11001-15759", "11001-76001", "52001-52356"], "anio": [2023, 2023, 2023],
                      "pct_transito": [72.7, 60.0, 0.0]})
    a = v.a_transito(t, 40.0, 6.0, 70.0)
    assert a["estado"] == "cumple"
    assert a["celdas"]["11001-15759 2023"]["rebasa_tope"] is True
    assert a["celdas"]["11001-76001 2023"]["rebasa_tope"] is False
    assert a["celdas_dentro_del_rango"] == 2 and a["celdas_total"] == 3
    assert "72.7" in a["nota"]
    # por debajo del mínimo sí cuenta en contra
    t.loc[1, "pct_transito"] = 30.0
    assert v.a_transito(t, 40.0, 6.0, 70.0)["estado"] == "mixta"


def test_a_regimen_ventanas_sin_el_mes_del_cambio():
    meses = [f"2022-{m:02d}" for m in range(1, 13)]
    df = pd.DataFrame({"ruta_id": "r", "mes": meses,
                       "pasajeros_dia_transito": [100.0] * 6 + [100.0] + [300.0] * 5,
                       "pasajeros_dia_origen": [50.0] * 12})
    a = v.a_regimen(df, "r", "2022-07", 3, 1.2, 0.1)
    assert a["razon_transito"] == 3.0 and a["razon_origen"] == 1.0
    assert a["meses_antes"] == ["2022-04", "2022-06"] and a["meses_despues"] == ["2022-08", "2022-10"]
    assert a["estado"] == "cumple"


def test_a_clases_tolerancia_y_secundaria():
    filas = [("11001-76001", 2023, "MICROBUS", 0.0158),
             ("52001-52356", 2023, "MICROBUS", 64.0), ("52001-52356", 2023, "CAMPERO", 30.0),
             ("52356-52001", 2023, "MICROBUS", 60.0), ("52356-52001", 2023, "CAMIONETA", 31.0)]
    df = pd.DataFrame(filas, columns=["ruta_id", "anio", "clase_vehiculo", "pct"])
    a = v.a_clases(df, "11001-76001", "MICROBUS", 2023, ["52001-52356", "52356-52001"], 0.05)
    assert a["estado"] == "cumple"
    assert v.a_clases(df, "11001-76001", "MICROBUS", 2023, ["52001-52356", "52356-52001"], 0.01)["estado"] == "mixta"


def test_a_escala_razon_y_sentidos():
    t = pd.DataFrame({"ruta_id": ["a-b", "b-a"], "anio": [2023, 2023], "media_jun_dic": [3000.0, 1000.0]})
    a = v.a_escala(pd.DataFrame(), t, 1.2)
    assert a["razon_max_min"] == 3.0 and a["estado"] == "cumple"
    assert a["razon_entre_sentidos"] == {"a-b / b-a": 3.0}


def test_b_semana_estados():
    c = {"r": {"dia_1": 0.0, "dia_2": 0.0, "dia_3": 0.0, "dia_4": 0.0, "dia_5": 0.3, "dia_6": 0.0, "m_dia": 0.1}}
    assert v._b_semana(c, 1.2)["estado"] == "apoya"
    c["r"]["dia_5"] = 0.1
    assert v._b_semana(c, 1.2)["estado"] == "mixta"


# ---------------------------------------------------------------------------------------------- cierre de hipotesis.json
def _hip() -> list[dict]:
    return json.loads((RAIZ / "results/data/m1/eda/hipotesis.json").read_text(encoding="utf-8"))


def _vered(veredicto="confirmada") -> list[dict]:
    return [{"id": f"H-M1-{i}", "veredicto": veredicto, "a_descriptivo": {"estado": "cumple"},
             "b_modelado": {"estado": "apoya"}} for i in range(1, 11)]


def test_actualizar_solo_cambia_veredicto_y_evidencia():
    h = _hip()
    antes = copy.deepcopy(h)
    nuevo = v.actualizar_hipotesis(h, _vered(), "results/data/m1/eda/veredictos.json")
    assert h == antes  # no muta la entrada
    for x, y in zip(antes, nuevo):
        assert {k: w for k, w in x.items() if k not in ("veredicto", "evidencia")} == \
               {k: w for k, w in y.items() if k not in ("veredicto", "evidencia")}
        assert y["veredicto"] == "confirmada"
        assert y["evidencia"].startswith(x["evidencia"].split(v.MARCA_CIERRE)[0])
        assert "veredictos.json" in y["evidencia"]
    validar_hipotesis(nuevo)


def test_actualizar_es_idempotente():
    una = v.actualizar_hipotesis(_hip(), _vered(), "r.json")
    dos = v.actualizar_hipotesis(una, _vered("refutada"), "r.json")
    assert all(y["evidencia"].count(v.MARCA_CIERRE) == 1 for y in dos)
    assert [y["veredicto"] for y in dos] == ["refutada"] * 10


def test_actualizar_exige_los_mismos_ids():
    with pytest.raises(ValueError):
        v.actualizar_hipotesis(_hip(), _vered()[:-1], "r.json")


# ---------------------------------------------------------------------------------------------- integración con lo versionado
@pytest.fixture(scope="module")
def cierre(tmp_path_factory):
    """Corre `main` sobre una copia de hipotesis.json y escribe el detalle en una carpeta temporal."""
    from src.comun.config import apply_overrides, load_config
    tmp = tmp_path_factory.mktemp("veredictos")
    copia = tmp / "hipotesis.json"
    copia.write_text((RAIZ / "results/data/m1/eda/hipotesis.json").read_text(encoding="utf-8"), encoding="utf-8")
    cfg = apply_overrides(load_config(RAIZ / "configs/m1/veredictos.yaml"),
                          [f"salida.veredictos={tmp / 'veredictos.json'}", f"salida.hipotesis={copia}"])
    assert v.main(cfg) == 0
    return json.loads((tmp / "veredictos.json").read_text(encoding="utf-8")), json.loads(copia.read_text(encoding="utf-8"))


def test_integracion_diez_veredictos_validos_y_coherentes(cierre):
    detalle, hip = cierre
    assert [x["id"] for x in detalle["veredictos"]] == [f"H-M1-{i}" for i in range(1, 11)]
    for x in detalle["veredictos"]:
        assert x["veredicto"] in VEREDICTOS and x["veredicto"] != "pendiente"
        assert x["veredicto"] == v.combinar(x["a_descriptivo"]["estado"], x["b_modelado"]["estado"])
    assert [h["veredicto"] for h in hip] == [x["veredicto"] for x in detalle["veredictos"]]
    validar_hipotesis(hip)


def test_integracion_regresion_solo_con_train(cierre):
    # Los coeficientes salen de un ajuste con fecha <= fin_entrenamiento: la config de la referencia lo fija.
    from src.comun.config import load_config
    assert load_config(RAIZ / "configs/m1/referencia.yaml")["datos"]["fin_entrenamiento"] == "2022-12-31"
    detalle, _ = cierre
    h3 = next(x for x in detalle["veredictos"] if x["id"] == "H-M1-3")
    assert set(h3["b_modelado"]["coeficientes"]) == set(h3["a_descriptivo"]["celdas"]["vacaciones_escolares"])


def test_integracion_prueba_solo_como_contexto_rotulado(cierre):
    detalle, _ = cierre
    for x in detalle["veredictos"]:
        ctx = x["b_modelado"].get("contexto_prueba")
        if ctx is not None:
            assert "prueba" in ctx["rotulo"]
    h8 = next(x for x in detalle["veredictos"] if x["id"] == "H-M1-8")
    assert "prueba" in h8["b_modelado"]["contexto_prueba"]["rotulo"]


def test_integracion_cifras_clave_del_descriptivo(cierre):
    detalle, _ = cierre
    por_id = {x["id"]: x for x in detalle["veredictos"]}
    assert por_id["H-M1-8"]["a_descriptivo"]["razon_transito"] == pytest.approx(2.02, abs=0.01)
    assert por_id["H-M1-10"]["a_descriptivo"]["razon_max_min"] == pytest.approx(2.52, abs=0.01)
    assert por_id["H-M1-6"]["a_descriptivo"]["estado"] == "no_cumple"
    assert por_id["H-M1-1"]["a_descriptivo"]["estado"] == "mixta"
    assert por_id["H-M1-1"]["veredicto"] == "no concluyente"
    assert por_id["H-M1-5"]["veredicto"] == "confirmada" and por_id["H-M1-5"]["b_modelado"]["estado"] == "apoya"
    assert por_id["H-M1-4"]["b_modelado"]["estado"] == "mixta"
    assert por_id["H-M1-7"]["a_descriptivo"]["celdas_dentro_del_rango"] == 17
    assert por_id["H-M1-8"]["b_modelado"]["estado"] == "no_aplica"


def test_versionado_coincide_con_una_corrida_nueva(cierre):
    """`veredictos.json` y `hipotesis.json` versionados son los de correr el módulo (salvo reescritura por m1-eda)."""
    detalle, hip = cierre
    versionado = RAIZ / "results/data/m1/eda/veredictos.json"
    if not versionado.exists():
        pytest.skip("veredictos.json aún no generado")
    assert json.loads(versionado.read_text(encoding="utf-8")) == detalle
    vers = json.loads((RAIZ / "results/data/m1/eda/hipotesis.json").read_text(encoding="utf-8"))
    sin_ev = lambda hs: [{k: w for k, w in h.items() if k != "evidencia"} for h in hs]  # noqa: E731 (la ruta de la copia difiere)
    assert sin_ev(vers) == sin_ev(hip)
    assert all("results/data/m1/eda/veredictos.json" in h["evidencia"] for h in vers)


# ---------------------------------------------------------------------------------------------- (b) nuevos
def test_b_suma_efecto_total_h5():
    c = {"r1": {"vacaciones_escolares_11001": 0.2, "fin_de_anio": -0.1}, "r2": {"vacaciones_escolares_76001": 0.2, "fin_de_anio": -0.3}}
    b = v._b_suma(c, ["vacaciones_escolares_", "fin_de_anio"])
    assert b["coeficientes"] == {"r1": 0.1, "r2": -0.1}
    assert b["estado"] == "mixta"
    c["r2"]["fin_de_anio"] = 0.0
    assert v._b_suma(c, ["vacaciones_escolares_", "fin_de_anio"])["estado"] == "apoya"


def test_b_semana_santa_jueves_viernes_mayoria_de_signo_opuesto():
    # signo(ss + jvs) frente a signo(ss): opuesto en r1 y r2 de 3 -> mayoría; en 1 de 3 -> mixta
    c = {"r1": {"semana_santa": 0.2, "jueves_viernes_santo": -0.5},
         "r2": {"semana_santa": 0.2, "jueves_viernes_santo": -0.5},
         "r3": {"semana_santa": 0.2, "jueves_viernes_santo": 0.1}}
    b = v._b_semana_santa(c)
    assert b["opuesto_en"] == ["r1", "r2"] and b["estado"] == "apoya"
    c["r2"]["jueves_viernes_santo"] = 0.0
    assert v._b_semana_santa(c)["estado"] == "mixta"
    # una cola no basta: el signo de ss no se espera positivo
    c2 = {"r": {"semana_santa": -0.2, "jueves_viernes_santo": 0.5}}
    assert v._b_semana_santa(c2)["estado"] == "apoya"


def test_h8_el_mase_de_prueba_no_decide_el_veredicto():
    """Contrafactual: con otro MASE de prueba (y otro contraste) el veredicto sale igual; solo cambia el contexto."""
    a = {"estado": "cumple"}
    def summary(mase_ruta):
        return {"modelos": {m: {"por_ruta": {"r": {"mase": {"media": mase_ruta}}, "s": {"mase": {"media": 1.0}}}}
                            for m in ("red_gru", "regresion_calendario", "ingenuo_estacional")}}
    neg = {"contraste_observado": {"corredores": {"r | q": {"observado": {"vehiculos_max": 9, "conductores_max": 9},
                                                             "punto": {"vehiculos_max": 1, "conductores_max": 1},
                                                             "q0.9": {"vehiculos_max": 2, "conductores_max": 2}}}}}
    alto = v.entrada_regimen(a, summary(5.0), neg, "r")
    bajo = v.entrada_regimen(a, summary(0.1), neg, "r")
    assert alto["veredicto"] == bajo["veredicto"] == "confirmada"
    assert alto["b_modelado"]["estado"] == bajo["b_modelado"]["estado"] == "no_aplica"
    assert alto["b_modelado"]["contexto_prueba"] != bajo["b_modelado"]["contexto_prueba"]
    assert "prueba" in alto["b_modelado"]["contexto_prueba"]["rotulo"]
