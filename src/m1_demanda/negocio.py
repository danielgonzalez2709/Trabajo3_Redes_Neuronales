"""M1 — negocio 1, 2 y 4 (CA-6; spec de Camila §3.6; Anexo del núcleo, Módulo 1, preguntas de negocio 1, 2 y 4).

Con los pronósticos de PRUEBA de la mejor red de Andrés (AN-5) calcula, con `operacion.dimensionar`, la flota y los
conductores por ruta y día de los próximos 30 días, la sensibilidad, la temporada alta frente a una semana normal y el
contraste con lo observado. Entrega números: la recomendación propia/arrendada/convenio y las limitaciones las redacta el blog.

Decisiones [DECIDIDO, Camila, 1-dic; prompt CA-6b]:
- D1 el modelo sale de `mejor_red.json` (clave `modelo`); los pronósticos, de `pred_test_<modelo>.parquet`.
- D2 «próximos 30 días» = origen 2023-12-01, h = 1..30. Variantes `punto` y `q<operacion.cuantil>` (error si no existe).
- D3 parámetros = los de `run.py m1-operacion`: `operacion.calibrar` + `parametros_desde_config` con train (m_r por ruta);
  nada de prueba entra en la calibración (`calibrar_parametros`).
- D4 temporada alta = días `fin_de_anio` del horizonte; semana normal = lunes a domingo sin festivo, puente, Semana Santa,
  vacaciones escolares ni fin de año, pronosticada desde su propio origen. Las fechas están en la config y se validan con el
  calendario (`validar_periodos`).
- D5 adicionales = máximo frente a máximo, por corredor y TOTAL (suma de los corredores): vehículos y conductores de nómina
  diaria y en servicio con el máximo diario; nómina semanal N* con el máximo de las semanas completas (lunes–domingo) de la alta.
- D6 sensibilidad: variante del cuantil, horizonte de 30 días; `base`, `demanda` ± v y cada parámetro escalar de `operacion.*`
  que entra en `dimensionar` ± v (multiplicativo; los de por_ruta y por_clase se escalan en todas las rutas/clases a la vez).
  `vehiculos_total` = Σ por corredor del máximo diario de vehículos; `conductores_total` = Σ por corredor del máximo diario de
  `conductores` (nómina diaria). Un ± v fuera de rango de `validar_parametros` deja la fila con `aviso` y totales vacíos.
- D7 contraste ex post con la demanda observada `y` del mismo horizonte.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

from src.comun.config import apply_overrides, load_config
from src.comun.results import save_json
from src.m1_demanda import operacion as op

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "configs" / "m1" / "negocio.yaml"
PUNTO = "punto"
TOTAL = "TOTAL"
OBSERVADO = "observado"
COLUMNAS_FLOTA = ["corredor", "ruta_id", "fecha", "h", "demanda", "despachos", "vehiculos", "conductores_servicio",
                  "conductores", "variante"]
BANDERAS_SEMANA_NORMAL = ("festivo", "puente", "semana_santa", "vacaciones_escolares", "fin_de_anio")
NOTA_EX_POST = ("Evaluación ex post: usa la demanda observada del horizonte, que no se conoce el día del origen; sirve "
                "para discutir las limitaciones del dimensionamiento, no para decidir.")

# Parámetros de `operacion.*` que entran en `dimensionar` (se varían) y los que se omiten con su motivo (D6).
ENTRAN_GLOBALES = ("ocupacion_objetivo", "horas_operacion_h", "jornada_efectiva_h", "ausentismo",
                   "umbral_segundo_conductor_h")
ENTRAN_POR_RUTA = ("tiempo_ciclo_h", "tiempo_recorrido_h")
ENTRAN_POR_CLASE = ("capacidad_pasajeros",)
OMITIDOS = {
    "cuantil": "selecciona la columna del pronóstico (solo valores del arnés), no es un parámetro continuo",
    "dias_descanso_semana": "entero (≥ 1) fijado por la norma; ±10 % no da un entero válido",
    "jornada_max_diaria_h": "solo valida rangos (validar_parametros); no entra en la fórmula",
    "jornada_max_semanal_h": "solo valida rangos (validar_parametros); no entra en la fórmula",
    "costo_pasajero_sin_atender": "dimensionar no lo usa (lo usa negocio 3)",
    "costo_vehiculo_dia_sobrante": "dimensionar no lo usa (lo usa negocio 3)",
}


# ---------------------------------------------------------------------------------------------- lectura

def leer_modelo(ruta: Path) -> str:
    """D1: la clave `modelo` de `mejor_red.json`."""
    modelo = json.loads(Path(ruta).read_text(encoding="utf-8")).get("modelo")
    if not modelo:
        raise ValueError(f"{ruta} no tiene la clave `modelo`")
    return str(modelo)


def columna_variante(variante: str, cuantil: float) -> str:
    """`punto` → columna `punto`; `cuantil` → `q<cuantil>` (p. ej. `q0.9`), que también rotula la variante."""
    if variante == PUNTO:
        return PUNTO
    if variante == "cuantil":
        return f"q{float(cuantil):g}"
    raise ValueError(f"variante {variante!r}; debe ser '{PUNTO}' o 'cuantil'")


def leer_pronostico(ruta: Path, origen, columna: str, desde=None, hasta=None) -> pd.DataFrame:
    """Pronóstico de UN origen como demanda: columnas `ruta_id, fecha, h, demanda` (`demanda` = `columna`; `y` es lo
    observado). `desde`/`hasta` recortan por fecha. Error si falta la columna o el origen."""
    pred = pd.read_parquet(ruta)
    if columna not in pred.columns:
        raise ValueError(f"{Path(ruta).name} no tiene la columna {columna!r} (hay {list(pred.columns)})")
    sel = pred[pd.to_datetime(pred["origen"]) == pd.Timestamp(origen)]
    if sel.empty:
        raise ValueError(f"{Path(ruta).name} no tiene filas del origen {pd.Timestamp(origen).date()}")
    out = pd.DataFrame({"ruta_id": sel["ruta_id"].astype(str), "fecha": pd.to_datetime(sel["fecha"]),
                        "h": sel["h"].astype(int), "demanda": sel[columna].astype(float)})
    if desde is not None:
        out = out[out["fecha"] >= pd.Timestamp(desde)]
    if hasta is not None:
        out = out[out["fecha"] <= pd.Timestamp(hasta)]
    return out.sort_values(["ruta_id", "fecha"]).reset_index(drop=True)


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


# --------------------------------------------------------------------------------------------- calendario

def validar_periodos(calendario: pd.DataFrame, negocio: dict) -> None:
    """D4: la alta son exactamente los días `fin_de_anio` del horizonte y la semana normal (lun–dom) no tiene festivo,
    puente, Semana Santa, vacaciones escolares (global ni de las 5 ciudades) ni fin de año. ValueError si no."""
    c = calendario.assign(fecha=pd.to_datetime(calendario["fecha"])).set_index("fecha")
    origen = pd.Timestamp(negocio["origen"])
    horizonte = c.loc[origen + pd.Timedelta(days=1): origen + pd.Timedelta(days=int(negocio["horizonte_dias"]))]
    alta = pd.date_range(negocio["alta"]["inicio"], negocio["alta"]["fin"])
    fin_de_anio = list(horizonte.index[horizonte["fin_de_anio"].astype(bool)])
    if list(alta) != fin_de_anio:
        raise ValueError(f"la temporada alta ({alta[0].date()}..{alta[-1].date()}) no coincide con los días fin_de_anio del "
                         f"horizonte ({[d.date().isoformat() for d in fin_de_anio]})")
    n = negocio["normal"]
    semana = c.loc[n["inicio"]: n["fin"]]
    ini, fin = pd.Timestamp(n["inicio"]), pd.Timestamp(n["fin"])
    if len(semana) != 7 or ini.day_of_week != 0 or fin.day_of_week != 6 or (fin - ini).days != 6:
        raise ValueError(f"la semana normal {n['inicio']}..{n['fin']} debe ser de lunes a domingo")
    ciudades = [k for k in c.columns if k.startswith("vacaciones_escolares_") and "conocible" not in k]
    sucias = semana[list(BANDERAS_SEMANA_NORMAL) + ciudades].fillna(False).astype(bool)
    if sucias.any().any():
        dias = [(d.date().isoformat(), list(r.index[r])) for d, r in sucias.iterrows() if r.any()]
        raise ValueError(f"la semana normal {n['inicio']}..{n['fin']} no está limpia según el calendario: {dias}")
    o_normal = pd.Timestamp(n["origen"])
    if not (o_normal < ini and (fin - o_normal).days <= int(negocio["horizonte_dias"])):
        raise ValueError(f"el origen de la semana normal {n['origen']} debe ser anterior a {n['inicio']} y a ≤ "
                         f"{negocio['horizonte_dias']} días de {n['fin']}")


# ------------------------------------------------------------------------------------------- calibración

def calibrar_parametros(cfg: dict, detalle: pd.DataFrame, diaria: pd.DataFrame, regresos: dict) -> tuple[dict, dict]:
    """D3: (params, calibracion) con `operacion.calibrar` + `parametros_desde_config`, solo con fecha ≤ fin_entrenamiento."""
    calibracion = op.calibrar(cfg, detalle, diaria, regresos)
    return op.parametros_desde_config(cfg, calibracion, regresos), calibracion


# ---------------------------------------------------------------------------------------- dimensionamiento

def dimensionar_corredores(demanda: pd.DataFrame, params: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(tabla de `dimensionar`, tabla por corredor y día de `flota_por_corredor`)."""
    tabla = op.dimensionar(demanda, params)
    return tabla, op.flota_por_corredor(tabla)


def flota_30d(tabla: pd.DataFrame, variante: str) -> pd.DataFrame:
    """Esquema [DECIDIDO] de `flota_30d.csv`: una fila por ruta y día; las dos rutas repiten vehículos y conductores."""
    t = tabla.assign(fecha=tabla["fecha"].dt.date.astype(str), variante=variante)
    return t[COLUMNAS_FLOTA].sort_values(["corredor", "ruta_id", "fecha"]).reset_index(drop=True)


def totales(corredores: pd.DataFrame) -> tuple[int, int]:
    """Σ por corredor del máximo diario de vehículos y de `conductores` (nómina diaria)."""
    g = corredores.groupby("corredor")
    return int(g["vehiculos"].max().sum()), int(g["conductores"].max().sum())


def _maximos(corredores: pd.DataFrame) -> pd.DataFrame:
    g = corredores.groupby("corredor")
    return pd.DataFrame({"vehiculos": g["vehiculos"].max(), "conductores": g["conductores"].max(),
                         "servicio": g["conductores_servicio"].max()})


def _periodo(c: pd.DataFrame, ausentismo: float, descanso: int, nombre: str) -> dict[str, dict]:
    """Por corredor: máximos diarios y N* máximo de las semanas completas; error si no hay ninguna semana completa."""
    out = {}
    maximos = _maximos(c)
    semanas = op.nomina_semanal(c, ausentismo, descanso)
    for cor, g in semanas.groupby("corredor"):
        completas = g[g["semana_completa"]]
        if completas.empty:
            raise ValueError(f"el periodo {nombre} del corredor {cor} no tiene ninguna semana completa (lunes–domingo)")
        out[cor] = {**maximos.loc[cor].to_dict(), "nomina": int(completas["nomina_semanal"].max()),
                    "semanas": ";".join(pd.to_datetime(completas["semana_inicio"]).dt.date.astype(str))}
    return out


def temporada_alta(alta: pd.DataFrame, normal: pd.DataFrame, ausentismo: float, dias_descanso_semana: int,
                   variante: str) -> pd.DataFrame:
    """D5. `alta` y `normal` = salidas de `flota_por_corredor` restringidas a cada periodo. Una fila por corredor y una
    `TOTAL` (suma de los corredores); adicionales = máximo en alta − máximo en normal (pueden ser negativos)."""
    a = _periodo(alta, ausentismo, dias_descanso_semana, "alta")
    n = _periodo(normal, ausentismo, dias_descanso_semana, "normal")
    if set(a) != set(n):
        raise ValueError(f"los corredores de la alta {sorted(a)} y de la semana normal {sorted(n)} no coinciden")
    filas = []
    for cor in sorted(a):
        filas.append({
            "corredor": cor, "variante": variante,
            "alta_inicio": pd.to_datetime(alta["fecha"]).min().date().isoformat(),
            "alta_fin": pd.to_datetime(alta["fecha"]).max().date().isoformat(),
            "normal_inicio": pd.to_datetime(normal["fecha"]).min().date().isoformat(),
            "normal_fin": pd.to_datetime(normal["fecha"]).max().date().isoformat(),
            "vehiculos_max_alta": int(a[cor]["vehiculos"]), "vehiculos_max_normal": int(n[cor]["vehiculos"]),
            "conductores_max_alta": int(a[cor]["conductores"]), "conductores_max_normal": int(n[cor]["conductores"]),
            "servicio_max_alta": int(a[cor]["servicio"]), "servicio_max_normal": int(n[cor]["servicio"]),
            "nomina_semanal_alta": a[cor]["nomina"], "nomina_semanal_normal": n[cor]["nomina"],
            "semanas_completas_alta": a[cor]["semanas"], "semanas_completas_normal": n[cor]["semanas"],
        })
    t = pd.DataFrame(filas)
    suma = {c: int(t[c].sum()) for c in t.columns if c.endswith(("_alta", "_normal")) and t[c].dtype.kind in "iu"}
    total = {"corredor": TOTAL, "variante": variante, **{c: t[c].iloc[0] for c in ("alta_inicio", "alta_fin",
             "normal_inicio", "normal_fin")}, **suma, "semanas_completas_alta": "", "semanas_completas_normal": ""}
    t = pd.concat([t, pd.DataFrame([total])], ignore_index=True)
    for base, col in (("vehiculos_max", "vehiculos_adicionales"), ("conductores_max", "conductores_adicionales"),
                      ("servicio_max", "servicio_adicionales"), ("nomina_semanal", "nomina_semanal_adicional")):
        t[col] = t[f"{base}_alta"] - t[f"{base}_normal"]
    return t


# ------------------------------------------------------------------------------------------- sensibilidad

def parametros_variables(operacion: dict) -> tuple[list[str], dict[str, str]]:
    """(parámetros que entran en `dimensionar`, omitidos con el motivo). Un escalar de `operacion.*` que no está en
    ninguna lista es un error: no se descarta nada en silencio."""
    entran, omitidos = [], {}

    def clasificar(clave: str, entra: tuple[str, ...]) -> None:
        if clave in entra:
            entran.append(clave)
        elif clave in OMITIDOS:
            omitidos[clave] = OMITIDOS[clave]
        else:
            raise ValueError(f"el parámetro operacion.{clave} no está clasificado en ENTRAN_* ni en OMITIDOS (negocio.py)")

    for k in operacion:
        if k not in op.GRUPOS:
            clasificar(k, ENTRAN_GLOBALES)
    for k in sorted({k for p in operacion["por_ruta"].values() for k in p}):
        clasificar(k, ENTRAN_POR_RUTA)
    for k in sorted({k for p in operacion["por_clase"].values() for k in p}):
        clasificar(k, ENTRAN_POR_CLASE)
    return entran, omitidos


def aplicar_variacion(params: dict, parametro: str, variacion: float) -> dict:
    """Copia de `params` con `parametro` × (1 + variacion); los de por_ruta/por_clase en todas las rutas/clases a la vez."""
    p = copy.deepcopy(params)
    f = 1.0 + variacion
    if parametro in p["globales"]:
        p["globales"][parametro] *= f
    elif parametro in ENTRAN_POR_RUTA:
        for r in p["por_ruta"].values():
            r[parametro] *= f
    elif parametro in ENTRAN_POR_CLASE:
        for c in p["por_clase"].values():
            c[parametro] *= f
    else:
        raise ValueError(f"parámetro desconocido {parametro!r}")
    return p


def _escenario(demanda: pd.DataFrame, params: dict, factor_demanda: float = 1.0) -> tuple[int, int]:
    d = demanda.assign(demanda=demanda["demanda"] * factor_demanda)
    return totales(dimensionar_corredores(d, params)[1])


def sensibilidad(demanda: pd.DataFrame, params: dict, operacion: dict, variacion: float) -> tuple[pd.DataFrame, dict]:
    """D6. Tabla `parametro, variacion, vehiculos_total, conductores_total, aviso` y los omitidos con su motivo."""
    entran, omitidos = parametros_variables(operacion)
    filas = []

    def fila(nombre, v, corre):
        try:
            veh, cond = corre()
            aviso = ""
        except ValueError as e:  # ±v deja el parámetro fuera de rango: se registra, no se falla (D6)
            veh = cond = float("nan")
            aviso = f"fuera de rango: {e}"
        filas.append({"parametro": nombre, "variacion": v, "vehiculos_total": veh, "conductores_total": cond,
                      "aviso": aviso})

    fila("base", 0.0, lambda: _escenario(demanda, params))
    for v in (-variacion, variacion):
        fila("demanda", v, lambda v=v: _escenario(demanda, params, 1.0 + v))
    for p in entran:
        for v in (-variacion, variacion):
            fila(p, v, lambda p=p, v=v: _escenario(demanda, aplicar_variacion(params, p, v)))
    return pd.DataFrame(filas), omitidos


def cambios_relativos(sens: pd.DataFrame, columna: str) -> list[dict]:
    """Por parámetro (sin `base` ni `demanda`): cambio relativo de `columna` frente a la base en -v y +v (None si la
    fila tiene aviso) e `influencia` = máx. |cambio| de los lados válidos; de mayor a menor (empates en orden de la tabla)."""
    b = float(sens.loc[sens["parametro"] == "base", columna].iloc[0])
    out = []
    for p, g in sens[~sens["parametro"].isin(["base", "demanda"])].groupby("parametro", sort=False):
        lados = {}
        for _, r in g.iterrows():
            v = r[columna]
            lados["bajo" if r["variacion"] < 0 else "alto"] = None if pd.isna(v) else (v - b) / b
        validos = [abs(x) for x in lados.values() if x is not None]
        out.append({"parametro": p, **lados, "influencia": max(validos) if validos else None})
    con = [o for o in out if o["influencia"] is not None]
    return sorted(con, key=lambda o: -o["influencia"]) + [o for o in out if o["influencia"] is None]


# ---------------------------------------------------------------------------------------------- principal

def _filas_periodo(corredores: pd.DataFrame, inicio, fin) -> pd.DataFrame:
    f = pd.to_datetime(corredores["fecha"])
    return corredores[(f >= pd.Timestamp(inicio)) & (f <= pd.Timestamp(fin))]


def _porcentaje(x) -> float | None:
    return None if x is None else round(100 * x, 2)


def _json_cambios(lista: list[dict]) -> list[dict]:
    return [{"parametro": o["parametro"], "cambio_pct_bajo": _porcentaje(o.get("bajo")),
             "cambio_pct_alto": _porcentaje(o.get("alto")), "influencia_pct": _porcentaje(o["influencia"])} for o in lista]


def _a_csv(df: pd.DataFrame, ruta: Path) -> None:
    df.to_csv(ruta, index=False)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="M1 negocio 1, 2 y 4 (CA-6): flota, sensibilidad y temporada alta.")
    p.add_argument("--config", type=Path, default=CONFIG)
    p.add_argument("--set", dest="overrides", action="append", default=[], help="clave=valor (como run.py)")
    a = p.parse_args(sys.argv[1:] if argv is None else argv)
    inicio_t = time.perf_counter()
    cfg = apply_overrides(load_config(a.config), a.overrides)
    neg, datos, g_op = cfg["negocio"], cfg["datos"], cfg["operacion"]
    cuantil = g_op["cuantil"]

    calendario_ruta = RAIZ / datos["calendario"] if not Path(datos["calendario"]).is_absolute() else Path(datos["calendario"])
    calendario = pd.read_parquet(calendario_ruta)
    validar_periodos(calendario, neg)

    modelo = leer_modelo(RAIZ / neg["mejor_red"])
    pron_ruta = RAIZ / neg["pronosticos"].format(modelo=modelo)
    variantes = [columna_variante(v, cuantil) for v in neg["variantes"]]
    if len(set(variantes)) != len(variantes):
        raise ValueError(f"variantes repetidas: {variantes}")

    detalle = pd.read_parquet(RAIZ / datos["detalle"])
    diaria = pd.read_parquet(RAIZ / datos["diaria"])
    regresos = op.leer_regresos(RAIZ / datos["rutas"])
    params, calibracion = calibrar_parametros(cfg, detalle, diaria, regresos)
    aus, desc = float(params["globales"]["ausentismo"]), int(params["globales"]["dias_descanso_semana"])

    origen, n_dias = pd.Timestamp(neg["origen"]), int(neg["horizonte_dias"])
    fin_h = origen + pd.Timedelta(days=n_dias)
    n, al = neg["normal"], neg["alta"]
    flotas, nominas, altas = [], [], []
    resumen_var: dict[str, dict] = {}
    demandas_30: dict[str, pd.DataFrame] = {}
    for etiqueta in variantes:
        d30 = leer_pronostico(pron_ruta, origen, etiqueta)
        if sorted(d30["h"].unique()) != list(range(1, n_dias + 1)) or d30.groupby("ruta_id").size().nunique() != 1:
            raise ValueError(f"el origen {origen.date()} no trae h = 1..{n_dias} completo en cada ruta")
        demandas_30[etiqueta] = d30
        tabla, corr = dimensionar_corredores(d30, params)
        flotas.append(flota_30d(tabla, etiqueta))
        sem = op.nomina_semanal(corr, aus, desc)
        nominas.append(sem.assign(semana_inicio=sem["semana_inicio"].dt.date, semana_fin=sem["semana_fin"].dt.date,
                                  variante=etiqueta))
        dn = leer_pronostico(pron_ruta, n["origen"], etiqueta, n["inicio"], n["fin"])
        _, corr_n = dimensionar_corredores(dn, params)
        altas.append(temporada_alta(_filas_periodo(corr, al["inicio"], al["fin"]), corr_n, aus, desc, etiqueta))
        veh, cond = totales(corr)
        completas = sem[sem["semana_completa"]].groupby("corredor")["nomina_semanal"].max()
        resumen_var[etiqueta] = {
            "vehiculos_total": veh, "conductores_total": cond,
            "por_corredor": {c: {"vehiculos_max": int(r.vehiculos), "conductores_max": int(r.conductores),
                                 "conductores_servicio_max": int(r.servicio),
                                 "nomina_semanal_max_semanas_completas": int(completas.get(c, 0))}
                             for c, r in _maximos(corr).iterrows()},
            "nomina_semanal_total": int(completas.sum()),
        }

    cuantil_etiqueta = columna_variante("cuantil", cuantil)
    base_var = cuantil_etiqueta if cuantil_etiqueta in demandas_30 else variantes[0]
    sens, omitidos = sensibilidad(demandas_30[base_var], params, g_op, float(neg["sensibilidad"]["variacion"]))
    avisos = [f"{r.parametro} {r.variacion:+g}: {r.aviso}" for r in sens.itertuples() if r.aviso]
    veh_c, cond_c = cambios_relativos(sens, "vehiculos_total"), cambios_relativos(sens, "conductores_total")

    # D7: contraste ex post con la demanda observada y del mismo horizonte.
    contraste: dict[str, dict] = {}
    observado = leer_pronostico(pron_ruta, origen, "y")
    for etiqueta, demanda in [(OBSERVADO, observado), *demandas_30.items()]:
        for cor, r in _maximos(dimensionar_corredores(demanda, params)[1]).iterrows():
            contraste.setdefault(cor, {})[etiqueta] = {"vehiculos_max": int(r.vehiculos), "conductores_max": int(r.conductores)}

    carpeta = Path(cfg["salida"]["carpeta"])
    carpeta.mkdir(parents=True, exist_ok=True)
    _a_csv(pd.concat(flotas, ignore_index=True), carpeta / "flota_30d.csv")
    _a_csv(pd.concat(nominas, ignore_index=True), carpeta / "nomina_semanal.csv")
    _a_csv(sens, carpeta / "sensibilidad.csv")
    alta_df = pd.concat(altas, ignore_index=True)
    _a_csv(alta_df, carpeta / "temporada_alta.csv")
    adicionales = {v: {r.corredor: {"vehiculos": int(r.vehiculos_adicionales),
                                    "conductores_nomina_diaria": int(r.conductores_adicionales),
                                    "conductores_servicio": int(r.servicio_adicionales),
                                    "nomina_semanal": int(r.nomina_semanal_adicional)}
                       for r in alta_df[alta_df["variante"] == v].itertuples()} for v in variantes}
    save_json(carpeta / "resumen.json", {
        "modelo": modelo, "origen": origen.date().isoformat(),
        "horizonte": {"inicio": (origen + pd.Timedelta(days=1)).date().isoformat(), "fin": fin_h.date().isoformat(),
                      "dias": n_dias},
        "variantes": variantes, "cuantil": cuantil, "multiplicador_ocupacion": calibracion["variante_multiplicador"],
        "totales": resumen_var,
        "temporada": {"alta": al, "normal": n, "semanas_completas": _semanas_completas(alta_df),
                      "nota": "adicional = máximo en alta − máximo en la semana normal; TOTAL = suma de los corredores; "
                              "N* de la alta = máximo de las semanas completas lunes–domingo dentro de la alta"},
        "adicionales": adicionales,
        "sensibilidad": {"variante": base_var, "variacion": float(neg["sensibilidad"]["variacion"]),
                         "vehiculos": _json_cambios(veh_c), "conductores": _json_cambios(cond_c),
                         "demanda": {"vehiculos": _json_cambios([_demanda_fila(sens, "vehiculos_total")]),
                                     "conductores": _json_cambios([_demanda_fila(sens, "conductores_total")])}},
        "parametro_mas_influyente": {
            "vehiculos": _json_cambios(veh_c[:1])[0] if veh_c else None,
            "conductores": _json_cambios(cond_c[:1])[0] if cond_c else None,
            "empatados": {"vehiculos": _empatados(veh_c), "conductores": _empatados(cond_c)},
            "nota": "mayor cambio relativo de los totales con ±v del parámetro (sin contar la demanda); con empates "
                    "(`empatados`) se muestra el primero en el orden de la config. ocupacion_objetivo y capacidad_pasajeros "
                    "empatan por identidad (los despachos dependen de cap_ef·ρ_r); horas_operacion_h solo coincide en "
                    "los máximos (redondeos anidados distintos día a día)"},
        "omitidos": omitidos, "avisos": avisos,
        "contraste_observado": {"nota": NOTA_EX_POST, "corredores": contraste},
        "sha256": {"pronosticos": _sha256(pron_ruta), "calendario": _sha256(calendario_ruta)},
    })
    print(f"Escrito en {carpeta.as_posix()} ({time.perf_counter() - inicio_t:.1f} s); modelo {modelo}, origen "
          f"{origen.date()}, variantes {variantes}")
    return 0


def _semanas_completas(alta_df: pd.DataFrame) -> dict[str, list[str]]:
    """Lunes de las semanas completas (lunes–domingo) usadas para N* en la alta y en la semana normal."""
    fila = alta_df[alta_df["semanas_completas_alta"].astype(str) != ""].iloc[0]
    return {k: [x for x in str(fila[f"semanas_completas_{k}"]).split(";") if x] for k in ("alta", "normal")}


def _empatados(lista: list[dict]) -> list[str]:
    """Parámetros cuya influencia iguala la máxima (a 1e-9): el «más influyente» no es único si hay más de uno."""
    if not lista or lista[0]["influencia"] is None:
        return []
    return [o["parametro"] for o in lista if o["influencia"] is not None and abs(o["influencia"] - lista[0]["influencia"]) < 1e-9]


def _demanda_fila(sens: pd.DataFrame, columna: str) -> dict:
    d = sens[sens["parametro"] == "demanda"]
    b = float(sens.loc[sens["parametro"] == "base", columna].iloc[0])
    lados = {("bajo" if r.variacion < 0 else "alto"): (getattr(r, columna) - b) / b for r in d.itertuples()}
    return {"parametro": "demanda", **lados, "influencia": max(abs(x) for x in lados.values())}


__all__ = ["aplicar_variacion", "calibrar_parametros", "cambios_relativos", "columna_variante", "dimensionar_corredores",
           "flota_30d", "leer_modelo", "leer_pronostico", "main", "parametros_variables", "sensibilidad",
           "temporada_alta", "totales", "validar_periodos"]


if __name__ == "__main__":
    raise SystemExit(main())
