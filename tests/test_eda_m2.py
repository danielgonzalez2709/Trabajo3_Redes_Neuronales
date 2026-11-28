"""Pruebas sin red de src/m2_conduccion/eda.py (JO-2, fase A): análisis descriptivo de M2 (núcleo §5.12, secciones 3 y 4).

Todo con un conjunto de juguete ficticio construido aquí (imágenes 224x224 sintéticas, semilla fija) en ``tmp_path``.
Solo las pruebas ``test_real_*`` leen los archivos reales de M2 y se saltan si no existen.

Definiciones que estas pruebas FIJAN:
  luminancia  Y = 0,299·R + 0,587·G + 0,114·B (BT.601); brillo = media de Y. Rojo puro (255, 0, 0) -> 76,245; blanco -> 255.
  epsilon²    H / (n - 1); con H de Kruskal-Wallis. H = 0 -> 0; separación total de k grupos -> cerca de 1.
  muestra     20 por clase, un solo grupo_duplicado por imagen dentro de la clase y, si se puede, sin repetir grupo entre clases.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from PIL import Image

from src.comun.seeds import make_rng
from src.m2_conduccion import eda

RAIZ = Path(__file__).resolve().parents[1]
CFG_REAL = RAIZ / "configs" / "m2" / "eda.yaml"
CLASES = ["a_clase", "b_clase", "c_clase"]
PRE_VALIDA = {"vehiculo": ["bus", "automovil", "no_determinable"],
              "angulo": ["lateral", "diagonal", "frontal", "no_determinable"]}


# =========================================================================== juguete
def _crear_juguete(raiz: Path, por_clase: int = 30, mezclados: int = 2) -> Path:
    """Índice ficticio: por clase ``por_clase`` grupos de 2 imágenes; ``mezclados`` grupos extra con una imagen de cada clase."""
    rng = np.random.default_rng(7)
    filas, n = [], 0
    carpeta = raiz / "procesado"
    splits = ["train", "validacion", "prueba"]

    def nueva(clase: str, grupo: str, brillo: int) -> None:
        nonlocal n
        n += 1
        ident = f"m2_{n:05d}"
        ruta = carpeta / "imagenes" / clase / f"{ident}.jpg"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.full((224, 224, 3), brillo, dtype=np.uint8)).save(ruta, quality=95)
        filas.append({"id": ident, "archivo": f"imagenes/{clase}/{ident}.jpg", "clase": clase, "grupo_duplicado": grupo,
                      "split": splits[n % 3], "ancho": 640, "alto": 480})

    g = 0
    for k, clase in enumerate(CLASES):
        for _ in range(por_clase):
            g += 1
            for _ in range(2):
                nueva(clase, f"g_{g:05d}", int(np.clip(60 + 40 * k + rng.integers(-10, 10), 0, 255)))
    for _ in range(mezclados):
        g += 1
        for k, clase in enumerate(CLASES):
            nueva(clase, f"g_{g:05d}", 100 + 10 * k)
    pd.DataFrame(filas).to_csv(carpeta / "indice.csv", index=False)
    return carpeta


def _cfg(raiz: Path, por_clase: int = 5) -> dict:
    cfg = yaml.safe_load(CFG_REAL.read_text(encoding="utf-8"))
    cfg["entrada"]["carpeta"] = str(raiz / "procesado")
    cfg["entrada"]["particion_resumen"] = str(raiz / "resumen.json")
    cfg["salida"] = {"carpeta": str(raiz / "eda"), "anotacion": str(raiz / "eda" / "anotacion")}
    cfg["figuras"]["carpeta"] = str(raiz / "figuras")
    cfg["muestra"]["por_clase"] = por_clase
    cfg["revision"].update(por_hoja=5, columnas=5)
    cfg["ejemplos"]["por_clase"] = 3
    (raiz / "resumen.json").write_text(json.dumps({
        "n_imagenes": 1, "n_grupos": 2, "grupo_mas_grande": {"grupo": "g_1", "tamano": 3, "fraccion": 0.1},
        "distribucion_tamanos": {"1": 1}, "imagenes_en_grupos_de_2_o_mas": 5, "pares_entre_clases": {"total": 1},
        "grupos_con_clases_mezcladas": 2, "fuga_residual": {"validacion": {"n": 1}, "prueba": {"n": 1}},
        "huella_particion": "abc", "sha256_indice": "def", "umbrales": {"hamming": 2, "coseno": 0.95}}), encoding="utf-8")
    return cfg


@pytest.fixture
def proyecto(tmp_path: Path) -> tuple[Path, dict, pd.DataFrame]:
    _crear_juguete(tmp_path)
    cfg = _cfg(tmp_path)
    return tmp_path, cfg, pd.read_csv(tmp_path / "procesado" / "indice.csv")


def _escribir_pre_ia(cfg: dict, muestra: pd.DataFrame, vehiculo: str = "bus", angulo: str = "lateral") -> Path:
    ruta = Path(cfg["salida"]["anotacion"]) / cfg["anotacion"]["pre_anotacion"]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"id": muestra["id"], "vehiculo_ia": vehiculo, "angulo_ia": angulo}).to_csv(ruta, index=False)
    return ruta


# =========================================================================== luminancia y estadística
def test_luminancia_valores_conocidos():
    coef = [0.299, 0.587, 0.114]
    rojo = np.zeros((4, 4, 3), np.uint8)
    rojo[..., 0] = 255
    assert eda.luminancia(rojo, coef) == pytest.approx(76.245)
    assert eda.luminancia(np.full((4, 4, 3), 255, np.uint8), coef) == pytest.approx(255.0)
    assert eda.luminancia(np.zeros((4, 4, 3), np.uint8), coef) == 0.0
    mitad = np.zeros((2, 2, 3), np.uint8)
    mitad[0] = 200                                     # media de la mitad blanca-ish: 100
    assert eda.luminancia(mitad, coef) == pytest.approx(100.0)


def test_luminancia_coincide_con_pil_L():
    rng = np.random.default_rng(0)
    a = rng.integers(0, 256, (32, 32, 3), dtype=np.uint8)
    pil = np.asarray(Image.fromarray(a).convert("L"), dtype=float).mean()
    assert eda.luminancia(a, [0.299, 0.587, 0.114]) == pytest.approx(pil, abs=0.5)   # PIL redondea cada píxel a entero


def test_epsilon_cuadrado():
    assert eda.epsilon_cuadrado(0.0, 100) == 0.0
    assert eda.epsilon_cuadrado(49.5, 100) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        eda.epsilon_cuadrado(1.0, 1)


def test_prueba_brillo_separa_y_no_separa():
    rng = make_rng(0, 0)
    sep = pd.DataFrame({"clase": np.repeat(CLASES, 30), "grupo_duplicado": [f"g{i}" for i in range(90)],
                        "brillo": np.concatenate([np.full(30, 10.0), np.full(30, 100.0), np.full(30, 200.0)]) +
                        np.random.default_rng(1).normal(0, 1, 90)})
    r = eda.prueba_brillo(sep, rng)
    assert r["p"] < 1e-10 and r["epsilon_cuadrado"] > 0.85 and r["n"] == 90 and r["k"] == 3
    azar = sep.assign(brillo=np.random.default_rng(2).normal(0, 1, 90))
    assert eda.prueba_brillo(azar, make_rng(0, 0))["epsilon_cuadrado"] < 0.1


def test_prueba_brillo_sensibilidad_una_por_grupo_clase():
    df = pd.DataFrame({"clase": ["a", "a", "a", "b", "b", "b"], "grupo_duplicado": ["g1", "g1", "g2", "g3", "g3", "g3"],
                       "brillo": [1.0, 2.0, 3.0, 10.0, 11.0, 12.0]})
    s = eda.prueba_brillo(df, make_rng(0, 1))["sensibilidad_una_por_grupo_y_clase"]
    assert s["n"] == 3                                  # (g1,a), (g2,a), (g3,b)


# =========================================================================== tablas
def test_balance_conteos_y_porcentajes(proyecto):
    _, cfg, indice = proyecto
    t = eda.tabla_balance(indice, cfg["splits"])
    assert list(t["clase"]) == CLASES
    assert t["n"].sum() == len(indice) and t["pct"].sum() == pytest.approx(100.0)
    for s in cfg["splits"]:
        assert t[f"n_{s}"].sum() == (indice["split"] == s).sum()
        assert t[f"pct_{s}"].sum() == pytest.approx(100.0)
    fila = t[t["clase"] == "a_clase"].iloc[0]
    assert fila["n"] == (indice["clase"] == "a_clase").sum()


def test_balance_split_desconocido_falla(proyecto):
    _, cfg, indice = proyecto
    indice.loc[0, "split"] = "otro"
    with pytest.raises(ValueError, match="split"):
        eda.tabla_balance(indice, cfg["splits"])


def test_resolucion_por_clase(proyecto):
    _, _, indice = proyecto
    indice.loc[0, ["ancho", "alto"]] = [683, 384]
    t = eda.tabla_resolucion(indice)
    assert set(t.columns) == {"clase", "ancho", "alto", "n", "pct_clase"}
    assert t.groupby("clase")["pct_clase"].sum().round(6).eq(100.0).all()
    assert t["n"].sum() == len(indice)


def test_resumen_brillo(proyecto):
    df = pd.DataFrame({"clase": ["a"] * 4 + ["b"] * 4, "brillo": [1.0, 2.0, 3.0, 4.0, 10.0, 10.0, 10.0, 10.0]})
    t = eda.resumen_brillo(df, [0.25, 0.5]).set_index("clase")
    assert t.loc["a", "media"] == pytest.approx(2.5) and t.loc["a", "mediana"] == pytest.approx(2.5)
    assert t.loc["b", "desviacion"] == 0.0 and t.loc["a", "n"] == 4
    assert "q25" in t.columns and "q50" in t.columns


def test_brillo_de_imagenes_versionadas(proyecto):
    raiz, cfg, indice = proyecto
    b = eda.brillo_por_imagen(indice, raiz / "procesado", cfg["brillo"]["coeficientes_rgb"])
    assert list(b.columns) == ["id", "clase", "grupo_duplicado", "split", "brillo"] and len(b) == len(indice)
    assert b["brillo"].between(0, 255).all()
    # las imágenes del juguete son grises uniformes: el brillo es el nivel de gris (con la tolerancia del JPEG)
    assert b["brillo"].min() > 40


# =========================================================================== muestra
def test_muestra_cumple_reglas(proyecto):
    _, _, indice = proyecto
    m, info = eda.elegir_muestra(indice, 20, make_rng(2026, 0))
    assert len(m) == 60 and (m.groupby("clase").size() == 20).all()
    assert not m.duplicated(["clase", "grupo_duplicado"]).any()
    assert not m["grupo_duplicado"].duplicated().any()           # sin repetir grupo entre clases (hay de sobra)
    assert info["grupos_compartidos_entre_clases"] == 0
    assert set(m["id"]) <= set(indice["id"])
    cruzan = indice.set_index("id").loc[m["id"], "clase"].to_numpy()
    assert (cruzan == m["clase"].to_numpy()).all()


def test_muestra_determinista_y_depende_de_la_semilla(proyecto):
    _, _, indice = proyecto
    a, _ = eda.elegir_muestra(indice, 10, make_rng(2026, 0))
    b, _ = eda.elegir_muestra(indice.sample(frac=1, random_state=3), 10, make_rng(2026, 0))   # orden de filas distinto
    c, _ = eda.elegir_muestra(indice, 10, make_rng(2027, 0))
    assert a["id"].tolist() == b["id"].tolist()
    assert a["id"].tolist() != c["id"].tolist()


def test_muestra_comparte_grupos_solo_si_no_hay_mas_y_lo_declara():
    # 2 clases; todos los grupos mezclan las dos clases -> hay que repetir grupo entre clases
    filas = [{"id": f"m2_{i}{c}", "archivo": "x", "clase": c, "grupo_duplicado": f"g{i}", "split": "train"}
             for i in range(4) for c in ("a", "b")]
    m, info = eda.elegir_muestra(pd.DataFrame(filas), 3, make_rng(0, 0))
    assert len(m) == 6 and info["grupos_compartidos_entre_clases"] > 0
    assert not m.duplicated(["clase", "grupo_duplicado"]).any()


def test_muestra_falla_si_faltan_grupos():
    filas = [{"id": f"m2_{i}", "archivo": "x", "clase": "a", "grupo_duplicado": f"g{i}", "split": "train"} for i in range(3)]
    with pytest.raises(ValueError, match="grupos"):
        eda.elegir_muestra(pd.DataFrame(filas), 5, make_rng(0, 0))


# =========================================================================== anotaciones
def _muestra_base(proyecto, cfg_cols=None) -> pd.DataFrame:
    _, cfg, indice = proyecto
    m, _ = eda.elegir_muestra(indice, 5, make_rng(2026, 0))
    return eda.armar_muestra(m, None, None, cfg["muestra"]["columnas"])


def test_armar_muestra_columnas_y_vacias(proyecto):
    _, cfg, _ = proyecto
    m = _muestra_base(proyecto)
    assert list(m.columns) == cfg["muestra"]["columnas"]
    for col in ("vehiculo_ia", "angulo_ia", "vehiculo_humano", "angulo_humano", "nota"):
        assert (m[col] == "").all()


def test_armar_muestra_fusiona_ia_por_id(proyecto):
    _, cfg, indice = proyecto
    base = _muestra_base(proyecto)
    pre = pd.DataFrame({"id": base["id"][::-1].tolist(), "vehiculo_ia": "bus", "angulo_ia": "frontal"})
    m = eda.armar_muestra(base[["id", "archivo", "clase", "grupo_duplicado", "split"]], pre, None, cfg["muestra"]["columnas"])
    assert (m["vehiculo_ia"] == "bus").all() and (m["angulo_ia"] == "frontal").all()
    assert m["id"].tolist() == base["id"].tolist()                 # el orden lo manda la muestra


def test_armar_muestra_preserva_anotaciones_humanas(proyecto):
    _, cfg, _ = proyecto
    base = _muestra_base(proyecto)
    previa = base.copy()
    previa.loc[0, ["vehiculo_humano", "angulo_humano", "nota"]] = ["bus", "lateral", "dudosa"]
    previa.loc[3, "vehiculo_humano"] = "automovil"
    nueva = eda.armar_muestra(base[["id", "archivo", "clase", "grupo_duplicado", "split"]], None, previa, cfg["muestra"]["columnas"])
    assert nueva.loc[0, "nota"] == "dudosa" and nueva.loc[0, "angulo_humano"] == "lateral"
    assert nueva.loc[3, "vehiculo_humano"] == "automovil" and nueva.loc[1, "vehiculo_humano"] == ""


def test_armar_muestra_se_niega_a_cambiar_la_muestra_con_anotaciones(proyecto):
    _, cfg, indice = proyecto
    base = _muestra_base(proyecto)
    previa = base.copy()
    previa.loc[0, "nota"] = "mía"
    otra, _ = eda.elegir_muestra(indice, 5, make_rng(9999, 0))
    with pytest.raises(ValueError, match="anotaciones humanas"):
        eda.armar_muestra(otra, None, previa, cfg["muestra"]["columnas"])


def test_armar_muestra_sin_anotaciones_humanas_si_puede_cambiar(proyecto):
    _, cfg, indice = proyecto
    base = _muestra_base(proyecto)
    otra, _ = eda.elegir_muestra(indice, 5, make_rng(9999, 0))
    nueva = eda.armar_muestra(otra, None, base, cfg["muestra"]["columnas"])        # `base` no tiene nada humano
    assert nueva["id"].tolist() == otra["id"].tolist()


def test_validar_pre_anotacion(proyecto):
    base = _muestra_base(proyecto)
    ok = pd.DataFrame({"id": base["id"], "vehiculo_ia": "bus", "angulo_ia": "diagonal"})
    eda.validar_pre_anotacion(ok, base["id"], PRE_VALIDA)
    with pytest.raises(ValueError, match="vehiculo_ia"):
        eda.validar_pre_anotacion(ok.assign(vehiculo_ia="camion"), base["id"], PRE_VALIDA)
    with pytest.raises(ValueError, match="angulo_ia"):
        eda.validar_pre_anotacion(ok.assign(angulo_ia=""), base["id"], PRE_VALIDA)
    with pytest.raises(ValueError, match="faltan"):
        eda.validar_pre_anotacion(ok.iloc[1:], base["id"], PRE_VALIDA)
    with pytest.raises(ValueError, match="repetid"):
        eda.validar_pre_anotacion(pd.concat([ok, ok.iloc[:1]]), base["id"], PRE_VALIDA)
    with pytest.raises(ValueError, match="no están en la muestra"):
        eda.validar_pre_anotacion(pd.concat([ok, pd.DataFrame({"id": ["zz"], "vehiculo_ia": ["bus"], "angulo_ia": ["frontal"]})]),
                                  base["id"], PRE_VALIDA)


def test_hojas_de_revision(proyecto, tmp_path):
    raiz, cfg, _ = proyecto
    base = _muestra_base(proyecto)
    base["vehiculo_ia"], base["angulo_ia"] = "bus", "lateral"
    destino = tmp_path / "hojas"
    rutas = eda.escribir_hojas(base, raiz / "procesado", destino, por_hoja=5, columnas=5, calidad=90)
    assert [r.name for r in rutas] == ["revision_01.jpg", "revision_02.jpg", "revision_03.jpg"]    # 15 imágenes / 5
    with Image.open(rutas[0]) as im:
        assert im.size[0] == 5 * 224 and im.size[1] >= 224


def test_hojas_exigen_etiquetas_ia(proyecto, tmp_path):
    raiz, _, _ = proyecto
    base = _muestra_base(proyecto)
    with pytest.raises(ValueError, match="pre-anotación"):
        eda.escribir_hojas(base, raiz / "procesado", tmp_path / "h", por_hoja=5, columnas=5, calidad=90)


# =========================================================================== configuración
@pytest.mark.parametrize("ruta, valor, texto", [
    (("muestra", "por_clase"), 0, "por_clase"),
    (("muestra", "por_clase"), "20", "por_clase"),
    (("brillo", "coeficientes_rgb"), [0.3, 0.6], "coeficientes_rgb"),
    (("brillo", "coeficientes_rgb"), [0.5, 0.5, 0.5], "sumar 1"),
    (("brillo", "cuantiles"), [0.5, 1.5], "cuantiles"),
    (("revision", "por_hoja"), 0, "por_hoja"),
    (("splits",), [], "splits"),
])
def test_validar_config_rechaza(proyecto, ruta, valor, texto):
    _, cfg, _ = proyecto
    cfg = copy.deepcopy(cfg)
    nodo = cfg
    for k in ruta[:-1]:
        nodo = nodo[k]
    nodo[ruta[-1]] = valor
    with pytest.raises(ValueError, match=texto):
        eda.validar_config(cfg)


def test_validar_config_acepta_la_real(proyecto):
    _, cfg, _ = proyecto
    eda.validar_config(cfg)


# =========================================================================== de punta a punta
def _hashes(carpeta: Path) -> dict:
    return {str(p.relative_to(carpeta)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(carpeta.rglob("*")) if p.is_file()}


def test_main_escribe_todo_y_es_determinista(proyecto):
    raiz, cfg, indice = proyecto
    assert eda.main(cfg) == 0
    eda_dir, anot = Path(cfg["salida"]["carpeta"]), Path(cfg["salida"]["anotacion"])
    for nombre in ("balance_clases.csv", "resolucion_por_clase.csv", "brillo_por_imagen.csv", "brillo_por_clase.csv",
                   "brillo_prueba.json", "duplicados_resumen.json"):
        assert (eda_dir / nombre).is_file(), nombre
    assert (anot / "muestra.csv").is_file()
    assert (raiz / "figuras" / "balance_clases.png").is_file() and (raiz / "figuras" / "brillo_por_clase.png").is_file()
    assert (raiz / "figuras" / "ejemplos_por_clase.png").is_file()
    assert not list(anot.glob("revision_*.jpg"))                 # sin etiquetas de IA no hay hojas
    m = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    assert len(m) == 15 and (m[["vehiculo_humano", "angulo_humano", "nota"]] == "").all().all()
    dup = json.loads((eda_dir / "duplicados_resumen.json").read_text(encoding="utf-8"))
    assert dup["grupo_mas_grande"]["tamano"] == 3 and dup["origen"].endswith("resumen.json")
    primera = _hashes(raiz / "eda"), _hashes(raiz / "figuras")
    eda.main(cfg)
    assert (_hashes(raiz / "eda"), _hashes(raiz / "figuras")) == primera


def test_main_con_ia_fusiona_y_hace_hojas(proyecto):
    raiz, cfg, _ = proyecto
    eda.main(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    m0 = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    _escribir_pre_ia(cfg, m0, "automovil", "diagonal")
    (anot / cfg["anotacion"]["libro_codigos"]).write_text(json.dumps({"categorias": PRE_VALIDA}), encoding="utf-8")
    eda.main(cfg)
    m = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    assert (m["vehiculo_ia"] == "automovil").all() and (m["angulo_ia"] == "diagonal").all()
    assert m["id"].tolist() == m0["id"].tolist()
    assert len(list(anot.glob("revision_*.jpg"))) == 3


def test_main_no_pisa_anotaciones_humanas(proyecto):
    raiz, cfg, _ = proyecto
    eda.main(cfg)
    ruta = Path(cfg["salida"]["anotacion"]) / "muestra.csv"
    m = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    m.loc[2, ["vehiculo_humano", "angulo_humano", "nota"]] = ["bus", "frontal", "ok"]
    m.to_csv(ruta, index=False)
    eda.main(cfg)
    m2 = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    assert m2.loc[2, "vehiculo_humano"] == "bus" and m2.loc[2, "nota"] == "ok"
    # y si la config cambiara la muestra, se niega y NO escribe nada
    antes = ruta.read_bytes()
    cfg2 = copy.deepcopy(cfg)
    cfg2["muestra"]["semilla"] = 31337
    with pytest.raises(ValueError, match="anotaciones humanas"):
        eda.main(cfg2)
    assert ruta.read_bytes() == antes


def test_main_pre_anotacion_invalida_no_escribe_muestra(proyecto):
    raiz, cfg, _ = proyecto
    eda.main(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    m0 = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    _escribir_pre_ia(cfg, m0, "camion", "lateral")
    (anot / cfg["anotacion"]["libro_codigos"]).write_text(json.dumps({"categorias": PRE_VALIDA}), encoding="utf-8")
    antes = (anot / "muestra.csv").read_bytes()
    with pytest.raises(ValueError, match="vehiculo_ia"):
        eda.main(cfg)
    assert (anot / "muestra.csv").read_bytes() == antes


def test_main_no_usa_red(proyecto, monkeypatch):
    import socket

    def prohibido(*a, **k):
        raise AssertionError("m2-eda no debe abrir conexiones")
    monkeypatch.setattr(socket.socket, "connect", prohibido)
    _, cfg, _ = proyecto
    assert eda.main(cfg) == 0


# =========================================================================== datos reales
REAL = RAIZ / "results" / "data" / "m2" / "eda" / "anotacion" / "muestra.csv"


@pytest.mark.skipif(not REAL.is_file(), reason="m2-eda aún no se corrió sobre los datos reales")
def test_real_muestra_cumple_el_contrato():
    cfg = yaml.safe_load(CFG_REAL.read_text(encoding="utf-8"))
    m = pd.read_csv(REAL, dtype=str, keep_default_na=False)
    assert list(m.columns) == cfg["muestra"]["columnas"]
    assert len(m) == 5 * cfg["muestra"]["por_clase"] and (m.groupby("clase").size() == cfg["muestra"]["por_clase"]).all()
    assert not m.duplicated(["clase", "grupo_duplicado"]).any()
    indice = pd.read_csv(RAIZ / "data" / "processed" / "m2" / "indice.csv", dtype=str)
    unido = m.merge(indice, on="id", suffixes=("", "_i"))
    assert len(unido) == len(m) and (unido["clase"] == unido["clase_i"]).all()
    assert (unido["grupo_duplicado"] == unido["grupo_duplicado_i"]).all() and (unido["split"] == unido["split_i"]).all()
    libro = json.loads((REAL.parent / "libro_codigos.json").read_text(encoding="utf-8")) if (REAL.parent / "libro_codigos.json").is_file() else None
    if libro is not None:
        for col, cat in (("vehiculo_ia", "vehiculo"), ("angulo_ia", "angulo")):
            assert set(m[col]) <= set(libro["categorias"][cat])
        assert (m["vehiculo_ia"] != "").all() and (m["angulo_ia"] != "").all()
