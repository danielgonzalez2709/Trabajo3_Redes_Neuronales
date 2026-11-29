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
    cfg["dispersion_brillo"]["clase_foco"] = "b_clase"
    cfg["cruces"]["n_permutaciones"] = 300
    cfg["cruces"]["contrastes"] = [{"clase": "a_clase", "variable": "angulo", "categoria": "lateral", "origen": "juguete"},
                                   {"clase": "c_clase", "variable": "vehiculo", "categoria": "bus", "origen": "post hoc (juguete)"}]
    cfg["hipotesis"].update(par_confuso=["a_clase", "b_clase"], par_segundo=["b_clase", "c_clase"], clase_giro="a_clase",
                            clase_cajon="b_clase", clase_seguridad="c_clase")
    (raiz / "resumen.json").write_text(json.dumps({
        "n_imagenes": 1, "n_grupos": 2, "grupo_mas_grande": {"grupo": "g_1", "tamano": 3, "fraccion": 0.1},
        "distribucion_tamanos": {"1": 1}, "imagenes_en_grupos_de_2_o_mas": 5,
        "pares_entre_clases": {"total": 16, "por_par_de_clases": {"a_clase|b_clase": 10, "b_clase|c_clase": 5, "a_clase|c_clase": 1}},
        "grupos_con_clases_mezcladas": 2, "fuga_residual": {k: {"n": 100, "vecino_en_train_coseno_0_90_a_0_95": 90, "vecino_en_train_coseno_0_94_a_0_95": 20,
                                                "vecino_en_train_coseno_lt_0_90": 10, "mediana_coseno_vecino_en_train": 0.93,
                                                "fotos_con_marca_y_una_de_train_a_le_60_s": 7} for k in ("validacion", "prueba")},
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


# =========================================================================== JO-2 fase B: acuerdo IA-humano, cruces e hipótesis
# Definiciones que estas pruebas FIJAN:
#   kappa de Cohen     (p_o - p_e) / (1 - p_e) sobre la unión de categorías; con p_e = 1 no está definido (None).
#   V de Cramér        sqrt(chi² / (n·(min(filas, columnas) - 1))), chi² de Pearson SIN corrección; solo categorías observadas.
#   p del cruce        prueba de permutación del chi² de Pearson (celdas esperadas chicas): (1 + #{chi²* >= chi²}) / (1 + B).
from sklearn.metrics import cohen_kappa_score  # noqa: E402  (solo para contrastar el kappa propio)
from scipy import stats  # noqa: E402

from src.comun import eda as eda_comun  # noqa: E402


def _humana_completa(cfg: dict) -> pd.DataFrame:
    """Corre m2-eda, llena IA y humano de forma conocida y devuelve la muestra escrita."""
    eda.main(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    m = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    _escribir_pre_ia(cfg, m)
    (anot / cfg["anotacion"]["libro_codigos"]).write_text(json.dumps({"categorias": PRE_VALIDA}), encoding="utf-8")
    eda.main(cfg)
    m = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    n = len(m)
    m["vehiculo_ia"] = ["bus" if i % 3 == 0 else "automovil" for i in range(n)]
    m["vehiculo_humano"] = ["bus" if i % 3 == 0 else "automovil" for i in range(n)]
    m.loc[1, "vehiculo_humano"] = "bus"                                       # un desacuerdo
    m["angulo_ia"] = ["lateral", "diagonal", "frontal", "no_determinable", "lateral"] * (n // 5)
    m["angulo_humano"] = ["lateral", "diagonal", "frontal", "diagonal", "diagonal"] * (n // 5)
    m["nota"] = ""
    m.to_csv(anot / "muestra.csv", index=False)
    m[["id", "vehiculo_ia", "angulo_ia"]].to_csv(anot / cfg["anotacion"]["pre_anotacion"], index=False)   # main las vuelve a fusionar
    return m


def test_kappa_coincide_con_sklearn_y_casos_limite():
    ia = ["a", "a", "b", "b", "c", "a", "b", "c", "c", "a"]
    hu = ["a", "b", "b", "b", "c", "a", "a", "c", "b", "a"]
    r = eda.kappa_cohen(ia, hu)
    assert r["n"] == 10 and r["acuerdo"] == pytest.approx(0.7)
    assert r["kappa"] == pytest.approx(cohen_kappa_score(ia, hu))
    assert eda.kappa_cohen(ia, ia)["kappa"] == pytest.approx(1.0)
    assert eda.kappa_cohen(["a"] * 5, ["a"] * 5)["kappa"] is None            # p_e = 1: no definido
    with pytest.raises(ValueError, match="misma longitud"):
        eda.kappa_cohen(["a"], ["a", "b"])


def test_kappa_usa_la_union_de_categorias_aunque_el_humano_no_use_una():
    ia = ["x", "y", "z", "x", "y", "z"]                                       # la IA usa "z"; el humano nunca
    hu = ["x", "y", "x", "x", "y", "y"]
    r = eda.kappa_cohen(ia, hu)
    assert r["kappa"] == pytest.approx(cohen_kappa_score(ia, hu))
    assert r["categorias"] == ["x", "y", "z"]


def test_matriz_de_confusion_filas_ia_columnas_humano():
    t = eda.matriz_confusion(["a", "a", "b"], ["a", "b", "b"], ["a", "b", "c"], ["a", "b"])
    assert t == {"a": {"a": 1, "b": 1}, "b": {"a": 0, "b": 1}, "c": {"a": 0, "b": 0}}
    with pytest.raises(ValueError, match="fuera de las categorías"):
        eda.matriz_confusion(["z"], ["a"], ["a"], ["a"])


def test_chi2_y_V_de_cramer_contra_scipy():
    x = np.array(["a"] * 20 + ["b"] * 20 + ["c"] * 20)
    y = np.array(["u"] * 12 + ["v"] * 8 + ["u"] * 5 + ["v"] * 15 + ["u"] * 9 + ["v"] * 11)
    tabla = pd.crosstab(x, y).to_numpy()
    chi2, _, _, _ = stats.chi2_contingency(tabla, correction=False)
    r = eda.estadistico_cruce(tabla)
    assert r["chi2"] == pytest.approx(chi2)
    assert r["V"] == pytest.approx(np.sqrt(chi2 / (60 * 1)))
    perfecto = eda.estadistico_cruce(np.array([[10, 0], [0, 10]]))
    assert perfecto["V"] == pytest.approx(1.0)


def test_cruce_descarta_categorias_sin_observaciones_y_declara_esperados_chicos():
    df = pd.DataFrame({"a": ["x"] * 6 + ["y"] * 6, "b": ["u", "u", "u", "v", "v", "u"] * 2})
    r = eda.cruce(df, "a", "b", n_permutaciones=200, rng=make_rng(1, 0), categorias_b=["u", "v", "w"])
    assert r["categorias_b"] == ["u", "v"] and r["n"] == 12                  # "w" no aparece: no entra al chi²
    assert r["esperado_minimo"] == pytest.approx(min(r["esperados"][f][c] for f in r["esperados"] for c in r["esperados"][f]))
    assert 0 <= r["pct_celdas_esperado_menor_5"] <= 100
    assert r["pct_celdas_esperado_menor_5"] == 100.0                          # todas las esperadas valen 3 o 3
    assert set(r["conteos"]) == {"x", "y"} and sum(sum(f.values()) for f in r["conteos"].values()) == 12
    assert r["pct_fila"]["x"]["u"] == pytest.approx(100 * r["conteos"]["x"]["u"] / 6)


def test_cruce_permutacion_detecta_asociacion_y_no_inventa_la_independencia():
    rng = np.random.default_rng(3)
    a = np.repeat(["p", "q", "r", "s"], 25)
    b_asoc = np.array([("u" if i < 20 else "v") if g in ("p", "q") else ("v" if i < 20 else "u")
                       for g in ["p", "q", "r", "s"] for i in range(25)])
    b_indep = rng.permutation(np.array(["u", "v"] * 50))
    asoc = eda.cruce(pd.DataFrame({"a": a, "b": b_asoc}), "a", "b", 2000, make_rng(2, 0))
    indep = eda.cruce(pd.DataFrame({"a": a, "b": b_indep}), "a", "b", 2000, make_rng(2, 0))
    assert asoc["p_permutacion"] < 0.01 and asoc["V"] > 0.5
    assert indep["p_permutacion"] > 0.05 and indep["V"] < 0.3


def test_cruce_permutacion_determinista_y_cercano_al_asintotico_si_hay_muestra():
    rng = np.random.default_rng(5)
    a = np.repeat(["p", "q", "r"], 200)
    b = rng.choice(["u", "v"], size=600, p=[0.4, 0.6])
    b[:200] = rng.choice(["u", "v"], size=200, p=[0.5, 0.5])
    df = pd.DataFrame({"a": a, "b": b})
    r1, r2 = eda.cruce(df, "a", "b", 4000, make_rng(9, 0)), eda.cruce(df, "a", "b", 4000, make_rng(9, 0))
    assert r1 == r2
    asint = stats.chi2_contingency(pd.crosstab(df["a"], df["b"]).to_numpy(), correction=False)[1]
    assert abs(r1["p_permutacion"] - asint) < 0.05
    assert r1["p_permutacion"] >= 1 / 4001                                     # nunca 0: (1 + #)/(1 + B)


def test_cruce_con_una_sola_categoria_no_tiene_estadistico():
    r = eda.cruce(pd.DataFrame({"a": ["x", "y"] * 5, "b": ["u"] * 10}), "a", "b", 100, make_rng(1, 0))
    assert r["V"] is None and r["p_permutacion"] is None and r["chi2"] is None


def test_contraste_fisher_clase_contra_resto():
    df = pd.DataFrame({"clase": ["t"] * 10 + ["o"] * 30, "ang": ["lat"] * 2 + ["dia"] * 8 + ["lat"] * 20 + ["dia"] * 10})
    r = eda.contraste_fisher(df, "clase", "t", "ang", "lat")
    assert (r["a"], r["b"], r["c"], r["d"]) == (2, 8, 20, 10)
    assert r["p"] == pytest.approx(stats.fisher_exact([[2, 8], [20, 10]])[1])
    assert r["pct_clase"] == pytest.approx(20.0) and r["pct_resto"] == pytest.approx(100 * 20 / 30)
    with pytest.raises(ValueError, match="no existe"):
        eda.contraste_fisher(df, "clase", "zzz", "ang", "lat")


def test_dispersion_brillo_levene_y_sensibilidad():
    rng = np.random.default_rng(4)
    filas = []
    for clase, sd in (("a", 5), ("b", 5), ("c", 25)):
        for g in range(40):
            for k in range(2):
                filas.append({"id": f"{clase}{g}{k}", "clase": clase, "grupo_duplicado": f"{clase}{g}",
                              "brillo": 100 + rng.normal(0, sd)})
    df = pd.DataFrame(filas)
    r = eda.prueba_dispersion_brillo(df, make_rng(1, 0), clase_foco="c")
    assert r["levene_todas_las_clases"]["p"] < 0.01 and r["foco_contra_resto"]["p"] < 0.01
    assert r["foco_contra_resto"]["clase"] == "c" and r["foco_contra_resto"]["cociente_de_desviaciones"] > 2
    assert r["sensibilidad_una_por_grupo_y_clase"]["n"] == 120
    assert r == eda.prueba_dispersion_brillo(df, make_rng(1, 0), clase_foco="c")


def test_revision_humana_completa():
    m = pd.DataFrame({"vehiculo_humano": ["bus", "automovil"], "angulo_humano": ["lateral", ""]})
    assert eda.revision_humana_completa(m) is False
    m.loc[1, "angulo_humano"] = "frontal"
    assert eda.revision_humana_completa(m) is True
    assert eda.revision_humana_completa(m.iloc[0:0]) is False


def test_acuerdo_anotacion_cuenta_correcciones(proyecto):
    _, cfg, _ = proyecto
    m = _humana_completa(cfg)
    ac = eda.acuerdo_anotacion(m, PRE_VALIDA)
    n = len(m)
    assert ac["n"] == n
    veh = ac["vehiculo"]
    assert veh["correcciones"] == 1 and veh["acuerdo"] == pytest.approx((n - 1) / n)
    assert veh["kappa"] == pytest.approx(cohen_kappa_score(m["vehiculo_ia"], m["vehiculo_humano"]))
    ang = ac["angulo"]
    assert ang["correcciones"] == (n // 5) * 2                                # no_determinable→diagonal y lateral→diagonal
    assert ang["matriz_confusion_ia_x_humano"]["no_determinable"]["diagonal"] == n // 5
    assert sum(sum(f.values()) for f in ang["matriz_confusion_ia_x_humano"].values()) == n
    por_clase = ang["ia_no_determinable_por_clase"]
    assert sum(por_clase.values()) == ang["ia_no_determinable"] == n // 5 and set(por_clase) == set(m["clase"])
    assert por_clase == m[m["angulo_ia"] == "no_determinable"].groupby("clase").size().reindex(sorted(set(m["clase"])), fill_value=0).to_dict()


def test_main_sin_revision_humana_no_escribe_acuerdo_ni_cruces(proyecto, capsys):
    _, cfg, _ = proyecto
    eda.main(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    assert not (anot / "acuerdo.json").exists() and not (anot / "cruces.json").exists()
    assert not list(Path(cfg["figuras"]["carpeta"]).glob("cruces_*.png"))
    assert "revisión humana" in capsys.readouterr().out


def test_main_con_revision_humana_escribe_acuerdo_cruces_y_figura(proyecto):
    raiz, cfg, _ = proyecto
    m = _humana_completa(cfg)
    assert eda.main(cfg) == 0
    anot = Path(cfg["salida"]["anotacion"])
    ac = json.loads((anot / "acuerdo.json").read_text(encoding="utf-8"))
    assert ac["vehiculo"]["correcciones"] == 1
    cr = json.loads((anot / "cruces.json").read_text(encoding="utf-8"))
    assert set(cr["cruces"]) == {"clase_x_vehiculo", "clase_x_angulo", "vehiculo_x_angulo"}
    assert cr["n"] == len(m) and "exploratorio" in cr["aviso"].lower() and "una por grupo" in cr["aviso"]
    for nombre in ("clase_x_vehiculo", "clase_x_angulo", "vehiculo_x_angulo"):
        assert (anot / f"cruce_{nombre}.csv").is_file()
        assert cr["cruces"][nombre]["n_permutaciones"] == cfg["cruces"]["n_permutaciones"]
    assert [k["clase"] for k in cr["contrastes"]] == ["a_clase", "c_clase"]
    assert (raiz / "figuras" / "cruces_clase_angulo_vehiculo.png").is_file()
    assert (Path(cfg["salida"]["carpeta"]) / "brillo_dispersion.json").is_file()
    # los cruces usan las columnas HUMANAS: las de IA tienen "no_determinable" y las humanas no
    assert "no_determinable" not in cr["cruces"]["clase_x_angulo"]["categorias_b"]


def test_main_con_revision_humana_es_determinista_y_no_toca_las_columnas_humanas(proyecto):
    raiz, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    antes_muestra = (Path(cfg["salida"]["anotacion"]) / "muestra.csv").read_bytes()
    primera = _hashes(raiz / "eda"), _hashes(raiz / "figuras")
    eda.main(cfg)
    assert (_hashes(raiz / "eda"), _hashes(raiz / "figuras")) == primera
    assert (Path(cfg["salida"]["anotacion"]) / "muestra.csv").read_bytes() == antes_muestra


def test_main_rechaza_etiquetas_humanas_fuera_del_libro(proyecto):
    _, cfg, _ = proyecto
    m = _humana_completa(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    m.loc[0, "angulo_humano"] = "trasero"
    m.to_csv(anot / "muestra.csv", index=False)
    with pytest.raises(ValueError, match="angulo_humano"):
        eda.main(cfg)
    assert not (anot / "cruces.json").exists()


def test_validar_config_exige_cruces(proyecto):
    _, cfg, _ = proyecto
    for clave, valor in (("n_permutaciones", 0), ("semilla", "x"), ("run_id", 1.5)):
        malo = copy.deepcopy(cfg)
        malo["cruces"][clave] = valor
        with pytest.raises(ValueError, match=f"cruces.{clave}"):
            eda.validar_config(malo)


# --------------------------------------------------------------------------- datos reales de la fase B
EDA_REAL = RAIZ / "results" / "data" / "m2" / "eda"
HIP = EDA_REAL / "hipotesis.json"


@pytest.mark.skipif(not (EDA_REAL / "anotacion" / "cruces.json").is_file(), reason="aún no hay cruces reales")
def test_real_cruces_cuadran_con_la_muestra():
    cr = json.loads((EDA_REAL / "anotacion" / "cruces.json").read_text(encoding="utf-8"))
    m = pd.read_csv(REAL, dtype=str, keep_default_na=False)
    assert cr["n"] == len(m) == 100
    for nombre, (a, b) in {"clase_x_vehiculo": ("clase", "vehiculo_humano"), "clase_x_angulo": ("clase", "angulo_humano"),
                           "vehiculo_x_angulo": ("vehiculo_humano", "angulo_humano")}.items():
        esperado = pd.crosstab(m[a], m[b])
        for f in esperado.index:
            for c in esperado.columns:
                assert cr["cruces"][nombre]["conteos"][f][c] == esperado.loc[f, c]
    ac = json.loads((EDA_REAL / "anotacion" / "acuerdo.json").read_text(encoding="utf-8"))
    assert ac["vehiculo"]["correcciones"] == int((m["vehiculo_ia"] != m["vehiculo_humano"]).sum())
    assert ac["angulo"]["correcciones"] == int((m["angulo_ia"] != m["angulo_humano"]).sum())


@pytest.mark.skipif(not HIP.is_file(), reason="aún no hay hipotesis.json de M2")
def test_real_hipotesis_validas_pendientes_y_con_su_tabla():
    hipotesis = eda_comun.leer_hipotesis(HIP)
    assert len(hipotesis) >= 5
    assert all(h["id"].startswith("H-M2-") and h["veredicto"] == "pendiente" for h in hipotesis)
    for h in hipotesis:
        rutas = [r.strip() for r in h["figura_o_tabla"].split(";") if r.strip()]
        assert rutas, h["id"]
        for r in rutas:
            assert (RAIZ / r).is_file(), f"{h['id']}: no existe {r}"
        assert all(h[k].strip() for k in ("enunciado", "justificacion", "evidencia_esperada", "resultado", "evidencia"))


# --------------------------------------------------------------------------- hipotesis.json lo escribe m2-eda (núcleo §0.7)
def _hipotesis(cfg: dict) -> list[dict]:
    return eda_comun.leer_hipotesis(Path(cfg["salida"]["carpeta"]) / "hipotesis.json")


def _por_id(hipotesis: list[dict], id_: str) -> dict:
    return next(h for h in hipotesis if h["id"] == id_)


def test_main_escribe_hipotesis_validas_pendientes_y_con_su_tabla(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    hs = _hipotesis(cfg)
    assert [h["id"] for h in hs] == [f"H-M2-{i}" for i in range(1, 8)]
    assert all(h["veredicto"] == "pendiente" for h in hs)
    for h in hs:
        rutas = [r.strip() for r in h["figura_o_tabla"].split(";") if r.strip()]
        assert rutas and all(Path(r).is_file() for r in rutas), (h["id"], rutas)
        assert all(h[k].strip() for k in ("enunciado", "justificacion", "evidencia_esperada", "resultado", "evidencia"))
        assert "No disponible" not in h["resultado"], h["id"]


def test_hipotesis_es_determinista(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    ruta = Path(cfg["salida"]["carpeta"]) / "hipotesis.json"
    antes = ruta.read_bytes()
    eda.main(cfg)
    assert ruta.read_bytes() == antes


def test_cifra_de_la_hipotesis_cambia_con_el_resultado_del_que_sale(proyecto):
    _, cfg, _ = proyecto
    m = _humana_completa(cfg)
    eda.main(cfg)
    antes = _por_id(_hipotesis(cfg), "H-M2-2")["resultado"]
    anot = Path(cfg["salida"]["anotacion"])
    m.loc[m["clase"] == "a_clase", "angulo_humano"] = "lateral"               # cambia el conteo de tomas laterales de la clase giro
    m.to_csv(anot / "muestra.csv", index=False)
    m[["id", "vehiculo_ia", "angulo_ia"]].to_csv(anot / cfg["anotacion"]["pre_anotacion"], index=False)
    eda.main(cfg)
    despues = _por_id(_hipotesis(cfg), "H-M2-2")["resultado"]
    assert antes != despues and "5 lateral" in despues and "0 diagonal" in despues
    # una cifra del brillo (H-M2-5) sale de brillo_prueba.json de la misma corrida
    kw = json.loads((Path(cfg["salida"]["carpeta"]) / "brillo_prueba.json").read_text(encoding="utf-8"))
    assert f"{kw['epsilon_cuadrado']:.3f}".replace(".", ",") in _por_id(_hipotesis(cfg), "H-M2-5")["resultado"]


def test_hipotesis_sin_revision_humana_marca_no_disponible_lo_que_depende_de_los_cruces(proyecto):
    _, cfg, _ = proyecto
    eda.main(cfg)
    hs = _hipotesis(cfg)
    assert len(hs) == 7 and all(h["veredicto"] == "pendiente" for h in hs)
    for id_ in ("H-M2-2", "H-M2-4", "H-M2-7"):
        h = _por_id(hs, id_)
        assert h["resultado"].startswith("No disponible") and "revisión humana" in h["resultado"]
        assert h["evidencia"].startswith("No disponible")
    for id_ in ("H-M2-5", "H-M2-6"):
        assert not _por_id(hs, id_)["resultado"].startswith("No disponible")
    for h in hs:                                                              # las rutas citadas existen aunque no haya cruces
        assert all(Path(r.strip()).is_file() for r in h["figura_o_tabla"].split(";") if r.strip()), h["id"]


def test_hipotesis_no_usa_el_texto_de_clases_que_no_estan_en_la_config(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    texto = json.dumps(_hipotesis(cfg), ensure_ascii=False)
    assert "texting_phone" not in texto and "turning" not in texto            # nombres reales: solo con la config real


def test_validar_config_exige_hipotesis_coherente(proyecto):
    _, cfg, _ = proyecto
    malo = copy.deepcopy(cfg)
    del malo["hipotesis"]["clase_giro"]
    with pytest.raises(ValueError, match="hipotesis.clase_giro"):
        eda.validar_config(malo)
    malo = copy.deepcopy(cfg)
    malo["hipotesis"]["clase_cajon"] = "a_clase"                              # distinta de dispersion_brillo.clase_foco
    with pytest.raises(ValueError, match="clase_cajon"):
        eda.validar_config(malo)
    malo = copy.deepcopy(cfg)
    malo["hipotesis"]["par_confuso"] = ["a_clase"]
    with pytest.raises(ValueError, match="par_confuso"):
        eda.validar_config(malo)


# --------------------------------------------------------------------------- JO-2 correcciones de calidad
def _insumos_hipotesis(cfg: dict) -> dict:
    """Los resultados de una corrida del juguete, leídos de disco, como los recibe ``construir_hipotesis``."""
    out, anot = Path(cfg["salida"]["carpeta"]), Path(cfg["salida"]["anotacion"])
    leer = lambda r: json.loads(r.read_text(encoding="utf-8"))   # noqa: E731
    return dict(cfg=cfg, balance=pd.read_csv(out / "balance_clases.csv"), brillo_clase=pd.read_csv(out / "brillo_por_clase.csv"),
                prueba=leer(out / "brillo_prueba.json"), dispersion=leer(out / "brillo_dispersion.json"),
                cruces=leer(anot / "cruces.json"), acuerdo=leer(anot / "acuerdo.json"),
                particion=leer(Path(cfg["entrada"]["particion_resumen"])), rutas=eda.rutas_hipotesis(cfg))


def test_construir_hipotesis_con_los_insumos_reales_del_juguete_funciona(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    hs = eda.construir_hipotesis(**_insumos_hipotesis(cfg))
    assert len(hs) == 7 and not any(h["resultado"].startswith("No disponible") for h in hs)


@pytest.mark.parametrize("insumo, clave", [("prueba", "sensibilidad_una_por_grupo_y_clase"), ("dispersion", "foco_contra_resto"),
                                           ("particion", "fuga_residual"), ("particion", "pares_entre_clases")])
def test_clave_mal_escrita_hace_fallar_construir_hipotesis_no_dice_no_disponible(proyecto, insumo, clave):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    ins = _insumos_hipotesis(cfg)
    ins[insumo] = {(k + "_typo" if k == clave else k): v for k, v in ins[insumo].items()}
    with pytest.raises(KeyError):
        eda.construir_hipotesis(**ins)


def test_clave_mal_escrita_en_cruces_o_acuerdo_tampoco_se_disfraza(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    for insumo, clave in (("cruces", "cruces"), ("acuerdo", "angulo")):
        ins = _insumos_hipotesis(cfg)
        ins[insumo] = {(k + "_typo" if k == clave else k): v for k, v in ins[insumo].items()}
        with pytest.raises(KeyError):
            eda.construir_hipotesis(**ins)


def test_clase_de_la_config_que_no_existe_falla_con_ValueError(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    ins = _insumos_hipotesis(cfg)
    ins["cfg"] = copy.deepcopy(cfg)
    ins["cfg"]["hipotesis"]["clase_giro"] = "no_existe"
    with pytest.raises(ValueError, match="no_existe"):
        eda.construir_hipotesis(**ins)


def test_sin_revision_humana_sigue_marcando_no_disponible_por_la_excepcion_propia(proyecto):
    _, cfg, _ = proyecto
    eda.main(cfg)
    hs = _hipotesis(cfg)
    assert _por_id(hs, "H-M2-2")["resultado"].startswith("No disponible: falta la revisión humana")


def test_validar_config_exige_las_categorias_de_las_hipotesis(proyecto):
    _, cfg, _ = proyecto
    for quitar in ("vehiculo_bus", "angulo_frontal"):
        malo = copy.deepcopy(cfg)
        del malo["hipotesis"]["categorias"][quitar]
        with pytest.raises(ValueError, match=f"hipotesis.categorias.{quitar}"):
            eda.validar_config(malo)
    malo = copy.deepcopy(cfg)
    malo["hipotesis"]["categorias"]["angulo_lateral"] = malo["hipotesis"]["categorias"]["angulo_frontal"]
    with pytest.raises(ValueError, match="distintas"):
        eda.validar_config(malo)


def test_categorias_de_las_hipotesis_deben_estar_en_el_libro_de_codigos(proyecto):
    _, cfg, _ = proyecto
    cat = {"vehiculo": ["bus", "automovil", "no_determinable"], "angulo": ["lateral", "diagonal", "frontal", "no_determinable"]}
    eda.validar_categorias_hipotesis(cfg, cat)                                # el libro completo pasa
    for variable, quitar in (("vehiculo", "bus"), ("angulo", "diagonal")):
        incompleto = {k: [c for c in v if not (k == variable and c == quitar)] for k, v in cat.items()}
        with pytest.raises(ValueError, match=quitar):
            eda.validar_categorias_hipotesis(cfg, incompleto)
    contraste_malo = copy.deepcopy(cfg)
    contraste_malo["cruces"]["contrastes"][0]["categoria"] = "trasero"
    with pytest.raises(ValueError, match="trasero"):
        eda.validar_categorias_hipotesis(contraste_malo, cat)


def test_main_con_libro_incompleto_falla_antes_de_calcular_nada(proyecto):
    raiz, cfg, _ = proyecto
    anot = Path(cfg["salida"]["anotacion"])
    anot.mkdir(parents=True)
    incompleto = {"vehiculo": ["bus", "automovil"], "angulo": ["lateral", "diagonal"]}          # sin "frontal"
    (anot / cfg["anotacion"]["libro_codigos"]).write_text(json.dumps({"categorias": incompleto}), encoding="utf-8")
    with pytest.raises(ValueError, match="frontal"):
        eda.main(cfg)
    assert not (Path(cfg["salida"]["carpeta"]) / "balance_clases.csv").exists() and not (anot / "muestra.csv").exists()
    assert not (raiz / "figuras").exists()


def test_main_pre_anotacion_sin_libro_falla_con_un_solo_mensaje(proyecto):
    _, cfg, _ = proyecto
    eda.main(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    m = pd.read_csv(anot / "muestra.csv", dtype=str, keep_default_na=False)
    _escribir_pre_ia(cfg, m)
    with pytest.raises(FileNotFoundError, match="libro de códigos"):
        eda.main(cfg)


def test_main_revision_humana_sin_libro_falla_con_el_mismo_mensaje(proyecto):
    _, cfg, _ = proyecto
    m = _humana_completa(cfg)
    anot = Path(cfg["salida"]["anotacion"])
    (anot / cfg["anotacion"]["libro_codigos"]).unlink()
    (anot / cfg["anotacion"]["pre_anotacion"]).unlink()
    with pytest.raises(FileNotFoundError, match="libro de códigos"):
        eda.main(cfg)


def test_prosa_de_las_hipotesis_sin_juicios_fijos(proyecto):
    _, cfg, _ = proyecto
    _humana_completa(cfg)
    eda.main(cfg)
    texto = json.dumps(_hipotesis(cfg), ensure_ascii=False)
    for frase in ("diferencias chicas", "con la intensidad indicada", "los resolvió todos", "no se puede distinguir un efecto moderado"):
        assert frase not in texto, frase
    h3 = _por_id(_hipotesis(cfg), "H-M2-3")["justificacion"]
    assert "José dejó 0 como no_determinable" in h3
