"""AN-8 (X12): notebook `02_m1_redes` y sus ayudas `src/m1_demanda/notebooks_redes.py`. Sin internet.

Forma del notebook (núcleo §5.10, igual que 01 y 03): primera celda con `CONFIG` y `SET`, segunda con `config_notebook`, celda
«Predicción antes de ejecutar», cero lógica y ni una cifra escrita a mano en el markdown. Las ayudas se prueban con carpetas
falsas de cifras raras (nada puede estar a mano) y con los archivos reales de la corrida oficial (solo se leen). La demo se prueba con
sintéticos y red diminuta, con huellas de lo versionado antes y después. La ejecución completa del notebook no se prueba aquí.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import jupytext
import pandas as pd
import pytest
from test_demo_m1 import DEMO_GRU, DEMO_MLP, cfg_diminuta, mesa, serie  # noqa: F401 - fixtures del módulo vecino

from src.comun.config import apply_overrides, load_config
from src.comun.notebooks import config_notebook
from src.m1_demanda import notebooks_redes as m1r

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / "notebooks" / "02_m1_redes.py"
OFICIAL = RAIZ / "results" / "data" / "m1"
FUNCIONES_DEL_NOTEBOOK = ("correr_demo_redes", "resultado_demo", "tabla_oficial", "frente_a_la_oficial", "modelo_exportado",
                          "pronostico_ruta", "imprimir_bloques", "mostrar_tabla")


@pytest.fixture(autouse=True)
def desde_la_raiz(monkeypatch):
    monkeypatch.chdir(RAIZ)


def _celdas():
    return jupytext.read(FUENTE).cells


def _codigo() -> list[str]:
    return [c.source for c in _celdas() if c.cell_type == "code"]


def _markdown() -> str:
    return "\n".join(c.source for c in _celdas() if c.cell_type == "markdown")


# ================================================================================================= forma del notebook

def test_primera_celda_define_config_set_y_el_ejemplo_comentado():
    primera = _codigo()[0]
    nombres = {t.id for n in ast.parse(primera).body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert {"CONFIG", "SET"} <= nombres
    espacio: dict = {}
    exec(primera, espacio)  # noqa: S102 - solo asignaciones de parámetros
    assert espacio["CONFIG"] == "configs/m1/demo.yaml" and espacio["SET"] == {}
    assert '{"modelo.unidades": 64}' in primera and '"configs/m1/demo_gru.yaml"' in primera


def test_segunda_celda_resuelve_e_imprime_solo_los_cuatro_bloques():
    segunda = _codigo()[1]
    assert "config_notebook(" in segunda and "imprimir=False" in segunda and "imprimir_bloques(" in segunda
    assert all(f'"{b}"' in segunda for b in ("modelo", "entrenamiento", "perdida", "experimento"))
    assert '"regularizacion"' not in segunda


def test_hay_celda_prediccion_antes_de_ejecutar_con_cambio_espero_y_comparo():
    celdas = [c.source for c in _celdas() if c.cell_type == "markdown" and "Predicción antes de ejecutar" in c.source]
    assert len(celdas) == 1
    for tema in ("Cambio que hago", "Qué espero", "Contra qué comparo"):
        assert tema in celdas[0]


@pytest.mark.parametrize("demo", ["configs/m1/demo.yaml", "configs/m1/demo_gru.yaml"])
def test_el_ejemplo_de_set_y_las_dos_demos_se_resuelven(demo):
    config_notebook(demo, {}, imprimir=False)
    cfg = config_notebook("configs/m1/demo.yaml", {"modelo.unidades": 64}, imprimir=False)
    assert cfg["modelo"]["unidades"] == 64


def test_set_con_clave_inexistente_es_error():
    with pytest.raises(ValueError, match="inexistente"):
        config_notebook("configs/m1/demo.yaml", {"modelo.no_existe": 1}, imprimir=False)


def test_cero_logica_en_celdas():
    prohibidos = (ast.FunctionDef, ast.ClassDef, ast.For, ast.While, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp,
                  ast.Lambda)
    for celda in _codigo():
        for nodo in ast.walk(ast.parse(celda)):
            assert not isinstance(nodo, prohibidos), f"lógica en una celda ({type(nodo).__name__})"


def test_las_celdas_solo_llaman_funciones_de_src():
    """Cada llamada de las celdas es `config_notebook` o una ayuda `m1r.<f>` que existe en `notebooks_redes`."""
    llamadas = {n.func.attr for c in _codigo() for n in ast.walk(ast.parse(c)) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)} | {n.func.id for c in _codigo() for n in ast.walk(ast.parse(c))
                                                          if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert llamadas <= set(FUNCIONES_DEL_NOTEBOOK) | {"config_notebook"}
    assert all(hasattr(m1r, f) for f in FUNCIONES_DEL_NOTEBOOK)


def test_rotula_la_corrida_oficial_y_aclara_una_sola_semilla():
    md = _markdown()
    assert "### Corrida oficial, 30 semillas" in md
    assert md.count("UNA") >= 2 and "Una sola semilla no basta para decir que un cambio mejora o empeora" in md
    assert "desviación" in md and "summary.json" in md and "en la máquina de la corrida" in md


def test_no_dice_significativo():
    assert "significativ" not in _markdown().lower()


def test_el_markdown_no_trae_cifras_a_mano():
    """Sin números sueltos: los que hay (30 del rótulo pedido, ids, etc.) van en código `…` o en el rótulo."""
    sin_titulos = "\n".join(l for l in _markdown().splitlines() if not l.startswith("#") or "30 semillas" in l)  # «02» es el título
    texto = re.sub(r"`[^`]*`", "", sin_titulos).replace("30 semillas", "")
    assert not re.findall(r"(?<![\w<])\d+(?:[.,]\d+)?(?!\w)", texto), re.findall(r".{0,20}\d+.{0,10}", texto)


def test_el_pronostico_es_de_una_ruta_que_existe_en_los_datos():
    espacio: dict = {}
    exec(_codigo()[0], espacio)  # noqa: S102
    assert espacio["RUTA"] in m1r.rutas_del_pronostico()


@pytest.mark.skipif(not (RAIZ / "notebooks" / "02_m1_redes.ipynb").exists(), reason="notebook sin ejecutar")
def test_ipynb_pesa_menos_de_1_mb_y_no_muestra_rutas_temporales():
    ruta = RAIZ / "notebooks" / "02_m1_redes.ipynb"
    assert ruta.stat().st_size < 1_000_000
    texto = ruta.read_text(encoding="utf-8")
    assert "/tmp/" not in texto and "/home/" not in texto and "Traceback" not in texto


def test_importar_las_ayudas_no_importa_torch():
    codigo = "import sys; import src.m1_demanda.notebooks_redes; print('torch' in sys.modules)"
    salida = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, capture_output=True, text=True, check=True)
    assert salida.stdout.strip() == "False"


# ================================================================================================= ayudas con carpetas falsas

def _escribir(ruta: Path, doc) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(doc), encoding="utf-8")


def _bloque(mase: float, desviacion: float, p90: float, n: int) -> dict:
    return {"TODAS": {"mase": {"media": mase, "desviacion": desviacion}, "cobertura_q0.9": {"media": p90, "desviacion": 0.0}},
            "n_semillas": n}


def _semilla(modelo: str, run_id: int, mase: float, p90: float, epocas: int = 7, segundos: float = 3.14159) -> dict:
    return {"modelo": modelo, "run_id": run_id, "semilla": 2026 + run_id, "epocas": epocas, "tiempo_s": segundos,
            "metricas": {"TODAS": {"mase": mase, "cobertura_q0.9": p90}}}


@pytest.fixture
def oficial_falsa(tmp_path) -> Path:
    """Una corrida «oficial» de cifras raras: nada de esto puede estar escrito a mano en el código."""
    c = tmp_path / "oficial"
    _escribir(c / "summary.json", {"modelos": {
        "ingenuo_estacional": _bloque(1.2345, 0.0, 0.111, 1), "regresion_calendario": _bloque(1.0123, 0.0, 0.222, 1),
        "red_mlp": _bloque(1.0456, 0.0331, 0.333, 30), "red_gru": _bloque(1.0789, 0.0442, 0.444, 30)}})
    for k, (m, g) in enumerate(((1.0111, 1.0222), (1.0333, 1.0444))):
        _escribir(c / "semillas" / f"red_mlp_seed{k}.json", _semilla("red_mlp", k, m, 0.5))
        _escribir(c / "semillas" / f"red_gru_seed{k}.json", _semilla("red_gru", k, g, 0.6))
    _escribir(c / "mejor_red.json", {"modelo": "red_gru"})
    filas = [{"origen": o, "ruta_id": r, "fecha": f"2023-12-{h + 1:02d}", "h": h, "y": 100.0 * h + (7 if r == "B-B" else 0),
              "punto": 10.5 * h, "q0.5": 1.0, "q0.75": 2.0, "q0.9": 11.25 * h + (3 if o == "2023-11-24" else 0), "q0.95": 99.0}
             for o in ("2023-11-24", "2023-12-01") for r in ("A-A", "B-B") for h in range(1, 31)]
    pd.DataFrame(filas).assign(origen=lambda d: pd.to_datetime(d["origen"]).dt.date).to_parquet(c / "pred_test_red_gru.parquet")
    return c


def test_tabla_oficial_sale_de_summary_y_en_el_orden_pedido(oficial_falsa):
    t = m1r.tabla_oficial(oficial_falsa)
    assert list(t["modelo"]) == ["red_gru", "red_mlp", "regresion_calendario", "ingenuo_estacional"]
    assert list(t["MASE media"]) == [1.0789, 1.0456, 1.0123, 1.2345]
    assert list(t["desviación"]) == [0.0442, 0.0331, 0.0, 0.0]
    assert list(t["cobertura_P90"]) == [0.444, 0.333, 0.222, 0.111] and list(t["semillas"]) == [30, 30, 1, 1]


@pytest.mark.parametrize("como", ["carpeta", "summary", "cfg"])
def test_tabla_oficial_acepta_carpeta_summary_o_config(oficial_falsa, como, monkeypatch):
    if como == "cfg":
        monkeypatch.setattr(m1r, "RAIZ", oficial_falsa.parent)
        fuente = {"experimento": {"carpeta": "oficial"}}
    else:
        fuente = oficial_falsa if como == "carpeta" else oficial_falsa / "summary.json"
    assert m1r.tabla_oficial(fuente).loc[0, "MASE media"] == 1.0789


def test_semilla_oficial_lee_el_archivo_de_esa_semilla(oficial_falsa):
    assert m1r.semilla_oficial("red_mlp", 1, oficial_falsa) == 1.0333
    assert m1r.semilla_oficial("red_gru", 0, oficial_falsa) == 1.0222
    with pytest.raises(FileNotFoundError, match="red_mlp_seed9"):
        m1r.semilla_oficial("red_mlp", 9, oficial_falsa)


def test_sin_corrida_oficial_el_error_dice_que_hacer(tmp_path):
    with pytest.raises(FileNotFoundError, match="summary.json"):
        m1r.tabla_oficial(tmp_path)


@pytest.fixture
def demo_falsa(tmp_path) -> Path:
    c = tmp_path / "res_demo"
    _escribir(c / "summary.json", {"modelos": {"red_mlp": _bloque(1.0777, 0.0, 0.5, 1),
                                               "regresion_calendario": _bloque(1.0123, 0.0, 0.222, 1),
                                               "ingenuo_estacional": _bloque(1.2345, 0.0, 0.111, 1)}})
    _escribir(c / "semillas" / "red_mlp_seed0.json", _semilla("red_mlp", 0, 1.0777, 0.5, epocas=11, segundos=12.34))
    return c


def test_resultado_demo_junta_la_red_y_las_referencias(demo_falsa):
    t = m1r.resultado_demo(demo_falsa)
    assert list(t.columns) == m1r.COLUMNAS_DEMO
    assert set(t["modelo"]) == {"red_mlp", "regresion_calendario", "ingenuo_estacional"} and len(t) == 3
    red = t[t["modelo"] == "red_mlp"].iloc[0]
    assert (red["semilla"], red["MASE"], red["cobertura_P90"], red["épocas"], red["segundos"]) == (2026, 1.0777, 0.5, 11, 12.3)
    ref = t[t["modelo"] == "regresion_calendario"].iloc[0]
    assert ref["MASE"] == 1.0123 and ref["cobertura_P90"] == 0.222 and pd.isna(ref["semilla"]) and pd.isna(ref["épocas"])
    assert t.iloc[0]["modelo"] == "red_mlp"  # la red primero


def test_frente_a_la_oficial_compara_la_misma_semilla(oficial_falsa, demo_falsa):
    t = m1r.frente_a_la_oficial(demo_falsa, oficial_falsa)
    fila = t.iloc[0]
    assert (fila["modelo"], fila["run_id"], fila["MASE demo"], fila["MASE oficial"]) == ("red_mlp", 0, 1.0777, 1.0111)
    assert fila["diferencia"] == pytest.approx(1.0777 - 1.0111) and fila["desviación oficial"] == 0.0331


def test_frente_a_la_oficial_cero_si_la_demo_repite_la_semilla_oficial(oficial_falsa, tmp_path):
    c = tmp_path / "otra_demo"
    _escribir(c / "semillas" / "red_mlp_seed0.json", _semilla("red_mlp", 0, 1.0111, 0.5))
    assert m1r.frente_a_la_oficial(c, oficial_falsa).loc[0, "diferencia"] == 0.0


def test_frente_a_la_oficial_red_que_no_esta_en_la_corrida_oficial_da_nan(oficial_falsa, tmp_path):
    """`--set modelo.tipo=lstm` en la sustentación: la celda muestra la demo sin comparación, no un error."""
    c = tmp_path / "lstm_demo"
    _escribir(c / "semillas" / "red_lstm_seed0.json", _semilla("red_lstm", 0, 1.2, 0.5))
    fila = m1r.frente_a_la_oficial(c, oficial_falsa).iloc[0]
    assert fila["MASE demo"] == 1.2 and fila[["MASE oficial", "diferencia", "desviación oficial"]].isna().all()


def test_pronostico_ruta_toma_el_ultimo_origen_la_ruta_y_el_modelo_exportado(oficial_falsa):
    t = m1r.pronostico_ruta("B-B", oficial_falsa)
    assert list(t.columns) == m1r.COLUMNAS_PRONOSTICO and len(t) == 30 and list(t["h"]) == list(range(1, 31))
    assert list(t["fecha"])[:2] == ["2023-12-02", "2023-12-03"]
    assert list(t["punto"]) == [10.5 * h for h in range(1, 31)]
    assert list(t["P90"]) == [11.25 * h for h in range(1, 31)]  # el origen 2023-11-24 sumaba +3: no es el último
    assert list(t["y"]) == [100.0 * h + 7 for h in range(1, 31)]
    assert m1r.modelo_exportado(oficial_falsa) == "red_gru" and m1r.rutas_del_pronostico(oficial_falsa) == ["A-A", "B-B"]


def test_pronostico_de_otro_modelo_si_mejor_red_cambia(oficial_falsa):
    parquet = pd.read_parquet(oficial_falsa / "pred_test_red_gru.parquet").assign(punto=-5.0)
    parquet.to_parquet(oficial_falsa / "pred_test_red_mlp.parquet")
    _escribir(oficial_falsa / "mejor_red.json", {"modelo": "red_mlp"})
    assert set(m1r.pronostico_ruta("A-A", oficial_falsa)["punto"]) == {-5.0}


def test_pronostico_ruta_inexistente_lista_las_rutas(oficial_falsa):
    with pytest.raises(ValueError, match="'Z-Z'.*A-A"):
        m1r.pronostico_ruta("Z-Z", oficial_falsa)


def test_pronostico_con_horizontes_incompletos_es_error(oficial_falsa):
    p = pd.read_parquet(oficial_falsa / "pred_test_red_gru.parquet")
    p[~((p["ruta_id"] == "A-A") & (p["h"] == 5))].to_parquet(oficial_falsa / "pred_test_red_gru.parquet")
    with pytest.raises(ValueError, match="horizontes"):
        m1r.pronostico_ruta("A-A", oficial_falsa)


# ================================================================================================= con los archivos reales

@pytest.mark.skipif(not (OFICIAL / "summary.json").exists(), reason="sin corrida oficial")
def test_tabla_oficial_real_coincide_con_summary_json():
    resumen = json.loads((OFICIAL / "summary.json").read_text(encoding="utf-8"))["modelos"]
    t = m1r.tabla_oficial().set_index("modelo")
    assert set(t.index) == {"red_gru", "red_mlp", "regresion_calendario", "ingenuo_estacional"}
    for modelo, fila in t.iterrows():
        bloque = resumen[modelo]["TODAS"]
        assert (fila["MASE media"], fila["desviación"], fila["cobertura_P90"]) == (
            bloque["mase"]["media"], bloque["mase"]["desviacion"], bloque["cobertura_q0.9"]["media"])


@pytest.mark.skipif(not (OFICIAL / "semillas" / "red_mlp_seed0.json").exists(), reason="sin corrida oficial")
def test_semilla_oficial_real_es_la_de_su_archivo():
    doc = json.loads((OFICIAL / "semillas" / "red_mlp_seed0.json").read_text(encoding="utf-8"))
    assert m1r.semilla_oficial("red_mlp", 0) == doc["metricas"]["TODAS"]["mase"]


@pytest.mark.skipif(not (OFICIAL / "pred_test_red_gru.parquet").exists(), reason="sin corrida oficial")
def test_pronostico_real_coincide_con_el_parquet_y_con_lo_exportado():
    espacio: dict = {}
    exec(_codigo()[0], espacio)  # noqa: S102
    t = m1r.pronostico_ruta(espacio["RUTA"])
    modelo = json.loads((OFICIAL / "mejor_red.json").read_text(encoding="utf-8"))["modelo"]
    p = pd.read_parquet(OFICIAL / f"pred_test_{modelo}.parquet")
    p = p[(p["ruta_id"] == espacio["RUTA"]) & (pd.to_datetime(p["origen"]) == pd.to_datetime(p["origen"]).max())].sort_values("h")
    assert len(t) == 30 and list(t["punto"]) == list(p["punto"]) and list(t["P90"]) == list(p["q0.9"]) and list(t["y"]) == list(p["y"])
    assert t["fecha"].iloc[0] == str(pd.Timestamp(p["origen"].iloc[0]).date() + pd.Timedelta(days=1))


# ================================================================================================= la demo

def huellas(*carpetas: str) -> dict[str, str]:
    """SHA-256 de cada archivo bajo `carpetas` (relativas a la raíz); una carpeta ausente no aporta nada."""
    return {str(p.relative_to(RAIZ)): hashlib.sha256(p.read_bytes()).hexdigest() for c in carpetas
            for p in sorted((RAIZ / c).rglob("*")) if p.is_file()}


VERSIONADO = ("results/data/m1", "results/data/m1_demo", "models/m1", "models/m1_demo", "app/public/model/m1")


def test_correr_demo_redes_usa_dos_carpetas_demo_distintas_no_toca_lo_versionado_y_no_muestra_rutas(mesa, tmp_path, capsys,
                                                                                                monkeypatch):
    from src.m1_demanda import experimento as ex

    cfg = cfg_diminuta(mesa, tmp_path, DEMO_MLP)
    original = json.dumps(cfg, sort_keys=True, default=str)
    vistas = []
    real = ex.main
    monkeypatch.setattr(ex, "main", lambda c: vistas.append(c["experimento"].copy()) or real(c))
    antes = huellas(*VERSIONADO)
    carpeta = m1r.correr_demo_redes(cfg)
    assert json.dumps(cfg, sort_keys=True, default=str) == original  # la cfg del llamador no cambia
    e = vistas[0]
    assert Path(e["carpeta"]).name.endswith("_demo") and Path(e["modelos"]).name.endswith("_demo")
    assert e["carpeta"] != e["modelos"] and e["carpeta"] != cfg["experimento"]["carpeta"]
    assert Path(carpeta).resolve() == Path(e["carpeta"]).resolve() and (carpeta / "summary.json").is_file()
    assert (carpeta / "semillas" / "red_mlp_seed0.json").is_file()
    assert huellas(*VERSIONADO) == antes
    salida = capsys.readouterr().out
    assert "Modo en vivo" in salida and str(carpeta) not in salida and e["modelos"] not in salida
    assert tempfile.gettempdir() not in salida and m1r.ROTULO_TEMPORAL in salida
    t = m1r.resultado_demo(carpeta)
    assert t.iloc[0]["modelo"] == "red_mlp" and t.iloc[0]["MASE"] > 0
    assert not Path(e["modelos"]).exists()  # los `.pt` de la demo no quedan
    import shutil

    shutil.rmtree(carpeta, ignore_errors=True)


def test_correr_demo_redes_en_la_carpeta_pedida_y_exige_el_sufijo_demo(mesa, tmp_path):
    cfg = cfg_diminuta(mesa, tmp_path, DEMO_MLP)
    with pytest.raises(ValueError, match="_demo"):
        m1r.correr_demo_redes(cfg, tmp_path / "resultados")
    assert not (tmp_path / "resultados" / "summary.json").exists()
    elegida = tmp_path / "mia_demo"
    assert m1r.correr_demo_redes(cfg, elegida) == elegida and (elegida / "summary.json").is_file()


def test_correr_demo_redes_una_oficial_no_se_deja_pasar_como_demo(mesa, tmp_path):
    cfg = apply_overrides(cfg_diminuta(mesa, tmp_path, DEMO_MLP), ["experimento.redes=[red_mlp]"])
    with pytest.raises(ValueError):
        m1r.correr_demo_redes(cfg)  # con `redes` en lista es la corrida oficial: sus guardas la rechazan


def test_la_gru_de_la_demo_tambien_corre_y_su_semilla_se_compara(mesa, tmp_path):
    cfg = cfg_diminuta(mesa, tmp_path, DEMO_GRU)
    carpeta = m1r.correr_demo_redes(cfg)
    assert m1r.nombre_de_red(cfg) == "red_gru" and (carpeta / "semillas" / "red_gru_seed0.json").is_file()
    if (OFICIAL / "semillas" / "red_gru_seed0.json").exists():
        t = m1r.frente_a_la_oficial(carpeta)
        assert list(t["modelo"]) == ["red_gru"] and t.loc[0, "MASE oficial"] == m1r.semilla_oficial("red_gru", 0)
    import shutil

    shutil.rmtree(carpeta, ignore_errors=True)


def test_config_del_repositorio_no_cambia_con_la_demo():
    """La demo trabaja sobre una copia: `load_config` de nuevo da lo mismo que antes (sin estado compartido)."""
    a = load_config(DEMO_MLP)
    m1r.nombre_de_red(a)
    assert load_config(DEMO_MLP) == a
