"""M2 — búsqueda Optuna de la CNN propia y del ajuste fino de ResNet-18 (JO-5; docs/spec/partes/jose.md §3.3, D6–D9).

Uso: ``.venv/Scripts/python run.py m2 --config configs/m2/cnn_propia.yaml`` (o ``ajuste_fino.yaml``); ``experimento.main`` despacha
aquí con ``etapa: busqueda``.

Formulación: TPE (Optuna) con semilla ``busqueda.semilla_sampler``, ``busqueda.n_ensayos`` ensayos, maximiza el **F1 macro de
validación** de la época elegida por la parada temprana. El ensayo k entrena con la semilla ``semillas.base_seed + k``
(``seeds.fijar_semillas``). El lr se muestrea condicionado al optimizador (D6): el parámetro de Optuna es ``lr_<optimizador>``,
con el rango de ``espacio.lr.<optimizador>``, y en el ensayo se guarda como ``lr``.

Dónde podría colarse una fuga: se cargan solo train y validación (``entrenamiento.cargar_imagenes``); la prueba no se abre. El
mejor ensayo se elige con validación. Nada de lo que escribe esta etapa depende de la prueba.

Salidas (D9): ``<salida.carpeta>/hpo_ensayos.json`` (una clave por familia; reemplaza solo la propia), ``arquitectura/<modelo>.json``
y ``curvas/<modelo>.json`` del mejor ensayo, y el bloque ``hiperparametros`` de ``salida.config_destino`` con el mejor ensayo.

Orden y garantías de ``main``: criterio, espacio y marcas de la config destino se validan ANTES de cargar y de buscar; la búsqueda
no escribe nada; luego se escriben ``hpo_ensayos.json``, ``arquitectura/`` y ``curvas/`` y, al final, la config destino. Cada archivo se
escribe de forma atómica (temporal + ``os.replace``: ante un fallo queda el archivo anterior intacto), pero el conjunto no: si falla
una escritura posterior, los archivos ya escritos quedan nuevos y los demás quedan como estaban (p. ej. JSON nuevos con la config vieja).
La búsqueda no guarda pesos en disco (``estado_mejor`` se descarta; JO-6 reentrena).
"""
from __future__ import annotations

import json
import math
import re
import time
from pathlib import Path

import torch
import yaml

from src.comun import results, seeds, torch_utils
from src.m2_conduccion import entrenamiento, redes, referencia

CRITERIOS = ("f1_macro",)
ARCHIVO_HPO = "hpo_ensayos.json"
MARCA_INICIO = "# >>> hiperparametros elegidos"
MARCA_FIN = "# <<< fin de los hiperparametros elegidos"
# Hiperparámetros que debe declarar el espacio de cada familia (D2, D3, D4, D5, D6) y cuáles son continuos (se revisa el borde).
ESPACIOS = {
    "cnn_propia": ("bloques", "ancho_base", "aumento", "optimizador", "lr", "weight_decay", "dropout", "lote"),
    "ajuste_fino": ("descongelar", "aumento", "optimizador", "lr", "factor_lr_cabeza", "weight_decay", "dropout", "lote"),
}
CONTINUOS = ("lr", "factor_lr_cabeza", "weight_decay", "dropout")


# --------------------------------------------------------------------------- espacio de búsqueda (D6)
def _sugerir(trial, nombre: str, spec: dict):
    """Un parámetro del espacio: ``categorico`` (``valores``) o ``real`` (``min``, ``max``, ``log``)."""
    tipo = spec["tipo"]
    if tipo == "categorico":
        return trial.suggest_categorical(nombre, list(spec["valores"]))
    if tipo == "real":
        return float(trial.suggest_float(nombre, float(spec["min"]), float(spec["max"]), log=bool(spec.get("log", False))))
    raise ValueError(f"espacio.{nombre}.tipo debe ser 'categorico' o 'real'; se recibió {tipo!r}")


def validar_espacio(familia: str, espacio: dict) -> None:
    """El espacio declara exactamente los hiperparámetros de la familia y ``lr`` trae min/max para cada optimizador del espacio."""
    if familia not in ESPACIOS:
        raise ValueError(f"familia {familia!r} desconocida; opciones: {sorted(ESPACIOS)}")
    faltan, sobran = set(ESPACIOS[familia]) - set(espacio), set(espacio) - set(ESPACIOS[familia])
    if faltan or sobran:
        raise ValueError(f"espacio de {familia} debe declarar exactamente {list(ESPACIOS[familia])}; faltan {sorted(faltan)}, sobran {sorted(sobran)}")
    lr = espacio["lr"]
    if not isinstance(lr, dict):
        raise ValueError("espacio.lr debe ser un mapa {optimizador: {min, max, log}} con una entrada por optimizador")
    for optimizador in espacio["optimizador"]["valores"]:
        if optimizador not in lr:
            raise ValueError(f"espacio.lr no tiene rango para el optimizador {optimizador!r}")
        if not isinstance(lr[optimizador], dict) or not {"min", "max"} <= set(lr[optimizador]):
            raise ValueError(f"espacio.lr.{optimizador} debe traer min y max")


def sugerir_hiperparametros(trial, familia: str, espacio: dict) -> dict:
    """Hiperparámetros del ensayo, en el orden del espacio; el rango de ``lr`` depende del optimizador elegido (D6)."""
    validar_espacio(familia, espacio)
    optimizador = _sugerir(trial, "optimizador", espacio["optimizador"])
    hp = {}
    for nombre, spec in espacio.items():
        if nombre == "optimizador":
            hp[nombre] = optimizador
        elif nombre == "lr":
            rango = spec[optimizador]
            hp[nombre] = float(trial.suggest_float(f"lr_{optimizador}", float(rango["min"]), float(rango["max"]), log=bool(rango.get("log", False))))
        else:
            hp[nombre] = _sugerir(trial, nombre, spec)
    return hp


def _rango_de(nombre: str, hp: dict, espacio: dict) -> dict:
    return espacio["lr"][hp["optimizador"]] if nombre == "lr" else espacio[nombre]


def posicion_en_borde(valor: float, spec: dict, fraccion: float) -> str | None:
    """"inferior" / "superior" si ``valor`` cae en el ``fraccion`` extremo del rango (en log si el rango es log); si no, None.
    La posición es u = (g(v) − g(min)) / (g(max) − g(min)) con g = log o identidad; borde ⇔ u ≤ fracción o u ≥ 1 − fracción."""
    g = math.log if spec.get("log", False) else (lambda v: v)
    u = (g(valor) - g(float(spec["min"]))) / (g(float(spec["max"])) - g(float(spec["min"])))
    if u <= fraccion:
        return "inferior"
    if u >= 1.0 - fraccion:
        return "superior"
    return None


def bordes_del_mejor(hp: dict, espacio: dict, fraccion: float) -> tuple[list[str], dict]:
    """(continuos revisados, {nombre: lado} de los que quedaron en el borde) para el mejor ensayo."""
    revisados = [n for n in CONTINUOS if n in hp]
    en_el_borde = {}
    for nombre in revisados:
        lado = posicion_en_borde(hp[nombre], _rango_de(nombre, hp, espacio), fraccion)
        if lado is not None:
            en_el_borde[nombre] = lado
    return revisados, en_el_borde


# --------------------------------------------------------------------------- evidencia (D7)
def evidencia(cfg: dict, imagenes) -> dict:
    """Huellas que atan el resultado a la partición, a las imágenes cargadas y a los pesos (§5.9, D7). No lee imágenes de prueba.

    - ``sha256_imagenes_train_validacion``: medido sobre las imágenes que realmente se cargaron.
    - ``sha256_imagenes_declarado``: el de ``procesado.json`` (todas las imágenes, incluidas las de prueba; solo se copia)."""
    ent = cfg["entrada"]
    declarado = None
    if ent.get("procesado"):
        declarado = json.loads(Path(ent["procesado"]).read_text(encoding="utf-8"))["sha256_imagenes"]
    ev = {**referencia.evidencia_particion(ent, imagenes.indice),
          "sha256_imagenes_train_validacion": imagenes.huella_imagenes,
          "n_imagenes_train_validacion": len(imagenes.ids_train) + len(imagenes.ids_val),
          "max_por_clase": ent["max_por_clase"],
          "sha256_imagenes_declarado": declarado,
          "preprocesado": {"tamano": ent["tamano"], "media": ent["media"], "desviacion": ent["desviacion"]}}
    if "modelo" in cfg and "sha256_pesos" in cfg["modelo"]:
        ev["sha256_pesos"] = cfg["modelo"]["sha256_pesos"]
    return ev


# --------------------------------------------------------------------------- ensayos
def _correr_ensayos(cfg: dict, imagenes, dispositivo: torch.device) -> tuple[list[dict], dict]:
    """Los ``busqueda.n_ensayos`` ensayos (TPE con semilla, en memoria) → (ensayos por número, curvas por número de ensayo)."""
    import optuna

    cfg_busqueda, familia = cfg["busqueda"], cfg["familia"]
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    semilla_sampler = seeds.validar_entero(cfg_busqueda["semilla_sampler"], "busqueda.semilla_sampler")
    estudio = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=semilla_sampler))
    ensayos, curvas = [], {}
    n_clases = len(cfg["entrada"]["clases"])
    detalle = torch.cuda.get_device_name(dispositivo) if dispositivo.type == "cuda" else "cpu"

    def funcion(trial) -> float:
        hp = sugerir_hiperparametros(trial, familia, cfg["espacio"])
        semilla = seeds.validar_entero(cfg["semillas"]["base_seed"], "semillas.base_seed") + trial.number
        seeds.fijar_semillas(semilla)
        t0 = time.perf_counter()
        r = entrenamiento.entrenar(redes.construir_red(cfg, hp, n_clases), imagenes, hp, cfg, dispositivo)
        curvas[trial.number] = r.pop("curvas")
        r.pop("estado_mejor")                                   # los pesos no se guardan en la búsqueda (JO-6 reentrena)
        ensayos.append({"numero": trial.number, "hiperparametros": hp, "semilla": semilla, **r,
                        "tiempo_s": time.perf_counter() - t0, "device": dispositivo.type, "dispositivo": detalle})
        return r["f1_macro_validacion"]

    estudio.optimize(funcion, n_trials=seeds.validar_entero(cfg_busqueda["n_ensayos"], "busqueda.n_ensayos", minimo=1), show_progress_bar=False)
    return sorted(ensayos, key=lambda e: e["numero"]), curvas


def _familia(cfg: dict, ensayos: list[dict], ev: dict, tiempo_total_s: float, dispositivo: torch.device) -> dict:
    """Entrada de la familia para ``hpo_ensayos.json``."""
    bloque_busqueda, bloque_entrenamiento = cfg["busqueda"], cfg["entrenamiento"]
    mejor = max(ensayos, key=lambda x: (x["f1_macro_validacion"], -x["numero"]))          # empate: el primero
    revisados, borde = bordes_del_mejor(mejor["hiperparametros"], cfg["espacio"], float(bloque_busqueda["fraccion_borde"]))
    memorias = [x["memoria_max_cuda_mb"] for x in ensayos if x["memoria_max_cuda_mb"] is not None]
    return {
        "familia": cfg["familia"],
        "criterio": bloque_busqueda["criterio"],
        "objetivo": "F1 macro de validación en la época elegida por la parada temprana",
        "sampler": "TPESampler",
        "semilla_sampler": bloque_busqueda["semilla_sampler"],
        "espacio": cfg["espacio"],
        "epocas_max": bloque_entrenamiento["epocas_max"],
        "paciencia": bloque_entrenamiento["paciencia"],
        "amp": entrenamiento.amp_activo(cfg, dispositivo),
        "n_ensayos": len(ensayos),
        "n_configuraciones_busqueda": len(ensayos),
        "tiempo_total_s": tiempo_total_s,
        "device": dispositivo.type,
        "memoria_max_cuda_mb": max(memorias) if memorias else None,
        "ensayos": ensayos,
        "mejor": {"numero": mejor["numero"], "hiperparametros": mejor["hiperparametros"],
                  "f1_macro_validacion": mejor["f1_macro_validacion"]},
        "continuos_revisados": revisados,
        "fraccion_borde": bloque_busqueda["fraccion_borde"],
        "en_borde": borde,
        "evidencia": ev,
    }


# --------------------------------------------------------------------------- escritura (D9)
def escribir_familia(carpeta: Path, nombre: str, familia: dict) -> Path:
    """Reemplaza solo la clave ``nombre`` de ``hpo_ensayos.json``: la otra familia queda intacta."""
    ruta = Path(carpeta) / ARCHIVO_HPO
    actual = json.loads(ruta.read_text(encoding="utf-8")) if ruta.is_file() else {}
    if not isinstance(actual, dict):
        raise ValueError(f"{ruta} debe contener un objeto JSON")
    actual[nombre] = familia
    results.save_json(ruta, actual)
    return ruta


def _patron_marcas() -> re.Pattern:
    return re.compile(rf"({re.escape(MARCA_INICIO)}[^\n]*\n)(.*?)({re.escape(MARCA_FIN)})", re.DOTALL)


def validar_marcas(ruta: Path) -> None:
    """Falla ANTES de buscar si la config destino no existe o no tiene las marcas que delimitan el bloque a reescribir."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"salida.config_destino {ruta} no existe")
    if not _patron_marcas().search(ruta.read_text(encoding="utf-8")):
        raise ValueError(f"{ruta} no tiene las marcas {MARCA_INICIO!r} … {MARCA_FIN!r}")


def escribir_hiperparametros_en_config(ruta: Path, hp: dict, comentario: str) -> None:
    """Reescribe SOLO el texto entre ``MARCA_INICIO`` y ``MARCA_FIN`` de la config con ``hp`` (el resto, comentarios incluidos, no cambia)."""
    ruta = Path(ruta)
    texto = ruta.read_text(encoding="utf-8")
    patron = _patron_marcas()
    if not patron.search(texto):
        raise ValueError(f"{ruta} no tiene las marcas {MARCA_INICIO!r} … {MARCA_FIN!r}")
    cuerpo = yaml.safe_dump({"hiperparametros": hp}, sort_keys=False, allow_unicode=True, default_flow_style=False)
    results._escribir_atomico(ruta, patron.sub(lambda m: m.group(1) + f"# {comentario}\n" + cuerpo + m.group(3), texto, count=1))


def _preparar_determinismo(dispositivo: torch.device) -> dict:
    """D8: ``cudnn.deterministic`` = True y ``benchmark`` = False; en CPU, algoritmos deterministas. Devuelve el estado previo."""
    previo = {"algoritmos": torch.are_deterministic_algorithms_enabled(),
              "cudnn_deterministic": torch.backends.cudnn.deterministic, "cudnn_benchmark": torch.backends.cudnn.benchmark}
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    torch_utils.activar_determinismo(dispositivo)
    return previo


def _restaurar_determinismo(previo: dict) -> None:
    torch.use_deterministic_algorithms(previo["algoritmos"])
    torch.backends.cudnn.deterministic = previo["cudnn_deterministic"]
    torch.backends.cudnn.benchmark = previo["cudnn_benchmark"]


def main(cfg: dict) -> int:
    """Validar → cargar (sin prueba) → buscar → escribir los JSON → escribir la config (ver la docstring del módulo)."""
    if cfg["busqueda"]["criterio"] not in CRITERIOS:
        raise ValueError(f"criterio {cfg['busqueda']['criterio']!r} no soportado; opciones: {CRITERIOS}")
    validar_espacio(cfg["familia"], cfg["espacio"])
    config_destino = Path(cfg["salida"]["config_destino"])
    validar_marcas(config_destino)
    dispositivo = torch_utils.resolver_device(cfg["device"])
    previo = _preparar_determinismo(dispositivo)
    try:
        imagenes = entrenamiento.cargar_imagenes(cfg)
        ev = evidencia(cfg, imagenes)
        t0 = time.perf_counter()
        ensayos, curvas = _correr_ensayos(cfg, imagenes, dispositivo)
        familia = _familia(cfg, ensayos, ev, time.perf_counter() - t0, dispositivo)
    finally:
        _restaurar_determinismo(previo)
    mejor = familia["mejor"]
    nombre, carpeta = cfg["familia"], Path(cfg["salida"]["carpeta"])
    red = redes.construir_red(cfg, mejor["hiperparametros"], len(cfg["entrada"]["clases"]))
    lado = int(cfg["entrada"]["tamano"])
    archivos = [escribir_familia(carpeta, nombre, familia),
                results.save_json(carpeta / "arquitectura" / f"{nombre}.json", {**red.describir((3, lado, lado)), "familia": nombre,
                                                                         "numero_ensayo": mejor["numero"], "hiperparametros": mejor["hiperparametros"]}),
                results.save_json(carpeta / "curvas" / f"{nombre}.json", {**curvas[mejor["numero"]], "numero_ensayo": mejor["numero"],
                                                                  "hiperparametros": mejor["hiperparametros"]})]
    escribir_hiperparametros_en_config(config_destino, mejor["hiperparametros"],
                                       f"ensayo {mejor['numero']} de {familia['n_ensayos']}: F1 macro de validación {mejor['f1_macro_validacion']:.4f}")
    _imprimir(familia, archivos, config_destino)
    return 0


def _imprimir(familia: dict, archivos: list[Path], config: Path) -> None:
    print(f"Búsqueda de {familia['familia']} en {familia['device']} (F1 macro / exactitud de validación · época · épocas · s por época):")
    for e in familia["ensayos"]:
        print(f"  #{e['numero']}: {e['f1_macro_validacion']:.4f} / {e['exactitud_validacion']:.4f} · {e['epoca_parada']} · {e['epocas_corridas']} · "
              f"{e['tiempo_por_epoca_s']:.2f} · {e['hiperparametros']}")
    m = familia["mejor"]
    print(f"Mejor: #{m['numero']} F1 macro {m['f1_macro_validacion']:.4f} · en el borde del rango: {familia['en_borde'] or 'ninguno'} · "
          f"tiempo total {familia['tiempo_total_s']:.1f} s · memoria máx. GPU {familia['memoria_max_cuda_mb']} MB")
    for a in [*archivos, config]:
        print(f"  {Path(a).as_posix()}")
