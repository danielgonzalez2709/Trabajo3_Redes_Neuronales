"""M2 — análisis descriptivo (JO-2, fase A): secciones 3 y 4 de la plantilla común (núcleo §5.12) y muestra para anotar.

Sin red; lee ``data/processed/m2/`` (``indice.csv`` y las imágenes 224x224 versionadas) y ``results/data/m2/particion/resumen.json``.
No toca ``ficha.json``, ``calidad.csv``, ``diccionario.json`` ni ``procesado.json`` (son de ``m2-datos``) ni recalcula la partición.

Salida en ``results/data/m2/eda/``:
  balance_clases.csv           imágenes por clase (n, %) y por split (sección 3)
  resolucion_por_clase.csv     ``ancho``×``alto`` originales por clase (los de JO-1, ya con la orientación EXIF)
  brillo_por_imagen.csv        brillo medio de cada imagen (sección 4)
  brillo_por_clase.csv         media, desviación, cuantiles y extremos del brillo por clase
  brillo_prueba.json           Kruskal-Wallis entre clases con su tamaño de efecto y una sensibilidad por grupo
  duplicados_resumen.json      resumen tomado de ``resumen.json`` de la partición (no se recalcula)
  anotacion/muestra.csv        N imágenes por clase para anotar (vehículo y ángulo); NUNCA pisa lo que escribió José
  anotacion/revision_NN.jpg    hojas de revisión con las etiquetas de IA (solo si existe la pre-anotación de IA)
  brillo_dispersion.json       Brown-Forsythe del brillo entre clases y de la clase foco contra el resto (JO-2, fase B)
Solo con la revisión humana completa de ``muestra.csv`` (fase B; si falta, no se escribe nada de esto y se avisa):
  anotacion/acuerdo.json       acuerdo y kappa de Cohen IA vs. humano por variable, matriz de confusión y correcciones
  anotacion/cruces.json        clase × vehículo, clase × ángulo y vehículo × ángulo (HUMANOS): conteos, %, chi² por permutación, V de
                               Cramér y contrastes 2x2 de Fisher
  anotacion/cruce_<a>_x_<b>.csv  conteos y % por fila de cada cruce
  hipotesis.json               H-M2-1…7 (contrato §5.12, todas ``pendiente``); las cifras salen de esta misma corrida y lo que depende
                               de la revisión humana se escribe «No disponible: …» si falta (se escribe siempre, al final)
y en ``blog/docs/figures/m2/``: ``balance_clases.png``, ``brillo_por_clase.png``, ``ejemplos_por_clase.png`` y, en la fase B,
``cruces_clase_angulo_vehiculo.png``.

Definiciones (las fijan las pruebas de ``tests/test_eda_m2.py``):
  luminancia   Y = 0,299·R + 0,587·G + 0,114·B (ITU-R BT.601, la de ``Image.convert("L")`` de PIL); brillo = media de Y
  epsilon²     H / (n − 1), con H de Kruskal-Wallis (sin corrección); TODO(cita): confirmar la referencia del estimador antes
               de citarla en el blog.
  muestra      por clase, ``por_clase`` imágenes de grupos de casi duplicados distintos (dentro de la clase y, si hay de sobra,
               también entre clases); se procesan las clases de menos a más grupos y cada una elige entre los grupos aún no usados.

  kappa        (p_o − p_e) / (1 − p_e) sobre la unión de categorías observadas; con p_e = 1 no está definido (None).
  V de Cramér  sqrt(chi² / (n·(min(filas, columnas) − 1))), chi² de Pearson sin corrección, solo con categorías observadas.
  p del cruce  permutación del chi² (celdas esperadas chicas): (1 + #{chi²* ≥ chi²}) / (1 + B). La muestra son 100 imágenes, una
               por grupo de casi duplicados, 20 por clase por diseño: los marginales de clase NO son los del conjunto y todo es
               exploratorio.

Toda aleatoriedad sale de ``make_rng(semilla, run_id)`` (``src/comun/seeds.py``) con la semilla de la config.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import stats

from src.comun.eda import escribir_hipotesis
from src.comun.results import load_json, save_json
from src.comun.seeds import make_rng

COLUMNAS_INDICE = ["id", "archivo", "clase", "grupo_duplicado", "split", "ancho", "alto"]
COLUMNAS_BASE = ["id", "archivo", "clase", "grupo_duplicado", "split"]
HUMANAS = ("vehiculo_humano", "angulo_humano", "nota")
CLAVES_RESUMEN = ("n_imagenes", "n_grupos", "distribucion_tamanos", "imagenes_en_grupos_de_2_o_mas", "grupo_mas_grande",
                  "pares_entre_clases", "grupos_con_clases_mezcladas", "fuga_residual", "umbrales", "huella_particion",
                  "sha256_indice")
TAM = 224


# =========================================================================== configuración
def _entero_positivo(valor, nombre: str) -> None:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ValueError(f"{nombre} {valor!r} inválido: debe ser un entero >= 1")


def validar_config(cfg: dict) -> None:
    """Falla ANTES de calcular nada si la config pide algo que el código no soporta (el mensaje nombra la clave)."""
    if not cfg["splits"] or not all(isinstance(s, str) for s in cfg["splits"]):
        raise ValueError(f"splits {cfg['splits']!r} inválido: debe ser una lista no vacía de nombres")
    coef = cfg["brillo"]["coeficientes_rgb"]
    if not (isinstance(coef, list) and len(coef) == 3 and all(isinstance(c, (int, float)) and c >= 0 for c in coef)):
        raise ValueError(f"brillo.coeficientes_rgb {coef!r} inválido: deben ser 3 números >= 0 (R, G, B)")
    if not math.isclose(sum(coef), 1.0, abs_tol=1e-9):
        raise ValueError(f"brillo.coeficientes_rgb {coef!r} inválido: deben sumar 1 (así el brillo queda en 0–255)")
    qs = cfg["brillo"]["cuantiles"]
    if not qs or not all(isinstance(q, (int, float)) and 0 < q < 1 for q in qs):
        raise ValueError(f"brillo.cuantiles {qs!r} inválido: debe ser una lista no vacía de fracciones en (0, 1)")
    _entero_positivo(cfg["muestra"]["por_clase"], "muestra.por_clase")
    _entero_positivo(cfg["revision"]["por_hoja"], "revision.por_hoja")
    _entero_positivo(cfg["revision"]["columnas"], "revision.columnas")
    _entero_positivo(cfg["ejemplos"]["por_clase"], "ejemplos.por_clase")
    _entero_positivo(cfg["cruces"]["n_permutaciones"], "cruces.n_permutaciones")
    hip = cfg["hipotesis"]
    for clave in ("par_confuso", "par_segundo"):
        v = hip.get(clave)
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) and x for x in v) and v[0] != v[1]):
            raise ValueError(f"hipotesis.{clave} {v!r} inválido: deben ser 2 nombres de clase distintos")
    for clave in ("clase_giro", "clase_cajon", "clase_seguridad"):
        if not (isinstance(hip.get(clave), str) and hip[clave]):
            raise ValueError(f"hipotesis.{clave} {hip.get(clave)!r} inválido: debe ser un nombre de clase")
    categorias = hip.get("categorias")
    claves_cat = ("vehiculo_bus", "vehiculo_otro", "angulo_lateral", "angulo_diagonal", "angulo_frontal")
    for clave in claves_cat:
        if not (isinstance(categorias, dict) and isinstance(categorias.get(clave), str) and categorias[clave]):
            raise ValueError(f"hipotesis.categorias.{clave} {None if not isinstance(categorias, dict) else categorias.get(clave)!r} inválido: "
                             "debe ser una categoría del libro de códigos")
    if categorias["vehiculo_bus"] == categorias["vehiculo_otro"]:
        raise ValueError("hipotesis.categorias: vehiculo_bus y vehiculo_otro deben ser categorías distintas")
    if len({categorias["angulo_lateral"], categorias["angulo_diagonal"], categorias["angulo_frontal"]}) != 3:
        raise ValueError("hipotesis.categorias: angulo_lateral, angulo_diagonal y angulo_frontal deben ser categorías distintas")
    if hip["clase_cajon"] != cfg["dispersion_brillo"]["clase_foco"]:
        raise ValueError(f"hipotesis.clase_cajon {hip['clase_cajon']!r} debe coincidir con dispersion_brillo.clase_foco "
                         f"{cfg['dispersion_brillo']['clase_foco']!r}")
    if isinstance(hip.get("alfa"), bool) or not isinstance(hip.get("alfa"), (int, float)) or not 0 < hip["alfa"] < 1:
        raise ValueError(f"hipotesis.alfa {hip.get('alfa')!r} inválido: debe estar en (0, 1)")
    for bloque in ("prueba_brillo", "muestra", "cruces", "dispersion_brillo"):
        for clave in ("semilla", "run_id"):
            if isinstance(cfg[bloque][clave], bool) or not isinstance(cfg[bloque][clave], int):
                raise ValueError(f"{bloque}.{clave} {cfg[bloque][clave]!r} inválido: debe ser un entero")


# =========================================================================== estadística y tablas
def luminancia(imagen_rgb: np.ndarray, coeficientes) -> float:
    """Brillo = media sobre los píxeles de Y = c_R·R + c_G·G + c_B·B (``imagen_rgb``: alto×ancho×3, 0–255)."""
    a = np.asarray(imagen_rgb, dtype=np.float64)
    if a.ndim != 3 or a.shape[2] != 3:
        raise ValueError(f"se esperaba una imagen alto×ancho×3 y llegó {a.shape}")
    return float((a @ np.asarray(coeficientes, dtype=np.float64)).mean())


def epsilon_cuadrado(h: float, n: int) -> float:
    """Tamaño de efecto de Kruskal-Wallis: H / (n − 1)."""
    if n < 2:
        raise ValueError("epsilon_cuadrado necesita n >= 2")
    return float(h) / (n - 1)


def tabla_balance(indice: pd.DataFrame, splits: list[str]) -> pd.DataFrame:
    """Imágenes por clase (``n``, ``pct``) y por split (``n_<split>``, ``pct_<split>``: % del total del split)."""
    desconocidos = sorted(set(indice["split"]) - set(splits))
    if desconocidos:
        raise ValueError(f"split desconocido en el índice: {desconocidos} (esperados {list(splits)})")
    cruce = pd.crosstab(indice["clase"], indice["split"]).reindex(columns=list(splits), fill_value=0)
    t = pd.DataFrame({"clase": cruce.index, "n": cruce.sum(axis=1).to_numpy()})
    t["pct"] = 100.0 * t["n"] / t["n"].sum()
    for s in splits:
        t[f"n_{s}"] = cruce[s].to_numpy()
    for s in splits:
        t[f"pct_{s}"] = 100.0 * t[f"n_{s}"] / t[f"n_{s}"].sum()
    return t.reset_index(drop=True)


def tabla_resolucion(indice: pd.DataFrame) -> pd.DataFrame:
    """Distribución de (``ancho``, ``alto``) originales por clase, de mayor a menor frecuencia."""
    t = indice.groupby(["clase", "ancho", "alto"]).size().rename("n").reset_index()
    t["pct_clase"] = 100.0 * t["n"] / t.groupby("clase")["n"].transform("sum")
    return t.sort_values(["clase", "n", "ancho", "alto"], ascending=[True, False, True, True]).reset_index(drop=True)


def resumen_brillo(df: pd.DataFrame, cuantiles: list[float]) -> pd.DataFrame:
    """Brillo por clase: n, media, desviación (ddof = 1), mediana, cuantiles pedidos (``qNN``), mínimo y máximo."""
    filas = []
    for clase, g in df.groupby("clase", sort=True):
        x = g["brillo"].to_numpy(dtype=float)
        fila = {"clase": clase, "n": len(x), "media": x.mean(), "desviacion": x.std(ddof=1) if len(x) > 1 else 0.0,
                "mediana": float(np.median(x)), "minimo": x.min(), "maximo": x.max()}
        for q in cuantiles:
            fila[f"q{round(100 * q):02d}"] = float(np.quantile(x, q))
        filas.append(fila)
    return pd.DataFrame(filas)


def _kruskal(df: pd.DataFrame) -> dict:
    grupos = [g["brillo"].to_numpy(dtype=float) for _, g in df.groupby("clase", sort=True)]
    if len(grupos) < 2:
        raise ValueError("la prueba entre clases necesita al menos 2 clases")
    h, p = stats.kruskal(*grupos)
    n = int(sum(len(g) for g in grupos))
    return {"n": n, "k": len(grupos), "gl": len(grupos) - 1, "H": float(h), "p": float(p),
            "epsilon_cuadrado": epsilon_cuadrado(float(h), n)}


def prueba_brillo(df: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Kruskal-Wallis del brillo entre clases + epsilon²; sensibilidad con una imagen por (grupo, clase) elegida con ``rng``.

    Las imágenes de un mismo grupo de casi duplicados no son independientes: el p de la prueba con todas las imágenes es
    optimista; la sensibilidad lo repite con una por (grupo, clase) (sigue sin ser independencia entre conductores)."""
    r = _kruskal(df)
    ordenado = df.sort_values(["clase", "grupo_duplicado", "id"] if "id" in df else ["clase", "grupo_duplicado"])
    elegidas = []
    for _, g in ordenado.groupby(["clase", "grupo_duplicado"], sort=True):
        elegidas.append(g.iloc[int(rng.integers(len(g)))])
    r["sensibilidad_una_por_grupo_y_clase"] = _kruskal(pd.DataFrame(elegidas))
    return r


def brillo_por_imagen(indice: pd.DataFrame, carpeta: Path, coeficientes) -> pd.DataFrame:
    """Brillo medio de cada imagen versionada (``carpeta`` / ``archivo``), en el orden del índice."""
    brillos = []
    for archivo in indice["archivo"]:
        with Image.open(Path(carpeta) / archivo) as im:
            brillos.append(luminancia(np.asarray(im.convert("RGB")), coeficientes))
    salida = indice[["id", "clase", "grupo_duplicado", "split"]].copy()
    salida["brillo"] = brillos
    return salida.reset_index(drop=True)


# =========================================================================== fase B: acuerdo, cruces y dispersión
def revision_humana_completa(muestra: pd.DataFrame, columnas=("vehiculo_humano", "angulo_humano")) -> bool:
    """Verdadero solo si hay filas y ninguna de ``columnas`` está vacía en ninguna fila."""
    return len(muestra) > 0 and not any(_vacio(muestra[c]).any() for c in columnas)


def validar_etiquetas_humanas(muestra: pd.DataFrame, categorias: dict) -> None:
    """Las etiquetas humanas solo usan categorías del libro de códigos (el mensaje nombra la columna)."""
    for col, variable in (("vehiculo_humano", "vehiculo"), ("angulo_humano", "angulo")):
        malos = sorted(set(muestra[col].fillna("").astype(str).str.strip()) - set(categorias[variable]))
        if malos:
            raise ValueError(f"{col}: valores fuera del libro de códigos {malos} (válidos: {list(categorias[variable])})")


def kappa_cohen(a, b) -> dict:
    """Acuerdo observado y kappa de Cohen (sin ponderar) entre dos anotadores, sobre la unión de sus categorías."""
    a, b = [str(x) for x in a], [str(x) for x in b]
    if len(a) != len(b):
        raise ValueError(f"las dos anotaciones deben tener la misma longitud ({len(a)} frente a {len(b)})")
    if not a:
        raise ValueError("no hay anotaciones que comparar")
    cats = sorted(set(a) | set(b))
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    p_e = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    kappa = None if math.isclose(p_e, 1.0, abs_tol=1e-12) else (p_o - p_e) / (1 - p_e)
    return {"n": n, "acuerdo": p_o, "acuerdo_esperado_por_azar": p_e, "kappa": kappa, "categorias": cats}


def matriz_confusion(ia, humano, cats_ia, cats_humano) -> dict:
    """Conteos ``{categoría_IA: {categoría_humana: n}}`` (filas = IA, columnas = humano); incluye categorías sin casos."""
    t = {c: {h: 0 for h in cats_humano} for c in cats_ia}
    for x, y in zip(ia, humano):
        if x not in t or y not in t[x]:
            raise ValueError(f"etiqueta fuera de las categorías del libro de códigos: IA {x!r}, humano {y!r}")
        t[x][y] += 1
    return t


def acuerdo_anotacion(muestra: pd.DataFrame, categorias: dict) -> dict:
    """Acuerdo IA vs. humano por variable (``vehiculo``, ``angulo``): kappa, acuerdo, correcciones y matriz de confusión."""
    salida = {"n": int(len(muestra)),
              "nota": "Filas = etiqueta de la IA, columnas = etiqueta de José. Las columnas humanas son la verdad del análisis; "
                      "el kappa mide cuánto de la pre-anotación sobrevivió a la revisión (no es un acuerdo entre anotadores "
                      "independientes: José vio las etiquetas de la IA al revisar, así que puede estar inflado por anclaje)."}
    for variable in ("vehiculo", "angulo"):
        ia, hu = muestra[f"{variable}_ia"].astype(str).tolist(), muestra[f"{variable}_humano"].astype(str).str.strip().tolist()
        k = kappa_cohen(ia, hu)
        cats = list(categorias[variable])
        salida[variable] = {"acuerdo": k["acuerdo"], "acuerdo_esperado_por_azar": k["acuerdo_esperado_por_azar"],
                            "kappa": k["kappa"], "correcciones": int(sum(x != y for x, y in zip(ia, hu))),
                            "ia_no_determinable": int(sum(x == "no_determinable" for x in ia)),
                            "ia_no_determinable_por_clase": {c: int(((muestra["clase"] == c) & (muestra[f"{variable}_ia"] == "no_determinable")).sum())
                                                             for c in sorted(muestra["clase"].unique())},
                            "humano_no_determinable": int(sum(y == "no_determinable" for y in hu)),
                            "categorias": cats, "matriz_confusion_ia_x_humano": matriz_confusion(ia, hu, cats, cats)}
    return salida


def estadistico_cruce(tabla: np.ndarray) -> dict:
    """chi² de Pearson (sin corrección), gl y V de Cramér de una tabla de conteos sin filas ni columnas vacías."""
    t = np.asarray(tabla, dtype=float)
    n = t.sum()
    esperado = np.outer(t.sum(axis=1), t.sum(axis=0)) / n
    chi2 = float(((t - esperado) ** 2 / esperado).sum())
    gl = (t.shape[0] - 1) * (t.shape[1] - 1)
    return {"chi2": chi2, "gl": gl, "V": float(math.sqrt(chi2 / (n * (min(t.shape) - 1)))), "esperado": esperado}


def _suma_cuadrados(codigos_a: np.ndarray, codigos_b: np.ndarray, r: int, c: int, inv_esperado: np.ndarray) -> float:
    """Σ obs² / esperado de la tabla r×c de los códigos (chi² + n)."""
    obs = np.bincount(codigos_a * c + codigos_b, minlength=r * c).reshape(r, c).astype(float)
    return float((obs * obs * inv_esperado).sum())


def cruce(df: pd.DataFrame, col_a: str, col_b: str, n_permutaciones: int, rng: np.random.Generator,
          categorias_a=None, categorias_b=None) -> dict:
    """Cruce ``col_a × col_b``: conteos, % por fila (de ``col_a``), esperados, chi² por permutación y V de Cramér.

    Solo entran las categorías observadas (las de ``categorias_*`` que no aparecen se descartan: darían esperados 0). Con menos de
    2 categorías en alguna variable no hay estadístico (``None``)."""
    a, b = df[col_a].astype(str).str.strip(), df[col_b].astype(str).str.strip()
    ca = [c for c in (categorias_a if categorias_a is not None else sorted(a.unique())) if (a == c).any()]
    cb = [c for c in (categorias_b if categorias_b is not None else sorted(b.unique())) if (b == c).any()]
    ia, ib = pd.Categorical(a, categories=ca).codes, pd.Categorical(b, categories=cb).codes
    if (ia < 0).any() or (ib < 0).any():
        raise ValueError(f"valores de {col_a} o {col_b} fuera de las categorías pedidas")
    n = len(a)
    tabla = np.zeros((len(ca), len(cb)), dtype=int)
    np.add.at(tabla, (ia, ib), 1)
    salida = {"variables": [col_a, col_b], "n": int(n), "categorias_a": ca, "categorias_b": cb,
              "conteos": {f: {c: int(tabla[i, j]) for j, c in enumerate(cb)} for i, f in enumerate(ca)},
              "pct_fila": {f: {c: 100.0 * tabla[i, j] / tabla[i].sum() for j, c in enumerate(cb)} for i, f in enumerate(ca)},
              "prueba": "chi² de Pearson por permutación de una de las variables", "n_permutaciones": int(n_permutaciones)}
    if len(ca) < 2 or len(cb) < 2:
        salida.update({"esperados": {}, "esperado_minimo": None, "pct_celdas_esperado_menor_5": None, "chi2": None, "gl": None,
                       "V": None, "p_permutacion": None})
        return salida
    est = estadistico_cruce(tabla)
    esp = est["esperado"]
    salida["esperados"] = {f: {c: float(esp[i, j]) for j, c in enumerate(cb)} for i, f in enumerate(ca)}
    salida["esperado_minimo"] = float(esp.min())
    salida["pct_celdas_esperado_menor_5"] = 100.0 * float((esp < 5).mean())
    # Los marginales no cambian al permutar, así que chi² = Σ obs²/esperado − n con el mismo esperado.
    inv = 1.0 / esp
    obs_rapido = _suma_cuadrados(ia, ib, len(ca), len(cb), inv)
    ge = 0
    for _ in range(int(n_permutaciones)):
        if _suma_cuadrados(ia, rng.permutation(ib), len(ca), len(cb), inv) >= obs_rapido - 1e-9:
            ge += 1
    chi2_obs = est["chi2"]
    salida.update({"chi2": chi2_obs, "gl": est["gl"], "V": est["V"], "p_permutacion": (1 + ge) / (1 + int(n_permutaciones))})
    return salida


def contraste_fisher(df: pd.DataFrame, col_clase: str, clase: str, col_var: str, categoria: str) -> dict:
    """2x2 «``clase`` contra el resto» × «``categoria`` contra las demás» con Fisher exacto bilateral."""
    clases, var = df[col_clase].astype(str), df[col_var].astype(str).str.strip()
    if not (clases == clase).any():
        raise ValueError(f"la clase {clase!r} no existe en {col_clase}")
    if not (var == categoria).any():
        raise ValueError(f"la categoría {categoria!r} no existe en {col_var}")
    en, con = clases == clase, var == categoria
    a, b, c, d = int((en & con).sum()), int((en & ~con).sum()), int((~en & con).sum()), int((~en & ~con).sum())
    odds, p = stats.fisher_exact([[a, b], [c, d]])
    pct_c, pct_r = 100.0 * a / (a + b), 100.0 * c / (c + d)
    return {"clase": clase, "variable": col_var, "categoria": categoria, "a": a, "b": b, "c": c, "d": d,
            "pct_clase": pct_c, "pct_resto": pct_r, "diferencia_pp": pct_c - pct_r,
            "razon_de_momios": float(odds) if math.isfinite(odds) else None, "p": float(p), "prueba": "Fisher exacto bilateral"}


def _dispersion(df: pd.DataFrame, clase_foco: str) -> dict:
    grupos = [g["brillo"].to_numpy(dtype=float) for _, g in df.groupby("clase", sort=True)]
    w, p = stats.levene(*grupos, center="median")
    foco = df.loc[df["clase"] == clase_foco, "brillo"].to_numpy(dtype=float)
    resto = df.loc[df["clase"] != clase_foco, "brillo"].to_numpy(dtype=float)
    if len(foco) < 2 or len(resto) < 2:
        raise ValueError(f"la clase foco {clase_foco!r} no tiene suficientes imágenes (o no hay otras clases)")
    wf, pf = stats.levene(foco, resto, center="median")
    return {"n": int(len(df)),
            "levene_todas_las_clases": {"k": len(grupos), "gl": len(grupos) - 1, "W": float(w), "p": float(p)},
            "foco_contra_resto": {"clase": clase_foco, "n_foco": int(len(foco)), "n_resto": int(len(resto)),
                                  "desviacion_foco": float(foco.std(ddof=1)), "desviacion_resto": float(resto.std(ddof=1)),
                                  "cociente_de_desviaciones": float(foco.std(ddof=1) / resto.std(ddof=1)),
                                  "W": float(wf), "p": float(pf)}}


def prueba_dispersion_brillo(df: pd.DataFrame, rng: np.random.Generator, clase_foco: str) -> dict:
    """Brown-Forsythe del brillo (Levene con la mediana) entre clases y de ``clase_foco`` contra el resto; sensibilidad con
    una imagen por (grupo, clase) elegida con ``rng`` (como ``prueba_brillo``)."""
    r = _dispersion(df, clase_foco)
    ordenado = df.sort_values(["clase", "grupo_duplicado", "id"])
    elegidas = [g.iloc[int(rng.integers(len(g)))] for _, g in ordenado.groupby(["clase", "grupo_duplicado"], sort=True)]
    r["sensibilidad_una_por_grupo_y_clase"] = _dispersion(pd.DataFrame(elegidas), clase_foco)
    r.update({"prueba": "Brown-Forsythe (Levene con la mediana)", "variable": "brillo medio de la imagen",
              "nota": "Compara la dispersión del brillo, no su nivel. Las imágenes de un grupo de casi duplicados no son independientes "
                      "(ver sensibilidad_una_por_grupo_y_clase)."})
    return r


def _tabla_cruce(c: dict, nombre_a: str) -> pd.DataFrame:
    filas = []
    for f in c["categorias_a"]:
        fila = {nombre_a: f, "n": sum(c["conteos"][f].values())}
        fila.update({f"n_{k}": c["conteos"][f][k] for k in c["categorias_b"]})
        fila.update({f"pct_{k}": c["pct_fila"][f][k] for k in c["categorias_b"]})
        filas.append(fila)
    return pd.DataFrame(filas)


def _aviso_cruces(n: int, por_clase: int) -> str:
    return (f"Exploratorio: la muestra son {n} imágenes, una por grupo de casi duplicados (grupos distintos dentro de cada clase), "
            f"{por_clase} por clase por diseño; los marginales por clase no son los del conjunto, las etiquetas son humanas (revisión "
            "de José sobre una pre-anotación de IA) y los p de la permutación no se corrigen por comparaciones múltiples.")


def calcular_cruces(muestra: pd.DataFrame, cfg: dict, categorias: dict) -> dict:
    """Los tres cruces con las columnas humanas, más los contrastes 2x2 de la config."""
    c = cfg["cruces"]
    col_v, col_a = c["columnas"]["vehiculo"], c["columnas"]["angulo"]
    df = muestra.copy()
    rng = make_rng(c["semilla"], c["run_id"])
    clases = sorted(df["clase"].unique())
    pares = (("clase_x_vehiculo", "clase", col_v, clases, categorias["vehiculo"]),
             ("clase_x_angulo", "clase", col_a, clases, categorias["angulo"]),
             ("vehiculo_x_angulo", col_v, col_a, categorias["vehiculo"], categorias["angulo"]))
    cruces = {nombre: cruce(df, x, y, c["n_permutaciones"], rng, ca, cb) for nombre, x, y, ca, cb in pares}
    columna = {"vehiculo": col_v, "angulo": col_a}
    contrastes = []
    for k in c.get("contrastes", []):
        r = contraste_fisher(df, "clase", k["clase"], columna[k["variable"]], k["categoria"])
        r["origen"] = k.get("origen", "")
        contrastes.append(r)
    return {"aviso": _aviso_cruces(len(df), cfg["muestra"]["por_clase"]), "n": int(len(df)), "semilla_efectiva": c["semilla"] + c["run_id"], "cruces": cruces,
            "contrastes": contrastes}


# =========================================================================== muestra y anotación
def elegir_muestra(indice: pd.DataFrame, por_clase: int, rng: np.random.Generator) -> tuple[pd.DataFrame, dict]:
    """``por_clase`` imágenes por clase, cada una de un grupo distinto dentro de su clase y, si se puede, sin repetir grupo
    entre clases. Las clases con menos grupos eligen primero. No depende del orden de las filas de ``indice``."""
    idx = indice.sort_values("id").reset_index(drop=True)
    grupos = {c: sorted(g["grupo_duplicado"].unique()) for c, g in idx.groupby("clase", sort=True)}
    pobres = [c for c, gs in grupos.items() if len(gs) < por_clase]
    if pobres:
        raise ValueError("no hay grupos suficientes para la muestra: " + ", ".join(
            f"{c} tiene {len(grupos[c])} grupos (< {por_clase})" for c in pobres))
    usados: set[str] = set()
    filas = []
    for clase in sorted(grupos, key=lambda c: (len(grupos[c]), c)):
        libres = [g for g in grupos[clase] if g not in usados]
        elegidos = [libres[i] for i in rng.choice(len(libres), size=min(por_clase, len(libres)), replace=False)]
        if len(elegidos) < por_clase:
            ocupados = [g for g in grupos[clase] if g in usados]
            elegidos += [ocupados[i] for i in rng.choice(len(ocupados), size=por_clase - len(elegidos), replace=False)]
        usados.update(elegidos)
        for g in elegidos:
            candidatas = idx[(idx["clase"] == clase) & (idx["grupo_duplicado"] == g)]
            filas.append(candidatas.iloc[int(rng.integers(len(candidatas)))])
    muestra = pd.DataFrame(filas)[COLUMNAS_BASE].sort_values(["clase", "id"]).reset_index(drop=True)
    clases_por_grupo = muestra.groupby("grupo_duplicado")["clase"].nunique()
    return muestra, {"grupos_compartidos_entre_clases": int((clases_por_grupo > 1).sum()),
                     "orden_de_eleccion_de_clases": sorted(grupos, key=lambda c: (len(grupos[c]), c))}


def _vacio(serie: pd.Series) -> pd.Series:
    return serie.fillna("").astype(str).str.strip() == ""


def armar_muestra(nueva: pd.DataFrame, pre: pd.DataFrame | None, previa: pd.DataFrame | None, columnas: list[str],
                  humanas=HUMANAS) -> pd.DataFrame:
    """Une la muestra elegida con las etiquetas de IA (por ``id``) y con las anotaciones humanas ya escritas (por ``id``).

    Si ``previa`` trae algo en las columnas humanas, la muestra no puede cambiar (mismos ``id``): se rechaza con
    ``ValueError`` antes de escribir, para no perder trabajo. Con ``pre`` en ``None`` se conservan las etiquetas de IA de ``previa``."""
    m = nueva[COLUMNAS_BASE].copy().reset_index(drop=True)
    for col in columnas:
        if col not in m.columns:
            m[col] = ""
    if previa is not None:
        previa = previa.copy()
        for col in ("vehiculo_ia", "angulo_ia", *humanas):
            if col not in previa.columns:
                previa[col] = ""
        previa = previa.fillna("").astype(str)
        hay_humanas = any((~_vacio(previa[c])).any() for c in humanas)
        if hay_humanas and set(previa["id"]) != set(m["id"]):
            raise ValueError("la muestra pedida difiere de la que ya tiene anotaciones humanas; no se escribe nada para no "
                             "perderlas (borra o mueve muestra.csv si de verdad quieres rehacerla)")
        previa = previa.drop_duplicates("id").set_index("id")
        for col in humanas:
            m[col] = m["id"].map(previa[col]).fillna("")
        if pre is None:
            for col in ("vehiculo_ia", "angulo_ia"):
                m[col] = m["id"].map(previa[col]).fillna("")
    if pre is not None:
        p = pre.drop_duplicates("id").set_index("id")
        for col in ("vehiculo_ia", "angulo_ia"):
            m[col] = m["id"].map(p[col]).fillna("")
    return m[columnas]


def validar_pre_anotacion(pre: pd.DataFrame, ids, categorias: dict) -> None:
    """La pre-anotación de IA cubre exactamente ``ids`` (sin repetidos) y solo usa categorías del libro de códigos."""
    for col in ("id", "vehiculo_ia", "angulo_ia"):
        if col not in pre.columns:
            raise ValueError(f"la pre-anotación no tiene la columna {col!r}")
    ids = list(ids)
    repetidos = pre["id"][pre["id"].duplicated()].unique().tolist()
    if repetidos:
        raise ValueError(f"ids repetidos en la pre-anotación: {repetidos[:5]}")
    sobran = sorted(set(pre["id"]) - set(ids))
    if sobran:
        raise ValueError(f"ids que no están en la muestra: {sobran[:5]}")
    faltan = sorted(set(ids) - set(pre["id"]))
    if faltan:
        raise ValueError(f"faltan {len(faltan)} ids en la pre-anotación, p. ej. {faltan[:5]}")
    for col, variable in (("vehiculo_ia", "vehiculo"), ("angulo_ia", "angulo")):
        malos = sorted(set(pre[col].fillna("").astype(str)) - set(categorias[variable]))
        if malos:
            raise ValueError(f"{col}: valores fuera del libro de códigos {malos} (válidos: {list(categorias[variable])})")


def escribir_hojas(muestra: pd.DataFrame, carpeta_procesada: Path, destino: Path, por_hoja: int, columnas: int,
                   calidad: int) -> list[Path]:
    """``revision_NN.jpg``: ``por_hoja`` imágenes por hoja, en el orden de ``muestra``, con su ``id`` y las dos etiquetas de
    IA escritas encima (la clase NO se muestra, para que la revisión no dependa de ella)."""
    for col in ("vehiculo_ia", "angulo_ia"):
        if (_vacio(muestra[col])).any():
            raise ValueError(f"faltan etiquetas de la pre-anotación de IA ({col}); no se pueden hacer las hojas de revisión")
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    fuente = ImageFont.load_default(size=15)
    n_hojas = math.ceil(len(muestra) / por_hoja)
    rutas = []
    for h in range(n_hojas):
        trozo = muestra.iloc[h * por_hoja:(h + 1) * por_hoja]
        filas = math.ceil(len(trozo) / columnas)
        hoja = Image.new("RGB", (columnas * TAM, filas * TAM), "white")
        dibujo = ImageDraw.Draw(hoja)
        for k, (_, f) in enumerate(trozo.iterrows()):
            x, y = (k % columnas) * TAM, (k // columnas) * TAM
            with Image.open(Path(carpeta_procesada) / f["archivo"]) as im:
                hoja.paste(im.convert("RGB").resize((TAM, TAM)), (x, y))
            dibujo.rectangle([x, y, x + TAM, y + 20], fill=(0, 0, 0))
            dibujo.text((x + 3, y + 2), str(f["id"]), fill=(255, 255, 255), font=fuente)
            dibujo.rectangle([x, y + TAM - 40, x + TAM, y + TAM], fill=(0, 0, 0))
            dibujo.text((x + 3, y + TAM - 38), f"veh: {f['vehiculo_ia']}", fill=(255, 255, 0), font=fuente)
            dibujo.text((x + 3, y + TAM - 19), f"ang: {f['angulo_ia']}", fill=(255, 255, 0), font=fuente)
        ruta = destino / f"revision_{h + 1:02d}.jpg"
        hoja.save(ruta, quality=calidad)
        rutas.append(ruta)
    for vieja in sorted(destino.glob("revision_*.jpg")):          # hojas sobrantes de una corrida con más hojas
        if vieja not in rutas:
            vieja.unlink()
    return rutas


# =========================================================================== figuras
def _colores(clases: list[str]) -> dict:
    from src.viz import paleta as p

    return {c: p.CATEGORICA[i % len(p.CATEGORICA)] for i, c in enumerate(sorted(clases))}


def figura_balance(balance: pd.DataFrame, splits: list[str]):
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    from src.viz import paleta as p
    from src.viz.estilo import aplicar_estilo

    aplicar_estilo()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    fondo = np.zeros(len(balance))
    for i, s in enumerate(splits):
        ax.barh(balance["clase"], balance[f"n_{s}"], left=fondo, color=p.CATEGORICA[i % len(p.CATEGORICA)], label=s)
        fondo += balance[f"n_{s}"].to_numpy()
    for y, (n, pct) in enumerate(zip(balance["n"], balance["pct"])):
        ax.text(n + 15, y, f"{n} ({pct:.1f} %)", va="center", color=p.TINTA_SECUNDARIA, fontsize=9)
    ax.set_xlim(0, balance["n"].max() * 1.22)
    ax.invert_yaxis()
    ax.set_xlabel("imágenes")
    ax.set_title("Imágenes por clase y por split")
    ax.legend(loc="lower right")
    ax.grid(axis="y", visible=False)
    return fig


def figura_brillo(df: pd.DataFrame):
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    from src.viz import paleta as p
    from src.viz.estilo import aplicar_estilo

    aplicar_estilo()
    clases = sorted(df["clase"].unique())
    colores = _colores(clases)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    caja = ax.boxplot([df.loc[df["clase"] == c, "brillo"] for c in clases], orientation="horizontal", patch_artist=True, widths=0.6,
                      medianprops={"color": p.TINTA, "linewidth": 2}, flierprops={"markersize": 3, "alpha": 0.5})
    ax.set_yticks(range(1, len(clases) + 1), clases)
    for parche, c in zip(caja["boxes"], clases):
        parche.set_facecolor(colores[c])
        parche.set_alpha(0.75)
    ax.invert_yaxis()
    ax.set_xlabel("brillo medio de la imagen (luminancia BT.601, 0–255)")
    ax.set_title("Brillo medio por clase")
    ax.grid(axis="y", visible=False)
    return fig


def figura_ejemplos(muestra: pd.DataFrame, carpeta_procesada: Path, por_clase: int):
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    from src.viz import paleta as p
    from src.viz.estilo import aplicar_estilo

    aplicar_estilo()
    clases = sorted(muestra["clase"].unique())
    fig, ejes = plt.subplots(len(clases), por_clase, figsize=(1.7 * por_clase + 1.2, 1.7 * len(clases)), squeeze=False)
    for i, c in enumerate(clases):
        filas = muestra[muestra["clase"] == c].head(por_clase)
        for j in range(por_clase):
            ax = ejes[i][j]
            ax.axis("off")
            if j < len(filas):
                with Image.open(Path(carpeta_procesada) / filas.iloc[j]["archivo"]) as im:
                    ax.imshow(np.asarray(im.convert("RGB")))
            if j == 0:
                ax.text(-0.06, 0.5, c, transform=ax.transAxes, ha="right", va="center", fontsize=9, color=p.TINTA)
    fig.suptitle("Ejemplos por clase (muestra para anotar, 224×224)", fontsize=11)
    fig.tight_layout()
    return fig


def figura_cruces(cruces: dict):
    """Dos paneles de barras apiladas al 100 % por clase: ángulo (arriba) y vehículo (abajo), con los conteos escritos."""
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    from src.viz import paleta as p
    from src.viz.estilo import aplicar_estilo

    aplicar_estilo()
    fig, ejes = plt.subplots(2, 1, figsize=(8, 6.6))
    for ax, (nombre, titulo) in zip(ejes, (("clase_x_angulo", "Ángulo de la toma por clase"),
                                           ("clase_x_vehiculo", "Tipo de vehículo por clase"))):
        c = cruces[nombre]
        filas, cats = c["categorias_a"], c["categorias_b"]
        fondo = np.zeros(len(filas))
        for k, cat in enumerate(cats):
            pct = np.array([c["pct_fila"][f][cat] for f in filas])
            ax.barh(filas, pct, left=fondo, color=p.CATEGORICA[k % len(p.CATEGORICA)], label=cat, height=0.7)
            for y, (izq, ancho, f) in enumerate(zip(fondo, pct, filas)):
                n = c["conteos"][f][cat]
                if n:
                    ax.text(izq + ancho / 2, y, str(n), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
            fondo += pct
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xlabel("% de las imágenes de la clase en la muestra (número = imágenes)")
        pv = c["p_permutacion"]
        ax.set_title(f"{titulo}  (V de Cramér = {c['V']:.2f}, p de permutación = {pv:.3f})" if pv is not None else titulo, fontsize=10)
        ax.legend(ncol=len(cats), loc="upper center", bbox_to_anchor=(0.5, -0.28), frameon=False, fontsize=8)
        ax.grid(axis="y", visible=False)
    fig.suptitle("Etiquetas humanas de la muestra (100 imágenes, una por grupo; exploratorio)", fontsize=11)
    fig.tight_layout()
    return fig


# =========================================================================== hipótesis (sección 5 de la plantilla)
def validar_categorias_hipotesis(cfg: dict, categorias_libro: dict) -> None:
    """Las categorías que usan las hipótesis (``hipotesis.categorias``) y los contrastes (``cruces.contrastes``) existen en el libro de códigos."""
    cat = cfg["hipotesis"]["categorias"]
    pedidas = [("vehiculo", cat["vehiculo_bus"], "hipotesis.categorias.vehiculo_bus"),
               ("vehiculo", cat["vehiculo_otro"], "hipotesis.categorias.vehiculo_otro"),
               ("angulo", cat["angulo_lateral"], "hipotesis.categorias.angulo_lateral"),
               ("angulo", cat["angulo_diagonal"], "hipotesis.categorias.angulo_diagonal"),
               ("angulo", cat["angulo_frontal"], "hipotesis.categorias.angulo_frontal")]
    pedidas += [(k["variable"], k["categoria"], f"cruces.contrastes ({k['clase']})") for k in cfg["cruces"].get("contrastes", [])]
    for variable, categoria, origen in pedidas:
        if variable not in categorias_libro:
            raise ValueError(f"{origen}: la variable {variable!r} no está en el libro de códigos (variables: {sorted(categorias_libro)})")
        if categoria not in categorias_libro[variable]:
            raise ValueError(f"{origen}: la categoría {categoria!r} no está en el libro de códigos para {variable} "
                             f"(válidas: {list(categorias_libro[variable])})")


def rutas_hipotesis(cfg: dict) -> dict:
    """Rutas de las tablas y figuras que pueden citar las hipótesis (``figura_o_tabla`` solo cita las que existen)."""
    out, anot, fig_dir = Path(cfg["salida"]["carpeta"]), Path(cfg["salida"]["anotacion"]), Path(cfg["figuras"]["carpeta"])
    resumen = Path(cfg["entrada"]["particion_resumen"])
    return {"brillo_clase": out / "brillo_por_clase.csv", "brillo_prueba": out / "brillo_prueba.json",
            "brillo_dispersion": out / "brillo_dispersion.json", "balance": out / "balance_clases.csv",
            "duplicados": out / "duplicados_resumen.json", "frontera": resumen.with_name("frontera.csv"), "resumen_particion": resumen,
            "cruces": anot / "cruces.json", "acuerdo": anot / "acuerdo.json", "muestra": anot / "muestra.csv",
            "cruce_clase_x_vehiculo": anot / "cruce_clase_x_vehiculo.csv", "cruce_clase_x_angulo": anot / "cruce_clase_x_angulo.csv",
            "cruce_vehiculo_x_angulo": anot / "cruce_vehiculo_x_angulo.csv", "fig_cruces": fig_dir / cfg["figura_cruces"],
            "fig_brillo": fig_dir / "brillo_por_clase.png"}


class _NoDisponible(Exception):
    """Falta algo (p. ej. la revisión humana) para escribir la cifra de una hipótesis."""


def _es(texto: str) -> str:
    """Notación en español: coma decimal y espacio fijo como separador de miles (``1,026`` -> ``1 026``; ``0.5`` -> ``0,5``)."""
    texto = re.sub(r"(\d),(\d{3})(?!\d)", lambda m: m.group(1) + " " + m.group(2), texto)
    return re.sub(r"(\d)\.(\d)", lambda m: m.group(1) + "," + m.group(2), texto)


def _contraste(cruces: dict, clase: str, categoria: str) -> dict:
    for k in cruces["contrastes"]:
        if k["clase"] == clase and k["categoria"] == categoria:
            return k
    raise _NoDisponible(f"el contraste de {clase} con {categoria} no está en cruces.contrastes")


def _ranking_pares(pares: dict, par: list[str]) -> tuple[int, int, int]:
    """(conteo del par, puesto del par de mayor a menor, número de pares); la llave es ``a|b`` con las clases en orden alfabético."""
    llave = "|".join(sorted(par))
    if llave not in pares:
        raise _NoDisponible(f"la partición no trae pares casi duplicados para {llave}")
    orden = sorted(pares, key=lambda k: (-pares[k], k))
    return pares[llave], orden.index(llave) + 1, len(pares)


def construir_hipotesis(cfg: dict, balance: pd.DataFrame, brillo_clase: pd.DataFrame, prueba: dict, dispersion: dict,
                        cruces: dict | None, acuerdo: dict | None, particion: dict, rutas: dict) -> list[dict]:
    """Las hipótesis H-M2-1…7 (contrato del núcleo §5.12; ``veredicto`` siempre ``pendiente`` hasta modelar).

    Los enunciados, las justificaciones y la evidencia esperada son texto fijo con las clases de ``cfg['hipotesis']``; TODA cifra
    (justificación, ``resultado`` y ``evidencia``) sale de los resultados calculados en esta corrida. Si algo falta (p. ej. no hay
    revisión humana completa, de la que dependen los cruces y el acuerdo) la hipótesis se escribe igual, con la justificación
    cifrada, el ``resultado`` y la ``evidencia`` marcados «No disponible: <motivo>» (nunca una cifra inventada ni vieja).
    ``rutas``: ``{'brillo_clase', 'brillo_prueba', 'brillo_dispersion', 'balance', 'duplicados', 'resumen_particion', 'cruces',
    'acuerdo', 'frontera', 'cruce_clase_x_vehiculo', 'cruce_clase_x_angulo', 'cruce_vehiculo_x_angulo', 'muestra', 'fig_cruces',
    'fig_brillo'}``; en ``figura_o_tabla`` solo se citan las que existen."""
    h = cfg["hipotesis"]
    alfa = h["alfa"]
    cat = h["categorias"]
    bus, otro = cat["vehiculo_bus"], cat["vehiculo_otro"]
    lateral, diagonal, frontal = cat["angulo_lateral"], cat["angulo_diagonal"], cat["angulo_frontal"]
    bri, bal = brillo_clase.set_index("clase"), balance.set_index("clase")
    aviso = ""
    if cruces is not None:
        aviso = (f"Muestra exploratoria de {cruces['n']} imágenes (una por grupo de casi duplicados, {cfg['muestra']['por_clase']} por clase, "
                 "etiquetas humanas de José); los p no se corrigen por comparaciones múltiples.")
    faltan_clases = sorted({*h["par_confuso"], *h["par_segundo"], h["clase_giro"], h["clase_cajon"], h["clase_seguridad"]} - set(bal.index))
    if faltan_clases:
        raise ValueError(f"hipotesis: clases {faltan_clases} que no existen en el balance (clases: {sorted(bal.index)})")
    sin_humana = "falta la revisión humana completa de muestra.csv (vehiculo_humano y angulo_humano)"

    def tabla_cruces() -> dict:
        """Los tres cruces; ``_NoDisponible`` si no hay revisión humana completa (única razón de ausencia admitida)."""
        if cruces is None:
            raise _NoDisponible(sin_humana)
        return cruces["cruces"]

    def tabla_acuerdo() -> dict:
        if acuerdo is None:
            raise _NoDisponible(sin_humana + " y las etiquetas de la IA")
        return acuerdo

    def conteo(cruce_, fila, columna):
        return tabla_cruces()[cruce_]["conteos"][fila][columna]

    def pct_fila(cruce_, fila, columna):
        return tabla_cruces()[cruce_]["pct_fila"][fila][columna]

    pares = particion["pares_entre_clases"]["por_par_de_clases"]
    fuga = particion["fuga_residual"]
    sens = prueba["sensibilidad_una_por_grupo_y_clase"]
    foco, sd_foco = dispersion["foco_contra_resto"], dispersion["sensibilidad_una_por_grupo_y_clase"]["foco_contra_resto"]
    pc, ps = h["par_confuso"], h["par_segundo"]
    giro, cajon, seg = h["clase_giro"], h["clase_cajon"], h["clase_seguridad"]
    a1, b1 = pc

    # ---- H-M2-1
    def h1():
        tabla_cruces()
        n1, r1, tot = _ranking_pares(pares, pc)
        n2, r2, _ = _ranking_pares(pares, ps)
        total = particion["pares_entre_clases"]["total"]
        apoyo = ("los pares casi duplicados no la desmienten" if r1 == 1 else
                 f"los pares casi duplicados no la apoyan (el par ocupa el puesto {r1} de {tot})")
        just = (f"Es la candidata de la sesión principal; {apoyo}. De los pares casi duplicados entre clases distintas de la partición, "
                f"{a1}|{b1} tiene {n1:,} de {total:,} (puesto {r1} de {tot}) y {ps[0]}|{ps[1]} tiene {n2:,} (puesto {r2}): son la misma escena "
                "segundos después con otra acción (D4 de JO-3: no se corrigen), que el propio conjunto etiqueta distinto. "
                f"Contexto: brillo medio {bri.loc[a1, 'media']:.1f} y {bri.loc[b1, 'media']:.1f} (de 0 a 255), "
                f"vehículo {bus} en {conteo('clase_x_vehiculo', a1, bus)} y {conteo('clase_x_vehiculo', b1, bus)} imágenes, "
                f"ángulo {diagonal} en {conteo('clase_x_angulo', a1, diagonal)} y {conteo('clase_x_angulo', b1, diagonal)} (de {cfg['muestra']['por_clase']} por clase). "
                "No se descarta que una confusión mayor se deba también a ruido de etiqueta en esas ráfagas y no solo al parecido visual. " + aviso)
        res = (f"Pares casi duplicados entre clases: {a1}|{b1} {n1:,} (puesto {r1} de {tot}), {ps[0]}|{ps[1]} {n2:,} (puesto {r2}). "
               f"Brillo medio {bri.loc[a1, 'media']:.1f} frente a {bri.loc[b1, 'media']:.1f}.")
        ev = ("El descriptivo no mide separabilidad; solo muestra el contexto de las dos clases y cuántas ráfagas casi iguales con otra etiqueta tienen. "
              "Se cierra con la matriz de confusión de JO-6.")
        return just, res, ev

    # ---- H-M2-2
    def h2():
        c = tabla_cruces()
        t = _contraste(cruces, giro, lateral)
        ca = c["clase_x_angulo"]
        sig = t["p"] < alfa
        veredicto_desc = "significativo" if sig else f"no significativo al {alfa * 100:g} %"
        just = (f"Candidata de la sesión principal. Con etiquetas humanas, {giro} tiene {conteo('clase_x_angulo', giro, lateral)} de "
                f"{sum(ca['conteos'][giro].values())} tomas con ángulo {lateral} ({pct_fila('clase_x_angulo', giro, lateral):.0f} %) frente a {t['pct_resto']:.1f} % del resto "
                f"de clases (Fisher exacto bilateral p = {t['p']:.3f}, razón de momios "
                f"{'no definida' if t['razon_de_momios'] is None else format(t['razon_de_momios'], '.2f')}); el cruce clase × ángulo completo da V de Cramér = "
                f"{ca['V']:.2f}, p de permutación = {ca['p_permutacion']:.3f} (n = {cruces['n']}). " + aviso)
        res = (f"{giro}: {conteo('clase_x_angulo', giro, lateral)} {lateral}, {conteo('clase_x_angulo', giro, diagonal)} {diagonal}, "
               f"{conteo('clase_x_angulo', giro, frontal)} {frontal} de {sum(ca['conteos'][giro].values())}; {lateral} {t['pct_clase']:.0f} % frente a "
               f"{t['pct_resto']:.1f} % del resto (Fisher p = {t['p']:.3f}).")
        ev = f"Contraste {veredicto_desc} con {cruces['n']} imágenes; origen del contraste: {t['origen']}."
        return just, res, ev

    # ---- H-M2-3
    def h3():
        ac = tabla_acuerdo()["angulo"]
        nd = ac["ia_no_determinable_por_clase"]
        otros = sum(nd.values()) - nd[cajon]
        sost = sd_foco["p"] < alfa and sd_foco["cociente_de_desviaciones"] > 1
        just = (f"La candidata pedía más dispersión de brillo y más «no_determinable». Brillo: con todas las imágenes, desviación {foco['desviacion_foco']:.1f} "
                f"frente a {foco['desviacion_resto']:.1f} del resto (Brown-Forsythe p = {foco['p']:.1e}); con una imagen por (grupo, clase) la desviación es "
                f"{sd_foco['desviacion_foco']:.1f} frente a {sd_foco['desviacion_resto']:.1f} (p = {sd_foco['p']:.3f}): "
                f"{'se sostiene' if sost else 'no se sostiene'}. Ángulo no_determinable de la IA: "
                + ", ".join(f"{c} {v}" for c, v in nd.items()) + f" (de {cfg['muestra']['por_clase']} por clase; {cajon} concentra {nd[cajon]} de {sum(nd.values())}). "
                f"José dejó {ac['humano_no_determinable']} como no_determinable. "
                f"La clase tiene {bal.loc[cajon, 'n']:,} imágenes ({bal.loc[cajon, 'pct']:.1f} %). " + aviso)
        res = (f"Dispersión de brillo de {cajon}: {foco['desviacion_foco']:.1f} frente a {foco['desviacion_resto']:.1f} (todas las imágenes; p = {foco['p']:.1e}); "
               f"{sd_foco['desviacion_foco']:.1f} frente a {sd_foco['desviacion_resto']:.1f} con una por grupo y clase (p = {sd_foco['p']:.3f}). "
               "Ángulo no determinable de la IA por clase: " + ", ".join(f"{c} {v}" for c, v in nd.items()) + ".")
        ev = ("Dispersión de brillo " + ("sostenida" if sost else "no sostenida") + " como propia de la clase al contar una imagen por grupo; "
              "lo «no determinable» por clase está en el resultado.")
        return just, res, ev

    # ---- H-M2-4
    def h4():
        c = tabla_cruces()
        va, cv, ca = c["vehiculo_x_angulo"], c["clase_x_vehiculo"], c["clase_x_angulo"]
        s = _contraste(cruces, seg, bus)
        nb, na = sum(va["conteos"][bus].values()), sum(va["conteos"][otro].values())
        just = (f"En la muestra, {conteo('vehiculo_x_angulo', bus, lateral)} de {nb} imágenes de {bus} tienen ángulo {lateral} ({pct_fila('vehiculo_x_angulo', bus, lateral):.1f} %) "
                f"frente a {conteo('vehiculo_x_angulo', otro, lateral)} de {na} de {otro} ({pct_fila('vehiculo_x_angulo', otro, lateral):.1f} %); "
                f"V de Cramér = {va['V']:.2f}, p de permutación = {va['p_permutacion']:.4f}. Por separado, el vehículo (V = {cv['V']:.2f}, p = {cv['p_permutacion']:.2f}) "
                f"y el ángulo (V = {ca['V']:.2f}, p = {ca['p_permutacion']:.2f}) se asocian con la clase como se indica (n = {cfg['muestra']['por_clase']} por clase). "
                f"{seg} tiene {bus} en {s['pct_clase']:.0f} % frente a {s['pct_resto']:.1f} % del resto (Fisher p = {s['p']:.2f}); "
                f"origen del contraste: {s['origen']}. Los marginales de la muestra (una imagen por grupo) no son los del conjunto. " + aviso)
        res = (f"vehículo × ángulo: V = {va['V']:.2f}, p = {va['p_permutacion']:.4f}; clase × vehículo: V = {cv['V']:.2f}, p = {cv['p_permutacion']:.2f}; "
               f"clase × ángulo: V = {ca['V']:.2f}, p = {ca['p_permutacion']:.2f}.")
        ev = (f"Asociación vehículo–ángulo {'significativa' if va['p_permutacion'] < alfa else 'no significativa'} al {alfa * 100:g} %; "
              f"clase × vehículo {'significativa' if cv['p_permutacion'] < alfa else 'no significativa'} y "
              f"clase × ángulo {'significativa' if ca['p_permutacion'] < alfa else 'no significativa'} (sin corregir comparaciones múltiples).")
        return just, res, ev

    # ---- H-M2-5
    def h5():
        sost = sens["p"] >= alfa
        just = (f"Kruskal-Wallis con todas las imágenes: H = {prueba['H']:.1f}, p = {prueba['p']:.1e}, épsilon² = {prueba['epsilon_cuadrado']:.3f} (n = {prueba['n']:,}); "
                f"con una por (grupo, clase): n = {sens['n']}, H = {sens['H']:.1f}, p = {sens['p']:.3f}, épsilon² = {sens['epsilon_cuadrado']:.3f}. "
                "El p del conjunto completo es optimista por la dependencia entre casi duplicados; "
                f"las medias van de {bri['media'].min():.1f} a {bri['media'].max():.1f} (de 0 a 255). La clase mayoritaria es {bal['pct'].max():.1f} % "
                f"y el azar uniforme {100 / len(bal):.0f} %.")
        res = (f"Con todas las imágenes épsilon² = {prueba['epsilon_cuadrado']:.3f} (p = {prueba['p']:.1e}); con una por grupo y clase "
               f"épsilon² = {sens['epsilon_cuadrado']:.3f} (p = {sens['p']:.3f}).")
        ev = ("Con una imagen por grupo la diferencia de brillo entre clases " + ("no es significativa" if sost else "sigue siendo significativa") +
              f" al {alfa * 100:g} %; la predicción sobre un clasificador solo de brillo se comprueba al modelar.")
        return just, res, ev

    # ---- H-M2-6
    def h6():
        p, v = fuga["prueba"], fuga["validacion"]
        just = (f"La partición por grupos elimina los pares con coseno ≥ {particion['umbrales']['coseno']:.2f}, pero {p['vecino_en_train_coseno_0_90_a_0_95']:,} de {p['n']:,} "
                f"imágenes de prueba ({100 * p['vecino_en_train_coseno_0_90_a_0_95'] / p['n']:.0f} %) y {v['vecino_en_train_coseno_0_90_a_0_95']:,} de {v['n']:,} de validación "
                f"tienen en train un vecino con coseno entre 0,90 y 0,95 (mediana {p['mediana_coseno_vecino_en_train']:.3f} en prueba); "
                f"{p['fotos_con_marca_y_una_de_train_a_le_60_s']} fotos de prueba tienen una de train a 60 s o menos. El conjunto no trae identificador de conductor (D5 de JO-3), "
                "así que la partición no puede separar por conductor; el riesgo es que la exactitud en prueba sobreestime la de conductores nuevos.")
        res = (f"Prueba: {p['vecino_en_train_coseno_0_90_a_0_95']:,} de {p['n']:,} con vecino en train a coseno 0,90–0,95; {p['vecino_en_train_coseno_lt_0_90']} con coseno < 0,90; "
               f"{p['fotos_con_marca_y_una_de_train_a_le_60_s']} fotos a ≤ 60 s de una de train.")
        ev = (f"El descriptivo mide la cercanía, no su efecto sobre el desempeño; hay {p['vecino_en_train_coseno_0_94_a_0_95']} fotos de prueba con coseno 0,94–0,95 y {p['vecino_en_train_coseno_lt_0_90']} con coseno < 0,90, "
              "así que la comparación tendrá intervalos anchos.")
        return just, res, ev

    # ---- H-M2-7
    def h7():
        ac = tabla_acuerdo()
        v, a = ac["vehiculo"], ac["angulo"]
        kv = "no definido" if v["kappa"] is None else f"{v['kappa']:.2f}"
        ka = "no definido" if a["kappa"] is None else f"{a['kappa']:.2f}"
        perfecto = ", y un acuerdo perfecto en vehículo también es compatible con anclaje" if v["acuerdo"] == 1.0 else ""
        just = (f"Entre la pre-anotación de la IA y la revisión de José, el vehículo coincide en {v['acuerdo'] * 100:.0f} % (kappa = {kv}) y el ángulo en {a['acuerdo'] * 100:.0f} % (kappa = {ka}); "
                f"la IA marcó {a['ia_no_determinable']} ángulos como no_determinable y José dejó {a['humano_no_determinable']}. {a['correcciones']} correcciones de ángulo y "
                f"{v['correcciones']} de vehículo. Según libro_codigos.json la IA pre-anota y José revisa: no es un acuerdo entre anotadores independientes "
                f"y puede estar inflado por anclaje{perfecto}.")
        res = (f"Acuerdo IA–humano: vehículo {v['acuerdo']:.2f} (kappa {kv}), ángulo {a['acuerdo']:.2f} (kappa {ka}); {a['correcciones']} correcciones de ángulo.")
        ev = ("El descriptivo cuantifica cuánto de la pre-anotación sobrevivió a la revisión; la fiabilidad real requiere un segundo anotador independiente (no existe).")
        return just, res, ev

    def fig(*claves):
        usar = [str(rutas[k].as_posix()) for k in claves if Path(rutas[k]).is_file()]
        return "; ".join(usar) if usar else Path(rutas["balance"]).as_posix()

    def armar(i, enunciado, evidencia_esperada, figuras, construir, justificacion_base):
        try:
            just, res, ev = construir()
        except _NoDisponible as e:                                   # única ausencia admitida; un KeyError o ValueError es un error
            just, res, ev = justificacion_base, f"No disponible: {e}.", f"No disponible: {e}."
        return {"id": f"H-M2-{i}", "enunciado": _es(enunciado), "justificacion": _es(just), "evidencia_esperada": _es(evidencia_esperada),
                "figura_o_tabla": fig(*figuras), "resultado": _es(res), "veredicto": "pendiente", "evidencia": _es(ev)}

    mayoritaria = bal["pct"].max()
    return [
        armar(1, f"Las clases más difíciles de separar serán {a1} y {b1}: comparten el objeto (el teléfono) y el contexto, y solo cambia la posición de la mano; "
                 f"el modelo las confundirá entre sí más que cualquier otro par de clases. Ajuste: el segundo par a vigilar es {ps[0]}–{ps[1]}.",
              "Confirmaría: en la matriz de confusión de prueba, la suma de errores mutuos entre las dos clases es la mayor de los pares y sus F1 por clase están entre los más bajos; "
              "los mapas Grad-CAM de ambas clases caen sobre mano y oído/teléfono. Refutaría: otro par concentra más confusión (p. ej. el segundo par) o las dos clases tienen F1 "
              "por encima de la media de las demás.",
              ("resumen_particion", "brillo_clase", "cruce_clase_x_angulo", "cruce_clase_x_vehiculo"), h1,
              "Las dos clases comparten el objeto y el contexto; solo cambia la posición de la mano."),
        armar(2, f"{giro} se asocia a tomas con ángulo distinto de {lateral} ({diagonal} o {frontal}): el modelo podría reconocer el encuadre en vez del gesto (atajo). "
                 "Se prueba al modelar con el desempeño de la clase por ángulo; en la muestra el contraste decide si el indicio es concluyente.",
              f"Confirmaría: el recall de la clase en prueba difiere entre ángulos (más alto en {diagonal}/{frontal} que en {lateral}, con un intervalo bootstrap por grupo que excluya 0) "
              "y Grad-CAM cae fuera de manos y volante (cabina, ventana). Refutaría: recall similar entre ángulos y mapas sobre manos y volante.",
              ("fig_cruces", "cruces", "cruce_clase_x_angulo"), h2, "Candidata de la sesión principal."),
        armar(3, f"{cajon}, por ser una clase «cajón», será la de mayor error relativo a su tamaño (recall más bajo y más confusión hacia las demás). "
                 "La dispersión de brillo y lo «no determinable» de la pre-anotación son las dos señales descriptivas de heterogeneidad que se revisan.",
              "Confirmaría: la clase tiene el recall más bajo y la mayor fracción de sus errores repartida entre las otras clases (matriz de confusión de prueba). "
              "Refutaría: su recall está entre los más altos o su confusión se concentra en una sola clase.",
              ("brillo_dispersion", "brillo_clase", "acuerdo", "balance"), h3,
              "La candidata pedía más dispersión de brillo y más «no_determinable» en la pre-anotación."),
        armar(4, f"El tipo de vehículo y el ángulo definen subgrupos con desempeño distinto, y pueden estar confundidos entre sí: si las tomas de {bus} son casi siempre de ángulo {diagonal} o {frontal}, "
                 f"un desempeño peor en {bus} no podrá atribuirse solo al vehículo ni solo al ángulo.",
              f"Confirmaría: exactitud o F1 de prueba que difiere entre {bus} y {otro} y entre ángulos (intervalo bootstrap por grupo que excluya 0), con el efecto del vehículo que se reduce al condicionar por ángulo. "
              "Refutaría: desempeño similar entre subgrupos. Requiere anotar vehículo y ángulo en las imágenes de prueba (hoy solo hay una muestra anotada).",
              ("fig_cruces", "cruces", "cruce_vehiculo_x_angulo", "cruce_clase_x_vehiculo"), h4,
              "El vehículo y el ángulo son los dos factores de la toma que el análisis anota a mano."),
        armar(5, "El brillo no es un atajo útil: un clasificador que use solo el brillo medio de la imagen no superará de forma apreciable el azar en prueba, "
                 "porque la diferencia de brillo entre clases, contada con una imagen por grupo de casi duplicados, es pequeña (ver resultado).",
              f"Confirmaría: exactitud de prueba de un modelo solo con brillo (p. ej. regresión logística) cercana a la de la clase mayoritaria ({mayoritaria:.1f} %). "
              "Refutaría: exactitud claramente por encima (el brillo, o la hora o cámara que refleja, se aprende como atajo).",
              ("brillo_prueba", "brillo_clase", "fig_brillo", "balance"), h5, "El brillo medio por clase es la medida de iluminación del descriptivo."),
        armar(6, "La exactitud en prueba será optimista por la fuga residual por conductor: las fotos de prueba cuyo vecino más cercano en train es más parecido se clasificarán mejor "
                 "que las que no tienen un vecino parecido.",
              "Confirmaría: la exactitud de prueba sube con el coseno al vecino de train (más alta en las fotos con coseno 0,94–0,95 que en las de coseno < 0,90, con intervalo que excluya 0). "
              "Refutaría: exactitud sin relación con esa cercanía.",
              ("resumen_particion", "duplicados", "frontera"), h6, "La partición por grupos no elimina el parecido entre fotos del mismo conductor."),
        armar(7, "El ángulo es una variable de subgrupo menos fiable que el vehículo: su etiqueta tiene más ruido, así que un análisis de desempeño por ángulo será más ruidoso que uno por vehículo.",
              "Confirmaría: una segunda anotación humana independiente del ángulo sobre la misma muestra da un kappa claramente menor que el del vehículo. Refutaría: kappa similar en ambas variables.",
              ("acuerdo", "muestra"), h7, "El acuerdo entre la pre-anotación de la IA y la revisión humana se mide por variable."),
    ]


# =========================================================================== lectura y escritura
def _leer_indice(cfg: dict) -> pd.DataFrame:
    ruta = Path(cfg["entrada"]["carpeta"]) / cfg["entrada"]["indice"]
    if not ruta.is_file():
        raise FileNotFoundError(f"falta {ruta}; genéralo con: .venv/bin/python run.py m2-datos --config configs/m2/datos.yaml")
    ind = pd.read_csv(ruta, dtype={"id": str, "archivo": str, "clase": str, "grupo_duplicado": str, "split": str})
    faltan = [c for c in COLUMNAS_INDICE if c not in ind.columns]
    if faltan:
        raise ValueError(f"indice.csv no tiene las columnas {faltan}")
    if ind[["grupo_duplicado", "split"]].isna().any().any():
        raise ValueError("indice.csv tiene grupo_duplicado o split vacíos; corre antes la partición: "
                         ".venv/bin/python run.py m2-datos --config configs/m2/particion.yaml")
    return ind


def _resumen_duplicados(cfg: dict, indice_bytes: bytes) -> dict:
    ruta = Path(cfg["entrada"]["particion_resumen"])
    if not ruta.is_file():
        raise FileNotFoundError(f"falta {ruta}; genéralo con: .venv/bin/python run.py m2-datos --config configs/m2/particion.yaml")
    r = load_json(ruta)
    faltan = [k for k in CLAVES_RESUMEN if k not in r]
    if faltan:
        raise KeyError(f"{ruta} no trae las claves {faltan}")
    salida = {"origen": ruta.as_posix(), **{k: r[k] for k in CLAVES_RESUMEN}}
    salida["indice_coincide_con_resumen"] = hashlib.sha256(indice_bytes).hexdigest() == r["sha256_indice"]
    return salida


def _escribir_csv(df: pd.DataFrame, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    df.to_csv(tmp, index=False, lineterminator="\n")
    os.replace(tmp, ruta)


def _leer_csv_texto(ruta: Path) -> pd.DataFrame | None:
    return pd.read_csv(ruta, dtype=str, keep_default_na=False) if ruta.is_file() else None


def _cargar_libro(cfg: dict, anot: Path, requerido: bool) -> dict | None:
    """Categorías del libro de códigos (``libro_codigos.json``), validadas contra lo que usan las hipótesis y los contrastes.

    Si el archivo no existe: ``FileNotFoundError`` cuando ``requerido`` (hay pre-anotación o revisión humana que validar) y ``None`` si no."""
    ruta = anot / cfg["anotacion"]["libro_codigos"]
    if not ruta.is_file():
        if requerido:
            raise FileNotFoundError(f"falta el libro de códigos {ruta}: hay pre-anotación de IA o revisión humana que validar con él")
        return None
    categorias = load_json(ruta)["categorias"]
    validar_categorias_hipotesis(cfg, categorias)
    return categorias


def main(cfg: dict) -> int:
    validar_config(cfg)
    carpeta = Path(cfg["entrada"]["carpeta"])
    out, anot = Path(cfg["salida"]["carpeta"]), Path(cfg["salida"]["anotacion"])
    fig_dir = Path(cfg["figuras"]["carpeta"])
    m = cfg["muestra"]
    pre = _leer_csv_texto(anot / cfg["anotacion"]["pre_anotacion"])
    previa = _leer_csv_texto(anot / "muestra.csv")
    cols_humanas = [c for c in m["columnas_humanas"] if c != "nota"]
    humana_previa = previa is not None and set(cols_humanas) <= set(previa.columns) and revision_humana_completa(previa, cols_humanas)
    libro = _cargar_libro(cfg, anot, requerido=pre is not None or humana_previa)       # antes de calcular nada
    indice = _leer_indice(cfg)

    # Todo se calcula antes de escribir: si algo falla (p. ej. una pre-anotación inválida), no queda nada a medias.
    balance = tabla_balance(indice, cfg["splits"])
    resolucion = tabla_resolucion(indice)
    brillos = brillo_por_imagen(indice, carpeta, cfg["brillo"]["coeficientes_rgb"])
    por_clase = resumen_brillo(brillos, cfg["brillo"]["cuantiles"])
    pb = cfg["prueba_brillo"]
    prueba = prueba_brillo(brillos, make_rng(pb["semilla"], pb["run_id"]))
    prueba.update({"prueba": "Kruskal-Wallis entre clases", "variable": "brillo medio de la imagen",
                   "coeficientes_rgb": cfg["brillo"]["coeficientes_rgb"],
                   "formula": "Y = c_R·R + c_G·G + c_B·B por píxel (BT.601); brillo = media de Y sobre las imágenes 224x224 versionadas",
                   "nota": "Describe diferencias de brillo entre clases; las imágenes de un grupo de casi duplicados no son independientes "
                           "(ver sensibilidad_una_por_grupo_y_clase)."})
    duplicados = _resumen_duplicados(cfg, (carpeta / cfg["entrada"]["indice"]).read_bytes())

    muestra, info = elegir_muestra(indice, m["por_clase"], make_rng(m["semilla"], m["run_id"]))
    if pre is not None:
        validar_pre_anotacion(pre, muestra["id"], libro)
    final = armar_muestra(muestra, pre, previa, m["columnas"], m["columnas_humanas"])
    db = cfg["dispersion_brillo"]
    dispersion = prueba_dispersion_brillo(brillos, make_rng(db["semilla"], db["run_id"]), db["clase_foco"])
    acuerdo = cruces = fig_c = None
    if revision_humana_completa(final, cols_humanas):          # implica humana_previa, o sea que el libro ya se cargó
        validar_etiquetas_humanas(final, libro)
        if not _vacio(final["vehiculo_ia"]).any() and not _vacio(final["angulo_ia"]).any():
            acuerdo = acuerdo_anotacion(final, libro)
        cruces = calcular_cruces(final, cfg, libro)
        fig_c = figura_cruces(cruces["cruces"])
    fig_b, fig_l = figura_balance(balance, cfg["splits"]), figura_brillo(brillos)
    fig_e = figura_ejemplos(final, carpeta, cfg["ejemplos"]["por_clase"])

    from src.viz.estilo import guardar_figura

    _escribir_csv(balance, out / "balance_clases.csv")
    _escribir_csv(resolucion, out / "resolucion_por_clase.csv")
    _escribir_csv(brillos, out / "brillo_por_imagen.csv")
    _escribir_csv(por_clase, out / "brillo_por_clase.csv")
    save_json(out / "brillo_prueba.json", prueba)
    save_json(out / "duplicados_resumen.json", duplicados)
    save_json(out / "brillo_dispersion.json", dispersion)
    _escribir_csv(final, anot / "muestra.csv")
    if cruces is not None:
        save_json(anot / "cruces.json", cruces)
        for nombre, c in cruces["cruces"].items():
            _escribir_csv(_tabla_cruce(c, c["variables"][0]), anot / f"cruce_{nombre}.csv")
        guardar_figura(fig_c, fig_dir / cfg["figura_cruces"])
    if acuerdo is not None:
        save_json(anot / "acuerdo.json", acuerdo)
    for fig, nombre in ((fig_b, "balance_clases.png"), (fig_l, "brillo_por_clase.png"), (fig_e, "ejemplos_por_clase.png")):
        guardar_figura(fig, fig_dir / nombre)
    hojas = []
    if pre is not None:
        r = cfg["revision"]
        hojas = escribir_hojas(final, carpeta, anot, r["por_hoja"], r["columnas"], r["calidad_jpeg"])
    hipotesis = construir_hipotesis(cfg, balance, por_clase, prueba, dispersion, cruces, acuerdo,
                                    load_json(cfg["entrada"]["particion_resumen"]), rutas_hipotesis(cfg))
    escribir_hipotesis(out / "hipotesis.json", hipotesis)
    _imprimir(balance, por_clase, prueba, duplicados, info, final, hojas)
    _imprimir_fase_b(dispersion, acuerdo, cruces)
    print(f"Hipótesis: {len(hipotesis)} escritas en {out / 'hipotesis.json'} (no disponibles: "
          f"{', '.join(h['id'] for h in hipotesis if h['resultado'].startswith('No disponible')) or 'ninguna'})")
    return 0


def _imprimir(balance, por_clase, prueba, duplicados, info, muestra, hojas) -> None:
    print("Balance: " + " · ".join(f"{c} {n} ({p:.1f} %)" for c, n, p in zip(balance["clase"], balance["n"], balance["pct"])))
    print("Brillo medio por clase: " + " · ".join(f"{c} {m:.1f}" for c, m in zip(por_clase["clase"], por_clase["media"])))
    s = prueba["sensibilidad_una_por_grupo_y_clase"]
    print(f"Kruskal-Wallis: H = {prueba['H']:.1f}, p = {prueba['p']:.3g}, epsilon² = {prueba['epsilon_cuadrado']:.3f} "
          f"(una por grupo y clase: n = {s['n']}, epsilon² = {s['epsilon_cuadrado']:.3f}, p = {s['p']:.3g})")
    print(f"Duplicados (de la partición): {duplicados['n_grupos']} grupos, mayor {duplicados['grupo_mas_grande']['tamano']} · "
          f"índice coincide con el resumen: {duplicados['indice_coincide_con_resumen']}")
    print(f"Muestra: {len(muestra)} imágenes · grupos compartidos entre clases: {info['grupos_compartidos_entre_clases']} · "
          f"con etiqueta de IA: {int((~_vacio(muestra['vehiculo_ia'])).sum())} · hojas de revisión: {len(hojas)}")


def _imprimir_fase_b(dispersion, acuerdo, cruces) -> None:
    f = dispersion["foco_contra_resto"]
    print(f"Dispersión del brillo: {f['clase']} sd = {f['desviacion_foco']:.1f} frente a {f['desviacion_resto']:.1f} del resto "
          f"(Brown-Forsythe p = {f['p']:.3g}; una por grupo y clase: p = "
          f"{dispersion['sensibilidad_una_por_grupo_y_clase']['foco_contra_resto']['p']:.3g})")
    if cruces is None:
        print("Sin revisión humana completa en muestra.csv: no se escriben acuerdo.json, cruces ni la figura de cruces.")
        return
    if acuerdo is not None:
        print("Acuerdo IA vs. humano: " + " · ".join(
            f"{v}: {acuerdo[v]['acuerdo']:.2f} (kappa {acuerdo[v]['kappa']:.2f}, {acuerdo[v]['correcciones']} correcciones)"
            if acuerdo[v]["kappa"] is not None else f"{v}: {acuerdo[v]['acuerdo']:.2f} (kappa no definido)"
            for v in ("vehiculo", "angulo")))
    for nombre, c in cruces["cruces"].items():
        print(f"Cruce {nombre}: V = {c['V']:.2f}, p de permutación = {c['p_permutacion']:.4f}, "
              f"celdas con esperado < 5: {c['pct_celdas_esperado_menor_5']:.0f} %")
