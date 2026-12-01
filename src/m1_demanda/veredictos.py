"""M1 — veredictos de H-M1-1 … H-M1-10 (núcleo §5.12, sección 7: «se cierra después de modelar»; CA-10e, Camila).

Uso: `.venv/bin/python -m src.m1_demanda.veredictos --config configs/m1/veredictos.yaml [--set clave.subclave=valor]`.

AVISO: `run.py m1-eda` reescribe `hipotesis.json` con todos los veredictos en `pendiente`. Después de volver a correrlo hay que
volver a correr este módulo para cerrarlos otra vez. Este módulo solo cambia `veredicto` y `evidencia` de cada entrada de
`hipotesis.json` (el resto queda byte a byte igual) y escribe el detalle en `results/data/m1/eda/veredictos.json`.

Regla de veredicto [PROPUESTO por la orquestadora; revisada por Camila el 1-dic; umbrales y H-M1-1 DECIDIDOS, Camila, 1-dic]
- Cada hipótesis se juzga con (a) su `evidencia_esperada` frente al `resultado` descriptivo (los umbrales y enunciados no se
  tocan; los pocos números nuevos están en `configs/m1/veredictos.yaml`, rotulados) y, cuando aplica, (b) evidencia de modelado.
  - H-M1-1 a H-M1-5 (calendario): signo del coeficiente de la variable de calendario correspondiente en la `regresion_calendario`
    ajustada SOLO con train (<= `fin_entrenamiento` de `configs/m1/referencia.yaml`), por ruta. Como contexto (no entra en la
    regla) el sesgo relativo medio (punto - y)/y de la GRU en prueba en días con y sin la marca, rotulado «prueba». Si la
    variable no existe en la regresión se dice y se usa solo (a). H-M1-1 no tiene un coeficiente con signo: la variable es el
    conjunto de dummies de día de la semana y su (b) es la razón máx/mín de los efectos ajustados (ver `_b_semana`).
  - H-M1-8 [DECIDIDO, Camila, 1-dic]: (b) = `no_aplica`; el MASE de prueba por ruta (GRU y referencias) y el contraste de CA-6 quedan
    como `contexto_prueba` rotulado y NO entran en `combinar` (el veredicto sale de (a); lo prueba un contrafactual).
  - H-M1-4 (dos colas): (b) = efecto de jueves y viernes santos (`semana_santa` + `jueves_viernes_santo`) frente al del resto de la semana
    (`semana_santa`); apoya si difieren en signo en la mayoría de las rutas, si no mixta. H-M1-5: (b) = efecto total
    `vacaciones_escolares_<origen>` + `fin_de_anio` (en train fin_de_anio está anidado en vacaciones). H-M1-7: el tope de 70 % se
    aplica e informa, pero rebasarlo en el sentido del enunciado no cuenta en contra (mismo criterio que H-M1-1).
    Los coeficientes son efectos parciales sobre log1p, condicionados a las medias recientes y a las otras marcas, sin error estándar válido.
  - H-M1-10: (a); como (b) se cita que los modelos normalizan por ruta (`redes.py` y `referencia.py`).
  - H-M1-6, 7, 9: solo (a) (son de datos).
- Estado de (a): `cumple` (todas las celdas ruta x marca satisfacen la evidencia esperada), `no_cumple` (ninguna) o `mixta`.
  Excepción de cuantificador: si el enunciado dice «en todas las rutas» (H-M1-6) basta que falle una para `no_cumple`.
  H-M1-1 [DECIDIDO, Camila, 1-dic]: `no_cumple` solo si alguna ruta tiene perfil plano (razón <= 1); todas > 1 pero alguna <= 1,2 -> `mixta`.
  Umbrales de `configs/m1/veredictos.yaml` [DECIDIDO, Camila, 1-dic]: «claramente mayor que 1» = 1,2; «cercana a 1» = ±0,10; «MICROBUS = 0» = < 0,05 %. H-M1-5 pide «la mayoría de las rutas» y H-M1-7 se evalúa por celda ruta-año.
- Estado de (b): `apoya` (el signo esperado en todas las rutas), `contradice` (el opuesto en todas), `mixta` o `no_aplica`.
- Veredicto: (a) cumple y (b) apoya o no aplica -> `confirmada`; (a) cumple y (b) mixta/contradice -> `no concluyente`;
  (a) mixta -> `no concluyente`; (a) no cumple y (b) apoya -> `no concluyente` (discrepan); (a) no cumple y (b) no apoya ->
  `refutada`. Nada de prueba entra en (b) salvo como contraste rotulado (no cambia el veredicto).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.comun.config import apply_overrides, load_config
from src.comun.eda import escribir_hipotesis, leer_hipotesis
from src.comun.results import save_json
from src.m1_demanda import referencia
from src.m1_demanda.eda import efecto_calendario
from src.m1_demanda.eda_hipotesis import UMBRAL_RAZON_SEMANAL
from src.m1_demanda.referencia import COLUMNAS_CALENDARIO, PREFIJO_VACACIONES

RAIZ = Path(__file__).resolve().parents[2]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MARCA_CIERRE = "; cierre:"
DIAS_NOMBRE_DUMMIES = [f"dia_{d}" for d in range(1, 7)]  # lunes = referencia


def ruta_en_raiz(ruta: str | Path) -> Path:
    r = Path(ruta)
    return r if r.is_absolute() else RAIZ / r


# ======================================================================================================== regla común
def estado_celdas(cumplen: list[bool], universal: bool = False) -> str:
    """`cumple` / `no_cumple` / `mixta` a partir de las celdas ruta x marca. `universal`: el enunciado dice «en todas»."""
    if not cumplen:
        raise ValueError("Sin celdas que evaluar")
    n = sum(bool(c) for c in cumplen)
    if n == len(cumplen):
        return "cumple"
    if universal or n == 0:
        return "no_cumple"
    return "mixta"


def estado_signos(coefs: dict[str, float], esperado: int = 1) -> str:
    """`apoya` (todos con el signo esperado), `contradice` (todos con el opuesto), `mixta` (el resto)."""
    s = [np.sign(v) * esperado for v in coefs.values()]
    if all(x > 0 for x in s):
        return "apoya"
    if all(x < 0 for x in s):
        return "contradice"
    return "mixta"


def combinar(a: str, b: str) -> str:
    """Tabla de la regla de veredicto (ver docstring del módulo)."""
    if a not in ("cumple", "no_cumple", "mixta") or b not in ("apoya", "contradice", "mixta", "no_aplica"):
        raise ValueError(f"Estados desconocidos: a={a!r}, b={b!r}")
    if a == "mixta":
        return "no concluyente"
    if a == "cumple":
        return "confirmada" if b in ("apoya", "no_aplica") else "no concluyente"
    return "no concluyente" if b == "apoya" else "refutada"


def _r(x: float, d: int = 3) -> float:
    return round(float(x), d)


# ======================================================================================================== (a) por hipótesis
def a_semana(perfil: pd.DataFrame, descomposicion: pd.DataFrame, umbral: float, plano: float = 1.0) -> dict:
    """H-M1-1: razón máx/mín del perfil semanal (razón día/media semanal) > `umbral` en las seis rutas.

    [DECIDIDO, Camila, 1-dic] `no_cumple` solo si alguna ruta tiene perfil plano (razón <= `plano`, lo que la evidencia esperada
    llama refutación); `cumple` si todas superan `umbral`; `mixta` si todas superan `plano` pero alguna no llega a `umbral`.
    """
    razon = perfil.groupby("ruta_id")["razon_vs_media_semanal"].agg(lambda s: s.max() / s.min())
    fuerza = descomposicion.set_index("ruta_id")["fuerza_semanal"]
    if (razon <= plano).any():
        estado = "no_cumple"
    elif (razon > umbral).all():
        estado = "cumple"
    else:
        estado = "mixta"
    return {"criterio": f"razón máx/mín del perfil semanal > {umbral:g} en las seis rutas; plano (<= {plano:g}) en alguna = refutación",
            "por_ruta": {r: {"razon_max_min": _r(x), "fuerza_semanal": _r(fuerza[r]), "cumple": bool(x > umbral)}
                         for r, x in razon.items()},
            "estado": estado,
            "nota": "«fuerza de estacionalidad alta» no tiene umbral numérico en la hipótesis: la fuerza se informa, no decide."}


def a_calendario(efectos: pd.DataFrame, columnas: dict[str, str]) -> dict:
    """H-M1-2/3: razón mediana > 1 en días marcados. `columnas`: etiqueta -> prefijo de `columna` en efectos_calendario.csv."""
    celdas, estado = {}, []
    for etiqueta, pref in columnas.items():
        g = efectos[efectos["columna"].str.startswith(pref)]
        celdas[etiqueta] = {r: {"razon_mediana": _r(m), "cumple": bool(m > 1)}
                            for r, m in zip(g["ruta_id"], g["razon_mediana"])}
        estado += [m > 1 for m in g["razon_mediana"]]
    return {"criterio": "razón mediana > 1 en días marcados frente al mismo día de la semana ±42 días sin marca",
            "celdas": celdas, "estado": estado_celdas(estado)}


def signos_semana_santa(diaria: pd.DataFrame, calendario: pd.DataFrame, inicio: str, ventana: int, min_vecinos: int) -> dict:
    """Razón de Semana Santa por día de la semana y ruta (misma comparación que `efecto_calendario`, un día a la vez)."""
    cal = calendario.copy()
    cal["fecha"] = pd.to_datetime(cal["fecha"]).dt.normalize()
    out: dict[str, dict[str, float]] = {}
    for d, nombre in enumerate(DIAS):
        col = f"_ss_{d}"
        cal[col] = cal["semana_santa"].astype(bool) & (cal["fecha"].dt.day_of_week == d)
        e = efecto_calendario(diaria, cal[["fecha", col]], col, inicio, ventana, min_vecinos)
        for r, m in zip(e["ruta_id"], e["razon_mediana"]):
            out.setdefault(r, {})[nombre] = _r(m)
    return out


def a_semana_santa(efectos: pd.DataFrame, por_dia: dict[str, dict[str, float]]) -> dict:
    """H-M1-4: razón mediana ≠ 1 en Semana Santa (por ruta) con signos distintos por día de la semana (por ruta)."""
    g = efectos[efectos["columna"] == "semana_santa"]
    celdas, estado = {}, []
    for r, m in zip(g["ruta_id"], g["razon_mediana"]):
        dias = por_dia.get(r, {})
        arriba = sorted(d for d, v in dias.items() if v > 1)
        abajo = sorted(d for d, v in dias.items() if v < 1)
        ok = bool(m != 1 and arriba and abajo)
        celdas[r] = {"razon_mediana": _r(m), "razon_por_dia": dias, "dias_arriba": arriba, "dias_abajo": abajo, "cumple": ok}
        estado.append(ok)
    return {"criterio": "razón mediana ≠ 1 y, entre los días de la semana, razones por encima y por debajo de 1 (en cada ruta)",
            "celdas": celdas, "estado": estado_celdas(estado),
            "nota": "La razón por día usa 2 días de Semana Santa (2022 y 2023) por día de la semana: es una lectura gruesa."}


def a_fin_de_anio(perfil_mensual: pd.DataFrame) -> dict:
    """H-M1-5: razón mes/año > 1 en diciembre o enero (promedio de años completos) en la mayoría de las rutas."""
    c = perfil_mensual[perfil_mensual["anio_completo"].astype(bool) & perfil_mensual["mes"].isin([1, 12])]
    m = c.groupby(["ruta_id", "mes"])["razon_vs_media_anual"].mean().unstack()
    por_ruta = {r: {"diciembre": _r(f[12]), "enero": _r(f[1]), "cumple": bool(max(f[12], f[1]) > 1)} for r, f in m.iterrows()}
    n = sum(v["cumple"] for v in por_ruta.values())
    estado = "cumple" if n > len(por_ruta) / 2 else ("no_cumple" if n == 0 else "mixta")
    return {"criterio": "razón mes/año > 1 en diciembre o enero en la mayoría de las rutas", "por_ruta": por_ruta,
            "estado": estado,
            "nota": "«No se explica solo por la tendencia» no se pudo separar con 2 años completos (dato del descriptivo)."}


def a_crecimiento(tendencia: pd.DataFrame) -> dict:
    """H-M1-6: variación positiva de jun-dic 2022 vs 2021 y 2023 vs 2022 en las seis rutas (universal)."""
    t = tendencia.set_index(["ruta_id", "anio"])["variacion_pct_jun_dic"]
    por_ruta = {}
    for r in sorted(set(tendencia["ruta_id"])):
        v22, v23 = float(t[(r, 2022)]), float(t[(r, 2023)])
        por_ruta[r] = {"var_2022_pct": _r(v22, 1), "var_2023_pct": _r(v23, 1), "cumple": bool(v22 > 0 and v23 > 0)}
    return {"criterio": "variación de la media jun-dic positiva en 2022 vs 2021 y en 2023 vs 2022 en las seis rutas (universal)",
            "por_ruta": por_ruta, "estado": estado_celdas([v["cumple"] for v in por_ruta.values()], universal=True)}


def a_transito(transito: pd.DataFrame, minimo: float, maximo_sin: float, tope: float = 70.0) -> dict:
    """H-M1-7: tránsito en [`minimo`, `tope`] % en los corredores de Bogotá (11001 en un extremo), < `maximo_sin` % en Pasto-Ipiales.

    [DECIDIDO, Camila, 1-dic] El tope se aplica y se informa (`rebasa_tope`, `celdas_dentro_del_rango`), pero rebasarlo en el sentido del
    enunciado («pesa tanto como el origen») no cuenta en contra (mismo criterio que H-M1-1): `cumple` solo exige >= `minimo`.
    """
    celdas, estado, sobre = {}, [], []
    for _, f in transito.iterrows():
        r = f["ruta_id"]
        extremos = r.split("-")
        bogota, pasto = "11001" in extremos, set(extremos) == {"52001", "52356"}
        if not (bogota or pasto):
            continue
        p = float(f["pct_transito"])
        ok = p >= minimo if bogota else p < maximo_sin
        rebasa = bool(bogota and p > tope)
        if rebasa:
            sobre.append(f"{r} {int(f['anio'])}: {p:.1f} %")
        celdas[f"{r} {int(f['anio'])}"] = {"pct_transito": _r(p, 1), "grupo": "bogota" if bogota else "pasto-ipiales",
                                          "rebasa_tope": rebasa, "cumple": bool(ok)}
        estado.append(ok)
    return {"criterio": f"tránsito >= {minimo:g} % en los corredores de Bogotá (por ruta y año; tope {tope:g} % informado) y < {maximo_sin:g} % en Pasto-Ipiales",
            "celdas": celdas, "estado": estado_celdas(estado),
            "celdas_total": len(estado), "celdas_dentro_del_rango": len(estado) - len(sobre),
            "nota": f"La evidencia esperada fija 40–{tope:g} %; el tope se rebasa en el sentido del enunciado ("
                    + "; ".join(sobre) + ") y no cuenta en contra [DECIDIDO, Camila, 1-dic]: «pesa tanto como el origen» es el enunciado."}


def a_regimen(mensual: pd.DataFrame, ruta: str, mes: str, n_meses: int, mayor: float, tolerancia: float) -> dict:
    """H-M1-8: razón tránsito después/antes > `mayor` con razón de origen en 1 ± `tolerancia` (ventanas de `n_meses` sin `mes`)."""
    g = mensual[mensual["ruta_id"] == ruta].sort_values("mes")
    meses = list(g["mes"])
    i = meses.index(mes)
    antes, despues = g.iloc[i - n_meses:i], g.iloc[i + 1:i + 1 + n_meses]
    rt = despues["pasajeros_dia_transito"].mean() / antes["pasajeros_dia_transito"].mean()
    ro = despues["pasajeros_dia_origen"].mean() / antes["pasajeros_dia_origen"].mean()
    ok = bool(rt > mayor and abs(ro - 1) <= tolerancia)
    return {"criterio": f"razón tránsito después/antes > {mayor:g} y razón de origen en 1 ± {tolerancia:g}",
            "ruta": ruta, "meses_antes": [meses[i - n_meses], meses[i - 1]], "meses_despues": [meses[i + 1], meses[i + n_meses]],
            "razon_transito": _r(rt), "razon_origen": _r(ro), "estado": "cumple" if ok else "no_cumple"}


def a_clases(clases: pd.DataFrame, ruta_microbus: str, clase: str, anio: int, pasto: list[str], cero_max_pct: float = 0.05) -> dict:
    """H-M1-9: MICROBUS = 0 % (< `cero_max_pct`: redondea a 0,0 % como en el `resultado`) en `anio` en `ruta_microbus`, y clase secundaria distinta entre los dos sentidos de Pasto-Ipiales."""
    m = clases[(clases["ruta_id"] == ruta_microbus) & (clases["clase_vehiculo"] == clase)].set_index("anio")["pct"]
    ultimo = int(clases["anio"].max())
    segunda = {}
    for r in pasto:
        g = clases[(clases["ruta_id"] == r) & (clases["anio"] == ultimo)].sort_values("pct", ascending=False)
        segunda[r] = {"principal": g.iloc[0]["clase_vehiculo"], "secundaria": g.iloc[1]["clase_vehiculo"],
                      "pct_secundaria": _r(g.iloc[1]["pct"], 1)}
    ok_m = bool(float(m.loc[anio]) < cero_max_pct)
    ok_p = len({v["secundaria"] for v in segunda.values()}) == len(segunda)
    return {"criterio": f"participación de {clase} = 0 (< {cero_max_pct:g} %) en {anio} en {ruta_microbus} y clase secundaria distinta en cada sentido de Pasto-Ipiales",
            "microbus_pct_por_anio": {str(int(k)): _r(v, 4) for k, v in m.items()}, "pasto_ipiales": segunda,
            "cumple": {"microbus": ok_m, "asimetria": ok_p}, "estado": estado_celdas([ok_m, ok_p])}


def a_escala(objetivo: pd.DataFrame, tendencia: pd.DataFrame, mayor: float) -> dict:
    """H-M1-10: razón mayor/menor media diaria (jun-dic 2023) de las seis rutas > `mayor`; razones entre sentidos como contexto."""
    m = tendencia[tendencia["anio"] == tendencia["anio"].max()].set_index("ruta_id")["media_jun_dic"]
    razon = float(m.max() / m.min())
    pares = {}
    for r in m.index:
        o, d = r.split("-")
        inv = f"{d}-{o}"
        if inv in m.index and r < inv:
            pares[f"{r} / {inv}"] = _r(max(m[r], m[inv]) / min(m[r], m[inv]))
    return {"criterio": f"razón entre la mayor y la menor media diaria de las seis rutas > {mayor:g}",
            "media_jun_dic_ultimo_anio": {r: _r(v, 1) for r, v in m.items()}, "razon_max_min": _r(razon),
            "razon_entre_sentidos": pares, "estado": "cumple" if razon > mayor else "no_cumple",
            "nota": "La evidencia esperada solo fija la razón entre las seis rutas; la diferencia entre sentidos es modesta en "
                    "Bogotá–Sogamoso y Pasto–Ipiales (razones en `razon_entre_sentidos`) y no decide."}


# ======================================================================================================== (b) modelado
def nombres_coeficientes(ruta: str, columnas_calendario: list[str]) -> list[str]:
    """Orden de las columnas de `RegresionCalendario._matriz`: 3 resúmenes, 6 dummies, calendario de T y h/horizonte."""
    return ["m_corta", "m_larga", "m_dia", *DIAS_NOMBRE_DUMMIES, *columnas_calendario, "h"]


def ajustar_regresion(cfg_ref: dict) -> dict[str, dict[str, float]]:
    """Ajusta `regresion_calendario` con train (<= fin_entrenamiento) y devuelve {ruta: {variable: coeficiente}}."""
    d = cfg_ref["datos"]
    cfg = dict(cfg_ref, modelos=["regresion_calendario"])
    (m,) = referencia.construir_modelos(cfg)
    serie = pd.read_parquet(ruta_en_raiz(d["diaria"]))
    cal = pd.read_parquet(ruta_en_raiz(d["calendario"]))
    m.ajustar(serie, cal)
    out = {}
    for r, p in m.parametros().items():
        cols = list(COLUMNAS_CALENDARIO)
        vac = PREFIJO_VACACIONES + r.split("-")[0]
        if vac in cal.columns:
            cols.append(vac)
        nombres = nombres_coeficientes(r, cols)
        coef = np.asarray(p["coef"], dtype=float)
        if len(nombres) != len(coef):
            raise ValueError(f"{r}: {len(coef)} coeficientes y {len(nombres)} nombres")
        out[r] = dict(zip(nombres, map(float, coef)))
    return out


def _b_signo(coefs: dict[str, dict[str, float]], variable: str | None, esperado: int = 1) -> dict:
    """(b) por signo de una variable de calendario; `variable` puede ser un prefijo (`vacaciones_escolares_`)."""
    por_ruta = {}
    for r, c in coefs.items():
        k = [n for n in c if n == variable or (variable.endswith("_") and n.startswith(variable))]
        if not k:
            return {"estado": "no_aplica", "motivo": f"la variable {variable} no está en la regresión de {r}"}
        por_ruta[r] = c[k[0]]
    return {"variable": variable, "signo_esperado": "+" if esperado > 0 else "-",
            "coeficientes": {r: _r(v, 4) for r, v in por_ruta.items()}, "estado": estado_signos(por_ruta, esperado)}


def _b_semana(coefs: dict[str, dict[str, float]], umbral: float) -> dict:
    """H-M1-1 (b): razón máx/mín de los efectos de día de la semana de la regresión, exp(max efecto - min efecto), con lunes = 0.

    La regresión también trae `m_dia` (la media del mismo día de la semana de las últimas 4 semanas), que absorbe buena parte
    del ciclo semanal: el efecto de las dummies es un piso, no el ciclo completo. Apoya si en todas las rutas supera `umbral`
    (el mismo 1,2 de la hipótesis); si ninguna lo supera pero todas son > 1, queda `mixta` (la estructura existe, más débil).
    """
    por_ruta = {}
    for r, c in coefs.items():
        e = [0.0] + [c[n] for n in DIAS_NOMBRE_DUMMIES]
        por_ruta[r] = {"razon_efectos_dia": _r(np.exp(max(e) - min(e))), "coef_m_dia": _r(c["m_dia"], 3)}
    v = [x["razon_efectos_dia"] for x in por_ruta.values()]
    estado = "apoya" if all(x > umbral for x in v) else ("mixta" if all(x > 1 for x in v) else "contradice")
    return {"variable": "dummies de día de la semana", "por_ruta": por_ruta, "estado": estado,
            "criterio": f"razón de efectos de día > {umbral:g} en las seis rutas"}


def sesgo_gru_por_marca(pred: pd.DataFrame, calendario: pd.DataFrame, marcas: dict[str, str]) -> dict:
    """CONTEXTO (prueba; no entra en la regla): sesgo relativo medio (punto - y)/y de la GRU en días con y sin la marca.

    `marcas`: etiqueta -> columna del calendario; una columna que termina en `_` se completa con el origen de la ruta.
    """
    p = pred[pred["y"] > 0].copy()
    p["fecha"] = pd.to_datetime(p["fecha"]).dt.normalize()
    cal = calendario.copy()
    cal["fecha"] = pd.to_datetime(cal["fecha"]).dt.normalize()
    cal = cal.set_index("fecha")
    p["sesgo"] = (p["punto"] - p["y"]) / p["y"]
    out = {}
    for etiqueta, col in marcas.items():
        filas = {}
        for r, g in p.groupby("ruta_id"):
            c = col + r.split("-")[0] if col.endswith("_") else col
            if c not in cal.columns:
                continue
            m = cal[c].reindex(g["fecha"]).to_numpy()
            ok = ~pd.isna(m)
            m = m[ok].astype(bool)
            s = g["sesgo"].to_numpy()[ok]
            filas[r] = {"con_marca": _r(s[m].mean(), 3) if m.any() else None, "n_con": int(m.sum()),
                        "sin_marca": _r(s[~m].mean(), 3) if (~m).any() else None, "n_sin": int((~m).sum())}
        out[etiqueta] = filas
    return {"rotulo": "prueba (contexto; no entra en la regla)", "modelo": "red_gru",
            "sesgo_relativo_medio": out}


def b_regimen(summary: dict, negocio: dict, ruta: str) -> dict:
    """H-M1-8 (b), rotulado «prueba»: ¿la ruta del cambio de régimen tiene el peor MASE en la GRU y en las dos referencias?

    Es un contraste, no una causa: el MASE alto puede deberse a otras cosas. Se agrega el contraste ex post de CA-6.
    """
    mase = {}
    for modelo in ("red_gru", "regresion_calendario", "ingenuo_estacional"):
        pr = summary["modelos"][modelo]["por_ruta"]
        v = {r: float(x["mase"]["media"]) for r, x in pr.items()}
        peor = max(v, key=v.get)
        mase[modelo] = {"mase_ruta": _r(v[ruta]), "peor_ruta": peor, "mase_peor": _r(v[peor]),
                        "segunda_peor": _r(sorted(v.values())[-2]) if peor == ruta else None}
    apoya = all(x["peor_ruta"] == ruta for x in mase.values())
    cor = next((k for k in negocio["contraste_observado"]["corredores"] if k.startswith(ruta)), None)
    contraste = None
    if cor:
        c = negocio["contraste_observado"]["corredores"][cor]
        contraste = {"corredor": cor, "observado_vehiculos_max": c["observado"]["vehiculos_max"],
                     "punto_vehiculos_max": c["punto"]["vehiculos_max"], "q0.9_vehiculos_max": c["q0.9"]["vehiculos_max"]}
    return {"rotulo": "prueba (contraste; no es causa; no decide el veredicto)", "lectura": "apoya" if apoya else "mixta", "mase_de_prueba": mase,
            "contraste_ca6": contraste, "criterio": "la ruta del cambio de régimen es la de mayor MASE en la GRU y en ambas referencias"}


def entrada_regimen(a: dict, summary: dict, negocio: dict, ruta: str) -> dict:
    """H-M1-8 [DECIDIDO, Camila, 1-dic]: el veredicto sale solo de (a); el MASE de prueba y el contraste de CA-6 son contexto rotulado."""
    b = {"estado": "no_aplica", "motivo": "el MASE de prueba no entra en la regla (nada de prueba decide)",
         "contexto_prueba": b_regimen(summary, negocio, ruta)}
    return _entrada("H-M1-8", a, b, "(a) tránsito/origen; la prueba solo como contexto")


def _b_suma(coefs: dict[str, dict[str, float]], variables: list[str]) -> dict:
    """(b) por el signo de la SUMA de varios coeficientes por ruta (efecto total). Un prefijo (`..._`) toma la columna de la ruta."""
    total = {}
    for r, c in coefs.items():
        s = 0.0
        for var in variables:
            k = [n for n in c if n == var or (var.endswith("_") and n.startswith(var))]
            if not k:
                return {"estado": "no_aplica", "motivo": f"{var} no está en la regresión de {r}"}
            s += c[k[0]]
        total[r] = s
    return {"variables": variables, "signo_esperado": "+", "coeficientes": {r: _r(x, 4) for r, x in total.items()},
            "estado": estado_signos(total)}


def _b_semana_santa(coefs: dict[str, dict[str, float]]) -> dict:
    """H-M1-4 (b), de dos colas [DECIDIDO, Camila, 1-dic]: efecto de jueves y viernes santos (`semana_santa` + `jueves_viernes_santo`)
    frente al del resto de la semana (`semana_santa`). Apoya si difieren en signo en la MAYORÍA de las rutas; si no, mixta."""
    resto = {r: c["semana_santa"] for r, c in coefs.items()}
    jvs = {r: c["semana_santa"] + c["jueves_viernes_santo"] for r, c in coefs.items()}
    opuesto = sorted(r for r in coefs if resto[r] * jvs[r] < 0)
    return {"variables": ["semana_santa", "jueves_viernes_santo"],
            "efecto_resto_semana": {r: _r(x, 4) for r, x in resto.items()},
            "efecto_jueves_viernes": {r: _r(x, 4) for r, x in jvs.items()},
            "opuesto_en": opuesto, "estado": "apoya" if len(opuesto) > len(coefs) / 2 else "mixta",
            "criterio": "signo del efecto de jueves y viernes distinto del resto de la semana en la mayoría de las rutas"}


def b_normalizacion(ruta_redes: Path, ruta_referencia: Path) -> dict:
    """H-M1-10 (b): cita (archivo, línea) de la normalización por ruta del código. Falla si el código ya no la tiene."""
    def linea(ruta: Path, patron: str) -> int:
        for i, t in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(patron, t):
                return i
        raise ValueError(f"{ruta.name}: no aparece {patron!r}")
    n1 = linea(ruta_redes, r"log_escala = \(torch\.log\(escala\)")
    n2 = linea(ruta_redes, r"self\.embedding\(ruta\)")
    n3 = linea(ruta_referencia, r"self\._modelo: dict\[str, Ridge\]")
    return {"estado": "apoya", "citas": [
        f"{ruta_redes.name}:{n1}: la entrada usa log(escala de la ventana) normalizado con media y desviación de train",
        f"{ruta_redes.name}:{n2}: embedding por ruta",
        f"{ruta_referencia.name}:{n3}: un Ridge por ruta (regresión con calendario)"]}


# ======================================================================================================== ensamble
def _entrada(id_: str, a: dict, b: dict, regla: str) -> dict:
    veredicto = combinar(a["estado"], b["estado"])
    return {"id": id_, "a_descriptivo": a, "b_modelado": b, "regla": regla, "veredicto": veredicto}


def construir(cfg: dict) -> list[dict]:
    """Calcula (a), (b) y el veredicto de las diez hipótesis. Solo lee archivos; no escribe nada."""
    e, u = cfg["entrada"], cfg["umbrales"]
    eda = ruta_en_raiz(e["carpeta_eda"])
    csv = {n: pd.read_csv(eda / f"{n}.csv") for n in (
        "perfil_semanal", "descomposicion_resumen", "efectos_calendario", "perfil_mensual", "tendencia_anual",
        "transito_por_ruta_anio", "transito_mensual", "clases_por_ruta_anio", "objetivo_por_ruta")}
    cfg_ref = load_config(ruta_en_raiz(e["referencia"]))
    d = cfg_ref["datos"]
    diaria = pd.read_parquet(ruta_en_raiz(d["diaria"]))
    cal = pd.read_parquet(ruta_en_raiz(d["calendario"]))
    coefs = ajustar_regresion(cfg_ref)
    pred = pd.read_parquet(ruta_en_raiz(e["pred_gru"]))
    summary = json.loads(ruta_en_raiz(e["summary"]).read_text(encoding="utf-8"))
    negocio = json.loads(ruta_en_raiz(e["negocio"]).read_text(encoding="utf-8"))
    sesgo = lambda marcas: sesgo_gru_por_marca(pred, cal, marcas)  # noqa: E731
    umbral1 = float(u.get("razon_semanal_minima", UMBRAL_RAZON_SEMANAL))
    plano = float(u["razon_semanal_plano"])
    p_eda = {"inicio": "2021-06-01", "ventana": 42, "min_vecinos": 2}
    sal = []
    # H-M1-1
    b1 = _b_semana(coefs, umbral1)
    sal.append(_entrada("H-M1-1", a_semana(csv["perfil_semanal"], csv["descomposicion_resumen"], umbral1, plano), b1,
                        "perfil plano en alguna ruta -> no_cumple; todas > 1 pero alguna <= 1,2 -> mixta"))
    # H-M1-2
    a2 = a_calendario(csv["efectos_calendario"], {"festivo": "festivo", "puente": "puente"})
    b2 = {"variables": {v: _b_signo(coefs, v) for v in ("festivo", "puente")}}
    b2["estado"] = "apoya" if all(x["estado"] == "apoya" for x in b2["variables"].values()) else (
        "contradice" if all(x["estado"] == "contradice" for x in b2["variables"].values()) else "mixta")
    b2["efecto_lunes_de_puente"] = {r: _r(c["festivo"] + c["puente"], 4) for r, c in coefs.items()}  # contexto: festivo + puente
    b2["contexto_prueba"] = sesgo({"festivo": "festivo", "puente": "puente"})
    sal.append(_entrada("H-M1-2", a2, b2, "celdas ruta x {festivo, puente}"))
    # H-M1-3
    b3 = _b_signo(coefs, PREFIJO_VACACIONES)
    b3["contexto_prueba"] = sesgo({"vacaciones_escolares": PREFIJO_VACACIONES})
    sal.append(_entrada("H-M1-3", a_calendario(csv["efectos_calendario"], {"vacaciones_escolares": PREFIJO_VACACIONES}), b3,
                        "celdas ruta"))
    # H-M1-4
    por_dia = signos_semana_santa(diaria, cal, p_eda["inicio"], p_eda["ventana"], p_eda["min_vecinos"])
    b4 = _b_semana_santa(coefs)
    b4["contexto_prueba"] = sesgo({"semana_santa": "semana_santa"})
    sal.append(_entrada("H-M1-4", a_semana_santa(csv["efectos_calendario"], por_dia), b4, "celdas ruta; (b) de dos colas por mayoría"))
    # H-M1-5
    # fin_de_anio está anidado en vacaciones en train (59/59 días en 4 ciudades, 57/59 en 76001): se lee el efecto total
    b5 = _b_suma(coefs, [PREFIJO_VACACIONES, "fin_de_anio"])
    b5["coef_fin_de_anio_solo"] = {r: _r(c["fin_de_anio"], 4) for r, c in coefs.items()}
    b5["contexto_prueba"] = sesgo({"fin_de_anio": "fin_de_anio"})
    sal.append(_entrada("H-M1-5", a_fin_de_anio(csv["perfil_mensual"]), b5, "mayoría de las rutas; (b) efecto total vacaciones + fin de año"))
    # H-M1-6, 7, 9: solo (a)
    na = {"estado": "no_aplica", "motivo": "hipótesis de datos: solo (a)"}
    sal.append(_entrada("H-M1-6", a_crecimiento(csv["tendencia_anual"]), na, "universal: falla una ruta -> no_cumple"))
    sal.append(_entrada("H-M1-7", a_transito(csv["transito_por_ruta_anio"], u["transito_min_pct"], u["sin_transito_max_pct"], u["transito_max_pct"]),
                        na, "celdas ruta-año"))
    # H-M1-8
    a8 = a_regimen(csv["transito_mensual"], cfg["hipotesis_regimen"]["ruta"], "2022-11", 6, float(u["razon_claramente_mayor"]),
                   float(u["tolerancia_cercana_a_uno"]))
    sal.append(entrada_regimen(a8, summary, negocio, cfg["hipotesis_regimen"]["ruta"]))
    sal.append(_entrada("H-M1-9", a_clases(csv["clases_por_ruta_anio"], "11001-76001", "MICROBUS", 2023,
                                           ["52001-52356", "52356-52001"], float(u["microbus_cero_max_pct"])), na, "dos condiciones"))
    # H-M1-10
    sal.append(_entrada("H-M1-10", a_escala(csv["objetivo_por_ruta"], csv["tendencia_anual"], float(u["razon_claramente_mayor"])),
                        b_normalizacion(ruta_en_raiz(e["redes"]), ruta_en_raiz("src/m1_demanda/referencia.py")), "(a) y cita de código"))
    return sal


def _evidencia_corta(v: dict) -> str:
    a, b = v["a_descriptivo"]["estado"], v["b_modelado"]["estado"]
    return f"(a) {a}; (b) {b}"


def actualizar_hipotesis(hipotesis: list[dict], veredictos: list[dict], ruta_veredictos: str) -> list[dict]:
    """Copia de `hipotesis` donde solo cambian `veredicto` y `evidencia`. Idempotente (reemplaza el cierre anterior)."""
    por_id = {v["id"]: v for v in veredictos}
    if set(por_id) != {h["id"] for h in hipotesis}:
        raise ValueError("Los ids de los veredictos no coinciden con los de hipotesis.json")
    out = []
    for h in hipotesis:
        v = por_id[h["id"]]
        base = h["evidencia"].split(MARCA_CIERRE)[0]
        nuevo = dict(h)
        nuevo["veredicto"] = v["veredicto"]
        nuevo["evidencia"] = f"{base}{MARCA_CIERRE} {ruta_veredictos} ({_evidencia_corta(v)})"
        out.append(nuevo)
    return out


def main(cfg: dict) -> int:
    veredictos = construir(cfg)
    sal = cfg["salida"]
    save_json(ruta_en_raiz(sal["veredictos"]), {
        "regla": "ver docstring de src/m1_demanda/veredictos.py [DECIDIDO, Camila, 1-dic]",
        "veredictos": veredictos})
    ruta_h = ruta_en_raiz(sal["hipotesis"])
    escribir_hipotesis(ruta_h, actualizar_hipotesis(leer_hipotesis(ruta_h), veredictos, sal["veredictos"]))
    for v in veredictos:
        print(f"{v['id']}: {v['veredicto']} ({_evidencia_corta(v)})")
    return 0


def _cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="M1: veredictos de las hipótesis (CA-10e)")
    ap.add_argument("--config", required=True)
    ap.add_argument("--set", dest="overrides", action="append", default=[], metavar="CLAVE.SUBCLAVE=VALOR")
    a = ap.parse_args(argv)
    return main(apply_overrides(load_config(a.config), a.overrides))


if __name__ == "__main__":
    raise SystemExit(_cli())
