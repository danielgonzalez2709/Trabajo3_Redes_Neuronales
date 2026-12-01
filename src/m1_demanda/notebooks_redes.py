"""Apoyo del notebook `02_m1_redes` (AN-8, X12): la demo en vivo de las redes de M1 y su comparación con lo oficial.

Los notebooks no calculan nada (núcleo §5.10): cada celda llama a una función de este módulo, y todo número sale de un archivo
(`summary.json`, `semillas/*.json`, `mejor_red.json`, `pred_test_<modelo>.parquet`), nunca está escrito a mano. La demo escribe
en dos carpetas temporales que terminan en `_demo` (E1) y nunca toca `results/` ni `models/` versionados.

`correr_demo_redes` es lo único que importa torch (a través de `experimento`), y solo cuando se corre la demo.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import shutil
import tempfile
import warnings
from pathlib import Path

import pandas as pd

from src.comun.config import load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda.notebooks_m1 import imprimir_bloques, mostrar_tabla  # noqa: F401 - las celdas los llaman desde aquí

RAIZ = Path(__file__).resolve().parents[2]
CONFIG_OFICIAL = RAIZ / "configs" / "m1" / "experimento.yaml"  # su `experimento.carpeta` es la corrida oficial
SUFIJO_DEMO = "_demo"                                          # E1: las carpetas de la demo terminan así
ROTULO_TEMPORAL = "<carpeta temporal>"
ORDEN_OFICIAL = ("red_gru", "red_mlp", "regresion_calendario", "ingenuo_estacional")
CUANTIL_COBERTURA = 0.9
CUANTIL_PRONOSTICO = 0.9
PLANTILLA_SEMILLA = "{modelo}_seed{run_id}.json"
COLUMNAS_DEMO = ["modelo", "semilla", "MASE", "cobertura_P90", "épocas", "segundos"]
COLUMNAS_OFICIAL = ["modelo", "MASE media", "desviación", "cobertura_P90", "semillas"]
COLUMNAS_COMPARACION = ["modelo", "run_id", "MASE demo", "MASE oficial", "diferencia", "desviación oficial"]
COLUMNAS_PRONOSTICO = ["fecha", "h", "punto", "P90", "y"]


# ------------------------------------------------------------------------------------------------ carpetas oficiales

def carpeta_oficial() -> Path:
    """Carpeta de la corrida oficial: `experimento.carpeta` de `configs/m1/experimento.yaml`, desde la raíz del repo."""
    return RAIZ / load_config(CONFIG_OFICIAL)["experimento"]["carpeta"]


def _carpeta_de(fuente: str | Path | dict | None) -> Path:
    """`None` → la oficial; un dict → su `experimento.carpeta`; una ruta → ella (o la carpeta del `summary.json` dado)."""
    if fuente is None:
        return carpeta_oficial()
    if isinstance(fuente, dict):
        return RAIZ / fuente["experimento"]["carpeta"]
    ruta = Path(fuente)
    return ruta.parent if ruta.suffix == ".json" else ruta


def _leer(ruta: Path) -> dict:
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta {ruta}: corre la corrida oficial (python run.py m1 --config configs/m1/experimento.yaml)")
    return json.loads(ruta.read_text(encoding="utf-8"))


def nombre_de_red(cfg: dict) -> str:
    """`red_<tipo>` de la config (el nombre con el que la demo guarda sus archivos)."""
    return f"red_{cfg['modelo']['tipo']}"


# ------------------------------------------------------------------------------------------------ la demo en vivo

def _sin_rutas_temporales(texto: str, temporales: list[Path]) -> str:
    """Lo impreso queda en el .ipynb versionado: la ruta temporal (con el usuario del equipo) va con un rótulo."""
    for ruta in temporales:
        texto = texto.replace(str(ruta), ROTULO_TEMPORAL)
    return texto


def correr_demo_redes(cfg: dict, carpeta: str | Path | None = None) -> Path:
    """Corre la demo en vivo (`experimento.main`, modo `redes: null`) con la config dada y devuelve la carpeta de resultados.

    Copia `cfg` y pone `experimento.carpeta` y `experimento.modelos` en dos carpetas temporales DISTINTAS que terminan en `_demo`
    (E1); con `carpeta` los resultados van ahí (debe terminar en `_demo`). La cfg original no cambia y nada versionado se toca.
    Lo impreso no muestra rutas temporales.
    """
    with warnings.catch_warnings():  # tqdm avisa con la ruta del equipo (y quedaría en el .ipynb versionado)
        warnings.filterwarnings("ignore", message="IProgress not found")
        from src.m1_demanda import experimento  # importa torch: solo aquí

    c = copy.deepcopy(cfg)
    resultados = Path(carpeta) if carpeta else Path(tempfile.mkdtemp(prefix="m1_", suffix=SUFIJO_DEMO))
    resultados.mkdir(parents=True, exist_ok=True)
    modelos = Path(tempfile.mkdtemp(prefix="m1_modelos_", suffix=SUFIJO_DEMO))
    c["experimento"]["carpeta"], c["experimento"]["modelos"] = str(resultados.resolve()), str(modelos.resolve())
    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida):
            experimento.main(c)
    finally:
        print(_sin_rutas_temporales(salida.getvalue(), [resultados.resolve(), resultados, modelos.resolve(), modelos]), end="")
        shutil.rmtree(modelos, ignore_errors=True)  # los `.pt` de la demo no se usan después
    return resultados


def _archivos_de_semilla(carpeta: Path) -> list[Path]:
    return sorted((carpeta / "semillas").glob("red_*_seed*.json"))


def resultado_demo(carpeta: str | Path) -> pd.DataFrame:
    """Tabla de la demo: un renglón por semilla de la red (modelo, semilla, MASE, cobertura P90, épocas, segundos) y uno por
    referencia (regresión e ingenuo) con su MASE y cobertura de la corrida oficial del `summary.json` de la demo."""
    c = Path(carpeta)
    resumen = _leer(c / "summary.json")
    clave = f"cobertura_q{CUANTIL_COBERTURA:g}"
    filas, redes = [], set()
    for archivo in _archivos_de_semilla(c):
        doc = _leer(archivo)
        redes.add(doc["modelo"])
        filas.append({"modelo": doc["modelo"], "semilla": doc["semilla"], "MASE": doc["metricas"]["TODAS"]["mase"],
                      "cobertura_P90": doc["metricas"]["TODAS"][clave], "épocas": doc["epocas"],
                      "segundos": round(doc["tiempo_s"], 1)})
    for nombre, bloque in resumen["modelos"].items():
        if nombre not in redes:
            filas.append({"modelo": nombre, "semilla": None, "MASE": bloque["TODAS"]["mase"]["media"],
                          "cobertura_P90": bloque["TODAS"][clave]["media"], "épocas": None, "segundos": None})
    return pd.DataFrame(filas, columns=COLUMNAS_DEMO).astype({"semilla": "Int64", "épocas": "Int64"})  # las referencias no tienen


# ------------------------------------------------------------------------------------------------ corrida oficial

def tabla_oficial(fuente: str | Path | dict | None = None) -> pd.DataFrame:
    """De `summary.json`: MASE media ± desviación entre semillas y cobertura del P90 de GRU, MLP, regresión e ingenuo.

    `fuente`: `None` (la corrida oficial), una config (su `experimento.carpeta`) o la ruta de una carpeta o de un `summary.json`.
    """
    resumen = _leer(_carpeta_de(fuente) / "summary.json")
    nombres = [n for n in ORDEN_OFICIAL if n in resumen["modelos"]]
    nombres += [n for n in resumen["modelos"] if n not in nombres]
    clave = f"cobertura_q{CUANTIL_COBERTURA:g}"
    filas = [{"modelo": n, "MASE media": resumen["modelos"][n]["TODAS"]["mase"]["media"],
              "desviación": resumen["modelos"][n]["TODAS"]["mase"]["desviacion"],
              "cobertura_P90": resumen["modelos"][n]["TODAS"][clave]["media"], "semillas": resumen["modelos"][n]["n_semillas"]}
             for n in nombres]
    return pd.DataFrame(filas, columns=COLUMNAS_OFICIAL)


def semilla_oficial(modelo: str, run_id: int, fuente: str | Path | dict | None = None) -> float:
    """MASE (TODAS) de la semilla `run_id` de `modelo` en la corrida oficial (`semillas/<modelo>_seed<k>.json`)."""
    ruta = _carpeta_de(fuente) / "semillas" / PLANTILLA_SEMILLA.format(modelo=modelo, run_id=run_id)
    return _leer(ruta)["metricas"]["TODAS"]["mase"]


def frente_a_la_oficial(carpeta_demo: str | Path, fuente: str | Path | dict | None = None) -> pd.DataFrame:
    """Cada semilla de la demo contra la MISMA semilla (`run_id`) de la misma red en la corrida oficial, con la desviación entre
    las semillas oficiales para saber si la diferencia de UNA semilla es grande o chica. Todo sale de archivos.

    Con los hiperparámetros por defecto se espera la misma MASE en la máquina de la corrida oficial; con un cambio, no. Si esa red o
    esa semilla no está en la corrida oficial (p. ej. `modelo.tipo=lstm`), las columnas oficiales quedan en NaN.
    """
    oficial = _carpeta_de(fuente)
    resumen = _leer(oficial / "summary.json")
    filas = []
    for archivo in _archivos_de_semilla(Path(carpeta_demo)):
        doc = _leer(archivo)
        mase = doc["metricas"]["TODAS"]["mase"]
        existe = (oficial / "semillas" / PLANTILLA_SEMILLA.format(modelo=doc["modelo"], run_id=doc["run_id"])).is_file()
        ref = semilla_oficial(doc["modelo"], doc["run_id"], oficial) if existe else float("nan")
        bloque = resumen["modelos"].get(doc["modelo"])
        filas.append({"modelo": doc["modelo"], "run_id": doc["run_id"], "MASE demo": mase, "MASE oficial": ref,
                      "diferencia": mase - ref,
                      "desviación oficial": bloque["TODAS"]["mase"]["desviacion"] if bloque else float("nan")})
    return pd.DataFrame(filas, columns=COLUMNAS_COMPARACION)


# ------------------------------------------------------------------------------------------------ pronóstico de una ruta

def modelo_exportado(fuente: str | Path | dict | None = None) -> str:
    """El modelo de `mejor_red.json` (el que usa la app)."""
    return _leer(_carpeta_de(fuente) / "mejor_red.json")["modelo"]


def pronostico_ruta(ruta_id: str, fuente: str | Path | dict | None = None) -> pd.DataFrame:
    """Los 30 días pronosticados de `ruta_id` por el modelo de `mejor_red.json`, desde el último origen de la partición oficial.

    De `pred_test_<modelo>.parquet`: fecha, h, punto, P90 y lo real `y` (los datos terminan el 31-dic-2023, así que ya ocurrió).
    ValueError si la ruta no está o si el archivo no trae exactamente los 30 días.
    """
    carpeta = _carpeta_de(fuente)
    pred = pd.read_parquet(carpeta / f"{ev.PREFIJO_ARCHIVO}{modelo_exportado(carpeta)}.parquet")
    particion = ev.construir_particion(load_config(CONFIG_OFICIAL))
    origen, horizonte = particion.origenes_prueba[-1], particion.horizonte
    sel = pred[(pd.to_datetime(pred["origen"]) == pd.Timestamp(origen)) & (pred["ruta_id"] == ruta_id)]
    if sel.empty:
        raise ValueError(f"No hay pronóstico de la ruta {ruta_id!r} con origen {origen}: las rutas son "
                         f"{sorted(pred['ruta_id'].unique())}")
    sel = sel.sort_values("h")
    if list(sel["h"]) != list(range(1, horizonte + 1)):
        raise ValueError(f"El pronóstico de {ruta_id} no trae los horizontes 1..{horizonte}")
    p90 = f"q{CUANTIL_PRONOSTICO:g}"
    return pd.DataFrame({"fecha": sel["fecha"].astype(str).to_numpy(), "h": sel["h"].to_numpy(), "punto": sel["punto"].to_numpy(),
                         "P90": sel[p90].to_numpy(), "y": sel["y"].to_numpy()}, columns=COLUMNAS_PRONOSTICO)


def rutas_del_pronostico(fuente: str | Path | dict | None = None) -> list[str]:
    """Las rutas que trae `pred_test_<mejor modelo>.parquet`, para elegir una."""
    carpeta = _carpeta_de(fuente)
    pred = pd.read_parquet(carpeta / f"{ev.PREFIJO_ARCHIVO}{modelo_exportado(carpeta)}.parquet", columns=["ruta_id"])
    return sorted(pred["ruta_id"].unique())


__all__ = [
    "carpeta_oficial", "correr_demo_redes", "frente_a_la_oficial", "imprimir_bloques", "modelo_exportado", "mostrar_tabla",
    "nombre_de_red", "pronostico_ruta", "resultado_demo", "rutas_del_pronostico", "semilla_oficial", "tabla_oficial",
]
