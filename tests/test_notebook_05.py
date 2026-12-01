"""Notebook `05_m3` (núcleo §5.10, JJ-10): estructura de celdas (cero lógica) y comparación con la corrida de referencia."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.comun import notebooks
from src.m3_recomendacion import notebook as nb_m3

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / "notebooks" / "05_m3.py"
CONFIG = "configs/m3/demo.yaml"
REFERENCIA = RAIZ / "results" / "data" / "m3" / "summary.json"


def _celdas() -> list:
    import jupytext

    return list(jupytext.read(FUENTE).cells)


def _codigo() -> list[str]:
    return [c.source for c in _celdas() if c.cell_type == "code"]


# ---------------------------------------------------------------------------------------------------- estructura
def test_la_fuente_esta_en_formato_percent_de_jupytext():
    texto = FUENTE.read_text(encoding="utf-8")
    assert "format_name: percent" in texto.split("# ---", 2)[1] and texto.count("# %%") >= 6
    assert texto.startswith("# ---\n# jupyter:") or texto.startswith("# ---\r\n# jupyter:")


def test_primera_celda_markdown_es_el_titulo_con_el_equivalente_en_terminal():
    primera = _celdas()[0]
    assert primera.cell_type == "markdown"
    assert "# 05 · M3 — Recomendación de destinos" in primera.source
    assert f"python run.py m3 --config {CONFIG}" in primera.source


def test_primera_celda_de_codigo_define_config_y_set():
    espacio: dict = {}
    codigo = _codigo()[0]
    exec(codigo, espacio)  # noqa: S102 - celda de parámetros del propio repo
    assert espacio["CONFIG"] == CONFIG and espacio["SET"] == {}
    for clave in ("modelo.dim_embedding", "perdida.tipo", "modelo.negativos_por_positivo", "evaluacion.k"):
        assert clave in codigo                                     # el ejemplo comentado nombra las 4 claves en vivo de §4.1


def test_el_ejemplo_comentado_de_set_se_resuelve_con_el_cargador_del_cli(capsys):
    """Las claves del ejemplo comentado existen en la config (clave inexistente = error): descomentarlas funciona."""
    cfg = notebooks.config_notebook(CONFIG, {"modelo.dim_embedding": 8, "perdida.tipo": "bpr",
                                              "modelo.negativos_por_positivo": 8, "evaluacion.k": [1, 3, 5, 10, 20]})
    assert cfg["modelo"]["dim_embedding"] == 8 and cfg["perdida"]["tipo"] == "bpr"
    assert cfg["modelo"]["negativos_por_positivo"] == 8 and cfg["evaluacion"]["k"] == [1, 3, 5, 10, 20]
    assert "Configuración final resuelta:" in capsys.readouterr().out


def test_segunda_celda_de_codigo_resuelve_e_imprime_la_config():
    codigo = _codigo()
    assert "config_notebook(CONFIG, SET)" in codigo[1] and "correr_demo" in codigo[1]


def test_hay_una_celda_markdown_de_prediccion_antes_de_ejecutar():
    celdas = _celdas()
    pred = [i for i, c in enumerate(celdas) if c.cell_type == "markdown" and "### Predicción antes de ejecutar" in c.source]
    assert len(pred) == 1
    texto = celdas[pred[0]].source
    assert "Cambio que hago (`SET`)" in texto and "Qué espero que pase con la métrica y por qué" in texto
    assert "Qué contrastaré con la corrida de referencia" in texto
    primera_ejecucion = next(i for i, c in enumerate(celdas) if c.cell_type == "code" and "correr_demo(" in c.source and "import" not in c.source)
    assert pred[0] < primera_ejecucion                                          # la predicción va antes de la ejecución


def test_una_celda_corre_la_demo_y_otra_compara_con_la_referencia():
    codigo = _codigo()
    corre = [c for c in codigo if "correr_demo(" in c and "import" not in c]
    assert len(corre) == 1 and '"subcomando": "m3"' in corre[0] and "CONFIG" in corre[0] and "SET" in corre[0]
    compara = [c for c in codigo if "comparar_con_referencia(" in c]
    assert len(compara) == 1
    assert codigo.index(corre[0]) < codigo.index(compara[0])                    # primero la demo, luego la comparación


def test_el_notebook_no_tiene_logica_propia():
    """Cero lógica (§5.10): ni funciones, ni clases, ni bucles, ni condicionales, ni comprensiones."""
    import ast

    for celda in _codigo():
        arbol = ast.parse(celda)
        prohibidos = (ast.FunctionDef, ast.ClassDef, ast.For, ast.While, ast.If, ast.ListComp, ast.DictComp, ast.SetComp,
                      ast.GeneratorExp, ast.Lambda, ast.Try)
        assert not [n for n in ast.walk(arbol) if isinstance(n, prohibidos)], celda


def test_la_demo_de_m3_no_escribe_en_lo_versionado():
    """La corrida de la celda escribe solo en `results/data/m3_demo/` y `models/m3_demo/` (ignorados por git)."""
    from src.comun.config import load_config

    cfg = load_config(RAIZ / CONFIG)
    assert cfg["salida"]["carpeta"] == "results/data/m3_demo" and cfg["salida"]["modelos"] == "models/m3_demo"
    assert cfg["negocio"]["ejecutar"] is False


# ---------------------------------------------------------------------------------------------------- comparación
def _resumen(ruta: Path, n_semillas: int, medias: dict, n_mf: int = 20, k=(1, 3, 5, 10)) -> Path:
    def metricas(m):
        return {nombre: {"media": v, "desviacion": v / 10, "mejor": v, "peor": 0.0, "n": n_semillas} for nombre, v in m.items()}

    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({
        "k": list(k), "semillas": {"base_seed": 0, "n": n_semillas},
        "modelos": {"red": {"metricas": metricas(medias["red"]), "n_configuraciones_busqueda": 20},
                    "mf_als": {"metricas": metricas(medias["mf_als"]), "n_configuraciones_busqueda": n_mf}}}), encoding="utf-8")
    return ruta


MEDIAS = {"red": {"ndcg@5": 0.0030, "recall@10": 0.0100}, "mf_als": {"ndcg@5": 0.0020, "recall@10": 0.0080}}


def test_comparar_devuelve_una_fila_por_modelo_y_metrica(tmp_path, capsys):
    demo = _resumen(tmp_path / "demo" / "summary.json", 3, {"red": {"ndcg@5": 0.0040, "recall@10": 0.0120},
                                                             "mf_als": {"ndcg@5": 0.0010, "recall@10": 0.0090}}, n_mf=4)
    ref = _resumen(tmp_path / "ref" / "summary.json", 30, MEDIAS)
    tabla = nb_m3.comparar_con_referencia(demo.parent, ref)
    assert set(tabla["modelo"]) == {"red", "mf_als"} and set(tabla["metrica"]) == {"ndcg@5", "recall@10"} and len(tabla) == 4
    fila = tabla[(tabla["modelo"] == "red") & (tabla["metrica"] == "ndcg@5")].iloc[0]
    assert fila["demo_media"] == pytest.approx(0.0040) and fila["demo_desviacion"] == pytest.approx(0.0004)
    assert fila["referencia_media"] == pytest.approx(0.0030) and fila["referencia_desviacion"] == pytest.approx(0.0003)
    assert "0,0040 ± 0,0004" in fila["demo"] and "0,0030 ± 0,0003" in fila["referencia"]
    salida = capsys.readouterr().out
    assert "red" in salida and "mf_als" in salida and "ndcg@5" in salida and "0,0040 ± 0,0004" in salida


def test_comparar_dice_cuantas_semillas_y_ensayos_usa_cada_una(tmp_path, capsys):
    demo = _resumen(tmp_path / "d" / "summary.json", 3, MEDIAS, n_mf=4)
    ref = _resumen(tmp_path / "r" / "summary.json", 30, MEDIAS, n_mf=20)
    nb_m3.comparar_con_referencia(demo.parent, ref)
    salida = capsys.readouterr().out
    assert "3 semillas" in salida and "30 semillas" in salida
    assert "4 ensayos" in salida and "20 ensayos" in salida


def test_comparar_metricas_a_pedido(tmp_path):
    medias = {"red": {"ndcg@5": 0.003, "recall@20": 0.02}, "mf_als": {"ndcg@5": 0.002, "recall@20": 0.01}}
    demo = _resumen(tmp_path / "d" / "summary.json", 3, medias, k=(5, 20))
    ref = _resumen(tmp_path / "r" / "summary.json", 30, MEDIAS)
    tabla = nb_m3.comparar_con_referencia(demo.parent, ref, metricas=("recall@20",))
    assert list(tabla["metrica"].unique()) == ["recall@20"]
    fila = tabla[tabla["modelo"] == "red"].iloc[0]
    assert fila["demo_media"] == pytest.approx(0.02) and fila["referencia_media"] != fila["referencia_media"]   # NaN
    assert "no existe" in fila["referencia"]


def test_comparar_metrica_inexistente_lo_dice_sin_fallar(tmp_path, capsys):
    demo = _resumen(tmp_path / "d" / "summary.json", 3, MEDIAS, k=(5, 10))
    ref = _resumen(tmp_path / "r" / "summary.json", 30, MEDIAS)
    tabla = nb_m3.comparar_con_referencia(demo.parent, ref, metricas=("ndcg@5", "recall@77"))
    assert "recall@77" in capsys.readouterr().out
    assert set(tabla["metrica"]) == {"ndcg@5", "recall@77"}
    sin = tabla[tabla["metrica"] == "recall@77"]
    assert sin["demo_media"].isna().all() and sin["referencia_media"].isna().all()
    assert sin["demo"].str.contains("no existe").all()


def test_comparar_sin_resumen_de_la_demo_no_falla(tmp_path, capsys):
    ref = _resumen(tmp_path / "r" / "summary.json", 30, MEDIAS)
    tabla = nb_m3.comparar_con_referencia(tmp_path / "no_hay", ref)
    assert len(tabla) == 0
    salida = capsys.readouterr().out
    assert "summary.json" in salida and "demo" in salida


def test_comparar_sin_resumen_de_referencia_no_falla(tmp_path, capsys):
    demo = _resumen(tmp_path / "d" / "summary.json", 3, MEDIAS)
    tabla = nb_m3.comparar_con_referencia(demo.parent, tmp_path / "no_hay.json")
    assert len(tabla) == 0 and "referencia" in capsys.readouterr().out


def test_comparar_por_defecto_lee_la_referencia_versionada(tmp_path, capsys):
    if not REFERENCIA.exists():
        pytest.skip("no está results/data/m3/summary.json")
    demo = _resumen(tmp_path / "d" / "summary.json", 3, MEDIAS)
    tabla = nb_m3.comparar_con_referencia(demo.parent)
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))["modelos"]["red"]["metricas"]["ndcg@5"]["media"]
    fila = tabla[(tabla["modelo"] == "red") & (tabla["metrica"] == "ndcg@5")].iloc[0]
    assert fila["referencia_media"] == pytest.approx(ref)
    assert "30 semillas" in capsys.readouterr().out


def test_el_modulo_no_importa_torch():
    """La comparación solo lee JSON: no debe cargar torch (un solo proceso con torch a la vez)."""
    fuente = (RAIZ / "src" / "m3_recomendacion" / "notebook.py").read_text(encoding="utf-8")
    assert "import torch" not in fuente and "from src.m3_recomendacion import" not in fuente
