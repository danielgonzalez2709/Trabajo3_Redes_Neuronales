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
y en ``blog/docs/figures/m2/``: ``balance_clases.png``, ``brillo_por_clase.png`` y ``ejemplos_por_clase.png``.

Definiciones (las fijan las pruebas de ``tests/test_eda_m2.py``):
  luminancia   Y = 0,299·R + 0,587·G + 0,114·B (ITU-R BT.601, la de ``Image.convert("L")`` de PIL); brillo = media de Y
  epsilon²     H / (n − 1), con H de Kruskal-Wallis (sin corrección); TODO(cita): confirmar la referencia del estimador antes
               de citarla en el blog.
  muestra      por clase, ``por_clase`` imágenes de grupos de casi duplicados distintos (dentro de la clase y, si hay de sobra,
               también entre clases); se procesan las clases de menos a más grupos y cada una elige entre los grupos aún no usados.

Toda aleatoriedad sale de ``make_rng(semilla, run_id)`` (``src/comun/seeds.py``) con la semilla de la config.
"""

from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import stats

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
    for bloque in ("prueba_brillo", "muestra"):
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


def main(cfg: dict) -> int:
    validar_config(cfg)
    indice = _leer_indice(cfg)
    carpeta = Path(cfg["entrada"]["carpeta"])
    out, anot = Path(cfg["salida"]["carpeta"]), Path(cfg["salida"]["anotacion"])
    fig_dir = Path(cfg["figuras"]["carpeta"])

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

    m = cfg["muestra"]
    muestra, info = elegir_muestra(indice, m["por_clase"], make_rng(m["semilla"], m["run_id"]))
    pre_ruta = anot / cfg["anotacion"]["pre_anotacion"]
    pre = _leer_csv_texto(pre_ruta)
    if pre is not None:
        libro_ruta = anot / cfg["anotacion"]["libro_codigos"]
        if not libro_ruta.is_file():
            raise FileNotFoundError(f"hay {pre_ruta} pero falta el libro de códigos {libro_ruta}")
        validar_pre_anotacion(pre, muestra["id"], load_json(libro_ruta)["categorias"])
    final = armar_muestra(muestra, pre, _leer_csv_texto(anot / "muestra.csv"), m["columnas"], m["columnas_humanas"])
    fig_b, fig_l = figura_balance(balance, cfg["splits"]), figura_brillo(brillos)
    fig_e = figura_ejemplos(final, carpeta, cfg["ejemplos"]["por_clase"])

    from src.viz.estilo import guardar_figura

    _escribir_csv(balance, out / "balance_clases.csv")
    _escribir_csv(resolucion, out / "resolucion_por_clase.csv")
    _escribir_csv(brillos, out / "brillo_por_imagen.csv")
    _escribir_csv(por_clase, out / "brillo_por_clase.csv")
    save_json(out / "brillo_prueba.json", prueba)
    save_json(out / "duplicados_resumen.json", duplicados)
    _escribir_csv(final, anot / "muestra.csv")
    for fig, nombre in ((fig_b, "balance_clases.png"), (fig_l, "brillo_por_clase.png"), (fig_e, "ejemplos_por_clase.png")):
        guardar_figura(fig, fig_dir / nombre)
    hojas = []
    if pre is not None:
        r = cfg["revision"]
        hojas = escribir_hojas(final, carpeta, anot, r["por_hoja"], r["columnas"], r["calidad_jpeg"])
    _imprimir(balance, por_clase, prueba, duplicados, info, final, hojas)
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
