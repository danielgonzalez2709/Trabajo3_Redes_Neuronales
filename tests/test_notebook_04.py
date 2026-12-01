"""Notebook `04_m2` (núcleo §5.10, JO-10 parte 2): estructura de celdas (cero lógica), cifras que coinciden con los JSON
guardados y comparación de la demo con la corrida de referencia. No entrena nada ni usa red."""

from __future__ import annotations

import ast
import io
import json
import re
from pathlib import Path

import pytest

from src.comun import notebooks
from src.m2_conduccion import marca_demo
from src.m2_conduccion import notebook as nb_m2

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / "notebooks" / "04_m2.py"
CONFIG = "configs/m2/demo.yaml"
RESULTADOS = RAIZ / "results" / "data" / "m2"
FIGURAS = RAIZ / "blog" / "docs" / "figures" / "m2"
TOPE_BYTES_FIGURA = 200_000          # por imagen devuelta
TOPE_BYTES_IPYNB = 1_000_000


def _json(ruta: Path) -> dict | list:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _celdas() -> list:
    import jupytext

    return list(jupytext.read(FUENTE).cells)


def _codigo() -> list[str]:
    return [c.source for c in _celdas() if c.cell_type == "code"]


def _coma(x: float, dec: int = 3) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


# ---------------------------------------------------------------------------------------------------- estructura
def test_la_fuente_esta_en_formato_percent_de_jupytext():
    texto = FUENTE.read_text(encoding="utf-8")
    assert "format_name: percent" in texto.split("# ---", 2)[1] and texto.count("# %%") >= 10
    assert texto.startswith("# ---\n# jupyter:") or texto.startswith("# ---\r\n# jupyter:")


def test_primera_celda_markdown_es_el_titulo_con_el_equivalente_en_terminal():
    primera = _celdas()[0]
    assert primera.cell_type == "markdown"
    assert "# 04 · M2 — Conducción distractiva" in primera.source
    assert f"python run.py m2 --config {CONFIG}" in primera.source


def test_el_markdown_inicial_dice_donde_estan_las_secciones_2_5_y_6_de_la_plantilla():
    inicial = _celdas()[0].source
    assert "secciones 2, 5 y 6" in inicial and "blog" in inicial and "06" in inicial


def test_la_matriz_de_confusion_se_rotula_como_modelo_final_y_los_modelos_como_media_de_30_semillas():
    textos = {c.source for c in _celdas() if c.cell_type == "markdown"}
    interp = next(s for s in textos if s.lstrip().startswith("## Interpretabilidad"))
    assert "semilla 0" in interp and "modelo final" in interp
    modelos = next(s for s in textos if s.lstrip().startswith("## Modelos"))
    assert "media" in modelos and "30 semillas" in modelos


def test_primera_celda_de_codigo_define_config_y_set_con_las_claves_de_la_demo():
    espacio: dict = {}
    codigo = _codigo()[0]
    exec(codigo, espacio)  # noqa: S102 - celda de parámetros del propio repo
    assert espacio["CONFIG"] == CONFIG and espacio["SET"] == {}
    for clave in ("entrada.max_por_clase", "entrenamiento.epocas_max", "semillas.n_corridas", "modelos.ajuste_fino.ejecutar"):
        assert clave in codigo


def test_el_ejemplo_comentado_de_set_se_resuelve_con_el_cargador_del_cli(capsys):
    cfg = notebooks.config_notebook(CONFIG, {"entrada.max_por_clase": 8, "entrenamiento.epocas_max": 2,
                                              "semillas.n_corridas": 1, "modelos.ajuste_fino.ejecutar": False})
    assert cfg["entrada"]["max_por_clase"] == 8 and cfg["modelos"]["ajuste_fino"]["ejecutar"] is False
    assert "Configuración final resuelta:" in capsys.readouterr().out


def test_segunda_celda_de_codigo_resuelve_e_imprime_la_config():
    codigo = _codigo()[1]
    assert "config_notebook(CONFIG, SET)" in codigo
    assert "cfg" not in codigo.replace("config_notebook", "")                # sin variable sin uso
    assert "carpeta temporal" in codigo                                      # por qué la ruta sale de la salida de `correr_demo`


def test_hay_una_celda_markdown_de_prediccion_antes_de_ejecutar_la_demo():
    celdas = _celdas()
    pred = [i for i, c in enumerate(celdas) if c.cell_type == "markdown" and "### Predicción antes de ejecutar" in c.source]
    assert len(pred) == 1
    texto = celdas[pred[0]].source
    assert "Cambio que hago (`SET`)" in texto and "Qué espero que pase con la métrica y por qué" in texto
    assert "Qué contrastaré con la corrida de referencia" in texto
    primera_ejecucion = next(i for i, c in enumerate(celdas) if c.cell_type == "code" and "correr_demo(" in c.source and "import" not in c.source)
    assert pred[0] < primera_ejecucion


def test_una_celda_corre_la_demo_en_carpeta_temporal_y_otra_compara_con_la_referencia():
    codigo = _codigo()
    corre = [c for c in codigo if "correr_demo(" in c and "import" not in c]
    assert len(corre) == 1 and '"subcomando": "m2"' in corre[0] and "CONFIG" in corre[0] and "SET" in corre[0]
    assert '"salida_temporal": "salida.carpeta"' in corre[0]                 # nunca escribe en lo versionado
    compara = [c for c in codigo if "comparar_con_referencia(" in c]
    assert len(compara) == 1 and codigo.index(corre[0]) < codigo.index(compara[0])


def test_el_notebook_recorre_las_secciones_de_la_plantilla_y_los_modelos():
    titulos = " ".join(c.source for c in _celdas() if c.cell_type == "markdown")
    for seccion in ("Ficha del conjunto", "Variable objetivo", "Estructura y heterogeneidad", "Veredicto de las hipótesis",
                    "Modelos", "Interpretabilidad", "Alertas"):
        assert seccion in titulos, seccion


def test_el_notebook_no_tiene_logica_propia():
    """Cero lógica (§5.10): ni funciones, ni clases, ni bucles, ni condicionales, ni comprensiones."""
    prohibidos = (ast.FunctionDef, ast.ClassDef, ast.For, ast.While, ast.If, ast.ListComp, ast.DictComp, ast.SetComp,
                  ast.GeneratorExp, ast.Lambda, ast.Try, ast.BinOp)
    for celda in _codigo():
        arbol = ast.parse(celda)
        assert not [n for n in ast.walk(arbol) if isinstance(n, prohibidos)], celda


def test_el_notebook_no_escribe_cifras_de_resultados_a_mano():
    """Las cifras salen de archivos: ni en las celdas de código ni en el markdown aparece un F1 o una exactitud literal."""
    for celda in _celdas():
        if celda.cell_type == "markdown" and "Predicción antes de ejecutar" in celda.source:
            continue                                                         # la predicción es del autor, antes de ejecutar
        assert not any(x in celda.source for x in ("0,735", "0,382", "0,727", "0,521")), celda.source


def test_la_demo_de_m2_redirige_toda_su_salida_a_una_sola_carpeta_ignorada():
    from src.comun.config import load_config

    cfg = load_config(RAIZ / CONFIG)
    assert cfg["salida"]["carpeta"] == "results/data/m2_demo"
    args = notebooks._argumentos({"subcomando": "m2", "config": CONFIG, "salida_temporal": "salida.carpeta"}, {}, "/tmp/x")
    assert "salida.carpeta=/tmp/x" in args


# ---------------------------------------------------------------------------------------------------- cifras = JSON
def test_ficha_coincide_con_ficha_json(capsys):
    ficha = _json(RESULTADOS / "eda" / "ficha.json")
    tabla = nb_m2.ficha_conjunto()
    salida = capsys.readouterr().out
    valores = dict(zip(tabla["campo"], tabla["valor"]))
    assert valores["legibles (registros)"] == ficha["n_registros"]
    assert valores["ilegibles"] == ficha["conteos"]["ilegibles"]
    assert valores["imágenes en el zip"] == ficha["conteos"]["total_en_zip"]
    assert ficha["url"] in salida and ficha["sha256"] in salida


def test_balance_y_particion_coinciden_con_los_archivos(capsys):
    tabla = nb_m2.balance_y_particion()
    part = _json(RESULTADOS / "particion" / "resumen.json")
    salida = capsys.readouterr().out
    assert set(tabla["clase"]) >= {"safe_driving", "turning"}
    assert int(tabla["n_prueba"].sum()) == part["conteos_split"]["prueba"]
    assert int(tabla["n_train"].sum()) == part["conteos_split"]["train"]
    assert str(part["n_grupos"]) in salida and part["huella_particion"][:12] in salida
    assert str(part["pares_que_cruzan_splits"]) in salida


def test_hipotesis_lista_los_veredictos_tal_como_estan_en_el_json(capsys):
    tabla = nb_m2.veredicto_hipotesis()
    hip = _json(RESULTADOS / "eda" / "hipotesis.json")
    assert list(tabla["id"]) == [h["id"] for h in hip]
    assert list(tabla["veredicto"]) == [h["veredicto"] for h in hip]
    assert "H-M2-1" in capsys.readouterr().out


def test_tabla_de_modelos_coincide_con_summary_json(capsys):
    tabla = nb_m2.tabla_modelos()
    resumen = _json(RESULTADOS / "summary.json")
    assert list(tabla["modelo"]) == ["logistica", "cnn_propia", "ajuste_fino"]
    for _, fila in tabla.iterrows():
        m = resumen[fila["modelo"]]["metricas"]["f1_macro"]
        assert fila["f1_macro_media"] == pytest.approx(m["media"]) and fila["f1_macro_desviacion"] == pytest.approx(m["desviacion"])
        assert f"{_coma(m['media'])} ± {_coma(m['desviacion'])}" in fila["f1_macro"]
        assert fila["n_corridas"] == resumen[fila["modelo"]]["n_corridas"]
        assert fila["n_parametros"] == resumen[fila["modelo"]]["n_parametros"]
    salida = capsys.readouterr().out
    assert "ajuste_fino" in salida and "30" in salida


def test_tabla_de_alertas_coincide_con_resumen_json(capsys):
    tabla = nb_m2.tabla_alertas()
    res = _json(RESULTADOS / "alertas" / "resumen.json")["umbral_por_costo"]
    assert list(tabla["c"]) == [float(c) for c in res]
    for _, fila in tabla.iterrows():
        e = res[str(int(fila["c"]))]
        assert fila["umbral"] == pytest.approx(e["umbral"])
        assert fila["falsas_alarmas_por_1000"] == pytest.approx(e["prueba"]["fa_por_1000"])
        assert fila["no_detectadas_por_1000"] == pytest.approx(e["prueba"]["nd_por_1000"])
        assert fila["tasa_alertas"] == pytest.approx(e["tasa_alertas_prueba"])
    assert "umbral" in capsys.readouterr().out


def test_matriz_de_confusion_se_imprime_desde_metricas_prueba(capsys):
    tabla = nb_m2.matriz_confusion("ajuste_fino")
    datos = _json(RESULTADOS / "interpretabilidad" / "metricas_prueba.json")
    assert tabla.to_numpy().tolist() == datos["modelos"]["ajuste_fino"]["matriz_confusion"]
    assert list(tabla.index) == datos["orden_clases"] and list(tabla.columns) == datos["orden_clases"]
    assert "exactitud" in capsys.readouterr().out


def _figuras_del_notebook() -> list[str]:
    return re.findall(r'mostrar_figura\("([^"]+)"\)', FUENTE.read_text(encoding="utf-8"))


def test_el_notebook_muestra_las_figuras_esperadas():
    assert len(_figuras_del_notebook()) >= 5


@pytest.mark.parametrize("nombre", sorted(set(_figuras_del_notebook())))
def test_mostrar_figura_devuelve_imagen_reducida_y_liviana(nombre):
    from IPython.display import Image
    from PIL import Image as PIL

    img = nb_m2.mostrar_figura(nombre)
    assert isinstance(img, Image)
    with PIL.open(io.BytesIO(img.data)) as im:
        assert im.format == "JPEG"
        assert im.width <= nb_m2.ANCHO_FIGURA
    assert len(img.data) < TOPE_BYTES_FIGURA, len(img.data)


def test_mostrar_figura_respeta_el_ancho_pedido_y_no_agranda():
    from PIL import Image as PIL

    with PIL.open(FIGURAS / "matriz_confusion_ajuste_fino.png") as original:
        ancho_original = original.width
    with PIL.open(io.BytesIO(nb_m2.mostrar_figura("matriz_confusion_ajuste_fino.png", ancho=300).data)) as im:
        assert im.width == 300
    with PIL.open(io.BytesIO(nb_m2.mostrar_figura("matriz_confusion_ajuste_fino.png", ancho=10_000).data)) as im:
        assert im.width == ancho_original


def test_el_ipynb_versionado_pesa_menos_de_1_mb():
    ruta = RAIZ / "notebooks" / "04_m2.ipynb"
    if not ruta.is_file():
        pytest.skip("el .ipynb se genera con `run.py notebooks`")
    assert ruta.stat().st_size < TOPE_BYTES_IPYNB, ruta.stat().st_size


def test_mostrar_figura_inexistente_lo_dice_sin_fallar(capsys):
    assert nb_m2.mostrar_figura("no_existe.png") is None
    assert "no_existe.png" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------------- comparación
def _resumen_demo(carpeta: Path, filas: list | None = None) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / "resumen_demo.json"

    def fila(nombre, d, e, nd):
        return {"modelo": nombre, "f1_macro_demo": d, "exactitud_demo": e, "n_corridas_demo": nd, "n_prueba_demo": 50,
                "f1_macro_referencia": 0.5, "exactitud_referencia": 0.6, "n_corridas_referencia": 30 if nd else 1,
                "tiempo_s": 5.0 if nd else None, "nota": ""}

    ruta.write_text(json.dumps({"filas": filas if filas is not None else
                                [fila("logistica", None, None, None), fila("cnn_propia", 0.1, 0.2, 2), fila("ajuste_fino", 0.3, 0.4, 2)],
                                "nota": "La demo usa un submuestreo", "referencia": "results/data/m2/summary.json",
                                "max_por_clase": 10, "epocas_max": 3, "device": "cpu", "semillas": 2}), encoding="utf-8")
    return ruta


def test_comparar_devuelve_una_fila_por_modelo_y_lo_imprime(tmp_path, capsys):
    ruta = _resumen_demo(tmp_path / "demo")
    tabla = nb_m2.comparar_con_referencia(ruta.parent)
    assert list(tabla["modelo"]) == ["logistica", "cnn_propia", "ajuste_fino"]
    fila = tabla[tabla["modelo"] == "ajuste_fino"].iloc[0]
    assert fila["f1_macro_demo"] == pytest.approx(0.3) and fila["f1_macro_referencia"] == pytest.approx(0.5)
    assert fila["diferencia_f1_macro"] == pytest.approx(-0.2)
    log = tabla[tabla["modelo"] == "logistica"].iloc[0]
    assert log["f1_macro_demo"] != log["f1_macro_demo"]                      # NaN: no se recalcula
    salida = capsys.readouterr().out
    assert "0,300" in salida and "0,500" in salida and "no se recalcula" in salida
    assert "2 semilla" in salida and "30 semilla" in salida                  # presupuesto de cada corrida
    assert str(tmp_path) not in salida                                       # nunca imprime la ruta temporal


def test_comparar_acepta_el_resultado_de_correr_demo(tmp_path, capsys):
    ruta = _resumen_demo(tmp_path / "tmp_demo")
    res = {"estado": "ok", "salida": f"== cnn_propia ==\n{marca_demo.linea_resumen(ruta)}\n"}
    tabla = nb_m2.comparar_con_referencia(res)
    assert len(tabla) == 3


def test_la_ruta_se_busca_por_la_marca_y_toma_la_ultima_linea_candidata(tmp_path):
    vieja = _resumen_demo(tmp_path / "vieja")
    nueva = _resumen_demo(tmp_path / "nueva")
    salida = "\n".join(["ruido", marca_demo.linea_resumen(vieja), "  otra/ruta/resumen_demo.json", marca_demo.linea_resumen(nueva), "fin"])
    assert nb_m2._ruta_resumen_demo({"estado": "ok", "salida": salida}) == nueva
    assert nb_m2._ruta_resumen_demo({"estado": "ok", "salida": "  otra/ruta/resumen_demo.json\n"}) is None   # sin marca no hay ruta


def test_la_salida_real_de_demo_imprimir_y_la_marca_dan_la_ruta(tmp_path, capsys):
    """Con las funciones reales de `demo.py`: la salida que imprime `main` (tabla + marca) se interpreta bien."""
    from src.m2_conduccion import demo

    ruta = _resumen_demo(tmp_path / "res")
    demo.imprimir(json.loads(ruta.read_text(encoding="utf-8")))
    print(marca_demo.linea_resumen(ruta))
    salida = capsys.readouterr().out
    assert nb_m2._ruta_resumen_demo({"estado": "ok", "salida": salida}) == ruta


def test_la_marca_es_una_constante_unica_de_demo():
    assert marca_demo.MARCA_RESUMEN == "RESUMEN_DEMO="
    fuente = (RAIZ / "src" / "m2_conduccion" / "demo.py").read_text(encoding="utf-8")
    assert "marca_demo" in fuente and "linea_resumen(" in fuente


def test_una_red_no_ejecutada_se_rotula_como_tal_y_la_logistica_como_no_recalculada(tmp_path, capsys):
    def fila(nombre, d):
        return {"modelo": nombre, "f1_macro_demo": d, "exactitud_demo": d, "n_corridas_demo": None if d is None else 1,
                "n_prueba_demo": 5, "f1_macro_referencia": 0.5, "exactitud_referencia": 0.6, "n_corridas_referencia": 30,
                "tiempo_s": None, "nota": ""}

    ruta = _resumen_demo(tmp_path / "d", filas=[fila("logistica", None), fila("cnn_propia", 0.2), fila("ajuste_fino", None)])
    tabla = nb_m2.comparar_con_referencia(ruta.parent)
    salida = capsys.readouterr().out
    lineas = {x.split()[0]: x for x in salida.splitlines() if x.split() and x.split()[0] in nb_m2.MODELOS}
    assert "no se recalcula" in lineas["logistica"] and "no ejecutada" not in lineas["logistica"]
    assert "no ejecutada en la demo" in lineas["ajuste_fino"] and "no se recalcula" not in lineas["ajuste_fino"]
    assert "0,200" in lineas["cnn_propia"]
    assert len(tabla) == 3


def test_una_red_ausente_de_las_filas_se_avisa(tmp_path, capsys):
    """Con `modelos.<red>.ejecutar = false` la demo no escribe la fila de esa red."""
    def fila(nombre, d):
        return {"modelo": nombre, "f1_macro_demo": d, "exactitud_demo": d, "n_corridas_demo": None if d is None else 1,
                "n_prueba_demo": 5, "f1_macro_referencia": 0.5, "exactitud_referencia": 0.6, "n_corridas_referencia": 30,
                "tiempo_s": None, "nota": ""}

    ruta = _resumen_demo(tmp_path / "d", filas=[fila("logistica", None), fila("cnn_propia", 0.2)])
    nb_m2.comparar_con_referencia(ruta.parent)
    salida = capsys.readouterr().out
    assert "no ejecutada en la demo" in salida and "ajuste_fino" in salida


@pytest.mark.parametrize("res", [{"estado": "pendiente"}, {"estado": "timeout", "salida": ""}, {"estado": "error", "salida": "x"}])
def test_comparar_si_la_demo_no_termino_lo_dice_sin_fallar(res, capsys):
    assert len(nb_m2.comparar_con_referencia(res)) == 0
    assert res["estado"] in capsys.readouterr().out


def test_comparar_sin_resumen_no_falla(tmp_path, capsys):
    assert len(nb_m2.comparar_con_referencia(tmp_path / "no_hay")) == 0
    assert "resumen_demo.json" in capsys.readouterr().out


def test_el_modulo_no_importa_torch_ni_entrena():
    """Solo lee JSON/CSV y figuras: no carga torch (un solo proceso con torch a la vez)."""
    arbol = ast.parse((RAIZ / "src" / "m2_conduccion" / "notebook.py").read_text(encoding="utf-8"))
    importados = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Import):
            importados |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            importados.add(n.module or "")
    assert not {m for m in importados if m.split(".")[0] == "torch"}
    assert {m for m in importados if m.startswith("src")} <= {"src.m2_conduccion.marca_demo"}   # módulo liviano, sin torch
    marca = ast.parse((RAIZ / "src" / "m2_conduccion" / "marca_demo.py").read_text(encoding="utf-8"))
    assert not [n for n in ast.walk(marca) if isinstance(n, (ast.Import, ast.ImportFrom)) and "torch" in ast.dump(n)]


# ---------------------------------------------------------------------------------------------------- archivos ausentes
@pytest.mark.parametrize("llamada", [
    lambda d: nb_m2.ficha_conjunto(d / "eda"),
    lambda d: nb_m2.balance_y_particion(d),
    lambda d: nb_m2.veredicto_hipotesis(d / "eda"),
    lambda d: nb_m2.tabla_modelos(d / "summary.json"),
    lambda d: nb_m2.matriz_confusion("ajuste_fino", d / "interpretabilidad"),
    lambda d: nb_m2.tabla_alertas(d / "alertas" / "resumen.json"),
], ids=["ficha", "balance", "hipotesis", "modelos", "matriz", "alertas"])
def test_si_falta_el_archivo_devuelve_tabla_vacia_y_avisa(llamada, tmp_path, capsys):
    tabla = llamada(tmp_path / "no_hay")
    assert len(tabla) == 0
    assert "No se encontr" in capsys.readouterr().out


def test_tabla_de_modelos_con_un_modelo_ausente_avisa_y_sigue(tmp_path, capsys):
    resumen = _json(RESULTADOS / "summary.json")
    del resumen["cnn_propia"]
    ruta = tmp_path / "summary.json"
    ruta.write_text(json.dumps(resumen), encoding="utf-8")
    tabla = nb_m2.tabla_modelos(ruta)
    assert list(tabla["modelo"]) == ["logistica", "ajuste_fino"]
    assert "cnn_propia" in capsys.readouterr().out


def test_matriz_de_confusion_con_modelo_ausente_avisa_y_sigue(capsys):
    tabla = nb_m2.matriz_confusion("no_existe")
    assert len(tabla) == 0
    assert "no_existe" in capsys.readouterr().out
