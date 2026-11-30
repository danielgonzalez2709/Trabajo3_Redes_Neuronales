"""M2 — 30 semillas de la CNN propia y del ajuste fino de ResNet-18 (JO-6; docs/spec/partes/jose.md §3.3, D11-D16; Anexo M2,
tarea 6 y «Regla de comparación justa»).

Uso: ``.venv/Scripts/python run.py m2 --config configs/m2/semillas_cnn_propia.yaml`` (o ``semillas_ajuste_fino.yaml``);
``experimento.main`` despacha aquí con ``etapa: semillas``. Los hiperparámetros NO se buscan: vienen del bloque
``hiperparametros`` de la config de búsqueda (la de semillas ``hereda`` de ella; ``hiperparametros_desde: config``).

Formulación (por corrida k = run_id = 0…n_corridas-1; semilla efectiva s_k = base_seed + k, ``src/comun/seeds.py``):
  1. ``fijar_semillas(s_k)`` → red nueva con los hiperparámetros elegidos → ``entrenamiento.entrenar`` SOLO con train, con la
     validación únicamente para la parada temprana (se restaura la época con mayor F1 macro de validación);
  2. UNA evaluación en prueba con esa red: p = softmax(logits), ŷ = argmax p; ``referencia.metricas`` (la misma función que la
     logística: exactitud, F1/precisión/sensibilidad macro, por clase y matriz de confusión; así la comparación es justa, §6);
  3. se escribe ``<salida.carpeta>/semillas/<modelo>_seed<k>.json`` (k = run_id; la semilla efectiva va dentro del JSON).

Resumen (D13): para cada métrica sobre las n corridas, media, desviación MUESTRAL (ddof = 1; las corridas son una muestra de la
distribución del resultado sobre semillas, y es la convención de ``m3_recomendacion.metricas``; con n = 1 queda ``None``, no 0),
mejor = máximo y peor = mínimo (todas las métricas son «mayor es mejor»). Se construye SIEMPRE desde los JSON por semilla.

Dónde podría colarse una fuga: los pesos y la época elegida dependen solo de train y validación (``cargar_imagenes`` no abre la
prueba; las imágenes de prueba se cargan aparte, con ``cargar_prueba``, y solo entran a ``predecir``). La prueba se evalúa una vez
por corrida y NUNCA se usa para elegir semilla, época ni modelo final: el modelo final es el ``run_id_final`` (D14), fijado en la
config antes de ver resultados.

Reanudación (D16): una semilla se salta si su JSON existe con la misma ``huella`` (config de la red y del entrenamiento,
hiperparámetros, aumentos, preprocesamiento, dispositivo, huellas de partición, índice, imágenes y pesos base), la misma semilla
y el mismo run_id. Para el ``run_id_final`` además deben existir sus pesos con el SHA-256 anotado, las curvas, la arquitectura y
las predicciones; si no, solo esa corrida se reentrena. El JSON se escribe AL FINAL de cada corrida (es su marca de «terminada»).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.comun import results, seeds, torch_utils
from src.m2_conduccion import aumentos, busqueda, entrenamiento, redes, referencia
from src.m2_conduccion.datos import sha256_archivo

REGLA_MODELO_FINAL = "fijada antes de ver resultados (run_id_final de la config); nunca se elige por prueba"
METRICAS = referencia.METRICAS_RESUMEN
METRICAS_CLASE = ("precision", "sensibilidad", "f1")
ESQUEMA_HUELLA = 1


# --------------------------------------------------------------------------- validación (antes de cargar nada)
def validar(cfg: dict) -> dict:
    """Falla ANTES de cargar y entrenar. Devuelve ``{base_seed, n_corridas, run_id_final}`` ya validados."""
    familia = cfg.get("familia")
    if familia not in busqueda.ESPACIOS:
        raise ValueError(f"familia {familia!r} desconocida; opciones: {sorted(busqueda.ESPACIOS)}")
    s = cfg["semillas"]
    base = seeds.validar_entero(s["base_seed"], "semillas.base_seed")
    n = seeds.validar_entero(s["n_corridas"], "semillas.n_corridas", minimo=1)
    final = seeds.validar_entero(s["run_id_final"], "semillas.run_id_final")
    if final >= n:
        raise ValueError(f"semillas.run_id_final ({final}) debe estar entre 0 y n_corridas - 1 ({n - 1})")
    if cfg.get("hiperparametros_desde") != "config":
        raise ValueError(f"hiperparametros_desde debe ser 'config' (D11); se recibió {cfg.get('hiperparametros_desde')!r}")
    hp = cfg.get("hiperparametros")
    if not isinstance(hp, dict):
        raise ValueError("falta el bloque `hiperparametros` (lo escribe la búsqueda en la config de la que se hereda)")
    faltan, sobran = set(busqueda.ESPACIOS[familia]) - set(hp), set(hp) - set(busqueda.ESPACIOS[familia])
    if faltan or sobran:
        raise ValueError(f"hiperparametros de {familia} debe tener exactamente {list(busqueda.ESPACIOS[familia])}; faltan {sorted(faltan)}, sobran {sorted(sobran)}")
    for clave in ("carpeta", "summary", "modelo", "modelo_clave"):
        if clave not in cfg["salida"]:
            raise ValueError(f"salida.{clave} es obligatorio")
    leer_busqueda(cfg)
    return {"base_seed": base, "n_corridas": n, "run_id_final": final}


def leer_busqueda(cfg: dict, raiz: Path | str = ".") -> dict:
    """Presupuesto y tiempo de la búsqueda LEÍDOS de los archivos (no a mano): ``busqueda_previa.hpo`` (clave de la familia) más cada
    ronda anterior (D10: la CNN suma 15 de la ronda 1 y 15 de la 2). → ``{n_configuraciones, tiempo_s, desglose}``."""
    familia, bp = cfg["familia"], cfg["busqueda_previa"]
    origenes = [(bp["hpo"], familia), *[(r["archivo"], r["clave"]) for r in bp.get("rondas_anteriores") or []]]
    desglose = []
    for archivo, clave in origenes:
        ruta = Path(raiz) / archivo
        if not ruta.is_file():
            raise FileNotFoundError(f"busqueda_previa: {ruta} no existe")
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if not isinstance(datos.get(clave), dict):
            raise ValueError(f"busqueda_previa: {ruta} no tiene la familia {clave!r}")
        e = datos[clave]
        desglose.append({"archivo": Path(archivo).as_posix(), "clave": clave, "n_configuraciones": int(e["n_configuraciones_busqueda"]),
                         "tiempo_s": float(e["tiempo_total_s"])})
    return {"n_configuraciones": sum(d["n_configuraciones"] for d in desglose), "tiempo_s": sum(d["tiempo_s"] for d in desglose),
            "desglose": desglose}


# --------------------------------------------------------------------------- huella (D16)
def _hash_json(objeto) -> str:
    return hashlib.sha256(json.dumps(objeto, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def huellas(cfg: dict, ev: dict, dispositivo: torch.device) -> dict:
    """``huella_hiperparametros`` y ``huella`` (todo lo que cambiaría el resultado salvo la semilla, que se compara aparte).
    No incluye rutas: la misma configuración en otra carpeta da la misma huella."""
    ent = cfg["entrada"]
    comun = {"esquema": ESQUEMA_HUELLA, "familia": cfg["familia"], "hiperparametros": cfg["hiperparametros"],
             "entrenamiento": cfg["entrenamiento"], "aumentos": cfg["aumentos"], "clases": list(ent["clases"]), "splits": ent["splits"],
             "preprocesado": ev["preprocesado"], "max_por_clase": ent["max_por_clase"],
             "amp": entrenamiento.amp_activo(cfg, dispositivo), "device": dispositivo.type,
             "evidencia": {k: ev.get(k) for k in ("huella_particion", "sha256_indice", "sha256_imagenes_train_validacion", "sha256_pesos")}}
    return {"huella_hiperparametros": _hash_json(cfg["hiperparametros"]), "huella": _hash_json(comun)}


# --------------------------------------------------------------------------- prueba (solo evaluar) y predicción
def cargar_prueba(cfg: dict) -> entrenamiento.Particion:
    """Imágenes y etiquetas de PRUEBA (uint8). Solo se usan en ``predecir``; el submuestreo de la demo (``max_por_clase``) usa su
    propio flujo aleatorio (``make_rng(base_seed, 1)``) para no alterar el de train/validación."""
    ent = cfg["entrada"]
    indice = referencia.leer_indice(ent)
    rng = seeds.make_rng(cfg["semillas"]["base_seed"], 1)
    return entrenamiento._cargar_split(cfg, indice, "prueba", rng)


def predecir(red: torch.nn.Module, x_uint8: torch.Tensor, cfg: dict, dispositivo: torch.device) -> np.ndarray:
    """p = softmax(logits) (N, K, float64) SIN aumento y en modo evaluación; mismo preprocesamiento que ``entrenamiento.evaluar``."""
    ent, lote = cfg["entrada"], int(cfg["entrenamiento"]["lote_evaluacion"])
    amp = entrenamiento.amp_activo(cfg, dispositivo)
    red.to(dispositivo).eval()
    salidas = []
    with torch.no_grad():
        for ini in range(0, len(x_uint8), lote):
            x = aumentos.preparar_lote(x_uint8[ini:ini + lote].to(dispositivo), ent["media"], ent["desviacion"], None)
            with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
                logits = red(x)
            salidas.append(torch.softmax(logits.float(), dim=1).cpu())
    return torch.cat(salidas).numpy().astype(np.float64)


# --------------------------------------------------------------------------- escritura
def ruta_semilla(cfg: dict, run_id: int) -> Path:
    return Path(cfg["salida"]["carpeta"]) / "semillas" / f"{cfg['familia']}_seed{run_id}.json"


def _rutas_final(cfg: dict) -> dict:
    carpeta, f = Path(cfg["salida"]["carpeta"]), cfg["familia"]
    return {"modelo": Path(cfg["salida"]["modelo"]), "curvas": carpeta / "curvas" / f"{f}.json",
            "arquitectura": carpeta / "arquitectura" / f"{f}.json", "predicciones": carpeta / "semillas" / f"{f}_predicciones_prueba.csv"}


def _guardar_pesos(ruta: Path, estado: dict) -> str:
    """``state_dict`` (CPU) escrito de forma atómica; devuelve su SHA-256."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + ".tmp")
    torch.save(estado, temporal)
    os.replace(temporal, ruta)
    return sha256_archivo(ruta)


def _guardar_reemplazando_busqueda(ruta: Path, objeto: dict) -> None:
    """Escribe ``objeto`` en ``ruta``; si ahí hay un archivo de la BÚSQUEDA (sin ``run_id``), lo conserva como ``<nombre>_busqueda.json``."""
    if ruta.is_file():
        previo = json.loads(ruta.read_text(encoding="utf-8"))
        respaldo = ruta.with_name(ruta.stem + "_busqueda.json")
        if isinstance(previo, dict) and "run_id" not in previo and not respaldo.exists():
            results.save_json(respaldo, previo)
    results.save_json(ruta, objeto)


def _escribir_predicciones(ruta: Path, ids: list[str], y: np.ndarray, prob: np.ndarray, clases: list[str]) -> None:
    """Mismo formato que ``referencia/predicciones_prueba.csv``: id, clase, prediccion, p_<clase>…; ordenado por id."""
    orden = np.argsort(np.array(ids), kind="stable")
    tabla = pd.DataFrame({"id": np.array(ids)[orden], "clase": [clases[i] for i in y[orden]],
                          "prediccion": [clases[i] for i in prob[orden].argmax(axis=1)]})
    for k, c in enumerate(clases):
        tabla[f"p_{c}"] = prob[orden, k]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(ruta, index=False, float_format="%.8g")


# --------------------------------------------------------------------------- reanudación (D16)
def vigente(cfg: dict, run_id: int, semilla: int, huella: str, es_final: bool) -> bool:
    """¿El JSON de la corrida existe y corresponde a esta huella, semilla y run_id (y, si es la final, a sus pesos y derivados)?"""
    ruta = ruta_semilla(cfg, run_id)
    if not ruta.is_file():
        return False
    try:
        previo = json.loads(ruta.read_text(encoding="utf-8"))
    except ValueError:
        return False
    if (previo.get("huella"), previo.get("semilla"), previo.get("run_id")) != (huella, semilla, run_id):
        return False
    if not es_final:
        return True
    rutas = _rutas_final(cfg)
    final = previo.get("modelo_final")
    if not final or not all(r.is_file() for r in rutas.values()):
        return False
    return sha256_archivo(rutas["modelo"]) == final.get("sha256")


# --------------------------------------------------------------------------- una corrida
def correr_una(cfg: dict, imagenes, cargar_prueba_fn, run_id: int, dispositivo: torch.device, ev: dict, h: dict, es_final: bool) -> dict:
    """Entrena con train (validación solo para parar), evalúa UNA vez en prueba y escribe todo lo de la corrida; el JSON va al final."""
    hp, clases = cfg["hiperparametros"], list(cfg["entrada"]["clases"])
    semilla = seeds.validar_entero(cfg["semillas"]["base_seed"], "semillas.base_seed") + run_id
    t0 = time.perf_counter()
    seeds.fijar_semillas(semilla)
    red = redes.construir_red(cfg, hp, len(clases))
    r = entrenamiento.entrenar(red, imagenes, hp, cfg, dispositivo, restaurar_mejor=True)
    estado, curvas = r.pop("estado_mejor"), r.pop("curvas")
    prueba = cargar_prueba_fn()
    prob = predecir(red, prueba.imagenes, cfg, dispositivo)
    y = prueba.etiquetas.numpy()
    m = {"n_prueba": int(len(y)), **referencia.metricas(y, prob.argmax(axis=1), clases)}
    registro = {
        "modelo": cfg["familia"], "familia": cfg["familia"], "run_id": run_id, "semilla": semilla,
        "huella": h["huella"], "hiperparametros": hp,
        "metricas_prueba": m,
        "metricas_validacion": {"f1_macro": r["f1_macro_validacion"], "exactitud": r["exactitud_validacion"],
                                "perdida": curvas["perdida_val"][r["epoca_parada"] - 1]},
        "epoca_parada": r["epoca_parada"], "epocas_corridas": r["epocas_corridas"],
        "device": dispositivo.type,
        "dispositivo": torch.cuda.get_device_name(dispositivo) if dispositivo.type == "cuda" else "cpu",
        "tiempo_entrenamiento_s": r["tiempo_s"], "tiempo_por_epoca_s": r["tiempo_por_epoca_s"],
        "memoria_max_cuda_mb": r["memoria_max_cuda_mb"],
        "n_parametros": red.n_parametros(),
        "evidencia": {**ev, **h},
    }
    if es_final:
        rutas, lado = _rutas_final(cfg), int(cfg["entrada"]["tamano"])
        sha = _guardar_pesos(rutas["modelo"], estado)
        _guardar_reemplazando_busqueda(rutas["curvas"], {**curvas, "run_id": run_id, "semilla": semilla, "hiperparametros": hp})
        _guardar_reemplazando_busqueda(rutas["arquitectura"], {**red.describir((3, lado, lado)), "familia": cfg["familia"], "run_id": run_id,
                                                              "semilla": semilla, "hiperparametros": hp})
        _escribir_predicciones(rutas["predicciones"], prueba.ids, y, prob, clases)
        registro["modelo_final"] = {"archivo": rutas["modelo"].as_posix(), "sha256": sha, "regla": REGLA_MODELO_FINAL}
    registro["tiempo_s"] = time.perf_counter() - t0
    results.save_json(ruta_semilla(cfg, run_id), registro)
    return registro


# --------------------------------------------------------------------------- resumen (D13)
def estadisticas(valores) -> dict:
    """media, desviación muestral (ddof = 1; None con una sola corrida), mejor (máximo) y peor (mínimo)."""
    x = np.asarray(valores, dtype=np.float64)
    return {"media": float(x.mean()), "desviacion": float(x.std(ddof=1)) if len(x) > 1 else None,
            "mejor": float(x.max()), "peor": float(x.min())}


def construir_resumen(cfg: dict, registros: list[dict], ev: dict, h: dict, busq: dict) -> dict:
    """Entrada de ``summary.json`` para el modelo, construida solo desde los JSON por semilla."""
    clases = list(cfg["entrada"]["clases"])
    pm = [r["metricas_prueba"] for r in registros]
    semillas_s = float(sum(r["tiempo_s"] for r in registros))
    memorias = [r["memoria_max_cuda_mb"] for r in registros if r["memoria_max_cuda_mb"] is not None]
    final = next(r for r in registros if r["run_id"] == int(cfg["semillas"]["run_id_final"]))
    n_par = final["n_parametros"]
    dispositivos = {r["device"] for r in registros}
    if len(dispositivos) != 1:
        raise ValueError(f"las corridas usaron dispositivos distintos {sorted(dispositivos)}; la huella lo impide: ¿JSON ajenos?")
    return {
        "metricas": {n: estadisticas([m[n] for m in pm]) for n in METRICAS},
        "metricas_por_clase": {c: {n: estadisticas([m["por_clase"][c][n] for m in pm]) for n in METRICAS_CLASE} for c in clases},
        "n_corridas": len(registros), "semillas": [r["semilla"] for r in registros],
        "desviacion": "muestral (ddof = 1) sobre las corridas; mejor = máximo y peor = mínimo",
        "n_parametros": int(n_par["entrenables"]), "n_parametros_congelados": int(n_par["totales"] - n_par["entrenables"]),
        "n_configuraciones_busqueda": busq["n_configuraciones"],
        "tiempo_total_s": busq["tiempo_s"] + semillas_s,
        "tiempo": {"busqueda_s": busq["tiempo_s"], "busqueda_desglose": busq["desglose"], "semillas_s": semillas_s,
                   "por_corrida_s": semillas_s / len(registros)},
        "device": dispositivos.pop(), "dispositivo": final["dispositivo"],
        "memoria_max_cuda_mb": max(memorias) if memorias else None,
        "epocas": {"parada": estadisticas([r["epoca_parada"] for r in registros]), "corridas": estadisticas([r["epocas_corridas"] for r in registros])},
        "modelo_final": {"run_id": final["run_id"], "semilla": final["semilla"], "regla": REGLA_MODELO_FINAL,
                         "archivo": final["modelo_final"]["archivo"], "sha256": final["modelo_final"]["sha256"]},
        "hiperparametros": cfg["hiperparametros"],
        "evidencia": {**ev, **h},
    }


# --------------------------------------------------------------------------- experimento
def main(cfg: dict) -> int:
    """Validar → cargar train/validación → por corrida (saltar o entrenar) → resumen. La prueba se carga solo si hay algo que entrenar."""
    s = validar(cfg)
    dispositivo = torch_utils.resolver_device(cfg["device"])
    previo = busqueda._preparar_determinismo(dispositivo)
    try:
        imagenes = entrenamiento.cargar_imagenes(cfg)
        ev = busqueda.evidencia(cfg, imagenes)
        h = huellas(cfg, ev, dispositivo)
        cache: dict = {}

        def prueba():
            if "p" not in cache:
                cache["p"] = cargar_prueba(cfg)
            return cache["p"]

        registros, hechas, saltadas = [], [], []
        for run_id in range(s["n_corridas"]):
            semilla = s["base_seed"] + run_id
            es_final = run_id == s["run_id_final"]
            if vigente(cfg, run_id, semilla, h["huella"], es_final):
                saltadas.append(run_id)
                registro = json.loads(ruta_semilla(cfg, run_id).read_text(encoding="utf-8"))
            else:
                registro = correr_una(cfg, imagenes, prueba, run_id, dispositivo, ev, h, es_final)
                hechas.append(run_id)
            registros.append(registro)
            _avance(cfg, registro, run_id in saltadas)
    finally:
        busqueda._restaurar_determinismo(previo)
    resumen = construir_resumen(cfg, registros, ev, h, leer_busqueda(cfg))
    referencia.actualizar_summary(Path(cfg["salida"]["summary"]), cfg["salida"]["modelo_clave"], resumen)
    _imprimir(cfg, resumen, hechas, saltadas)
    return 0


def _avance(cfg: dict, r: dict, saltada: bool) -> None:
    m = r["metricas_prueba"]
    print(f"  {cfg['familia']} corrida {r['run_id']} (semilla {r['semilla']}){' [reanudada]' if saltada else ''}: prueba F1 macro {m['f1_macro']:.4f} · "
          f"exactitud {m['exactitud']:.4f} · época {r['epoca_parada']}/{r['epocas_corridas']} · {r['tiempo_s']:.1f} s", flush=True)


def _imprimir(cfg: dict, resumen: dict, hechas: list[int], saltadas: list[int]) -> None:
    f1, ex = resumen["metricas"]["f1_macro"], resumen["metricas"]["exactitud"]
    sd = lambda e: "n/d" if e["desviacion"] is None else f"{e['desviacion']:.4f}"            # noqa: E731
    print(f"{cfg['familia']} · {resumen['n_corridas']} corridas en {resumen['device']} ({len(hechas)} entrenadas, {len(saltadas)} reanudadas) · "
          f"F1 macro {f1['media']:.4f} ± {sd(f1)} [peor {f1['peor']:.4f}, mejor {f1['mejor']:.4f}] · exactitud {ex['media']:.4f} ± {sd(ex)}")
    print(f"  tiempo: búsqueda {resumen['tiempo']['busqueda_s']:.0f} s + semillas {resumen['tiempo']['semillas_s']:.0f} s · "
          f"{resumen['tiempo']['por_corrida_s']:.1f} s por corrida · memoria máx. GPU {resumen['memoria_max_cuda_mb']} MB · "
          f"n_parametros {resumen['n_parametros']} (+ {resumen['n_parametros_congelados']} congelados) · "
          f"configuraciones de búsqueda {resumen['n_configuraciones_busqueda']}")
    print(f"  {Path(cfg['salida']['summary']).as_posix()}")
