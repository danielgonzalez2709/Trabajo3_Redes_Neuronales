"""JO-10 (parte 3): figuras mínimas comunes del Anexo para las dos redes finales de M2 (arquitectura, curvas, búsqueda y cajas
entre semillas). Solo leen ``results/data/m2/``; no entrenan ni recalculan nada.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "results" / "data" / "m2"
REDES = ("cnn_propia", "ajuste_fino")
ARCHIVOS = {"arquitectura_cnn_propia.png", "arquitectura_ajuste_fino.png", "curvas_cnn_propia.png", "curvas_ajuste_fino.png",
            "busqueda_hpo.png", "cajas_f1_semillas.png"}


def _json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture(scope="module", autouse=True)
def _datos_reales():
    if not (RES / "summary.json").is_file():
        pytest.skip("faltan los resultados de M2 en results/data/m2/")


def _fuente() -> str:
    return _json(RES / "eda" / "ficha.json")["fuente"]


def _textos(fig) -> str:
    return "\n".join(t.get_text() for t in fig.findobj(lambda a: hasattr(a, "get_text") and callable(a.get_text)))


# --------------------------------------------------------------------------- (a) arquitectura
@pytest.mark.parametrize("red", REDES)
def test_arquitectura_muestra_dimensiones_y_parametros_del_json(red):
    from src.viz import figs_m2
    a = _json(RES / "arquitectura" / f"{red}.json")
    fig = figs_m2.figura_arquitectura(a, red)
    texto = _textos(fig)
    assert "3×224×224" in texto and f"Salida: {a['salida'][0]} (un logit por clase)" in texto   # entrada y salida
    total = a["n_parametros"]["totales"]
    assert f"{total:,}".replace(",", ".") in texto                                 # total con punto de miles
    assert "ReLU" in texto
    # parámetros de cada bloque que se dibuja == suma de las capas del JSON (nada se pierde al agrupar)
    grupos = figs_m2.agrupar_capas(a["capas"])
    assert sum(g["parametros"] for g in grupos) == total
    assert sum(g["entrenables"] for g in grupos) == a["n_parametros"]["entrenables"]


def test_arquitectura_ajuste_fino_distingue_lo_congelado():
    from src.viz import figs_m2
    a = _json(RES / "arquitectura" / "ajuste_fino.json")
    capas = json.loads(json.dumps(a["capas"]))
    for c in capas:                                    # fixture mínimo: layer1 congelada
        if c["nombre"] == "base.layer1":
            c["entrenables"] = 0
    g = {x["nombre"]: x for x in figs_m2.agrupar_capas(capas)}
    assert g["base.layer1"]["entrenables"] == 0 and g["base.layer1"]["parametros"] > 0
    layer1 = sum(c["parametros"] for c in a["capas"] if c["nombre"] == "base.layer1")
    otro = dict(a, capas=capas, n_parametros={"entrenables": a["n_parametros"]["entrenables"] - layer1,
                                              "totales": a["n_parametros"]["totales"]})
    assert "congelad" in _textos(figs_m2.figura_arquitectura(otro, "ajuste_fino")).lower()


# --------------------------------------------------------------------------- (b) curvas
@pytest.mark.parametrize("red", REDES)
def test_curvas_marcan_la_epoca_elegida_del_json(red):
    from src.viz import figs_m2
    c = _json(RES / "curvas" / f"{red}.json")
    f1 = c["f1_macro_val"]
    assert c["epoca_parada"] == int(np.argmax(f1)) + 1                            # convención: épocas desde 1
    fig = figs_m2.figura_curvas(c, red, _fuente(), paciencia=5)
    verticales = [ln.get_xdata()[0] for ax in fig.axes for ln in ax.lines
                  if len(ln.get_xdata()) == 2 and ln.get_xdata()[0] == ln.get_xdata()[1]]
    assert c["epoca_parada"] in verticales and len(f1) in verticales
    n_curvas = [len(ln.get_xdata()) for ax in fig.axes for ln in ax.lines if len(ln.get_xdata()) > 2]
    assert n_curvas and set(n_curvas) == {len(c["perdida_train"])}
    assert str(c["epoca_parada"]) in _textos(fig)


# --------------------------------------------------------------------------- (c) búsqueda
def _ensayos():
    r2 = _json(RES / "hpo_ensayos.json")
    r1 = _json(RES / "hpo_ensayos_cnn_propia_ronda1.json")
    return r1["cnn_propia"]["ensayos"], r2["cnn_propia"]["ensayos"], r2["ajuste_fino"]["ensayos"]


def test_busqueda_un_punto_por_ensayo():
    from src.viz import figs_m2
    r1, r2, af = _ensayos()
    assert (len(r1), len(r2), len(af)) == (15, 15, 10)
    fig = figs_m2.figura_busqueda(r1, r2, af, _fuente())
    n_por_eje = [sum(len(c.get_offsets()) for c in ax.collections if c.get_label() and not c.get_label().startswith("_")
                     and "Mejor" not in c.get_label()) for ax in fig.axes]
    assert n_por_eje == [30, 10]
    # los valores dibujados son los de los JSON
    ys = sorted(float(y) for c in fig.axes[0].collections if "Ronda" in (c.get_label() or "") for y in c.get_offsets()[:, 1])
    esperado = sorted([e["f1_macro_validacion"] for e in r1 + r2])
    assert np.allclose(ys, esperado)
    assert "Ronda 1" in _textos(fig) and "Ronda 2" in _textos(fig)


# --------------------------------------------------------------------------- (d) cajas
def test_cajas_30_valores_por_red_y_media_de_summary():
    from src.viz import figs_m2
    s = _json(RES / "summary.json")
    f1 = {r: figs_m2.f1_por_semilla(RES / "semillas", r) for r in REDES}
    for r in REDES:
        assert len(f1[r]) == 30 == len(s[r]["semillas"])
        assert np.isclose(np.mean(f1[r]), s[r]["metricas"]["f1_macro"]["media"], atol=1e-12)
        assert np.isclose(np.std(f1[r], ddof=1), s[r]["metricas"]["f1_macro"]["desviacion"], atol=1e-12)
    fig = figs_m2.figura_cajas(f1, s["logistica"]["metricas"]["f1_macro"]["media"], _fuente())
    assert len(fig.axes[0].patches) >= 2                                           # cajas (PathPatch)
    assert "determinista" in _textos(fig).lower()


# --------------------------------------------------------------------------- generador
def test_generar_modelos_escribe_las_seis_figuras(tmp_path):
    from src.viz import figs_m2
    rutas = figs_m2.generar_modelos(RES, tmp_path)
    assert {r.name for r in rutas} == ARCHIVOS and all(r.stat().st_size > 0 for r in rutas)
    with pytest.raises(FileNotFoundError, match="semillas"):
        figs_m2.generar_modelos(tmp_path / "no_existe", tmp_path / "f")


def test_generar_llama_a_generar_modelos_con_carpetas_redirigidas(tmp_path):
    """``generar(...)`` con todas las carpetas pedidas produce las seis figuras comunes en la carpeta de salida indicada."""
    from src.viz import figs_m2
    destino = tmp_path / "figuras"
    particion, interp, alertas = RES / "particion", RES / "interpretabilidad", RES / "alertas"
    if not (particion / "frontera.csv").is_file() or not interp.is_dir() or not alertas.is_dir():
        pytest.skip("faltan resultados de JO-3, JO-7 o JO-8")
    rutas = figs_m2.generar(particion, destino, RAIZ / "data" / "processed" / "m2", interp, alertas, RES)
    assert ARCHIVOS <= {r.name for r in rutas}
    assert all((destino / n).is_file() for n in ARCHIVOS)


def test_las_figuras_versionadas_estan_y_generar_sin_argumentos_las_incluye():
    destino = RAIZ / "blog" / "docs" / "figures" / "m2"
    assert all((destino / n).is_file() for n in ARCHIVOS)
    from src.viz import figs_m2
    import inspect
    assert "carpeta_modelos" in inspect.signature(figs_m2.generar).parameters


# --------------------------------------------------------------------------- pie con el nombre del conjunto
def test_el_pie_toma_el_nombre_del_conjunto_de_la_ficha():
    from src.viz import figs_m2
    fuente = _fuente()
    assert fuente in figs_m2.pie_fuente(fuente)
    c = _json(RES / "curvas" / "cnn_propia.json")
    assert fuente in _textos(figs_m2.figura_curvas(c, "cnn_propia", fuente, paciencia=5))
    r1, r2, af = _ensayos()
    assert fuente in _textos(figs_m2.figura_busqueda(r1, r2, af, fuente))
    assert "Driver Distraction" not in Path(figs_m2.__file__).read_text(encoding="utf-8")   # el nombre no se escribe a mano


# --------------------------------------------------------------------------- rótulos legibles
def test_las_cajas_de_arquitectura_usan_rotulos_legibles():
    from src.viz import figs_m2
    a = _json(RES / "arquitectura" / "ajuste_fino.json")
    texto = _textos(figs_m2.figura_arquitectura(a, "ajuste_fino"))
    for esperado in ("layer1 (bloques residuales)", "GAP", "Dropout", "Lineal", "factor de lr de la cabeza", "decaimiento de pesos"):
        assert esperado in texto
    assert "weight_decay" not in texto and "factor_lr_cabeza" not in texto


# --------------------------------------------------------------------------- agrupar_capas
def test_agrupar_capas_lista_vacia_y_nombre_desconocido():
    from src.viz import figs_m2
    assert figs_m2.agrupar_capas([]) == []
    assert figs_m2._clave_grupo("extractor.conv3") == ("extractor.bloque3", "Bloque convolucional 3")
    assert figs_m2._clave_grupo("base.bn1")[0] == "base.tallo"
    assert figs_m2._clave_grupo("capa.rara") == ("capa.rara", "capa.rara")
    capa = {"nombre": "capa.rara", "tipo": "X", "forma_salida": [1], "activacion": "ninguna", "parametros": 3, "entrenables": 3}
    g = figs_m2.agrupar_capas([capa])
    assert len(g) == 1 and g[0]["etiqueta"] == "capa.rara" and g[0]["parametros"] == 3


# --------------------------------------------------------------------------- búsqueda: numeración
def test_busqueda_numera_desde_1_y_la_ronda_2_sigue_a_la_1():
    from src.viz import figs_m2
    r1, r2, af = _ensayos()
    fig = figs_m2.figura_busqueda(r1, r2, af, _fuente())
    xs = [c.get_offsets()[:, 0] for c in fig.axes[0].collections if "Ronda" in (c.get_label() or "")]
    assert sorted(np.concatenate(xs)) == list(range(1, 31))
    assert sorted(fig.axes[1].collections[0].get_offsets()[:, 0]) == list(range(1, 11))
    assert fig.axes[0].get_xlim()[0] == 0.5


# --------------------------------------------------------------------------- casos borde con fixtures sintéticos mínimos
def test_cajas_con_una_sola_semilla_no_produce_nan(tmp_path):
    from src.viz import figs_m2
    fig = figs_m2.figura_cajas({"cnn_propia": [0.4], "ajuste_fino": [0.7, 0.72, 0.74]}, 0.5, "Fuente de prueba")
    texto = _textos(fig)
    assert "nan" not in texto.lower() and "desviación no disponible: 1 semilla" in texto
    figs_m2.guardar_figura(fig, tmp_path / "c.png")


def test_cajas_sin_logistica_solo_dibuja_las_redes():
    from src.viz import figs_m2
    fig = figs_m2.figura_cajas({"cnn_propia": [0.3, 0.4], "ajuste_fino": [0.7, 0.8]}, None, "Fuente de prueba")
    texto = _textos(fig)
    assert "Logística" not in texto and "determinista" not in texto.lower()
    assert len(fig.axes[0].get_xticks()) == 2


def test_curvas_de_una_epoca_y_sin_paciencia():
    from src.viz import figs_m2
    curvas = {"perdida_train": [1.2], "perdida_val": [1.3], "f1_macro_val": [0.5], "epoca_parada": 1}
    fig = figs_m2.figura_curvas(curvas, "cnn_propia", "Fuente de prueba")          # paciencia ausente
    texto = _textos(fig)
    assert "Mejor época (1)" in texto and "fin en la época 1" in texto
    assert "tras" not in texto.split("El entrenamiento se detiene")[1].split("el F1")[0]


def test_generar_modelos_sin_logistica_ni_paciencia(tmp_path):
    """Copia mínima de results/data/m2 sin la logística de summary.json y sin ``paciencia`` en hpo_ensayos.json."""
    from src.viz import figs_m2
    res = tmp_path / "m2"
    for r in REDES:
        for sub in ("arquitectura", "curvas"):
            (res / sub).mkdir(parents=True, exist_ok=True)
            (res / sub / f"{r}.json").write_text((RES / sub / f"{r}.json").read_text(encoding="utf-8"), encoding="utf-8")
        (res / "semillas").mkdir(exist_ok=True)
        for k in range(2):                                             # dos semillas por red bastan
            (res / "semillas" / f"{r}_seed{k}.json").write_text(
                (RES / "semillas" / f"{r}_seed{k}.json").read_text(encoding="utf-8"), encoding="utf-8")
    (res / "eda").mkdir()
    (res / "eda" / "ficha.json").write_text(json.dumps({"fuente": "Fuente de prueba"}), encoding="utf-8")
    hpo = _json(RES / "hpo_ensayos.json")
    for r in hpo:
        if isinstance(hpo[r], dict):
            hpo[r].pop("paciencia", None)
    (res / "hpo_ensayos.json").write_text(json.dumps(hpo), encoding="utf-8")
    for n in ("hpo_ensayos_cnn_propia_ronda1.json",):
        (res / n).write_text((RES / n).read_text(encoding="utf-8"), encoding="utf-8")
    resumen = _json(RES / "summary.json")
    resumen.pop("logistica")
    (res / "summary.json").write_text(json.dumps(resumen), encoding="utf-8")
    rutas = figs_m2.generar_modelos(res, tmp_path / "salida")
    assert {r.name for r in rutas} == ARCHIVOS
