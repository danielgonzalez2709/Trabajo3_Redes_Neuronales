"""M2 — política de alertas: agrupación, umbral por costo relativo y falsas alarmas / no detectadas por 1.000 imágenes
(JO-8; docs/spec/partes/jose.md §3.4, D8-D11; Anexo M2, «Preguntas de negocio» 1). ``python run.py m2 --config
configs/m2/alertas.yaml``: sin reentrenar, en CPU; los modelos NO dibujan (la figura sale de ``src/viz/figs_m2.py``).

Formulación (D8-D11). Con la agrupación G (clases «con alerta») y p_k(x) las probabilidades del modelo final:
    P(x) = Σ_{k ∈ G} p_k(x)                      (puntaje; D9)        alerta(x; u) = [P(x) ≥ u]
    VP = #{alerta ∧ real con alerta}   FP = #{alerta ∧ real sin alerta}  (falsa alarma, FA)
    FN = #{¬alerta ∧ real con alerta}  VN = #{¬alerta ∧ real sin alerta} (distracción no detectada, ND)
    FA/1000 = 1000·FP/N,  ND/1000 = 1000·FN/N                            (N = imágenes del conjunto; unidad = imagen)
    costo_c(u) = FA/1000 + c·ND/1000             (D11; c = cuántas falsas alarmas «vale» una distracción no detectada)
    sensibilidad = VP/(VP + FN),  especificidad = VN/(VN + FP)            (0/0 = 0, como ``interpretabilidad.metricas``)
El umbral de cada c es el de costo mínimo en la rejilla; ante empate, el MAYOR (da menos alertas) o el menor según la config.

Fuga (§6). El umbral se elige SOLO con la curva de VALIDACIÓN: ``elegir_umbrales`` recibe únicamente esa curva y ``politica`` es
la única función que ve ambas tablas, a las que se exige pertenecer a su split. Las probabilidades de validación se calculan
aquí en CPU con el modelo final de JO-6 y el mismo preprocesado de JO-6/JO-7; la prueba es el CSV oficial de JO-6 y se evalúa
una vez con el umbral ya elegido. Limitación (a declarar en el blog): el modelo final usó la validación para la parada temprana,
así que sus probabilidades de validación son algo más optimistas que las de prueba.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.comun import results, seeds, torch_utils
from src.m2_conduccion import entrenamiento, interpretabilidad, referencia
from src.m2_conduccion.datos import sha256_archivo

GRUPOS = ("sin_alerta", "con_alerta")
DESEMPATES = ("umbral_mayor", "umbral_menor")
COLUMNAS_CURVA = ("umbral", "n", "VP", "FP", "VN", "FN", "fa_por_1000", "nd_por_1000", "sensibilidad", "especificidad")
FORMATO_CSV = "%.8g"           # el mismo de las predicciones de prueba de JO-6
REL_TOL_EMPATE = 1e-9          # guarda numérica de la comparación de costos (no es un parámetro de decisión)


# --------------------------------------------------------------------------- agrupación, puntaje, conteos
def validar_agrupacion(agrupacion: dict, clases: list[str]) -> dict[str, str]:
    """Comprueba que ``agrupacion`` reparte TODAS las clases en exactamente un grupo y devuelve {clase: grupo}."""
    for g in GRUPOS:
        if g not in agrupacion:
            raise ValueError(f"agrupacion: falta el grupo {g!r}")
        if not list(agrupacion[g]):
            raise ValueError(f"agrupacion: el grupo {g!r} está vacío")
    if set(agrupacion) - set(GRUPOS):
        raise ValueError(f"agrupacion: grupos desconocidos {sorted(set(agrupacion) - set(GRUPOS))}")
    resultado: dict[str, str] = {}
    for g in GRUPOS:
        for c in agrupacion[g]:
            if c not in clases:
                raise ValueError(f"agrupacion: la clase {c!r} no existe (clases: {list(clases)})")
            if c in resultado:
                raise ValueError(f"agrupacion: la clase {c!r} está en más de un grupo")
            resultado[c] = g
    faltan = [c for c in clases if c not in resultado]
    if faltan:
        raise ValueError(f"agrupacion: clases sin grupo {faltan}")
    return resultado


def puntaje_con_alerta(tabla: pd.DataFrame, agrupacion: dict, clases: list[str]) -> np.ndarray:
    """P(con alerta) = Σ de las probabilidades ``p_<clase>`` de las clases del grupo «con_alerta» (D9)."""
    validar_agrupacion(agrupacion, clases)
    return tabla[[f"p_{c}" for c in agrupacion["con_alerta"]]].to_numpy(dtype=np.float64).sum(axis=1)


def es_con_alerta(clase: pd.Series, agrupacion: dict) -> np.ndarray:
    """Verdadero donde la clase REAL pertenece al grupo «con alerta»."""
    return clase.isin(list(agrupacion["con_alerta"])).to_numpy()


def conteos(puntaje: np.ndarray, real_con: np.ndarray, umbral: float) -> dict:
    """VP, FP, VN, FN con la regla ``alerta = puntaje >= umbral`` (el umbral alerta)."""
    alerta, real = np.asarray(puntaje) >= umbral, np.asarray(real_con, dtype=bool)
    return {"VP": int((alerta & real).sum()), "FP": int((alerta & ~real).sum()),
            "VN": int((~alerta & ~real).sum()), "FN": int((~alerta & real).sum())}


def nombre_costo(c: float) -> str:
    """Columna del costo de ``c``: 5 → ``costo_c5``; 2,5 → ``costo_c2_5``."""
    return "costo_c" + f"{float(c):g}".replace(".", "_")


def rejilla_umbrales(cfg_umbrales: dict) -> np.ndarray:
    """Umbrales minimo, minimo + paso, …, maximo (redondeados a 10 decimales para que 0,5 sea 0,5)."""
    lo, hi, paso = float(cfg_umbrales["minimo"]), float(cfg_umbrales["maximo"]), float(cfg_umbrales["paso"])
    if not (0.0 < paso and 0.0 <= lo < hi <= 1.0):
        raise ValueError(f"umbrales: se exige 0 <= minimo < maximo <= 1 y paso > 0 (minimo={lo}, maximo={hi}, paso={paso})")
    n = int(round((hi - lo) / paso))
    if abs(lo + n * paso - hi) > 1e-9:
        raise ValueError("umbrales: (maximo − minimo) debe ser múltiplo de paso")
    return np.round(lo + paso * np.arange(n + 1), 10)


def _dividir(a: float, b: float) -> float:
    return float(a / b) if b > 0 else 0.0


def curva(puntaje: np.ndarray, real_con: np.ndarray, umbrales: np.ndarray, costos: list[float]) -> pd.DataFrame:
    """Una fila por umbral: conteos, FA y ND por 1.000 imágenes, sensibilidad y especificidad de «con alerta» y un costo por cada c."""
    n = len(puntaje)
    if n == 0 or len(real_con) != n:
        raise ValueError("puntaje y real_con deben tener la misma longitud y no estar vacíos")
    filas = []
    for u in umbrales:
        c = conteos(puntaje, real_con, float(u))
        fa, nd = 1000.0 * c["FP"] / n, 1000.0 * c["FN"] / n
        fila = {"umbral": float(u), "n": n, **c, "fa_por_1000": fa, "nd_por_1000": nd,
                "sensibilidad": _dividir(c["VP"], c["VP"] + c["FN"]), "especificidad": _dividir(c["VN"], c["VN"] + c["FP"])}
        for k in costos:
            fila[nombre_costo(k)] = fa + float(k) * nd
        filas.append(fila)
    return pd.DataFrame(filas)


# --------------------------------------------------------------------------- elección del umbral (solo validación)
def elegir_umbral(curva_val: pd.DataFrame, c: float, desempate: str) -> float:
    """Umbral de costo mínimo para ``c`` en ``curva_val``; empate (tolerancia relativa ``REL_TOL_EMPATE``) → el mayor o el menor."""
    if desempate not in DESEMPATES:
        raise ValueError(f"desempate {desempate!r} desconocido; opciones: {list(DESEMPATES)}")
    col = nombre_costo(c)
    if col not in curva_val.columns:
        raise ValueError(f"la curva no tiene la columna {col} (¿c = {c} no está en costo.principal ni costo.sensibilidad?)")
    costo = curva_val[col].to_numpy(dtype=np.float64)
    empatados = curva_val["umbral"].to_numpy()[costo <= costo.min() * (1 + REL_TOL_EMPATE)]
    return float(empatados.max() if desempate == "umbral_mayor" else empatados.min())


def costos_de(cfg_costo: dict) -> list[float]:
    """c principal primero y luego los de sensibilidad (sin repetir)."""
    todos = [float(cfg_costo["principal"]), *[float(c) for c in cfg_costo["sensibilidad"]]]
    return list(dict.fromkeys(todos))


def elegir_umbrales(curva_validacion: pd.DataFrame, cfg_costo: dict) -> dict:
    """{c: umbral} para cada c de la config. Recibe SOLO la curva de validación (guarda de fuga, probada por firma)."""
    return {c: elegir_umbral(curva_validacion, c, cfg_costo["desempate"]) for c in costos_de(cfg_costo)}


def politica(pred_val: pd.DataFrame, pred_prueba: pd.DataFrame, cfg: dict, clases: list[str]) -> dict:
    """Curvas de validación y prueba, y el umbral de cada c elegido con la validación. Con pandas puro: sin modelo ni disco."""
    agr, costos = cfg["agrupacion"], costos_de(cfg["costo"])
    rej = rejilla_umbrales(cfg["umbrales"])
    cv = curva(puntaje_con_alerta(pred_val, agr, clases), es_con_alerta(pred_val["clase"], agr), rej, costos)
    elegidos = elegir_umbrales(cv, cfg["costo"])                   # <- nada de la prueba entra aquí
    cp = curva(puntaje_con_alerta(pred_prueba, agr, clases), es_con_alerta(pred_prueba["clase"], agr), rej, costos)
    return {"curva_validacion": cv, "curva_prueba": cp, "umbrales_elegidos": elegidos}


# --------------------------------------------------------------------------- guardas de datos
def verificar_ids_de_split(ids: list[str], indice: pd.DataFrame, split: str) -> None:
    """Los ``ids`` deben ser exactamente los del ``split`` del índice, sin repetir (guarda de fuga de las dos tablas)."""
    ids = list(ids)
    if len(set(ids)) != len(ids):
        raise ValueError(f"ids repetidos en las predicciones de {split}")
    esperados = set(indice.loc[indice["split"] == split, "id"])
    if set(ids) != esperados:
        extra, falta = sorted(set(ids) - esperados), sorted(esperados - set(ids))
        raise ValueError(f"las predicciones de {split} no son exactamente el split {split}: {len(extra)} ids de otro split "
                         f"(p. ej. {extra[:3]}) y faltan {len(falta)}")


def validar(cfg: dict) -> None:
    """Falla ANTES de cargar nada si la config no es la de esta etapa."""
    if torch_utils.resolver_device(cfg["device"]).type != "cpu":
        raise ValueError("D10: la política de alertas corre en CPU (device: cpu)")
    for clave in ("nombre", "config", "pesos", "predicciones", "registro_semilla", "mejor_modelo_desde"):
        if clave not in cfg["modelo"]:
            raise ValueError(f"modelo.{clave} es obligatorio")
    for clave in ("config", "pesos", "predicciones", "registro_semilla", "mejor_modelo_desde"):
        if not Path(cfg["modelo"][clave]).is_file():
            raise FileNotFoundError(f"modelo.{clave}: no existe {cfg['modelo'][clave]}")
    for g in GRUPOS:
        if g not in cfg["agrupacion"]:
            raise ValueError(f"agrupacion.{g} es obligatorio")
    rej = rejilla_umbrales(cfg["umbrales"])
    for u in cfg["umbrales"]["tabla_blog"]:
        if not np.isclose(rej, float(u), atol=1e-9, rtol=0).any():
            raise ValueError(f"umbrales.tabla_blog: {u} no está en la rejilla")
    costos = costos_de(cfg["costo"])
    if any(c <= 0 for c in costos):
        raise ValueError("costo: todos los c deben ser > 0")
    if cfg["costo"]["desempate"] not in DESEMPATES:
        raise ValueError(f"costo.desempate debe ser uno de {list(DESEMPATES)}")
    if not all(float(cfg["verificacion"][k]) > 0 for k in ("atol_f1_validacion", "atol_exactitud_validacion")):
        raise ValueError("verificacion.atol_* deben ser > 0")


def verificar_mejor_modelo(resumen_interpretabilidad: dict, nombre: str, origen: str) -> None:
    """Guarda D10: ``mejor_modelo`` del resumen de JO-7 y el argmax de sus ``medias_validacion_f1_macro`` deben ser ``nombre``."""
    if "mejor_modelo" not in resumen_interpretabilidad:
        raise ValueError(f"D10: {origen} no tiene la clave 'mejor_modelo'")
    mejor = resumen_interpretabilidad["mejor_modelo"]
    if mejor != nombre:
        raise ValueError(f"D10: el mejor_modelo según {origen} es {mejor!r}, no {nombre!r}")
    medias = resumen_interpretabilidad.get("medias_validacion_f1_macro")
    if not medias:
        raise ValueError(f"D10: {origen} no tiene la clave 'medias_validacion_f1_macro'")
    por_validacion = max(medias, key=medias.get)
    if por_validacion != nombre:
        raise ValueError(f"D10: según medias_validacion_f1_macro de {origen} el mejor es {por_validacion!r}, no {nombre!r}: {medias}")


def validar_salidas(carpeta: Path | str) -> None:
    """Esquema e invariantes de las salidas (lo llaman la etapa al terminar y las pruebas)."""
    carpeta = Path(carpeta)
    res = json.loads((carpeta / "resumen.json").read_text(encoding="utf-8"))
    for clave in ("agrupacion", "umbral_por_costo", "costo_principal", "tasa_con_alerta", "evidencia", "tiempo_total_s", "device",
                  "eleccion_con", "prueba_evaluada_una_vez", "tabla_blog"):
        if clave not in res:
            raise ValueError(f"resumen.json sin la clave {clave!r}")
    for nombre in ("curva_validacion", "curva_prueba"):
        c = pd.read_csv(carpeta / f"{nombre}.csv")
        faltan = set(COLUMNAS_CURVA) - set(c.columns)
        if faltan:
            raise ValueError(f"{nombre}.csv sin las columnas {sorted(faltan)}")
        n = c["n"].iloc[0]
        if not (c[["VP", "FP", "VN", "FN"]].sum(axis=1) == n).all():
            raise ValueError(f"{nombre}.csv: VP + FP + VN + FN ≠ n")
        if not np.allclose(c["fa_por_1000"], 1000.0 * c["FP"] / n) or not np.allclose(c["nd_por_1000"], 1000.0 * c["FN"] / n):
            raise ValueError(f"{nombre}.csv: FA y ND por 1.000 no corresponden a los conteos")
        if not c["umbral"].is_monotonic_increasing or not c["FP"].is_monotonic_decreasing or not c["FN"].is_monotonic_increasing:
            raise ValueError(f"{nombre}.csv: FP debe bajar y FN subir al subir el umbral")
    if res["eleccion_con"] != "validacion":
        raise ValueError("resumen.json: el umbral debe elegirse con validación")


# --------------------------------------------------------------------------- etapa
def _sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _tabla_prediccion(ids, clase_idx, prob: np.ndarray, clases: list[str]) -> pd.DataFrame:
    """Mismo formato que las predicciones de prueba de JO-6: id, clase, prediccion y p_<clase> (orden de las clases del CSV de prueba)."""
    t = pd.DataFrame({"id": list(ids), "clase": [clases[i] for i in clase_idx], "prediccion": [clases[i] for i in prob.argmax(axis=1)]})
    for k, c in enumerate(clases):
        t[f"p_{c}"] = prob[:, k]
    return t


def _predecir_validacion(m: dict, cfg_m: dict, indice: pd.DataFrame, clases: list[str], atol_f1: float, atol_exactitud: float):
    """Probabilidades de VALIDACIÓN del modelo final en CPU y su verificación frente a las métricas de validación de JO-6."""
    rng = seeds.make_rng(cfg_m["semillas"]["base_seed"], 1)
    val = entrenamiento._cargar_split(cfg_m, indice, "validacion", rng)
    verificar_ids_de_split(val.ids, indice, cfg_m["entrada"]["splits"]["validacion"])
    prob = interpretabilidad.probabilidades(m["red"], val.imagenes, cfg_m)
    tabla = _tabla_prediccion(val.ids, val.etiquetas.tolist(), prob, clases)
    y, pred = tabla["clase"].map(clases.index).to_numpy(), tabla["prediccion"].map(clases.index).to_numpy()
    met = interpretabilidad.metricas(y, pred, clases)
    jo6 = m["registro"]["metricas_validacion"]
    if abs(met["f1_macro"] - jo6["f1_macro"]) > atol_f1 or abs(met["exactitud"] - jo6["exactitud"]) > atol_exactitud:
        raise ValueError(f"las predicciones de validación en CPU no reproducen las métricas de JO-6: F1 macro {met['f1_macro']:.4f} "
                         f"frente a {jo6['f1_macro']:.4f}, exactitud {met['exactitud']:.4f} frente a {jo6['exactitud']:.4f}")
    return tabla, {"f1_macro_cpu": met["f1_macro"], "f1_macro_jo6": float(jo6["f1_macro"]), "exactitud_cpu": met["exactitud"],
                   "exactitud_jo6": float(jo6["exactitud"]), "atol_f1": atol_f1, "atol_exactitud": atol_exactitud}


def _fila(cur: pd.DataFrame, umbral: float) -> dict:
    """Fila de la curva en ``umbral`` como dict de Python (la rejilla se busca con tolerancia, no por igualdad exacta)."""
    coincide = np.isclose(cur["umbral"].to_numpy(), umbral, atol=1e-9, rtol=0)
    if not coincide.any():
        raise ValueError(f"el umbral {umbral} no está en la curva (rejilla {cur['umbral'].min()}…{cur['umbral'].max()})")
    pos = int(coincide.argmax())
    f = cur.iloc[pos]
    return {k: (int(f[k]) if k in ("n", "VP", "FP", "VN", "FN") else float(f[k])) for k in cur.columns}


def _resumen(cfg: dict, p: dict, pred_val: pd.DataFrame, pred_prueba: pd.DataFrame, evidencia: dict, reproduccion: dict,
             tiempos: dict, t0: float) -> dict:
    agr = cfg["agrupacion"]
    real_v, real_p = es_con_alerta(pred_val["clase"], agr), es_con_alerta(pred_prueba["clase"], agr)
    por_costo = {}
    for c, u in p["umbrales_elegidos"].items():
        clave = nombre_costo(c).removeprefix("costo_c")
        fv, fp = _fila(p["curva_validacion"], u), _fila(p["curva_prueba"], u)
        por_costo[clave] = {"c": c, "umbral": u, "validacion": fv, "prueba": fp,
                            "tasa_alertas_validacion": (fv["VP"] + fv["FP"]) / fv["n"], "tasa_alertas_prueba": (fp["VP"] + fp["FP"]) / fp["n"]}
    c0 = nombre_costo(cfg["costo"]["principal"]).removeprefix("costo_c")
    return {
        "tarea": "JO-8", "modelo": cfg["modelo"]["nombre"], "modelo_semilla": "run_id_final de JO-6 (semilla 0), sin reentrenar",
        "agrupacion": {g: list(agr[g]) for g in GRUPOS},
        "regla": "alerta si P(con alerta) = Σ p_k (k en con_alerta) >= umbral; FA/1000 = 1000·FP/N; ND/1000 = 1000·FN/N; "
                 "costo_c = FA/1000 + c·ND/1000; umbral = mínimo de costo en validación, empate → " + cfg["costo"]["desempate"],
        "unidad": "imagen (el conjunto no trae secuencias: sin agrupación temporal)",
        "costo": {"principal": float(cfg["costo"]["principal"]), "sensibilidad": [float(c) for c in cfg["costo"]["sensibilidad"]],
                  "desempate": cfg["costo"]["desempate"]},
        "rejilla": dict(cfg["umbrales"]), "eleccion_con": "validacion", "prueba_evaluada_una_vez": True,
        "costo_principal": por_costo[c0], "umbral_por_costo": por_costo,
        "tasa_con_alerta": {"validacion": float(real_v.mean()), "prueba": float(real_p.mean()), "n_validacion": int(len(real_v)),
                            "n_prueba": int(len(real_p)),
                            "nota": "fracción de imágenes cuya clase REAL es «con alerta» (prevalencia); la tasa de alertas emitidas "
                                    "está en cada umbral_por_costo"},
        "tabla_blog": [_fila(p["curva_prueba"], u) for u in cfg["umbrales"]["tabla_blog"]],
        "reproduccion_validacion_cpu": reproduccion,
        "evidencia": {**evidencia, "sha256_config": _sha256_texto(json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str))},
        "device": "cpu", "tiempo": tiempos, "tiempo_total_s": time.perf_counter() - t0,
        "limitaciones": ["el modelo final usó la validación para la parada temprana: sus probabilidades de validación son más optimistas "
                         "que las de prueba", "validación en CPU float32 y prueba en GPU con AMP fp16 (JO-6): la diferencia máxima de "
                         "probabilidad medida en JO-7 es de orden 1e-3", "unidad = imagen; sin secuencias ni agrupación temporal",
                         "la fuga residual por conductor (particion/resumen.json) puede hacer optimistas ambas curvas"],
    }


def main(cfg: dict) -> int:
    """Validar → cargar el modelo final (D10) → predicciones de validación en CPU → política (umbral solo con validación) → escribir."""
    t0 = time.perf_counter()
    validar(cfg)
    mc = cfg["modelo"]
    verificar_mejor_modelo(json.loads(Path(mc["mejor_modelo_desde"]).read_text(encoding="utf-8")), mc["nombre"], mc["mejor_modelo_desde"])
    m = interpretabilidad._cargar_modelo(mc["nombre"], mc, None)
    cfg_m = m["cfg"]
    clases = list(cfg_m["entrada"]["clases"])
    validar_agrupacion(cfg["agrupacion"], clases)
    ent = cfg_m["entrada"]
    indice = referencia.leer_indice(ent)
    ev = {**referencia.evidencia_particion(ent, indice), "preprocesado": {"tamano": ent["tamano"], "media": ent["media"], "desviacion": ent["desviacion"]}}
    ev6 = m["registro"]["evidencia"]
    if (ev6["huella_particion"], ev6["preprocesado"]) != (ev["huella_particion"], ev["preprocesado"]):
        raise ValueError("la partición o el preprocesado de JO-6 no son los actuales")

    t = time.perf_counter()
    v = cfg["verificacion"]
    tabla_val, reproduccion = _predecir_validacion(m, cfg_m, indice, clases, float(v["atol_f1_validacion"]), float(v["atol_exactitud_validacion"]))
    tiempos = {"prediccion_validacion_s": time.perf_counter() - t}

    carpeta = Path(cfg["salida"]["carpeta"])
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_val = carpeta / "predicciones_validacion.csv"
    tabla_val.to_csv(ruta_val, index=False, float_format=FORMATO_CSV)
    # A partir de aquí todo sale de los CSV (lo que se versiona): reproducible sin el modelo.
    pred_val = pd.read_csv(ruta_val, dtype={"id": str, "clase": str, "prediccion": str})
    pred_prueba = m["csv"]
    verificar_ids_de_split(pred_val["id"].tolist(), indice, ent["splits"]["validacion"])
    verificar_ids_de_split(pred_prueba["id"].tolist(), indice, ent["splits"]["prueba"])

    p = politica(pred_val, pred_prueba, cfg, clases)
    evidencia = {**ev, "sha256_pesos": m["sha256_pesos"], "sha256_predicciones_prueba": m["sha256_predicciones"],
                 "sha256_predicciones_validacion": sha256_archivo(ruta_val), "sha256_registro_semilla": sha256_archivo(Path(mc["registro_semilla"])),
                 "sha256_indice": sha256_archivo(Path(ent["carpeta"]) / "indice.csv")}
    resumen = _resumen(cfg, p, pred_val, pred_prueba, evidencia, reproduccion, tiempos, t0)
    p["curva_validacion"].to_csv(carpeta / "curva_validacion.csv", index=False, float_format=FORMATO_CSV)
    p["curva_prueba"].to_csv(carpeta / "curva_prueba.csv", index=False, float_format=FORMATO_CSV)
    results.save_json(carpeta / "resumen.json", resumen)
    validar_salidas(carpeta)
    _imprimir(resumen, carpeta)
    return 0


def _imprimir(resumen: dict, carpeta: Path) -> None:
    for k, f in resumen["umbral_por_costo"].items():
        v, t = f["validacion"], f["prueba"]
        print(f"  c = {k}: umbral {f['umbral']:.2f} · validación FA {v['fa_por_1000']:.1f} y ND {v['nd_por_1000']:.1f} por 1.000 · "
              f"prueba FA {t['fa_por_1000']:.1f} y ND {t['nd_por_1000']:.1f} por 1.000")
    print(f"  {carpeta.as_posix()} · {resumen['tiempo_total_s']:.1f} s en CPU")
