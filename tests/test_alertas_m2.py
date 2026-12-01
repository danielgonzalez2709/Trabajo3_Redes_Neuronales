"""JO-8 (M2): política de alertas (docs/spec/partes/jose.md §3.4, D8-D11; Anexo M2, pregunta de negocio 1).

Cubre, con casos hechos a mano:
  (a) agrupación: todas las clases cubiertas, ninguna en dos grupos, leída de la config y fiel a D8;
  (b) puntaje P(con alerta) = suma de las probabilidades de las clases «con alerta»;
  (c) conteos VP / FP / VN / FN (la alerta incluye el umbral: P >= umbral) y su escala por 1.000 imágenes;
  (d) umbral de costo mínimo en una rejilla pequeña calculado a mano, con el desempate «umbral mayor» y el efecto de c;
  (e) guarda de fuga: la elección del umbral no lee ninguna fila de prueba (alterar la prueba no cambia el umbral ni la curva de
      validación) y las tablas de validación y de prueba se exigen de su split;
  (f) la config y el despacho de la etapa;
  (g) esquema e invariantes de las salidas versionadas en ``results/data/m2/alertas/`` (se saltan si aún no existen).
Rápidas en CPU, sin leer imágenes ni pesos.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.comun import config
from src.m2_conduccion import alertas, experimento

RAIZ = Path(__file__).resolve().parents[1]
CFG_ALERTAS = RAIZ / "configs" / "m2" / "alertas.yaml"
CFG_SEMILLAS = RAIZ / "configs" / "m2" / "semillas_ajuste_fino.yaml"
SALIDAS = RAIZ / "results" / "data" / "m2" / "alertas"
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
AGRUPACION = {"sin_alerta": ["safe_driving", "turning"], "con_alerta": ["texting_phone", "talking_phone", "other_activities"]}


def _cfg() -> dict:
    return config.load_config(CFG_ALERTAS)


def _tabla(puntajes, reales_con, pred_clase=None) -> pd.DataFrame:
    """Tabla con el formato del CSV de predicciones y puntaje P(con alerta) = ``puntajes`` exacto: toda la masa "con alerta" va a
    ``texting_phone`` y el resto a ``safe_driving``. La clase verdadera es ``texting_phone`` si ``reales_con`` y ``safe_driving`` si no."""
    p = np.asarray(puntajes, dtype=float)
    n = len(p)
    d = pd.DataFrame({"id": [f"m2_{k:05d}" for k in range(n)],
                      "clase": np.where(np.asarray(reales_con, dtype=bool), "texting_phone", "safe_driving")})
    for c in CLASES:
        d[f"p_{c}"] = 0.0
    d["p_texting_phone"], d["p_safe_driving"] = p, 1.0 - p
    d["prediccion"] = pred_clase if pred_clase is not None else np.where(p >= 0.5, "texting_phone", "safe_driving")
    return d


# --------------------------------------------------------------------------- (a) agrupación
def test_agrupacion_de_la_config_cubre_todas_las_clases_sin_solaparse():
    cfg = _cfg()
    clases = list(config.load_config(CFG_SEMILLAS)["entrada"]["clases"])
    grupo = alertas.validar_agrupacion(cfg["agrupacion"], clases)
    assert sorted(grupo) == sorted(clases)                         # todas cubiertas
    sin, con = set(cfg["agrupacion"]["sin_alerta"]), set(cfg["agrupacion"]["con_alerta"])
    assert not sin & con and sin | con == set(clases)               # ninguna en ambos grupos
    # D8, tal cual la spec
    assert sin == {"safe_driving", "turning"} and con == {"texting_phone", "talking_phone", "other_activities"}
    assert {k: v for k, v in grupo.items() if v == "con_alerta"} == {c: "con_alerta" for c in con}


@pytest.mark.parametrize("agrupacion, mensaje", [
    ({"sin_alerta": ["safe_driving"], "con_alerta": ["texting_phone", "talking_phone", "other_activities"]}, "turning"),      # falta
    ({"sin_alerta": ["safe_driving", "turning", "texting_phone"],
      "con_alerta": ["texting_phone", "talking_phone", "other_activities"]}, "texting_phone"),                               # en ambos
    ({"sin_alerta": ["safe_driving", "turning", "bicicleta"],
      "con_alerta": ["texting_phone", "talking_phone", "other_activities"]}, "bicicleta"),                                  # desconocida
    ({"sin_alerta": [], "con_alerta": CLASES}, "sin_alerta"),                                                               # grupo vacío
    ({"sin_alerta": CLASES}, "con_alerta"),                                                                                 # falta grupo
])
def test_agrupacion_invalida_falla(agrupacion, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        alertas.validar_agrupacion(agrupacion, CLASES)


# --------------------------------------------------------------------------- (b) puntaje
def test_puntaje_es_la_suma_de_probabilidades_de_las_clases_con_alerta():
    # orden de CLASES: other, safe, talking, texting, turning
    d = pd.DataFrame({"p_other_activities": [0.10, 0.0], "p_safe_driving": [0.50, 1.0], "p_talking_phone": [0.05, 0.0],
                      "p_texting_phone": [0.15, 0.0], "p_turning": [0.20, 0.0]})
    p = alertas.puntaje_con_alerta(d, AGRUPACION, CLASES)
    np.testing.assert_allclose(p, [0.10 + 0.05 + 0.15, 0.0])         # 0,30 y 0
    # sin_alerta = 1 - puntaje cuando las columnas suman 1
    np.testing.assert_allclose(p, 1.0 - (d["p_safe_driving"] + d["p_turning"]).to_numpy())


def test_real_con_alerta_sigue_la_clase_verdadera():
    clase = pd.Series(["turning", "texting_phone", "safe_driving", "other_activities", "talking_phone"])
    assert alertas.es_con_alerta(clase, AGRUPACION).tolist() == [False, True, False, True, True]


# --------------------------------------------------------------------------- (c) conteos y escala por 1.000
P6 = np.array([0.9, 0.6, 0.5, 0.4, 0.2, 0.1])
REAL6 = np.array([True, False, True, True, False, False])


def test_conteos_a_mano():
    # umbral 0,5 (inclusive): alertas = idx 0, 1, 2. VP = {0, 2}, FP = {1}, FN = {3}, VN = {4, 5}.
    c = alertas.conteos(P6, REAL6, 0.5)
    assert c == {"VP": 2, "FP": 1, "VN": 2, "FN": 1}
    # umbral 0,95: nadie alerta -> FN = todos los reales con alerta
    assert alertas.conteos(P6, REAL6, 0.95) == {"VP": 0, "FP": 0, "VN": 3, "FN": 3}
    # umbral 0,05: todos alertan -> FP = todos los reales sin alerta
    assert alertas.conteos(P6, REAL6, 0.05) == {"VP": 3, "FP": 3, "VN": 0, "FN": 0}


def test_conteos_suman_n():
    rng = np.random.default_rng(0)
    p, real = rng.random(200), rng.random(200) < 0.4
    for u in (0.1, 0.37, 0.9):
        assert sum(alertas.conteos(p, real, u).values()) == 200


def test_escala_por_1000_imagenes():
    umbrales = np.array([0.5])
    c1 = alertas.curva(P6, REAL6, umbrales, [5]).iloc[0]
    assert c1["VP"] == 2 and c1["FP"] == 1 and c1["VN"] == 2 and c1["FN"] == 1 and c1["n"] == 6
    assert c1["fa_por_1000"] == pytest.approx(1000 / 6) and c1["nd_por_1000"] == pytest.approx(1000 / 6)
    assert c1["sensibilidad"] == pytest.approx(2 / 3) and c1["especificidad"] == pytest.approx(2 / 3)
    assert c1["costo_c5"] == pytest.approx(1000 / 6 + 5 * 1000 / 6)
    # replicar el conjunto 10 veces: los conteos se multiplican, las tasas por 1.000 no cambian
    c10 = alertas.curva(np.tile(P6, 10), np.tile(REAL6, 10), umbrales, [5]).iloc[0]
    assert (c10["VP"], c10["FP"], c10["VN"], c10["FN"], c10["n"]) == (20, 10, 20, 10, 60)
    assert c10["fa_por_1000"] == pytest.approx(c1["fa_por_1000"]) and c10["nd_por_1000"] == pytest.approx(c1["nd_por_1000"])
    # 1.000 imágenes exactas: 1 falsa alarma de 1.000 = 1 por 1.000
    p = np.concatenate([[0.9], np.zeros(999)])
    c = alertas.curva(p, np.zeros(1000, dtype=bool), np.array([0.5]), [5]).iloc[0]
    assert c["fa_por_1000"] == pytest.approx(1.0) and c["nd_por_1000"] == 0.0


def test_sensibilidad_sin_reales_con_alerta_es_cero_por_0_entre_0():
    # Ningún real «con alerta»: VP + FN = 0 y la sensibilidad es 0/0 = 0 por convención.
    c = alertas.curva(np.array([0.9, 0.8]), np.array([False, False]), np.array([0.5]), [5]).iloc[0]
    assert c["VP"] == 0 and c["FN"] == 0 and c["sensibilidad"] == 0.0


def test_especificidad_es_cero_cuando_todos_los_reales_sin_alerta_alertan():
    # Ambos reales sin alerta alertan: VN = 0 de VN + FP = 2, así que la especificidad es 0/2 = 0 (no es un caso 0/0).
    c = alertas.curva(np.array([0.9, 0.8]), np.array([False, False]), np.array([0.5]), [5]).iloc[0]
    assert c["VN"] == 0 and c["FP"] == 2 and c["especificidad"] == 0.0


def test_especificidad_sin_reales_sin_alerta_es_cero_por_0_entre_0():
    # Ningún real «sin alerta»: VN + FP = 0 y la especificidad es 0/0 = 0 por convención.
    c = alertas.curva(np.array([0.9, 0.2]), np.array([True, True]), np.array([0.5]), [5]).iloc[0]
    assert c["VN"] == 0 and c["FP"] == 0 and c["especificidad"] == 0.0


# --------------------------------------------------------------------------- (d) umbral de costo mínimo a mano
def test_umbral_de_costo_minimo_con_desempate_hacia_el_mayor():
    # P6/REAL6 en la rejilla [0,2 0,3 0,4 0,45 0,8]; costo en cuentas = FP + c·FN:
    #   0,2: alertas idx 0-4  -> FP 2 (1, 4), FN 0           c=5: 2     c=1: 2
    #   0,3: alertas idx 0-3  -> FP 1 (1),    FN 0           c=5: 1     c=1: 1
    #   0,4: alertas idx 0-3 (0,4 >= 0,4) -> igual que 0,3   c=5: 1     c=1: 1
    #   0,45: alertas idx 0-2 -> FP 1, FN 1 (idx 3)          c=5: 6     c=1: 2
    #   0,8: alertas idx 0    -> FP 0, FN 2 (idx 2, 3)       c=5: 10    c=1: 2
    cur = alertas.curva(P6, REAL6, np.array([0.2, 0.3, 0.4, 0.45, 0.8]), [1, 5])
    assert cur["FP"].tolist() == [2, 1, 1, 1, 0] and cur["FN"].tolist() == [0, 0, 0, 1, 2]
    n = 6
    assert cur["costo_c5"].tolist() == pytest.approx([x * 1000 / n for x in (2, 1, 1, 6, 10)])
    # empate 0,3 / 0,4: gana el MAYOR (menos alertas)
    assert alertas.elegir_umbral(cur, 5, "umbral_mayor") == 0.4
    assert alertas.elegir_umbral(cur, 5, "umbral_menor") == 0.3
    assert alertas.elegir_umbral(cur, 1, "umbral_mayor") == 0.4


def test_el_costo_c_cambia_el_umbral_elegido_y_el_empate_pesa_a_favor_de_menos_alertas():
    # P = [0,9 0,8 0,7 0,3], reales con alerta = idx 2 y 3  (idx 0, 1 son falsas alarmas potenciales).
    #   0,2 : todos alertan   -> FP 2, FN 0    c=1: 2    c=5: 2
    #   0,5 : alertan 0, 1, 2 -> FP 2, FN 1    c=1: 3    c=5: 7
    #   0,75: alertan 0, 1    -> FP 2, FN 2    c=1: 4    c=5: 12
    #   0,95: nadie alerta    -> FP 0, FN 2    c=1: 2    c=5: 10
    p, real = np.array([0.9, 0.8, 0.7, 0.3]), np.array([False, False, True, True])
    cur = alertas.curva(p, real, np.array([0.2, 0.5, 0.75, 0.95]), [1, 5])
    assert alertas.elegir_umbral(cur, 1, "umbral_mayor") == 0.95        # empate 0,2 / 0,95 a favor del mayor
    assert alertas.elegir_umbral(cur, 1, "umbral_menor") == 0.2
    assert alertas.elegir_umbral(cur, 5, "umbral_mayor") == 0.2         # con c = 5 una ND cuesta más: alertar casi todo
    with pytest.raises(ValueError, match="desempate"):
        alertas.elegir_umbral(cur, 5, "al_azar")
    with pytest.raises(ValueError, match="costo_c3"):
        alertas.elegir_umbral(cur, 3, "umbral_mayor")                    # c que no se calculó en la curva


def test_empate_con_costo_minimo_cero_se_resuelve_sin_tolerancia_absoluta():
    # Separación perfecta en 0,3-0,6: FP = FN = 0 y el costo es exactamente 0 para todo c; el empate es solo relativo (D12a).
    p, real = np.array([0.9, 0.8, 0.1, 0.05]), np.array([True, True, False, False])
    cur = alertas.curva(p, real, np.array([0.2, 0.3, 0.6, 0.85]), [5])
    assert cur["costo_c5"].tolist() == [0.0, 0.0, 0.0, 1250.0]   # en 0,85: FN = 1 de 4 → ND = 250 por 1.000 y 5·250
    assert alertas.elegir_umbral(cur, 5, "umbral_mayor") == 0.6
    assert alertas.elegir_umbral(cur, 5, "umbral_menor") == 0.2
    # un costo mínimo muy pequeño pero distinto de 0 NO empata con otro aún menor: no hay holgura absoluta
    pequeno = pd.DataFrame({"umbral": [0.2, 0.4], "costo_c5": [1e-13, 5e-13]})
    assert alertas.elegir_umbral(pequeno, 5, "umbral_mayor") == 0.2


def test_fila_falla_si_el_umbral_no_esta_en_la_curva():
    cur = alertas.curva(P6, REAL6, np.array([0.2, 0.5]), [5])
    assert alertas._fila(cur, 0.5)["umbral"] == 0.5
    with pytest.raises(ValueError, match="0.33"):
        alertas._fila(cur, 0.33)


def test_guarda_d10_exige_que_el_argmax_de_validacion_sea_el_modelo_final():
    ok = {"mejor_modelo": "ajuste_fino", "medias_validacion_f1_macro": {"ajuste_fino": 0.8, "cnn_propia": 0.4, "logistica": 0.5}}
    alertas.verificar_mejor_modelo(ok, "ajuste_fino", "r.json")
    with pytest.raises(ValueError, match="mejor_modelo"):
        alertas.verificar_mejor_modelo(ok, "cnn_propia", "r.json")
    otro = {**ok, "medias_validacion_f1_macro": {"ajuste_fino": 0.3, "cnn_propia": 0.4, "logistica": 0.5}}   # declara ajuste_fino, pero gana la logística
    with pytest.raises(ValueError, match="medias_validacion_f1_macro"):
        alertas.verificar_mejor_modelo(otro, "ajuste_fino", "r.json")
    sin_medias = {"mejor_modelo": "ajuste_fino"}
    with pytest.raises(ValueError, match="medias_validacion_f1_macro"):
        alertas.verificar_mejor_modelo(sin_medias, "ajuste_fino", "r.json")
    with pytest.raises(ValueError, match="mejor_modelo"):
        alertas.verificar_mejor_modelo({"medias_validacion_f1_macro": ok["medias_validacion_f1_macro"]}, "ajuste_fino", "r.json")


def test_rejilla_de_umbrales():
    r = alertas.rejilla_umbrales({"minimo": 0.01, "maximo": 0.99, "paso": 0.01})
    assert len(r) == 99 and r[0] == 0.01 and r[-1] == 0.99 and r[49] == 0.5
    np.testing.assert_allclose(np.diff(r), 0.01)
    with pytest.raises(ValueError):
        alertas.rejilla_umbrales({"minimo": 0.5, "maximo": 0.4, "paso": 0.01})


def test_nombre_de_columna_de_costo():
    assert alertas.nombre_costo(5) == "costo_c5" and alertas.nombre_costo(2.5) == "costo_c2_5" and alertas.nombre_costo(10.0) == "costo_c10"


# --------------------------------------------------------------------------- (e) guarda de fuga
def _par_de_tablas(rng_semilla: int = 0):
    rng = np.random.default_rng(rng_semilla)
    pv, pt = rng.random(300), rng.random(300)
    return (_tabla(pv, rng.random(300) < 0.5), _tabla(pt, rng.random(300) < 0.5))


def test_el_umbral_elegido_no_lee_ninguna_fila_de_prueba():
    cfg = _cfg()
    val, prueba = _par_de_tablas()
    base = alertas.politica(val, prueba, cfg, CLASES)
    # Alteración 1: otras probabilidades y otras etiquetas de prueba, de golpe.
    rng = np.random.default_rng(99)
    otra = _tabla(rng.random(300), rng.random(300) < 0.9)
    alterada = alertas.politica(val, otra, cfg, CLASES)
    assert alterada["umbrales_elegidos"] == base["umbrales_elegidos"]
    pd.testing.assert_frame_equal(alterada["curva_validacion"], base["curva_validacion"])
    # ...y la curva de prueba sí cambia (la evaluación sí lee la prueba)
    assert not alterada["curva_prueba"].equals(base["curva_prueba"])
    # Alteración 2: prueba vacía de información útil (todo 0) tampoco mueve nada elegido.
    ceros = _tabla(np.zeros(300), np.zeros(300, dtype=bool))
    assert alertas.politica(val, ceros, cfg, CLASES)["umbrales_elegidos"] == base["umbrales_elegidos"]
    # Control: alterar la VALIDACIÓN sí puede mover el umbral (la guarda no es trivial).
    val2 = _tabla(np.clip(val["p_texting_phone"].to_numpy() * 0.3, 0, 1), val["clase"] == "texting_phone")
    assert alertas.politica(val2, prueba, cfg, CLASES)["umbrales_elegidos"] != base["umbrales_elegidos"]


def test_elegir_umbrales_solo_recibe_la_validacion():
    import inspect
    firma = inspect.signature(alertas.elegir_umbrales)
    assert list(firma.parameters) == ["curva_validacion", "cfg_costo"]


def test_las_tablas_se_exigen_de_su_split():
    indice = pd.DataFrame({"id": ["a", "b", "c", "d"], "split": ["train", "validacion", "prueba", "prueba"]})
    alertas.verificar_ids_de_split(["b"], indice, "validacion")
    alertas.verificar_ids_de_split(["d", "c"], indice, "prueba")
    with pytest.raises(ValueError, match="validacion"):
        alertas.verificar_ids_de_split(["b", "c"], indice, "validacion")     # una fila de prueba en la tabla de validación
    with pytest.raises(ValueError, match="validacion"):
        alertas.verificar_ids_de_split([], indice, "validacion")             # faltan ids del split
    with pytest.raises(ValueError, match="repetidos"):
        alertas.verificar_ids_de_split(["b", "b"], indice, "validacion")


# --------------------------------------------------------------------------- (f) config y despacho
def test_config_valida_y_umbrales_de_la_tabla_estan_en_la_rejilla():
    cfg = _cfg()
    alertas.validar(cfg)
    rej = alertas.rejilla_umbrales(cfg["umbrales"])
    assert (cfg["umbrales"]["minimo"], cfg["umbrales"]["maximo"], cfg["umbrales"]["paso"]) == (0.01, 0.99, 0.01)
    assert all(np.isclose(rej, u).any() for u in cfg["umbrales"]["tabla_blog"])
    assert cfg["costo"]["principal"] == 5 and cfg["costo"]["sensibilidad"] == [1, 2, 10]      # D11
    assert cfg["costo"]["desempate"] == "umbral_mayor" and cfg["modelo"]["nombre"] == "ajuste_fino"


def test_config_con_umbral_de_tabla_fuera_de_la_rejilla_falla():
    cfg = copy.deepcopy(_cfg())
    cfg["umbrales"]["tabla_blog"] = [0.1, 0.555]
    with pytest.raises(ValueError, match="0.555"):
        alertas.validar(cfg)


def test_el_despacho_conoce_la_etapa():
    assert experimento.ETAPAS["alertas"] == "src.m2_conduccion.alertas"
    with pytest.raises(ValueError, match="alertas"):
        experimento.main({"etapa": "no_existe"})


# --------------------------------------------------------------------------- (g) salidas versionadas
def _salidas_o_saltar():
    if not (SALIDAS / "resumen.json").is_file():
        pytest.skip("faltan las salidas de JO-8; genéralas con: python run.py m2 --config configs/m2/alertas.yaml")


def test_salidas_son_consistentes_y_reproducen_el_umbral_elegido():
    _salidas_o_saltar()
    alertas.validar_salidas(SALIDAS)
    res = json.loads((SALIDAS / "resumen.json").read_text(encoding="utf-8"))
    cv = pd.read_csv(SALIDAS / "curva_validacion.csv")
    cp = pd.read_csv(SALIDAS / "curva_prueba.csv")
    assert len(cv) == len(cp) == 99
    for c, fila in res["umbral_por_costo"].items():
        col = f"costo_c{c}"
        # el umbral elegido sale de la curva de VALIDACIÓN: mínimo de costo, empate al mayor
        minimo = cv[col].min()
        assert fila["umbral"] == pytest.approx(cv.loc[np.isclose(cv[col], minimo, rtol=1e-9), "umbral"].max())
        assert fila["validacion"]["umbral"] == pytest.approx(fila["umbral"]) and fila["prueba"]["umbral"] == pytest.approx(fila["umbral"])
        fv = cv.loc[np.isclose(cv["umbral"], fila["umbral"]).argmax()]
        fp = cp.loc[np.isclose(cp["umbral"], fila["umbral"]).argmax()]
        assert fila["validacion"]["fa_por_1000"] == pytest.approx(fv["fa_por_1000"])
        assert fila["prueba"]["nd_por_1000"] == pytest.approx(fp["nd_por_1000"])


def test_predicciones_de_validacion_versionadas_son_de_su_split():
    _salidas_o_saltar()
    # prueba y validación tienen el mismo formato y sus ids son los de su split
    pv = pd.read_csv(SALIDAS / "predicciones_validacion.csv")
    pt = pd.read_csv(RAIZ / "results" / "data" / "m2" / "semillas" / "ajuste_fino_predicciones_prueba.csv")
    assert list(pv.columns) == list(pt.columns)
    indice = pd.read_csv(RAIZ / "data" / "processed" / "m2" / "indice.csv")
    assert set(pv["id"]) == set(indice.loc[indice["split"] == "validacion", "id"])
    assert not set(pv["id"]) & set(indice.loc[indice["split"] == "prueba", "id"])


def test_figura_de_alertas(tmp_path):
    _salidas_o_saltar()
    from src.viz import figs_m2
    rutas = figs_m2.generar_alertas(SALIDAS, tmp_path)
    assert [r.name for r in rutas] == ["alertas_umbral.png"] and rutas[0].stat().st_size > 0
    with pytest.raises(FileNotFoundError, match="alertas.yaml"):
        figs_m2.generar_alertas(tmp_path / "no_existe", tmp_path)


# --------------------------------------------------------------------------- (h) auditoría de fuga (auditor-fugas, JO-8)
SEMILLAS = RAIZ / "results" / "data" / "m2" / "semillas"
INDICE = RAIZ / "data" / "processed" / "m2" / "indice.csv"


def _versionadas():
    _salidas_o_saltar()
    cfg = _cfg()
    clases = list(config.load_config(CFG_SEMILLAS)["entrada"]["clases"])
    pv = pd.read_csv(SALIDAS / "predicciones_validacion.csv", dtype={"id": str, "clase": str, "prediccion": str})
    pt = pd.read_csv(SEMILLAS / "ajuste_fino_predicciones_prueba.csv", dtype={"id": str, "clase": str, "prediccion": str})
    return cfg, clases, pv, pt


def test_fuga_curva_validacion_versionada_sale_solo_de_predicciones_validacion():
    """La curva de validación versionada se reproduce desde predicciones_validacion.csv sin tocar la prueba, y los umbrales del
    resumen no cambian si la prueba versionada se reemplaza por etiquetas y probabilidades barajadas."""
    cfg, clases, pv, pt = _versionadas()
    res = json.loads((SALIDAS / "resumen.json").read_text(encoding="utf-8"))
    agr, costos = cfg["agrupacion"], alertas.costos_de(cfg["costo"])
    cv = alertas.curva(alertas.puntaje_con_alerta(pv, agr, clases), alertas.es_con_alerta(pv["clase"], agr),
                       alertas.rejilla_umbrales(cfg["umbrales"]), costos)
    pd.testing.assert_frame_equal(cv, pd.read_csv(SALIDAS / "curva_validacion.csv"), check_dtype=False, rtol=1e-6)
    esperados = {float(f["c"]): f["umbral"] for f in res["umbral_por_costo"].values()}
    assert alertas.politica(pv, pt, cfg, clases)["umbrales_elegidos"] == esperados
    rng = np.random.default_rng(7)
    barajada = pt.copy()
    barajada["clase"] = rng.permutation(barajada["clase"].to_numpy())
    cols = [f"p_{c}" for c in clases]
    barajada[cols] = barajada[cols].to_numpy()[rng.permutation(len(barajada))][:, rng.permutation(len(cols))]
    alterada = alertas.politica(pv, barajada, cfg, clases)
    assert alterada["umbrales_elegidos"] == esperados
    assert not alterada["curva_prueba"].equals(alertas.politica(pv, pt, cfg, clases)["curva_prueba"])


def test_fuga_predicciones_validacion_son_del_modelo_final_sobre_validacion():
    """predicciones_validacion.csv reproduce las métricas de VALIDACIÓN registradas por JO-6 para la semilla 0 (no son filas de prueba
    reetiquetadas ni de otra semilla), y su contenido no coincide con el CSV de prueba."""
    from src.m2_conduccion import interpretabilidad
    _, clases, pv, pt = _versionadas()
    reg = json.loads((SEMILLAS / "ajuste_fino_seed0.json").read_text(encoding="utf-8"))
    y, pred = pv["clase"].map(clases.index).to_numpy(), pv["prediccion"].map(clases.index).to_numpy()
    met = interpretabilidad.metricas(y, pred, clases)
    assert met["f1_macro"] == pytest.approx(reg["metricas_validacion"]["f1_macro"], abs=1e-9)
    assert met["exactitud"] == pytest.approx(reg["metricas_validacion"]["exactitud"], abs=1e-9)
    assert met["f1_macro"] != pytest.approx(reg["metricas_prueba"]["f1_macro"], abs=1e-3)
    assert not set(pv["id"]) & set(pt["id"])


def test_fuga_ningun_grupo_de_casi_duplicados_cruza_validacion_y_prueba():
    """Los ids no se cruzan, pero tampoco deben cruzarse los grupos de casi duplicados (JO-3): si no, la validación con la que se
    elige el umbral contendría «la misma escena» que la prueba."""
    _, _, pv, pt = _versionadas()
    indice = pd.read_csv(INDICE, dtype={"id": str})
    grupo = indice.set_index("id")["grupo_duplicado"]
    gv, gt = set(grupo.loc[pv["id"]]), set(grupo.loc[pt["id"]])
    assert not gv & gt, f"{len(gv & gt)} grupos en validación y prueba"
    gtr = set(indice.loc[indice["split"] == "train", "grupo_duplicado"])
    assert not gtr & (gv | gt)


def test_fuga_el_mejor_modelo_tambien_gana_por_validacion():
    """JO-7 D1 eligió el modelo por la media de F1 macro de PRUEBA (30 semillas) y JO-8 hereda esa elección. Contrafactual: con la
    media de F1 macro de VALIDACIÓN (30 semillas; la logística, su F1 de validación con el C elegido) se elige el mismo modelo, así que
    la prueba no cambió qué modelo alimenta la política de alertas."""
    _salidas_o_saltar()
    from src.m2_conduccion import interpretabilidad
    medias = interpretabilidad.medias_validacion(config.load_config(RAIZ / "configs" / "m2" / "interpretabilidad.yaml"))
    assert max(medias, key=medias.get) == _cfg()["modelo"]["nombre"] == "ajuste_fino", medias
