"""M1 — búsqueda de hiperparámetros de las redes con Optuna (AN-4; spec de Andrés §3.4: S1–S12 y C1–C3). `run.py m1-hpo`.

Qué hace: dos estudios independientes (`mlp` y `secuencial`; la celda GRU o LSTM es un hiperparámetro más), cada uno con
`busqueda.n_ensayos` ensayos. Un ENSAYO es exactamente el recorrido de AN-3 (`redes.main`):

    curva de aprendizaje (parada temprana, fin = fin_busqueda) → red NUEVA con `mejor_epoca` → 9 orígenes de VALIDACIÓN
    → `metricas(..., fin_escala=fin_busqueda)`      objetivo = MASE «TODAS» (a minimizar)

Método (S1): `TPESampler(seed=busqueda.semilla_sampler)`, en memoria, `n_jobs=1`, sin podado (el motivo está en
`crear_estudio`). Todos los ensayos usan `semillas.base_seed` (S4): solo cambian los hiperparámetros. Los ensayos de arranque
(aleatorios) son el valor por defecto de `TPESampler.__init__` en la versión instalada y se guardan en el JSON. Con un
objetivo y `multivariate=None`, Optuna usa el TPE multivariante (lo decide `TPESampler._is_multivariate`); como el lr es CONDICIONAL al
optimizador (su rango depende de él), cada optimizador tiene su propio parámetro interno `entrenamiento.lr[adam]` o
`entrenamiento.lr[sgd]` y, por no estar en todos los ensayos, Optuna lo muestrea aparte del resto (muestreo independiente
del TPE). Optuna 5.1.0 no avisa por ello (en `TPESampler.__init__`, `warn_independent_sampling` vale False por defecto);
si otra versión avisara, el aviso es esperable y no un error. Bergstra et al. (2011) y Akiba et al. (2019): TODO(cita)
[VERIFICAR].

Reevaluación contra el ruido (S5, C1): los `top_reevaluar` mejores ensayos válidos se reentrenan con `semillas_reevaluar`
semillas (`base_seed + run_id`), cada una con su propia curva y su propia `mejor_epoca`. La ganadora es la de menor MASE
MEDIA. `run_id = 0` debe reproducir EXACTAMENTE el valor del ensayo (R10): si no, es un error. En AN-5 cada semilla correrá su
propia curva con `fin_busqueda` y usará su `mejor_epoca` (`ganadora.regla_epocas`); no se congela un número de épocas.

Ensayo fallido (S7): una divergencia (pérdida o pronóstico no finitos) llega como `ValueError`; se registra con `estado:
"fallido"`, cuenta en el presupuesto, se marca como podado en Optuna y nunca puede ganar. Cualquier otro error detiene la
búsqueda.

Sin fuga (S8, S9): `redes.particion_oficial(cfg)` al inicio y una sola `Particion`; solo se entrena y pronostica con
`curva_de_aprendizaje`, `fabrica_red` y el arnés; `main` recorta la serie a `fecha <= fin_entrenamiento` antes de buscar.
Lo que cubren las pruebas de `test_hpo_m1.py`: (a) perturbación de `buscar_familia` (familia `mlp`, red diminuta, datos
sintéticos, 2 ensayos y un candidato): la serie y el calendario posteriores a `fin_entrenamiento` multiplicados, borrados o
alterados no cambian el resultado, y alterar un día de validación sí; (b) espías: los orígenes evaluados son los 9 de
validación, `fin_escala = fin_busqueda`, toda red tiene `fin = fin_busqueda` y `main` pasa la serie recortada. NO cubren la
familia `secuencial` en la perturbación ni los datos reales completos. `evidencia.busqueda_sha256` cubre lo que `Particion.huella()` (solo la prueba) no cubre: `fin_busqueda` y
los orígenes de validación. La MASE de validación es OPTIMISTA (la época y la configuración se eligen con esos mismos días):
ordena configuraciones, no se compara con las referencias.

Solo `main` lee y escribe archivos de datos. Sin red.
"""

from __future__ import annotations

import copy
import hashlib
import inspect
import json
import math
import os
import re
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import optuna
import pandas as pd

from src.comun.config import apply_overrides, cargar_yaml
from src.comun.results import load_json, save_json, to_jsonable
from src.comun.seeds import seeds_for_runs, validar_entero
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import redes as rd

FAMILIAS = ("mlp", "secuencial")
ARCHIVO = "hpo_ensayos.json"
ARCHIVO_CANDADO = ARCHIVO + ".lock"
PREFIJO_PARCIAL = "hpo_ensayos.parcial_"
ESPERA_CANDADO_S = 120.0  # máximo que se espera el candado de la otra terminal (escribir el JSON tarda milisegundos)
PAUSA_CANDADO_S = 0.05    # entre reintentos
OBJETIVO = "mase"
TIPOS_ESPACIO = ("categorico", "real", "fijo", "condicional")
TIPOS_DE_UN_CASO = ("categorico", "real")  # lo que puede ir dentro de `casos` de un condicional
CAMPOS_EVIDENCIA = ("busqueda_sha256", "particion_sha256", "demanda_diaria_sha256", "calendario_sha256", "hpo_yaml_sha256",
                    "codigo_sha256", "version_torch", "version_optuna", "version_numpy", "version_pandas", "hilos", "device")
CARPETA_CODIGO = Path(__file__).resolve().parent
ARCHIVOS_DE_CODIGO = ("hpo", "redes", "ventanas", "perdidas", "evaluacion")  # los .py de M1 que deciden el resultado de un ensayo
# Claves de `base.yaml` que S6 permite buscar; cualquier otra en el espacio es un error (no se cuelan épocas, rutas ni semillas).
CLAVES_DEL_ESPACIO = ("modelo.tipo", "modelo.ventana", "modelo.capas", "modelo.unidades", "modelo.dim_embedding",
                      "modelo.unidades_decodificador", "perdida.familia", "regularizacion.dropout",
                      "regularizacion.weight_decay", "entrenamiento.optimizador", "entrenamiento.lr")
CAMPOS_SEMILLA = ("valor", "mejor_epoca", "epoca_parada", "n_parametros", "tiempo_s", "metricas")

# Mensajes REALES de divergencia (los leen las pruebas provocando cada error; si alguien los cambia, la prueba falla):
PATRONES_DIVERGENCIA = (
    re.compile(r"^(tasa|media|dispersion|qhats?) tiene valores no finitos"),  # perdidas._observados: la red dio NaN/inf
    re.compile(r"^La pérdida de validación no es finita"),                    # redes.ParadaTemprana
    re.compile(r"^El pronóstico tiene valores no finitos"),                   # evaluacion._exigir_pronosticos_validos
    re.compile(r"^La MASE de validación no es finita"),                       # evaluar_ensayo
)
# Ojo: «y tiene valores no finitos» (datos) NO es divergencia: detiene la búsqueda.

REGLA_EPOCAS = ("Cada semilla de AN-5 corre su propia curva_de_aprendizaje con fin = fin_busqueda para obtener su mejor_epoca "
                "y con ella reentrena una red nueva con fin = fin_entrenamiento (D1); no se congela un número de épocas (C1).")
NOTA_PRESUPUESTO = ("n_configuraciones = ensayos; n_entrenamientos = ensayos + reevaluaciones realmente corridas (la de "
                    "run_id = 0 también se vuelve a entrenar); cada entrenamiento es un recorrido completo: curva de "
                    "aprendizaje con parada temprana + red nueva con mejor_epoca + evaluación de los 9 orígenes.")
NOTA = ("La MASE de validación es optimista: la época (parada temprana) y la configuración se eligen con esos mismos 9 "
        "orígenes, así que ordena configuraciones entre sí y no se compara con las referencias; la comparación válida es la "
        "de prueba (AN-5). Las semillas de reevaluación (base_seed + run_id) son parte de las 30 de AN-5. El lr es "
        "condicional al optimizador: Optuna lo muestrea aparte, con un parámetro interno por optimizador. Un entrenamiento "
        "es un recorrido completo (curva + reajuste + evaluación). Bergstra et al. (2011) y Akiba et al. (2019): "
        "TODO(cita) [VERIFICAR]. Cada candidato trae además media_sin_run_id_0 (media de los run_id >= 1; null con una sola "
        "semilla): informa del sesgo de selección y NO elige. La media de las semillas incluye la que llevó al ensayo al top, y "
        "hay cuatro elecciones sobre los mismos 9 orígenes (la época, la configuración, el top y la ganadora), así que la MASE "
        "de validación es optimista.")


# ================================================================================================= configuración

def _entero(busqueda: dict, clave: str, minimo: int) -> None:
    """ValueError (no TypeError) si `busqueda.<clave>` falta o no es un entero >= minimo."""
    try:
        validar_entero(busqueda.get(clave), f"busqueda.{clave}", minimo=minimo)
    except TypeError as error:
        raise ValueError(f"{error}: corrígelo en configs/m1/hpo.yaml") from error


def _validar_familias(familias: object) -> None:
    """ValueError si `busqueda.familias` no es una lista no vacía de familias conocidas y sin repetir."""
    if not isinstance(familias, list) or not familias:
        raise ValueError(f"busqueda.familias debe ser una lista no vacía con elementos de {list(FAMILIAS)}; es {familias!r}")
    desconocidas = [f for f in familias if f not in FAMILIAS]
    if desconocidas:
        raise ValueError(f"busqueda.familias tiene familias desconocidas {desconocidas}: usa {list(FAMILIAS)}")
    if len(set(familias)) != len(familias):
        raise ValueError(f"busqueda.familias tiene familias repetidas: {familias}")


def validar_busqueda(cfg: dict) -> None:
    """ValueError con la clave y lo esperado si la config de la búsqueda no es válida. Se llama ANTES de leer datos."""
    rd.validar_config(cfg)
    busqueda = cfg.get("busqueda")
    if not isinstance(busqueda, dict):
        raise ValueError("Falta el bloque busqueda en la config (ver configs/m1/hpo.yaml)")
    _validar_familias(busqueda.get("familias"))
    for clave, minimo in (("n_ensayos", 1), ("top_reevaluar", 1), ("semillas_reevaluar", 1), ("semilla_sampler", 0)):
        _entero(busqueda, clave, minimo)
    if busqueda.get("objetivo") != OBJETIVO:
        raise ValueError(f"busqueda.objetivo debe ser {OBJETIVO!r} (MASE «TODAS» de validación) y es {busqueda.get('objetivo')!r}")
    if cfg["entrenamiento"]["epocas"] is not None:
        raise ValueError("entrenamiento.epocas debe ser null en la búsqueda: cada ensayo usa la mejor_epoca de su propia "
                         f"curva (es {cfg['entrenamiento']['epocas']!r}); quita --set entrenamiento.epocas")
    if cfg["cuantiles"] != list(ev.CUANTILES):
        raise ValueError(f"cuantiles debe ser {list(ev.CUANTILES)} (núcleo §5.3) y es {cfg['cuantiles']!r}")
    for familia in busqueda["familias"]:
        espacio_de_familia(cfg, familia)


# ================================================================================================= espacio de búsqueda (S6)

def _validar_simple(clave: str, spec: dict) -> None:
    """ValueError si una entrada `categorico` o `real` está incompleta o es incoherente."""
    if spec["tipo"] == "categorico":
        if not isinstance(spec.get("valores"), list) or not spec["valores"]:
            raise ValueError(f"busqueda.espacio: {clave} es categorico y necesita una lista no vacía `valores`")
        return
    minimo, maximo = spec.get("min"), spec.get("max")
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (minimo, maximo)) or not minimo < maximo:
        raise ValueError(f"busqueda.espacio: {clave} es real y necesita números `min` < `max` (es {minimo!r} y {maximo!r})")
    if spec.get("log", False) and minimo <= 0:
        raise ValueError(f"busqueda.espacio: {clave} usa log y necesita `min` > 0 (es {minimo!r})")


def _validar_entrada(clave: str, spec: object) -> None:
    """ValueError si la entrada del espacio no es de un tipo conocido o le falta algo."""
    if not isinstance(spec, dict) or spec.get("tipo") not in TIPOS_ESPACIO:
        tipo = spec.get("tipo") if isinstance(spec, dict) else spec
        raise ValueError(f"busqueda.espacio: {clave} tiene tipo {tipo!r}; los tipos son {list(TIPOS_ESPACIO)}")
    if spec["tipo"] == "fijo" and "valor" not in spec:
        raise ValueError(f"busqueda.espacio: {clave} es fijo y necesita `valor`")
    if spec["tipo"] in TIPOS_DE_UN_CASO:
        _validar_simple(clave, spec)
    if spec["tipo"] == "condicional":
        casos = spec.get("casos")
        if not isinstance(spec.get("segun"), str) or not isinstance(casos, dict) or not casos:
            raise ValueError(f"busqueda.espacio: {clave} es condicional y necesita `segun` (una clave) y `casos` (un mapeo)")
        for valor, caso in casos.items():
            if not isinstance(caso, dict) or caso.get("tipo") not in TIPOS_DE_UN_CASO:
                raise ValueError(f"busqueda.espacio: el caso {valor!r} de {clave} debe ser {list(TIPOS_DE_UN_CASO)}")
            _validar_simple(f"{clave}[{valor}]", caso)


def _opciones_de(spec: dict) -> list:
    """Valores que puede tomar una clave NO condicional (para comprobar que cada uno tiene su caso)."""
    return [spec["valor"]] if spec["tipo"] == "fijo" else list(spec.get("valores", []))


def _colocar_condicionales(entradas: dict[str, dict], familia: str) -> dict[str, dict]:
    """Orden fijo: cada condicional va justo DESPUÉS de la clave de la que depende; esa clave no puede ser condicional."""
    ordenado: dict[str, dict] = {}
    for clave, spec in entradas.items():
        if spec["tipo"] == "condicional":
            continue
        ordenado[clave] = spec
        for otra, dependiente in entradas.items():
            if dependiente["tipo"] == "condicional" and dependiente["segun"] == clave:
                faltan = [v for v in _opciones_de(spec) if v not in dependiente["casos"]]
                if faltan:
                    raise ValueError(f"busqueda.espacio: {otra} no tiene caso para {clave}={faltan}")
                ordenado[otra] = dependiente
    for clave, spec in entradas.items():
        if clave not in ordenado:
            raise ValueError(f"busqueda.espacio: {clave} depende de {spec['segun']!r}, que no es una clave no condicional "
                             f"del espacio de la familia {familia}")
    return ordenado


def espacio_de_familia(cfg: dict, familia: str) -> dict[str, dict]:
    """Espacio de una familia = `comun` + el suyo, en orden fijo. ValueError ANTES de empezar si una clave se repite, no es
    una de S6 (`CLAVES_DEL_ESPACIO`), o una entrada tiene un tipo desconocido o está incompleta."""
    if familia not in FAMILIAS:
        raise ValueError(f"Familia desconocida {familia!r}: usa {list(FAMILIAS)}")
    espacio = cfg["busqueda"].get("espacio")
    if not isinstance(espacio, dict):
        raise ValueError("Falta busqueda.espacio en la config: define `comun` y una entrada por familia (ver configs/m1/hpo.yaml)")
    for bloque in ("comun", familia):
        if not isinstance(espacio.get(bloque), dict):
            raise ValueError(f"Falta busqueda.espacio.{bloque} en la config (ver configs/m1/hpo.yaml)")
    repetidas = sorted(set(espacio["comun"]) & set(espacio[familia]))
    if repetidas:
        raise ValueError(f"busqueda.espacio: claves repetidas en `comun` y `{familia}`: {repetidas}")
    entradas = {**espacio["comun"], **espacio[familia]}
    for clave, spec in entradas.items():
        if clave not in CLAVES_DEL_ESPACIO:
            raise ValueError(f"busqueda.espacio: la clave {clave!r} no está entre las que S6 permite buscar: "
                             f"{list(CLAVES_DEL_ESPACIO)}")
        _validar_entrada(clave, spec)
    return _colocar_condicionales(entradas, familia)


def _sugerir_simple(trial: optuna.trial.BaseTrial, nombre: str, spec: dict):
    """Una entrada `categorico` (`valores`) o `real` (`min`, `max`, `log`) con el nombre de parámetro de Optuna `nombre`."""
    if spec["tipo"] == "categorico":
        return trial.suggest_categorical(nombre, spec["valores"])
    return float(trial.suggest_float(nombre, float(spec["min"]), float(spec["max"]), log=bool(spec.get("log", False))))


def _sugerir_condicional(trial: optuna.trial.BaseTrial, clave: str, spec: dict, params: dict):
    """Entrada cuyo rango depende de otra ya sugerida. El parámetro de Optuna se llama `clave[valor]`: así los rangos de
    cada caso no se mezclan (con el mismo nombre y rangos distintos, Optuna usaría los valores de uno en el otro)."""
    previa = spec["segun"]
    if previa not in params:
        raise ValueError(f"{clave} depende de {previa}, que debe sugerirse antes: usa espacio_de_familia(cfg, familia)")
    valor = params[previa]
    if valor not in spec["casos"]:
        raise ValueError(f"{clave}: no hay caso para {previa}={valor!r}; casos: {list(spec['casos'])}")
    return _sugerir_simple(trial, f"{clave}[{valor}]", spec["casos"][valor])


def sugerir(trial: optuna.trial.BaseTrial, espacio_familia: dict[str, dict]) -> dict[str, object]:
    """Valores de un ensayo, con la clave de `base.yaml` y en el orden del espacio: {"modelo.ventana": 28, ...}.

    `entrenamiento.lr` siempre se llama así en el resultado, aunque Optuna lo guarde como `entrenamiento.lr[adam]`.
    """
    params: dict[str, object] = {}
    for clave, spec in espacio_familia.items():
        if spec["tipo"] == "fijo":
            params[clave] = spec["valor"]
        elif spec["tipo"] == "condicional":
            params[clave] = _sugerir_condicional(trial, clave, spec, params)
        else:
            params[clave] = _sugerir_simple(trial, clave, spec)
    return params


def a_overrides(params: dict[str, object]) -> list[str]:
    """["clave=valor", ...] que pasados a `apply_overrides` reproducen EXACTAMENTE `params` (reales con repr: 1e-06).

    ValueError si algún valor no sobrevive a la ida y vuelta por YAML (p. ej. un texto que YAML lee como número).
    """
    overrides = []
    for clave, valor in params.items():
        texto = repr(valor) if isinstance(valor, float) else str(valor)
        if cargar_yaml(texto) != valor or type(cargar_yaml(texto)) is not type(valor):
            raise ValueError(f"{clave}={valor!r} no sobrevive a la ida y vuelta por YAML ({texto!r})")
        overrides.append(f"{clave}={texto}")
    return overrides


def cfg_del_ensayo(cfg_base: dict, params: dict[str, object]) -> dict:
    """Copia de `cfg_base` con los `params` del ensayo. ValueError si una clave no existe o el resultado no es válido."""
    cfg = apply_overrides(cfg_base, a_overrides(params))
    rd.validar_config(cfg)
    return cfg


# ================================================================================================= un ensayo (S3, S7)

def es_divergencia(error: BaseException) -> bool:
    """True si `error` es una divergencia del entrenamiento (pérdida o pronóstico no finitos), no un error de datos o config."""
    return isinstance(error, ValueError) and any(p.search(str(error)) for p in PATRONES_DIVERGENCIA)


def evaluar_ensayo(cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion, semilla: int) -> dict:
    """Un ensayo: curva → red nueva con `mejor_epoca` → 9 orígenes de validación → MASE «TODAS» (valor a minimizar).

    ValueError de divergencia si la pérdida, el pronóstico o la MASE no son finitos (ver `es_divergencia`).
    """
    comienzo = time.perf_counter()
    curva = rd.curva_de_aprendizaje(cfg, serie, calendario, particion, semilla)
    red = rd.fabrica_red(cfg, particion.fin_busqueda, curva["mejor_epoca"], semilla)
    metricas = rd.evaluar_en_validacion(red, cfg, serie, calendario, particion)
    valor = float(metricas[ev.TODAS]["mase"])
    if not math.isfinite(valor):
        raise ValueError(f"La MASE de validación no es finita ({valor}): el ensayo divergió; baja el rango de lr")
    return {"valor": valor, "metricas": metricas, "mejor_epoca": curva["mejor_epoca"], "epoca_parada": curva["epoca_parada"],
            "n_parametros": red.n_parametros(), "tiempo_s": time.perf_counter() - comienzo}


def _ensayo_fallido(numero: int, params: dict, error: ValueError, tiempo_s: float) -> dict:
    """Registro de un ensayo que divergió: cuenta en el presupuesto y nunca puede ser el mejor."""
    return {"numero": numero, "params": params, "estado": "fallido", "mensaje": str(error), "valor": None, "tiempo_s": tiempo_s}


def _linea_de_avance(familia: str, ensayo: dict) -> str:
    """Una línea por ensayo para el log: número, estado, MASE, épocas, tiempo y params."""
    resto = ", ".join(a_overrides(ensayo["params"]))
    if ensayo["estado"] == "fallido":
        return f"[{familia}] ensayo {ensayo['numero']:>2} fallido {ensayo['tiempo_s']:.0f} s: {ensayo['mensaje']} | {resto}"
    return (f"[{familia}] ensayo {ensayo['numero']:>2} completado MASE {ensayo['valor']:.4f} épocas "
            f"{ensayo['mejor_epoca']}/{ensayo['epoca_parada']} {ensayo['tiempo_s']:.0f} s | {resto}")


def crear_estudio(semilla: int) -> optuna.Study:
    """Estudio de Optuna en memoria: TPE con semilla fija, minimizar, SIN podado (S1).

    No se poda porque comparar pérdidas por época entre ensayos no es válido (la NLL de Poisson y la de la binomial negativa no
    están en la misma escala). `NopPruner` lo deja explícito y evita que se active el `MedianPruner` por defecto si alguien
    agregara `trial.report`; sin `report` ese podador nunca podaría.
    """
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    sampler = optuna.samplers.TPESampler(seed=validar_entero(semilla, "busqueda.semilla_sampler"))
    return optuna.create_study(direction="minimize", sampler=sampler, pruner=optuna.pruners.NopPruner())


def info_sampler(estudio: optuna.Study, semilla: int) -> dict:
    """Lo que hay que saber del sampler para reproducir la búsqueda, leído del Optuna instalado (no de memoria).

    `n_ensayos_arranque` = el defecto de `TPESampler.__init__` (no `hyperopt_parameters()`, que describe otra receta);
    `multivariate` = el valor EFECTIVO que Optuna usa con este estudio (`_is_multivariate`).
    """
    arranque = inspect.signature(optuna.samplers.TPESampler.__init__).parameters["n_startup_trials"].default
    return {"nombre": type(estudio.sampler).__name__, "semilla": semilla, "version_optuna": optuna.__version__,
            "multivariate": estudio.sampler._is_multivariate(estudio), "n_ensayos_arranque": arranque,
            "pruner": type(estudio.pruner).__name__}


def _sin_aviso(_: dict) -> None:
    """`al_avanzar` por defecto: no hace nada."""


def correr_ensayos(cfg: dict, familia: str, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion,
                   al_avanzar: Callable[[dict], None] = _sin_aviso) -> tuple[optuna.Study, list[dict]]:
    """Los `busqueda.n_ensayos` ensayos de la familia, por número. `al_avanzar({"ensayos", "top3_reevaluacion"})` tras cada uno.

    `sugerir` y `cfg_del_ensayo` quedan fuera del try: un error de config detiene la búsqueda. Una divergencia se registra y
    se marca como podada; cualquier otro `ValueError` se propaga.
    """
    espacio = espacio_de_familia(cfg, familia)
    estudio = crear_estudio(cfg["busqueda"]["semilla_sampler"])
    ensayos: list[dict] = []
    semilla_base = cfg["semillas"]["base_seed"]  # S4: todos los ensayos usan la misma semilla

    def registrar(ensayo: dict) -> None:
        ensayos.append(ensayo)
        print(_linea_de_avance(familia, ensayo), flush=True)
        al_avanzar({"ensayos": ensayos, "top3_reevaluacion": []})

    def objetivo(trial: optuna.Trial) -> float:
        params = sugerir(trial, espacio)
        cfg_ensayo = cfg_del_ensayo(cfg, params)
        inicio = time.perf_counter()
        try:
            salida = evaluar_ensayo(cfg_ensayo, serie, calendario, particion, semilla_base)
        except ValueError as error:
            if not es_divergencia(error):
                raise
            registrar(_ensayo_fallido(trial.number, params, error, time.perf_counter() - inicio))
            raise optuna.TrialPruned() from error
        registrar({"numero": trial.number, "params": params, "estado": "completado", **salida})
        return salida["valor"]

    estudio.optimize(objetivo, n_trials=cfg["busqueda"]["n_ensayos"], n_jobs=1, show_progress_bar=False)
    return estudio, ensayos


# ================================================================================================= reevaluación (S5, C1)

def mejores_ensayos(cfg: dict, ensayos: list[dict]) -> list[dict]:
    """Los `top_reevaluar` ensayos completados de menor MASE (empate: menor número); si hay menos, los que haya."""
    validos = sorted((e for e in ensayos if e["estado"] == "completado"), key=lambda e: (e["valor"], e["numero"]))
    if not validos:
        raise ValueError(f"Los {len(ensayos)} ensayos fallaron (pérdida o pronóstico no finitos): reduce el rango de "
                         "entrenamiento.lr o de busqueda.espacio en configs/m1/hpo.yaml")
    return validos[: cfg["busqueda"]["top_reevaluar"]]


def _correr_semilla(cfg_ensayo: dict, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion, run_id: int,
                    semilla: int, ensayo: dict) -> dict:
    """Reentrena el ensayo con una semilla. La de run_id = 0 debe dar EXACTAMENTE el valor del ensayo (R10): si no, error."""
    inicio = time.perf_counter()
    try:
        salida = evaluar_ensayo(cfg_ensayo, serie, calendario, particion, semilla)
    except ValueError as error:
        if not es_divergencia(error):
            raise
        if run_id == 0:
            raise ValueError(f"run_id = 0 no reproduce el ensayo {ensayo['numero']}: ahora diverge ({error}). Misma máquina, "
                             "mismos datos, `hilos` y versión de torch (R10)") from error
        return {"run_id": run_id, "semilla": semilla, "estado": "fallido", "mensaje": str(error), "valor": None,
                "tiempo_s": time.perf_counter() - inicio}
    if run_id == 0 and salida["valor"] != ensayo["valor"]:
        raise ValueError(f"run_id = 0 no reproduce el valor del ensayo {ensayo['numero']}: {salida['valor']!r} frente a "
                         f"{ensayo['valor']!r}. Revisa que la máquina, los datos, `hilos` y la versión de torch sean los mismos (R10)")
    return {"run_id": run_id, "semilla": semilla, **{c: salida[c] for c in CAMPOS_SEMILLA}}


def _resumir_semillas(semillas: list[dict]) -> dict:
    """Estado y estadísticos de un candidato: media, desviación muestral (ddof = 1; con una semilla 0.0), mejor y peor.

    `media_sin_run_id_0` (media de los run_id >= 1) informa del sesgo de selección, porque run_id 0 es la semilla que llevó el
    ensayo al top; NO se usa para elegir.
    """
    epocas = [s["mejor_epoca"] for s in semillas if s.get("estado") != "fallido"]
    if len(epocas) < len(semillas):  # alguna semilla divergió: el candidato se registra pero no puede ganar
        return {"estado": "fallido", "mase_media": None, "desviacion": None, "mejor": None, "peor": None,
                "media_sin_run_id_0": None, "mejores_epocas": epocas}
    valores = [s["valor"] for s in semillas]
    return {"estado": "completado", "mase_media": float(np.mean(valores)),
            "desviacion": float(np.std(valores, ddof=1)) if len(valores) > 1 else 0.0,
            "mejor": min(valores), "peor": max(valores),
            "media_sin_run_id_0": float(np.mean(valores[1:])) if len(valores) > 1 else None, "mejores_epocas": epocas}


def reevaluar_mejores(cfg: dict, ensayos: list[dict], serie: pd.DataFrame, calendario: pd.DataFrame,
                      particion: ev.Particion, al_avanzar: Callable[[list[dict]], None] = lambda candidatos: None) -> list[dict]:
    """Reentrena los mejores ensayos con `semillas_reevaluar` semillas (`base_seed + run_id`), cada una con su curva.

    Devuelve un candidato por ensayo: {numero, estado, semillas: [...], mase_media, desviacion, mejor, peor, mejores_epocas}.
    `al_avanzar(candidatos)` se llama tras cada semilla (el último candidato aún sin estadísticos: estado "en_curso").
    """
    semillas = seeds_for_runs(cfg["semillas"]["base_seed"], cfg["busqueda"]["semillas_reevaluar"])
    candidatos: list[dict] = []
    for ensayo in mejores_ensayos(cfg, ensayos):
        candidato = {"numero": ensayo["numero"], "estado": "en_curso", "semillas": []}
        candidatos.append(candidato)
        cfg_ensayo = cfg_del_ensayo(cfg, ensayo["params"])
        for run_id, semilla in enumerate(semillas):
            candidato["semillas"].append(_correr_semilla(cfg_ensayo, serie, calendario, particion, run_id, semilla, ensayo))
            print(f"[reevaluación] ensayo {ensayo['numero']:>2} run_id {run_id} semilla {semilla} "
                  f"valor {candidato['semillas'][-1]['valor']}", flush=True)
            al_avanzar(candidatos)
        candidato.update(_resumir_semillas(candidato["semillas"]))
    return candidatos


def elegir_ganadora(cfg: dict, candidatos: list[dict], ensayos: list[dict]) -> dict:
    """Candidato de menor MASE media (empate: menor número de ensayo); uno con una semilla fallida no puede ganar."""
    validos = [c for c in candidatos if c["estado"] == "completado"]
    if not validos:
        raise ValueError(f"Ninguno de los candidatos terminó sus {cfg['busqueda']['semillas_reevaluar']} semillas sin "
                         "divergir: baja el rango de entrenamiento.lr o sube busqueda.top_reevaluar")
    ganador = min(validos, key=lambda c: (c["mase_media"], c["numero"]))
    params = next(e["params"] for e in ensayos if e["numero"] == ganador["numero"])
    return {"numero": ganador["numero"], "params": params, "overrides": a_overrides(params),
            "mase_media": ganador["mase_media"], "desviacion": ganador["desviacion"], "regla_epocas": REGLA_EPOCAS}


def buscar_familia(cfg: dict, familia: str, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion,
                   al_avanzar: Callable[[dict], None] = _sin_aviso) -> dict:
    """Una familia completa: `n_ensayos` ensayos + reevaluación de los mejores + ganadora + presupuesto.

    `al_avanzar({"ensayos", "top3_reevaluacion"})` se llama tras cada ensayo y cada semilla (para el archivo parcial). La
    clave `top3_reevaluacion` conserva el nombre de la spec aunque su largo es `busqueda.top_reevaluar`.
    """
    inicio = time.perf_counter()
    estudio, ensayos = correr_ensayos(cfg, familia, serie, calendario, particion, al_avanzar)
    candidatos = reevaluar_mejores(cfg, ensayos, serie, calendario, particion,
                                   al_avanzar=lambda c: al_avanzar({"ensayos": ensayos, "top3_reevaluacion": c}))
    sampler = info_sampler(estudio, cfg["busqueda"]["semilla_sampler"])
    presupuesto = {"n_configuraciones": len(ensayos),
                   "n_entrenamientos": len(ensayos) + sum(len(c["semillas"]) for c in candidatos),
                   "tiempo_total_s": time.perf_counter() - inicio, "nota": NOTA_PRESUPUESTO}
    return {"sampler": sampler, "n_ensayos_arranque": sampler["n_ensayos_arranque"], "ensayos": ensayos,
            "top3_reevaluacion": candidatos, "ganadora": elegir_ganadora(cfg, candidatos, ensayos), "presupuesto": presupuesto}


# ================================================================================================= huella y evidencia (S9)

def _sha256_canonico(obj: object) -> str:
    """SHA-256 del JSON canónico de `obj` (claves ordenadas, sin espacios, UTF-8)."""
    texto = json.dumps(to_jsonable(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def huella_busqueda(particion: ev.Particion, cfg: dict) -> str:
    """SHA-256 de lo que define la búsqueda y la huella de la partición NO cubre (esa solo cubre la prueba): sin nada de la prueba."""
    return _sha256_canonico({
        "inicio_entrenamiento": str(particion.inicio_entrenamiento), "fin_busqueda": str(particion.fin_busqueda),
        "fin_entrenamiento": str(particion.fin_entrenamiento),
        "origenes_validacion": [str(o) for o in particion.origenes_validacion], "horizonte": particion.horizonte,
        "cuantiles": cfg["cuantiles"]})


def _huella_config(cfg: dict) -> str:
    """SHA-256 canónico de la config RESUELTA (con la herencia y los `--set` aplicados), no del archivo YAML: el nombre
    `hpo_yaml_sha256` es el de la spec. Sin `busqueda.familias` ni `salida`: dos terminales con una familia cada una coinciden."""
    resuelta = copy.deepcopy(cfg)
    resuelta["busqueda"].pop("familias")
    resuelta.pop("salida")
    return _sha256_canonico(resuelta)


def huella_codigo(carpeta: Path = CARPETA_CODIGO) -> str:
    """SHA-256 canónico del contenido de los .py de `ARCHIVOS_DE_CODIGO` (con los saltos de línea normalizados a `\\n`, para
    que Windows y Linux den lo mismo): otro código entre dos familias de una misma búsqueda no se mezcla (C2)."""
    contenidos = {n: hashlib.sha256((carpeta / f"{n}.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                  for n in ARCHIVOS_DE_CODIGO}
    return _sha256_canonico(contenidos)


def evidencia(cfg: dict, particion: ev.Particion) -> dict:
    """Bloque `evidencia` de `hpo_ensayos.json` (núcleo §5.9, S9). Lee los datos solo para su huella.

    `hpo_yaml_sha256` es el hash canónico de la config RESUELTA (ver `_huella_config`), no el del archivo.
    """
    datos, entorno = cfg["datos"], rd.entorno(cfg)
    return {"busqueda_sha256": huella_busqueda(particion, cfg), "particion_sha256": particion.huella(),
            "demanda_diaria_sha256": rd.sha256(datos["diaria"]), "calendario_sha256": rd.sha256(datos["calendario"]),
            "hpo_yaml_sha256": _huella_config(cfg), "codigo_sha256": huella_codigo(),
            "version_torch": entorno["version_torch"], "version_optuna": optuna.__version__, "version_numpy": np.__version__,
            "version_pandas": pd.__version__, "hilos": entorno["hilos"], "device": cfg["device"]}


# ================================================================================================= salida (S10, C2)

def comprobar_archivo_existente(carpeta: Path, evidencia_nueva: dict) -> None:
    """ValueError si `hpo_ensayos.json` es de la MISMA búsqueda pero la evidencia difiere en algún campo; con otra búsqueda
    (o sin archivo) no hace nada: el archivo se reemplazará."""
    ruta = carpeta / ARCHIVO
    if not ruta.is_file():
        return
    previa = load_json(ruta).get("evidencia", {})
    if previa.get("busqueda_sha256") != evidencia_nueva["busqueda_sha256"]:
        return
    difieren = [f"{c}: archivo {previa.get(c)!r} frente a esta corrida {evidencia_nueva[c]!r}"
                for c in CAMPOS_EVIDENCIA if previa.get(c) != evidencia_nueva[c]]
    if difieren:
        raise ValueError(f"{ruta} es de la misma búsqueda (mismo busqueda_sha256) pero difiere en: {'; '.join(difieren)}. No se "
                         "mezclan familias de corridas distintas: borra el archivo para repetir la búsqueda o usa otra "
                         "carpeta (--set salida.carpeta=...)")


def escribir_parcial(carpeta: Path, familia: str, contenido: dict, evidencia_nueva: dict) -> None:
    """`hpo_ensayos.parcial_<familia>.json` con la evidencia y el avance: sirve para no perder lo ya corrido si la máquina se
    apaga, pero nada lo reanuda (hay que repetir la búsqueda; el parcial solo permite ver o rescatar lo hecho)."""
    save_json(carpeta / f"{PREFIJO_PARCIAL}{familia}.json", {"evidencia": evidencia_nueva, "familia": familia, **contenido})


def borrar_parcial_si_esta_en_el_final(carpeta: Path, familia: str) -> None:
    """Relee `hpo_ensayos.json` y borra el parcial de la familia solo si la familia ya está en él."""
    final = carpeta / ARCHIVO
    if final.is_file() and familia in load_json(final).get("familias", {}):
        (carpeta / f"{PREFIJO_PARCIAL}{familia}.json").unlink(missing_ok=True)


def _en_orden_estable(por_familia: dict) -> dict:
    """Las familias en el orden de FAMILIAS, no en el de llegada."""
    return {f: por_familia[f] for f in FAMILIAS if f in por_familia}


@contextmanager
def candado(carpeta: Path) -> Iterator[None]:
    """Candado de archivo entre procesos: crea `hpo_ensayos.json.lock` con `O_CREAT | O_EXCL` (falla si ya existe; portable
    Linux/Windows, sin dependencias). Reintenta cada `PAUSA_CANDADO_S` hasta `ESPERA_CANDADO_S` y siempre lo libera al salir.

    Si no lo consigue, ValueError que dice qué archivo borrar (un proceso que murió sin liberarlo); el parcial sigue ahí.
    """
    ruta = carpeta / ARCHIVO_CANDADO
    limite = time.monotonic() + ESPERA_CANDADO_S
    carpeta.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            os.close(os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            if time.monotonic() >= limite:
                raise ValueError(f"No se consiguió el candado {ruta} tras esperar: otro proceso escribe {ARCHIVO} o murió sin "
                                 f"liberarlo. Si ya no corre ninguno, borra {ruta} y repite; el parcial "
                                 f"{PREFIJO_PARCIAL}<familia>.json sigue ahí") from None
            time.sleep(PAUSA_CANDADO_S)
    try:
        yield
    finally:
        ruta.unlink(missing_ok=True)


def escribir_familia(carpeta: Path, familia: str, contenido: dict, presupuesto: dict, evidencia_nueva: dict) -> None:
    """Agrega `familia` a `hpo_ensayos.json` bajo `candado` (dos terminales a la vez): relee, vuelve a comprobar la evidencia y
    escribe de forma atómica. Conserva la otra familia si es la misma búsqueda; si no, reemplaza el archivo. Si la evidencia
    ya no coincide, ValueError SIN tocar el archivo ni el parcial."""
    ruta = carpeta / ARCHIVO
    with candado(carpeta):
        comprobar_archivo_existente(carpeta, evidencia_nueva)
        previo = load_json(ruta) if ruta.is_file() else {}
        misma = previo.get("evidencia", {}).get("busqueda_sha256") == evidencia_nueva["busqueda_sha256"]
        familias = {**(previo["familias"] if misma else {}), familia: contenido}
        presupuestos = {**(previo["presupuesto"] if misma else {}), familia: presupuesto}
        save_json(ruta, {"evidencia": evidencia_nueva, "presupuesto": _en_orden_estable(presupuestos),
                         "familias": _en_orden_estable(familias), "nota": NOTA})
        borrar_parcial_si_esta_en_el_final(carpeta, familia)


def _resumen(familia: str, fam: dict) -> str:
    """Resumen de una familia para el log al terminar."""
    g, p = fam["ganadora"], fam["presupuesto"]
    return (f"[{familia}] ganadora: ensayo {g['numero']}, MASE de validación {g['mase_media']:.4f} ± {g['desviacion']:.4f} "
            f"(media ± desviación de {len(fam['top3_reevaluacion'][0]['semillas'])} semillas); {p['n_configuraciones']} "
            f"configuraciones, {p['n_entrenamientos']} entrenamientos, {p['tiempo_total_s']:.0f} s")


def main(cfg: dict) -> int:
    """Corre la búsqueda de cada familia de `busqueda.familias` y escribe `<salida.carpeta>/hpo_ensayos.json`.

    Valida la config y la partición oficial y comprueba el archivo existente ANTES de leer datos o entrenar. Nunca evalúa la
    prueba y recorta la serie a `fecha <= fin_entrenamiento` antes de buscar. `run.py` ya imprime la config resuelta.
    """
    validar_busqueda(cfg)
    particion = rd.particion_oficial(cfg)
    evidencia_nueva, carpeta = evidencia(cfg, particion), Path(cfg["salida"]["carpeta"])
    comprobar_archivo_existente(carpeta, evidencia_nueva)
    serie, calendario = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
    serie = serie[pd.to_datetime(serie["fecha"]) <= pd.Timestamp(particion.fin_entrenamiento)]  # la búsqueda no recibe la prueba
    for familia in (f for f in FAMILIAS if f in cfg["busqueda"]["familias"]):
        fam = buscar_familia(cfg, familia, serie, calendario, particion,
                             al_avanzar=lambda parcial, f=familia: escribir_parcial(carpeta, f, parcial, evidencia_nueva))
        escribir_familia(carpeta, familia, {c: v for c, v in fam.items() if c != "presupuesto"}, fam["presupuesto"],
                         evidencia_nueva)
        print(_resumen(familia, fam), flush=True)
    print("La MASE de validación es optimista (la época y la configuración se eligen con esos días): no se compara con las "
          "referencias.")
    return 0
