"""Figuras del valor del pronóstico de M1 (AN-7, Andrés): costo contra r y frontera sobrantes–sin atender.

Lee solo `results/data/m1/valor_pronostico/` (lo escribe `python -m src.m1_demanda.valor_pronostico`; los modelos no dibujan, núcleo
§4.1) y guarda en `blog/docs/figures/m1/`. Si todavía no hay resultados devuelve `[]` sin error. No se escribe ninguna cifra a mano:
todo sale de `resumen.json` y `curva_costo.csv`. Los costos no tienen fuente oficial: r es una razón que varía y el r por defecto de
`operacion.yaml` se marca como «supuesto, sin cifra oficial». El color sigue al modelo, nunca a la posición en la figura.
"""

from __future__ import annotations

import json
import zlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from src.viz import paleta  # noqa: E402
from src.viz.estilo import aplicar_estilo, guardar_figura  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_RESULTADOS = RAIZ / "results" / "data" / "m1" / "valor_pronostico"
CARPETA_FIGURAS = RAIZ / "blog" / "docs" / "figures" / "m1"
NOMBRE_CURVA = "m1_valor_curva_costo.png"
NOMBRE_FRONTERA = "m1_valor_frontera.png"
# El color sigue al modelo (índices de paleta.CATEGORICA); un modelo nuevo toma un color estable por su nombre.
COLOR_MODELO = {"regresion_calendario": 0, "red_gru": 1, "red_mlp": 2, "ingenuo_estacional": 3}
ETIQUETA_MODELO = {"regresion_calendario": "Regresión con calendario", "red_gru": "GRU", "red_mlp": "MLP",
                   "ingenuo_estacional": "Ingenuo estacional"}
ETIQUETA_OPCION = {"punto": "puntual", "q0.5": "P50", "q0.75": "P75", "q0.9": "P90", "q0.95": "P95"}
MARCADOR_OPCION = {"punto": "o", "q0.5": "s", "q0.75": "^", "q0.9": "D", "q0.95": "v"}
ANCHO_PRINCIPAL, ANCHO_APP = 2.0, 0.9
FACTOR_MARGEN_SUPERIOR = 4.0   # holgura (en escala log) sobre la curva más alta para que los rótulos de r* no toquen el borde
ESTILO_OPCION = {"punto": "-", "q0.9": "--"}
FUENTE = ("Fuente: pronósticos de la prueba de AN-5 (40 planes de 30 días), dimensionamiento de src/m1_demanda/operacion.py; "
          "cálculo propio. Los costos no tienen fuente oficial: r es una razón que varía.")


def color_modelo(modelo: str) -> str:
    i = COLOR_MODELO.get(modelo, zlib.crc32(modelo.encode()))
    return paleta.CATEGORICA[i % len(paleta.CATEGORICA)]


def _coma(texto: str) -> str:
    return texto.replace(".", ",")


def _fmt_r(v: float, _pos=None) -> str:
    return _coma(f"{v:g}")


def _fmt_miles(v: float, _pos=None) -> str:
    return f"{v:,.0f}".replace(",", " ")


def _etiqueta(modelo: str, roles: dict) -> str:
    base = ETIQUETA_MODELO.get(modelo, modelo)
    return f"{base} (mejor red)" if roles.get(modelo) == "mejor_red" else base


def _pie(fig, texto: str) -> None:
    fig.text(0.01, -0.02, texto, fontsize=8, color=paleta.TINTA_TENUE, ha="left", va="top", wrap=True)


def _fuente_de(modelo: str, roles: dict, resumen: dict) -> str:
    """`determinista` para las referencias y la media de las semillas para las redes (cifras de resumen.json)."""
    return resumen["fuentes"]["media"] if roles[modelo] in ("mejor_red", "otra_red") else resumen["fuentes"]["referencias"]


def fig_curva_costo(resumen: dict, curva: pd.DataFrame, salida: Path) -> Path:
    """Costo total (r · sin atender B + sobrantes) contra r, en escala log, de la mejor red (media de las semillas) y de la
    regresión con calendario, con el pronóstico puntual y con el P90; r* y el r por defecto como líneas verticales."""
    roles = resumen["roles"]
    mejor, ref = resumen["mejor_red"], resumen["referencia_principal"]
    o_punto, o_alta = resumen["opcion_punto"], resumen["opcion_alta"]
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    for modelo in (ref, mejor):
        fuente = _fuente_de(modelo, roles, resumen)
        for o in (o_punto, o_alta):
            g = curva[(curva["modelo"] == modelo) & (curva["fuente"] == fuente) & (curva["opcion"] == o)].sort_values("r")
            nombre = _etiqueta(modelo, roles) + (f", media de {resumen['n_semillas']} semillas" if modelo == mejor else "")
            ax.plot(g["r"], g["costo"], color=color_modelo(modelo), ls=ESTILO_OPCION.get(o, ":"), lw=2,
                    label=f"{nombre}: {ETIQUETA_OPCION.get(o, o)}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ymin, ymax = ax.get_ylim()
    ax.set_ylim(ymin, ymax * FACTOR_MARGEN_SUPERIOR)
    for modelo in (ref, mejor):
        c = resumen["cruces"][modelo][_fuente_de(modelo, roles, resumen)][f"{o_punto}_a_{o_alta}"]
        if c["r_estrella"] is None:
            continue
        r = c["r_estrella"]
        ax.axvline(r, color=color_modelo(modelo), lw=1, ls=":")
        ax.text(r, ymax * FACTOR_MARGEN_SUPERIOR, f" r* {_coma(f'{r:.3f}')}", rotation=90, va="top", ha="left", fontsize=8,
                color=paleta.TINTA_SECUNDARIA)
    rd = resumen["r_defecto"]["valor"]
    ax.axvline(rd, color=paleta.TINTA_TENUE, lw=1.4, ls="-.")
    ax.text(rd, ax.get_ylim()[1], f" r por defecto = {_coma(f'{rd:g}')}\n (supuesto, sin cifra oficial)", va="top", ha="left",
            fontsize=8, color=paleta.TINTA_SECUNDARIA)
    ax.set_xlabel("r = costo de un pasajero sin atender / costo de un vehículo-día sobrante\n(escala logarítmica)")
    ax.set_ylabel("costo = r · sin atender + sobrantes\n(vehículos-día, escala logarítmica)")
    ax.xaxis.set_major_formatter(FuncFormatter(_fmt_r))
    ax.yaxis.set_major_formatter(FuncFormatter(_fmt_miles))
    ax.set_title("Costo de planear con el pronóstico puntual o con el P90 según el valor de r", loc="left", fontsize=12)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 0.88), fontsize=8)
    _pie(fig, FUENTE + " Líneas verticales de puntos: r* donde el P90 empieza a costar menos que el puntual.")
    fig.tight_layout()
    return guardar_figura(fig, salida / NOMBRE_CURVA)


def fig_frontera(resumen: dict, salida: Path) -> Path:
    """Frontera: vehículos-día sobrantes (x) contra pasajeros sin atender B (y), en escala log; una línea por modelo que une sus 5 opciones
    (marcador = opción). Las redes con la media de las semillas; la mejor red también con la semilla de la app (puntos)."""
    roles = resumen["roles"]
    opciones = resumen["opciones"]
    f = resumen["frontera"]
    fig, ax = plt.subplots(figsize=(9.6, 5.8))
    for modelo in resumen["modelos"]:
        color = color_modelo(modelo)
        es_red = roles[modelo] in ("mejor_red", "otra_red")
        # (fuente, es_la_principal): la media de las semillas (o el determinista) va en trazo grueso; la semilla de la app, de punto
        fuentes = [(resumen["fuentes"]["media"] if es_red else resumen["fuentes"]["referencias"], True)]
        if roles[modelo] == "mejor_red":
            fuentes.append((resumen["fuentes"]["app"], False))      # solo la mejor red está en la app
        for fuente, principal in fuentes:
            pts = f[modelo][fuente]
            orden = sorted(opciones, key=lambda o, pts=pts: pts[o]["sobrantes"])     # frontera: de menos a más sobrantes
            xs, ys = [pts[o]["sobrantes"] for o in orden], [pts[o]["sin_atender_B"] for o in orden]
            if principal:
                etiqueta = _etiqueta(modelo, roles) + (f", media de {resumen['n_semillas']} semillas" if es_red else "")
            else:
                etiqueta = f"{ETIQUETA_MODELO.get(modelo, modelo)}, {fuente.replace('_', ' ')} (la de la app)"
            ax.plot(xs, ys, color=color, lw=ANCHO_PRINCIPAL if principal else ANCHO_APP, ls="-" if principal else ":",
                    label=etiqueta)
            for o, x, y in zip(orden, xs, ys, strict=True):
                ax.plot(x, y, marker=MARCADOR_OPCION.get(o, "o"), ms=7 if principal else 4, color=color, ls="none")
    ax.set_xscale("log")
    ax.set_yscale("log")
    leyenda = ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8, title="Modelo", title_fontsize=8, alignment="left")
    ax.add_artist(leyenda)
    formas = [plt.Line2D([], [], marker=MARCADOR_OPCION.get(o, "o"), ls="none", color=paleta.TINTA_SECUNDARIA,
                         label=ETIQUETA_OPCION.get(o, o)) for o in opciones]
    ax.legend(handles=formas, loc="upper left", bbox_to_anchor=(1.01, 0.55), fontsize=8, title="Opción", title_fontsize=8,
              alignment="left")
    ax.set_xlabel("vehículos-día sobrantes en los 40 planes (plan − necesarios, por corredor y día)")
    ax.set_ylabel("pasajeros sin atender en los 40 planes (definición B)")
    ax.xaxis.set_major_formatter(FuncFormatter(_fmt_miles))
    ax.yaxis.set_major_formatter(FuncFormatter(_fmt_miles))
    ax.set_title("Frontera entre vehículos-día sobrantes y pasajeros sin atender", loc="left", fontsize=12)
    _pie(fig, FUENTE + " Ejes en escala logarítmica. Más abajo y a la izquierda es mejor; el marcador es la opción de pronóstico.")
    fig.tight_layout()
    return guardar_figura(fig, salida / NOMBRE_FRONTERA)


def generar(carpeta_resultados: str | Path | None = None, carpeta_figuras: str | Path | None = None) -> list[Path]:
    """Escribe las dos figuras; devuelve `[]` si faltan `resumen.json` o `curva_costo.csv` (no inventa nada)."""
    res = Path(carpeta_resultados) if carpeta_resultados is not None else CARPETA_RESULTADOS
    out = Path(carpeta_figuras) if carpeta_figuras is not None else CARPETA_FIGURAS
    if not (res / "resumen.json").is_file() or not (res / "curva_costo.csv").is_file():
        return []
    aplicar_estilo()
    resumen = json.loads((res / "resumen.json").read_text(encoding="utf-8"))
    curva = pd.read_csv(res / "curva_costo.csv")
    return [fig_curva_costo(resumen, curva, out), fig_frontera(resumen, out)]
