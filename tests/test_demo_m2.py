"""JO-10 (M2): demo en CPU (``configs/m2/demo.yaml``, etapa ``demo``). Imágenes sintéticas de 32×32, sin red.

Cubre: la config carga y todas sus salidas caen bajo ``*_demo``; ``--set`` llega a las configs de las redes; la demo se niega a
escribir sobre lo versionado; una corrida completa solo escribe bajo su carpeta, no usa la prueba para elegir nada y compara con
el ``summary.json`` de referencia (que solo lee); la logística sale del resumen guardado.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from _m2_sintetico import cfg_sintetico

from src.comun import config
from src.m2_conduccion import demo, experimento, marca_demo

RAIZ = Path(__file__).resolve().parents[1]
CONFIG_DEMO = RAIZ / "configs" / "m2" / "demo.yaml"


def _json(ruta) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


@pytest.fixture
def cfg_demo(tmp_path):
    """La config real de la demo, con las configs de las redes y el resumen de referencia apuntando a un proyecto diminuto."""
    cfg = config.load_config(CONFIG_DEMO)
    for familia in ("cnn_propia", "ajuste_fino"):
        sub = cfg_sintetico(tmp_path / familia, familia=familia)
        ruta = tmp_path / f"sub_{familia}.yaml"
        ruta.write_text(yaml.safe_dump(sub, allow_unicode=True), encoding="utf-8")
        cfg["modelos"][familia]["config"] = str(ruta)
    referencia = tmp_path / "referencia" / "summary.json"
    referencia.parent.mkdir()
    metricas = lambda m: {"f1_macro": {"media": m, "desviacion": 0.01, "mejor": m, "peor": m},       # noqa: E731
                          "exactitud": {"media": m, "desviacion": 0.01, "mejor": m, "peor": m}}
    referencia.write_text(json.dumps({"logistica": {"metricas": metricas(0.5), "n_corridas": 1},
                                      "cnn_propia": {"metricas": metricas(0.4), "n_corridas": 30},
                                      "ajuste_fino": {"metricas": metricas(0.7), "n_corridas": 30}}), encoding="utf-8")
    cfg["salida"]["referencia"] = str(referencia)
    cfg["salida"]["carpeta"] = str(tmp_path / "res_demo")
    cfg["semillas"]["n_corridas"] = 2
    cfg["entrada"]["max_por_clase"] = 3
    cfg["entrenamiento"].update(epocas_max=2, paciencia=1)
    return cfg


# ------------------------------------------------------------------------------------------------ config
def test_la_config_de_la_demo_carga_y_la_etapa_esta_en_el_despacho():
    cfg = config.load_config(CONFIG_DEMO)
    assert cfg["etapa"] == "demo" and experimento.ETAPAS["demo"] == "src.m2_conduccion.demo"
    assert cfg["device"] == "cpu"
    assert set(cfg["modelos"]) == {"cnn_propia", "ajuste_fino"}


def test_todas_las_salidas_de_la_demo_estan_bajo_una_carpeta_demo():
    cfg = config.load_config(CONFIG_DEMO)
    assert cfg["salida"]["carpeta"].endswith("_demo")
    for nombre in cfg["modelos"]:
        sub = demo.config_modelo(cfg, nombre)
        for clave in ("carpeta", "summary", "modelo"):
            ruta = Path(sub["salida"][clave]).as_posix()
            assert ruta.startswith(cfg["salida"]["carpeta"]), (nombre, clave, ruta)
        assert sub["salida"]["config_destino"] is None                       # nunca reescribe configs versionadas
        assert sub["device"] == "cpu"


def test_hereda_los_hiperparametros_elegidos_sin_cambiarlos():
    cfg = config.load_config(CONFIG_DEMO)
    for nombre in cfg["modelos"]:
        elegidos = config.load_config(RAIZ / "configs" / "m2" / f"semillas_{nombre}.yaml")["hiperparametros"]
        assert demo.config_modelo(cfg, nombre)["hiperparametros"] == elegidos      # null en la demo = lo elegido en la búsqueda


def test_set_llega_a_las_configs_de_las_redes():
    cfg = config.apply_overrides(config.load_config(CONFIG_DEMO), [
        "semillas.n_corridas=2", "entrada.max_por_clase=7", "entrenamiento.epocas_max=4", "semillas.base_seed=5",
        "modelos.cnn_propia.hiperparametros.lr=0.5", "modelos.ajuste_fino.ejecutar=false"])
    sub = demo.config_modelo(cfg, "cnn_propia")
    assert sub["semillas"]["n_corridas"] == 2 and sub["semillas"]["base_seed"] == 5 and sub["semillas"]["run_id_final"] == 0
    assert sub["entrada"]["max_por_clase"] == 7 and sub["entrenamiento"]["epocas_max"] == 4
    assert sub["hiperparametros"]["lr"] == 0.5
    assert demo.modelos_activos(cfg) == ["cnn_propia"]


def test_hiperparametro_ajeno_a_la_red_es_un_error_claro():
    cfg = config.load_config(CONFIG_DEMO)
    cfg["modelos"]["cnn_propia"]["hiperparametros"]["inventado"] = 1
    with pytest.raises(ValueError, match="inventado"):
        demo.config_modelo(cfg, "cnn_propia")


def test_se_niega_a_escribir_sobre_lo_versionado():
    for carpeta in ("results/data/m2", "results/data/m2/semillas", "results", "."):
        cfg = config.apply_overrides(config.load_config(CONFIG_DEMO), [f"salida.carpeta={carpeta}"])
        with pytest.raises(ValueError, match="versionad"):
            demo.validar(cfg)


def test_exige_al_menos_un_modelo_activo():
    cfg = config.load_config(CONFIG_DEMO)
    cfg["modelos"]["cnn_propia"]["ejecutar"] = cfg["modelos"]["ajuste_fino"]["ejecutar"] = False
    with pytest.raises(ValueError, match="ningún modelo"):
        demo.validar(cfg)


@pytest.mark.parametrize("clave, valor, error", [("semillas.n_corridas", 0, ValueError), ("semillas.n_corridas", 2.5, TypeError),
                                                 ("entrada.max_por_clase", 0, ValueError)])
def test_parametros_invalidos_fallan_antes_de_crear_o_borrar_nada(tmp_path, cfg_demo, clave, valor, error):
    cfg = config.apply_overrides(cfg_demo, [f"{clave}={valor}"])
    antes = {q for q in tmp_path.rglob("*")}
    with pytest.raises(error, match=clave.split(".")[1]):
        demo.validar(cfg)
    with pytest.raises(error):
        experimento.main(cfg)
    assert {q for q in tmp_path.rglob("*")} == antes


def test_la_referencia_inexistente_se_rechaza_en_validar(cfg_demo):
    cfg_demo["salida"]["referencia"] = str(Path(cfg_demo["salida"]["referencia"]).with_name("no_existe.json"))
    with pytest.raises(FileNotFoundError, match="referencia"):
        demo.validar(cfg_demo)


# ------------------------------------------------------------------------------------------------ corrida completa
def test_corrida_completa_escribe_solo_en_su_carpeta_y_compara_con_la_referencia(tmp_path, cfg_demo, capsys):
    ref = Path(cfg_demo["salida"]["referencia"])
    antes_ref = ref.read_bytes()
    carpeta = tmp_path / "res_demo"
    antes = {q for q in tmp_path.rglob("*") if q.is_file()}
    assert experimento.main(cfg_demo) == 0
    resumen = _json(carpeta / "summary.json")
    assert set(resumen) == {"cnn_propia", "ajuste_fino"} and all(v["n_corridas"] == 2 for v in resumen.values())
    for nombre in ("cnn_propia", "ajuste_fino"):
        assert (carpeta / "modelos" / f"{nombre}.pt").is_file()
        assert (carpeta / "semillas" / f"{nombre}_seed1.json").is_file()
    tabla = _json(carpeta / "resumen_demo.json")
    assert [f["modelo"] for f in tabla["filas"]] == ["logistica", "cnn_propia", "ajuste_fino"]
    # n_prueba_demo = 10: 5 clases × 2 imágenes de prueba por clase en el proyecto sintético (i = 10 y 11 de 12 por clase)
    assert tabla["filas"][0]["f1_macro_demo"] is None and tabla["filas"][0]["f1_macro_referencia"] == 0.5     # leída, no recalculada
    assert tabla["filas"][1]["f1_macro_referencia"] == 0.4 and tabla["filas"][1]["n_prueba_demo"] == 10
    salida = capsys.readouterr().out
    assert "no reemplaza" in salida and "logistica" in salida and "submuestreo" in salida
    assert "búsqueda" not in salida                                           # el tiempo heredado de la búsqueda real no se muestra
    assert "tiempo:" not in salida and "corridas en cpu" not in salida       # solo el avance por corrida (marca de ``_imprimir``)
    assert ref.read_bytes() == antes_ref                                                   # la referencia solo se lee
    lineas_marca = [x for x in salida.splitlines() if x.startswith(marca_demo.MARCA_RESUMEN)]
    assert lineas_marca == [marca_demo.linea_resumen(carpeta / "resumen_demo.json")]       # una sola línea con la ruta del resumen
    assert {q for q in tmp_path.rglob('*') if q.is_file() and carpeta not in q.parents} == antes       # nada fuera de su carpeta


def test_repetir_la_corrida_reentrena_y_no_reanuda(tmp_path, cfg_demo, monkeypatch):
    from src.m2_conduccion import entrenamiento

    llamadas = []
    original = entrenamiento.entrenar
    monkeypatch.setattr(entrenamiento, "entrenar", lambda *a, **k: (llamadas.append(1), original(*a, **k))[1])
    cfg_demo["modelos"]["ajuste_fino"]["ejecutar"] = False
    experimento.main(cfg_demo)
    experimento.main(cfg_demo)
    assert len(llamadas) == 4                                                              # 2 semillas × 2 corridas: el tiempo es el de la demo


def test_con_un_modelo_inactivo_no_lo_entrena_ni_lo_lista(tmp_path, cfg_demo):
    cfg_demo["modelos"]["ajuste_fino"]["ejecutar"] = False
    experimento.main(cfg_demo)
    assert set(_json(tmp_path / "res_demo" / "summary.json")) == {"cnn_propia"}
    assert [f["modelo"] for f in _json(tmp_path / "res_demo" / "resumen_demo.json")["filas"]] == ["logistica", "cnn_propia"]


def test_falta_el_resumen_de_referencia_es_un_error_claro(cfg_demo):
    cfg_demo["salida"]["referencia"] = str(Path(cfg_demo["salida"]["referencia"]).with_name("no_existe.json"))
    with pytest.raises(FileNotFoundError, match="referencia"):
        experimento.main(cfg_demo)


def test_con_una_sola_corrida_imprime_la_tabla(cfg_demo, capsys):
    cfg_demo["semillas"]["n_corridas"] = 1
    assert experimento.main(cfg_demo) == 0
    salida = capsys.readouterr().out
    assert "1 semilla(s)" in salida and "F1 macro demo" in salida and "cnn_propia" in salida and "ajuste_fino" in salida


def test_dos_corridas_con_la_misma_config_dan_las_mismas_metricas(tmp_path, cfg_demo):
    carpeta = Path(cfg_demo["salida"]["carpeta"])
    experimento.main(cfg_demo)
    primera = _json(carpeta / "summary.json")
    experimento.main(cfg_demo)
    segunda = _json(carpeta / "summary.json")
    for nombre in ("cnn_propia", "ajuste_fino"):
        assert primera[nombre]["metricas"] == segunda[nombre]["metricas"]
