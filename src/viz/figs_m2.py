"""Figuras de M2. JO-3: pares de imágenes en la frontera de los umbrales de casi duplicados (jose.md §3.2, D3). JO-7: matriz de
confusión del mejor modelo, galerías de aciertos y errores y mapas Grad-CAM de las dos redes (jose.md §3.4, D3 y D6).

Lee ``results/data/m2/particion/{frontera.csv, resumen.json}`` (los escribe
``python run.py m2-datos --config configs/m2/particion.yaml``) y las imágenes 224x224 versionadas de ``data/processed/m2/``.
Escribe ``blog/docs/figures/m2/frontera_duplicados.png``: cuatro columnas (justo dentro / justo fuera del umbral de Hamming y
del umbral de coseno), cada fila un par lado a lado con d_H, coseno y clases. «Fuera» = sin arista por ningún criterio: son
pares que la partición SÍ puede separar.

JO-7 lee ``results/data/m2/interpretabilidad/{metricas_prueba.json, galeria.csv, mapas.npz, resumen.json}`` (los escribe
``python run.py m2 --config configs/m2/interpretabilidad.yaml``) y escribe en ``blog/docs/figures/m2/``:
``matriz_confusion_<mejor>.png`` (cuentas y normalizada por fila), ``galeria_{aciertos,errores}.png`` (clase verdadera, predicha y
probabilidad) y ``gradcam_{aciertos,errores}.png`` (las mismas imágenes con el Grad-CAM de las dos redes lado a lado). El mapa se
reescala con ``interpretabilidad.reescalar_para_pintar`` (la regla de la app: M/max(M) y bilineal con centros de píxel) y se pinta
con viridis, el mapa de color de la app (DA-7), para que el blog y la app se vean igual. Aquí no se calcula nada del modelo.

JO-8 lee ``results/data/m2/alertas/{curva_prueba.csv, curva_validacion.csv, resumen.json}`` (los escribe
``python run.py m2 --config configs/m2/alertas.yaml``) y escribe ``blog/docs/figures/m2/alertas_umbral.png``: falsas alarmas (FA) y
distracciones no detectadas (ND) por 1.000 imágenes de prueba frente al umbral, con el umbral elegido (costo principal, calculado con
validación) marcado y la curva de validación en trazo tenue. Aquí no se calcula nada del modelo.

``run.py figures`` llama ``generar()`` sin argumentos.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: también corre en CI

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

from src.m2_conduccion.interpretabilidad import reescalar_para_pintar  # noqa: E402
from src.viz import paleta as p  # noqa: E402
from src.viz.estilo import aplicar_estilo, guardar_figura, mapa_secuencial  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
COMANDO = "python run.py m2-datos --config configs/m2/particion.yaml"
LADO_MINIATURA = 112
SEPARACION_PAR_PX = 6                          # franja blanca entre las dos imágenes de un par
PANELES = [("hamming", "dentro"), ("hamming", "fuera"), ("coseno", "dentro"), ("coseno", "fuera")]
COLOR_CLASES_DISTINTAS = p.CATEGORICA[3]       # rótulo de un par cuyas dos imágenes son de clases distintas
COLOR_MISMA_CLASE = p.TINTA
COMANDO_JO7 = "python run.py m2 --config configs/m2/interpretabilidad.yaml"
NOMBRES_RED = {"ajuste_fino": "Ajuste fino (ResNet-18)", "cnn_propia": "CNN propia"}
MAPA_CALOR = "viridis"                         # el de la app (app/lib/clasificar.ts, DA-7)
ALFA_MAPA = 0.5                                # opacidad del mapa sobre la foto
COLOR_ERROR = p.CATEGORICA[7]
PLURAL_TIPO = {"acierto": "aciertos", "error": "errores"}   # tipo de galeria.csv → nombre en títulos y archivos
COMANDO_JO8 = "python run.py m2 --config configs/m2/alertas.yaml"
ARCHIVO_ALERTAS = "alertas_umbral.png"
COLOR_FA, COLOR_ND = p.CATEGORICA[1], p.CATEGORICA[0]
ALFA_VALIDACION = 0.35


def _f(x: float, dec: int = 3) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def _titulo_panel(panel: str, lado: str, r: dict) -> str:
    u = r["umbrales"]
    if panel == "hamming":
        regla = f"d_H ≤ {u['hamming']}" if lado == "dentro" else f"d_H > {u['hamming']}"
    else:
        regla = f"cos ≥ {_f(u['coseno'], 2)}" if lado == "dentro" else f"cos < {_f(u['coseno'], 2)}"
    return f"{'Justo dentro' if lado == 'dentro' else 'Justo fuera (sin arista)'}\n{regla}"


def _miniatura(ruta: Path) -> np.ndarray:
    with Image.open(ruta) as img:
        return np.asarray(img.convert("RGB").resize((LADO_MINIATURA, LADO_MINIATURA), Image.Resampling.BILINEAR))


def figura_frontera(frontera: pd.DataFrame, resumen: dict, carpeta_procesada: Path) -> plt.Figure:
    if frontera.empty:
        raise ValueError(f"frontera.csv no tiene pares que mostrar (¿umbrales o márgenes que no dejan pares cerca?); "
                         f"revisa frontera y barrido en configs/m2/particion.yaml y vuelve a correr: {COMANDO}")
    n = int(frontera.groupby(["panel", "lado"]).size().max())
    fig, ejes = plt.subplots(n, len(PANELES), figsize=(3.2 * len(PANELES), 1.75 * n + 1.2), squeeze=False)
    for c, (panel, lado) in enumerate(PANELES):
        filas = frontera[(frontera["panel"] == panel) & (frontera["lado"] == lado)].reset_index(drop=True)
        ejes[0, c].set_title(_titulo_panel(panel, lado, resumen), fontsize=10)
        for r in range(n):
            ax = ejes[r, c]
            ax.set_axis_off()
            if r >= len(filas):
                continue
            f = filas.iloc[r]
            par = np.concatenate([_miniatura(carpeta_procesada / f["archivo_a"]), np.full((LADO_MINIATURA, SEPARACION_PAR_PX, 3), 255, np.uint8),
                                  _miniatura(carpeta_procesada / f["archivo_b"])], axis=1)
            ax.imshow(par)
            mismo = f["clase_a"] == f["clase_b"]
            ax.text(0.5, -0.04, f"d_H {f['hamming']} · cos {_f(float(f['coseno']), 4)}\n{f['clase_a']} / {f['clase_b']}",
                    transform=ax.transAxes, ha="center", va="top", fontsize=7,
                    color=COLOR_MISMA_CLASE if mismo else COLOR_CLASES_DISTINTAS)
    u = resumen["umbrales"]
    fig.suptitle(f"Pares en la frontera de los umbrales de casi duplicados (arista si d_H ≤ {u['hamming']} o "
                 f"cos ≥ {_f(u['coseno'], 2)})", fontsize=12, y=1.0)
    fig.text(0.5, -0.01, resumen["pie_figura_frontera"], ha="center", fontsize=8, color=p.TINTA_SECUNDARIA)
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- JO-7
def _nombre_red(n: str) -> str:
    return NOMBRES_RED.get(n, n)


def _foto(carpeta_procesada: Path, archivo: str) -> np.ndarray:
    with Image.open(carpeta_procesada / archivo) as img:
        return np.asarray(img.convert("RGB"))


def figura_matriz_confusion(metricas: dict, modelo: str) -> plt.Figure:
    """Matriz de confusión de prueba del ``modelo``: cuentas (izquierda) y normalizada por fila (derecha; cada fila suma 1)."""
    m = metricas["modelos"][modelo]
    clases = metricas["orden_clases"]
    cuentas, normal = np.array(m["matriz_confusion"]), np.array(m["matriz_confusion_normalizada"])
    fig, ejes = plt.subplots(1, 2, figsize=(12.5, 5.4))
    for ax, datos, titulo, fmt in ((ejes[0], cuentas, "Cuentas", lambda v: f"{int(v)}"),
                                   (ejes[1], normal, "Normalizada por fila (sensibilidad en la diagonal)", lambda v: _f(v, 2))):
        img = ax.imshow(datos, cmap=mapa_secuencial(), vmin=0, vmax=datos.max() if datos.max() > 0 else 1)
        ax.grid(False)
        ax.set_xticks(range(len(clases)), clases, rotation=35, ha="right", fontsize=9)
        ax.set_yticks(range(len(clases)), clases, fontsize=9)
        ax.set_xlabel("Clase predicha")
        ax.set_ylabel("Clase verdadera")
        ax.set_title(titulo, fontsize=11)
        umbral = datos.max() * 0.55
        for i in range(len(clases)):
            for j in range(len(clases)):
                ax.text(j, i, fmt(datos[i, j]), ha="center", va="center", fontsize=9,
                        color=p.SUPERFICIE if datos[i, j] > umbral else p.TINTA)
        fig.colorbar(img, ax=ax, fraction=0.046, pad=0.04)
    fig.suptitle(f"Matriz de confusión en prueba — {_nombre_red(modelo)}, semilla 0 (n = {m['n_prueba']}; "
                 f"exactitud {_f(m['exactitud'])}, F1 macro {_f(m['f1_macro'])})", fontsize=12)
    fig.tight_layout()
    return fig


def figura_galeria(galeria: pd.DataFrame, tipo: str, modelo: str, carpeta_procesada: Path, columnas: int = 5) -> plt.Figure:
    """Imágenes de la galería ``tipo`` (acierto / error) con clase verdadera, predicha y probabilidad del ``modelo``."""
    filas_g = galeria[galeria["tipo"] == tipo].reset_index(drop=True)
    n_filas = int(np.ceil(len(filas_g) / columnas))
    fig, ejes = plt.subplots(n_filas, columnas, figsize=(3.0 * columnas, 3.45 * n_filas), squeeze=False)
    for k, ax in enumerate(ejes.flat):
        ax.set_axis_off()
        if k >= len(filas_g):
            continue
        f = filas_g.iloc[k]
        ax.imshow(_foto(carpeta_procesada, f["archivo"]))
        color = p.TINTA if tipo == "acierto" else COLOR_ERROR
        ax.set_title(f"{f['id']}\nverdadera: {f['clase']}\npredicha: {f['prediccion']} (p = {_f(float(f['probabilidad']), 2)})",
                     fontsize=8, color=color)
    titulo = PLURAL_TIPO[tipo]
    fig.suptitle(f"Galería de {titulo} en prueba — {_nombre_red(modelo)} (selección reproducible, semilla en resumen.json)", fontsize=12)
    fig.tight_layout()
    return fig


def figura_gradcam(galeria: pd.DataFrame, mapas: dict, modelos: list[str], tipo: str, carpeta_procesada: Path,
                   imagenes_por_fila: int = 2) -> plt.Figure:
    """Grad-CAM superpuesto: por imagen, un panel por red (lado a lado), del logit de la clase que predijo esa red."""
    posicion = {i: k for k, i in enumerate(mapas["ids"])}
    filas_g = galeria[galeria["tipo"] == tipo].reset_index(drop=True)
    n_filas = int(np.ceil(len(filas_g) / imagenes_por_fila))
    columnas = imagenes_por_fila * len(modelos)
    fig, ejes = plt.subplots(n_filas, columnas, figsize=(2.75 * columnas, 3.2 * n_filas), squeeze=False)
    for ax in ejes.flat:
        ax.set_axis_off()
    for k in range(len(filas_g)):
        f = filas_g.iloc[k]
        foto = _foto(carpeta_procesada, f["archivo"])
        for r, red in enumerate(modelos):
            ax = ejes[k // imagenes_por_fila, (k % imagenes_por_fila) * len(modelos) + r]
            calor = reescalar_para_pintar(mapas[f"{red}__grad_cam"][posicion[f["id"]]], foto.shape[0])
            ax.imshow(foto)
            ax.imshow(calor, cmap=MAPA_CALOR, alpha=ALFA_MAPA, vmin=0.0, vmax=1.0)
            pred = f[f"prediccion_{red}"]
            color = p.TINTA if pred == f["clase"] else COLOR_ERROR
            cabecera = f"{f['id']} · verdadera: {f['clase']}\n" if r == 0 else "\n"
            ax.set_title(f"{cabecera}{_nombre_red(red)}: {pred} (p = {_f(float(f[f'probabilidad_{red}']), 2)})", fontsize=7.5, color=color)
    titulo = PLURAL_TIPO[tipo]
    fig.suptitle(f"Grad-CAM sobre los {titulo} del mejor modelo — las dos redes lado a lado (clase predicha por cada red; "
                 f"rojo = esa red se equivoca)", fontsize=11)
    fig.tight_layout()
    return fig


def generar_interpretabilidad(carpeta_resultados: Path, carpeta_figuras: Path, carpeta_procesada: Path) -> list[Path]:
    rutas = {n: carpeta_resultados / n for n in ("metricas_prueba.json", "galeria.csv", "mapas.npz", "resumen.json")}
    faltan = [r for r in rutas.values() if not r.is_file()]
    if faltan:
        raise FileNotFoundError(f"Faltan {[r.as_posix() for r in faltan]}; genéralos con: {COMANDO_JO7}")
    metricas = json.loads(rutas["metricas_prueba.json"].read_text(encoding="utf-8"))
    resumen = json.loads(rutas["resumen.json"].read_text(encoding="utf-8"))
    galeria = pd.read_csv(rutas["galeria.csv"], dtype=str, keep_default_na=False)
    with np.load(rutas["mapas.npz"], allow_pickle=False) as z:
        mapas = {k: z[k] for k in z.files}
    mapas["ids"] = [str(i) for i in mapas["ids"]]
    mejor, modelos = resumen["mejor_modelo"], [resumen["mejor_modelo"]] + [m for m in resumen["modelos"] if m != resumen["mejor_modelo"]]
    salidas = [guardar_figura(figura_matriz_confusion(metricas, mejor), carpeta_figuras / f"matriz_confusion_{mejor}.png")]
    for tipo, nombre in PLURAL_TIPO.items():
        salidas.append(guardar_figura(figura_galeria(galeria, tipo, mejor, carpeta_procesada), carpeta_figuras / f"galeria_{nombre}.png"))
        salidas.append(guardar_figura(figura_gradcam(galeria, mapas, modelos, tipo, carpeta_procesada), carpeta_figuras / f"gradcam_{nombre}.png"))
    return salidas


# --------------------------------------------------------------------------- JO-8
def figura_alertas(curva_prueba: pd.DataFrame, curva_validacion: pd.DataFrame, resumen: dict) -> plt.Figure:
    """FA y ND por 1.000 imágenes frente al umbral (prueba, trazo sólido; validación, trazo tenue) y el umbral del costo principal."""
    elegido = resumen["costo_principal"]
    fig, ax = plt.subplots(figsize=(9.0, 5.2))
    for cur, alfa, estilo, sufijo in ((curva_validacion, ALFA_VALIDACION, "--", " (validación)"), (curva_prueba, 1.0, "-", " (prueba)")):
        ax.plot(cur["umbral"], cur["fa_por_1000"], estilo, color=COLOR_FA, alpha=alfa, lw=p.ANCHO_LINEA if alfa == 1.0 else 1.4,
                label="Falsas alarmas (FA)" + sufijo)
        ax.plot(cur["umbral"], cur["nd_por_1000"], estilo, color=COLOR_ND, alpha=alfa, lw=p.ANCHO_LINEA if alfa == 1.0 else 1.4,
                label="Distracciones no detectadas (ND)" + sufijo)
    u, fp = elegido["umbral"], elegido["prueba"]
    tope = float(max(curva_prueba["fa_por_1000"].max(), curva_prueba["nd_por_1000"].max(), curva_validacion["fa_por_1000"].max()))
    ax.axvline(u, color=p.TINTA, lw=1.2, ls=":")
    ax.plot([u, u], [fp["fa_por_1000"], fp["nd_por_1000"]], "o", color=p.TINTA, ms=p.TAMANO_MARCADOR - 2)
    ax.annotate(f"Umbral elegido {_f(u, 2)} (c = {elegido['c']:g}, con validación)\nprueba: FA {_f(fp['fa_por_1000'], 1)} y "
                f"ND {_f(fp['nd_por_1000'], 1)} por 1.000", xy=(u, fp["fa_por_1000"]), xytext=(u + 0.04, tope * 1.2),
                fontsize=9, arrowprops={"arrowstyle": "-", "color": p.TINTA_SECUNDARIA}, color=p.TINTA)
    ax.set_xlabel("Umbral de P(con alerta)  (alerta si P ≥ umbral)")
    ax.set_ylabel("Casos por 1.000 imágenes")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, tope * 1.35)                     # espacio arriba para la leyenda y la nota
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    fig.suptitle(f"Falsas alarmas y distracciones no detectadas frente al umbral — {_nombre_red(resumen['modelo'])}, semilla 0", fontsize=12)
    fig.tight_layout()
    return fig


def generar_alertas(carpeta_resultados: Path, carpeta_figuras: Path) -> list[Path]:
    rutas = {n: carpeta_resultados / n for n in ("curva_prueba.csv", "curva_validacion.csv", "resumen.json")}
    faltan = [r for r in rutas.values() if not r.is_file()]
    if faltan:
        raise FileNotFoundError(f"Faltan {[r.as_posix() for r in faltan]}; genéralos con: {COMANDO_JO8}")
    resumen = json.loads(rutas["resumen.json"].read_text(encoding="utf-8"))
    fig = figura_alertas(pd.read_csv(rutas["curva_prueba.csv"]), pd.read_csv(rutas["curva_validacion.csv"]), resumen)
    return [guardar_figura(fig, carpeta_figuras / ARCHIVO_ALERTAS)]


def generar(carpeta_resultados: Path | None = None, carpeta_figuras: Path | None = None,
            carpeta_procesada: Path | None = None, carpeta_interpretabilidad: Path | None = None,
            carpeta_alertas: Path | None = None) -> list[Path]:
    res = Path(carpeta_resultados or RAIZ / "results" / "data" / "m2" / "particion")
    destino = Path(carpeta_figuras or RAIZ / "blog" / "docs" / "figures" / "m2")
    procesada = Path(carpeta_procesada or RAIZ / "data" / "processed" / "m2")
    ruta_frontera, ruta_resumen = res / "frontera.csv", res / "resumen.json"
    if not (ruta_frontera.is_file() and ruta_resumen.is_file()):
        raise FileNotFoundError(f"Faltan {ruta_frontera} o {ruta_resumen}; genéralos con: {COMANDO}")
    frontera = pd.read_csv(ruta_frontera, dtype=str, keep_default_na=False)
    resumen = json.loads(ruta_resumen.read_text(encoding="utf-8"))
    aplicar_estilo()
    salidas = [guardar_figura(figura_frontera(frontera, resumen, procesada), destino / "frontera_duplicados.png")]
    # JO-7: con ``run.py figures`` (sin argumentos) o si se pide su carpeta. Una llamada que solo apunta a resultados de JO-3
    # (p. ej. un proyecto sintético en las pruebas) no mezcla esas imágenes con la galería real.
    if carpeta_interpretabilidad is None and carpeta_resultados is not None:
        return salidas
    interp = Path(carpeta_interpretabilidad or RAIZ / "results" / "data" / "m2" / "interpretabilidad")
    salidas += generar_interpretabilidad(interp, destino, procesada)
    # JO-8: con ``run.py figures`` (sin argumentos) o si se pide su carpeta.
    if carpeta_alertas is None and carpeta_interpretabilidad is not None:
        return salidas
    return salidas + generar_alertas(Path(carpeta_alertas or RAIZ / "results" / "data" / "m2" / "alertas"), destino)
