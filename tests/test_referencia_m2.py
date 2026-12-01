"""Pruebas del modelo de referencia de M2 (JO-4; docs/spec/partes/jose.md §3.3, D1–D6).

Con características SINTÉTICAS pequeñas (una caché escrita en la prueba): rápidas y sin la caché real. La última prueba usa
la caché real y se omite si no existe.

Dónde podría colarse una fuga y qué prueba la descarta:
  F1 el escalador usa validación o prueba      -> test_escalador_solo_con_train
  F2 C se elige mirando la prueba              -> test_c_se_elige_solo_con_validacion, test_alterar_prueba_no_cambia_c
  F3 el modelo final se reajusta con validación -> test_modelo_final_solo_con_train
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.preprocessing import StandardScaler

from src.comun import cli
from src.m2_conduccion import duplicados, experimento, referencia

RAIZ = Path(__file__).resolve().parents[1]
CFG_REAL = RAIZ / "configs" / "m2" / "referencia.yaml"
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
D = 6


def _cfg_base() -> dict:
    return yaml.safe_load(CFG_REAL.read_text(encoding="utf-8"))


def _proyecto(tmp_path: Path, n_por_clase: int = 30, semilla: int = 0) -> dict:
    """Carpeta procesada sintética (archivos de bytes, índice con split) + caché de características válida; devuelve la config."""
    rng = np.random.default_rng(semilla)
    cfg = _cfg_base()
    carpeta = tmp_path / "procesado"
    filas, z = [], []
    centros = rng.normal(0, 2.0, size=(len(CLASES), D))
    n = 0
    for c, clase in enumerate(CLASES):
        for i in range(n_por_clase):
            n += 1
            archivo = f"imagenes/{clase}/m2_{n:05d}.jpg"
            ruta = carpeta / archivo
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(f"imagen {n}".encode())
            split = "train" if i % 10 < 6 else ("validacion" if i % 10 < 8 else "prueba")
            filas.append({"id": f"m2_{n:05d}", "archivo": archivo, "clase": clase, "grupo_duplicado": f"g_{n:05d}",
                          "split": split, "ancho": 4, "alto": 4})
            z.append(centros[c] + rng.normal(0, 1.5, size=D))
    pd.DataFrame(filas).to_csv(carpeta / "indice.csv", index=False)
    z = np.asarray(z, dtype=np.float32)
    car = cfg["caracteristicas"]
    huella = duplicados.huella_imagenes(carpeta, [f["archivo"] for f in filas])
    cache = tmp_path / "cache" / "caracteristicas.npz"
    duplicados.guardar_cache(cache, [f["id"] for f in filas], z, car["sha256_pesos"], huella, red=car["red"],
                             media=car["media"], desviacion=car["desviacion"])
    cache.with_name(cache.name + ".tiempos.json").write_text(json.dumps(
        {"tiempo_caracteristicas_s": 12.5, "tiempo_total_s": 13.0, "dispositivo": "cpu", "huella_imagenes": huella,
         "sha256_pesos": car["sha256_pesos"]}), encoding="utf-8")
    car["cache"] = str(cache)
    cfg["entrada"]["carpeta"] = str(carpeta)
    cfg["entrada"]["procesado"] = None
    cfg["entrada"]["resumen_particion"] = None
    cfg["salida"].update({"summary": str(tmp_path / "res" / "summary.json"), "carpeta": str(tmp_path / "res" / "referencia"),
                          "modelo": str(tmp_path / "models" / "logistica.npz")})
    cfg["busqueda"]["rejilla_c"] = [1.0e-4, 1.0e-2, 1.0, 1.0e2]
    return cfg


def sin_tiempo(filas: list[dict]) -> list[dict]:
    """Filas de la búsqueda sin el tiempo (que cambia entre corridas) para compararlas."""
    return [{k: v for k, v in f.items() if k != "tiempo_s"} for f in filas]


def _datos(tmp_path: Path, **kw) -> tuple[dict, referencia.Datos]:
    cfg = _proyecto(tmp_path, **kw)
    return cfg, referencia.cargar_datos(cfg)


# ------------------------------------------------------------------------------------------------ config
def test_config_real_valida():
    cfg = _cfg_base()
    assert cfg["etapa"] == "referencia"
    rejilla = cfg["busqueda"]["rejilla_c"]
    assert all(isinstance(c, float) for c in rejilla) and len(rejilla) == 10          # D3: 10 valores
    assert rejilla == sorted(rejilla) and rejilla[0] == 1e-7 and rejilla[-1] == 1e2
    particion = yaml.safe_load((RAIZ / "configs" / "m2" / "particion.yaml").read_text(encoding="utf-8"))
    assert cfg["caracteristicas"] == particion["caracteristicas"]                       # D1: misma red, pesos y normalización


# ------------------------------------------------------------------------------------------------ datos alineados
def test_cargar_datos_alinea_ids_y_splits(tmp_path):
    cfg, d = _datos(tmp_path)
    assert d.x.shape == (150, D) and d.clases == CLASES
    assert set(d.split) == {"train", "validacion", "prueba"}
    esperado = pd.read_csv(Path(cfg["entrada"]["carpeta"]) / "indice.csv")
    assert d.ids.tolist() == esperado["id"].tolist()
    assert [d.clases[i] for i in d.y] == esperado["clase"].tolist()
    assert d.desde_cache and d.tiempo_extraccion_s == 12.5


def test_falla_si_un_split_esta_vacio(tmp_path):
    cfg = _proyecto(tmp_path)
    ruta = Path(cfg["entrada"]["carpeta"]) / "indice.csv"
    df = pd.read_csv(ruta)
    df.loc[df["split"] == "prueba", "split"] = "train"
    df.to_csv(ruta, index=False)
    with pytest.raises(ValueError, match="prueba"):
        referencia.cargar_datos(cfg)


def test_falla_si_una_fila_no_tiene_split(tmp_path):
    cfg = _proyecto(tmp_path)
    ruta = Path(cfg["entrada"]["carpeta"]) / "indice.csv"
    df = pd.read_csv(ruta)
    df.loc[0, "split"] = ""        # una fila sin split: indice incompleto
    df.to_csv(ruta, index=False)
    with pytest.raises(ValueError, match="split"):
        referencia.cargar_datos(cfg)


def test_alinear_por_id_aunque_cambie_el_orden():
    indice = pd.DataFrame({"id": ["b", "a", "c"], "clase": ["x", "y", "x"], "split": ["train", "validacion", "prueba"]})
    z = np.array([[1.0], [2.0], [3.0]], dtype=np.float32)      # z de a, b, c
    x, y, split = referencia.alinear(indice, ["a", "b", "c"], z, ["x", "y"])
    assert x.ravel().tolist() == [2.0, 1.0, 3.0] and y.tolist() == [0, 1, 0] and split.tolist() == ["train", "validacion", "prueba"]
    with pytest.raises(ValueError, match="ids"):
        referencia.alinear(indice, ["a", "b"], z[:2], ["x", "y"])
    with pytest.raises(ValueError, match="ids"):               # misma cantidad pero otros ids: caché de otro índice
        referencia.alinear(indice, ["a", "b", "z"], z, ["x", "y"])
    with pytest.raises(ValueError, match="ids"):               # ids repetidos
        referencia.alinear(indice, ["a", "a", "c"], z, ["x", "y"])
    with pytest.raises(ValueError, match="clases"):
        referencia.alinear(indice, ["a", "b", "c"], z, ["x"])


def test_falla_si_un_split_tiene_nombre_desconocido(tmp_path):
    cfg = _proyecto(tmp_path)
    ruta = Path(cfg["entrada"]["carpeta"]) / "indice.csv"
    df = pd.read_csv(ruta)
    df.loc[0, "split"] = "test"
    df.to_csv(ruta, index=False)
    with pytest.raises(ValueError, match="test"):
        referencia.cargar_datos(cfg)


# ------------------------------------------------------------------------------------------------ D2: escalador
def test_escalador_solo_con_train(tmp_path):
    _, d = _datos(tmp_path)
    tr = d.split == "train"
    media, escala = referencia.ajustar_escalador(d.x[tr])
    x2 = d.x.copy()
    x2[~tr] = x2[~tr] * 100 + 50                   # cambiar validación y prueba no toca el escalador
    media2, escala2 = referencia.ajustar_escalador(x2[tr])
    np.testing.assert_array_equal(media, media2)
    np.testing.assert_array_equal(escala, escala2)
    ref = StandardScaler().fit(d.x[tr])
    np.testing.assert_allclose(media, ref.mean_)
    np.testing.assert_allclose(escala, ref.scale_)


def test_entrenar_no_depende_de_valores_de_validacion_en_el_escalador(tmp_path):
    cfg, d = _datos(tmp_path)
    r1 = referencia.entrenar_y_evaluar(d, cfg)
    d2 = copy.copy(d)
    x2 = d.x.copy()
    x2[d.split == "prueba"] += 5.0                  # solo la prueba cambia
    d2.x = x2
    r2 = referencia.entrenar_y_evaluar(d2, cfg)
    np.testing.assert_array_equal(r1["media"], r2["media"])
    np.testing.assert_array_equal(r1["escala"], r2["escala"])
    np.testing.assert_array_equal(r1["coef"], r2["coef"])      # F3: el modelo final no vio la prueba


# ------------------------------------------------------------------------------------------------ D3: elegir C
def test_c_se_elige_solo_con_validacion(tmp_path):
    cfg, d = _datos(tmp_path)
    tr, va = d.split == "train", d.split == "validacion"
    media, escala = referencia.ajustar_escalador(d.x[tr])
    c, filas = referencia.elegir_c((d.x[tr] - media) / escala, d.y[tr], (d.x[va] - media) / escala, d.y[va],
                                   cfg["busqueda"]["rejilla_c"], cfg["modelo"], len(CLASES))
    assert [f["c"] for f in filas] == cfg["busqueda"]["rejilla_c"]
    mejor = max(f["f1_macro_validacion"] for f in filas)
    assert c == min(f["c"] for f in filas if f["f1_macro_validacion"] == mejor)
    for f in filas:
        assert {"c", "f1_macro_validacion", "exactitud_validacion", "iteraciones", "convergio", "tiempo_s"} <= set(f)


def test_alterar_prueba_no_cambia_c(tmp_path):
    cfg, d = _datos(tmp_path)
    r1 = referencia.entrenar_y_evaluar(d, cfg)
    d2 = copy.copy(d)
    y2 = d.y.copy()
    pr = d.split == "prueba"
    y2[pr] = (y2[pr] + 1) % len(CLASES)             # etiquetas de prueba revueltas
    d2.y = y2
    r2 = referencia.entrenar_y_evaluar(d2, cfg)
    assert r1["c_elegido"] == r2["c_elegido"]
    assert sin_tiempo(r1["busqueda"]) == sin_tiempo(r2["busqueda"])
    assert r1["metricas"]["exactitud"] != r2["metricas"]["exactitud"]


def test_empate_elige_c_menor():
    filas = [{"c": 1.0, "f1_macro_validacion": 0.5}, {"c": 0.01, "f1_macro_validacion": 0.5},
             {"c": 100.0, "f1_macro_validacion": 0.4}]
    assert referencia.mejor_c(filas) == 0.01
    assert referencia.mejor_c(filas[::-1]) == 0.01            # no depende del orden de la rejilla


def test_en_borde():
    rejilla = [1.0e-4, 1.0e-2, 1.0, 1.0e2]
    assert referencia.en_borde(1.0e-4, rejilla) and referencia.en_borde(1.0e2, rejilla)      # extremos
    assert not referencia.en_borde(1.0e-2, rejilla) and not referencia.en_borde(1.0, rejilla)  # interior
    assert referencia.en_borde(1.0, [1.0])                                                   # rejilla de un solo valor


def test_c_en_borde_se_escribe_en_las_salidas(tmp_path):
    cfg = _proyecto(tmp_path)
    referencia.main(cfg)
    busq = json.loads((Path(cfg["salida"]["carpeta"]) / "busqueda.json").read_text(encoding="utf-8"))
    s = json.loads(Path(cfg["salida"]["summary"]).read_text(encoding="utf-8"))["logistica"]["parametros_elegidos"]
    esperado = referencia.en_borde(busq["c_elegido"], cfg["busqueda"]["rejilla_c"])
    assert busq["c_en_borde"] is esperado and s["c_en_borde"] is esperado
    cfg["busqueda"]["rejilla_c"] = [busq["c_elegido"]]            # rejilla de un valor: siempre en el borde
    referencia.main(cfg)
    s = json.loads(Path(cfg["salida"]["summary"]).read_text(encoding="utf-8"))["logistica"]["parametros_elegidos"]
    assert s["c_en_borde"] is True


def test_clase_ausente_en_train_falla_antes_de_buscar(tmp_path, monkeypatch):
    cfg, d = _datos(tmp_path)
    tr = d.split == "train"
    y = d.y.copy()
    y[tr & (y == 4)] = 3                                          # «turning» desaparece de train
    d.y = y
    monkeypatch.setattr(referencia, "elegir_c", lambda *a, **k: pytest.fail("no debía buscar C"))
    with pytest.raises(ValueError, match="turning"):
        referencia.entrenar_y_evaluar(d, cfg)


def test_columna_constante_en_train_tiene_escala_1(tmp_path):
    _, d = _datos(tmp_path)
    tr = d.split == "train"
    x = d.x.copy()
    x[:, 2] = 7.0
    media, escala = referencia.ajustar_escalador(x[tr])
    assert escala[2] == 1.0 and media[2] == 7.0
    assert np.isfinite((x - media) / escala).all()
    np.testing.assert_allclose(escala[[0, 1]], StandardScaler().fit(x[tr]).scale_[[0, 1]])


def test_modelo_final_solo_con_train(tmp_path):
    cfg, d = _datos(tmp_path)
    r = referencia.entrenar_y_evaluar(d, cfg)
    tr = d.split == "train"
    xs = StandardScaler().fit_transform(d.x[tr])
    ref = LogisticRegression(C=r["c_elegido"], max_iter=cfg["modelo"]["max_iter"]).fit(xs, d.y[tr])
    np.testing.assert_allclose(r["coef"], ref.coef_, atol=1e-6)
    np.testing.assert_allclose(r["intercepto"], ref.intercept_, atol=1e-6)


# ------------------------------------------------------------------------------------------------ D4: métricas
def test_metricas_iguales_a_sklearn_y_matriz_con_orden():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 5, 200)
    p = np.where(rng.random(200) < 0.7, y, rng.integers(0, 5, 200))
    m = referencia.metricas(y, p, CLASES)
    assert m["exactitud"] == pytest.approx(accuracy_score(y, p))
    assert m["f1_macro"] == pytest.approx(f1_score(y, p, average="macro"))
    assert m["precision_macro"] == pytest.approx(precision_score(y, p, average="macro"))
    assert m["sensibilidad_macro"] == pytest.approx(recall_score(y, p, average="macro"))
    for k, c in enumerate(CLASES):
        assert m["por_clase"][c]["f1"] == pytest.approx(f1_score(y, p, average=None)[k])
        assert m["por_clase"][c]["precision"] == pytest.approx(precision_score(y, p, average=None)[k])
        assert m["por_clase"][c]["sensibilidad"] == pytest.approx(recall_score(y, p, average=None)[k])
    assert m["matriz_confusion"] == confusion_matrix(y, p, labels=range(5)).tolist()
    assert m["orden_clases"] == CLASES and m["matriz_confusion_ejes"] == "filas = verdad, columnas = predicción"
    assert sum(map(sum, m["matriz_confusion"])) == 200


def test_matriz_con_clase_ausente_conserva_forma():
    m = referencia.metricas(np.array([0, 0, 1]), np.array([0, 1, 1]), CLASES)
    assert len(m["matriz_confusion"]) == 5 and all(len(f) == 5 for f in m["matriz_confusion"])
    assert m["por_clase"]["turning"]["f1"] == 0.0


# ------------------------------------------------------------------------------------------------ D5: parámetros
def test_n_parametros_es_kd_mas_k(tmp_path):
    cfg, d = _datos(tmp_path)
    r = referencia.entrenar_y_evaluar(d, cfg)
    assert r["n_parametros"] == len(CLASES) * D + len(CLASES)
    assert referencia.contar_entrenables(np.zeros((5, 512)), np.zeros(5)) == 5 * 512 + 5


def test_parametros_congelados_resnet18_sin_fc():
    n = referencia.contar_congelados("resnet18")
    assert n == 11_176_512            # resnet18 (11 689 512) menos fc (512 × 1000 + 1000), sin internet (weights=None)
    with pytest.raises(ValueError, match="red"):
        referencia.contar_congelados("otra")


# ------------------------------------------------------------------------------------------------ D6: salidas
def test_summary_conserva_otros_modelos_y_esquema(tmp_path):
    cfg, d = _datos(tmp_path)
    resumen = Path(cfg["salida"]["summary"])
    resumen.parent.mkdir(parents=True)
    resumen.write_text(json.dumps({"cnn_propia": {"n_parametros": 7}}), encoding="utf-8")
    assert referencia.main(cfg) == 0
    s = json.loads(resumen.read_text(encoding="utf-8"))
    assert s["cnn_propia"] == {"n_parametros": 7}
    m = s["logistica"]
    for nombre in ("exactitud", "f1_macro", "precision_macro", "sensibilidad_macro"):
        assert set(m["metricas"][nombre]) == {"media", "desviacion", "mejor", "peor"}
        assert m["metricas"][nombre]["desviacion"] == 0.0
        assert m["metricas"][nombre]["media"] == m["metricas"][nombre]["mejor"] == m["metricas"][nombre]["peor"]
    assert m["n_parametros"] == 5 * D + 5 and m["n_parametros_congelados"] == 11_176_512
    assert m["n_configuraciones_busqueda"] == len(cfg["busqueda"]["rejilla_c"]) and m["n_corridas"] == 1
    assert m["device"] == "cpu" and "nota_determinismo" in m
    t = m["tiempo"]
    assert t["extraccion_caracteristicas_s"] == 12.5
    assert m["tiempo_total_s"] == pytest.approx(t["busqueda_s"] + t["ajuste_final_s"] + t["extraccion_caracteristicas_s"])
    assert m["parametros_elegidos"]["c"] in cfg["busqueda"]["rejilla_c"] and m["parametros_elegidos"]["solver"] == "lbfgs"
    ev = m["evidencia"]
    assert set(ev) == {"huella_particion", "sha256_imagenes", "sha256_pesos", "sha256_indice"}
    assert all(isinstance(v, str) and len(v) == 64 for v in ev.values())


def test_summary_se_actualiza_sin_duplicar(tmp_path):
    cfg, _ = _datos(tmp_path)
    referencia.main(cfg)
    referencia.main(cfg)
    s = json.loads(Path(cfg["salida"]["summary"]).read_text(encoding="utf-8"))
    assert list(s) == ["logistica"]


def test_salidas_de_la_carpeta(tmp_path):
    cfg, d = _datos(tmp_path)
    referencia.main(cfg)
    carpeta = Path(cfg["salida"]["carpeta"])
    busq = json.loads((carpeta / "busqueda.json").read_text(encoding="utf-8"))
    assert [f["c"] for f in busq["configuraciones"]] == cfg["busqueda"]["rejilla_c"] and "c_elegido" in busq
    met = json.loads((carpeta / "metricas_prueba.json").read_text(encoding="utf-8"))
    assert met["n_prueba"] == int((d.split == "prueba").sum()) and "matriz_confusion" in met
    pred = pd.read_csv(carpeta / "predicciones_prueba.csv")
    assert list(pred.columns) == ["id", "clase", "prediccion"] + [f"p_{c}" for c in CLASES]
    assert pred["id"].tolist() == sorted(d.ids[d.split == "prueba"].tolist())
    np.testing.assert_allclose(pred[[f"p_{c}" for c in CLASES]].sum(axis=1), 1.0, atol=1e-5)
    assert (pred["prediccion"] == pred[[f"p_{c}" for c in CLASES]].idxmax(axis=1).str[2:]).all()


def test_npz_reproduce_las_probabilidades(tmp_path):
    cfg, d = _datos(tmp_path)
    referencia.main(cfg)
    with np.load(cfg["salida"]["modelo"], allow_pickle=False) as m:       # sin pickle
        assert set(m.files) == {"coef", "intercepto", "media", "escala", "clases", "c"}
        pr = d.split == "prueba"
        z = ((d.x[pr] - m["media"]) / m["escala"]) @ m["coef"].T + m["intercepto"]
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        assert m["clases"].tolist() == CLASES
    pred = pd.read_csv(Path(cfg["salida"]["carpeta"]) / "predicciones_prueba.csv").set_index("id")
    np.testing.assert_allclose(pred.loc[d.ids[pr], [f"p_{c}" for c in CLASES]].to_numpy(), p, atol=1e-5)


def test_determinismo(tmp_path):
    cfg, d = _datos(tmp_path)
    r1 = referencia.entrenar_y_evaluar(d, cfg)
    r2 = referencia.entrenar_y_evaluar(d, cfg)
    for k in ("coef", "intercepto", "media", "escala"):
        np.testing.assert_array_equal(r1[k], r2[k])
    assert r1["c_elegido"] == r2["c_elegido"] and r1["metricas"] == r2["metricas"]


def test_evidencia_contrasta_huella_de_particion(tmp_path):
    cfg, _ = _datos(tmp_path)
    resumen = tmp_path / "resumen.json"
    resumen.write_text(json.dumps({"huella_particion": "0" * 64}), encoding="utf-8")
    cfg["entrada"]["resumen_particion"] = str(resumen)
    with pytest.raises(ValueError, match="huella"):
        referencia.main(cfg)


# ------------------------------------------------------------------------------------------------ despacho y CLI
def test_experimento_despacha_por_etapa(tmp_path):
    with pytest.raises(ValueError, match="etapa"):
        experimento.main({"etapa": "inexistente"})
    with pytest.raises(ValueError, match="etapa"):
        experimento.main({})
    cfg = _proyecto(tmp_path)
    assert experimento.main(cfg) == 0


def test_cli_con_config_temporal_y_set(tmp_path):
    cfg = _proyecto(tmp_path)
    ruta = tmp_path / "ref.yaml"
    ruta.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    codigo = cli.main(["m2", "--config", str(ruta), "--set", "busqueda.rejilla_c=[0.01, 1.0]", "--set", "modelo.max_iter=500"])
    assert codigo == 0
    s = json.loads(Path(cfg["salida"]["summary"]).read_text(encoding="utf-8"))
    assert s["logistica"]["n_configuraciones_busqueda"] == 2
    assert s["logistica"]["parametros_elegidos"]["max_iter"] == 500


# ------------------------------------------------------------------------------------------------ caché real
@pytest.mark.lento
def test_con_la_cache_real(tmp_path):
    cfg = _cfg_base()
    if not Path(cfg["caracteristicas"]["cache"]).is_file() or not (RAIZ / cfg["entrada"]["carpeta"] / "indice.csv").is_file():
        pytest.skip("no hay caché de características ni índice real")
    cfg["salida"].update({"summary": str(tmp_path / "summary.json"), "carpeta": str(tmp_path / "ref"),
                          "modelo": str(tmp_path / "logistica.npz")})
    assert referencia.main(cfg) == 0
    s = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))["logistica"]
    assert s["n_parametros"] == 5 * 512 + 5 and s["n_configuraciones_busqueda"] == 10
    assert 0.2 < s["metricas"]["exactitud"]["media"] <= 1.0


# ------------------------------------------------------------------------------------------------ validar_splits (compartida con JO-5)
SPLITS = {"train": "train", "validacion": "validacion", "prueba": "prueba"}


def test_validar_splits_acepta_los_tres_splits():
    referencia.validar_splits(np.array(["train", "validacion", "prueba", "train"]), SPLITS)


def test_validar_splits_falla_si_un_split_esta_vacio():
    with pytest.raises(ValueError, match=r"el split 'prueba' está vacío"):
        referencia.validar_splits(np.array(["train", "validacion", "train"]), SPLITS)


def test_validar_splits_falla_con_un_split_fuera_de_los_esperados():
    with pytest.raises(ValueError, match=r"fuera de .*'otro'"):
        referencia.validar_splits(np.array(["train", "validacion", "prueba", "otro"]), SPLITS)
