"""AN-4: búsqueda de hiperparámetros de M1 (S1–S12 y C1–C3 de andres.md §3.4). Sin internet; todo en segundos.

La lógica de búsqueda y reevaluación se prueba con `evaluar_ensayo` simulado (monkeypatch); el entrenamiento real diminuto
solo donde hace falta: igualdad exacta, divergencia, fuga y `main`.
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import multiprocessing
import re
import socket
import time
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import pytest
import torch
from test_ventanas_m1 import calendario_juguete  # módulo de pruebas vecino (tests/ está en sys.path)

from src.comun.config import apply_overrides, load_config
from src.comun.results import load_json, save_json, to_jsonable
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import hpo as hp
from src.m1_demanda import perdidas
from src.m1_demanda import redes as rd

ROOT = Path(__file__).resolve().parents[1]
HPO = load_config(ROOT / "configs" / "m1" / "hpo.yaml")
DEMO = load_config(ROOT / "configs" / "m1" / "hpo_demo.yaml")
PARTICION = ev.construir_particion(HPO)
FIN_BUSQUEDA, FIN_ENTRENAMIENTO = PARTICION.fin_busqueda, PARTICION.fin_entrenamiento
CLAVES_COMUN = {"modelo.ventana", "modelo.dim_embedding", "modelo.unidades_decodificador", "regularizacion.dropout",
                "regularizacion.weight_decay", "entrenamiento.optimizador", "entrenamiento.lr", "perdida.familia"}
CLAVES_FAMILIA = {"modelo.tipo", "modelo.capas", "modelo.unidades"}
FAMILIAS = hp.FAMILIAS
TIEMPOS = ("tiempo_s", "tiempo_total_s")
MILLONESIMAS = 1_000_000
N_ENSAYOS, N_SEMILLAS = 2, 2  # de `diminuta`: 2 ensayos y un candidato con 2 semillas


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


@pytest.fixture(autouse=True)
def desde_la_raiz(monkeypatch):
    """Las rutas de datos de las configs son relativas a la raíz del repositorio."""
    monkeypatch.chdir(ROOT)


@pytest.fixture(scope="module")
def serie() -> pd.DataFrame:
    """Sintéticos desde 2021 (4 rutas, con días sin registro), tal como el arnés entrega la serie cruda."""
    s = pd.read_parquet(ROOT / "data" / "sintetico" / "m1" / "demanda_diaria.parquet")
    return s[(s["fecha"] >= date(2021, 1, 1)) & (s["fecha"] <= date(2023, 12, 31))].reset_index(drop=True)


@pytest.fixture(scope="module")
def calendario() -> pd.DataFrame:
    return calendario_juguete()


def diminuta(n_ensayos: int = 2, familias: tuple[str, ...] = ("mlp",), *overrides: str) -> dict:
    """Config de `hpo.yaml` con red diminuta, 2 épocas y un espacio de un solo valor en lo que no interesa variar."""
    cfg = apply_overrides(HPO, ["entrenamiento.max_epocas=2", "entrenamiento.paciencia=1", "entrenamiento.tam_lote=512",
                                f"busqueda.n_ensayos={n_ensayos}", "busqueda.top_reevaluar=1",
                                "busqueda.semillas_reevaluar=2", f"busqueda.familias=[{', '.join(familias)}]", *overrides])
    espacio = cfg["busqueda"]["espacio"]
    espacio["comun"]["modelo.ventana"]["valores"] = [14]
    espacio["comun"]["modelo.unidades_decodificador"]["valores"] = [8]
    for familia in ("mlp", "secuencial"):
        espacio[familia]["modelo.unidades"]["valores"] = [4]
        espacio[familia]["modelo.capas"]["valores"] = [1]
    return cfg


def sin_tiempos(obj):
    """Quita los tiempos (lo único que puede variar entre dos corridas iguales)."""
    if isinstance(obj, dict):
        return {k: sin_tiempos(v) for k, v in obj.items() if k not in TIEMPOS}
    if isinstance(obj, list):
        return [sin_tiempos(v) for v in obj]
    return obj


def params_mlp(dropout: float = 0.1, optimizador: str = "adam", lr: float = 1e-3) -> dict:
    """Parámetros completos y válidos de un ensayo de la MLP (claves de `base.yaml`)."""
    return {"modelo.ventana": 14, "modelo.dim_embedding": 2, "modelo.unidades_decodificador": 8,
            "regularizacion.dropout": dropout, "regularizacion.weight_decay": 1e-4, "entrenamiento.optimizador": optimizador,
            "entrenamiento.lr": lr, "perdida.familia": "binomial_negativa", "modelo.tipo": "mlp", "modelo.capas": 1,
            "modelo.unidades": 4}


def salida_falsa(valor: float, mejor_epoca: int = 7) -> dict:
    """Lo que devuelve `evaluar_ensayo`, sin entrenar."""
    return {"valor": valor, "metricas": {"TODAS": {"mase": valor, "mase_12m": valor}, "por_ruta": {}},
            "mejor_epoca": mejor_epoca, "epoca_parada": mejor_epoca + 15, "n_parametros": 100, "tiempo_s": 0.01}


def ensayo_falso(numero: int, valor: float, dropout: float) -> dict:
    return {"numero": numero, "params": params_mlp(dropout), "estado": "completado", **salida_falsa(valor)}


def mensaje_real(provocar) -> str:
    """Mensaje del ValueError que lanza de verdad `provocar()`."""
    with pytest.raises(ValueError) as error:
        provocar()
    return str(error.value)


# ================================================================================================= 1. configuración

def test_hpo_yaml_trae_el_presupuesto_y_el_espacio_de_la_spec():
    b = HPO["busqueda"]
    assert (b["familias"], b["n_ensayos"], b["semilla_sampler"], b["top_reevaluar"], b["semillas_reevaluar"],
            b["objetivo"]) == (["mlp", "secuencial"], 25, 2026, 3, 5, "mase")
    assert HPO["entrenamiento"]["epocas"] is None and HPO["salida"]["carpeta"] == "results/data/m1"
    comun = b["espacio"]["comun"]
    assert set(comun) == CLAVES_COMUN
    assert comun["modelo.ventana"]["valores"] == [14, 28, 56]
    assert comun["modelo.dim_embedding"]["valores"] == [2, 3, 4]
    assert comun["modelo.unidades_decodificador"]["valores"] == [16, 32, 64]
    assert (comun["regularizacion.dropout"]["min"], comun["regularizacion.dropout"]["max"]) == (0.0, 0.3)
    assert (comun["regularizacion.weight_decay"]["min"], comun["regularizacion.weight_decay"]["max"]) == (1e-6, 1e-2)
    assert comun["regularizacion.weight_decay"]["log"] is True
    assert comun["entrenamiento.optimizador"]["valores"] == ["adam", "sgd"]
    assert comun["perdida.familia"]["valores"] == ["binomial_negativa", "poisson"]
    lr = comun["entrenamiento.lr"]
    assert lr["tipo"] == "condicional" and lr["segun"] == "entrenamiento.optimizador"
    assert (lr["casos"]["adam"]["min"], lr["casos"]["adam"]["max"]) == (1e-4, 3e-3)
    assert (lr["casos"]["sgd"]["min"], lr["casos"]["sgd"]["max"]) == (1e-3, 1e-1)
    assert lr["casos"]["adam"]["log"] is True and lr["casos"]["sgd"]["log"] is True
    mlp, secuencial = b["espacio"]["mlp"], b["espacio"]["secuencial"]
    assert mlp["modelo.tipo"] == {"tipo": "fijo", "valor": "mlp"}
    assert mlp["modelo.capas"]["valores"] == [1, 2, 3] and mlp["modelo.unidades"]["valores"] == [16, 32, 64, 128]
    assert secuencial["modelo.tipo"]["valores"] == ["gru", "lstm"]
    assert secuencial["modelo.capas"]["valores"] == [1, 2] and secuencial["modelo.unidades"]["valores"] == [16, 32, 64]


def test_hpo_yaml_fija_lo_que_no_se_busca():
    assert (HPO["perdida"]["peso_cuantiles"], HPO["entrenamiento"]["tam_lote"], HPO["entrenamiento"]["max_epocas"],
            HPO["entrenamiento"]["paciencia"], HPO["entrenamiento"]["recorte_gradiente"],
            HPO["modelo"]["k_inicial_maximo"], HPO["hilos"], HPO["device"]) == (1.0, 64, 200, 15, 1.0, 1000, 1, "cpu")


def test_la_demo_es_pequena_y_va_a_otra_carpeta():
    b = DEMO["busqueda"]
    assert (b["n_ensayos"], b["top_reevaluar"], b["semillas_reevaluar"]) == (2, 1, 2)
    assert DEMO["entrenamiento"]["max_epocas"] == 3 and DEMO["salida"]["carpeta"] == "results/data/m1_demo"
    assert max(b["espacio"]["mlp"]["modelo.unidades"]["valores"]) <= 16
    assert max(b["espacio"]["secuencial"]["modelo.unidades"]["valores"]) <= 16
    hp.validar_busqueda(DEMO)


def test_validar_busqueda_acepta_la_config_oficial():
    hp.validar_busqueda(HPO)


@pytest.mark.parametrize("quitar", ["espacio", "comun", "mlp"])
def test_si_falta_el_espacio_es_un_valueerror_util_y_no_un_keyerror(quitar):
    cfg = copy.deepcopy(HPO)
    if quitar == "espacio":
        del cfg["busqueda"]["espacio"]
    else:
        del cfg["busqueda"]["espacio"][quitar]
    with pytest.raises(ValueError, match="Falta busqueda.espacio"):
        hp.validar_busqueda(cfg)
    with pytest.raises(ValueError, match="Falta busqueda.espacio"):
        hp.espacio_de_familia(cfg, "mlp")


@pytest.mark.parametrize("clave", ["entrenamiento.max_epocas", "entrenamiento.epocas", "datos.diaria", "semillas.base_seed",
                                   "hilos", "device", "modelo.k_inicial_maximo", "perdida.peso_cuantiles",
                                   "entrenamiento.tam_lote", "regularizacion.no_existe"])
def test_el_espacio_solo_admite_las_claves_de_s6(clave):
    cfg = copy.deepcopy(HPO)
    cfg["busqueda"]["espacio"]["comun"][clave] = {"tipo": "fijo", "valor": 1}
    with pytest.raises(ValueError, match=clave):
        hp.espacio_de_familia(cfg, "mlp")
    with pytest.raises(ValueError, match="S6"):
        hp.validar_busqueda(cfg)


def test_validar_busqueda_exige_los_cuantiles_del_contrato():
    with pytest.raises(ValueError, match="cuantiles"):
        hp.validar_busqueda(apply_overrides(HPO, ["cuantiles=[0.5, 0.75, 0.9, 0.99]"]))


@pytest.mark.parametrize("cambio, mensaje", [
    (["busqueda.familias=[mlp, mlp]"], "repet"),
    (["busqueda.familias=[mlp, lstm]"], "lstm"),
    (["busqueda.familias=[]"], "familias"),
    (["busqueda.n_ensayos=0"], "n_ensayos"),
    (["busqueda.n_ensayos=2.5"], "n_ensayos"),
    (["busqueda.top_reevaluar=0"], "top_reevaluar"),
    (["busqueda.semillas_reevaluar=0"], "semillas_reevaluar"),
    (["busqueda.semilla_sampler=-1"], "semilla_sampler"),
    (["busqueda.objetivo=pinball"], "objetivo"),
    (["entrenamiento.epocas=5"], "epocas"),
])
def test_validar_busqueda_rechaza_lo_invalido_con_un_mensaje_claro(cambio, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        hp.validar_busqueda(apply_overrides(HPO, cambio))


def test_espacio_clave_repetida_desconocida_o_tipo_desconocido_fallan_antes_de_empezar():
    repetida = copy.deepcopy(HPO)
    repetida["busqueda"]["espacio"]["mlp"]["modelo.ventana"] = {"tipo": "categorico", "valores": [14]}
    with pytest.raises(ValueError, match="modelo.ventana.*repetida|repetida.*modelo.ventana"):
        hp.espacio_de_familia(repetida, "mlp")
    desconocida = copy.deepcopy(HPO)
    desconocida["busqueda"]["espacio"]["comun"]["modelo.no_existe"] = {"tipo": "fijo", "valor": 1}
    with pytest.raises(ValueError, match="modelo.no_existe"):
        hp.espacio_de_familia(desconocida, "secuencial")
    tipo = copy.deepcopy(HPO)
    tipo["busqueda"]["espacio"]["comun"]["modelo.ventana"]["tipo"] = "entero"
    with pytest.raises(ValueError, match="entero"):
        hp.espacio_de_familia(tipo, "mlp")
    with pytest.raises(ValueError, match="gru"):
        hp.espacio_de_familia(HPO, "gru")


def test_condicional_sin_dependencia_valida_falla_y_se_sugiere_despues_de_su_clave():
    malo = copy.deepcopy(HPO)
    malo["busqueda"]["espacio"]["comun"]["entrenamiento.lr"]["segun"] = "regularizacion.no_esta"
    with pytest.raises(ValueError, match="regularizacion.no_esta"):
        hp.espacio_de_familia(malo, "mlp")
    claves = list(hp.espacio_de_familia(HPO, "mlp"))
    assert claves.index("entrenamiento.lr") == claves.index("entrenamiento.optimizador") + 1
    assert set(claves) == CLAVES_COMUN | CLAVES_FAMILIA


# ================================================================================================= 2. sugerir

RANGOS_LR = {"adam": (1e-4, 3e-3), "sgd": (1e-3, 1e-1)}


def muestrear(familia: str, n: int = 80, semilla: int = 0) -> tuple[list[dict], optuna.Study]:
    """`n` ensayos de muestreo aleatorio con un objetivo simulado: solo mira qué sugiere `sugerir`."""
    espacio = hp.espacio_de_familia(HPO, familia)
    estudio = optuna.create_study(sampler=optuna.samplers.RandomSampler(seed=semilla))
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    vistos: list[dict] = []

    def objetivo(trial) -> float:
        vistos.append(hp.sugerir(trial, espacio))
        return 0.0

    estudio.optimize(objetivo, n_trials=n)
    return vistos, estudio


@pytest.mark.parametrize("familia", ["mlp", "secuencial"])
def test_sugerir_trae_exactamente_las_claves_de_la_familia_y_respeta_los_rangos(familia):
    vistos, _ = muestrear(familia)
    for p in vistos:
        assert set(p) == CLAVES_COMUN | CLAVES_FAMILIA
        assert p["modelo.ventana"] in (14, 28, 56) and p["modelo.dim_embedding"] in (2, 3, 4)
        assert p["modelo.unidades_decodificador"] in (16, 32, 64)
        assert 0.0 <= p["regularizacion.dropout"] <= 0.3 and 1e-6 <= p["regularizacion.weight_decay"] <= 1e-2
        assert p["perdida.familia"] in ("binomial_negativa", "poisson")
        bajo, alto = RANGOS_LR[p["entrenamiento.optimizador"]]
        assert bajo <= p["entrenamiento.lr"] <= alto
        if familia == "mlp":
            assert p["modelo.tipo"] == "mlp" and p["modelo.capas"] in (1, 2, 3) and p["modelo.unidades"] in (16, 32, 64, 128)
        else:
            assert p["modelo.tipo"] in ("gru", "lstm") and p["modelo.capas"] in (1, 2)
            assert p["modelo.unidades"] in (16, 32, 64)
    assert {p["entrenamiento.optimizador"] for p in vistos} == {"adam", "sgd"}  # el muestreo cubre las dos ramas
    assert {p["modelo.tipo"] for p in vistos} == ({"mlp"} if familia == "mlp" else {"gru", "lstm"})


def test_el_lr_condicional_usa_un_nombre_interno_por_optimizador_y_nunca_mezcla_rangos():
    """Con TPE (no solo al azar): el lr de Adam y el de SGD son parámetros distintos para Optuna."""
    espacio = hp.espacio_de_familia(HPO, "mlp")
    estudio = hp.crear_estudio(2026)
    vistos: list[dict] = []

    def objetivo(trial) -> float:
        vistos.append(hp.sugerir(trial, espacio))
        return float(vistos[-1]["modelo.unidades"]) + vistos[-1]["entrenamiento.lr"]  # algo que dependa de los params

    estudio.optimize(objetivo, n_trials=30, n_jobs=1)
    for trial, p in zip(estudio.trials, vistos):
        optimizador = p["entrenamiento.optimizador"]
        assert "entrenamiento.lr" not in trial.params
        assert f"entrenamiento.lr[{optimizador}]" in trial.params
        otro = "sgd" if optimizador == "adam" else "adam"
        assert f"entrenamiento.lr[{otro}]" not in trial.params
        assert trial.params[f"entrenamiento.lr[{optimizador}]"] == p["entrenamiento.lr"]
        bajo, alto = RANGOS_LR[optimizador]
        assert bajo <= p["entrenamiento.lr"] <= alto


@pytest.mark.parametrize("optimizador, lr", [("adam", 2e-3), ("sgd", 0.05)])
def test_sugerir_con_fixed_trial(optimizador, lr):
    fijos = {"modelo.ventana": 28, "modelo.dim_embedding": 3, "modelo.unidades_decodificador": 32,
             "regularizacion.dropout": 0.1, "regularizacion.weight_decay": 1e-4, "entrenamiento.optimizador": optimizador,
             f"entrenamiento.lr[{optimizador}]": lr, "perdida.familia": "poisson", "modelo.capas": 2,
             "modelo.unidades": 64}
    p = hp.sugerir(optuna.trial.FixedTrial(fijos), hp.espacio_de_familia(HPO, "mlp"))
    assert p["entrenamiento.lr"] == lr and p["entrenamiento.optimizador"] == optimizador and p["modelo.tipo"] == "mlp"
    assert p["modelo.capas"] == 2 and p["perdida.familia"] == "poisson"


def test_sugerir_con_un_condicional_antes_de_su_clave_falla_con_mensaje():
    espacio = hp.espacio_de_familia(HPO, "mlp")
    desordenado = {"entrenamiento.lr": espacio["entrenamiento.lr"], **espacio}
    with pytest.raises(ValueError, match="entrenamiento.optimizador"):
        hp.sugerir(optuna.trial.FixedTrial({}), desordenado)


def test_el_condicional_con_un_caso_que_falta_falla():
    espacio = hp.espacio_de_familia(HPO, "mlp")
    espacio["entrenamiento.lr"] = {**espacio["entrenamiento.lr"], "casos": {"adam": espacio["entrenamiento.lr"]["casos"]["adam"]}}
    fijos = {"modelo.ventana": 14, "modelo.dim_embedding": 2, "modelo.unidades_decodificador": 16,
             "regularizacion.dropout": 0.1, "regularizacion.weight_decay": 1e-4, "entrenamiento.optimizador": "sgd"}
    with pytest.raises(ValueError, match="sgd"):
        hp.sugerir(optuna.trial.FixedTrial(fijos), espacio)


# ================================================================================================= 3. cfg_del_ensayo

def test_cfg_del_ensayo_cambia_solo_las_claves_del_ensayo_y_valida():
    params = params_mlp(dropout=0.2, optimizador="sgd", lr=0.01)
    cfg = hp.cfg_del_ensayo(HPO, params)
    assert cfg["regularizacion"]["dropout"] == 0.2 and cfg["entrenamiento"]["lr"] == 0.01
    assert cfg["modelo"]["ventana"] == 14 and cfg["entrenamiento"]["optimizador"] == "sgd"

    def aplanar(d, prefijo=""):
        for k, v in d.items():
            if isinstance(v, dict):
                yield from aplanar(v, f"{prefijo}{k}.")
            else:
                yield f"{prefijo}{k}", v

    antes, despues = dict(aplanar(HPO)), dict(aplanar(cfg))
    cambiadas = {k for k in antes if antes[k] != despues[k]}
    assert cambiadas <= set(params) and set(antes) == set(despues)
    assert HPO["regularizacion"]["dropout"] == 0.1  # la base no se muta
    rd.validar_config(cfg)


def test_cfg_del_ensayo_con_clave_inexistente_falla_y_no_la_ignora():
    with pytest.raises(ValueError, match="modelo.no_existe"):
        hp.cfg_del_ensayo(HPO, {**params_mlp(), "modelo.no_existe": 3})


def test_cfg_del_ensayo_valida_los_valores():
    with pytest.raises(ValueError, match="dropout"):
        hp.cfg_del_ensayo(HPO, params_mlp(dropout=1.5))


def test_overrides_de_ida_y_vuelta_reproducen_exactamente_los_params():
    params = {**params_mlp(dropout=0.123456789012345, lr=3.1622776601683795e-05), "regularizacion.weight_decay": 1e-6,
              "modelo.ventana": 56, "perdida.familia": "poisson", "entrenamiento.optimizador": "sgd"}
    overrides = hp.a_overrides(params)
    assert all(isinstance(o, str) and "=" in o for o in overrides) and len(overrides) == len(params)
    cfg = apply_overrides(HPO, overrides)
    for clave, valor in params.items():
        nodo = cfg
        for parte in clave.split("."):
            nodo = nodo[parte]
        assert nodo == valor and type(nodo) is type(valor), clave
    assert "regularizacion.weight_decay=1e-06" in overrides  # notación científica, tal como la lee YAML 1.2


# ================================================================================================= 4. muestreo reproducible

def secuencia_de_params(semilla: int, n: int = 12) -> list[dict]:
    espacio = hp.espacio_de_familia(HPO, "secuencial")
    estudio = hp.crear_estudio(semilla)
    vistos: list[dict] = []

    def objetivo(trial) -> float:
        vistos.append(hp.sugerir(trial, espacio))
        return float(len(vistos) % 5)

    estudio.optimize(objetivo, n_trials=n, n_jobs=1)
    return vistos


def test_mismo_semilla_del_sampler_mismos_params_en_el_mismo_orden():
    a, b = secuencia_de_params(2026), secuencia_de_params(2026)
    assert a == b and [list(p) for p in a] == [list(p) for p in b]
    assert secuencia_de_params(2027) != a


def test_el_estudio_es_tpe_en_memoria_y_sin_podado():
    estudio = hp.crear_estudio(7)
    assert isinstance(estudio.sampler, optuna.samplers.TPESampler)
    # el defecto de Optuna es MedianPruner: NopPruner deja explícito que no se poda (S1) y evita que se active si alguien
    # agregara `trial.report` (sin report el MedianPruner nunca podaría)
    assert isinstance(estudio.pruner, optuna.pruners.NopPruner)
    assert estudio.direction == optuna.study.StudyDirection.MINIMIZE
    assert isinstance(estudio._storage, optuna.storages._in_memory.InMemoryStorage)


def test_los_ensayos_corren_con_n_jobs_1(monkeypatch, serie):
    """S1: `optimize` se llama con n_jobs=1 y los n_ensayos de la config (espía sobre `Study.optimize`)."""
    llamadas = []
    original = optuna.Study.optimize

    def espia(self, func, n_trials=None, **kwargs):
        llamadas.append({"n_trials": n_trials, **kwargs})
        return original(self, func, n_trials=n_trials, **kwargs)

    monkeypatch.setattr(optuna.Study, "optimize", espia)
    monkeypatch.setattr(hp, "evaluar_ensayo", lambda *a, **k: salida_falsa(1.0))
    hp.correr_ensayos(diminuta(3), "mlp", serie, None, PARTICION)
    assert len(llamadas) == 1 and llamadas[0]["n_jobs"] == 1 and llamadas[0]["n_trials"] == 3


def test_info_del_sampler_lee_los_valores_efectivos_de_optuna():
    estudio = hp.crear_estudio(2026)
    info = hp.info_sampler(estudio, 2026)
    assert info["nombre"] == "TPESampler" and info["semilla"] == 2026 and info["pruner"] == "NopPruner"
    assert info["version_optuna"] == optuna.__version__
    # literales a propósito: si Optuna (fijado en requirements.txt) cambia su defecto o su TPE, esta prueba debe avisar
    assert optuna.__version__ == "5.1.0"
    assert info["n_ensayos_arranque"] == 10
    assert info["multivariate"] is True  # un objetivo y multivariate=None


# ================================================================================================= 5. evaluar_ensayo

def test_evaluar_ensayo_valor_es_la_mase_de_todas_y_es_reproducible(serie, calendario):
    cfg = hp.cfg_del_ensayo(diminuta(), params_mlp())
    a = hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2026)
    b = hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2026)
    assert sin_tiempos(a) == sin_tiempos(b)
    assert a["valor"] == a["metricas"]["TODAS"]["mase"] and math.isfinite(a["valor"])
    assert set(a) == {"valor", "metricas", "mejor_epoca", "epoca_parada", "n_parametros", "tiempo_s"}
    esperadas = {"mae", "rmse", "mase", "mase_12m", *(f"{m}_q{q}" for m in ("pinball", "cobertura")
                                                       for q in ("0.5", "0.75", "0.9", "0.95"))}
    assert esperadas <= set(a["metricas"]["TODAS"])
    assert len(a["metricas"]["por_ruta"]) == 4 and all(esperadas <= set(m) for m in a["metricas"]["por_ruta"].values())
    assert 1 <= a["mejor_epoca"] <= a["epoca_parada"] <= 2 and a["tiempo_s"] > 0
    assert a["n_parametros"] == rd.parametros_teoricos(cfg["modelo"], 4)
    json.dumps(a, allow_nan=False)


def test_evaluar_ensayo_coincide_con_recalcular_a_mano_con_escala_de_busqueda_y_origenes_de_validacion(serie, calendario):
    """Independiente de `evaluar_ensayo`: curva → red nueva → arnés en los 9 orígenes de validación → MASE con
    `fin_escala = fin_busqueda`. Una escala hasta `fin_entrenamiento` o los orígenes de prueba darían otro valor (o un error)."""
    cfg = hp.cfg_del_ensayo(diminuta(), params_mlp())
    curva = rd.curva_de_aprendizaje(cfg, serie, calendario, PARTICION, 2026)
    red = rd.fabrica_red(cfg, FIN_BUSQUEDA, curva["mejor_epoca"], 2026)
    pred = ev.evaluar_origen_rodante(red, serie, calendario, PARTICION.origenes_validacion, PARTICION.horizonte,
                                     cfg["cuantiles"], particion=PARTICION)
    tabla = ev.metricas(pred, serie, PARTICION, fin_escala=FIN_BUSQUEDA)
    total = tabla[(tabla["agrupacion"] == ev.TOTAL) & (tabla["ruta_id"] == ev.TODAS) & (tabla["metrica"] == "mase")]
    esperado = float(total["valor"].iloc[0])
    assert hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2026)["valor"] == esperado


def test_evaluar_ensayo_otra_semilla_cambia_el_resultado(serie, calendario):
    cfg = hp.cfg_del_ensayo(diminuta(), params_mlp())
    a = hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2026)
    b = hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2027)
    assert a["valor"] != b["valor"]


def test_evaluar_ensayo_con_valor_no_finito_es_una_divergencia(serie, calendario, monkeypatch):
    monkeypatch.setattr(rd, "evaluar_en_validacion",
                        lambda *a, **k: {"TODAS": {"mase": math.nan}, "por_ruta": {}})
    cfg = hp.cfg_del_ensayo(diminuta(), params_mlp())
    with pytest.raises(ValueError) as error:
        hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2026)
    assert hp.es_divergencia(error.value)


# ================================================================================================= 6. divergencia (S7)

def test_es_divergencia_reconoce_la_via_de_la_perdida():
    """`perdida_total` con NaN en μ, k o los cuantiles: los mensajes reales de `perdidas`."""
    nan, uno = torch.full((2, 30), math.nan), torch.ones(2, 30)
    base = {"mu": uno, "k": torch.ones(2), "cuantiles": torch.ones(2, 30, 4)}
    y, escala = torch.ones(2, 30), torch.ones(2)
    casos = [("binomial_negativa", {**base, "mu": nan}), ("binomial_negativa", {**base, "k": torch.full((2,), math.nan)}),
             ("poisson", {**base, "mu": nan}), ("poisson", {**base, "cuantiles": torch.full((2, 30, 4), math.nan)})]
    for familia, salida in casos:
        mensaje = mensaje_real(lambda: rd.perdida_total(salida, y, escala, familia, list(ev.CUANTILES), 1.0))
        assert hp.es_divergencia(ValueError(mensaje)), mensaje


def test_es_divergencia_reconoce_la_via_de_la_parada_temprana():
    mensaje = mensaje_real(lambda: rd.ParadaTemprana(3).debe_parar_tras(math.nan))
    assert hp.es_divergencia(ValueError(mensaje)), mensaje


def test_es_divergencia_reconoce_la_via_del_arnes():
    pred = pd.DataFrame({"punto": [1.0, math.nan], "q0.5": [1.0, 1.0], "q0.75": [2.0, 2.0], "q0.9": [3.0, 3.0],
                         "q0.95": [4.0, 4.0]})
    mensaje = mensaje_real(lambda: ev._exigir_pronosticos_validos(pred))
    assert hp.es_divergencia(ValueError(mensaje)), mensaje


def test_un_valueerror_por_datos_o_por_config_no_es_divergencia():
    """`y` no finita, datos negativos o config inválida detienen la búsqueda: no son un ensayo malo."""
    infinita = torch.full((2, 30), math.inf)
    por_y = mensaje_real(lambda: rd.perdida_total(
        {"mu": torch.ones(2, 30), "k": torch.ones(2), "cuantiles": torch.ones(2, 30, 4)}, infinita, torch.ones(2),
        "poisson", list(ev.CUANTILES), 1.0))
    assert "y tiene valores no finitos" in por_y and not hp.es_divergencia(ValueError(por_y))
    por_config = mensaje_real(lambda: rd.validar_config(apply_overrides(HPO, ["regularizacion.dropout=2"])))
    assert not hp.es_divergencia(ValueError(por_config))
    for mensaje in ("La serie tiene pasajeros negativos o infinitos: corrige la serie", "falta la clave modelo.ventana",
                    "tasa debe ser positiva en los días observados; use tasa_positiva(z)"):
        assert not hp.es_divergencia(ValueError(mensaje))
    assert not hp.es_divergencia(KeyError("x")) and not hp.es_divergencia(RuntimeError("no es finita"))


def test_un_lr_enorme_diverge_de_verdad_y_se_reconoce(serie, calendario):
    cfg = hp.cfg_del_ensayo(diminuta(), params_mlp(lr=1e30))
    with pytest.raises(ValueError) as error:
        hp.evaluar_ensayo(cfg, serie, calendario, PARTICION, 2026)
    assert hp.es_divergencia(error.value), str(error.value)


def falso_con_fallo(fallan: set[int], monkeypatch) -> list[dict]:
    """`evaluar_ensayo` simulado: el ensayo cuyo dropout (en millonésimas) está en `fallan` diverge; los demás valen 1 + dropout."""
    llamadas: list[dict] = []

    def falso(cfg, serie, calendario, particion, semilla):
        llamadas.append({"dropout": cfg["regularizacion"]["dropout"], "semilla": semilla})
        if round(cfg["regularizacion"]["dropout"] * MILLONESIMAS) in fallan:
            raise ValueError("La pérdida de validación no es finita (nan) en la época 1: baja el lr")
        return salida_falsa(1.0 + cfg["regularizacion"]["dropout"])

    monkeypatch.setattr(hp, "evaluar_ensayo", falso)
    return llamadas


def test_un_ensayo_fallido_se_registra_cuenta_y_no_puede_ser_el_mejor(monkeypatch):
    """Falla el ensayo de menor dropout (el que sería el mejor): queda `fallido`, cuenta y la ganadora es otra."""
    cfg = diminuta(6)
    espacio = hp.espacio_de_familia(cfg, "mlp")
    dropouts = []
    estudio = hp.crear_estudio(cfg["busqueda"]["semilla_sampler"])
    estudio.optimize(lambda t: dropouts.append(hp.sugerir(t, espacio)["regularizacion.dropout"]) or 0.0, n_trials=6)
    # la simulación identifica el ensayo por su dropout en millonésimas: deben ser distintos
    millonesimas = [round(d * MILLONESIMAS) for d in dropouts]
    assert len(set(millonesimas)) == 6
    peor_a_mejor = sorted(range(6), key=lambda i: dropouts[i])
    falla = {millonesimas[peor_a_mejor[0]]}
    falso_con_fallo(falla, monkeypatch)
    fam = hp.buscar_familia(cfg, "mlp", None, None, PARTICION)
    por_numero = {e["numero"]: e for e in fam["ensayos"]}
    fallido = por_numero[peor_a_mejor[0]]
    assert fallido["estado"] == "fallido" and fallido["valor"] is None and "no es finita" in fallido["mensaje"]
    assert fallido["params"]["regularizacion.dropout"] == dropouts[peor_a_mejor[0]] and fallido["tiempo_s"] >= 0
    assert [e["estado"] for e in fam["ensayos"]].count("fallido") == 1
    assert fam["presupuesto"]["n_configuraciones"] == 6
    assert fam["ganadora"]["numero"] != peor_a_mejor[0]
    assert fam["top3_reevaluacion"][0]["numero"] == peor_a_mejor[1]
    json.dumps(to_jsonable(fam), allow_nan=False)


def test_todos_los_ensayos_fallidos_es_un_error_claro(monkeypatch):
    cfg = diminuta(3)

    def siempre_falla(*a, **k):
        raise ValueError("La pérdida de validación no es finita (nan) en la época 1: baja el lr")

    monkeypatch.setattr(hp, "evaluar_ensayo", siempre_falla)
    with pytest.raises(ValueError, match="fallaron"):
        hp.buscar_familia(cfg, "mlp", None, None, PARTICION)


def test_un_error_que_no_es_divergencia_detiene_la_busqueda(monkeypatch):
    cfg = diminuta(3)
    llamadas = []

    def por_datos(*a, **k):
        llamadas.append(1)
        raise ValueError("La serie tiene pasajeros negativos o infinitos: corrige la serie")

    monkeypatch.setattr(hp, "evaluar_ensayo", por_datos)
    with pytest.raises(ValueError, match="pasajeros negativos"):
        hp.buscar_familia(cfg, "mlp", None, None, PARTICION)
    assert len(llamadas) == 1


def test_un_error_de_config_en_un_ensayo_no_se_oculta_como_fallido(monkeypatch):
    """`sugerir` y `cfg_del_ensayo` están fuera del try: una clave mal escrita en el espacio detiene la búsqueda."""
    cfg = diminuta(2)
    cfg["busqueda"]["espacio"]["mlp"]["modelo.capas"] = {"tipo": "categorico", "valores": [0]}  # capas >= 1
    monkeypatch.setattr(hp, "evaluar_ensayo", lambda *a, **k: salida_falsa(1.0))
    with pytest.raises(ValueError, match="capas"):
        hp.buscar_familia(cfg, "mlp", None, None, PARTICION)


# ================================================================================================= 7. reevaluación (S5, C1)

def fabricar_tabla(monkeypatch, tabla: dict[tuple[int, int], float | None]) -> list[tuple[int, int]]:
    """`evaluar_ensayo` simulado: valor = tabla[(dropout en centésimas, semilla)]; None = diverge."""
    corridas: list[tuple[int, int]] = []

    def falso(cfg, serie, calendario, particion, semilla):
        clave = (round(cfg["regularizacion"]["dropout"] * 100), semilla)
        corridas.append(clave)
        valor = tabla[clave]
        if valor is None:
            raise ValueError("El pronóstico tiene valores no finitos (NaN o infinito)")
        return salida_falsa(valor, mejor_epoca=clave[1] - 2026 + 5)

    monkeypatch.setattr(hp, "evaluar_ensayo", falso)
    return corridas


def test_la_ganadora_es_la_de_menor_media_no_la_del_mejor_ensayo_individual(monkeypatch):
    """A: mejor ensayo (1,00) pero inestable (media 1,20); B: 1,05 estable (media 1,05). Gana B."""
    cfg = diminuta(2, ("mlp",), "busqueda.top_reevaluar=2", "busqueda.semillas_reevaluar=3")
    ensayos = [ensayo_falso(0, 1.00, 0.11), ensayo_falso(1, 1.05, 0.22)]
    corridas = fabricar_tabla(monkeypatch, {(11, 2026): 1.00, (11, 2027): 1.30, (11, 2028): 1.30,
                                            (22, 2026): 1.05, (22, 2027): 1.05, (22, 2028): 1.05})
    candidatos = hp.reevaluar_mejores(cfg, ensayos, None, None, PARTICION)
    assert [c["numero"] for c in candidatos] == [0, 1]
    assert corridas == [(11, 2026), (11, 2027), (11, 2028), (22, 2026), (22, 2027), (22, 2028)]
    a, b = candidatos
    assert a["mase_media"] == pytest.approx(1.2) and b["mase_media"] == pytest.approx(1.05)
    assert a["desviacion"] == pytest.approx(np.std([1.0, 1.3, 1.3], ddof=1)) and b["desviacion"] == pytest.approx(0.0)
    assert (a["mejor"], a["peor"]) == (1.0, 1.3) and a["mejores_epocas"] == [5, 6, 7]
    # informa del sesgo de selección (la media de 3 incluye la semilla que eligió el top); no elige
    assert a["media_sin_run_id_0"] == pytest.approx(1.3) and b["media_sin_run_id_0"] == pytest.approx(1.05)
    assert [s["run_id"] for s in a["semillas"]] == [0, 1, 2] and [s["semilla"] for s in a["semillas"]] == [2026, 2027, 2028]
    assert set(a["semillas"][0]) == {"run_id", "semilla", "valor", "mejor_epoca", "epoca_parada", "n_parametros", "tiempo_s",
                                     "metricas"}
    ganadora = hp.elegir_ganadora(cfg, candidatos, ensayos)
    assert ganadora["numero"] == 1 and ganadora["mase_media"] == pytest.approx(1.05)
    assert set(ganadora) == {"numero", "params", "overrides", "mase_media", "desviacion", "regla_epocas"}
    assert ganadora["params"] == ensayos[1]["params"]
    assert "mejor_epoca" in ganadora["regla_epocas"] and "fin_busqueda" in ganadora["regla_epocas"]
    assert "fin_entrenamiento" in ganadora["regla_epocas"] and "D1" in ganadora["regla_epocas"]  # la red nueva de AN-5
    assert "media_sin_run_id_0" in hp.NOTA and "cuatro" in hp.NOTA  # sesgo de selección: cuatro elecciones, mismos 9 orígenes
    assert apply_overrides(HPO, ganadora["overrides"])["regularizacion"]["dropout"] == 0.22


def test_las_semillas_de_reevaluacion_son_base_seed_mas_run_id(monkeypatch):
    cfg = diminuta(1, ("mlp",), "busqueda.semillas_reevaluar=4", "semillas.base_seed=100")
    corridas = fabricar_tabla(monkeypatch, {(11, 100 + i): 1.0 for i in range(4)})
    hp.reevaluar_mejores(cfg, [ensayo_falso(0, 1.0, 0.11)], None, None, PARTICION)
    assert corridas == [(11, 100), (11, 101), (11, 102), (11, 103)]


def test_si_run_id_0_no_reproduce_el_valor_del_ensayo_es_un_error(monkeypatch):
    cfg = diminuta(1)
    fabricar_tabla(monkeypatch, {(11, 2026): 1.0000001, (11, 2027): 1.0})
    with pytest.raises(ValueError, match="reproduc"):
        hp.reevaluar_mejores(cfg, [ensayo_falso(0, 1.0, 0.11)], None, None, PARTICION)


def test_si_run_id_0_diverge_al_reentrenar_tambien_es_un_error_de_reproducibilidad(monkeypatch):
    cfg = diminuta(1)
    fabricar_tabla(monkeypatch, {(11, 2026): None, (11, 2027): 1.0})
    with pytest.raises(ValueError, match="reproduc"):
        hp.reevaluar_mejores(cfg, [ensayo_falso(0, 1.0, 0.11)], None, None, PARTICION)


def test_un_candidato_con_una_semilla_fallida_se_registra_y_no_puede_ganar(monkeypatch):
    """A tendría la mejor media entre las semillas que sí corren, pero una diverge: no gana."""
    cfg = diminuta(2, ("mlp",), "busqueda.top_reevaluar=2", "busqueda.semillas_reevaluar=3")
    ensayos = [ensayo_falso(0, 1.00, 0.11), ensayo_falso(1, 1.05, 0.22)]
    fabricar_tabla(monkeypatch, {(11, 2026): 1.00, (11, 2027): None, (11, 2028): 1.00,
                                 (22, 2026): 1.05, (22, 2027): 1.10, (22, 2028): 1.20})
    candidatos = hp.reevaluar_mejores(cfg, ensayos, None, None, PARTICION)
    a, b = candidatos
    assert a["estado"] == "fallido" and a["mase_media"] is None and a["desviacion"] is None
    assert a["media_sin_run_id_0"] is None
    assert [s.get("estado", "completado") for s in a["semillas"]] == ["completado", "fallido", "completado"]
    assert "no es finito" in a["semillas"][1]["mensaje"] or "no finitos" in a["semillas"][1]["mensaje"]
    assert b["estado"] == "completado"
    assert hp.elegir_ganadora(cfg, candidatos, ensayos)["numero"] == 1


def test_si_todos_los_candidatos_tienen_una_semilla_fallida_es_un_error(monkeypatch):
    cfg = diminuta(1)
    ensayos = [ensayo_falso(0, 1.0, 0.11)]
    fabricar_tabla(monkeypatch, {(11, 2026): 1.0, (11, 2027): None})
    candidatos = hp.reevaluar_mejores(cfg, ensayos, None, None, PARTICION)
    with pytest.raises(ValueError, match="semilla"):
        hp.elegir_ganadora(cfg, candidatos, ensayos)


def test_una_sola_semilla_da_desviacion_cero(monkeypatch):
    cfg = diminuta(1, ("mlp",), "busqueda.semillas_reevaluar=1")
    fabricar_tabla(monkeypatch, {(11, 2026): 1.25})
    (c,) = hp.reevaluar_mejores(cfg, [ensayo_falso(0, 1.25, 0.11)], None, None, PARTICION)
    assert c["desviacion"] == 0.0 and c["mase_media"] == c["mejor"] == c["peor"] == 1.25
    assert c["media_sin_run_id_0"] is None  # no hay semillas con run_id >= 1


def test_empates_en_el_top_y_en_la_ganadora_los_gana_el_ensayo_de_menor_numero(monkeypatch):
    cfg = diminuta(3, ("mlp",), "busqueda.top_reevaluar=2", "busqueda.semillas_reevaluar=1")
    ensayos = [ensayo_falso(2, 1.0, 0.33), ensayo_falso(0, 1.0, 0.11), ensayo_falso(1, 1.0, 0.22)]  # a propósito desordenados
    fabricar_tabla(monkeypatch, {(11, 2026): 1.0, (22, 2026): 1.0, (33, 2026): 1.0})
    candidatos = hp.reevaluar_mejores(cfg, ensayos, None, None, PARTICION)
    assert [c["numero"] for c in candidatos] == [0, 1]  # entran los de menor número; el 2 queda fuera
    assert hp.elegir_ganadora(cfg, candidatos, ensayos)["numero"] == 0


def test_con_menos_validos_que_top_reevaluar_se_reevaluan_los_que_hay(monkeypatch):
    cfg = diminuta(3, ("mlp",), "busqueda.top_reevaluar=3", "busqueda.semillas_reevaluar=1")
    fallido = {"numero": 1, "params": params_mlp(0.22), "estado": "fallido", "mensaje": "x", "valor": None, "tiempo_s": 0.0}
    ensayos = [ensayo_falso(0, 1.0, 0.11), fallido]
    corridas = fabricar_tabla(monkeypatch, {(11, 2026): 1.0})
    candidatos = hp.reevaluar_mejores(cfg, ensayos, None, None, PARTICION)
    assert [c["numero"] for c in candidatos] == [0] and corridas == [(11, 2026)]


def test_el_avance_se_notifica_tras_cada_semilla(monkeypatch):
    cfg = diminuta(1, ("mlp",), "busqueda.semillas_reevaluar=3")
    fabricar_tabla(monkeypatch, {(11, 2026 + i): 1.0 for i in range(3)})
    vistas: list[list[int]] = []
    hp.reevaluar_mejores(cfg, [ensayo_falso(0, 1.0, 0.11)], None, None, PARTICION,
                         al_avanzar=lambda cands: vistas.append([len(c["semillas"]) for c in copy.deepcopy(cands)]))
    assert vistas == [[1], [2], [3]]


def test_presupuesto_cuenta_ensayos_y_reevaluaciones_realmente_corridas(monkeypatch):
    cfg = diminuta(4, ("mlp",), "busqueda.top_reevaluar=2", "busqueda.semillas_reevaluar=3")
    llamadas = falso_con_fallo(set(), monkeypatch)
    fam = hp.buscar_familia(cfg, "mlp", None, None, PARTICION)
    assert len(llamadas) == 4 + 2 * 3
    assert fam["presupuesto"]["n_configuraciones"] == 4 and fam["presupuesto"]["n_entrenamientos"] == 10
    assert fam["presupuesto"]["tiempo_total_s"] > 0 and "curva" in fam["presupuesto"]["nota"]
    assert fam["n_ensayos_arranque"] == fam["sampler"]["n_ensayos_arranque"] == hp.crear_estudio(0).sampler._n_startup_trials
    assert fam["sampler"]["semilla"] == 2026 and fam["sampler"]["pruner"] == "NopPruner"
    assert [e["numero"] for e in fam["ensayos"]] == [0, 1, 2, 3]
    assert len(fam["top3_reevaluacion"]) == 2


def test_las_semillas_de_los_ensayos_son_todas_la_base(monkeypatch):
    """S4: todos los ensayos usan `semillas.base_seed`; solo cambian los hiperparámetros."""
    cfg = diminuta(3, ("mlp",), "busqueda.top_reevaluar=1", "busqueda.semillas_reevaluar=1")
    llamadas = falso_con_fallo(set(), monkeypatch)
    hp.buscar_familia(cfg, "mlp", None, None, PARTICION)
    assert {c["semilla"] for c in llamadas} == {2026}


def test_el_parcial_avisa_tras_cada_ensayo_y_cada_reevaluacion(monkeypatch):
    cfg = diminuta(3, ("mlp",), "busqueda.semillas_reevaluar=2")
    falso_con_fallo(set(), monkeypatch)
    foto: list[tuple[int, int]] = []
    hp.buscar_familia(cfg, "mlp", None, None, PARTICION,
                      al_avanzar=lambda p: foto.append((len(p["ensayos"]), sum(len(c["semillas"]) for c in p["top3_reevaluacion"]))))
    assert foto == [(1, 0), (2, 0), (3, 0), (3, 1), (3, 2)]


# ================================================================================================= 8. huella y evidencia (S9)

def test_huella_busqueda_cambia_con_la_busqueda_y_no_con_la_prueba():
    base = hp.huella_busqueda(PARTICION, HPO)
    assert len(base) == 64 and base == hp.huella_busqueda(PARTICION, HPO)
    cambia = [replace(PARTICION, fin_busqueda=date(2022, 9, 29)), replace(PARTICION, inicio_entrenamiento=date(2021, 6, 2)),
              replace(PARTICION, fin_entrenamiento=date(2023, 1, 31)), replace(PARTICION, horizonte=29),
              replace(PARTICION, origenes_validacion=PARTICION.origenes_validacion[1:]),
              replace(PARTICION, origenes_validacion=(date(2022, 10, 7), *PARTICION.origenes_validacion[1:]))]
    for otra in cambia:
        assert hp.huella_busqueda(otra, HPO) != base
    assert hp.huella_busqueda(PARTICION, apply_overrides(HPO, ["cuantiles=[0.5, 0.75, 0.9, 0.99]"])) != base
    no_cambia = [replace(PARTICION, origenes_prueba=PARTICION.origenes_prueba[:5]),
                 replace(PARTICION, origenes_prueba=(date(2024, 1, 1),))]
    for otra in no_cambia:
        assert hp.huella_busqueda(otra, HPO) == base


def test_evidencia_trae_los_campos_de_s9(tmp_path):
    ev_ = hp.evidencia(HPO, PARTICION)
    assert set(ev_) == {"busqueda_sha256", "particion_sha256", "demanda_diaria_sha256", "calendario_sha256",
                        "hpo_yaml_sha256", "codigo_sha256", "version_torch", "version_optuna", "version_numpy",
                        "version_pandas", "hilos", "device"}
    assert (ev_["version_numpy"], ev_["version_pandas"]) == (np.__version__, pd.__version__)
    assert ev_["particion_sha256"] == PARTICION.huella() and ev_["busqueda_sha256"] == hp.huella_busqueda(PARTICION, HPO)
    assert (ev_["hilos"], ev_["device"], ev_["version_optuna"]) == (1, "cpu", optuna.__version__)
    assert ev_["version_torch"] == str(torch.__version__)
    assert all(len(ev_[c]) == 64 for c in ("demanda_diaria_sha256", "calendario_sha256", "hpo_yaml_sha256", "codigo_sha256"))


def test_cada_sha_corresponde_a_su_archivo_y_hilos_es_el_de_la_config(tmp_path):
    """Con dos archivos de bytes distintos, cada huella es la de SU archivo (hashlib), no la del otro ni una constante."""
    diaria, calendario = tmp_path / "d.parquet", tmp_path / "c.parquet"
    diaria.write_bytes(b"demanda")
    calendario.write_bytes(b"calendario")
    cfg = apply_overrides(HPO, [f"datos.diaria={diaria}", f"datos.calendario={calendario}", "hilos=3"])
    ev_ = hp.evidencia(cfg, PARTICION)
    assert ev_["demanda_diaria_sha256"] == hashlib.sha256(b"demanda").hexdigest()
    assert ev_["calendario_sha256"] == hashlib.sha256(b"calendario").hexdigest()
    assert ev_["hilos"] == 3 and ev_["device"] == cfg["device"]
    real = hp.evidencia(HPO, PARTICION)
    for campo, clave in (("demanda_diaria_sha256", "diaria"), ("calendario_sha256", "calendario")):
        assert real[campo] == hashlib.sha256((ROOT / HPO["datos"][clave]).read_bytes()).hexdigest()


def test_huella_de_la_config_cambia_con_cada_bloque():
    base = hp.evidencia(HPO, PARTICION)["hpo_yaml_sha256"]
    cambios = [["modelo.k_inicial_maximo=500"], ["perdida.peso_cuantiles=2.0"], ["regularizacion.dropout=0.2"],
               ["entrenamiento.lr=0.01"], ["semillas.base_seed=1"], ["hilos=2"], ["busqueda.top_reevaluar=2"]]
    for cambio in cambios:
        assert hp.evidencia(apply_overrides(HPO, cambio), PARTICION)["hpo_yaml_sha256"] != base, cambio
    otro_espacio = copy.deepcopy(HPO)
    otro_espacio["busqueda"]["espacio"]["comun"]["modelo.ventana"]["valores"] = [14, 28]
    assert hp.evidencia(otro_espacio, PARTICION)["hpo_yaml_sha256"] != base


def test_codigo_sha256_cubre_los_cinco_archivos_y_normaliza_los_saltos_de_linea(tmp_path):
    for nombre in hp.ARCHIVOS_DE_CODIGO:
        (tmp_path / f"{nombre}.py").write_bytes(f"# {nombre}\nx = 1\n".encode())
    base = hp.huella_codigo(tmp_path)
    assert len(base) == 64 and base == hp.huella_codigo(tmp_path)
    assert set(hp.ARCHIVOS_DE_CODIGO) == {"hpo", "redes", "ventanas", "perdidas", "evaluacion"}
    for nombre in hp.ARCHIVOS_DE_CODIGO:
        (tmp_path / f"{nombre}.py").write_bytes(f"# {nombre}\r\nx = 1\r\n".encode())  # Windows: mismo código
    assert hp.huella_codigo(tmp_path) == base
    for nombre in hp.ARCHIVOS_DE_CODIGO:
        original = (tmp_path / f"{nombre}.py").read_bytes()
        (tmp_path / f"{nombre}.py").write_bytes(original + b"y = 2\n")
        assert hp.huella_codigo(tmp_path) != base, nombre
        (tmp_path / f"{nombre}.py").write_bytes(original)
    assert hp.evidencia(HPO, PARTICION)["codigo_sha256"] == hp.huella_codigo()


def test_hpo_yaml_sha256_no_depende_de_las_familias_ni_de_la_salida_pero_si_del_espacio():
    base = hp.evidencia(HPO, PARTICION)["hpo_yaml_sha256"]
    solo_mlp = apply_overrides(HPO, ["busqueda.familias=[mlp]", "salida.carpeta=otra"])
    assert hp.evidencia(solo_mlp, PARTICION)["hpo_yaml_sha256"] == base
    for cambio in (["busqueda.n_ensayos=24"], ["entrenamiento.max_epocas=100"], ["hilos=2"]):
        assert hp.evidencia(apply_overrides(HPO, cambio), PARTICION)["hpo_yaml_sha256"] != base
    otro_espacio = copy.deepcopy(HPO)
    otro_espacio["busqueda"]["espacio"]["mlp"]["modelo.capas"]["valores"] = [1, 2]
    assert hp.evidencia(otro_espacio, PARTICION)["hpo_yaml_sha256"] != base


# ================================================================================================= 9. fuga (S8)

def buscar(cfg, s, cal):
    """Lo que devuelve `buscar_familia` (sin tiempos): 2 ensayos reales + 1 candidato con 2 semillas."""
    return sin_tiempos(hp.buscar_familia(cfg, "mlp", s, cal, PARTICION))


@pytest.fixture(scope="module")
def busqueda_base(serie, calendario):
    return buscar(diminuta(2), serie, calendario)


def test_la_busqueda_no_cambia_si_se_altera_o_se_borra_lo_posterior_a_fin_entrenamiento(serie, calendario, busqueda_base):
    f = serie["fecha"]
    despues = f > FIN_ENTRENAMIENTO
    assert despues.any() and (f <= FIN_ENTRENAMIENTO).any()
    por_diez = serie.assign(pasajeros=serie["pasajeros"].where(~despues, serie["pasajeros"] * 10))
    borrada = serie[~despues]
    cal = calendario.assign(festivo=calendario["festivo"] | (pd.to_datetime(calendario["fecha"]) > pd.Timestamp(FIN_ENTRENAMIENTO)))
    for s, c in ((por_diez, calendario), (borrada, calendario), (serie, cal)):
        assert buscar(diminuta(2), s, c) == busqueda_base


def test_control_alterar_un_dia_de_validacion_si_cambia_la_busqueda(serie, calendario, busqueda_base):
    dia = date(2022, 11, 15)
    assert FIN_BUSQUEDA < dia <= FIN_ENTRENAMIENTO
    alterada = serie.assign(pasajeros=serie["pasajeros"].where(serie["fecha"] != dia, serie["pasajeros"] * 3 + 50))
    assert buscar(diminuta(2), alterada, calendario) != busqueda_base


def test_los_origenes_evaluados_son_los_9_de_validacion_y_la_escala_corta_en_fin_busqueda(serie, calendario, monkeypatch):
    origenes, escalas, fines = [], [], []
    original_rodante, original_metricas = ev.evaluar_origen_rodante, ev.metricas

    def espia_rodante(modelo, s, c, orig, *a, **k):
        origenes.append(tuple(orig))
        fines.append(modelo.fin)
        return original_rodante(modelo, s, c, orig, *a, **k)

    def espia_metricas(pred, s, particion, fin_escala=None, **k):
        escalas.append(fin_escala)
        return original_metricas(pred, s, particion, fin_escala=fin_escala, **k)

    monkeypatch.setattr(ev, "evaluar_origen_rodante", espia_rodante)
    monkeypatch.setattr(ev, "metricas", espia_metricas)
    hp.buscar_familia(diminuta(N_ENSAYOS), "mlp", serie, calendario, PARTICION)
    assert len(PARTICION.origenes_validacion) == 9
    assert origenes and set(origenes) == {PARTICION.origenes_validacion} and len(origenes) == N_ENSAYOS + N_SEMILLAS
    assert set(escalas) == {FIN_BUSQUEDA} and len(escalas) == len(origenes)
    assert set(fines) == {FIN_BUSQUEDA}


def test_el_modelo_final_de_un_ensayo_se_entrena_hasta_fin_busqueda_y_es_nuevo(serie, calendario, monkeypatch):
    modelos = []
    original = rd.fabrica_red
    monkeypatch.setattr(rd, "fabrica_red", lambda *a, **k: modelos.append(original(*a, **k)) or modelos[-1])
    hp.evaluar_ensayo(hp.cfg_del_ensayo(diminuta(), params_mlp()), serie, calendario, PARTICION, 2026)
    assert len(modelos) == 1 and modelos[0].fin == FIN_BUSQUEDA and modelos[0].semilla == 2026


def test_el_top_se_ordena_por_la_mase_y_no_por_otra_metrica():
    a, b = ensayo_falso(0, 1.0, 0.11), ensayo_falso(1, 2.0, 0.22)
    for metrica in ("pinball_q0.5", "pinball_q0.9", "mae", "rmse", "mase_12m"):
        a["metricas"]["TODAS"][metrica], b["metricas"]["TODAS"][metrica] = 9.0, 0.1
    assert hp.mejores_ensayos(diminuta(2), [a, b])[0]["numero"] == 0


def test_cada_ensayo_y_cada_semilla_corre_su_propia_curva_y_usa_su_mejor_epoca(monkeypatch):
    curvas, redes = [], []

    def curva(cfg, s, c, p, semilla):
        curvas.append((cfg["regularizacion"]["dropout"], semilla))
        return {"mejor_epoca": len(curvas), "epoca_parada": 500, "perdida_val": [1.0]}

    class RedFalsa:
        def n_parametros(self):
            return 1

    def fabrica(cfg, fin, epocas=None, semilla=None):
        redes.append((cfg["regularizacion"]["dropout"], semilla, fin, epocas))
        return RedFalsa()

    monkeypatch.setattr(rd, "curva_de_aprendizaje", curva)
    monkeypatch.setattr(rd, "fabrica_red", fabrica)
    monkeypatch.setattr(rd, "evaluar_en_validacion",
                        lambda red, cfg, *a: {"TODAS": {"mase": 1 + cfg["regularizacion"]["dropout"]}, "por_ruta": {}})
    cfg = diminuta(4, ("mlp",), "busqueda.top_reevaluar=2", "busqueda.semillas_reevaluar=3")
    hp.buscar_familia(cfg, "mlp", None, None, PARTICION)
    assert len(curvas) == 4 + 2 * 3
    assert redes == [(d, s, FIN_BUSQUEDA, i) for i, (d, s) in enumerate(curvas, start=1)]  # cada red usa SU mejor_epoca


def test_con_dos_candidatos_toda_red_tiene_fin_busqueda_y_solo_pronostica_origenes_de_validacion(serie, calendario, monkeypatch):
    fines, origenes = set(), set()
    ajustar, pronosticar = rd.RedM1.ajustar, rd.RedM1.pronosticar
    monkeypatch.setattr(rd.RedM1, "ajustar", lambda self, *a: fines.add(self.fin) or ajustar(self, *a))
    monkeypatch.setattr(rd.RedM1, "pronosticar", lambda self, o, *a: origenes.add(o) or pronosticar(self, o, *a))
    hp.buscar_familia(diminuta(2, ("mlp",), "busqueda.top_reevaluar=2"), "mlp", serie, calendario, PARTICION)
    assert fines == {FIN_BUSQUEDA} and origenes == set(PARTICION.origenes_validacion)


def test_main_recorta_la_serie_a_fin_entrenamiento_antes_de_buscar(tmp_path, serie, calendario, monkeypatch):
    """La prueba (> fin_entrenamiento) nunca está en memoria durante la búsqueda."""
    serie.to_parquet(tmp_path / "serie.parquet", index=False)
    calendario.to_parquet(tmp_path / "calendario.parquet", index=False)
    vistas = []

    def espia(cfg, familia, s, *a, **k):
        vistas.append(s)
        raise RuntimeError("detener: ya se vio la serie")

    monkeypatch.setattr(hp, "buscar_familia", espia)
    cfg = diminuta(2, ("mlp",), f"datos.diaria={tmp_path / 'serie.parquet'}",
                   f"datos.calendario={tmp_path / 'calendario.parquet'}", f"salida.carpeta={tmp_path / 's'}")
    with pytest.raises(RuntimeError, match="detener"), redirect_stdout(io.StringIO()):
        hp.main(cfg)
    fechas = pd.to_datetime(vistas[0]["fecha"])
    original = pd.to_datetime(serie["fecha"])
    assert (original > pd.Timestamp(FIN_ENTRENAMIENTO)).any()  # la serie de partida sí tenía prueba
    assert fechas.max() <= pd.Timestamp(FIN_ENTRENAMIENTO) and len(vistas[0]) == int((original <= pd.Timestamp(FIN_ENTRENAMIENTO)).sum())


# ================================================================================================= 10. salida (S10, C2)

def evidencia_falsa(**cambios) -> dict:
    return {"busqueda_sha256": "b" * 64, "particion_sha256": "p" * 64, "demanda_diaria_sha256": "d" * 64,
            "calendario_sha256": "c" * 64, "hpo_yaml_sha256": "h" * 64, "codigo_sha256": "k" * 64, "version_torch": "2.0",
            "version_optuna": "5.1.0", "version_numpy": "2.0", "version_pandas": "3.0", "hilos": 1, "device": "cpu", **cambios}


def familia_falsa(marca: str) -> dict:
    return {"sampler": {"nombre": "TPESampler"}, "n_ensayos_arranque": 10, "ensayos": [], "top3_reevaluacion": [],
            "ganadora": {"numero": 0, "marca": marca}}


def presupuesto_falso(n: int) -> dict:
    return {"n_configuraciones": n, "n_entrenamientos": n + 3, "tiempo_total_s": 1.0, "nota": "x"}


def test_escribir_familia_conserva_la_otra_familia_y_mantiene_el_orden(tmp_path):
    ev_ = evidencia_falsa()
    hp.escribir_familia(tmp_path, "secuencial", familia_falsa("s"), presupuesto_falso(2), ev_)
    hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), ev_)
    doc = load_json(tmp_path / hp.ARCHIVO)
    assert list(doc["familias"]) == ["mlp", "secuencial"] and list(doc["presupuesto"]) == ["mlp", "secuencial"]
    assert doc["familias"]["mlp"]["ganadora"]["marca"] == "m" and doc["familias"]["secuencial"]["ganadora"]["marca"] == "s"
    assert doc["presupuesto"]["mlp"]["n_configuraciones"] == 1 and doc["evidencia"] == ev_
    assert "optimista" in doc["nota"] and "referencias" in doc["nota"]
    assert list(doc) == ["evidencia", "presupuesto", "familias", "nota"]


def test_reescribir_la_misma_familia_la_reemplaza(tmp_path):
    ev_ = evidencia_falsa()
    hp.escribir_familia(tmp_path, "mlp", familia_falsa("vieja"), presupuesto_falso(1), ev_)
    hp.escribir_familia(tmp_path, "mlp", familia_falsa("nueva"), presupuesto_falso(1), ev_)
    assert load_json(tmp_path / hp.ARCHIVO)["familias"]["mlp"]["ganadora"]["marca"] == "nueva"


def test_otra_busqueda_sha256_reemplaza_el_archivo_entero(tmp_path):
    hp.escribir_familia(tmp_path, "secuencial", familia_falsa("s"), presupuesto_falso(2), evidencia_falsa())
    hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), evidencia_falsa(busqueda_sha256="z" * 64))
    doc = load_json(tmp_path / hp.ARCHIVO)
    assert list(doc["familias"]) == ["mlp"] and doc["evidencia"]["busqueda_sha256"] == "z" * 64


@pytest.mark.parametrize("campo, otro", [("particion_sha256", "q" * 64), ("demanda_diaria_sha256", "q" * 64),
                                         ("calendario_sha256", "q" * 64), ("hpo_yaml_sha256", "q" * 64),
                                         ("codigo_sha256", "q" * 64), ("version_torch", "9.9"), ("version_optuna", "9.9"),
                                         ("version_numpy", "9.9"), ("version_pandas", "9.9"), ("hilos", 4), ("device", "cuda")])
def test_misma_busqueda_pero_otra_evidencia_es_un_error_que_dice_que_difiere_y_como_arreglarlo(tmp_path, campo, otro):
    hp.escribir_familia(tmp_path, "secuencial", familia_falsa("s"), presupuesto_falso(2), evidencia_falsa())
    antes = (tmp_path / hp.ARCHIVO).read_bytes()
    with pytest.raises(ValueError) as error:
        hp.comprobar_archivo_existente(tmp_path, evidencia_falsa(**{campo: otro}))
    mensaje = str(error.value)
    assert campo in mensaje and "salida.carpeta" in mensaje and "borra" in mensaje.lower()
    with pytest.raises(ValueError, match=campo):
        hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), evidencia_falsa(**{campo: otro}))
    assert (tmp_path / hp.ARCHIVO).read_bytes() == antes


def test_sin_archivo_o_con_otra_busqueda_la_comprobacion_inicial_pasa(tmp_path):
    hp.comprobar_archivo_existente(tmp_path, evidencia_falsa())
    hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), evidencia_falsa())
    hp.comprobar_archivo_existente(tmp_path, evidencia_falsa(busqueda_sha256="z" * 64, hilos=8))
    hp.comprobar_archivo_existente(tmp_path, evidencia_falsa())


def test_si_la_evidencia_cambia_mientras_corre_no_se_escribe_y_el_parcial_queda(tmp_path):
    ev_ = evidencia_falsa()
    hp.escribir_parcial(tmp_path, "mlp", {"ensayos": [], "top3_reevaluacion": []}, ev_)
    # otra terminal escribe con la misma búsqueda pero otras versiones, mientras esta corría
    save_json(tmp_path / hp.ARCHIVO, {"evidencia": evidencia_falsa(version_torch="9.9"), "presupuesto": {}, "familias": {}, "nota": ""})
    with pytest.raises(ValueError, match="version_torch"):
        hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), ev_)
    assert (tmp_path / "hpo_ensayos.parcial_mlp.json").is_file()


def test_el_parcial_lleva_evidencia_y_se_borra_solo_tras_ver_la_familia_en_el_final(tmp_path):
    ev_ = evidencia_falsa()
    parcial = tmp_path / "hpo_ensayos.parcial_mlp.json"
    hp.escribir_parcial(tmp_path, "mlp", {"ensayos": [{"numero": 0}], "top3_reevaluacion": []}, ev_)
    doc = load_json(parcial)
    assert doc["evidencia"] == ev_ and doc["familia"] == "mlp" and doc["ensayos"] == [{"numero": 0}]
    hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), ev_)
    assert not parcial.exists()
    # si la familia no estuviera en el final, el parcial se conserva
    hp.escribir_parcial(tmp_path, "secuencial", {"ensayos": [], "top3_reevaluacion": []}, ev_)
    hp.borrar_parcial_si_esta_en_el_final(tmp_path, "secuencial")
    assert (tmp_path / "hpo_ensayos.parcial_secuencial.json").is_file()


def test_gitignore_de_results_m1_ignora_logs_parciales_y_candado():
    lineas = (ROOT / "results" / "data" / "m1" / ".gitignore").read_text(encoding="utf-8").split()
    assert lineas == ["*.log", "hpo_ensayos.parcial_*.json", "hpo_ensayos.json.lock"]


# ---------------------------------------------------------------- candado de archivo (dos terminales a la vez)

PAUSA_DENTRO_DEL_CANDADO_S = 0.4


def _escribir_en_otro_proceso(carpeta: str, familia: str, barrera) -> None:
    """Proceso hijo: escribe su familia con una pausa entre releer y escribir (así sin candado se pisarían)."""
    original = hp.save_json

    def lento(*a, **k):
        time.sleep(PAUSA_DENTRO_DEL_CANDADO_S)
        return original(*a, **k)

    hp.save_json = lento
    barrera.wait(timeout=60)  # los dos empiezan a escribir a la vez, tarde lo que tarde cada import
    hp.escribir_familia(Path(carpeta), familia, familia_falsa(familia), presupuesto_falso(1), evidencia_falsa())


def test_dos_procesos_reales_que_escriben_familias_distintas_a_la_vez_terminan_con_las_dos(tmp_path):
    contexto = multiprocessing.get_context("spawn")  # igual en Linux y Windows
    barrera = contexto.Barrier(len(FAMILIAS))
    procesos = [contexto.Process(target=_escribir_en_otro_proceso, args=(str(tmp_path), f, barrera)) for f in FAMILIAS]
    try:
        for proceso in procesos:
            proceso.start()
        for proceso in procesos:
            proceso.join(timeout=60)
        assert [p.exitcode for p in procesos] == [0, 0]
    finally:  # si algo falló, que no queden hijos colgados (p. ej. esperando la barrera)
        for proceso in procesos:
            if proceso.is_alive():
                proceso.terminate()
                proceso.join()
    doc = load_json(tmp_path / hp.ARCHIVO)
    assert list(doc["familias"]) == list(FAMILIAS) and list(doc["presupuesto"]) == list(FAMILIAS)
    assert not (tmp_path / hp.ARCHIVO_CANDADO).exists()


def test_un_candado_abandonado_da_un_error_claro_y_deja_el_parcial_intacto(tmp_path, monkeypatch):
    monkeypatch.setattr(hp, "ESPERA_CANDADO_S", 0.3)
    hp.escribir_parcial(tmp_path, "mlp", {"ensayos": [{"numero": 0}], "top3_reevaluacion": []}, evidencia_falsa())
    parcial = tmp_path / "hpo_ensayos.parcial_mlp.json"
    antes = parcial.read_bytes()
    (tmp_path / hp.ARCHIVO_CANDADO).write_text("abandonado", encoding="utf-8")
    with pytest.raises(ValueError) as error:
        hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), evidencia_falsa())
    mensaje = str(error.value)
    assert hp.ARCHIVO_CANDADO in mensaje and "borra" in mensaje.lower() and "parcial" in mensaje
    assert parcial.read_bytes() == antes and not (tmp_path / hp.ARCHIVO).exists()
    assert (tmp_path / hp.ARCHIVO_CANDADO).exists()  # no era nuestro: no se borra a escondidas


def test_el_candado_se_libera_aunque_falle_la_escritura(tmp_path, monkeypatch):
    def falla(*a, **k):
        raise OSError("disco lleno")

    monkeypatch.setattr(hp, "save_json", falla)
    with pytest.raises(OSError, match="disco lleno"):
        hp.escribir_familia(tmp_path, "mlp", familia_falsa("m"), presupuesto_falso(1), evidencia_falsa())
    assert not (tmp_path / hp.ARCHIVO_CANDADO).exists()


# ================================================================================================= 11. main

def correr_main(tmp_path, serie, calendario, *overrides, familias=("mlp",), n_ensayos=2):
    serie.to_parquet(tmp_path / "serie.parquet", index=False)
    calendario.to_parquet(tmp_path / "calendario.parquet", index=False)
    salida = tmp_path / "salida"
    cfg = diminuta(n_ensayos, familias, f"datos.diaria={tmp_path / 'serie.parquet'}",
                   f"datos.calendario={tmp_path / 'calendario.parquet'}", f"salida.carpeta={salida}", *overrides)
    texto = io.StringIO()
    with redirect_stdout(texto):
        assert hp.main(cfg) == 0
    return salida, texto.getvalue()


def test_main_escribe_el_json_con_el_formato_de_s10(tmp_path, serie, calendario):
    salida, texto = correr_main(tmp_path, serie, calendario)
    assert sorted(p.name for p in salida.iterdir()) == ["hpo_ensayos.json"]  # sin parcial: se borró
    doc = load_json(salida / "hpo_ensayos.json")
    assert list(doc) == ["evidencia", "presupuesto", "familias", "nota"] and list(doc["familias"]) == ["mlp"]
    assert doc["evidencia"]["busqueda_sha256"] == hp.huella_busqueda(PARTICION, HPO)
    fam = doc["familias"]["mlp"]
    assert set(fam) == {"sampler", "n_ensayos_arranque", "ensayos", "top3_reevaluacion", "ganadora"}
    assert [e["numero"] for e in fam["ensayos"]] == [0, 1]
    for e in fam["ensayos"]:
        assert {"numero", "params", "valor", "estado", "metricas", "mejor_epoca", "epoca_parada", "n_parametros",
                "tiempo_s"} <= set(e)
    (cand,) = fam["top3_reevaluacion"]
    assert len(cand["semillas"]) == 2 and cand["semillas"][0]["valor"] == fam["ensayos"][cand["numero"]]["valor"]
    assert fam["ganadora"]["numero"] == cand["numero"] and fam["ganadora"]["regla_epocas"]
    assert doc["presupuesto"]["mlp"]["n_configuraciones"] == 2 and doc["presupuesto"]["mlp"]["n_entrenamientos"] == 4
    assert "optimista" in doc["nota"] and "no se compara" in doc["nota"]
    # una línea de avance por ensayo, con número, estado, MASE, épocas y tiempo
    avance = [linea for linea in texto.splitlines() if linea.startswith("[mlp] ensayo")]
    assert len(avance) == 2 and all("completado" in linea and "MASE" in linea and re.search(r"\d s\b", linea)
                                    for linea in avance)
    assert "configuración final" not in texto.lower()  # run.py ya imprime la config


def test_main_dos_corridas_dan_el_mismo_resultado_salvo_tiempos(tmp_path, serie, calendario):
    docs = []
    for nombre in ("a", "b"):
        (tmp_path / nombre).mkdir()
        salida, _ = correr_main(tmp_path / nombre, serie, calendario)
        doc = load_json(salida / "hpo_ensayos.json")
        doc["evidencia"].pop("hpo_yaml_sha256")  # las rutas de los datos difieren por carpeta; sus hashes no
        docs.append(sin_tiempos(doc))
    assert docs[0] == docs[1]


def test_main_dos_familias_en_dos_corridas_conserva_ambas(tmp_path, serie, calendario):
    salida, _ = correr_main(tmp_path, serie, calendario, familias=("mlp",))
    ruta = salida / "hpo_ensayos.json"
    assert list(load_json(ruta)["familias"]) == ["mlp"]
    cfg = diminuta(2, ("secuencial",), f"datos.diaria={tmp_path / 'serie.parquet'}",
                   f"datos.calendario={tmp_path / 'calendario.parquet'}", f"salida.carpeta={salida}")
    with redirect_stdout(io.StringIO()):
        assert hp.main(cfg) == 0
    doc = load_json(ruta)
    assert list(doc["familias"]) == ["mlp", "secuencial"] and list(doc["presupuesto"]) == ["mlp", "secuencial"]
    assert doc["familias"]["secuencial"]["ganadora"]["params"]["modelo.tipo"] in ("gru", "lstm")


def test_main_rechaza_evidencia_distinta_antes_de_entrenar(tmp_path, serie, calendario, monkeypatch):
    salida, _ = correr_main(tmp_path, serie, calendario)
    ruta = salida / "hpo_ensayos.json"
    doc = load_json(ruta)
    doc["evidencia"]["version_torch"] = "0.0.0"
    save_json(ruta, doc)
    antes = ruta.read_bytes()
    llamadas = []
    monkeypatch.setattr(hp, "buscar_familia", lambda *a, **k: llamadas.append(1))
    cfg = diminuta(2, ("mlp",), f"datos.diaria={tmp_path / 'serie.parquet'}",
                   f"datos.calendario={tmp_path / 'calendario.parquet'}", f"salida.carpeta={salida}")
    with pytest.raises(ValueError, match="version_torch"), redirect_stdout(io.StringIO()):
        hp.main(cfg)
    assert not llamadas and ruta.read_bytes() == antes


def test_main_valida_la_config_antes_de_leer_datos(tmp_path):
    cfg = diminuta(2, ("mlp", "mlp"), f"datos.diaria={tmp_path / 'no_existe.parquet'}", f"salida.carpeta={tmp_path / 's'}")
    with pytest.raises(ValueError, match="repet"):
        hp.main(cfg)
    assert not (tmp_path / "s").exists()
    cfg = apply_overrides(diminuta(2), ["entrenamiento.epocas=3", f"datos.diaria={tmp_path / 'no_existe.parquet'}"])
    with pytest.raises(ValueError, match="epocas"):
        hp.main(cfg)


def test_main_rechaza_otra_particion_antes_de_entrenar(tmp_path, monkeypatch):
    llamadas = []
    monkeypatch.setattr(hp, "buscar_familia", lambda *a, **k: llamadas.append(1))
    with pytest.raises(ValueError, match="no admite --set de fechas"):
        hp.main(apply_overrides(diminuta(2), ["datos.fin_busqueda='2022-12-01'", f"salida.carpeta={tmp_path / 's'}"]))
    assert not llamadas and not (tmp_path / "s").exists()


# ================================================================================================= 12. YAML ganadores (S11)

def _clave(cfg: dict, clave: str):
    nodo = cfg
    for parte in clave.split("."):
        nodo = nodo[parte]
    return nodo


@pytest.mark.parametrize("familia", ["mlp", "secuencial"])
def test_los_yaml_ganadores_coinciden_con_hpo_ensayos_json(familia):
    """Compara `configs/m1/red_<familia>.yaml` con `ganadora.params` de `hpo_ensayos.json`.

    Se SALTA solo mientras no exista `results/data/m1/hpo_ensayos.json` versionado: la búsqueda real corre después de
    escribir `hpo.py`, así que antes no hay nada con qué comparar. Si el JSON existe y falta el YAML (o la familia), FALLA:
    quien repita la búsqueda debe copiar a mano las ganadoras.
    """
    ruta_json = ROOT / "results" / "data" / "m1" / "hpo_ensayos.json"
    if not ruta_json.is_file():
        pytest.skip("todavía no hay hpo_ensayos.json versionado (la búsqueda real corre después de AN-4a)")
    doc = load_json(ruta_json)
    assert familia in doc["familias"], f"hpo_ensayos.json no trae la familia {familia}: repite la búsqueda"
    ruta_yaml = ROOT / "configs" / "m1" / f"red_{familia}.yaml"
    assert ruta_yaml.is_file(), f"falta {ruta_yaml.name}: cópialo desde ganadora.params de hpo_ensayos.json"
    cfg = load_config(ruta_yaml)
    ganadora = doc["familias"][familia]["ganadora"]
    for clave, valor in ganadora["params"].items():
        assert _clave(cfg, clave) == valor, f"{ruta_yaml.name}: {clave} difiere de la ganadora"
    assert cfg["entrenamiento"]["epocas"] is None  # C1: cada semilla corre su propia curva
    rd.validar_config(cfg)
    assert hp.cfg_del_ensayo(load_config(ROOT / "configs" / "m1" / "base.yaml"), ganadora["params"]) == cfg


# ================================================================================================= 13. coherencia de un hpo_ensayos.json (N2)

def problemas_de_familia(familia: str, fam: dict, presupuesto: dict, cfg: dict) -> list[str]:
    """Lo que no cuadra en una familia de `hpo_ensayos.json` frente a la config: ensayos, top, semillas, medias y ganadora."""
    b, base_seed = cfg["busqueda"], cfg["semillas"]["base_seed"]
    problemas: list[str] = []
    ensayos = fam["ensayos"]
    if [e["numero"] for e in ensayos] != list(range(b["n_ensayos"])):
        problemas.append(f"{familia}: los ensayos no son los números 0..{b['n_ensayos'] - 1}")
    if presupuesto["n_configuraciones"] != b["n_ensayos"] or len(ensayos) != b["n_ensayos"]:
        problemas.append(f"{familia}: n_configuraciones o el número de ensayos no es {b['n_ensayos']}")
    validos = sorted((e for e in ensayos if e["estado"] == "completado"), key=lambda e: (e["valor"], e["numero"]))
    candidatos = fam["top3_reevaluacion"]
    if [c["numero"] for c in candidatos] != [e["numero"] for e in validos[: b["top_reevaluar"]]]:
        problemas.append(f"{familia}: el top no son los {b['top_reevaluar']} ensayos válidos de menor valor")
    if presupuesto["n_entrenamientos"] != len(ensayos) + sum(len(c["semillas"]) for c in candidatos):
        problemas.append(f"{familia}: n_entrenamientos no es ensayos + reevaluaciones")
    por_numero = {e["numero"]: e for e in ensayos}
    for c in candidatos:
        problemas += problemas_de_candidato(familia, c, por_numero.get(c["numero"], {}), b["semillas_reevaluar"], base_seed)
    problemas += problemas_de_ganadora(familia, fam["ganadora"], candidatos, por_numero, cfg)
    return problemas


def problemas_de_candidato(familia: str, c: dict, ensayo: dict, n_semillas: int, base_seed: int) -> list[str]:
    """Semillas base_seed + 0..n−1, run_id 0 igual al ensayo y media igual a la media de los valores."""
    nombre, problemas = f"{familia} ensayo {c['numero']}", []
    semillas = c["semillas"]
    if [(s["run_id"], s["semilla"]) for s in semillas] != [(i, base_seed + i) for i in range(n_semillas)]:
        problemas.append(f"{nombre}: las semillas no son base_seed + 0..{n_semillas - 1}")
    if semillas and semillas[0].get("valor") != ensayo.get("valor"):
        problemas.append(f"{nombre}: run_id 0 no reproduce el valor del ensayo")
    valores = [s["valor"] for s in semillas if s.get("estado") != "fallido"]
    if c["estado"] == "completado" and abs(c["mase_media"] - float(np.mean(valores))) > 1e-12:
        problemas.append(f"{nombre}: mase_media no es la media de los valores")
    return problemas


def problemas_de_ganadora(familia: str, g: dict, candidatos: list[dict], por_numero: dict, cfg: dict) -> list[str]:
    """La ganadora es el argmin de la media entre los candidatos completados y sus overrides reproducen sus params."""
    completados = [c for c in candidatos if c["estado"] == "completado"]
    problemas: list[str] = []
    if not completados or g["numero"] != min(completados, key=lambda c: (c["mase_media"], c["numero"]))["numero"]:
        problemas.append(f"{familia}: la ganadora no es el argmin de la media entre los completados")
    params = por_numero.get(g["numero"], {}).get("params")
    if g["params"] != params:
        problemas.append(f"{familia}: ganadora.params no son los del ensayo {g['numero']}")
    try:
        reproducidos = apply_overrides(cfg, g["overrides"])
        reproduce = all(_clave_de(reproducidos, k) == v for k, v in g["params"].items())
    except ValueError:
        reproduce = False
    if not reproduce or len(g["overrides"]) != len(g["params"]):
        problemas.append(f"{familia}: los overrides no reproducen los params de la ganadora")
    return problemas


# Campos de la evidencia que dependen de los datos y de la config, no de la máquina ni del código de quien corrió la búsqueda.
EVIDENCIA_DE_DATOS = ("busqueda_sha256", "particion_sha256", "demanda_diaria_sha256", "calendario_sha256", "hpo_yaml_sha256")


def problemas_del_documento(doc: dict, cfg: dict, particion: ev.Particion) -> list[str]:
    """Todo lo que no cuadra en un `hpo_ensayos.json` frente a `cfg` y los archivos versionados.

    NO compara versiones de torch/numpy/pandas/Optuna, `hilos`, `device` ni `codigo_sha256` con esta máquina: otro integrante
    pudo correr la búsqueda con otros.
    """
    esperada = hp.evidencia(cfg, particion)
    problemas = [f"evidencia.{c} no coincide con la recalculada" for c in EVIDENCIA_DE_DATOS
                 if doc["evidencia"].get(c) != esperada[c]]
    for familia in FAMILIAS:
        if familia not in doc["familias"]:
            problemas.append(f"falta la familia {familia}")
        else:
            problemas += problemas_de_familia(familia, doc["familias"][familia], doc["presupuesto"][familia], cfg)
    return problemas


def _clave_de(cfg: dict, clave: str):
    nodo = cfg
    for parte in clave.split("."):
        nodo = nodo[parte]
    return nodo


def valor_falso(cfg, serie, calendario, particion, semilla):
    """Valor determinista de (params, semilla): run_id 0 reproduce el del ensayo y las semillas difieren entre sí."""
    return salida_falsa(1.0 + cfg["regularizacion"]["dropout"] + 0.01 * (semilla - cfg["semillas"]["base_seed"]) ** 2
                        * cfg["modelo"]["dim_embedding"])


@pytest.fixture(scope="module")
def documento_bueno() -> dict:
    """Un documento con el formato real: búsquedas COMPLETAS de la config oficial (25 ensayos, top 3, 5 semillas)."""
    cfg = load_config(ROOT / "configs" / "m1" / "hpo.yaml")
    mp = pytest.MonkeyPatch()
    mp.setattr(hp, "evaluar_ensayo", valor_falso)
    try:
        with redirect_stdout(io.StringIO()):
            familias = {f: hp.buscar_familia(cfg, f, None, None, PARTICION) for f in FAMILIAS}
    finally:
        mp.undo()
    return {"evidencia": hp.evidencia(cfg, PARTICION), "presupuesto": {f: v["presupuesto"] for f, v in familias.items()},
            "familias": {f: {c: x for c, x in v.items() if c != "presupuesto"} for f, v in familias.items()}, "nota": hp.NOTA}


def test_un_documento_bueno_no_tiene_problemas(documento_bueno):
    assert problemas_del_documento(documento_bueno, HPO, PARTICION) == []


def _otra_ganadora(doc: dict) -> None:
    fam = doc["familias"]["mlp"]
    otro = next(c for c in fam["top3_reevaluacion"] if c["numero"] != fam["ganadora"]["numero"])
    ensayo = next(e for e in fam["ensayos"] if e["numero"] == otro["numero"])
    fam["ganadora"].update(numero=otro["numero"], params=ensayo["params"], overrides=hp.a_overrides(ensayo["params"]))


def _un_ensayo_de_mas_valor_en_el_top(doc: dict) -> None:
    fam = doc["familias"]["secuencial"]
    en_el_top = {c["numero"] for c in fam["top3_reevaluacion"]}
    fam["top3_reevaluacion"][0]["numero"] = next(e["numero"] for e in fam["ensayos"] if e["numero"] not in en_el_top)


FALSOS = {
    "evidencia de busqueda falsa": lambda d: d["evidencia"].update(busqueda_sha256="0" * 64),
    "evidencia de particion falsa": lambda d: d["evidencia"].update(particion_sha256="0" * 64),
    "evidencia de demanda falsa": lambda d: d["evidencia"].update(demanda_diaria_sha256="0" * 64),
    "evidencia de calendario falsa": lambda d: d["evidencia"].update(calendario_sha256="0" * 64),
    "evidencia de config falsa": lambda d: d["evidencia"].update(hpo_yaml_sha256="0" * 64),
    "una sola configuración": lambda d: d["familias"]["mlp"].update(ensayos=d["familias"]["mlp"]["ensayos"][:1]),
    "ensayos mal numerados": lambda d: d["familias"]["mlp"]["ensayos"][3].update(numero=99),
    "ganadora que no es el argmin": _otra_ganadora,
    "top que no son los de menor valor": _un_ensayo_de_mas_valor_en_el_top,
    "semilla distinta de base_seed + run_id": lambda d: d["familias"]["mlp"]["top3_reevaluacion"][0]["semillas"][2].update(semilla=7),
    "mase_media que no es la media": lambda d: d["familias"]["mlp"]["top3_reevaluacion"][0].update(mase_media=0.5),
    "run_id 0 distinto del ensayo": lambda d: d["familias"]["secuencial"]["top3_reevaluacion"][0]["semillas"][0].update(valor=9.9),
    "overrides que no reproducen los params": lambda d: d["familias"]["mlp"]["ganadora"].update(overrides=["modelo.ventana=14"]),
    "presupuesto sin las reevaluaciones": lambda d: d["presupuesto"]["mlp"].update(n_entrenamientos=25),
    "falta una familia": lambda d: (d["familias"].pop("secuencial"), d["presupuesto"].pop("secuencial")),
}


@pytest.mark.parametrize("nombre", FALSOS)
def test_cada_documento_falso_tiene_problemas(documento_bueno, nombre):
    falso = copy.deepcopy(documento_bueno)
    FALSOS[nombre](falso)
    assert problemas_del_documento(falso, HPO, PARTICION), nombre


def test_el_hpo_ensayos_versionado_es_coherente_con_la_config_y_los_datos():
    """Se SALTA solo si no existe `results/data/m1/hpo_ensayos.json`; si existe, debe cuadrar con `configs/m1/hpo.yaml` y con
    los archivos versionados (ver `problemas_del_documento`; no compara versiones ni hilos con esta máquina)."""
    ruta = ROOT / "results" / "data" / "m1" / "hpo_ensayos.json"
    if not ruta.is_file():
        pytest.skip("todavía no hay hpo_ensayos.json versionado (la búsqueda real corre después de AN-4a)")
    cfg = load_config(ROOT / "configs" / "m1" / "hpo.yaml")
    assert problemas_del_documento(load_json(ruta), cfg, ev.construir_particion(cfg)) == []
