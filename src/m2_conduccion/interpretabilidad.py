"""M2 — evaluación en prueba, galerías y Grad-CAM de los modelos finales (JO-7; docs/spec/partes/jose.md §3.4, D1-D6; §3.0;
Anexo M2, tareas 6 y 7). ``python run.py m2 --config configs/m2/interpretabilidad.yaml``: sin reentrenar, en CPU; los modelos NO
dibujan (las figuras salen de ``src/viz/figs_m2.py``).

Ecuación central (D2, D4). A = salida de ``mapas()`` (el tensor al que la red aplica el GAP), y_c = LOGIT de la clase c:
    Grad-CAM_c = ReLU( Σ_k α_{c,k} A_k ),  α_{c,k} = (1/(H·W)) Σ_{i,j} ∂y_c/∂A_k(i,j)     (Selvaraju et al., TODO(cita))
    CAM_c = Σ_k W[c,k] A_k  (W = cabeza.weight, sin sesgo)
Con cabeza GAP + lineal, ∂y_c/∂A_k(i,j) = W[c,k]/(H·W) ⇒ H·W·Grad-CAM_c = ReLU(CAM_c) (se mide en ``_mapas_y_comparacion``).
Las reglas de selección, de reescalado y de verificación están en las constantes ``REGLA_*`` (también van a ``resumen.json``).

Fuga: no se entrena ni se ajusta nada; la única elección con prueba es la de D1 (qué modelo mostrar). Se exige que los ids sean
exactamente el split prueba, que la partición y el preprocesado sean los de JO-6 y que los pesos sean los suyos (SHA-256).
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
PISO_ESCALA = 1e-300   # guarda numérica (no es un parámetro): evita dividir por 0 si un CAM es todo cero
REGLA_SELECCION = (
    "D3. Solo split prueba; a lo sumo una imagen por grupo_duplicado en toda la galería; filas ordenadas por id y sorteo con "
    "seeds.make_rng(semilla, 0). Aciertos: por clase (orden del entrenamiento), permutación al azar de verdadera = predicha = c y "
    "las primeras aciertos_por_clase con grupo no usado. Errores: pares (verdadera → predicha) fuera de la diagonal con n > 0, "
    "por n descendente (empate: índice de la verdadera y luego de la predicha); primera pasada hasta errores_por_par por par "
    "hasta n_errores; si no alcanza, segunda pasada sin tope por par; si aún no alcanza, error (nunca se completa a mano).")
REGLA_REESCALADO = (
    "Para pintar (como app/lib/clasificar.ts): ReLU, M = mapa / max(mapa) en [0, 1] (todo cero si max <= 0 o no es finito) y "
    "remuestreo bilineal al tamaño de entrada con align_corners=False (centros de píxel). Los mapas de mapas.npz están SIN "
    "interpolar, a la resolución de la rejilla de la última convolución.")
REGLA_VERIFICACION = (
    "Las probabilidades recalculadas en CPU (float32) deben estar a <= atol_probabilidad de las de JO-6 (GPU, AMP fp16); con esa "
    "tolerancia la clase solo puede cambiar en un casi empate (margen <= 2·atol). exigir_misma_clase: true → cualquier cambio es "
    "error; false → cada cambio se lista en resumen.json. Métricas y clase de Grad-CAM: SIEMPRE las del CSV oficial de JO-6.")
NOTA_CITA = "Grad-CAM: Selvaraju et al., TODO(cita) (se verifica en JO-9/JO-11)."


# --------------------------------------------------------------------------- métricas (desde la matriz de confusión)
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
    F1_c = 2·P_c·R_c/(P_c + R_c); macro = media simple; 0/0 = 0. Normalizada por fila: C[i,j]/Σ_j C[i,j] (cada fila suma 1, salvo
    una clase sin muestras verdaderas, cuya fila es 0/0 = 0 y suma 0). Mismas claves que ``referencia.metricas`` (JO-4/JO-6)."""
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


# --------------------------------------------------------------------------- galerías (D3)
def pares_confusion(matriz: np.ndarray, clases: list[str]) -> list[dict]:
    """Pares (verdadera → predicha) fuera de la diagonal con n > 0, por n descendente; empate por (índice verdadera, índice predicha)."""
    m = np.asarray(matriz)
    pares = [(int(m[i, j]), i, j) for i in range(len(clases)) for j in range(len(clases)) if i != j and m[i, j] > 0]
    pares.sort(key=lambda t: (-t[0], t[1], t[2]))
    return [{"rango": r + 1, "verdadera": clases[i], "predicha": clases[j], "n": n, "par": f"{clases[i]}{FLECHA}{clases[j]}"}
            for r, (n, i, j) in enumerate(pares)]


def seleccionar_galeria(tabla: pd.DataFrame, clases: list[str], matriz: np.ndarray, semilla: int, aciertos_por_clase: int,
                        n_errores: int, errores_por_par: int, etiqueta_prueba: str = "prueba") -> pd.DataFrame:
    """Galería reproducible del mejor modelo (regla en ``REGLA_SELECCION``). ``tabla``: id, clase, prediccion, grupo_duplicado,
    split y p_<clase> de las predicciones de prueba; ``etiqueta_prueba`` = valor de ``split`` que marca la prueba en el índice
    (``entrada.splits.prueba``). Devuelve las filas elegidas con ``COLUMNAS_GALERIA``."""
    if (tabla["split"] != etiqueta_prueba).any():
        raise ValueError(f"la galería solo puede salir del split prueba ({etiqueta_prueba!r}); hay filas de otros splits")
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


# --------------------------------------------------------------------------- Grad-CAM y CAM (D2, D4)
def grad_cam_por_clase(red, x: torch.Tensor, clases_idx) -> dict:
    """Grad-CAM de UNA imagen ``x`` (1, 3, H, W) para cada clase de ``clases_idx`` con un solo paso hacia adelante.

    Ecuación: α_{c,k} = (1/(H·W)) Σ_{i,j} ∂y_c/∂A_k(i,j) (y_c = logit, antes del softmax; A = salida de ``mapas()``);
    Grad-CAM_c = ReLU(Σ_k α_{c,k} A_k). El gradiente se toma con autograd a través de ``red.con_mapas`` (la cabeza real de la red),
    en modo evaluación. ``x`` se marca con ``requires_grad`` solo para que el grafo exista aunque la base esté congelada."""
    if x.shape[0] != 1:
        raise ValueError(f"grad_cam espera una sola imagen (lote de tamaño 1); se recibieron {x.shape[0]}")
    red.eval()
    with torch.enable_grad():                       # local: no cambia el estado global de autograd
        logits, a = red.con_mapas(x.detach().clone().requires_grad_(True))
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
    """Grad-CAM de la clase ``clase`` → {grad_cam (H, W), alfa (K), gradiente (K, H, W), mapas (K, H, W), logits (clases)}.

    API simple para pruebas y demo (una clase); la etapa usa ``grad_cam_por_clase`` (todas las clases con un solo paso)."""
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
    if not all(float(v[k]) > 0 for k in ("atol_probabilidad", "atol_metricas", "rtol_cam")):
        raise ValueError("verificacion.atol_probabilidad, verificacion.atol_metricas y verificacion.rtol_cam deben ser > 0")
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


def medias_validacion(cfg: dict) -> dict[str, float]:
    """Media de F1 macro de VALIDACIÓN por modelo (D1, JO-8 D12): las redes sobre sus ``n_semillas`` registros de JO-6 y la
    logística con su F1 de validación para el C elegido. No lee ninguna métrica de prueba."""
    medias = {}
    for nombre in cfg["modelos"]:
        regs = sorted(Path(cfg["carpeta_semillas"]).glob(f"{nombre}_seed*.json"))
        if len(regs) != int(cfg["n_semillas"]):
            raise ValueError(f"{nombre}: se esperaban {cfg['n_semillas']} registros de semillas y hay {len(regs)} en {cfg['carpeta_semillas']}")
        medias[nombre] = float(np.mean([json.loads(r.read_text(encoding="utf-8"))["metricas_validacion"]["f1_macro"] for r in regs]))
    b = json.loads(Path(cfg["busqueda_referencia"]).read_text(encoding="utf-8"))
    medias[cfg["nombre_referencia"]] = float(next(x["f1_macro_validacion"] for x in b["configuraciones"] if x["c"] == b["c_elegido"]))
    return medias


def _cargar_modelos(cfg: dict) -> tuple[dict, list[str]]:
    """Las redes de ``cfg['modelos']`` (D1); comprueba antes que ``mejor_modelo`` es el de mayor media de F1 macro de VALIDACIÓN
    (incluida la logística; JO-8 D12)."""
    nombres = list(cfg["modelos"])
    medias = medias_validacion(cfg)
    if max(medias, key=medias.get) != cfg["mejor_modelo"]:
        raise ValueError(f"D1: mejor_modelo = {cfg['mejor_modelo']!r}, pero la media de F1 macro de VALIDACIÓN favorece a otro: {medias}")
    modelos, clases = {}, None
    for n in nombres:
        modelos[n] = _cargar_modelo(n, cfg["modelos"][n], clases)
        clases = list(modelos[n]["cfg"]["entrada"]["clases"])
    return modelos, clases


def _evidencia(ent: dict, indice: pd.DataFrame, modelos: dict) -> dict:
    """Huella de la partición y preprocesado (deben ser los de JO-6) y SHA-256 de pesos y predicciones de cada red."""
    ev = {**referencia.evidencia_particion(ent, indice),
          "preprocesado": {"tamano": ent["tamano"], "media": ent["media"], "desviacion": ent["desviacion"]}}
    for n, m in modelos.items():
        ev_jo6 = m["registro"]["evidencia"]
        if (ev_jo6["huella_particion"], ev_jo6["preprocesado"]) != (ev["huella_particion"], ev["preprocesado"]):
            raise ValueError(f"la partición o el preprocesado de {n} en JO-6 no son los actuales")
        ev[n] = {"sha256_pesos": m["sha256_pesos"], "sha256_predicciones": m["sha256_predicciones"], "huella_jo6": ev_jo6["huella"]}
    return ev


def _metricas_de_red(nombre: str, m: dict, prueba, clases: list[str], verif: dict) -> tuple[dict, dict, float]:
    """(métricas de prueba desde el CSV oficial, verificación de la reproducción en CPU, segundos de predicción) de UNA red."""
    ids, cols_p = list(prueba.ids), [f"p_{c}" for c in clases]
    csv = m["csv"].set_index("id")
    if set(csv.index) != set(ids) or csv.index.has_duplicates:
        raise ValueError(f"los ids del CSV de {nombre} no son los del split prueba")
    t = time.perf_counter()
    prob = probabilidades(m["red"], prueba.imagenes, m["cfg"])
    segundos = time.perf_counter() - t
    rep = verificar_reproduccion(prob, csv.loc[ids, cols_p].to_numpy(), ids, float(verif["atol_probabilidad"]),
                                 bool(verif["exigir_misma_clase"]))
    for cambio in rep["cambios_de_clase"]:
        cambio["clase_csv"], cambio["clase_cpu"] = clases[cambio["clase_csv"]], clases[cambio["clase_cpu"]]
    y = csv["clase"].map(clases.index).to_numpy()
    pred = csv["prediccion"].map(clases.index).to_numpy()
    if not np.array_equal(pred, csv[cols_p].to_numpy().argmax(axis=1)):
        raise ValueError(f"en el CSV de {nombre} la columna prediccion no es el argmax de las probabilidades")
    met = {"n_prueba": int(len(y)), **metricas(y, pred, clases)}
    jo6 = m["registro"]["metricas_prueba"]
    if jo6["matriz_confusion"] != met["matriz_confusion"] or abs(jo6["f1_macro"] - met["f1_macro"]) > float(verif["atol_metricas"]):
        raise ValueError(f"las métricas de {nombre} desde el CSV no coinciden con las de JO-6 ({m['cfg']['familia']}_seed*.json)")
    return met, rep, segundos


def _armar_galeria(cfg: dict, modelos: dict, indice: pd.DataFrame, clases: list[str], matriz_mejor) -> pd.DataFrame:
    """Galería del mejor modelo (D3) + archivo y, por red, su predicción y probabilidad (para las figuras lado a lado)."""
    ent, g = modelos[cfg["mejor_modelo"]]["cfg"]["entrada"], cfg["galeria"]
    tabla = modelos[cfg["mejor_modelo"]]["csv"].merge(indice[["id", "grupo_duplicado", "split", "archivo"]], on="id", how="left",
                                                      validate="one_to_one")
    galeria = seleccionar_galeria(tabla, clases, np.array(matriz_mejor), int(cfg["semilla"]), int(g["aciertos_por_clase"]),
                                  int(g["n_errores"]), int(g["errores_por_par"]), etiqueta_prueba=ent["splits"]["prueba"])
    galeria["archivo"] = galeria["id"].map(tabla.set_index("id")["archivo"])
    for n, m in modelos.items():
        csv = m["csv"].set_index("id")
        galeria[f"prediccion_{n}"] = csv.loc[galeria["id"], "prediccion"].to_numpy()
        galeria[f"probabilidad_{n}"] = [float(csv.loc[i, f"p_{csv.loc[i, 'prediccion']}"]) for i in galeria["id"]]
    return galeria


def _mapas_y_comparacion(nombre: str, m: dict, x_gal: torch.Tensor, clase_pred: np.ndarray, n_clases: int) -> tuple[dict, dict]:
    """Grad-CAM y CAM de la galería para UNA red, en float64 (D2, D4).

    Para cada imagen y CADA clase c se mide  max |H·W·Grad-CAM_c − ReLU(CAM_c)| / max|CAM_c|  (debe ser ≈ 0) y
    max |∂y_c/∂A − W[c]/(H·W)| (gradiente constante); se guardan solo Grad-CAM, CAM, clase y logits de la clase predicha."""
    red = m["red"].double().eval()
    try:
        W = red.pesos_cabeza()[0].detach().numpy()
        gcs, cams, logits, difs, grads = [], [], [], [], []
        for k in range(len(x_gal)):
            r = grad_cam_por_clase(red, preparar(x_gal[k:k + 1], m["cfg"]).double(), range(n_clases))
            hw = r["mapas"].shape[1] * r["mapas"].shape[2]
            for c in range(n_clases):
                cm = cam(r["mapas"], W, c)
                # H·W·Grad-CAM_c = ReLU(CAM_c): la equivalencia que usa la app.
                difs.append(float(np.abs(hw * r["por_clase"][c]["grad_cam"] - np.maximum(cm, 0.0)).max() / max(float(np.abs(cm).max()), PISO_ESCALA)))
                grads.append(float(np.abs(r["por_clase"][c]["gradiente"] - (W[c] / hw)[:, None, None]).max()))
            c = int(clase_pred[k])
            gcs.append(r["por_clase"][c]["grad_cam"])
            cams.append(cam(r["mapas"], W, c))
            logits.append(r["logits"])
    finally:
        m["red"].float()
    arrays = {f"{nombre}__grad_cam": np.stack(gcs), f"{nombre}__cam": np.stack(cams), f"{nombre}__clase": clase_pred.astype(np.int64),
              f"{nombre}__logits": np.stack(logits)}
    comparacion = {"max_dif_relativa": max(difs), "max_dif_gradiente_vs_w_sobre_hw": max(grads), "n_comparaciones": len(difs),
                   "rejilla": list(arrays[f"{nombre}__grad_cam"].shape[1:]), "capa": "salida de mapas() (tensor al que se aplica el GAP)",
                   "regla": "max |H·W·Grad-CAM_c − ReLU(CAM_c)| / max|CAM_c| sobre imágenes y clases (float64)"}
    return arrays, comparacion


def _escribir_salidas(cfg: dict, carpeta: Path, clases: list[str], metricas_por_red: dict, galeria: pd.DataFrame, arrays: dict,
                      resumen: dict) -> None:
    """metricas_prueba.json, galeria.csv, mapas.npz (sin pickle) y resumen.json; luego valida el esquema."""
    carpeta.mkdir(parents=True, exist_ok=True)
    results.save_json(carpeta / "metricas_prueba.json", {
        "mejor_modelo": cfg["mejor_modelo"], "criterio_mejor": cfg["criterio_mejor"], "orden_clases": clases,
        "fuente": "predicciones oficiales de JO-6 (semilla final), <modelo>_predicciones_prueba.csv", "modelos": metricas_por_red})
    galeria.to_csv(carpeta / "galeria.csv", index=False, float_format="%.8g")
    np.savez_compressed(carpeta / "mapas.npz", ids=galeria["id"].to_numpy(dtype=str), orden_clases=np.array(clases, dtype=str), **arrays)
    results.save_json(carpeta / "resumen.json", resumen)
    validar_salidas(carpeta)


def _resumen(cfg: dict, clases: list[str], matriz_mejor, galeria: pd.DataFrame, comparacion: dict, reproduccion: dict,
             evidencia: dict, tiempos: dict, t0: float) -> dict:
    pares = pares_confusion(np.array(matriz_mejor), clases)
    elegidos = galeria[galeria["tipo"] == "error"]["par_confusion"].value_counts()
    return {
        "tarea": "JO-7", "modelos": list(cfg["modelos"]), "mejor_modelo": cfg["mejor_modelo"], "criterio_mejor": cfg["criterio_mejor"],
        "medias_validacion_f1_macro": medias_validacion(cfg), "semilla": int(cfg["semilla"]), "galeria": dict(cfg["galeria"]), "regla_seleccion": REGLA_SELECCION,
        "regla_reescalado": REGLA_REESCALADO, "regla_verificacion": REGLA_VERIFICACION,
        "metodo": "Grad-CAM sobre la salida de mapas() respecto al logit (antes del softmax) de la clase predicha oficial de JO-6, "
                  "con ReLU final; CAM = Σ_k W[c,k]·A_k con cabeza.weight, sin sesgo. " + NOTA_CITA,
        "pares_confusion_mejor": pares,
        "pares_elegidos": [{"par": p["par"], "n_matriz": p["n"], "rango": p["rango"], "n_en_galeria": int(elegidos.get(p["par"], 0))}
                           for p in pares if p["par"] in elegidos.index],
        "cam_vs_grad_cam": comparacion, "reproduccion_jo6": reproduccion,
        "evidencia": {**evidencia, "sha256_config": _sha256_texto(json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str))},
        "device": "cpu", "dtype_mapas": "float64", "dtype_prediccion": "float32",
        "tiempo": tiempos, "tiempo_total_s": time.perf_counter() - t0,
        "nota": "Sin métrica cuantitativa de «mira al conductor» (D5): no hay anotación de su ubicación. Las explicaciones de los "
                "errores las escribe José (blog).",
    }


def main(cfg: dict) -> int:
    """Validar → cargar redes (D1) → métricas y verificación contra JO-6 → galería (D3) → Grad-CAM y CAM (D2, D4) → escribir."""
    t0 = time.perf_counter()
    validar(cfg)
    modelos, clases = _cargar_modelos(cfg)
    ent = modelos[cfg["mejor_modelo"]]["cfg"]["entrada"]
    indice = referencia.leer_indice(ent)
    evidencia = _evidencia(ent, indice, modelos)

    t = time.perf_counter()
    prueba = semillas.cargar_prueba(modelos[cfg["mejor_modelo"]]["cfg"])      # solo para predecir; nada se ajusta
    if set(prueba.ids) != set(indice.loc[indice["split"] == ent["splits"]["prueba"], "id"]):
        raise ValueError("las imágenes cargadas no son exactamente el split prueba del índice")
    tiempos = {"carga_prueba_s": time.perf_counter() - t, "prediccion_s": {}}

    metricas_por_red, reproduccion = {}, {}
    for n, m in modelos.items():
        metricas_por_red[n], reproduccion[n], tiempos["prediccion_s"][n] = _metricas_de_red(n, m, prueba, clases, cfg["verificacion"])
    matriz_mejor = metricas_por_red[cfg["mejor_modelo"]]["matriz_confusion"]
    galeria = _armar_galeria(cfg, modelos, indice, clases, matriz_mejor)

    t = time.perf_counter()
    posicion = {i: k for k, i in enumerate(prueba.ids)}
    x_gal = prueba.imagenes[[posicion[i] for i in galeria["id"]]]
    arrays, comparacion = {}, {}
    for n, m in modelos.items():
        clase_pred = galeria[f"prediccion_{n}"].map(clases.index).to_numpy()
        a, comparacion[n] = _mapas_y_comparacion(n, m, x_gal, clase_pred, len(clases))
        arrays.update(a)
        if comparacion[n]["max_dif_relativa"] > float(cfg["verificacion"]["rtol_cam"]):
            raise ValueError(f"CAM ≢ Grad-CAM en {n}: diferencia relativa {comparacion[n]['max_dif_relativa']:.3g}")
    tiempos["mapas_s"] = time.perf_counter() - t

    resumen = _resumen(cfg, clases, matriz_mejor, galeria, comparacion, reproduccion, evidencia, tiempos, t0)
    carpeta = Path(cfg["salida"]["carpeta"])
    _escribir_salidas(cfg, carpeta, clases, metricas_por_red, galeria, arrays, resumen)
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
