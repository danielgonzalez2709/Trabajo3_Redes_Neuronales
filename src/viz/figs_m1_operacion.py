"""Figuras de operación de M1 (CA-7, Camila): flota y conductores por día, y sensibilidad de la flota.

Enunciado (Anexo, Módulo 1, figuras mínimas): (a) flota y conductores requeridos por día durante los 30 días
pronosticados; (b) sensibilidad de la flota frente a la demanda y al parámetro operativo más influyente.
Lee solo `results/` (los modelos no dibujan, núcleo §4.1) y guarda en `blog/docs/figures/m1/` (las lee el blog).

Esquema de entrada que escribirá CA-6 [DECIDIDO, Camila, 29-nov; docs/spec/partes/camila.md §3.6]. Horizonte de negocio: origen 2023-12-01.

`results/data/m1/negocio/flota_30d.csv` (una fila por ruta y día; las dos rutas de un corredor repiten vehículos y
conductores, como la salida de `operacion.dimensionar`; aquí se cuentan una sola vez por corredor):
    corredor, ruta_id, fecha (YYYY-MM-DD), h (1..30), demanda, despachos, vehiculos, conductores_servicio, conductores,
    variante  (opcional: `punto` o `q0.9`, la demanda usada; si hay varias se dibuja `q0.9`, si no la primera)
`results/data/m1/negocio/nomina_semanal.csv` (opcional): mismas columnas que `operacion/nomina_semanal.csv`
    (corredor, semana_completa, nomina_semanal, ...); se dibuja el máximo de N* de las semanas completas.
`results/data/m1/negocio/sensibilidad.csv` (una fila por escenario):
    parametro, variacion, vehiculos_total, conductores_total  (más columnas opcionales, se ignoran)
    - `parametro = base`, `variacion = 0`: el escenario sin variar (obligatorio).
    - `parametro = demanda`, `variacion = -0.1 / +0.1`: la demanda multiplicada por (1 + variacion).
    - cada parámetro operativo (clave de `operacion.*`, p. ej. `ocupacion_objetivo`) con `variacion = -0.1 / +0.1`.
    `vehiculos_total` y `conductores_total` son la flota máxima y los conductores máximos del horizonte de 30 días
    (los números que se contratan), calculados igual en todos los escenarios.

Sin los archivos de negocio, (a) se dibuja con `operacion/dimensionamiento_ejemplo.csv` marcada «EJEMPLO con demanda
observada (dic-2022), no es pronóstico» y (b) se omite: no se inventa la sensibilidad. Nunca se usan datos sintéticos.
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src.viz import paleta  # noqa: E402
from src.viz.estilo import aplicar_estilo, guardar_figura  # noqa: E402
from src.viz.figs_m1_datos import NOMBRES, color_ruta  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_OPERACION = RAIZ / "results" / "data" / "m1" / "operacion"
CARPETA_NEGOCIO = RAIZ / "results" / "data" / "m1" / "negocio"
CARPETA_FIGURAS = RAIZ / "blog" / "docs" / "figures" / "m1"
ETIQUETA_EJEMPLO = "EJEMPLO con demanda observada (dic-2022), no es pronóstico"
VARIANTE_PREFERIDA = "q0.9"
BASE = "base"
DEMANDA = "demanda"
PARAMETROS_ETIQUETA = {
    "ocupacion_objetivo": "ocupación objetivo",
    "ausentismo": "ausentismo",
    "horas_operacion_h": "horas de operación",
    "jornada_efectiva_h": "jornada efectiva",
    "tiempo_ciclo_h": "tiempo de ciclo",
    "tiempo_recorrido_h": "tiempo de recorrido",
    "capacidad_pasajeros": "capacidad por vehículo",
    "umbral_segundo_conductor_h": "umbral del segundo conductor",
    DEMANDA: "demanda",
}
FUENTE_NEGOCIO = ("Fuente: Supertransporte (datos.gov.co eh75-8ah6), pronósticos de la red de M1 (AN-5) y "
                  "dimensionamiento de src/m1_demanda/operacion.py; cálculo propio.")
FUENTE_EJEMPLO = ("Fuente: Supertransporte (datos.gov.co eh75-8ah6), dimensionamiento de src/m1_demanda/operacion.py; "
                  "cálculo propio.")
NOMBRE_NEGOCIO = "m1_flota_conductores_30d.png"
NOMBRE_EJEMPLO = "m1_flota_conductores_ejemplo.png"
COLUMNAS_FLOTA = ("corredor", "ruta_id", "fecha", "vehiculos", "conductores_servicio", "conductores")


def _pie(fig, texto: str) -> None:
    fig.text(0.01, -0.01, texto, fontsize=8, color=paleta.TINTA_TENUE, ha="left", va="top")


def _nombre_corredor(corredor: str) -> str:
    ida = corredor.split(" | ")[0]
    ida_n = NOMBRES.get(ida)
    return ida_n.replace(" a ", "–") if ida_n else corredor


def _por_corredor(flota: pd.DataFrame) -> pd.DataFrame:
    """Una fila por (corredor, fecha): las dos rutas de un corredor repiten flota y conductores."""
    d = flota.copy()
    d["fecha"] = pd.to_datetime(d["fecha"])
    return d.sort_values(["corredor", "fecha", "ruta_id"]).drop_duplicates(["corredor", "fecha"]).reset_index(drop=True)


def _leer_flota(ruta: Path) -> pd.DataFrame:
    d = pd.read_csv(ruta)
    faltan = [c for c in COLUMNAS_FLOTA if c not in d.columns]
    if faltan:
        raise ValueError(f"{ruta.name} no tiene las columnas {faltan}")
    return d


def _cargar_flota(carpeta_operacion: Path, carpeta_negocio: Path) -> tuple[pd.DataFrame, str, Path, bool] | None:
    """(tabla, etiqueta de la demanda, carpeta de la nómina, es_ejemplo) o None si no hay nada que dibujar."""
    neg = Path(carpeta_negocio) / "flota_30d.csv"
    if neg.exists():
        d = _leer_flota(neg)
        if "variante" in d.columns:
            variantes = list(d["variante"].dropna().unique())
            if not variantes:
                raise ValueError(f"{neg.name}: la columna variante existe pero está vacía")
            elegida = VARIANTE_PREFERIDA if VARIANTE_PREFERIDA in variantes else variantes[0]
            d = d[d["variante"] == elegida]
            etiqueta = f"demanda: {'cuantil 0.9' if elegida == 'q0.9' else 'pronóstico puntual'}"
        else:
            etiqueta = "demanda pronosticada"
        return d, etiqueta, Path(carpeta_negocio), False
    ej = Path(carpeta_operacion) / "dimensionamiento_ejemplo.csv"
    if ej.exists():
        return _leer_flota(ej), ETIQUETA_EJEMPLO, Path(carpeta_operacion), True
    return None


def _nomina_maxima(carpeta: Path) -> dict[str, float]:
    ruta = carpeta / "nomina_semanal.csv"
    if not ruta.exists():
        return {}
    n = pd.read_csv(ruta)
    faltan = [c for c in ("corredor", "semana_completa", "nomina_semanal") if c not in n.columns]
    if faltan:
        raise ValueError(f"{ruta.name} no tiene las columnas {faltan}")
    n = n[n["semana_completa"].astype(str).str.lower() == "true"]
    return n.groupby("corredor")["nomina_semanal"].max().to_dict()


def fig_flota_conductores(flota: pd.DataFrame, etiqueta: str, nomina: dict[str, float], salida: Path,
                         es_ejemplo: bool = False) -> Path:
    """Vehículos (fila de arriba) y conductores (fila de abajo) por día, una columna por corredor."""
    d = _por_corredor(flota)
    corredores = sorted(d["corredor"].unique())
    fig, axes = plt.subplots(2, len(corredores), figsize=(4.6 * len(corredores), 6.4), sharex="col", squeeze=False)
    for j, cor in enumerate(corredores):
        g = d[d["corredor"] == cor]
        color = color_ruta(cor.split(" | ")[0])
        av, ac = axes[0, j], axes[1, j]
        av.plot(g["fecha"], g["vehiculos"], color=color, lw=1.6, marker="o", ms=3)
        av.set_title(_nombre_corredor(cor), fontsize=10, loc="left")
        ac.plot(g["fecha"], g["conductores"], color=color, lw=1.6, marker="o", ms=3, label="conductores (nómina diaria)")
        ac.plot(g["fecha"], g["conductores_servicio"], color=color, lw=1.2, ls=":", label="conductores en servicio")
        if cor in nomina:
            ac.axhline(nomina[cor], color=paleta.TINTA_SECUNDARIA, lw=1, ls="--",
                       label=f"nómina semanal N* máx. ({nomina[cor]:.0f})")
        av.set_ylabel("vehículos por día")
        ac.set_ylabel("conductores por día")
        av.set_ylim(bottom=0)
        ac.set_ylim(bottom=0)
        ac.xaxis.set_major_formatter(mdates.DateFormatter("%d-%m"))
        ac.tick_params(axis="x", rotation=45)
        ac.legend(fontsize=7, loc="lower right")
    titulo = ("Flota y conductores requeridos por día" if es_ejemplo
              else "Flota y conductores requeridos por día, 30 días pronosticados")
    fig.suptitle(f"{titulo} ({etiqueta})", fontsize=12, y=1.0)
    _pie(fig, FUENTE_EJEMPLO if es_ejemplo else FUENTE_NEGOCIO)
    fig.tight_layout()
    return guardar_figura(fig, salida / (NOMBRE_EJEMPLO if es_ejemplo else NOMBRE_NEGOCIO))


def cambios_porcentuales(sens: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Cambio % de `columna` frente al escenario base, por parámetro (`bajo`, `alto`, `influencia` = máx. |cambio|),
    ordenado de mayor a menor influencia. Un escenario sin totales (fila con `aviso`: el ±v deja el parámetro fuera de
    rango) queda NaN y no cuenta en la influencia."""
    base = sens[(sens["parametro"] == BASE)]
    if base.empty:
        raise ValueError("sensibilidad.csv necesita la fila parametro=base (variacion=0)")
    b = float(base[columna].iloc[0])
    if b == 0:
        raise ValueError(f"sensibilidad.csv: la fila base tiene {columna} = 0; no se puede calcular el cambio porcentual")
    filas = []
    for p, g in sens[sens["parametro"] != BASE].groupby("parametro", sort=False):
        neg, pos = g[g["variacion"] < 0], g[g["variacion"] > 0]
        if len(neg) != 1 or len(pos) != 1:
            raise ValueError(f"sensibilidad.csv: el parámetro {p} necesita exactamente un escenario de variación negativa y "
                             f"uno de positiva (hay {len(neg)} y {len(pos)})")
        bajo = 100.0 * (float(neg[columna].iloc[0]) - b) / b
        alto = 100.0 * (float(pos[columna].iloc[0]) - b) / b
        validos = [abs(x) for x in (bajo, alto) if not math.isnan(x)]
        filas.append({"parametro": p, "bajo": bajo, "alto": alto, "influencia": max(validos, default=0.0)})
    return pd.DataFrame(filas).sort_values("influencia", ascending=False, kind="stable").reset_index(drop=True)


def _variacion_texto(sens: pd.DataFrame) -> str:
    """Magnitud de la variación de los escenarios, tal como viene en el CSV (p. ej. «10 %»)."""
    v = sens.loc[sens["parametro"] != BASE, "variacion"].abs()
    if v.empty or v.round(6).nunique() != 1:
        raise ValueError("sensibilidad.csv: todos los escenarios deben variar en la misma magnitud (±v)")
    return f"{100.0 * float(v.iloc[0]):.0f} %"


def fig_sensibilidad(sens: pd.DataFrame, salida: Path) -> Path:
    """Tornado del cambio % de flota (izq.) y conductores (der.) con la demanda ±v como líneas verticales."""
    var = _variacion_texto(sens)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=False)
    for ax, col, titulo in zip(axes, ("vehiculos_total", "conductores_total"), ("vehículos (flota)", "conductores")):
        t = cambios_porcentuales(sens, col)
        dem = t[t["parametro"] == DEMANDA]
        t = t[t["parametro"] != DEMANDA].iloc[::-1]
        y = range(len(t))
        ax.barh(list(y), t["alto"], color=paleta.CATEGORICA[0], label=f"parámetro +{var}")
        ax.barh(list(y), t["bajo"], color=paleta.CATEGORICA[1], label=f"parámetro -{var}")
        ax.set_yticks(list(y), [PARAMETROS_ETIQUETA.get(p, p) for p in t["parametro"]])
        for yi, (_, fila) in zip(y, t.iterrows(), strict=True):
            for lado, signo in (("bajo", "-"), ("alto", "+")):
                if pd.isna(fila[lado]):
                    ax.text(0.5 if lado == "alto" else -0.5, yi, f"{signo}{var}: fuera de rango",
                            ha="left" if lado == "alto" else "right", va="center", fontsize=7.5,
                            color=paleta.TINTA_SECUNDARIA, style="italic")
        ax.axvline(0, color=paleta.TINTA, lw=0.8)
        if not dem.empty:
            ax.axvline(float(dem["alto"].iloc[0]), color=paleta.TINTA_SECUNDARIA, ls="--", lw=1.2, label=f"demanda ±{var}")
            ax.axvline(float(dem["bajo"].iloc[0]), color=paleta.TINTA_SECUNDARIA, ls="--", lw=1.2)
        ax.set_xlabel(f"cambio de {titulo} (%)")
        ax.set_title(titulo, fontsize=10, loc="left")
    fig.legend(*axes[0].get_legend_handles_labels(), fontsize=8, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.0))
    fig.suptitle(f"Sensibilidad de la flota y de los conductores a la demanda y a los parámetros operativos (±{var})",
                 fontsize=12, y=1.0)
    _pie(fig, FUENTE_NEGOCIO)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    return guardar_figura(fig, salida / "m1_sensibilidad_flota.png")


def generar(carpeta_operacion: str | Path = CARPETA_OPERACION, carpeta_negocio: str | Path = CARPETA_NEGOCIO,
            salida: str | Path = CARPETA_FIGURAS) -> list[Path]:
    """Escribe (a) con la flota de negocio o el ejemplo, y (b) solo si existe `negocio/sensibilidad.csv`."""
    cargado = _cargar_flota(Path(carpeta_operacion), Path(carpeta_negocio))
    if cargado is None:
        return []
    aplicar_estilo()
    flota, etiqueta, carpeta_nomina, es_ejemplo = cargado
    out = Path(salida)
    rutas = [fig_flota_conductores(flota, etiqueta, _nomina_maxima(carpeta_nomina), out, es_ejemplo)]
    sens = Path(carpeta_negocio) / "sensibilidad.csv"
    if sens.exists():
        rutas.append(fig_sensibilidad(pd.read_csv(sens), out))
    return rutas
