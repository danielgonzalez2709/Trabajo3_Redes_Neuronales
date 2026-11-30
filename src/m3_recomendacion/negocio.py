"""M3 — evaluación de negocio (JJ-6; D26–D30 de docs/spec/partes/juanjose.md §3.3). Segunda etapa de ``run.py m3``.

Qué responde cada parte (todas las cifras salen de un cálculo de este módulo sobre ``data/processed/m3/`` y los resultados
guardados del experimento; nada se escribe a mano):

  D26 usuarios nuevos (negocio 1)   30 repeticiones: se ocultan TODAS las interacciones de train y de validación de 100 usuarios
                                    de prueba y se comparan popularidad, red (índice de id 0), contenido y aleatorio sobre su
                                    interacción de prueba (candidatos = todo el catálogo). Es la ÚNICA parte que reentrena.
  D27 concentración (negocio 2)     desde ``recomendaciones_prueba.parquet``: cobertura, Gini, HHI, cuota del top x % más popular
                                    (con pertenencia fraccional en los empates), reparto por lugar frente a la demanda y holguras.
  D28 campaña (negocio 3)           un lugar, el 20 % de la población con mayor puntaje de la red de la app; la tasa de conversión
                                    sale SOLO de validación (IC de Wilson); una comprobación en prueba va aparte y rotulada.
  D29 cinco usuarios                selección determinista por roles; top-5 de la red igual al de la app y de la mejor referencia.
  D30 H-M3-7, H-M3-8, H-M3-9        regla de veredicto de JJ-2 con efecto mínimo 0,003 y, aparte, el criterio propio de cada una.

Fuga (D9). Ningún modelo ve interacciones de prueba (la red las descarta al entrar). La simulación de D26 no deja NADA de los
usuarios nuevos en train ni en validación (la parada temprana de la red tampoco puede verlos). La tasa de la campaña usa solo
validación. Toda estadística de interacciones que entra a un modelo o a una regla se calcula con el train reducido. Las rutas y
los nombres de las salidas viven en la config (bloque ``negocio``), no aquí: la guarda de ``tests/test_fuga_m3.py`` vigila este
archivo como a cualquier modelo.

Semillas. La repetición r de D26 usa ``make_rng(base_seed, r)`` para elegir a los nuevos y una generadora nueva con esa misma
semilla (base_seed + r) para ajustar y ordenar cada estrategia, igual que el arnés. Los remuestreos de D28 y D30 usan los
``run_id`` de ``negocio.azar``.
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from src.comun.config import load_config
from src.comun.eda import escribir_hipotesis, leer_hipotesis
from src.comun.results import load_json, save_json
from src.comun.seeds import make_rng
from src.m3_recomendacion import contenido as contenido_m3
from src.m3_recomendacion import eda_estadistica as est
from src.m3_recomendacion import eda_hipotesis as hip
from src.m3_recomendacion import exportar, experimento, metricas, particion
from src.m3_recomendacion.referencias import MODELOS

ESTRATEGIAS = ("popularidad", "red", "contenido", "aleatorio")
K_LUGARES_DISTINTOS = 3                       # D27: «lugares distintos en el top-3»
K_PRINCIPAL = 5                               # NDCG@5: el de H-M3-7 y H-M3-9, la parada temprana de la red y la referencia de D29
MODELOS_NECESARIOS = ("popularidad", "mf_als", "aleatorio", "red")
HIPOTESIS_DE_MODELADO = ("H-M3-7", "H-M3-8", "H-M3-9")
MARCA_CRITERIO_JJ6 = " Criterio aplicado en JJ-6 (D30): "
FAMILIA_MODELADO, FAMILIA_COMPLEMENTARIA = "modelado", "complementaria"
TIPOS_DE_NOTA = {"popularidad": "Popularidad de train", "red": "Red de dos torres (índice de id 0)",
                 "contenido": "Contenido + popularidad", "aleatorio": "Aleatorio"}


# =========================================================================== utilidades de config y de formato
def _neg(cfg: dict) -> dict:
    return cfg["negocio"]


def carpeta_de_salida(cfg: dict) -> Path:
    """``negocio.salida.carpeta`` o, si es nula, ``<salida.carpeta>/negocio``."""
    carpeta = _neg(cfg)["salida"]["carpeta"]
    return Path(carpeta) if carpeta else Path(cfg["salida"]["carpeta"]) / "negocio"


def _ruta_resultado(cfg: dict, clave: str) -> Path:
    return Path(cfg["salida"]["carpeta"]) / _neg(cfg)["entrada"][clave]


def _ruta_modelo(cfg: dict, clave: str) -> Path:
    return Path(cfg["salida"]["modelos"]) / _neg(cfg)["entrada"][clave]


def _config_usada(cfg: dict, *, extra: dict | None = None) -> dict:
    """La config que determina las cifras (sin rutas de salida): se escribe en cada JSON. ``extra`` agrega lo leído de otra
    config (p. ej. los parámetros de configs/m3/eda.yaml)."""
    neg = {k: v for k, v in _neg(cfg).items() if k not in ("salida", "ejecutar", "entrada")}
    neg["hipotesis"] = {k: v for k, v in neg["hipotesis"].items() if k != "archivo_eda"}
    out = {"negocio": neg, "semillas": cfg["semillas"], "evaluacion": cfg["evaluacion"]}
    if extra:
        out.update(extra)
    return out


def _miles(n) -> str:
    """Separador de miles con espacio, como en el blog («1 066»)."""
    return f"{int(n):,}".replace(",", " ")


def _pct(fraccion: float) -> str:
    """«20 %» para 0,20 (sin ceros de más)."""
    return f"{100 * fraccion:g} %"


def _c(x, dec: int = 3) -> str:
    """Número con coma decimal (como en el resto de los textos); un valor que redondea a 0 se escribe sin signo."""
    x = float(x)
    return hip._f(0.0 if round(x, dec) == 0 else x, dec)


def _resumen_min_max(valores) -> dict:
    """media, desviación (ddof = 1), mínimo, máximo y n (las claves de ``metricas.resumir_concentracion``, que son las que ya tienen
    los JSON): para Gini y HHI y también para lo que no tiene una dirección de «mejor» (cuotas, conteos, listas distintas)."""
    return metricas.resumir_concentracion(valores)


# =========================================================================== estadística auxiliar
def wilson(k: int, n: int, nivel: float = 0.95) -> tuple[float, float]:
    """Intervalo de Wilson de una proporción k/n: centro (p̂ + z²/2n)/(1 + z²/n), mitad z·sqrt(p̂(1−p̂)/n + z²/4n²)/(1 + z²/n)."""
    if n <= 0:
        raise ValueError(f"wilson: n debe ser >= 1; se recibió {n}")
    z = float(norm.ppf(1.0 - (1.0 - nivel) / 2.0))
    p = k / n
    d = 1.0 + z * z / n
    centro = (p + z * z / (2.0 * n)) / d
    mitad = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / d
    return max(0.0, centro - mitad), min(1.0, centro + mitad)


def error_binomial(p0: float, n: int) -> float:
    """Error muestral binomial de una proporción con valor esperado p0 y n usuarios: sqrt(p0 (1 − p0) / n)."""
    return math.sqrt(p0 * (1.0 - p0) / n)


def n_objetivo(n: int, fraccion: float) -> int:
    """N = ceil(fracción · n) (al menos 1; el redondeo a 9 decimales evita 100,00000000000001 → 101)."""
    return est.n_top(n, fraccion)


def tasa_en_grupo_objetivo(puntajes, ids, aciertos, fraccion: float, nivel: float = 0.95) -> dict:
    """Tasa de conversión del ``fraccion`` superior por puntaje: aciertos del grupo / tamaño del grupo, con su IC de Wilson,
    y la tasa base (todos). Desempate de puntajes iguales: ``usuario_id`` ascendente (declarado)."""
    puntajes, ids, aciertos = np.asarray(puntajes, float), np.asarray(ids, "int64"), np.asarray(aciertos, float)
    n = len(puntajes)
    if n == 0:
        raise ValueError("tasa_en_grupo_objetivo: sin usuarios; no hay tasa que medir")
    orden = np.lexsort((ids, -puntajes))
    k = n_objetivo(n, fraccion)
    grupo = orden[:k]
    n_ac = int(aciertos[grupo].sum())
    base = int(aciertos.sum())
    return {"n_grupo": int(k), "n_aciertos": n_ac, "tasa": n_ac / k, "wilson": list(wilson(n_ac, k, nivel)),
            "n_base": int(n), "n_aciertos_base": base, "tasa_base": base / n, "wilson_base": list(wilson(base, n, nivel)),
            "ids_grupo": [int(i) for i in ids[grupo]], "umbral_puntaje": float(puntajes[grupo[-1]])}


def conversiones_esperadas(tasa: float, intervalo, n: int) -> dict:
    """Conversiones esperadas = tasa · N con el intervalo de la tasa por N (los límites de Wilson multiplicados por N)."""
    return {"N": int(n), "esperadas": float(tasa * n), "ic": [float(intervalo[0] * n), float(intervalo[1] * n)]}


def prueba_pareada(d, rng: np.random.Generator, n_permutaciones: int, n_bootstrap: int, nivel: float, bloque: int = 2500) -> dict:
    """Efecto = media de las diferencias pareadas ``d`` (una por usuario), alternativa «mayor».

    p por permutación de signos (cada diferencia cambia de signo con probabilidad 1/2, nula de simetría alrededor de 0):
    p = (1 + #{T* >= T_obs}) / (1 + B). IC por bootstrap de usuarios (percentiles)."""
    d = np.asarray(d, dtype=float)
    n = len(d)
    if n == 0:
        raise ValueError("prueba_pareada: sin usuarios; no hay diferencias que probar")
    obs = float(d.mean())
    nulos = []
    hecho = 0
    while hecho < n_permutaciones:
        b = min(bloque, n_permutaciones - hecho)
        signos = rng.integers(0, 2, size=(b, n)) * 2 - 1
        nulos.append((signos * d).mean(axis=1))
        hecho += b
    p = est.p_permutacion(obs, np.concatenate(nulos), "mayor")
    return {"efecto": obs, "p_crudo": float(p), "ic95": ic_bootstrap_media(d, rng, n_bootstrap, nivel), "n": int(n),
            "metodo_p": f"permutación de signos (B = {n_permutaciones}), alternativa «mayor»"}


def ic_bootstrap_media(d, rng: np.random.Generator, n_bootstrap: int, nivel: float) -> list[float]:
    """IC por percentiles de la media de ``d`` remuestreando usuarios con reposición."""
    d = np.asarray(d, dtype=float)
    idx = rng.integers(0, len(d), size=(n_bootstrap, len(d)))
    return est._ic(d[idx].mean(axis=1), nivel)


def prueba_grupos(pocas, muchas, rng: np.random.Generator, n_permutaciones: int, n_bootstrap: int, nivel: float) -> dict:
    """Efecto = media(muchas) − media(pocas), grupos independientes, alternativa «mayor». p por permutación de la etiqueta
    de grupo; IC por bootstrap de usuarios dentro de cada grupo (tamaños fijos)."""
    pocas, muchas = np.asarray(pocas, float), np.asarray(muchas, float)
    n0, n1 = len(pocas), len(muchas)
    if n0 == 0 or n1 == 0:
        raise ValueError(f"prueba_grupos: sin usuarios en un grupo ({experimento.GRUPOS[0]}: {n0}, {experimento.GRUPOS[1]}: {n1})")
    x = np.concatenate([pocas, muchas])
    etiquetas = np.concatenate([np.zeros(n0, dtype=np.int8), np.ones(n1, dtype=np.int8)])
    obs = float(muchas.mean() - pocas.mean())
    total = x.sum()
    nulos = []
    for perm in est.permutaciones(rng, etiquetas, n_permutaciones):
        suma1 = perm.astype(float) @ x
        nulos.append(suma1 / n1 - (total - suma1) / n0)
    p = est.p_permutacion(obs, np.concatenate(nulos), "mayor")
    i0 = rng.integers(0, n0, size=(n_bootstrap, n0))
    i1 = rng.integers(0, n1, size=(n_bootstrap, n1))
    ic = est._ic(muchas[i1].mean(axis=1) - pocas[i0].mean(axis=1), nivel)
    return {"efecto": obs, "p_crudo": float(p), "ic95": ic, "n": int(n0 + n1), "n_por_grupo": {experimento.GRUPOS[0]: int(n0), experimento.GRUPOS[1]: int(n1)},
            "metodo_p": f"permutación de la etiqueta de grupo (B = {n_permutaciones}), alternativa «mayor»"}


def ajustar_familia(pruebas: list[dict]) -> list[dict]:
    """Copia de ``pruebas`` con ``p_ajustado`` (Holm) para las de la familia «modelado» y ``None`` para el resto."""
    out = [dict(p) for p in pruebas]
    modelado = [i for i, p in enumerate(out) if p["familia"] == FAMILIA_MODELADO]
    ajustados = est.ajustar_multiplicidad([out[i]["p_crudo"] for i in modelado], "holm")
    for i, p in zip(modelado, ajustados):
        out[i]["p_ajustado"] = p
    for p in out:
        p.setdefault("p_ajustado", None)
    return out


def veredicto_h7(veredicto_de_la_prueba: str) -> str:
    """H-M3-7 dice «la red NO supera a la popularidad por más que la variabilidad». La prueba mide si la supera: si «cumple»
    (la supera con p ajustado < alfa y efecto >= mínimo) la hipótesis queda refutada; si «refuta» (el efecto es compatible con
    cero y menor que el mínimo) queda confirmada; si «indeterminada», no concluyente."""
    return {"cumple": "refutada", "refuta": "confirmada"}.get(veredicto_de_la_prueba, "no concluyente")


def veredicto_combinado(resultados: list[str]) -> str:
    """Regla de JJ-2 (``eda_hipotesis.veredicto_de_hipotesis``): confirmada si alguna prueba cumple; refutada si todas refutan."""
    return hip.veredicto_de_hipotesis(resultados)


def choca_con_conjuncion(resultados: list[str]) -> bool:
    """True si la regla de JJ-2 (disyuntiva) da «confirmada» pero no todas las pruebas cumplen: un enunciado con «tanto … como
    …» o «en todos los modelos» no está respaldado por todas sus partes."""
    return veredicto_combinado(resultados) == "confirmada" and not all(r == "cumple" for r in resultados)


# =========================================================================== D27: concentración (funciones puras)
def pertenencia_top(pop, fraccion: float) -> dict:
    """Pertenencia al ``fraccion`` más popular con pertenencia fraccional en el corte.

    k = ceil(fracción·n) cupos. Sea ``conteo_corte`` el conteo del k-ésimo destino más popular, a los destinos con más
    interacciones (entran enteros) y g los que tienen exactamente ``conteo_corte``: quedan c = k − a cupos y cada empatado
    pesa c/g (la probabilidad de entrar si el desempate fuera al azar). Los pesos suman k."""
    pop = np.asarray(pop)
    k = est.n_top(len(pop), fraccion)
    corte = pop[np.argsort(-pop, kind="stable")][k - 1]
    a = int((pop > corte).sum())
    g = int((pop == corte).sum())
    c = k - a
    pesos = np.where(pop > corte, 1.0, np.where(pop == corte, c / g, 0.0))
    return {"pesos": pesos, "n_top": int(k), "conteo_corte": int(corte), "g": g, "c": int(c)}


def cuota_top(exposiciones, pesos) -> float:
    """Cuota de las exposiciones que va al grupo ponderado por ``pesos``: Σ w_i e_i / Σ e_i."""
    e = np.asarray(exposiciones, float)
    return float((np.asarray(pesos, float) * e).sum() / e.sum())


def sobrecarga(cuota_recomendada, cuota_observada) -> np.ndarray:
    """Cuota recomendada / cuota observada por lugar (> 1: el lugar recibiría más de lo que demanda hoy)."""
    obs = np.asarray(cuota_observada, float)
    if (obs <= 0).any():
        raise ValueError("la cuota observada de un lugar es 0: la sobrecarga relativa no está definida")
    return np.asarray(cuota_recomendada, float) / obs


def por_encima_de_holgura(sobrecargas, holgura: float, tol: float = 1e-12) -> np.ndarray:
    """Lugares cuya sobrecarga supera estrictamente la holgura (capacidad = holgura × demanda observada)."""
    return np.asarray(sobrecargas, float) > holgura + tol


def esperado_lugar_independiente(codigos, cuota) -> np.ndarray:
    """Por lista (fila de códigos de lugar): Σ de la cuota de prueba de los lugares que cubre. Es el acierto por lugar esperado si el
    lugar de prueba fuera independiente de la lista (y con la distribución de lugares de la demanda de prueba)."""
    codigos = np.asarray(codigos)
    cubre = np.stack([(codigos == l).any(axis=1) for l in range(len(cuota))], axis=1)
    return cubre.astype(float) @ np.asarray(cuota, dtype=float)


def _resumen_predictivo(y: np.ndarray, nivel: float, metodo: str = "inverted_cdf") -> dict:
    """media, desviación y cuantiles de las simulaciones (``inverted_cdf``: límites enteros para conteos; ``linear`` para valores
    continuos)."""
    lo, hi = np.quantile(y, [(1 - nivel) / 2, 1 - (1 - nivel) / 2], method=metodo)
    return {"media": float(y.mean()), "desviacion": float(y.std()), "ic95": [float(lo), float(hi)]}


def _simular_predictivo(x: int, n: int, N: int, rng: np.random.Generator, n_sim: int) -> tuple[np.ndarray, np.ndarray]:
    """``n_sim`` simulaciones de un grupo de N usuarios: (p, Y) con p ~ Beta(x + 1/2, n − x + 1/2) (posterior de Jeffreys de la tasa
    observada x/n) y Y ~ Binomial(N, p). Es el ÚNICO lugar donde se simula una tasa y sus conversiones."""
    p = rng.beta(x + 0.5, n - x + 0.5, size=n_sim)
    return p, rng.binomial(N, p)


def intervalo_predictivo(x: int, n: int, N: int, rng: np.random.Generator, n_sim: int, nivel: float = 0.95) -> dict:
    """Intervalo predictivo de las conversiones de un grupo de N usuarios (la beta-binomial exacta, por simulación)."""
    _, y = _simular_predictivo(x, n, N, rng, n_sim)
    return {**_resumen_predictivo(y, nivel), "posterior": f"Beta({x} + 1/2, {n} − {x} + 1/2)"}


def predictivos_campana(x: int, n: int, x0: int, n0: int, N: int, rng: np.random.Generator, n_sim: int, nivel: float = 0.95) -> dict:
    """Predictivo del grupo objetivo (x aciertos de n), del grupo al azar y de las conversiones incrementales, con los grupos ANIDADOS:
    los n usuarios del grupo objetivo están dentro de los n0 de la tasa base (sus x aciertos están entre los x0).

    p₁ ~ Beta(x + 1/2, n − x + 1/2) y p_resto ~ Beta((x0 − x) + 1/2, (n0 − n) − (x0 − x) + 1/2), independientes (posteriores de
    Jeffreys); p₀ = (n·p₁ + (n0 − n)·p_resto)/n0 es la tasa de la base; conversiones del grupo objetivo ~ Bin(N, p₁) y del grupo al azar
    ~ Bin(N, p₀). Incrementales = diferencia; ``valor_esperado_de_la_diferencia`` = N·(p₁ − p₀) (sin la variación binomial).
    Orden de consumo del azar: primero p₁ y Y₁ (igual que ``intervalo_predictivo``), luego p_resto y Y₀."""
    if not (0 <= x <= n <= n0 and x <= x0 and x0 - x <= n0 - n):
        raise ValueError(f"predictivos_campana: los grupos deben estar anidados (grupo: {x} de {n}; base: {x0} de {n0}): el grupo objetivo "
                         "debe ser parte de la base, con sus aciertos entre los de la base")
    p1, y1 = _simular_predictivo(x, n, N, rng, n_sim)
    p_resto = rng.beta((x0 - x) + 0.5, (n0 - n) - (x0 - x) + 0.5, size=n_sim)
    p0 = (n * p1 + (n0 - n) * p_resto) / n0
    y0 = rng.binomial(N, p0)
    incrementales = {**_resumen_predictivo(y1 - y0, nivel),
                     "valor_esperado_de_la_diferencia": _resumen_predictivo(N * (p1 - p0), nivel, "linear")}
    return {"grupo_objetivo": _resumen_predictivo(y1, nivel), "grupo_azar": _resumen_predictivo(y0, nivel),
            "incrementales": incrementales,
            "posterior": ("grupos anidados: p₁ ~ Beta(x + 1/2, n − x + 1/2) y p_resto ~ Beta((x0 − x) + 1/2, (n0 − n) − (x0 − x) + 1/2) "
                          "(Jeffreys), independientes; p₀ = (n·p₁ + (n0 − n)·p_resto)/n0; conversiones ~ Bin(N, p₁) y Bin(N, p₀)"),
            "n_simulaciones": int(n_sim)}


def semillas_que_superan(a, b) -> dict:
    """Semillas (pareadas por posición) en que ``a`` es mayor, igual o menor que ``b``."""
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    return {"mayor": int((d > 0).sum()), "iguales": int((d == 0).sum()), "menor": int((d < 0).sum()), "n": int(len(d))}


def error_estandar_diferencia(a, b) -> float:
    """Error estándar entre semillas de la diferencia media a − b: desviación (ddof = 1) de las diferencias / sqrt(n)."""
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    return float(d.std(ddof=1) / math.sqrt(len(d)))


def sensibilidad_h7(prueba: dict, alfa: float, minimos) -> dict:
    """Veredicto de la prueba de H-M3-7 (y el de la hipótesis, invertido) con otros efectos mínimos."""
    e = prueba["efecto"]
    out = {}
    for m in minimos:
        v = hip.veredicto_de_prueba(prueba["p_ajustado"], e["valor"], tuple(e["ic95"]), m, alfa, prueba["alternativa"])
        out[str(m)] = {"veredicto_de_la_prueba": v, "veredicto": veredicto_h7(v)}
    return out


def lugares_distintos(codigos) -> np.ndarray:
    """Número de lugares distintos por fila de una matriz (usuarios × K) de códigos de lugar."""
    c = np.sort(np.asarray(codigos), axis=1)
    return 1 + (np.diff(c, axis=1) != 0).sum(axis=1)


# =========================================================================== verificaciones de consistencia
def verificar_resultados_guardados(cfg: dict, ctx: dict, ruta_resumen: str | Path | None = None) -> dict:
    """Comprueba que ``summary.json`` y los metadatos de los modelos guardados son de la partición recalculada (huella SHA-256);
    ``ValueError`` claro si no. Devuelve ``summary.json``."""
    huella = ctx["evidencia"]["particion_huella"]
    ruta = Path(ruta_resumen) if ruta_resumen else _ruta_resultado(cfg, "resumen")
    resumen = load_json(ruta)
    pares = [(ruta, resumen["evidencia"]["particion_huella"])]
    for clave in ("modelo_red_meta", "modelo_mf_meta"):
        rm = _ruta_modelo(cfg, clave)
        pares.append((rm, load_json(rm)["evidencia"]["particion_huella"]))
    for r, h in pares:
        if h != huella:
            raise ValueError(f"la huella de la partición de {r} ({h}) no coincide con la recalculada ({huella}): los resultados "
                             "guardados son de otra partición; vuelve a correr `python run.py m3 --config configs/m3/base.yaml`")
    return resumen


def verificar_recomendaciones(rec_ruta: str | Path, ctx: dict) -> pd.DataFrame:
    """Lee ``recomendaciones_prueba.parquet`` y comprueba que corresponde a la partición recalculada: sus usuarios son los de
    prueba y ninguna lista recomienda un destino que ya esté en el train o la validación de su usuario (D10)."""
    rec = pd.read_parquet(rec_ruta)
    if set(rec["usuario_id"].unique().tolist()) != set(int(u) for u in ctx["usuarios"]):
        raise ValueError(f"{rec_ruta}: los usuarios de las recomendaciones no son los de prueba de la partición recalculada")
    conocidas = ctx["inter"][ctx["inter"]["split"].isin(particion.CONOCIDOS[particion.PRUEBA])]
    llaves = pd.MultiIndex.from_frame(conocidas[particion.PAR].astype("int64"))
    repetidas = pd.MultiIndex.from_frame(rec[particion.PAR].astype("int64")).isin(llaves)
    if repetidas.any():
        raise ValueError(f"{rec_ruta}: {int(repetidas.sum())} recomendaciones son destinos del historial conocido del usuario; "
                         "no corresponden a la partición recalculada (D10)")
    return rec


# =========================================================================== D26: usuarios nuevos
def tipos_de_preferencias(fila, columnas, emparejamiento: dict) -> frozenset:
    """Tipos de destino que cubren las preferencias de un usuario: ``columnas`` son «pref_<opción>» y ``emparejamiento`` va de
    la opción de la fuente («Beaches») al ``tipo`` del destino («Beach»; D26c)."""
    return frozenset(emparejamiento[c.removeprefix("pref_").capitalize()] for c, marcada in zip(columnas, fila) if bool(marcada))


class PreferenciasPopularidad:
    """Estrategia (c) de D26: puntaje = 1[tipo del destino ∈ tipos de las preferencias] · (máx. popularidad + 1) + popularidad de
    train. El primer término domina (los destinos que coinciden van antes) y la popularidad de train ordena dentro de cada grupo;
    los empates restantes los rompe al azar ``metricas.rankear_usuarios``. Solo usa el ``inter`` que recibe (train)."""

    nombre = "contenido"
    hiperparametros: dict = {}
    descripcion_frios = "Como la popularidad: un destino sin train queda al final de su grupo (coincida o no con las preferencias)."

    def __init__(self, tipos_por_usuario: dict[int, frozenset], tipo_destino) -> None:
        self._tipos = tipos_por_usuario
        self._tipo_destino = np.asarray(tipo_destino)
        self._pop: np.ndarray | None = None

    def ajustar(self, inter, catalogo, rng) -> PreferenciasPopularidad:
        self._pop = particion.popularidad_train(inter, catalogo).to_numpy(dtype=float)
        return self

    def puntuar(self, usuario_ids) -> np.ndarray:
        if self._pop is None:
            raise RuntimeError("contenido: llama a ajustar() antes de puntuar()")
        peso = float(self._pop.max()) + 1.0
        filas = []
        for u in usuario_ids:
            if int(u) not in self._tipos:
                raise ValueError(f"el usuario {int(u)} no tiene preferencias en el contenido")
            filas.append(np.isin(self._tipo_destino, list(self._tipos[int(u)])) * peso + self._pop)
        return np.vstack(filas)

    def n_parametros(self) -> int:
        return int(len(self._pop))

    def diagnosticos(self) -> dict:
        return {}

    def guardar(self, carpeta, semilla, evidencia) -> list:
        return []


def cargar_contenido_negocio(cfg: dict, ctx: dict) -> dict:
    """Preferencias de los usuarios (``usuarios.parquet`` vía ``contenido.py``) convertidas a tipos con el emparejamiento de la
    config, y el ``tipo`` de cada destino en el orden del catálogo."""
    cu, _ = contenido_m3.cargar_contenido(cfg, usar_demografia=False)
    emp = _neg(cfg)["usuarios_nuevos"]["emparejamiento_preferencia_tipo"]
    tipos = {int(u): tipos_de_preferencias(fila, cu.columnas, emp) for u, fila in zip(cu.ids, cu.X)}
    destinos = ctx["destinos"].set_index("destino_id")
    return {"tipos_por_usuario": tipos, "tipo_destino": destinos.loc[ctx["catalogo"], "tipo"].to_numpy()}


def elegir_nuevos(usuarios_prueba, n: int, base_seed: int, r: int) -> np.ndarray:
    """D26: ``n`` usuarios de prueba sin reemplazo con ``make_rng(base_seed, r)``, ordenados por id (el arnés ordena así)."""
    return np.sort(make_rng(base_seed, r).choice(np.asarray(usuarios_prueba), size=n, replace=False))


def reducir(inter: pd.DataFrame, nuevos) -> tuple[pd.DataFrame, int, int]:
    """``inter_reducido``: sin NINGUNA fila de train ni de validación de ``nuevos`` (sus filas de prueba quedan para evaluar y los
    modelos las descartan al entrar). Devuelve (tabla, filas de train quitadas, filas de validación quitadas)."""
    de_nuevos = inter["usuario_id"].isin(np.asarray(nuevos))
    quita_train = de_nuevos & (inter["split"] == particion.TRAIN)
    quita_val = de_nuevos & (inter["split"] == particion.VALIDACION)
    return inter[~(quita_train | quita_val)].copy(), int(quita_train.sum()), int(quita_val.sum())


def _modelo_de_estrategia(nombre: str, cfg: dict, contenido: dict):
    if nombre == "contenido":
        return PreferenciasPopularidad(contenido["tipos_por_usuario"], contenido["tipo_destino"])
    return MODELOS[nombre](cfg)


def simular_repeticion(ctx: dict, cfg: dict, r: int, contenido: dict, inter: pd.DataFrame | None = None) -> dict:
    """Una repetición de D26 (ver el docstring del módulo). ``inter`` (por defecto la tabla de la partición) es lo único que
    se lee de las interacciones: lo que sea de train o validación de los nuevos NO puede cambiar el resultado."""
    inter = ctx["inter"] if inter is None else inter
    u_cfg = _neg(cfg)["usuarios_nuevos"]
    nuevos = elegir_nuevos(ctx["usuarios"], u_cfg["n_usuarios"], ctx["base_seed"], r)
    reducido, n_train, n_val = reducir(inter, nuevos)
    catalogo = ctx["catalogo"]
    cands = {int(u): np.sort(catalogo) for u in nuevos}                                  # todo el catálogo (sin historial)
    rel = {int(u): ctx["rel"][int(u)] for u in nuevos}                                   # su interacción de prueba
    pop = particion.popularidad_train(reducido, catalogo)
    frio = float(np.mean([all(pop[d] == 0 for d in rel[int(u)]) for u in nuevos]))
    estrategias = {}
    for nombre in ESTRATEGIAS:
        rng = make_rng(ctx["base_seed"], r)                                              # semilla de la repetición: base_seed + r
        modelo = _modelo_de_estrategia(nombre, cfg, contenido).ajustar(reducido, catalogo, rng)
        tops = metricas.rankear_usuarios(modelo.puntuar(nuevos), nuevos, catalogo, cands, ctx["k_max"], rng)
        pu = metricas.metricas_por_usuario(tops, rel, ctx["lugar_de"], ctx["ks"], ctx["k_lugar"])
        e = {}
        for k in ctx["ks"]:
            for m in ("precision", "recall", "ndcg", "acierto"):
                e[experimento.clave_metrica(m, k)] = float(pu[m][k].mean())
            e[experimento.clave_metrica("cobertura", k)] = metricas.cobertura(tops, len(catalogo), k)
        for k, v in pu["lugar"].items():
            e[experimento.clave_metrica("acierto_por_lugar", k)] = float(v.mean())
        e["listas_distintas"] = len({tuple(int(d) for d in tops[int(u)][0][:ctx["k_max"]]) for u in nuevos})
        estrategias[nombre] = e
    azar = metricas.esperados_aleatorio(cands, rel, ctx["lugar_de"], catalogo, ctx["ks"], ctx["k_lugar"])
    return {"repeticion": int(r), "n_nuevos": int(len(nuevos)), "train_quitadas": n_train, "validacion_quitadas": n_val,
            "fraccion_objetivo_frio": frio, "azar_analitico": azar, "estrategias": estrategias}


def usuarios_nuevos(ctx: dict, cfg: dict, contenido: dict, inter: pd.DataFrame | None = None) -> dict:
    """D26 completo: ``repeticiones`` repeticiones y su resumen (media, desviación ddof = 1, mejor y peor entre repeticiones)."""
    inicio = time.perf_counter()
    u_cfg = _neg(cfg)["usuarios_nuevos"]
    reps = []
    for r in range(u_cfg["repeticiones"]):
        reps.append(simular_repeticion(ctx, cfg, r, contenido, inter))
        if (r + 1) % 10 == 0 or r + 1 == u_cfg["repeticiones"]:
            print(f"  D26: {r + 1}/{u_cfg['repeticiones']} repeticiones ({time.perf_counter() - inicio:.0f} s)", flush=True)
    n = reps[0]["n_nuevos"]
    claves = [c for c in reps[0]["estrategias"]["red"] if c != "listas_distintas"]
    estrategias = {nombre: {**{c: metricas.resumir_semillas([x["estrategias"][nombre][c] for x in reps]) for c in claves},
                            "listas_distintas": _resumen_min_max([x["estrategias"][nombre]["listas_distintas"] for x in reps])}
                   for nombre in ESTRATEGIAS}
    azar = {c: float(np.mean([x["azar_analitico"][c] for x in reps])) for c in reps[0]["azar_analitico"]}
    error = {c: error_binomial(azar[c], n) for c in azar if c.startswith("acierto@")}
    return {
        "nota": ("D26. Usuarios nuevos simulados en prueba. En cada repetición r (semilla base_seed + r) se eligen "
                 f"{n} de los {len(ctx['usuarios'])} usuarios de prueba sin reemplazo y se borran TODAS sus interacciones de train y de "
                 "validación (la parada temprana de la red tampoco puede verlos); popularidad, contenido y la red se reajustan "
                 "con el train reducido. Los nuevos no tienen entrada en mapa_usuarios: la red usa el índice de id 0 (solo sus "
                 "preferencias). Candidatos = todo el catálogo; relevante = su interacción de prueba (1 por usuario). "
                 "Estrategias: popularidad = conteo de train reducido; red = red de dos torres con la configuración final; "
                 "contenido = destinos cuyo tipo empareja con las preferencias declaradas (emparejamiento léxico de D26c), "
                 "ordenados por popularidad de train, y después el resto; aleatorio. La MF no aplica (sin train no hay factor). "
                 "Los conteos iguales de la popularidad se ordenan al azar para cada usuario (como en el arnés): `listas_distintas` de la popularidad mide eso, no personalización. " + NOTA_BUSQUEDA_USUARIOS_NUEVOS + " Las cifras son media y desviación (ddof = 1) entre repeticiones; el azar es el esperado analítico con 1 000 "
                 "candidatos y el error muestral es el binomial sqrt(p0(1 − p0)/n) con n = nuevos por repetición. Datos "
                 "generados (D4): lo que se mide es la capacidad de acertar el destino exacto, no el gusto de turistas reales."),
        "repeticiones": len(reps), "n_usuarios": n, "k": ctx["ks"], "k_lugar": ctx["k_lugar"],
        "estrategias": estrategias, "descripcion_estrategias": TIPOS_DE_NOTA,
        "azar_analitico": azar, "error_muestral_binomial": error,
        "train_quitadas": _resumen_min_max([x["train_quitadas"] for x in reps]),
        "validacion_quitadas": _resumen_min_max([x["validacion_quitadas"] for x in reps]),
        "fraccion_objetivo_frio": _resumen_min_max([x["fraccion_objetivo_frio"] for x in reps]),
        "emparejamiento_preferencia_tipo": _neg(cfg)["usuarios_nuevos"]["emparejamiento_preferencia_tipo"],
        "por_repeticion": reps, "tiempo_s": time.perf_counter() - inicio}


# =========================================================================== lo guardado del experimento (D27 y D30)
def evaluar_guardadas(cfg: dict, ctx: dict) -> dict:
    """Recalcula, desde ``recomendaciones_prueba.parquet``, por modelo y semilla: las métricas por usuario, las exposiciones por K,
    cobertura, Gini y HHI (con las funciones de ``metricas.py``) y los códigos de lugar del top-K guardado."""
    rec = verificar_recomendaciones(_ruta_resultado(cfg, "recomendaciones"), ctx)
    top = ctx["top_guardar"]
    usuarios = ctx["usuarios"]
    lugares = sorted(set(ctx["lugar_de"].values()))
    cod_catalogo = np.array([lugares.index(ctx["lugar_de"][int(d)]) for d in ctx["catalogo"]])
    posicion = pd.Index(ctx["catalogo"])
    por = {}
    modelos = [m for m in ctx["modelos"] if m in set(rec["modelo"])]
    for (m, s), g in rec.sort_values(["modelo", "semilla", "usuario_id", "rango"]).groupby(["modelo", "semilla"], sort=True):
        if len(g) != len(usuarios) * top or not np.array_equal(g["usuario_id"].to_numpy()[::top], usuarios):
            raise ValueError(f"las recomendaciones de {m} (semilla {s}) no son {top} por cada usuario de prueba")
        ids = g["destino_id"].to_numpy().reshape(len(usuarios), top)
        pts = g["puntaje"].to_numpy().reshape(len(usuarios), top)
        tops = {int(u): (ids[j], pts[j]) for j, u in enumerate(usuarios)}
        pu = metricas.metricas_por_usuario(tops, ctx["rel"], ctx["lugar_de"], ctx["ks"], ctx["k_lugar"])
        expo = {k: metricas.exposiciones(tops, ctx["catalogo"], k) for k in ctx["ks"]}
        por[(m, int(s))] = {
            "pu": pu, "exp": expo, "ids": ids,
            "cobertura": {k: metricas.cobertura(tops, len(ctx["catalogo"]), k) for k in ctx["ks"]},
            "gini": {k: metricas.gini_exposiciones(e) for k, e in expo.items()},
            "hhi": {k: metricas.hhi_exposiciones(e) for k, e in expo.items()},
            "lugar_top": cod_catalogo[posicion.get_indexer(ids.ravel()).reshape(ids.shape)]}
    semillas = sorted({s for _, s in por})
    return {"por": por, "modelos": modelos, "semillas": semillas, "lugares": lugares, "cod_catalogo": cod_catalogo}


def _demanda_por_lugar(inter_split: pd.DataFrame, ctx: dict, lugares: list[str]) -> dict:
    conteo = inter_split["destino_id"].map(ctx["lugar_de"]).value_counts().reindex(lugares, fill_value=0)
    return {"n_interacciones": int(conteo.sum()), "cuota": {l: float(conteo[l] / conteo.sum()) for l in lugares},
            "conteo": {l: int(conteo[l]) for l in lugares}}


def _base_lugar_por_usuario(ctx: dict, k: int) -> np.ndarray:
    """E[acierto por lugar@K] del aleatorio para cada usuario de prueba (línea base analítica por usuario)."""
    lugar = ctx["lugar_de"]
    out = []
    for u in ctx["usuarios"]:
        c = ctx["cands"][int(u)]
        objetivo = {lugar[int(d)] for d in ctx["rel"][int(u)]}
        m = sum(1 for d in c if lugar[int(d)] in objetivo)
        out.append(metricas.esperado_acierto_lugar(len(c), m, k))
    return np.array(out)


# =========================================================================== D27: concentración
def concentracion(cfg: dict, ctx: dict, g: dict) -> dict:
    """D27 completo desde lo guardado (ver el docstring del módulo)."""
    inicio = time.perf_counter()
    c_cfg = _neg(cfg)["concentracion"]
    pop = particion.popularidad_train(ctx["inter"], ctx["catalogo"]).to_numpy()
    n_cat = len(pop)
    lugares, cod_cat = g["lugares"], g["cod_catalogo"]
    cortes = {str(f): pertenencia_top(pop, f) for f in c_cfg["fracciones_top"]}
    tope = c_cfg["tope_grupo_popularidad"]
    grupo_pop = np.minimum(pop, tope)
    etiquetas = [str(i) for i in range(tope)] + [f"{tope}+"]
    train = ctx["inter"][ctx["inter"]["split"] == particion.TRAIN]
    prueba = ctx["inter"][ctx["inter"]["split"] == particion.PRUEBA]
    demanda = {"prueba": {"n_usuarios": int(prueba["usuario_id"].nunique()), **_demanda_por_lugar(prueba, ctx, lugares)},
               "train": {"n_usuarios": int(train["usuario_id"].nunique()), **_demanda_por_lugar(train, ctx, lugares)}}
    holguras = c_cfg["holguras"]
    por_modelo = {}
    for m in g["modelos"]:
        bloques = {}
        for k in ctx["ks"]:
            filas = [g["por"][(m, s)] for s in g["semillas"]]
            e_s = [f["exp"][k] for f in filas]
            cuota_lugar = np.array([np.bincount(cod_cat, weights=e, minlength=len(lugares)) / e.sum() for e in e_s])
            bk = {"cobertura": _resumen_min_max([f["cobertura"][k] for f in filas]),
                  "gini": _resumen_min_max([f["gini"][k] for f in filas]), "hhi": _resumen_min_max([f["hhi"][k] for f in filas]),
                  "cuota_top": {key: _resumen_min_max([cuota_top(e, t["pesos"]) for e in e_s]) for key, t in cortes.items()},
                  "cuota_por_grupo_popularidad": {
                      etiquetas[j]: _resumen_min_max([float(e[grupo_pop == j].sum() / e.sum()) for e in e_s])
                      for j in range(tope + 1)},
                  "por_lugar": {}, "lugares_sobre_la_holgura_en_la_media": {},
                  "fraccion_semillas_algun_lugar_sobre_la_holgura": {}}
            for base, d in demanda.items():
                obs = np.array([d["cuota"][l] for l in lugares])
                sob = np.array([sobrecarga(c, obs) for c in cuota_lugar])
                bk["por_lugar"][base] = {
                    l: {"cuota_recomendada": _resumen_min_max(cuota_lugar[:, j]), "cuota_observada": float(obs[j]),
                        "sobrecarga": _resumen_min_max(sob[:, j]),
                        "fraccion_semillas_sobre_la_holgura": {str(h): float(por_encima_de_holgura(sob[:, j], h).mean())
                                                               for h in holguras}}
                    for j, l in enumerate(lugares)}
                bk["lugares_sobre_la_holgura_en_la_media"][base] = {
                    str(h): [l for j, l in enumerate(lugares) if por_encima_de_holgura(sob[:, j].mean(), h)] for h in holguras}
                bk["fraccion_semillas_algun_lugar_sobre_la_holgura"][base] = {
                    str(h): float(por_encima_de_holgura(sob, h).any(axis=1).mean()) for h in holguras}
            bk["semilla_app"] = _semilla_app(ctx, g, m, k, cortes, demanda, holguras)
            bk["por_construccion"] = {"holguras": [str(h) for h in holguras if h <= 1.0],
                                      "motivo": ("con holgura <= 1 «algún lugar sobre la holgura» vale 1 por construcción: las cuotas "
                                                 "recomendadas y las observadas suman 1, así que el mayor cociente es >= 1 (= 1 solo si "
                                                 "los repartos son idénticos); no es un hallazgo")}
            bloques[str(k)] = bk
        por_modelo[m] = {"k": bloques}
    out = {
        "nota": (f"D27. Concentración de las recomendaciones guardadas del top-K de prueba ({len(g['semillas'])} semillas por modelo). Exposición de "
                 "un destino = usuarios cuyo top-K lo incluye; cobertura = destinos distintos recomendados / catálogo; Gini y HHI "
                 "de las exposiciones (mismas funciones que summary.json). Cuota del top x % = fracción de las exposiciones que va "
                 "al x % de destinos más populares por conteo de train; en un corte con empate, el grupo empatado entra con peso "
                 "= cupos restantes / tamaño del grupo (equivale al esperado con desempate al azar); `cortes` da el conteo del "
                 "corte, g y c. Reparto por lugar: cada usuario reparte 1 unidad entre sus K recomendaciones (1/K cada una) y se "
                 f"compara con la demanda observada por lugar (primaria: interacciones de prueba de esos {demanda['prueba']['n_usuarios']} usuarios; "
                 "sensibilidad: train). Sobrecarga relativa = cuota recomendada / cuota observada. SUPUESTO (no hay cifras "
                 "físicas): capacidad de un lugar = holgura × su demanda observada; se reporta la fracción de semillas con "
                 "sobrecarga mayor que la holgura. La fracción de semillas con algún lugar sobre la holgura 1,0 vale 1 por construcción: las cuotas "
                 "recomendadas y las observadas suman 1, así que el mayor cociente es >= 1 (= 1 solo si los repartos son idénticos); no es "
                 "un hallazgo y solo informan las holguras mayores que 1. Datos generados (D4): la demanda observada es un reparto casi "
                 "uniforme."),
        "modelos": g["modelos"], "semillas": len(g["semillas"]), "k": ctx["ks"], "lugares": lugares,
        "holguras_supuesto": holguras, "n_destinos": n_cat,
        "cortes": {key: {"n_destinos": t["n_top"], "fraccion_del_catalogo": t["n_top"] / n_cat, "conteo_corte": t["conteo_corte"],
                         "g": t["g"], "c": t["c"]} for key, t in cortes.items()},
        "grupos_popularidad": {etiquetas[j]: {"n_destinos": int((grupo_pop == j).sum()),
                                              "fraccion_del_catalogo": float((grupo_pop == j).mean())} for j in range(tope + 1)},
        "demanda_observada": demanda, "por_modelo": por_modelo}
    out.update(_lugares_distintos(ctx, g, cfg))
    out["tiempo_s"] = time.perf_counter() - inicio
    return out


def _semilla_app(ctx: dict, g: dict, m: str, k: int, cortes: dict, demanda: dict, holguras: list) -> dict:
    """Lo de la semilla de la app (``base_seed`` + 0, la red exportada) para el modelo ``m`` y el top-K: la corrida que ve el cliente,
    sin promediar entre semillas."""
    s = ctx["base_seed"]
    f = g["por"][(m, s)]
    e = f["exp"][k]
    cuota = np.bincount(g["cod_catalogo"], weights=e, minlength=len(g["lugares"])) / e.sum()
    por_lugar, sobre = {}, {}
    for base, d in demanda.items():
        obs = np.array([d["cuota"][l] for l in g["lugares"]])
        sob = sobrecarga(cuota, obs)
        por_lugar[base] = {l: {"cuota_recomendada": float(cuota[j]), "cuota_observada": float(obs[j]), "sobrecarga": float(sob[j])}
                           for j, l in enumerate(g["lugares"])}
        sobre[base] = {str(h): [l for j, l in enumerate(g["lugares"]) if por_encima_de_holgura(sob[j], h)] for h in holguras}
    return {"semilla": int(s), "cobertura": float(f["cobertura"][k]), "gini": float(f["gini"][k]), "hhi": float(f["hhi"][k]),
            "cuota_top": {key: cuota_top(e, t["pesos"]) for key, t in cortes.items()}, "por_lugar": por_lugar,
            "lugares_sobre_la_holgura": sobre}


def _lugares_distintos(ctx: dict, g: dict, cfg: dict) -> dict:
    """Lugares distintos en el top-3 por modelo y acierto por lugar@3 según ese número (evidencia de por qué la red queda por
    debajo del azar en K = 3), con el IC 95 % por bootstrap de usuarios de observado − esperado bajo independencia (semilla y
    remuestreos de la config)."""
    k = K_LUGARES_DISTINTOS
    if k not in ctx["ks"] or k not in ctx["k_lugar"]:
        return {"lugares_distintos_top3": {}, "acierto_por_lugar_k3_segun_lugares_distintos": {}}
    base = _base_lugar_por_usuario(ctx, k)
    prueba = ctx["inter"][ctx["inter"]["split"] == particion.PRUEBA]
    cuota_prueba = np.array([_demanda_por_lugar(prueba, ctx, g["lugares"])["cuota"][l] for l in g["lugares"]])
    medias, cond, total = {}, {}, {}
    c_cfg = _neg(cfg)["concentracion"]
    rng = make_rng(ctx["base_seed"], _neg(cfg)["azar"]["lugar_condicionado"])
    for m in g["modelos"]:
        pares_n = {j: 0 for j in range(1, k + 1)}
        pares_hit = {j: 0.0 for j in range(1, k + 1)}
        pares_base = {j: 0.0 for j in range(1, k + 1)}
        pares_indep = {j: 0.0 for j in range(1, k + 1)}
        por_semilla, esp_total, obs_total, n_total = [], 0.0, 0.0, 0
        hits_s, indeps_s = [], []
        for s in g["semillas"]:
            f = g["por"][(m, s)]
            n_dist = lugares_distintos(f["lugar_top"][:, :k])
            por_semilla.append(float(n_dist.mean()))
            hit = f["pu"]["lugar"][k]
            indep = esperado_lugar_independiente(f["lugar_top"][:, :k], cuota_prueba)
            hits_s.append(hit)
            indeps_s.append(indep)
            esp_total += float(indep.sum())
            obs_total += float(hit.sum())
            n_total += len(hit)
            for j in range(1, k + 1):
                sel = n_dist == j
                pares_n[j] += int(sel.sum())
                pares_hit[j] += float(hit[sel].sum())
                pares_base[j] += float(base[sel].sum())
                pares_indep[j] += float(indep[sel].sum())
        medias[m] = _resumen_min_max(por_semilla)
        cond[m] = {str(j): {"n": pares_n[j], "acierto_por_lugar": (pares_hit[j] / pares_n[j]) if pares_n[j] else None,
                            "linea_base_azar": (pares_base[j] / pares_n[j]) if pares_n[j] else None,
                            "esperado_condicional_independencia": (pares_indep[j] / pares_n[j]) if pares_n[j] else None}
                   for j in range(1, k + 1)}
        total[m] = {"esperado": esp_total / n_total, "observado": obs_total / n_total,
                    "diferencia": (obs_total - esp_total) / n_total, "n": int(n_total),
                    "ic95_diferencia": ic_bootstrap_media(np.mean(hits_s, axis=0) - np.mean(indeps_s, axis=0), rng, c_cfg["n_bootstrap"],
                                                          c_cfg["nivel_ic"]),
                    "n_bootstrap": int(c_cfg["n_bootstrap"]),
                    "metodo_ic": ("IC por percentiles de un bootstrap por usuarios de la diferencia observado − esperado, promediada "
                                  "sobre las semillas de cada usuario (semilla de negocio.azar.lugar_condicionado)")}
    return {"lugares_distintos_top3": medias, "acierto_por_lugar_k3_segun_lugares_distintos": cond,
            "acierto_por_lugar_k3_esperado_total_independencia": total,
            "nota_lugares_distintos": ("`n` cuenta pares (semilla, usuario). linea_base_azar es el esperado analítico del "
                                       "aleatorio (incondicional) con los candidatos de cada usuario, promediado sobre los mismos pares. "
                                       "esperado_condicional_independencia = media sobre las listas de Σ (cuota de prueba de los lugares "
                                       "cubiertos por el top-3): lo que se esperaría si el lugar de prueba fuera independiente de la "
                                       "lista (≈ j/5 con j lugares distintos); `acierto_por_lugar_k3_esperado_total_independencia` es "
                                       "el mismo esperado sobre todas las listas de cada modelo, frente a lo observado, con `ic95_diferencia` = IC 95 % por bootstrap "
                                       "de usuarios de observado − esperado (no incluye la variación de reentrenar).")}


# =========================================================================== D28: campaña
def elegir_lugar(cfg: dict, ctx: dict, g: dict) -> dict:
    """El lugar con menor cociente (cuota del top-5 de la red en prueba, semilla 0) / (cuota de la demanda de train). No usa
    etiquetas de validación ni de prueba: solo las listas de la red y el train."""
    c = _neg(cfg)["campana"]
    semilla = ctx["base_seed"]
    f = g["por"][("red", semilla)]
    k = c["k_criterio"]
    cuota_red = np.bincount(f["lugar_top"][:, :k].ravel(), minlength=len(g["lugares"])) / f["lugar_top"][:, :k].size
    train = ctx["inter"][ctx["inter"]["split"] == particion.TRAIN]
    demanda = _demanda_por_lugar(train, ctx, g["lugares"])["cuota"]
    sin_demanda = [l for l in g["lugares"] if demanda[l] <= 0]
    if sin_demanda:
        raise ValueError(f"el lugar {sin_demanda[0]} no tiene ninguna interacción en train: su cociente (cuota recomendada / demanda "
                         "de train) no está definido y la campaña no puede elegirse sin decidirlo; revisa la partición o la config")
    todas = np.vstack([g["por"][("red", s)]["lugar_top"][:, :k].ravel() for s in g["semillas"]]).ravel()
    cuota_30 = np.bincount(todas, minlength=len(g["lugares"])) / len(todas)               # solo informativa (sensibilidad)
    lugares = {l: {"cuota_top5_red": float(cuota_red[j]), "cuota_demanda_train": demanda[l],
                   "cociente": float(cuota_red[j] / demanda[l]), "cuota_top5_red_30_semillas": float(cuota_30[j]),
                   "cociente_30_semillas": float(cuota_30[j] / demanda[l])} for j, l in enumerate(g["lugares"])}
    return {"lugar": min(lugares, key=lambda l: (lugares[l]["cociente"], l)), "lugares": lugares, "semilla_red": int(semilla),
            "lugar_con_las_30_semillas": min(lugares, key=lambda l: (lugares[l]["cociente_30_semillas"], l)), "k": int(k),
            "criterio": (f"Se promociona el lugar que la red menos recomienda frente a su demanda de train: el de menor cociente "
                         f"(cuota de las recomendaciones top-{k} de la red en los usuarios de prueba, semilla {semilla}) / (cuota "
                         "de las interacciones de train). Usa solo las listas de la red y el train: no usa tasas de conversión de "
                         "validación ni etiquetas de prueba (así no se elige al «ganador» de la propia estimación).")}


def _matriz_vistos(inter: pd.DataFrame, ids_usuarios: np.ndarray, catalogo: np.ndarray) -> np.ndarray:
    vistos = np.zeros((len(ids_usuarios), len(catalogo)), dtype=bool)
    filas = np.searchsorted(ids_usuarios, inter["usuario_id"].to_numpy("int64"))
    cols = pd.Index(catalogo).get_indexer(inter["destino_id"].to_numpy("int64"))
    vistos[filas, cols] = True
    return vistos


def _puntaje_del_lugar(S: np.ndarray, vistos: np.ndarray, en_lugar: np.ndarray) -> np.ndarray:
    """max s_ui sobre los ids del lugar no vistos; −inf si el usuario ya vio todos los del lugar."""
    return np.where(vistos | ~en_lugar[None, :], -np.inf, S).max(axis=1)


def clases_de_actividad(umbral_pocas_max: int) -> tuple[str, str, str]:
    """Etiquetas de las clases de interacciones conocidas: ninguna, 1 a ``umbral_pocas_max`` y más (con el umbral de la config)."""
    pocas = "1" if umbral_pocas_max == 1 else f"1–{umbral_pocas_max}"
    return "0 (sin historial)", pocas, f"{umbral_pocas_max + 1} o más"


def puntajes_de_validacion(S: np.ndarray, todos: np.ndarray, usuarios_val: np.ndarray, train: pd.DataFrame,
                           catalogo: np.ndarray, en_lugar: np.ndarray) -> np.ndarray:
    """Puntaje de los usuarios de validación para el lugar: no vistos = fuera de su TRAIN (D10: en validación no se excluye ni la
    validación ni la prueba)."""
    filas = np.searchsorted(todos, usuarios_val)
    return _puntaje_del_lugar(S[filas], _matriz_vistos(train, todos, catalogo)[filas], en_lugar)


def _bootstrap_lift(puntajes, ids, aciertos, fraccion: float, n_boot: int, nivel: float, rng) -> dict:
    """IC por bootstrap de usuarios de validación del lift (tasa del 20 % superior − tasa base) y de su razón; en cada réplica se
    vuelve a elegir el 20 % superior con los usuarios remuestreados (se repite el procedimiento completo)."""
    n = len(puntajes)
    k = n_objetivo(n, fraccion)
    dif, razon = [], []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        orden = np.lexsort((ids[idx], -puntajes[idx]))
        a = aciertos[idx]
        tasa, base = a[orden[:k]].mean(), a.mean()
        dif.append(tasa - base)
        if base > 0:
            razon.append(tasa / base)
    return {"diferencia": est._ic(np.array(dif), nivel), "razon": est._ic(np.array(razon), nivel) if razon else None,
            "n_bootstrap": int(n_boot)}


def estimar_campana(cfg: dict, ctx: dict, cargado, lugar: str) -> dict:
    """D28: población objetivo (todos los usuarios, no vistos = fuera de train ∪ validación), estimación de la tasa en VALIDACIÓN
    (no vistos = fuera de train, D10) y comprobación en prueba aparte. ``cargado.inter`` no trae prueba; ``ctx["inter"]`` se usa
    solo para la comprobación."""
    c = _neg(cfg)["campana"]
    modelo = cargado.modelo
    catalogo = np.asarray(modelo.catalogo, dtype="int64")
    todos = np.sort(cargado.usuarios["usuario_id"].to_numpy("int64"))
    S = modelo.puntuar(todos)
    en_lugar = np.array([ctx["lugar_de"][int(d)] == lugar for d in catalogo])
    conocido = cargado.inter                                                               # train + validación
    train = conocido[conocido["split"] == particion.TRAIN]
    val = conocido[conocido["split"] == particion.VALIDACION]
    # población objetivo
    p_obj = _puntaje_del_lugar(S, _matriz_vistos(conocido, todos, catalogo), en_lugar)
    n_obj = n_objetivo(len(todos), c["fraccion_objetivo"])
    orden = np.lexsort((todos, -p_obj))
    grupo = todos[orden[:n_obj]]
    # estimación en validación
    usuarios_val = np.sort(val["usuario_id"].unique().astype("int64"))
    p_val = puntajes_de_validacion(S, todos, usuarios_val, train, catalogo, en_lugar)
    destino_val = val.drop_duplicates("usuario_id").set_index("usuario_id").loc[usuarios_val, "destino_id"]
    aciertos_val = np.array([ctx["lugar_de"][int(d)] == lugar for d in destino_val], dtype=float)
    t = tasa_en_grupo_objetivo(p_val, usuarios_val, aciertos_val, c["fraccion_objetivo"], c["nivel_ic"])
    rng = make_rng(ctx["base_seed"], _neg(cfg)["azar"]["campana_bootstrap"])
    lift = _bootstrap_lift(p_val, usuarios_val, aciertos_val, c["fraccion_objetivo"], c["n_bootstrap"], c["nivel_ic"], rng)
    conv = {**conversiones_esperadas(t["tasa"], t["wilson"], n_obj), "rotulo": ROTULO_IC_ESPERADO}
    azar = {**conversiones_esperadas(t["tasa_base"], t["wilson_base"], n_obj), "rotulo": ROTULO_IC_ESPERADO}
    cfg_azar = _neg(cfg)["azar"]
    predictivo = predictivos_campana(t["n_aciertos"], t["n_grupo"], t["n_aciertos_base"], t["n_base"], n_obj,
                                     make_rng(ctx["base_seed"], cfg_azar["campana_predictivo"]), c["n_simulaciones_predictivo"],
                                     c["nivel_ic"])
    estimacion = {
        "n_usuarios_validacion": int(len(usuarios_val)), "n_grupo": t["n_grupo"], "n_aciertos": t["n_aciertos"],
        "tasa": t["tasa"], "ic_wilson": t["wilson"], "tasa_base": t["tasa_base"], "n_aciertos_base": t["n_aciertos_base"],
        "ic_wilson_base": t["wilson_base"], "umbral_puntaje": t["umbral_puntaje"],
        "lift": {"diferencia": float(t["tasa"] - t["tasa_base"]), "razon": (t["tasa"] / t["tasa_base"]) if t["tasa_base"] > 0 else None,
                 "ic95_diferencia": lift["diferencia"], "ic95_razon": lift["razon"], "n_bootstrap": lift["n_bootstrap"],
                 "metodo": "bootstrap de usuarios de validación; en cada réplica se vuelve a elegir el 20 % superior"},
        "conversiones_esperadas": conv, "conversiones_grupo_al_azar": azar,
        "conversiones_incrementales": float(conv["esperadas"] - azar["esperadas"]),
        "intervalo_predictivo": {"rotulo": ROTULO_PREDICTIVO, "N": int(n_obj), "semilla": int(ctx["base_seed"] + cfg_azar["campana_predictivo"]),
                                 **predictivo}}
    # composición de la población objetivo (preferencias y actividad conocida)
    usuarios = cargado.usuarios.set_index("usuario_id").loc[todos]
    n_conocidas = conocido.groupby("usuario_id").size().reindex(todos, fill_value=0).to_numpy()
    sin, pocas_c, muchas_c = clases_de_actividad(cfg["evaluacion"]["umbral_pocas_max"])
    clase = np.where(n_conocidas == 0, sin, np.where(n_conocidas <= cfg["evaluacion"]["umbral_pocas_max"], pocas_c, muchas_c))
    en_grupo = np.isin(todos, grupo)

    def reparto(valores):
        return {str(v): {"grupo": int((valores[en_grupo] == v).sum()), "poblacion": int((valores == v).sum())}
                for v in sorted(set(valores.tolist()))}

    poblacion = {"n_usuarios": int(len(todos)), "n_grupo": int(n_obj), "umbral_puntaje": float(p_obj[orden[n_obj - 1]]),
                 "usuarios_que_ya_vieron_todo_el_lugar": int(np.isneginf(p_obj).sum()), "ids_grupo": [int(i) for i in grupo],
                 "por_combinacion_de_preferencias": reparto(usuarios["preferencias"].to_numpy()),
                 "por_interacciones_conocidas": reparto(clase)}
    comprobacion = _comprobacion_en_prueba(cfg, ctx, cargado, S, todos, catalogo, en_lugar, lugar, n_obj)
    return {"lugar": lugar, "poblacion_objetivo": poblacion, "estimacion_validacion": estimacion,
            "comprobacion_en_prueba": comprobacion}


def _comprobacion_en_prueba(cfg, ctx, cargado, S, todos, catalogo, en_lugar, lugar, n_obj) -> dict:
    """La misma tasa medida en el 20 % superior de los usuarios de PRUEBA. Es una comprobación posterior (no entra en ninguna
    decisión ni estimación): se rotula aparte."""
    c = _neg(cfg)["campana"]
    rotulo = ("Comprobación en prueba (NO es la estimación de la campaña, que sale solo de validación): misma regla, no vistos = "
              "fuera de train ∪ validación; se mide una vez, después de fijar el lugar y el procedimiento.")
    if not c["comprobacion_en_prueba"]:
        return {"rotulo": rotulo, "calculada": False}
    prueba = ctx["inter"][ctx["inter"]["split"] == particion.PRUEBA].drop_duplicates("usuario_id")
    usuarios_p = np.sort(prueba["usuario_id"].to_numpy("int64"))
    filas = np.searchsorted(todos, usuarios_p)
    p = _puntaje_del_lugar(S[filas], _matriz_vistos(cargado.inter, todos, catalogo)[filas], en_lugar)
    destino = prueba.set_index("usuario_id").loc[usuarios_p, "destino_id"]
    aciertos = np.array([ctx["lugar_de"][int(d)] == lugar for d in destino], dtype=float)
    t = tasa_en_grupo_objetivo(p, usuarios_p, aciertos, c["fraccion_objetivo"], c["nivel_ic"])
    return {"rotulo": rotulo, "calculada": True, "n_usuarios_prueba": int(len(usuarios_p)), "n_grupo": t["n_grupo"],
            "n_aciertos": t["n_aciertos"], "tasa": t["tasa"], "ic_wilson": t["wilson"], "tasa_base": t["tasa_base"],
            "ic_wilson_base": t["wilson_base"], "conversiones_esperadas": conversiones_esperadas(t["tasa"], t["wilson"], n_obj)}


def supuestos_campana(n_ids: int, n_lugares: int) -> list[str]:
    """Supuestos de la campaña (con los conteos del catálogo recibidos)."""
    return [
    f"Conversión = la siguiente interacción del usuario es con ese lugar (los {_miles(n_ids)} ids son {n_lugares} lugares; un id suelto no tiene tasa medible).",
    "Horizonte = una interacción por usuario («este mes»).",
    "La campaña no tiene efecto propio: el grupo objetivo se comporta como en los datos observados (no se estima uplift causal).",
    "La tasa se mide en los usuarios de validación (todos con >= 3 interacciones); la población objetivo incluye usuarios con pocas "
    "interacciones y los sin historial, cuyo puntaje sale de sus preferencias: la tasa de ellos puede ser distinta.",
    "La validación influyó en la parada temprana de la red y en la búsqueda de hiperparámetros (20 ensayos por NDCG@5 de validación "
    "que eligieron la configuración final): la tasa en validación es algo optimista.",
    "El puntaje no se convierte en probabilidad con σ(puntaje): la red se entrenó con negativos muestreados, así que σ(s) no es una "
    "probabilidad calibrada de conversión.",
    "Datos generados (D4): la conversión mide coincidencia con un reparto casi uniforme al azar, no gusto de turistas reales."]


NOTA_BUSQUEDA_USUARIOS_NUEVOS = (
    "Información de segundo orden: la configuración final de la red (y la de la MF) salió de una búsqueda de hiperparámetros (20 ensayos "
    "por NDCG@5 de validación) que vio el train y la validación de TODOS los usuarios, incluidos estos «nuevos»; nunca su prueba. Los "
    "modelos de cada repetición no ven su train ni su validación, pero los hiperparámetros sí se eligieron con ellos: la búsqueda no se "
    "repite por repetición (D26).")


def nota_efecto_minimo(minimo: float, azar_ndcg5: float, sensibilidad: float = 0.001) -> str:
    """Nota sobre el efecto mínimo de D30: cuándo se decidió y a qué se ancla (cifras de la config y del azar analítico)."""
    return (f"El efecto mínimo {_c(minimo, 3)} se decidió el 29-nov, con los resultados de prueba de JJ-5 ya conocidos; se ancla al azar "
            f"analítico (NDCG@{K_PRINCIPAL} esperado del recomendador aleatorio ≈ {_c(azar_ndcg5, 4)}) y no a esos resultados, y por eso se "
            "reporta también el criterio propio de cada hipótesis (evidencia_esperada de JJ-2) y, para H-M3-7, la sensibilidad del "
            f"veredicto a otro mínimo ({_c(sensibilidad, 3)} ≈ desviación de la red entre semillas).")


ROTULO_IC_ESPERADO = "IC 95 % del valor esperado N·p (Wilson × N)"
ROTULO_PREDICTIVO = ("intervalo predictivo 95 % de las conversiones reales de un grupo de N usuarios (beta-binomial con la posterior de "
                     "Jeffreys Beta(x + 1/2, n − x + 1/2), por simulación)")


def nota_campana(criterio: str, n_poblacion: int, n_objetivo: int, n_validacion: int, fraccion: float,
                 ids_por_lugar: int | None = None, *, n_grupo_validacion: int | None = None, aciertos_grupo: int | None = None,
                 aciertos_base: int | None = None) -> str:
    """Nota de ``campana.json``: definiciones, criterio de elección del lugar, por qué no se usa σ(puntaje) y los dos intervalos
    (los conteos salen de los datos: población, grupo objetivo N y usuarios de validación)."""
    maximo = "el máximo sobre " + (f"~{ids_por_lugar} " if ids_por_lugar else "") + "ids del lugar, no un id"
    anidamiento = ""
    if None not in (n_grupo_validacion, aciertos_grupo, aciertos_base):
        compartidos = round(n_objetivo * n_objetivo / n_poblacion)
        anidamiento = (f" Los grupos están anidados: los {n_grupo_validacion} usuarios del grupo objetivo están dentro de los {n_validacion} de la "
                       f"tasa base (sus {aciertos_grupo} aciertos están entre los {aciertos_base}); el predictivo lo modela. No modela que un "
                       f"grupo al azar real de {n_objetivo} de los {n_poblacion} usuarios compartiría unos {compartidos} usuarios con el "
                       "objetivo (efecto de segundo orden no modelado).")
    return ("D28. Campaña: se promociona un lugar. " + criterio + " Puntaje de un usuario para el lugar = máx. s_ui de la red de la app "
            "(semilla 0) entre los ids del lugar que no ha visto (población objetivo: fuera de train ∪ validación; estimación en "
            f"validación: fuera de train, D10). Grupo objetivo = {_pct(fraccion)} de los {n_poblacion} usuarios con mayor puntaje (N = {n_objetivo}). Tasa = proporción "
            f"del {_pct(fraccion)} superior de los {n_validacion} usuarios de VALIDACIÓN cuya interacción de validación es de ese lugar (IC de Wilson 95 %); "
            "conversiones esperadas = tasa × N con los límites de Wilson × N; grupo al azar = tasa base de validación × N. Lift = "
            "diferencia de tasas con IC por bootstrap de usuarios de validación. Desempate de puntajes iguales: usuario_id ascendente. "
            "No se usa σ(puntaje): la red se entrenó con negativos muestreados y σ(s) no es una probabilidad calibrada; aun calibrado, "
            f"σ(máx s) no sería la probabilidad del evento, que es un LUGAR ({maximo}). Dos "
            f"intervalos con significados distintos: «{ROTULO_IC_ESPERADO}» refleja solo la incertidumbre de la tasa; el {ROTULO_PREDICTIVO} "
            "incluye además la variación binomial de N usuarios (semilla declarada en negocio.azar). El predictivo de las conversiones "
            "incrementales es la diferencia entre las conversiones del grupo objetivo, Bin(N, p₁), y las de un grupo al azar, Bin(N, p₀), "
            "con p₀ la tasa de la base construida con los mismos usuarios del grupo objetivo; `valor_esperado_de_la_diferencia` es "
            "N·(p₁ − p₀) sin la variación binomial." + anidamiento)


# =========================================================================== D29: cinco usuarios
def elegir_cinco(ctx: dict, usuarios: pd.DataFrame) -> list[dict]:
    """Selección determinista por roles, codiciosa y con desempate por id menor.

    Roles, en este orden: «muchas_interacciones» (el de más interacciones), «una_sola_interaccion», «sin_historial» (de los
    usuarios sin interacciones) y «destino_de_prueba_frio» (su destino de prueba no tiene train). Para cada rol se elige el de menor
    id que lo cumpla y cuya combinación de preferencias aún no esté elegida (si no hay, el de menor id). Si faltan combinaciones
    se agrega el de menor id de cada una; si quedan lugares, un usuario con 2 interacciones (1 de prueba no fría). ``ValueError``
    con el nombre del rol si alguno no tiene candidatos."""
    ids = np.sort(usuarios["usuario_id"].to_numpy("int64"))
    combo = usuarios.set_index("usuario_id")["preferencias"]
    n = ctx["inter"].groupby("usuario_id").size().reindex(ids, fill_value=0)
    pop = particion.popularidad_train(ctx["inter"], ctx["catalogo"])
    frio = {int(u): all(pop[d] == 0 for d in ctx["rel"][int(u)]) for u in ctx["rel"]}
    predicados = {"muchas_interacciones": lambda u: n[u] == n.max(), "una_sola_interaccion": lambda u: n[u] == 1,
                  "sin_historial": lambda u: n[u] == 0, "destino_de_prueba_frio": lambda u: frio.get(u, False)}
    elegidos: list[int] = []
    complementarios: dict[int, str] = {}
    usadas: set[str] = set()

    def agregar(candidatos: list[int], rol: str) -> None:
        if not candidatos:
            raise ValueError(f"el rol «{rol}» no tiene ningún usuario candidato (entre los no elegidos todavía); la selección de "
                             "los cinco usuarios no puede cumplirlo")
        nuevo = next((u for u in candidatos if combo[u] not in usadas), candidatos[0])
        elegidos.append(nuevo)
        usadas.add(combo[nuevo])

    for rol, pred in predicados.items():
        agregar([int(u) for u in ids if pred(int(u)) and int(u) not in elegidos], rol)
    for c in sorted(set(combo) - usadas):
        agregar([int(u) for u in ids if combo[int(u)] == c and int(u) not in elegidos], f"combinación de preferencias {c}")
        complementarios[elegidos[-1]] = "combinacion_de_preferencias_faltante"
    if len(elegidos) < 5:
        agregar([int(u) for u in ids if n[u] == 2 and not frio.get(int(u), False) and int(u) not in elegidos],
                "dos_interacciones_con_prueba_no_fria")
        complementarios[elegidos[-1]] = "dos_interacciones_con_prueba_no_fria"
    if len(elegidos) > 5:
        raise ValueError(f"la selección por roles necesitó {len(elegidos)} usuarios (más de 5)")
    return [{"usuario_id": u, "roles": [r for r, pred in predicados.items() if pred(u)]
             + ([complementarios[u]] if u in complementarios else [])} for u in elegidos]


def _top_popularidad(inter_conocida, catalogo, usuario: int, k: int) -> list[tuple[int, float]]:
    """Top-k por conteo de train, sin el historial del usuario; empates por destino_id ascendente (declarado)."""
    pop = particion.popularidad_train(inter_conocida, catalogo).to_numpy(dtype=float)
    vistos = set(inter_conocida[inter_conocida["usuario_id"] == usuario]["destino_id"].astype("int64"))
    ok = np.array([int(d) not in vistos for d in catalogo])
    ids = np.asarray(catalogo)[ok]
    orden = np.lexsort((ids, -pop[ok]))[:k]
    return [(int(ids[j]), float(pop[ok][j])) for j in orden]


def _top_mf(cfg: dict, inter_conocida, catalogo, usuario: int, k: int) -> list[tuple[int, float]] | None:
    """Top-k de la MF guardada (semilla base_seed + 0) sin el historial; ``None`` si el usuario no tiene factor (sin train)."""
    z = np.load(_ruta_modelo(cfg, "modelo_mf"))
    usuario_ids, destino_ids = z["usuario_ids"], z["destino_ids"]
    fila = np.flatnonzero(usuario_ids == usuario)
    if len(fila) == 0:
        return None
    if not np.array_equal(destino_ids, np.asarray(catalogo)):
        raise ValueError("el catálogo de la MF guardada no es el de los datos")
    puntaje = z["X"][fila[0]] @ z["Y"].T
    vistos = set(inter_conocida[inter_conocida["usuario_id"] == usuario]["destino_id"].astype("int64"))
    ok = np.array([int(d) not in vistos for d in destino_ids])
    ids = destino_ids[ok]
    orden = np.lexsort((ids, -puntaje[ok]))[:k]
    return [(int(ids[j]), float(puntaje[ok][j])) for j in orden]


def _hechos(items: list[int], tipos_u: frozenset, historial: pd.DataFrame, destinos: pd.DataFrame, frac_catalogo: float) -> dict:
    d = destinos.loc[items]
    lugares_hist = set(historial["lugar"])
    repetidos = int(sum(l in lugares_hist for l in d["lugar"]))
    return {"fraccion_tipo_empareja": float(np.mean([t in tipos_u for t in d["tipo"]])) if len(items) else None,
            "fraccion_tipo_empareja_catalogo": frac_catalogo, "lugares_distintos": int(d["lugar"].nunique()),
            "destinos_de_lugares_del_historial": repetidos, "repite_lugares_del_historial": bool(repetidos > 0)}


def usuarios_ejemplo(cfg: dict, ctx: dict, cargado, resumen: dict) -> dict:
    """D29: cinco usuarios con historial, top-5 de la red (el de la app), top-5 de la mejor referencia, aciertos y hechos."""
    inicio = time.perf_counter()
    k = _neg(cfg)["usuarios_ejemplo"]["k"]
    destinos = cargado.destinos.set_index("destino_id")
    lista_app = exportar._destinos(cargado)
    app = {u["id"]: u for u in exportar._usuarios(cargado, lista_app)}
    referencias = {m: b["metricas"]["ndcg@5"]["media"] for m, b in resumen["modelos"].items() if m not in ("aleatorio", "red")}
    mejor = max(referencias, key=lambda m: (referencias[m], m))
    cont = cargar_contenido_negocio(cfg, ctx)
    emp = _neg(cfg)["usuarios_nuevos"]["emparejamiento_preferencia_tipo"]
    pop = particion.popularidad_train(ctx["inter"], ctx["catalogo"])
    catalogo = np.asarray(cargado.modelo.catalogo)
    resultado = []
    n_sin_historial = len(set(cargado.usuarios["usuario_id"]) - set(ctx["inter"]["usuario_id"]))
    for e in elegir_cinco(ctx, cargado.usuarios):
        u = e["usuario_id"]
        tipos_u = cont["tipos_por_usuario"][u]
        hist = cargado.inter[cargado.inter["usuario_id"] == u].sort_values("destino_id")
        historial = [{"destino_id": int(r.destino_id), "nombre": destinos.loc[r.destino_id, "nombre"],
                      "tipo": destinos.loc[r.destino_id, "tipo"], "lugar": destinos.loc[r.destino_id, "lugar"],
                      "origen": r.origen} for r in hist.itertuples()]
        h_df = pd.DataFrame(historial, columns=["destino_id", "nombre", "tipo", "lugar", "origen"])
        top_red = [{"destino_id": int(t["destino_id"]), "nombre": destinos.loc[int(t["destino_id"]), "nombre"],
                    "tipo": destinos.loc[int(t["destino_id"]), "tipo"], "lugar": destinos.loc[int(t["destino_id"]), "lugar"],
                    "puntaje": float(t["puntaje"])} for t in app[str(u)]["top_k"][:k]]
        usada, nota_ref = mejor, ""
        top_ref = _top_mf(cfg, cargado.inter, catalogo, u, k) if mejor == "mf_als" else None
        if mejor != "mf_als" or top_ref is None:
            usada = "popularidad"
            top_ref = _top_popularidad(cargado.inter, catalogo, u, k)
            nota_ref = "" if mejor == "popularidad" else "el usuario no tiene interacciones en train: la MF no tiene su factor; se usa la popularidad"
        ref = [{"destino_id": d, "nombre": destinos.loc[d, "nombre"], "tipo": destinos.loc[d, "tipo"],
                "lugar": destinos.loc[d, "lugar"], "puntaje": s} for d, s in top_ref]
        objetivos = ctx["rel"].get(u)
        prueba = None
        if objetivos:
            d0 = sorted(objetivos)[0]
            prueba = {"destino_id": int(d0), "nombre": destinos.loc[d0, "nombre"], "tipo": destinos.loc[d0, "tipo"],
                      "lugar": destinos.loc[d0, "lugar"], "frio": bool(pop[d0] == 0)}

        def acierta(lista):
            if prueba is None:
                return {"destino": "no aplica", "lugar": "no aplica"}
            return {"destino": any(t["destino_id"] == prueba["destino_id"] for t in lista),
                    "lugar": any(t["lugar"] == prueba["lugar"] for t in lista)}

        frac_cat = float(destinos["tipo"].isin(list(tipos_u)).mean())
        hechos = {"red": _hechos([t["destino_id"] for t in top_red], tipos_u, h_df, destinos, frac_cat),
                  "referencia": _hechos([t["destino_id"] for t in ref], tipos_u, h_df, destinos, frac_cat)}
        resultado.append({
            "usuario_id": u, "roles": e["roles"], "preferencias": [p.strip() for p in cargado.usuarios.set_index("usuario_id").loc[u, "preferencias"].split(",")],
            "tipos_de_las_preferencias": sorted(tipos_u),
            "n_interacciones_conocidas": len(historial), "n_interacciones_total": int((ctx["inter"]["usuario_id"] == u).sum()),
            "historial": historial, "destino_de_prueba": prueba, "top5_red": top_red,
            "top5_referencia": {"modelo": usada, "nota": nota_ref, "destinos": ref},
            "acierto": {"red": acierta(top_red), "referencia": acierta(ref)}, "hechos": hechos,
            "explicacion": _explicar(u, hechos["red"], tipos_u, prueba, acierta(top_red), len(historial), k)})
    return {
        "nota": ("D29. Cinco usuarios con perfiles distintos. Historial = train ∪ validación (nunca prueba). top5_red es el de la app "
                 "(mismos puntajes y desempate de exportar.py: puntaje descendente y, en empate, id como texto). La referencia es la "
                 f"mejor de {sorted(referencias)} por NDCG@5 medio en prueba (summary.json): {mejor}; para un usuario sin train la MF "
                 "no tiene factor y se usa la popularidad; los empates de ambas referencias se rompen por destino_id ascendente "
                 "(declarado: el arnés los rompe al azar). «no aplica»: el usuario no tiene destino de prueba. `hechos` son medidas "
                 "sobre el top-5; `explicacion` solo las lee, sin interpretar más allá. Datos generados (D4)."),
        "criterio_de_seleccion": ("Codicioso por roles con desempate por id menor: 1) el de más interacciones; 2) uno con una sola "
                                  f"interacción; 3) uno de los {n_sin_historial} sin historial; 4) uno de prueba cuyo destino no tiene train; en "
                                  "cada paso, de los que cumplen el rol se prefiere el de menor id con una combinación de "
                                  "preferencias aún no elegida. Si faltan combinaciones se agrega el de menor id de cada una; "
                                  "si hay lugar, el de menor id con 2 interacciones."),
        "referencia": {"modelo": mejor, "ndcg5_medio": {m: float(v) for m, v in referencias.items()},
                       "criterio": ("la de mayor NDCG@5 medio en prueba sin contar el aleatorio ni la red; para un usuario sin train, "
                                    "la popularidad"), "desempate": "destino_id ascendente"},
        "k": k, "usuarios": resultado, "tiempo_s": time.perf_counter() - inicio}


def _explicar(u: int, h: dict, tipos_u: frozenset, prueba: dict | None, ac: dict, n_hist: int, k: int = 5) -> str:
    partes = [f"Preferencias de los tipos {', '.join(sorted(tipos_u))} ({_c(100 * h['fraccion_tipo_empareja_catalogo'], 0)} % del catálogo); "
              f"{f'historial vacío: el top-{k} sale solo de sus preferencias' if n_hist == 0 else f'{n_hist} interacción(es) conocida(s)'}."]
    if h["fraccion_tipo_empareja"] is None:
        partes.append(f"No hay destinos recomendables para el top-{k} (el usuario ya conoce todo el catálogo): sin destinos recomendables.")
    else:
        partes.append(f"El top-{k} de la red tiene {_c(100 * h['fraccion_tipo_empareja'], 0)} % de destinos de esos tipos "
                      f"y {h['lugares_distintos']} lugar(es) distinto(s); {h['destinos_de_lugares_del_historial']} de {k} son de lugares ya "
                      "visitados" + (" (repite lugares del historial)." if h["repite_lugares_del_historial"] else "."))
    if prueba is None:
        partes.append("Sin destino de prueba: no hay acierto que medir.")
    else:
        partes.append(f"Destino de prueba: {prueba['nombre']} ({prueba['lugar']}{', sin train' if prueba['frio'] else ''}); "
                      f"{'sí' if ac['destino'] else 'no'} está en el top-{k} y {'sí' if ac['lugar'] else 'no'} coincide el lugar.")
    return " ".join(partes)


# =========================================================================== D30: H-M3-7, H-M3-8 y H-M3-9
def _prueba_dict(id_prueba: str, hipotesis: str, familia: str, nombre_efecto: str, r: dict, minimo: float, modelo=None, k=None,
                 metrica: str = "") -> dict:
    return {"id_prueba": id_prueba, "hipotesis": hipotesis, "familia": familia, "modelo": modelo, "k": k, "metrica": metrica,
            "alternativa": "mayor", "estadistico": {"nombre": nombre_efecto, "valor": r["efecto"]},
            "efecto": {"nombre": nombre_efecto, "valor": r["efecto"], "ic95": r["ic95"], "minimo": minimo},
            "metodo_p": r["metodo_p"], "n": r["n"], "p_crudo": r["p_crudo"],
            **({"n_por_grupo": r["n_por_grupo"]} if "n_por_grupo" in r else {})}


def _por_usuario(g: dict, ctx: dict) -> dict:
    """Métrica por usuario promediada sobre las semillas: {modelo: {«ndcg@5», «acierto@K», «lugar@K»: array}}."""
    out = {}
    for m in g["modelos"]:
        filas = [g["por"][(m, s)]["pu"] for s in g["semillas"]]
        d = {}
        for k in ctx["ks"]:
            d[f"ndcg@{k}"] = np.mean([f["ndcg"][k] for f in filas], axis=0)
            d[f"acierto@{k}"] = np.mean([f["acierto"][k] for f in filas], axis=0)
        for k in ctx["k_lugar"]:
            d[f"lugar@{k}"] = np.mean([f["lugar"][k] for f in filas], axis=0)
        out[m] = d
    return out


def _veredicto_prueba(p: dict, alfa: float) -> str:
    e = p["efecto"]
    return hip.veredicto_de_prueba(p["p_ajustado"], e["valor"], tuple(e["ic95"]), e["minimo"], alfa, p["alternativa"])


def hipotesis_modelado(cfg: dict, ctx: dict, g: dict, conc: dict, eda_cfg: dict) -> dict:
    """D30: pruebas, veredictos con la regla de JJ-2 (``eda_cfg`` = configs/m3/eda.yaml ya cargada), criterio propio de cada
    hipótesis y textos de H-M3-7, H-M3-8 y H-M3-9."""
    inicio = time.perf_counter()
    h_cfg = _neg(cfg)["hipotesis"]
    eda = eda_cfg
    alfa, tol, B, n_boot, nivel = eda["alfa"], eda["tolerancia_limite"], eda["n_permutaciones"], eda["n_bootstrap"], eda["nivel_ic"]
    min_n, min_a = h_cfg["efecto_minimo_ndcg5"], h_cfg["efecto_minimo_acierto"]
    azar = _neg(cfg)["azar"]
    pu = _por_usuario(g, ctx)
    modelos = g["modelos"]
    pruebas = []

    # ---- H-M3-7: red − popularidad, NDCG@5, pareado por usuario
    rng = make_rng(ctx["base_seed"], azar["h7"])
    r7 = prueba_pareada(pu["red"]["ndcg@5"] - pu["popularidad"]["ndcg@5"], rng, B, n_boot, nivel)
    pruebas.append(_prueba_dict("H7_red_menos_popularidad_ndcg5", "H-M3-7", FAMILIA_MODELADO, "NDCG@5 red − popularidad", r7, min_n,
                                metrica="ndcg@5"))
    # ---- H-M3-8: acierto por lugar − acierto por destino, por modelo y K
    rng = make_rng(ctx["base_seed"], azar["h8"])
    vs_azar = []
    for m in modelos:
        for k in ctx["k_lugar"]:
            d = pu[m][f"lugar@{k}"] - pu[m][f"acierto@{k}"]
            r = prueba_pareada(d, rng, B, n_boot, nivel)
            pruebas.append(_prueba_dict(f"H8_{m}_k{k}", "H-M3-8", FAMILIA_MODELADO, f"acierto por lugar@{k} − acierto@{k}", r, min_a,
                                        modelo=m, k=k, metrica=f"lugar@{k} − acierto@{k}"))
            base = _base_lugar_por_usuario(ctx, k)
            dv = pu[m][f"lugar@{k}"] - base
            vs_azar.append({"modelo": m, "k": k, "acierto_por_lugar": float(pu[m][f"lugar@{k}"].mean()),
                            "linea_base_azar": float(base.mean()), "diferencia": float(dv.mean()),
                            "ic95": ic_bootstrap_media(dv, rng, n_boot, nivel),
                            "lectura": "informativa (sin p ni veredicto): la línea base es un esperado analítico, no una muestra"})
    # ---- H-M3-9: muchas − pocas, NDCG@5, por modelo (popularidad y red = familia; MF y aleatorio, complementarias)
    rng = make_rng(ctx["base_seed"], azar["h9"])
    pocas = ctx["grupo"] == experimento.GRUPOS[0]
    for m in modelos:
        x = pu[m]["ndcg@5"]
        r = prueba_grupos(x[pocas], x[~pocas], rng, B, n_boot, nivel)
        fam = FAMILIA_MODELADO if m in ("popularidad", "red") else FAMILIA_COMPLEMENTARIA
        pruebas.append(_prueba_dict(f"H9_{m}", "H-M3-9", fam, "NDCG@5 muchas − pocas", r, min_n, modelo=m, metrica="ndcg@5"))
    pruebas = ajustar_familia(pruebas)
    for p in pruebas:
        p["veredicto_de_la_prueba"] = _veredicto_prueba(p, alfa) if p["familia"] == FAMILIA_MODELADO else None
        p["efecto"]["en_el_limite"] = bool(hip.en_el_limite(tuple(p["efecto"]["ic95"]), p["efecto"]["minimo"], tol, p["alternativa"]))
        p["efecto"]["en_el_limite_discrimina"] = bool(tol < p["efecto"]["minimo"])      # con tol >= mínimo la marca casi siempre se activa
    por_id = {p["id_prueba"]: p for p in pruebas}
    h7, h8, h9 = por_id["H7_red_menos_popularidad_ndcg5"], [p for p in pruebas if p["hipotesis"] == "H-M3-8"], \
        [p for p in pruebas if p["hipotesis"] == "H-M3-9" and p["familia"] == FAMILIA_MODELADO]

    # ---- criterio propio de JJ-2 (evidencia_esperada) con las cifras de las 30 semillas
    ndcg_semillas = {m: np.array([g["por"][(m, s)]["pu"]["ndcg"][5].mean() for s in g["semillas"]]) for m in modelos}
    dif_h7 = float(ndcg_semillas["red"].mean() - ndcg_semillas["popularidad"].mean())
    sd_red = float(ndcg_semillas["red"].std(ddof=1))
    propio7 = "confirmada" if not dif_h7 > sd_red else "refutada"
    lugar_vs_dest = {(m, k): (float(np.mean([g["por"][(m, s)]["pu"]["lugar"][k].mean() for s in g["semillas"]])),
                              float(np.mean([g["por"][(m, s)]["pu"]["acierto"][k].mean() for s in g["semillas"]])))
                     for m in modelos for k in ctx["k_lugar"]}
    propio8 = "refutada" if any(a <= b for a, b in lugar_vs_dest.values()) else "confirmada"
    grupos_ndcg = {m: (float(pu[m]["ndcg@5"][pocas].mean()), float(pu[m]["ndcg@5"][~pocas].mean())) for m in ("popularidad", "red")}
    propio9 = "refutada" if any(a >= b for a, b in grupos_ndcg.values()) else "confirmada"

    v7 = veredicto_h7(h7["veredicto_de_la_prueba"])
    mayor7 = semillas_que_superan(ndcg_semillas["red"], ndcg_semillas["popularidad"])
    se7 = error_estandar_diferencia(ndcg_semillas["red"], ndcg_semillas["popularidad"])
    min_sens = h_cfg["efecto_minimo_ndcg5_sensibilidad"]
    sens7 = sensibilidad_h7(h7, alfa, [min_n, min_sens])
    r8 = [p["veredicto_de_la_prueba"] for p in h8]
    r9 = [p["veredicto_de_la_prueba"] for p in h9]
    v8, v9 = veredicto_combinado(r8), veredicto_combinado(r9)
    v = {"sd_red": sd_red, "dif_h7": dif_h7, "propio7": propio7, "propio8": propio8, "propio9": propio9, "v7": v7, "v8": v8, "v9": v9,
         "tolerancia_limite": tol, "mayor7": mayor7, "se7": se7, "sens7": sens7, "min_n": min_n, "min_sens": min_sens}
    textos = _textos_h(cfg, ctx, g, conc, pu, pruebas, vs_azar, v)
    hipotesis = {
        "H-M3-7": {"veredicto": v7, "regla_de_jj2": {"prueba": h7["id_prueba"], "veredicto_de_la_prueba": h7["veredicto_de_la_prueba"],
                                                    "inversion": "la prueba mide si la red SUPERA a la popularidad; «cumple» refuta H-M3-7"},
                   "criterio_propio": {"veredicto": propio7, "diferencia_de_medias_ndcg5": dif_h7, "desviacion_red_30_semillas": sd_red,
                                       "coincide": propio7 == v7}, "pruebas": [h7["id_prueba"]],
                   "semillas_red_supera_popularidad": mayor7, "error_estandar_de_la_diferencia": se7,
                   "sensibilidad_al_efecto_minimo": sens7},
        "H-M3-8": {"veredicto": v8, "regla_de_jj2": {"pruebas": {p["id_prueba"]: p["veredicto_de_la_prueba"] for p in h8},
                                                    "choca_con_el_enunciado_conjuntivo": choca_con_conjuncion(r8),
                                                    "todas_cumplen": all(r == "cumple" for r in r8)},
                   "criterio_propio": {"veredicto": propio8, "coincide": propio8 == v8,
                                       "acierto_por_lugar_frente_a_acierto": {f"{m}@{k}": {"lugar": a, "destino": b}
                                                                              for (m, k), (a, b) in lugar_vs_dest.items()}},
                   "frente_al_azar": vs_azar, "pruebas": [p["id_prueba"] for p in h8]},
        "H-M3-9": {"veredicto": v9, "regla_de_jj2": {"pruebas": {p["id_prueba"]: p["veredicto_de_la_prueba"] for p in h9},
                                                    "choca_con_el_enunciado_conjuntivo": choca_con_conjuncion(r9),
                                                    "todas_cumplen": all(r == "cumple" for r in r9)},
                   "criterio_propio": {"veredicto": propio9, "coincide": propio9 == v9,
                                       "ndcg5_pocas_y_muchas": {m: {"pocas": a, "muchas": b} for m, (a, b) in grupos_ndcg.items()}},
                   "pruebas": [p["id_prueba"] for p in h9] + [p["id_prueba"] for p in pruebas
                                                              if p["hipotesis"] == "H-M3-9" and p["familia"] != FAMILIA_MODELADO]}}
    for i, t in textos.items():
        hipotesis[i].update(t)
    return {
        "nota": (f"D30. Cierre de H-M3-7, H-M3-8 y H-M3-9 con la regla de veredicto de JJ-2 (alfa, tolerancia_limite, B y bootstrap de "
                 f"configs/m3/eda.yaml) y efecto mínimo {_c(min_n, 3)} (≈ NDCG@{K_PRINCIPAL} esperado del azar; también para el acierto). Unidad = usuario "
                 f"de prueba; la métrica de cada usuario es el promedio sobre las {len(g['semillas'])} semillas de recomendaciones_prueba.parquet. p por "
                 "permutación (signos en las pruebas pareadas; etiqueta de grupo en H-M3-9), IC 95 % por bootstrap de usuarios, "
                 "Holm sobre la familia «modelado» (H-M3-7, H-M3-8 y H-M3-9 de popularidad y red; separada de la confirmatoria de JJ-2); "
                 "las pruebas «complementaria» no entran al ajuste ni al veredicto. H-M3-7 se invierte: «cumple» (la red supera a la "
                 "popularidad) la refuta. Datos generados (D4). El IC es de la media entre semillas por usuario: no incluye la variación "
                 "de reentrenar, que aparece en la desviación entre semillas. ")
                + nota_efecto_minimo(min_n, _azar_global(ctx)[f"ndcg@{K_PRINCIPAL}"], min_sens),
        "alfa": alfa, "ajuste": "holm", "familia_modelado": [p["id_prueba"] for p in pruebas if p["familia"] == FAMILIA_MODELADO],
        "regla_de_veredicto": eda["regla_de_veredicto"], "efecto_minimo": {"ndcg5": min_n, "acierto": min_a},
        "parametros": {"n_permutaciones": B, "n_bootstrap": n_boot, "nivel_ic": nivel, "tolerancia_limite": tol},
        "pruebas": pruebas, "hipotesis": hipotesis, "tiempo_s": time.perf_counter() - inicio}


def _ic_txt(ic) -> str:
    return hip._ic_txt(ic)


def _textos_h(cfg, ctx, g, conc, pu, pruebas, vs_azar, v) -> dict:
    """Textos de ``resultado``, ``evidencia``, ``figura_o_tabla`` y ``criterio_aplicado`` de las tres hipótesis."""
    por_id = {p["id_prueba"]: p for p in pruebas}
    carpeta = Path(cfg["salida"]["carpeta"])
    neg = _neg(cfg)["salida"]
    json_h = f"{carpeta.as_posix()}/negocio/{neg['hipotesis_modelado']}"
    h7 = por_id["H7_red_menos_popularidad_ndcg5"]
    e7 = h7["efecto"]
    m_familia = sum(1 for p in pruebas if p["familia"] == FAMILIA_MODELADO)
    ndcg = {m: float(np.mean([g["por"][(m, s)]["pu"]["ndcg"][5].mean() for s in g["semillas"]])) for m in g["modelos"]}
    sd = v["sd_red"]
    n_sem = len(g["semillas"])
    n_train = int((ctx["inter"]["split"] == particion.TRAIN).sum())
    n_lugares, n_ids = len(conc["lugares"]), len(ctx["catalogo"])
    pocas_n, muchas_n = experimento.GRUPOS
    txt7 = (f"NDCG@5 medio en prueba ({n_sem} semillas): red {_c(ndcg['red'], 4)}, popularidad {_c(ndcg['popularidad'], 4)}, MF "
            f"{_c(ndcg['mf_als'], 4)}, aleatorio {_c(ndcg['aleatorio'], 4)} (esperado del azar "
            f"{_c(_azar_global(ctx)['ndcg@5'], 4)}). Prueba pareada por usuario (red − popularidad): diferencia {_c(e7['valor'], 4)}, "
            f"IC 95 % {_ic_txt(e7['ic95'])}, p crudo {hip._fp(h7['p_crudo'])}, p ajustado (Holm, m = {m_familia}) "
            f"{hip._fp(h7['p_ajustado'])}; efecto mínimo {_c(e7['minimo'], 3)}. La prueba da «{h7['veredicto_de_la_prueba']}» y, "
            f"como H-M3-7 afirma lo contrario, la hipótesis queda «{v['v7']}». Criterio propio de JJ-2: diferencia de medias "
            f"{_c(v['dif_h7'], 4)} frente a una desviación de la red entre semillas de {_c(sd, 4)} → «{v['propio7']}» "
            f"({'coincide' if v['propio7'] == v['v7'] else 'NO coincide'} con la regla de JJ-2)."
            + _frase_h7_semillas(v)
            + _frase_limite(e7, v)
            + f" Lectura: con datos generados y {_miles(n_train)} interacciones de train, la red no se distingue de la popularidad por más que el "
            "azar; no se afirma nada sobre turistas reales.")
    filas8 = [por_id[i] for i in por_id if por_id[i]["hipotesis"] == "H-M3-8"]
    partes8 = []
    for m in g["modelos"]:
        ks = [p for p in filas8 if p["modelo"] == m]
        partes8.append(f"{m}: " + "; ".join(f"K = {p['k']}: lugar {_c(pu[m]['lugar@' + str(p['k'])].mean())} frente a destino "
                                            f"{_c(pu[m]['acierto@' + str(p['k'])].mean())}" for p in ks))
    azares = [x for x in vs_azar if x["modelo"] == "red"]
    txt8 = ("Acierto por lugar frente al acierto por destino_id, media entre semillas. " + " | ".join(partes8)
            + f". Las {len(filas8)} pruebas (modelo × K) dan «{', '.join(sorted({p['veredicto_de_la_prueba'] for p in filas8}))}»: la "
            f"hipótesis se confirma POR CONSTRUCCIÓN ({n_lugares} clases frente a {_miles(n_ids)}: acertar el lugar es mucho más fácil, incluso al azar), así "
            "que la comparación informativa es frente a la línea base del azar por lugar: "
            + "; ".join(f"{x['modelo']} K = {x['k']}: {_c(x['acierto_por_lugar'])} frente a {_c(x['linea_base_azar'])} (diferencia "
                        f"{_c(x['diferencia'], 3)}, IC 95 % {_ic_txt(x['ic95'])})" for x in vs_azar)
            + ". " + _explicar_k3(conc, azares)
            + f" Criterio propio de JJ-2 (Recall@K por lugar ≤ por destino en algún modelo y K refuta): «{v['propio8']}» "
              f"({'coincide' if v['propio8'] == v['v8'] else 'NO coincide'} con la regla de JJ-2).")
    filas9 = [por_id[i] for i in por_id if por_id[i]["hipotesis"] == "H-M3-9"]
    partes9 = []
    for p in filas9:
        e = p["efecto"]
        etiqueta = "" if p["familia"] == FAMILIA_MODELADO else " (complementaria, fuera del veredicto)"
        con_acierto = pu[p["modelo"]]["acierto@5"] > 0
        es_pocas = ctx["grupo"] == pocas_n
        partes9.append(f"{p['modelo']}{etiqueta}: {pocas_n} {_c(pu[p['modelo']]['ndcg@5'][es_pocas].mean(), 4)}, {muchas_n} "
                       f"{_c(pu[p['modelo']]['ndcg@5'][~es_pocas].mean(), 4)} (usuarios con algún acierto@5 en las {n_sem} "
                       f"semillas: {int(con_acierto[es_pocas].sum())} de «{pocas_n}» y "
                       f"{int(con_acierto[~es_pocas].sum())} de «{muchas_n}»), {muchas_n} − {pocas_n} {_c(e['valor'], 4)} "
                       f"(IC 95 % {_ic_txt(e['ic95'])}, p crudo {hip._fp(p['p_crudo'])}"
                       + (f", p ajustado {hip._fp(p['p_ajustado'])}, «{p['veredicto_de_la_prueba']}»" if p["familia"] == FAMILIA_MODELADO else "")
                       + ")")
    rr9 = [p["veredicto_de_la_prueba"] for p in filas9 if p["familia"] == FAMILIA_MODELADO]
    choque = choca_con_conjuncion(rr9)
    n_pocas, n_muchas = int((ctx["grupo"] == pocas_n).sum()), int((ctx["grupo"] != pocas_n).sum())
    txt9 = (f"NDCG@5 medio por grupo de actividad ({n_pocas} usuarios «{pocas_n}» y {n_muchas} «{muchas_n}»): " + "; ".join(partes9)
            + f". Regla de JJ-2 sobre popularidad y red: «{v['v9']}»."
            + (" La regla de JJ-2 es disyuntiva (confirmada si ALGUNA prueba cumple) y el enunciado es conjuntivo («tanto en la "
               "popularidad como en la red»): no todas las pruebas cumplen, así que el enunciado completo NO queda respaldado. " if choque else " ")
            + f"Criterio propio de JJ-2 (NDCG@5 de «pocas» ≥ el de «muchas» en algún modelo refuta): «{v['propio9']}» "
              f"({'coincide' if v['propio9'] == v['v9'] else 'NO coincide'} con la regla de JJ-2).")
    return {
        "H-M3-7": {"resultado": txt7, "evidencia": f"{json_h} (H7_red_menos_popularidad_ndcg5); {carpeta.as_posix()}/summary.json; "
                                                  f"{carpeta.as_posix()}/recomendaciones_prueba.parquet",
                   "figura_o_tabla": f"cajas_m3.png; metricas_k_m3.png; {neg['hipotesis_modelado']} (pruebas)",
                   "criterio_aplicado": (f"prueba pareada por usuario de NDCG@5 red − popularidad, efecto mínimo "
                                         f"{_c(h7['efecto']['minimo'], 3)}, alternativa «mayor», Holm sobre la familia de modelado; "
                                         "«cumple» refuta H-M3-7 y «refuta» la confirma.")},
        "H-M3-8": {"resultado": txt8, "evidencia": f"{json_h} (H8_*; frente_al_azar); {carpeta.as_posix()}/summary.json "
                                                  f"(acierto_por_lugar_linea_base); {carpeta.as_posix()}/negocio/{neg['concentracion']}",
                   "figura_o_tabla": f"{neg['hipotesis_modelado']} (pruebas y frente_al_azar); {neg['concentracion']} (lugares distintos en el top-3)",
                   "criterio_aplicado": ("prueba pareada de acierto por lugar@K − acierto@K por modelo y K ∈ {1, 3}; se informa además "
                                         "la diferencia frente a la línea base del azar con su IC (sin veredicto).")},
        "H-M3-9": {"resultado": txt9, "evidencia": f"{json_h} (H9_*); {carpeta.as_posix()}/metricas_por_grupo.json; "
                                                  f"{carpeta.as_posix()}/recomendaciones_prueba.parquet",
                   "figura_o_tabla": f"{neg['hipotesis_modelado']} (pruebas); metricas_por_grupo.json",
                   "criterio_aplicado": ("prueba de NDCG@5 muchas − pocas con grupos independientes (permutación de la etiqueta), una por "
                                         "modelo; popularidad y red forman la familia y se combinan con la regla de JJ-2.")}}


def _frase_h7_semillas(v: dict) -> str:
    """H-M3-7: en cuántas semillas la red supera a la popularidad, error estándar de la diferencia y sensibilidad al mínimo."""
    m, s = v["mayor7"], v["sens7"]
    return (f" La red supera a la popularidad en NDCG@5 en {m['mayor']} de {m['n']} semillas (iguales: {m['iguales']}); el error estándar "
            f"entre semillas de la diferencia es {_c(v['se7'], 4)}. Sensibilidad al efecto mínimo: con {_c(v['min_sens'], 3)} (≈ la "
            f"desviación de la red) la prueba daría «{s[str(v['min_sens'])]['veredicto_de_la_prueba']}» y H-M3-7 quedaría "
            f"«{s[str(v['min_sens'])]['veredicto']}»; con {_c(v['min_n'], 3)}, «{s[str(v['min_n'])]['veredicto']}» (el veredicto depende "
            "del efecto mínimo elegido).")


def _frase_limite(e: dict, v: dict) -> str:
    """Aviso de ``en_el_limite`` de JJ-2. Si la tolerancia de eda.yaml es >= que el efecto mínimo, la marca se activa casi siempre
    y no discrimina: se dice así en vez de advertir un límite que no es especial."""
    if not e.get("en_el_limite"):
        return ""
    if v["tolerancia_limite"] >= e["minimo"]:
        return (f" La marca `en_el_limite` de JJ-2 está activa, pero su tolerancia ({_c(v['tolerancia_limite'])}) no es menor que el "
                f"efecto mínimo ({_c(e['minimo'])}): no discrimina; el IC termina en {_c(e['ic95'][1], 4)}, por debajo del mínimo.")
    return " Atención: un límite del IC está a menos de la tolerancia del mínimo; el veredicto no debe leerse como hallazgo."


def _azar_global(ctx: dict) -> dict:
    return metricas.esperados_aleatorio(ctx["cands"], ctx["rel"], ctx["lugar_de"], ctx["catalogo"], ctx["ks"], ctx["k_lugar"])


def _explicar_k3(conc: dict, azares: list[dict]) -> str:
    ld = conc.get("lugares_distintos_top3", {})
    cond = conc.get("acierto_por_lugar_k3_segun_lugares_distintos", {})
    if not ld or "red" not in ld:
        return ""
    t = (f"Con K = 3 la red queda por debajo del azar porque concentra sus listas: el top-3 de la red cubre "
         f"{_c(ld['red']['media'], 2)} lugares distintos en promedio (aleatorio {_c(ld['aleatorio']['media'], 2)}). ")
    c = cond.get("red", {})
    cifras = [f"{j} lugar(es): acierto por lugar {_c(v['acierto_por_lugar'])} (azar incondicional {_c(v['linea_base_azar'])}; esperado si el "
              f"lugar de prueba fuera independiente de la lista {_c(v['esperado_condicional_independencia'])}; n = {v['n']})"
              for j, v in c.items() if v["n"]]
    if not cifras:
        return t
    t += "Acierto por lugar@3 de la red según los lugares distintos de su top-3: " + "; ".join(cifras) + ". "
    total = conc.get("acierto_por_lugar_k3_esperado_total_independencia", {}).get("red")
    if total:
        t += (f"En total la red acierta el lugar en {_c(total['observado'], 4)} frente a {_c(total['esperado'], 4)} esperado si el lugar de "
              f"prueba fuera independiente de la lista (observado − esperado {_c(total['diferencia'], 4)}, IC 95 % "
              f"{_ic_txt(total['ic95_diferencia'])}): lo que separa a la red del azar en K = 3 es la concentración de sus listas, no un "
              "acierto distinto dentro de cada una. ")
    return t


def actualizar_hipotesis_eda(ruta: str | Path, nuevas: list[dict]) -> Path:
    """Reescribe SOLO H-M3-7, H-M3-8 y H-M3-9 de ``hipotesis.json`` (``resultado``, ``veredicto``, ``evidencia``,
    ``figura_o_tabla`` y una frase al final de ``evidencia_esperada``); ``enunciado``, ``justificacion`` y H-M3-1..6 quedan
    idénticos. Idempotente: la frase de JJ-6 se reemplaza, no se acumula."""
    for n in nuevas:
        if n["id"] not in HIPOTESIS_DE_MODELADO:
            raise ValueError(f"solo se pueden actualizar {list(HIPOTESIS_DE_MODELADO)}; se recibió {n['id']} "
                             "(H-M3-1 a H-M3-6 son del descriptivo de JJ-2 y no se tocan)")
    h = leer_hipotesis(ruta)
    por_id = {x["id"]: x for x in h}
    for n in nuevas:
        x = por_id[n["id"]]
        base = x["evidencia_esperada"].split(MARCA_CRITERIO_JJ6)[0]
        x["evidencia_esperada"] = f"{base}{MARCA_CRITERIO_JJ6}{n['criterio_aplicado']}"
        for clave in ("resultado", "veredicto", "evidencia", "figura_o_tabla"):
            x[clave] = n[clave]
    return escribir_hipotesis(ruta, h)


# =========================================================================== punto de entrada
def _escribir(cfg: dict, ctx: dict, clave: str, contenido: dict, extra_config: dict | None = None) -> Path:
    """Escribe una salida con ``evidencia`` (la de summary.json), ``config`` y el contenido; ``tiempo_s`` va al final."""
    tiempo = contenido.get("tiempo_s")
    cuerpo = {"evidencia": ctx["evidencia"], "config": _config_usada(cfg, extra=extra_config),
              **{k: v for k, v in contenido.items() if k != "tiempo_s"}}
    if tiempo is not None:
        cuerpo["tiempo_s"] = tiempo
    return save_json(carpeta_de_salida(cfg) / _neg(cfg)["salida"][clave], cuerpo)


def _requerida(cfg: dict, ruta: str):
    """Valor de la clave ``a.b.c`` de la config; ``ValueError`` que nombra la clave si falta."""
    x = cfg
    for parte in ruta.split("."):
        if not isinstance(x, dict) or parte not in x:
            raise ValueError(f"falta la clave {ruta} en la config resuelta (la etapa de negocio la necesita)")
        x = x[parte]
    return x


def validar_config(cfg: dict) -> None:
    """Comprueba, ANTES de leer o escribir nada, que los K, las fracciones y los modelos que usa el negocio están en la config
    resuelta (``ValueError`` que dice qué clave falta o no vale): así un ``--set`` incompatible falla al inicio y nunca deja salidas
    a medias."""
    for ruta in ("evaluacion.k", "evaluacion.top_guardar", "evaluacion.umbral_pocas_max", "modelos", "negocio.concentracion.k_destacados",
                 "negocio.concentracion.fracciones_top", "negocio.usuarios_ejemplo.k", "negocio.campana.k_criterio",
                 "negocio.campana.fraccion_objetivo", "negocio.hipotesis.config_eda", "negocio.hipotesis.archivo_eda",
                 "negocio.azar.lugar_condicionado", "negocio.concentracion.n_bootstrap", "negocio.concentracion.nivel_ic"):
        _requerida(cfg, ruta)
    ks = metricas.normalizar_k(cfg["evaluacion"]["k"], "evaluacion.k")
    if K_PRINCIPAL not in ks:
        raise ValueError(f"evaluacion.k = {ks} no incluye K = {K_PRINCIPAL}: el negocio necesita NDCG@{K_PRINCIPAL} (H-M3-7, H-M3-9 y la "
                         f"mejor referencia de D29); agrega {K_PRINCIPAL} a evaluacion.k")
    k_dest = _requerida(cfg, "negocio.concentracion.k_destacados")
    if not isinstance(k_dest, list) or not k_dest or any(k not in ks for k in k_dest):
        raise ValueError(f"negocio.concentracion.k_destacados = {k_dest} debe ser una lista no vacía de K que estén en evaluacion.k = {ks}")
    fracciones = _requerida(cfg, "negocio.concentracion.fracciones_top")
    if not isinstance(fracciones, list) or not fracciones or any(not isinstance(f, (int, float)) or not 0 < f <= 1 for f in fracciones):
        raise ValueError(f"negocio.concentracion.fracciones_top = {fracciones} debe ser una lista no vacía de fracciones en (0, 1]")
    k_ej, k_crit, guardados = (_requerida(cfg, "negocio.usuarios_ejemplo.k"), _requerida(cfg, "negocio.campana.k_criterio"),
                               cfg["evaluacion"]["top_guardar"])
    if not isinstance(k_ej, int) or not 1 <= k_ej <= exportar.K_MAX:
        raise ValueError(f"negocio.usuarios_ejemplo.k = {k_ej} debe estar entre 1 y {exportar.K_MAX} (el top_k de usuarios.json de la app)")
    if not isinstance(k_crit, int) or not 1 <= k_crit <= guardados:
        raise ValueError(f"negocio.campana.k_criterio = {k_crit} debe estar entre 1 y evaluacion.top_guardar = {guardados} "
                         "(las listas guardadas de prueba)")
    if not 0 < _requerida(cfg, "negocio.campana.fraccion_objetivo") <= 1:
        raise ValueError("negocio.campana.fraccion_objetivo debe estar en (0, 1]")
    faltan = [m for m in MODELOS_NECESARIOS if m not in cfg["modelos"]]
    if faltan:
        raise ValueError(f"modelos = {list(cfg['modelos'])} no incluye {faltan}: el negocio compara los cuatro modelos de M3")


def cargar_config_eda(cfg: dict) -> dict:
    """``configs/m3/eda.yaml`` (la ruta está en ``negocio.hipotesis.config_eda``) con las claves que usa D30; error que nombra la que falte."""
    eda = load_config(_neg(cfg)["hipotesis"]["config_eda"])
    faltan = [k for k in ("alfa", "tolerancia_limite", "n_permutaciones", "n_bootstrap", "nivel_ic", "regla_de_veredicto") if k not in eda]
    if faltan:
        raise ValueError(f"{_neg(cfg)['hipotesis']['config_eda']} no trae las claves {faltan} que necesita D30")
    return eda


def _lineas_resumen(cfg: dict, nuevos: dict, conc: dict, camp: dict, ejemplos: dict, modelado: dict) -> list[str]:
    """Resumen corto para la consola, con los K y fracciones de la config. Se arma ANTES de escribir: si falla, no hay salidas a medias."""
    k_nuevos = max(nuevos["k"])
    a_k, n_k = f"acierto@{k_nuevos}", f"ndcg@{k_nuevos}"
    lineas = [f"D26 usuarios nuevos ({nuevos['repeticiones']} repeticiones × {nuevos['n_usuarios']} usuarios; {a_k}, azar "
              f"{nuevos['azar_analitico'][a_k]:.4f} ± {nuevos['error_muestral_binomial'][a_k]:.4f}):"]
    for nombre, e in nuevos["estrategias"].items():
        a, n = e[a_k], e[n_k]
        lineas.append(f"  {nombre:<12} {a_k} {a['media']:.4f} ± {a['desviacion']:.4f}   {n_k} {n['media']:.4f} ± {n['desviacion']:.4f}")
    corte = str(_neg(cfg)["concentracion"]["fracciones_top"][0])               # la primera fracción de la config
    for k in _neg(cfg)["concentracion"]["k_destacados"]:
        lineas.append(f"D27 concentración (K = {k}): cobertura / Gini / cuota del {_pct(float(corte))} más popular")
        for m, b in conc["por_modelo"].items():
            bk = b["k"][str(k)]
            lineas.append(f"  {m:<12} {bk['cobertura']['media']:.3f} / {bk['gini']['media']:.3f} / {bk['cuota_top'][corte]['media']:.3f}")
    e = camp["estimacion_validacion"]
    lineas.append(f"D28 campaña: lugar {camp['lugar']}; tasa {e['tasa']:.3f} {e['ic_wilson']} frente a base {e['tasa_base']:.3f}; "
                  f"conversiones esperadas {e['conversiones_esperadas']['esperadas']:.1f} (azar {e['conversiones_grupo_al_azar']['esperadas']:.1f})")
    lineas.append("D29 usuarios de ejemplo: " + ", ".join(str(u["usuario_id"]) for u in ejemplos["usuarios"]))
    lineas.append("D30 veredictos: " + ", ".join(f"{i} {h['veredicto']}" for i, h in modelado["hipotesis"].items()))
    return lineas


def main(cfg: dict) -> int:
    """``run.py m3`` (etapa de negocio): ver el docstring del módulo. Devuelve 0."""
    validar_config(cfg)                         # antes de leer o escribir nada
    inicio = time.perf_counter()
    ctx = experimento._contexto(cfg)
    resumen = verificar_resultados_guardados(cfg, ctx)
    print("Negocio (JJ-6): usando los modelos y resultados guardados; partición verificada.")
    t = time.perf_counter()
    g = evaluar_guardadas(cfg, ctx)
    print(f"  recomendaciones guardadas leídas y evaluadas: {time.perf_counter() - t:.1f} s")
    contenido = cargar_contenido_negocio(cfg, ctx)
    nuevos = usuarios_nuevos(ctx, cfg, contenido)
    conc = concentracion(cfg, ctx, g)
    t = time.perf_counter()
    cargado = exportar.cargar_modelo(cfg["salida"]["modelos"], cfg["datos"]["carpeta"])
    eleccion = elegir_lugar(cfg, ctx, g)
    if eleccion["semilla_red"] != int(cargado.meta["semilla"]):
        raise ValueError(f"la red de la app (semilla {cargado.meta['semilla']}) no es la de la semilla {eleccion['semilla_red']} de la campaña")
    camp = estimar_campana(cfg, ctx, cargado, eleccion["lugar"])
    nota = nota_campana(eleccion["criterio"], camp["poblacion_objetivo"]["n_usuarios"], camp["poblacion_objetivo"]["n_grupo"],
                        camp["estimacion_validacion"]["n_usuarios_validacion"], _neg(cfg)["campana"]["fraccion_objetivo"],
                        len(ctx["catalogo"]) // len(g["lugares"]), n_grupo_validacion=camp["estimacion_validacion"]["n_grupo"],
                        aciertos_grupo=camp["estimacion_validacion"]["n_aciertos"],
                        aciertos_base=camp["estimacion_validacion"]["n_aciertos_base"])
    camp = {"nota": nota, "eleccion_del_lugar": eleccion, "supuestos": supuestos_campana(len(ctx["catalogo"]), len(g["lugares"])),
            **camp, "tiempo_s": time.perf_counter() - t}
    ejemplos = usuarios_ejemplo(cfg, ctx, cargado, resumen)
    eda_cfg = cargar_config_eda(cfg)
    modelado = hipotesis_modelado(cfg, ctx, g, conc, eda_cfg)
    lineas = _lineas_resumen(cfg, nuevos, conc, camp, ejemplos, modelado)        # puede fallar: todavía no se escribió nada
    extra = {"eda": {k: eda_cfg[k] for k in ("alfa", "tolerancia_limite", "n_permutaciones", "n_bootstrap", "nivel_ic")}}
    escritas = [_escribir(cfg, ctx, "usuarios_nuevos", nuevos), _escribir(cfg, ctx, "concentracion", conc),
                _escribir(cfg, ctx, "campana", camp), _escribir(cfg, ctx, "usuarios_ejemplo", ejemplos),
                _escribir(cfg, ctx, "hipotesis_modelado", modelado, extra)]
    actualizar_hipotesis_eda(_neg(cfg)["hipotesis"]["archivo_eda"], [
        {"id": i, "resultado": h["resultado"], "veredicto": h["veredicto"], "evidencia": h["evidencia"],
         "figura_o_tabla": h["figura_o_tabla"], "criterio_aplicado": h["criterio_aplicado"]}
        for i, h in modelado["hipotesis"].items()])
    print("\n" + "\n".join(lineas))
    print(f"Negocio terminado en {time.perf_counter() - inicio:.1f} s; {len(escritas)} archivos en {escritas[0].parent.as_posix()}")
    return 0
