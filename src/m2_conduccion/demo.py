"""M2 — demo en vivo en CPU (JO-10, parte 1; ``python run.py m2 --config configs/m2/demo.yaml``).

Encadena la etapa ``semillas`` (JO-6) de las dos redes, sin duplicar su lógica: para cada red toma la config de semillas (que
``hereda`` de la búsqueda y trae los hiperparámetros ELEGIDOS, sin búsqueda nueva), la achica con los bloques ``entrada``,
``entrenamiento`` y ``semillas`` de la config de la demo y redirige TODA su salida a ``salida.carpeta`` (una sola clave):

    <salida.carpeta>/summary.json, semillas/, curvas/, arquitectura/, modelos/<red>.pt, resumen_demo.json

Qué mide la demo: F1 macro y exactitud de las redes entrenadas con un submuestreo de ``entrada.max_por_clase`` imágenes por
clase (el mismo máximo se aplica a train, validación y prueba), pocas épocas y pocas semillas (``base_seed + run_id``, núcleo
§7.1). La prueba solo se evalúa (una vez por corrida); no elige nada. Imprime una tabla frente a los resultados REALES de
``salida.referencia`` (30 semillas, todas las imágenes, GPU): la demo no los reemplaza ni se compara en igualdad con ellos.
La regresión logística no se recalcula (necesita la caché de características de toda la base): se lee del resumen guardado.

No reanuda (D16 de JO-6 no aplica aquí): cada corrida reentrena, para que el tiempo de la demo sea siempre el mismo. Se niega
a escribir sobre lo versionado (la carpeta de salida de las configs de semillas y todo lo que la contenga).
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import re
import time
from pathlib import Path

from src.comun import config, results, seeds
from src.m2_conduccion import semillas
from src.m2_conduccion.marca_demo import linea_resumen

NOTA = ("La demo usa un submuestreo y pocas épocas: no reemplaza ni se compara en igualdad con los resultados reales "
        "(30 semillas, todas las imágenes, GPU).")

_AVANCE = re.compile(r"^  \w+ corrida \d+ \(semilla \d+\)")           # formato de ``semillas`` por corrida


# --------------------------------------------------------------------------- validación
def modelos_activos(cfg: dict) -> list[str]:
    """Nombres de las redes con ``modelos.<red>.ejecutar`` verdadero, en el orden de la config."""
    return [n for n, m in cfg["modelos"].items() if m["ejecutar"]]


def rutas_salida(cfg: dict) -> dict:
    """Todas las rutas de salida de la demo, derivadas de ``salida.carpeta`` (la única clave que hay que redirigir)."""
    carpeta = Path(cfg["salida"]["carpeta"])
    return {"carpeta": carpeta, "summary": carpeta / "summary.json", "modelos": carpeta / "modelos",
            "tabla": carpeta / "resumen_demo.json"}


def _config_base(cfg: dict, nombre: str) -> dict:
    return config.load_config(cfg["modelos"][nombre]["config"])


def _leer_json(ruta: Path) -> dict:
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"no existe {ruta.as_posix()}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _fmt(x: float | None) -> str:
    return "—" if x is None else f"{x:.3f}"


def _media(entrada: dict, metrica: str) -> float:
    return entrada["metricas"][metrica]["media"]


def validar(cfg: dict) -> None:
    """Falla ANTES de crear o borrar nada: parámetros inválidos, referencia ausente, ningún modelo activo o una carpeta de
    salida que pisaría lo versionado."""
    seeds.validar_entero(cfg["semillas"]["n_corridas"], "semillas.n_corridas", minimo=1)
    seeds.validar_entero(cfg["entrada"]["max_por_clase"], "entrada.max_por_clase", minimo=1)
    if not Path(cfg["salida"]["referencia"]).is_file():
        raise FileNotFoundError(f"no existe el resumen de referencia {cfg['salida']['referencia']} (salida.referencia): "
                                "es el summary.json de los resultados reales de M2")
    activos = modelos_activos(cfg)
    if not activos:
        raise ValueError("modelos.<red>.ejecutar es falso para todas: ningún modelo que correr")
    destino = rutas_salida(cfg)["carpeta"].resolve()
    for nombre in cfg["modelos"]:
        versionada = Path(_config_base(cfg, nombre)["salida"]["carpeta"]).resolve()
        if destino.is_relative_to(versionada) or versionada.is_relative_to(destino):
            raise ValueError(f"salida.carpeta ({cfg['salida']['carpeta']}) coincide con lo versionado ({versionada.as_posix()}) o lo "
                             "contiene: la demo escribe solo en una carpeta propia (p. ej. results/data/m2_demo)")


# --------------------------------------------------------------------------- config de cada red
def config_modelo(cfg: dict, nombre: str) -> dict:
    """Config de ``semillas`` de la red ``nombre`` con los ajustes de la demo y la salida redirigida a ``salida.carpeta``."""
    sub = copy.deepcopy(_config_base(cfg, nombre))
    sub["device"] = cfg["device"]
    sub["semillas"].update(base_seed=cfg["semillas"]["base_seed"], n_corridas=cfg["semillas"]["n_corridas"], run_id_final=0)
    sub["entrada"]["max_por_clase"] = cfg["entrada"]["max_por_clase"]
    sub["entrenamiento"].update(cfg["entrenamiento"])
    ajustes = {k: v for k, v in cfg["modelos"][nombre]["hiperparametros"].items() if v is not None}
    ajenos = sorted(set(ajustes) - set(sub["hiperparametros"]))
    if ajenos:
        raise ValueError(f"modelos.{nombre}.hiperparametros: {ajenos} no son hiperparámetros de {nombre}; "
                         f"opciones: {sorted(sub['hiperparametros'])}")
    sub["hiperparametros"].update(ajustes)
    rutas = rutas_salida(cfg)
    sub["salida"].update(carpeta=rutas["carpeta"].as_posix(), summary=rutas["summary"].as_posix(),
                         modelo=(rutas["modelos"] / f"{nombre}.pt").as_posix(), modelo_clave=nombre, config_destino=None)
    return sub


# --------------------------------------------------------------------------- tabla
def _fila(nombre: str, referencia: dict, demo: dict | None, n_prueba: int | None, tiempo: float | None) -> dict:
    """Una fila de la tabla: ``demo`` es None para la logística (leída de la referencia, no recalculada)."""
    return {"modelo": nombre,
            "f1_macro_demo": None if demo is None else _media(demo, "f1_macro"),
            "exactitud_demo": None if demo is None else _media(demo, "exactitud"),
            "n_corridas_demo": None if demo is None else demo["n_corridas"], "n_prueba_demo": n_prueba,
            "f1_macro_referencia": _media(referencia[nombre], "f1_macro"),
            "exactitud_referencia": _media(referencia[nombre], "exactitud"),
            "n_corridas_referencia": referencia[nombre]["n_corridas"], "tiempo_s": tiempo,
            "nota": "leída del resumen guardado (no se recalcula en la demo)" if demo is None else ""}


def construir_tabla(cfg: dict, subconfigs: dict, tiempos: dict) -> dict:
    """Filas por modelo (logística leída de la referencia; redes de la demo) con las medias de la demo y de la referencia.

    ``subconfigs`` son las configs con las que se corrió cada red (de ahí sale la ruta del JSON de la semilla 0).
    """
    ref_ruta = Path(cfg["salida"]["referencia"])
    referencia = _leer_json(ref_ruta)
    demo_summary = _leer_json(rutas_salida(cfg)["summary"])
    filas = [_fila("logistica", referencia, None, None, None)]
    for nombre, sub in subconfigs.items():
        n_prueba = _leer_json(semillas.ruta_semilla(sub, 0))["metricas_prueba"]["n_prueba"]
        filas.append(_fila(nombre, referencia, demo_summary[nombre], n_prueba, tiempos[nombre]))
    return {"filas": filas, "nota": NOTA, "referencia": ref_ruta.as_posix(), "max_por_clase": cfg["entrada"]["max_por_clase"],
            "epocas_max": cfg["entrenamiento"]["epocas_max"], "device": cfg["device"], "semillas": cfg["semillas"]["n_corridas"]}


def imprimir(tabla: dict) -> None:
    print(f"\nDemo de M2 ({tabla['device']}; {tabla['max_por_clase']} imágenes por clase en train, validación y prueba; "
          f"hasta {tabla['epocas_max']} épocas; {tabla['semillas']} semilla(s)).")
    print(f"{'modelo':<13}{'F1 macro demo':>15}{'exact. demo':>13}{'F1 macro real':>15}{'exact. real':>13}{'s':>8}")
    for r in tabla["filas"]:
        t = "—" if r["tiempo_s"] is None else f"{r['tiempo_s']:.0f}"
        print(f"{r['modelo']:<13}{_fmt(r['f1_macro_demo']):>15}{_fmt(r['exactitud_demo']):>13}{_fmt(r['f1_macro_referencia']):>15}"
              f"{_fmt(r['exactitud_referencia']):>13}{t:>8}")
    print(f"  'real' = {tabla['referencia']}; la logística se lee de ahí (no se recalcula).")
    print(f"  {tabla['nota']}")


# --------------------------------------------------------------------------- experimento
def _reimprimir_avance(salida: str) -> None:
    """Reimprime solo las líneas de avance por corrida de ``semillas.main``.

    El resto (resumen y «tiempo: búsqueda … s») trae el tiempo de la búsqueda real heredado, que no es el de la demo.
    """
    for linea in salida.splitlines():
        if _AVANCE.match(linea):
            print(linea, flush=True)


def main(cfg: dict) -> int:
    """Validar → por red activa: achicar la config y correr ``semillas.main`` sin reanudar → tabla frente a la referencia."""
    validar(cfg)
    rutas = rutas_salida(cfg)
    rutas["carpeta"].mkdir(parents=True, exist_ok=True)
    subconfigs, tiempos = {}, {}
    for nombre in modelos_activos(cfg):
        sub = subconfigs[nombre] = config_modelo(cfg, nombre)
        for k in range(sub["semillas"]["n_corridas"]):                  # sin reanudar: cada corrida reentrena
            semillas.ruta_semilla(sub, k).unlink(missing_ok=True)
        print(f"== {nombre} ==", flush=True)
        capturada = io.StringIO()
        t0 = time.perf_counter()
        with contextlib.redirect_stdout(capturada):
            semillas.main(sub)
        tiempos[nombre] = time.perf_counter() - t0
        _reimprimir_avance(capturada.getvalue())
    tabla = construir_tabla(cfg, subconfigs, tiempos)
    results.save_json(rutas["tabla"], tabla)
    imprimir(tabla)
    print(linea_resumen(rutas["tabla"]))                               # marca fija: el notebook la busca por prefijo
    return 0
