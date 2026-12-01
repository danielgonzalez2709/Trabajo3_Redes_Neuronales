"""Apoyo del notebook `04_m2` (núcleo §5.10, JO-10 parte 2).

El notebook no tiene lógica propia: todo lo que muestra se arma aquí y solo LEE resultados guardados (`results/data/m2/`,
`blog/docs/figures/m2/`) y, para la demo, el `resumen_demo.json` que escribe `run.py m2 --config configs/m2/demo.yaml`. No
importa torch ni entrena nada. Si falta un archivo, lo dice y devuelve lo que pueda, sin lanzar.
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path

import pandas as pd

from src.m2_conduccion.marca_demo import MARCA_RESUMEN

RESULTADOS = Path("results/data/m2")
FIGURAS = Path("blog/docs/figures/m2")
RESUMEN_DEMO = "resumen_demo.json"
MODELOS = ("logistica", "cnn_propia", "ajuste_fino")
ANCHO_FIGURA = 600                      # píxeles; las figuras de Grad-CAM pesan varios MB y no deben inflar el .ipynb
CALIDAD_JPEG = 80


def _leer(ruta: Path):
    return json.loads(Path(ruta).read_text(encoding="utf-8")) if Path(ruta).is_file() else None


def _coma(x: float, dec: int = 3) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def _celda(m: dict) -> str:
    return f"{_coma(m['media'])} ± {_coma(m['desviacion'])}"


# ------------------------------------------------------------------------------------------ descriptivo (§5.12)
def ficha_conjunto(carpeta: str | Path = RESULTADOS / "eda") -> pd.DataFrame:
    """Sección 1 (ficha y calidad): fuente, registros, ilegibles y huella, leídos de `eda/ficha.json`."""
    ficha = _leer(Path(carpeta) / "ficha.json")
    if ficha is None:
        print(f"No se encontró {Path(carpeta, 'ficha.json').as_posix()}: restaura results/data/m2/eda/.")
        return pd.DataFrame(columns=["campo", "valor"])
    c = ficha["conteos"]
    filas = [("fuente", ficha["fuente"]), ("url", ficha["url"]), ("fecha de descarga", ficha["fecha_descarga"]),
             ("sha256 del zip", ficha["sha256"]), ("unidad de observación", ficha["unidad_de_observacion"]),
             ("imágenes en el zip", c["total_en_zip"]), ("ilegibles", c["ilegibles"]), ("legibles (registros)", ficha["n_registros"]),
             ("variables", ficha["n_variables"])]
    tabla = pd.DataFrame(filas, columns=["campo", "valor"])
    for campo, valor in filas:
        print(f"{campo}: {valor}")
    return tabla


def balance_y_particion(carpeta: str | Path = RESULTADOS) -> pd.DataFrame:
    """Secciones 3 y 4: imágenes por clase y por split, y los diagnósticos de la partición por grupos de casi duplicados."""
    carpeta = Path(carpeta)
    ruta = carpeta / "eda" / "balance_clases.csv"
    part = _leer(carpeta / "particion" / "resumen.json")
    if not ruta.is_file() or part is None:
        print("No se encontró eda/balance_clases.csv o particion/resumen.json: restaura results/data/m2/.")
        return pd.DataFrame()
    tabla = pd.read_csv(ruta)[["clase", "n", "pct", "n_train", "n_validacion", "n_prueba"]]
    tabla["pct"] = tabla["pct"].round(1)
    print(tabla.to_string(index=False))
    s = part["conteos_split"]
    print(f"Imágenes: {part['n_imagenes']}; grupos de casi duplicados: {part['n_grupos']}; "
          f"train / validación / prueba: {s['train']} / {s['validacion']} / {s['prueba']}.")
    print(f"Pares que cruzan splits: {part['pares_que_cruzan_splits']}; grupos en varios splits: {part['grupos_en_varios_splits']}; "
          f"semilla {part['semilla']}; huella {part['huella_particion'][:12]}…")
    print(f"Limitación declarada: {part['limitacion_conductor']}")
    return tabla


def veredicto_hipotesis(carpeta: str | Path = RESULTADOS / "eda") -> pd.DataFrame:
    """Sección 7: id, veredicto y enunciado de cada hipótesis, tal como están en `eda/hipotesis.json`."""
    hip = _leer(Path(carpeta) / "hipotesis.json")
    if hip is None:
        print(f"No se encontró {Path(carpeta, 'hipotesis.json').as_posix()}.")
        return pd.DataFrame(columns=["id", "veredicto", "enunciado"])
    tabla = pd.DataFrame([{"id": h["id"], "veredicto": h["veredicto"], "enunciado": h["enunciado"]} for h in hip])
    for h in hip:
        print(f"{h['id']} [{h['veredicto']}]: {h['enunciado']}")
    return tabla


# ------------------------------------------------------------------------------------------ modelos
def tabla_modelos(ruta: str | Path = RESULTADOS / "summary.json") -> pd.DataFrame:
    """F1 macro y exactitud de prueba (media ± desviación entre semillas), corridas y parámetros de los tres modelos."""
    resumen = _leer(Path(ruta))
    if resumen is None:
        print(f"No se encontró {Path(ruta).as_posix()}.")
        return pd.DataFrame()
    filas = []
    for nombre in MODELOS:
        if nombre not in resumen:
            print(f"No se encontró «{nombre}» en {Path(ruta).as_posix()}: se omite.")
            continue
        r = resumen[nombre]
        f1, ex = r["metricas"]["f1_macro"], r["metricas"]["exactitud"]
        filas.append({"modelo": nombre, "f1_macro": _celda(f1), "exactitud": _celda(ex), "n_corridas": r["n_corridas"],
                      "n_parametros": r["n_parametros"], "f1_macro_media": f1["media"], "f1_macro_desviacion": f1["desviacion"],
                      "f1_macro_mejor": f1["mejor"], "f1_macro_peor": f1["peor"]})
    tabla = pd.DataFrame(filas)
    if tabla.empty:
        return tabla
    print("Prueba, media ± desviación entre semillas (la logística es determinista: una corrida):")
    print(tabla[["modelo", "f1_macro", "exactitud", "n_corridas", "n_parametros"]].to_string(index=False))
    return tabla


# ------------------------------------------------------------------------------------------ interpretabilidad
def matriz_confusion(modelo: str = "ajuste_fino", carpeta: str | Path = RESULTADOS / "interpretabilidad") -> pd.DataFrame:
    """Matriz de confusión de prueba (filas = verdad, columnas = predicción) leída de `metricas_prueba.json`."""
    datos = _leer(Path(carpeta) / "metricas_prueba.json")
    if datos is None:
        print(f"No se encontró {Path(carpeta, 'metricas_prueba.json').as_posix()}.")
        return pd.DataFrame()
    if modelo not in datos["modelos"]:
        print(f"No se encontró el modelo «{modelo}» en metricas_prueba.json; opciones: {', '.join(datos['modelos'])}.")
        return pd.DataFrame()
    m = datos["modelos"][modelo]
    clases = datos["orden_clases"]
    tabla = pd.DataFrame(m["matriz_confusion"], index=clases, columns=clases)
    print(f"{modelo}: exactitud {_coma(m['exactitud'])}, F1 macro {_coma(m['f1_macro'])} sobre {m['n_prueba']} imágenes de prueba "
          "(filas = verdad, columnas = predicción).")
    print(tabla.to_string())
    return tabla


def mostrar_figura(nombre: str, ancho: int = ANCHO_FIGURA, carpeta: str | Path = FIGURAS):
    """Figura ya generada, reducida a `ancho` píxeles (sin agrandar) y guardada como JPEG: el .ipynb se versiona.

    No se regenera ni se modifica el archivo original."""
    from IPython.display import Image
    from PIL import Image as PIL

    ruta = Path(carpeta) / nombre
    if not ruta.is_file():
        print(f"No se encontró la figura {nombre} en {Path(carpeta).as_posix()}.")
        return None
    with PIL.open(ruta) as im:
        im = im.convert("RGB")
        if im.width > ancho:
            im = im.resize((ancho, round(im.height * ancho / im.width)), PIL.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=CALIDAD_JPEG, optimize=True)
    return Image(data=buf.getvalue(), format="jpeg")


# ------------------------------------------------------------------------------------------ alertas
def tabla_alertas(ruta: str | Path = RESULTADOS / "alertas" / "resumen.json") -> pd.DataFrame:
    """Umbral elegido con validación para cada costo c y sus errores en prueba (por 1 000 imágenes), de `alertas/resumen.json`."""
    res = _leer(Path(ruta))
    if res is None:
        print(f"No se encontró {Path(ruta).as_posix()}.")
        return pd.DataFrame()
    filas = [{"c": float(c), "umbral": e["umbral"], "falsas_alarmas_por_1000": e["prueba"]["fa_por_1000"],
              "no_detectadas_por_1000": e["prueba"]["nd_por_1000"], "tasa_alertas": e["tasa_alertas_prueba"]}
             for c, e in res["umbral_por_costo"].items()]
    tabla = pd.DataFrame(filas)
    principal = res["costo_principal"]["c"]
    print(f"Costo = falsas alarmas + c · no detectadas (por 1 000 imágenes); c principal = {principal:g}; "
          f"sin alerta: {', '.join(res['agrupacion']['sin_alerta'])}; modelo: {res['modelo']}.")
    print(tabla.round(3).to_string(index=False))
    return tabla


# ------------------------------------------------------------------------------------------ demo frente a la referencia
def _ruta_resumen_demo(origen) -> Path | None:
    """`origen` es una carpeta o el resultado de `correr_demo` (la ruta se toma de la última línea con la marca `MARCA_RESUMEN`)."""
    if isinstance(origen, dict):
        if origen.get("estado") != "ok":
            print(f"La demo no terminó bien (estado: {origen.get('estado')}): no hay nada que comparar.")
            return None
        lineas = [x.strip() for x in origen.get("salida", "").splitlines() if x.strip().startswith(MARCA_RESUMEN)]
        if not lineas:
            print(f"La salida de la demo no trae la línea {MARCA_RESUMEN}<ruta> con {RESUMEN_DEMO}.")
            return None
        return Path(lineas[-1][len(MARCA_RESUMEN):])
    return Path(origen) / RESUMEN_DEMO


def comparar_con_referencia(origen) -> pd.DataFrame:
    """Tabla por modelo: F1 macro y exactitud de la demo frente a la corrida de referencia (30 semillas, todas las imágenes).

    `origen` es el diccionario que devuelve `correr_demo` o la carpeta de salida de la demo. La logística no se recalcula en la
    demo: sale vacía en las columnas de la demo; una red con `ejecutar = false` se rotula «no ejecutada en la demo». No imprime
    rutas temporales.
    """
    ruta = _ruta_resumen_demo(origen)
    if ruta is None:
        return pd.DataFrame()
    datos = _leer(ruta)
    if datos is None:
        print(f"No se encontró {RESUMEN_DEMO} de la demo: corre antes la celda que ejecuta la demo (¿falló?).")
        return pd.DataFrame()
    filas = []
    for f in datos["filas"]:
        demo = math.nan if f["f1_macro_demo"] is None else f["f1_macro_demo"]
        ex = math.nan if f["exactitud_demo"] is None else f["exactitud_demo"]
        filas.append({"modelo": f["modelo"], "f1_macro_demo": demo, "f1_macro_referencia": f["f1_macro_referencia"],
                      "diferencia_f1_macro": demo - f["f1_macro_referencia"], "exactitud_demo": ex,
                      "exactitud_referencia": f["exactitud_referencia"], "n_corridas_demo": f["n_corridas_demo"],
                      "n_corridas_referencia": f["n_corridas_referencia"], "tiempo_s": f["tiempo_s"]})
    tabla = pd.DataFrame(filas)

    def _o_rotulo(modelo: str, x: float) -> str:
        if x == x:
            return _coma(x)
        return "no se recalcula" if modelo == "logistica" else "no ejecutada en la demo"

    print(f"Demo frente a la referencia (prueba; {datos['device']}; {datos['max_por_clase']} imágenes por clase; "
          f"hasta {datos['epocas_max']} épocas):")
    print(pd.DataFrame({"modelo": tabla["modelo"], "F1 macro demo": [_o_rotulo(m, x) for m, x in zip(tabla["modelo"], tabla["f1_macro_demo"])],
                        "F1 macro referencia": tabla["f1_macro_referencia"].map(_coma),
                        "exactitud demo": [_o_rotulo(m, x) for m, x in zip(tabla["modelo"], tabla["exactitud_demo"])],
                        "exactitud referencia": tabla["exactitud_referencia"].map(_coma)}).to_string(index=False))
    ausentes = [m for m in MODELOS if m != "logistica" and m not in set(tabla["modelo"])]
    if ausentes:
        print(f"Sin fila (red no ejecutada en la demo): {', '.join(ausentes)}.")
    ref = max(int(f["n_corridas_referencia"]) for f in datos["filas"])
    print(f"Ojo: no son comparables al detalle; la demo usa {datos['semillas']} semillas y la referencia {ref} semillas "
          "con todas las imágenes. " + datos["nota"])
    return tabla
