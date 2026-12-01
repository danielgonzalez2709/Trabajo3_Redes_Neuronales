"""Figuras de las redes de M1 (AN-6, Andrés): pronósticos, error por horizonte, arquitectura, curvas, búsqueda y semillas.

Solo LEE `results/data/m1/` (y `data/processed/m1/` para la demanda y el calendario) y dibuja: no entrena, no recarga `.pt`, no
importa torch y no recalcula ninguna métrica (las únicas cuentas son de presentación: media y mínimo–máximo de las semillas, el
MAE y la correlación de F11 y F13, el escalón «mejor hasta este ensayo»). Nunca lee `results/data/m1/redes/` (es de AN-3, otra
red). Cada figura es una función `fig_<nombre>(carpeta, destino, ...) -> Path`; `generar()` las escribe todas en
`blog/docs/figures/m1/m1_redes_<nombre>.png`. Las rutas se nombran con `figs_m1_datos.NOMBRES`; el color sigue al modelo
(`figs_m1_valor.color_modelo`) y solo F11 colorea por ruta. Ninguna cifra ni nombre de modelo está escrito a mano: se leen.
"""

from __future__ import annotations

import itertools
import json
import math
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from src.viz import paleta  # noqa: E402
from src.viz.estilo import aplicar_estilo, guardar_figura  # noqa: E402
from src.viz.figs_m1_datos import MESES_CORTOS, NOMBRES, color_ruta  # noqa: E402
from src.viz.figs_m1_valor import ETIQUETA_MODELO, color_modelo  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_RESULTADOS = RAIZ / "results" / "data" / "m1"
CARPETA_DATOS = RAIZ / "data" / "processed" / "m1"
CARPETA_FIGURAS = RAIZ / "blog" / "docs" / "figures" / "m1"

# Comando que genera cada insumo (se cita en el FileNotFoundError).
CMD_EXPERIMENTO = "python run.py m1 --config configs/m1/experimento.yaml"
CMD_HPO = "python run.py m1-hpo --config configs/m1/hpo.yaml"
CMD_EVALUACION = "python -m src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml"
CMD_SENSIBILIDAD = "python -m src.m1_demanda.sensibilidad_red"
CMD_DEMANDA = "python run.py m1-datos --config configs/m1/datos.yaml"
CMD_CALENDARIO = "python -m src.m1_demanda.calendario"

# Decisiones de presentación de AN-6 [DECIDIDO, Andrés, 1-dic].
DIAS_HISTORIA = 60            # F1: días de demanda real antes del origen
N_PEORES = 3                  # F13: pares (origen, ruta) con mayor MAE
BANDA = ("q0.5", "q0.9")      # F1, F1b y F13: banda entre estos dos cuantiles
LINEA_FINA = "q0.95"          # F1: cuantil dibujado como línea fina
COMPLETADA = "completada"     # `estado` de un archivo de semilla
ENSAYO_OK = "completado"      # `estado` de un ensayo de `hpo_ensayos.json`
COLOR_LSTM = paleta.CATEGORICA[6]   # GRU naranja, MLP verde, regresión azul, ingenuo amarillo: la LSTM, violeta
COLORES_ESCENARIO = [paleta.CATEGORICA[i] for i in (0, 4, 6, 3, 7, 5)]
TOLERANCIA_MEDIA = 1e-9
COBERTURAS = ("0.9", "0.95")  # F1: cuantiles cuya cobertura se cita en el pie
DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
ARTICULO = {"red_gru": "la GRU", "red_mlp": "la MLP"}   # «de la GRU», «de la MLP»; otro modelo: su rótulo sin artículo
FAMILIA_ETIQUETA = {"poisson": "Poisson", "binomial_negativa": "binomial negativa"}
FUENTE = "Fuente: elaboración propia a partir de results/data/m1/"


# ------------------------------------------------------------------------------------------------ formato y lectura
def _n(x: float, dec: int = 3) -> str:
    """Número con coma decimal."""
    return f"{x:.{dec}f}".replace(".", ",")


def _miles(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def _n_miles(x: float, dec: int = 1) -> str:
    """Coma decimal y espacio como separador de miles: 1 228,6."""
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")


def _entero(x: float) -> int:
    """Entero más cercano (la mitad se redondea alejándose de cero), igual en figuras y pies."""
    return int(math.copysign(math.floor(abs(x) + 0.5), x))


def _con_signo(x: float) -> str:
    """Entero más cercano con signo (el menos es «−») y espacio de miles: +1 479, −15 835."""
    return f"{_entero(x):+,}".replace(",", " ").replace("-", "−")


def _decimales(dec: int) -> FuncFormatter:
    return FuncFormatter(lambda v, _p: _n(v, dec))


def _formato_auto(ax, eje: str = "y") -> None:
    """Coma decimal con los decimales justos para que las marcas del eje no se repitan."""
    ejes = ax.yaxis if eje == "y" else ax.xaxis
    marcas = [m for m in ejes.get_majorticklocs() if np.isfinite(m)]
    dec = next((d for d in range(5) if all(abs(m - round(m, d)) < 1e-9 for m in marcas)), 4)
    ejes.set_major_formatter(_decimales(dec))


def _leyenda_fuera(ax, ncol: int = 1, tam: float = 8, desplazamiento: float = -0.2, **kw):
    """Leyenda bajo el eje (no tapa datos); `tight_layout` le deja sitio."""
    return ax.legend(loc="upper left", bbox_to_anchor=(0, desplazamiento), ncol=ncol, fontsize=tam, **kw)


def _cabecera(fig, titulo: str | None, asas: list | None = None, ncol: int = 1) -> None:
    """Título y leyenda general justo sobre los paneles (`tight_layout` no cuenta la leyenda y deja huecos): se mide la
    altura de los paneles tras el ajuste y se coloca la cabecera pegada a ellos."""
    fig.tight_layout()
    alto = fig.get_size_inches()[1]
    y = max(ax.get_position().y1 for ax in fig.axes) + 0.33 / alto   # deja sitio al título de los paneles
    if asas:
        fig.legend(handles=asas, loc="lower center", ncol=ncol, bbox_to_anchor=(0.5, y), fontsize=8.5)
        y += 0.36 / alto
    if titulo:
        fig.suptitle(titulo, y=y, va="bottom", fontsize=12)


def _fmt_miles(v: float, _p=None) -> str:
    return _miles(v)


def _fmt_dia(v: float, _p=None) -> str:
    d = mdates.num2date(v)
    return f"{d.day} {MESES_CORTOS[d.month - 1]}"


def _forma(forma: list) -> str:
    return "(" + ", ".join(str(x) for x in forma) + ")"


def _leer_json(ruta: Path, comando: str) -> dict:
    """JSON de resultados; si falta, FileNotFoundError con el comando que lo genera."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta {ruta}: se genera con `{comando}`")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _leer_parquet(ruta: Path, comando: str) -> pd.DataFrame:
    """Parquet de resultados o datos; si falta, FileNotFoundError con el comando que lo genera."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta {ruta}: se genera con `{comando}`")
    return pd.read_parquet(ruta)


def _png(destino: Path, nombre: str) -> Path:
    return Path(destino) / f"m1_redes_{nombre}.png"


def _lienzo(nfil: int, ncol: int, ancho: float, alto: float, **kw):
    """Aplica el estilo común y crea la figura; devuelve (figura, ejes 2D)."""
    aplicar_estilo()
    return plt.subplots(nfil, ncol, figsize=(ancho, alto), squeeze=False, **kw)


def _pie(fig, texto: str, y: float = -0.01) -> None:
    """Pie bajo los ejes, partido en líneas según el ancho de la figura (no `wrap=True`)."""
    ancho = int(fig.get_size_inches()[0] * 14)
    fig.text(0.01, y, textwrap.fill(texto, ancho), fontsize=8, color=paleta.TINTA_TENUE, ha="left", va="top")


def _oracion(texto: str) -> str:
    """Primera letra en mayúscula y punto final."""
    texto = texto.strip()
    return texto[:1].upper() + texto[1:] + ("" if texto.endswith(".") else ".")


def _con_art(modelo: str) -> str:
    """«la GRU», «la MLP» (para «de la GRU»); un modelo sin artículo conocido va con su rótulo."""
    return ARTICULO.get(modelo, _etiqueta(modelo))


def _etiqueta(modelo: str) -> str:
    return ETIQUETA_MODELO.get(modelo, modelo)


def _pct(q: str) -> str:
    """Rótulo de un cuantil: `q0.9` → `P90`."""
    return f"P{round(float(q.removeprefix('q')) * 100)}"


def _asa_banda(color: str) -> Patch:
    return Patch(color=color, alpha=0.22, label=f"banda {_pct(BANDA[0])} a {_pct(BANDA[1])}")


def _nombre_png(modelo: str) -> str:
    return modelo.removeprefix("red_")


def _rutas(df: pd.DataFrame) -> list[str]:
    """Rutas en el orden de `ruta_id` (decidido para F1, F1b, F7, F11 y F12)."""
    return sorted(set(df["ruta_id"]))


def _nombre_ruta(ruta: str) -> str:
    return NOMBRES.get(ruta, ruta)


# ------------------------------------------------------------------------------------------------ insumos compartidos
def _resumen(carpeta: Path) -> dict:
    return _leer_json(carpeta / "summary.json", CMD_EXPERIMENTO)


def _mejor_red(carpeta: Path) -> str:
    return _leer_json(carpeta / "mejor_red.json", CMD_EXPERIMENTO)["modelo"]


def _redes(resumen: dict, mejor: str | None = None) -> list[str]:
    """Modelos `red_*` de `summary.json` (la mejor primero); el resto son las referencias."""
    redes = [m for m in resumen["modelos"] if m.startswith("red_")]
    return sorted(redes, key=lambda m: (m != mejor, m))


def _referencias(resumen: dict) -> list[str]:
    """Modelos deterministas (regresión primero, la que `comparacion.referencia` nombra) en el orden del resumen."""
    refs = [m for m in resumen["modelos"] if not m.startswith("red_")]
    principal = resumen["comparacion"]["referencia"]
    return sorted(refs, key=lambda m: m != principal)


def _particion(carpeta: Path) -> dict:
    return _leer_json(carpeta / "evaluacion" / "particion.json", CMD_EVALUACION)


def _pred(carpeta: Path, modelo: str) -> pd.DataFrame:
    """`pred_test_<modelo>.parquet` con `origen` y `fecha` como Timestamp (en el archivo son `datetime.date`)."""
    p = _leer_parquet(carpeta / f"pred_test_{modelo}.parquet", CMD_EXPERIMENTO)
    return p.assign(origen=pd.to_datetime(p["origen"]), fecha=pd.to_datetime(p["fecha"]))


def _por_semilla(carpeta: Path, subcarpeta: str, red: str, n: int) -> list[dict]:
    """Los `n` archivos `<subcarpeta>/<red>_seed<k>.json` (ValueError si falta alguno); solo los de estado completada."""
    rutas = [carpeta / subcarpeta / f"{red}_seed{k}.json" for k in range(n)]
    faltan = [r.name for r in rutas if not r.is_file()]
    if faltan:
        raise ValueError(f"Faltan {len(faltan)} de {n} archivos de {subcarpeta}/ de {red} (summary.json[n_semillas]): "
                         f"{', '.join(faltan[:3])}… Se generan con `{CMD_EXPERIMENTO}`")
    datos = [_leer_json(r, CMD_EXPERIMENTO) for r in rutas]
    return [d for d in datos if d.get("estado", COMPLETADA) == COMPLETADA]


def _comprobar_media(valores: list[float], esperado: float, que: str) -> None:
    if abs(float(np.mean(valores)) - esperado) > TOLERANCIA_MEDIA:
        raise ValueError(f"La media de las semillas de {que} ({np.mean(valores)!r}) no es la de summary.json ({esperado!r})")


def _metrica_por_semilla(datos: list[dict], metrica: str) -> list[float]:
    return [d["metricas"]["TODAS"][metrica] for d in datos]


def _mase_seed0(carpeta: Path, modelo: str) -> float:
    return _leer_json(carpeta / "semillas" / f"{modelo}_seed0.json", CMD_EXPERIMENTO)["metricas"]["TODAS"]["mase"]


# ------------------------------------------------------------------------------------------------ dibujo de pronósticos
def _bloques_de_dias(dias: pd.Series) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Tramos de días consecutivos (para sombrear)."""
    f = pd.to_datetime(dias).sort_values().reset_index(drop=True)
    salida: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for d in f:
        if salida and (d - salida[-1][1]).days == 1:
            salida[-1] = (salida[-1][0], d)
        else:
            salida.append((d, d))
    return salida


def _dibujar_pronostico(ax, g: pd.DataFrame, color: str, linea_fina: bool = False) -> None:
    """Real (tinta), punto y banda q0.5–q0.9 de un tramo de filas de `pred_test` (una ruta)."""
    fechas = pd.to_datetime(g["fecha"]).to_numpy()
    ax.fill_between(fechas, g[BANDA[0]], g[BANDA[1]], color=color, alpha=0.22, lw=0)
    if linea_fina:
        ax.plot(fechas, g[LINEA_FINA], color=color, lw=0.8)
    ax.plot(fechas, g["punto"], color=color, lw=1.5)
    ax.plot(fechas, g["y"], color=paleta.TINTA, lw=1.4)


def _ejes_fecha(ax, locator) -> None:
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(FuncFormatter(_fmt_dia))
    ax.yaxis.set_major_formatter(FuncFormatter(_fmt_miles))
    ax.tick_params(axis="x", labelsize=8)


def _historia(demanda: pd.DataFrame, ruta: str, origen: pd.Timestamp) -> pd.DataFrame:
    """Los `DIAS_HISTORIA` días hasta el origen (inclusive) de una ruta, sin los días `sin_registro`."""
    d = demanda[demanda["ruta_id"] == ruta].copy()
    d["fecha"] = pd.to_datetime(d["fecha"])
    desde = origen - pd.Timedelta(days=DIAS_HISTORIA - 1)
    return d[(d["fecha"] >= desde) & (d["fecha"] <= origen) & ~d["sin_registro"].astype(bool)].sort_values("fecha")


def _cubren(carpeta: Path, resumen: dict, modelo: str) -> str:
    """Cobertura del P90 y del P95 de la semilla 0, su media de las semillas y la ruta con menor cobertura del P90."""
    s0 = _leer_json(carpeta / "semillas" / f"{modelo}_seed0.json", CMD_EXPERIMENTO)["metricas"]
    media = resumen["modelos"][modelo]["TODAS"]
    cs = [s0["TODAS"][f"cobertura_q{q}"] for q in COBERTURAS]
    ms = [media[f"cobertura_q{q}"]["media"] for q in COBERTURAS]
    nominal = [float(q) for q in COBERTURAS]
    ruta, valor = min(((r, v[f"cobertura_q{COBERTURAS[0]}"]) for r, v in s0["por_ruta"].items()), key=lambda p: p[1])
    texto = (f"Cobertura del P90 y del P95 en la semilla 0: {_n(cs[0])} y {_n(cs[1])} (nominal {_n(nominal[0], 2)} y "
             f"{_n(nominal[1], 2)}; media de {resumen['n_semillas']} semillas: {_n(ms[0])} y {_n(ms[1])})")
    if all(c > q for c, q in zip(cs, nominal, strict=True)):
        texto += ": en conjunto sobrecubren (bandas altas y anchas)" + (", pero no en todas las rutas" if valor < nominal[0] else "")
    return texto + f". La ruta con menor cobertura del P90 en la semilla 0 es {_nombre_ruta(ruta)} ({_n(valor)})."


def _pie_pronostico(carpeta: Path, resumen: dict, modelo: str, referencia: str) -> str:
    media = resumen["modelos"][modelo]["TODAS"]
    return (f"{FUENTE}pred_test_{modelo}.parquet, semillas/{modelo}_seed0.json y summary.json; demanda y calendario de "
            f"data/processed/m1/. Semilla 0 (run_id 0), fijada antes de ver resultados: su MASE de prueba es "
            f"{_n(_mase_seed0(carpeta, modelo))}, frente a {_n(media['mase']['media'])} de la media de "
            f"{resumen['n_semillas']} semillas y {_n(resumen['modelos'][referencia]['TODAS']['mase']['media'])} de "
            f"«{_etiqueta(referencia)}». {_cubren(carpeta, resumen, modelo)} Sombreado: días de fin de año del calendario; los "
            f"días sin registro no se dibujan.")


def fig_pronostico_vs_real(carpeta: Path, destino: Path, datos: Path = CARPETA_DATOS) -> Path:
    """F1: pronóstico a 30 días de la mejor red (semilla 0) desde el último origen de prueba, una ruta por panel."""
    carpeta, datos = Path(carpeta), Path(datos)
    resumen, modelo = _resumen(carpeta), _mejor_red(carpeta)
    referencia = _referencias(resumen)[0]
    origen = pd.Timestamp(max(_particion(carpeta)["origenes_prueba"]))
    origen_txt = origen.strftime("%Y-%m-%d")
    pred, ref = _pred(carpeta, modelo), _pred(carpeta, referencia)
    demanda = _leer_parquet(datos / "demanda_diaria.parquet", CMD_DEMANDA)
    cal = _leer_parquet(datos / "calendario.parquet", CMD_CALENDARIO)
    pred, ref = (p[p["origen"] == origen] for p in (pred, ref))
    rutas = _rutas(pred)
    fig, axes = _lienzo(int(np.ceil(len(rutas) / 2)), 2, 12.5, 3.1 * int(np.ceil(len(rutas) / 2)))
    color, color_ref = color_modelo(modelo), color_modelo(referencia)
    fin_anio = cal.loc[cal["fin_de_anio"].astype(bool), "fecha"]
    for ax, ruta in zip(axes.ravel(), rutas):
        g, r = pred[pred["ruta_id"] == ruta].sort_values("h"), ref[ref["ruta_id"] == ruta].sort_values("h")
        h = _historia(demanda, ruta, origen)
        ventana = (origen - pd.Timedelta(days=DIAS_HISTORIA - 1), pd.to_datetime(g["fecha"]).max())
        for ini, fin in _bloques_de_dias(fin_anio):
            if fin >= ventana[0] and ini <= ventana[1]:
                ax.axvspan(max(ini, ventana[0]) - pd.Timedelta(hours=12), min(fin, ventana[1]) + pd.Timedelta(hours=12),
                           color=paleta.EJE, alpha=0.4, lw=0)
        ax.set_xlim(ventana[0] - pd.Timedelta(hours=12), ventana[1] + pd.Timedelta(hours=12))
        ax.plot(h["fecha"].to_numpy(), h["pasajeros"], color=paleta.TINTA, lw=1.0)
        _dibujar_pronostico(ax, g, color, linea_fina=True)
        ax.plot(pd.to_datetime(r["fecha"]).to_numpy(), r["punto"], color=color_ref, lw=1.3, ls=":")
        ax.axvline(origen, color=paleta.TINTA_TENUE, lw=0.8, ls="--")
        ax.set_title(_nombre_ruta(ruta), loc="left", fontsize=10)
        _ejes_fecha(ax, mdates.AutoDateLocator(maxticks=6))
        ax.set_ylabel("pasajeros por día", fontsize=9)
    for ax in axes.ravel()[len(rutas):]:
        ax.axis("off")
    asas = [plt.Line2D([], [], color=paleta.TINTA, lw=1.4, label="real"),
            plt.Line2D([], [], color=color, lw=1.5, label=f"{_etiqueta(modelo)}: punto (semilla 0)"),
            _asa_banda(color),
            plt.Line2D([], [], color=color, lw=0.8, label=f"{_etiqueta(modelo)}: {_pct(LINEA_FINA)}"),
            plt.Line2D([], [], color=color_ref, lw=1.3, ls=":", label=f"{_etiqueta(referencia)}: punto")]
    _cabecera(fig, f"Pronóstico a {int(pred['h'].max())} días de {_con_art(modelo)} desde el origen {origen_txt}, por ruta",
              asas, ncol=5)
    _pie(fig, _pie_pronostico(carpeta, resumen, modelo, referencia))
    return guardar_figura(fig, _png(destino, "pronostico_vs_real"))


def _primeros_dias(pred: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Filas h ≤ paso de cada origen, tras comprobar que el paso entre orígenes es fijo y que los bloques de cada ruta no se
    traslapan ni dejan huecos (ValueError si no)."""
    origenes = sorted(pd.to_datetime(pred["origen"].unique()))
    pasos = sorted({(b - a).days for a, b in zip(origenes, origenes[1:], strict=False)})
    if len(pasos) != 1:
        raise ValueError(f"Los orígenes de prueba no están a un paso fijo (pasos de {pasos} días): hay hueco o traslape y no "
                         "se pegan por bloques")
    bloques = pred[pred["h"] <= pasos[0]]
    for ruta, g in bloques.groupby("ruta_id"):
        fechas = pd.to_datetime(g["fecha"]).sort_values()
        if not fechas.is_unique or set(fechas.diff().dropna().dt.days) != {1}:
            raise ValueError(f"Los bloques de {ruta} se traslapan o dejan huecos: no se pegan por bloques")
    return bloques, pasos[0]


def fig_prueba_completa(carpeta: Path, destino: Path) -> Path:
    """F1b: los días h = 1…paso de cada origen semanal de prueba pegados, real, punto y banda de la mejor red, por ruta."""
    carpeta = Path(carpeta)
    modelo = _mejor_red(carpeta)
    pred = _pred(carpeta, modelo)
    bloques, paso = _primeros_dias(pred)
    rutas = _rutas(bloques)
    fig, axes = _lienzo(len(rutas), 1, 12, 2.3 * len(rutas), sharex=True)
    n_origenes = bloques["origen"].nunique()
    for ax, ruta in zip(axes.ravel(), rutas):
        _dibujar_pronostico(ax, bloques[bloques["ruta_id"] == ruta].sort_values("fecha"), color_modelo(modelo))
        ax.set_title(_nombre_ruta(ruta), loc="left", fontsize=10)
        ax.set_ylabel("pasajeros por día", fontsize=9)
        _ejes_fecha(ax, mdates.MonthLocator())
    asas = [plt.Line2D([], [], color=paleta.TINTA, lw=1.4, label="real"),
            plt.Line2D([], [], color=color_modelo(modelo), lw=1.5, label=f"{_etiqueta(modelo)}: punto"),
            _asa_banda(color_modelo(modelo))]
    _cabecera(fig, f"Prueba completa: días 1 a {paso} de cada uno de los {n_origenes} orígenes de {_con_art(modelo)}", asas, ncol=3)
    _pie(fig, f"{FUENTE}pred_test_{modelo}.parquet (semilla 0). Los {n_origenes} orígenes están a {paso} días entre sí, así que "
              f"los bloques de los días 1 a {paso} se siguen sin huecos ni traslapes ({paso * n_origenes} días por ruta).")
    return guardar_figura(fig, _png(destino, "prueba_completa"))


# ------------------------------------------------------------------------------------------------ F2 error por horizonte
def _mase_por_h(tabla: pd.DataFrame) -> pd.Series:
    """MASE de `TODAS` por día h (h como número: en el archivo viene como texto), ordenada por h."""
    t = tabla[(tabla["agrupacion"] == "h") & (tabla["ruta_id"] == "TODAS") & (tabla["metrica"] == "mase")]
    return pd.Series(t["valor"].to_numpy(), index=t["valor_agrupacion"].astype(int).to_numpy()).sort_index()


def _cortes_de_tramo(tabla: pd.DataFrame) -> list[tuple[str, int]]:
    """(rótulo, último día) de cada tramo del archivo de métricas, en orden; el último no es un corte."""
    tramos = sorted({str(v) for v in tabla.loc[tabla["agrupacion"] == "tramo", "valor_agrupacion"]},
                    key=lambda t: int(t.split("-")[0]))
    return [(t, int(t.split("-")[1])) for t in tramos]


def _dia_de_origenes(carpeta: Path) -> str | None:
    """Día de la semana de los orígenes de prueba si es el mismo para todos (None si no)."""
    dias = {pd.Timestamp(o).weekday() for o in _particion(carpeta)["origenes_prueba"]}
    return DIAS_SEMANA[dias.pop()] if len(dias) == 1 else None


def fig_error_horizonte(carpeta: Path, destino: Path) -> Path:
    """F2: MASE de prueba por día h de las dos redes (media y rango de las semillas) y de las dos referencias."""
    carpeta = Path(carpeta)
    resumen = _resumen(carpeta)
    n = resumen["n_semillas"]
    fig, axes = _lienzo(1, 1, 10.5, 5)
    ax = axes[0, 0]
    for red in _redes(resumen, _mejor_red(carpeta)):
        datos = _por_semilla(carpeta, "semillas", red, n)
        m = np.array([d["metricas"]["por_dia"]["TODAS"]["mase"] for d in datos], dtype=float)
        h = np.arange(1, m.shape[1] + 1)
        ax.fill_between(h, m.min(axis=0), m.max(axis=0), color=color_modelo(red), alpha=0.18, lw=0)
        ax.plot(h, m.mean(axis=0), color=color_modelo(red), label=f"{_etiqueta(red)}: media de {n} semillas (banda mín.–máx.)")
    cortes: list[tuple[str, int]] = []
    for ref in _referencias(resumen):
        tabla = _leer_parquet(carpeta / "evaluacion" / f"metricas_{ref}.parquet", CMD_EVALUACION)
        s = _mase_por_h(tabla)
        ax.plot(s.index, s.to_numpy(), color=color_modelo(ref), lw=1.6, ls="--", label=f"{_etiqueta(ref)}")
        cortes = cortes or _cortes_de_tramo(tabla)
    for _rotulo, fin in cortes[:-1]:
        ax.axvline(fin + 0.5, color=paleta.TINTA_TENUE, lw=0.9, ls=":")
    ax.set_xlim(0.5, max(h) + 0.5)
    ax.set_xticks([1, *range(5, int(max(h)) + 1, 5)])
    for rotulo, _fin in cortes:
        a, b = (int(x) for x in rotulo.split("-"))
        ax.text((a + b) / 2, 0.015, f"tramo {rotulo}", transform=ax.get_xaxis_transform(), ha="center", fontsize=8,
                color=paleta.TINTA_TENUE)
    ax.set_xlabel("día h del horizonte (días después del origen)")
    ax.set_ylabel("MASE de prueba")
    ax.yaxis.set_major_formatter(_decimales(2))
    ax.set_title("Error de prueba por día del horizonte", loc="left", fontsize=12)
    ax.legend(loc="upper left", fontsize=8.5, ncol=2)
    dia = _dia_de_origenes(carpeta)
    nota = (f" Todos los orígenes de prueba caen en {dia} (particion.json), así que h y día de la semana van juntos: la oscilación "
            "de periodo 7 no es efecto del horizonte por sí solo." if dia else "")
    _pie(fig, f"{FUENTE}semillas/ (redes: media y rango mínimo–máximo de las {n} semillas) y "
              f"evaluacion/metricas_<referencia>.parquet (deterministas). Líneas punteadas verticales: cortes de los tramos "
              f"{', '.join(t for t, _ in cortes)}." + nota)
    return guardar_figura(fig, _png(destino, "error_horizonte"))


# ------------------------------------------------------------------------------------------------ F3 arquitectura
def _comprobar_parametros(a: dict, modelo: str) -> None:
    suma = sum(c["parametros"] for c in a["capas"])
    if suma != a["n_parametros"]:
        raise ValueError(f"La suma de parametros de las capas de {modelo} ({suma}) no es n_parametros ({a['n_parametros']})")


# Conexiones del diagrama: docstring y `RedDemanda._entradas_decodificador` de src/m1_demanda/redes.py (no se importa):
#   pasado → codificador → contexto;  ruta → embedding;  ruta → theta_ruta → k;
#   [contexto, embedding, escala (log estandarizado), calendario del día, h/30] → decodificador → mu y cuantiles.
PREFIJOS_CAPA = ("codificador", "embedding", "decodificador", "theta_ruta")
ENTRADAS_CONOCIDAS = ("pasado", "calendario", "ruta", "escala")
SALIDAS_CONOCIDAS = ("mu", "k", "cuantiles")
ALTO_CAPA, HUECO_CAPA = 0.6, 0.07
X_ENTRADA, X_CENTRO, X_UNION, X_DECOD, X_SALIDA = (0.1, 2.6), (3.2, 6.0), (6.5, 8.5), (9.0, 11.8), (12.3, 14.4)


def _comprobar_parametros(a: dict, modelo: str) -> None:
    suma = sum(c["parametros"] for c in a["capas"])
    if suma != a["n_parametros"]:
        raise ValueError(f"La suma de parametros de las capas de {modelo} ({suma}) no es n_parametros ({a['n_parametros']})")


def _grupos_de_capas(a: dict, modelo: str) -> dict[str, list[dict]]:
    """Capas agrupadas por prefijo del nombre; un prefijo desconocido (o un grupo vacío) es ValueError: ninguna capa se pierde."""
    grupos: dict[str, list[dict]] = {p: [] for p in PREFIJOS_CAPA}
    for c in a["capas"]:
        prefijo = c["nombre"].split(".")[0]
        if prefijo not in grupos:
            raise ValueError(f"La capa {c['nombre']!r} de {modelo} tiene un prefijo desconocido (esperados: {PREFIJOS_CAPA})")
        grupos[prefijo].append(c)
    vacios = [p for p, g in grupos.items() if not g]
    if vacios:
        raise ValueError(f"{modelo} no trae capas con prefijo {vacios}: no se puede dibujar el flujo")
    for clave, conocidas in (("entrada", ENTRADAS_CONOCIDAS), ("salida", SALIDAS_CONOCIDAS)):
        raros = sorted(set(a["formas"][clave]) - set(conocidas))
        if raros:
            raise ValueError(f"{modelo}: {clave} sin conexión conocida en el diagrama: {raros}")
    return grupos


def _caja_d(ax, x: tuple[float, float], yc: float, alto: float, texto: str, color: str, relleno: float = 0.08,
            tam: float = 8) -> None:
    """Caja redondeada en coordenadas de datos (1 unidad ≈ 1 pulgada) con el texto centrado."""
    estilo = {"boxstyle": "round,pad=0,rounding_size=0.08"}
    ax.add_patch(FancyBboxPatch((x[0], yc - alto / 2), x[1] - x[0], alto, fc=color, ec="none", alpha=relleno, **estilo))
    ax.add_patch(FancyBboxPatch((x[0], yc - alto / 2), x[1] - x[0], alto, fc="none", ec=color, lw=1.2, **estilo))
    ax.text((x[0] + x[1]) / 2, yc, texto, ha="center", va="center", fontsize=tam, color=paleta.TINTA)


def _flecha_d(ax, *puntos: tuple[float, float]) -> None:
    """Polilínea con punta de flecha en el último tramo."""
    if len(puntos) > 2:
        ax.plot(*zip(*puntos[:-1], strict=True), color=paleta.TINTA_SECUNDARIA, lw=1.2, solid_capstyle="butt")
    ax.annotate("", xy=puntos[-1], xytext=puntos[-2],
                arrowprops={"arrowstyle": "-|>", "color": paleta.TINTA_SECUNDARIA, "lw": 1.2, "shrinkA": 0, "shrinkB": 0})


def _pila_d(ax, x: tuple[float, float], y_arriba: float, capas: list[dict], color: str) -> None:
    for i, c in enumerate(capas):
        texto = f"{c['nombre']} · {c['tipo']}\nsalida {_forma(c['forma_salida'])} · parámetros: {_miles(c['parametros'])}"
        _caja_d(ax, x, y_arriba - ALTO_CAPA / 2 - i * (ALTO_CAPA + HUECO_CAPA), ALTO_CAPA, texto,
                color, 0.16 if c["parametros"] else 0.05, tam=7.5)


def _alto_pila(n: int) -> float:
    return n * (ALTO_CAPA + HUECO_CAPA) - HUECO_CAPA


def fig_arquitectura(carpeta: Path, destino: Path, modelo: str) -> Path:
    """F3: diagrama de flujo con las capas del JSON agrupadas por prefijo (forma de salida y parámetros de cada una)."""
    a = _leer_json(Path(carpeta) / "arquitectura" / f"{modelo}.json", CMD_EXPERIMENTO)
    _comprobar_parametros(a, modelo)
    g = _grupos_de_capas(a, modelo)
    color, gris = color_modelo(modelo), paleta.TINTA_SECUNDARIA
    e, d = len(g["codificador"]), len(g["decodificador"])
    formas, cfg = a["formas"], a["config_modelo"]
    activ = [x for k, v in a["activaciones"].items() for x in textwrap.fill(f"{k}: {v}", 34).split("\n")]
    alto_act = 0.2 * (len(activ) + 1.6)
    # distancias desde el borde superior del dibujo (de arriba abajo)
    o_enc, o_emb = 1.1, 1.1 + _alto_pila(e) + 0.4 + ALTO_CAPA / 2
    holgura = max(0.0, _alto_pila(d) + 0.6 - (o_emb + ALTO_CAPA / 2 + 0.45 + 0.55 + 0.3 - 0.95))
    o_esc = o_emb + ALTO_CAPA / 2 + 0.45 + holgura
    o_cal = o_esc + 0.55
    o_th = o_cal + 0.6 + ALTO_CAPA / 2
    total = max(o_th + ALTO_CAPA / 2, o_cal + 0.45 + alto_act) + 0.4
    y = lambda o: total - o  # noqa: E731
    alto_fig = total + 0.9
    fig, axes = _lienzo(1, 1, 14.4, alto_fig)
    ax = axes[0, 0]
    ax.set_position([0.005, 0.9 / alto_fig, 0.99, total / alto_fig])
    ax.axis("off")
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, total)
    # centro (codificador, embedding, theta_ruta)
    ax.text((X_CENTRO[0] + X_CENTRO[1]) / 2, y(o_enc - 0.2), f"Codificador ({cfg['tipo'].upper()}, {cfg['capas']} capas)",
            ha="center", fontsize=9, fontweight="semibold", color=paleta.TINTA)
    _pila_d(ax, X_CENTRO, y(o_enc), g["codificador"], color)
    y_enc, y_enc_fin = y(o_enc + ALTO_CAPA / 2), y(o_enc + _alto_pila(e) - ALTO_CAPA / 2)
    _pila_d(ax, X_CENTRO, y(o_emb - ALTO_CAPA / 2), g["embedding"], color)
    _pila_d(ax, X_CENTRO, y(o_th - ALTO_CAPA / 2), g["theta_ruta"], color)
    # unión y decodificador
    o_c0, o_c1 = o_enc - 0.15, o_cal + 0.3
    yc = y((o_c0 + o_c1) / 2)
    horizonte = formas["entrada"]["calendario"][1]
    _caja_d(ax, X_UNION, yc, o_c1 - o_c0, "Entrada del decodificador\npara cada día h:\n• contexto del codificador\n• embedding de la ruta"
            f"\n• escala (log estandarizado)\n• calendario del día\n• h/{horizonte}", gris, 0.05)
    ax.text((X_DECOD[0] + X_DECOD[1]) / 2, yc + _alto_pila(d) / 2 + 0.3, "Decodificador (para cada día h)", ha="center",
            fontsize=9, fontweight="semibold", color=paleta.TINTA)
    _pila_d(ax, X_DECOD, yc + _alto_pila(d) / 2, g["decodificador"], color)
    # entradas
    cajas = {"pasado": y_enc, "ruta": y(o_emb), "escala": y(o_esc), "calendario": y(o_cal)}
    for nombre, yy in cajas.items():
        _caja_d(ax, X_ENTRADA, yy, 0.5, f"{nombre}\n{_forma(formas['entrada'][nombre])}", gris, 0.06)
    # salidas
    ys = {"mu": yc + 0.55, "cuantiles": yc - 0.55, "k": y(o_th)}
    for nombre, yy in ys.items():
        _caja_d(ax, X_SALIDA, yy, 0.6, f"{nombre}\n{_forma(formas['salida'][nombre])}", gris, 0.06)
    # flechas
    _flecha_d(ax, (X_ENTRADA[1], y_enc), (X_CENTRO[0], y_enc))
    _flecha_d(ax, (X_ENTRADA[1], y(o_emb)), (X_CENTRO[0], y(o_emb)))
    _flecha_d(ax, (X_ENTRADA[1], y(o_emb)), (2.9, y(o_emb)), (2.9, y(o_th)), (X_CENTRO[0], y(o_th)))
    _flecha_d(ax, (X_CENTRO[1], y_enc_fin), (X_UNION[0], y_enc_fin))
    _flecha_d(ax, (X_CENTRO[1], y(o_emb)), (X_UNION[0], y(o_emb)))
    for nombre in ("escala", "calendario"):
        _flecha_d(ax, (X_ENTRADA[1], cajas[nombre]), (X_UNION[0], cajas[nombre]))
    _flecha_d(ax, (X_UNION[1], yc), (X_DECOD[0], yc))
    for nombre in ("mu", "cuantiles"):
        _flecha_d(ax, (X_DECOD[1], ys[nombre]), (X_SALIDA[0], ys[nombre]))
    _flecha_d(ax, (X_CENTRO[1], ys["k"]), (X_SALIDA[0], ys["k"]))
    _caja_d(ax, X_ENTRADA, y(o_cal + 0.45) - alto_act / 2, alto_act, "Activaciones\n" + "\n".join(activ), gris, 0.04)
    fig.suptitle(f"Arquitectura de {_con_art(modelo)}: {_miles(a['n_parametros'])} parámetros entrenables", y=0.985, fontsize=12)
    resto = ", ".join(f"{k} = {v}" for k, v in cfg.items())
    _pie(fig, f"{FUENTE}arquitectura/{modelo}.json (capas, formas, activaciones, parámetros y total). Conexiones: docstring y "
              f"RedDemanda._entradas_decodificador de src/m1_demanda/redes.py. «lote» es la dimensión del lote. dropout = "
              f"{_n(a['dropout'])}; configuración: {resto}.", y=0.8 / alto_fig)
    return guardar_figura(fig, _png(destino, f"arquitectura_{_nombre_png(modelo)}"))


# ------------------------------------------------------------------------------------------------ F4 curvas
def _buscar(obj, clave: str):
    """Primer valor de `clave` en un JSON anidado (None si no está)."""
    if isinstance(obj, dict):
        if clave in obj:
            return obj[clave]
        valores = obj.values()
    elif isinstance(obj, list):
        valores = obj
    else:
        return None
    for v in valores:
        hallado = _buscar(v, clave)
        if hallado is not None:
            return hallado
    return None


def _familia_de_perdida(carpeta: Path, modelo: str, jsons: list[dict]) -> str | None:
    """Familia de la NLL: de los JSON de la red si está; si no, de la ganadora de `hpo_ensayos.json` con su `modelo.tipo`."""
    for j in jsons:
        for clave in ("perdida.familia", "familia"):
            hallada = _buscar(j, clave)
            if isinstance(hallada, str) and hallada in FAMILIA_ETIQUETA:
                return hallada
    hpo = _leer_json(carpeta / "hpo_ensayos.json", CMD_HPO)
    for fam in hpo["familias"].values():
        params = fam["ganadora"]["params"]
        if params.get("modelo.tipo") == _nombre_png(modelo):
            return params.get("perdida.familia")
    return None


def _etiqueta_perdida(carpeta: Path, modelo: str, jsons: list[dict]) -> str:
    familia = _familia_de_perdida(carpeta, modelo, jsons)
    peso = next((p for p in (_buscar(j, "peso_cuantiles") for j in jsons) if isinstance(p, int | float)), None)
    nll = f"NLL {FAMILIA_ETIQUETA.get(familia, familia.replace('_', ' '))}" if familia else "NLL"
    pinball = f"{_n(peso, 2)} × pinball" if peso is not None else "pinball ponderada"
    return f"Pérdida (media por objetivo observado)\n{nll} + {pinball}"


def _pie_curvas(carpeta: Path, modelo: str, c: dict) -> str:
    part = _particion(carpeta)
    return (f"{FUENTE}curvas/{modelo}_seed<k>.json. La curva es de la corrida con datos hasta {c['fin']} (fin de la búsqueda): "
            f"se entrena con objetivos hasta esa fecha y se valida con {c['n_val']} ejemplos de "
            f"orígenes diarios entre {c['fin']} "
            f"y {part['origenes_validacion'][-1]}. La pérdida de entrenamiento (con dropout, media durante la época) y la de "
            f"validación no son directamente comparables. El modelo final "
            f"se reentrena desde cero hasta {part['fin_entrenamiento']} "
            f"con {c['mejor_epoca']} épocas (la mejor de esta semilla) y sin validación.")


def fig_curvas(carpeta: Path, destino: Path, modelo: str) -> Path:
    """F4: curvas de la semilla 0 (train y validación, mejor época y parada) y las de validación de todas las semillas."""
    carpeta = Path(carpeta)
    n = _resumen(carpeta)["n_semillas"]
    curvas = _por_semilla(carpeta, "curvas", modelo, n)
    c0 = curvas[0]
    color = color_modelo(modelo)
    fig, axes = _lienzo(1, 2, 12, 4.6)
    ax1, ax2 = axes[0]
    epocas = np.arange(1, len(c0["perdida_val"]) + 1)
    ax1.plot(epocas, c0["perdida_train"], color=color, label="entrenamiento (media durante la época)")
    ax1.plot(epocas, c0["perdida_val"], color=paleta.TINTA, label="validación")
    ax1.axvline(c0["mejor_epoca"], color=paleta.TINTA, lw=1.2, ls="--", label=f"mejor época ({c0['mejor_epoca']})")
    ax1.axvline(c0["epoca_parada"], color=paleta.TINTA_TENUE, lw=1.4, ls=":",
                label=f"parada temprana (época {c0['epoca_parada']}; paciencia {c0['paciencia']})")
    ax1.set_title("Semilla 0", loc="left", fontsize=11)
    ax1.legend(loc="upper right", fontsize=8, frameon=True, facecolor=paleta.SUPERFICIE, edgecolor=paleta.EJE, framealpha=0.92)
    for c in curvas:
        e = np.arange(1, len(c["perdida_val"]) + 1)
        ax2.plot(e, c["perdida_val"], color=color, lw=0.8, alpha=0.55)
    ax2.scatter([c["mejor_epoca"] for c in curvas], [c["perdida_val"][c["mejor_epoca"] - 1] for c in curvas], s=16, color=color,
                edgecolor=paleta.TINTA, linewidth=0.5, zorder=3)
    mejores = [c["mejor_epoca"] for c in curvas]
    ax2.set_title(f"Validación de las {len(curvas)} semillas: mejor época entre {min(mejores)} y {max(mejores)}", loc="left",
                  fontsize=11)
    ax1.set_ylabel(_etiqueta_perdida(carpeta, modelo, [_leer_json(carpeta / "arquitectura" / f"{modelo}.json", CMD_EXPERIMENTO),
                                                       c0]))
    for ax in (ax1, ax2):
        ax.set_xlabel("época")
        _formato_auto(ax)
    ax1.yaxis.label.set_size(9)
    _cabecera(fig, f"Curvas de aprendizaje de {_con_art(modelo)}")
    _pie(fig, _pie_curvas(carpeta, modelo, c0))
    return guardar_figura(fig, _png(destino, f"curvas_{_nombre_png(modelo)}"))


# ------------------------------------------------------------------------------------------------ F5 búsqueda
def _color_tipo(tipo: str) -> str:
    return COLOR_LSTM if tipo == "lstm" else color_modelo(f"red_{tipo}")


def _etiqueta_tipo(tipo: str) -> str:
    return ETIQUETA_MODELO.get(f"red_{tipo}", tipo.upper())


def _titulo_familia(nombre: str, ensayos: list[dict]) -> str:
    """«Familia MLP» o «Familia secuencial (GRU y LSTM)»: los tipos salen de los ensayos."""
    tipos = sorted({e["params"]["modelo.tipo"] for e in ensayos})
    if len(tipos) == 1:
        return f"Familia {_etiqueta_tipo(tipos[0])}"
    return f"Familia {nombre} ({' y '.join(_etiqueta_tipo(x) for x in tipos)})"


def _panel_busqueda(ax, nombre: str, fam: dict, presupuesto: dict) -> None:
    ensayos = sorted(fam["ensayos"], key=lambda e: e["numero"])
    ok = [e for e in ensayos if e["estado"] == ENSAYO_OK and e.get("valor") is not None]
    for tipo in sorted({e["params"]["modelo.tipo"] for e in ok}):
        g = [e for e in ok if e["params"]["modelo.tipo"] == tipo]
        ax.scatter([e["numero"] for e in g], [e["valor"] for e in g], s=26, color=_color_tipo(tipo), edgecolor=paleta.TINTA,
                   linewidth=0.4, zorder=3, label=f"{_etiqueta_tipo(tipo)}: ensayo")
    ax.step([e["numero"] for e in ok], np.minimum.accumulate([e["valor"] for e in ok]), where="post", color=paleta.TINTA_TENUE,
            lw=1.4, label="mejor hasta este ensayo")
    otros = [e for e in ensayos if e not in ok]
    if otros:
        ax.scatter([e["numero"] for e in otros], [e["valor"] if e.get("valor") is not None else 0.02 for e in otros], marker="x",
                   s=40, color=paleta.CATEGORICA[7], zorder=4, label="ensayo no completado",
                   transform=ax.transData if all(e.get("valor") is not None for e in otros) else ax.get_xaxis_transform())
    top = fam["top3_reevaluacion"]
    for i, t in enumerate(top):
        ax.errorbar(t["numero"], t["mase_media"], yerr=t["desviacion"], fmt="s", mfc="none", color=paleta.TINTA,
                    capsize=3, lw=1.1,
                    ms=13, zorder=7, label=(f"reevaluación del top {len(top)}: media ± desviación de {len(t['semillas'])} semillas"
                                           if i == 0 else None))
    g = fam["ganadora"]
    ax.plot(g["numero"], g["mase_media"], marker="*", ms=10, ls="none", color=_color_tipo(g["params"]["modelo.tipo"]),
            mec=paleta.TINTA, mew=0.8, zorder=6, label=f"ganadora (ensayo {g['numero']})")
    ax.set_title(f"{_titulo_familia(nombre, ensayos)}: {presupuesto['n_configuraciones']} configuraciones, "
                 f"{_n(presupuesto['tiempo_total_s'] / 60, 0)} min",
                 loc="left", fontsize=11)
    ax.set_xlabel("ensayo (orden de Optuna)")
    ax.yaxis.set_major_formatter(_decimales(2))
    _leyenda_fuera(ax, tam=7.5)


def fig_busqueda(carpeta: Path, destino: Path) -> Path:
    """F5: MASE de validación de cada ensayo, mejor hasta ahora, top 3 reevaluado y ganadora, un panel por familia."""
    hpo = _leer_json(Path(carpeta) / "hpo_ensayos.json", CMD_HPO)
    familias = hpo["familias"]
    fig, axes = _lienzo(1, len(familias), 6.4 * len(familias), 4.8)
    for ax, (nombre, fam) in zip(axes[0], familias.items()):
        _panel_busqueda(ax, nombre, fam, hpo["presupuesto"][nombre])
    for ax in axes[0]:
        ax.set_ylabel("MASE de validación")
    _cabecera(fig, "Búsqueda de hiperparámetros (Optuna, TPE) de las redes")
    _pie(fig, f"{FUENTE}hpo_ensayos.json. La MASE de validación es optimista (la época y la configuración se eligen con esos "
              "días): ordena configuraciones, no se compara con la prueba.")
    return guardar_figura(fig, _png(destino, "busqueda"))


# ------------------------------------------------------------------------------------------------ F6 y F7 semillas
def _jitter(n: int) -> np.ndarray:
    """Desplazamientos horizontales deterministas (sin azar) para que los puntos de una caja no se tapen."""
    return ((np.arange(n) % 5) - 2) * 0.045


def _caja_semillas(ax, pos: float, valores: list[float], color: str, media: float) -> None:
    caja = ax.boxplot([valores], positions=[pos], widths=0.5, patch_artist=True, showfliers=False,
                      medianprops={"color": paleta.TINTA, "lw": 1.5}, whiskerprops={"color": color}, capprops={"color": color})
    caja["boxes"][0].set(facecolor=color, alpha=0.3, edgecolor=color)
    ax.scatter(pos + _jitter(len(valores)), valores, s=14, color=color, edgecolor=paleta.TINTA, linewidth=0.4, zorder=3)
    ax.scatter([pos], [media], marker="D", s=42, color=paleta.SUPERFICIE, edgecolor=paleta.TINTA, zorder=4)


def _frase_pinball(redes: list[str], medias: dict[str, float], por_encima: dict[str, int], n: int, ref: float,
                   nombre_ref: str) -> str:
    """Título del panel del P90: la media de cada red frente a la referencia y cuántas semillas quedan por encima."""
    partes = [f"{_etiqueta(r)}: media {_n(medias[r], 1)} ({'por encima, peor' if medias[r] > ref else 'por debajo, mejor'}), "
              f"{por_encima[r]} de {n} semillas por encima" for r in redes]
    return textwrap.fill(f"Pinball del P90 de prueba. {'; '.join(partes)}; {nombre_ref}: {_n(ref, 1)}", 62)


def fig_cajas_semillas(carpeta: Path, destino: Path) -> Path:
    """F6: MASE y pinball del P90 de prueba de las semillas de cada red (cajas con los puntos) y las dos referencias."""
    carpeta = Path(carpeta)
    resumen = _resumen(carpeta)
    n = resumen["n_semillas"]
    redes, refs = _redes(resumen, _mejor_red(carpeta)), _referencias(resumen)
    datos = {r: _por_semilla(carpeta, "semillas", r, n) for r in redes}
    fig, axes = _lienzo(1, 2, 12, 5)
    medias_pinball: dict[str, float] = {}
    ref = resumen["comparacion"]["referencia"]
    ref_p90 = resumen["modelos"][ref]["TODAS"]["pinball_q0.9"]["media"]
    por_encima: dict[str, int] = {}
    for ax, metrica in zip(axes[0], ("mase", "pinball_q0.9")):
        for pos, red in enumerate(redes, start=1):
            valores = _metrica_por_semilla(datos[red], metrica)
            media = resumen["modelos"][red]["TODAS"][metrica]["media"]
            _comprobar_media(valores, media, f"{red} ({metrica})")
            _caja_semillas(ax, pos, valores, color_modelo(red), media)
            if metrica != "mase":
                medias_pinball[red] = media
                por_encima[red] = sum(v > ref_p90 for v in valores)
        for otra, estilo in zip(refs, ("--", ":")):
            v = resumen["modelos"][otra]["TODAS"][metrica]["media"]
            dec = 3 if metrica == "mase" else 1
            ax.axhline(v, color=color_modelo(otra), lw=1.6, ls=estilo, label=f"{_etiqueta(otra)}: {_n(v, dec)}")
        ax.set_xticks(range(1, len(redes) + 1), [_etiqueta(r) for r in redes])
        ax.yaxis.set_major_formatter(_decimales(2 if metrica == "mase" else 0))
        _leyenda_fuera(ax, tam=8, desplazamiento=-0.1, title="◇ = media de las semillas", title_fontsize=8, alignment="left")
    axes[0, 0].set_title(f"MASE de prueba ({n} semillas por red)", loc="left", fontsize=11)
    axes[0, 1].set_title(_frase_pinball(redes, medias_pinball, por_encima, n, ref_p90, _etiqueta(ref).lower()), loc="left",
                         fontsize=9.5)
    axes[0, 0].set_ylabel("MASE de prueba")
    axes[0, 1].set_ylabel("pinball del P90 de prueba")
    fig.tight_layout()
    _pie(fig, f"{FUENTE}semillas/ y summary.json. Cada punto es una semilla; la caja va del primer al tercer cuartil "
              "y la raya es "
              "la mediana. Las referencias son deterministas (una sola corrida).")
    return guardar_figura(fig, _png(destino, "cajas_semillas"))


def fig_mase_por_ruta(carpeta: Path, destino: Path) -> Path:
    """F7: cajas de la MASE de prueba por ruta de las dos redes (todas las semillas) con la regresión como marca."""
    carpeta = Path(carpeta)
    resumen = _resumen(carpeta)
    n = resumen["n_semillas"]
    redes, ref = _redes(resumen, _mejor_red(carpeta)), resumen["comparacion"]["referencia"]
    datos = {r: _por_semilla(carpeta, "semillas", r, n) for r in redes}
    rutas = _rutas(pd.DataFrame({"ruta_id": list(datos[redes[0]][0]["metricas"]["por_ruta"])}))
    fig, axes = _lienzo(1, 1, 12, 5)
    ax = axes[0, 0]
    ancho = 0.8 / len(redes)
    for j, red in enumerate(redes):
        pos = np.arange(len(rutas)) + (j - (len(redes) - 1) / 2) * ancho
        for p, ruta in zip(pos, rutas):
            valores = [d["metricas"]["por_ruta"][ruta]["mase"] for d in datos[red]]
            caja = ax.boxplot([valores], positions=[p], widths=ancho * 0.85, patch_artist=True, showfliers=True,
                              medianprops={"color": paleta.TINTA, "lw": 1.3}, whiskerprops={"color": color_modelo(red)},
                              capprops={"color": color_modelo(red)}, flierprops={"markersize": 3})
            caja["boxes"][0].set(facecolor=color_modelo(red), alpha=0.4, edgecolor=color_modelo(red))
    ax.scatter(np.arange(len(rutas)), [resumen["modelos"][ref]["por_ruta"][r]["mase"]["media"] for r in rutas], marker="_", s=900,
               color=color_modelo(ref), linewidths=2.4, zorder=4)
    ax.set_xticks(np.arange(len(rutas)), [textwrap.fill(_nombre_ruta(r), 12) for r in rutas])
    ax.set_ylabel("MASE de prueba por ruta")
    ax.yaxis.set_major_formatter(_decimales(2))
    asas = [Patch(facecolor=color_modelo(r), alpha=0.5, label=f"{_etiqueta(r)} ({n} semillas)") for r in redes]
    marca = plt.Line2D([], [], marker="_", ms=14, mew=2.4, ls="none", color=color_modelo(ref),
                       label=f"{_etiqueta(ref)} (determinista)")
    _leyenda_fuera(ax, ncol=3, tam=8.5, desplazamiento=-0.2, handles=[*asas, marca], handletextpad=1.2)
    ax.set_title("MASE de prueba por ruta: dispersión entre semillas de las redes y regresión", loc="left", fontsize=12)
    fig.tight_layout()
    _pie(fig, f"{FUENTE}semillas/ (MASE de cada ruta, escala de train de esa ruta) y summary.json. Cada caja resume las {n} "
              "semillas de una red: va del primer al tercer cuartil, la raya es la mediana, los bigotes llegan hasta 1,5 veces el "
              "rango intercuartílico y los círculos son semillas fuera de los bigotes.")
    return guardar_figura(fig, _png(destino, "mase_por_ruta"))


# ------------------------------------------------------------------------------------------------ F11 y F13
def fig_predichos_vs_observados(carpeta: Path, destino: Path) -> Path:
    """F11: pronóstico puntual contra observado de los orígenes de prueba (mejor red y regresión), color por ruta."""
    carpeta = Path(carpeta)
    resumen, modelo = _resumen(carpeta), _mejor_red(carpeta)
    modelos = [modelo, resumen["comparacion"]["referencia"]]
    preds = {m: _pred(carpeta, m).dropna(subset=["y", "punto"]) for m in modelos}
    tope = max(float(max(p["y"].max(), p["punto"].max())) for p in preds.values()) * 1.04
    fig, axes = _lienzo(1, 2, 12, 5.8)
    for ax, m in zip(axes[0], modelos):
        d = preds[m]
        for ruta in _rutas(d):
            g = d[d["ruta_id"] == ruta]
            ax.scatter(g["punto"], g["y"], s=7, alpha=0.5, color=color_ruta(ruta), linewidths=0)
        ax.plot([0, tope], [0, tope], color=paleta.TINTA_TENUE, lw=1.0, ls="--")
        r = float(np.corrcoef(d["punto"], d["y"])[0, 1])
        mae = float((d["y"] - d["punto"]).abs().mean())
        ax.set_title(f"{_etiqueta(m)}: r de Pearson = {_n(r)} · MAE = {_n_miles(mae, 1)}", loc="left", fontsize=11)
        ax.set(xlim=(0, tope), ylim=(0, tope), aspect="equal", xlabel="pronóstico puntual (pasajeros por día)")
        ax.xaxis.set_major_formatter(FuncFormatter(_fmt_miles))
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_miles))
    axes[0, 0].set_ylabel("pasajeros observados por día")
    asas = [plt.Line2D([], [], marker="o", ls="none", color=color_ruta(r), label=_nombre_ruta(r)) for r in _rutas(preds[modelo])]
    _cabecera(fig, None, asas, ncol=len(asas))
    _pie(fig, f"{FUENTE}pred_test_<modelo>.parquet (semilla 0 de la red). Cada punto es un día y un origen de prueba (los "
              "días se "
              "repiten entre orígenes que se traslapan); solo prueba, sin predicciones de train. La recta punteada es y = x; r y "
              "MAE se calculan con estas mismas filas.")
    return guardar_figura(fig, _png(destino, "predichos_vs_observados"))


def _traslapes(pares: list[tuple[str, str]], horizonte: int) -> list[tuple[str, str, str, int]]:
    """De los pares (ruta, origen), los de una misma ruta cuyos horizontes se cruzan: (ruta, origen_a, origen_b, días)."""
    salida = []
    for (ra, a), (rb, b) in itertools.combinations(sorted(pares, key=lambda p: (p[0], p[1])), 2):
        dias = horizonte - abs((pd.Timestamp(b) - pd.Timestamp(a)).days)
        if ra == rb and dias > 0:
            salida.append((ra, a, b, dias))
    return salida


def _pie_peores(modelo: str, peores: list[tuple[str, str]], horizonte: int) -> str:
    rutas = sorted({r for r, _ in peores})
    texto = (f"{FUENTE}pred_test_{modelo}.parquet (semilla 0). Los {len(peores)} pares (origen, ruta) con mayor MAE de sus "
             f"{horizonte} días. ")
    if len(rutas) == 1:
        texto += f"Los {len(peores)} son de la ruta {_nombre_ruta(rutas[0])}. "
    cruces = _traslapes(peores, horizonte)
    if cruces:
        lista = "; ".join(f"{_nombre_ruta(r)}, {a} y {b} ({d} días)" for r, a, b, d in cruces)
        texto += f"Pares que se traslapan en días: {lista}."
    return texto


def fig_peores_pronosticos(carpeta: Path, destino: Path) -> Path:
    """F13: los pares (origen, ruta) de la mejor red con mayor MAE de sus 30 días, con real, punto y banda."""
    carpeta = Path(carpeta)
    modelo = _mejor_red(carpeta)
    pred = _pred(carpeta, modelo)
    mae = (pred.assign(e=(pred["y"] - pred["punto"]).abs()).groupby(["origen", "ruta_id"])["e"].mean()
           .sort_values(ascending=False, kind="stable").head(N_PEORES))
    fig, axes = _lienzo(1, len(mae), 5.2 * len(mae), 4.2)
    for ax, ((origen, ruta), valor) in zip(axes[0], mae.items()):
        g = pred[(pred["origen"] == origen) & (pred["ruta_id"] == ruta)].sort_values("h")
        _dibujar_pronostico(ax, g, color_modelo(modelo))
        ax.set_title(f"{_nombre_ruta(ruta)}, origen {origen:%Y-%m-%d}\nMAE = {_n_miles(valor, 1)} pasajeros por día", loc="left",
                     fontsize=10)
        _ejes_fecha(ax, mdates.AutoDateLocator(maxticks=5))
    axes[0, 0].set_ylabel("pasajeros por día")
    asas = [plt.Line2D([], [], color=paleta.TINTA, lw=1.4, label="real"),
            plt.Line2D([], [], color=color_modelo(modelo), lw=1.5, label=f"{_etiqueta(modelo)}: punto"),
            _asa_banda(color_modelo(modelo))]
    _cabecera(fig, f"Los {len(mae)} peores pronósticos de {_con_art(modelo)} en la prueba", asas, ncol=3)
    _pie(fig, _pie_peores(modelo, [(r, f"{o:%Y-%m-%d}") for o, r in mae.index], int(pred["h"].max())))
    return guardar_figura(fig, _png(destino, "peores_pronosticos"))


# ------------------------------------------------------------------------------------------------ F12 sensibilidad
def fig_sensibilidad_calendario(carpeta: Path, destino: Path) -> Path:
    """F12: pronóstico base de la red y el de cada escenario de calendario apagado (solo los activos en la ruta), por ruta."""
    s = _leer_json(Path(carpeta) / "sensibilidad_red.json", CMD_SENSIBILIDAD)
    fechas = pd.to_datetime(s["fechas"]).to_numpy()
    rutas = _rutas(pd.DataFrame({"ruta_id": list(s["pronosticos"])}))
    colores = {e["id"]: COLORES_ESCENARIO[i % len(COLORES_ESCENARIO)] for i, e in enumerate(s["escenarios"])}
    fig, axes = _lienzo(int(np.ceil(len(rutas) / 2)), 2, 12.5, 3.2 * int(np.ceil(len(rutas) / 2)))
    for ax, ruta in zip(axes.ravel(), rutas):
        ax.plot(fechas, s["pronosticos"][ruta]["base"]["punto"], color=color_modelo(s["modelo"]), lw=2.0,
                label=f"{_etiqueta(s['modelo'])}: base")
        for e in s["escenarios"]:
            dias = e["dias_activos"][ruta]
            if dias > 0:
                dif = s["diferencia_total_punto"][ruta][e["id"]]
                ax.plot(fechas, s["pronosticos"][ruta][e["id"]]["punto"], color=colores[e["id"]], lw=1.4, ls="--",
                        label=f"{e['etiqueta']} ({dias} días): {_con_signo(dif)} pasajeros en {len(fechas)} días")
        ax.set_title(_nombre_ruta(ruta), loc="left", fontsize=10)
        ax.set_ylabel("pronóstico puntual (pasajeros por día)", fontsize=8.5)
        bajo, alto = ax.get_ylim()
        ax.set_ylim(bajo, alto + 0.55 * (alto - bajo))   # holgura arriba para la leyenda
        ax.legend(loc="upper left", fontsize=7)
        _ejes_fecha(ax, mdates.AutoDateLocator(maxticks=6))
    for ax in axes.ravel()[len(rutas):]:
        ax.axis("off")
    inertes = [e["etiqueta"] for e in s["escenarios"] if all(v == 0 for v in e["dias_activos"].values())]
    sin_efecto = (f" Escenarios sin efecto posible: 0 días en el horizonte ({', '.join(inertes)})." if inertes else "")
    _cabecera(fig, f"Sensibilidad de {_con_art(s['modelo'])} al calendario: pronóstico desde {s['origen']} apagando entradas")
    _pie(fig, f"{FUENTE}sensibilidad_red.json (run_id {s['run_id']}). Muestra lo que la red aprendió del calendario; no es un "
              f"efecto causal. {_oracion(s['alcance'])} Diferencia = Σ(escenario − base) del pronóstico puntual "
              f"en {len(fechas)} días." + sin_efecto)
    return guardar_figura(fig, _png(destino, "sensibilidad_calendario"))


# ------------------------------------------------------------------------------------------------ conjunto
def generar(carpeta_resultados: str | Path | None = None, carpeta_figuras: str | Path | None = None,
            carpeta_datos: str | Path | None = None) -> list[Path]:
    """Escribe todas las figuras de las redes y devuelve sus rutas. Faltan insumos → FileNotFoundError con el comando.

    Orden: F1, F2, F3, F4, F5, F6, F11, F13, F12, F1b, F7. No se llama desde `run.py figures`.
    """
    res = Path(carpeta_resultados) if carpeta_resultados is not None else CARPETA_RESULTADOS
    out = Path(carpeta_figuras) if carpeta_figuras is not None else CARPETA_FIGURAS
    datos = Path(carpeta_datos) if carpeta_datos is not None else CARPETA_DATOS
    aplicar_estilo()
    redes = _redes(_resumen(res), _mejor_red(res))
    rutas = [fig_pronostico_vs_real(res, out, datos), fig_error_horizonte(res, out)]
    rutas += [fig_arquitectura(res, out, r) for r in redes]
    rutas += [fig_curvas(res, out, r) for r in redes]
    rutas += [fig_busqueda(res, out), fig_cajas_semillas(res, out), fig_predichos_vs_observados(res, out),
              fig_peores_pronosticos(res, out), fig_sensibilidad_calendario(res, out), fig_prueba_completa(res, out),
              fig_mase_por_ruta(res, out)]
    return rutas
