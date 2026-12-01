"""`src/comun/notebooks.py`: `config_notebook` y `correr_demo` (núcleo §5.10)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from src.comun import notebooks


def _demo(nombre: str = "m1", **extra) -> dict:
    return {"demos": {nombre: {"subcomando": "m1", "config": "demo.yaml", **extra}}}


@pytest.fixture
def carpeta_demo(tmp_path: Path, monkeypatch) -> Path:
    """Directorio de trabajo con un `demo.yaml` y un `run.py` falso que cada prueba rellena."""
    (tmp_path / "demo.yaml").write_text("base_seed: 0\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path


# ------------------------------------------------------------- config_notebook


def test_config_notebook_aplica_cambios_como_set(cfg_file: Path):
    cfg = notebooks.config_notebook(cfg_file, {"entrenamiento.lr": 5e-4, "modelo.capas": [64, 32]}, imprimir=False)
    assert cfg["entrenamiento"] == {"lr": 5e-4}
    assert cfg["modelo"] == {"tipo": "gru", "capas": [64, 32]}


def test_config_notebook_valor_texto_y_entero(cfg_file: Path):
    cfg = notebooks.config_notebook(cfg_file, {"modelo.tipo": "lstm", "base_seed": 7}, imprimir=False)
    assert cfg["modelo"]["tipo"] == "lstm" and cfg["base_seed"] == 7


def test_config_notebook_clave_inexistente_es_error(cfg_file: Path):
    with pytest.raises(ValueError, match="Clave inexistente"):
        notebooks.config_notebook(cfg_file, {"entrenamiento.lt": 1}, imprimir=False)


def test_config_notebook_imprime_la_config_resuelta(cfg_file: Path, capsys):
    notebooks.config_notebook(cfg_file, {"base_seed": 3})
    salida = capsys.readouterr().out
    assert salida.startswith("Configuración final resuelta:\n")
    assert yaml.safe_load(salida.split("\n", 1)[1])["base_seed"] == 3


def test_config_notebook_sin_cambios_y_sin_imprimir(cfg_file: Path, capsys):
    cfg = notebooks.config_notebook(cfg_file, imprimir=False)
    assert cfg["base_seed"] == 0
    assert capsys.readouterr().out == ""


# ------------------------------------------------------------------ correr_demo


def test_correr_demo_pendiente_si_falta_la_config(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert notebooks.correr_demo(_demo(), "m1") == {"estado": "pendiente"}
    assert "Pendiente: todavía no existe demo.yaml" in capsys.readouterr().out


def test_correr_demo_pendiente_si_falta_un_requisito(carpeta_demo: Path):
    res = notebooks.correr_demo(_demo(requiere=["data/no_existe.parquet"]), "m1")
    assert res == {"estado": "pendiente"}


def test_correr_demo_ok_pasa_cambios_y_salida_temporal(carpeta_demo: Path, capsys):
    (carpeta_demo / "run.py").write_text("import sys\nprint('ARGS', sys.argv[1:])\n", encoding="utf-8")
    res = notebooks.correr_demo(_demo(salida_temporal="salida.carpeta"), "m1", {"entrenamiento.lr": 5e-4})
    assert res["estado"] == "ok" and res["codigo"] == 0
    assert "--config', 'demo.yaml'" in res["salida"]
    assert "entrenamiento.lr=0.0005" in res["salida"]
    assert "salida.carpeta=" in res["salida"] and "demo_m1_" in res["salida"]
    assert "$ python run.py m1 --config demo.yaml" in capsys.readouterr().out


def test_correr_demo_no_muestra_la_ruta_de_la_carpeta_temporal(carpeta_demo: Path, capsys):
    """Lo impreso queda en el .ipynb versionado: la carpeta temporal (lleva el usuario del equipo) se muestra con un rótulo.
    `salida` conserva el texto tal cual para quien lo necesite."""
    (carpeta_demo / "run.py").write_text("import sys\nprint('carpeta:', sys.argv[-1].split('=', 1)[1])\n", encoding="utf-8")
    res = notebooks.correr_demo(_demo(salida_temporal="salida.carpeta"), "m1")
    impreso = capsys.readouterr().out
    temporal = res["salida"].split("carpeta: ", 1)[1].strip()
    assert "demo_m1_" in temporal
    assert temporal not in impreso
    assert "salida.carpeta=<carpeta temporal>" in impreso and "carpeta: <carpeta temporal>" in impreso


def test_correr_demo_tapa_tambien_la_ruta_temporal_con_barras_normales(carpeta_demo: Path, capsys):
    """La demo de M2 imprime `RESUMEN_DEMO=<ruta>.as_posix()`: en Windows esa forma también lleva el usuario del equipo."""
    (carpeta_demo / "run.py").write_text(
        "import sys\nfrom pathlib import Path\nprint('RESUMEN=' + Path(sys.argv[-1].split('=', 1)[1]).as_posix())\n",
        encoding="utf-8")
    res = notebooks.correr_demo(_demo(salida_temporal="salida.carpeta"), "m1")
    impreso = capsys.readouterr().out
    temporal = res["salida"].split("RESUMEN=", 1)[1].strip()
    assert "demo_m1_" in temporal and temporal not in impreso
    assert "RESUMEN=<carpeta temporal>" in impreso


def test_correr_demo_varias_claves_de_salida_cada_una_en_su_subcarpeta(carpeta_demo: Path):
    """M1 escribe resultados y modelos en dos carpetas que deben terminar en `_demo` (E1 de AN-5): `salida_temporal` puede
    ser un dict {clave: subcarpeta}, y cada clave va a su subcarpeta dentro de la carpeta temporal."""
    (carpeta_demo / "run.py").write_text("import sys\nfor a in sys.argv[1:]: print('ARG', a)\n", encoding="utf-8")
    salida = {"experimento.carpeta": "resultados_demo", "experimento.modelos": "modelos_demo"}
    res = notebooks.correr_demo(_demo(salida_temporal=salida), "m1")
    args = dict(l.split(" ", 1)[1].split("=", 1) for l in res["salida"].splitlines() if l.startswith("ARG ") and "=" in l)
    carpeta, modelos = Path(args["experimento.carpeta"]), Path(args["experimento.modelos"])
    assert carpeta.name == "resultados_demo" and modelos.name == "modelos_demo"
    assert carpeta.parent == modelos.parent and "demo_m1_" in carpeta.parent.name


def test_correr_demo_un_cambio_del_usuario_gana_a_la_salida_temporal(carpeta_demo: Path):
    (carpeta_demo / "run.py").write_text("import sys\nprint(sys.argv[1:])\n", encoding="utf-8")
    res = notebooks.correr_demo(_demo(salida_temporal={"experimento.carpeta": "r_demo"}), "m1",
                                {"experimento.carpeta": "x_demo"})
    assert "experimento.carpeta=x_demo" in res["salida"] and "r_demo" not in res["salida"]


def test_correr_demo_error_devuelve_codigo_y_muestra_stderr(carpeta_demo: Path, capsys):
    (carpeta_demo / "run.py").write_text("import sys\nprint('algo salio mal', file=sys.stderr)\nsys.exit(3)\n",
                                         encoding="utf-8")
    res = notebooks.correr_demo(_demo(), "m1")
    assert res["estado"] == "error" and res["codigo"] == 3
    assert "algo salio mal" in capsys.readouterr().out


def test_correr_demo_usa_el_limite_de_tiempo_de_la_config(carpeta_demo: Path):
    """Cada demo puede declarar su `timeout_s` (la de M1 entrena la red ganadora y tarda más de 115 s con la máquina cargada)."""
    (carpeta_demo / "run.py").write_text("import time\ntime.sleep(3)\n", encoding="utf-8")
    assert notebooks.correr_demo(_demo(timeout_s=1), "m1")["estado"] == "timeout"
    assert notebooks.correr_demo(_demo(timeout_s=30), "m1", timeout_s=1)["estado"] == "ok"


def test_correr_demo_timeout_no_lanza_y_avisa(carpeta_demo: Path, capsys):
    """Un comando que excede `timeout_s` no debe terminar la celda del notebook en un traceback."""
    (carpeta_demo / "run.py").write_text("import time\nprint('empieza', flush=True)\ntime.sleep(60)\n",
                                         encoding="utf-8")
    res = notebooks.correr_demo(_demo(), "m1", timeout_s=1)
    assert res["estado"] == "timeout"
    assert res["segundos"] >= 1
    assert "1 s" in res["mensaje"] and "m1" in res["mensaje"]
    assert res["mensaje"] in capsys.readouterr().out
