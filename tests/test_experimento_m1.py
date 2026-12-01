"""AN-5: 30 semillas de cada red final y pronósticos de prueba de M1 (T1–T10, E1–E3 de andres.md §3.4b). Sin internet.

TODO con sintéticos, configs diminutas y carpetas temporales: aquí nunca se lee `data/processed/m1/` ni se evalúa la prueba real.
`mesa` es un repositorio de juguete (serie, calendario, base.yaml, red_*.yaml, hpo_ensayos.json y referencias). El entrenamiento
real diminuto va solo donde hace falta (igualdad exacta, fuga, modelo guardado, main); lo demás usa `correr_semilla` simulado.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import multiprocessing
import os
import re
import shutil
import socket
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
import yaml
from test_ventanas_m1 import calendario_juguete  # módulo de pruebas vecino (tests/ está en sys.path)

from src.comun.config import apply_overrides, load_config
from src.comun.results import load_json, save_json
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import experimento as ex
from src.m1_demanda import hpo as hp
from src.m1_demanda import redes as rd

ROOT = Path(__file__).resolve().parents[1]
BASE_REAL = ROOT / "configs" / "m1" / "base.yaml"
EXPERIMENTO = load_config(ROOT / "configs" / "m1" / "experimento.yaml")
DEMO = load_config(ROOT / "configs" / "m1" / "demo.yaml")
PARTICION = ev.construir_particion(EXPERIMENTO)
FIN_BUSQUEDA, FIN_ENTRENAMIENTO = PARTICION.fin_busqueda, PARTICION.fin_entrenamiento
N_REEVALUACION = 2  # semillas de la reevaluación en el hpo_ensayos.json de juguete
ENTRENAMIENTO = {"max_epocas": 2, "paciencia": 1, "tam_lote": 512}
OVERRIDES_BASE = [f"entrenamiento.{c}={v}" for c, v in ENTRENAMIENTO.items()]
DIMINUTA_DEMO = ["entrenamiento.tam_lote=512", "modelo.ventana=14", "modelo.capas=1", "modelo.unidades=8",
                 "modelo.unidades_decodificador=8"]  # la demo ya es la MLP real: estas pruebas la achican para no alargar la suite
PARAMS = {"modelo.ventana": 14, "modelo.dim_embedding": 2, "modelo.unidades_decodificador": 8, "modelo.capas": 1,
          "modelo.unidades": 8, "regularizacion.dropout": 0.1, "regularizacion.weight_decay": 1e-4,
          "entrenamiento.optimizador": "adam", "entrenamiento.lr": 1e-3, "perdida.familia": "binomial_negativa"}
TIPOS = {"mlp": "mlp", "secuencial": "gru"}
REGRESION, INGENUO = "regresion_calendario", "ingenuo_estacional"
SEMILLAS_REALES, EXPERIMENTO_REAL = ex.SEMILLAS_OFICIALES, ex.CONFIG_EXPERIMENTO  # antes de que una prueba los cambie
MENSAJE_DIVERGENCIA = "La pérdida de validación no es finita (nan) en la época 1: baja el lr"


# ================================================================================================= mesa de juguete

@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


@pytest.fixture(autouse=True)
def desde_la_raiz(monkeypatch):
    monkeypatch.chdir(ROOT)


@pytest.fixture(scope="module")
def serie() -> pd.DataFrame:
    s = pd.read_parquet(ROOT / "data" / "sintetico" / "m1" / "demanda_diaria.parquet")
    return s[(s["fecha"] >= date(2021, 1, 1)) & (s["fecha"] <= date(2023, 12, 31))].reset_index(drop=True)


@pytest.fixture(scope="module")
def calendario() -> pd.DataFrame:
    return calendario_juguete()


class Constante:
    """Referencia de juguete: media de los datos <= fin; cumple el contrato del arnés."""

    def __init__(self, nombre: str, factor: float) -> None:
        self.nombre, self.factor, self.fin = nombre, factor, FIN_ENTRENAMIENTO

    def ajustar(self, serie, calendario):
        s = serie[pd.to_datetime(serie["fecha"]) <= pd.Timestamp(self.fin)]
        self.media = s.groupby("ruta_id")["pasajeros"].mean()

    def pronosticar(self, origen, horizonte, cuantiles):
        filas = [{"ruta_id": r, "fecha": (pd.Timestamp(origen) + pd.Timedelta(days=h)).date(), "h": h, "punto": m * self.factor,
                  **{f"q{q:g}": m * self.factor * (0.5 + q) for q in cuantiles}}
                 for r, m in self.media.items() for h in range(1, horizonte + 1)]
        return pd.DataFrame(filas)


def escribir_yaml(ruta: Path, contenido: dict) -> Path:
    ruta.write_text(yaml.safe_dump(contenido, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return ruta


def params_de(familia: str) -> dict:
    return {**PARAMS, "modelo.tipo": TIPOS[familia]}


def anidar(params: dict) -> dict:
    cfg: dict = {}
    for clave, valor in params.items():
        bloque, hoja = clave.split(".")
        cfg.setdefault(bloque, {})[hoja] = valor
    return cfg


def familia_de_juguete(cfg_red: dict, params: dict, serie, calendario, mase_media: float) -> dict:
    """Lo que `hpo_ensayos.json` trae de una familia: la reevaluación con las épocas REALES de cada curva."""
    recortada = serie[serie["fecha"] <= FIN_ENTRENAMIENTO]
    semillas = []
    for run_id in range(N_REEVALUACION):
        c = rd.curva_de_aprendizaje(cfg_red, recortada, calendario, PARTICION, 2026 + run_id)
        semillas.append({"run_id": run_id, "semilla": 2026 + run_id, "valor": mase_media, "mejor_epoca": c["mejor_epoca"],
                         "epoca_parada": c["epoca_parada"]})
    ensayos = [{"numero": n, "estado": "completado", "params": {**params, "regularizacion.dropout": 0.1 + (5 - n) / 100}}
               for n in range(6)]
    ensayos[5]["params"] = params
    candidato = {"numero": 5, "estado": "completado", "semillas": semillas, "mase_media": mase_media}
    return {"ensayos": ensayos, "top3_reevaluacion": [candidato],
            "ganadora": {"numero": 5, "params": params, "overrides": hp.a_overrides(params), "mase_media": mase_media,
                         "desviacion": 0.02}}


def evidencia_hpo(carpeta: Path) -> dict:
    return {"busqueda_sha256": hp.huella_busqueda(PARTICION, EXPERIMENTO), "particion_sha256": PARTICION.huella(),
            "demanda_diaria_sha256": rd.sha256(carpeta / "serie.parquet"),
            "calendario_sha256": rd.sha256(carpeta / "calendario.parquet"), "hpo_yaml_sha256": "h" * 64,
            "codigo_sha256": hp.huella_codigo(), "version_torch": str(torch.__version__),
            "version_optuna": hp.optuna.__version__, "version_numpy": np.__version__, "version_pandas": pd.__version__,
            "hilos": 1, "device": "cpu"}


@pytest.fixture(scope="module")
def mesa(tmp_path_factory, serie, calendario) -> Path:
    """Repositorio de juguete completo. NUNCA se modifica: quien necesite alterarlo usa `otra_mesa`."""
    raiz = tmp_path_factory.mktemp("mesa")
    serie.to_parquet(raiz / "serie.parquet", index=False)
    calendario.to_parquet(raiz / "calendario.parquet", index=False)
    base = escribir_yaml(raiz / "base.yaml", {"hereda": str(BASE_REAL), "entrenamiento": ENTRENAMIENTO})
    familias = {}
    for familia, mase in (("mlp", 1.10), ("secuencial", 1.05)):
        ruta = escribir_yaml(raiz / f"red_{familia}.yaml", {"hereda": str(base), **anidar(params_de(familia))})
        familias[familia] = familia_de_juguete(load_config(ruta), params_de(familia), serie, calendario, mase)
    presupuesto = {f: {"n_configuraciones": 25, "n_entrenamientos": 40, "tiempo_total_s": 10.0 + i}
                   for i, f in enumerate(familias)}
    save_json(raiz / "hpo" / "hpo_ensayos.json",
              {"evidencia": evidencia_hpo(raiz), "presupuesto": presupuesto, "familias": familias, "nota": ""})
    referencias(raiz, serie, calendario)
    escribir_yaml(raiz / "hpo.yaml", {"hereda": str(ROOT / "configs" / "m1" / "hpo.yaml"),
                                      "busqueda": {"semillas_reevaluar": N_REEVALUACION}})
    escribir_experimento(raiz)
    return raiz


def fuentes(mesa: Path) -> dict:
    """Las fuentes de la corrida oficial que apuntan a la mesa."""
    return {"referencias": [str(mesa / f"pred_test_{n}.parquet") for n in (INGENUO, REGRESION)],
            "presupuesto_referencias": str(mesa / "presupuesto.json"), "hpo": str(mesa / "hpo" / "hpo_ensayos.json")}


def escribir_experimento(mesa: Path) -> None:
    """El `experimento.yaml` de juguete: con él se comparan las fuentes de la corrida oficial."""
    escribir_yaml(mesa / "experimento.yaml", {"hereda": str(EXPERIMENTO_REAL), "experimento": fuentes(mesa)})


def referencias(raiz: Path, serie, calendario) -> None:
    bloque = {}
    evidencia = {"demanda_diaria_sha256": rd.sha256(raiz / "serie.parquet"), "particion_sha256": PARTICION.huella(),
                 "calendario_sha256": rd.sha256(raiz / "calendario.parquet")}
    for i, (nombre, factor) in enumerate(((INGENUO, 1.3), (REGRESION, 1.0))):
        pred = ev.evaluar_origen_rodante(Constante(nombre, factor), serie, calendario, PARTICION.origenes_prueba,
                                         particion=PARTICION)
        pred.to_parquet(raiz / f"pred_test_{nombre}.parquet", index=False)
        bloque[nombre] = {"n_parametros": 7 * i, "n_configuraciones_busqueda": 0, "tiempo_total_s": 0.25 + i, "device": "cpu",
                          "evidencia": evidencia, "n_origenes": 40}
    save_json(raiz / "presupuesto.json", {"modelos": bloque})


@pytest.fixture
def otra_mesa(mesa, tmp_path) -> Path:
    """Copia de la mesa que una prueba puede alterar (los red_*.yaml siguen heredando el base.yaml de la original)."""
    copia = Path(shutil.copytree(mesa, tmp_path / "mesa"))
    escribir_experimento(copia)
    return copia


@pytest.fixture(autouse=True)
def base_de_juguete(mesa, monkeypatch):
    """Constantes de la mesa; `cfg_oficial` cambia después las dos últimas y monkeypatch las restaura al terminar la prueba."""
    monkeypatch.setattr(ex, "CONFIG_BASE", mesa / "base.yaml")
    monkeypatch.setattr(ex, "CONFIG_HPO", mesa / "hpo.yaml")
    monkeypatch.setattr(ex, "CONFIG_EXPERIMENTO", mesa / "experimento.yaml")
    monkeypatch.setattr(ex, "SEMILLAS_OFICIALES", SEMILLAS_REALES)


def cfg_oficial(mesa: Path, salida: Path, *overrides: str, n: int = 2) -> dict:
    """experimento.yaml apuntando a la mesa, con `n` semillas, que aquí son las oficiales (por constante, no por config)."""
    ex.CONFIG_EXPERIMENTO, ex.SEMILLAS_OFICIALES = mesa / "experimento.yaml", n
    return apply_overrides(EXPERIMENTO, [
        *OVERRIDES_BASE, f"datos.diaria={mesa / 'serie.parquet'}", f"datos.calendario={mesa / 'calendario.parquet'}",
        f"experimento.redes=[{mesa / 'red_mlp.yaml'}, {mesa / 'red_secuencial.yaml'}]",
        f"experimento.referencias=[{mesa / f'pred_test_{INGENUO}.parquet'}, {mesa / f'pred_test_{REGRESION}.parquet'}]",
        f"experimento.presupuesto_referencias={mesa / 'presupuesto.json'}",
        f"experimento.hpo={mesa / 'hpo' / 'hpo_ensayos.json'}", f"semillas.n={n}", f"experimento.carpeta={salida / 'res'}",
        f"experimento.modelos={salida / 'mod'}", *overrides])


def cfg_en_vivo(mesa: Path, salida: Path, *overrides: str, n: int = 2) -> dict:
    """demo.yaml apuntando a la mesa; las carpetas terminan en `_demo`."""
    return apply_overrides(DEMO, [
        *DIMINUTA_DEMO, "entrenamiento.epocas=null", "entrenamiento.max_epocas=2",
        f"datos.diaria={mesa / 'serie.parquet'}", f"datos.calendario={mesa / 'calendario.parquet'}",
        f"experimento.referencias=[{mesa / f'pred_test_{INGENUO}.parquet'}, {mesa / f'pred_test_{REGRESION}.parquet'}]",
        f"experimento.presupuesto_referencias={mesa / 'presupuesto.json'}", f"semillas.n={n}",
        f"experimento.carpeta={salida / 'res_demo'}", f"experimento.modelos={salida / 'mod_demo'}", *overrides])


def con_mejor_red(cfg: dict) -> dict:
    """Escribe mejor_red.json (el paso previo obligatorio) y devuelve la misma cfg."""
    assert ex.main(apply_overrides(cfg, ["experimento.solo_mejor_red=true"])) == 0
    return cfg


def cfg_red_mlp(mesa: Path) -> dict:
    return load_config(mesa / "red_mlp.yaml")


@pytest.fixture(scope="module")
def corridas_reales(mesa, serie, calendario) -> dict[str, dict]:
    """Una corrida real (run_id 0) por red; las simuladas la reutilizan."""
    return {f"red_{t}": ex.correr_semilla(load_config(mesa / f"red_{f}.yaml"), serie, calendario, PARTICION, 0)
            for f, t in TIPOS.items()}


def escalar_mase(metricas: dict, factor: float) -> dict:
    m = copy.deepcopy(metricas)
    for nivel in (m["TODAS"], *m["por_ruta"].values()):
        nivel["mase"] *= factor
    return m


@pytest.fixture
def simulada(corridas_reales, monkeypatch):
    """Sustituye `correr_semilla`: la corrida real de la red con otra semilla y otra MASE. Devuelve las llamadas."""
    llamadas: list[tuple] = []

    def falsa(cfg_red, serie, calendario, particion, run_id, control=None):
        nombre = f"red_{cfg_red['modelo']['tipo']}"
        llamadas.append((nombre, run_id, control))
        real = corridas_reales[nombre]
        pred = real["prediccion"].assign(punto=real["prediccion"]["punto"] + run_id)
        return {**real, "run_id": run_id, "semilla": 2026 + run_id, "prediccion": pred,
                "curva": {**real["curva"], "semilla": 2026 + run_id},
                "metricas": escalar_mase(real["metricas"], 1 + run_id / 100)}

    monkeypatch.setattr(ex, "correr_semilla", falsa)
    return llamadas


def sin_tiempos(obj):
    if isinstance(obj, dict):
        return {k: sin_tiempos(v) for k, v in obj.items() if not k.startswith("tiempo") and k not in ("archivos",)}
    return [sin_tiempos(v) for v in obj] if isinstance(obj, list) else obj


def archivos(carpeta: Path) -> list[str]:
    return sorted(str(p.relative_to(carpeta)) for p in carpeta.rglob("*") if p.is_file())


# ================================================================================================= 1. configuración

def test_experimento_yaml_trae_lo_decidido():
    e = EXPERIMENTO["experimento"]
    assert e["redes"] == ["configs/m1/red_mlp.yaml", "configs/m1/red_secuencial.yaml"]
    assert e["n_semillas"] is None and EXPERIMENTO["semillas"]["n"] == 30 and EXPERIMENTO["hilos"] == 1
    assert (e["run_ids"], e["solo_resumen"], e["solo_mejor_red"]) == (None, False, False)
    assert (e["carpeta"], e["modelos"], e["hpo"]) == ("results/data/m1", "models/m1", "results/data/m1/hpo_ensayos.json")
    sin_bloque = {k: v for k, v in EXPERIMENTO.items() if k != "experimento"}
    assert sin_bloque == load_config(BASE_REAL)  # hereda base.yaml sin cambiar nada


def test_demo_yaml_solo_agrega_el_bloque_experimento_en_vivo_y_una_semilla():
    """AN-8: la demo es la MLP ganadora (red_mlp.yaml) con una semilla; la garantía completa está en `test_demo_m1.py`."""
    e = DEMO["experimento"]
    assert e["redes"] is None and e["n_semillas"] is None
    assert DEMO["semillas"]["n"] == 1 and set(e) == set(EXPERIMENTO["experimento"])
    assert (e["carpeta"], e["modelos"]) == ("results/data/m1_demo", "models/m1_demo")
    ex.validar_experimento(DEMO)


def test_redes_main_recibe_la_misma_config_de_red_con_demo_yaml(monkeypatch):
    """Con espía: `redes.main` con demo.yaml entrena exactamente la red de `red_mlp.yaml` (sin el bloque `experimento`)."""
    vistas = []

    def curva(cfg, *a):
        vistas.append(copy.deepcopy(cfg))
        raise RuntimeError("detener")

    monkeypatch.setattr(rd, "curva_de_aprendizaje", curva)
    monkeypatch.setattr(pd, "read_parquet", lambda *a, **k: None)
    with pytest.raises(RuntimeError, match="detener"):
        rd.main(DEMO)
    esperada = apply_overrides(load_config(ROOT / "configs" / "m1" / "red_mlp.yaml"),
                               ["semillas.n=1", "salida.carpeta=results/data/m1_demo/redes"])
    assert {k: v for k, v in vistas[0].items() if k != "experimento"} == esperada


def test_en_la_demo_max_epocas_llega_a_la_red_final(mesa, serie, calendario):
    """El cambio en vivo `--set entrenamiento.max_epocas=6` (núcleo §4.1) cambia la red final: las épocas las decide la curva."""
    corta = [f"datos.{c}={mesa / a}" for c, a in (("diaria", "serie.parquet"), ("calendario", "calendario.parquet"))]
    cfgs = [apply_overrides(DEMO, [*corta, *DIMINUTA_DEMO, f"entrenamiento.max_epocas={n}"]) for n in (3, 6)]
    tres, seis = (ex.correr_semilla(cfg, serie, calendario, PARTICION, 0) for cfg in cfgs)
    assert DEMO["entrenamiento"]["epocas"] is None and (tres["epoca_parada"], seis["epoca_parada"]) == (3, 6)
    assert tres["epocas"] == tres["mejor_epoca"] <= 3 < seis["epocas"] == seis["mejor_epoca"] == len(seis["red"].perdida_train)


def test_redes_main_con_la_demo_sigue_funcionando_con_sinteticos(mesa, tmp_path):
    cfg = apply_overrides(DEMO, [f"datos.diaria={mesa / 'serie.parquet'}", f"datos.calendario={mesa / 'calendario.parquet'}",
                                 *DIMINUTA_DEMO, "entrenamiento.max_epocas=3", f"salida.carpeta={tmp_path}"])
    assert rd.main(cfg) == 0
    doc = load_json(tmp_path / "validacion_red_mlp.json")
    assert doc["epocas"] == doc["mejor_epoca"] <= 3 and (tmp_path / "curvas" / "red_mlp.json").is_file()


def test_sin_bloque_experimento_el_error_dice_que_config_usar():
    with pytest.raises(ValueError, match="experimento.yaml"):
        ex.main(load_config(BASE_REAL))


@pytest.mark.parametrize("cambio, mensaje", [
    (["experimento.run_ids=[0, 0]"], "run_ids"), (["experimento.run_ids=[2]"], "run_ids"),
    (["experimento.run_ids=[-1]"], "run_ids"), (["experimento.run_ids=[]"], "run_ids"),
    (["experimento.run_ids=[true]"], "run_ids"), (["experimento.run_ids=[0.5]"], "run_ids"),
    (["experimento.run_ids=3"], "run_ids"), (["experimento.n_semillas=0"], "n_semillas"),
    (["experimento.solo_resumen=si"], "solo_resumen"), (["experimento.redes=[]"], "redes"),
    (["experimento.redes=red_mlp"], "redes"), (["experimento.referencias=[]"], "referencias"),
    (["experimento.referencias=[a/pred_test_ingenuo_estacional.parquet]"], REGRESION),
    (["experimento.solo_resumen=true", "experimento.solo_mejor_red=true"], "solo_mejor_red"),
])
def test_validar_experimento_rechaza_lo_invalido(mesa, tmp_path, cambio, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        ex.main(cfg_oficial(mesa, tmp_path, *cambio))
    assert not (tmp_path / "res").exists()


@pytest.mark.parametrize("n_semillas, n, esperado", [("null", 30, 30), ("null", 4, 4), ("2", 30, 2), ("2", 5, 2)])
def test_n_semillas_null_es_semillas_n_y_si_no_manda_n_semillas(mesa, tmp_path, n_semillas, n, esperado):
    cfg = cfg_oficial(mesa, tmp_path, f"experimento.n_semillas={n_semillas}", n=n)
    assert ex.numero_de_semillas(cfg) == esperado


@pytest.mark.parametrize("n", [3, 30])
def test_en_la_demo_set_semillas_n_funciona_tambien_con_30(n):
    """Núcleo §4.1: `--set semillas.n=…` sobre demo.yaml, también con el valor de base.yaml."""
    assert ex.numero_de_semillas(apply_overrides(DEMO, [f"semillas.n={n}"])) == n and ex.numero_de_semillas(DEMO) == 1


def test_redes_acepta_rutas_y_nombres(monkeypatch, mesa):
    assert ex.ruta_de_red("red_mlp") == Path("configs/m1/red_mlp.yaml")
    assert ex.ruta_de_red("otra/red.yaml") == Path("otra/red.yaml")
    assert ex.ruta_de_red("red.yaml") == Path("red.yaml")


@pytest.mark.parametrize("cambio", ["modelo.unidades=4", "perdida.familia=poisson", "regularizacion.dropout=0.2",
                                    "entrenamiento.lr=0.01", "entrenamiento.epocas=3", "semillas.base_seed=1", "hilos=2",
                                    "horizontes.tramos=[[1, 30]]", "salida.carpeta=otra"])
def test_oficial_un_set_de_un_bloque_de_red_es_error_que_explica_el_modo_en_vivo(mesa, tmp_path, cambio):
    with pytest.raises(ValueError) as error:
        ex.main(cfg_oficial(mesa, tmp_path, cambio))
    assert cambio.split("=")[0] in str(error.value) and "demo.yaml" in str(error.value) and "en vivo" in str(error.value)


def test_oficial_y_en_vivo_exigen_la_particion_oficial(mesa, tmp_path):
    for cfg in (cfg_oficial(mesa, tmp_path), cfg_en_vivo(mesa, tmp_path)):
        with pytest.raises(ValueError, match="no admite --set de fechas"):
            ex.main(apply_overrides(cfg, ["datos.fin_busqueda='2022-12-01'"]))


@pytest.mark.parametrize("n", [1, 29, 31, 40])
def test_oficial_exige_exactamente_30_semillas_antes_de_empezar(mesa, tmp_path, simulada, n):
    cfg = cfg_oficial(mesa, tmp_path, n=30)
    ex.SEMILLAS_OFICIALES = SEMILLAS_REALES
    assert SEMILLAS_REALES == 30
    with pytest.raises(ValueError, match=f"exactamente 30 semillas.*{n}"):
        ex.main(apply_overrides(cfg, [f"semillas.n={n}"]))
    assert simulada == [] and archivos(tmp_path) == []
    ex.preparar(cfg)  # con 30 sí


@pytest.mark.parametrize("clave", ["referencias", "presupuesto_referencias", "hpo", "n_semillas"])
def test_oficial_las_fuentes_son_las_de_experimento_yaml(mesa, tmp_path, simulada, clave):
    """R1 del auditor: otro parquet con el nombre de la regresión no puede pasar por config, ni otro hpo_ensayos.json."""
    cfg = cfg_oficial(mesa, tmp_path)
    otra = tmp_path / "otra"
    otra.mkdir()
    for a in (f"pred_test_{REGRESION}.parquet", "presupuesto.json"):
        shutil.copy2(mesa / a, otra / a)
    shutil.copytree(mesa / "hpo", otra / "hpo")
    valor = {"referencias": f"[{mesa / f'pred_test_{INGENUO}.parquet'}, {otra / f'pred_test_{REGRESION}.parquet'}]",
             "presupuesto_referencias": otra / "presupuesto.json", "hpo": otra / "hpo" / "hpo_ensayos.json", "n_semillas": 2}
    with pytest.raises(ValueError, match=f"solo admite.*{clave}"):
        ex.main(apply_overrides(cfg, [f"experimento.{clave}={valor[clave]}"]))
    assert simulada == []


@pytest.mark.parametrize("clave", ["carpeta", "modelos"])
def test_oficial_rechaza_carpetas_demo(mesa, tmp_path, clave):
    with pytest.raises(ValueError, match=f"_demo.*experimento.{clave}"):
        ex.main(cfg_oficial(mesa, tmp_path, f"experimento.{clave}={tmp_path / 'x_demo' / 'y'}",
                            "experimento.solo_mejor_red=true"))
    assert archivos(tmp_path) == []


def test_dos_redes_de_la_misma_familia_es_un_error(mesa, tmp_path):
    with pytest.raises(ValueError, match="misma familia"):
        ex.main(cfg_oficial(mesa, tmp_path, f"experimento.redes=[{mesa / 'red_mlp.yaml'}, {mesa / 'red_mlp.yaml'}]"))


# ================================================================================================= 2. guardas T3

def alterar_hpo(mesa: Path, cambio) -> None:
    ruta = mesa / "hpo" / "hpo_ensayos.json"
    doc = load_json(ruta)
    cambio(doc)
    save_json(ruta, doc)


def verificar(mesa: Path, salida: Path, *overrides: str) -> dict:
    return ex.verificar_hpo(cfg_oficial(mesa, salida, *overrides), PARTICION)


def test_verificar_hpo_devuelve_redes_control_presupuesto_y_mejor_red(mesa, tmp_path):
    hpo = verificar(mesa, tmp_path)
    assert list(hpo["redes"]) == ["mlp", "secuencial"]
    assert hpo["redes"]["mlp"] == cfg_red_mlp(mesa) and hpo["redes"]["secuencial"]["modelo"]["tipo"] == "gru"
    doc = load_json(mesa / "hpo" / "hpo_ensayos.json")
    for f in hp.FAMILIAS:
        esperado = {s["run_id"]: {"mejor_epoca": s["mejor_epoca"], "epoca_parada": s["epoca_parada"]}
                    for s in doc["familias"][f]["top3_reevaluacion"][0]["semillas"]}
        assert hpo["control"][f] == esperado and len(esperado) == N_REEVALUACION
        assert hpo["presupuesto"][f] == {"n_configuraciones_busqueda": 25, "n_entrenamientos_busqueda": 40,
                                         "tiempo_busqueda_s": doc["presupuesto"][f]["tiempo_total_s"]}
    assert hpo["hpo_ensayos_sha256"] == hashlib.sha256((mesa / "hpo" / "hpo_ensayos.json").read_bytes()).hexdigest()


def test_el_hpo_y_los_yaml_versionados_pasan_por_la_lectura_y_la_comparacion(monkeypatch):
    """Con los archivos reales del repositorio, sin abrir la demanda ni evaluar nada (versiones y CPU no se comparan aquí)."""
    if not (ROOT / "results" / "data" / "m1" / "hpo_ensayos.json").is_file():
        pytest.skip("todavía no hay hpo_ensayos.json versionado")
    monkeypatch.setattr(ex, "CONFIG_BASE", BASE_REAL)
    doc = ex.leer_hpo(Path(EXPERIMENTO["experimento"]["hpo"]))
    for familia in hp.FAMILIAS:
        assert ex.diferencias_de_red(familia, load_config(ROOT / "configs" / "m1" / f"red_{familia}.yaml"), doc) == []
        assert ex.problemas_de_control(familia, doc, 2026, 5) == [] and ex.problemas_de_ganadora(familia, doc) == []
        assert sorted(ex.control_de(familia, doc)) == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("nombre, mensaje", [("ausente", "m1-hpo"), ("parcial como ruta", "parcial"),
                                             ("parcial en la carpeta", "parcial"), ("candado", "lock")])
def test_t3_hpo_ausente_parcial_o_con_candado(otra_mesa, tmp_path, nombre, mensaje):
    carpeta, overrides = otra_mesa / "hpo", []
    if nombre == "ausente":
        (carpeta / "hpo_ensayos.json").unlink()
    elif nombre == "parcial como ruta":
        shutil.move(carpeta / "hpo_ensayos.json", carpeta / "hpo_ensayos.parcial_mlp.json")
        overrides = [f"experimento.hpo={carpeta / 'hpo_ensayos.parcial_mlp.json'}"]
    else:
        (carpeta / ("hpo_ensayos.parcial_mlp.json" if "parcial" in nombre else "hpo_ensayos.json.lock")).write_text("{}")
    with pytest.raises(ValueError, match=mensaje):
        verificar(otra_mesa, tmp_path, *overrides)


@pytest.mark.parametrize("familia", hp.FAMILIAS)
def test_t3_falta_una_familia(otra_mesa, tmp_path, familia):
    alterar_hpo(otra_mesa, lambda d: d["familias"].pop(familia))
    with pytest.raises(ValueError, match=familia):
        verificar(otra_mesa, tmp_path, f"experimento.redes=[{otra_mesa / 'red_mlp.yaml'}]")


CAMPOS_T3 = ("busqueda_sha256", "particion_sha256", "demanda_diaria_sha256", "calendario_sha256", "codigo_sha256",
             "version_torch", "version_optuna", "version_numpy", "version_pandas", "hilos", "device")


@pytest.mark.parametrize("campo", CAMPOS_T3)
def test_t3_cada_campo_de_la_evidencia_se_compara(otra_mesa, tmp_path, campo):
    alterar_hpo(otra_mesa, lambda d: d["evidencia"].update({campo: "otro"}))
    with pytest.raises(ValueError, match=campo):
        verificar(otra_mesa, tmp_path)


def test_t3_lista_todas_las_diferencias_y_dice_que_hacer(otra_mesa, tmp_path):
    alterar_hpo(otra_mesa, lambda d: d["evidencia"].update(busqueda_sha256="x", version_numpy="y"))
    with pytest.raises(ValueError) as error:
        verificar(otra_mesa, tmp_path)
    mensaje = str(error.value)
    assert "busqueda_sha256" in mensaje and "version_numpy" in mensaje and "m1-hpo" in mensaje


def test_t3_otros_datos_cambian_la_huella_y_se_detecta(otra_mesa, tmp_path, serie):
    serie.iloc[:-1].to_parquet(otra_mesa / "serie.parquet", index=False)
    with pytest.raises(ValueError, match="demanda_diaria_sha256"):
        verificar(otra_mesa, tmp_path)


@pytest.mark.parametrize("clave", ["perdida.peso_cuantiles", "entrenamiento.lr", "modelo.ventana"])
def test_t3_tambien_compara_la_red_secuencial_cuando_se_corren_las_dos(otra_mesa, tmp_path, clave):
    ruta = otra_mesa / "red_secuencial.yaml"
    contenido = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    bloque, hoja = clave.split(".")
    contenido[bloque][hoja] = 28 if hoja == "ventana" else 0.5
    escribir_yaml(ruta, contenido)
    with pytest.raises(ValueError, match=f"red_secuencial.yaml, {clave}"):
        verificar(otra_mesa, tmp_path)


@pytest.mark.parametrize("clave", ["modelo.unidades", "modelo.tipo", "perdida.peso_cuantiles", "regularizacion.dropout",
                                   "entrenamiento.lr", "entrenamiento.paciencia", "entrenamiento.epocas", "semillas.base_seed",
                                   "hilos", "modelo.k_inicial_maximo"])
def test_t3_cualquier_clave_del_yaml_distinta_de_la_ganadora_falla(otra_mesa, tmp_path, clave):
    ruta = otra_mesa / "red_mlp.yaml"
    contenido = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    otro = {"modelo.tipo": "lstm", "entrenamiento.lr": 0.0011, "regularizacion.dropout": 0.11}.get(clave, 4)
    bloque, _, hoja = clave.partition(".")
    if hoja:
        contenido.setdefault(bloque, {})[hoja] = otro
    else:
        contenido[bloque] = otro
    escribir_yaml(ruta, contenido)
    with pytest.raises(ValueError) as error:
        verificar(otra_mesa, tmp_path, f"experimento.redes=[{ruta}]")
    assert clave in str(error.value) and "red_" in str(error.value)


def _candidato(d: dict) -> dict:
    return d["familias"]["mlp"]["top3_reevaluacion"][0]


def _otro_mejor(d: dict) -> None:
    """H2: otro candidato completado con menor MASE media (coherente con sus semillas)."""
    otro = copy.deepcopy(_candidato(d))
    otro.update(numero=3, mase_media=0.5)
    for x in otro["semillas"]:
        x["valor"] = 0.5
    d["familias"]["mlp"]["top3_reevaluacion"].append(otro)


def _media_falsa(d: dict) -> None:
    """H3: media de la ganadora y del candidato editadas a la vez."""
    d["familias"]["mlp"]["ganadora"]["mase_media"] = _candidato(d)["mase_media"] = 0.9


T3_FALSOS = {
    "sin semillas de control": (lambda d: _candidato(d).update(semillas=[]), "run_id"),
    "control recortado a run_id 0 (H5)": (lambda d: _candidato(d).update(semillas=_candidato(d)["semillas"][:1]), "run_id"),
    "otra semilla": (lambda d: _candidato(d)["semillas"][1].update(semilla=7), "run_id"),
    "otro run_id": (lambda d: _candidato(d)["semillas"][0].update(run_id=1), "run_id"),
    "ganadora que no es candidato": (lambda d: _candidato(d).update(numero=99), "menor MASE media"),
    "media de la ganadora distinta": (lambda d: _candidato(d).update(mase_media=0.5), "no es la media"),
    "medias editadas a la vez (H3)": (_media_falsa, "no es la media"),
    "otro candidato mejor (H2)": (_otro_mejor, "menor MASE media"),
    "candidato fallido": (lambda d: _candidato(d).update(estado="fallido"), "menor MASE media"),
    "params que no son de ningún ensayo (H1)": (
        lambda d: d["familias"]["mlp"]["ganadora"]["params"].update({"entrenamiento.lr": 0.05}), "params"),
    "ensayo inexistente": (lambda d: d["familias"]["mlp"].update(ensayos=d["familias"]["mlp"]["ensayos"][:3]), "params"),
}


@pytest.mark.parametrize("nombre", T3_FALSOS)
def test_t3_una_reevaluacion_o_una_ganadora_falsas_se_detectan(otra_mesa, tmp_path, nombre):
    cambio, mensaje = T3_FALSOS[nombre]
    alterar_hpo(otra_mesa, cambio)
    if "H1" in nombre:  # además el red_mlp.yaml coincide con la ganadora falsa
        cfg = {"hereda": str(otra_mesa / "base.yaml"), **anidar({**params_de("mlp"), "entrenamiento.lr": 0.05})}
        escribir_yaml(otra_mesa / "red_mlp.yaml", cfg)
    with pytest.raises(ValueError, match=f"mlp: .*{mensaje}"):
        verificar(otra_mesa, tmp_path)


@pytest.mark.parametrize("quitar, donde", [
    (lambda d: d["presupuesto"]["mlp"].pop("tiempo_total_s"), "presupuesto.mlp.*tiempo_total_s"),
    (lambda d: d["familias"]["mlp"].pop("ensayos"), "familias.mlp.*ensayos"),
    (lambda d: d["familias"]["secuencial"]["ganadora"].pop("desviacion"), "secuencial.ganadora.*desviacion")])
def test_un_hpo_incompleto_da_un_valueerror_util_y_no_un_keyerror(otra_mesa, tmp_path, quitar, donde):
    alterar_hpo(otra_mesa, quitar)
    with pytest.raises(ValueError, match=f"{donde}.*Vuelve a generar"):
        verificar(otra_mesa, tmp_path)


def test_t3_no_abre_la_demanda_solo_su_hash(mesa, tmp_path, monkeypatch):
    monkeypatch.setattr(pd, "read_parquet", lambda *a, **k: pytest.fail("verificar_hpo no debe abrir datos"))
    verificar(mesa, tmp_path)


@pytest.mark.parametrize("nombre, otra", [("red_mlp", "red_secuencial"), ("red_secuencial", "red_mlp")])
def test_un_red_yaml_con_el_nombre_de_la_otra_familia_es_un_error_claro(otra_mesa, tmp_path, nombre, otra):
    """Aunque su contenido SÍ sea una ganadora (la de la otra familia)."""
    shutil.copy2(otra_mesa / f"{otra}.yaml", otra_mesa / f"{nombre}.yaml")
    with pytest.raises(ValueError, match=f"{nombre}.yaml.*modelo.tipo"):
        verificar(otra_mesa, tmp_path, f"experimento.redes=[{otra_mesa / f'{nombre}.yaml'}]")


# ================================================================================================= 3. mejor red (T5, E2)

def test_mejor_red_sale_de_la_validacion_de_an4_sin_abrir_la_demanda(mesa, tmp_path, monkeypatch):
    monkeypatch.setattr(pd, "read_parquet", lambda *a, **k: pytest.fail("solo_mejor_red no debe abrir la demanda"))
    monkeypatch.setattr(ex, "correr_semilla", lambda *a, **k: pytest.fail("solo_mejor_red no debe entrenar"))
    con_mejor_red(cfg_oficial(mesa, tmp_path))
    assert archivos(tmp_path) == ["res/mejor_red.json"]
    doc = load_json(tmp_path / "res" / "mejor_red.json")
    assert (doc["modelo"], doc["familia"]) == ("red_gru", "secuencial") and "validación" in doc["criterio"]
    assert doc["mase_validacion"] == {"mlp": {"modelo": "red_mlp", "media": 1.10, "desviacion": 0.02},
                                      "secuencial": {"modelo": "red_gru", "media": 1.05, "desviacion": 0.02}}
    assert doc["hpo_ensayos_sha256"] == rd.sha256(mesa / "hpo" / "hpo_ensayos.json")


def test_mejor_red_es_la_de_menor_media_de_validacion(otra_mesa, tmp_path):
    def cambio(d):
        d["familias"]["mlp"]["ganadora"]["mase_media"] = 1.0
        _candidato(d)["mase_media"] = 1.0
        for x in _candidato(d)["semillas"]:
            x["valor"] = 1.0

    alterar_hpo(otra_mesa, cambio)
    assert verificar(otra_mesa, tmp_path)["mejor_red"]["modelo"] == "red_mlp"


def test_mejor_red_no_depende_de_la_prueba_ni_de_que_red_se_corra(mesa, tmp_path, simulada, corridas_reales, monkeypatch):
    """Aunque en prueba la MLP sea muchísimo mejor, `mejor_red` (elegida en validación) no cambia."""
    for nivel in (corridas_reales["red_mlp"]["metricas"]["TODAS"], *corridas_reales["red_mlp"]["metricas"]["por_ruta"].values()):
        monkeypatch.setitem(nivel, "mase", 0.001)
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    antes = (tmp_path / "res" / "mejor_red.json").read_bytes()
    assert ex.main(cfg) == 0
    resumen = load_json(tmp_path / "res" / "summary.json")
    assert resumen["modelos"]["red_mlp"]["TODAS"]["mase"]["media"] < resumen["modelos"]["red_gru"]["TODAS"]["mase"]["media"]
    assert resumen["mejor_red"]["modelo"] == "red_gru" and resumen["mejor_red"] == json.loads(antes)
    assert (tmp_path / "res" / "mejor_red.json").read_bytes() == antes
    solo_mlp = apply_overrides(cfg, [f"experimento.redes=[{mesa / 'red_mlp.yaml'}]"])
    assert ex.verificar_hpo(solo_mlp, PARTICION)["mejor_red"] == json.loads(antes)


def test_la_corrida_oficial_exige_mejor_red_json_y_que_coincida(mesa, tmp_path, simulada):
    cfg = cfg_oficial(mesa, tmp_path)
    with pytest.raises(ValueError, match="solo_mejor_red=true.*commit"):
        ex.main(cfg)
    con_mejor_red(cfg)
    doc = load_json(tmp_path / "res" / "mejor_red.json")
    falsos = ({"modelo": "red_mlp"}, {"familia": "mlp"}, {"criterio": "otro"}, {"hpo_ensayos_sha256": "0" * 64},
              {"mase_validacion": {**doc["mase_validacion"], "mlp": {"modelo": "red_mlp", "media": 0.1, "desviacion": 0.0}}})
    for cambio in falsos:  # TODO el contenido, no solo el modelo
        save_json(tmp_path / "res" / "mejor_red.json", {**doc, **cambio})
        for extra in ("experimento.solo_resumen=false", "experimento.solo_resumen=true", "experimento.solo_mejor_red=true"):
            with pytest.raises(ValueError, match="mejor_red.json"):  # tampoco se reescribe en silencio
                ex.main(apply_overrides(cfg, [extra]))
    assert simulada == []


def test_solo_resumen_oficial_tambien_exige_mejor_red_json(mesa, tmp_path, simulada):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    ex.main(cfg)
    (tmp_path / "res" / "mejor_red.json").unlink()
    with pytest.raises(ValueError, match="solo_mejor_red=true.*commit"):
        ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))


def test_solo_mejor_red_dos_veces_es_idempotente(mesa, tmp_path):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    antes = (tmp_path / "res" / "mejor_red.json").read_bytes()
    con_mejor_red(cfg)
    assert (tmp_path / "res" / "mejor_red.json").read_bytes() == antes


# ================================================================================================= 4. correr_semilla (T1)

@pytest.fixture(scope="module")
def corrida(corridas_reales) -> dict:
    return corridas_reales["red_mlp"]


def mismos_pesos(a: dict, b: dict) -> bool:
    sa, sb = a["red"].red.state_dict(), b["red"].red.state_dict()
    return set(sa) == set(sb) and all(torch.equal(sa[k], sb[k]) for k in sa)


def test_misma_semilla_es_identica_y_otra_es_distinta(mesa, serie, calendario, corrida):
    otra_vez = ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 0)
    pd.testing.assert_frame_equal(otra_vez["prediccion"], corrida["prediccion"], check_exact=True)
    assert mismos_pesos(otra_vez, corrida) and otra_vez["metricas"] == corrida["metricas"]
    distinta = ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 1)
    assert distinta["semilla"] == 2027 and corrida["semilla"] == 2026
    assert not mismos_pesos(distinta, corrida) and distinta["metricas"] != corrida["metricas"]
    assert distinta["curva"]["semilla"] == 2027 and distinta["curva"]["perdida_val"] != corrida["curva"]["perdida_val"]


def test_la_semilla_sale_de_base_seed_mas_run_id(mesa):
    cfg = apply_overrides(cfg_red_mlp(mesa), ["semillas.base_seed=100"])
    assert [ex.semilla_de(cfg, k) for k in (0, 1, 29)] == [100, 101, 129]


def test_fin_de_la_curva_de_la_red_y_origenes_y_escala_de_prueba(mesa, serie, calendario, monkeypatch):
    vistos: dict = {}
    curva, fabrica, rodante, metricas, preparar = (rd.curva_de_aprendizaje, rd.fabrica_red, ev.evaluar_origen_rodante,
                                                   ev.metricas, rd._preparar_entrenador)
    fines: list = []

    def espia_preparar(cfg, s, c, fin, semilla):
        fines.append((fin, pd.to_datetime(s["fecha"]).max().date(), semilla))
        return preparar(cfg, s, c, fin, semilla)

    def espia_curva(cfg, s, c, p, semilla):
        vistos["curva"] = (pd.to_datetime(s["fecha"]).max().date(), semilla)
        vistos["salida_curva"] = curva(cfg, s, c, p, semilla)
        return vistos["salida_curva"]

    def espia_fabrica(cfg, fin, epocas=None, semilla=None):
        vistos["red"] = (fin, epocas, semilla)
        return fabrica(cfg, fin, epocas, semilla)

    def espia_rodante(modelo, s, c, origenes, horizonte=30, cuantiles=None, **k):
        vistos["origenes"], vistos["horizonte"] = tuple(origenes), horizonte
        return rodante(modelo, s, c, origenes, horizonte, cuantiles, **k)

    def espia_metricas(pred, s, p, fin_escala=None, **k):
        vistos["fin_escala"] = fin_escala
        return metricas(pred, s, p, fin_escala, **k)

    for modulo, nombre, espia in ((rd, "curva_de_aprendizaje", espia_curva), (rd, "fabrica_red", espia_fabrica),
                                  (ev, "evaluar_origen_rodante", espia_rodante), (ev, "metricas", espia_metricas),
                                  (rd, "_preparar_entrenador", espia_preparar)):
        monkeypatch.setattr(modulo, nombre, espia)
    c = ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 1)
    assert vistos["curva"] == (FIN_ENTRENAMIENTO, 2027)  # la curva ni siquiera recibe la prueba
    assert c["curva"]["fin"] == str(FIN_BUSQUEDA)
    assert fines == [(FIN_BUSQUEDA, FIN_ENTRENAMIENTO, 2027), (FIN_ENTRENAMIENTO, FIN_ENTRENAMIENTO, 2027)]  # curva y red nueva
    assert vistos["red"] == (FIN_ENTRENAMIENTO, vistos["salida_curva"]["mejor_epoca"], 2027)
    assert c["red"].fin == FIN_ENTRENAMIENTO and vistos["origenes"] == PARTICION.origenes_prueba and vistos["horizonte"] == 30
    assert vistos["fin_escala"] in (None, FIN_ENTRENAMIENTO)


def test_la_curva_y_la_red_reciben_la_config_exacta_y_entrenan_con_sus_hilos(mesa, serie, calendario, monkeypatch, corrida):
    """La evidencia dice `hilos: 1`: la curva, la red y cada época deben usar esa config y esos hilos de torch."""
    recibidas, hilos = [], []
    curva, paso = rd.curva_de_aprendizaje, rd.Entrenador._paso
    monkeypatch.setattr(rd, "curva_de_aprendizaje", lambda cfg, *a: recibidas.append(copy.deepcopy(cfg)) or curva(cfg, *a))
    monkeypatch.setattr(rd.Entrenador, "_paso", lambda self, p: hilos.append(torch.get_num_threads()) or paso(self, p))
    cfg = cfg_red_mlp(mesa)
    c = ex.correr_semilla(cfg, serie, calendario, PARTICION, 0)
    assert recibidas == [cfg] and c["red"].cfg == cfg and c["curva"]["hilos"] == cfg["hilos"] == 1
    assert hilos and set(hilos) == {1}


def test_la_red_usa_la_mejor_epoca_y_no_la_de_parada(mesa, serie, calendario, monkeypatch, corrida):
    falsa = {**corrida["curva"], "mejor_epoca": 1, "epoca_parada": 4}
    monkeypatch.setattr(rd, "curva_de_aprendizaje", lambda *a: falsa)
    c = ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 0)
    assert c["epocas"] == 1 and c["red"].epocas == 1 and len(c["red"].perdida_train) == 1
    assert (c["mejor_epoca"], c["epoca_parada"]) == (1, 4)


def test_cada_semilla_corre_su_propia_curva_y_usa_su_mejor_epoca(mesa, serie, calendario, monkeypatch, corrida):
    """30 semillas = 30 curvas: ninguna reutiliza la de otra (sin entrenar: todo simulado)."""
    curvas, redes = [], []

    def curva(cfg, s, c, p, semilla):
        curvas.append(semilla)
        return {**corrida["curva"], "semilla": semilla, "mejor_epoca": 1 + len(curvas), "epoca_parada": 99}

    monkeypatch.setattr(rd, "curva_de_aprendizaje", curva)
    monkeypatch.setattr(rd, "fabrica_red", lambda cfg, fin, e, s: redes.append((s, fin, e)) or corrida["red"])
    monkeypatch.setattr(ev, "evaluar_origen_rodante", lambda *a, **k: corrida["prediccion"])
    tabla = ev.metricas(corrida["prediccion"], serie, PARTICION)
    monkeypatch.setattr(ev, "metricas", lambda *a, **k: tabla)
    for k in range(30):
        ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, k)
    assert curvas == [2026 + k for k in range(30)]
    assert redes == [(2026 + k, FIN_ENTRENAMIENTO, 2 + k) for k in range(30)]


def test_metricas_de_la_corrida_coinciden_con_el_arnes_y_con_un_calculo_a_mano(serie, corrida):
    pred, m = corrida["prediccion"], corrida["metricas"]
    tabla = ev.metricas(pred, serie, PARTICION, fin_escala=FIN_ENTRENAMIENTO)
    for fila in tabla.itertuples():
        if fila.agrupacion == "total":
            nivel = m["TODAS"] if fila.ruta_id == "TODAS" else m["por_ruta"][fila.ruta_id]
            assert nivel[fila.metrica] == fila.valor
        elif fila.agrupacion == "tramo":
            t = m["por_tramo"][fila.valor_agrupacion]
            assert (t["TODAS"] if fila.ruta_id == "TODAS" else t["por_ruta"][fila.ruta_id])[fila.metrica] == fila.valor
        else:
            d = m["por_dia"]["TODAS"] if fila.ruta_id == "TODAS" else m["por_dia"]["por_ruta"][fila.ruta_id]
            assert d[fila.metrica][int(fila.valor_agrupacion) - 1] == fila.valor
    ruta = sorted(pred["ruta_id"].unique())[0]
    s = serie[(serie["ruta_id"] == ruta)]
    y = s["pasajeros"].where(~s["sin_registro"]).to_numpy(float)
    f = s["fecha"].to_numpy()
    tramo = y[(f >= date(2021, 6, 1)) & (f <= FIN_ENTRENAMIENTO)]
    escala = np.nanmean(np.abs(tramo[7:] - tramo[:-7]))
    de_ruta = pred[(pred["ruta_id"] == ruta) & pred["y"].notna()]
    assert m["por_ruta"][ruta]["mase"] == pytest.approx(float((de_ruta["y"] - de_ruta["punto"]).abs().mean()) / escala, rel=1e-12)


def test_un_nan_queda_como_none_explicito():
    tabla = pd.DataFrame([(r, a, v, "mae", math.nan, 0) for r in ("x-y", "TODAS")
                          for a, v in (("total", "total"), ("tramo", "1-7"), ("h", "1"))],
                         columns=["ruta_id", "agrupacion", "valor_agrupacion", "metrica", "valor", "n_dias"])
    assert ex.metricas_anidadas(tabla) == {
        "TODAS": {"mae": None}, "por_ruta": {"x-y": {"mae": None}},
        "por_tramo": {"1-7": {"TODAS": {"mae": None}, "por_ruta": {"x-y": {"mae": None}}}},
        "por_dia": {"TODAS": {"mae": [None]}, "por_ruta": {"x-y": {"mae": [None]}}}}


@pytest.mark.parametrize("clave", ["mejor_epoca", "epoca_parada"])
def test_control_t3_de_epocas_se_detiene_antes_de_entrenar_la_red_final(mesa, serie, calendario, monkeypatch, corrida, clave):
    monkeypatch.setattr(rd, "curva_de_aprendizaje", lambda *a: corrida["curva"])
    monkeypatch.setattr(rd, "fabrica_red", lambda *a: pytest.fail("no debe entrenar la red final"))
    monkeypatch.setattr(ev, "evaluar_origen_rodante", lambda *a, **k: pytest.fail("no debe evaluar"))
    control = {c: corrida["curva"][c] for c in ("mejor_epoca", "epoca_parada")}
    control[clave] += 1
    with pytest.raises(ValueError, match=f"{clave}.*R10|R10.*{clave}") as error:
        ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 0, control)
    assert not isinstance(error.value, ex.SemillaDivergente)


def test_main_pasa_el_control_solo_a_los_run_id_de_la_reevaluacion(mesa, tmp_path, simulada):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=3))
    assert ex.main(cfg) == 0
    control = ex.verificar_hpo(cfg, PARTICION)["control"]
    esperado = {("red_mlp", k): control["mlp"].get(k) for k in range(3)}
    esperado |= {("red_gru", k): control["secuencial"].get(k) for k in range(3)}
    assert {(n, k): c for n, k, c in simulada} == esperado
    assert esperado[("red_mlp", 1)] is not None and esperado[("red_mlp", 2)] is None


def test_si_la_curva_diverge_en_un_run_id_con_control_no_es_una_fallida_sino_un_error_de_reproducibilidad(
        mesa, serie, calendario, monkeypatch):
    def diverge(*a):
        raise ValueError(MENSAJE_DIVERGENCIA)

    monkeypatch.setattr(rd, "curva_de_aprendizaje", diverge)
    with pytest.raises(ValueError, match="R10") as error:
        ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 0, {"mejor_epoca": 1, "epoca_parada": 2})
    assert not isinstance(error.value, ex.SemillaDivergente)


# ================================================================================================= 5. fuga

def perturbada(serie: pd.DataFrame) -> pd.DataFrame:
    despues = serie["fecha"] > FIN_ENTRENAMIENTO
    assert despues.any()
    return serie.assign(pasajeros=serie["pasajeros"].where(~despues, serie["pasajeros"] * 10))


@pytest.mark.parametrize("familia", hp.FAMILIAS)
def test_epocas_y_pesos_finales_no_cambian_si_se_altera_la_prueba_o_el_calendario_posterior(
        mesa, serie, calendario, corridas_reales, familia):
    base = corridas_reales[f"red_{TIPOS[familia]}"]
    cfg = load_config(mesa / f"red_{familia}.yaml")
    despues = pd.to_datetime(calendario["fecha"]) > pd.Timestamp(FIN_ENTRENAMIENTO)
    cal = calendario.assign(festivo=calendario["festivo"] | despues, fin_de_anio=calendario["fin_de_anio"] | despues)
    for s, c in ((perturbada(serie), calendario), (serie, cal)):
        otra = ex.correr_semilla(cfg, s, c, PARTICION, 0)
        assert sin_tiempos(otra["curva"]) == sin_tiempos(base["curva"])
        assert mismos_pesos(otra, base) and otra["red"]._respaldo == base["red"]._respaldo
        assert not otra["prediccion"].equals(base["prediccion"])  # control: la perturbación sí llegó al pronóstico


def test_epocas_y_pesos_finales_no_cambian_si_se_borra_la_prueba(mesa, serie, calendario, monkeypatch, corrida):
    """Sin la prueba no se puede evaluar (error esperado), pero la curva y los pesos ya quedaron iguales."""
    curvas, redes = [], []
    curva, ajustar = rd.curva_de_aprendizaje, rd.RedM1.ajustar
    monkeypatch.setattr(rd, "curva_de_aprendizaje", lambda *a: curvas.append(curva(*a)) or curvas[-1])
    monkeypatch.setattr(rd.RedM1, "ajustar", lambda self, *a: (ajustar(self, *a), redes.append(self))[0])
    with pytest.raises(ValueError, match="posterior al último día"):
        ex.correr_semilla(cfg_red_mlp(mesa), serie[serie["fecha"] <= FIN_ENTRENAMIENTO], calendario, PARTICION, 0)
    assert curvas[0]["perdida_val"] == corrida["curva"]["perdida_val"] and curvas[0]["mejor_epoca"] == corrida["mejor_epoca"]
    assert mismos_pesos({"red": redes[0]}, corrida)


def test_control_alterar_el_ultimo_dia_de_train_si_cambia_los_pesos(mesa, serie, calendario, corrida):
    alterada = serie.assign(pasajeros=serie["pasajeros"].where(serie["fecha"] != FIN_ENTRENAMIENTO, serie["pasajeros"] * 3 + 50))
    assert not mismos_pesos(ex.correr_semilla(cfg_red_mlp(mesa), alterada, calendario, PARTICION, 0), corrida)


def test_el_pronostico_de_un_origen_no_cambia_con_los_datos_posteriores_a_el(mesa, serie, calendario, corrida):
    corte = PARTICION.origenes_prueba[19]
    alterada = serie.assign(pasajeros=serie["pasajeros"].where(serie["fecha"] <= corte, serie["pasajeros"] * 10))
    otra = ex.correr_semilla(cfg_red_mlp(mesa), alterada, calendario, PARTICION, 0)
    columnas = ["origen", "ruta_id", "h", "punto", "q0.5", "q0.75", "q0.9", "q0.95"]
    a, b = (c["prediccion"][c["prediccion"]["origen"] <= corte][columnas] for c in (corrida, otra))
    pd.testing.assert_frame_equal(a, b, check_exact=True)


def test_la_escala_de_la_mase_es_de_train_hasta_fin_entrenamiento(mesa, serie, calendario, corrida):
    """escala = MAE / MASE es la de `escalas_por_ruta` hasta fin_entrenamiento, y no la de fin_busqueda."""
    escalas = ev.escalas_por_ruta(serie, PARTICION, FIN_ENTRENAMIENTO)
    otras = ev.escalas_por_ruta(serie, PARTICION, FIN_BUSQUEDA)
    for ruta, m in corrida["metricas"]["por_ruta"].items():
        assert m["mae"] / m["mase"] == pytest.approx(escalas[ruta]["mase"], rel=1e-12)
        assert escalas[ruta]["mase"] != pytest.approx(otras[ruta]["mase"], rel=1e-6)  # el caso distingue las dos escalas


# ================================================================================================= 6. resumir

def corrida_de(mae, cobertura=None, estado="completada", run_id=0) -> dict:
    if estado == "fallida":
        return {"estado": "fallida", "run_id": run_id}
    nivel = {"mae": mae, "cobertura_q0.9": mae if cobertura is None else cobertura}
    return {"estado": "completada", "run_id": run_id, "metricas": {
        "TODAS": nivel, "por_ruta": {"a-b": {k: 2 * v for k, v in nivel.items()}},
        "por_tramo": {"1-7": {"TODAS": nivel, "por_ruta": {"a-b": nivel}}}, "por_dia": {}}}


def test_resumir_contra_calculo_a_mano_tres_semillas():
    r = ex.resumir([corrida_de(1.0), corrida_de(2.0), corrida_de(6.0)])
    # media 3; desviación muestral √((4 + 1 + 9)/2) = √7; la poblacional sería √(14/3)
    assert r["TODAS"]["mae"] == {"media": 3.0, "desviacion": pytest.approx(math.sqrt(7), rel=1e-15), "mediana": 2.0, "mejor": 1.0,
                                 "peor": 6.0}
    assert r["por_ruta"]["a-b"]["mae"]["media"] == 6.0
    assert r["por_ruta"]["a-b"]["mae"]["desviacion"] == pytest.approx(2 * math.sqrt(7))
    nivel = {"mae": 3.0, "cobertura_q0.9": 3.0}
    assert r["por_tramo"] == {"1-7": {"TODAS": nivel, "por_ruta": {"a-b": nivel}}}
    assert (r["n_validas"], r["n_fallidas"]) == (3, 0)


def test_resumir_en_cobertura_mejor_es_la_mas_cercana_al_nominal_y_peor_la_mas_lejana():
    r = ex.resumir([corrida_de(1.0, c) for c in (0.99, 0.88, 0.75, 0.95)])
    # distancias a 0,9: 0,09; 0,02; 0,15; 0,05
    c = r["TODAS"]["cobertura_q0.9"]
    assert (c["mejor"], c["peor"]) == (0.88, 0.75)
    assert c["media"] == pytest.approx(0.8925) and c["mediana"] == pytest.approx(0.915)


def test_resumir_una_semilla_y_con_fallidas():
    r = ex.resumir([corrida_de(4.0), corrida_de(0, estado="fallida")])
    assert r["TODAS"]["mae"] == {"media": 4.0, "desviacion": 0.0, "mediana": 4.0, "mejor": 4.0, "peor": 4.0}
    assert (r["n_validas"], r["n_fallidas"]) == (1, 1)


def test_resumir_sin_validas_es_un_error_y_un_none_no_se_esconde():
    with pytest.raises(ValueError, match="ninguna semilla válida"):
        ex.resumir([corrida_de(0, estado="fallida")])
    r = ex.resumir([corrida_de(1.0, 0.9), {**corrida_de(1.0, 0.9), "metricas": {
        "TODAS": {"mae": 3.0, "cobertura_q0.9": None}, "por_ruta": {"a-b": {"mae": 1.0, "cobertura_q0.9": 0.9}},
        "por_tramo": {"1-7": {"TODAS": {"mae": None, "cobertura_q0.9": 1.0},
                              "por_ruta": {"a-b": {"mae": 1.0, "cobertura_q0.9": 1.0}}}}}}])
    assert r["TODAS"]["cobertura_q0.9"] == {"media": None, "desviacion": None, "mediana": None, "mejor": None, "peor": None,
                                            "n_nulos": 1}
    assert r["TODAS"]["mae"]["media"] == 2.0 and r["por_tramo"]["1-7"]["TODAS"]["mae"] is None


def test_resumir_no_muta_ni_depende_del_orden():
    corridas = [corrida_de(v, run_id=i) for i, v in enumerate((3.0, 1.0, 2.0))]
    copia = copy.deepcopy(corridas)
    assert ex.resumir(corridas) == ex.resumir(corridas[::-1]) and corridas == copia


def test_comparar_con_la_regresion_a_mano():
    def c(todas, ruta):
        return {"estado": "completada", "metricas": {"TODAS": {"mase": todas}, "por_ruta": {"a-b": {"mase": ruta}}}}

    ref = {"TODAS": {"mase": {"media": 1.0}}, "por_ruta": {"a-b": {"mase": {"media": 2.0}}}}
    r = ex.comparar_con_referencia([c(0.9, 2.0), c(1.0, 1.0), c(1.4, 3.0), {"estado": "fallida"}], ref)
    # d = −0,1; 0; 0,4 → media 0,1; s = √((0,04 + 0,01 + 0,09)/2) = √0,07; gana estrictamente 1 (el empate no cuenta)
    assert r["TODAS"] == {"mase_referencia": 1.0, "diferencia_media": pytest.approx(0.1),
                          "desviacion": pytest.approx(math.sqrt(0.07)), "n_semillas_mejores": 1, "n_validas": 3}
    assert r["por_ruta"]["a-b"]["n_semillas_mejores"] == 1 and r["por_ruta"]["a-b"]["diferencia_media"] == pytest.approx(0.0)


def test_la_comparacion_usa_todas_las_semillas_validas_tambien_con_30():
    mases = [1.0 + 0.1 * k for k in range(30)]  # la peor (3,9) también cuenta
    corridas = [{"estado": "completada", "metricas": {"TODAS": {"mase": v}, "por_ruta": {"a-b": {"mase": v}}}} for v in mases]
    ref = {"TODAS": {"mase": {"media": 2.05}}, "por_ruta": {"a-b": {"mase": {"media": 2.05}}}}
    r = ex.comparar_con_referencia(corridas, ref)
    for nivel in (r["TODAS"], r["por_ruta"]["a-b"]):
        assert (nivel["n_validas"], nivel["n_semillas_mejores"]) == (30, 11)
        assert nivel["diferencia_media"] == pytest.approx(2.45 - 2.05)


# ================================================================================================= 7. referencias

def test_resumen_referencia_reproduce_exactamente_el_arnes(mesa, tmp_path, serie):
    cfg = cfg_oficial(mesa, tmp_path)
    ruta = mesa / f"pred_test_{REGRESION}.parquet"
    r = ex.resumen_referencia(ruta, serie, PARTICION, cfg)
    tabla = ev.metricas_desde_archivo(ruta, serie, PARTICION)
    for fila in tabla[tabla["agrupacion"] == "total"].itertuples():
        nivel = r["TODAS"] if fila.ruta_id == "TODAS" else r["por_ruta"][fila.ruta_id]
        e = nivel[fila.metrica]
        assert (e["media"], e["mediana"], e["mejor"], e["peor"], e["desviacion"]) == (fila.valor,) * 4 + (0.0,)
    for fila in tabla[(tabla["agrupacion"] == "tramo") & (tabla["ruta_id"] == "TODAS")].itertuples():
        assert r["por_tramo"][fila.valor_agrupacion]["TODAS"][fila.metrica] == fila.valor
    assert r["pred_test_sha256"] == hashlib.sha256(ruta.read_bytes()).hexdigest()
    assert (r["n_semillas"], r["n_validas"], r["n_fallidas"], r["n_parametros"], r["n_configuraciones_busqueda"],
            r["tiempo_total_s"], r["device"]) == (1, 1, 0, 7, 0, 1.25, "cpu")


@pytest.mark.parametrize("campo", ["demanda_diaria_sha256", "calendario_sha256", "particion_sha256"])
def test_el_presupuesto_de_las_referencias_debe_ser_de_los_mismos_datos(otra_mesa, tmp_path, simulada, campo):
    cfg = con_mejor_red(cfg_oficial(otra_mesa, tmp_path))
    doc = load_json(otra_mesa / "presupuesto.json")
    doc["modelos"][REGRESION]["evidencia"][campo] = "x"
    save_json(otra_mesa / "presupuesto.json", doc)
    with pytest.raises(ValueError, match=campo):
        ex.main(cfg)
    assert simulada == []  # antes de entrenar


@pytest.mark.parametrize("que", ["parquet", "presupuesto del modelo", "archivo de presupuesto"])
def test_falta_una_referencia_o_su_presupuesto_se_detecta_antes_de_entrenar(otra_mesa, tmp_path, simulada, que):
    cfg = con_mejor_red(cfg_oficial(otra_mesa, tmp_path))
    if que == "parquet":
        (otra_mesa / f"pred_test_{REGRESION}.parquet").unlink()
    elif que == "archivo de presupuesto":
        (otra_mesa / "presupuesto.json").unlink()
    else:
        doc = load_json(otra_mesa / "presupuesto.json")
        del doc["modelos"][REGRESION]
        save_json(otra_mesa / "presupuesto.json", doc)
    with pytest.raises(ValueError, match="presupuesto.json" if que == "archivo de presupuesto" else REGRESION):
        ex.main(cfg)
    assert simulada == []


@pytest.mark.parametrize("clave", ["evidencia", "n_parametros", "device"])
def test_un_presupuesto_de_referencia_incompleto_es_un_valueerror_util(otra_mesa, tmp_path, simulada, clave):
    cfg = con_mejor_red(cfg_oficial(otra_mesa, tmp_path))
    doc = load_json(otra_mesa / "presupuesto.json")
    del doc["modelos"][REGRESION][clave]
    save_json(otra_mesa / "presupuesto.json", doc)
    with pytest.raises(ValueError, match=f"{REGRESION}.*{clave}.*Vuelve a generar"):
        ex.main(cfg)
    assert simulada == []


def test_una_referencia_sin_los_cuantiles_del_contrato_es_un_error(otra_mesa, tmp_path, serie):
    ruta = otra_mesa / f"pred_test_{REGRESION}.parquet"
    pd.read_parquet(ruta).drop(columns="q0.9").to_parquet(ruta, index=False)
    with pytest.raises(ValueError, match="0.9"):
        ex.resumen_referencia(ruta, serie, PARTICION, cfg_oficial(otra_mesa, tmp_path))


# ================================================================================================= 8. escritura (T4, T6)

@pytest.fixture(scope="module")
def oficial(mesa, tmp_path_factory) -> tuple[dict, Path]:
    """Una corrida oficial REAL (2 redes × 2 semillas). No se modifica."""
    mp, salida = pytest.MonkeyPatch(), tmp_path_factory.mktemp("oficial")
    mp.chdir(ROOT)
    for clave, valor in (("CONFIG_BASE", mesa / "base.yaml"), ("CONFIG_HPO", mesa / "hpo.yaml"),
                         ("CONFIG_EXPERIMENTO", mesa / "experimento.yaml"), ("SEMILLAS_OFICIALES", 2)):
        mp.setattr(ex, clave, valor)
    try:
        cfg = con_mejor_red(cfg_oficial(mesa, salida))
        assert ex.main(cfg) == 0
    finally:
        mp.undo()
    return cfg, salida


def test_la_corrida_escribe_exactamente_los_archivos_de_t6(oficial):
    _, salida = oficial
    esperados = {"mejor_red.json", "summary.json"}
    for m in ("red_mlp", "red_gru"):
        esperados |= {f"pred_test_{m}.parquet", f"curvas/{m}.json", f"arquitectura/{m}.json"}
        esperados |= {f"{c}/{m}_seed{k}.{e}" for k in (0, 1)
                      for c, e in (("semillas", "json"), ("semillas/pred", "parquet"), ("curvas", "json"))}
    assert set(archivos(salida / "res")) == esperados
    assert archivos(salida / "mod") == sorted(f"{m}_seed{k}.pt" for m in ("red_mlp", "red_gru") for k in (0, 1))


@pytest.mark.parametrize("modelo", ["red_mlp", "red_gru"])
def test_pred_test_cumple_el_contrato_y_es_la_corrida_run_id_0(oficial, mesa, modelo, corridas_reales):
    _, salida = oficial
    pred = pd.read_parquet(salida / "res" / f"pred_test_{modelo}.parquet")
    assert list(pred.columns) == ["origen", "ruta_id", "fecha", "h", "y", "punto", "q0.5", "q0.75", "q0.9", "q0.95"]
    assert sorted(set(pred["origen"])) == list(PARTICION.origenes_prueba) and len(set(pred["origen"])) == 40
    assert set(pred["h"]) == set(range(1, 31)) and len(pred) == 40 * 4 * 30
    assert ev.cuantiles_cruzados(pred) == 0 and (pred[["q0.5", "q0.75", "q0.9", "q0.95"]] >= 0).all().all()
    assert (pd.to_datetime(pred["fecha"]) - pd.to_datetime(pred["origen"])).dt.days.equals(pred["h"])
    pd.testing.assert_frame_equal(pred, corridas_reales[modelo]["prediccion"], check_exact=True)
    assert pred.equals(pd.read_parquet(salida / "res" / "semillas" / "pred" / f"{modelo}_seed0.parquet"))
    assert not pred.equals(pd.read_parquet(salida / "res" / "semillas" / "pred" / f"{modelo}_seed1.parquet"))
    serie_mesa = pd.read_parquet(mesa / "serie.parquet")
    tabla = ev.metricas_desde_archivo(salida / "res" / f"pred_test_{modelo}.parquet", serie_mesa, PARTICION)
    semilla0 = load_json(salida / "res" / "semillas" / f"{modelo}_seed0.json")
    assert ex.metricas_anidadas(tabla) == semilla0["metricas"]  # el archivo basta para reproducir las métricas


def test_el_json_de_la_semilla_es_compacto_y_trae_lo_pedido(oficial):
    _, salida = oficial
    ruta = salida / "res" / "semillas" / "red_mlp_seed1.json"
    assert ruta.read_text(encoding="utf-8").count("\n") == 1
    doc = load_json(ruta)
    assert {"modelo", "run_id", "semilla", "estado", "mejor_epoca", "epoca_parada", "epocas", "n_parametros", "tiempo_s",
            "metricas", "evidencia", "experimento_sha256", "archivos"} <= set(doc)
    assert (doc["modelo"], doc["run_id"], doc["semilla"], doc["estado"]) == ("red_mlp", 1, 2027, "completada")
    assert set(doc["metricas"]) == {"TODAS", "por_ruta", "por_tramo", "por_dia"}
    assert list(doc["metricas"]["por_tramo"]) == ["1-7", "8-14", "15-30"]
    assert len(doc["metricas"]["por_dia"]["TODAS"]["mae"]) == 30
    curva = load_json(salida / "res" / "curvas" / "red_mlp_seed1.json")
    assert curva["semilla"] == 2027 and curva["mejor_epoca"] == doc["mejor_epoca"] == doc["epocas"]


def test_curvas_y_arquitectura_principales_son_las_de_run_id_0(oficial):
    _, salida = oficial
    r = salida / "res"
    for m in ("red_mlp", "red_gru"):
        principal = load_json(r / "curvas" / f"{m}.json")
        assert principal == load_json(r / "curvas" / f"{m}_seed0.json") and principal["semilla"] == 2026
        assert {"mejor_epoca", "epoca_parada"} <= set(principal)
        assert principal["perdida_val"] != load_json(r / "curvas" / f"{m}_seed1.json")["perdida_val"]
        arq = load_json(r / "arquitectura" / f"{m}.json")
        assert arq["nombre"] == m and arq["n_parametros"] == load_json(r / "semillas" / f"{m}_seed0.json")["n_parametros"]


def test_evidencia_de_la_semilla_t9(oficial, mesa):
    cfg, salida = oficial
    e = load_json(salida / "res" / "semillas" / "red_gru_seed0.json")["evidencia"]
    assert set(e) == {"particion_sha256", "busqueda_sha256", "demanda_diaria_sha256", "calendario_sha256", "hpo_ensayos_sha256",
                      "red_sha256", "codigo_sha256", "version_torch", "version_numpy", "version_pandas", "version_python",
                      "hilos", "device", "cpu", "oficial"}
    assert e["demanda_diaria_sha256"] == hashlib.sha256((mesa / "serie.parquet").read_bytes()).hexdigest()
    assert e["calendario_sha256"] == hashlib.sha256((mesa / "calendario.parquet").read_bytes()).hexdigest()
    assert e["hpo_ensayos_sha256"] == hashlib.sha256((mesa / "hpo" / "hpo_ensayos.json").read_bytes()).hexdigest()
    assert e["particion_sha256"] == PARTICION.huella() and e["busqueda_sha256"] == hp.huella_busqueda(PARTICION, cfg)
    assert e["codigo_sha256"] == hp.huella_codigo() and e["oficial"] is True and e["hilos"] == 1
    mlp = load_json(salida / "res" / "semillas" / "red_mlp_seed0.json")["evidencia"]
    assert {c for c in e if e[c] != mlp[c]} == {"red_sha256"}
    assert e["cpu"].split("/")[-1] == torch.backends.cpu.get_cpu_capability()  # instrucciones vectoriales: cambian el resultado
    assert socket.gethostname() not in json.dumps(e) and os.environ.get("USER", "¿?") not in e["cpu"]


@pytest.mark.parametrize("procesador, cpuinfo, esperado", [
    ("Intel64 Family 6", "model name : otra", "Intel64 Family 6/x86_64/"),
    ("", "processor : 0\nmodel name\t: AMD Ryzen 5\nmodel name\t: AMD otra\n", "AMD Ryzen 5/x86_64/"),
    ("x86_64", "model name : AMD Ryzen 5", "AMD Ryzen 5/x86_64/"), ("", "Hardware : x", "x86_64/"), ("", None, "x86_64/")])
def test_cpu_modelo_de_cpuinfo_si_platform_no_lo_dice_y_nunca_el_equipo(tmp_path, monkeypatch, procesador, cpuinfo, esperado):
    monkeypatch.setattr(ex.platform, "processor", lambda: procesador)
    monkeypatch.setattr(ex.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(ex.platform, "node", lambda: pytest.fail("nombre del equipo"))
    monkeypatch.setattr(ex, "CPUINFO", tmp_path / "cpuinfo")
    if cpuinfo is not None:
        (tmp_path / "cpuinfo").write_text(cpuinfo, encoding="utf-8")
    assert ex._cpu() == esperado + torch.backends.cpu.get_cpu_capability()


def test_experimento_sha256_se_calcula_al_importar(mesa, tmp_path, simulada, monkeypatch):
    """Editar el archivo mientras corre no cambia la huella: es la del código cargado."""
    assert ex.EXPERIMENTO_SHA256 == rd.sha256(ex.__file__)
    cfg, original = con_mejor_red(cfg_oficial(mesa, tmp_path)), rd.sha256
    monkeypatch.setattr(rd, "sha256", lambda r: "editado" if Path(r) == Path(ex.__file__) else original(r))
    ex.main(cfg)
    assert load_json(tmp_path / "res" / "semillas" / "red_mlp_seed1.json")["experimento_sha256"] == ex.EXPERIMENTO_SHA256
    assert load_json(tmp_path / "res" / "summary.json")["experimento_sha256"] == [ex.EXPERIMENTO_SHA256]


def test_huellas_comunes_son_las_mismas_en_la_semilla_la_busqueda_y_las_referencias(mesa, tmp_path, monkeypatch):
    """Una sola función: si cambia una huella, la ven los tres usos; `device` es siempre el resuelto."""
    cfg = cfg_oficial(mesa, tmp_path)
    comunes = ex.huellas_comunes(cfg, PARTICION)
    evidencia = ex.evidencia_de_red(cfg, cfg_red_mlp(mesa), PARTICION, None, True)
    assert {c: evidencia[c] for c in comunes} == comunes and comunes["device"] == "cpu"
    assert ex.huellas_comunes(apply_overrides(cfg, ["device=auto"]), PARTICION)["device"] in ("cpu", "cuda")
    original = ex.huellas_comunes
    monkeypatch.setattr(ex, "huellas_comunes", lambda *a: {**original(*a), "demanda_diaria_sha256": "otra"})
    with pytest.raises(ValueError, match="demanda_diaria_sha256"):
        ex.verificar_hpo(cfg, PARTICION)
    with pytest.raises(ValueError, match="demanda_diaria_sha256"):
        ex.presupuesto_de_referencia(REGRESION, cfg, PARTICION)


def test_huella_de_la_red_cambia_con_cada_bloque_y_no_con_el_numero_de_semillas(mesa):
    cfg = cfg_red_mlp(mesa)
    base = ex.huella_red(cfg)
    for cambio in ("modelo.unidades=4", "perdida.peso_cuantiles=2.0", "regularizacion.dropout=0.2", "entrenamiento.lr=0.01",
                   "semillas.base_seed=1", "hilos=2", "device=auto", "cuantiles=[0.5, 0.75, 0.9, 0.99]",
                   "horizontes.tramos=[[1, 30]]"):
        assert ex.huella_red(apply_overrides(cfg, [cambio])) != base, cambio
    for cambio in ("semillas.n=3", "salida.carpeta=x", "datos.diaria=x"):
        assert ex.huella_red(apply_overrides(cfg, [cambio])) == base, cambio


def test_el_json_se_escribe_al_final_y_si_algo_falla_antes_no_existe(mesa, tmp_path, simulada, monkeypatch):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    monkeypatch.setattr(ex, "guardar_modelo", lambda *a, **k: (_ for _ in ()).throw(OSError("disco lleno")))
    with pytest.raises(OSError, match="disco lleno"):
        ex.main(cfg)
    assert not list((tmp_path / "res" / "semillas").glob("*.json")) and not (tmp_path / "res" / "summary.json").exists()
    assert not list(tmp_path.rglob("*.tmp"))  # ni temporales ni candado


def test_orden_de_escritura_todo_lo_que_acompana_existe_cuando_se_escribe_el_json(mesa, tmp_path, simulada, monkeypatch):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, "experimento.run_ids=[0]"))
    original, vistos = ex.save_json, []

    def espia(ruta, *a, **k):
        if Path(ruta).parent.name == "semillas":
            vistos.append({p for p in archivos(tmp_path) if "red_mlp" in p})
        return original(ruta, *a, **k)

    monkeypatch.setattr(ex, "save_json", espia)
    ex.main(cfg)
    assert vistos[0] == {"res/pred_test_red_mlp.parquet", "res/semillas/pred/red_mlp_seed0.parquet",
                         "res/curvas/red_mlp_seed0.json", "res/curvas/red_mlp.json",
                         "res/arquitectura/red_mlp.json", "mod/red_mlp_seed0.pt", "res/semillas/red_mlp_seed0.lock.tmp"}


def test_la_escritura_atomica_no_deja_temporales_ni_toca_el_archivo_si_falla(tmp_path):
    destino = tmp_path / "x" / "a.bin"
    ex.escribir_atomico(destino, lambda t: t.write_bytes(b"uno"))

    def falla(t):
        t.write_bytes(b"a medias")
        raise OSError("disco lleno")

    with pytest.raises(OSError):
        ex.escribir_atomico(destino, falla)
    assert destino.read_bytes() == b"uno" and archivos(tmp_path) == ["x/a.bin"]


# ================================================================================================= 9. summary.json (T7)

def test_summary_trae_todo_lo_de_t7(oficial, mesa, serie):
    _, salida = oficial
    doc = load_json(salida / "res" / "summary.json")
    assert list(doc["modelos"]) == ["red_mlp", "red_gru", INGENUO, REGRESION]
    for m in doc["modelos"].values():
        assert {"TODAS", "por_ruta", "por_tramo", "n_validas", "n_fallidas", "n_semillas", "n_parametros",
                "n_configuraciones_busqueda", "n_entrenamientos_busqueda", "tiempo_busqueda_s", "tiempo_total_s", "device",
                "hilos", "semillas", "evidencia"} <= set(m)
        for metrica in ("mase", "mase_12m", "mae", "rmse", "pinball_q0.9", "cobertura_q0.95"):
            assert set(m["TODAS"][metrica]) == {"media", "desviacion", "mediana", "mejor", "peor"}
        assert len(m["por_ruta"]) == 4 and list(m["por_tramo"]) == ["1-7", "8-14", "15-30"]
    red, ref = doc["modelos"]["red_mlp"], doc["modelos"][REGRESION]
    assert (red["n_configuraciones_busqueda"], red["n_entrenamientos_busqueda"], red["tiempo_busqueda_s"]) == (25, 40, 10.0)
    assert red["semillas"] == [2026, 2027] and (ref["n_semillas"], ref["n_configuraciones_busqueda"]) == (1, 0)
    corridas = [load_json(salida / "res" / "semillas" / f"red_mlp_seed{k}.json") for k in (0, 1)]
    valores = [c["metricas"]["TODAS"]["mase"] for c in corridas]
    assert red["TODAS"]["mase"]["media"] == pytest.approx(np.mean(valores), rel=1e-15)
    assert red["TODAS"]["mase"]["desviacion"] == pytest.approx(abs(valores[0] - valores[1]) / math.sqrt(2), rel=1e-9)  # ddof = 1
    assert red["tiempo_total_s"] == pytest.approx(sum(c["tiempo_s"] for c in corridas))
    comparacion = doc["comparacion"]
    assert comparacion["referencia"] == REGRESION and set(comparacion["redes"]) == {"red_mlp", "red_gru"}
    assert comparacion["redes"]["red_mlp"]["TODAS"]["n_validas"] == 2
    assert set(comparacion["redes"]["red_mlp"]["por_ruta"]) == set(red["por_ruta"])
    assert doc["mejor_red"] == load_json(salida / "res" / "mejor_red.json")
    assert {"particion_sha256", "busqueda_sha256", "demanda_diaria_sha256", "calendario_sha256", "hpo_ensayos_sha256",
            "version_torch"} <= set(doc["evidencia"]) and doc["evidencia"]["hpo_ensayos_sha256"]
    texto = json.dumps(doc, ensure_ascii=False)
    assert "significativ" not in texto and any("fin_busqueda" in n for n in doc["notas"])
    assert any("ddof" in n for n in doc["notas"])


def test_summary_oficial_con_las_30_y_sensibilidad_sin_las_semillas_de_la_busqueda(mesa, tmp_path, simulada):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=30))
    ex.main(cfg)
    doc = load_json(tmp_path / "res" / "summary.json")
    red = doc["modelos"]["red_mlp"]
    assert doc["oficial"] is True and red["n_validas"] == 30 and red["semillas"] == list(range(2026, 2056))
    docs = [load_json(tmp_path / "res" / "semillas" / f"red_mlp_seed{k}.json") for k in range(N_REEVALUACION, 30)]
    valores = [d["metricas"]["TODAS"]["mase"] for d in docs]
    sensibilidad = red["sin_semillas_de_busqueda"]
    assert sensibilidad["n_validas"] == 30 - N_REEVALUACION and sensibilidad["run_ids_excluidos"] == list(range(N_REEVALUACION))
    assert sensibilidad["mase"] == {"media": pytest.approx(np.mean(valores), rel=1e-12),
                                    "desviacion": pytest.approx(np.std(valores, ddof=1), rel=1e-12)}
    assert sensibilidad["mase"]["media"] > red["TODAS"]["mase"]["media"]  # el caso distingue las dos medias


def test_sensibilidad_sin_ninguna_semilla_restante_queda_en_none(oficial):
    s0 = load_json(oficial[1] / "res" / "summary.json")["modelos"]["red_mlp"]["sin_semillas_de_busqueda"]
    assert s0["n_validas"] == 0 and s0["mase"] == {"media": None, "desviacion": None}


def test_notas_del_summary_dicen_lo_decidido(oficial):
    notas = " ".join(load_json(oficial[1] / "res" / "summary.json")["notas"])
    for texto in ("ya tenían resultados de prueba", "2026 a 2030", "top-3", "sensibilidad", "3 meses más", "1200 pares",
                  "303 fechas distintas", "de 1 a 5 orígenes", "no mide la variabilidad de los datos"):
        assert texto in notas, texto


def test_summary_lista_los_experimento_sha256_distintos(oficial, mesa, tmp_path, simulada):
    cfg = copiar(oficial, tmp_path, mesa)
    ruta = tmp_path / "res" / "semillas" / "red_mlp_seed1.json"
    save_json(ruta, {**load_json(ruta), "experimento_sha256": "0otro"}, sangria=None)
    ex.main(cfg)
    assert load_json(tmp_path / "res" / "summary.json")["experimento_sha256"] == sorted(["0otro", ex.EXPERIMENTO_SHA256])


def test_el_resumen_ignora_un_run_id_fuera_de_rango(mesa, tmp_path, simulada):
    ex.main(con_mejor_red(cfg_oficial(mesa, tmp_path, n=3)))
    cfg = cfg_oficial(mesa, tmp_path, n=2)
    assert sorted(ex.leer_semillas(ex.preparar(cfg), ex.preparar(cfg).redes[0])) == [0, 1]
    ex.main(cfg)
    red = load_json(tmp_path / "res" / "summary.json")["modelos"]["red_mlp"]
    assert red["n_validas"] == 2 and red["semillas"] == [2026, 2027]


def test_una_corrida_con_una_sola_red_no_borra_la_otra_del_summary(mesa, tmp_path, simulada, capsys):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    solo = {m: apply_overrides(cfg, [f"experimento.redes=[{mesa / f'red_{f}.yaml'}]"])
            for f, m in (("mlp", "red_mlp"), ("secuencial", "red_gru"))}
    assert ex.main(solo["red_mlp"]) == 0
    assert not (tmp_path / "res" / "summary.json").exists()
    salida = capsys.readouterr().out
    assert "red_gru_seed0" in salida and "red_gru_seed1" in salida
    assert ex.main(solo["red_gru"]) == 0  # con la segunda ya están las dos
    antes = load_json(tmp_path / "res" / "summary.json")
    assert list(antes["modelos"])[:2] == ["red_mlp", "red_gru"]
    assert ex.main(solo["red_mlp"]) == 0  # relanzar una sola no borra la otra
    assert load_json(tmp_path / "res" / "summary.json") == antes


def test_solo_resumen_con_semillas_que_faltan_es_error_que_dice_cuales(mesa, tmp_path, simulada):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, "experimento.run_ids=[0]"))
    ex.main(cfg)
    simulada.clear()
    with pytest.raises(ValueError, match="red_mlp_seed1.*red_gru_seed1"):
        ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))
    assert simulada == [] and not (tmp_path / "res" / "summary.json").exists()


def test_run_ids_en_dos_grupos_mas_solo_resumen_dan_el_mismo_summary(oficial, mesa, tmp_path):
    """Corridas reales: grupo [1] y luego [0], y al final solo el resumen; igual al de un solo proceso salvo tiempos."""
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, f"experimento.redes=[{mesa / 'red_mlp.yaml'}]"))
    for grupo in ("[1]", "[0]"):
        ex.main(apply_overrides(cfg, [f"experimento.run_ids={grupo}"]))
    for p in (*(oficial[1] / "res").rglob("*red_gru*"), *(oficial[1] / "mod").glob("*red_gru*")):  # la otra red, ya corrida
        destino = tmp_path / p.relative_to(oficial[1])
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, destino)
    ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))
    un_proceso = load_json(oficial[1] / "res" / "summary.json")
    assert sin_tiempos(load_json(tmp_path / "res" / "summary.json")) == sin_tiempos(un_proceso)


# ================================================================================================= 10. reanudación (T9)

def copiar(oficial, tmp_path, mesa, *overrides, n=2) -> dict:
    """Copia de la corrida oficial real en `tmp_path` y la config que apunta ahí."""
    shutil.copytree(oficial[1] / "res", tmp_path / "res")
    shutil.copytree(oficial[1] / "mod", tmp_path / "mod")
    return cfg_oficial(mesa, tmp_path, *overrides, n=n)


def test_reanudar_corre_solo_la_que_falta_y_es_identico_a_una_corrida_limpia(oficial, mesa, tmp_path, monkeypatch):
    cfg = copiar(oficial, tmp_path, mesa)
    (tmp_path / "res" / "semillas" / "red_mlp_seed1.json").unlink()
    (tmp_path / "mod" / "red_mlp_seed1.pt").write_bytes(b"a medias")  # una corrida interrumpida dejó restos
    original, corridas = ex.correr_semilla, []
    monkeypatch.setattr(ex, "correr_semilla",
                        lambda *a, **k: corridas.append((a[0]["modelo"]["tipo"], a[4])) or original(*a, **k))
    assert ex.main(cfg) == 0
    assert corridas == [("mlp", 1)]
    limpia = {n: load_json(oficial[1] / "res" / n) for n in (
        "semillas/red_mlp_seed1.json", "summary.json", "curvas/red_mlp_seed1.json")}
    for nombre, doc in limpia.items():
        assert sin_tiempos(load_json(tmp_path / "res" / nombre)) == sin_tiempos(doc), nombre
    pred = "semillas/pred/red_mlp_seed1.parquet"
    nueva, anterior = (pd.read_parquet(r / "res" / pred) for r in (tmp_path, oficial[1]))
    pd.testing.assert_frame_equal(nueva, anterior, check_exact=True)


def test_relanzar_todo_completo_no_entrena_nada_ni_cambia_el_summary(oficial, mesa, tmp_path, simulada):
    cfg = copiar(oficial, tmp_path, mesa)
    antes = (tmp_path / "res" / "summary.json").read_bytes()
    assert ex.main(cfg) == 0 and simulada == []
    assert (tmp_path / "res" / "summary.json").read_bytes() == antes


CAMPOS_T9 = ("particion_sha256", "busqueda_sha256", "demanda_diaria_sha256", "calendario_sha256", "hpo_ensayos_sha256",
             "red_sha256", "codigo_sha256", "version_torch", "version_numpy", "version_pandas", "version_python", "hilos",
             "device", "cpu", "oficial")


@pytest.mark.parametrize("campo", CAMPOS_T9)
def test_una_semilla_con_otra_evidencia_es_error_antes_de_entrenar(oficial, mesa, tmp_path, simulada, campo):
    cfg = copiar(oficial, tmp_path, mesa)
    (tmp_path / "res" / "semillas" / "red_mlp_seed0.json").unlink()  # hay algo que entrenar…
    ruta = tmp_path / "res" / "semillas" / "red_gru_seed1.json"     # …pero la última semilla de la otra red no coincide
    doc = load_json(ruta)
    doc["evidencia"][campo] = "otra"
    save_json(ruta, doc, sangria=None)
    antes = ruta.read_bytes()
    with pytest.raises(ValueError, match=campo) as error:
        ex.main(apply_overrides(cfg, [f"experimento.redes=[{mesa / 'red_mlp.yaml'}]"]))
    assert all(x in str(error.value) for x in ("red_gru_seed1.json", "borra", "experimento.carpeta"))
    assert simulada == [] and ruta.read_bytes() == antes


@pytest.mark.parametrize("campo", CAMPOS_T9)
def test_un_campo_de_evidencia_ausente_tambien_cuenta(oficial, mesa, tmp_path, simulada, campo):
    cfg = copiar(oficial, tmp_path, mesa)
    ruta = tmp_path / "res" / "semillas" / "red_mlp_seed1.json"
    doc = load_json(ruta)
    del doc["evidencia"][campo]
    save_json(ruta, doc, sangria=None)
    with pytest.raises(ValueError, match=f"evidencia.{campo}"):
        ex.main(cfg)


def test_al_cerrar_se_vuelven_a_comprobar_las_semillas_que_escribio_otro_proceso(oficial, mesa, tmp_path, simulada, monkeypatch):
    """Mientras esta corría, otro proceso dejó una semilla con otra evidencia: no puede entrar al summary."""
    cfg = copiar(oficial, tmp_path, mesa)
    (tmp_path / "res" / "summary.json").unlink()
    (tmp_path / "res" / "semillas" / "red_mlp_seed1.json").unlink()
    ajena, simulado = tmp_path / "res" / "semillas" / "red_gru_seed1.json", ex.correr_semilla

    def correr(*a, **k):
        doc = load_json(ajena)
        doc["evidencia"]["cpu"] = "otra máquina"
        save_json(ajena, doc, sangria=None)
        return simulado(*a, **k)

    monkeypatch.setattr(ex, "correr_semilla", correr)
    with pytest.raises(ValueError, match="red_gru_seed1.json.*cpu"):
        ex.main(cfg)
    assert not (tmp_path / "res" / "summary.json").exists()


@pytest.mark.parametrize("clave", ["pred", "modelo", "curva"])
def test_una_fallida_con_alguno_de_sus_acompanantes_en_disco_es_un_error(mesa, tmp_path, simulada, diverge_en, clave):
    """J2 del auditor: pasar a «fallida» una semilla que sí terminó (sus archivos siguen ahí) la sacaría del resumen."""
    diverge_en({("red_mlp", 4): "final"})
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=10))
    ex.main(cfg)
    plan = ex.preparar(cfg)
    ruta = ex.rutas_acompanantes(plan, "red_mlp", 4)[clave]
    shutil.copy2(ex.rutas_acompanantes(plan, "red_mlp", 5)[clave], ruta)
    with pytest.raises(ValueError, match=f"red_mlp_seed4.json.*fallida pero existe.*{ruta.name}"):
        ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))


def test_experimento_sha256_es_informativo_y_no_bloquea(oficial, mesa, tmp_path, simulada):
    cfg = copiar(oficial, tmp_path, mesa)
    ruta = tmp_path / "res" / "semillas" / "red_mlp_seed0.json"
    save_json(ruta, {**load_json(ruta), "experimento_sha256": "otro"}, sangria=None)
    assert ex.main(cfg) == 0 and simulada == []


ACOMPANANTES = ["res/semillas/pred/red_mlp_seed0.parquet", "res/curvas/red_mlp_seed0.json", "mod/red_mlp_seed0.pt",
                "res/pred_test_red_mlp.parquet", "res/curvas/red_mlp.json", "res/arquitectura/red_mlp.json"]


@pytest.mark.parametrize("relativa", ACOMPANANTES)
@pytest.mark.parametrize("que", ["falta", "cambió"])
def test_una_semilla_sin_sus_archivos_o_con_otros_es_un_error(oficial, mesa, tmp_path, simulada, relativa, que):
    cfg = copiar(oficial, tmp_path, mesa)
    archivo = tmp_path / relativa
    if que == "falta":
        archivo.unlink()
    else:
        archivo.write_bytes(archivo.read_bytes() + b" ")
    with pytest.raises(ValueError, match=que) as error:
        ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))
    assert archivo.name in str(error.value) and "red_mlp_seed0.json" in str(error.value)


def test_un_json_con_otro_nombre_de_semilla_o_modelo_es_un_error(oficial, mesa, tmp_path, simulada):
    cfg = copiar(oficial, tmp_path, mesa)
    semillas = tmp_path / "res" / "semillas"
    shutil.copy2(semillas / "red_mlp_seed0.json", semillas / "red_mlp_seed1.json")
    with pytest.raises(ValueError, match="red_mlp_seed1.json.*(run_id|semilla)"):
        ex.main(cfg)


# ================================================================================================= 11. semilla que diverge (T3b)

@pytest.fixture
def diverge_en(simulada, monkeypatch):
    """Hace que ciertos (red, run_id) diverjan en la etapa dada; lo demás, simulado."""
    simulado = ex.correr_semilla

    def preparar(casos: dict):
        def correr(cfg_red, serie, calendario, particion, run_id, control=None):
            etapa = casos.get((f"red_{cfg_red['modelo']['tipo']}", run_id))
            salida = simulado(cfg_red, serie, calendario, particion, run_id, control)
            if etapa:
                raise ex.SemillaDivergente(etapa, MENSAJE_DIVERGENCIA)
            return salida

        monkeypatch.setattr(ex, "correr_semilla", correr)

    return preparar


@pytest.mark.parametrize("etapa", ["curva", "final"])
def test_una_divergencia_real_se_clasifica_por_etapa(mesa, serie, calendario, monkeypatch, etapa):
    def diverge(*a, **k):
        raise ValueError(MENSAJE_DIVERGENCIA if etapa == "curva" else "El pronóstico tiene valores no finitos (NaN o infinito)")

    monkeypatch.setattr(*((rd, "curva_de_aprendizaje", diverge) if etapa == "curva" else (ev, "evaluar_origen_rodante", diverge)))
    with pytest.raises(ex.SemillaDivergente) as error:
        ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 7)
    assert error.value.etapa == etapa and "finit" in str(error.value)


def test_un_lr_enorme_diverge_de_verdad(mesa, serie, calendario):
    cfg = apply_overrides(cfg_red_mlp(mesa), ["entrenamiento.lr=1e12", "entrenamiento.optimizador=sgd",
                                              "entrenamiento.recorte_gradiente=1e30"])
    with pytest.raises(ex.SemillaDivergente) as error:
        ex.correr_semilla(cfg, serie, calendario, PARTICION, 3)
    assert error.value.etapa == "curva"


def test_otro_valueerror_no_es_una_divergencia(mesa, serie, calendario, monkeypatch):
    def datos(*a):
        raise ValueError("y tiene valores no finitos")

    monkeypatch.setattr(rd, "curva_de_aprendizaje", datos)
    with pytest.raises(ValueError, match="y tiene") as error:
        ex.correr_semilla(cfg_red_mlp(mesa), serie, calendario, PARTICION, 7)
    assert not isinstance(error.value, ex.SemillaDivergente)


def test_una_fallida_se_registra_no_se_reemplaza_ni_se_reintenta_y_el_summary_la_declara(mesa, tmp_path, simulada, diverge_en):
    diverge_en({("red_mlp", 4): "final"})
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=10))
    assert ex.main(cfg) == 0
    ruta = tmp_path / "res" / "semillas" / "red_mlp_seed4.json"
    doc = load_json(ruta)
    assert (doc["estado"], doc["etapa"], doc["mensaje"], doc["semilla"]) == ("fallida", "final", MENSAJE_DIVERGENCIA, 2030)
    assert "metricas" not in doc and doc["evidencia"]["red_sha256"] and doc["archivos"] == {}
    resumen = load_json(tmp_path / "res" / "summary.json")["modelos"]["red_mlp"]
    assert (resumen["n_validas"], resumen["n_fallidas"], resumen["n_semillas"]) == (9, 1, 10)
    assert resumen["semillas"] == list(range(2026, 2036)) and resumen["semillas_fallidas"] == [2030]
    assert len(list((tmp_path / "res" / "semillas").glob("red_mlp_seed*.json"))) == 10  # no hay semilla 10 de reemplazo
    docs = [load_json(tmp_path / "res" / "semillas" / f"red_mlp_seed{k}.json") for k in range(10) if k != 4]
    valores = [d["metricas"]["TODAS"]["mase"] for d in docs]
    assert resumen["TODAS"]["mase"]["media"] == pytest.approx(np.mean(valores), rel=1e-12)
    antes, n = ruta.read_bytes(), len(simulada)
    assert ex.main(cfg) == 0 and len(simulada) == n and ruta.read_bytes() == antes  # no se reintenta


def test_si_falla_run_id_0_se_registra_y_se_detiene(mesa, tmp_path, simulada, diverge_en):
    diverge_en({("red_mlp", 0): "curva"})
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=30))
    for _ in range(2):  # también al relanzar, sin reintentar
        with pytest.raises(ValueError, match="run_id = 0"):
            ex.main(cfg)
        assert simulada == [("red_mlp", 0, simulada[0][2])]
    assert load_json(tmp_path / "res" / "semillas" / "red_mlp_seed0.json")["estado"] == "fallida"
    assert not (tmp_path / "res" / "pred_test_red_mlp.parquet").exists()


def test_mas_de_3_de_30_fallidas_detiene_y_3_no(mesa, tmp_path, simulada, diverge_en):
    diverge_en({("red_mlp", k): "final" for k in (3, 8, 12)})
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=30))
    assert ex.main(cfg) == 0
    assert load_json(tmp_path / "res" / "summary.json")["modelos"]["red_mlp"]["n_fallidas"] == 3
    otra = tmp_path / "otra"
    diverge_en({("red_mlp", k): "final" for k in (3, 8, 12, 20)})
    simulada.clear()
    cfg = con_mejor_red(cfg_oficial(mesa, otra, n=30))
    assert ex.main(apply_overrides(cfg, ["experimento.run_ids=[0, 3, 8]"])) == 0  # otro grupo: 2 fallidas ya escritas
    with pytest.raises(ValueError, match="4 semillas fallidas"):
        ex.main(cfg)
    assert [k for _, k, _ in simulada][-1] == 20  # se detuvo al llegar a la cuarta
    assert not (otra / "res" / "summary.json").exists()


@pytest.mark.parametrize("n, maximo", [(30, 3), (29, 2), (10, 1), (9, 0), (2, 0)])
def test_maximo_de_fallidas_es_el_10_por_ciento(n, maximo):
    assert ex.maximo_de_fallidas(n) == maximo


def test_con_pocas_semillas_una_fallida_ya_detiene(mesa, tmp_path, simulada, diverge_en):
    diverge_en({("red_mlp", 1): "final"})
    with pytest.raises(ValueError, match="1 semillas fallidas"):
        ex.main(con_mejor_red(cfg_oficial(mesa, tmp_path)))


def test_cualquier_otra_excepcion_detiene_todo_sin_registrar(mesa, tmp_path, monkeypatch):
    def falla(*a, **k):
        raise KeyError("falta una columna")

    monkeypatch.setattr(ex, "correr_semilla", falla)
    with pytest.raises(KeyError):
        ex.main(con_mejor_red(cfg_oficial(mesa, tmp_path)))
    assert archivos(tmp_path) == ["res/mejor_red.json"]


# ================================================================================================= 12. procesos (T8b)

def test_un_candado_de_la_misma_semilla_es_un_error_claro(mesa, tmp_path, simulada):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    candado = tmp_path / "res" / "semillas" / "red_mlp_seed0.lock.tmp"
    candado.parent.mkdir(parents=True)
    candado.write_text("123")
    with pytest.raises(ValueError, match="red_mlp_seed0.lock.tmp.*borra"):
        ex.main(cfg)
    assert simulada == [] and candado.exists()  # no era nuestro


def test_si_otro_proceso_termino_la_semilla_mientras_tanto_se_salta(oficial, mesa, tmp_path, simulada, monkeypatch):
    """Entre la comprobación inicial y el candado otro proceso escribió la semilla: se relee y no se vuelve a entrenar."""
    cfg = copiar(oficial, tmp_path, mesa)
    ruta, aparte = tmp_path / "res" / "semillas" / "red_mlp_seed1.json", tmp_path / "aparte.json"
    shutil.move(ruta, aparte)
    original = ex.candado_semilla

    def candado(r):
        shutil.move(aparte, ruta)
        return original(r)

    monkeypatch.setattr(ex, "candado_semilla", candado)
    assert ex.main(cfg) == 0 and simulada == []


def _en_otro_proceso(cfg: dict, raiz: str, base: str, barrera) -> None:
    os.chdir(raiz)
    ex.CONFIG_BASE = Path(base)
    barrera.wait(timeout=120)
    ex.main(cfg)


def test_dos_procesos_reales_con_run_ids_distintos_y_despues_solo_resumen(mesa, tmp_path):
    cfg = cfg_en_vivo(mesa, tmp_path)
    contexto = multiprocessing.get_context("spawn")
    barrera = contexto.Barrier(2)
    procesos = [contexto.Process(target=_en_otro_proceso, args=(apply_overrides(cfg, [f"experimento.run_ids=[{k}]"]), str(ROOT),
                                                                str(mesa / "base.yaml"), barrera)) for k in (0, 1)]
    try:
        for p in procesos:
            p.start()
        for p in procesos:
            p.join(timeout=180)
        assert [p.exitcode for p in procesos] == [0, 0]
    finally:
        for p in procesos:
            if p.is_alive():
                p.terminate()
                p.join()
    assert not list(tmp_path.rglob("*.tmp"))
    ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))
    un_proceso = cfg_en_vivo(mesa, tmp_path / "uno")
    ex.main(un_proceso)
    a, b = (load_json(r / "res_demo" / "summary.json") for r in (tmp_path, tmp_path / "uno"))
    assert sin_tiempos(a) == sin_tiempos(b)


# ================================================================================================= 13. modo en vivo (E1)

@pytest.mark.parametrize("carpeta, modelos, vale", [
    ("results/data/m1_demo", "models/m1_demo", True), ("results/data/m1_demo/otra", "models/m1_demo/otra", True),
    ("results/data/m1", "models/m1_demo", False), ("results/data/m1_demo", "models/m1", False),
    ("results/data/m1_demo/../m1", "models/m1_demo", False), ("results/data/m1_demos", "models/m1_demo", False),
])
def test_en_vivo_solo_escribe_en_carpetas_demo(carpeta, modelos, vale):
    cfg = apply_overrides(DEMO, [f"experimento.carpeta={carpeta}", f"experimento.modelos={modelos}"])
    if vale:
        ex.exigir_carpetas_demo(cfg)
        return
    with pytest.raises(ValueError, match="_demo"):
        ex.exigir_carpetas_demo(cfg)


@pytest.mark.parametrize("clave", ["carpeta", "modelos"])
def test_en_vivo_main_exige_las_carpetas_demo_antes_de_escribir_o_entrenar(mesa, tmp_path, simulada, clave):
    with pytest.raises(ValueError, match=f"experimento.{clave}.*_demo"):
        ex.main(cfg_en_vivo(mesa, tmp_path, f"experimento.{clave}={tmp_path / 'oficiales'}"))
    assert simulada == [] and archivos(tmp_path) == []


def test_en_vivo_la_carpeta_del_repositorio_no_cuenta_como_demo(monkeypatch, tmp_path):
    """Si el clon está en una carpeta `algo_demo`, eso no autoriza a escribir en results/data/m1."""
    raiz = tmp_path / "clon_demo"
    (raiz / "results").mkdir(parents=True)
    monkeypatch.setattr(ex, "RAIZ", raiz)
    monkeypatch.chdir(raiz)
    with pytest.raises(ValueError, match="_demo"):
        ex.exigir_carpetas_demo(apply_overrides(DEMO, ["experimento.carpeta=results/data/m1"]))


def test_en_vivo_sin_hpo_ni_mejor_red_con_referencias_y_oficial_false_en_todo(mesa, tmp_path):
    cfg = cfg_en_vivo(mesa, tmp_path, f"experimento.hpo={tmp_path / 'no_existe.json'}")
    assert ex.main(cfg) == 0
    res = tmp_path / "res_demo"
    doc = load_json(res / "summary.json")
    assert doc["oficial"] is False and doc["mejor_red"] is None and list(doc["modelos"]) == ["red_mlp", INGENUO, REGRESION]
    assert doc["modelos"]["red_mlp"]["n_configuraciones_busqueda"] is None and "red_mlp" in doc["comparacion"]["redes"]
    semilla = load_json(res / "semillas" / "red_mlp_seed0.json")
    assert semilla["evidencia"]["oficial"] is False and semilla["evidencia"]["hpo_ensayos_sha256"] is None
    assert semilla["epocas"] == semilla["mejor_epoca"] and not (res / "mejor_red.json").exists()


def test_en_vivo_entrenamiento_epocas_reemplaza_la_mejor_epoca(mesa, serie, calendario, corrida, monkeypatch):
    monkeypatch.setattr(rd, "curva_de_aprendizaje", lambda *a: {**corrida["curva"], "mejor_epoca": 1})
    cfg = apply_overrides(cfg_red_mlp(mesa), ["entrenamiento.epocas=3"])
    c = ex.correr_semilla(cfg, serie, calendario, PARTICION, 0)
    assert c["epocas"] == 3 and c["red"].epocas == 3 and c["mejor_epoca"] == 1


def test_en_vivo_solo_mejor_red_es_un_error(mesa, tmp_path):
    with pytest.raises(ValueError, match="solo_mejor_red"):
        ex.main(cfg_en_vivo(mesa, tmp_path, "experimento.solo_mejor_red=true"))


def test_en_vivo_dos_demos_seguidas_con_distinta_red_en_la_misma_carpeta(mesa, tmp_path):
    """Corridas reales: el cambio en vivo (núcleo §4.1) termina y da lo de la SEGUNDA, como en una carpeta limpia."""
    ex.main(cfg_en_vivo(mesa, tmp_path))
    primero = load_json(tmp_path / "res_demo" / "summary.json")
    ex.main(cfg_en_vivo(mesa, tmp_path, "modelo.unidades=4"))
    ex.main(cfg_en_vivo(mesa, tmp_path / "limpia", "modelo.unidades=4"))
    segundo, limpio = (load_json(r / "res_demo" / "summary.json") for r in (tmp_path, tmp_path / "limpia"))
    assert sin_tiempos(segundo) == sin_tiempos(limpio)
    assert segundo["modelos"]["red_mlp"]["n_parametros"] < primero["modelos"]["red_mlp"]["n_parametros"]
    assert archivos(tmp_path / "res_demo") == archivos(tmp_path / "limpia" / "res_demo")


@pytest.mark.parametrize("tipo", ["gru", "mlp"])
def test_en_vivo_se_vuelve_a_correr_todo_y_se_borran_los_restos_de_otras_demos(mesa, tmp_path, simulada, tipo):
    """Otro modelo, o menos semillas: no quedan archivos de la demo anterior; la misma config tampoco se salta nada."""
    ex.main(cfg_en_vivo(mesa, tmp_path, n=3))
    simulada.clear()
    ex.main(cfg_en_vivo(mesa, tmp_path, f"modelo.tipo={tipo}", n=2))
    assert [(m, k) for m, k, _ in simulada] == [(f"red_{tipo}", 0), (f"red_{tipo}", 1)]
    limpia = tmp_path / "limpia"
    ex.main(cfg_en_vivo(mesa, limpia, f"modelo.tipo={tipo}", n=2))
    for carpeta in ("res_demo", "mod_demo"):
        assert archivos(tmp_path / carpeta) == archivos(limpia / carpeta)
    assert load_json(tmp_path / "res_demo" / "summary.json")["n_semillas"] == 2


def test_en_vivo_solo_borra_lo_que_este_modulo_escribe(mesa, tmp_path, simulada):
    ajenos = ["res_demo/redes/curvas/red_mlp.json", "res_demo/hpo_ensayos.json", "res_demo/pred_test_ingenuo_estacional.parquet",
              "res_demo/semillas/notas.json", "res_demo/semillas/otro_seed0.json", "mod_demo/red_mlp.pt",
              "mod_demo/otro_seed0.pt", "res_demo/mejor_red.json"]
    for a in ajenos:
        (tmp_path / a).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / a).write_text("no me borres", encoding="utf-8")
    ex.main(cfg_en_vivo(mesa, tmp_path, n=3))
    ex.main(cfg_en_vivo(mesa, tmp_path, "modelo.tipo=gru"))
    assert all((tmp_path / a).read_text(encoding="utf-8") == "no me borres" for a in ajenos)


def test_en_vivo_run_ids_no_borra_las_de_otro_proceso_y_si_las_de_otra_red(mesa, tmp_path, simulada):
    """Misma red: la semilla que no se pide es de otro proceso y se conserva. Otra red: es un resto y no puede mezclarse."""
    res = tmp_path / "res_demo"
    ex.main(cfg_en_vivo(mesa, tmp_path, "experimento.run_ids=[1]"))
    antes = (res / "semillas" / "red_mlp_seed1.json").read_bytes()
    ex.main(cfg_en_vivo(mesa, tmp_path, "experimento.run_ids=[0]"))
    assert (res / "semillas" / "red_mlp_seed1.json").read_bytes() == antes and (res / "summary.json").is_file()
    ex.main(cfg_en_vivo(mesa, tmp_path, "experimento.run_ids=[0]", "modelo.unidades=4"))
    assert not (res / "semillas" / "red_mlp_seed1.json").exists() and not (res / "summary.json").exists()


def test_en_vivo_con_la_semilla_en_curso_en_otro_proceso_no_se_borra_nada(mesa, tmp_path, simulada):
    ex.main(cfg_en_vivo(mesa, tmp_path))
    (tmp_path / "res_demo" / "semillas" / "red_mlp_seed1.lock.tmp").write_text("")
    antes = archivos(tmp_path)
    with pytest.raises(ValueError, match="red_mlp_seed1.lock.tmp"):
        ex.main(cfg_en_vivo(mesa, tmp_path))
    assert archivos(tmp_path) == antes


def test_en_vivo_solo_resumen_exige_la_misma_evidencia_y_no_borra(mesa, tmp_path, simulada):
    ex.main(cfg_en_vivo(mesa, tmp_path))
    antes = archivos(tmp_path)
    n = len(simulada)
    with pytest.raises(ValueError, match="red_sha256.*solo_resumen"):
        ex.main(cfg_en_vivo(mesa, tmp_path, "modelo.unidades=4", "experimento.solo_resumen=true"))
    assert ex.main(cfg_en_vivo(mesa, tmp_path, "experimento.solo_resumen=true")) == 0
    assert archivos(tmp_path) == antes and len(simulada) == n


def test_en_vivo_una_fallida_se_vuelve_a_intentar(mesa, tmp_path, simulada, diverge_en):
    diverge_en({("red_mlp", 1): "final"})
    with pytest.raises(ValueError, match="1 semillas fallidas"):
        ex.main(cfg_en_vivo(mesa, tmp_path))
    diverge_en({("red_mlp", 1): None})
    assert ex.main(cfg_en_vivo(mesa, tmp_path)) == 0


@pytest.mark.parametrize("enlace", ["semillas", "semillas/pred", "curvas", "arquitectura"])
def test_en_vivo_una_subcarpeta_que_es_un_enlace_no_deja_borrar_ni_escribir(oficial, mesa, tmp_path, simulada, enlace):
    """V4 del auditor: una carpeta `_demo` legítima cuya subcarpeta apunta a la oficial."""
    copiar(oficial, tmp_path, mesa)
    antes = {a: (tmp_path / a).read_bytes() for a in archivos(tmp_path)}
    destino = tmp_path / "res_demo" / enlace
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.symlink_to(tmp_path / "res" / enlace, target_is_directory=True)
    with pytest.raises(ValueError, match="enlace"):
        ex.main(cfg_en_vivo(mesa, tmp_path))
    assert simulada == [] and {a: (tmp_path / a).read_bytes() for a in antes} == antes


@pytest.mark.parametrize("enlace", ["semillas", "curvas", "arquitectura"])
def test_en_vivo_tampoco_escribe_a_traves_de_un_enlace_a_una_carpeta_vacia(mesa, tmp_path, simulada, enlace):
    """Sin nada que borrar, la demo escribiría fuera de su carpeta: la subcarpeta enlazada también es un error."""
    fuera, destino = tmp_path / "fuera", tmp_path / "res_demo" / enlace
    fuera.mkdir()
    destino.parent.mkdir()
    destino.symlink_to(fuera, target_is_directory=True)
    with pytest.raises(ValueError, match="enlace"):
        ex.main(cfg_en_vivo(mesa, tmp_path))
    assert simulada == [] and list(fuera.iterdir()) == []


def test_en_vivo_un_archivo_que_es_un_enlace_es_un_error_y_no_se_borra_nada(mesa, tmp_path, simulada):
    ex.main(cfg_en_vivo(mesa, tmp_path))
    ruta = tmp_path / "mod_demo" / "red_mlp_seed1.pt"
    ajeno = shutil.move(ruta, tmp_path / "ajeno.pt")
    ruta.symlink_to(ajeno)
    antes = archivos(tmp_path)
    with pytest.raises(ValueError, match="enlace"):
        ex.main(cfg_en_vivo(mesa, tmp_path))
    assert archivos(tmp_path) == antes


def test_la_corrida_oficial_nunca_limpia_una_carpeta(mesa, tmp_path, simulada):
    plan = ex.preparar(cfg_oficial(mesa, tmp_path))
    with pytest.raises(ValueError, match="en vivo"):
        ex.limpiar_demo(plan)


# ================================================================================================= 14. modelo guardado

COLUMNAS_PRON = ["punto", "q0.5", "q0.75", "q0.9", "q0.95"]


@pytest.mark.parametrize("modelo", ["red_mlp", "red_gru"])
def test_el_modelo_cargado_pronostica_exactamente_igual(oficial, modelo, serie, calendario, corridas_reales):
    cargado = ex.cargar_modelo(oficial[1] / "mod" / f"{modelo}_seed0.pt", serie, calendario)
    memoria = corridas_reales[modelo]["red"]
    pred = corridas_reales[modelo]["prediccion"]
    assert isinstance(cargado, rd.RedM1) and (cargado.nombre, cargado.fin) == (modelo, FIN_ENTRENAMIENTO)
    for origen in (*PARTICION.origenes_prueba[:2], *PARTICION.origenes_prueba[-2:], date(2023, 12, 20), date(2023, 12, 31)):
        a = cargado.pronosticar(origen, 30, list(ev.CUANTILES))
        pd.testing.assert_frame_equal(a, memoria.pronosticar(origen, 30, list(ev.CUANTILES)), check_exact=True)
        if origen in PARTICION.origenes_prueba:
            b = pred[pred["origen"] == origen].sort_values(["ruta_id", "h"])
            np.testing.assert_array_equal(a.sort_values(["ruta_id", "h"])[COLUMNAS_PRON].to_numpy(), b[COLUMNAS_PRON].to_numpy())
    assert cargado.n_parametros() == memoria.n_parametros() and cargado.red.training is False


def test_el_modelo_cargado_usa_el_respaldo_si_una_ruta_no_tiene_ventana(oficial, serie, calendario, corridas_reales):
    """Con la ventana de una ruta vacía, la escala es la media de train guardada (B2): mismo pronóstico que en memoria."""
    origen, ruta = PARTICION.origenes_prueba[5], sorted(serie["ruta_id"].unique())[1]
    vacia = serie.assign(sin_registro=serie["sin_registro"] | ((serie["ruta_id"] == ruta) & (serie["fecha"] > date(2023, 2, 1))))
    cargado = ex.cargar_modelo(oficial[1] / "mod" / "red_mlp_seed0.pt", vacia, calendario)
    memoria = copy.deepcopy(corridas_reales["red_mlp"]["red"])
    memoria._historia = rd.ve.leer_serie(vacia)
    pd.testing.assert_frame_equal(cargado.pronosticar(origen, 30, list(ev.CUANTILES)),
                                  memoria.pronosticar(origen, 30, list(ev.CUANTILES)), check_exact=True)
    con_datos = ex.cargar_modelo(oficial[1] / "mod" / "red_mlp_seed0.pt", serie, calendario)
    assert not con_datos.pronosticar(origen, 30, list(ev.CUANTILES)).equals(cargado.pronosticar(origen, 30, list(ev.CUANTILES)))


def test_contenido_del_pt_se_carga_con_weights_only_y_es_plano(oficial, corridas_reales):
    doc = torch.load(oficial[1] / "mod" / "red_mlp_seed1.pt", weights_only=True)
    assert set(doc) == {"state_dict", "config", "modelo", "semilla", "epocas", "fin", "rutas", "respaldo", "version_torch"}
    assert doc["semilla"] == 2027 and doc["fin"] == str(FIN_ENTRENAMIENTO) and doc["rutas"] == sorted(doc["respaldo"])
    assert {"media_log_escala", "desviacion_log_escala", "theta_ruta"} <= set(doc["state_dict"])
    assert json.loads(json.dumps(doc["config"])) == doc["config"]


def test_el_modelo_cargado_no_se_reentrena_y_rechaza_otras_rutas(oficial, serie, calendario):
    ruta = oficial[1] / "mod" / "red_mlp_seed0.pt"
    with pytest.raises(RuntimeError, match="no se reentrena"):
        ex.cargar_modelo(ruta, serie, calendario).ajustar(serie, calendario)
    with pytest.raises(ValueError, match="rutas"):
        ex.cargar_modelo(ruta, serie[serie["ruta_id"] != serie["ruta_id"].iloc[0]], calendario)


def test_cargar_un_modelo_no_mueve_el_generador_global(oficial, serie, calendario):
    torch.manual_seed(5)
    esperado = torch.rand(3)
    torch.manual_seed(5)
    ex.cargar_modelo(oficial[1] / "mod" / "red_mlp_seed0.pt", serie, calendario)
    assert torch.equal(torch.rand(3), esperado)


# ================================================================================================= 15. salida por consola

def test_el_avance_no_muestra_metricas_de_prueba(mesa, tmp_path, simulada, capsys, corridas_reales):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path))
    capsys.readouterr()
    ex.main(cfg)
    salida = capsys.readouterr().out
    avance = [x for x in salida.splitlines() if x.startswith("[red_")]
    assert len(avance) == 4 and all(
        re.fullmatch(r"\[red_\w+\] run_id \d+ semilla \d+: completada, época \d+/\d+, \d+ s", x) for x in avance)  # nada más
    assert not re.search(r"mase|mae|rmse|pinball|cobertura", salida, re.I)
    for valor in (corridas_reales[m]["metricas"]["TODAS"]["mase"] for m in ("red_mlp", "red_gru")):
        assert f"{valor:.3f}" not in salida
    assert "hereda" not in salida and "regularizacion:" not in salida  # run.py ya imprime la config


METRICA_O_DECIMAL = re.compile(r"mase|mae|rmse|pinball|cobertura|\d[.,]\d", re.I)


def test_el_aviso_y_el_error_de_summary_incompleto_no_muestran_metricas(mesa, tmp_path, simulada, capsys):
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, "experimento.run_ids=[0]"))
    capsys.readouterr()
    ex.main(cfg)
    salida = capsys.readouterr().out
    assert "faltan 2 semillas" in salida and not METRICA_O_DECIMAL.search(salida)
    with pytest.raises(ValueError, match="faltan 2") as error:
        ex.main(apply_overrides(cfg, ["experimento.solo_resumen=true"]))
    assert not METRICA_O_DECIMAL.search(str(error.value) + capsys.readouterr().out)


@pytest.mark.parametrize("casos", [{0}, {3, 8, 12, 20}])
def test_los_mensajes_de_fallidas_y_de_divergencia_no_muestran_metricas(mesa, tmp_path, simulada, diverge_en, capsys, casos):
    diverge_en({("red_mlp", k): "final" for k in casos})
    cfg = con_mejor_red(cfg_oficial(mesa, tmp_path, n=30))
    capsys.readouterr()
    with pytest.raises(ValueError, match="pregunta a Andrés") as error:
        ex.main(cfg)
    assert not METRICA_O_DECIMAL.search(str(error.value) + capsys.readouterr().out)


def test_el_avance_se_imprime_con_flush(mesa, tmp_path, simulada, monkeypatch):
    impresos = []
    monkeypatch.setattr("builtins.print", lambda *a, **k: impresos.append((a, k)))
    ex.main(con_mejor_red(cfg_oficial(mesa, tmp_path)))
    avance = [k for a, k in impresos if str(a[0]).startswith("[red_")]
    assert len(avance) == 4 and all(k.get("flush") for k in avance)
