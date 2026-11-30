"""JO-6 (M2): 30 semillas de las dos redes (docs/spec/partes/jose.md §3.3, D11-D16). Imágenes de 32×32, CPU, sin red.

Cubre: (a) un JSON por semilla y estadísticas del summary comprobadas a mano; (b) reanudación (D16); (c) la prueba solo evalúa;
(d) solo se guardan los pesos del run_id final; (e) el summary conserva las otras claves; (f) reproducibilidad con la misma
semilla; más el despacho de la etapa, la lectura de ``n_configuraciones_busqueda`` desde los archivos y el formato de las predicciones.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
import torchvision
from PIL import Image

from src.comun import config
from src.m2_conduccion import entrenamiento, experimento, referencia, semillas

RAIZ = Path(__file__).resolve().parents[1]
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
LADO = 32


def _json(ruta: Path) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def _cfg(tmp_path: Path, familia: str = "cnn_propia", n_corridas: int = 3, n_por_clase: int = 12) -> dict:
    """Config real de semillas (hereda de la búsqueda) apuntando a un proyecto diminuto en ``tmp_path``."""
    rng = np.random.default_rng(0)
    cfg = config.load_config(RAIZ / "configs" / "m2" / f"semillas_{familia}.yaml")
    carpeta = tmp_path / "procesado"
    filas, n = [], 0
    for c, clase in enumerate(CLASES):
        for i in range(n_por_clase):
            n += 1
            archivo = f"imagenes/{clase}/m2_{n:05d}.jpg"
            (carpeta / archivo).parent.mkdir(parents=True, exist_ok=True)
            pix = np.clip(rng.normal(60 + 35 * c, 25, size=(LADO, LADO, 3)), 0, 255).astype(np.uint8)
            Image.fromarray(pix).save(carpeta / archivo, quality=90)
            split = "train" if i < 8 else ("validacion" if i < 10 else "prueba")
            filas.append({"id": f"m2_{n:05d}", "archivo": archivo, "clase": clase, "grupo_duplicado": f"g_{n:05d}",
                          "split": split, "ancho": LADO, "alto": LADO})
    pd.DataFrame(filas).to_csv(carpeta / "indice.csv", index=False)
    cfg["entrada"].update(carpeta=str(carpeta), procesado=None, resumen_particion=None, tamano=LADO)
    cfg["device"] = "cpu"
    cfg["entrenamiento"].update(epocas_max=2, paciencia=1, amp=False)
    cfg["semillas"]["n_corridas"] = n_corridas
    if familia == "cnn_propia":
        cfg["hiperparametros"].update(bloques=2, ancho_base=4, aumento="suave")
    else:
        cfg["hiperparametros"].update(descongelar="layer4", aumento="ninguno")
        pesos = tmp_path / "pesos.pth"
        torch.manual_seed(0)
        torch.save(torchvision.models.resnet18(weights=None).state_dict(), pesos)
        cfg["modelo"]["pesos"] = str(pesos)
        cfg["modelo"]["sha256_pesos"] = hashlib.sha256(pesos.read_bytes()).hexdigest()
    hpo, ronda1 = tmp_path / "hpo.json", tmp_path / "ronda1.json"
    hpo.write_text(json.dumps({familia: {"n_configuraciones_busqueda": 15 if familia == "cnn_propia" else 10, "tiempo_total_s": 100.0}}), encoding="utf-8")
    ronda1.write_text(json.dumps({familia: {"n_configuraciones_busqueda": 15, "tiempo_total_s": 50.0}, "nota": "x"}), encoding="utf-8")
    cfg["busqueda_previa"] = {"hpo": str(hpo), "rondas_anteriores": [{"archivo": str(ronda1), "clave": familia}] if familia == "cnn_propia" else []}
    cfg["salida"].update(carpeta=str(tmp_path / "res"), summary=str(tmp_path / "res" / "summary.json"), modelo=str(tmp_path / "modelos" / f"{familia}.pt"))
    return cfg


@pytest.fixture
def contador(monkeypatch):
    """Cuenta las llamadas a ``entrenamiento.entrenar`` (cada corrida entrenada es una)."""
    llamadas = []
    original = entrenamiento.entrenar

    def _contar(*args, **kwargs):
        llamadas.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(entrenamiento, "entrenar", _contar)
    return llamadas


def _semillas_json(cfg: dict) -> list[dict]:
    carpeta = Path(cfg["salida"]["carpeta"]) / "semillas"
    return [_json(carpeta / f"{cfg['familia']}_seed{k}.json") for k in range(cfg["semillas"]["n_corridas"])]


# ------------------------------------------------------------------------------------------------ (a) JSON y summary
def test_escribe_un_json_por_semilla_y_el_summary_agrega_a_mano(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=3)
    assert experimento.main(cfg) == 0
    js = _semillas_json(cfg)
    assert [j["run_id"] for j in js] == [0, 1, 2]
    assert [j["semilla"] for j in js] == [2026, 2027, 2028]                        # base_seed + run_id (D12)
    for j in js:
        assert {"metricas_prueba", "metricas_validacion", "epoca_parada", "epocas_corridas", "device", "dispositivo",
                "tiempo_s", "memoria_max_cuda_mb", "huella", "evidencia", "hiperparametros"} <= set(j)
        assert 1 <= j["epoca_parada"] <= j["epocas_corridas"] <= 2
        m = j["metricas_prueba"]
        assert np.array(m["matriz_confusion"]).sum() == m["n_prueba"] == 10 and set(m["por_clase"]) == set(CLASES)
    resumen = _json(cfg["salida"]["summary"])[cfg["familia"]]
    assert resumen["n_corridas"] == 3
    for nombre in ("exactitud", "f1_macro", "precision_macro", "sensibilidad_macro"):
        x = np.array([j["metricas_prueba"][nombre] for j in js])
        m = resumen["metricas"][nombre]
        assert m["media"] == pytest.approx(x.mean()) and m["desviacion"] == pytest.approx(x.std(ddof=1))
        assert m["mejor"] == x.max() and m["peor"] == x.min()
    for clase in CLASES:
        x = np.array([j["metricas_prueba"]["por_clase"][clase]["sensibilidad"] for j in js])
        assert resumen["metricas_por_clase"][clase]["sensibilidad"]["media"] == pytest.approx(x.mean())
    assert resumen["n_configuraciones_busqueda"] == 30                              # 15 + 15 leídos de los archivos
    t = resumen["tiempo"]
    assert t["busqueda_s"] == pytest.approx(150.0) and t["semillas_s"] == pytest.approx(sum(j["tiempo_s"] for j in js))
    assert resumen["tiempo_total_s"] == pytest.approx(t["busqueda_s"] + t["semillas_s"])
    assert resumen["device"] == "cpu" and resumen["n_parametros"] == js[0]["n_parametros"]["entrenables"] > 0
    assert resumen["modelo_final"]["run_id"] == 0 and resumen["modelo_final"]["semilla"] == 2026
    assert "prueba" in resumen["modelo_final"]["regla"]
    assert {"huella_particion", "sha256_indice", "sha256_imagenes_train_validacion", "huella_hiperparametros"} <= set(resumen["evidencia"])


def test_con_una_sola_corrida_la_desviacion_es_none_y_no_nan(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=1)
    experimento.main(cfg)
    m = _json(cfg["salida"]["summary"])["cnn_propia"]["metricas"]["f1_macro"]
    assert m["desviacion"] is None and m["mejor"] == m["peor"] == m["media"]


def test_estadisticas_a_mano():
    e = semillas.estadisticas([0.2, 0.4, 0.9])
    assert e == {"media": pytest.approx(0.5), "desviacion": pytest.approx(np.std([0.2, 0.4, 0.9], ddof=1)), "mejor": 0.9, "peor": 0.2}


def test_etapa_semillas_esta_en_el_despacho():
    assert experimento.ETAPAS["semillas"] == "src.m2_conduccion.semillas"


# ------------------------------------------------------------------------------------------------ (b) reanudación
def test_reanudacion_salta_lo_hecho_y_recalcula_si_cambia_la_huella(tmp_path, contador):
    cfg = _cfg(tmp_path, n_corridas=2)
    experimento.main(cfg)
    assert len(contador) == 2
    experimento.main(cfg)
    assert len(contador) == 2                                                       # nada que repetir
    cfg["semillas"]["n_corridas"] = 3
    experimento.main(cfg)
    assert len(contador) == 3                                                       # solo la nueva
    assert _json(cfg["salida"]["summary"])["cnn_propia"]["n_corridas"] == 3
    cfg["hiperparametros"]["lr"] = cfg["hiperparametros"]["lr"] * 0.5               # otra huella → todo se recalcula
    experimento.main(cfg)
    assert len(contador) == 6
    cfg["entrenamiento"]["paciencia"] = 2                                           # la config de entrenamiento también entra en la huella
    experimento.main(cfg)
    assert len(contador) == 9


def test_reanudacion_reentrena_el_run_id_final_si_faltan_los_pesos(tmp_path, contador):
    cfg = _cfg(tmp_path, n_corridas=2)
    experimento.main(cfg)
    Path(cfg["salida"]["modelo"]).unlink()
    experimento.main(cfg)
    assert len(contador) == 3                                                       # solo el run_id 0
    assert Path(cfg["salida"]["modelo"]).is_file()


def test_reanudacion_reentrena_si_los_pesos_no_son_los_del_json(tmp_path, contador):
    cfg = _cfg(tmp_path, n_corridas=1)
    experimento.main(cfg)
    Path(cfg["salida"]["modelo"]).write_bytes(b"otra cosa")
    experimento.main(cfg)
    assert len(contador) == 2


def test_cambiar_la_semilla_base_recalcula(tmp_path, contador):
    cfg = _cfg(tmp_path, n_corridas=1)
    experimento.main(cfg)
    cfg["semillas"]["base_seed"] = 7
    experimento.main(cfg)
    assert len(contador) == 2 and _semillas_json(cfg)[0]["semilla"] == 7


# ------------------------------------------------------------------------------------------------ (c) la prueba solo evalúa
def test_permutar_las_etiquetas_de_prueba_no_cambia_los_pesos(tmp_path):
    cfg_a = _cfg(tmp_path / "a", n_corridas=1)
    cfg_b = _cfg(tmp_path / "b", n_corridas=1)
    ruta = Path(cfg_b["entrada"]["carpeta"]) / "indice.csv"
    indice = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    prueba = indice["split"] == "prueba"
    indice.loc[prueba, "clase"] = np.roll(indice.loc[prueba, "clase"].to_numpy(), 7)       # otras etiquetas, mismas imágenes
    indice.to_csv(ruta, index=False)
    experimento.main(cfg_a)
    experimento.main(cfg_b)
    a, b = torch.load(cfg_a["salida"]["modelo"]), torch.load(cfg_b["salida"]["modelo"])
    assert a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)
    ja, jb = _semillas_json(cfg_a)[0], _semillas_json(cfg_b)[0]
    assert ja["metricas_validacion"] == jb["metricas_validacion"] and ja["epoca_parada"] == jb["epoca_parada"]
    assert ja["metricas_prueba"]["matriz_confusion"] != jb["metricas_prueba"]["matriz_confusion"]   # la prueba sí cambió la métrica


def test_entrenar_nunca_recibe_imagenes_de_prueba(tmp_path, monkeypatch):
    cfg = _cfg(tmp_path, n_corridas=1)
    vistos = []
    original = entrenamiento.entrenar

    def _espiar(red, imagenes, *args, **kwargs):
        vistos.append(imagenes)
        return original(red, imagenes, *args, **kwargs)

    monkeypatch.setattr(entrenamiento, "entrenar", _espiar)
    experimento.main(cfg)
    ids_prueba = set(pd.read_csv(Path(cfg["entrada"]["carpeta"]) / "indice.csv", dtype=str).query("split == 'prueba'")["id"])
    assert not (set(vistos[0].ids_train) | set(vistos[0].ids_val)) & ids_prueba
    assert len(vistos[0].ids_train) == 40 and len(vistos[0].ids_val) == 10


# ------------------------------------------------------------------------------------------------ (d) solo pesos del run_id final
def test_solo_se_guardan_los_pesos_del_run_id_final_y_sus_derivados(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=3)
    experimento.main(cfg)
    assert sorted(p.name for p in Path(cfg["salida"]["modelo"]).parent.iterdir()) == ["cnn_propia.pt"]
    carpeta = Path(cfg["salida"]["carpeta"])
    assert sorted(p.name for p in (carpeta / "semillas").iterdir()) == [
        "cnn_propia_predicciones_prueba.csv", "cnn_propia_seed0.json", "cnn_propia_seed1.json", "cnn_propia_seed2.json"]
    estado = torch.load(cfg["salida"]["modelo"])
    assert all(isinstance(v, torch.Tensor) for v in estado.values())
    curvas = _json(carpeta / "curvas" / "cnn_propia.json")
    assert curvas["run_id"] == 0 and len(curvas["perdida_train"]) == _semillas_json(cfg)[0]["epocas_corridas"]
    assert curvas["epoca_parada"] == _semillas_json(cfg)[0]["epoca_parada"]
    arq = _json(carpeta / "arquitectura" / "cnn_propia.json")
    assert arq["run_id"] == 0 and arq["n_parametros"]["entrenables"] == _semillas_json(cfg)[0]["n_parametros"]["entrenables"]


def test_los_pesos_guardados_reproducen_las_predicciones_de_prueba(tmp_path):
    from src.m2_conduccion import redes

    cfg = _cfg(tmp_path, n_corridas=1)
    experimento.main(cfg)
    red = redes.construir_red(cfg, cfg["hiperparametros"], 5)
    red.load_state_dict(torch.load(cfg["salida"]["modelo"]))
    prueba = semillas.cargar_prueba(cfg)
    prob = semillas.predecir(red, prueba.imagenes, cfg, torch.device("cpu"))
    tabla = pd.read_csv(Path(cfg["salida"]["carpeta"]) / "semillas" / "cnn_propia_predicciones_prueba.csv")
    orden = np.argsort(np.array(prueba.ids), kind="stable")
    np.testing.assert_allclose(tabla[[f"p_{c}" for c in CLASES]].to_numpy(), prob[orden], rtol=1e-5, atol=1e-7)


def test_formato_de_las_predicciones_igual_al_de_la_logistica(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=1)
    experimento.main(cfg)
    ref = pd.read_csv(RAIZ / "results" / "data" / "m2" / "referencia" / "predicciones_prueba.csv", nrows=2)
    tabla = pd.read_csv(Path(cfg["salida"]["carpeta"]) / "semillas" / "cnn_propia_predicciones_prueba.csv")
    assert list(tabla.columns) == list(ref.columns)
    assert tabla["id"].is_monotonic_increasing and len(tabla) == 10
    np.testing.assert_allclose(tabla[[f"p_{c}" for c in CLASES]].sum(axis=1), 1.0, atol=1e-5)
    assert (tabla["prediccion"] == tabla[[f"p_{c}" for c in CLASES]].idxmax(axis=1).str[2:]).all()


# ------------------------------------------------------------------------------------------------ (e) summary conserva lo demás
def test_el_summary_conserva_las_otras_claves(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=1)
    previo = {"logistica": {"metricas": {"f1_macro": {"media": 0.5}}, "n_corridas": 1}, "ajuste_fino": {"n_corridas": 30, "x": [1, 2]}}
    ruta = Path(cfg["salida"]["summary"])
    ruta.parent.mkdir(parents=True)
    ruta.write_text(json.dumps(previo), encoding="utf-8")
    experimento.main(cfg)
    resumen = _json(ruta)
    assert resumen["logistica"] == previo["logistica"] and resumen["ajuste_fino"] == previo["ajuste_fino"]
    assert "cnn_propia" in resumen


# ------------------------------------------------------------------------------------------------ (f) reproducibilidad
def test_misma_semilla_y_dispositivo_mismas_metricas_y_pesos(tmp_path):
    cfg_a, cfg_b = _cfg(tmp_path / "a", n_corridas=2), _cfg(tmp_path / "b", n_corridas=2)
    experimento.main(cfg_a)
    experimento.main(cfg_b)
    for ja, jb in zip(_semillas_json(cfg_a), _semillas_json(cfg_b)):
        assert ja["metricas_prueba"] == jb["metricas_prueba"] and ja["metricas_validacion"] == jb["metricas_validacion"]
        assert ja["epoca_parada"] == jb["epoca_parada"] and ja["huella"] == jb["huella"]
    a, b = torch.load(cfg_a["salida"]["modelo"]), torch.load(cfg_b["salida"]["modelo"])
    assert all(torch.equal(a[k], b[k]) for k in a)


def test_semillas_distintas_dan_pesos_distintos(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=2)
    experimento.main(cfg)
    j = _semillas_json(cfg)
    assert j[0]["huella"] == j[1]["huella"]                                          # misma config…
    assert j[0]["metricas_validacion"] != j[1]["metricas_validacion"] or j[0]["metricas_prueba"] != j[1]["metricas_prueba"]   # …otra semilla


# ------------------------------------------------------------------------------------------------ ajuste fino y validaciones
def test_ajuste_fino_corre_y_cuenta_congelados(tmp_path):
    cfg = _cfg(tmp_path, "ajuste_fino", n_corridas=1)
    experimento.main(cfg)
    r = _json(cfg["salida"]["summary"])["ajuste_fino"]
    assert r["n_configuraciones_busqueda"] == 10 and r["tiempo"]["busqueda_s"] == pytest.approx(100.0)
    assert r["n_parametros_congelados"] > 0 and r["n_parametros"] > 0
    assert "sha256_pesos" in r["evidencia"]


def test_cnn_no_tiene_congelados(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=1)
    experimento.main(cfg)
    assert _json(cfg["salida"]["summary"])["cnn_propia"]["n_parametros_congelados"] == 0


@pytest.mark.parametrize("cambio, mensaje", [
    (lambda c: c["semillas"].update(n_corridas=0), "n_corridas"),
    (lambda c: c["semillas"].update(run_id_final=5), "run_id_final"),
    (lambda c: c["semillas"].update(base_seed=True), "base_seed"),
    (lambda c: c.update(hiperparametros_desde="otro"), "hiperparametros_desde"),
    (lambda c: c["hiperparametros"].pop("lote"), "lote"),
    (lambda c: c["busqueda_previa"].update(hpo=c["busqueda_previa"]["hpo"] + ".no"), "no existe"),
])
def test_validaciones_antes_de_entrenar(tmp_path, contador, cambio, mensaje):
    cfg = _cfg(tmp_path, n_corridas=2)
    cambio(cfg)
    with pytest.raises((ValueError, TypeError, FileNotFoundError), match=mensaje):
        experimento.main(cfg)
    assert not contador


def test_la_familia_ausente_en_el_hpo_falla_claro(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=1)
    Path(cfg["busqueda_previa"]["hpo"]).write_text(json.dumps({"otra": {}}), encoding="utf-8")
    with pytest.raises(ValueError, match="cnn_propia"):
        experimento.main(cfg)


def test_las_configs_reales_heredan_de_la_busqueda_y_declaran_30_semillas():
    for familia, rondas in (("cnn_propia", 1), ("ajuste_fino", 0)):
        cfg = config.load_config(RAIZ / "configs" / "m2" / f"semillas_{familia}.yaml")
        busq = config.load_config(RAIZ / "configs" / "m2" / f"{familia}.yaml")
        assert cfg["etapa"] == "semillas" and cfg["familia"] == familia and cfg["hiperparametros_desde"] == "config"
        assert cfg["semillas"] == {"base_seed": 2026, "n_corridas": 30, "run_id_final": 0}
        assert cfg["hiperparametros"] == busq["hiperparametros"] and cfg["entrenamiento"] == busq["entrenamiento"]   # no desincronizables
        assert cfg["salida"]["modelo"] == f"models/m2/{familia}.pt" and cfg["salida"]["modelo_clave"] == familia
        assert len(cfg["busqueda_previa"]["rondas_anteriores"]) == rondas
        for ruta in (cfg["busqueda_previa"]["hpo"], *[r["archivo"] for r in cfg["busqueda_previa"]["rondas_anteriores"]]):
            assert (RAIZ / ruta).is_file()


def test_las_configs_reales_cuadran_con_los_hpo_versionados():
    hpo = _json(RAIZ / "results" / "data" / "m2" / "hpo_ensayos.json")
    assert semillas.leer_busqueda(config.load_config(RAIZ / "configs" / "m2" / "semillas_cnn_propia.yaml"), RAIZ)["n_configuraciones"] == 30
    assert semillas.leer_busqueda(config.load_config(RAIZ / "configs" / "m2" / "semillas_ajuste_fino.yaml"), RAIZ)["n_configuraciones"] == 10
    assert hpo["cnn_propia"]["n_configuraciones_busqueda"] == 15            # ronda 2 sola; las 30 salen de sumar la ronda 1 (D10)


def test_curvas_y_arquitectura_de_la_busqueda_se_conservan_con_otro_nombre(tmp_path):
    cfg = _cfg(tmp_path, n_corridas=1)
    carpeta = Path(cfg["salida"]["carpeta"])
    for sub in ("curvas", "arquitectura"):
        (carpeta / sub).mkdir(parents=True)
        (carpeta / sub / "cnn_propia.json").write_text(json.dumps({"numero_ensayo": 9}), encoding="utf-8")
    experimento.main(cfg)
    experimento.main({**cfg, "hiperparametros": {**cfg["hiperparametros"], "lr": 0.01}})          # segunda vez: no pisa el respaldo
    for sub in ("curvas", "arquitectura"):
        assert _json(carpeta / sub / "cnn_propia_busqueda.json") == {"numero_ensayo": 9}
        assert _json(carpeta / sub / "cnn_propia.json")["run_id"] == 0


@pytest.mark.parametrize("familia", ["cnn_propia", "ajuste_fino"])
def test_el_comando_de_humo_de_la_cabecera_redirige_todas_las_salidas(familia):
    """El comando de humo copiado de la cabecera no debe escribir en lo versionado (revisor-calidad, JO-6, hallazgo 1)."""
    lineas = (RAIZ / "configs" / "m2" / f"semillas_{familia}.yaml").read_text(encoding="utf-8").splitlines()
    comandos = [ln.lstrip("# ").strip() for ln in lineas if ln.startswith("#") and "n_corridas=2" in ln]
    assert len(comandos) == 1, "la cabecera debe tener exactamente un comando de humo"
    comando = comandos[0]
    assert "#" not in comando, "un '#' dentro del comando corta las redirecciones al copiarlo en la terminal"
    for clave in ("salida.carpeta=results/data/m2_demo", "salida.summary=results/data/m2_demo/",
                  f"salida.modelo=models/m2_demo/{familia}.pt"):
        assert f"--set {clave}" in comando
