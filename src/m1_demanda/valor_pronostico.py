"""M1 — valor del pronóstico (AN-7; negocio 3 del Anexo; spec de Andrés §3.5, G1–G12 [DECIDIDO, Andrés, 1-dic]).

Pregunta: ¿qué cambia en la operación si se planea con el pronóstico puntual, con un cuantil alto, con la regresión o con la
red? Se mide con los pronósticos de la prueba de AN-5 (40 orígenes de 30 días, `results/data/m1/pred_test_*.parquet` y las 30
semillas de cada red) y con `operacion.dimensionar()` de Camila tal cual. NO entrena, NO carga torch ni .pt y NO recalcula las
métricas de AN-5.

Definiciones (o = origen = un plan de 30 días, r = ruta, c = corredor, d = fecha; f = `fraccion_origen`, cap = `capacidad_efectiva`,
ρ_r = `ocupacion_ruta(ocupacion_objetivo, multiplicador_ocupacion)`; los tres se leen de la salida de `dimensionar` o de la
función de Camila, nada se copia a mano):

    plan(o)      = dimensionar(pronóstico recortado a 0)         una llamada por origen (rechaza fechas repetidas)
    necesidad(o) = dimensionar(y)                                 la misma y para todos los modelos (se comprueba)

    sin_atender_B = Σ_{o,r,d} max(0, f·y − despachos_plan · cap · ρ_r)      principal; pasajeros que SUBEN en origen
    sin_atender_A = Σ_{o,r,d} max(0, f·y − despachos_plan · cap)            «sin silla»: bus lleno, sin ρ_r; secundaria

B es la fórmula «Σ max(0, y − capacidad)» de la spec con las unidades puestas: la capacidad que ofrece el plan es
despachos · cap (A) y la que se planeó llenar es despachos · cap · ρ_r (B), y lo que sube en origen es f·y, no y.

    veh_plan(c, d), veh_nec(c, d) = `flota_por_corredor` (UNA fila por corredor y día: las dos rutas repiten la flota)
    sobrantes = Σ_{o,c,d} max(0, veh_plan − veh_nec)          faltantes = Σ_{o,c,d} max(0, veh_nec − veh_plan)

    costo(r) = r · sin_atender_B + sobrantes                  en vehículos-día; los faltantes se reportan y NO entran

r = costo de un pasajero sin atender / costo de un vehículo-día sobrante es una RAZÓN que varía (rejilla logarítmica): no hay
costos con fuente oficial (TODO(dato-faltante)). Con r → 0 gana la opción con menos SOBRANTES. El cruce exacto entre dos opciones
a (menos sobrantes) y b es r* = (sobr_b − sobr_a) / (sin_a − sin_b) si sobr_b > sobr_a y sin_b < sin_a; si una domina (≤ en
ambas y < en alguna) no hay cruce (`r_estrella` = null y se dice quién domina); los empates exactos se declaran. La envolvente
inferior da la secuencia exacta de opciones óptimas al crecer r.

Semillas (G8): todo se repite para cada red y cada run_id; `media_<n>` es el promedio de las n semillas (el costo es lineal en
(sobrantes, sin atender), así que el costo del promedio es el promedio de los costos) y `semilla_0` es la de la app. Frontera
(G7): sobrantes en x, sin atender B en y, una línea por modelo con sus 5 opciones; la comparación a igual sobrantes es una
interpolación lineal DESCRIPTIVA de la frontera de la referencia (no es un modelo).

Determinista: las salidas no llevan tiempos de corrida ni fechas (el tiempo solo se imprime). Salidas, SOLO en
`results/data/m1/valor_pronostico/`: tabla.csv, por_origen.csv, por_ruta.csv, curva_costo.csv, semillas.csv y resumen.json.
"""

from __future__ import annotations

import argparse
import hashlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
import yaml

from src.comun.config import apply_overrides, load_config
from src.comun.results import load_json, save_json
from src.m1_demanda import operacion as op

NOMBRE_CARPETA = "valor_pronostico"
PROHIBIDA = "negocio"          # carpeta de CA-6: este módulo no escribe ahí
COLUMNAS_BASE = ("origen", "ruta_id", "fecha", "h", "y")
# nombre en las salidas ← columna interna; el orden es el de las columnas de tabla.csv
NOMBRES_SUMA = {"sin_B": "sin_atender_B", "sin_A": "sin_atender_A", "sobrantes": "sobrantes", "faltantes": "faltantes",
                "veh_plan": "vehiculos_dia_plan", "veh_nec": "vehiculos_dia_necesarios", "fy": "pasajeros_origen_real",
                "y": "demanda_real"}
ENTERAS = ("sobrantes", "faltantes", "vehiculos_dia_plan", "vehiculos_dia_necesarios")
METRICAS = tuple(NOMBRES_SUMA.values())
METRICAS_TRAMO = ("sin_atender_B", "sin_atender_A", "sobrantes", "faltantes", "vehiculos_dia_plan")
METRICAS_SEMILLA = ("sin_atender_B", "sin_atender_A", "sobrantes", "faltantes", "vehiculos_dia_plan", "costo_r_defecto")
COLUMNAS_R = ("y", "fy", "sin_B", "sin_A")
COLUMNAS_C = ("sobrantes", "faltantes", "veh_plan", "veh_nec")
AMBITOS = ("total", "promedio_por_plan")
DEFINICIONES = {
    "plan": "dimensionar() con el pronóstico recortado a 0; una llamada por origen",
    "necesidad": "dimensionar() con la demanda real y; la misma para todos los modelos",
    "sin_atender_B": "Σ max(0, f·y − despachos·cap_ef·ρ_r), pasajeros que suben en origen (principal)",
    "sin_atender_A": "Σ max(0, f·y − despachos·cap_ef), bus lleno sin ρ_r (secundaria)",
    "sobrantes": "Σ max(0, vehículos del plan − vehículos necesarios) por corredor y día, vehículos-día",
    "faltantes": "Σ max(0, necesarios − plan) por corredor y día; se reportan y no entran en el costo",
    "costo": "r · sin_atender_B + sobrantes (vehículos-día); r = costo de un pasajero sin atender / costo de un "
             "vehículo-día sobrante, sin fuente oficial",
    "r_estrella": "(sobr_b − sobr_a) / (sin_a − sin_b) entre a (menos sobrantes) y b; null si una domina",
    "optimismo": "elegir la opción de menor costo mirando la prueba es optimista (la prueba decide y mide)",
}


# ------------------------------------------------------------------------------------------------ lectura y validación

def validar_carpeta_salida(carpeta: Path) -> None:
    """La salida va SOLO en una carpeta llamada `valor_pronostico` y nunca dentro de `negocio/` (es de CA-6)."""
    carpeta = Path(carpeta)
    if carpeta.name != NOMBRE_CARPETA or PROHIBIDA in carpeta.parts:
        raise ValueError(f"salida.carpeta = {carpeta.as_posix()}: este módulo solo escribe en una carpeta "
                         f"'{NOMBRE_CARPETA}/' (y nunca en '{PROHIBIDA}/', que es de CA-6)")


def leer_mejor_red(ruta: str | Path) -> str:
    """La mejor red es la de `mejor_red.json["modelo"]` (T5: elegida con validación antes de ver la prueba)."""
    datos = load_json(ruta)
    modelo = datos.get("modelo") if isinstance(datos, dict) else None
    if not isinstance(modelo, str) or not modelo:
        raise ValueError(f"{ruta}: falta la clave 'modelo' (la mejor red)")
    return modelo


def normalizar_pred(df: pd.DataFrame, opciones) -> pd.DataFrame:
    """Tabla de pronósticos con las columnas base y las `opciones`; origen como texto ISO, fecha como Timestamp, ordenada
    por (origen, ruta_id, fecha). Un NaN en `y` o en una opción es error: no se rellena nada."""
    faltan = [c for c in (*COLUMNAS_BASE, *opciones) if c not in df.columns]
    if faltan:
        raise ValueError(f"al archivo de pronósticos le faltan las columnas {faltan}")
    d = df[[*COLUMNAS_BASE, *opciones]].copy()
    for c in ("y", *opciones):
        d[c] = pd.to_numeric(d[c]).astype(float)
        if d[c].isna().any() or not np.isfinite(d[c]).all():
            raise ValueError(f"la columna {c} tiene valores no finitos (los días sin registro no son demanda); "
                             "no se rellena nada")
    d["origen"] = pd.to_datetime(d["origen"]).dt.strftime("%Y-%m-%d")
    d["fecha"] = pd.to_datetime(d["fecha"])
    d["ruta_id"] = d["ruta_id"].astype(str)
    d["h"] = d["h"].astype(int)
    return d.sort_values(["origen", "ruta_id", "fecha"]).reset_index(drop=True)


def verificar_y_comun(preds: dict[str, pd.DataFrame]) -> None:
    """Todos los modelos pronostican las mismas filas (origen, ruta, fecha, h) y comparten EXACTAMENTE la misma y."""
    nombres = list(preds)
    base = preds[nombres[0]]
    for n in nombres[1:]:
        otra = preds[n]
        if len(otra) != len(base):
            raise ValueError(f"{n} tiene {len(otra)} filas y {nombres[0]} {len(base)}: no son los mismos pronósticos")
        for c in ("origen", "ruta_id", "fecha", "h"):
            if not (otra[c].to_numpy() == base[c].to_numpy()).all():
                raise ValueError(f"{n}: la columna {c} no coincide con la de {nombres[0]}")
        if not np.array_equal(otra["y"].to_numpy(), base["y"].to_numpy()):
            raise ValueError(f"{n}: la y no coincide con la de {nombres[0]}; todos los modelos deben compartir la misma y")


def verificar_semilla(pred_test: pd.DataFrame, pred_semilla: pd.DataFrame, nombre: str) -> None:
    """`pred_test_<red>.parquet` debe ser idéntico a la semilla de la app (T4 de AN-5): valores exactos."""
    try:
        pd.testing.assert_frame_equal(pred_test.reset_index(drop=True), pred_semilla.reset_index(drop=True),
                                      check_exact=True)
    except AssertionError as e:
        raise ValueError(f"pred_test de {nombre} no es idéntico a su semilla de la app: {str(e).splitlines()[0]}") from e


def sha256_archivo(ruta: str | Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def parametros_operacion(cfg_operacion: dict) -> dict:
    """Parámetros de `dimensionar`, igual que `run.py m1-operacion`: `calibrar` con train + `parametros_desde_config`."""
    d = cfg_operacion["datos"]
    detalle = pd.read_parquet(d["detalle"])
    diaria = pd.read_parquet(d["diaria"])
    regresos = op.leer_regresos(Path(d["rutas"]))
    calibracion = op.calibrar(cfg_operacion, detalle, diaria, regresos)
    return op.parametros_desde_config(cfg_operacion, calibracion, regresos)


def r_defecto(globales: dict) -> float:
    """r de `operacion.yaml` = costo_pasajero_sin_atender / costo_vehiculo_dia_sobrante (supuesto, sin cifra oficial)."""
    sobrante = globales["costo_vehiculo_dia_sobrante"]
    if not sobrante > 0:
        raise ValueError(f"costo_vehiculo_dia_sobrante = {sobrante}: debe ser > 0 para definir r")
    return float(globales["costo_pasajero_sin_atender"] / sobrante)


def rejilla_r(costo: dict) -> np.ndarray:
    """Rejilla logarítmica de r (`costo.r_min` … `costo.r_max`, `costo.n_puntos` puntos)."""
    lo, hi, n = costo["r_min"], costo["r_max"], costo["n_puntos"]
    if not (lo > 0 and hi > lo and n >= 2):
        raise ValueError(f"rejilla de r inválida: r_min = {lo}, r_max = {hi}, n_puntos = {n} (r_min > 0, r_max > r_min, n ≥ 2)")
    return np.geomspace(float(lo), float(hi), int(n))


# ------------------------------------------------------------------------------------------- plan y necesidad (por origen)

@dataclass
class Necesidad:
    tabla: pd.DataFrame     # dimensionar(y) del origen
    flota: pd.DataFrame     # flota_por_corredor(tabla)


@dataclass
class Evaluacion:
    filas_ruta: pd.DataFrame       # origen, ruta_id, corredor, fecha, h, y, fy, despachos, capacidad_efectiva, rho_r, sin_B, sin_A
    filas_corredor: pd.DataFrame   # origen, corredor, fecha, h, veh_plan, veh_nec, sobrantes, faltantes
    recortes: float                # celdas del pronóstico negativas, recortadas a 0


def calcular_necesidad(pred: pd.DataFrame, params: dict) -> dict[str, Necesidad]:
    """dimensionar() con la demanda real y, una llamada por origen (rechaza fechas repetidas)."""
    out = {}
    for origen, g in pred.groupby("origen", sort=True):
        dem = g[["ruta_id", "fecha", "h", "y"]].rename(columns={"y": "demanda"}).reset_index(drop=True)
        tabla = op.dimensionar(dem, params)
        out[str(origen)] = Necesidad(tabla, op.flota_por_corredor(tabla))
    return out


def _alinear(a: pd.DataFrame, b: pd.DataFrame, claves) -> None:
    """Las dos tablas deben tener las mismas claves en el mismo orden (se comparan posición a posición)."""
    if len(a) != len(b) or any(not (a[k].to_numpy() == b[k].to_numpy()).all() for k in claves):
        raise ValueError(f"el plan y la necesidad no tienen las mismas filas {list(claves)} en el mismo orden")


def evaluar_opcion(pred: pd.DataFrame, opcion: str, params: dict, necesidad: dict[str, Necesidad]) -> Evaluacion:
    """Plan con la columna `opcion` (recortada a 0) frente a la necesidad. f, cap y despachos salen de `dimensionar`; ρ_r de
    `operacion.ocupacion_ruta` con el multiplicador de la ruta."""
    g = params["globales"]
    rho = {r: op.ocupacion_ruta(g["ocupacion_objetivo"], p["multiplicador_ocupacion"]) for r, p in params["por_ruta"].items()}
    rutas, corredores, recortes = [], [], 0
    for origen, sub in pred.groupby("origen", sort=True):
        valores = sub[opcion].to_numpy(float)
        recortes += int((valores < 0).sum())
        dem = pd.DataFrame({"ruta_id": sub["ruta_id"].to_numpy(), "fecha": sub["fecha"].to_numpy(), "h": sub["h"].to_numpy(),
                            "demanda": np.maximum(valores, 0.0)})
        plan = op.dimensionar(dem, params)
        nec = necesidad[str(origen)]
        _alinear(plan, nec.tabla, ("ruta_id", "fecha"))      # dimensionar conserva el orden de la entrada
        m = plan[["ruta_id", "corredor", "fecha", "h", "fraccion_origen", "capacidad_efectiva", "despachos"]].copy()
        m["y"] = nec.tabla["demanda"].to_numpy()
        m["rho_r"] = m["ruta_id"].map(rho)
        m["fy"] = m["fraccion_origen"] * m["y"]
        oferta = m["despachos"] * m["capacidad_efectiva"]
        m["sin_B"] = np.maximum(0.0, m["fy"] - oferta * m["rho_r"])
        m["sin_A"] = np.maximum(0.0, m["fy"] - oferta)
        m.insert(0, "origen", str(origen))
        rutas.append(m.drop(columns=["fraccion_origen"]))
        fp, fn = op.flota_por_corredor(plan), nec.flota
        _alinear(fp, fn, ("corredor", "fecha"))               # una fila por corredor y día, en el mismo orden
        c = fp[["corredor", "fecha"]].copy()
        c["h"] = plan.groupby(["corredor", "fecha"], sort=True)["h"].first().to_numpy()
        c["veh_plan"] = fp["vehiculos"].to_numpy()
        c["veh_nec"] = fn["vehiculos"].to_numpy()
        c["sobrantes"] = np.maximum(0, c["veh_plan"] - c["veh_nec"])
        c["faltantes"] = np.maximum(0, c["veh_nec"] - c["veh_plan"])
        c.insert(0, "origen", str(origen))
        corredores.append(c)
    filas_ruta = pd.concat(rutas, ignore_index=True).sort_values(["origen", "fecha", "ruta_id"]).reset_index(drop=True)
    filas_corredor = pd.concat(corredores, ignore_index=True).sort_values(["origen", "fecha", "corredor"]).reset_index(drop=True)
    return Evaluacion(filas_ruta, filas_corredor, float(recortes))


# ------------------------------------------------------------------------------------------------------- agregación

@dataclass
class Resultado:
    total: dict
    tramos: dict
    n_planes: int
    por_origen: pd.DataFrame     # una fila por origen: origen, métricas, tramo_<t>_<métrica>
    por_ruta: pd.DataFrame       # índice ruta_id: corredor, rho_r, pasajeros_origen_real, sin_atender_B, sin_atender_A
    por_corredor: pd.DataFrame   # índice corredor: sobrantes, faltantes, vehiculos_dia_plan, vehiculos_dia_necesarios
    recortes: float


def nombre_tramo(lo: int, hi: int) -> str:
    return f"{lo}-{hi}"


def _etiquetas_tramo(h: pd.Series, tramos) -> pd.Series:
    etiquetas = pd.Series([None] * len(h), index=h.index, dtype=object)
    for lo, hi in tramos:
        etiquetas[(h >= lo) & (h <= hi)] = nombre_tramo(lo, hi)
    if etiquetas.isna().any():
        raise ValueError(f"hay horizontes h fuera de los tramos {list(map(list, tramos))}")
    return etiquetas


def _como_suma(serie: pd.Series) -> dict:
    out = {}
    for interna, nombre in NOMBRES_SUMA.items():
        if interna in serie.index:
            out[nombre] = int(serie[interna]) if nombre in ENTERAS else float(serie[interna])
    return out


def resumir(ev: Evaluacion, tramos) -> Resultado:
    """Totales, por tramo de h (columna h, no la fecha), por origen, por ruta y por corredor."""
    R, C = ev.filas_ruta, ev.filas_corredor
    R = R.assign(tramo=_etiquetas_tramo(R["h"], tramos))
    C = C.assign(tramo=_etiquetas_tramo(C["h"], tramos))
    nombres = [nombre_tramo(lo, hi) for lo, hi in tramos]
    origenes = sorted(R["origen"].unique())
    # una sola pasada por (origen, tramo); todo lo demás son sumas de esta tabla
    ot = (R.groupby(["origen", "tramo"])[list(COLUMNAS_R)].sum()
          .join(C.groupby(["origen", "tramo"])[list(COLUMNAS_C)].sum(), how="outer")
          .reindex(pd.MultiIndex.from_product([origenes, nombres], names=["origen", "tramo"]), fill_value=0.0).fillna(0.0))
    total = _como_suma(ot.sum())
    por_tramo = {t: _como_suma(ot.xs(t, level="tramo").sum()) for t in nombres}
    filas = []
    for o in origenes:
        fila = {"origen": o, **_como_suma(ot.loc[o].sum())}
        for t in nombres:
            s = _como_suma(ot.loc[(o, t)])
            fila.update({f"tramo_{t}_{m}": s[m] for m in METRICAS_TRAMO})
        filas.append(fila)
    por_ruta = R.groupby("ruta_id").agg(corredor=("corredor", "first"), rho_r=("rho_r", "first"), pasajeros_origen_real=("fy", "sum"),
                                        sin_atender_B=("sin_B", "sum"), sin_atender_A=("sin_A", "sum"))
    por_corredor = C.groupby("corredor").agg(sobrantes=("sobrantes", "sum"), faltantes=("faltantes", "sum"),
                                             vehiculos_dia_plan=("veh_plan", "sum"), vehiculos_dia_necesarios=("veh_nec", "sum"))
    return Resultado(total, por_tramo, len(origenes), pd.DataFrame(filas), por_ruta, por_corredor, ev.recortes)


def _media_dicts(dicts: list[dict]) -> dict:
    return {k: float(sum(d[k] for d in dicts) / len(dicts)) for k in dicts[0]}


def promediar(resultados: list[Resultado]) -> Resultado:
    """Promedio de varias semillas: totales, tramos, tablas por origen, ruta y corredor, y recortes."""
    n = len(resultados)
    primero = resultados[0]
    por_origen = pd.concat([r.por_origen for r in resultados]).groupby("origen", sort=True, as_index=False).mean()
    por_ruta = pd.concat([r.por_ruta.drop(columns="corredor") for r in resultados]).groupby(level=0, sort=True).mean()
    por_ruta.insert(0, "corredor", primero.por_ruta["corredor"])
    por_corredor = pd.concat([r.por_corredor for r in resultados]).groupby(level=0, sort=True).mean()
    return Resultado(_media_dicts([r.total for r in resultados]),
                     {t: _media_dicts([r.tramos[t] for r in resultados]) for t in primero.tramos},
                     primero.n_planes, por_origen, por_ruta, por_corredor, float(np.mean([r.recortes for r in resultados])))


# --------------------------------------------------------------------------------------------- costo, cruces, frontera

class Punto(NamedTuple):
    """Una opción de pronóstico en el plano del costo: vehículos-día sobrantes y pasajeros sin atender (B)."""
    sobrantes: float
    sin_atender_B: float


def costo(r, sin_atender: float, sobrantes: float):
    """costo(r) = r · sin atender B + sobrantes (vehículos-día). Los faltantes NO entran. `r` puede ser un arreglo."""
    return r * sin_atender + sobrantes


def costo_de(r, punto) -> float:
    """Costo de un `Punto` (o de una tupla (sobrantes, sin atender B)) en `r`."""
    p = Punto(*punto)
    return costo(r, p.sin_atender_B, p.sobrantes)


def punto_de(res: Resultado) -> Punto:
    return Punto(float(res.total["sobrantes"]), float(res.total["sin_atender_B"]))


def costo_resultado(r, res: Resultado) -> float:
    """Costo de un `Resultado` (totales de los 40 planes) en `r`: el único helper que lo calcula."""
    return costo_de(r, punto_de(res))


def cruce(a, b, nombre_a: str = "a", nombre_b: str = "b") -> dict:
    """Cruce exacto de costo_a(r) = sobr_a + r·sin_a con costo_b(r) = sobr_b + r·sin_b; a y b son `Punto` (o tuplas
    (sobrantes, sin atender)). Si una opción domina (≤ en ambas y < en alguna) no hay cruce; un empate exacto se declara."""
    a, b = Punto(*a), Punto(*b)
    menos_sobrantes = nombre_a if a.sobrantes < b.sobrantes else nombre_b if b.sobrantes < a.sobrantes else None
    menos_sin = nombre_a if a.sin_atender_B < b.sin_atender_B else nombre_b if b.sin_atender_B < a.sin_atender_B else None
    base = {"opcion_menos_sobrantes": menos_sobrantes, "opcion_menos_sin_atender": menos_sin}
    if a == b:
        return {"relacion": "empate", "r_estrella": None, "domina": None, **base}
    if a.sobrantes <= b.sobrantes and a.sin_atender_B <= b.sin_atender_B:
        return {"relacion": "domina", "r_estrella": None, "domina": nombre_a, **base}
    if b.sobrantes <= a.sobrantes and b.sin_atender_B <= a.sin_atender_B:
        return {"relacion": "domina", "r_estrella": None, "domina": nombre_b, **base}
    # órdenes estrictamente opuestos: el cruce existe; `menor` es el de menos sobrantes
    menor, mayor = (a, b) if a.sobrantes < b.sobrantes else (b, a)
    r = (mayor.sobrantes - menor.sobrantes) / (menor.sin_atender_B - mayor.sin_atender_B)
    return {"relacion": "cruce", "r_estrella": float(r), "domina": None, **base}


def envolvente(puntos: dict[str, Punto]) -> list[dict]:
    """Opciones óptimas al crecer r (envolvente inferior de las rectas sobr + r·sin), con r → 0⁺ empezando por la de menos
    sobrantes (y, a igual sobrantes, la de menos sin atender). Cada tramo: {opcion, desde_r, hasta_r, empates}; `hasta_r` es None en
    el último y `empates` lista las opciones idénticas (mismos sobrantes y sin atender) a la elegida."""
    unicos: dict[Punto, list[str]] = {}
    for nombre, p in puntos.items():
        q = Punto(float(p[0]), float(p[1]))
        unicos.setdefault(q, []).append(nombre)
    actual = min(unicos, key=lambda p: (p.sobrantes, p.sin_atender_B))
    desde = 0.0
    out = []
    while True:
        candidatos = [((p.sobrantes - actual.sobrantes) / (actual.sin_atender_B - p.sin_atender_B), p.sin_atender_B, p)
                      for p in unicos if p.sin_atender_B < actual.sin_atender_B]
        nombres = unicos[actual]
        if not candidatos:
            out.append({"opcion": nombres[0], "desde_r": desde, "hasta_r": None, "empates": nombres[1:]})
            return out
        r, _, siguiente = min(candidatos, key=lambda c: (c[0], c[1]))
        out.append({"opcion": nombres[0], "desde_r": desde, "hasta_r": float(r), "empates": nombres[1:]})
        actual, desde = siguiente, float(r)


def frontera_ordenada(puntos: dict[str, Punto]) -> list[tuple[float, float]]:
    """Puntos (sobrantes, sin atender) por sobrantes crecientes; con el mismo x queda el de menor y."""
    mejor: dict[float, float] = {}
    for x, y in puntos.values():
        mejor[float(x)] = min(float(y), mejor.get(float(x), float("inf")))
    return sorted(mejor.items())


def interpolar(frontera: list[tuple[float, float]], x: float) -> float | None:
    """Interpolación lineal de la frontera en x; None fuera de su rango (no se extrapola)."""
    if not frontera or x < frontera[0][0] or x > frontera[-1][0]:
        return None
    for (x0, y0), (x1, y1) in zip(frontera, frontera[1:], strict=False):
        if x0 <= x <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return frontera[0][1]    # una sola abscisa


def por_debajo(frontera: list[tuple[float, float]], puntos: list) -> tuple[int, int]:
    """(puntos dentro del rango de la frontera, de ellos cuántos quedan estrictamente por debajo)."""
    dentro = debajo = 0
    for q in puntos:
        p = Punto(*q)
        yi = interpolar(frontera, p.sobrantes)
        if yi is None:
            continue
        dentro += 1
        debajo += int(p.sin_atender_B < yi)
    return dentro, debajo


def comparar_con_referencia(puntos_red: list[dict], puntos_ref: dict, r: float) -> dict:
    """En cuántas semillas la red cuesta ESTRICTAMENTE menos que la referencia en `r`: (i) con la misma opción en ambas y
    (ii) cada una con su opción de menor costo en la prueba (optimista: la prueba elige y mide)."""
    misma = {o: int(sum(costo_de(r, red[o]) < costo_de(r, ref) for red in puntos_red)) for o, ref in puntos_ref.items()}
    mejor_ref = min(puntos_ref, key=lambda o: costo_de(r, puntos_ref[o]))
    c_ref = costo_de(r, puntos_ref[mejor_ref])
    n_menor = sum(min(costo_de(r, p) for p in red.values()) < c_ref for red in puntos_red)
    return {"r": float(r), "n_semillas": len(puntos_red), "misma_opcion": misma,
            "mejor_opcion_de_cada_una": {"n_menor": int(n_menor), "opcion_referencia": mejor_ref, "optimista": True}}


def estadisticos(valores) -> dict:
    """media, desviación muestral (ddof = 1; None con un solo valor), mejor (mínimo) y peor (máximo)."""
    v = np.asarray(list(valores), dtype=float)
    return {"media": float(v.mean()), "desviacion": float(v.std(ddof=1)) if len(v) > 1 else None,
            "mejor": float(v.min()), "peor": float(v.max())}


def opcion_cobertura_mas_cercana(coberturas: dict[str, float], objetivo: float) -> str:
    """Opción con la cobertura más cercana a `objetivo` (a igual distancia, la primera)."""
    return min(coberturas, key=lambda o: abs(coberturas[o] - objetivo))


# ---------------------------------------------------------------------------------------------------------- salidas

def _fila_metricas(res: Resultado, ambito: str) -> dict:
    if ambito == "total":
        return dict(res.total)
    if ambito == "promedio_por_plan":
        return {k: v / res.n_planes for k, v in res.total.items()}
    return dict(res.tramos[ambito.removeprefix("tramo_")])


def _ambitos(res: Resultado) -> list[str]:
    return [*AMBITOS, *(f"tramo_{t}" for t in res.tramos)]


def _tabla(modelos: list[str], roles: dict, series: dict, opciones: list[str]) -> pd.DataFrame:
    filas = []
    for m in modelos:
        for fuente, por_opcion in series[m].items():
            for o in opciones:
                res = por_opcion[o]
                for ambito in _ambitos(res):
                    filas.append({"modelo": m, "rol": roles[m], "fuente": fuente, "opcion": o, "ambito": ambito,
                                  "n_planes": res.n_planes, **_fila_metricas(res, ambito)})
    return pd.DataFrame(filas)


def _por_origen(modelos: list[str], series: dict, opciones: list[str]) -> pd.DataFrame:
    partes = []
    for m in modelos:
        for fuente, por_opcion in series[m].items():
            for o in opciones:
                d = por_opcion[o].por_origen.copy()
                d.insert(0, "opcion", o)
                d.insert(0, "fuente", fuente)
                d.insert(0, "modelo", m)
                partes.append(d)
    return pd.concat(partes, ignore_index=True)


def _por_ruta(modelos: list[str], series: dict, opciones: list[str]) -> pd.DataFrame:
    filas = []
    for m in modelos:
        for fuente, por_opcion in series[m].items():
            for o in opciones:
                res = por_opcion[o]
                clave = {"modelo": m, "fuente": fuente, "opcion": o}
                for ruta, f in res.por_ruta.iterrows():
                    filas.append({**clave, "unidad": "ruta", "ruta_id": ruta, **f.to_dict()})
                for corredor, f in res.por_corredor.iterrows():
                    filas.append({**clave, "unidad": "corredor", "corredor": corredor, **f.to_dict()})
    columnas = ["modelo", "fuente", "opcion", "unidad", "ruta_id", "corredor", "rho_r", "pasajeros_origen_real", "sin_atender_B",
                "sin_atender_A", "sobrantes", "faltantes", "vehiculos_dia_plan", "vehiculos_dia_necesarios"]
    return pd.DataFrame(filas)[columnas]


def _curva(modelos: list[str], series: dict, opciones: list[str], rejilla: np.ndarray) -> pd.DataFrame:
    partes = []
    for m in modelos:
        for fuente, por_opcion in series[m].items():
            costos = np.vstack([costo_resultado(rejilla, por_opcion[o]) for o in opciones])
            minimo = np.argmin(costos, axis=0)
            for i, o in enumerate(opciones):
                tot = por_opcion[o].total
                partes.append(pd.DataFrame({
                    "modelo": m, "fuente": fuente, "opcion": o, "r": rejilla, "costo_sin_atender": rejilla * tot["sin_atender_B"],
                    "sobrantes": tot["sobrantes"], "costo": costos[i], "es_minimo": minimo == i}))
    return pd.concat(partes, ignore_index=True)


def _semillas_csv(redes: list[str], semillas: dict, opciones: list[str], r_def: float) -> pd.DataFrame:
    filas = []
    for red in redes:
        for k, por_opcion in enumerate(semillas[red]):
            for o in opciones:
                res = por_opcion[o]
                fila = {"modelo": red, "run_id": k, "opcion": o, "n_planes": res.n_planes, "recortes": res.recortes,
                        **res.total, "costo_r_defecto": costo_resultado(r_def, res)}
                for t, valores in res.tramos.items():
                    fila.update({f"tramo_{t}_{m}": valores[m] for m in METRICAS_TRAMO})
                filas.append(fila)
    return pd.DataFrame(filas)


def _huellas(cfg: dict, cfg_op: dict, modelos: list[str], redes: list[str], n: int) -> dict:
    datos = cfg["datos"]
    d = cfg_op["datos"]
    return {
        "operacion_yaml": sha256_archivo(datos["operacion"]),
        "evaluacion_yaml": sha256_archivo(datos["evaluacion"]),
        "mejor_red_json": sha256_archivo(datos["mejor_red"]),
        "summary_json": sha256_archivo(datos["summary"]),
        "presupuesto_json": sha256_archivo(datos["presupuesto"]),
        "calibracion": {"detalle": sha256_archivo(d["detalle"]), "diaria": sha256_archivo(d["diaria"]),
                        "rutas": sha256_archivo(d["rutas"])},
        "pred_test": {m: sha256_archivo(str(datos["pred_test"]).format(modelo=m)) for m in modelos},
        "pred_semilla": {red: {str(k): sha256_archivo(str(datos["pred_semilla"]).format(modelo=red, run_id=k)) for k in range(n)}
                         for red in redes},
    }


def _tabla_g9(modelos: list[str], redes: list[str], summary: dict, presupuesto: dict) -> dict:
    """G9: lo que cuesta ELEGIR la red (búsqueda) frente a MANTENERLA (un entrenamiento) y tenerla (parámetros)."""
    out = {}
    for m in modelos:
        s = summary["modelos"][m]
        mase = {"media": s["TODAS"]["mase"]["media"], "desviacion": s["TODAS"]["mase"]["desviacion"]}
        if m in redes:
            out[m] = {"n_parametros": s["n_parametros"], "n_configuraciones_busqueda": s["n_configuraciones_busqueda"],
                      "n_entrenamientos_busqueda": s["n_entrenamientos_busqueda"], "tiempo_busqueda_s": s["tiempo_busqueda_s"],
                      "tiempo_un_entrenamiento_s": s["tiempo_total_s"] / s["n_validas"], "tiempo_total_semillas_s": s["tiempo_total_s"],
                      "n_semillas_validas": s["n_validas"], "mase": mase,
                      "nota": "tiempo_un_entrenamiento_s = tiempo_total_s / n_validas de summary.json (curva + red final + "
                              "pronósticos + métricas de una semilla); tiempo_busqueda_s es la búsqueda de AN-4"}
        else:
            p = presupuesto["modelos"][m]
            out[m] = {"n_parametros": p["n_parametros"], "n_configuraciones_busqueda": p["n_configuraciones_busqueda"],
                      "tiempo_total_s": p["tiempo_total_s"], "mase": mase,
                      "nota": "referencia: un solo ajuste, sin búsqueda ni selección en validación (presupuesto.json)"}
    return out


def _sin_registro(diaria_ruta: str, pred: pd.DataFrame) -> dict:
    d = pd.read_parquet(diaria_ruta)
    d["fecha"] = pd.to_datetime(d["fecha"])
    marcados = d.loc[d["sin_registro"], ["ruta_id", "fecha"]].assign(sin_registro=True)
    m = pred[["ruta_id", "fecha"]].merge(marcados, on=["ruta_id", "fecha"], how="left")
    dias = m.loc[m["sin_registro"].notna(), ["ruta_id", "fecha"]].drop_duplicates()
    return {"dias_ruta_sin_registro": int(len(dias)), "celdas_origen_ruta_dia": int(m["sin_registro"].notna().sum()),
            "nota": "días (ruta, fecha) de la prueba marcados sin_registro en demanda_diaria.parquet; su y vale 0 pero no es demanda"}


def _por_fuente(modelos, series, opciones, funcion) -> dict:
    return {m: {f: {o: funcion(por_opcion[o]) for o in opciones} for f, por_opcion in series[m].items()} for m in modelos}


def _imprimir(resumen: dict, tiempo: float) -> None:
    ref, mejor = resumen["referencia_principal"], resumen["mejor_red"]
    n = resumen["n_semillas"]
    print(f"\nPlanes: {resumen['n_planes']} (último origen {resumen['ultimo_origen']}); r por defecto = "
          f"{resumen['r_defecto']['valor']:g} (supuesto, sin cifra oficial)")
    print(f"{'modelo':<24}{'fuente':<14}{'opción':<8}{'sin atender B':>15}{'sobrantes':>11}{'faltantes':>11}")
    for m, fuente in ((ref, "determinista"), (mejor, "semilla_0"), (mejor, f"media_{n}")):
        for o in (resumen["opcion_punto"], resumen["opcion_alta"]):
            t = resumen["totales"][m][fuente][o]["total"]
            print(f"{m:<24}{fuente:<14}{o:<8}{t['sin_atender_B']:>15.1f}{t['sobrantes']:>11.1f}{t['faltantes']:>11.1f}")
    clave = f"punto_a_{resumen['opcion_alta']}"
    for m, fuente in ((ref, "determinista"), (mejor, "semilla_0"), (mejor, f"media_{n}")):
        c = resumen["cruces"][m][fuente][clave]
        print(f"r* {clave} de {m} ({fuente}): {c['r_estrella']}  [{c['relacion']}"
              + (f", domina {c['domina']}" if c["domina"] else "") + "]")
    print(f"Tiempo total: {tiempo:.1f} s")


# ------------------------------------------------------------------------------------------------------ entradas

@dataclass
class Entradas:
    """Todo lo que se lee y se valida antes de calcular (nada se calcula con una entrada sin validar)."""
    cfg: dict
    cfg_op: dict
    summary: dict
    presupuesto: dict
    opciones: list[str]
    o_punto: str
    o_alta: str
    referencia: str
    otras_refs: list[str]
    redes: list[str]          # en el orden de la config
    redes_orden: list[str]    # la mejor red primero (orden de cálculo y de las salidas por red)
    mejor: str
    modelos: list[str]
    roles: dict[str, str]
    n: int
    run_app: int
    fuente_app: str
    fuente_media: str
    tramos: list[tuple[int, int]]
    origenes: list[str]
    params: dict
    r_def: float
    rejilla: np.ndarray
    preds: dict[str, pd.DataFrame]
    necesidad: dict[str, Necesidad]


@dataclass
class Series:
    series: dict[str, dict[str, dict[str, Resultado]]]   # modelo → fuente → opción → Resultado
    semillas: dict[str, list[dict[str, Resultado]]]      # red → una por run_id → opción → Resultado


def _leer_opciones(cfg: dict) -> tuple[list[str], str, str]:
    opciones = list(cfg["opciones"])
    o_punto, o_alta = cfg["opcion_punto"], cfg["opcion_alta"]
    if o_punto not in opciones or o_alta not in opciones:
        raise ValueError(f"opcion_punto ({o_punto}) y opcion_alta ({o_alta}) deben estar en opciones {opciones}")
    return opciones, o_punto, o_alta


def _leer_modelos(cfg: dict) -> tuple[str, list[str], list[str], str, list[str], dict[str, str]]:
    """(referencia, otras referencias, redes de la config, mejor red, todos los modelos con la mejor primero entre las redes,
    roles)."""
    mod = cfg["modelos"]
    redes = list(mod["redes"])
    mejor = leer_mejor_red(cfg["datos"]["mejor_red"])
    if mejor not in redes:
        raise ValueError(f"la mejor red de mejor_red.json ({mejor}) no está en modelos.redes {redes}")
    referencia, otras = mod["referencia_principal"], list(mod["otras_referencias"])
    otras_redes = [r for r in redes if r != mejor]
    roles = {referencia: "referencia_principal", **{m: "otra_referencia" for m in otras}, mejor: "mejor_red",
             **{r: "otra_red" for r in otras_redes}}
    return referencia, otras, redes, mejor, [referencia, *otras, mejor, *otras_redes], roles


def _leer_semillas(cfg: dict, summary: dict) -> tuple[int, int]:
    n = int(cfg["semillas"]["n"] if cfg["semillas"]["n"] is not None else summary["n_semillas"])
    run_app = int(cfg["semillas"]["run_id_app"])
    if not 0 <= run_app < n:
        raise ValueError(f"semillas.run_id_app = {run_app} debe estar en 0 … {n - 1}")
    return n, run_app


def _leer_predicciones(cfg: dict, modelos: list[str], opciones: list[str], referencia: str,
                       prueba: dict) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Pronósticos de la prueba de cada modelo (misma y) y los orígenes, que deben ser los de la partición."""
    datos = cfg["datos"]
    preds = {m: normalizar_pred(pd.read_parquet(str(datos["pred_test"]).format(modelo=m)), opciones) for m in modelos}
    verificar_y_comun(preds)
    origenes = sorted(preds[referencia]["origen"].unique())
    if len(origenes) != prueba["n_origenes"]:
        raise ValueError(f"los pronósticos tienen {len(origenes)} orígenes y la partición ({datos['evaluacion']}) pide "
                         f"{prueba['n_origenes']}")
    if origenes[-1] != str(prueba["ultimo_origen"]):
        raise ValueError(f"el último origen de los pronósticos es {origenes[-1]} y el de la partición {prueba['ultimo_origen']}")
    return preds, origenes


def cargar_entradas(cfg: dict) -> Entradas:
    """Lee y valida todas las entradas: configs, summary, presupuesto, mejor red, parámetros de operación y pronósticos."""
    datos = cfg["datos"]
    cfg_op, cfg_ev = load_config(datos["operacion"]), load_config(datos["evaluacion"])
    summary, presupuesto = load_json(datos["summary"]), load_json(datos["presupuesto"])
    opciones, o_punto, o_alta = _leer_opciones(cfg)
    referencia, otras, redes, mejor, modelos, roles = _leer_modelos(cfg)
    n, run_app = _leer_semillas(cfg, summary)
    params = parametros_operacion(cfg_op)
    preds, origenes = _leer_predicciones(cfg, modelos, opciones, referencia, cfg_ev["particion"]["prueba"])
    return Entradas(
        cfg=cfg, cfg_op=cfg_op, summary=summary, presupuesto=presupuesto, opciones=opciones, o_punto=o_punto, o_alta=o_alta,
        referencia=referencia, otras_refs=otras, redes=redes, redes_orden=[mejor, *[r for r in redes if r != mejor]], mejor=mejor, modelos=modelos, roles=roles, n=n, run_app=run_app,
        fuente_app=f"semilla_{run_app}", fuente_media=f"media_{n}", tramos=[tuple(t) for t in cfg_ev["horizontes"]["tramos"]],
        origenes=origenes, params=params, r_def=r_defecto(params["globales"]), rejilla=rejilla_r(cfg["costo"]), preds=preds,
        necesidad=calcular_necesidad(preds[referencia], params))


# ------------------------------------------------------------------------------------------------------- series

def _evaluar_todo(e: Entradas, pred: pd.DataFrame) -> dict[str, Resultado]:
    return {o: resumir(evaluar_opcion(pred, o, e.params, e.necesidad), e.tramos) for o in e.opciones}


def _evaluar_semillas(e: Entradas, red: str) -> list[dict[str, Resultado]]:
    """Una evaluación por run_id con SU archivo; la semilla de la app debe ser idéntica a pred_test_<red>."""
    lista = []
    for k in range(e.n):
        pred = normalizar_pred(pd.read_parquet(str(e.cfg["datos"]["pred_semilla"]).format(modelo=red, run_id=k)), e.opciones)
        verificar_y_comun({e.referencia: e.preds[e.referencia], f"{red}_semilla_{k}": pred})
        if k == e.run_app:
            verificar_semilla(e.preds[red], pred, red)
        lista.append(_evaluar_todo(e, pred))
    return lista


def calcular_series(e: Entradas, inicio: float) -> Series:
    """Resultados de cada modelo: determinista (referencias) o semilla de la app y media de las semillas (redes)."""
    series: dict[str, dict[str, dict[str, Resultado]]] = {}
    semillas: dict[str, list[dict[str, Resultado]]] = {}
    for m in [e.referencia, *e.otras_refs]:
        series[m] = {"determinista": _evaluar_todo(e, e.preds[m])}
        print(f"{m}: listo ({time.perf_counter() - inicio:.0f} s)", flush=True)
    for red in e.redes_orden:
        lista = _evaluar_semillas(e, red)
        semillas[red] = lista
        series[red] = {e.fuente_app: lista[e.run_app],
                       e.fuente_media: {o: promediar([s[o] for s in lista]) for o in e.opciones}}
        print(f"{red}: {e.n} semillas listas ({time.perf_counter() - inicio:.0f} s)", flush=True)
    return Series(series, semillas)


def puntos_de(s: Series) -> dict[str, dict[str, dict[str, Punto]]]:
    """modelo → fuente → opción → `Punto`."""
    return {m: {f: {o: punto_de(res) for o, res in po.items()} for f, po in por_fuente.items()}
            for m, por_fuente in s.series.items()}


def calcular_cruces(e: Entradas, puntos: dict) -> dict:
    """r* punto → opción alta y envolvente de cada modelo y fuente."""
    clave = f"{e.o_punto}_a_{e.o_alta}"
    return {m: {f: {clave: cruce(pts[e.o_punto], pts[e.o_alta], e.o_punto, e.o_alta), "envolvente": envolvente(pts)}
                for f, pts in por_fuente.items()} for m, por_fuente in puntos.items()}


# ----------------------------------------------------------------------------------------- comparación de las redes

def _estadisticas_semillas(e: Entradas, lista: list[dict[str, Resultado]]) -> dict:
    def valor(res: Resultado, metrica: str) -> float:
        return costo_resultado(e.r_def, res) if metrica == "costo_r_defecto" else res.total[metrica]

    return {o: {m: estadisticos([valor(s[o], m) for s in lista]) for m in METRICAS_SEMILLA} for o in e.opciones}


def _r_estrella_semillas(e: Entradas, lista: list[dict[str, Resultado]]) -> dict:
    cr = [cruce(punto_de(s[e.o_punto]), punto_de(s[e.o_alta]), e.o_punto, e.o_alta) for s in lista]
    validos = [c["r_estrella"] for c in cr if c["r_estrella"] is not None]
    return {"n_semillas": e.n, "n_con_cruce": len(validos), "n_sin_cruce": e.n - len(validos),
            "relaciones": {k: sum(c["relacion"] == k for c in cr) for k in ("cruce", "domina", "empate")},
            "media": float(np.mean(validos)) if validos else None,
            "desviacion": float(np.std(validos, ddof=1)) if len(validos) > 1 else None,
            "valores": [c["r_estrella"] for c in cr]}


def _valores_r(e: Entradas, r_ref: float | None) -> list[tuple[str, float]]:
    """r de comparación: el r* de la regresión (si existe) y los de la config."""
    return ([("r_estrella_regresion", r_ref)] if r_ref is not None else []) + \
        [(f"r_{r:g}", float(r)) for r in e.cfg["costo"]["r_comparacion"]]


def _comparar_costos(e: Entradas, pts_semillas: list[dict], ref_pts: dict, r_ref: float | None) -> dict:
    out = {k: comparar_con_referencia(pts_semillas, ref_pts, r) for k, r in _valores_r(e, r_ref)}
    if r_ref is None:
        out["r_estrella_regresion"] = None
    return out


def _igual_sobrantes(e: Entradas, puntos_red: dict, pts_semillas: list[dict], frontera_ref: list) -> dict:
    """Comparación a igual sobrantes con la frontera de la referencia (interpolación lineal descriptiva)."""
    por_semilla = {}
    for o in e.opciones:
        dentro, debajo = por_debajo(frontera_ref, [p[o] for p in pts_semillas])
        por_semilla[o] = {"n_semillas": e.n, "n_dentro_de_rango": dentro, "n_por_debajo": debajo}
    puntos = {}
    for f in (e.fuente_app, e.fuente_media):
        puntos[f] = {}
        for o in e.opciones:
            p = puntos_red[f][o]
            yi = interpolar(frontera_ref, p.sobrantes)
            puntos[f][o] = {"sobrantes": p.sobrantes, "sin_atender_B_red": p.sin_atender_B,
                            "sin_atender_B_referencia_interpolada": yi,
                            "diferencia": None if yi is None else p.sin_atender_B - yi}
    nota = (f"interpolación lineal descriptiva de la frontera de {e.referencia} (determinista) en los sobrantes de cada punto "
            "de la red; fuera del rango de la frontera no se extrapola (null). Diferencia < 0: la red deja menos "
            "pasajeros sin atender con los mismos sobrantes. No es un modelo ni una garantía.")
    return {"nota": nota, "referencia": e.referencia, "puntos": puntos, "semillas": por_semilla}


def _cobertura_mas_cercana(e: Entradas, red: str, puntos_red: dict, ref_pts: dict, r_ref: float | None) -> dict:
    """Red P90 frente a la opción de la referencia con la cobertura más cercana (cobertura leída de summary.json)."""
    cov_ref = {o: e.summary["modelos"][e.referencia]["TODAS"][f"cobertura_{o}"]["media"] for o in e.opciones if o != "punto"}
    cob_red = e.summary["modelos"][red]["TODAS"][f"cobertura_{e.o_alta}"]["media"]
    o_cerca = opcion_cobertura_mas_cercana(cov_ref, cob_red)
    fuentes = (e.fuente_app, e.fuente_media)
    ref = ref_pts[o_cerca]
    costos = {k: {"r": r, **{f: {"red": costo_de(r, puntos_red[f][e.o_alta]), "referencia": costo_de(r, ref)} for f in fuentes}}
              for k, r in _valores_r(e, r_ref)}
    puntos = {f: {"red": puntos_red[f][e.o_alta]._asdict(), "referencia": ref._asdict(),
                  "diferencia_sobrantes": puntos_red[f][e.o_alta].sobrantes - ref.sobrantes,
                  "diferencia_sin_atender_B": puntos_red[f][e.o_alta].sin_atender_B - ref.sin_atender_B} for f in fuentes}
    return {f"cobertura_red_{e.o_alta}": cob_red, "opcion_referencia": o_cerca, "cobertura_referencia": cov_ref[o_cerca],
            "coberturas_referencia": cov_ref, "fuente_cobertura": "summary.json, TODAS, media de las semillas (no recalculada)",
            "puntos": puntos, "costos": costos}


def comparar_redes(e: Entradas, s: Series, puntos: dict, cruces: dict) -> dict:
    """Semillas de cada red frente a la referencia principal: estadísticos, r*, costo, frontera y cobertura."""
    ref_pts = puntos[e.referencia]["determinista"]
    r_ref = cruces[e.referencia]["determinista"][f"{e.o_punto}_a_{e.o_alta}"]["r_estrella"]
    frontera_ref = frontera_ordenada(ref_pts)
    out = {"semillas": {}, "comparacion_con_referencia": {}, "comparacion_igual_sobrantes": {},
           "comparacion_cobertura_mas_cercana": {}}
    for red, lista in s.semillas.items():
        pts_semillas = [{o: punto_de(res[o]) for o in e.opciones} for res in lista]
        out["semillas"][red] = {"n_semillas": e.n, "opciones": _estadisticas_semillas(e, lista),
                                f"r_estrella_{e.o_punto}_{e.o_alta}": _r_estrella_semillas(e, lista)}
        out["comparacion_con_referencia"][red] = _comparar_costos(e, pts_semillas, ref_pts, r_ref)
        out["comparacion_igual_sobrantes"][red] = _igual_sobrantes(e, puntos[red], pts_semillas, frontera_ref)
        out["comparacion_cobertura_mas_cercana"][red] = _cobertura_mas_cercana(e, red, puntos[red], ref_pts, r_ref)
    return out


# ------------------------------------------------------------------------------------------------------- resumen

def _cabecera(e: Entradas) -> dict:
    return {
        "version": 1, "definiciones": DEFINICIONES, "mejor_red": e.mejor, "referencia_principal": e.referencia, "roles": e.roles,
        "modelos": e.modelos, "opciones": e.opciones, "opcion_punto": e.o_punto, "opcion_alta": e.o_alta, "n_semillas": e.n,
        "fuentes": {"app": e.fuente_app, "media": e.fuente_media, "referencias": "determinista"},
        "origenes": e.origenes, "ultimo_origen": e.origenes[-1], "n_planes": len(e.origenes),
        "tramos": [nombre_tramo(*t) for t in e.tramos],
        "r_defecto": {"valor": e.r_def, "nota": "supuesto, sin cifra oficial: costo_pasajero_sin_atender / costo_vehiculo_dia_sobrante "
                                                "de operacion.yaml (TODO(dato-faltante): costos reales)"},
        "rejilla_r": {"r_min": float(e.rejilla[0]), "r_max": float(e.rejilla[-1]), "n_puntos": int(len(e.rejilla))},
    }


def _recortes(e: Entradas, s: Series) -> dict:
    out = {}
    for m in e.modelos:
        out[m] = {}
        for o in e.opciones:
            por_fuente = {f: s.series[m][f][o].recortes for f in s.series[m]}
            if m in s.semillas:
                por_fuente[f"maximo_{e.n}_semillas"] = max(x[o].recortes for x in s.semillas[m])
            out[m][o] = por_fuente
    return out


def _fila_ultimo(e: Entradas, res: Resultado) -> dict:
    fila = res.por_origen.set_index("origen").loc[e.origenes[-1]]
    return {m: (int(fila[m]) if m in ENTERAS and float(fila[m]).is_integer() else float(fila[m])) for m in METRICAS}


def armar_resumen(e: Entradas, s: Series, puntos: dict, cruces: dict, comparaciones: dict) -> dict:
    """`resumen.json`: todo lo calculado más las huellas; sin tiempos ni fechas (determinista)."""
    totales = {m: {f: {o: {"total": res.total, "promedio_por_plan": _fila_metricas(res, "promedio_por_plan"),
                           "tramos": res.tramos, "recortes": res.recortes} for o, res in po.items()}
                   for f, po in s.series[m].items()} for m in e.modelos}
    frontera = {m: {f: {o: {"sobrantes": p.sobrantes, "sin_atender_B": p.sin_atender_B} for o, p in pts.items()}
                    for f, pts in por_f.items()} for m, por_f in puntos.items()}
    return {
        **_cabecera(e),
        "necesidad": {k: s.series[e.referencia]["determinista"][e.o_punto].total[k]
                      for k in ("vehiculos_dia_necesarios", "pasajeros_origen_real", "demanda_real")},
        "totales": totales, "recortes": _recortes(e, s), "cruces": cruces, "frontera": frontera, **comparaciones,
        "ultimo_origen_plan": _por_fuente(e.modelos, s.series, e.opciones, lambda res: _fila_ultimo(e, res)),
        "sin_registro_prueba": _sin_registro(e.cfg_op["datos"]["diaria"], e.preds[e.referencia]),
        "g9": _tabla_g9(e.modelos, e.redes, e.summary, e.presupuesto),
        "huellas": _huellas(e.cfg, e.cfg_op, e.modelos, e.redes, e.n),
    }


def escribir_salidas(e: Entradas, s: Series, resumen: dict, carpeta: Path) -> None:
    """Los seis archivos de `valor_pronostico/` (la carpeta ya está validada)."""
    carpeta.mkdir(parents=True, exist_ok=True)
    _tabla(e.modelos, e.roles, s.series, e.opciones).to_csv(carpeta / "tabla.csv", index=False)
    _por_origen(e.modelos, s.series, e.opciones).to_csv(carpeta / "por_origen.csv", index=False)
    _por_ruta(e.modelos, s.series, e.opciones).to_csv(carpeta / "por_ruta.csv", index=False)
    _curva(e.modelos, s.series, e.opciones, e.rejilla).to_csv(carpeta / "curva_costo.csv", index=False)
    _semillas_csv(list(s.semillas), s.semillas, e.opciones, e.r_def).to_csv(carpeta / "semillas.csv", index=False)
    save_json(carpeta / "resumen.json", resumen)


# -------------------------------------------------------------------------------------------------------------- main

def main(cfg: dict) -> int:
    """Calcula plan y necesidad con los pronósticos de AN-5 y escribe las salidas en `salida.carpeta` (solo `valor_pronostico/`)."""
    inicio = time.perf_counter()
    carpeta = Path(cfg["salida"]["carpeta"])
    validar_carpeta_salida(carpeta)
    e = cargar_entradas(cfg)
    s = calcular_series(e, inicio)
    puntos = puntos_de(s)
    cruces = calcular_cruces(e, puntos)
    comparaciones = comparar_redes(e, s, puntos, cruces)
    resumen = armar_resumen(e, s, puntos, cruces, comparaciones)
    escribir_salidas(e, s, resumen, carpeta)
    _imprimir(resumen, time.perf_counter() - inicio)
    print(f"Escrito en {carpeta.as_posix()}")
    return 0


def _cli(argv: list[str] | None = None) -> int:
    """`--config` y `--set clave.subclave=valor` (repetible); imprime la config resuelta como los demás módulos."""
    ap = argparse.ArgumentParser(description="M1: valor del pronóstico (AN-7)")
    ap.add_argument("--config", required=True)
    ap.add_argument("--set", dest="overrides", action="append", default=[], metavar="CLAVE.SUBCLAVE=VALOR")
    a = ap.parse_args(argv)
    cfg = apply_overrides(load_config(a.config), a.overrides)
    print(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True, explicit_start=True, explicit_end=True), end="")
    return main(cfg)


if __name__ == "__main__":
    raise SystemExit(_cli())
