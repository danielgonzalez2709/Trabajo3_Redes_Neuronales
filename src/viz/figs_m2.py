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

JO-10 (figuras mínimas comunes del Anexo, para cada red final) lee ``results/data/m2/{arquitectura,curvas,semillas}/``,
``hpo_ensayos.json``, ``hpo_ensayos_cnn_propia_ronda1.json`` y ``summary.json`` (los escriben JO-5 y JO-6) y escribe en
``blog/docs/figures/m2/``: ``arquitectura_{cnn_propia,ajuste_fino}.png`` (capas agrupadas con dimensiones, activaciones y parámetros
entrenables), ``curvas_{cnn_propia,ajuste_fino}.png`` (pérdida y F1 macro de validación por época de la semilla 0 con la mejor época y
el fin del entrenamiento marcados), ``busqueda_hpo.png`` (F1 macro de validación por ensayo; CNN con sus dos rondas) y
``cajas_f1_semillas.png`` (F1 macro de prueba de las 30 semillas; la logística, determinista, como punto). Aquí no se calcula nada
del modelo. Para regenerar SOLO estas seis: ``python -m src.viz.figs_m2`` (no toca las demás PNG).

``run.py figures`` llama ``generar()`` sin argumentos.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin ventana: también corre en CI

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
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


# --------------------------------------------------------------------------- JO-10 (figuras comunes de las redes finales)
COMANDO_JO10 = "python -m src.viz.figs_m2"
COMANDO_SEMILLAS_Y_BUSQUEDA = (
    "python run.py m2 --config configs/m2/cnn_propia.yaml y configs/m2/ajuste_fino.yaml (etapa busqueda), "
    "luego configs/m2/semillas_cnn_propia.yaml y semillas_ajuste_fino.yaml (etapa semillas)")
REDES_FINALES = ("cnn_propia", "ajuste_fino")
COLOR_RED = {"cnn_propia": p.CATEGORICA[1], "ajuste_fino": p.CATEGORICA[0], "logistica": p.CATEGORICA[6]}
NOMBRES_RED["logistica"] = "Logística (referencia)"   # un solo diccionario de nombres para todas las figuras de M2
COLOR_TRAIN, COLOR_VAL = p.CATEGORICA[0], p.CATEGORICA[1]
COLOR_RONDA = {1: p.TINTA_TENUE, 2: p.CATEGORICA[1]}   # ronda 1 (gris, espacio inicial) y ronda 2 (espacio ampliado) de la CNN propia
COLOR_MEJOR = p.CATEGORICA[3]
_BLOQUE_CNN = re.compile(r"^extractor\.(?:conv|bn|relu|pool)(\d+)$")
_TALLO_RESNET = {"base.conv1", "base.bn1", "base.relu", "base.maxpool"}
# Rótulos legibles. Solo rotulan lo que ya está en los JSON de arquitectura; lo que no aparece aquí se muestra con su nombre original.
ETIQUETAS_CAPA = {
    "base.tallo": "Tallo de ResNet-18",
    "base.layer1": "layer1 (bloques residuales)", "base.layer2": "layer2 (bloques residuales)",
    "base.layer3": "layer3 (bloques residuales)", "base.layer4": "layer4 (bloques residuales)",
    "gap": "GAP (promedio global)", "dropout": "Dropout", "lineal": "Lineal",
}
ETIQUETA_BLOQUE_CNN = "Bloque convolucional"
ROTULOS_HIPERPARAMETROS = {
    "descongelar": "capas descongeladas", "aumento": "aumento de datos", "optimizador": "optimizador",
    "lr": "tasa de aprendizaje (lr)", "factor_lr_cabeza": "factor de lr de la cabeza", "weight_decay": "decaimiento de pesos",
    "dropout": "dropout", "lote": "tamaño de lote", "bloques": "bloques convolucionales", "ancho_base": "ancho base",
}
ARCHIVO_FICHA = Path("eda") / "ficha.json"   # relativo a results/data/m2/: de ahí sale el nombre del conjunto


def pie_fuente(fuente: str) -> str:
    """Pie común de las figuras: nombre del conjunto tal como lo declara ``eda/ficha.json`` (campo ``fuente``)."""
    return f"Datos: {fuente}; partición sin casi duplicados entre train, validación y prueba"


def _miles_es(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def _coma_eje(dec: int) -> FuncFormatter:
    return FuncFormatter(lambda v, _pos: f"{v:.{dec}f}".replace(".", ","))


def _forma(s: list[int]) -> str:
    return "×".join(str(v) for v in s)


def _leer(ruta: Path) -> dict:
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta {ruta.as_posix()}; genéralo con: {COMANDO_SEMILLAS_Y_BUSQUEDA}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def _clave_grupo(nombre: str) -> tuple[str, str]:
    """(clave, etiqueta) del bloque dibujado al que pertenece la capa ``nombre``; un nombre desconocido es su propio bloque."""
    m = _BLOQUE_CNN.match(nombre)
    if m:
        return f"extractor.bloque{m.group(1)}", f"{ETIQUETA_BLOQUE_CNN} {m.group(1)}"
    if nombre in _TALLO_RESNET:
        return "base.tallo", ETIQUETAS_CAPA["base.tallo"]
    return nombre, ETIQUETAS_CAPA.get(nombre, nombre)


def agrupar_capas(capas: list[dict]) -> list[dict]:
    """Agrupa las capas de ``arquitectura/*.json`` en los bloques que se dibujan (conv–BN–ReLU–pool de la CNN; tallo de ResNet-18).

    No pierde parámetros: la suma de ``parametros`` y de ``entrenables`` de los grupos es la de las capas.
    """
    grupos: list[dict] = []
    for c in capas:
        clave, etiqueta = _clave_grupo(c["nombre"])
        if grupos and grupos[-1]["nombre"] == clave:
            g = grupos[-1]
            g["tipos"].append(c["tipo"])
            g["forma_salida"] = c["forma_salida"]
            g["activacion"] = "relu" if "relu" in (g["activacion"], c["activacion"]) else g["activacion"]
            g["parametros"] += c["parametros"]
            g["entrenables"] += c["entrenables"]
        else:
            grupos.append({"nombre": clave, "etiqueta": etiqueta, "tipos": [c["tipo"]], "forma_salida": c["forma_salida"],
                           "activacion": c["activacion"], "parametros": c["parametros"], "entrenables": c["entrenables"]})
    return grupos


def _texto_grupo(g: dict, dropout: float | None) -> str:
    tipos = " → ".join(g["tipos"]) if len(g["tipos"]) > 1 else g["tipos"][0]
    act = "ReLU" if g["activacion"] == "relu" else "sin activación"
    if g["tipos"] == ["Dropout"] and dropout is not None:
        act = f"p = {_f(dropout, 2)}"
    if g["parametros"] == 0:
        par = "sin parámetros"
    elif g["entrenables"] == 0:
        par = f"{_miles_es(g['parametros'])} parámetros, congelados (0 entrenables)"
    elif g["entrenables"] < g["parametros"]:
        par = f"{_miles_es(g['entrenables'])} de {_miles_es(g['parametros'])} parámetros entrenables"
    else:
        par = f"{_miles_es(g['entrenables'])} parámetros entrenables"
    titulo = g["etiqueta"] if tipos == g["etiqueta"] else f"{g['etiqueta']}: {tipos}"   # sin «Dropout: Dropout»
    return f"{titulo}\nsalida {_forma(g['forma_salida'])} · {act}\n{par}"


def figura_arquitectura(arq: dict, modelo: str) -> plt.Figure:
    """Diagrama de bloques de la red final (capas, dimensiones de entrada y salida, activaciones y parámetros entrenables)."""
    grupos = agrupar_capas(arq["capas"])
    total, entrenables = arq["n_parametros"]["totales"], arq["n_parametros"]["entrenables"]
    dropout = arq.get("hiperparametros", {}).get("dropout")
    cajas = [(f"Entrada: imagen RGB {_forma(arq['entrada'])}", p.TINTA_TENUE)]
    cajas += [(_texto_grupo(g, dropout), COLOR_RED[modelo]) for g in grupos]
    cajas.append((f"Salida: {_forma(arq['salida'])} (un logit por clase)", p.TINTA_TENUE))
    n = len(cajas)
    fig, ax = plt.subplots(figsize=(7.4, 0.88 * n + 1.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(-(n - 1) - 0.7, 0.7)
    ax.axis("off")
    for i, (texto, color) in enumerate(cajas):
        y = -i
        ax.add_patch(FancyBboxPatch((0.1, y - 0.36), 0.8, 0.72, boxstyle="round,pad=0.01,rounding_size=0.04",
                                    facecolor=matplotlib.colors.to_rgba(color, 0.14), edgecolor=color, linewidth=1.5))
        ax.text(0.5, y, texto, ha="center", va="center", fontsize=8.6, color=p.TINTA)
        if i < n - 1:
            ax.annotate("", xy=(0.5, y - 0.63), xytext=(0.5, y - 0.37),
                        arrowprops={"arrowstyle": "-|>", "color": p.TINTA_SECUNDARIA, "lw": 1.2})
    congelados = total - entrenables
    resumen = (f"{_miles_es(entrenables)} parámetros entrenables de {_miles_es(total)}"
               + (f" ({_miles_es(congelados)} congelados)" if congelados else " (ninguno congelado)"))
    fig.suptitle(f"Arquitectura — {_nombre_red(modelo)}, modelo final (semilla 0)\n{resumen}", fontsize=11.5)
    h = arq.get("hiperparametros", {})
    detalle = ", ".join(f"{ROTULOS_HIPERPARAMETROS.get(k, k)} = {_f(v, 4) if isinstance(v, float) else v}" for k, v in h.items())
    fig.text(0.5, 0.005, f"Hiperparámetros elegidos en la búsqueda: {detalle}.", ha="center", va="top", fontsize=7.5,
             color=p.TINTA_SECUNDARIA, wrap=True)
    fig.tight_layout()
    return fig


def figura_curvas(curvas: dict, modelo: str, fuente: str, paciencia: int | None = None) -> plt.Figure:
    """Pérdida (train y validación) y F1 macro de validación por época de la semilla 0, con la mejor época y el fin marcados.

    ``epoca_parada`` del JSON es la mejor época (desde 1; se conservan sus pesos); el entrenamiento termina en la última época
    registrada, tras ``paciencia`` épocas sin mejorar el F1 macro de validación.
    """
    n = len(curvas["perdida_train"])
    ep = np.arange(1, n + 1)
    mejor = int(curvas["epoca_parada"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))

    def marcar(ax):
        ax.axvline(mejor, color=p.TINTA, linestyle="--", linewidth=1.3, label=f"Mejor época ({mejor}): se conservan sus pesos")
        ax.axvline(n, color=p.TINTA_TENUE, linestyle=":", linewidth=1.6, label=f"Parada temprana: fin en la época {n}")

    ax1.plot(ep, curvas["perdida_train"], color=COLOR_TRAIN, marker="o", markersize=3, label="Pérdida de entrenamiento")
    ax1.plot(ep, curvas["perdida_val"], color=COLOR_VAL, marker="o", markersize=3, label="Pérdida de validación")
    marcar(ax1)
    ax1.set_ylabel("Pérdida (entropía cruzada)")
    ax1.set_title("Pérdida por época")
    ax2.plot(ep, curvas["f1_macro_val"], color=COLOR_RED[modelo], marker="o", markersize=3.5, label="F1 macro de validación")
    marcar(ax2)
    ax2.set_ylabel("F1 macro (validación)")
    ax2.set_title("Criterio de la parada temprana")
    for ax in (ax1, ax2):                           # formato común de ambos ejes
        ax.set_xlabel("Época")
        ax.yaxis.set_major_formatter(_coma_eje(2))
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8, frameon=False)
    fig.suptitle(f"Curvas de aprendizaje — {_nombre_red(modelo)} (semilla 0)", fontsize=12, y=1.02)
    plazo = f" tras {paciencia} épocas sin mejorar" if paciencia else ""
    fig.text(0.5, -0.12, f"El entrenamiento se detiene{plazo} el F1 macro de validación; el modelo final es el de la mejor época "
                         f"({_f(curvas['f1_macro_val'][mejor - 1], 3)}). {pie_fuente(fuente)}.", ha="center", fontsize=8, color=p.TINTA_SECUNDARIA)
    fig.tight_layout()
    return fig


def _puntos_ensayos(ax, x: np.ndarray, y: np.ndarray, color, etiqueta: str, etiqueta_mejor: str) -> int:
    """Un punto por ensayo y un anillo hueco (no tapa el punto) alrededor del mejor; devuelve el índice del mejor."""
    ax.scatter(x, y, s=38, color=color, zorder=3, label=etiqueta)
    k = int(np.argmax(y))
    ax.scatter([x[k]], [y[k]], s=190, facecolors="none", edgecolors=COLOR_MEJOR, linewidths=2.2, zorder=4,
               label=etiqueta_mejor.format(x=int(x[k]), y=_f(float(y[k]), 3)))
    return k


def figura_busqueda(ronda1_cnn: list[dict], ronda2_cnn: list[dict], ajuste_fino: list[dict], fuente: str) -> plt.Figure:
    """F1 macro de validación de cada ensayo: CNN propia (ronda 1 y ronda 2, en secuencia) y ajuste fino.

    ``numero`` de los JSON cuenta desde 0 en cada ronda y en el ajuste fino; aquí se numera desde 1 y la ronda 2 sigue a la 1.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5), gridspec_kw={"width_ratios": [3, 2]})
    n1 = len(ronda1_cnn)
    for ronda, ens, base in ((1, ronda1_cnn, 0), (2, ronda2_cnn, n1)):
        x = np.array([base + e["numero"] + 1 for e in ens])
        y = np.array([e["f1_macro_validacion"] for e in ens])
        _puntos_ensayos(ax1, x, y, COLOR_RONDA[ronda], f"Ronda {ronda} ({len(ens)} ensayos)",
                        f"Mejor de la ronda {ronda}: ensayo {{x}} ({{y}})")
    ax1.axvline(n1 + 0.5, color=p.TINTA_TENUE, linestyle=":", linewidth=1.3)
    ax1.set_xlabel(f"Ensayo (ronda 1: 1–{n1}; ronda 2: {n1 + 1}–{n1 + len(ronda2_cnn)})")
    ax1.set_xlim(0.5, n1 + len(ronda2_cnn) + 0.5)
    ax1.set_title(f"CNN propia: {n1 + len(ronda2_cnn)} ensayos en dos rondas")
    x = np.array([e["numero"] + 1 for e in ajuste_fino])
    y = np.array([e["f1_macro_validacion"] for e in ajuste_fino])
    _puntos_ensayos(ax2, x, y, COLOR_RED["ajuste_fino"], f"Ensayo ({len(ajuste_fino)} ensayos)", "Mejor: ensayo {x} ({y})")
    ax2.set_xlabel("Ensayo")
    ax2.set_xlim(0.5, len(ajuste_fino) + 0.5)
    ax2.set_title(f"Ajuste fino de ResNet-18: {len(ajuste_fino)} ensayos")
    for ax in (ax1, ax2):
        ax.set_ylabel("F1 macro en validación")
        ax.margins(y=0.12)                           # holgura para que el anillo del mejor no quede cortado
        ax.yaxis.set_major_formatter(_coma_eje(2))
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8, frameon=False)
    fig.suptitle("Búsqueda de hiperparámetros (Optuna, TPE con semilla fija): desempeño en validación por ensayo", fontsize=12, y=1.02)
    fig.text(0.5, -0.13, "En la ronda 1 de la CNN el lr quedó en el borde del espacio, por eso la ronda 2 lo amplió (presupuesto "
                         f"30 = 15 + 15). La prueba no se usa en la búsqueda. {pie_fuente(fuente)}.", ha="center", fontsize=8,
             color=p.TINTA_SECUNDARIA)
    fig.tight_layout()
    return fig


def f1_por_semilla(carpeta_semillas: Path, modelo: str) -> list[float]:
    """F1 macro de prueba de cada semilla (``<modelo>_seed<k>.json``), ordenado por ``run_id``."""
    archivos = sorted(Path(carpeta_semillas).glob(f"{modelo}_seed*.json"), key=lambda r: int(r.stem.rsplit("seed", 1)[1]))
    if not archivos:
        raise FileNotFoundError(f"Faltan las semillas de {modelo} en {Path(carpeta_semillas).as_posix()}; genéralas con: {COMANDO_SEMILLAS_Y_BUSQUEDA}")
    return [float(json.loads(r.read_text(encoding="utf-8"))["metricas_prueba"]["f1_macro"]) for r in archivos]


def _media_desviacion(valores: list[float]) -> str:
    """«media ± desviación muestral»; con una sola semilla la desviación (ddof = 1) no existe y se dice."""
    media = _f(float(np.mean(valores)), 3)
    if len(valores) < 2:
        return f"{media} (desviación no disponible: 1 semilla)"
    return f"{media} ± {_f(float(np.std(valores, ddof=1)), 3)}"


def figura_cajas(f1: dict[str, list[float]], f1_logistica: float | None, fuente: str) -> plt.Figure:
    """F1 macro de prueba entre semillas (cajas) de las dos redes y la logística como punto (determinista, una corrida).

    Sin ``f1_logistica`` (``None``) se dibujan solo las cajas de las redes.
    """
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    redes = [r for r in REDES_FINALES if r in f1]
    primera = 1 if f1_logistica is not None else 0   # posición de la primera caja de red (la logística ocupa la 1)
    posiciones = [primera + 1 + k for k in range(len(redes))]
    cajas = ax.boxplot([f1[r] for r in redes], positions=posiciones, patch_artist=True, widths=0.5,
                       medianprops={"color": p.TINTA, "linewidth": 1.6})
    for caja, r in zip(cajas["boxes"], redes):
        caja.set_facecolor(matplotlib.colors.to_rgba(COLOR_RED[r], 0.35))
        caja.set_edgecolor(COLOR_RED[r])
    for j, r in zip(posiciones, redes):
        ax.scatter(np.full(len(f1[r]), j) + np.linspace(-0.12, 0.12, len(f1[r])), f1[r], s=11, color=COLOR_RED[r], zorder=3)
    etiquetas = [f"{_nombre_red(r)}\n{_media_desviacion(f1[r])}" for r in redes]
    if f1_logistica is not None:
        ax.scatter([1], [f1_logistica], marker="D", s=70, color=COLOR_RED["logistica"], edgecolor=p.TINTA, zorder=4)
        ax.annotate(_f(f1_logistica, 3), (1, f1_logistica), xytext=(8, 8), textcoords="offset points", fontsize=9)
        etiquetas.insert(0, "Logística\n(determinista, 1 corrida)")
    ax.set_xticks(range(1, 1 + len(etiquetas)), etiquetas)
    ax.set_xlim(0.4, 0.6 + len(etiquetas) + 1)
    ax.set_ylabel("F1 macro en prueba")
    ax.yaxis.set_major_formatter(_coma_eje(2))
    ax.grid(axis="x", visible=False)
    n = len(f1[redes[0]])
    fig.suptitle(f"Comparación de los modelos en prueba: variabilidad entre {n} semillas", fontsize=12)
    nota = ("La logística sobre ResNet-18 congelada no depende de la semilla. " if f1_logistica is not None else "")
    fig.text(0.5, -0.02, f"Un punto por semilla; media ± desviación muestral (ddof = 1). {nota}{pie_fuente(fuente)}.",
             ha="center", fontsize=8, color=p.TINTA_SECUNDARIA)
    fig.tight_layout()
    return fig


def generar_modelos(carpeta_resultados: Path | None = None, carpeta_figuras: Path | None = None) -> list[Path]:
    """Las seis figuras comunes de JO-10 (arquitectura y curvas por red; búsqueda y cajas comunes). Solo lee ``results/data/m2/``."""
    res = Path(carpeta_resultados or RAIZ / "results" / "data" / "m2")
    destino = Path(carpeta_figuras or RAIZ / "blog" / "docs" / "figures" / "m2")
    hpo = _leer(res / "hpo_ensayos.json")
    ronda1 = _leer(res / "hpo_ensayos_cnn_propia_ronda1.json")
    resumen = _leer(res / "summary.json")
    fuente = _leer(res / ARCHIVO_FICHA)["fuente"]
    f1 = {r: f1_por_semilla(res / "semillas", r) for r in REDES_FINALES}
    aplicar_estilo()
    salidas: list[Path] = []
    for r in REDES_FINALES:
        salidas.append(guardar_figura(figura_arquitectura(_leer(res / "arquitectura" / f"{r}.json"), r), destino / f"arquitectura_{r}.png"))
        salidas.append(guardar_figura(figura_curvas(_leer(res / "curvas" / f"{r}.json"), r, fuente, hpo[r].get("paciencia")),
                                      destino / f"curvas_{r}.png"))
    salidas.append(guardar_figura(figura_busqueda(ronda1["cnn_propia"]["ensayos"], hpo["cnn_propia"]["ensayos"],
                                                  hpo["ajuste_fino"]["ensayos"], fuente), destino / "busqueda_hpo.png"))
    logistica = resumen.get("logistica", {}).get("metricas", {}).get("f1_macro", {}).get("media")
    salidas.append(guardar_figura(figura_cajas(f1, logistica, fuente), destino / "cajas_f1_semillas.png"))
    return salidas


def generar(carpeta_resultados: Path | None = None, carpeta_figuras: Path | None = None,
            carpeta_procesada: Path | None = None, carpeta_interpretabilidad: Path | None = None,
            carpeta_alertas: Path | None = None, carpeta_modelos: Path | None = None) -> list[Path]:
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
    salidas += generar_alertas(Path(carpeta_alertas or RAIZ / "results" / "data" / "m2" / "alertas"), destino)
    # JO-10: figuras comunes de las redes finales; con ``run.py figures`` (sin argumentos) o si se pide su carpeta.
    if carpeta_modelos is None and carpeta_alertas is not None:
        return salidas
    return salidas + generar_modelos(carpeta_modelos, destino)


if __name__ == "__main__":
    # Regenera SOLO las seis figuras de JO-10 (``run.py figures`` reescribe además otras PNG de M1/M2/M3).
    for ruta in generar_modelos():
        print(ruta.relative_to(RAIZ).as_posix())
