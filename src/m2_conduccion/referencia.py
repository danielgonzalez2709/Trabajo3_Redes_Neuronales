"""M2 — modelo de referencia (JO-4; docs/spec/partes/jose.md §3.3, D1–D6; Anexo M2, tarea 4).

Uso: ``.venv/bin/python run.py m2 --config configs/m2/referencia.yaml`` (``experimento.main`` despacha aquí con
``etapa: referencia``).

Formulación:
  z(x) ∈ R^512 = GAP de ResNet-18 ImageNet congelada (caché de JO-3, D1); μ, σ = media y desviación POR COLUMNA de train (D2);
  p(y = k | x) = softmax_k( W · (z − μ)/σ + b ),  W ∈ R^{K×512},  perdida = entropía cruzada + (1/(2C))·‖W‖²  (L2, lbfgs)
  C* = argmax F1-macro en validación sobre la rejilla (empate → C menor, D3); modelo final = reajuste solo con train (D4).

Dónde podría colarse una fuga: el escalador y el ajuste usan solo ``split == train``; C se elige con validación; la prueba se
evalúa una sola vez con el modelo final. ``elegir_c`` ni siquiera recibe datos de prueba.

Salidas (D6): ``results/data/m2/summary.json`` (clave ``logistica``), ``results/data/m2/referencia/{busqueda.json,
metricas_prueba.json,predicciones_prueba.csv}`` y ``models/m2/logistica.npz`` (sin pickle).
"""
from __future__ import annotations

import json
import time
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

from src.comun.results import save_json
from src.m2_conduccion import duplicados, particion
from src.m2_conduccion.datos import sha256_archivo

CRITERIOS = ("f1_macro",)
NOMBRES_SPLIT = ("train", "validacion", "prueba")
EJES_MATRIZ = "filas = verdad, columnas = predicción"
METRICAS_RESUMEN = ("exactitud", "f1_macro", "precision_macro", "sensibilidad_macro")


@dataclass
class Datos:
    """Características, clase (índice en ``clases``) y split alineados con ``indice`` (mismo orden que ``indice.csv``)."""
    ids: np.ndarray
    x: np.ndarray
    y: np.ndarray
    split: np.ndarray
    clases: list[str]
    indice: pd.DataFrame
    huella_imagenes: str
    desde_cache: bool
    tiempo_extraccion_s: float
    dispositivo_extraccion: str


# --------------------------------------------------------------------------- datos (D1)
def alinear(indice: pd.DataFrame, ids_caracteristicas, z: np.ndarray, clases: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(x, y, split) en el orden de ``indice``, uniendo por id. Falla si los ids no coinciden o hay clases desconocidas."""
    ids_c = [str(i) for i in ids_caracteristicas]
    if len(ids_c) != len(z) or len(set(ids_c)) != len(ids_c) or set(ids_c) != set(indice["id"]):
        raise ValueError(f"los ids de las características ({len(ids_c)}) no coinciden con los del índice ({len(indice)})")
    posicion = {i: k for k, i in enumerate(ids_c)}
    x = np.asarray(z, dtype=np.float64)[[posicion[i] for i in indice["id"]]]
    desconocidas = sorted(set(indice["clase"]) - set(clases))
    if desconocidas:
        raise ValueError(f"clases del índice que no están en la config: {desconocidas}")
    y = np.array([clases.index(c) for c in indice["clase"]], dtype=int)
    return x, y, indice["split"].to_numpy(dtype=str)


def validar_splits(split: np.ndarray, nombres: dict) -> None:
    """Todo split debe ser uno de los tres esperados y ninguno puede estar vacío (lo usan JO-4 y JO-5)."""
    esperados = [nombres[k] for k in NOMBRES_SPLIT]
    fuera = sorted(set(split) - set(esperados))
    if fuera:
        raise ValueError(f"filas con split fuera de {esperados}: {fuera} (¿falta correr la partición de JO-3?)")
    for nombre in esperados:
        if not (split == nombre).any():
            raise ValueError(f"el split {nombre!r} está vacío")


def _tiempo_extraccion(cfg: dict, desde_cache: bool, medido: float, huella: str, dispositivo: str) -> tuple[float, str]:
    """Tiempo de extraer las características: el medido por JO-3 al crear la caché (``.tiempos.json``) o el de esta corrida
    si hubo que recalcular (y se deja guardado para las siguientes)."""
    car = cfg["caracteristicas"]
    ruta = particion.ruta_tiempos(cfg)
    if not desde_cache:
        t = {"tiempo_caracteristicas_s": round(medido, 1), "tiempo_total_s": round(medido, 1), "dispositivo": dispositivo,
             "huella_imagenes": huella, "sha256_pesos": car["sha256_pesos"]}
        save_json(ruta, t)
        return float(medido), dispositivo
    if not ruta.is_file():
        raise ValueError(f"no está {ruta}: sin el tiempo medido de la extracción no se puede reportar tiempo_total_s; "
                         f"borra la caché {car['cache']} para recalcular")
    t = json.loads(ruta.read_text(encoding="utf-8"))
    if (t.get("huella_imagenes"), t.get("sha256_pesos")) != (huella, car["sha256_pesos"]):
        raise ValueError(f"{ruta} corresponde a otras imágenes o pesos; borra la caché para recalcular")
    return float(t["tiempo_caracteristicas_s"]), str(t["dispositivo"])


def cargar_datos(cfg: dict) -> Datos:
    """Índice + características (caché válida o recalculadas sin internet) alineados por id; falla si algún split está vacío."""
    ent = cfg["entrada"]
    carpeta = Path(ent["carpeta"])
    indice = leer_indice(ent)
    clases = list(ent["clases"])
    validar_splits(indice["split"].to_numpy(dtype=str), ent["splits"])
    huella = duplicados.huella_imagenes(carpeta, indice["archivo"].tolist())
    t0 = time.perf_counter()
    z, desde_cache, dispositivo = particion.caracteristicas(cfg, carpeta, indice, huella)
    medido = time.perf_counter() - t0
    x, y, split = alinear(indice, indice["id"].tolist(), z, clases)
    t_ext, disp_ext = _tiempo_extraccion(cfg, desde_cache, medido, huella, dispositivo)
    return Datos(indice["id"].to_numpy(dtype=str), x, y, split, clases, indice, huella, desde_cache, t_ext, disp_ext)


# --------------------------------------------------------------------------- D2: escalador y logística
def ajustar_escalador(x_train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Media y desviación (poblacional, como ``StandardScaler``) por columna; las columnas constantes llevan escala 1."""
    media = x_train.mean(axis=0)
    escala = x_train.std(axis=0)
    return media, np.where(escala == 0.0, 1.0, escala)


def _ajustar(x: np.ndarray, y: np.ndarray, c: float, cfg_modelo: dict) -> tuple[LogisticRegression, int, bool, float]:
    """Regresión logística multinomial (lbfgs, L2) → (modelo, iteraciones, convergió, segundos)."""
    if cfg_modelo["solver"] != "lbfgs" or cfg_modelo["penalizacion"] != "l2":
        raise ValueError("la referencia usa solver lbfgs con penalización l2 (D2)")
    modelo = LogisticRegression(C=float(c), solver=cfg_modelo["solver"], max_iter=int(cfg_modelo["max_iter"]),
                                class_weight=cfg_modelo["class_weight"])           # L2 es la penalización por omisión
    t0 = time.perf_counter()
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        modelo.fit(x, y)
    segundos = time.perf_counter() - t0
    convergio = not any(issubclass(a.category, ConvergenceWarning) for a in avisos)
    return modelo, int(np.max(modelo.n_iter_)), convergio, segundos


# --------------------------------------------------------------------------- D3: búsqueda de C
def mejor_c(filas: list[dict]) -> float:
    """C con mayor F1 macro en validación; empate → el C menor (más regularizado)."""
    mejor = max(f["f1_macro_validacion"] for f in filas)
    return min(f["c"] for f in filas if f["f1_macro_validacion"] == mejor)


def en_borde(c: float, rejilla: list[float]) -> bool:
    """True si ``c`` es el menor o el mayor de la rejilla: el óptimo pudo quedar fuera y la búsqueda no lo encierra."""
    return bool(c == min(rejilla) or c == max(rejilla))


def elegir_c(x_train: np.ndarray, y_train: np.ndarray, x_val: np.ndarray, y_val: np.ndarray, rejilla: list[float],
             cfg_modelo: dict, n_clases: int) -> tuple[float, list[dict]]:
    """Ajusta con train para cada C y puntúa en validación (las entradas ya vienen escaladas con train). Sin datos de prueba."""
    etiquetas = list(range(n_clases))
    filas = []
    for c in rejilla:
        modelo, iteraciones, convergio, segundos = _ajustar(x_train, y_train, c, cfg_modelo)
        pred = modelo.predict(x_val)
        filas.append({"c": float(c),
                      "f1_macro_validacion": float(f1_score(y_val, pred, labels=etiquetas, average="macro", zero_division=0)),
                      "exactitud_validacion": float(accuracy_score(y_val, pred)),
                      "iteraciones": iteraciones, "convergio": convergio, "tiempo_s": segundos})
    return mejor_c(filas), filas


# --------------------------------------------------------------------------- D4: métricas
def metricas(y: np.ndarray, pred: np.ndarray, clases: list[str]) -> dict:
    """Exactitud, macro (F1, precisión, sensibilidad), por clase y matriz de confusión (filas = verdad, columnas = predicción)."""
    k = list(range(len(clases)))
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=k, zero_division=0)
    return {"exactitud": float(accuracy_score(y, pred)),
            "f1_macro": float(np.mean(f)), "precision_macro": float(np.mean(p)), "sensibilidad_macro": float(np.mean(r)),
            "por_clase": {c: {"precision": float(p[i]), "sensibilidad": float(r[i]), "f1": float(f[i]), "n": int((np.asarray(y) == i).sum())}
                          for i, c in enumerate(clases)},
            "orden_clases": list(clases), "matriz_confusion_ejes": EJES_MATRIZ,
            "matriz_confusion": confusion_matrix(y, pred, labels=k).tolist()}


# --------------------------------------------------------------------------- D5: parámetros
def contar_entrenables(coef: np.ndarray, intercepto: np.ndarray) -> int:
    """Parámetros entrenables de la logística: K·D (coeficientes) + K (intercepto)."""
    return int(np.size(coef) + np.size(intercepto))


def contar_congelados(red: str) -> int:
    """Parámetros de la red congelada SIN la capa ``fc``; se cuentan construyendo la arquitectura sin pesos (sin internet)."""
    if red != "resnet18":
        raise ValueError(f"red {red!r} no soportada para contar parámetros congelados (solo resnet18)")
    import torchvision

    modelo = torchvision.models.resnet18(weights=None)
    return int(sum(p.numel() for n, p in modelo.named_parameters() if not n.startswith("fc.")))


# --------------------------------------------------------------------------- experimento
def entrenar_y_evaluar(d: Datos, cfg: dict) -> dict:
    """Escalador y ajuste solo con train; C con validación; reajuste final solo con train; una evaluación en prueba."""
    if cfg["busqueda"]["criterio"] not in CRITERIOS:
        raise ValueError(f"criterio {cfg['busqueda']['criterio']!r} no soportado; opciones: {CRITERIOS}")
    nombres = cfg["entrada"]["splits"]
    tr, va, pr = (d.split == nombres[k] for k in NOMBRES_SPLIT)
    k = len(d.clases)
    ausentes = sorted(set(range(k)) - set(d.y[tr].tolist()))
    if ausentes:
        raise ValueError(f"train no contiene las clases {[d.clases[i] for i in ausentes]}")
    media, escala = ajustar_escalador(d.x[tr])
    xs = (d.x - media) / escala
    rejilla = [float(v) for v in cfg["busqueda"]["rejilla_c"]]
    c, filas = elegir_c(xs[tr], d.y[tr], xs[va], d.y[va], rejilla, cfg["modelo"], k)
    modelo, iteraciones, convergio, t_final = _ajustar(xs[tr], d.y[tr], c, cfg["modelo"])
    prob = modelo.predict_proba(xs[pr])
    pred = prob.argmax(axis=1)
    return {"media": media, "escala": escala, "coef": modelo.coef_, "intercepto": modelo.intercept_, "c_elegido": c,
            "busqueda": filas, "c_en_borde": en_borde(c, rejilla), "metricas": metricas(d.y[pr], pred, d.clases), "prob_prueba": prob, "pred_prueba": pred,
            "indices_prueba": np.flatnonzero(pr), "n_parametros": contar_entrenables(modelo.coef_, modelo.intercept_),
            "final": {"iteraciones": iteraciones, "convergio": convergio},
            "tiempos": {"busqueda_s": float(sum(f["tiempo_s"] for f in filas)), "ajuste_final_s": float(t_final)}}


def leer_indice(entrada: dict) -> pd.DataFrame:
    """``indice.csv`` como texto (sin NaN por omisión) en ``entrada.carpeta``; lo comparten JO-4 y JO-5."""
    return pd.read_csv(Path(entrada["carpeta"]) / entrada["indice"], dtype=str, keep_default_na=False)


def evidencia_particion(entrada: dict, indice: pd.DataFrame) -> dict:
    """Evidencia común de JO-4 y JO-5 (§5.9): huella de la partición del ``indice`` (si existe ``entrada.resumen_particion``,
    falla si no es la de ese archivo) y SHA-256 del ``indice.csv``."""
    huella = particion.huella_particion(indice)
    if entrada.get("resumen_particion"):
        esperada = json.loads(Path(entrada["resumen_particion"]).read_text(encoding="utf-8"))["huella_particion"]
        if esperada != huella:
            raise ValueError(f"la huella de la partición de {entrada['indice']} ({huella}) no es la de "
                             f"{entrada['resumen_particion']} ({esperada})")
    return {"huella_particion": huella, "sha256_indice": sha256_archivo(Path(entrada["carpeta"]) / entrada["indice"])}


def _evidencia(cfg: dict, d: Datos) -> dict:
    """Huellas que atan el resultado a la partición, las imágenes, los pesos y el índice (§5.9)."""
    ent = cfg["entrada"]
    comun = evidencia_particion(ent, d.indice)
    if ent.get("procesado"):
        esperada = json.loads(Path(ent["procesado"]).read_text(encoding="utf-8"))["sha256_imagenes"]
        if esperada != d.huella_imagenes:
            raise ValueError(f"el SHA-256 de las imágenes ({d.huella_imagenes}) no es el de {ent['procesado']} ({esperada})")
    return {**comun, "sha256_imagenes": d.huella_imagenes, "sha256_pesos": cfg["caracteristicas"]["sha256_pesos"]}


def _entrada_summary(cfg: dict, d: Datos, r: dict, evidencia: dict) -> dict:
    t = {**r["tiempos"], "extraccion_caracteristicas_s": d.tiempo_extraccion_s}
    m = cfg["modelo"]
    return {
        "metricas": {n: {"media": r["metricas"][n], "desviacion": 0.0, "mejor": r["metricas"][n], "peor": r["metricas"][n]}
                     for n in METRICAS_RESUMEN},
        "n_corridas": 1, "nota_determinismo": " ".join(cfg["salida"]["nota_determinismo"].split()),
        "n_parametros": r["n_parametros"], "n_parametros_congelados": contar_congelados(cfg["caracteristicas"]["red"]),
        "n_estadisticas_escalador": int(r["media"].size + r["escala"].size),
        "n_configuraciones_busqueda": len(r["busqueda"]),
        "tiempo_total_s": float(sum(t.values())), "tiempo": t,
        "device": cfg["salida"]["device"], "dispositivo_extraccion": d.dispositivo_extraccion,
        "caracteristicas": {"red": cfg["caracteristicas"]["red"], "desde_cache": d.desde_cache, "dimension": int(d.x.shape[1])},
        "parametros_elegidos": {"c": r["c_elegido"], "c_en_borde": r["c_en_borde"], "solver": m["solver"], "penalizacion": m["penalizacion"],
                                "class_weight": m["class_weight"], "max_iter": int(m["max_iter"]),
                                "criterio": cfg["busqueda"]["criterio"], "convergio": r["final"]["convergio"],
                                "iteraciones": r["final"]["iteraciones"]},
        "evidencia": evidencia,
    }


def actualizar_summary(ruta: Path, clave: str, entrada: dict) -> None:
    """Lee ``summary.json`` si existe y reemplaza solo ``clave``: los demás modelos quedan intactos."""
    ruta = Path(ruta)
    resumen = json.loads(ruta.read_text(encoding="utf-8")) if ruta.is_file() else {}
    if not isinstance(resumen, dict):
        raise ValueError(f"{ruta} debe contener un objeto JSON")
    resumen[clave] = entrada
    save_json(ruta, resumen)


def _escribir(cfg: dict, d: Datos, r: dict, evidencia: dict) -> list[Path]:
    sal = cfg["salida"]
    carpeta = Path(sal["carpeta"])
    carpeta.mkdir(parents=True, exist_ok=True)
    clases = d.clases
    save_json(carpeta / "busqueda.json", {
        "criterio": cfg["busqueda"]["criterio"], "regla_empate": "C menor (más regularizado)", "c_elegido": r["c_elegido"],
        "c_en_borde": r["c_en_borde"], "configuraciones": r["busqueda"], "evidencia": evidencia})
    n_prueba = len(r["indices_prueba"])
    save_json(carpeta / "metricas_prueba.json", {"n_prueba": n_prueba, "c": r["c_elegido"], **r["metricas"]})
    orden = np.argsort(d.ids[r["indices_prueba"]], kind="stable")
    idx = r["indices_prueba"][orden]
    tabla = pd.DataFrame({"id": d.ids[idx], "clase": [clases[i] for i in d.y[idx]],
                          "prediccion": [clases[i] for i in r["pred_prueba"][orden]]})
    for k, c in enumerate(clases):
        tabla[f"p_{c}"] = r["prob_prueba"][orden, k]
    tabla.to_csv(carpeta / "predicciones_prueba.csv", index=False, float_format="%.8g")
    modelo = Path(sal["modelo"])
    modelo.parent.mkdir(parents=True, exist_ok=True)
    np.savez(modelo, coef=r["coef"], intercepto=r["intercepto"], media=r["media"], escala=r["escala"],
             clases=np.array(clases, dtype=str), c=np.array(r["c_elegido"]))
    actualizar_summary(Path(sal["summary"]), sal["modelo_clave"], _entrada_summary(cfg, d, r, evidencia))
    return [Path(sal["summary"]), carpeta / "busqueda.json", carpeta / "metricas_prueba.json",
            carpeta / "predicciones_prueba.csv", modelo]


def main(cfg: dict) -> int:
    """Cargar → entrenar y evaluar → escribir. Si algo falla antes de escribir, no queda nada a medias."""
    d = cargar_datos(cfg)
    evidencia = _evidencia(cfg, d)
    r = entrenar_y_evaluar(d, cfg)
    archivos = _escribir(cfg, d, r, evidencia)
    _imprimir(r, d, archivos)
    return 0


def _imprimir(r: dict, d: Datos, archivos: list[Path]) -> None:
    print("Búsqueda de C (F1 macro / exactitud en validación · iteraciones · convergió · segundos):")
    for f in r["busqueda"]:
        print(f"  C = {f['c']:g}: {f['f1_macro_validacion']:.4f} / {f['exactitud_validacion']:.4f} · {f['iteraciones']} · "
              f"{'sí' if f['convergio'] else 'NO'} · {f['tiempo_s']:.2f}")
    m = r["metricas"]
    print(f"C elegido = {r['c_elegido']:g} (en el borde de la rejilla: {'sí' if r['c_en_borde'] else 'no'}) · prueba: exactitud {m['exactitud']:.4f} · F1 macro {m['f1_macro']:.4f} · "
          f"precisión macro {m['precision_macro']:.4f} · sensibilidad macro {m['sensibilidad_macro']:.4f}")
    t = r["tiempos"]
    print(f"Tiempos: búsqueda {t['busqueda_s']:.2f} s · ajuste final {t['ajuste_final_s']:.2f} s · extracción "
          f"{d.tiempo_extraccion_s:.1f} s ({'caché de JO-3' if d.desde_cache else 'recalculada'}) · n_parametros {r['n_parametros']}")
    for a in archivos:
        print(f"  {a.as_posix()} ({a.stat().st_size} B)")
