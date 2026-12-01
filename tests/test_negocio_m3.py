"""JJ-6 — pruebas de la etapa de negocio de M3 (``src/m3_recomendacion/negocio.py``; D26–D30 de juanjose.md §3.3).

Escritas ANTES del código (prueba primero). Cubren, con ejemplos pequeños calculados a mano y con los datos reales:
  G1.1 usuarios nuevos (D26): ninguna interacción de train ni de validación de los nuevos en ``inter_reducido``, sus filas de
       prueba se conservan, la red les asigna el índice 0 y la mutación de sus interacciones de train/validación no cambia
       ninguna métrica;
  G1.2 concentración (D27): cuota del top x % con empate en el corte (pertenencia fraccional), Gini/HHI/cobertura iguales a
       ``summary.json``;
  G1.3 campaña (D28): tasa de conversión, IC de Wilson y conversiones esperadas a mano; la tasa usa solo validación;
  G1.4 cinco usuarios (D29): roles y combinaciones cubiertos y top-5 de la red igual al de ``usuarios.json`` de la app;
  G1.5 D30: inversión de H-M3-7, combinación de H-M3-9 y H-M3-1..6 sin cambios;
  G1.6 determinismo y estructura de las etapas de ``run.py m3``.
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import binomtest

from src.comun.config import apply_overrides, load_config
from src.comun.seeds import make_rng
from src.m3_recomendacion import experimento, exportar, metricas, negocio, particion
from src.m3_recomendacion.referencias import MODELOS

RAIZ = Path(__file__).resolve().parents[1]
PROCESADOS = RAIZ / "data" / "processed" / "m3"
RESULTADOS = RAIZ / "results" / "data" / "m3"
CFG_NEGOCIO = RAIZ / "configs" / "m3" / "negocio.yaml"
CFG_BASE = RAIZ / "configs" / "m3" / "base.yaml"
CFG_DEMO = RAIZ / "configs" / "m3" / "demo.yaml"
CFG_EDA = RAIZ / "configs" / "m3" / "eda.yaml"
APP_USUARIOS = RAIZ / "app" / "public" / "model" / "m3" / "usuarios.json"
TRAIN, VAL, PRUEBA = particion.TRAIN, particion.VALIDACION, particion.PRUEBA

NECESARIOS = [RAIZ / "models" / "m3" / "red.pt", RAIZ / "models" / "m3" / "red.json", RAIZ / "models" / "m3" / "mf_als.npz",
              PROCESADOS / "interacciones.parquet", PROCESADOS / "usuarios.parquet", PROCESADOS / "destinos.parquet",
              RESULTADOS / "summary.json", RESULTADOS / "recomendaciones_prueba.parquet"]
FALTANTES = [r.relative_to(RAIZ).as_posix() for r in NECESARIOS if not r.exists()]
real = pytest.mark.skipif(bool(FALTANTES), reason=f"faltan el modelo, los datos o los resultados de M3: {FALTANTES}")


def _json(ruta: Path) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def _cfg(tmp_path: Path, *sets: str) -> dict:
    """Config del negocio reducida (2 repeticiones, 12 usuarios nuevos, red de 2 épocas) con TODAS las salidas en ``tmp_path``
    y una copia de hipotesis.json (nunca se toca la versionada)."""
    copia = tmp_path / "hipotesis_eda.json"
    if not copia.exists():
        copia.write_bytes((RESULTADOS / "eda" / "hipotesis.json").read_bytes())
    base = ["negocio.usuarios_nuevos.repeticiones=2", "negocio.usuarios_nuevos.n_usuarios=12",
            "entrenamiento.max_epocas=2", "entrenamiento.paciencia=1",
            f"negocio.salida.carpeta={(tmp_path / 'negocio').as_posix()}", f"negocio.hipotesis.archivo_eda={copia.as_posix()}"]
    return apply_overrides(load_config(CFG_NEGOCIO), base + list(sets))


# =============================================================================== estructura y configs
def test_las_configs_de_las_etapas():
    base, negocio_cfg, demo = load_config(CFG_BASE), load_config(CFG_NEGOCIO), load_config(CFG_DEMO)
    assert base["experimento"]["ejecutar"] is True and base["negocio"]["ejecutar"] is True
    assert negocio_cfg["experimento"]["ejecutar"] is False and negocio_cfg["negocio"]["ejecutar"] is True
    assert demo["negocio"]["ejecutar"] is False and demo["experimento"]["ejecutar"] is True     # cadena demo → hpo → base
    assert negocio_cfg["modelos"] == base["modelos"] and negocio_cfg["semillas"] == base["semillas"]
    neg = base["negocio"]
    assert neg["usuarios_nuevos"]["repeticiones"] == 30 and neg["usuarios_nuevos"]["n_usuarios"] == 100
    assert neg["hipotesis"]["efecto_minimo_ndcg5"] == 0.003 == neg["hipotesis"]["efecto_minimo_acierto"]
    assert neg["concentracion"]["fracciones_top"] == [0.01, 0.05, 0.10]
    assert neg["campana"]["fraccion_objetivo"] == 0.20


def test_el_emparejamiento_del_negocio_es_el_de_eda_yaml():
    """D26c: el emparejamiento preferencia → tipo del bloque negocio es una copia exacta del de configs/m3/eda.yaml."""
    assert load_config(CFG_BASE)["negocio"]["usuarios_nuevos"]["emparejamiento_preferencia_tipo"] == \
        load_config(CFG_EDA)["emparejamiento_preferencia_tipo"]


def test_main_corre_cada_etapa_solo_si_su_bandera_lo_pide(monkeypatch):
    llamadas = []
    monkeypatch.setattr(experimento, "_correr_experimento", lambda cfg: llamadas.append("experimento") or 0)
    monkeypatch.setattr(negocio, "main", lambda cfg: llamadas.append("negocio") or 0)
    base = load_config(CFG_BASE)
    assert experimento.main(base) == 0 and llamadas == ["experimento", "negocio"]           # primero el arnés, después el negocio
    llamadas.clear()
    assert experimento.main(load_config(CFG_NEGOCIO)) == 0 and llamadas == ["negocio"]
    llamadas.clear()
    assert experimento.main(load_config(CFG_DEMO)) == 0 and llamadas == ["experimento"]
    llamadas.clear()
    sin_bloques = {k: v for k, v in base.items() if k not in ("experimento", "negocio")}     # configs anteriores a JJ-6
    assert experimento.main(sin_bloques) == 0 and llamadas == ["experimento"]


def test_negocio_no_escribe_en_su_codigo_las_rutas_prohibidas_a_los_modelos():
    """Las rutas y nombres de las salidas viven en la config: la guarda de test_fuga_m3.py sigue vigilando negocio.py."""
    texto = (RAIZ / "src" / "m3_recomendacion" / "negocio.py").read_text(encoding="utf-8")
    prohibidas = ("results/data/m3/eda", "interacciones_por_destino", "interacciones_por_usuario", "interacciones_por_lugar",
                  "distribucion_actividad", "actividad_usuarios", "concentracion.json", "particion_d3", "grupo_actividad",
                  "items_frios", "mismo_lugar_en_historial_conocido")
    assert [p for p in prohibidas if p in texto] == []


# =============================================================================== D26: usuarios nuevos
def test_error_muestral_binomial_a_mano():
    assert negocio.error_binomial(0.01, 100) == pytest.approx(math.sqrt(0.01 * 0.99 / 100))
    assert negocio.error_binomial(0.5, 4) == pytest.approx(0.25)


def test_estrategia_de_contenido_a_mano():
    """Catálogo [10, 20, 30, 40] con tipos [A, B, C, A]; popularidad de train [3, 1, 0, 2] (máx. 3).
    Usuario 1 (prefiere A): puntaje = 4·[1, 0, 0, 1] + pop = [7, 1, 0, 6] → orden 10, 40, 20, 30.
    Usuario 2 (prefiere A y B): 4·[1, 1, 0, 1] + pop = [7, 5, 0, 6] → orden 10, 40, 20, 30 (30 no coincide ni tiene train)."""
    inter = pd.DataFrame({"usuario_id": [1, 2, 3, 9, 4, 5, 6, 7, 8],
                          "destino_id": [10, 10, 10, 20, 40, 40, 30, 30, 10],
                          "split": [TRAIN] * 6 + [VAL, PRUEBA, PRUEBA]})
    cat = np.array([10, 20, 30, 40])
    modelo = negocio.PreferenciasPopularidad({1: frozenset({"A"}), 2: frozenset({"A", "B"})}, np.array(["A", "B", "C", "A"]))
    modelo.ajustar(inter, cat, make_rng(0, 0))
    np.testing.assert_array_equal(modelo.puntuar([1, 2]), [[7, 1, 0, 6], [7, 5, 0, 6]])
    assert modelo.n_parametros() == 4 and modelo.diagnosticos() == {}
    tops = metricas.rankear_usuarios(modelo.puntuar([1, 2]), [1, 2], cat, {1: cat, 2: cat}, 4, make_rng(0, 0))
    assert tops[1][0].tolist() == [10, 40, 20, 30] and tops[2][0].tolist() == [10, 40, 20, 30]


def test_los_tipos_de_un_usuario_salen_de_sus_preferencias_y_del_emparejamiento():
    emp = {"Beaches": "Beach", "Historical": "Historical", "City": "City", "Adventure": "Adventure", "Nature": "Nature"}
    columnas = ("pref_adventure", "pref_beaches", "pref_city", "pref_historical", "pref_nature")
    assert negocio.tipos_de_preferencias(np.array([False, True, False, True, False]), columnas, emp) == \
        frozenset({"Beach", "Historical"})
    assert negocio.tipos_de_preferencias(np.array([False] * 5), columnas, emp) == frozenset()


def test_reducir_quita_train_y_validacion_de_los_nuevos_y_conserva_su_prueba():
    inter = pd.DataFrame({"usuario_id": [1, 1, 1, 2, 2, 3], "destino_id": [5, 6, 7, 5, 8, 9],
                          "split": [TRAIN, VAL, PRUEBA, TRAIN, PRUEBA, TRAIN]})
    original = inter.copy()
    reducido, n_train, n_val = negocio.reducir(inter, np.array([1]))
    pd.testing.assert_frame_equal(inter, original)                       # no muta la tabla recibida
    assert (n_train, n_val) == (1, 1)
    u1 = reducido[reducido["usuario_id"] == 1]
    assert u1["split"].tolist() == [PRUEBA] and u1["destino_id"].tolist() == [7]
    assert len(reducido) == 4 and set(reducido[reducido["usuario_id"] != 1]["split"]) == {TRAIN, PRUEBA}


@real
def test_elegir_nuevos_es_una_muestra_sin_reemplazo_de_prueba_y_determinista():
    ctx = experimento._contexto(load_config(CFG_NEGOCIO))
    a = negocio.elegir_nuevos(ctx["usuarios"], 100, 0, 3)
    b = negocio.elegir_nuevos(ctx["usuarios"], 100, 0, 3)
    c = negocio.elegir_nuevos(ctx["usuarios"], 100, 0, 4)
    assert len(a) == len(set(a.tolist())) == 100 and set(a.tolist()) <= set(ctx["usuarios"].tolist())
    assert a.tolist() == b.tolist() and a.tolist() != c.tolist() and a.tolist() == sorted(a.tolist())
    esperado = np.sort(make_rng(0, 3).choice(ctx["usuarios"], size=100, replace=False))      # D26: make_rng(base_seed, r)
    assert a.tolist() == esperado.tolist()


@real
def test_la_simulacion_no_deja_nada_de_los_nuevos_y_la_red_les_da_el_indice_0(tmp_path):
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    nuevos = negocio.elegir_nuevos(ctx["usuarios"], 12, 0, 0)
    reducido, n_train, n_val = negocio.reducir(ctx["inter"], nuevos)
    de_nuevos = reducido[reducido["usuario_id"].isin(nuevos)]
    assert set(de_nuevos["split"]) == {PRUEBA} and len(de_nuevos) == len(nuevos)          # solo su prueba (1 por usuario)
    original = ctx["inter"][ctx["inter"]["usuario_id"].isin(nuevos)]
    assert n_train == int((original["split"] == TRAIN).sum()) and n_val == int((original["split"] == VAL).sum())
    assert len(reducido) == len(ctx["inter"]) - n_train - n_val
    modelo = MODELOS["red"](cfg).ajustar(reducido, ctx["catalogo"], make_rng(0, 0))
    assert not (set(int(u) for u in nuevos) & set(modelo.mapa_usuarios))                  # sin entrada en mapa_usuarios
    assert (modelo._indices_usuarios(nuevos) == 0).all()                                  # → índice de id 0
    otros = [u for u in ctx["usuarios"] if int(u) not in set(nuevos.tolist())][:5]
    assert (modelo._indices_usuarios(otros) > 0).all()


@real
def test_las_metricas_de_usuarios_nuevos_no_dependen_de_su_train_ni_su_validacion(tmp_path):
    """Mutación: se cambian los destinos de TODAS las filas de train y validación de los nuevos en ``inter``; ninguna cifra
    de D26 puede cambiar (si cambia, el procedimiento está leyendo lo que debió ocultar)."""
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    nuevos = negocio.elegir_nuevos(ctx["usuarios"], 12, 0, 0)
    mutada = ctx["inter"].copy()
    filas = mutada["usuario_id"].isin(nuevos) & mutada["split"].isin([TRAIN, VAL])
    assert filas.any()
    mutada.loc[filas, "destino_id"] = (mutada.loc[filas, "destino_id"] % len(ctx["catalogo"])) + 1
    contenido = negocio.cargar_contenido_negocio(cfg, ctx)
    base = negocio.simular_repeticion(ctx, cfg, 0, contenido)
    despues = negocio.simular_repeticion(ctx, cfg, 0, contenido, inter=mutada)
    assert despues == base
    assert set(base["estrategias"]) == {"popularidad", "red", "contenido", "aleatorio"}


@real
def test_la_simulacion_reporta_lo_que_pide_d26(tmp_path):
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    contenido = negocio.cargar_contenido_negocio(cfg, ctx)
    rep = negocio.simular_repeticion(ctx, cfg, 1, contenido)
    assert rep["n_nuevos"] == 12 and rep["train_quitadas"] > 0 and rep["validacion_quitadas"] > 0
    assert 0.0 <= rep["fraccion_objetivo_frio"] <= 1.0
    for nombre, e in rep["estrategias"].items():
        assert {"ndcg@10", "acierto@1", "acierto@10", "precision@5", "recall@5", "cobertura@10", "acierto_por_lugar@3",
                "listas_distintas"} <= set(e), nombre
        assert e["listas_distintas"] >= 1
    assert all(1 <= e["listas_distintas"] <= rep["n_nuevos"] for e in rep["estrategias"].values())
    # el desempate al azar de los conteos iguales (popularidad) hace que las listas no sean idénticas; el aleatorio no repite
    assert rep["estrategias"]["aleatorio"]["listas_distintas"] == rep["n_nuevos"]


@real
def test_usuarios_nuevos_resume_entre_repeticiones_con_el_esperado_del_azar(tmp_path):
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    res = negocio.usuarios_nuevos(ctx, cfg, negocio.cargar_contenido_negocio(cfg, ctx))
    assert res["repeticiones"] == 2 and res["n_usuarios"] == 12
    a = res["estrategias"]["red"]["acierto@10"]
    assert {"media", "desviacion", "mejor", "peor", "n"} <= set(a) and a["n"] == 2
    azar = res["azar_analitico"]["acierto@10"]
    assert azar == pytest.approx(10 / 1000)                                              # candidatos = 1 000 → K/1 000
    assert res["error_muestral_binomial"]["acierto@10"] == pytest.approx(math.sqrt(0.01 * 0.99 / 12))
    assert res["train_quitadas"]["minimo"] <= res["train_quitadas"]["media"] <= res["train_quitadas"]["maximo"]


# =============================================================================== D27: concentración
def test_cuota_del_top_con_empate_en_el_corte_a_mano():
    """pop = [5, 4, 4, 4, 2, 1, 0, 0, 0, 0] y el 30 % de 10 destinos = 3 cupos: el 5 entra entero; quedan 2 cupos para los 3
    destinos empatados en 4 → cada uno pesa 2/3 (conteo del corte 4, g = 3, c = 2). Exposiciones [10, 6, 0, 3, 1, 0, …]:
    cuota = (10 + 2/3·(6 + 0 + 3)) / 20 = 0,8."""
    pop = np.array([5, 4, 4, 4, 2, 1, 0, 0, 0, 0])
    t = negocio.pertenencia_top(pop, 0.3)
    assert (t["n_top"], t["conteo_corte"], t["g"], t["c"]) == (3, 4, 3, 2)
    np.testing.assert_allclose(t["pesos"], [1, 2 / 3, 2 / 3, 2 / 3, 0, 0, 0, 0, 0, 0])
    assert t["pesos"].sum() == pytest.approx(3)
    e = np.array([10, 6, 0, 3, 1, 0, 0, 0, 0, 0])
    assert negocio.cuota_top(e, t["pesos"]) == pytest.approx(0.8)


def test_cuota_del_top_sin_empate_a_mano():
    """pop = [5, 4, 3, 2, 1, 0, …] y el 20 % de 10 = 2 cupos: entran el 5 y el 4 (sin empate: g = 1, c = 1).
    Exposiciones [4, 2, 1, 1, 0, …]: (4 + 2) / 8 = 0,75."""
    pop = np.array([5, 4, 3, 2, 1, 0, 0, 0, 0, 0])
    t = negocio.pertenencia_top(pop, 0.2)
    assert (t["n_top"], t["conteo_corte"], t["g"], t["c"]) == (2, 4, 1, 1)
    assert negocio.cuota_top(np.array([4, 2, 1, 1, 0, 0, 0, 0, 0, 0]), t["pesos"]) == pytest.approx(0.75)


def test_pertenencia_fraccional_es_el_esperado_con_desempate_al_azar():
    """Si el desempate fuera al azar, cada destino empatado entra al grupo con probabilidad c/g: se comprueba por simulación."""
    pop = np.array([3, 3, 3, 3, 1, 0])
    t = negocio.pertenencia_top(pop, 0.5)                     # 3 cupos: los 4 empatados en 3 comparten 3 → 3/4 cada uno
    assert (t["conteo_corte"], t["g"], t["c"]) == (3, 4, 3)
    rng = np.random.default_rng(0)
    veces = np.zeros(6)
    for _ in range(20000):
        orden = np.lexsort((rng.random(6), -pop))
        veces[orden[:3]] += 1
    np.testing.assert_allclose(veces / 20000, t["pesos"], atol=0.02)


def test_sobrecarga_relativa_y_holgura_a_mano():
    """Cuota recomendada [0,5; 0,3; 0,2] frente a la demanda [0,25; 0,25; 0,5] → sobrecarga [2; 1,2; 0,4]."""
    s = negocio.sobrecarga(np.array([0.5, 0.3, 0.2]), np.array([0.25, 0.25, 0.5]))
    np.testing.assert_allclose(s, [2.0, 1.2, 0.4])
    # por encima de la holgura h: sobrecarga > h estrictamente (con h = 1,2 el segundo lugar queda en el límite, no por encima)
    assert negocio.por_encima_de_holgura(s, 1.2).tolist() == [True, False, False]
    assert negocio.por_encima_de_holgura(s, 1.0).tolist() == [True, True, False]


def test_lugares_distintos_a_mano():
    codigos = np.array([[0, 0, 0], [0, 1, 0], [0, 1, 2], [3, 3, 4]])
    assert negocio.lugares_distintos(codigos).tolist() == [1, 2, 3, 2]


@pytest.fixture(scope="module")
def guardadas():
    """Lo calculado desde ``recomendaciones_prueba.parquet`` (una sola vez para todas las pruebas reales de D27 y D30)."""
    if FALTANTES:
        pytest.skip(f"faltan: {FALTANTES}")
    cfg = load_config(CFG_NEGOCIO)
    ctx = experimento._contexto(cfg)
    return cfg, ctx, negocio.evaluar_guardadas(cfg, ctx)


@real
def test_gini_hhi_y_cobertura_de_d27_son_los_de_summary_json(guardadas):
    cfg, ctx, g = guardadas
    resumen = _json(RESULTADOS / "summary.json")
    res = negocio.concentracion(cfg, ctx, g)
    for modelo in ctx["modelos"]:
        for k in ctx["ks"]:
            bloque = res["por_modelo"][modelo]["k"][str(k)]
            assert bloque["gini"]["media"] == pytest.approx(resumen["modelos"][modelo]["concentracion"][f"gini@{k}"]["media"], abs=1e-12)
            assert bloque["hhi"]["media"] == pytest.approx(resumen["modelos"][modelo]["concentracion"][f"hhi@{k}"]["media"], abs=1e-12)
            assert bloque["cobertura"]["media"] == pytest.approx(resumen["modelos"][modelo]["metricas"][f"cobertura@{k}"]["media"], abs=1e-12)


@real
def test_las_cuotas_de_d27_son_coherentes(guardadas):
    cfg, ctx, g = guardadas
    res = negocio.concentracion(cfg, ctx, g)
    assert set(res["cortes"]) == {"0.01", "0.05", "0.1"}
    assert res["cortes"]["0.01"]["n_destinos"] == 10 and res["cortes"]["0.05"]["n_destinos"] == 50
    for modelo, b in res["por_modelo"].items():
        for k, bk in b["k"].items():
            assert sum(v["media"] for v in bk["cuota_por_grupo_popularidad"].values()) == pytest.approx(1.0)
            assert sum(v["cuota_recomendada"]["media"] for v in bk["por_lugar"]["prueba"].values()) == pytest.approx(1.0)
            assert 0.0 <= bk["cuota_top"]["0.01"]["media"] <= bk["cuota_top"]["0.1"]["media"] <= 1.0
    assert sum(res["demanda_observada"]["prueba"]["cuota"].values()) == pytest.approx(1.0)
    assert res["demanda_observada"]["prueba"]["n_usuarios"] == 606


@real
def test_lugares_distintos_del_top3_de_la_red_coinciden_con_lo_medido(guardadas):
    cfg, ctx, g = guardadas
    res = negocio.concentracion(cfg, ctx, g)
    red, azar = res["lugares_distintos_top3"]["red"], res["lugares_distintos_top3"]["aleatorio"]
    assert red["media"] == pytest.approx(1.16, abs=0.03) and azar["media"] == pytest.approx(2.44, abs=0.03)
    cond = res["acierto_por_lugar_k3_segun_lugares_distintos"]["red"]
    assert sum(v["n"] for v in cond.values()) == 606 * 30


# =============================================================================== D28: campaña
def test_wilson_a_mano_contra_scipy():
    for k, n in ((3, 10), (1, 2), (0, 20), (20, 20)):
        esperado = binomtest(k, n).proportion_ci(confidence_level=0.95, method="wilson")
        lo, hi = negocio.wilson(k, n, 0.95)
        assert lo == pytest.approx(esperado.low, abs=1e-12) and hi == pytest.approx(esperado.high, abs=1e-12)
    assert negocio.wilson(3, 10, 0.95) == pytest.approx((0.10779, 0.60322), abs=1e-4)


def test_tasa_de_conversion_a_mano():
    """10 usuarios con puntajes 0,9…0,0 (ids 1…10) y aciertos en los ids 1, 3 y 6. El 20 % superior son 2 usuarios (ids 1 y 2):
    1 acierto → tasa 0,5, IC de Wilson [0,0945; 0,9055]. Con N = ceil(0,2·50) = 10 → 5 conversiones [0,95; 9,05].
    La tasa base es 3/10 y el grupo al azar da 3 conversiones."""
    puntajes = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0])
    ids = np.arange(1, 11)
    aciertos = np.array([1, 0, 1, 0, 0, 1, 0, 0, 0, 0])
    r = negocio.tasa_en_grupo_objetivo(puntajes, ids, aciertos, 0.2, 0.95)
    assert (r["n_grupo"], r["n_aciertos"], r["tasa"]) == (2, 1, 0.5)
    assert r["wilson"] == pytest.approx([0.0945312, 0.9054688], abs=1e-6)
    assert r["tasa_base"] == pytest.approx(0.3) and r["n_base"] == 10
    assert negocio.n_objetivo(50, 0.2) == 10 and negocio.n_objetivo(999, 0.2) == 200 and negocio.n_objetivo(326, 0.2) == 66
    conv = negocio.conversiones_esperadas(r["tasa"], r["wilson"], 10)
    assert conv["esperadas"] == pytest.approx(5.0) and conv["ic"] == pytest.approx([0.945312, 9.054688], abs=1e-5)


def test_el_desempate_de_puntajes_iguales_es_el_id_menor():
    puntajes = np.array([1.0, 1.0, 1.0, 0.0])
    r = negocio.tasa_en_grupo_objetivo(puntajes, np.array([30, 10, 20, 40]), np.array([0, 1, 0, 1]), 0.5, 0.95)
    assert r["ids_grupo"] == [10, 20]                                  # empate de tres: entran los de id menor
    assert r["n_aciertos"] == 1


def test_la_tasa_de_validacion_no_cambia_si_se_mutan_las_interacciones_de_prueba(tmp_path):
    if FALTANTES:
        pytest.skip(f"faltan: {FALTANTES}")
    cfg = _cfg(tmp_path, "negocio.campana.n_bootstrap=50")
    ctx = experimento._contexto(cfg)
    cargado = exportar.cargar_modelo(cfg["salida"]["modelos"], cfg["datos"]["carpeta"])
    jaipur = "jaipur_city"
    base = negocio.estimar_campana(cfg, ctx, cargado, jaipur)
    ctx2 = dict(ctx)
    mutada = ctx["inter"].copy()
    en_prueba = mutada["split"] == PRUEBA
    mutada.loc[en_prueba, "destino_id"] = (mutada.loc[en_prueba, "destino_id"] % 1000) + 1
    ctx2["inter"] = mutada
    despues = negocio.estimar_campana(cfg, ctx2, cargado, jaipur)
    assert despues["estimacion_validacion"] == base["estimacion_validacion"]
    assert despues["poblacion_objetivo"] == base["poblacion_objetivo"]
    assert despues["comprobacion_en_prueba"] != base["comprobacion_en_prueba"]          # esa SÍ usa prueba y está rotulada aparte
    assert "comprobación" in base["comprobacion_en_prueba"]["rotulo"].lower()


@real
def test_el_lugar_de_la_campana_es_el_de_menor_cociente(guardadas):
    cfg, ctx, g = guardadas
    eleccion = negocio.elegir_lugar(cfg, ctx, g)
    cocientes = {l: v["cociente"] for l, v in eleccion["lugares"].items()}
    assert eleccion["lugar"] == min(cocientes, key=lambda l: (cocientes[l], l)) == "jaipur_city"
    assert eleccion["lugares"]["jaipur_city"]["cuota_top5_red"] == pytest.approx(0.0, abs=0.01)             # semilla 0: ninguno
    assert eleccion["lugares"]["jaipur_city"]["cuota_top5_red_30_semillas"] == pytest.approx(0.05, abs=0.01)   # 30 semillas: 5 %
    assert eleccion["lugar_con_las_30_semillas"] == "jaipur_city"                                          # la misma elección
    assert eleccion["lugares"]["jaipur_city"]["cuota_demanda_train"] == pytest.approx(0.184, abs=0.002)
    assert eleccion["semilla_red"] == 0 and "validación" in eleccion["criterio"] and "prueba" in eleccion["criterio"]


# =============================================================================== D29: cinco usuarios
@real
def test_la_eleccion_de_los_cinco_usuarios_cumple_d29(tmp_path):
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    usuarios = pd.read_parquet(PROCESADOS / "usuarios.parquet")
    eleccion = negocio.elegir_cinco(ctx, usuarios)
    ids = [e["usuario_id"] for e in eleccion]
    assert len(ids) == len(set(ids)) == 5
    assert eleccion == negocio.elegir_cinco(ctx, usuarios)                                # determinista
    roles = {r for e in eleccion for r in e["roles"]}
    assert {"muchas_interacciones", "una_sola_interaccion", "sin_historial", "destino_de_prueba_frio"} <= roles
    combos = {usuarios.set_index("usuario_id").loc[i, "preferencias"] for i in ids}
    assert combos == set(usuarios["preferencias"])                                        # las 3 combinaciones
    n = ctx["inter"].groupby("usuario_id").size()
    por_id = {e["usuario_id"]: e for e in eleccion}
    maximo = int(n.max())
    assert any(int(n.get(i, 0)) == maximo for i in ids)
    assert any(int(n.get(i, 0)) == 1 for i in ids) and any(i not in n.index for i in ids)
    frio = [i for i in ids if "destino_de_prueba_frio" in por_id[i]["roles"]][0]
    pop = particion.popularidad_train(ctx["inter"], ctx["catalogo"])
    assert all(pop[d] == 0 for d in ctx["rel"][frio])


@real
def test_el_top5_de_la_red_de_los_cinco_usuarios_es_el_de_la_app(tmp_path):
    if not APP_USUARIOS.exists():
        pytest.skip("falta app/public/model/m3/usuarios.json")
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    cargado = exportar.cargar_modelo(cfg["salida"]["modelos"], cfg["datos"]["carpeta"])
    res = negocio.usuarios_ejemplo(cfg, ctx, cargado, _json(RESULTADOS / "summary.json"))
    app = {u["id"]: u for u in _json(APP_USUARIOS)["usuarios"]}
    assert len(res["usuarios"]) == 5
    for u in res["usuarios"]:
        esperado = app[str(u["usuario_id"])]["top_k"][:5]
        assert [t["destino_id"] for t in u["top5_red"]] == [int(x["destino_id"]) for x in esperado]
        assert [t["puntaje"] for t in u["top5_red"]] == pytest.approx([x["puntaje"] for x in esperado], abs=1e-9)
        hist = {int(h["destino_id"]) for h in app[str(u["usuario_id"])]["historial"]}
        assert {h["destino_id"] for h in u["historial"]} == hist                           # train ∪ validación, nunca prueba
        assert not ({t["destino_id"] for t in u["top5_red"]} & hist)
        assert 0.0 <= u["hechos"]["red"]["fraccion_tipo_empareja"] <= 1.0 and u["explicacion"]
    assert res["referencia"]["modelo"] == "mf_als" and "popularidad" in res["referencia"]["criterio"]


# =============================================================================== D30: H-M3-7..9
def test_inversion_de_h_m3_7():
    """H-M3-7 afirma «la red NO supera a la popularidad»: si la prueba de que la supera «cumple» → refutada; si «refuta» →
    confirmada; «indeterminada» → no concluyente."""
    assert negocio.veredicto_h7("cumple") == "refutada"
    assert negocio.veredicto_h7("refuta") == "confirmada"
    assert negocio.veredicto_h7("indeterminada") == "no concluyente"


def test_combinacion_de_h_m3_9_y_choque_con_el_enunciado_conjuntivo():
    assert negocio.veredicto_combinado(["cumple", "cumple"]) == "confirmada"
    assert negocio.veredicto_combinado(["cumple", "indeterminada"]) == "confirmada"        # regla de JJ-2: alguna cumple
    assert negocio.veredicto_combinado(["refuta", "refuta"]) == "refutada"
    assert negocio.veredicto_combinado(["refuta", "indeterminada"]) == "no concluyente"
    assert negocio.choca_con_conjuncion(["cumple", "indeterminada"]) is True               # «tanto … como …» no se cumple
    assert negocio.choca_con_conjuncion(["cumple", "cumple"]) is False
    assert negocio.choca_con_conjuncion(["refuta", "refuta"]) is False


def test_prueba_pareada_detecta_un_efecto_y_no_inventa_uno_nulo():
    rng = np.random.default_rng(0)
    con_efecto = 0.01 + rng.normal(0, 0.005, 200)
    r = negocio.prueba_pareada(con_efecto, make_rng(0, 1), n_permutaciones=2000, n_bootstrap=500, nivel=0.95)
    assert r["efecto"] == pytest.approx(con_efecto.mean()) and r["p_crudo"] < 0.01 and r["ic95"][0] > 0
    nulo = rng.normal(0, 0.005, 200)
    r0 = negocio.prueba_pareada(nulo, make_rng(0, 1), n_permutaciones=2000, n_bootstrap=500, nivel=0.95)
    assert r0["p_crudo"] > 0.05 and r0["ic95"][0] < 0 < r0["ic95"][1]
    # p mínimo = 1 / (1 + B) con B permutaciones (alternativa «mayor»)
    assert negocio.prueba_pareada(np.full(30, 1.0), make_rng(0, 1), n_permutaciones=999, n_bootstrap=50,
                                  nivel=0.95)["p_crudo"] == pytest.approx(1 / 1000)


def test_prueba_de_grupos_independientes_mayor_a_menor():
    rng = np.random.default_rng(1)
    pocas, muchas = rng.normal(0.0, 0.01, 60), rng.normal(0.02, 0.01, 90)
    r = negocio.prueba_grupos(pocas, muchas, make_rng(0, 2), n_permutaciones=2000, n_bootstrap=500, nivel=0.95)
    assert r["efecto"] == pytest.approx(muchas.mean() - pocas.mean()) and r["p_crudo"] < 0.01 and r["ic95"][0] > 0
    sin = negocio.prueba_grupos(rng.normal(0, 0.01, 60), rng.normal(0, 0.01, 90), make_rng(0, 2), n_permutaciones=2000,
                                n_bootstrap=500, nivel=0.95)
    assert sin["p_crudo"] > 0.05


def _nueva_h(id_: str) -> dict:
    return {"id": id_, "resultado": f"resultado {id_}", "veredicto": "confirmada", "evidencia": f"evidencia {id_}",
            "figura_o_tabla": f"figura {id_}", "criterio_aplicado": f"criterio {id_}"}


@real
def test_actualizar_hipotesis_no_toca_h_m3_1_a_6_ni_el_enunciado(tmp_path):
    copia = tmp_path / "h.json"
    copia.write_bytes((RESULTADOS / "eda" / "hipotesis.json").read_bytes())
    antes = _json(copia)
    negocio.actualizar_hipotesis_eda(copia, [_nueva_h("H-M3-7"), _nueva_h("H-M3-8"), _nueva_h("H-M3-9")])
    despues = _json(copia)
    assert despues[:6] == antes[:6]
    for a, d in zip(antes[6:], despues[6:]):
        assert (d["enunciado"], d["justificacion"]) == (a["enunciado"], a["justificacion"])
        # el archivo versionado ya puede traer la frase de una corrida anterior: lo prerregistrado es lo que va antes de ella
        assert d["evidencia_esperada"].startswith(a["evidencia_esperada"].split(negocio.MARCA_CRITERIO_JJ6)[0])
        assert d["evidencia_esperada"].count("Criterio aplicado en JJ-6") == 1
        assert d["evidencia_esperada"].endswith(f"Criterio aplicado en JJ-6 (D30): criterio {d['id']}")
        assert d["veredicto"] == "confirmada" and d["resultado"] == f"resultado {d['id']}"
    una_vez = copia.read_bytes()
    negocio.actualizar_hipotesis_eda(copia, [_nueva_h("H-M3-7"), _nueva_h("H-M3-8"), _nueva_h("H-M3-9")])
    assert copia.read_bytes() == una_vez                                                    # idempotente


def test_actualizar_hipotesis_rechaza_ids_fuera_de_h7_a_h9(tmp_path):
    copia = tmp_path / "h.json"
    copia.write_bytes((RESULTADOS / "eda" / "hipotesis.json").read_bytes())
    with pytest.raises(ValueError, match="H-M3-1"):
        negocio.actualizar_hipotesis_eda(copia, [_nueva_h("H-M3-1")])


def test_holm_sobre_la_familia_de_modelado():
    pruebas = [{"familia": "modelado", "p_crudo": 0.01}, {"familia": "complementaria", "p_crudo": 0.001},
               {"familia": "modelado", "p_crudo": 0.04}, {"familia": "modelado", "p_crudo": 0.02}]
    out = negocio.ajustar_familia(pruebas)
    assert [p["p_ajustado"] for p in out if p["familia"] == "modelado"] == pytest.approx([0.03, 0.04, 0.04])
    assert [p["p_ajustado"] for p in out if p["familia"] == "complementaria"] == [None]


# =============================================================================== guardas de consistencia y etapa completa
@real
def test_los_resultados_guardados_deben_ser_de_la_misma_particion(tmp_path):
    cfg = _cfg(tmp_path)
    resumen = _json(RESULTADOS / "summary.json")
    resumen["evidencia"]["particion_huella"] = "0" * 64
    ruta = tmp_path / "summary_malo.json"
    ruta.write_text(json.dumps(resumen), encoding="utf-8")
    ctx = experimento._contexto(cfg)
    with pytest.raises(ValueError, match="huella"):
        negocio.verificar_resultados_guardados(cfg, ctx, ruta)
    negocio.verificar_resultados_guardados(cfg, ctx, RESULTADOS / "summary.json")           # los reales pasan


@real
def test_las_recomendaciones_guardadas_deben_corresponder_a_la_particion(tmp_path):
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    rec = pd.read_parquet(RESULTADOS / "recomendaciones_prueba.parquet")
    malo = rec.copy()
    u = int(malo["usuario_id"].iloc[0])
    conocido = int(ctx["inter"][(ctx["inter"]["usuario_id"] == u) & (ctx["inter"]["split"] == TRAIN)]["destino_id"].iloc[0])
    malo.loc[malo.index[0], "destino_id"] = conocido                                         # recomienda algo del train del usuario
    ruta = tmp_path / "rec_malo.parquet"
    malo.to_parquet(ruta, index=False)
    with pytest.raises(ValueError, match="partición"):
        negocio.verificar_recomendaciones(rec_ruta=ruta, ctx=ctx)


@real
@pytest.mark.lento
def test_la_etapa_completa_es_determinista_y_no_toca_h1_a_h6(tmp_path):
    antes = _json(RESULTADOS / "eda" / "hipotesis.json")
    salidas = []
    for i in (1, 2):
        (tmp_path / f"c{i}").mkdir()
        cfg = _cfg(tmp_path / f"c{i}")
        assert negocio.main(cfg) == 0
        carpeta = Path(cfg["negocio"]["salida"]["carpeta"])
        nombres = [cfg["negocio"]["salida"][k] for k in
                   ("usuarios_nuevos", "concentracion", "campana", "usuarios_ejemplo", "hipotesis_modelado")]
        contenido = {}
        for n in nombres:
            d = _json(carpeta / n)
            d.pop("tiempo_s", None)
            assert {"evidencia", "nota", "config"} <= set(d), n
            contenido[n] = d
        salidas.append((contenido, _json(Path(cfg["negocio"]["hipotesis"]["archivo_eda"]))))
    assert salidas[0] == salidas[1]
    nuevas = salidas[0][1]
    assert nuevas[:6] == antes[:6]
    assert [h["veredicto"] for h in nuevas[6:]] != ["pendiente"] * 3
    assert all(h["veredicto"] in {"confirmada", "refutada", "no concluyente"} for h in nuevas[6:])


# =============================================================================== figuras (G3)
@real
def test_las_cinco_figuras_nuevas_se_generan_desde_los_json(tmp_path):
    from src.viz import figs_m3

    if not (RESULTADOS / "negocio").is_dir():
        pytest.skip("falta results/data/m3/negocio: corre `python run.py m3 --config configs/m3/negocio.yaml`")
    rutas = figs_m3.generar_negocio(RESULTADOS, tmp_path)
    assert {r.name for r in rutas} == {"metricas_k_m3.png", "concentracion_m3.png", "embeddings_2d_m3.png",
                                       "usuarios_nuevos_m3.png", "campana_m3.png"}
    for r in rutas:
        assert r.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and r.stat().st_size > 5000


def test_las_figuras_nuevas_no_leen_datos_crudos_ni_procesados():
    fuente = (RAIZ / "src" / "viz" / "figs_m3.py").read_text(encoding="utf-8")
    assert "data/raw" not in fuente and "data/processed" not in fuente and "read_parquet" not in fuente


def test_embeddings_2d_se_dibujan_con_las_coordenadas_del_json_sin_recalcular_t_sne():
    fuente = (RAIZ / "src" / "viz" / "figs_m3.py").read_text(encoding="utf-8")
    assert "TSNE" not in fuente and "sklearn" not in fuente


def test_los_nombres_de_las_salidas_de_las_figuras_son_los_de_la_config():
    """figs_m3 no lee la config del experimento para esto: sus constantes deben coincidir con negocio.salida de base.yaml."""
    from src.viz import figs_m3

    salida = load_config(CFG_BASE)["negocio"]["salida"]
    assert {k: salida[k] for k in figs_m3.ARCHIVOS_NEGOCIO} == figs_m3.ARCHIVOS_NEGOCIO
    assert figs_m3.CARPETA_NEGOCIO == "negocio" and salida["carpeta"] is None      # → <salida.carpeta>/negocio


def test_las_figuras_sin_resultados_de_negocio_dicen_que_comando_correr(tmp_path):
    from src.viz import figs_m3

    (tmp_path / "res").mkdir()
    (tmp_path / "res" / "metricas_por_k.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="negocio.yaml"):
        figs_m3.fig_concentracion(tmp_path / "res", tmp_path / "f")


# =============================================================================== 2.ª vuelta (correcciones tras las revisiones)
@pytest.fixture(scope="module")
def d27_d30(guardadas):
    """D27 y D30 calculados una vez (los usan las pruebas de la 2.ª vuelta)."""
    cfg, ctx, g = guardadas
    conc = negocio.concentracion(cfg, ctx, g)
    return conc, negocio.hipotesis_modelado(cfg, ctx, g, conc, negocio.cargar_config_eda(cfg))


def test_los_supuestos_de_la_campana_declaran_la_busqueda_de_hiperparametros():
    """Auditor H2: la validación influyó en la parada temprana Y en la búsqueda de hiperparámetros (20 ensayos por NDCG@5)."""
    texto = " ".join(negocio.supuestos_campana(1000, 5))
    assert "parada temprana" in texto and "búsqueda de hiperparámetros" in texto and "20 ensayos" in texto


def test_las_notas_declaran_la_busqueda_y_el_origen_del_efecto_minimo():
    """Auditor H3 y O3."""
    assert "búsqueda" in negocio.NOTA_BUSQUEDA_USUARIOS_NUEVOS and "validación" in negocio.NOTA_BUSQUEDA_USUARIOS_NUEVOS
    assert "nunca su prueba" in negocio.NOTA_BUSQUEDA_USUARIOS_NUEVOS and "segundo orden" in negocio.NOTA_BUSQUEDA_USUARIOS_NUEVOS
    nota = negocio.nota_efecto_minimo(0.003, 0.0029)
    assert "29-nov" in nota and "resultados de prueba de JJ-5" in nota
    assert "azar analítico" in nota and "criterio propio" in nota


@real
def test_la_nota_de_usuarios_nuevos_trae_la_declaracion_de_la_busqueda(tmp_path):
    cfg = _cfg(tmp_path)
    ctx = experimento._contexto(cfg)
    res = negocio.usuarios_nuevos(ctx, cfg, negocio.cargar_contenido_negocio(cfg, ctx))
    assert negocio.NOTA_BUSQUEDA_USUARIOS_NUEVOS in res["nota"]


def test_la_config_trae_las_semillas_del_predictivo():
    neg = load_config(CFG_BASE)["negocio"]
    assert isinstance(neg["azar"]["campana_predictivo"], int) and neg["azar"]["campana_predictivo"] not in (
        neg["azar"]["campana_bootstrap"], neg["azar"]["h7"], neg["azar"]["h8"], neg["azar"]["h9"])
    assert neg["campana"]["n_simulaciones_predictivo"] >= 10000
    assert neg["hipotesis"]["efecto_minimo_ndcg5_sensibilidad"] == 0.001


# ---- verificador §1: la semilla de la app por modelo y K -------------------------------------------------------------
@real
def test_semilla_app_es_la_semilla_0_y_coincide_con_el_parquet(guardadas, d27_d30):
    cfg, ctx, g = guardadas
    conc, _ = d27_d30
    rec = pd.read_parquet(RESULTADOS / "recomendaciones_prueba.parquet")
    lugar = ctx["destinos"].set_index("destino_id")["lugar"]
    prueba = ctx["inter"][ctx["inter"]["split"] == PRUEBA]["destino_id"].map(ctx["lugar_de"]).value_counts(normalize=True)
    train = ctx["inter"][ctx["inter"]["split"] == TRAIN]["destino_id"].map(ctx["lugar_de"]).value_counts(normalize=True)
    for m in ctx["modelos"]:
        for k in (1, 5):
            sa = conc["por_modelo"][m]["k"][str(k)]["semilla_app"]
            assert sa["semilla"] == 0
            x = rec[(rec["modelo"] == m) & (rec["semilla"] == 0) & (rec["rango"] <= k)]
            cuota = x["destino_id"].map(lugar).value_counts(normalize=True)
            for l in conc["lugares"]:
                d = sa["por_lugar"]["prueba"][l]
                assert d["cuota_recomendada"] == pytest.approx(float(cuota.get(l, 0.0)), abs=1e-12)
                assert d["sobrecarga"] == pytest.approx(float(cuota.get(l, 0.0)) / prueba[l], abs=1e-12)
                assert sa["por_lugar"]["train"][l]["sobrecarga"] == pytest.approx(float(cuota.get(l, 0.0)) / train[l], abs=1e-12)
            for h in conc["holguras_supuesto"]:
                esperados = [l for l in conc["lugares"] if float(cuota.get(l, 0.0)) / prueba[l] > h + 1e-12]
                assert sa["lugares_sobre_la_holgura"]["prueba"][str(h)] == esperados
            tops = {int(u): g_.sort_values("rango")["destino_id"].to_numpy() for u, g_ in x.groupby("usuario_id")}
            assert sa["gini"] == pytest.approx(metricas.gini_exposiciones(metricas.exposiciones(tops, ctx["catalogo"], k)))
    assert conc["por_modelo"]["red"]["k"]["5"]["semilla_app"]["por_lugar"]["prueba"]["jaipur_city"]["cuota_recomendada"] == 0.0


@real
def test_fraccion_de_semillas_con_algun_lugar_sobre_la_holgura(guardadas, d27_d30):
    cfg, ctx, g = guardadas
    conc, _ = d27_d30
    rec = pd.read_parquet(RESULTADOS / "recomendaciones_prueba.parquet")
    lugar = ctx["destinos"].set_index("destino_id")["lugar"]
    prueba = ctx["inter"][ctx["inter"]["split"] == PRUEBA]["destino_id"].map(ctx["lugar_de"]).value_counts(normalize=True)
    for k in (1, 5):
        x = rec[(rec["modelo"] == "red") & (rec["rango"] <= k)].copy()
        x["lugar"] = x["destino_id"].map(lugar)
        por_semilla = x.groupby("semilla")["lugar"].value_counts(normalize=True).unstack(fill_value=0.0)
        sobre = por_semilla.div(prueba[por_semilla.columns], axis=1)
        for h in conc["holguras_supuesto"]:
            esperado = float((sobre > h + 1e-12).any(axis=1).mean())
            obtenido = conc["por_modelo"]["red"]["k"][str(k)]["fraccion_semillas_algun_lugar_sobre_la_holgura"]["prueba"][str(h)]
            assert obtenido == pytest.approx(esperado, abs=1e-12), (k, h)


# ---- verificador §5: esperado condicional del acierto por lugar -------------------------------------------------------
def test_esperado_de_lugar_bajo_independencia_a_mano():
    """Listas que cubren {0, 1} y {2}: con cuotas de prueba [0,5; 0,3; 0,2] el esperado es 0,8 y 0,2."""
    codigos = np.array([[0, 0, 1], [2, 2, 2]])
    np.testing.assert_allclose(negocio.esperado_lugar_independiente(codigos, np.array([0.5, 0.3, 0.2])), [0.8, 0.2])


@real
def test_acierto_por_lugar_condicionado_trae_el_esperado_bajo_independencia(guardadas, d27_d30):
    cfg, ctx, g = guardadas
    conc, _ = d27_d30
    cond = conc["acierto_por_lugar_k3_segun_lugares_distintos"]["red"]
    for j in ("1", "2", "3"):
        assert {"linea_base_azar", "esperado_condicional_independencia"} <= set(cond[j])
        assert cond[j]["esperado_condicional_independencia"] == pytest.approx(int(j) / 5, abs=0.03)       # ≈ j/5
    total = conc["acierto_por_lugar_k3_esperado_total_independencia"]["red"]
    assert total["esperado"] == pytest.approx(0.2313, abs=5e-4)                                          # el verificador: 0,2313
    assert total["observado"] == pytest.approx(0.2308, abs=5e-4)
    assert "independiente" in conc["nota_lugares_distintos"]
    # cálculo independiente (pandas) del esperado total de la red
    rec = pd.read_parquet(RESULTADOS / "recomendaciones_prueba.parquet")
    lugar = ctx["destinos"].set_index("destino_id")["lugar"]
    cuota = ctx["inter"][ctx["inter"]["split"] == PRUEBA]["destino_id"].map(ctx["lugar_de"]).value_counts(normalize=True)
    x = rec[(rec["modelo"] == "red") & (rec["rango"] <= 3)].copy()
    x["lugar"] = x["destino_id"].map(lugar)
    por_lista = x.groupby(["semilla", "usuario_id"])["lugar"].agg(lambda s: sum(cuota[l] for l in set(s)))
    assert total["esperado"] == pytest.approx(float(por_lista.mean()), abs=1e-12)


# ---- verificador §3: intervalo predictivo de la campaña ---------------------------------------------------------------
def test_intervalo_predictivo_contra_la_beta_binomial_exacta():
    from scipy.stats import betabinom

    r = negocio.intervalo_predictivo(13, 66, 200, make_rng(0, 104), 200000, 0.95)
    exacta = betabinom(200, 13.5, 53.5)                                       # posterior de Jeffreys Beta(x + 1/2, n − x + 1/2)
    assert r["ic95"] == pytest.approx([exacta.ppf(0.025), exacta.ppf(0.975)], abs=1.0)
    assert r["media"] == pytest.approx(exacta.mean(), abs=0.2)
    assert negocio.intervalo_predictivo(13, 66, 200, make_rng(0, 104), 2000, 0.95) == \
        negocio.intervalo_predictivo(13, 66, 200, make_rng(0, 104), 2000, 0.95)       # semilla declarada → mismo resultado


def test_la_nota_de_la_campana_explica_por_que_no_se_usa_sigma_de_s():
    nota = negocio.nota_campana("criterio de prueba", 999, 200, 326, 0.2)
    assert "criterio de prueba" in nota and "σ(máx s)" in nota and "LUGAR" in nota and "predictivo" in nota


# ---- auditor H5: mutante M8 -------------------------------------------------------------------------------------------
class _ModeloFalso:
    catalogo = np.arange(1, 7)

    def __init__(self, S):
        self._S = S

    def puntuar(self, ids):
        return np.tile(self._S, (len(ids), 1)).astype(float)


@pytest.mark.parametrize("puntajes, destino_de_prueba", [
    ([10, 9, 100, 1, 1, 1], 4),      # el máximo del lugar A es el destino de VALIDACIÓN (1): excluir validación lo bajaría a 9
    ([9, 10, 100, 1, 1, 1], 2)])     # el máximo del lugar A es el destino de PRUEBA (2): excluir prueba lo bajaría a 9
def test_los_no_vistos_de_validacion_excluyen_solo_train(tmp_path, puntajes, destino_de_prueba):
    """D10: en validación solo se excluye train. Catálogo 1…6 (lugar A = 1, 2, 3; B = 4, 5, 6); 5 usuarios con train {3},
    validación {1} y prueba {``destino_de_prueba``}. El puntaje correcto del lugar A es 10 (el máximo entre los no vistos de
    train: incluye el destino de validación y el de prueba); si el código excluyera también validación o prueba daría 9."""
    cfg = _cfg(tmp_path, "negocio.campana.n_bootstrap=20", "negocio.campana.n_simulaciones_predictivo=2000",
               "negocio.campana.comprobacion_en_prueba=false")
    usuarios = np.arange(1, 6)
    filas = [(u, d, s) for u in usuarios for d, s in ((3, TRAIN), (1, VAL))]
    conocido = pd.DataFrame(filas, columns=["usuario_id", "destino_id", "split"])
    completo = pd.concat([conocido, pd.DataFrame([(u, destino_de_prueba, PRUEBA) for u in usuarios],
                                                 columns=["usuario_id", "destino_id", "split"])], ignore_index=True)
    cargado = type("C", (), {"modelo": _ModeloFalso(np.array(puntajes)), "inter": conocido,
                              "usuarios": pd.DataFrame({"usuario_id": usuarios, "preferencias": "x"})})()
    ctx = {"lugar_de": {i: ("A" if i <= 3 else "B") for i in range(1, 7)}, "inter": completo, "base_seed": 0}
    r = negocio.estimar_campana(cfg, ctx, cargado, "A")
    e = r["estimacion_validacion"]
    assert e["umbral_puntaje"] == 10.0
    assert e["n_aciertos"] == e["n_grupo"] == 1 and e["tasa"] == 1.0                      # todos tienen su validación en A
    assert "intervalo_predictivo" in e and "rotulo" in e["conversiones_esperadas"]
    assert "Wilson × N" in e["conversiones_esperadas"]["rotulo"]


# ---- verificador §4: H-M3-7 ------------------------------------------------------------------------------------------
def test_semillas_en_que_la_red_supera_a_la_popularidad_a_mano():
    assert negocio.semillas_que_superan([3, 2, 5], [1, 2, 4]) == {"mayor": 2, "iguales": 1, "menor": 0, "n": 3}


def test_error_estandar_de_la_diferencia_entre_semillas_a_mano():
    """d = [2, 0, 1]: media 1, desviación (ddof = 1) 1 → error estándar 1/√3."""
    assert negocio.error_estandar_diferencia([3, 2, 5], [1, 2, 4]) == pytest.approx(1 / math.sqrt(3))


def test_sensibilidad_de_h7_al_efecto_minimo_a_mano():
    prueba = {"p_ajustado": 0.499, "alternativa": "mayor", "efecto": {"valor": 0.00095, "ic95": [-0.00087, 0.00235]}}
    s = negocio.sensibilidad_h7(prueba, 0.05, [0.003, 0.001])
    assert s["0.003"] == {"veredicto_de_la_prueba": "refuta", "veredicto": "confirmada"}
    assert s["0.001"] == {"veredicto_de_la_prueba": "indeterminada", "veredicto": "no concluyente"}


@real
def test_h7_reporta_semillas_error_estandar_y_sensibilidad(d27_d30, guardadas):
    _, ctx, _ = guardadas
    _, mod = d27_d30
    h7 = mod["hipotesis"]["H-M3-7"]
    assert h7["semillas_red_supera_popularidad"]["mayor"] == 24 and h7["semillas_red_supera_popularidad"]["n"] == 30
    assert h7["error_estandar_de_la_diferencia"] > 0
    assert h7["sensibilidad_al_efecto_minimo"]["0.001"]["veredicto"] == "no concluyente"
    assert h7["sensibilidad_al_efecto_minimo"]["0.003"]["veredicto"] == "confirmada"
    assert "24 de 30" in h7["resultado"] and "0,001" in h7["resultado"] and "no concluyente" in h7["resultado"]
    assert negocio.nota_efecto_minimo(0.003, negocio._azar_global(ctx)["ndcg@5"]) in mod["nota"]


@real
def test_en_el_limite_no_se_aplica_a_h7_h8_h9(d27_d30):
    """[DECIDIDO, Juan José, 29-nov] la tolerancia de JJ-2 (0,005) no es menor que el efecto mínimo (0,003): la marca no informa y
    no se aplica a la familia «modelado». Ninguna prueba la lleva; una clave explícita dice que no aplica y por qué; ningún texto
    de H-M3-7..9 la menciona, y H-M3-7 sigue reportando la sensibilidad al efecto mínimo."""
    _, mod = d27_d30
    assert len(mod["pruebas"]) > 0
    for p in mod["pruebas"]:
        assert "en_el_limite" not in p["efecto"] and "en_el_limite_discrimina" not in p["efecto"]
    marca = mod["en_el_limite"]
    assert marca["aplica"] is False
    assert marca["tolerancia_limite"] == 0.005 and marca["efecto_minimo"] == 0.003 and marca["tolerancia_limite"] >= marca["efecto_minimo"]
    assert "H-M3-7" in marca["motivo"] and "H-M3-1" in marca["motivo"] and "no informa" in marca["motivo"]
    assert "tolerancia_limite" not in mod["parametros"]
    for i in ("H-M3-7", "H-M3-8", "H-M3-9"):
        assert "en_el_limite" not in mod["hipotesis"][i]["resultado"]
        assert "no discrimina" not in mod["hipotesis"][i]["resultado"]
    r7 = mod["hipotesis"]["H-M3-7"]["resultado"]
    assert "Sensibilidad al efecto mínimo" in r7 and "0,001" in r7 and "no concluyente" in r7


# =============================================================================== 3.ª vuelta (correcciones de calidad)
# ---- punto 1: validación temprana de K, fracciones y modelos ---------------------------------------------------------------
CONFIGS_INVALIDAS = [
    (["evaluacion.k=[1, 3]"], "evaluacion.k"),
    (["negocio.concentracion.k_destacados=[7]"], "k_destacados"),
    (["negocio.usuarios_ejemplo.k=11"], "usuarios_ejemplo.k"),
    (["negocio.campana.k_criterio=11"], "k_criterio"),
    (["negocio.concentracion.fracciones_top=[]"], "fracciones_top"),
    (["negocio.concentracion.fracciones_top=[1.5]"], "fracciones_top"),
    (["modelos=[red, popularidad]"], "modelos")]


@pytest.mark.parametrize("sets, clave", CONFIGS_INVALIDAS)
def test_validar_config_dice_que_clave_falta_o_no_vale(tmp_path, sets, clave):
    with pytest.raises(ValueError, match=clave):
        negocio.validar_config(_cfg(tmp_path, *sets))


@pytest.mark.parametrize("sets, clave", CONFIGS_INVALIDAS)
def test_main_valida_antes_de_leer_o_escribir_nada(tmp_path, monkeypatch, sets, clave):
    cfg = _cfg(tmp_path, *sets)

    def no_debe_leer(_cfg):
        raise AssertionError("leyó datos antes de validar la config")

    monkeypatch.setattr(experimento, "_contexto", no_debe_leer)
    antes = Path(cfg["negocio"]["hipotesis"]["archivo_eda"]).read_bytes()
    with pytest.raises(ValueError, match=clave):
        negocio.main(cfg)
    assert not Path(cfg["negocio"]["salida"]["carpeta"]).exists()                 # nada escrito
    assert Path(cfg["negocio"]["hipotesis"]["archivo_eda"]).read_bytes() == antes


@pytest.mark.parametrize("sets, clave", CONFIGS_INVALIDAS)
def test_experimento_main_valida_el_negocio_antes_de_correr_el_arnes(tmp_path, monkeypatch, sets, clave):
    """revisor-calidad, 2.ª pasada: con base.yaml (experimento + negocio) una config inválida para el negocio debe fallar ANTES
    de que el arnés escriba results/ y models/ (salidas a medias)."""
    cfg = _cfg(tmp_path, "experimento.ejecutar=true", *sets)
    llamadas = []
    monkeypatch.setattr(experimento, "_correr_experimento", lambda c: llamadas.append(c) or 0)
    with pytest.raises(ValueError, match=clave):
        experimento.main(cfg)
    assert llamadas == []                                                          # el arnés no corrió


def test_el_resumen_usa_la_primera_fraccion_de_la_config_no_el_orden_del_json():
    """revisor-calidad, 2.ª pasada: la fracción del resumen sale de fracciones_top[0], no de la primera clave de ``cortes``."""
    cfg = {"negocio": {"concentracion": {"fracciones_top": [0.1, 0.01], "k_destacados": [5]}}}
    r = lambda m: {"media": m, "desviacion": 0.0, "mejor": m, "peor": m, "n": 1}
    nuevos = {"repeticiones": 1, "n_usuarios": 1, "k": [5], "azar_analitico": {"acierto@5": 0.005},
              "error_muestral_binomial": {"acierto@5": 0.01}, "estrategias": {}}
    bk = {"cobertura": r(0.1), "gini": r(0.9), "cuota_top": {"0.01": r(0.2), "0.1": r(0.7)}}
    conc = {"cortes": {"0.01": {}, "0.1": {}}, "por_modelo": {"red": {"k": {"5": bk}}}}
    camp = {"lugar": "x", "estimacion_validacion": {"tasa": 0.2, "ic_wilson": [0.1, 0.3], "tasa_base": 0.2,
                                                    "conversiones_esperadas": {"esperadas": 1.0},
                                                    "conversiones_grupo_al_azar": {"esperadas": 1.0}}}
    lineas = negocio._lineas_resumen(cfg, nuevos, conc, camp, {"usuarios": []}, {"hipotesis": {}})
    fila_red = next(linea for linea in lineas if linea.strip().startswith("red"))
    assert fila_red.strip().endswith("0.700")                                     # 0,1 (primera de la config), no 0,01


def test_con_otras_fracciones_la_config_es_valida_y_el_resumen_las_usa(tmp_path):
    """Generalizado: fracciones_top = [0,05] es válida y el resumen impreso usa la primera fracción y los K de la config."""
    cfg = _cfg(tmp_path, "negocio.concentracion.fracciones_top=[0.05]", "negocio.concentracion.k_destacados=[3, 5]")
    negocio.validar_config(cfg)
    resumen = lambda m: {"media": m, "desviacion": 0.01, "mejor": m, "peor": m, "n": 2}
    nuevos = {"repeticiones": 2, "n_usuarios": 10, "k": [1, 3, 5], "azar_analitico": {"acierto@5": 0.005},
              "error_muestral_binomial": {"acierto@5": 0.02},
              "estrategias": {"red": {"acierto@5": resumen(0.01), "ndcg@5": resumen(0.004)}}}
    bk = {"cobertura": resumen(0.1), "gini": resumen(0.9), "cuota_top": {"0.05": resumen(0.4)}}
    conc = {"cortes": {"0.05": {}}, "por_modelo": {"red": {"k": {"3": bk, "5": bk}}}}
    camp = {"lugar": "L", "estimacion_validacion": {"tasa": 0.2, "ic_wilson": [0.1, 0.3], "tasa_base": 0.1,
                                                    "conversiones_esperadas": {"esperadas": 4.0},
                                                    "conversiones_grupo_al_azar": {"esperadas": 2.0}}}
    ejemplos = {"usuarios": [{"usuario_id": 1}]}
    modelado = {"hipotesis": {"H-M3-7": {"veredicto": "confirmada"}}}
    texto = "\n".join(negocio._lineas_resumen(cfg, nuevos, conc, camp, ejemplos, modelado))
    assert "acierto@5" in texto and "K = 3" in texto and "K = 5" in texto and "5 %" in texto and "acierto@10" not in texto


def test_un_error_al_armar_el_resumen_no_deja_json_a_medias(tmp_path, monkeypatch):
    """El resumen se arma ANTES de escribir: si falla, ningún archivo de salida queda escrito ni H-M3-7..9 reescritas."""
    from types import SimpleNamespace

    cfg = _cfg(tmp_path)
    ctx = {"evidencia": {"huella": "x"}, "catalogo": np.arange(4)}
    monkeypatch.setattr(experimento, "_contexto", lambda c: ctx)
    monkeypatch.setattr(negocio, "verificar_resultados_guardados", lambda c, x: {"modelos": {}})
    monkeypatch.setattr(negocio, "evaluar_guardadas", lambda c, x: {"lugares": ["A", "B"]})
    monkeypatch.setattr(negocio, "cargar_contenido_negocio", lambda c, x: {})
    monkeypatch.setattr(negocio, "usuarios_nuevos", lambda *a, **k: {"tiempo_s": 0.0})
    monkeypatch.setattr(negocio, "concentracion", lambda *a, **k: {"tiempo_s": 0.0})
    monkeypatch.setattr(exportar, "cargar_modelo", lambda *a, **k: SimpleNamespace(meta={"semilla": 0}))
    monkeypatch.setattr(negocio, "elegir_lugar", lambda *a, **k: {"lugar": "L", "semilla_red": 0, "criterio": "c"})
    monkeypatch.setattr(negocio, "estimar_campana", lambda *a, **k: {
        "poblacion_objetivo": {"n_usuarios": 10, "n_grupo": 2},
        "estimacion_validacion": {"n_usuarios_validacion": 5, "n_grupo": 1, "n_aciertos": 1, "n_aciertos_base": 2}})
    monkeypatch.setattr(negocio, "usuarios_ejemplo", lambda *a, **k: {"tiempo_s": 0.0})
    monkeypatch.setattr(negocio, "hipotesis_modelado", lambda *a, **k: {"hipotesis": {}, "tiempo_s": 0.0})

    def falla(*a, **k):
        raise KeyError("ndcg@10 (resumen)")

    monkeypatch.setattr(negocio, "_lineas_resumen", falla)
    antes = Path(cfg["negocio"]["hipotesis"]["archivo_eda"]).read_bytes()
    with pytest.raises(KeyError, match="resumen"):
        negocio.main(cfg)
    assert not Path(cfg["negocio"]["salida"]["carpeta"]).exists()
    assert Path(cfg["negocio"]["hipotesis"]["archivo_eda"]).read_bytes() == antes


# ---- punto 2: cifras a mano en los textos ---------------------------------------------------------------------------------
def test_los_textos_no_traen_cifras_de_los_datos_escritas_a_mano():
    fuentes = {"negocio.py": (RAIZ / "src" / "m3_recomendacion" / "negocio.py").read_text(encoding="utf-8"),
               "figs_m3.py": (RAIZ / "src" / "viz" / "figs_m3.py").read_text(encoding="utf-8")}
    prohibidas = ("606 usuarios", "606 ", "999 usuarios", "1 000 ids", "N = 200", "326 usuarios", "1 066 interacciones",
                  "5 clases frente a 1 000", "/ 1 000", "1 000 destinos", "141 sin")
    for nombre, texto in fuentes.items():
        assert [p for p in prohibidas if p in texto] == [], nombre


def test_los_textos_de_la_campana_usan_los_conteos_recibidos():
    nota = negocio.nota_campana("criterio", n_poblacion=50, n_objetivo=10, n_validacion=30, fraccion=0.25)
    assert "25 % de los 50 usuarios" in nota and "N = 10" in nota and "30 usuarios de VALIDACIÓN" in nota
    assert "999" not in nota and "326" not in nota and "N = 200" not in nota
    supuestos = " ".join(negocio.supuestos_campana(30, 3))
    assert "los 30 ids son 3 lugares" in supuestos and "1 000" not in supuestos
    assert "los 1 000 ids son 5 lugares" in " ".join(negocio.supuestos_campana(1000, 5))
    assert "parada temprana" in supuestos and "búsqueda de hiperparámetros" in supuestos


def test_la_nota_del_efecto_minimo_usa_el_minimo_y_el_azar_recibidos():
    nota = negocio.nota_efecto_minimo(0.003, 0.0029541)
    assert "0,003" in nota and "0,0030" in nota and "29-nov" in nota and "resultados de prueba de JJ-5" in nota
    assert "0,005" in negocio.nota_efecto_minimo(0.005, 0.0049) and "0,0049" in negocio.nota_efecto_minimo(0.005, 0.0049)


@real
def test_los_textos_con_datos_reales_dicen_lo_de_siempre(d27_d30):
    conc, mod = d27_d30
    assert "esos 606 usuarios" in conc["nota"]
    assert "1 066 interacciones de train" in mod["hipotesis"]["H-M3-7"]["resultado"]
    assert "5 clases frente a 1 000" in mod["hipotesis"]["H-M3-8"]["resultado"]
    assert "las 30 semillas" in mod["nota"]
    assert negocio.nota_efecto_minimo(0.003, 0.0029540) in mod["nota"]


def test_las_figuras_toman_las_cifras_del_json(tmp_path):
    """figs_m3 no escribe «606», «1 000» ni «20 %» a mano: salen de concentracion.json y campana.json."""
    import json as _json

    from src.viz import figs_m3

    if not (RESULTADOS / "negocio").is_dir():
        pytest.skip("falta results/data/m3/negocio")
    res = tmp_path / "res"
    (res / "negocio").mkdir(parents=True)
    for n in ("metricas_por_k.json", "embeddings_2d.json"):
        (res / n).write_bytes((RESULTADOS / n).read_bytes())
    for n in ("concentracion.json", "usuarios_nuevos.json", "campana.json"):
        d = _json.loads((RESULTADOS / "negocio" / n).read_text(encoding="utf-8"))
        if n == "concentracion.json":
            d["n_destinos"] = 777
            d["demanda_observada"]["prueba"]["n_usuarios"] = 555
        (res / "negocio" / n).write_text(_json.dumps(d), encoding="utf-8")
    textos = []
    original = figs_m3._pie
    figs_m3._pie = lambda fig, texto, y=-0.02: (textos.append(texto), original(fig, texto, y))[1]
    try:
        figs_m3.fig_concentracion(res, tmp_path / "f")
        figs_m3.fig_usuarios_nuevos(res, tmp_path / "f")
    finally:
        figs_m3._pie = original
    unidos = " ".join(textos)
    assert "555 usuarios de prueba" in unidos and "777 destinos" in unidos and "606" not in unidos and "1 000" not in unidos


# ---- punto 3: casos borde ----------------------------------------------------------------------------------------------
def test_wilson_sin_usuarios_es_un_error_claro():
    with pytest.raises(ValueError, match="n debe ser >= 1"):
        negocio.wilson(0, 0)


def test_sobrecarga_con_cuota_observada_cero_es_un_error_claro():
    with pytest.raises(ValueError, match="cuota observada de un lugar es 0"):
        negocio.sobrecarga(np.array([0.5, 0.5]), np.array([1.0, 0.0]))


def test_elegir_lugar_con_demanda_de_train_cero_es_un_error_claro():
    """Decisión: un lugar sin ninguna interacción de train no tiene cociente (cuota recomendada / 0); no se elige en silencio con
    ∞: error que nombra el lugar."""
    cfg = load_config(CFG_NEGOCIO)
    inter = pd.DataFrame({"usuario_id": [1, 2], "destino_id": [1, 1], "split": [TRAIN, TRAIN]})
    ctx = {"inter": inter, "lugar_de": {1: "A", 2: "B"}, "base_seed": 0}
    g = {"por": {("red", 0): {"lugar_top": np.array([[0, 1, 0, 1, 0]])}}, "semillas": [0], "lugares": ["A", "B"]}
    with pytest.raises(ValueError, match="lugar B.*train"):
        negocio.elegir_lugar(cfg, ctx, g)


def test_tasa_en_grupo_objetivo_sin_usuarios_es_un_error_claro():
    with pytest.raises(ValueError, match="sin usuarios"):
        negocio.tasa_en_grupo_objetivo(np.array([]), np.array([], dtype=int), np.array([]), 0.2, 0.95)


def test_prueba_pareada_con_diferencias_todas_cero_da_p_uno_e_ic_cero():
    """Documentado: sin ninguna diferencia no hay evidencia; efecto 0, p = 1 (todas las réplicas empatan) e IC [0, 0]."""
    r = negocio.prueba_pareada(np.zeros(20), make_rng(0, 1), n_permutaciones=500, n_bootstrap=100, nivel=0.95)
    assert r["efecto"] == 0.0 and r["p_crudo"] == 1.0 and r["ic95"] == [0.0, 0.0] and r["n"] == 20


def test_prueba_pareada_con_un_solo_usuario_y_sin_usuarios():
    """Con un usuario el p sale de los dos signos posibles (≈ 1/2) y el IC es el propio valor; sin usuarios, error claro."""
    r = negocio.prueba_pareada(np.array([0.25]), make_rng(0, 1), n_permutaciones=999, n_bootstrap=100, nivel=0.95)
    assert r["n"] == 1 and r["efecto"] == 0.25 and r["ic95"] == [0.25, 0.25] and 0.4 < r["p_crudo"] < 0.6
    with pytest.raises(ValueError, match="sin usuarios"):
        negocio.prueba_pareada(np.array([]), make_rng(0, 1), n_permutaciones=10, n_bootstrap=10, nivel=0.95)
    with pytest.raises(ValueError, match="sin usuarios"):
        negocio.prueba_grupos(np.array([]), np.array([1.0]), make_rng(0, 1), n_permutaciones=10, n_bootstrap=10, nivel=0.95)


def test_pertenencia_top_con_todo_empatado_reparte_los_cupos_por_igual():
    """Documentado: con conteos todos iguales el corte cae en un solo grupo de g = n destinos y cada uno pesa c/g = k/n."""
    t = negocio.pertenencia_top(np.array([2, 2, 2, 2]), 0.5)
    assert (t["n_top"], t["conteo_corte"], t["g"], t["c"]) == (2, 2, 4, 2)
    np.testing.assert_allclose(t["pesos"], [0.5, 0.5, 0.5, 0.5])
    assert negocio.cuota_top(np.array([4, 0, 0, 0]), t["pesos"]) == pytest.approx(0.5)


def test_explicar_sin_historial_ni_destino_de_prueba():
    h = {"fraccion_tipo_empareja_catalogo": 0.4, "fraccion_tipo_empareja": 1.0, "lugares_distintos": 1,
         "destinos_de_lugares_del_historial": 0, "repite_lugares_del_historial": False}
    texto = negocio._explicar(19, h, frozenset({"Beach", "Historical"}), None, {"destino": "no aplica", "lugar": "no aplica"}, 0)
    assert "historial vacío" in texto and "Sin destino de prueba" in texto and "40 %" in texto


def test_explicar_con_un_top5_vacio_no_se_cae():
    """Un usuario que ya vio todo el catálogo no tiene top-5: la explicación lo dice en vez de fallar con TypeError."""
    h = negocio._hechos([], frozenset({"Beach"}), pd.DataFrame(columns=["destino_id", "nombre", "tipo", "lugar", "origen"]),
                        pd.DataFrame({"tipo": ["Beach"], "lugar": ["L"]}, index=pd.Index([1], name="destino_id")), 1.0)
    assert h["fraccion_tipo_empareja"] is None and h["lugares_distintos"] == 0
    assert "sin destinos recomendables" in negocio._explicar(1, h, frozenset({"Beach"}), None, {"destino": "no aplica", "lugar": "no aplica"}, 0)


# ---- punto 4: elegir_cinco con un rol sin candidatos --------------------------------------------------------------------
def _ctx_y_usuarios(n_por_usuario: dict) -> tuple[dict, pd.DataFrame]:
    filas = [(u, 1 + k, TRAIN) for u, n in n_por_usuario.items() for k in range(n)]
    inter = pd.DataFrame(filas, columns=["usuario_id", "destino_id", "split"])
    usuarios = pd.DataFrame({"usuario_id": list(n_por_usuario), "preferencias": ["A"] * len(n_por_usuario)})
    return {"inter": inter, "catalogo": np.arange(1, 9), "rel": {}}, usuarios


def test_elegir_cinco_nombra_el_rol_sin_candidatos():
    ctx, usuarios = _ctx_y_usuarios({1: 3, 2: 4, 3: 5})                       # nadie con una sola interacción
    with pytest.raises(ValueError, match="una_sola_interaccion"):
        negocio.elegir_cinco(ctx, usuarios)
    ctx, usuarios = _ctx_y_usuarios({1: 1, 2: 4, 3: 5})                       # hay una sola, pero nadie sin historial
    with pytest.raises(ValueError, match="sin_historial"):
        negocio.elegir_cinco(ctx, usuarios)


# ---- punto 5: grupos y umbral de la config -----------------------------------------------------------------------------------
def test_prueba_grupos_usa_los_nombres_de_grupo_del_arnes():
    r = negocio.prueba_grupos(np.array([0.0, 0.1]), np.array([0.2, 0.3, 0.4]), make_rng(0, 1), 100, 50, 0.95)
    assert list(r["n_por_grupo"]) == list(experimento.GRUPOS) and r["n_por_grupo"] == {"pocas": 2, "muchas": 3}


def test_las_clases_de_actividad_salen_del_umbral_de_la_config(tmp_path):
    """Con umbral_pocas_max = 1 las clases son «0 (sin historial)», «1» y «2 o más»; con 2 (el de siempre), «1–2» y «3 o más»."""
    assert negocio.clases_de_actividad(2) == ("0 (sin historial)", "1–2", "3 o más")
    assert negocio.clases_de_actividad(1) == ("0 (sin historial)", "1", "2 o más")
    cfg = _cfg(tmp_path, "negocio.campana.n_bootstrap=20", "negocio.campana.n_simulaciones_predictivo=2000",
               "negocio.campana.comprobacion_en_prueba=false", "evaluacion.umbral_pocas_max=1")
    usuarios = np.arange(1, 6)
    conocido = pd.DataFrame([(u, d, s) for u in usuarios for d, s in ((3, TRAIN), (1, VAL))],
                            columns=["usuario_id", "destino_id", "split"])
    cargado = type("C", (), {"modelo": _ModeloFalso(np.array([10, 9, 100, 1, 1, 1])), "inter": conocido,
                              "usuarios": pd.DataFrame({"usuario_id": usuarios, "preferencias": "x"})})()
    ctx = {"lugar_de": {i: ("A" if i <= 3 else "B") for i in range(1, 7)}, "inter": conocido, "base_seed": 0}
    r = negocio.estimar_campana(cfg, ctx, cargado, "A")
    assert list(r["poblacion_objetivo"]["por_interacciones_conocidas"]) == ["2 o más"]


# ---- punto 6: nombres, duplicados y claves sin uso -----------------------------------------------------------------------------
def test_el_resumen_de_minimo_y_maximo_conserva_las_claves_de_los_json():
    assert negocio._resumen_min_max([1.0, 2.0, 4.0]) == metricas.resumir_concentracion([1.0, 2.0, 4.0])
    assert set(negocio._resumen_min_max([1.0, 2.0])) == {"media", "desviacion", "minimo", "maximo", "n"}
    assert not hasattr(negocio, "_resumen_conc")


def test_predictivos_campana_reutiliza_la_simulacion_de_intervalo_predictivo():
    """Una sola función simula (``_simular_predictivo``): la usan el intervalo suelto y el predictivo del grupo objetivo."""
    from unittest import mock

    with mock.patch.object(negocio, "_simular_predictivo", wraps=negocio._simular_predictivo) as espia:
        negocio.predictivos_campana(13, 66, 57, 326, 200, make_rng(0, 104), 300, 0.95)
        negocio.intervalo_predictivo(13, 66, 200, make_rng(0, 104), 300, 0.95)
    assert espia.call_count == 2


def test_k_destacados_se_lee_y_se_valida():
    assert "k_destacados" in (RAIZ / "src" / "m3_recomendacion" / "negocio.py").read_text(encoding="utf-8")


# ---- punto 7: detalles -----------------------------------------------------------------------------------------------------------
def test_escribir_no_modifica_el_diccionario_recibido(tmp_path):
    cfg = _cfg(tmp_path)
    contenido = {"a": 1, "tiempo_s": 2.5}
    ruta = negocio._escribir(cfg, {"evidencia": {"x": 1}}, "campana", contenido)
    assert contenido == {"a": 1, "tiempo_s": 2.5}
    escrito = _json(ruta)
    assert list(escrito)[-1] == "tiempo_s" and escrito["tiempo_s"] == 2.5 and escrito["a"] == 1


def test_hipotesis_modelado_recibe_la_config_de_eda_en_vez_de_releerla():
    import inspect

    assert "eda_cfg" in inspect.signature(negocio.hipotesis_modelado).parameters
    cuerpo = inspect.getsource(negocio.hipotesis_modelado)
    assert "load_config" not in cuerpo


def test_experimento_main_no_tiene_la_condicion_inutil():
    fuente = inspect_source = (RAIZ / "src" / "m3_recomendacion" / "experimento.py").read_text(encoding="utf-8")
    assert "codigo == 0" not in fuente


# =============================================================================== 4.ª vuelta (verificador, 2.ª pasada)
def _referencia_anidada(x, n, x0, n0, N, n_sim, run_id=104):
    """Cálculo explícito del modelo anidado: p1 ~ Beta(x + 1/2, n − x + 1/2); p_resto ~ Beta((x0 − x) + 1/2, (n0 − n) − (x0 − x) + 1/2),
    independientes; p0 = (n·p1 + (n0 − n)·p_resto)/n0; Y1 ~ Bin(N, p1), Y0 ~ Bin(N, p0) (mismo orden de consumo del azar)."""
    rng = make_rng(0, run_id)
    p1 = rng.beta(x + 0.5, n - x + 0.5, size=n_sim)
    y1 = rng.binomial(N, p1)
    p_resto = rng.beta((x0 - x) + 0.5, (n0 - n) - (x0 - x) + 0.5, size=n_sim)
    p0 = (n * p1 + (n0 - n) * p_resto) / n0
    return p1, p0, y1, rng.binomial(N, p0)


def test_el_predictivo_de_las_incrementales_modela_el_anidamiento():
    """Los 66 usuarios del grupo objetivo están DENTRO de los 326 de la tasa base (sus 13 aciertos están entre los 57)."""
    r = negocio.predictivos_campana(13, 66, 57, 326, 200, make_rng(0, 104), 3000, 0.95)
    p1, p0, y1, y0 = _referencia_anidada(13, 66, 57, 326, 200, 3000)
    assert r["grupo_objetivo"]["media"] == pytest.approx(float(y1.mean()))
    assert r["grupo_azar"]["media"] == pytest.approx(float(y0.mean()))
    assert r["incrementales"]["media"] == pytest.approx(float((y1 - y0).mean()))
    assert r["incrementales"]["valor_esperado_de_la_diferencia"]["media"] == pytest.approx(float((200 * (p1 - p0)).mean()))
    assert "anidad" in r["posterior"]


def test_predictivo_anidado_contra_lo_obtenido_por_el_verificador():
    r = negocio.predictivos_campana(13, 66, 57, 326, 200, make_rng(0, 104), 200000, 0.95)
    inc = r["incrementales"]
    assert inc["desviacion"] == pytest.approx(11.6, rel=0.05)                              # el verificador: sd 11,6
    assert inc["ic95"] == pytest.approx([-17, 29], abs=3)                                  # ≈ [−17; +29]
    assert inc["valor_esperado_de_la_diferencia"]["ic95"] == pytest.approx([-11, 23], abs=3)     # ≈ [−11; +23]
    # con dos posteriores independientes la sd sería ≈ 13,2: el anidamiento (el grupo al azar contiene al objetivo) la baja
    assert inc["desviacion"] < 12.5
    assert inc["valor_esperado_de_la_diferencia"]["ic95"][0] < 0 < inc["valor_esperado_de_la_diferencia"]["ic95"][1]


def test_los_predictivos_por_separado_no_cambian_salvo_el_grupo_al_azar_por_el_anidamiento():
    """El grupo objetivo usa el mismo azar y las mismas cifras que antes ([20; 64], media 40,39). El grupo al azar pasa de la posterior
    Beta(57,5; 269,5) a la mezcla p0 = (66·p1 + 260·p_resto)/326: casi igual ([22; 49] ± 3)."""
    r = negocio.predictivos_campana(13, 66, 57, 326, 200, make_rng(0, 104), 100000, 0.95)
    assert r["grupo_objetivo"]["media"] == pytest.approx(40.38778, abs=1e-5) and r["grupo_objetivo"]["ic95"] == [20.0, 64.0]
    assert r["grupo_azar"]["ic95"] == pytest.approx([22, 49], abs=3)
    assert r["grupo_azar"]["media"] == pytest.approx(35.2, abs=0.6)


def test_el_predictivo_anidado_rechaza_conteos_incoherentes():
    with pytest.raises(ValueError, match="anidad"):
        negocio.predictivos_campana(13, 66, 10, 326, 200, make_rng(0, 104), 100, 0.95)        # más aciertos en el grupo que en la base
    with pytest.raises(ValueError, match="anidad"):
        negocio.predictivos_campana(13, 66, 57, 50, 200, make_rng(0, 104), 100, 0.95)         # grupo más grande que la base
    with pytest.raises(ValueError, match="anidad"):
        negocio.predictivos_campana(13, 66, 300, 326, 200, make_rng(0, 104), 100, 0.95)       # más aciertos en el resto que usuarios


def test_la_nota_de_la_campana_declara_el_anidamiento():
    nota = negocio.nota_campana("criterio", 999, 200, 326, 0.2, 200, n_grupo_validacion=66, aciertos_grupo=13, aciertos_base=57)
    assert "anidados" in nota and "los 66 usuarios del grupo objetivo están dentro de los 326" in nota
    assert "13 aciertos están entre los 57" in nota and "unos 40 usuarios" in nota and "segundo orden no modelado" in nota
    assert "dos posteriores independientes" not in nota


def test_la_config_trae_las_semillas_y_parametros_del_ic_condicionado(tmp_path):
    neg = load_config(CFG_BASE)["negocio"]
    assert isinstance(neg["azar"]["lugar_condicionado"], int)
    assert neg["azar"]["lugar_condicionado"] not in (neg["azar"]["campana_bootstrap"], neg["azar"]["campana_predictivo"],
                                                    neg["azar"]["h7"], neg["azar"]["h8"], neg["azar"]["h9"])
    assert neg["concentracion"]["n_bootstrap"] >= 1000 and neg["concentracion"]["nivel_ic"] == 0.95
    cfg = _cfg(tmp_path)
    del cfg["negocio"]["azar"]["lugar_condicionado"]
    with pytest.raises(ValueError, match="lugar_condicionado"):
        negocio.validar_config(cfg)


@real
def test_la_holgura_1_se_declara_por_construccion(d27_d30):
    """Cuotas recomendadas y observadas suman 1: el mayor cociente es >= 1, así que con holgura 1,0 «algún lugar sobre la holgura»
    vale 1 siempre (salvo repartos idénticos). Se declara en la nota y en cada bloque; las cifras no cambian."""
    conc, _ = d27_d30
    assert "por construcción" in conc["nota"] and "holgura 1,0" in conc["nota"]
    for m, b in conc["por_modelo"].items():
        for k, bk in b["k"].items():
            assert bk["por_construccion"]["holguras"] == ["1.0"] and "por construcción" in bk["por_construccion"]["motivo"]
            for base in ("prueba", "train"):
                assert bk["fraccion_semillas_algun_lugar_sobre_la_holgura"][base]["1.0"] == 1.0, (m, k, base)


@real
def test_el_acierto_condicionado_trae_el_ic_de_observado_menos_esperado(d27_d30):
    conc, _ = d27_d30
    total = conc["acierto_por_lugar_k3_esperado_total_independencia"]
    ref = {"red": [-0.0098, 0.0091], "mf_als": [-0.010, 0.015], "aleatorio": [-0.007, 0.007]}        # los del verificador
    for m, esperado in ref.items():
        lo, hi = total[m]["ic95_diferencia"]
        assert lo < total[m]["diferencia"] < hi, m
        assert [lo, hi] == pytest.approx(esperado, abs=0.004), m
        assert total[m]["n_bootstrap"] >= 1000 and "usuarios" in total[m]["metodo_ic"]
    assert total["popularidad"]["ic95_diferencia"][0] < total["popularidad"]["ic95_diferencia"][1]


@real
def test_el_ic_condicionado_es_determinista_y_es_un_bootstrap_por_usuarios(guardadas, d27_d30):
    cfg, ctx, g = guardadas
    conc, _ = d27_d30
    otra = negocio.concentracion(cfg, ctx, g)
    assert otra["acierto_por_lugar_k3_esperado_total_independencia"] == conc["acierto_por_lugar_k3_esperado_total_independencia"]
    # independiente: bootstrap por usuarios de (observado − esperado) promediado sobre las semillas, con la semilla de la config
    rec = pd.read_parquet(RESULTADOS / "recomendaciones_prueba.parquet")
    lugar = ctx["destinos"].set_index("destino_id")["lugar"]
    cuota = ctx["inter"][ctx["inter"]["split"] == PRUEBA]["destino_id"].map(ctx["lugar_de"]).value_counts(normalize=True)
    x = rec[(rec["modelo"] == "red") & (rec["rango"] <= 3)].copy()
    x["lugar"] = x["destino_id"].map(lugar)
    esperado = x.groupby(["semilla", "usuario_id"])["lugar"].agg(lambda s: sum(cuota[l] for l in set(s)))
    objetivo = ctx["destinos"].set_index("destino_id")["lugar"]
    obs = pd.Series({(s, u): float(objetivo[list(ctx["rel"][int(u)])[0]] in set(g_["lugar"]))
                     for (s, u), g_ in x.groupby(["semilla", "usuario_id"])})
    obs.index.names = ["semilla", "usuario_id"]
    d = (obs - esperado).groupby(level="usuario_id").mean().sort_index().to_numpy()
    n_boot = cfg["negocio"]["concentracion"]["n_bootstrap"]
    rng = make_rng(ctx["base_seed"], cfg["negocio"]["azar"]["lugar_condicionado"])
    # la red es el 4.º modelo en el orden de la config: se descartan los sorteos de los tres anteriores
    for _ in range(ctx["modelos"].index("red")):
        rng.integers(0, len(d), size=(n_boot, len(d)))
    ic = negocio.ic_bootstrap_media(d, rng, n_boot, cfg["negocio"]["concentracion"]["nivel_ic"])
    assert conc["acierto_por_lugar_k3_esperado_total_independencia"]["red"]["ic95_diferencia"] == pytest.approx(ic, abs=1e-12)


@real
def test_el_texto_de_h_m3_8_compara_cada_celda_con_el_esperado_condicional(d27_d30):
    conc, mod = d27_d30
    texto = mod["hipotesis"]["H-M3-8"]["resultado"]
    for j, v in conc["acierto_por_lugar_k3_segun_lugares_distintos"]["red"].items():
        assert f"{j} lugar(es): acierto por lugar {negocio._c(v['acierto_por_lugar'])}" in texto
        assert f"esperado si el lugar de prueba fuera independiente de la lista {negocio._c(v['esperado_condicional_independencia'])}" in texto
        assert f"azar incondicional {negocio._c(v['linea_base_azar'])}" in texto
    assert "independiente" in texto and "IC 95 %" in texto
