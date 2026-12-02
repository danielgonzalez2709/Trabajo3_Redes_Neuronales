"""AN-6 (bloque B, F12a): sensibilidad de la red de M1 al calendario (`src/m1_demanda/sensibilidad_red.py`).

Con una red diminuta entrenada en la prueba (2 rutas sintéticas, 1 época) se comprueba cada regla del módulo; con los
archivos reales, que el JSON versionado es el de una corrida nueva y que el escenario base reproduce `pred_test`. Sin internet.

Las pruebas que alteran un archivo de entrada reescriben después `semillas/red_gru_seed0.json` con las huellas nuevas: así
llegan a la regla que se quiere probar y no se quedan en la guarda de las huellas (que tiene sus propias pruebas).
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import socket
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
from test_ventanas_m1 import calendario_juguete

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import experimento as ex
from src.m1_demanda import redes as rd
from src.m1_demanda import referencia as ref
from src.m1_demanda import sensibilidad_red as sr
from src.m1_demanda import ventanas as ve

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTO = ROOT / "configs" / "m1" / "experimento.yaml"
BASE = ROOT / "configs" / "m1" / "base.yaml"
VERSIONADO = ROOT / "results" / "data" / "m1" / "sensibilidad_red.json"
RUTAS = ("00001-00002", "00002-00001")
ORIGENES = (date(2023, 2, 22), date(2023, 3, 1))
ORIGEN = ORIGENES[-1]
CUANTILES = [0.5, 0.75, 0.9, 0.95]


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


# ------------------------------------------------------------------------------------------------- entorno diminuto

def _sha(archivo: Path) -> str:
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


def _calendario() -> pd.DataFrame:
    """Juguete con banderas a mano: unas en el pasado (<= origen) y otras en el futuro; semana_santa nunca."""
    cal = calendario_juguete(municipios=("00001", "00002"), desde="2021-01-01", hasta="2023-12-31")
    fecha = pd.to_datetime(cal["fecha"])
    cal.loc[fecha == "2023-02-20", ["festivo", "fin_de_anio"]] = True            # pasado: entra en `pasado` (especial)
    cal.loc[(fecha >= "2023-03-18") & (fecha <= "2023-03-20"), "puente"] = True
    cal.loc[fecha == "2023-03-20", "festivo"] = True
    cal.loc[fecha == "2023-03-05", "jueves_viernes_santo"] = True
    cal.loc[fecha == "2023-03-05", "fin_de_anio"] = True
    cal.loc[(fecha >= "2023-03-10") & (fecha <= "2023-03-12"), "vacaciones_escolares_00001"] = True
    cal.loc[fecha == "2023-02-25", "vacaciones_escolares_00001"] = True           # pasado
    return cal


def _serie() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    dias = pd.date_range("2021-06-01", "2023-04-30", freq="D")
    filas = []
    for i, ruta in enumerate(RUTAS):
        base = 150 + 100 * i + 30 * (dias.day_of_week.to_numpy() >= 4)
        filas.append(pd.DataFrame({"ruta_id": ruta, "fecha": dias.date, "pasajeros": rng.poisson(base),
                                   "sin_registro": False}))
    serie = pd.concat(filas, ignore_index=True)
    marca = (serie["ruta_id"] == RUTAS[0]) & (serie["fecha"] == date(2022, 1, 10))
    serie.loc[marca, ["pasajeros", "sin_registro"]] = [0, True]
    return serie


def _cfg_experimento() -> dict:
    cfg = load_config(EXPERIMENTO)
    cfg["datos"]["diaria"] = "data/demanda.parquet"
    cfg["datos"]["calendario"] = "data/calendario.parquet"
    cfg["particion"]["prueba"] = {"ultimo_origen": str(ORIGEN), "n_origenes": len(ORIGENES), "paso_dias": 7}
    cfg["experimento"]["carpeta"] = "resultados"
    cfg["experimento"]["modelos"] = "modelos"
    return cfg


def escribir_semilla(raiz: Path, **cambios) -> None:
    """`semillas/red_gru_seed0.json` con las huellas de lo que hay en disco (más los `cambios` de nivel superior)."""
    cfg = _cfg_experimento()
    doc = {"modelo": "red_gru", "run_id": 0, "semilla": 2026, "estado": "completada",
           "archivos": {"modelo": _sha(raiz / "modelos" / "red_gru_seed0.pt"),
                        "pred_test": _sha(raiz / "resultados" / "pred_test_red_gru.parquet")},
           "evidencia": {"demanda_diaria_sha256": _sha(raiz / cfg["datos"]["diaria"]),
                         "calendario_sha256": _sha(raiz / cfg["datos"]["calendario"])}}
    doc |= cambios
    destino = raiz / "resultados" / "semillas" / "red_gru_seed0.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(doc), encoding="utf-8")


def crear_entorno(raiz: Path) -> None:
    (raiz / "data").mkdir(parents=True)
    (raiz / "resultados").mkdir()
    serie, cal = _serie(), _calendario()
    serie.to_parquet(raiz / "data" / "demanda.parquet")
    cal.to_parquet(raiz / "data" / "calendario.parquet")
    cfg_red = apply_overrides(load_config(BASE), ["modelo.unidades=8", "modelo.ventana=14", "entrenamiento.tam_lote=512",
                                                  "modelo.tipo=gru", "modelo.capas=1"])
    fin = date.fromisoformat(cfg_red["datos"]["fin_entrenamiento"])
    red = rd.fabrica_red(cfg_red, fin, epocas=1, semilla=0)
    red.ajustar(ev.mascara_observada(serie).rename(columns={"y": "pasajeros"}), cal)
    ex.guardar_modelo(red, raiz / "modelos" / "red_gru_seed0.pt")
    pred = pd.concat([red.pronosticar(o, 30, CUANTILES).assign(origen=o, y=np.nan) for o in ORIGENES], ignore_index=True)
    pred.to_parquet(raiz / "resultados" / "pred_test_red_gru.parquet")
    (raiz / "resultados" / "mejor_red.json").write_text(json.dumps({"modelo": "red_gru"}), encoding="utf-8")
    escribir_semilla(raiz)


@pytest.fixture(scope="module")
def modelo_base(tmp_path_factory) -> Path:
    raiz = tmp_path_factory.mktemp("sensibilidad")
    crear_entorno(raiz)
    return raiz


@pytest.fixture
def raiz(modelo_base, tmp_path) -> Path:
    """Copia por prueba del entorno (las pruebas lo alteran)."""
    import shutil

    destino = tmp_path / "entorno"
    shutil.copytree(modelo_base, destino)
    return destino


def construir(raiz: Path) -> dict:
    return sr.construir(_cfg_experimento(), raiz)


@pytest.fixture(scope="module")
def doc(modelo_base) -> dict:
    return construir(modelo_base)


# ------------------------------------------------------------------------------------------------- esquema y contenido

def test_esquema_y_escenarios_salen_de_ventanas(doc):
    esperados = [f"sin_{c}" for c in ve.COLUMNAS_CALENDARIO] + ["sin_vacaciones"]
    assert [e["id"] for e in doc["escenarios"]] == esperados
    assert list(doc) == ["modelo", "run_id", "semilla", "origen", "horizonte", "cuantil", "alcance", "fechas", "escenarios",
                         "pronosticos", "diferencia_total_punto", "reproduccion_base", "evidencia", "nota"]
    assert (doc["modelo"], doc["run_id"], doc["semilla"], doc["origen"], doc["horizonte"], doc["cuantil"]) == (
        "red_gru", 0, 2026, "2023-03-01", 30, "q0.9")
    assert doc["fechas"][0] == "2023-03-02" and doc["fechas"][-1] == "2023-03-31" and len(doc["fechas"]) == 30
    assert doc["alcance"] == "solo los días posteriores al origen (el pasado no cambia)"
    assert "no es un efecto causal" in doc["nota"]
    assert set(doc["evidencia"]) == {"modelo_sha256", "pred_test_sha256", "calendario_sha256", "demanda_diaria_sha256",
                                     "version_torch"}
    assert doc["reproduccion_base"]["tolerancia_relativa"] == 1e-5
    for e in doc["escenarios"]:
        assert e["etiqueta"] and not any(c.endswith("_conocible_desde") for c in e["columnas"])
        assert set(e["dias_activos"]) == set(RUTAS)
    assert [e["columnas"] for e in doc["escenarios"]][-1] == ["vacaciones_escolares_00001", "vacaciones_escolares_00002"]
    assert "dia_semana" not in {c for e in doc["escenarios"] for c in e["columnas"]}


def test_pronosticos_tienen_base_y_cada_escenario(doc):
    ids = ["base"] + [e["id"] for e in doc["escenarios"]]
    for ruta in RUTAS:
        assert list(doc["pronosticos"][ruta]) == ids
        for serie in doc["pronosticos"][ruta].values():
            assert list(serie) == ["punto", "q0.9"] and len(serie["punto"]) == len(serie["q0.9"]) == 30


def test_dias_activos_son_los_del_calendario_y_el_inactivo_da_cero_exacto(doc):
    activos = {e["id"]: e["dias_activos"] for e in doc["escenarios"]}
    assert activos["sin_festivo"] == {RUTAS[0]: 1, RUTAS[1]: 1}          # 2023-03-20
    assert activos["sin_puente"] == {RUTAS[0]: 3, RUTAS[1]: 3}
    assert activos["sin_jueves_viernes_santo"] == {RUTAS[0]: 1, RUTAS[1]: 1}
    assert activos["sin_fin_de_anio"] == {RUTAS[0]: 1, RUTAS[1]: 1}      # el del 2023-02-20 es pasado: no cuenta
    assert activos["sin_vacaciones"] == {RUTAS[0]: 3, RUTAS[1]: 0}       # municipio de origen de cada ruta
    assert activos["sin_semana_santa"] == {RUTAS[0]: 0, RUTAS[1]: 0}
    for ruta in RUTAS:
        assert doc["diferencia_total_punto"][ruta]["sin_semana_santa"] == 0.0
        base = doc["pronosticos"][ruta]["base"]["punto"]
        assert doc["pronosticos"][ruta]["sin_semana_santa"]["punto"] == base
    assert doc["diferencia_total_punto"][RUTAS[1]]["sin_vacaciones"] == 0.0


def test_escenario_activo_cambia_y_la_diferencia_total_es_la_suma(doc):
    for ruta in RUTAS:
        base = np.array(doc["pronosticos"][ruta]["base"]["punto"])
        for e in doc["escenarios"]:
            punto = np.array(doc["pronosticos"][ruta][e["id"]]["punto"])
            assert doc["diferencia_total_punto"][ruta][e["id"]] == pytest.approx(float((punto - base).sum()), abs=1e-9)
            if e["dias_activos"][ruta]:
                assert not np.array_equal(punto, base), f"{e['id']} está activo y no cambia nada"
    antes_de_activo = np.array(doc["pronosticos"][RUTAS[0]]["sin_festivo"]["punto"]) - np.array(
        doc["pronosticos"][RUTAS[0]]["base"]["punto"])
    assert np.count_nonzero(antes_de_activo) >= 1


def test_el_base_reproduce_pred_test(modelo_base, doc):
    pred = pd.read_parquet(modelo_base / "resultados" / "pred_test_red_gru.parquet")
    pred = pred[pred["origen"] == ORIGEN]
    for ruta in RUTAS:
        g = pred[pred["ruta_id"] == ruta].sort_values("h")
        np.testing.assert_allclose(doc["pronosticos"][ruta]["base"]["punto"], g["punto"], rtol=1e-5)
        np.testing.assert_allclose(doc["pronosticos"][ruta]["base"]["q0.9"], g["q0.9"], rtol=1e-5)
    assert 0 <= doc["reproduccion_base"]["max_diferencia_relativa"] <= 1e-5


# ------------------------------------------------------------------------------------------------- días fuera de train (AN-6g)

def test_dias_fuera_de_train_en_el_entorno_falso(doc):
    """Train falso (2021-06-01…2022-12-31): solo trae ceros y un festivo suelto (2021-06-10); lo demás es combinación nueva."""
    fuera = {e["id"]: e["dias_fuera_de_train"] for e in doc["escenarios"]}
    assert all(set(v) == set(RUTAS) for v in fuera.values())
    assert fuera["sin_festivo"] == {RUTAS[0]: 1, RUTAS[1]: 1}           # 03-20 queda con puente solo
    assert fuera["sin_puente"] == {RUTAS[0]: 0, RUTAS[1]: 0}            # 03-18/19 quedan en ceros y 03-20 en festivo solo: vistas
    assert fuera["sin_jueves_viernes_santo"] == {RUTAS[0]: 1, RUTAS[1]: 1}
    assert fuera["sin_fin_de_anio"] == {RUTAS[0]: 1, RUTAS[1]: 1}
    assert fuera["sin_vacaciones"] == {RUTAS[0]: 0, RUTAS[1]: 0}        # los 3 días quedan en ceros: está en train
    assert fuera["sin_semana_santa"] == {RUTAS[0]: 0, RUTAS[1]: 0}
    for e in doc["escenarios"]:
        for ruta in RUTAS:
            assert 0 <= e["dias_fuera_de_train"][ruta] <= e["dias_activos"][ruta]


def test_las_claves_de_cada_escenario_son_las_previstas(doc):
    for escenario in doc["escenarios"]:
        assert list(escenario) == ["id", "etiqueta", "columnas", "dias_activos", "dias_fuera_de_train"]


def _calendario_chico() -> pd.DataFrame:
    fechas = pd.date_range("2022-01-01", "2022-01-10")
    cal = pd.DataFrame({"fecha": fechas.date})
    for c in ve.COLUMNAS_CALENDARIO:
        cal[c] = False
    cal["vacaciones_escolares_00001"] = pd.array([None, True] + [False] * 8, dtype="boolean")   # el nulo cuenta como 0
    cal.loc[2, "festivo"] = True                                # 2022-01-03: festivo solo
    cal.loc[3, ["festivo", "puente"]] = True                    # 2022-01-04: festivo + puente
    return cal


def test_combinaciones_de_train_usa_solo_el_rango_y_cuenta_el_nulo_como_cero():
    cal = _calendario_chico()
    todas = sr.combinaciones_de_train(cal, "00001", date(2022, 1, 1), date(2022, 1, 10))
    assert (False,) * 6 in todas and (True, False, False, False, False, False) in todas
    assert (True, True, False, False, False, False) in todas
    assert (False, False, False, False, False, True) in todas
    solo_inicio = sr.combinaciones_de_train(cal, "00001", date(2022, 1, 1), date(2022, 1, 3))
    assert (True, True, False, False, False, False) not in solo_inicio       # 01-04 queda fuera del rango
    assert (False, False, False, False, False, True) in solo_inicio           # 01-02 (vacaciones) sí
    assert sr.combinaciones_de_train(cal, "00001", date(2022, 1, 1), date(2022, 1, 1)) == {(False,) * 6}   # 01-01: el nulo


def _tensor(*dias: list[int]) -> dict:
    """Tensor de calendario (1 ruta, días, 13) con las seis binarias dadas por día (festivo … vacaciones)."""
    cal = np.zeros((1, len(dias), ve.N_VARIABLES_CALENDARIO))
    for i, d in enumerate(dias):
        cal[0, i, sr.INDICE_COMUNES:] = d
    return {"calendario": cal}


def test_dias_fuera_de_train_cuenta_solo_dias_cambiados_con_combinacion_nueva():
    vistas = {(False,) * 6, (True, False, False, False, False, False)}
    base = _tensor([1, 1, 0, 0, 0, 0], [1, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0])
    festivo = sr.INDICE_COMUNES
    # festivo apagado: día 1 -> (0,1,0,...) nueva; día 2 -> ceros, vista; día 3 no cambia (no estaba encendido)
    assert sr.dias_fuera_de_train(base, festivo, ["00001-00002"], {"00001": vistas}) == {"00001-00002": 1}
    mas_vistas = {"00001": vistas | {(False, True, False, False, False, False)}}
    assert sr.dias_fuera_de_train(base, festivo, ["00001-00002"], mas_vistas) == {"00001-00002": 0}


def test_si_train_fuera_todo_el_calendario_no_habria_combinaciones_nuevas(modelo_base):
    """Si «train» fuera todo el calendario, ninguna combinación sería nueva; el resultado honesto no es ese."""
    entradas = sr.leer_entradas(_cfg_experimento(), modelo_base)
    cal = entradas.calendario
    honesto = sr.combinaciones_de_train(cal, "00001", date(2021, 6, 1), date(2022, 12, 31))
    todo = sr.combinaciones_de_train(cal, "00001", date(2021, 1, 1), date(2023, 12, 31))
    modelo = sr.modelo_con(entradas, cal)
    tensores = sr.ejemplo(modelo, entradas.origen)
    rutas = sorted(modelo._respaldo)
    esc = sr.escenarios(cal, rutas)[0]
    a = sr.dias_fuera_de_train(tensores, esc["indice"], rutas, {"00001": honesto, "00002": honesto})
    b = sr.dias_fuera_de_train(tensores, esc["indice"], rutas, {"00001": todo, "00002": todo})
    assert a[RUTAS[0]] == 1 and b[RUTAS[0]] == 0


# ------------------------------------------------------------------------------------------------- guardas

def test_guarda_de_reproduccion_falla_y_no_escribe(raiz, tmp_path):
    ruta = raiz / "resultados" / "pred_test_red_gru.parquet"
    pred = pd.read_parquet(ruta)
    fila = (pred["origen"] == ORIGEN) & (pred["ruta_id"] == RUTAS[0]) & (pred["h"] == 5)
    pred.loc[fila, "q0.9"] *= 1.01
    pred.to_parquet(ruta)
    escribir_semilla(raiz)
    salida = tmp_path / "salida.json"
    with pytest.raises(ValueError, match="no reproduce pred_test"):
        sr.escribir(_cfg_experimento(), salida, raiz)
    assert not salida.exists() and not list(tmp_path.glob(".salida*"))


def test_guarda_de_reproduccion_tolera_ruido_menor_a_1e_5(raiz):
    ruta = raiz / "resultados" / "pred_test_red_gru.parquet"
    pred = pd.read_parquet(ruta)
    pred.loc[pred["origen"] == ORIGEN, "punto"] *= 1 + 1e-7
    pred.to_parquet(ruta)
    escribir_semilla(raiz)
    assert construir(raiz)["reproduccion_base"]["max_diferencia_relativa"] > 0


@pytest.mark.parametrize("clave", ["modelo", "pred_test"])
def test_huella_de_archivo_distinta_falla(raiz, clave):
    doc = json.loads((raiz / "resultados" / "semillas" / "red_gru_seed0.json").read_text())
    doc["archivos"][clave] = "0" * 64
    (raiz / "resultados" / "semillas" / "red_gru_seed0.json").write_text(json.dumps(doc))
    with pytest.raises(ValueError, match=clave):
        construir(raiz)


@pytest.mark.parametrize("clave", ["demanda_diaria_sha256", "calendario_sha256"])
def test_huella_de_evidencia_distinta_falla(raiz, clave):
    ruta = raiz / "resultados" / "semillas" / "red_gru_seed0.json"
    doc = json.loads(ruta.read_text())
    doc["evidencia"][clave] = "0" * 64
    ruta.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match=clave):
        construir(raiz)


def test_semilla_que_no_es_la_cero_falla(raiz):
    escribir_semilla(raiz, run_id=3)
    with pytest.raises(ValueError, match="run_id"):
        construir(raiz)


# ------------------------------------------------------------------------------------------------- solo futuro, una columna

def test_apagar_solo_toca_fechas_posteriores_al_origen():
    cal = _calendario()
    apagado = sr.apagar(cal, ["festivo", "fin_de_anio"], ORIGEN)
    fecha = pd.to_datetime(cal["fecha"])
    pasado = fecha <= pd.Timestamp(ORIGEN)
    pd.testing.assert_frame_equal(apagado[pasado], cal[pasado])
    assert not apagado.loc[~pasado, ["festivo", "fin_de_anio"]].to_numpy().any()
    otras = [c for c in cal.columns if c not in ("festivo", "fin_de_anio")]
    pd.testing.assert_frame_equal(apagado[otras], cal[otras])
    assert cal.loc[fecha == "2023-03-20", "festivo"].all(), "apagar no debe alterar el calendario original"


def test_apagar_el_dia_del_origen_no_cambia_el_pasado():
    cal = _calendario()
    cal.loc[pd.to_datetime(cal["fecha"]) == pd.Timestamp(ORIGEN), "festivo"] = True
    apagado = sr.apagar(cal, ["festivo"], ORIGEN)
    assert apagado.loc[pd.to_datetime(apagado["fecha"]) == pd.Timestamp(ORIGEN), "festivo"].all()


def test_el_tensor_del_escenario_difiere_solo_en_su_columna_y_el_pasado_es_igual(modelo_base):
    entradas = sr.leer_entradas(_cfg_experimento(), modelo_base)
    base = sr.ejemplo(sr.modelo_con(entradas, entradas.calendario), entradas.origen)
    for esc in sr.escenarios(entradas.calendario, list(base_rutas(entradas))):
        cal = sr.apagar(entradas.calendario, esc["columnas"], entradas.origen)
        otro = sr.ejemplo(sr.modelo_con(entradas, cal), entradas.origen)
        np.testing.assert_array_equal(otro["pasado"], base["pasado"])
        np.testing.assert_array_equal(otro["escala"], base["escala"])
        distinta = np.flatnonzero((otro["calendario"] != base["calendario"]).any(axis=(0, 1)))
        assert set(distinta) <= {esc["indice"]}
        assert (otro["calendario"][..., esc["indice"]] == 0).all()


def base_rutas(entradas) -> list[str]:
    return sorted(entradas.serie["ruta_id"].unique())


def _ejemplo_base(raiz: Path) -> tuple[dict, dict]:
    entradas = sr.leer_entradas(_cfg_experimento(), raiz)
    base = sr.ejemplo(sr.modelo_con(entradas, entradas.calendario), entradas.origen)
    return entradas, base


def test_exigir_solo_columna_detecta_otra_columna_o_el_pasado(modelo_base):
    _, base = _ejemplo_base(modelo_base)
    esc = copy.deepcopy(base)
    esc["calendario"][..., 7] = 0                         # festivo
    sr.exigir_solo_columna(base, esc, 7, "sin_festivo")
    with pytest.raises(ValueError, match="sin_festivo"):
        sr.exigir_solo_columna(base, esc, 8, "sin_festivo")      # cambió otra columna
    pasado = copy.deepcopy(esc)
    pasado["pasado"][0, -1, 3] = 1 - pasado["pasado"][0, -1, 3]
    with pytest.raises(ValueError, match="pasado"):
        sr.exigir_solo_columna(base, pasado, 7, "sin_festivo")
    encendida = copy.deepcopy(base)
    encendida["calendario"][..., 7] = 1
    with pytest.raises(ValueError, match="sin_festivo"):
        sr.exigir_solo_columna(base, encendida, 7, "sin_festivo")


def test_un_cambio_en_el_pasado_del_calendario_es_detectado(modelo_base):
    """Si un escenario apagara también una fecha <= origen, `pasado` cambiaría y la guarda lo vería."""
    entradas, base = _ejemplo_base(modelo_base)
    cal = entradas.calendario.copy()
    cal.loc[pd.to_datetime(cal["fecha"]) == "2023-02-20", ["festivo", "fin_de_anio"]] = False   # pasado: `especial`
    cal.loc[pd.to_datetime(cal["fecha"]) > pd.Timestamp(ORIGEN), "festivo"] = False
    mal = sr.ejemplo(sr.modelo_con(entradas, cal), entradas.origen)
    with pytest.raises(ValueError, match="pasado"):
        sr.exigir_solo_columna(base, mal, sr.INDICE_COMUNES + ve.COLUMNAS_CALENDARIO.index("festivo"), "sin_festivo")


# ------------------------------------------------------------------------------------------------- sin futuro, determinismo

def test_la_serie_termina_en_el_origen(modelo_base):
    entradas = sr.leer_entradas(_cfg_experimento(), modelo_base)
    assert entradas.serie["fecha"].max() == ORIGEN
    assert entradas.serie["pasajeros"].isna().sum() == 1            # el día sin_registro es NaN, no 0


def test_perturbar_el_futuro_de_la_demanda_no_cambia_el_resultado(raiz, modelo_base):
    antes = construir(raiz)
    serie = pd.read_parquet(raiz / "data" / "demanda.parquet")
    serie.loc[serie["fecha"] > ORIGEN, "pasajeros"] = 99999
    serie.to_parquet(raiz / "data" / "demanda.parquet")
    escribir_semilla(raiz)
    despues = construir(raiz)
    antes["evidencia"].pop("demanda_diaria_sha256"), despues["evidencia"].pop("demanda_diaria_sha256")
    assert antes == despues


def test_perturbar_el_pasado_si_cambia_el_pronostico(raiz):
    """Con la demanda del día del origen distinta, el pronóstico base cambia y la guarda lo dice con su diferencia."""
    antes = construir(raiz)
    assert antes["reproduccion_base"]["max_diferencia_relativa"] <= sr.TOLERANCIA_RELATIVA
    serie = pd.read_parquet(raiz / "data" / "demanda.parquet")
    serie.loc[(serie["fecha"] == ORIGEN) & (serie["ruta_id"] == RUTAS[0]), "pasajeros"] = 5000
    serie.to_parquet(raiz / "data" / "demanda.parquet")
    escribir_semilla(raiz)
    with pytest.raises(ValueError, match="no reproduce pred_test") as error:   # el base ya no reproduce pred_test
        construir(raiz)
    diferencia = float(re.search(r"relativa máxima ([0-9.e+-]+)", str(error.value)).group(1))
    assert diferencia > sr.TOLERANCIA_RELATIVA


def test_el_orden_de_rutas_del_tensor_es_el_de_las_rutas_pedidas(monkeypatch):
    """`dias_activos` indexa el tensor por posición: si el orden de `serie_diaria` no fuera el de `rutas`, falla."""
    class Falso:
        _historia = None
        cfg = {"datos": {"inicio_entrenamiento": "2021-06-01"}}

    monkeypatch.setattr(sr.ve, "serie_diaria", lambda *a: type("S", (), {"rutas": ("b", "a")})())
    sr.exigir_orden_de_rutas(Falso(), ORIGEN, ["b", "a"])                  # mismo orden: no falla
    with pytest.raises(ValueError, match="orden de rutas"):
        sr.exigir_orden_de_rutas(Falso(), ORIGEN, ["a", "b"])


def test_construir_comprueba_el_orden_de_rutas_antes_de_contar_dias(raiz, monkeypatch):
    """Si `construir` dejara de llamar a la guarda, esta prueba falla."""
    def rechaza(modelo, origen, rutas):
        raise ValueError(f"orden rechazado {origen} {rutas}")

    monkeypatch.setattr(sr, "exigir_orden_de_rutas", rechaza)
    with pytest.raises(ValueError, match="orden rechazado"):
        construir(raiz)


def test_dos_corridas_son_identicas_byte_a_byte(raiz, tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    sr.escribir(_cfg_experimento(), a, raiz)
    sr.escribir(_cfg_experimento(), b, raiz)
    assert a.read_bytes() == b.read_bytes()
    json.loads(a.read_text(encoding="utf-8"))


def _claves(obj) -> set[str]:
    """Todas las claves de un JSON anidado (no los valores)."""
    if isinstance(obj, dict):
        return set(obj) | {c for v in obj.values() for c in _claves(v)}
    if isinstance(obj, list):
        return {c for v in obj for c in _claves(v)}
    return set()


def test_el_modulo_no_escribe_fechas_de_corrida_ni_tiempos(doc):
    """Compara claves (no subcadenas: `fechas` y `version_torch` sí van). La versión de torch queda en `evidencia`."""
    assert _claves(doc).isdisjoint({"tiempo", "tiempo_s", "tiempos", "fecha_corrida", "timestamp", "creado", "generado"})
    assert doc["evidencia"]["version_torch"] == str(torch.__version__)


def test_cli_escribe_en_la_ruta_pedida(raiz, tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "RAIZ", raiz)
    monkeypatch.setattr(sr, "cargar_config", lambda ruta: _cfg_experimento())
    destino = tmp_path / "otra" / "s.json"
    assert sr.main(["--salida", str(destino)]) == 0
    assert json.loads(destino.read_text())["modelo"] == "red_gru"


# ------------------------------------------------------------------------------------------------- archivos reales

REALES = [ROOT / "models" / "m1" / "red_gru_seed0.pt", ROOT / "results" / "data" / "m1" / "pred_test_red_gru.parquet",
          ROOT / "data" / "processed" / "m1" / "demanda_diaria.parquet", VERSIONADO]


def _iguales(a, b, ruta="$"):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), ruta
        for k in a:
            if k != "version_torch":
                _iguales(a[k], b[k], f"{ruta}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), ruta
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            _iguales(x, y, f"{ruta}[{i}]")
    elif ruta.endswith(".max_diferencia_relativa"):
        # Mide el ruido de punto flotante de la reproducción (0 en una CPU, 2,5e-7 en otra del CI): basta con que las dos
        # corridas queden dentro de la tolerancia que se declara en el mismo JSON.
        assert max(a, b) <= 1e-5, ruta
    elif isinstance(a, float) or isinstance(b, float):
        assert a == pytest.approx(b, rel=1e-5, abs=1e-9), ruta
    else:
        assert a == b, ruta


@pytest.mark.skipif(not all(p.exists() for p in REALES), reason="faltan los modelos o resultados reales de M1")
def test_real_el_json_versionado_es_el_de_una_corrida_nueva():
    torch.set_num_threads(1)
    nuevo = sr.construir(load_config(EXPERIMENTO), ROOT)
    _iguales(json.loads(VERSIONADO.read_text(encoding="utf-8")), nuevo)


@pytest.mark.skipif(not all(p.exists() for p in REALES), reason="faltan los modelos o resultados reales de M1")
def test_real_el_base_reproduce_pred_test_y_el_origen_es_el_ultimo_de_prueba():
    doc = json.loads(VERSIONADO.read_text(encoding="utf-8"))
    cfg = load_config(EXPERIMENTO)
    assert doc["origen"] == str(ev.construir_particion(cfg).origenes_prueba[-1]) == "2023-12-01"
    pred = pd.read_parquet(ROOT / "results" / "data" / "m1" / "pred_test_red_gru.parquet")
    pred = pred[pd.to_datetime(pred["origen"]) == pd.Timestamp(doc["origen"])]
    for ruta in sorted(pred["ruta_id"].unique()):
        g = pred[pred["ruta_id"] == ruta].sort_values("h")
        np.testing.assert_allclose(doc["pronosticos"][ruta]["base"]["punto"], g["punto"], rtol=1e-5)
        np.testing.assert_allclose(doc["pronosticos"][ruta]["base"]["q0.9"], g["q0.9"], rtol=1e-5)
    assert doc["reproduccion_base"]["max_diferencia_relativa"] <= 1e-5
    assert doc["escenarios"] and all(e["id"].startswith("sin_") for e in doc["escenarios"])
    assert timedelta(days=30) == date.fromisoformat(doc["fechas"][-1]) - date.fromisoformat(doc["origen"])
    assert ref.COLUMNAS_CALENDARIO[0] in {c for e in doc["escenarios"] for c in e["columnas"]}


@pytest.mark.skipif(not all(p.exists() for p in REALES), reason="faltan los modelos o resultados reales de M1")
def test_real_dias_fuera_de_train_son_los_de_la_evidencia_de_an_6():
    """Evidencia: `alucinaciones/evidencias/AN-6/combinaciones_calendario_salida.txt` (script independiente, sin la red).

    Las cifras de abajo son copias de ese archivo (líneas «sin vac»): 22 en los cinco municipios salvo Cali (76001), 5."""
    doc = json.loads(VERSIONADO.read_text(encoding="utf-8"))
    fuera = {e["id"]: e["dias_fuera_de_train"] for e in doc["escenarios"]}
    for id_escenario, por_ruta in fuera.items():
        esperado = {r: 0 for r in por_ruta}
        if id_escenario == "sin_vacaciones":
            esperado = {r: 22 for r in por_ruta} | {"76001-11001": 5}
        assert por_ruta == esperado, id_escenario
