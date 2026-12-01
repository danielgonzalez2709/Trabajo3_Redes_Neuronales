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


def promediar(resultados: list[Resultado]) -> Resultado:
    """Promedio de varias semillas: totales, tramos, tablas por origen, ruta y corredor, y recortes."""
    n = len(resultados)
    primero = resultados[0]
    media = lambda ds: {k: float(sum(d[k] for d in ds) / n) for k in ds[0]}  # noqa: E731
    por_origen = pd.concat([r.por_origen for r in resultados]).groupby("origen", sort=True, as_index=False).mean()
    por_ruta = pd.concat([r.por_ruta.drop(columns="corredor") for r in resultados]).groupby(level=0, sort=True).mean()
    por_ruta.insert(0, "corredor", primero.por_ruta["corredor"])
    por_corredor = pd.concat([r.por_corredor for r in resultados]).groupby(level=0, sort=True).mean()
    return Resultado(media([r.total for r in resultados]), {t: media([r.tramos[t] for r in resultados]) for t in primero.tramos},
                     primero.n_planes, por_origen, por_ruta, por_corredor, float(np.mean([r.recortes for r in resultados])))


# --------------------------------------------------------------------------------------------- costo, cruces, frontera

def costo(r: float, sin_atender: float, sobrantes: float) -> float:
    """costo(r) = r · sin atender B + sobrantes (vehículos-día). Los faltantes NO entran."""
    return r * sin_atender + sobrantes


def cruce(a: tuple[float, float], b: tuple[float, float], nombre_a: str = "a", nombre_b: str = "b") -> dict:
    """Cruce exacto de costo_a(r) = sobr_a + r·sin_a con costo_b(r) = sobr_b + r·sin_b; a y b son (sobrantes, sin atender).
    Si una opción domina (≤ en ambas y < en alguna) no hay cruce; un empate exacto se declara."""
    sa, ia = a
    sb, ib = b
    menos_sobrantes = nombre_a if sa < sb else nombre_b if sb < sa else None
    menos_sin = nombre_a if ia < ib else nombre_b if ib < ia else None
    base = {"opcion_menos_sobrantes": menos_sobrantes, "opcion_menos_sin_atender": menos_sin}
    if sa == sb and ia == ib:
        return {"relacion": "empate", "r_estrella": None, "domina": None, **base}
    if sa <= sb and ia <= ib:
        return {"relacion": "domina", "r_estrella": None, "domina": nombre_a, **base}
    if sb <= sa and ib <= ia:
        return {"relacion": "domina", "r_estrella": None, "domina": nombre_b, **base}
    # órdenes estrictamente opuestos: el cruce existe
    if sa < sb:
        r = (sb - sa) / (ia - ib)
    else:
        r = (sa - sb) / (ib - ia)
    return {"relacion": "cruce", "r_estrella": float(r), "domina": None, **base}


def envolvente(puntos: dict[str, tuple[float, float]]) -> list[dict]:
    """Opciones óptimas al crecer r (envolvente inferior de las rectas sobr + r·sin), con r → 0⁺ empezando por la de menos
    sobrantes (y, a igual sobrantes, la de menos sin atender). Cada tramo: {opcion, desde_r, hasta_r, empates}; `hasta_r` es None en
    el último y `empates` lista las opciones idénticas (mismos sobrantes y sin atender) a la elegida."""
    unicos: dict[tuple[float, float], list[str]] = {}
    for nombre, p in puntos.items():
        unicos.setdefault((float(p[0]), float(p[1])), []).append(nombre)
    actual = min(unicos, key=lambda p: (p[0], p[1]))
    desde = 0.0
    out = []
    while True:
        candidatos = [(((p[0] - actual[0]) / (actual[1] - p[1])), p[1], p) for p in unicos if p[1] < actual[1]]
        nombres = unicos[actual]
        if not candidatos:
            out.append({"opcion": nombres[0], "desde_r": desde, "hasta_r": None, "empates": nombres[1:]})
            return out
        r, _, siguiente = min(candidatos, key=lambda c: (c[0], c[1]))
        out.append({"opcion": nombres[0], "desde_r": desde, "hasta_r": float(r), "empates": nombres[1:]})
        actual, desde = siguiente, float(r)


def frontera_ordenada(puntos: dict[str, tuple[float, float]]) -> list[tuple[float, float]]:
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


def por_debajo(frontera: list[tuple[float, float]], puntos: list[tuple[float, float]]) -> tuple[int, int]:
    """(puntos dentro del rango de la frontera, de ellos cuántos quedan estrictamente por debajo)."""
    dentro = debajo = 0
    for x, y in puntos:
        yi = interpolar(frontera, x)
        if yi is None:
            continue
        dentro += 1
        debajo += int(y < yi)
    return dentro, debajo


def comparar_con_referencia(puntos_red: list[dict], puntos_ref: dict, r: float) -> dict:
    """En cuántas semillas la red cuesta ESTRICTAMENTE menos que la referencia en `r`: (i) con la misma opción en ambas y
    (ii) cada una con su opción de menor costo en la prueba (optimista: la prueba elige y mide)."""
    costo_de = lambda p: costo(r, p[1], p[0])  # noqa: E731
    misma = {o: int(sum(costo_de(red[o]) < costo_de(ref) for red in puntos_red)) for o, ref in puntos_ref.items()}
    mejor_ref = min(puntos_ref, key=lambda o: costo_de(puntos_ref[o]))
    c_ref = costo_de(puntos_ref[mejor_ref])
    n_menor = sum(min(costo_de(p) for p in red.values()) < c_ref for red in puntos_red)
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


def _punto(res: Resultado) -> tuple[float, float]:
    return (float(res.total["sobrantes"]), float(res.total["sin_atender_B"]))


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
            costos = np.vstack([costo(rejilla, por_opcion[o].total["sin_atender_B"], por_opcion[o].total["sobrantes"])
                                for o in opciones])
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
                        **res.total, "costo_r_defecto": costo(r_def, res.total["sin_atender_B"], res.total["sobrantes"])}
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


# -------------------------------------------------------------------------------------------------------------- main

def main(cfg: dict) -> int:
    """Calcula plan y necesidad con los pronósticos de AN-5 y escribe las salidas en `salida.carpeta` (solo `valor_pronostico/`)."""
    inicio = time.perf_counter()
    carpeta = Path(cfg["salida"]["carpeta"])
    validar_carpeta_salida(carpeta)
    datos, mod = cfg["datos"], cfg["modelos"]
    opciones = list(cfg["opciones"])
    o_punto, o_alta = cfg["opcion_punto"], cfg["opcion_alta"]
    if o_punto not in opciones or o_alta not in opciones:
        raise ValueError(f"opcion_punto ({o_punto}) y opcion_alta ({o_alta}) deben estar en opciones {opciones}")
    cfg_op = load_config(datos["operacion"])
    cfg_ev = load_config(datos["evaluacion"])
    summary = load_json(datos["summary"])
    presupuesto = load_json(datos["presupuesto"])
    redes = list(mod["redes"])
    mejor = leer_mejor_red(datos["mejor_red"])
    if mejor not in redes:
        raise ValueError(f"la mejor red de mejor_red.json ({mejor}) no está en modelos.redes {redes}")
    referencia = mod["referencia_principal"]
    otras_refs = list(mod["otras_referencias"])
    modelos = [referencia, *otras_refs, mejor, *[r for r in redes if r != mejor]]
    roles = {referencia: "referencia_principal", **{m: "otra_referencia" for m in otras_refs}, mejor: "mejor_red",
             **{r: "otra_red" for r in redes if r != mejor}}
    n = int(cfg["semillas"]["n"] if cfg["semillas"]["n"] is not None else summary["n_semillas"])
    run_app = int(cfg["semillas"]["run_id_app"])
    if not 0 <= run_app < n:
        raise ValueError(f"semillas.run_id_app = {run_app} debe estar en 0 … {n - 1}")
    tramos = [tuple(t) for t in cfg_ev["horizontes"]["tramos"]]
    prueba = cfg_ev["particion"]["prueba"]
    fuente_app, fuente_media = f"semilla_{run_app}", f"media_{n}"

    params = parametros_operacion(cfg_op)
    r_def = r_defecto(params["globales"])
    rejilla = rejilla_r(cfg["costo"])

    preds = {m: normalizar_pred(pd.read_parquet(str(datos["pred_test"]).format(modelo=m)), opciones) for m in modelos}
    verificar_y_comun(preds)
    origenes = sorted(preds[referencia]["origen"].unique())
    if len(origenes) != prueba["n_origenes"]:
        raise ValueError(f"los pronósticos tienen {len(origenes)} orígenes y la partición ({datos['evaluacion']}) pide "
                         f"{prueba['n_origenes']}")
    if origenes[-1] != str(prueba["ultimo_origen"]):
        raise ValueError(f"el último origen de los pronósticos es {origenes[-1]} y el de la partición {prueba['ultimo_origen']}")
    necesidad = calcular_necesidad(preds[referencia], params)

    def evaluar_todo(pred: pd.DataFrame) -> dict[str, Resultado]:
        return {o: resumir(evaluar_opcion(pred, o, params, necesidad), tramos) for o in opciones}

    series: dict[str, dict[str, dict[str, Resultado]]] = {}
    semillas: dict[str, list[dict[str, Resultado]]] = {}
    for m in [referencia, *otras_refs]:
        series[m] = {"determinista": evaluar_todo(preds[m])}
        print(f"{m}: listo ({time.perf_counter() - inicio:.0f} s)", flush=True)
    for red in [mejor, *[r for r in redes if r != mejor]]:
        lista = []
        for k in range(n):
            pred = normalizar_pred(pd.read_parquet(str(datos["pred_semilla"]).format(modelo=red, run_id=k)), opciones)
            verificar_y_comun({referencia: preds[referencia], f"{red}_semilla_{k}": pred})
            if k == run_app:
                verificar_semilla(preds[red], pred, red)
            lista.append(evaluar_todo(pred))
        semillas[red] = lista
        series[red] = {fuente_app: lista[run_app],
                       fuente_media: {o: promediar([s[o] for s in lista]) for o in opciones}}
        print(f"{red}: {n} semillas listas ({time.perf_counter() - inicio:.0f} s)", flush=True)

    puntos = {m: {f: {o: _punto(res) for o, res in po.items()} for f, po in series[m].items()} for m in modelos}
    ref_pts = puntos[referencia]["determinista"]
    clave_cruce = f"{o_punto}_a_{o_alta}"
    cruces = {m: {f: {clave_cruce: cruce(pts[o_punto], pts[o_alta], o_punto, o_alta), "envolvente": envolvente(pts)}
                  for f, pts in por_fuente.items()} for m, por_fuente in puntos.items()}
    r_ref = cruces[referencia]["determinista"][clave_cruce]["r_estrella"]
    frontera_ref = frontera_ordenada(ref_pts)
    cov_ref = {o: summary["modelos"][referencia]["TODAS"][f"cobertura_{o}"]["media"] for o in opciones if o != "punto"}

    resumen_semillas, comparacion, igual_sobrantes, cobertura = {}, {}, {}, {}
    for red in semillas:
        lista = semillas[red]
        opciones_est = {o: {m: estadisticos(
            [(costo(r_def, s[o].total["sin_atender_B"], s[o].total["sobrantes"]) if m == "costo_r_defecto" else s[o].total[m])
             for s in lista]) for m in METRICAS_SEMILLA} for o in opciones}
        cr = [cruce(_punto(s[o_punto]), _punto(s[o_alta]), o_punto, o_alta) for s in lista]
        validos = [c["r_estrella"] for c in cr if c["r_estrella"] is not None]
        resumen_semillas[red] = {
            "n_semillas": n,
            "opciones": opciones_est,
            f"r_estrella_{o_punto}_{o_alta}": {
                "n_semillas": n, "n_con_cruce": len(validos), "n_sin_cruce": n - len(validos),
                "relaciones": {k: sum(c["relacion"] == k for c in cr) for k in ("cruce", "domina", "empate")},
                "media": float(np.mean(validos)) if validos else None,
                "desviacion": float(np.std(validos, ddof=1)) if len(validos) > 1 else None, "valores": [c["r_estrella"] for c in cr]}}
        pts_semillas = [{o: _punto(s[o]) for o in opciones} for s in lista]
        rs = ([("r_estrella_regresion", r_ref)] if r_ref is not None else []) + [(f"r_{r:g}", float(r)) for r in cfg["costo"]["r_comparacion"]]
        comparacion[red] = {k: comparar_con_referencia(pts_semillas, ref_pts, r) for k, r in rs}
        if r_ref is None:
            comparacion[red]["r_estrella_regresion"] = None
        cmp_sem = {}
        for o in opciones:
            dentro, debajo = por_debajo(frontera_ref, [p[o] for p in pts_semillas])
            cmp_sem[o] = {"n_semillas": n, "n_dentro_de_rango": dentro, "n_por_debajo": debajo}
        cmp_pts = {}
        for f in (fuente_app, fuente_media):
            cmp_pts[f] = {}
            for o in opciones:
                x, y = puntos[red][f][o]
                yi = interpolar(frontera_ref, x)
                cmp_pts[f][o] = {"sobrantes": x, "sin_atender_B_red": y, "sin_atender_B_referencia_interpolada": yi,
                                 "diferencia": None if yi is None else y - yi}
        igual_sobrantes[red] = {
            "nota": f"interpolación lineal descriptiva de la frontera de {referencia} (determinista) en los sobrantes de cada punto "
                    "de la red; fuera del rango de la frontera no se extrapola (null). Diferencia < 0: la red deja menos "
                    "pasajeros sin atender con los mismos sobrantes. No es un modelo ni una garantía.",
            "referencia": referencia, "puntos": cmp_pts, "semillas": cmp_sem}
        gv = summary["modelos"][red]["TODAS"][f"cobertura_{o_alta}"]["media"]
        o_cerca = opcion_cobertura_mas_cercana(cov_ref, gv)
        r_cmp = {}
        for k, r in rs:
            r_cmp[k] = {"r": r, **{f: {"red": costo(r, puntos[red][f][o_alta][1], puntos[red][f][o_alta][0]),
                                      "referencia": costo(r, ref_pts[o_cerca][1], ref_pts[o_cerca][0])}
                                   for f in (fuente_app, fuente_media)}}
        cobertura[red] = {
            f"cobertura_red_{o_alta}": gv, "opcion_referencia": o_cerca, "cobertura_referencia": cov_ref[o_cerca],
            "coberturas_referencia": cov_ref, "fuente_cobertura": "summary.json, TODAS, media de las semillas (no recalculada)",
            "puntos": {f: {"red": dict(zip(("sobrantes", "sin_atender_B"), puntos[red][f][o_alta], strict=True)),
                           "referencia": dict(zip(("sobrantes", "sin_atender_B"), ref_pts[o_cerca], strict=True)),
                           "diferencia_sobrantes": puntos[red][f][o_alta][0] - ref_pts[o_cerca][0],
                           "diferencia_sin_atender_B": puntos[red][f][o_alta][1] - ref_pts[o_cerca][1]}
                       for f in (fuente_app, fuente_media)},
            "costos": r_cmp}

    ultimo = origenes[-1]
    def fila_ultimo(res: Resultado) -> dict:
        fila = res.por_origen.set_index("origen").loc[ultimo]
        return {m: (int(fila[m]) if m in ENTERAS and float(fila[m]).is_integer() else float(fila[m])) for m in METRICAS}

    tabla = _tabla(modelos, roles, series, opciones)
    resumen = {
        "version": 1, "definiciones": DEFINICIONES, "mejor_red": mejor, "referencia_principal": referencia, "roles": roles,
        "modelos": modelos, "opciones": opciones, "opcion_punto": o_punto, "opcion_alta": o_alta, "n_semillas": n,
        "fuentes": {"app": fuente_app, "media": fuente_media, "referencias": "determinista"},
        "origenes": origenes, "ultimo_origen": ultimo, "n_planes": len(origenes),
        "tramos": [nombre_tramo(*t) for t in tramos],
        "r_defecto": {"valor": r_def, "nota": "supuesto, sin cifra oficial: costo_pasajero_sin_atender / costo_vehiculo_dia_sobrante "
                                              "de operacion.yaml (TODO(dato-faltante): costos reales)"},
        "rejilla_r": {"r_min": float(rejilla[0]), "r_max": float(rejilla[-1]), "n_puntos": int(len(rejilla))},
        "necesidad": {k: series[referencia]["determinista"][o_punto].total[k]
                      for k in ("vehiculos_dia_necesarios", "pasajeros_origen_real", "demanda_real")},
        "totales": {m: {f: {o: {"total": res.total, "promedio_por_plan": _fila_metricas(res, "promedio_por_plan"),
                                "tramos": res.tramos, "recortes": res.recortes}
                            for o, res in po.items()} for f, po in series[m].items()} for m in modelos},
        "recortes": {m: {o: {f: series[m][f][o].recortes for f in series[m]} | (
            {f"maximo_{n}_semillas": max(s[o].recortes for s in semillas[m])} if m in semillas else {}) for o in opciones}
            for m in modelos},
        "cruces": cruces, "frontera": {m: {f: {o: {"sobrantes": p[0], "sin_atender_B": p[1]} for o, p in pts.items()}
                                           for f, pts in por_f.items()} for m, por_f in puntos.items()},
        "semillas": resumen_semillas, "comparacion_con_referencia": comparacion,
        "comparacion_igual_sobrantes": igual_sobrantes, "comparacion_cobertura_mas_cercana": cobertura,
        "ultimo_origen_plan": _por_fuente(modelos, series, opciones, fila_ultimo),
        "sin_registro_prueba": _sin_registro(cfg_op["datos"]["diaria"], preds[referencia]),
        "g9": _tabla_g9(modelos, redes, summary, presupuesto),
        "huellas": _huellas(cfg, cfg_op, modelos, redes, n),
    }

    carpeta.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(carpeta / "tabla.csv", index=False)
    _por_origen(modelos, series, opciones).to_csv(carpeta / "por_origen.csv", index=False)
    _por_ruta(modelos, series, opciones).to_csv(carpeta / "por_ruta.csv", index=False)
    _curva(modelos, series, opciones, rejilla).to_csv(carpeta / "curva_costo.csv", index=False)
    _semillas_csv(list(semillas), semillas, opciones, r_def).to_csv(carpeta / "semillas.csv", index=False)
    save_json(carpeta / "resumen.json", resumen)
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
