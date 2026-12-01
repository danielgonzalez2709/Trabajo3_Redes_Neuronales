"""AN-8 (bloque A, X1–X10): `pronosticos.json` real de M1 para la app (núcleo §5.3 y §5.4).

Se arma sin reentrenar ni cargar torch, leyendo `results/data/m1/pred_test_<modelo>.parquet` (la semilla 0) y la historia de
`data/processed/m1/demanda_diaria.parquet`. Estas pruebas reproducen en Python las reglas de `validarPronosticos` y de
`validarCoherenciaM1` (app/lib/contratos.ts) contra el `operacion.json` real que construye Camila en una carpeta temporal, y
comprueban X1–X7 una a una. La paridad con el `.pt` (X1) es la única que importa torch (dentro de la prueba).

Las pruebas que alteran entradas (otro modelo, `pred_test` manipulado) copian lo mínimo de `results/data/m1` a una carpeta
temporal y apuntan `CONFIG_EXPERIMENTO` a una config que hereda la oficial y solo cambia `experimento.carpeta`.
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import math
import re
import shutil
import socket
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from src.comun.config import load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import exportar as ex
from src.m1_demanda import exportar_pronosticos as ep
from src.m1_demanda.referencia import nombre_cuantil

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTO = ROOT / "configs" / "m1" / "experimento.yaml"
SERVIDO = ROOT / "app" / "public" / "model" / "m1" / "pronosticos.json"
RUTAS_6 = ["11001-76001", "11001-15759", "15759-11001", "52001-52356", "52356-52001", "76001-11001"]
SOGAMOSO = "11001-15759"
FECHA_ORIGEN = date(2023, 12, 1)
CUANTILES = [0.5, 0.75, 0.9, 0.95]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre"]


# ------------------------------------------------------------------------------------------------- fixtures y ayudas

@pytest.fixture(scope="module")
def cfg() -> dict:
    return load_config(ex.CONFIG)


@pytest.fixture(scope="module")
def exp() -> dict:
    return load_config(EXPERIMENTO)


@pytest.fixture(scope="module")
def pronosticos(cfg) -> dict:
    return ep.construir(cfg)


@pytest.fixture(scope="module")
def operacion(cfg, tmp_path_factory) -> dict:
    """El `operacion.json` real de Camila, construido en una carpeta temporal."""
    carpeta = tmp_path_factory.mktemp("operacion_m1")
    ex.exportar(cfg, carpeta)
    return json.loads((carpeta / "operacion.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def diaria(cfg) -> pd.DataFrame:
    d = pd.read_parquet(ROOT / cfg["datos"]["diaria"])
    return d.assign(fecha=pd.to_datetime(d["fecha"]).dt.date)


@pytest.fixture(scope="module")
def rutas_yaml(cfg) -> list[dict]:
    return yaml.safe_load((ROOT / cfg["datos"]["rutas"]).read_text(encoding="utf-8"))["rutas"]


@pytest.fixture(scope="module")
def carpeta_oficial(exp) -> Path:
    return ROOT / exp["experimento"]["carpeta"]


@pytest.fixture(scope="module")
def modelo_oficial(carpeta_oficial) -> str:
    return json.loads((carpeta_oficial / "mejor_red.json").read_text(encoding="utf-8"))["modelo"]


@pytest.fixture(scope="module")
def pred_oficial(carpeta_oficial, modelo_oficial) -> pd.DataFrame:
    p = pd.read_parquet(carpeta_oficial / f"pred_test_{modelo_oficial}.parquet")
    return p.assign(origen=pd.to_datetime(p["origen"]).dt.date, fecha=pd.to_datetime(p["fecha"]).dt.date)


class Mesa:
    """Copia mínima de `results/data/m1` con su config; `apuntar()` hace que el exportador la lea."""

    def __init__(self, tmp_path: Path, monkeypatch, modelo: str):
        self.carpeta = tmp_path / "resultados"
        (self.carpeta / "semillas").mkdir(parents=True)
        origen = ROOT / "results" / "data" / "m1"
        shutil.copy(origen / "summary.json", self.carpeta / "summary.json")
        shutil.copy(origen / f"pred_test_{modelo}.parquet", self.carpeta / f"pred_test_{modelo}.parquet")
        shutil.copy(origen / "semillas" / f"{modelo}_seed0.json", self.carpeta / "semillas" / f"{modelo}_seed0.json")
        self.escribir_mejor_red(modelo)
        self.modelo = modelo
        config = tmp_path / "experimento_temporal.yaml"
        config.write_text(yaml.safe_dump({"hereda": EXPERIMENTO.as_posix(),
                                          "experimento": {"carpeta": self.carpeta.as_posix()}}), encoding="utf-8")
        monkeypatch.setattr(ep, "CONFIG_EXPERIMENTO", config)

    def escribir_mejor_red(self, modelo: str) -> None:
        (self.carpeta / "mejor_red.json").write_text(json.dumps({"modelo": modelo}), encoding="utf-8")

    @property
    def pred(self) -> Path:
        return self.carpeta / f"pred_test_{self.modelo}.parquet"

    def leer_pred(self) -> pd.DataFrame:
        return pd.read_parquet(self.pred)

    def escribir_pred(self, pred: pd.DataFrame) -> None:
        """Guarda el parquet y deja en la semilla 0 la huella del nuevo: así solo falla lo que el caso quiere probar."""
        pred.to_parquet(self.pred, index=False)
        semilla = self.semilla0()
        semilla["archivos"]["pred_test"] = hashlib.sha256(self.pred.read_bytes()).hexdigest()
        self.escribir(f"semillas/{self.modelo}_seed0.json", semilla)

    def semilla0(self) -> dict:
        return json.loads((self.carpeta / "semillas" / f"{self.modelo}_seed0.json").read_text(encoding="utf-8"))

    def summary(self) -> dict:
        return json.loads((self.carpeta / "summary.json").read_text(encoding="utf-8"))

    def escribir(self, nombre: str, contenido: dict) -> None:
        (self.carpeta / nombre).write_text(json.dumps(contenido), encoding="utf-8")


@pytest.fixture
def mesa(tmp_path, monkeypatch) -> Mesa:
    return Mesa(tmp_path, monkeypatch, "red_gru")


def _filas_origen(pred: pd.DataFrame, ruta: str = SOGAMOSO) -> pd.Index:
    o = pd.to_datetime(pred["origen"]).dt.date
    return pred.index[(o == FECHA_ORIGEN) & (pred["ruta_id"] == ruta)]


# ------------------------------------------------------------------------------------------------- reglas del validador

def _entero(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and float(x).is_integer()


def _numero(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _fecha_valida(x) -> bool:
    return isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) is not None and date.fromisoformat(x) is not None


def validar_pronosticos_py(raiz: dict) -> None:
    """`validarPronosticos` de app/lib/contratos.ts, regla por regla (AssertionError con la ruta)."""
    assert isinstance(raiz["version"], int) and not isinstance(raiz["version"], bool) and raiz["version"] >= 1
    assert isinstance(raiz["juguete"], bool)
    assert "aviso" not in raiz or (isinstance(raiz["aviso"], str) and raiz["aviso"])
    assert _entero(raiz["horizonte"]) and raiz["horizonte"] >= 1
    cuantiles = raiz["cuantiles"]
    assert isinstance(cuantiles, list) and len(cuantiles) >= 1 and all(_numero(c) for c in cuantiles)
    for i, c in enumerate(cuantiles):
        assert 0 < c < 1, f"cuantiles[{i}]"
        assert i == 0 or c > cuantiles[i - 1], f"cuantiles[{i}] no estrictamente creciente"
    assert isinstance(raiz["modelo"], str) and raiz["modelo"]
    assert _fecha_valida(raiz["fecha_origen"])
    assert isinstance(raiz["rutas"], list) and len(raiz["rutas"]) >= 1
    ids = set()
    for i, e in enumerate(raiz["rutas"]):
        assert isinstance(e["ruta_id"], str) and e["ruta_id"] and e["ruta_id"] not in ids, f"rutas[{i}].ruta_id"
        ids.add(e["ruta_id"])
        for lugar in ("origen", "destino"):
            assert set(e[lugar]) >= {"codigo", "nombre"}
            assert all(isinstance(e[lugar][k], str) and e[lugar][k] for k in ("codigo", "nombre"))
        historia = e["historia"]
        assert isinstance(historia, list) and len(historia) >= 1
        for j, h in enumerate(historia):
            assert _fecha_valida(h["fecha"]) and _entero(h["pasajeros"]) and h["pasajeros"] >= 0, f"historia[{j}]"
            assert j == 0 or h["fecha"] > historia[j - 1]["fecha"], "fechas no crecientes"
        assert historia[-1]["fecha"] == raiz["fecha_origen"]
        assert isinstance(e["pronostico"], list) and len(e["pronostico"]) == raiz["horizonte"]
        for j, d in enumerate(e["pronostico"]):
            assert _fecha_valida(d["fecha"]) and _entero(d["h"]) and d["h"] == j + 1
            assert _numero(d["punto"]) and isinstance(d["q"], list) and len(d["q"]) == len(cuantiles)
            assert all(_numero(v) for v in d["q"])
            assert d["punto"] >= 0 and all(v >= 0 for v in d["q"]), "negativo"
            assert all(d["q"][k] >= d["q"][k - 1] for k in range(1, len(d["q"]))), "q decreciente"
        assert isinstance(e["ruta_regreso_id"], str) and e["ruta_regreso_id"]
    for i, e in enumerate(raiz["rutas"]):
        assert e["ruta_regreso_id"] in ids, f"rutas[{i}].ruta_regreso_id"


def validar_coherencia_m1_py(p: dict, o: dict) -> None:
    """`validarCoherenciaM1`: el cuantil por defecto y las opciones existen en el pronóstico; cada ruta tiene parámetros."""
    cuantil = o["parametros"]["globales"]["cuantil"]["valor"]
    assert cuantil in p["cuantiles"]
    for c in o["controles"]:
        if c["ref"] == "globales.cuantil" and c["tipo"] == "opciones":
            assert all(q in p["cuantiles"] for q in c["opciones"])
    for r in p["rutas"]:
        assert r["ruta_id"] in o["parametros"]["composicion_clases"]
        assert r["ruta_id"] in o["parametros"]["por_ruta"]


def test_el_validador_en_python_rechaza_lo_que_rechaza_el_de_la_app(pronosticos):
    """Control de la propia prueba: el port no es vacuo."""
    validar_pronosticos_py(pronosticos)
    malos = []
    p = copy.deepcopy(pronosticos); p["rutas"][0]["pronostico"][3]["q"][1] = -1.0; malos.append(p)
    p = copy.deepcopy(pronosticos); p["rutas"][0]["pronostico"][3]["q"].reverse(); malos.append(p)
    p = copy.deepcopy(pronosticos); p["rutas"][0]["pronostico"].pop(); malos.append(p)
    p = copy.deepcopy(pronosticos); p["rutas"][0]["ruta_regreso_id"] = "no-existe"; malos.append(p)
    p = copy.deepcopy(pronosticos); p["rutas"][0]["historia"][-1]["fecha"] = "2023-11-30"; malos.append(p)
    p = copy.deepcopy(pronosticos); p["cuantiles"] = [0.5, 0.5, 0.9, 0.95]; malos.append(p)
    p = copy.deepcopy(pronosticos); p["juguete"] = "no"; malos.append(p)
    for malo in malos:
        with pytest.raises(AssertionError):
            validar_pronosticos_py(malo)


def test_cumple_el_contrato_de_la_app_y_es_coherente_con_operacion(pronosticos, operacion):
    validar_pronosticos_py(pronosticos)
    validar_coherencia_m1_py(pronosticos, operacion)
    assert set(pronosticos) == {"version", "juguete", "aviso", "modelo", "fecha_origen", "horizonte", "cuantiles", "rutas"}
    for r in pronosticos["rutas"]:
        assert set(r) == {"ruta_id", "origen", "destino", "ruta_regreso_id", "historia", "pronostico"}


def test_las_rutas_de_los_casos_de_paridad_existen_en_el_pronostico(pronosticos, operacion):
    ids = {r["ruta_id"] for r in pronosticos["rutas"]}
    assert {c["entrada"]["ruta_id"] for c in operacion["casos_paridad"]} <= ids
    assert set(operacion["parametros"]["composicion_clases"]) <= ids


# ------------------------------------------------------------------------------------------------- X1, X6: la fuente

def test_x1_punto_y_cuantiles_son_los_del_parquet_sin_redondear(pronosticos, pred_oficial):
    """X1 y X6: filas con origen == fecha_origen, floats tal cual (comparación exacta, no aproximada)."""
    cols = [nombre_cuantil(q) for q in CUANTILES]
    for r in pronosticos["rutas"]:
        esperado = pred_oficial[(pred_oficial["origen"] == FECHA_ORIGEN) & (pred_oficial["ruta_id"] == r["ruta_id"])]
        esperado = esperado.sort_values("h")
        assert len(esperado) == 30
        assert [d["h"] for d in r["pronostico"]] == list(range(1, 31))
        assert [d["punto"] for d in r["pronostico"]] == esperado["punto"].tolist()
        assert [d["q"] for d in r["pronostico"]] == esperado[cols].to_numpy().tolist()
        assert [d["fecha"] for d in r["pronostico"]] == [f.isoformat() for f in esperado["fecha"]]
        for d in r["pronostico"]:
            assert type(d["punto"]) is float and all(type(v) is float for v in d["q"]) and type(d["h"]) is int


def test_x1_no_se_usa_otro_origen(pronosticos, pred_oficial):
    """Si el exportador tomara otro origen, el primer pronóstico de la ruta no sería el del parquet de 2023-12-01."""
    otro = pred_oficial[(pred_oficial["origen"] == date(2023, 11, 24)) & (pred_oficial["ruta_id"] == SOGAMOSO)]
    ruta = next(r for r in pronosticos["rutas"] if r["ruta_id"] == SOGAMOSO)
    assert ruta["pronostico"][0]["fecha"] == "2023-12-02"
    assert ruta["pronostico"][0]["punto"] != otro.sort_values("h")["punto"].iloc[0]


def test_x1_paridad_con_el_pt_de_la_semilla_0(pronosticos, cfg, exp, modelo_oficial):
    """La red guardada (`models/m1/<modelo>_seed0.pt`), con la serie truncada en `fecha_origen`, da lo mismo que el JSON.
    rtol = 1e-5; si no coincide, NO se sube la tolerancia: se reporta la diferencia."""
    torch = pytest.importorskip("torch")
    assert torch is not None
    from src.m1_demanda import experimento

    serie = pd.read_parquet(ROOT / cfg["datos"]["diaria"])
    serie = serie[pd.to_datetime(serie["fecha"]).dt.date <= FECHA_ORIGEN]
    calendario = pd.read_parquet(ROOT / exp["datos"]["calendario"])
    pt = ROOT / exp["experimento"]["modelos"] / f"{modelo_oficial}_seed0.pt"
    red = experimento.cargar_modelo(pt, serie, calendario)
    pred = red.pronosticar(FECHA_ORIGEN, 30, CUANTILES)
    cols = [nombre_cuantil(q) for q in CUANTILES]
    for r in pronosticos["rutas"]:
        g = pred[pred["ruta_id"] == r["ruta_id"]].sort_values("h")
        np.testing.assert_allclose([d["punto"] for d in r["pronostico"]], g["punto"].to_numpy(), rtol=1e-5, atol=0)
        np.testing.assert_allclose([d["q"] for d in r["pronostico"]], g[cols].to_numpy(), rtol=1e-5, atol=0)


# ------------------------------------------------------------------------------------------------- X2, X3: modelo y origen

def test_x2_el_modelo_sale_de_mejor_red(pronosticos, modelo_oficial):
    assert pronosticos["modelo"] == f"{modelo_oficial} (semilla 0)"


def test_x2_el_modelo_no_esta_fijo_en_el_codigo():
    fuente = Path(ep.__file__).read_text(encoding="utf-8")
    assert "red_gru" not in fuente and "red_mlp" not in fuente


def test_x2_con_otra_red_en_mejor_red_sale_esa_red(tmp_path, monkeypatch, cfg):
    m = Mesa(tmp_path, monkeypatch, "red_mlp")
    d = ep.construir(cfg)
    assert d["modelo"] == "red_mlp (semilla 0)"
    validar_pronosticos_py(d)
    assert d["aviso"].startswith("Red red_mlp, semilla 0")
    esperado = m.leer_pred()
    esperado = esperado[(pd.to_datetime(esperado["origen"]).dt.date == FECHA_ORIGEN) & (esperado["ruta_id"] == SOGAMOSO)]
    ruta = next(r for r in d["rutas"] if r["ruta_id"] == SOGAMOSO)
    assert [x["punto"] for x in ruta["pronostico"]] == esperado.sort_values("h")["punto"].tolist()


def test_x3_origen_y_horizonte_salen_de_la_particion(pronosticos, exp):
    particion = ev.construir_particion(exp)
    assert pronosticos["fecha_origen"] == particion.origenes_prueba[-1].isoformat() == "2023-12-01"
    assert pronosticos["horizonte"] == particion.horizonte == 30
    assert pronosticos["cuantiles"] == CUANTILES == list(exp["cuantiles"])


def test_x3_si_cambia_el_ultimo_origen_de_prueba_cambia_el_archivo(tmp_path, monkeypatch, cfg):
    """El origen no está a mano: con una partición que termina el 24-nov se exporta el del 24-nov."""
    Mesa(tmp_path, monkeypatch, "red_gru")
    config = tmp_path / "otro_origen.yaml"
    base = yaml.safe_load((tmp_path / "experimento_temporal.yaml").read_text(encoding="utf-8"))
    base["particion"] = {"prueba": {"ultimo_origen": "2023-11-24"}}
    config.write_text(yaml.safe_dump(base), encoding="utf-8")
    monkeypatch.setattr(ep, "CONFIG_EXPERIMENTO", config)
    d = ep.construir(cfg)
    assert d["fecha_origen"] == "2023-11-24"
    assert d["rutas"][0]["historia"][-1]["fecha"] == "2023-11-24"
    assert d["rutas"][0]["pronostico"][0]["fecha"] == "2023-11-25"


# ------------------------------------------------------------------------------------------------- X4: historia

def test_x4_historia_de_90_dias_sin_sin_registro_y_enteros(pronosticos, diaria):
    inicio = FECHA_ORIGEN - timedelta(days=ep.DIAS_HISTORIA - 1)
    assert ep.DIAS_HISTORIA == 90
    for r in pronosticos["rutas"]:
        g = diaria[(diaria["ruta_id"] == r["ruta_id"]) & (diaria["fecha"] >= inicio) & (diaria["fecha"] <= FECHA_ORIGEN)]
        g = g[~g["sin_registro"]].sort_values("fecha")
        assert [h["fecha"] for h in r["historia"]] == [f.isoformat() for f in g["fecha"]]
        assert [h["pasajeros"] for h in r["historia"]] == g["pasajeros"].tolist()
        assert all(type(h["pasajeros"]) is int for h in r["historia"])
        assert r["historia"][0]["fecha"] == inicio.isoformat() and r["historia"][-1]["fecha"] == "2023-12-01"
        assert len(r["historia"]) == 90


def test_x4_la_historia_no_usa_dias_posteriores_al_origen(pronosticos):
    for r in pronosticos["rutas"]:
        assert max(h["fecha"] for h in r["historia"]) <= pronosticos["fecha_origen"]


def _diaria_modificada(cfg, tmp_path, diaria, mascara) -> dict:
    ruta = tmp_path / "diaria_modificada.parquet"
    mascara(diaria.copy()).to_parquet(ruta, index=False)
    nuevo = copy.deepcopy(cfg)
    nuevo["datos"]["diaria"] = ruta.as_posix()
    return nuevo


def test_x4_origen_sin_registro_da_error_con_mensaje(cfg, diaria, tmp_path):
    def marcar(d):
        d.loc[(d["ruta_id"] == SOGAMOSO) & (d["fecha"] == FECHA_ORIGEN), "sin_registro"] = True
        return d

    with pytest.raises(ValueError, match=rf"{SOGAMOSO}.*sin_registro"):
        ep.construir(_diaria_modificada(cfg, tmp_path, diaria, marcar))


def test_x4_un_dia_sin_registro_dentro_de_la_ventana_se_omite(cfg, diaria, tmp_path):
    dia = FECHA_ORIGEN - timedelta(days=10)

    def marcar(d):
        d.loc[(d["ruta_id"] == SOGAMOSO) & (d["fecha"] == dia), "sin_registro"] = True
        return d

    d = ep.construir(_diaria_modificada(cfg, tmp_path, diaria, marcar))
    ruta = next(r for r in d["rutas"] if r["ruta_id"] == SOGAMOSO)
    assert dia.isoformat() not in [h["fecha"] for h in ruta["historia"]] and len(ruta["historia"]) == 89
    validar_pronosticos_py(d)


# ------------------------------------------------------------------------------------------------- X5: lugares

def test_x5_lugares_y_regreso_salen_de_rutas_yaml(pronosticos, rutas_yaml):
    por_id = {r["ruta_id"]: r for r in rutas_yaml}
    assert [r["ruta_id"] for r in pronosticos["rutas"]] == sorted(por_id) == sorted(RUTAS_6)   # orden de ruta_id
    for r in pronosticos["rutas"]:
        y = por_id[r["ruta_id"]]
        assert r["origen"] == {"codigo": y["origen_divipola"], "nombre": y["origen_municipio"]}
        assert r["destino"] == {"codigo": y["destino_divipola"], "nombre": y["destino_municipio"]}
        assert r["ruta_regreso_id"] == y["ruta_regreso_id"]


def test_x5_rutas_del_parquet_distintas_de_rutas_yaml_da_error(mesa, cfg):
    pred = mesa.leer_pred()
    mesa.escribir_pred(pred[pred["ruta_id"] != "76001-11001"])
    with pytest.raises(ValueError, match="rutas"):
        ep.construir(cfg)


def test_x5_rutas_de_la_serie_distintas_de_rutas_yaml_da_error(cfg, diaria, tmp_path):
    def quitar(d):
        return d[d["ruta_id"] != "52001-52356"]

    with pytest.raises(ValueError, match="rutas"):
        ep.construir(_diaria_modificada(cfg, tmp_path, diaria, quitar))


# ------------------------------------------------------------------------------------------------- X6: errores del parquet

def _alterar(mesa: Mesa, cambio) -> None:
    pred = mesa.leer_pred()
    cambio(pred)
    mesa.escribir_pred(pred)


def test_x6_q_cruzados_da_error(mesa, cfg):
    def cruzar(p):
        i = _filas_origen(p)[4]
        p.loc[i, ["q0.5", "q0.95"]] = [p.loc[i, "q0.95"], p.loc[i, "q0.5"]]

    _alterar(mesa, cruzar)
    with pytest.raises(ValueError, match="decrec"):
        ep.construir(cfg)


def test_x6_valor_negativo_da_error(mesa, cfg):
    _alterar(mesa, lambda p: p.__setitem__("punto", p["punto"].where(p.index != _filas_origen(p)[2], -1.0)))
    with pytest.raises(ValueError, match="negativ"):
        ep.construir(cfg)


def test_x6_cuantil_negativo_da_error(mesa, cfg):
    _alterar(mesa, lambda p: p.__setitem__("q0.5", p["q0.5"].where(p.index != _filas_origen(p)[2], -0.5)))
    with pytest.raises(ValueError, match="negativ"):
        ep.construir(cfg)


@pytest.mark.parametrize("columna", ["punto", "q0.9"])
def test_x6_nan_da_error(mesa, cfg, columna):
    _alterar(mesa, lambda p: p.__setitem__(columna, p[columna].where(p.index != _filas_origen(p)[7], np.nan)))
    with pytest.raises(ValueError, match="NaN"):
        ep.construir(cfg)


def test_x6_falta_un_h_da_error(mesa, cfg):
    mesa.escribir_pred(mesa.leer_pred().drop(index=_filas_origen(mesa.leer_pred())[11]))
    with pytest.raises(ValueError, match="filas"):
        ep.construir(cfg)


def test_x6_h_repetido_da_error(mesa, cfg):
    """Mismas 30 filas, pero un h repetido (y otro ausente)."""
    _alterar(mesa, lambda p: p.__setitem__("h", p["h"].where(p.index != _filas_origen(p)[11], 11)))
    with pytest.raises(ValueError, match="h"):
        ep.construir(cfg)


def test_x6_fecha_distinta_de_origen_mas_h_da_error(mesa, cfg):
    def otra(p):
        i = _filas_origen(p)[3]
        p.loc[i, "fecha"] = p.loc[i, "fecha"] + timedelta(days=1)

    _alterar(mesa, otra)
    with pytest.raises(ValueError, match="fecha"):
        ep.construir(cfg)


def test_x6_columnas_de_cuantil_distintas_de_las_de_la_config_da_error(mesa, cfg):
    original = mesa.leer_pred()
    mesa.escribir_pred(original.drop(columns=["q0.75"]))
    with pytest.raises(ValueError, match="cuantil"):
        ep.construir(cfg)
    mesa.escribir_pred(original.assign(**{"q0.99": original["q0.95"]}))
    with pytest.raises(ValueError, match="cuantil"):
        ep.construir(cfg)


def test_x6_sin_filas_del_origen_da_error(mesa, cfg):
    pred = mesa.leer_pred()
    mesa.escribir_pred(pred[pd.to_datetime(pred["origen"]).dt.date != FECHA_ORIGEN])
    with pytest.raises(ValueError, match="filas"):
        ep.construir(cfg)


def test_x6_un_error_no_deja_archivo_a_medias(mesa, cfg, tmp_path):
    _alterar(mesa, lambda p: p.__setitem__("punto", p["punto"].where(p.index != _filas_origen(p)[2], np.nan)))
    salida = tmp_path / "salida"
    with pytest.raises(ValueError):
        ep.exportar(cfg, salida)
    assert not (salida / "pronosticos.json").exists()


def test_x6_los_cuantiles_van_en_el_orden_de_la_config(pronosticos, pred_oficial):
    """q[k] es la columna del k-ésimo cuantil de `cuantiles`: si se cambiara el orden, cambiarían los valores."""
    d0 = next(r for r in pronosticos["rutas"] if r["ruta_id"] == SOGAMOSO)["pronostico"][0]
    f = pred_oficial[(pred_oficial["origen"] == FECHA_ORIGEN) & (pred_oficial["ruta_id"] == SOGAMOSO) & (pred_oficial["h"] == 1)]
    assert d0["q"] == [float(f[c].iloc[0]) for c in ("q0.5", "q0.75", "q0.9", "q0.95")]
    assert d0["q"] == sorted(d0["q"]) and d0["q"][0] != d0["q"][-1]


# ------------------------------------------------------------------------------------------------- X7: version y aviso

def test_x7_version_y_juguete(pronosticos):
    assert pronosticos["version"] == ex.VERSION_ESQUEMA and pronosticos["juguete"] is False


def _num(x: float) -> str:
    return f"{round(x, 3):.3f}".replace(".", ",")


def _fecha_larga(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _fuentes(exp, cfg):
    carpeta = ROOT / exp["experimento"]["carpeta"]
    semilla = json.loads((carpeta / "semillas" / "red_gru_seed0.json").read_text(encoding="utf-8"))
    resumen = json.loads((carpeta / "summary.json").read_text(encoding="utf-8"))
    return semilla, resumen


def test_x7_el_aviso_es_corto_en_espanol_sencillo_y_sin_palabras_prohibidas(pronosticos):
    a = pronosticos["aviso"]
    assert 0 < len(a) <= 550, len(a)
    assert "significativ" not in a.lower()
    assert not re.search(r"\d\.\d", a)


def test_x7_cada_numero_del_aviso_es_el_de_su_archivo(pronosticos, exp, cfg, diaria, rutas_yaml):
    """Los números del aviso, uno a uno y en orden, con el redondeo declarado (3 decimales, coma decimal)."""
    semilla, resumen = _fuentes(exp, cfg)
    particion = ev.construir_particion(exp)
    modelo = "red_gru"
    m0 = semilla["metricas"]["TODAS"]
    primero = FECHA_ORIGEN + timedelta(days=1)
    ultimo = FECHA_ORIGEN + timedelta(days=particion.horizonte)
    fin_datos = diaria["fecha"].max()
    esperado = [
        str(semilla["run_id"]),                                              # semilla 0
        str(particion.fin_entrenamiento.day), str(particion.fin_entrenamiento.year),
        str(particion.horizonte),
        str(primero.day), str(ultimo.day), str(ultimo.year),
        str(fin_datos.day), str(fin_datos.year),
        _num(m0["mase"]),
        str(resumen["modelos"][modelo]["n_validas"]),
        _num(resumen["modelos"][modelo]["TODAS"]["mase"]["media"]),
        _num(resumen["modelos"][resumen["comparacion"]["referencia"]]["TODAS"]["mase"]["media"]),
        _num(m0["cobertura_q0.9"]), _num(m0["cobertura_q0.95"]),
        _num(semilla["metricas"]["por_ruta"][SOGAMOSO]["cobertura_q0.9"]),
    ]
    texto = pronosticos["aviso"].replace(SOGAMOSO, "").replace("P90", "").replace("P95", "")
    assert re.findall(r"\d+(?:,\d+)?", texto) == esperado, pronosticos["aviso"]
    # valores concretos de hoy (los de la ficha del PR): si cambian los archivos, cambian las dos listas a la vez
    assert esperado[9:11] + esperado[11:13] == ["1,116", "30", "1,057", "1,099"]


def test_x7_el_aviso_dice_lo_que_debe(pronosticos, exp, cfg, diaria, rutas_yaml):
    a = pronosticos["aviso"]
    y = next(r for r in rutas_yaml if r["ruta_id"] == SOGAMOSO)
    particion = ev.construir_particion(exp)
    assert a.startswith("Red red_gru, semilla 0")
    assert f"entrenada hasta el {_fecha_larga(particion.fin_entrenamiento)}" in a
    assert f"ya ocurrieron (datos hasta el {_fecha_larga(diaria['fecha'].max())})" in a
    assert f"{y['origen_municipio']} → {y['destino_municipio']} ({SOGAMOSO})" in a
    assert "subestima" in a and "puede faltar flota" in a
    assert "se equivoca más que la regresión" in a                      # la semilla 0 (1,116) pierde con la regresión (1,099)
    assert "tiende a sobrar flota" in a                           # P90 y P95 de la semilla 0 cubren más que su nombre
    assert "MASE" in a and "30 semillas" in a


def _cifras_base() -> "ep.Cifras":
    return ep.Cifras(
        modelo="red_x", run_id=0, fin_entrenamiento=date(2022, 12, 31), primer_dia=date(2023, 12, 2),
        ultimo_dia=date(2023, 12, 31), fin_datos=date(2023, 12, 31), horizonte=30, mase_semilla=1.116,
        mase_media=1.057, n_semillas=30, mase_referencia=1.099, cobertura={0.9: 0.933, 0.95: 0.994},
        ruta_id="1-2", ruta_origen="UNO", ruta_destino="DOS", ruta_sesgo=-813.0, ruta_cobertura_p90=0.723)


def test_x7_rama_de_la_regresion_en_los_dos_sentidos():
    c = _cifras_base()
    arriba = ep.redactar_aviso(c)
    assert "se equivoca más que la regresión" in arriba and "no se equivoca" not in arriba
    abajo = ep.redactar_aviso(dataclasses.replace(c, mase_semilla=1.050))
    assert "no se equivoca más que la regresión" in abajo
    assert "1,050" in abajo and "1,116" not in abajo


def test_x7_rama_de_la_cobertura_en_los_tres_sentidos():
    c = _cifras_base()
    mas = ep.redactar_aviso(c)
    assert "tiende a sobrar flota" in mas
    menos = ep.redactar_aviso(dataclasses.replace(c, cobertura={0.9: 0.85, 0.95: 0.90}))
    assert "tiende a sobrar flota" not in menos and "cubren menos de lo que dice su nombre" in menos
    mixto = ep.redactar_aviso(dataclasses.replace(c, cobertura={0.9: 0.85, 0.95: 0.99}))
    assert "tiende a sobrar flota" not in mixto and "cubren menos de lo que dice su nombre" not in mixto
    assert "una cubre más y otra menos de lo que dice su nombre" in mixto


def test_x7_rama_de_la_ruta_segun_el_signo_del_sesgo_y_la_cobertura():
    c = _cifras_base()
    sub = ep.redactar_aviso(c)
    assert "la red subestima" in sub and "puede faltar flota" in sub
    sub_sin_falta = ep.redactar_aviso(dataclasses.replace(c, ruta_cobertura_p90=0.95))
    assert "la red subestima" in sub_sin_falta and "puede faltar flota" not in sub_sin_falta
    sobre = ep.redactar_aviso(dataclasses.replace(c, ruta_sesgo=25.0))
    assert "la red no subestima" in sobre and "puede faltar flota" not in sobre and "la red subestima" not in sobre


def test_x7_el_aviso_nunca_dice_significativo_ni_usa_punto_decimal():
    c = _cifras_base()
    for cambio in ({}, {"mase_semilla": 1.0}, {"cobertura": {0.9: 0.8, 0.95: 0.9}}, {"ruta_sesgo": 3.0}):
        a = ep.redactar_aviso(dataclasses.replace(c, **cambio))
        assert "significativ" not in a.lower() and not re.search(r"\d\.\d", a) and len(a) <= 550


def test_x7_los_30_dias_que_no_han_ocurrido_dan_error():
    c = dataclasses.replace(_cifras_base(), fin_datos=date(2023, 12, 15))
    with pytest.raises(ValueError, match="ya ocurrieron|ocurrido|posteriores"):
        ep.redactar_aviso(c)


def test_x7_un_mes_distinto_cambia_el_rango_de_fechas():
    c = dataclasses.replace(_cifras_base(), primer_dia=date(2023, 11, 25), ultimo_dia=date(2023, 12, 24))
    a = ep.redactar_aviso(c)
    assert "25 de noviembre al 24 de diciembre de 2023" in a


def _cambiar_semilla(m: Mesa, ruta: list[str], valor) -> None:
    s = m.semilla0()
    destino = s
    for k in ruta[:-1]:
        destino = destino[k]
    destino[ruta[-1]] = valor
    m.escribir(f"semillas/{m.modelo}_seed0.json", s)


def _cambiar_summary(m: Mesa, ruta: list[str], valor) -> None:
    s = m.summary()
    destino = s
    for k in ruta[:-1]:
        destino = destino[k]
    destino[ruta[-1]] = valor
    m.escribir("summary.json", s)


def test_x7_cada_cifra_del_aviso_se_lee_de_su_archivo(mesa, cfg):
    """Cambiar una cifra en su archivo cambia el aviso en esa cifra y solo en ella (no hay números a mano)."""
    base = ep.construir(cfg)["aviso"]
    casos = [
        (_cambiar_semilla, ["metricas", "TODAS", "mase"], 0.987654, "0,988", "1,116"),
        (_cambiar_semilla, ["metricas", "TODAS", "cobertura_q0.9"], 0.912345, "0,912", "0,933"),
        (_cambiar_semilla, ["metricas", "TODAS", "cobertura_q0.95"], 0.971111, "0,971", "0,994"),
        (_cambiar_semilla, ["metricas", "por_ruta", SOGAMOSO, "cobertura_q0.9"], 0.555555, "0,556", "0,723"),
        (_cambiar_summary, ["modelos", "red_gru", "TODAS", "mase", "media"], 1.234567, "1,235", "1,057"),
        (_cambiar_summary, ["modelos", "regresion_calendario", "TODAS", "mase", "media"], 1.0, "1,000", "1,099"),
        (_cambiar_summary, ["modelos", "red_gru", "n_validas"], 29, "29 semillas", "30 semillas"),
    ]
    for cambiar, ruta, valor, aparece, desaparece in casos:
        m = mesa
        original = m.semilla0() if cambiar is _cambiar_semilla else m.summary()
        cambiar(m, ruta, valor)
        a = ep.construir(cfg)["aviso"]
        assert aparece in a and desaparece not in a, (ruta, a)
        assert len(a) <= 550
        m.escribir(f"semillas/{m.modelo}_seed0.json" if cambiar is _cambiar_semilla else "summary.json", original)
    assert ep.construir(cfg)["aviso"] == base


def test_x7_el_parquet_debe_ser_el_de_la_semilla_0(mesa, cfg):
    """La huella `archivos.pred_test` de la semilla 0 debe ser la del parquet exportado."""
    s = mesa.semilla0()
    s["archivos"]["pred_test"] = "0" * 64
    mesa.escribir(f"semillas/{mesa.modelo}_seed0.json", s)
    with pytest.raises(ValueError, match="pred_test|huella|semilla 0"):
        ep.construir(cfg)


def test_x7_la_semilla_del_archivo_debe_ser_la_0_y_el_modelo_el_mismo(mesa, cfg):
    s = mesa.semilla0()
    s["run_id"] = 3
    mesa.escribir(f"semillas/{mesa.modelo}_seed0.json", s)
    with pytest.raises(ValueError, match="run_id|semilla"):
        ep.construir(cfg)


def test_x7_el_signo_del_sesgo_sale_del_pred_test(mesa, cfg):
    """Con el pronóstico de Sogamoso muy por encima de lo observado, la frase pasa a «no subestima»."""
    pred = mesa.leer_pred()
    pred.loc[pred["ruta_id"] == SOGAMOSO, "punto"] = pred.loc[pred["ruta_id"] == SOGAMOSO, "y"].fillna(0) + 5000.0
    mesa.escribir_pred(pred)
    a = ep.construir(cfg)["aviso"]
    assert "la red no subestima" in a and "puede faltar flota" not in a


# ------------------------------------------------------------------------------------------------- escritura y reproducibilidad

def test_exportar_escribe_bytes_identicos_en_dos_corridas(cfg, tmp_path):
    a = ep.exportar(cfg, tmp_path / "a")
    b = ep.exportar(cfg, tmp_path / "b")
    assert a.name == "pronosticos.json" and a.read_bytes() == b.read_bytes()


def test_exportar_utf8_sin_cr_ni_escapes_ni_redondeo(cfg, pronosticos, tmp_path):
    destino = ep.exportar(cfg, tmp_path)
    crudo = destino.read_bytes()
    assert b"\r" not in crudo and crudo.endswith(b"}\n") and b"\\u" not in crudo
    assert "BOGOTÁ".encode("utf-8") in crudo and "→".encode("utf-8") in crudo
    assert json.loads(crudo.decode("utf-8")) == pronosticos
    assert crudo.decode("utf-8") == json.dumps(pronosticos, ensure_ascii=False, indent=1) + "\n"


def test_los_floats_no_se_redondean(pronosticos, pred_oficial):
    ruta = next(r for r in pronosticos["rutas"] if r["ruta_id"] == SOGAMOSO)
    crudo = pred_oficial[(pred_oficial["origen"] == FECHA_ORIGEN) & (pred_oficial["ruta_id"] == SOGAMOSO)].sort_values("h")
    assert any(len(repr(float(v)).split(".")[-1]) > 6 for v in crudo["punto"])        # el parquet trae muchos decimales
    assert [d["punto"] for d in ruta["pronostico"]] == [float(v) for v in crudo["punto"]]


@pytest.mark.skipif(json.loads(SERVIDO.read_text(encoding="utf-8")).get("juguete") is True,
                    reason="pronosticos.json servido es de juguete (hasta que el orquestador corra `run.py export`)")
def test_el_archivo_versionado_es_una_exportacion_nueva(cfg, tmp_path):
    destino = ep.exportar(cfg, tmp_path)
    assert destino.read_bytes() == SERVIDO.read_bytes()


def _en_subproceso(codigo: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, capture_output=True, text=True, timeout=300)


def test_importar_y_construir_no_cargan_torch_ni_modulos_prohibidos():
    codigo = (
        "import sys\n"
        "from src.comun.config import load_config\n"
        "from src.m1_demanda import exportar as ex, exportar_pronosticos as ep\n"
        "ep.construir(load_config(ex.CONFIG))\n"
        "malos = sorted(m for m in sys.modules if m == 'torch' or m.startswith('torch.') or m.startswith('src.m3_')\n"
        "               or m in ('src.m1_demanda.experimento', 'src.m1_demanda.redes', 'src.m1_demanda.hpo'))\n"
        "print('MALOS', malos)\n"
        "assert not malos, malos\n"
    )
    r = _en_subproceso(codigo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "MALOS []" in r.stdout


def test_rutas_relativas_a_la_raiz_y_no_al_cwd(cfg, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert ep.construir(cfg)["fecha_origen"] == "2023-12-01"


# ------------------------------------------------------------------------------------------------- X8: enganche en exportar.main

def test_main_none_escribe_los_dos_archivos_en_temporal_y_sin_red(monkeypatch, tmp_path):
    def sin_red(*a, **k):
        raise AssertionError("la exportación no debe usar la red")

    monkeypatch.setattr(socket.socket, "connect", sin_red)
    monkeypatch.setattr(ex, "APP_DIR", tmp_path)
    assert ex.main(None) == 0
    p = json.loads((tmp_path / "pronosticos.json").read_text(encoding="utf-8"))
    o = json.loads((tmp_path / "operacion.json").read_text(encoding="utf-8"))
    assert p["juguete"] is False and o["juguete"] is False
    validar_pronosticos_py(p)
    validar_coherencia_m1_py(p, o)


def test_main_reemplaza_un_pronosticos_de_juguete_y_escribe_operacion_real(tmp_path):
    (tmp_path / "pronosticos.json").write_text('{"juguete": true}', encoding="utf-8")
    (tmp_path / "operacion.json").write_text('{"juguete": true}', encoding="utf-8")
    assert ex.main(["--app", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "pronosticos.json").read_text(encoding="utf-8"))["juguete"] is False
    assert json.loads((tmp_path / "operacion.json").read_text(encoding="utf-8"))["juguete"] is False


def test_forzar_pasa_la_guarda_de_juguete(monkeypatch, tmp_path):
    """Con `exportar_pronosticos` sin efecto, el juguete sigue en la carpeta: la guarda de Camila lo protege y --forzar la
    salta."""
    monkeypatch.setattr(ex, "exportar_pronosticos", lambda cfg, carpeta: None)
    (tmp_path / "pronosticos.json").write_text('{"juguete": true}', encoding="utf-8")
    assert ex.main(["--app", str(tmp_path), "--forzar"]) == 0
    assert json.loads((tmp_path / "operacion.json").read_text(encoding="utf-8"))["juguete"] is False


def test_el_orden_es_pronosticos_y_despues_operacion(monkeypatch, tmp_path):
    orden = []
    real_p, real_o = ex.exportar_pronosticos, ex.exportar
    monkeypatch.setattr(ex, "exportar_pronosticos", lambda cfg, carpeta: (orden.append("pronosticos"), real_p(cfg, carpeta))[1])
    monkeypatch.setattr(ex, "exportar", lambda cfg, carpeta: (orden.append("operacion"), real_o(cfg, carpeta))[1])
    assert ex.main(["--app", str(tmp_path)]) == 0
    assert orden == ["pronosticos", "operacion"]


def test_exportar_pronosticos_de_camila_escribe_el_archivo_de_andres(cfg, tmp_path):
    ex.exportar_pronosticos(cfg, tmp_path)
    assert (tmp_path / "pronosticos.json").is_file() and not (tmp_path / "operacion.json").exists()
    assert json.loads((tmp_path / "pronosticos.json").read_text(encoding="utf-8")) == ep.construir(cfg)


def test_las_constantes_del_modulo():
    assert ep.CONFIG_EXPERIMENTO == EXPERIMENTO and ep.DIAS_HISTORIA == 90
