"""M2 — exportación del modelo final a la app (JO-9; docs/spec/partes/jose.md §3.0 y §3.4; núcleo §5.6; contrato ejecutable
``app/lib/contratos.ts``). ``python run.py m2 --config configs/m2/exportar.yaml``: sin reentrenar, en CPU, en float32.

Qué escribe en ``salida.carpeta_app`` (y nada más): ``modelo.onnx`` (un solo archivo, sin datos externos, entrada fija
[1, 3, H, W], salidas ``logits`` [1, K] y ``mapas`` [1, C, h, w]), ``meta.json``, ``casos/<id>.json`` (la imagen de cada caso de
paridad) y ``ejemplos/*.png`` (imágenes de PRUEBA que ofrece la app). Además ``salida.resumen`` con las huellas, el opset, los
tamaños, la diferencia máxima de paridad por caso y los tiempos.

Condiciones de CAM ≡ Grad-CAM (§3.0): ``mapas`` es exactamente el tensor al que se aplica el GAP (la salida de ``layer4`` tras su
ReLU final: ``RedGAP.con_mapas``); la cabeza es solo GAP + dropout (identidad en ``eval()``) + una ``nn.Linear``; ``pesos_cabeza`` y
``sesgo_cabeza`` son ``lineal.weight`` y ``lineal.bias``; en cada caso logits ≈ W·mean(mapas) + b.

Fuga (§6): no se entrena ni se elige nada con la prueba; los casos y ejemplos son imágenes de prueba elegidas con la semilla de la
config solo para comprobar la paridad numérica y mostrar la app (no son un resultado de evaluación). El umbral por defecto es el
que JO-8 eligió con validación.
"""
from __future__ import annotations

import hashlib
import io
import json
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageOps

from src.comun import config as config_mod
from src.comun import results, seeds
from src.m2_conduccion import alertas, datos, interpretabilidad, referencia
from src.m2_conduccion.datos import sha256_archivo

SUBCARPETAS_LIMPIABLES = ("casos", "ejemplos")   # únicas carpetas de la app donde la etapa borra lo obsoleto (los archivos del juguete)
MAX_CASOS = 3                                    # núcleo §5.6 / MAX_CASOS_M2 de app/lib/contratos.ts (límite del contrato, no un parámetro)
CONFIG_POR_DEFECTO = Path("configs/m2/exportar.yaml")   # la usa ``run.py export`` (``main(None)``, núcleo §4.1: sin --config)
MENSAJES_DEPRECACION_EXPORTADOR = ("You are using the legacy TorchScript-based ONNX export", "The feature will be removed")
PREPROCESADO = {"redimensionado": "estirar", "interpolacion": "bilineal", "canales": "RGB", "escala": "0-1",
                "normalizacion": "media_desviacion"}   # fijo por contrato (validarMetaM2 solo admite estos valores)


# --------------------------------------------------------------------------- preprocesado (el de la app)
def preprocesar_imagen(imagen: Image.Image, lado: int) -> np.ndarray:
    """Imagen de PIL → RGB uint8 (lado, lado, 3): RGB sin transparencia y estirada con interpolación bilineal (PIL BILINEAR), como lo
    hace la app (``app/lib/imagen.ts``). La escala 0-1 y la normalización las hace ``normalizar``."""
    return np.asarray(imagen.convert("RGB").resize((lado, lado), Image.Resampling.BILINEAR), dtype=np.uint8)


def normalizar(rgb: np.ndarray, lado: int, media, desviacion) -> np.ndarray:
    """RGB uint8 aplanado o (lado, lado, 3) → tensor float32 (1, 3, lado, lado): (v/255 − media[c]) / desviacion[c] (``preprocesar`` de
    ``app/lib/clasificar.ts``)."""
    x = np.asarray(rgb).reshape(lado, lado, 3).astype(np.float32).transpose(2, 0, 1) / 255.0
    m = np.asarray(media, dtype=np.float32)[:, None, None]
    d = np.asarray(desviacion, dtype=np.float32)[:, None, None]
    return ((x - m) / d)[None].astype(np.float32)


# --------------------------------------------------------------------------- imagen original del zip crudo
def leer_original(ruta_zip: Path | str, miembro: str, sha256_esperado: str, receta: dict) -> Image.Image:
    """Imagen ORIGINAL del zip crudo (sin redimensionar): se verifica su SHA-256 frente a ``origen.csv``, se aplica la orientación EXIF
    (D3 de JO-1) y se pasa a RGB, igual que ``datos.procesar_imagen`` salvo el redimensionado. ``receta`` = ``datos.validar_preprocesado``."""
    ruta_zip = Path(ruta_zip)
    if not ruta_zip.is_file():
        raise FileNotFoundError(f"Falta {ruta_zip}. Descárgalo con scripts/descargar_m2.py (ver data/fuentes.md, entrada M2).")
    with zipfile.ZipFile(ruta_zip) as z:
        crudo = z.read(miembro)
    obtenido = hashlib.sha256(crudo).hexdigest()
    if obtenido != sha256_esperado:
        raise ValueError(f"el SHA-256 de {miembro} en {ruta_zip.name} es {obtenido} y origen.csv espera {sha256_esperado}: "
                         "el zip no es el de JO-1 (obtenlo con scripts/descargar_m2.py)")
    img = Image.open(io.BytesIO(crudo))
    img.load()
    if receta["exif"]:
        img = ImageOps.exif_transpose(img)
    rgb, _ = datos._a_rgb(img, receta["fondo"])
    return rgb


# --------------------------------------------------------------------------- ONNX
class EnvoltorioONNX(torch.nn.Module):
    """Envoltorio en ``eval()`` que devuelve ``(logits, mapas)`` con ``RedGAP.con_mapas`` (lo que exporta el ONNX)."""

    def __init__(self, red) -> None:
        super().__init__()
        self.red = red.eval()
        self.eval()

    def forward(self, x):
        return self.red.con_mapas(x)


def exportar_onnx(red, ruta: Path, tamano: int, opset: int, nombres: dict, dynamo: bool, lote: int) -> dict:
    """Exporta ``red`` (``eval()``) a UN archivo ONNX con entrada fija [lote, 3, tamano, tamano] y salidas ``logits`` y ``mapas``.
    Falla si queda un archivo de datos externos junto al ``.onnx`` o si ``onnx.checker`` no lo acepta. Devuelve los operadores usados."""
    import warnings

    import onnx

    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    envoltorio = EnvoltorioONNX(red)
    muestra = torch.zeros(int(lote), 3, int(tamano), int(tamano))
    with warnings.catch_warnings():
        for mensaje in MENSAJES_DEPRECACION_EXPORTADOR:   # solo los avisos conocidos del exportador clásico; cualquier otro se muestra
            warnings.filterwarnings("ignore", message=mensaje, category=DeprecationWarning)
        torch.onnx.export(envoltorio, (muestra,), str(ruta), input_names=[nombres["entrada"]],
                          output_names=[nombres["logits"], nombres["mapas"]], opset_version=int(opset), dynamo=bool(dynamo),
                          external_data=False)
    datos_externos = sorted(p.name for p in ruta.parent.glob(ruta.name + ".data")) + sorted(p.name for p in ruta.parent.glob("*.onnx_data"))
    modelo = onnx.load(str(ruta), load_external_data=False)
    if datos_externos or any(t.data_location == onnx.TensorProto.EXTERNAL for t in modelo.graph.initializer):
        raise ValueError(f"el ONNX debe ser un solo archivo, pero hay datos externos {datos_externos}: la app no podría cargarlo")
    onnx.checker.check_model(modelo)
    opset_declarado = next(o.version for o in modelo.opset_import if o.domain in ("", "ai.onnx"))
    return {"operadores": sorted({n.op_type for n in modelo.graph.node}), "opset_declarado": opset_declarado}


# --------------------------------------------------------------------------- validaciones
def validar(cfg: dict) -> None:
    """Falla ANTES de cargar nada si la config no es la de esta etapa o rompe un límite del contrato."""
    if cfg["device"] != "cpu":
        raise ValueError("la exportación corre en CPU (device: cpu)")
    for clave in ("nombre", "config", "pesos", "registro_semilla", "predicciones", "mejor_modelo_desde"):
        if clave not in cfg["modelo"]:
            raise ValueError(f"modelo.{clave} es obligatorio")
    n = int(cfg["casos"]["n"])
    if not 1 <= n <= MAX_CASOS:
        raise ValueError(f"casos.n debe estar entre 1 y {MAX_CASOS} (contrato §5.6: a lo sumo 3 casos de paridad); es {n}")
    if int(cfg["ejemplos"]["por_clase"]) < 1:
        raise ValueError("ejemplos.por_clase debe ser >= 1")
    if int(cfg["onnx"]["lote"]) != 1:
        raise ValueError("onnx.lote debe ser 1: la app clasifica una imagen a la vez (entrada [1, 3, H, W])")
    for clave in ("atol_probabilidad", "atol_mapas", "atol_logits_cabeza"):
        if not float(cfg["verificacion"][clave]) > 0:
            raise ValueError(f"verificacion.{clave} debe ser > 0")
    if set(cfg["onnx"]["nombres"]) != {"entrada", "logits", "mapas"}:
        raise ValueError("onnx.nombres debe tener exactamente entrada, logits y mapas")
    if not isinstance(cfg["meta"].get("etiquetas"), dict) or not cfg["meta"]["etiquetas"]:
        raise ValueError("meta.etiquetas (etiqueta en español por clase) es obligatorio")
    # Todo lo que puede fallar se comprueba aquí, ANTES de escribir nada en la carpeta de la app.
    for clave, ruta in (("zip", cfg["originales"]["zip"]), ("origen", cfg["originales"]["origen"])):
        if not Path(ruta).is_file():
            raise FileNotFoundError(f"originales.{clave}: falta {ruta}. Descárgalo con scripts/descargar_m2.py (ver data/fuentes.md, entrada M2).")
    n_clases = len(config_mod.load_config(cfg["modelo"]["config"])["entrada"]["clases"])
    if n > n_clases:
        raise ValueError(f"casos.n = {n} supera las {n_clases} clases (una clase distinta por caso)")


def verificar_etiquetas(etiquetas: dict, clases: list[str]) -> None:
    """Falta o sobra una etiqueta respecto de las clases del conjunto → error (ninguna etiqueta se inventa)."""
    faltan, sobran = sorted(set(clases) - set(etiquetas)), sorted(set(etiquetas) - set(clases))
    if faltan or sobran:
        raise ValueError(f"meta.etiquetas no coincide con las clases: falta etiqueta para {faltan}, sobran {sobran}")


# --------------------------------------------------------------------------- selección de ejemplos y casos
def elegir_imagenes(indice: pd.DataFrame, clases: list[str], split: str, semilla: int, por_clase: int, n_casos: int,
                    tamano_permitido: dict | None = None) -> tuple[list[dict], list[int]]:
    """Ejemplos y casos de paridad, solo del ``split`` (prueba): ``por_clase`` imágenes por clase (sorteo con ``make_rng(semilla, 0)`` sobre
    las filas ordenadas por id; a lo sumo una por ``grupo_duplicado``) y, para los casos, ``n_casos`` clases distintas (permutación al azar) y, de cada una, el primer ejemplo de esa clase.
    Si ``tamano_permitido`` ({ancho, alto}) no es None, SOLO son candidatas las filas cuyo ``ancho`` y ``alto`` originales (tras EXIF, del
    índice) coinciden: el filtro va ANTES del sorteo y no depende de ningún resultado.
    Devuelve (ejemplos en el orden de ``clases``, índices de ``ejemplos`` que son casos)."""
    rng = seeds.make_rng(semilla, 0)
    ejemplos: list[dict] = []
    for clase in clases:
        filas = indice[(indice["split"] == split) & (indice["clase"] == clase)]
        if tamano_permitido is not None:
            filas = filas[(filas["ancho"].astype(int) == int(tamano_permitido["ancho"])) & (filas["alto"].astype(int) == int(tamano_permitido["alto"]))]
        filas = filas.sort_values("id")
        if len(filas) < por_clase:
            filtro = "" if tamano_permitido is None else f" de {tamano_permitido['ancho']}×{tamano_permitido['alto']} (ancho × alto originales)"
            raise ValueError(f"la clase {clase} tiene {len(filas)} imágenes{filtro} en {split} y se piden {por_clase} ejemplos")
        elegidas, grupos = [], set()
        for k in rng.permutation(len(filas)):
            fila = filas.iloc[int(k)]
            if fila["grupo_duplicado"] in grupos:
                continue
            grupos.add(fila["grupo_duplicado"])
            elegidas.append({"id": fila["id"], "clase": clase, "archivo": fila["archivo"], "grupo_duplicado": fila["grupo_duplicado"]})
            if len(elegidas) == por_clase:
                break
        if len(elegidas) < por_clase:
            raise ValueError(f"la clase {clase} no tiene {por_clase} grupos distintos en {split}")
        ejemplos.extend(elegidas)
    if n_casos > len(clases):
        raise ValueError(f"casos.n = {n_casos} supera las {len(clases)} clases (una clase distinta por caso)")
    clases_caso = rng.permutation(len(clases))[:n_casos]
    return ejemplos, [next(i for i, e in enumerate(ejemplos) if e["clase"] == clases[int(c)]) for c in clases_caso]


# --------------------------------------------------------------------------- limpieza de lo obsoleto
def obsoletos(carpeta_app: Path, generados: set[str]) -> list[str]:
    """Archivos (ruta relativa con «/») de ``casos/`` y ``ejemplos/`` que la exportación ya no genera: son los únicos que se borran."""
    salida = []
    for sub in SUBCARPETAS_LIMPIABLES:
        base = carpeta_app / sub
        if base.is_dir():
            salida.extend(p.relative_to(carpeta_app).as_posix() for p in sorted(base.rglob("*")) if p.is_file())
    return [r for r in salida if r not in generados]


def _formato_decimal(x: float, decimales: int) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


def _sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _paridad_caso(sesion, red, meta_base: dict, rgb: np.ndarray, cfg_v: dict, nombres: dict, lado: int) -> tuple[dict, dict]:
    """Corre ONNX Runtime y PyTorch (CPU, eval) sobre ``rgb``; falla si superan las tolerancias. Devuelve el caso (sin id/imagen) y las diferencias."""
    x = normalizar(rgb, lado, meta_base["media"], meta_base["desviacion"])
    lo, ma = sesion.run([nombres["logits"], nombres["mapas"]], {nombres["entrada"]: x})
    with torch.no_grad():
        lt, mt = red.con_mapas(torch.from_numpy(x))
    logits_t, mapas_t = lt.numpy()[0], mt.numpy()[0]
    probs_t = torch.softmax(lt, dim=1).numpy()[0]
    e = np.exp(lo[0].astype(np.float64) - lo[0].max())
    probs_o = e / e.sum()
    pesos, sesgo = np.array(meta_base["pesos_cabeza"], dtype=np.float64), np.array(meta_base["sesgo_cabeza"], dtype=np.float64)
    desde_cabeza = pesos @ mapas_t.astype(np.float64).mean(axis=(1, 2)) + sesgo          # condición (4) de §3.0
    dif = {"max_dif_probabilidad": float(np.abs(probs_o - probs_t).max()), "max_dif_mapas": float(np.abs(ma[0] - mapas_t).max()),
           "max_dif_logits": float(np.abs(lo[0] - logits_t).max()), "max_dif_logits_cabeza": float(np.abs(desde_cabeza - logits_t).max())}
    for clave, tol in (("max_dif_probabilidad", "atol_probabilidad"), ("max_dif_mapas", "atol_mapas"), ("max_dif_logits_cabeza", "atol_logits_cabeza")):
        if dif[clave] > float(cfg_v[tol]):
            raise ValueError(f"paridad: {clave} = {dif[clave]:.3g} supera verificacion.{tol} = {cfg_v[tol]}")
    k = int(probs_t.argmax())
    dec = int(cfg_v["decimales_mapas"])
    mapas64 = mapas_t.astype(np.float64)
    cam = np.tensordot(pesos[k], mapas64, axes=(0, 0))                                    # CAM de la clase predicha (sin sesgo)
    caso = {"logits": [round(float(v), dec) for v in logits_t], "probabilidades": [round(float(v), dec) for v in probs_t], "clase_predicha": k,
            "forma_mapas": list(mapas_t.shape), "mapas": [round(float(v), dec) for v in mapas_t.reshape(-1)],
            "cam_clase_predicha": [round(float(v), dec) for v in cam.reshape(-1)]}
    return caso, dif


# --------------------------------------------------------------------------- etapa auxiliares
def config_agrupacion(ruta: str | Path) -> dict:
    """``agrupacion`` (sin_alerta / con_alerta) de la config de JO-8: la decisión D8 vive allí, no se repite aquí."""
    return {g: list(v) for g, v in config_mod.load_config(ruta)["agrupacion"].items()}


def _imprimir(resumen: dict, carpeta_app: Path) -> None:
    mb = resumen["onnx_bytes"] / 1e6
    print(f"  {carpeta_app.as_posix()}: modelo.onnx {mb:.2f} MB (opset {resumen['opset']}), meta.json {resumen['meta_bytes'] / 1e6:.2f} MB")
    for id_caso, p in resumen["paridad"].items():
        print(f"  {id_caso}: ONNX Runtime frente a PyTorch: prob {p['max_dif_probabilidad']:.2e}, mapas {p['max_dif_mapas']:.2e}, "
              f"logits = W·media(mapas) + b {p['max_dif_logits_cabeza']:.2e}")
    print(f"  {resumen['tiempo_total_s']:.1f} s en CPU")


def _umbral_jo8(cfg: dict, clases: list[str]) -> tuple[dict, float, float]:
    """(grupo de cada clase, umbral por defecto, c) de JO-8: salen de sus archivos, no de la config de esta etapa."""
    nombre, origen = cfg["modelo"]["nombre"], cfg["meta"]["umbral_desde"]
    agrupacion_cfg = config_agrupacion(cfg["meta"]["agrupacion_desde"])
    agrupacion = alertas.validar_agrupacion(agrupacion_cfg, clases)
    res = json.loads(Path(origen).read_text(encoding="utf-8"))
    if res["modelo"] != nombre:
        raise ValueError(f"{origen} es del modelo {res['modelo']!r}, no de {nombre!r}")
    if res["agrupacion"] != agrupacion_cfg:
        raise ValueError("la agrupación de configs/m2/alertas.yaml no es la que usó JO-8 para elegir el umbral")
    return agrupacion, float(res["costo_principal"]["umbral"]), float(res["costo_principal"]["c"])


def _cabeza(red, ent: dict, decimales: int) -> dict:
    """media, desviación, ``pesos_cabeza`` y ``sesgo_cabeza`` de ``meta.json`` (condiciones 2-3 de §3.0: ``lineal.weight`` y ``lineal.bias``)."""
    W, b = red.lineal.weight.detach().numpy().astype(np.float64), red.lineal.bias.detach().numpy().astype(np.float64)
    return {"media": [float(x) for x in ent["media"]], "desviacion": [float(x) for x in ent["desviacion"]],
            "pesos_cabeza": [[round(float(x), decimales) for x in fila] for fila in W], "sesgo_cabeza": [round(float(x), decimales) for x in b]}


def _leer_originales(cfg: dict, seleccion: list[dict]) -> list[tuple]:
    """(fila de origen.csv, imagen original) de cada ejemplo elegido. Se lee y verifica todo ANTES de escribir nada en la app."""
    origen = pd.read_csv(Path(cfg["originales"]["origen"]), dtype=str, keep_default_na=False).set_index("id")
    receta = datos.validar_preprocesado(config_mod.load_config(cfg["originales"]["config_datos"])["preprocesado"])
    filas = [origen.loc[e["id"]] for e in seleccion]
    return [(f, leer_original(cfg["originales"]["zip"], f["archivo_original"], f["sha256_original"], receta)) for f in filas]


def _escribir_ejemplos(carpeta_app: Path, seleccion: list[dict], originales: list[tuple], etiquetas: dict) -> tuple[list[dict], dict]:
    """Escribe ``ejemplos/ejemplo_<i>.png`` (la original, PNG sin pérdida y sin redimensionar). Devuelve (``ejemplos`` del meta, resumen)."""
    (carpeta_app / "ejemplos").mkdir(parents=True, exist_ok=True)
    ejemplos_meta, resumen = [], {}
    for i, (e, (fila, original)) in enumerate(zip(seleccion, originales), start=1):
        e["archivo_png"] = f"ejemplo_{i}.png"
        ruta = carpeta_app / "ejemplos" / e["archivo_png"]
        original.save(ruta, optimize=True)
        resumen[e["archivo_png"]] = {"id_imagen": e["id"], "clase_real": e["clase"], "archivo_original": fila["archivo_original"],
                                     "sha256_original": fila["sha256_original"], "tamano_original": list(original.size), "bytes": ruta.stat().st_size}
        ejemplos_meta.append({"id": f"ejemplo_{i}", "archivo": e["archivo_png"], "descripcion": f"Imagen de prueba {e['id']} (clase real: {etiquetas[e['clase']]})"})
    return ejemplos_meta, resumen


def _escribir_casos(cfg: dict, carpeta_app: Path, red, meta_base: dict, seleccion: list[dict], indices_casos: list[int],
                    clases: list[str], lado: int) -> tuple[list[dict], dict, dict]:
    """Escribe ``casos/<id>.json`` y corre la paridad ONNX Runtime frente a PyTorch. Devuelve (``casos_paridad``, paridad, resumen de casos)."""
    import onnxruntime as ort

    nombres, v = cfg["onnx"]["nombres"], cfg["verificacion"]
    (carpeta_app / "casos").mkdir(parents=True, exist_ok=True)
    sesion = ort.InferenceSession(str(carpeta_app / cfg["onnx"]["archivo"]), providers=["CPUExecutionProvider"])
    casos, paridad, resumen = [], {}, {}
    for orden, idx in enumerate(indices_casos, start=1):
        e, id_caso = seleccion[idx], f"caso_{orden}"
        with Image.open(carpeta_app / "ejemplos" / e["archivo_png"]) as img:       # como hará la app con el archivo de ``ejemplos/``
            rgb = preprocesar_imagen(img, lado)
        results.save_json(carpeta_app / "casos" / f"{id_caso}.json", {"entrada_rgb": rgb.reshape(-1).tolist()}, sangria=None)
        caso, dif = _paridad_caso(sesion, red, meta_base, rgb, v, nombres, lado)
        casos.append({"id": id_caso, "imagen": e["archivo_png"], "entrada_archivo": f"casos/{id_caso}.json", **caso})
        paridad[id_caso] = dif
        resumen[id_caso] = {"id_imagen": e["id"], "clase_real": e["clase"], "clase_predicha": clases[caso["clase_predicha"]],
                            "imagen": e["archivo_png"], "archivo_procesado": e["archivo"]}
    return casos, paridad, resumen


def _armar_meta(cfg: dict, clases: list[str], lado: int, meta_base: dict, agrupacion: dict, umbral: float, aviso: str,
                ejemplos_meta: list[dict], casos: list[dict]) -> dict:
    """``meta.json`` (contrato ``MetaM2`` de ``app/lib/contratos.ts``)."""
    nombres, etiquetas = cfg["onnx"]["nombres"], cfg["meta"]["etiquetas"]
    return {
        "version": int(cfg["meta"]["version"]), "juguete": False, "aviso": aviso,
        "modelo": cfg["meta"]["modelo"], "archivo_modelo": cfg["onnx"]["archivo"],
        "clases": [{"id": c, "nombre": etiquetas[c]} for c in clases],
        "grupo_alerta": {c: agrupacion[c] for c in clases},
        "grupo_alerta_provisional": False,     # el contrato exige el campo; JO-8 (D8) cerró la agrupación
        "umbral_por_defecto": umbral,
        "tamano_entrada": {"alto": lado, "ancho": lado}, "preprocesado": dict(PREPROCESADO),
        "media": meta_base["media"], "desviacion": meta_base["desviacion"],
        "entrada_onnx": nombres["entrada"], "salidas_onnx": {"logits": nombres["logits"], "mapas": nombres["mapas"]},
        "pesos_cabeza": meta_base["pesos_cabeza"], "sesgo_cabeza": meta_base["sesgo_cabeza"],
        "ejemplos": ejemplos_meta, "casos_paridad": casos,
    }


def _borrar_obsoletos(carpeta_app: Path, casos: list[dict], ejemplos_meta: list[dict]) -> list[str]:
    """Borra lo obsoleto de ``casos/`` y ``ejemplos/`` (los archivos del juguete), listándolo antes. Devuelve lo borrado."""
    generados = {f"casos/{c['id']}.json" for c in casos} | {f"ejemplos/{e['archivo']}" for e in ejemplos_meta}
    sobrantes = obsoletos(carpeta_app, generados)
    if sobrantes:
        print(f"  Se borrarán {len(sobrantes)} archivos obsoletos de {carpeta_app.as_posix()}: {', '.join(sobrantes)}")
        for r in sobrantes:
            (carpeta_app / r).unlink()
    return sobrantes


def _armar_resumen(cfg: dict, m: dict, ev: dict, carpeta_app: Path, info_onnx: dict, casos: list[dict], ejemplos_meta: list[dict],
                   paridad: dict, casos_resumen: dict, ejemplos_resumen: dict, sobrantes: list[str], umbral: float, c_costo: float,
                   n_clases: int, lado: int) -> dict:
    """``results/data/m2/exportar/resumen.json`` (sin los tiempos, que añade ``main``)."""
    import onnx
    import onnxruntime as ort

    mc, v, lote = cfg["modelo"], cfg["verificacion"], int(cfg["onnx"]["lote"])
    ruta_onnx = carpeta_app / cfg["onnx"]["archivo"]
    return {
        "tarea": "JO-9", "modelo": mc["nombre"], "modelo_semilla": "run_id_final de JO-6 (semilla 0), sin reentrenar", "precision": "float32",
        "device": "cpu", "semilla_casos": int(cfg["semilla"]),
        "sha256_pesos": m["sha256_pesos"], "sha256_onnx": sha256_archivo(ruta_onnx), "sha256_meta": sha256_archivo(carpeta_app / "meta.json"),
        "opset": int(cfg["onnx"]["opset"]), "opset_declarado_en_el_archivo": info_onnx["opset_declarado"], "operadores": info_onnx["operadores"],
        "onnx_bytes": ruta_onnx.stat().st_size, "meta_bytes": (carpeta_app / "meta.json").stat().st_size,
        "casos_bytes": {c["id"]: (carpeta_app / c["entrada_archivo"]).stat().st_size for c in casos},
        "ejemplos_bytes": {e["archivo"]: (carpeta_app / "ejemplos" / e["archivo"]).stat().st_size for e in ejemplos_meta},
        "forma_entrada": [lote, 3, lado, lado], "forma_logits": [lote, n_clases], "forma_mapas": [lote, *casos[0]["forma_mapas"]],
        "umbral_por_defecto": umbral, "c": c_costo, "umbral_desde": cfg["meta"]["umbral_desde"],
        "tolerancias": {k: float(v[k]) for k in ("atol_probabilidad", "atol_mapas", "atol_logits_cabeza")},
        "paridad": paridad, "casos": casos_resumen, "ejemplos": ejemplos_resumen,
        "originales": {"zip": cfg["originales"]["zip"], "origen": cfg["originales"]["origen"],
                       "nota": "ejemplos y casos con `imagen` salen de la imagen ORIGINAL del zip crudo (tras EXIF, en RGB, sin redimensionar)"},
        "borrados": sobrantes,
        "evidencia": {**ev, "sha256_registro_semilla": sha256_archivo(Path(mc["registro_semilla"])),
                      "sha256_config": _sha256_texto(json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str))},
        "versiones": {"torch": torch.__version__, "onnx": onnx.__version__, "onnxruntime": ort.__version__},
    }


def _cargar_modelo_final(cfg: dict) -> tuple[dict, dict, pd.DataFrame, dict]:
    """(modelo cargado, ``entrada`` de su config, índice, evidencia de partición y preprocesado). Verifica que sea el mejor y el de JO-6."""
    mc = cfg["modelo"]
    alertas.verificar_mejor_modelo(json.loads(Path(mc["mejor_modelo_desde"]).read_text(encoding="utf-8")), mc["nombre"], mc["mejor_modelo_desde"])
    m = interpretabilidad._cargar_modelo(mc["nombre"], mc, None)
    ent = m["cfg"]["entrada"]
    verificar_etiquetas(cfg["meta"]["etiquetas"], list(ent["clases"]))
    indice = referencia.leer_indice(ent)
    ev = {**referencia.evidencia_particion(ent, indice), "preprocesado": {"tamano": ent["tamano"], "media": ent["media"], "desviacion": ent["desviacion"]}}
    ev6 = m["registro"]["evidencia"]
    if (ev6["huella_particion"], ev6["preprocesado"]) != (ev["huella_particion"], ev["preprocesado"]):
        raise ValueError("la partición o el preprocesado de JO-6 no son los actuales")
    return m, ent, indice, ev


# --------------------------------------------------------------------------- etapa
def main(cfg: dict | None = None) -> int:
    """Validar → cargar el modelo final → ONNX → casos y ejemplos de prueba → paridad → meta.json → limpiar lo obsoleto → resumen.
    ``cfg=None`` (``run.py export``) usa ``CONFIG_POR_DEFECTO``."""
    t0 = time.perf_counter()
    desde_run_export = cfg is None
    cfg = config_mod.load_config(CONFIG_POR_DEFECTO) if cfg is None else cfg
    if desde_run_export and not Path(cfg["originales"]["zip"]).is_file():
        # Clon limpio (el zip crudo no se versiona): `run.py export` no falla ni toca lo servido, que ya está versionado.
        print(f"export M2: falta {cfg['originales']['zip']}; se conservan los archivos servidos de "
              f"{cfg['salida']['carpeta_app']}. Para regenerarlos: scripts/descargar_m2.py y luego "
              "`python run.py m2 --config configs/m2/exportar.yaml`.")
        return 0
    validar(cfg)
    m, ent, indice, ev = _cargar_modelo_final(cfg)
    clases, lado, red, carpeta_app = list(ent["clases"]), int(ent["tamano"]), m["red"], Path(cfg["salida"]["carpeta_app"])
    agrupacion, umbral, c_costo = _umbral_jo8(cfg, clases)
    seleccion, indices_casos = elegir_imagenes(indice, clases, ent["splits"][cfg["casos"]["split"]], int(cfg["semilla"]), int(cfg["ejemplos"]["por_clase"]),
                                               int(cfg["casos"]["n"]), cfg["originales"].get("tamano_permitido"))
    originales = _leer_originales(cfg, seleccion)               # lo que puede fallar, antes de escribir en la app
    t = time.perf_counter()
    o = cfg["onnx"]
    info_onnx = exportar_onnx(red, carpeta_app / o["archivo"], lado, int(o["opset"]), dict(o["nombres"]), bool(o["dynamo"]), int(o["lote"]))
    tiempos = {"exportacion_onnx": time.perf_counter() - t}
    meta_base = _cabeza(red, ent, int(cfg["verificacion"]["decimales_cabeza"]))
    ejemplos_meta, ejemplos_resumen = _escribir_ejemplos(carpeta_app, seleccion, originales, cfg["meta"]["etiquetas"])
    t = time.perf_counter()
    casos, paridad, casos_resumen = _escribir_casos(cfg, carpeta_app, red, meta_base, seleccion, indices_casos, clases, lado)
    tiempos["paridad"] = time.perf_counter() - t
    reg = m["registro"]["metricas_prueba"]
    aviso = cfg["meta"]["aviso"].format(f1_macro_prueba=_formato_decimal(reg["f1_macro"], 3), exactitud_prueba=_formato_decimal(reg["exactitud"], 3),
                                        umbral=_formato_decimal(umbral, 2), c=f"{c_costo:g}")
    results.save_json(carpeta_app / "meta.json", _armar_meta(cfg, clases, lado, meta_base, agrupacion, umbral, aviso, ejemplos_meta, casos), sangria=None)
    sobrantes = _borrar_obsoletos(carpeta_app, casos, ejemplos_meta)
    resumen = _armar_resumen(cfg, m, ev, carpeta_app, info_onnx, casos, ejemplos_meta, paridad, casos_resumen, ejemplos_resumen, sobrantes,
                             umbral, c_costo, len(clases), lado)
    tiempos["total"] = time.perf_counter() - t0
    resumen["tiempo_s"], resumen["tiempo_total_s"] = tiempos, tiempos["total"]
    results.save_json(cfg["salida"]["resumen"], resumen)
    _imprimir(resumen, carpeta_app)
    return 0
