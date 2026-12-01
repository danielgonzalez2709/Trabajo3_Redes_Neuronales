"""Pruebas de los notebooks de M1 (CA-9): 01_m1_datos (secciones 3-7) y 03_m1_operacion.

Verifican la forma (núcleo §5.10): primera celda de código con `CONFIG` y `SET`, segunda con `config_notebook`, celda
«Predicción antes de ejecutar», claves de `SET` válidas y cero lógica (sin `def`, bucles ni comprensiones).
La ejecución completa (< 2 min) la hace `src.comun.notebooks.ejecutar`; aquí solo se prueban los helpers de `src/`.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import jupytext
import pandas as pd
import pytest

from src.comun.notebooks import config_notebook
from src.m1_demanda import eda
from src.m1_demanda import notebooks_m1 as nb1

RAIZ = Path(__file__).resolve().parents[1]
FUENTES = [RAIZ / "notebooks" / "01_m1_datos.py", RAIZ / "notebooks" / "03_m1_operacion.py"]


def _celdas(fuente: Path):
    return jupytext.read(fuente).cells


def _codigo(fuente: Path) -> list[str]:
    return [c.source for c in _celdas(fuente) if c.cell_type == "code"]


@pytest.mark.parametrize("fuente", FUENTES, ids=lambda f: f.name)
def test_primera_celda_define_config_y_set(fuente):
    arbol = ast.parse(_codigo(fuente)[0])
    nombres = {t.id for n in arbol.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert {"CONFIG", "SET"} <= nombres


@pytest.mark.parametrize("fuente", FUENTES, ids=lambda f: f.name)
def test_segunda_celda_llama_config_notebook(fuente):
    assert "config_notebook(" in _codigo(fuente)[1]


@pytest.mark.parametrize("fuente", FUENTES, ids=lambda f: f.name)
def test_hay_celda_prediccion(fuente):
    assert any(c.cell_type == "markdown" and "Predicción antes de ejecutar" in c.source for c in _celdas(fuente))


@pytest.mark.parametrize("fuente", FUENTES, ids=lambda f: f.name)
def test_set_valido_y_config_carga(fuente):
    espacio: dict = {}
    exec(_codigo(fuente)[0], espacio)  # noqa: S102 - solo asignaciones de parámetros
    config_notebook(RAIZ / espacio["CONFIG"], espacio["SET"], imprimir=False)


def test_01_set_de_ejemplo_no_vacio_y_solo_claves_eda():
    espacio: dict = {}
    exec(_codigo(FUENTES[0])[0], espacio)  # noqa: S102
    assert espacio["SET"] and all(k.startswith("eda.") for k in espacio["SET"])


def test_01_dice_diez_hipotesis():
    md = "\n".join(c.source for c in _celdas(FUENTES[0]) if c.cell_type == "markdown")
    assert "seis hipótesis" not in md and "diez hipótesis" in md


def test_bloque_eda_de_la_config_es_igual_a_los_valores_por_defecto():
    cfg = config_notebook(RAIZ / "configs/m1/datos.yaml", imprimir=False)
    assert cfg["eda"] == eda.PARAMETROS_POR_DEFECTO


def test_set_eda_clave_inexistente_es_error():
    with pytest.raises(Exception):
        config_notebook(RAIZ / "configs/m1/datos.yaml", {"eda.no_existe": 1}, imprimir=False)


def test_config_corta_imprime_solo_los_bloques_pedidos(capsys):
    cfg = {"eda": {"a": 1}, "datos": {"b": 2}, "salida": {"c": 3}, "operacion": {"d": 4}}
    nb1.imprimir_bloques(cfg, ["eda", "datos"])
    out = capsys.readouterr().out
    assert "eda:" in out and "datos:" in out and "salida" not in out and "operacion" not in out


def test_imprimir_bloques_ignora_bloque_ausente_con_aviso(capsys):
    nb1.imprimir_bloques({"eda": {"a": 1}}, ["eda", "calibracion"])
    assert "calibracion" in capsys.readouterr().out


@pytest.mark.parametrize("fuente,bloques", [(FUENTES[0], ["eda"]), (FUENTES[1], ["operacion", "calibracion"])],
                         ids=["01", "03"])
def test_notebooks_imprimen_config_corta(fuente, bloques):
    codigo = _codigo(fuente)[1]
    assert "imprimir=False" in codigo and "imprimir_bloques(" in codigo
    assert all(f'"{b}"' in codigo for b in bloques)


def test_ejemplo_set_cambia_solo_efectos_calendario_e_hipotesis(tmp_path):
    ref = RAIZ / "results" / "data" / "m1" / "eda"
    if not ref.exists() or not (RAIZ / "data/processed/m1/demanda_diaria.parquet").exists():
        pytest.skip("faltan datos procesados de M1")
    espacio: dict = {}
    exec(_codigo(FUENTES[0])[0], espacio)  # noqa: S102
    cfg = config_notebook(RAIZ / espacio["CONFIG"], espacio["SET"], imprimir=False)
    salida = nb1.correr_eda(cfg, tmp_path / "eda")
    t = nb1.comparar_carpetas(salida, ref)
    assert set(t.loc[~t["igual"], "archivo"]) == {"efectos_calendario.csv", "hipotesis.json"}


@pytest.mark.parametrize("nombre", ["01_m1_datos.ipynb", "03_m1_operacion.ipynb"])
def test_ipynb_pesa_menos_de_1_mb(nombre):
    ruta = RAIZ / "notebooks" / nombre
    if not ruta.exists():
        pytest.skip("notebook sin ejecutar")
    assert ruta.stat().st_size < 1_000_000


def test_set_con_clave_inexistente_es_error():
    with pytest.raises(Exception):
        config_notebook(RAIZ / "configs/m1/operacion.yaml", {"operacion.no_existe": 1}, imprimir=False)


@pytest.mark.parametrize("fuente", FUENTES, ids=lambda f: f.name)
def test_cero_logica_en_celdas(fuente):
    prohibidos = (ast.FunctionDef, ast.ClassDef, ast.For, ast.While, ast.ListComp, ast.DictComp, ast.SetComp,
                  ast.GeneratorExp, ast.Lambda)
    for fuente_celda in _codigo(fuente):
        for nodo in ast.walk(ast.parse(fuente_celda)):
            assert not isinstance(nodo, prohibidos), f"{fuente.name}: lógica en una celda ({type(nodo).__name__})"


def test_01_deja_secciones_1_y_2_pendientes_de_daniel():
    md = "\n".join(c.source for c in _celdas(FUENTES[0]) if c.cell_type == "markdown")
    assert md.count("pendiente: Daniel (DA-11)") == 2


def test_03_dice_que_ca6_agrega_30_dias_y_sensibilidad():
    md = "\n".join(c.source for c in _celdas(FUENTES[1]) if c.cell_type == "markdown")
    assert "CA-6" in md and "30 días" in md and "sensibilidad" in md


# ---------------------------------------------------------------------------------------------- helpers de src/

def _json(carpeta: Path, nombre: str):
    return json.loads((carpeta / nombre).read_text(encoding="utf-8"))


def test_comparar_carpetas_iguales_y_distintas(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    for c in (a, b):
        pd.DataFrame({"x": [1, 2]}).to_csv(c / "t.csv", index=False)
        (c / "h.json").write_text('[{"id": "H-1", "veredicto": "pendiente"}]', encoding="utf-8")
    res = nb1.comparar_carpetas(a, b)
    assert set(res["archivo"]) == {"t.csv", "h.json"} and res["igual"].all()
    pd.DataFrame({"x": [1, 3]}).to_csv(b / "t.csv", index=False)
    res = nb1.comparar_carpetas(a, b).set_index("archivo")
    assert not res.loc["t.csv", "igual"] and res.loc["h.json", "igual"]


def test_comparar_carpetas_archivo_faltante(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    (a / "t.csv").write_text("x\n1\n", encoding="utf-8")
    res = nb1.comparar_carpetas(a, b).set_index("archivo")
    assert not res.loc["t.csv", "igual"]


def test_tabla_hipotesis(tmp_path):
    (tmp_path / "hipotesis.json").write_text(
        '[{"id": "H-M1-1", "enunciado": "e", "resultado": "r", "veredicto": "pendiente"}]', encoding="utf-8")
    t = nb1.tabla_hipotesis(tmp_path)
    assert list(t["id"]) == ["H-M1-1"] and list(t["veredicto"]) == ["pendiente"]


def test_cambio_resumen_operacion(tmp_path):
    ref, nuevo = tmp_path / "ref", tmp_path / "nuevo"
    for c, v in ((ref, 100), (nuevo, 80)):
        c.mkdir()
        (c / "resumen.json").write_text(json.dumps({
            "maximo_diario_por_corredor": {"A | B": {"vehiculos": v, "conductores_servicio": v, "conductores": v}},
            "nomina_semanal_por_corredor": {"A | B": {"max_nomina_semanal_semanas_completas": v}},
            "calibracion": {"multiplicador_ocupacion": {"A": 1.0}, "ocupacion_usada": 0.5}}), encoding="utf-8")
    t = nb1.cambio_resumen_operacion(nuevo, ref)
    fila = t[(t["corredor"] == "A | B") & (t["magnitud"] == "vehiculos")].iloc[0]
    assert fila["referencia"] == 100 and fila["nuevo"] == 80 and fila["cambio_pct"] == pytest.approx(-20.0)
    assert {"N* semanas completas", "multiplicador_ocupacion"} <= set(t["magnitud"])


def test_correr_eda_no_toca_la_referencia(tmp_path):
    ref = RAIZ / "results" / "data" / "m1" / "eda" / "hipotesis.json"
    if not ref.exists() or not (RAIZ / "data/processed/m1/demanda_diaria.parquet").exists():
        pytest.skip("faltan datos procesados de M1")
    antes = ref.read_bytes()
    cfg = config_notebook(RAIZ / "configs/m1/datos.yaml", imprimir=False)
    salida = nb1.correr_eda(cfg, tmp_path / "eda")
    assert (salida / "hipotesis.json").exists() and ref.read_bytes() == antes
