"""M2 — evaluación en prueba, galerías de aciertos y errores, y Grad-CAM (JO-7; docs/spec/partes/jose.md §3.4, D1-D6; §3.0;
Anexo M2, tareas 6 y 7, y figuras mínimas «matriz de confusión del mejor modelo» y «mapas de interpretabilidad»).

Uso: ``python run.py m2 --config configs/m2/interpretabilidad.yaml`` (``etapa: interpretabilidad``). Sin reentrenar (D1): usa los
modelos finales (semilla 0) de JO-6, ``models/m2/{ajuste_fino,cnn_propia}.pt``, todo en CPU. Los modelos NO dibujan: las
figuras salen de ``src/viz/figs_m2.py`` (``run.py figures``) a partir de lo que escribe esta etapa.

Formulación
-----------
1. Métricas de prueba (Anexo, tarea 6), desde las predicciones OFICIALES de JO-6 (``<modelo>_predicciones_prueba.csv``), con la
   matriz de confusión C (filas = clase verdadera i, columnas = predicha j, clases en el orden del entrenamiento):
       exactitud = Σ_c C[c,c] / N;   precisión_c = C[c,c] / Σ_i C[i,c];   sensibilidad_c = C[c,c] / Σ_j C[c,j];
       F1_c = 2·precisión_c·sensibilidad_c / (precisión_c + sensibilidad_c);   macro = media simple sobre las clases;
   un cociente 0/0 vale 0 (la convención ``zero_division=0`` de sklearn; las pruebas lo contrastan con sklearn).
   Matriz normalizada por fila: C[i,j] / Σ_j C[i,j] (la fila i suma 1: «de las imágenes de la clase i, qué fracción va a j»).

2. Grad-CAM (Selvaraju et al., TODO(cita): se verifica en JO-9/JO-11). Sea A ∈ R^{K×H×W} la salida de ``mapas()``: el tensor al que
   la red le aplica el GAP (ajuste fino: salida de ``layer4`` tras su ReLU, 512×7×7; CNN propia: salida del último bloque tras su
   maxpool, 256×14×14). Con y_c el LOGIT de la clase c (antes del softmax):
       α_{c,k} = (1/(H·W)) Σ_{i,j} ∂y_c / ∂A_k(i,j)          (gradiente con autograd a través de la red real, modo evaluación)
       Grad-CAM_c = ReLU( Σ_k α_{c,k} · A_k )                  (ReLU final: solo la evidencia A FAVOR de c)
   c = la clase predicha oficial de JO-6 para esa imagen y esa red. El gradiente es respecto a A, NO respecto a la entrada (eso
   sería un mapa de saliencia: punto caliente §5).

3. CAM (núcleo §3, §5.6): CAM_c = Σ_k W[c,k] · A_k con W = ``cabeza.weight`` (``RedGAP.pesos_cabeza``), sin sesgo.
   Identidad (D4, §3.0 condición (6)): en evaluación y_c = Σ_k W[c,k]·(1/(H·W)) Σ_{i,j} A_k(i,j) + b_c, así que
   ∂y_c/∂A_k(i,j) = W[c,k]/(H·W) (constante en el espacio) ⇒ α_{c,k} = W[c,k]/(H·W) ⇒ H·W·Grad-CAM_c = ReLU(CAM_c).
   Se mide en float64 para las 20 imágenes, las dos redes y TODAS las clases (``cam_vs_grad_cam`` de ``resumen.json``).
   Solo vale con cabeza GAP + lineal: cualquier capa entre A y el GAP, o una cabeza no lineal, la rompe.

4. Regla de reescalado para pintar (la misma de la app, ``app/lib/clasificar.ts``, DA-7): M = Grad-CAM / max(Grad-CAM) ∈ [0, 1]
   (todo cero si max ≤ 0 o no es finito), y luego remuestreo bilineal al tamaño de entrada con la convención de centros de píxel
   (``torch.nn.functional.interpolate(..., mode="bilinear", align_corners=False)``). Los mapas se guardan SIN interpolar.

5. Galerías del mejor modelo (D3), solo split prueba, a lo sumo una imagen por ``grupo_duplicado`` en las 20, semilla 2026
   (``seeds.make_rng(semilla, 0)``). Las filas se ordenan por id antes de sortear (el orden del archivo no cambia el resultado).
   a) Aciertos: por clase, en el orden del entrenamiento, se permutan al azar las imágenes con verdadera = predicha = c y se toman
      las primeras ``aciertos_por_clase`` cuyo grupo no se haya usado.
   b) Errores: pares (verdadera → predicha) fuera de la diagonal con n > 0, ordenados por n descendente (empate: por el índice
      de la verdadera y luego de la predicha). Primera pasada: en ese orden, hasta ``errores_por_par`` por par (permutación al
      azar, grupo no usado) hasta juntar ``n_errores``; si no alcanza, segunda pasada en el mismo orden sin tope por par.
   Si no alcanzan los candidatos, error claro (nunca se completa a mano). [PROPUESTO, pendiente de José: «errores_por_par» = 2,
   el reparto concreto de «los pares más frecuentes» de D3.]

Verificación de la reproducción de JO-6 (antes de nada): las probabilidades recalculadas en CPU (float32) se comparan con las del
CSV (GPU con AMP fp16): |p_cpu − p_csv| ≤ ``atol_probabilidad`` en todas. Con esa tolerancia la clase predicha puede cambiar SOLO
en un casi empate (margen del CSV entre las dos primeras ≤ 2·atol); con ``exigir_misma_clase: true`` cualquier cambio es error, y
con ``false`` cada cambio se lista en ``resumen.json`` (nunca se oculta). Las métricas y la clase de Grad-CAM son SIEMPRE las del
CSV oficial. [PROPUESTO, pendiente de José: atol 0,01 y ``exigir_misma_clase: false``.]

Dónde podría colarse una fuga y cómo se descarta: esta etapa no entrena ni elige nada con prueba salvo lo declarado en D1 (el
mejor modelo, por la media de F1 macro de prueba de las 30 semillas, solo para decidir qué galería mostrar). Se exige que los ids
del CSV sean exactamente los del split prueba del índice, que la huella de la partición sea la de ``particion/resumen.json`` y la
de JO-6, y que los pesos sean los de JO-6 (SHA-256). La selección rechaza filas que no sean de prueba y no repite grupos.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from src.comun import config, results, seeds, torch_utils
from src.m2_conduccion import aumentos, redes, referencia, semillas
from src.m2_conduccion.datos import sha256_archivo

TIPOS = ("acierto", "error")
FLECHA = "→"
COLUMNAS_GALERIA = ("orden", "tipo", "id", "clase", "prediccion", "probabilidad", "p_clase_verdadera", "par_confusion", "rango_par",
                    "grupo_duplicado")
REGLA_SELECCION = (
    "Solo split prueba; a lo sumo una imagen por grupo_duplicado en toda la galería; filas ordenadas por id y sorteo con "
    "seeds.make_rng(semilla, 0). Aciertos: por clase (orden del entrenamiento), permutación al azar de verdadera = predicha = c y "
    "las primeras aciertos_por_clase con grupo no usado. Errores: pares (verdadera → predicha) fuera de la diagonal con n > 0, "
    "por n descendente (empate: índice de la verdadera y luego de la predicha); primera pasada hasta errores_por_par por par "
    "hasta n_errores; si no alcanza, segunda pasada sin tope por par; si aún no alcanza, error.")
REGLA_REESCALADO = (
    "Para pintar (como app/lib/clasificar.ts): M = mapa / max(mapa) en [0, 1] (todo cero si max <= 0 o no es finito); luego "
    "remuestreo bilineal al tamaño de entrada con align_corners=False (centros de píxel). Los mapas de mapas.npz están SIN "
    "interpolar, a la resolución de la rejilla de la última convolución.")
NOTA_CITA = "Grad-CAM: Selvaraju et al., TODO(cita) (se verifica en JO-9/JO-11)."


# --------------------------------------------------------------------------- 1. métricas (desde la matriz de confusión)
def _cociente(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a / b elemento a elemento, con 0/0 = 0 (``zero_division=0``)."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return np.divide(a, b, out=np.zeros_like(a), where=b > 0)


def matriz_confusion(y: np.ndarray, pred: np.ndarray, n_clases: int) -> np.ndarray:
    """C[i, j] = #{n : y_n = i, ŷ_n = j}."""
    c = np.zeros((n_clases, n_clases), dtype=np.int64)
    np.add.at(c, (np.asarray(y, dtype=np.int64), np.asarray(pred, dtype=np.int64)), 1)
    return c


def metricas(y: np.ndarray, pred: np.ndarray, clases: list[str]) -> dict:
    """Exactitud, precisión, sensibilidad y F1 por clase y macro, y matriz de confusión (cruda y normalizada por fila).

    Ecuaciones (C = matriz de confusión, filas = verdad):  exactitud = tr(C)/N;  P_c = C[c,c]/Σ_i C[i,c];  R_c = C[c,c]/Σ_j C[c,j];
    F1_c = 2·P_c·R_c/(P_c + R_c); macro = media simple; 0/0 = 0. Mismas claves que ``referencia.metricas`` (JO-4/JO-6)."""
    c = matriz_confusion(y, pred, len(clases))
    acierto = np.diag(c).astype(np.float64)
    precision = _cociente(acierto, c.sum(axis=0))
    sensibilidad = _cociente(acierto, c.sum(axis=1))
    f1 = _cociente(2 * precision * sensibilidad, precision + sensibilidad)
    filas = c.sum(axis=1, keepdims=True)
    return {"exactitud": float(acierto.sum() / c.sum()), "f1_macro": float(f1.mean()), "precision_macro": float(precision.mean()),
            "sensibilidad_macro": float(sensibilidad.mean()),
            "por_clase": {k: {"precision": float(precision[i]), "sensibilidad": float(sensibilidad[i]), "f1": float(f1[i]),
                              "n": int(c[i].sum())} for i, k in enumerate(clases)},
            "orden_clases": list(clases), "matriz_confusion_ejes": referencia.EJES_MATRIZ, "matriz_confusion": c.tolist(),
            "matriz_confusion_normalizada": _cociente(c, np.broadcast_to(filas, c.shape)).tolist()}


# --------------------------------------------------------------------------- 5. galerías (D3)
def pares_confusion(matriz: np.ndarray, clases: list[str]) -> list[dict]:
    """Pares (verdadera → predicha) fuera de la diagonal con n > 0, por n descendente; empate por (índice verdadera, índice predicha)."""
    m = np.asarray(matriz)
    pares = [(int(m[i, j]), i, j) for i in range(len(clases)) for j in range(len(clases)) if i != j and m[i, j] > 0]
    pares.sort(key=lambda t: (-t[0], t[1], t[2]))
    return [{"rango": r + 1, "verdadera": clases[i], "predicha": clases[j], "n": n, "par": f"{clases[i]}{FLECHA}{clases[j]}"}
            for r, (n, i, j) in enumerate(pares)]


def seleccionar_galeria(tabla: pd.DataFrame, clases: list[str], matriz: np.ndarray, semilla: int, aciertos_por_clase: int,
                        n_errores: int, errores_por_par: int) -> pd.DataFrame:
    """Galería reproducible del mejor modelo (regla en ``REGLA_SELECCION``). ``tabla``: id, clase, prediccion, grupo_duplicado,
    split y p_<clase> de las predicciones de prueba. Devuelve las filas elegidas con ``COLUMNAS_GALERIA``."""
    if (tabla["split"] != "prueba").any():
        raise ValueError("la galería solo puede salir del split prueba; hay filas de otros splits")
    if tabla["id"].duplicated().any():
        raise ValueError("ids repetidos en las predicciones")
    tabla = tabla.sort_values("id", kind="stable").reset_index(drop=True)
    y = tabla["clase"].map(clases.index).to_numpy()
    pred = tabla["prediccion"].map(clases.index).to_numpy()
    if not np.array_equal(matriz_confusion(y, pred, len(clases)), np.asarray(matriz)):
        raise ValueError("la matriz de confusión no corresponde a las predicciones de la tabla")
    rng = seeds.make_rng(semilla, 0)
    usados: set[str] = set()
    elegidas: list[dict] = []

    def tomar(candidatos: pd.DataFrame, n: int, tipo: str, par: dict | None) -> int:
        tomadas = 0
        for k in rng.permutation(len(candidatos)):
            if tomadas >= n:
                break
            f = candidatos.iloc[int(k)]
            if f["grupo_duplicado"] in usados:
                continue
            usados.add(f["grupo_duplicado"])
            elegidas.append({"tipo": tipo, "id": f["id"], "clase": f["clase"], "prediccion": f["prediccion"],
                             "probabilidad": float(f[f"p_{f['prediccion']}"]), "p_clase_verdadera": float(f[f"p_{f['clase']}"]),
                             "par_confusion": par["par"] if par else "", "rango_par": par["rango"] if par else 0,
                             "grupo_duplicado": f["grupo_duplicado"]})
            tomadas += 1
        return tomadas

    for i, c in enumerate(clases):
        candidatos = tabla[(y == i) & (pred == i)]
        if tomar(candidatos, aciertos_por_clase, "acierto", None) < aciertos_por_clase:
            raise ValueError(f"no hay {aciertos_por_clase} aciertos de {c} en grupos distintos")
    pares, total = pares_confusion(matriz, clases), 0
    for tope in (errores_por_par, n_errores):          # primera pasada con tope por par; segunda sin tope
        for par in pares:
            if total >= n_errores:
                break
            candidatos = tabla[(tabla["clase"] == par["verdadera"]) & (tabla["prediccion"] == par["predicha"])]
            total += tomar(candidatos, min(tope, n_errores - total), "error", par)
    if total < n_errores:
        raise ValueError(f"solo hay {total} errores en grupos distintos; se piden {n_errores}")
    salida = pd.DataFrame(elegidas)
    salida.insert(0, "orden", np.arange(1, len(salida) + 1))
    return salida[list(COLUMNAS_GALERIA)].reset_index(drop=True)


# --------------------------------------------------------------------------- 2-3. Grad-CAM y CAM
def grad_cam_por_clase(red, x: torch.Tensor, clases_idx) -> dict:
    """Grad-CAM de UNA imagen ``x`` (1, 3, H, W) para cada clase de ``clases_idx`` con un solo paso hacia adelante.

    Ecuación: α_{c,k} = (1/(H·W)) Σ_{i,j} ∂y_c/∂A_k(i,j) (y_c = logit, antes del softmax; A = salida de ``mapas()``);
    Grad-CAM_c = ReLU(Σ_k α_{c,k} A_k). El gradiente se toma con autograd a través de ``red.con_mapas`` (la cabeza real de la red),
    en modo evaluación. ``x`` se marca con ``requires_grad`` solo para que el grafo exista aunque la base esté congelada."""
    red.eval()
    with torch.enable_grad():
        logits, a = red.con_mapas(x.detach().clone().requires_grad_(True))
        if a.shape[0] != 1:
            raise ValueError("grad_cam espera una sola imagen (lote de tamaño 1)")
        salida = {"logits": logits[0].detach().cpu().numpy(), "mapas": a[0].detach().cpu().numpy(), "por_clase": {}}
        clases_idx = list(clases_idx)
        for n, c in enumerate(clases_idx):
            (g,) = torch.autograd.grad(logits[0, int(c)], a, retain_graph=n < len(clases_idx) - 1)
            alfa = g[0].mean(dim=(1, 2))                                          # α_{c,k}
            mapa = torch.relu((alfa[:, None, None] * a[0]).sum(dim=0))            # ReLU(Σ_k α_{c,k} A_k)
            salida["por_clase"][int(c)] = {"grad_cam": mapa.detach().cpu().numpy(), "alfa": alfa.detach().cpu().numpy(),
                                           "gradiente": g[0].detach().cpu().numpy()}
    return salida


def grad_cam(red, x: torch.Tensor, clase: int) -> dict:
    """Grad-CAM de la clase ``clase`` → {grad_cam (H, W), alfa (K), gradiente (K, H, W), mapas (K, H, W), logits (clases)}."""
    r = grad_cam_por_clase(red, x, [clase])
    return {"logits": r["logits"], "mapas": r["mapas"], **r["por_clase"][int(clase)]}


def cam(mapas: np.ndarray, pesos: np.ndarray, clase: int) -> np.ndarray:
    """CAM_c = Σ_k W[c, k] · A_k (sin sesgo, sin ReLU); ``mapas`` (K, H, W), ``pesos`` = ``cabeza.weight`` (clases × K)."""
    return np.tensordot(np.asarray(pesos)[int(clase)], np.asarray(mapas), axes=(0, 0))


def reescalar_para_pintar(mapa: np.ndarray, lado: int) -> np.ndarray:
    """Regla ``REGLA_REESCALADO``: ReLU, M/max(M) ∈ [0, 1] (cero si max ≤ 0) y remuestreo bilineal (align_corners=False) a lado × lado."""
    m = np.maximum(np.asarray(mapa, dtype=np.float64), 0.0)
    maximo = float(m.max()) if m.size else 0.0
    if not np.isfinite(maximo) or maximo <= 0.0:
        return np.zeros((lado, lado))
    t = torch.from_numpy(m / maximo)[None, None]
    return F.interpolate(t, size=(lado, lado), mode="bilinear", align_corners=False)[0, 0].numpy()


# --------------------------------------------------------------------------- modelos y predicción
def cargar_red(cfg_modelo: dict, ruta_pesos: Path | str) -> redes.RedGAP:
    """Red final de JO-6: ``construir_red`` con los hiperparámetros de su config + ``state_dict`` (estricto), en CPU y ``eval()``."""
    red = redes.construir_red(cfg_modelo, cfg_modelo["hiperparametros"], len(cfg_modelo["entrada"]["clases"]))
    red.load_state_dict(torch.load(Path(ruta_pesos), map_location="cpu", weights_only=True), strict=True)
    return red.eval()


def preparar(x_uint8: torch.Tensor, cfg_modelo: dict) -> torch.Tensor:
    """uint8 (N, 3, H, W) → 0-1 → (x − media)/desviación, sin aumento: el preprocesado de entrenamiento y de la app (§3.0)."""
    ent = cfg_modelo["entrada"]
    return aumentos.preparar_lote(x_uint8, ent["media"], ent["desviacion"], None)


def probabilidades(red, x_uint8: torch.Tensor, cfg_modelo: dict) -> np.ndarray:
    """softmax(logits) en CPU (float32 → float64), la misma función de JO-6 (``semillas.predecir``) sin AMP."""
    return semillas.predecir(red, x_uint8, cfg_modelo, torch.device("cpu"))


def verificar_reproduccion(prob_cpu: np.ndarray, prob_csv: np.ndarray, ids: list[str], atol: float, exigir_misma_clase: bool) -> dict:
    """¿Las probabilidades en CPU reproducen las de JO-6? Error si alguna difiere más de ``atol``; un cambio de la clase predicha es
    error con ``exigir_misma_clase`` y, si no, se lista (con ``atol`` solo puede ocurrir si el margen del CSV es ≤ 2·atol)."""
    p, q = np.asarray(prob_cpu, dtype=np.float64), np.asarray(prob_csv, dtype=np.float64)
    if p.shape != q.shape:
        raise ValueError(f"formas distintas: {p.shape} frente a {q.shape}")
    dif = np.abs(p - q)
    if dif.max() > atol:
        k = int(dif.max(axis=1).argmax())
        raise ValueError(f"las probabilidades en CPU no reproducen JO-6: diferencia {dif.max():.3g} > atol {atol} (id {ids[k]})")
    cambios = []
    for k in np.flatnonzero(p.argmax(axis=1) != q.argmax(axis=1)):
        orden = np.sort(q[k])
        cambios.append({"id": ids[k], "clase_csv": int(q[k].argmax()), "clase_cpu": int(p[k].argmax()),
                        "margen_csv": float(orden[-1] - orden[-2]), "p_csv": q[k].tolist(), "p_cpu": p[k].tolist()})
    if cambios and exigir_misma_clase:
        raise ValueError(f"{len(cambios)} imágenes cambian de clase predicha en CPU frente a JO-6: {[c['id'] for c in cambios]}")
    return {"n": int(len(p)), "atol": float(atol), "max_dif_probabilidad": float(dif.max()), "media_dif_probabilidad": float(dif.mean()),
            "n_cambios_de_clase": len(cambios), "cambios_de_clase": cambios, "exigir_misma_clase": bool(exigir_misma_clase)}


# --------------------------------------------------------------------------- validación
def validar(cfg: dict) -> None:
    """Falla ANTES de cargar nada si la config no es la de esta etapa."""
    if torch_utils.resolver_device(cfg["device"]).type != "cpu":
        raise ValueError("D1: la interpretabilidad corre en CPU (device: cpu)")
    seeds.validar_entero(cfg["semilla"], "semilla")
    if cfg["mejor_modelo"] not in cfg["modelos"]:
        raise ValueError(f"mejor_modelo {cfg['mejor_modelo']!r} no está en modelos {list(cfg['modelos'])}")
    g = cfg["galeria"]
    for clave in ("aciertos_por_clase", "n_errores", "errores_por_par"):
        seeds.validar_entero(g[clave], f"galeria.{clave}", minimo=1)
    v = cfg["verificacion"]
    if not (float(v["atol_probabilidad"]) > 0 and float(v["rtol_cam"]) > 0):
        raise ValueError("verificacion.atol_probabilidad y verificacion.rtol_cam deben ser > 0")
    for nombre, m in cfg["modelos"].items():
        for clave in ("config", "pesos", "predicciones", "registro_semilla"):
            if not Path(m[clave]).is_file():
                raise FileNotFoundError(f"modelos.{nombre}.{clave}: no existe {m[clave]}")


def validar_salidas(carpeta: Path | str) -> None:
    """Esquema de las salidas de JO-7 (lo llaman la etapa al terminar y las pruebas)."""
    carpeta = Path(carpeta)
    resumen = json.loads((carpeta / "resumen.json").read_text(encoding="utf-8"))
    for clave in ("regla_seleccion", "regla_reescalado", "semilla", "galeria", "mejor_modelo", "modelos", "evidencia", "tiempo_total_s",
                  "device", "cam_vs_grad_cam", "reproduccion_jo6", "pares_elegidos"):
        if clave not in resumen:
            raise ValueError(f"resumen.json sin la clave {clave!r}")
    met = json.loads((carpeta / "metricas_prueba.json").read_text(encoding="utf-8"))
    if set(met["modelos"]) != set(resumen["modelos"]) or met["mejor_modelo"] != resumen["mejor_modelo"]:
        raise ValueError("metricas_prueba.json no corresponde a resumen.json")
    clases = met["orden_clases"]
    for nombre, m in met["modelos"].items():
        for clave in (*referencia.METRICAS_RESUMEN, "por_clase", "matriz_confusion", "matriz_confusion_normalizada"):
            if clave not in m:
                raise ValueError(f"metricas_prueba.json[{nombre}] sin {clave!r}")
        if np.asarray(m["matriz_confusion"]).shape != (len(clases), len(clases)):
            raise ValueError(f"matriz de confusión de {nombre} con forma incorrecta")
    g = pd.read_csv(carpeta / "galeria.csv", dtype=str, keep_default_na=False)
    faltan = set(COLUMNAS_GALERIA) - set(g.columns)
    if faltan:
        raise ValueError(f"galeria.csv sin las columnas {sorted(faltan)}")
    if not set(g["tipo"]) <= set(TIPOS) or not g["id"].is_unique or not g["grupo_duplicado"].is_unique:
        raise ValueError("galeria.csv: tipo desconocido, ids o grupos repetidos")
    prob = g["probabilidad"].astype(float)
    if ((prob < 0) | (prob > 1)).any():
        raise ValueError("galeria.csv: probabilidad fuera de [0, 1]")
    es_acierto = g["tipo"] == "acierto"
    if not ((g["clase"] == g["prediccion"]) == es_acierto).all():
        raise ValueError("galeria.csv: tipo inconsistente con clase y predicción")
    if not (g.loc[es_acierto, "par_confusion"] == "").all() or \
            not (g.loc[~es_acierto, "par_confusion"] == g.loc[~es_acierto, "clase"] + FLECHA + g.loc[~es_acierto, "prediccion"]).all():
        raise ValueError("galeria.csv: par_confusion inconsistente")
    with np.load(carpeta / "mapas.npz", allow_pickle=False) as z:
        if list(z["ids"]) != g["id"].tolist() or list(z["orden_clases"]) != clases:
            raise ValueError("mapas.npz: ids u orden de clases distintos de galeria.csv / metricas_prueba.json")
        for nombre in resumen["modelos"]:
            gc, cm, cl = z[f"{nombre}__grad_cam"], z[f"{nombre}__cam"], z[f"{nombre}__clase"]
            if gc.ndim != 3 or gc.shape != cm.shape or gc.shape[0] != len(g) or cl.shape != (len(g),):
                raise ValueError(f"mapas.npz: formas incorrectas para {nombre}")
            if (gc < 0).any() or not np.isfinite(gc).all() or not np.isfinite(cm).all():
                raise ValueError(f"mapas.npz: Grad-CAM negativo o no finito en {nombre}")
            if f"{nombre}__logits" not in z.files:
                raise ValueError(f"mapas.npz: faltan los logits de {nombre}")


# --------------------------------------------------------------------------- etapa
def _sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _cargar_modelo(nombre: str, m: dict, clases_ref: list[str] | None) -> dict:
    """Config, red, registro de la semilla final y predicciones oficiales; comprueba el SHA-256 de los pesos frente a JO-6."""
    cfg_m = config.load_config(m["config"])
    if cfg_m["familia"] != nombre:
        raise ValueError(f"modelos.{nombre}: la config {m['config']} es de la familia {cfg_m['familia']!r}")
    if cfg_m["entrada"]["max_por_clase"] is not None:
        raise ValueError(f"modelos.{nombre}: entrada.max_por_clase debe ser null (la prueba completa)")
    if clases_ref is not None and list(cfg_m["entrada"]["clases"]) != clases_ref:
        raise ValueError("las dos redes no tienen las mismas clases en el mismo orden")
    registro = json.loads(Path(m["registro_semilla"]).read_text(encoding="utf-8"))
    sha = sha256_archivo(Path(m["pesos"]))
    if registro["modelo_final"]["sha256"] != sha:
        raise ValueError(f"{m['pesos']} (SHA-256 {sha[:12]}…) no es el modelo final de JO-6 ({registro['modelo_final']['sha256'][:12]}…)")
    if registro["hiperparametros"] != cfg_m["hiperparametros"]:
        raise ValueError(f"los hiperparámetros de {m['config']} no son los de la semilla final de JO-6")
    csv = pd.read_csv(m["predicciones"], dtype={"id": str, "clase": str, "prediccion": str})
    return {"cfg": cfg_m, "red": cargar_red(cfg_m, m["pesos"]), "registro": registro, "csv": csv, "sha256_pesos": sha,
            "sha256_predicciones": sha256_archivo(Path(m["predicciones"]))}


def _mejor_por_summary(ruta_summary: str, nombres: list[str]) -> str:
    s = json.loads(Path(ruta_summary).read_text(encoding="utf-8"))
    return max(nombres, key=lambda n: s[n]["metricas"]["f1_macro"]["media"])


def main(cfg: dict) -> int:
    t0 = time.perf_counter()
    validar(cfg)
    nombres = list(cfg["modelos"])
    mejor = cfg["mejor_modelo"]
    if _mejor_por_summary(cfg["summary"], nombres) != mejor:
        raise ValueError(f"D1: mejor_modelo = {mejor!r}, pero la media de F1 macro de prueba en {cfg['summary']} favorece a otro")
    torch.set_grad_enabled(True)
    modelos, clases = {}, None
    for n in nombres:
        modelos[n] = _cargar_modelo(n, cfg["modelos"][n], clases)
        clases = list(modelos[n]["cfg"]["entrada"]["clases"])
    cfg_ref = modelos[mejor]["cfg"]
    ent = cfg_ref["entrada"]
    indice = referencia.leer_indice(ent)
    evidencia = {**referencia.evidencia_particion(ent, indice),
                 "preprocesado": {"tamano": ent["tamano"], "media": ent["media"], "desviacion": ent["desviacion"]}}
    for n, m in modelos.items():
        ev_jo6 = m["registro"]["evidencia"]
        if (ev_jo6["huella_particion"], ev_jo6["preprocesado"]) != (evidencia["huella_particion"], evidencia["preprocesado"]):
            raise ValueError(f"la partición o el preprocesado de {n} en JO-6 no son los actuales")
        evidencia[n] = {"sha256_pesos": m["sha256_pesos"], "sha256_predicciones": m["sha256_predicciones"], "huella_jo6": ev_jo6["huella"]}

    # Prueba completa (solo para predecir; nada se ajusta). Sus ids deben ser EXACTAMENTE los del CSV de cada red.
    t_carga = time.perf_counter()
    prueba = semillas.cargar_prueba(cfg_ref)
    ids_prueba = list(prueba.ids)
    if set(ids_prueba) != set(indice.loc[indice["split"] == ent["splits"]["prueba"], "id"]):
        raise ValueError("las imágenes cargadas no son exactamente el split prueba del índice")
    t_carga = time.perf_counter() - t_carga
    cols_p = [f"p_{c}" for c in clases]
    reproduccion, metricas_por_red, t_pred = {}, {}, {}
    for n, m in modelos.items():
        csv = m["csv"].set_index("id")
        if set(csv.index) != set(ids_prueba) or csv.index.has_duplicates:
            raise ValueError(f"los ids del CSV de {n} no son los del split prueba")
        t = time.perf_counter()
        prob = probabilidades(m["red"], prueba.imagenes, m["cfg"])
        t_pred[n] = time.perf_counter() - t
        v = cfg["verificacion"]
        reproduccion[n] = verificar_reproduccion(prob, csv.loc[ids_prueba, cols_p].to_numpy(), ids_prueba,
                                                 float(v["atol_probabilidad"]), bool(v["exigir_misma_clase"]))
        for cambio in reproduccion[n]["cambios_de_clase"]:
            cambio["clase_csv"], cambio["clase_cpu"] = clases[cambio["clase_csv"]], clases[cambio["clase_cpu"]]
        # Métricas desde las predicciones OFICIALES; deben coincidir con las que JO-6 guardó para la semilla final.
        y = csv["clase"].map(clases.index).to_numpy()
        pred = csv["prediccion"].map(clases.index).to_numpy()
        if not np.array_equal(pred, csv[cols_p].to_numpy().argmax(axis=1)):
            raise ValueError(f"en el CSV de {n} la columna prediccion no es el argmax de las probabilidades")
        metricas_por_red[n] = {"n_prueba": int(len(y)), **metricas(y, pred, clases)}
        jo6 = m["registro"]["metricas_prueba"]
        if jo6["matriz_confusion"] != metricas_por_red[n]["matriz_confusion"] or abs(jo6["f1_macro"] - metricas_por_red[n]["f1_macro"]) > 1e-9:
            raise ValueError(f"las métricas de {n} desde el CSV no coinciden con las de JO-6 ({m['cfg']['familia']}_seed*.json)")

    # Galerías del mejor modelo (D3).
    tabla = modelos[mejor]["csv"].merge(indice[["id", "grupo_duplicado", "split", "archivo"]], on="id", how="left", validate="one_to_one")
    tabla["split"] = tabla["split"].replace({ent["splits"]["prueba"]: "prueba"})
    g = cfg["galeria"]
    galeria = seleccionar_galeria(tabla, clases, np.array(metricas_por_red[mejor]["matriz_confusion"]), int(cfg["semilla"]),
                                  int(g["aciertos_por_clase"]), int(g["n_errores"]), int(g["errores_por_par"]))
    galeria["archivo"] = galeria["id"].map(tabla.set_index("id")["archivo"])
    for n, m in modelos.items():
        csv = m["csv"].set_index("id")
        galeria[f"prediccion_{n}"] = csv.loc[galeria["id"], "prediccion"].to_numpy()
        galeria[f"probabilidad_{n}"] = [float(csv.loc[i, f"p_{csv.loc[i, 'prediccion']}"]) for i in galeria["id"]]

    # Grad-CAM y CAM en float64 (D2, D4): 20 imágenes × 2 redes × todas las clases para la comparación; se guarda la predicha.
    t = time.perf_counter()
    posicion = {i: k for k, i in enumerate(ids_prueba)}
    x_gal = prueba.imagenes[[posicion[i] for i in galeria["id"]]]
    arrays: dict[str, np.ndarray] = {"ids": galeria["id"].to_numpy(dtype=str), "orden_clases": np.array(clases, dtype=str)}
    comparacion = {}
    for n, m in modelos.items():
        red = m["red"].double().eval()
        W = red.pesos_cabeza()[0].detach().numpy()
        clase_pred = galeria[f"prediccion_{n}"].map(clases.index).to_numpy()
        gcs, cams, logits, difs, grads_const = [], [], [], [], []
        for k in range(len(galeria)):
            r = grad_cam_por_clase(red, preparar(x_gal[k:k + 1], m["cfg"]).double(), range(len(clases)))
            hw = r["mapas"].shape[1] * r["mapas"].shape[2]
            for c in range(len(clases)):
                cm = cam(r["mapas"], W, c)
                escala = max(float(np.abs(cm).max()), 1e-300)
                difs.append(float(np.abs(hw * r["por_clase"][c]["grad_cam"] - np.maximum(cm, 0.0)).max() / escala))
                grads_const.append(float(np.abs(r["por_clase"][c]["gradiente"] - (W[c] / hw)[:, None, None]).max()))
            c = int(clase_pred[k])
            gcs.append(r["por_clase"][c]["grad_cam"])
            cams.append(cam(r["mapas"], W, c))
            logits.append(r["logits"])
        arrays[f"{n}__grad_cam"], arrays[f"{n}__cam"] = np.stack(gcs), np.stack(cams)
        arrays[f"{n}__clase"], arrays[f"{n}__logits"] = clase_pred.astype(np.int64), np.stack(logits)
        comparacion[n] = {"max_dif_relativa": max(difs), "max_dif_gradiente_vs_w_sobre_hw": max(grads_const),
                          "n_comparaciones": len(difs), "rejilla": list(arrays[f"{n}__grad_cam"].shape[1:]),
                          "capa": "salida de mapas() (tensor al que se aplica el GAP)",
                          "regla": "max |H·W·Grad-CAM_c − ReLU(CAM_c)| / max|CAM_c| sobre imágenes y clases (float64)"}
        if comparacion[n]["max_dif_relativa"] > float(cfg["verificacion"]["rtol_cam"]):
            raise ValueError(f"CAM ≢ Grad-CAM en {n}: diferencia relativa {comparacion[n]['max_dif_relativa']:.3g}")
        m["red"].float()
    t_mapas = time.perf_counter() - t

    carpeta = Path(cfg["salida"]["carpeta"])
    carpeta.mkdir(parents=True, exist_ok=True)
    results.save_json(carpeta / "metricas_prueba.json", {
        "mejor_modelo": mejor, "criterio_mejor": cfg["criterio_mejor"], "orden_clases": clases,
        "fuente": "predicciones oficiales de JO-6 (semilla final), <modelo>_predicciones_prueba.csv", "modelos": metricas_por_red})
    galeria.to_csv(carpeta / "galeria.csv", index=False, float_format="%.8g")
    np.savez_compressed(carpeta / "mapas.npz", **arrays)
    pares = pares_confusion(np.array(metricas_por_red[mejor]["matriz_confusion"]), clases)
    elegidos = galeria[galeria["tipo"] == "error"]["par_confusion"].value_counts()
    resumen = {
        "tarea": "JO-7", "modelos": nombres, "mejor_modelo": mejor, "criterio_mejor": cfg["criterio_mejor"],
        "semilla": int(cfg["semilla"]), "galeria": dict(g), "regla_seleccion": REGLA_SELECCION, "regla_reescalado": REGLA_REESCALADO,
        "metodo": "Grad-CAM sobre la salida de mapas() respecto al logit (antes del softmax) de la clase predicha oficial de JO-6, "
                  "con ReLU final; CAM = Σ_k W[c,k]·A_k con cabeza.weight, sin sesgo. " + NOTA_CITA,
        "pares_confusion_mejor": pares,
        "pares_elegidos": [{"par": p["par"], "n_matriz": p["n"], "rango": p["rango"], "n_en_galeria": int(elegidos.get(p["par"], 0))}
                           for p in pares if p["par"] in elegidos.index],
        "cam_vs_grad_cam": comparacion, "reproduccion_jo6": reproduccion,
        "evidencia": {**evidencia, "sha256_config": _sha256_texto(json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str))},
        "device": "cpu", "dtype_mapas": "float64", "dtype_prediccion": "float32",
        "tiempo": {"carga_prueba_s": t_carga, "prediccion_s": t_pred, "mapas_s": t_mapas},
        "tiempo_total_s": time.perf_counter() - t0,
        "nota": "Sin métrica cuantitativa de «mira al conductor» (D5): no hay anotación de su ubicación. Las explicaciones de los "
                "errores las escribe José (blog).",
    }
    results.save_json(carpeta / "resumen.json", resumen)
    validar_salidas(carpeta)
    _imprimir(resumen, metricas_por_red, carpeta)
    return 0


def _imprimir(resumen: dict, met: dict, carpeta: Path) -> None:
    for n in resumen["modelos"]:
        m, r, c = met[n], resumen["reproduccion_jo6"][n], resumen["cam_vs_grad_cam"][n]
        print(f"  {n}: exactitud {m['exactitud']:.4f} · F1 macro {m['f1_macro']:.4f} · reproducción JO-6 máx |Δp| "
              f"{r['max_dif_probabilidad']:.2e}, {r['n_cambios_de_clase']} cambios de clase · CAM vs Grad-CAM {c['max_dif_relativa']:.2e}")
        for cambio in r["cambios_de_clase"]:
            print(f"    AVISO casi empate {cambio['id']}: JO-6 {cambio['clase_csv']} (margen {cambio['margen_csv']:.4f}) → CPU {cambio['clase_cpu']}")
    print(f"  pares elegidos: {[(p['par'], p['n_en_galeria']) for p in resumen['pares_elegidos']]}")
    print(f"  {carpeta.as_posix()} · {resumen['tiempo_total_s']:.1f} s en CPU")
