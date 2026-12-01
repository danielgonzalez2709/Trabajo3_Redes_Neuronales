"""Notebook `00_sustentacion` (núcleo §5.10): estructura, config y celdas por módulo con las demos aún pendientes."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import yaml

from src.comun import notebooks

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / "notebooks" / "00_sustentacion.py"
CONFIG = RAIZ / "configs" / "notebooks" / "00_sustentacion.yaml"
MODULOS = ("m1", "m2", "m3")


def _celdas_codigo() -> list[str]:
    import jupytext

    nb = jupytext.read(FUENTE)
    return [c.source for c in nb.cells if c.cell_type == "code"]


def test_primera_celda_de_codigo_define_config_y_un_set_por_modulo():
    espacio: dict = {}
    exec(_celdas_codigo()[0], espacio)  # noqa: S102 - celda de parámetros del propio repo
    assert espacio["CONFIG"] == "configs/notebooks/00_sustentacion.yaml"
    for m in MODULOS:
        assert isinstance(espacio[f"SET_{m.upper()}"], dict) and espacio[f"SET_{m.upper()}"]


def _valor(cfg: dict, clave: str):
    for parte in clave.split("."):
        cfg = cfg[parte]
    return cfg


@pytest.mark.parametrize("modulo", MODULOS)
def test_cada_set_trae_los_valores_actuales_del_proyecto(modulo):
    """Sin editar nada, la demo corre igual que con su config: cada valor de SET_Mx es el que la config usa de verdad. En M2 un
    hiperparámetro `null` de la demo significa «el elegido en la búsqueda»: se compara con la config de semillas de la red."""
    from src.comun.config import load_config

    espacio: dict = {}
    exec(_celdas_codigo()[0], espacio)  # noqa: S102 - celda de parámetros del propio repo
    cfg = load_config(RAIZ / "configs" / modulo / "demo.yaml")
    for clave, valor in espacio[f"SET_{modulo.upper()}"].items():
        actual = _valor(cfg, clave)
        if actual is None and ".hiperparametros." in clave:
            red = clave.split(".")[1]
            actual = load_config(RAIZ / cfg["modelos"][red]["config"])["hiperparametros"][clave.rsplit(".", 1)[1]]
        assert actual == valor, f"{clave}: el notebook dice {valor!r} y la config {actual!r}"


def test_segunda_celda_resuelve_la_config_y_una_celda_por_modulo():
    celdas = _celdas_codigo()
    assert "config_notebook(CONFIG)" in celdas[1]
    for m in MODULOS:
        assert sum(f'correr_demo(cfg, "{m}", SET_{m.upper()})' in c for c in celdas) == 1


def test_la_config_carga_con_config_notebook(capsys):
    cfg = notebooks.config_notebook(CONFIG)
    assert "Configuración final resuelta:" in capsys.readouterr().out
    for m in MODULOS:
        demo = cfg["demos"][m]
        assert demo["subcomando"] == m and demo["config"] == f"configs/{m}/demo.yaml"


@pytest.mark.parametrize("modulo", MODULOS)
def test_demo_ausente_devuelve_pendiente_sin_lanzar(modulo, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # sin configs de demo, pase lo que pase en el repo
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert notebooks.correr_demo(cfg, modulo, {}) == {"estado": "pendiente"}


def test_demo_que_apunta_a_un_subcomando_pendiente_devuelve_error_codigo_2(monkeypatch, tmp_path):
    # Subcomando cuyo módulo aún no existe; si ya existe, la prueba deja de ser aplicable.
    if importlib.util.find_spec("src.m2_conduccion.alertas") is not None:
        pytest.skip("m2-alertas ya existe: no hay subcomando pendiente que usar")
    falsa = tmp_path / "demo_falsa.yaml"
    falsa.write_text("base_seed: 0\n", encoding="utf-8")
    monkeypatch.chdir(RAIZ)
    cfg = {"demos": {"m2": {"subcomando": "m2-alertas", "config": str(falsa)}}}
    res = notebooks.correr_demo(cfg, "m2", {})
    assert res["estado"] == "error" and res["codigo"] == 2
    assert "pendiente" in res["salida"]


def test_m1_sigue_pendiente_mientras_run_py_m1_no_este_conectado(monkeypatch):
    """configs/m1/demo.yaml ya existe (AN-3, es de `python -m src.m1_demanda.redes`), pero `run.py m1` es AN-5: hasta que
    exista `src/m1_demanda/experimento.py` la celda dice «Pendiente» en vez de fallar con el código 2."""
    if (RAIZ / "src" / "m1_demanda" / "experimento.py").is_file():
        pytest.skip("run.py m1 ya está conectado (AN-5)")
    monkeypatch.chdir(RAIZ)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert "src/m1_demanda/experimento.py" in cfg["demos"]["m1"].get("requiere", [])
    assert notebooks.correr_demo(cfg, "m1", {}) == {"estado": "pendiente"}


def test_m3_escribe_su_resumen_en_una_carpeta_temporal():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert cfg["demos"]["m3"]["salida_temporal"] == "salida.carpeta"


@pytest.mark.lento
def test_demo_m3_corre_en_menos_de_2_minutos_sin_tocar_lo_versionado(monkeypatch):
    """Aceptación de DA-11 para M3: la celda corre la demo real de Juan José con un cambio en vivo, en < 2 min."""
    monkeypatch.chdir(RAIZ)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    versionados = [p for p in (RAIZ / "results" / "data" / "m3").rglob("*") if p.is_file()]
    antes = {p: p.stat().st_mtime_ns for p in versionados}
    res = notebooks.correr_demo(cfg, "m3", {"evaluacion.k": 3})
    assert res["estado"] == "ok", res.get("salida", "")[-2000:]
    assert res["segundos"] < 120
    assert {p: p.stat().st_mtime_ns for p in versionados} == antes


def test_la_demo_de_m1_escribe_resultados_y_modelos_en_carpetas_demo_temporales():
    """`run.py m1` en vivo exige que experimento.carpeta y experimento.modelos terminen en `_demo` (AN-5, E1)."""
    demo = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["demos"]["m1"]
    salida = demo["salida_temporal"]
    assert set(salida) == {"experimento.carpeta", "experimento.modelos", "salida.carpeta"}
    assert all(v.endswith("_demo") for v in salida.values())


def test_la_demo_de_m1_tiene_tiempo_para_la_red_ganadora():
    """La demo de AN-8 entrena la MLP ganadora (72–77 s; 136 s con la máquina cargada): su celda no se corta a los 115 s."""
    demo = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["demos"]["m1"]
    assert demo["timeout_s"] >= 180
    fuente = FUENTE.read_text(encoding="utf-8")
    assert "15 s" not in fuente and "diminuta" not in fuente
