"""M1 — 30 semillas de cada red final y pronósticos de prueba (AN-5; spec de Andrés §3.4b: T1–T10 y E1–E3). `run.py m1`.

Formulación (k = semilla, base_seed + run_id; r = ruta; e = época; o = origen de prueba):

    Época         e*_k = argmin_e L_val(θ_k^(e))         curva propia de k: train <= fin_busqueda, validación <= fin_entrenamiento
    Red final     θ_k = entrenar(datos <= fin_entrenamiento, e*_k épocas, semilla k)             red NUEVA, un solo ajuste
    Prueba        ŷ_{k,r,o+h} en los 40 orígenes de prueba, h = 1..30, con datos <= o
    MASE          MASE_{k,r} = MAE_{k,r} / escala_r,  escala_r = media |y_t − y_{t−7}| de train <= fin_entrenamiento (A2)
                  MASE_{k,TODAS} = promedio simple de las MASE_{k,r} (D5)
    Resumen       x̄ = media_k x_k,  s = raíz(Σ_k (x_k − x̄)² / (K − 1))   K = semillas VÁLIDAS; MUESTRAL (ddof = 1); K = 1 → 0
    Comparación   d_k = MASE_k − MASE_regresión:  media, s y número de k con d_k < 0 (la regresión es determinista: 1 corrida)
    Mejor red     argmin_familia (MASE media de VALIDACIÓN de la reevaluación de AN-4); no es función de la prueba (T5)

Dos modos. OFICIAL (`experimento.redes` = lista): las redes congeladas de AN-4 con las guardas T3 y exactamente 30 semillas; una
semilla ya escrita se salta si su evidencia y sus archivos coinciden (T9). EN VIVO (`redes: null`, E1): la red de la propia
config, solo en carpetas `*_demo`, con `oficial: false`; cada demo reemplaza a la anterior. El JSON de una semilla se escribe al
final: si existe, la semilla está completa. `cargar_modelo` pronostica desde un `.pt` sin reentrenar.

Posible fuga → prueba de `test_experimento_m1.py` que la descarta (sintéticos; nunca los datos reales):
- la prueba influye en la época o en los pesos → prueba ×10, borrada y calendario posterior alterado: idénticos; control positivo;
- red final con otro `fin`, escala con otro corte → espías y `escalas_por_ruta`;
- mejor red o semillas elegidas por la prueba → `mejor_red.json` antes y sin abrir la demanda; una fallida no se reintenta;
- mirar la prueba mientras corre → ni el avance ni los errores llevan métricas.
No cubren: que `mejor_red.json` esté en un commit antes de lanzar (lo hace la persona, E2) ni una falsificación a mano.

s mide la variabilidad entre semillas, no la de los datos: no sirve para afirmar significancia. Sin red.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import platform
import re
import time
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.comun.config import load_config
from src.comun.results import load_json, save_json, to_jsonable
from src.comun.seeds import seeds_for_runs
from src.comun.torch_utils import resolver_device
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import hpo as hp
from src.m1_demanda import redes as rd
from src.m1_demanda import ventanas as ve
from src.m1_demanda.referencia import nombre_cuantil

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_CONFIGS = Path("configs/m1")
CONFIG_BASE = RAIZ / "configs" / "m1" / "base.yaml"  # de aquí heredan las red_*.yaml y la propia experimento.yaml
CONFIG_EXPERIMENTO = RAIZ / "configs" / "m1" / "experimento.yaml"  # fuentes de la corrida oficial (referencias, hpo)
CONFIG_HPO = RAIZ / "configs" / "m1" / "hpo.yaml"                  # `busqueda.semillas_reevaluar` de AN-4
CPUINFO = Path("/proc/cpuinfo")                                    # modelo de la CPU en Linux
EXPERIMENTO_SHA256 = rd.sha256(__file__)  # al importar: es el código que corre, aunque el archivo se edite después
REFERENCIA_COMPARACION = "regresion_calendario"
SUFIJO_DEMO = "_demo"
SEMILLAS_OFICIALES = 30          # núcleo §6: la corrida oficial usa EXACTAMENTE estas (ni menos, ni más tras ver el resultado)
PORCENTAJE_MAX_FALLIDAS = 10     # T3b: 3 de 30; con menos de 10 semillas, ninguna
DDOF = 1                         # desviación muestral
NOMBRES_DE_FAMILIA = tuple(f"red_{f}" for f in hp.FAMILIAS)  # los red_*.yaml de AN-4
PRINCIPALES = ("pred_test", "curva_principal", "arquitectura")  # archivos del modelo: salen de la semilla de run_id 0
COMPLETADA, FALLIDA = "completada", "fallida"
PREFIJO_COBERTURA = "cobertura_q"
CLAVES_EXPERIMENTO = ("redes", "referencias", "presupuesto_referencias", "hpo", "n_semillas", "run_ids", "solo_resumen",
                      "solo_mejor_red", "carpeta", "modelos")
LIBRES_EN_OFICIAL = ("redes", "run_ids", "solo_resumen", "solo_mejor_red", "carpeta", "modelos")
CLAVES_PRESUPUESTO = ("n_configuraciones", "n_entrenamientos", "tiempo_total_s")                        # de hpo_ensayos.json
CLAVES_GANADORA = ("numero", "params", "mase_media", "desviacion")
CLAVES_REFERENCIA = ("n_parametros", "n_configuraciones_busqueda", "tiempo_total_s", "device", "evidencia")  # presupuesto.json
TOLERANCIA_MEDIA = 1e-12         # relativa, al recalcular la MASE media de una reevaluación
BLOQUES_RED = ("modelo", "perdida", "regularizacion", "entrenamiento", "cuantiles", "horizontes", "particion", "device", "hilos")
PUEDEN_DIFERIR_DE_BASE = ("semillas.n", "datos.diaria", "datos.calendario")  # los datos se comparan por su SHA-256 (T3)
CAMPOS_PUBLICOS = ("particion_sha256", "busqueda_sha256", "demanda_diaria_sha256", "calendario_sha256", "codigo_sha256",
                   "hpo_ensayos_sha256", "version_torch", "version_numpy", "version_pandas", "version_python", "hilos", "device",
                   "cpu", "oficial")
CRITERIO_MEJOR_RED = ("menor MASE media de validación («TODAS», 9 orígenes) en la reevaluación de AN-4 (hpo_ensayos.json: "
                      "ganadora.mase_media); se escribe antes de evaluar la prueba y la prueba no la cambia (T5, E2)")
NOTAS = (
    "desviacion = muestral (ddof = 1) entre semillas válidas; 0 con una sola. Mide la variabilidad del entrenamiento, no la de "
    "los datos.",
    "mejor y peor: mínimo y máximo en MAE, RMSE, MASE y pinball; en cobertura, la más cercana y la más lejana del cuantil "
    "nominal.",
    "tiempo_total_s de una red = suma de los tiempos de sus semillas (curva + red final + pronósticos + métricas), aunque "
    "corran en procesos paralelos. Las semillas fallidas no se reemplazan y no entran en las métricas.",
)
NOTAS_OFICIALES = (
    "La época de cada red final es la mejor_epoca de su propia curva con fin_busqueda; la red se reentrena hasta "
    "fin_entrenamiento con ese número de épocas, aunque tiene 3 meses más de datos (T1).",
    "Comparación justa (núcleo §6): las referencias se ajustaron una vez, sin búsqueda; cada red se eligió entre "
    "n_configuraciones_busqueda configuraciones con los orígenes de validación.",
    "Las referencias ya tenían resultados de prueba conocidos antes de entrenar las redes (CA-5); ninguna decisión de las redes "
    "usó la prueba.",
    "Las semillas de la reevaluación de AN-4 (run_id 0 a 4, semillas 2026 a 2030) eligieron a la ganadora de cada familia, y la "
    "2026 además el top-3. sin_semillas_de_busqueda da la MASE media y la desviación de las restantes: es solo sensibilidad; el "
    "resultado es el de las 30.",
)


class SemillaDivergente(ValueError):
    """Una corrida divergió (T3b). `etapa`: "curva" o "final". El mensaje es el del error original."""

    def __init__(self, etapa: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.etapa = etapa


@dataclass(frozen=True)
class RedPlan:
    """Una red por correr: su config resuelta, la evidencia que debe llevar cada semilla, el control T3 y su presupuesto."""

    nombre: str
    cfg: dict
    evidencia: dict
    control: dict[int, dict]  # {run_id: {"mejor_epoca", "epoca_parada"}} de AN-4; vacío en vivo
    presupuesto: dict


@dataclass(frozen=True)
class Plan:
    """Todo lo decidido antes de abrir la demanda. `redes` = las que se corren; `redes_resumen` = las del summary.json."""

    cfg: dict
    oficial: bool
    particion: ev.Particion
    redes: tuple[RedPlan, ...]
    redes_resumen: tuple[RedPlan, ...]
    mejor_red: dict | None
    n_semillas: int
    run_ids: tuple[int, ...]

    @property
    def carpeta(self) -> Path:
        """Carpeta de resultados."""
        return Path(self.cfg["experimento"]["carpeta"])

    @property
    def modelos(self) -> Path:
        """Carpeta de los `.pt`."""
        return Path(self.cfg["experimento"]["modelos"])


# ================================================================================================= configuración

def _es_lista_de_textos(v: object) -> bool:
    """Lista no vacía de textos no vacíos."""
    return isinstance(v, list) and bool(v) and all(isinstance(x, str) and x for x in v)


def _exigir_bloque(cfg: dict) -> dict:
    """El bloque `experimento` con todas sus claves. ValueError que dice qué config usar."""
    bloque = cfg.get("experimento") if isinstance(cfg, dict) else None
    if not isinstance(bloque, dict):
        raise ValueError("Falta el bloque `experimento` en la config: usa configs/m1/experimento.yaml (M1 completo) o "
                         "configs/m1/demo.yaml (en vivo)")
    faltan = [c for c in CLAVES_EXPERIMENTO if c not in bloque]
    if faltan:
        raise ValueError(f"Faltan claves en `experimento`: {faltan} (ver configs/m1/experimento.yaml)")
    return bloque


def numero_de_semillas(cfg: dict) -> int:
    """`experimento.n_semillas` si no es null; si no, `semillas.n` (así `--set semillas.n=…` funciona, núcleo §4.1)."""
    pedido = cfg["experimento"]["n_semillas"]
    if pedido is None:
        return cfg["semillas"]["n"]
    if not isinstance(pedido, int) or isinstance(pedido, bool) or pedido < 1:
        raise ValueError(f"experimento.n_semillas debe ser null o un entero >= 1 y es {pedido!r}")
    return pedido


def _run_ids(cfg: dict, n: int) -> tuple[int, ...]:
    """Los `run_ids` pedidos, en orden (null → 0..n−1). ValueError si no son enteros de 0..n−1 sin repetir."""
    pedidos = cfg["experimento"]["run_ids"]
    if pedidos is None:
        return tuple(range(n))
    validos = isinstance(pedidos, list) and pedidos and all(isinstance(k, int) and not isinstance(k, bool) and 0 <= k < n
                                                            for k in pedidos)
    if not validos or len(set(pedidos)) != len(pedidos):
        raise ValueError(f"experimento.run_ids debe ser null o una lista no vacía de enteros de 0 a {n - 1} sin repetir y es "
                         f"{pedidos!r}")
    return tuple(sorted(pedidos))


def validar_experimento(cfg: dict) -> None:
    """ValueError con la clave y lo esperado si la config del experimento no es válida. No lee datos."""
    e = _exigir_bloque(cfg)
    rd.validar_config(cfg)
    for clave in ("solo_resumen", "solo_mejor_red"):
        if not isinstance(e[clave], bool):
            raise ValueError(f"experimento.{clave} debe ser true o false y es {e[clave]!r}")
    if e["solo_resumen"] and e["solo_mejor_red"]:
        raise ValueError("experimento.solo_resumen y experimento.solo_mejor_red no pueden ser true a la vez")
    for clave in ("carpeta", "modelos", "hpo", "presupuesto_referencias"):
        if not isinstance(e[clave], str) or not e[clave]:
            raise ValueError(f"experimento.{clave} debe ser una ruta (texto) y es {e[clave]!r}")
    if e["redes"] is not None and not _es_lista_de_textos(e["redes"]):
        raise ValueError(f"experimento.redes debe ser null (en vivo) o una lista no vacía de rutas o nombres y es {e['redes']!r}")
    if not _es_lista_de_textos(e["referencias"]):
        raise ValueError(f"experimento.referencias debe ser una lista no vacía de rutas y es {e['referencias']!r}")
    nombres = [nombre_de_referencia(r) for r in e["referencias"]]
    if REFERENCIA_COMPARACION not in nombres or len(set(nombres)) != len(nombres):
        raise ValueError(f"experimento.referencias debe incluir {REFERENCIA_COMPARACION} (contra ella se comparan las redes) y "
                         f"no repetir modelos; son {nombres}")
    _run_ids(cfg, numero_de_semillas(cfg))


def nombre_de_referencia(ruta: str) -> str:
    """`…/pred_test_<modelo>.parquet` → `<modelo>`."""
    return Path(ruta).stem.removeprefix(ev.PREFIJO_ARCHIVO)


def ruta_de_red(entrada: str) -> Path:
    """Una ruta se deja igual; un nombre (`red_mlp`) → `configs/m1/red_mlp.yaml`."""
    es_ruta = "/" in entrada or "\\" in entrada or entrada.endswith(".yaml")
    return Path(entrada) if es_ruta else CARPETA_CONFIGS / f"{entrada}.yaml"


def _aplanar(obj: object, prefijo: str = "") -> dict[str, object]:
    """{"a.b.c": valor} de las hojas de un diccionario anidado."""
    if not isinstance(obj, dict):
        return {prefijo: obj}
    plano: dict[str, object] = {}
    for clave, valor in obj.items():
        plano |= _aplanar(valor, f"{prefijo}.{clave}" if prefijo else clave)
    return plano


def _diferencias(recibido: dict, esperado: dict, pueden_diferir: Sequence[str] = ()) -> list[str]:
    """«clave: recibido X, esperado Y» de cada hoja en que difieren dos configs (también las que sobran o faltan)."""
    a, b = _aplanar(recibido), _aplanar(esperado)
    return [f"{c}: recibido {a.get(c, 'ausente')!r}, esperado {b.get(c, 'ausente')!r}" for c in sorted(set(a) | set(b))
            if c not in pueden_diferir and (c not in a or c not in b or a[c] != b[c])]


def _exigir_config_base(cfg: dict) -> None:
    """Corrida oficial: los bloques de la config deben ser los de base.yaml, porque las redes salen de `red_*.yaml` y un `--set
    modelo.*` se ignoraría en silencio (ValueError que explica el modo en vivo)."""
    recibida = {c: v for c, v in cfg.items() if c != "experimento"}
    difieren = _diferencias(recibida, load_config(CONFIG_BASE), PUEDEN_DIFERIR_DE_BASE)
    if difieren:
        raise ValueError(f"La corrida oficial usa las redes congeladas en red_*.yaml y no admite cambios en la config: "
                         f"{'; '.join(difieren)}. Para cambiar la red usa el modo en vivo (experimento.redes: null): python "
                         "run.py m1 --config configs/m1/demo.yaml --set … ; para otra carpeta de salida, experimento.carpeta")


def _exigir_fuentes_oficiales(cfg: dict) -> None:
    """Corrida oficial: del bloque `experimento` solo pueden cambiar LIBRES_EN_OFICIAL; las referencias, su presupuesto y el
    `hpo_ensayos.json` son los de experimento.yaml (otro parquet con el nombre de la regresión falsearía la comparación)."""
    oficial = load_config(CONFIG_EXPERIMENTO)["experimento"]
    difieren = _diferencias(cfg["experimento"], oficial, LIBRES_EN_OFICIAL)
    if difieren:
        raise ValueError(f"La corrida oficial usa las fuentes de {CONFIG_EXPERIMENTO.name} y en `experimento` solo admite "
                         f"cambiar {list(LIBRES_EN_OFICIAL)}: {'; '.join(difieren)}. Quita ese --set")


def _exigir_semillas_oficiales(n: int) -> None:
    """Corrida oficial: exactamente SEMILLAS_OFICIALES; con otro número se podría parar o seguir después de ver el resultado."""
    if n != SEMILLAS_OFICIALES:
        raise ValueError(f"La corrida oficial usa exactamente {SEMILLAS_OFICIALES} semillas (núcleo §6) y se piden {n}: quita "
                         "--set semillas.n. Para probar con menos usa configs/m1/demo.yaml; para correr por partes, "
                         "experimento.run_ids")


def _es_carpeta_demo(ruta: str) -> bool:
    """La ruta resuelta termina en `_demo` o está dentro de una carpeta así."""
    return any(parte.endswith(SUFIJO_DEMO) for parte in _partes_desde_la_raiz(ruta))


def _exigir_carpetas_no_demo(cfg: dict) -> None:
    """Corrida oficial: nunca en una carpeta `*_demo`, que una demo posterior limpiaría."""
    for clave in ("carpeta", "modelos"):
        if _es_carpeta_demo(cfg["experimento"][clave]):
            raise ValueError(f"La corrida oficial no escribe en una carpeta {SUFIJO_DEMO} (la siguiente demo la borraría): "
                             f"experimento.{clave} es {cfg['experimento'][clave]!r}")


def _partes_desde_la_raiz(ruta: str) -> tuple[str, ...]:
    """Partes de la ruta ya resuelta (sin `..`), relativas al repositorio si está dentro de él."""
    completa = Path(ruta).resolve()
    raiz = RAIZ.resolve()
    return completa.relative_to(raiz).parts if completa.is_relative_to(raiz) else completa.parts


def exigir_carpetas_demo(cfg: dict) -> None:
    """E1: en vivo solo se escribe en carpetas terminadas en `_demo` o dentro de una. ValueError si no."""
    for clave in ("carpeta", "modelos"):
        ruta = cfg["experimento"][clave]
        if not _es_carpeta_demo(ruta):
            raise ValueError(f"En vivo (experimento.redes: null), experimento.{clave} debe terminar en {SUFIJO_DEMO} o estar "
                             f"dentro de una carpeta así, para no pisar los resultados oficiales; es {ruta!r}. Usa --set "
                             f"experimento.{clave}=…{SUFIJO_DEMO}")


# ================================================================================================= evidencia (T9)

def _sha256_canonico(obj: object) -> str:
    """SHA-256 del JSON canónico (claves ordenadas, sin espacios, UTF-8)."""
    texto = json.dumps(to_jsonable(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def huella_red(cfg_red: dict) -> str:
    """SHA-256 de lo que define una corrida de la red: BLOQUES_RED, la semilla base y las fechas de `datos`. No entran el NÚMERO
    de semillas, las rutas de los datos (van por su propia huella) ni la carpeta de salida."""
    fechas = {c: v for c, v in cfg_red["datos"].items() if c not in ("diaria", "calendario")}
    bloques = {b: cfg_red[b] for b in BLOQUES_RED}
    return _sha256_canonico({**bloques, "base_seed": cfg_red["semillas"]["base_seed"], "datos": fechas})


def _modelo_cpu() -> str:
    """Modelo de la CPU: `platform.processor()`; si está vacío o solo repite la arquitectura, el primer «model name» de
    /proc/cpuinfo (Linux); si tampoco, texto vacío. Nunca el nombre del equipo ni el del usuario."""
    modelo = platform.processor()
    if modelo and modelo != platform.machine():
        return modelo
    try:
        lineas = CPUINFO.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return next((x.partition(":")[2].strip() for x in lineas if x.partition(":")[0].strip() == "model name"), "")


def _cpu() -> str:
    """«modelo/arquitectura/instrucciones vectoriales de torch» (el resultado cambia con ellas); sin modelo conocido, solo lo
    demás. Sin nombre de equipo ni de usuario."""
    partes = (_modelo_cpu(), platform.machine(), torch.backends.cpu.get_cpu_capability())
    return "/".join(p for p in partes if p)


def huellas_comunes(cfg: dict, particion: ev.Particion) -> dict:
    """Las huellas que comparten la evidencia de una semilla, la comparación con la búsqueda y la de las referencias: partición,
    búsqueda, datos, calendario, código, versiones, hilos y `device` RESUELTO (cpu o cuda). Lee la demanda solo para su
    SHA-256."""
    return {"particion_sha256": particion.huella(), "busqueda_sha256": hp.huella_busqueda(particion, cfg),
            "demanda_diaria_sha256": rd.sha256(cfg["datos"]["diaria"]),
            "calendario_sha256": rd.sha256(cfg["datos"]["calendario"]), "codigo_sha256": hp.huella_codigo(),
            "version_torch": str(torch.__version__), "version_numpy": np.__version__, "version_pandas": pd.__version__,
            "hilos": cfg["hilos"], "device": str(resolver_device(cfg["device"]))}


def evidencia_de_red(cfg: dict, cfg_red: dict, particion: ev.Particion, hpo_sha256: str | None, oficial: bool) -> dict:
    """Lo que debe coincidir para saltar una semilla al reanudar (T9). `cfg` da los datos, los hilos y el device, que en la
    corrida oficial son los de la red (T3)."""
    return {**huellas_comunes(cfg, particion), "hpo_ensayos_sha256": hpo_sha256, "red_sha256": huella_red(cfg_red),
            "version_python": platform.python_version(), "cpu": _cpu(), "oficial": oficial}


# ================================================================================================= guardas de AN-4 (T3, T5)

def _exigir_claves(bloque: object, claves: Sequence[str], donde: str) -> None:
    """ValueError que dice qué claves le faltan a un bloque de un JSON (en vez de un KeyError)."""
    faltan = [c for c in claves if not isinstance(bloque, dict) or c not in bloque]
    if faltan:
        raise ValueError(f"{donde} está incompleto: le falta(n) {faltan}. Vuelve a generar ese archivo")


def leer_hpo(ruta: Path) -> dict:
    """`hpo_ensayos.json` FINAL y completo. ValueError si falta, es parcial, hay una búsqueda en curso o le falta una familia."""
    if ruta.name != hp.ARCHIVO:
        raise ValueError(f"experimento.hpo debe ser el {hp.ARCHIVO} final, no uno parcial: es {ruta}")
    if not ruta.is_file():
        raise ValueError(f"No existe {ruta}: corre la búsqueda de AN-4 (python run.py m1-hpo --config configs/m1/hpo.yaml)")
    sospechosos = (*sorted(ruta.parent.glob(f"{hp.PREFIJO_PARCIAL}*")), ruta.parent / hp.ARCHIVO_CANDADO)
    en_curso = [p.name for p in sospechosos if p.exists()]
    if en_curso:
        raise ValueError(f"Hay una búsqueda sin terminar en {ruta.parent}: {en_curso}. Espera a que termine (o, si ya no corre "
                         "ninguna, borra esos archivos) antes de AN-5")
    doc = load_json(ruta)
    faltan = [f for f in hp.FAMILIAS if f not in doc.get("familias", {}) or f not in doc.get("presupuesto", {})]
    if faltan:
        raise ValueError(f"A {ruta} le falta(n) la(s) familia(s) {faltan}: corre run.py m1-hpo con ellas antes de AN-5")
    for f in hp.FAMILIAS:
        _exigir_claves(doc["presupuesto"][f], CLAVES_PRESUPUESTO, f"{ruta}: presupuesto.{f}")
        _exigir_claves(doc["familias"][f], ("ensayos", "top3_reevaluacion", "ganadora"), f"{ruta}: familias.{f}")
        _exigir_claves(doc["familias"][f]["ganadora"], CLAVES_GANADORA, f"{ruta}: familias.{f}.ganadora")
    return doc


def _diferencias_de_evidencia(doc: dict, cfg: dict, particion: ev.Particion) -> list[str]:
    """Campos de la evidencia de la búsqueda que no son los de ahora (datos, partición, código, versiones, hilos y device)."""
    actual = {**huellas_comunes(cfg, particion), "version_optuna": hp.optuna.__version__}
    previa = doc.get("evidencia", {})
    return [f"evidencia.{c}: hpo_ensayos.json {previa.get(c)!r}, ahora {v!r}" for c, v in actual.items() if previa.get(c) != v]


def diferencias_de_red(familia: str, cfg_red: dict, doc: dict) -> list[str]:
    """Claves en que `red_<familia>.yaml` resuelto difiere de base.yaml + `ganadora.params` (se comparan TODAS)."""
    esperada = hp.cfg_del_ensayo(load_config(CONFIG_BASE), doc["familias"][familia]["ganadora"]["params"])
    return [f"red_{familia}.yaml, {d} (la ganadora)" for d in _diferencias(cfg_red, esperada)]


def _candidato_ganador(familia: str, doc: dict) -> dict:
    """Candidato de la reevaluación con el número de la ganadora ({} si no está)."""
    numero = doc["familias"][familia]["ganadora"]["numero"]
    return next((c for c in doc["familias"][familia]["top3_reevaluacion"] if c["numero"] == numero), {})


def problemas_de_ganadora(familia: str, doc: dict) -> list[str]:
    """La ganadora debe ser un ensayo existente con esos mismos `params`, el candidato completado de menor MASE media (empate:
    menor número), y toda `mase_media` debe ser la media de los valores de sus semillas."""
    fam = doc["familias"][familia]
    ganadora, problemas = fam["ganadora"], []
    ensayo = next((e for e in fam["ensayos"] if e["numero"] == ganadora["numero"]), {})
    if ensayo.get("params") != ganadora["params"]:
        problemas.append(f"{familia}: ganadora.params no son los del ensayo {ganadora['numero']}")
    completados = [c for c in fam["top3_reevaluacion"] if c["estado"] == "completado"]
    for c in completados:
        media = float(np.mean([x["valor"] for x in c["semillas"]])) if c["semillas"] else math.nan
        if not math.isclose(c["mase_media"], media, rel_tol=TOLERANCIA_MEDIA):
            problemas.append(f"{familia}: mase_media del ensayo {c['numero']} no es la media de sus semillas")
    mejor = min(completados, key=lambda c: (c["mase_media"], c["numero"]), default={})
    if mejor.get("numero") != ganadora["numero"] or mejor.get("mase_media") != ganadora["mase_media"]:
        problemas.append(f"{familia}: la ganadora no es el candidato completado de menor MASE media")
    return problemas


def problemas_de_control(familia: str, doc: dict, base_seed: int, n_semillas: int) -> list[str]:
    """La reevaluación de la ganadora debe tener las `n_semillas` de la búsqueda, con `run_id` 0..n−1 y semilla base_seed +
    run_id: sin ellas el control de reproducibilidad quedaría incompleto."""
    semillas = _candidato_ganador(familia, doc).get("semillas", [])
    if [(x.get("run_id"), x.get("semilla")) for x in semillas] != list(enumerate(seeds_for_runs(base_seed, n_semillas))):
        return [f"{familia}: la reevaluación de la ganadora no tiene run_id 0..{n_semillas - 1} con semillas "
                f"{base_seed} + run_id"]
    return []


def control_de(familia: str, doc: dict) -> dict[int, dict]:
    """{run_id: {"mejor_epoca", "epoca_parada"}} de la reevaluación de la ganadora (T3)."""
    return {s["run_id"]: {c: s[c] for c in ("mejor_epoca", "epoca_parada")} for s in _candidato_ganador(familia, doc)["semillas"]}


def _presupuesto_de_busqueda(familia: str, doc: dict) -> dict:
    """Presupuesto de la búsqueda de una familia, con los nombres de `summary.json`."""
    p = doc["presupuesto"][familia]
    return {"n_configuraciones_busqueda": p["n_configuraciones"], "n_entrenamientos_busqueda": p["n_entrenamientos"],
            "tiempo_busqueda_s": p["tiempo_total_s"]}


def _nombre_de_red(cfg_red: dict) -> str:
    """R11: red_mlp, red_gru o red_lstm."""
    return f"red_{cfg_red['modelo']['tipo']}"


def elegir_mejor_red(doc: dict, nombres: dict[str, str], hpo_sha256: str) -> dict:
    """Contenido de `mejor_red.json` (T5): argmin_familia de la MASE media de VALIDACIÓN de AN-4 (empate: orden de FAMILIAS).
    Solo mira `hpo_ensayos.json`."""
    mase = {f: {"modelo": nombres[f], "media": doc["familias"][f]["ganadora"]["mase_media"],
                "desviacion": doc["familias"][f]["ganadora"]["desviacion"]} for f in hp.FAMILIAS}
    familia = min(hp.FAMILIAS, key=lambda f: mase[f]["media"])
    return {"modelo": nombres[familia], "familia": familia, "criterio": CRITERIO_MEJOR_RED, "mase_validacion": mase,
            "hpo_ensayos_sha256": hpo_sha256}


def _redes_pedidas(cfg: dict) -> dict[str, dict]:
    """{familia: config resuelta} de `experimento.redes`. ValueError si falta un archivo o hay dos de la misma familia."""
    pedidas: dict[str, dict] = {}
    for entrada in cfg["experimento"]["redes"]:
        ruta = ruta_de_red(entrada)
        if not ruta.is_file():
            raise ValueError(f"experimento.redes: no existe {ruta}; usa la ruta de un red_*.yaml o su nombre (red_mlp, "
                             "red_secuencial)")
        cfg_red = load_config(ruta)
        rd.validar_config(cfg_red)
        tipo = cfg_red["modelo"]["tipo"]
        familia = "mlp" if tipo == "mlp" else "secuencial"
        if ruta.stem in NOMBRES_DE_FAMILIA and ruta.stem != f"red_{familia}":
            raise ValueError(f"{ruta} tiene modelo.tipo = {tipo!r}, que es de la familia {familia}: copia en él la ganadora de "
                             f"su familia (va en red_{familia}.yaml)")
        if familia in pedidas:
            raise ValueError(f"experimento.redes tiene dos redes de la misma familia ({familia}): deja una")
        pedidas[familia] = cfg_red
    return pedidas


def verificar_hpo(cfg: dict, particion: ev.Particion) -> dict:
    """Guardas T3: `hpo_ensayos.json` es final y de esta misma búsqueda, y cada red pedida es su ganadora, con `hilos: 1`.

    Devuelve {redes: {familia: cfg}, pedidas, control, presupuesto, mejor_red, hpo_ensayos_sha256}. `redes` trae SIEMPRE las dos
    familias (la no pedida, desde la ganadora): el summary nunca pierde una. ValueError con TODAS las diferencias y qué hacer.
    De la demanda solo lee su SHA-256.
    """
    ruta = Path(cfg["experimento"]["hpo"])
    doc, pedidas = leer_hpo(ruta), _redes_pedidas(cfg)
    problemas = _diferencias_de_evidencia(doc, cfg, particion)
    for familia, cfg_red in pedidas.items():
        problemas += diferencias_de_red(familia, cfg_red, doc)
        if cfg_red["hilos"] != 1:
            problemas.append(f"red_{familia}.yaml: hilos debe ser 1 y es {cfg_red['hilos']}")
    n_reevaluacion = load_config(CONFIG_HPO)["busqueda"]["semillas_reevaluar"]
    for familia in hp.FAMILIAS:
        problemas += problemas_de_ganadora(familia, doc)
        problemas += problemas_de_control(familia, doc, cfg["semillas"]["base_seed"], n_reevaluacion)
    if problemas:
        raise ValueError(f"AN-5 no puede usar {ruta}: {'; '.join(problemas)}. Usa la máquina, las versiones, los datos y el "
                         "código de la búsqueda y copia en red_*.yaml las ganadoras; si algo cambió a propósito, repite run.py "
                         "m1-hpo")
    sha = rd.sha256(str(ruta))
    base = load_config(CONFIG_BASE)
    redes = {f: pedidas.get(f) or hp.cfg_del_ensayo(base, doc["familias"][f]["ganadora"]["params"]) for f in hp.FAMILIAS}
    return {"redes": redes, "pedidas": [f for f in hp.FAMILIAS if f in pedidas],
            "control": {f: control_de(f, doc) for f in hp.FAMILIAS},
            "presupuesto": {f: _presupuesto_de_busqueda(f, doc) for f in hp.FAMILIAS},
            "mejor_red": elegir_mejor_red(doc, {f: _nombre_de_red(c) for f, c in redes.items()}, sha), "hpo_ensayos_sha256": sha}


# ================================================================================================= plan

def _plan_oficial(cfg: dict, particion: ev.Particion, n: int) -> Plan:
    """Plan de la corrida oficial, con las guardas T3 ya pasadas."""
    _exigir_config_base(cfg)
    _exigir_fuentes_oficiales(cfg)
    _exigir_semillas_oficiales(n)
    _exigir_carpetas_no_demo(cfg)
    hpo = verificar_hpo(cfg, particion)
    redes = {f: RedPlan(_nombre_de_red(c), c, evidencia_de_red(cfg, c, particion, hpo["hpo_ensayos_sha256"], True),
                        hpo["control"][f], hpo["presupuesto"][f]) for f, c in hpo["redes"].items()}
    return Plan(cfg, True, particion, tuple(redes[f] for f in hpo["pedidas"]), tuple(redes.values()), hpo["mejor_red"], n,
                _run_ids(cfg, n))


def _plan_en_vivo(cfg: dict, particion: ev.Particion, n: int) -> Plan:
    """Plan del modo en vivo (E1): la red de la propia config, sin AN-4 (ni control, ni presupuesto de búsqueda, ni mejor_red)."""
    if cfg["experimento"]["solo_mejor_red"]:
        raise ValueError("experimento.solo_mejor_red es de la corrida oficial: en vivo (experimento.redes: null) no hay "
                         "mejor_red")
    exigir_carpetas_demo(cfg)
    sin_busqueda = {"n_configuraciones_busqueda": None, "n_entrenamientos_busqueda": None, "tiempo_busqueda_s": None}
    red = RedPlan(_nombre_de_red(cfg), {c: v for c, v in cfg.items() if c != "experimento"},
                  evidencia_de_red(cfg, cfg, particion, None, False), {}, sin_busqueda)
    return Plan(cfg, False, particion, (red,), (red,), None, n, _run_ids(cfg, n))


def preparar(cfg: dict) -> Plan:
    """Valida todo lo que se puede validar sin abrir la demanda y devuelve el plan."""
    validar_experimento(cfg)
    particion, n = rd.particion_oficial(cfg), numero_de_semillas(cfg)
    return _plan_en_vivo(cfg, particion, n) if cfg["experimento"]["redes"] is None else _plan_oficial(cfg, particion, n)


# ================================================================================================= una corrida (T1)

def semilla_de(cfg_red: dict, run_id: int) -> int:
    """Semilla efectiva = base_seed + run_id (núcleo §7.1)."""
    return seeds_for_runs(cfg_red["semillas"]["base_seed"], run_id + 1)[run_id]


@contextmanager
def _etapa(nombre: str, control: dict | None = None) -> Iterator[None]:
    """Convierte una divergencia del entrenamiento en `SemillaDivergente(etapa)`; con `control` (AN-4 sí terminó esa curva) es
    un error de reproducibilidad. Cualquier otra excepción pasa igual."""
    try:
        yield
    except ValueError as error:
        if not hp.es_divergencia(error):
            raise
        if control is not None:
            raise ValueError(f"La curva diverge ({error}) pero en AN-4 terminó: no se reproduce la búsqueda (R10). Usa la "
                             "misma máquina, `hilos: 1` y versión de torch") from error
        raise SemillaDivergente(nombre, str(error)) from error


def _exigir_mismas_epocas(curva: dict, control: dict, run_id: int) -> None:
    """T3: `mejor_epoca` y `epoca_parada` deben ser EXACTAMENTE las de la reevaluación de AN-4."""
    difieren = [f"{c}: ahora {curva[c]}, en AN-4 {control[c]}" for c in ("mejor_epoca", "epoca_parada") if curva[c] != control[c]]
    if difieren:
        raise ValueError(f"run_id {run_id} no reproduce la curva de AN-4 (R10): {'; '.join(difieren)}. Detén la corrida y "
                         "revisa máquina, `hilos`, datos y versión de torch; no se evaluó la prueba de esta semilla")


def _hasta(serie: pd.DataFrame, fin: date) -> pd.DataFrame:
    """Filas con fecha <= fin."""
    return serie[pd.to_datetime(serie["fecha"]) <= pd.Timestamp(fin)]


def correr_semilla(cfg_red: dict, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion, run_id: int,
                   control: dict | None = None) -> dict:
    """T1: curva propia (fin_busqueda) → red NUEVA hasta fin_entrenamiento con su `mejor_epoca` → 40 orígenes de prueba →
    métricas.

    `control` = {"mejor_epoca", "epoca_parada"} de AN-4 para este run_id (o None): se compara antes de entrenar la red final.
    `entrenamiento.epocas` (solo en vivo) reemplaza a `mejor_epoca`. Devuelve también la predicción, la red y la curva (no van
    al JSON). SemillaDivergente si la pérdida o el pronóstico no son finitos; ValueError si no se reproduce el control.
    """
    semilla, inicio = semilla_de(cfg_red, run_id), time.perf_counter()
    with _etapa("curva", control):  # la curva recibe la serie SIN la prueba, igual que en AN-4
        curva = rd.curva_de_aprendizaje(cfg_red, _hasta(serie, particion.fin_entrenamiento), calendario, particion, semilla)
    if control is not None:
        _exigir_mismas_epocas(curva, control, run_id)
    epocas = cfg_red["entrenamiento"]["epocas"] or curva["mejor_epoca"]  # e*_k, no epoca_parada
    comienzo_final = time.perf_counter()
    with _etapa("final"):
        red = rd.fabrica_red(cfg_red, particion.fin_entrenamiento, epocas, semilla)
        pred = ev.evaluar_origen_rodante(red, serie, calendario, particion.origenes_prueba, particion.horizonte,
                                         cfg_red["cuantiles"], particion=particion)
    comienzo_metricas = time.perf_counter()
    tabla = ev.metricas(pred, serie, particion, tramos=cfg_red["horizontes"]["tramos"])  # escala hasta fin_entrenamiento (A2)
    fin = time.perf_counter()
    return {"modelo": red.nombre, "run_id": run_id, "semilla": semilla, "estado": COMPLETADA, "mejor_epoca": curva["mejor_epoca"],
            "epoca_parada": curva["epoca_parada"], "epocas": red.epocas, "n_parametros": red.n_parametros(),
            "tiempo_s": fin - inicio,
            "tiempos": {"curva_s": comienzo_final - inicio, "ajuste_y_pronostico_s": comienzo_metricas - comienzo_final,
                        "metricas_s": fin - comienzo_metricas},
            "metricas": metricas_anidadas(tabla), "prediccion": pred, "red": red, "curva": curva}


def _sin_nan(v: float) -> float | None:
    """NaN → None (JSON no admite NaN; un grupo sin días observados queda explícito)."""
    return None if math.isnan(v) else float(v)


def _separar_todas(por_ruta: dict[str, dict]) -> dict:
    """{ruta o "TODAS": x} → {"TODAS": x, "por_ruta": {ruta: x}}."""
    return {ev.TODAS: por_ruta[ev.TODAS], "por_ruta": {r: v for r, v in por_ruta.items() if r != ev.TODAS}}


def _por_ruta(filas: pd.DataFrame) -> dict:
    """Métricas de un grupo (total o un tramo): {"TODAS": {métrica: valor}, "por_ruta": {…}}."""
    return _separar_todas({r: {m: _sin_nan(v) for m, v in zip(g["metrica"], g["valor"])}
                           for r, g in filas.groupby("ruta_id", sort=False)})


def _por_dia(filas: pd.DataFrame) -> dict:
    """Día a día: cada métrica es la lista de h = 1..30 (posición h − 1)."""
    ordenadas = filas.assign(h=filas["valor_agrupacion"].astype(int)).sort_values("h", kind="stable")
    return _separar_todas({r: {m: [_sin_nan(v) for v in x["valor"]] for m, x in g.groupby("metrica", sort=False)}
                           for r, g in ordenadas.groupby("ruta_id", sort=False)})


def metricas_anidadas(tabla: pd.DataFrame) -> dict:
    """Tabla de `evaluacion.metricas` → {TODAS, por_ruta, por_tramo: {tramo: {TODAS, por_ruta}}, por_dia: {TODAS, por_ruta}}."""
    grupo = {a: g for a, g in tabla.groupby("agrupacion", sort=False)}
    tramos = {t: _por_ruta(g) for t, g in grupo["tramo"].groupby("valor_agrupacion", sort=False)}
    return {**_por_ruta(grupo[ev.TOTAL]), "por_tramo": tramos, "por_dia": _por_dia(grupo["h"])}


# ================================================================================================= modelo guardado

def guardar_modelo(red: rd.RedM1, destino: Path) -> None:
    """`.pt` con lo necesario para pronosticar sin reentrenar; la media y la desviación de la log-escala van en el
    `state_dict`."""
    contenido = {"state_dict": {c: t.detach().cpu() for c, t in red.red.state_dict().items()}, "config": to_jsonable(red.cfg),
                 "modelo": red.nombre, "semilla": red.semilla, "epocas": red.epocas, "fin": str(red.fin),
                 "rutas": sorted(red._respaldo), "respaldo": dict(red._respaldo), "version_torch": str(torch.__version__)}
    memoria = io.BytesIO()
    torch.save(contenido, memoria)
    escribir_atomico(destino, lambda temporal: temporal.write_bytes(memoria.getvalue()))


class RedGuardada(rd.RedM1):
    """`RedM1` reconstruida desde un `.pt`: pronostica exactamente igual que la red en memoria y no se puede reentrenar."""

    def __init__(self, contenido: dict, serie: pd.DataFrame, calendario: pd.DataFrame) -> None:
        super().__init__(contenido["config"], date.fromisoformat(contenido["fin"]), contenido["epocas"], contenido["semilla"])
        self._historia, self._tabla = ve.leer_serie(serie), ve.tabla_calendario(calendario)
        rutas = sorted(self._historia["ruta_id"].unique())
        if rutas != contenido["rutas"]:
            raise ValueError(f"La serie tiene las rutas {rutas} y el modelo se entrenó con {contenido['rutas']}: usa la misma "
                             "serie")
        self._respaldo = dict(contenido["respaldo"])
        cfg = contenido["config"]
        with torch.random.fork_rng(devices=[]):  # los pesos iniciales se descartan: no mueve el generador global
            # marcadores con la forma correcta (k inicial, media y desviación de log-escala): load_state_dict los reemplaza todos
            red = rd.RedDemanda(cfg["modelo"], cfg["regularizacion"]["dropout"], [1.0] * len(rutas), 0.0, 1.0)
        red.load_state_dict(contenido["state_dict"], strict=True)
        self.red = red.to(resolver_device(cfg["device"])).eval()

    def ajustar(self, serie: pd.DataFrame, calendario: pd.DataFrame) -> None:
        """Siempre RuntimeError: es un modelo ya entrenado."""
        raise RuntimeError(f"{self.nombre}: un modelo cargado de disco no se reentrena; usa redes.fabrica_red para entrenar otro")


def cargar_modelo(ruta: str | Path, serie: pd.DataFrame, calendario: pd.DataFrame) -> RedGuardada:
    """Pronosticador desde `models/m1/<modelo>_seed<k>.pt`, sin reentrenar. Lo consumirán AN-8 (app) y AN-6/AN-7 (figuras y valor
    del pronóstico).

    `serie` es la historia hasta donde se quiera pronosticar y `calendario` debe cubrir el horizonte, como en el arnés; admite
    orígenes posteriores al último de prueba si los cubren. ValueError si las rutas no son las del entrenamiento.
    """
    return RedGuardada(torch.load(Path(ruta), map_location="cpu", weights_only=True), serie, calendario)


# ================================================================================================= resumen entre semillas (T7)

def _mejor_y_peor(metrica: str, valores: list[float]) -> tuple[float, float]:
    """Mínimo y máximo; en `cobertura_q…`, la más cercana y la más lejana del cuantil nominal (empate: el menor valor)."""
    if not metrica.startswith(PREFIJO_COBERTURA):
        return min(valores), max(valores)
    nominal = float(metrica.removeprefix(PREFIJO_COBERTURA))
    distancia = {v: abs(v - nominal) for v in sorted(set(valores))}
    return min(distancia, key=distancia.get), max(distancia, key=distancia.get)


def _desviacion(valores: Sequence[float]) -> float:
    """s = raíz(Σ (x − x̄)² / (K − 1)) (muestral, ddof = 1); 0 con un solo valor."""
    return float(np.std(valores, ddof=DDOF)) if len(valores) > 1 else 0.0


def _estadisticos(metrica: str, valores: list[float | None]) -> dict:
    """media, desviación muestral, mediana, mejor y peor. Si alguna semilla no tiene el valor (None), todo queda en None y
    `n_nulos` lo dice: no se promedian menos semillas."""
    nulos = sum(v is None for v in valores)
    if nulos:
        return {"media": None, "desviacion": None, "mediana": None, "mejor": None, "peor": None, "n_nulos": nulos}
    ordenados = sorted(valores)  # el resultado no depende del orden de las corridas
    mejor, peor = _mejor_y_peor(metrica, ordenados)
    return {"media": float(np.mean(ordenados)), "desviacion": _desviacion(ordenados), "mediana": float(np.median(ordenados)),
            "mejor": mejor, "peor": peor}


def _resumir_nivel(niveles: list[dict], solo_media: bool = False) -> dict:
    """{métrica: estadísticos} de una lista de {métrica: valor}, uno por semilla."""
    resumen = {m: _estadisticos(m, [n[m] for n in niveles]) for m in niveles[0]}
    return {m: e["media"] for m, e in resumen.items()} if solo_media else resumen


def _resumir_grupo(grupos: list[dict], solo_media: bool = False) -> dict:
    """{"TODAS", "por_ruta"} de una lista de grupos, uno por semilla."""
    return {ev.TODAS: _resumir_nivel([g[ev.TODAS] for g in grupos], solo_media),
            "por_ruta": {r: _resumir_nivel([g["por_ruta"][r] for g in grupos], solo_media) for r in grupos[0]["por_ruta"]}}


def resumir(corridas: list[dict]) -> dict:
    """Resumen entre las semillas VÁLIDAS (estado «completada»): {TODAS, por_ruta, por_tramo, n_validas, n_fallidas}.

    Por métrica: media, desviación MUESTRAL (ddof = 1; con una semilla 0.0), mediana, mejor y peor. «mejor»/«peor» =
    mínimo/máximo en MAE, RMSE, MASE y pinball; en cobertura, la más CERCANA / más LEJANA del cuantil nominal. `por_tramo`: solo
    la media. Una semilla con valor nulo deja la métrica en None con `n_nulos`. ValueError si no hay ninguna semilla válida.
    """
    validas = [c["metricas"] for c in corridas if c["estado"] == COMPLETADA]
    if not validas:
        raise ValueError(f"No hay ninguna semilla válida entre las {len(corridas)}: no se puede resumir")
    tramos = {t: _resumir_grupo([m["por_tramo"][t] for m in validas], solo_media=True) for t in validas[0]["por_tramo"]}
    return {**_resumir_grupo(validas), "por_tramo": tramos, "n_validas": len(validas), "n_fallidas": len(corridas) - len(validas)}


def _comparar_nivel(mases: list[float | None], referencia: float | None) -> dict:
    """d_k = MASE_k − MASE_referencia: media, desviación muestral y número de semillas con MASE ESTRICTAMENTE menor."""
    if referencia is None or any(v is None for v in mases):
        return {"mase_referencia": referencia, "diferencia_media": None, "desviacion": None, "n_semillas_mejores": None,
                "n_validas": len(mases)}
    d = [v - referencia for v in mases]
    return {"mase_referencia": referencia, "diferencia_media": float(np.mean(d)), "desviacion": _desviacion(d),
            "n_semillas_mejores": sum(v < referencia for v in mases), "n_validas": len(mases)}


def comparar_con_referencia(corridas: list[dict], referencia: dict) -> dict:
    """Comparación de la MASE de cada semilla válida con la de la referencia (determinista), TODAS y por ruta. Es descriptiva."""
    validas = [c["metricas"] for c in corridas if c["estado"] == COMPLETADA]
    return {ev.TODAS: _comparar_nivel([m[ev.TODAS]["mase"] for m in validas], referencia[ev.TODAS]["mase"]["media"]),
            "por_ruta": {r: _comparar_nivel([m["por_ruta"][r]["mase"] for m in validas], v["mase"]["media"])
                         for r, v in referencia["por_ruta"].items()}}


# ================================================================================================= referencias (E3)

def presupuesto_de_referencia(nombre: str, cfg: dict, particion: ev.Particion) -> dict:
    """Bloque del modelo en `presupuesto.json` (Camila), comprobando que es de los mismos datos, calendario y partición (núcleo
    §6)."""
    ruta = Path(cfg["experimento"]["presupuesto_referencias"])
    if not ruta.is_file():
        raise ValueError(f"No existe {ruta} (experimento.presupuesto_referencias): lo escribe src/m1_demanda/referencia.py")
    bloque = load_json(ruta).get("modelos", {}).get(nombre)
    if bloque is None:
        raise ValueError(f"{ruta} no trae el modelo {nombre}: corre las referencias de Camila o corrige experimento.referencias")
    _exigir_claves(bloque, CLAVES_REFERENCIA, f"{ruta}: modelos.{nombre}")
    comunes = huellas_comunes(cfg, particion)
    actual = {c: comunes[c] for c in ("particion_sha256", "demanda_diaria_sha256", "calendario_sha256")}
    previa = bloque["evidencia"]
    difieren = [f"{c}: {previa.get(c)!r} frente a {v!r}" for c, v in actual.items() if previa.get(c) != v]
    if difieren:
        raise ValueError(f"La referencia {nombre} es de otros datos (comparación no justa): {'; '.join(difieren)}. Vuelve a "
                         "correr las referencias con los datos actuales")
    return bloque


def comprobar_referencias(plan: Plan) -> None:
    """Antes de entrenar: existen los parquet de las referencias y su presupuesto es de los mismos datos."""
    for ruta in plan.cfg["experimento"]["referencias"]:
        if not Path(ruta).is_file():
            raise ValueError(f"No existe la referencia {ruta}: corre las referencias de Camila o corrige experimento.referencias")
        presupuesto_de_referencia(nombre_de_referencia(ruta), plan.cfg, plan.particion)


def resumen_referencia(ruta_parquet: str | Path, serie: pd.DataFrame, particion: ev.Particion, cfg: dict) -> dict:
    """Bloque de una referencia en `summary.json`: métricas de `metricas_desde_archivo` (no se reajusta nada), una corrida,
    desviación 0, complejidad, presupuesto, tiempo y device del archivo de Camila (E3: 0 configuraciones) y el SHA-256 del
    parquet. ValueError si no trae los cuantiles."""
    tabla = ev.metricas_desde_archivo(ruta_parquet, serie, particion, tramos=cfg["horizontes"]["tramos"])
    faltan = [q for q in cfg["cuantiles"] if f"pinball_{nombre_cuantil(q)}" not in set(tabla["metrica"])]
    if faltan:
        raise ValueError(f"{ruta_parquet} no trae los cuantiles {faltan} (núcleo §5.3)")
    nombre = str(tabla["modelo"].iloc[0])
    p = presupuesto_de_referencia(nombre, cfg, particion)
    return {**resumir([{"estado": COMPLETADA, "metricas": metricas_anidadas(tabla)}]), "n_semillas": 1, "semillas": [],
            "semillas_fallidas": [], "n_parametros": p["n_parametros"],
            "n_configuraciones_busqueda": p["n_configuraciones_busqueda"], "n_entrenamientos_busqueda": 0,
            "tiempo_busqueda_s": 0.0, "tiempo_total_s": p["tiempo_total_s"], "device": p["device"], "hilos": None,
            "evidencia": p["evidencia"], "pred_test_sha256": rd.sha256(str(ruta_parquet))}


# ================================================================================================= archivos de una semilla

def escribir_atomico(destino: Path, escribir: Callable[[Path], object]) -> None:
    """`escribir(temporal)` en la misma carpeta y `os.replace`: el destino queda entero o como estaba."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(f".{destino.name}.{os.getpid()}.tmp")
    try:
        escribir(temporal)
        os.replace(temporal, destino)
    finally:
        temporal.unlink(missing_ok=True)


def ruta_semilla(plan: Plan, nombre: str, run_id: int) -> Path:
    """JSON de la semilla: su existencia significa «semilla completa»."""
    return plan.carpeta / "semillas" / f"{nombre}_seed{run_id}.json"


def rutas_acompanantes(plan: Plan, nombre: str, run_id: int) -> dict[str, Path]:
    """Archivos que acompañan al JSON de una semilla; la de `run_id` 0 trae además los principales del modelo (T4, T6)."""
    base, rutas = f"{nombre}_seed{run_id}", {}
    rutas["pred"] = plan.carpeta / "semillas" / "pred" / f"{base}.parquet"
    rutas["modelo"] = plan.modelos / f"{base}.pt"
    rutas["curva"] = plan.carpeta / "curvas" / f"{base}.json"
    if run_id == 0:
        rutas["pred_test"] = plan.carpeta / f"{ev.PREFIJO_ARCHIVO}{nombre}.parquet"
        rutas["curva_principal"] = plan.carpeta / "curvas" / f"{nombre}.json"
        rutas["arquitectura"] = plan.carpeta / "arquitectura" / f"{nombre}.json"
    return rutas


def _documento(red: RedPlan, contenido: dict, archivos: dict[str, str]) -> dict:
    """JSON de una semilla: lo de la corrida + evidencia (T9) + huella informativa de este archivo + SHA-256 de los
    acompañantes."""
    return {**contenido, "evidencia": red.evidencia, "experimento_sha256": EXPERIMENTO_SHA256, "archivos": archivos}


def guardar_semilla(plan: Plan, red: RedPlan, corrida: dict) -> None:
    """Escribe primero los acompañantes (predicción, modelo, curva…) y AL FINAL el JSON, todos de forma atómica."""
    run_id = corrida["run_id"]
    rutas = rutas_acompanantes(plan, red.nombre, run_id)
    pred, curva = corrida["prediccion"], corrida["curva"]
    for clave in ("pred", "pred_test"):
        if clave in rutas:
            escribir_atomico(rutas[clave], lambda temporal: pred.to_parquet(temporal, index=False))
    guardar_modelo(corrida["red"], rutas["modelo"])
    for clave in ("curva", "curva_principal"):
        if clave in rutas:
            save_json(rutas[clave], curva, sangria=None)
    if "arquitectura" in rutas:
        save_json(rutas["arquitectura"], rd.arquitectura(corrida["red"].red, corrida["red"].cfg))
    contenido = {c: v for c, v in corrida.items() if c not in ("prediccion", "red", "curva")}
    huellas = {clave: rd.sha256(str(ruta)) for clave, ruta in rutas.items()}
    save_json(ruta_semilla(plan, red.nombre, run_id), _documento(red, contenido, huellas), sangria=None)


def guardar_fallida(plan: Plan, red: RedPlan, run_id: int, error: SemillaDivergente, tiempo_s: float) -> None:
    """JSON de una semilla que divergió: sin métricas, sin acompañantes y con la etapa. No se reemplaza ni se reintenta."""
    contenido = {"modelo": red.nombre, "run_id": run_id, "semilla": semilla_de(red.cfg, run_id), "estado": FALLIDA,
                 "etapa": error.etapa, "mensaje": str(error), "tiempo_s": tiempo_s}
    save_json(ruta_semilla(plan, red.nombre, run_id), _documento(red, contenido, {}), sangria=None)


def _problemas_de_semilla(plan: Plan, red: RedPlan, run_id: int, doc: dict) -> list[str]:
    """Lo que impide dar por buena una semilla ya escrita: identidad, evidencia y acompañantes."""
    esperado = {"modelo": red.nombre, "run_id": run_id, "semilla": semilla_de(red.cfg, run_id)}
    problemas = [f"{c} es {doc.get(c)!r} y debería ser {v!r}" for c, v in esperado.items() if doc.get(c) != v]
    evidencia = doc.get("evidencia", {})
    problemas += [f"evidencia.{c}: archivo {evidencia.get(c)!r}, ahora {v!r}"
                  for c, v in red.evidencia.items() if evidencia.get(c) != v]
    rutas = rutas_acompanantes(plan, red.nombre, run_id)
    if doc.get("estado") == COMPLETADA:
        for clave, ruta in rutas.items():
            if not ruta.is_file():
                problemas.append(f"falta {ruta}")
            elif rd.sha256(str(ruta)) != doc.get("archivos", {}).get(clave):
                problemas.append(f"cambió {ruta}")
    elif doc.get("estado") == FALLIDA:  # una que divergió no escribe acompañantes: si los hay, sí terminó
        problemas += [f"está como fallida pero existe {ruta}" for ruta in rutas.values() if ruta.exists()]
    else:
        problemas.append(f"estado desconocido {doc.get('estado')!r}")
    return problemas


def _semillas_escritas(plan: Plan, red: RedPlan) -> list[int]:
    """`run_id` de todos los JSON de semilla de la red que hay en disco."""
    patron = re.compile(rf"{re.escape(red.nombre)}_seed(\d+)\.json")
    encontrados = (patron.fullmatch(p.name) for p in (plan.carpeta / "semillas").glob(f"{red.nombre}_seed*.json"))
    return sorted(int(m.group(1)) for m in encontrados if m)


def comprobar_semillas(plan: Plan, redes: Sequence[RedPlan]) -> None:
    """Comprueba TODAS las semillas ya escritas de `redes` (T9). ValueError con todas las que no cuadran; no borra ni mezcla
    nada."""
    malas = []
    for red in redes:
        for run_id in _semillas_escritas(plan, red):
            ruta = ruta_semilla(plan, red.nombre, run_id)
            problemas = _problemas_de_semilla(plan, red, run_id, load_json(ruta))
            malas += [f"{ruta}: {'; '.join(problemas)}"] if problemas else []
    if malas:
        arreglo = ("borra esos archivos para repetirlas o usa otras carpetas (--set experimento.carpeta=… --set "
                   "experimento.modelos=…)" if plan.oficial else "vuelve a correr la demo sin experimento.solo_resumen")
        raise ValueError(f"Hay semillas de otra corrida o incompletas: {' | '.join(malas)}. No se mezclan: {arreglo}")


def leer_semillas(plan: Plan, red: RedPlan) -> dict[int, dict]:
    """{run_id: JSON} de las semillas escritas con run_id < n_semillas."""
    return {k: load_json(ruta_semilla(plan, red.nombre, k)) for k in _semillas_escritas(plan, red) if k < plan.n_semillas}


# ================================================================================================= bucle de semillas (T3b, T8b)

def maximo_de_fallidas(n_semillas: int) -> int:
    """Semillas fallidas que se toleran: ⌊10 % de n⌋ (3 de 30; 0 si n < 10)."""
    return n_semillas * PORCENTAJE_MAX_FALLIDAS // 100


def exigir_fallidas_tolerables(plan: Plan, red: RedPlan) -> None:
    """T3b: ValueError si falló `run_id` 0 (la de T4) o si hay más fallidas de las toleradas, contando las ya escritas."""
    fallidas = {k: d for k, d in leer_semillas(plan, red).items() if d["estado"] == FALLIDA}
    if 0 in fallidas:
        raise ValueError(f"{red.nombre}: falló run_id = 0 en la etapa {fallidas[0]['etapa']} ({fallidas[0]['mensaje']}); es la "
                         "del pred_test y de la app (T4). Quedó registrada; pregunta a Andrés antes de seguir")
    if len(fallidas) > maximo_de_fallidas(plan.n_semillas):
        raise ValueError(f"{red.nombre}: {len(fallidas)} semillas fallidas {sorted(fallidas)} de {plan.n_semillas} y se toleran "
                         f"{maximo_de_fallidas(plan.n_semillas)} (T3b). Quedaron registradas; pregunta a Andrés antes de seguir")


def _ruta_candado(ruta_json: Path) -> Path:
    """Candado de una semilla; `*.tmp` está en .gitignore."""
    return ruta_json.with_suffix(".lock.tmp")


def _error_de_candado(ruta: Path) -> ValueError:
    """Error (sin lanzar) de una semilla que otro proceso tiene tomada."""
    return ValueError(f"Otro proceso corre esa semilla (existe {ruta}): usa run_ids distintos en cada proceso; si ya no corre "
                      "ninguno, borra ese archivo y relanza")


@contextmanager
def candado_semilla(ruta_json: Path) -> Iterator[None]:
    """Candado entre procesos de UNA semilla (`O_CREAT | O_EXCL`, como `hpo.candado`, pero sin esperar: otra semilla tarda
    minutos)."""
    ruta = _ruta_candado(ruta_json)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise _error_de_candado(ruta) from None
    os.close(descriptor)
    try:
        yield
    finally:
        ruta.unlink(missing_ok=True)


def _linea_de_avance(red: RedPlan, run_id: int, doc: dict) -> str:
    """Época, tiempo y estado; SIN métricas, para no mirar la prueba mientras corre."""
    detalle = f"época {doc['mejor_epoca']}/{doc['epoca_parada']}" if doc["estado"] == COMPLETADA else f"etapa {doc['etapa']}"
    return f"[{red.nombre}] run_id {run_id} semilla {doc['semilla']}: {doc['estado']}, {detalle}, {doc['tiempo_s']:.0f} s"


def correr_y_guardar(plan: Plan, red: RedPlan, run_id: int, serie: pd.DataFrame, calendario: pd.DataFrame) -> None:
    """Una semilla: la corre y la escribe bajo su candado, o la salta si ya está (las existentes ya se comprobaron)."""
    ruta = ruta_semilla(plan, red.nombre, run_id)
    if ruta.is_file():
        return
    with candado_semilla(ruta):
        if ruta.is_file():  # otro proceso la terminó entre tanto
            comprobar_semillas(plan, [red])
            return
        inicio = time.perf_counter()
        try:
            corrida = correr_semilla(red.cfg, serie, calendario, plan.particion, run_id, red.control.get(run_id))
        except SemillaDivergente as error:
            guardar_fallida(plan, red, run_id, error, time.perf_counter() - inicio)
        else:
            guardar_semilla(plan, red, corrida)
    print(_linea_de_avance(red, run_id, load_json(ruta)), flush=True)
    exigir_fallidas_tolerables(plan, red)


# ================================================================================================= en vivo: sin reanudar (E1)

def _archivos_de_redes(plan: Plan) -> Iterator[tuple[str, int, Path]]:
    """(modelo, run_id, ruta) de cada archivo de semilla que este módulo escribe, en las carpetas del plan (cualquier red). Los
    principales del modelo (`pred_test_…`, `curvas/<modelo>.json`, `arquitectura/…`) cuentan como de `run_id` 0."""
    patron = re.compile(rf"(red_(?:{'|'.join(rd.TIPOS)}))_seed(\d+)")
    semillas = plan.carpeta / "semillas"
    lugares = ((semillas, ".json"), (semillas / "pred", ".parquet"), (plan.carpeta / "curvas", ".json"), (plan.modelos, ".pt"))
    for carpeta, extension in lugares:
        for ruta in sorted(carpeta.glob(f"red_*_seed*{extension}")):
            if hallado := patron.fullmatch(ruta.stem):
                yield hallado.group(1), int(hallado.group(2)), ruta
    for nombre in (f"red_{t}" for t in rd.TIPOS):
        for clave in PRINCIPALES:
            ruta = rutas_acompanantes(plan, nombre, 0)[clave]
            if ruta.is_file():
                yield nombre, 0, ruta


def _semillas_que_se_conservan(plan: Plan, red: RedPlan) -> set[int]:
    """En vivo: las semillas del rango que NO se piden, salvo las que tienen un JSON con otra evidencia. Entran las de la misma
    red y las que aún no tienen JSON: otro proceso de la misma demo puede estar corriéndolas."""
    def es_de_otra_red(run_id: int) -> bool:
        """Hay JSON de esa semilla y su evidencia no es la de esta red."""
        try:
            return load_json(ruta_semilla(plan, red.nombre, run_id)).get("evidencia") != red.evidencia
        except FileNotFoundError:  # no existe todavía, u otro proceso la está rehaciendo
            return False

    return {k for k in range(plan.n_semillas) if k not in plan.run_ids and not es_de_otra_red(k)}


def _exigir_sin_enlaces(plan: Plan, rutas: Sequence[Path]) -> None:
    """ValueError si una subcarpeta de la demo o un archivo por borrar es un enlace o cae fuera de su carpeta `_demo` resuelta."""
    raices = (plan.carpeta, plan.modelos)
    subcarpetas = [plan.carpeta / d for d in ("semillas", "semillas/pred", "curvas", "arquitectura")]
    for ruta in (*subcarpetas, *rutas):
        raiz = next(r for r in raices if ruta.is_relative_to(r))
        if ruta.is_symlink() or not ruta.resolve().is_relative_to(raiz.resolve()):
            raise ValueError(f"{ruta} es un enlace o apunta fuera de {raiz}: una demo solo borra y escribe dentro de su carpeta "
                             f"{SUFIJO_DEMO}. Quita el enlace o usa otra carpeta")


def limpiar_demo(plan: Plan) -> None:
    """E1: una demo no reanuda. Borra de ESAS carpetas `_demo` los archivos que este módulo escribió en demos anteriores (las
    semillas que se van a correr, las de otros modelos, otra red u otro rango) y el summary.json. ValueError si el plan es
    oficial, si las carpetas no son `_demo`, si hay enlaces hacia fuera o si otro proceso corre una de esas semillas (y entonces
    no borra nada)."""
    if plan.oficial:
        raise ValueError("Solo se limpian las carpetas de una demo en vivo; en la corrida oficial nada se borra (T9)")
    exigir_carpetas_demo(plan.cfg)
    (red,) = plan.redes
    tomadas = [c for c in (_ruta_candado(ruta_semilla(plan, red.nombre, k)) for k in plan.run_ids) if c.exists()]
    if tomadas:
        raise _error_de_candado(tomadas[0])
    conservar = _semillas_que_se_conservan(plan, red)
    sobran = [ruta for nombre, run_id, ruta in _archivos_de_redes(plan) if nombre != red.nombre or run_id not in conservar]
    sobran.append(plan.carpeta / "summary.json")
    _exigir_sin_enlaces(plan, sobran)
    for ruta in sobran:
        ruta.unlink(missing_ok=True)


# ================================================================================================= summary.json (T7)

def semillas_que_faltan(plan: Plan) -> list[str]:
    """Nombres de las semillas sin JSON de TODAS las redes del resumen."""
    return [f"{red.nombre}_seed{k}" for red in plan.redes_resumen
            for k in sorted(set(range(plan.n_semillas)) - set(_semillas_escritas(plan, red)))]


def _sin_semillas_de_busqueda(red: RedPlan, corridas: list[dict]) -> dict | None:
    """Sensibilidad: MASE («TODAS») de las semillas válidas que NO participaron en la reevaluación de AN-4 (`red.control`). None
    en vivo; con ninguna restante, la media y la desviación quedan en None."""
    if not red.control:
        return None
    resto = [c for c in corridas if c["estado"] == COMPLETADA and c["run_id"] not in red.control]
    e = _estadisticos("mase", [c["metricas"][ev.TODAS]["mase"] for c in resto]) if resto else {"media": None, "desviacion": None}
    return {"n_validas": len(resto), "run_ids_excluidos": sorted(red.control), "mase": {c: e[c] for c in ("media", "desviacion")}}


def _nota_de_solapamiento(particion: ev.Particion) -> str:
    """Cuántos días distintos hay detrás de los pares (origen, h) de la prueba: pocas fechas y muchas repeticiones."""
    dias = [o + timedelta(days=h) for o in particion.origenes_prueba for h in range(1, particion.horizonte + 1)]
    veces = Counter(dias)
    return (f"La prueba tiene {len(dias)} pares (origen, h) por ruta pero solo {len(veces)} fechas distintas (cada una "
            f"la pronostican de {min(veces.values())} a {max(veces.values())} orígenes): las filas no son independientes y la "
            "desviación entre semillas no mide la variabilidad de los datos.")


def _bloque_red(plan: Plan, red: RedPlan, corridas: list[dict]) -> dict:
    """Bloque de una red en `summary.json` (núcleo §5.9 y §6)."""
    parametros = {c["n_parametros"] for c in corridas if c["estado"] == COMPLETADA}
    if len(parametros) > 1:
        raise ValueError(f"{red.nombre}: las semillas no tienen el mismo número de parámetros {sorted(parametros)}: revisa sus "
                         "JSON")
    resumen = resumir(corridas)
    return {**resumen, "n_semillas": plan.n_semillas, "semillas": [c["semilla"] for c in corridas],
            "semillas_fallidas": [c["semilla"] for c in corridas if c["estado"] == FALLIDA], "n_parametros": parametros.pop(),
            **red.presupuesto, "tiempo_total_s": sum(c["tiempo_s"] for c in corridas), "device": red.evidencia["device"],
            "hilos": red.evidencia["hilos"], "sin_semillas_de_busqueda": _sin_semillas_de_busqueda(red, corridas),
            "evidencia": red.evidencia}


def armar_resumen(plan: Plan, serie: pd.DataFrame) -> dict:
    """Contenido de `summary.json`, SIEMPRE desde los archivos de las semillas y los parquet de las referencias."""
    corridas = {r.nombre: [d for _, d in sorted(leer_semillas(plan, r).items())] for r in plan.redes_resumen}
    modelos = {r.nombre: _bloque_red(plan, r, corridas[r.nombre]) for r in plan.redes_resumen}
    for ruta in plan.cfg["experimento"]["referencias"]:
        modelos[nombre_de_referencia(ruta)] = resumen_referencia(ruta, serie, plan.particion, plan.cfg)
    regresion = modelos[REFERENCIA_COMPARACION]
    comparacion = {"referencia": REFERENCIA_COMPARACION, "metrica": "mase",
                   "redes": {n: comparar_con_referencia(c, regresion) for n, c in corridas.items()}}
    comun = plan.redes_resumen[0].evidencia
    notas = [*NOTAS, _nota_de_solapamiento(plan.particion), *(NOTAS_OFICIALES if plan.oficial else ())]
    return {"oficial": plan.oficial, "n_semillas": plan.n_semillas,
            "mejor_red": plan.mejor_red, "modelos": modelos, "comparacion": comparacion,
            "evidencia": {c: comun[c] for c in CAMPOS_PUBLICOS if c != "oficial"},
            "experimento_sha256": sorted({d["experimento_sha256"] for c in corridas.values() for d in c}), "notas": notas}


def cerrar(plan: Plan, serie: pd.DataFrame) -> int:
    """Escribe `summary.json` si están todas las semillas de todas las redes; si no, dice cuáles faltan (error con
    `solo_resumen`)."""
    faltan = semillas_que_faltan(plan)
    if faltan:
        mensaje = f"summary.json no se escribe: faltan {len(faltan)} semillas: {', '.join(faltan)}"
        if plan.cfg["experimento"]["solo_resumen"]:
            raise ValueError(f"{mensaje}. Córrelas (experimento.run_ids) antes de experimento.solo_resumen=true")
        print(mensaje, flush=True)
        return 0
    for red in plan.redes_resumen:
        exigir_fallidas_tolerables(plan, red)
    comprobar_semillas(plan, plan.redes_resumen)  # también las que escribió otro proceso
    ruta = save_json(plan.carpeta / "summary.json", armar_resumen(plan, serie))
    print(f"Escrito {ruta} con {plan.n_semillas} semillas por red", flush=True)
    return 0


# ================================================================================================= main

def escribir_mejor_red(plan: Plan) -> int:
    """`mejor_red.json` (T5, E2), sin abrir la demanda. Si ya existe con otro contenido, ValueError: no se reescribe en
    silencio."""
    ruta = plan.carpeta / "mejor_red.json"
    if ruta.is_file():
        exigir_mejor_red(plan)
    else:
        save_json(ruta, plan.mejor_red)
    print(f"{ruta}: {plan.mejor_red['modelo']}. Súbelo en un commit antes de lanzar las semillas", flush=True)
    return 0


def exigir_mejor_red(plan: Plan) -> None:
    """La corrida oficial solo empieza con `mejor_red.json` ya escrito e igual al que sale de `hpo_ensayos.json`."""
    ruta = plan.carpeta / "mejor_red.json"
    if not ruta.is_file():
        raise ValueError(f"Falta {ruta}: escríbelo con --set experimento.solo_mejor_red=true y súbelo en un commit ANTES de "
                         "evaluar la prueba (T5, E2)")
    if load_json(ruta) != plan.mejor_red:
        raise ValueError(f"{ruta} no coincide con hpo_ensayos.json (mejor red {plan.mejor_red['modelo']}): si la búsqueda "
                         "cambió a propósito, bórralo, vuelve a escribirlo con experimento.solo_mejor_red=true y súbelo en un "
                         "commit")


def main(cfg: dict) -> int:
    """Corre las semillas pedidas y, cuando están todas, escribe `summary.json`. `run.py` ya imprime la config resuelta.

    Orden: validar y guardas T3 → `mejor_red.json` → referencias → (en vivo, limpiar la demo anterior) → TODAS las semillas ya
    escritas → recién entonces se abre la demanda y se entrena. Con `solo_mejor_red` o `solo_resumen` no se entrena nada.
    """
    plan = preparar(cfg)
    if cfg["experimento"]["solo_mejor_red"]:
        return escribir_mejor_red(plan)
    if plan.oficial:
        exigir_mejor_red(plan)
    comprobar_referencias(plan)
    if not plan.oficial and not cfg["experimento"]["solo_resumen"]:
        limpiar_demo(plan)
    comprobar_semillas(plan, plan.redes_resumen)
    for red in plan.redes_resumen:
        exigir_fallidas_tolerables(plan, red)
    serie, calendario = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
    if not cfg["experimento"]["solo_resumen"]:
        print(f"{'Corrida oficial' if plan.oficial else 'Modo en vivo'}: {plan.n_semillas} semillas; run_ids "
              f"{list(plan.run_ids)} de {[r.nombre for r in plan.redes]}", flush=True)
        for red in plan.redes:
            for run_id in plan.run_ids:
                correr_y_guardar(plan, red, run_id, serie, calendario)
    return cerrar(plan, serie)
