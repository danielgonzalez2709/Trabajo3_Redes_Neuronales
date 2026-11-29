"""M3 — exportación del recomendador de dos torres a la app (JJ-7; núcleo §5.8; decisiones D20–D25 de
docs/spec/partes/juanjose.md). ``run.py export`` llama a ``main(None)``.

Flujo (no se reentrena nada; no hay azar salvo la semilla fija de t-SNE)
------------------------------------------------------------------------
1. ``cargar_modelo``: lee ``models/m3/red.json`` y ``red.pt`` (state_dict), los datos procesados de M3 y DESCARTA las
   interacciones de PRUEBA al leerlas. Recalcula con train los índices de id (``red.indices_de_id``) y exige que coincidan
   EXACTAMENTE con ``red.json["mapa_ids"]``: si no, el modelo no corresponde a la partición (error claro).
2. ``destinos.json``: v_i y b_i de cada destino con su torre (MLP de ``tipo`` + embedding de id; 0 si no tiene train) y su
   proyección 2D con t-SNE (``PARAMETROS_TSNE``) sobre los v_i escritos. Los mismos números van a ``embeddings_2d.json``.
3. ``perfil_nuevo.json``: la MLP de la torre de usuario con el índice de id en 0 (las ids se SUMAN a la salida de la MLP, así
   que un perfil nuevo es exactamente la MLP: capas ``W·h + b``, ReLU y lineal), con las 5 preferencias one-hot en el orden
   de ``red.json["columnas_usuario"]``.
4. ``casos_paridad.json``: casos selección → vector → top-K calculados en float64 con los números EXACTOS escritos en
   ``perfil_nuevo.json`` y ``destinos.json`` y con la misma aritmética secuencial que ``app/lib/recomendar.ts`` (la prueba de
   la app exige coincidir a 1e-9 y con los mismos ids en el mismo orden).
5. ``usuarios.json``: historial = train ∪ validación de cada usuario (nunca prueba) y su top-10 con la red (índice de id del
   usuario; 0 si no tiene train), sin su historial, orden (−puntaje, id como texto).

Precisión: los pesos de la torre, los embeddings y los sesgos de los destinos se escriben con la representación float32 MÁS
CORTA que reproduce el valor (≤ 9 cifras significativas, ``float(str(np.float32(x)))``): redondear a 6 decimales hacía que la
torre exportada difiriera hasta 3e-6 de la red (más de la tolerancia de 1e-6); con esta representación la diferencia es
~6e-8. Los ``puntaje`` de ``usuarios.json`` van con 6 decimales (la app no los recalcula).

Desempate (igual que la app): puntaje descendente y, en empate, ``destino_id`` ascendente COMO TEXTO (cadenas de JS: «10» < «9»).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.m3_recomendacion import contenido as contenido_m3
from src.m3_recomendacion import red as red_m3

RAIZ = Path(__file__).resolve().parents[2]
MODELO_DIR = RAIZ / "models" / "m3"
DATOS_DIR = RAIZ / "data" / "processed" / "m3"
APP_DIR = RAIZ / "app" / "public" / "model" / "m3"
EMBEDDINGS_2D = RAIZ / "results" / "data" / "m3" / "embeddings_2d.json"

VERSION_ESQUEMA = 2                    # `version` de los archivos de la app (núcleo §5.8; el mismo del juguete)
K_DEFECTO, K_MAX = 5, 10               # D24
DECIMALES_PUNTAJE_USUARIOS = 6         # D23: los puntajes precomputados de usuarios.json
DECIMALES_2D = 4                       # D22
ID_PREFERENCIA = "tipos_destino"       # D21
ETIQUETA_PREFERENCIA = "Tipos de destino que te interesan"
PREFIJO_PREFERENCIA = "pref_"          # las columnas del usuario son «pref_<valor de Preferences en minúsculas>»
ETIQUETAS_OPCIONES = {"adventure": "Aventura", "beaches": "Playas", "city": "Ciudad", "historical": "Historia",
                      "nature": "Naturaleza"}   # D21
PARAMETROS_TSNE = {"n_components": 2, "perplexity": 30, "learning_rate": "auto", "init": "pca", "max_iter": 1000,
                   "metric": "euclidean", "random_state": 2026, "method": "barnes_hut", "angle": 0.5}   # D22
FUENTE = "generated for educational and research purposes"   # frase de la fuente (Kaggle) sobre los datos
ARCHIVOS_APP = ("destinos.json", "usuarios.json", "perfil_nuevo.json", "casos_paridad.json")
K_CASOS = (5, 10, 1)                   # D25: k de los casos base, en ciclo (están 1, 5 y 10)
K_CASOS_CON_VISTOS = (5, 10, 5)
N_VISTOS = 3                           # D25: se marcan como vistos los 3 primeros del top de esa misma selección
SPLIT_PRUEBA = "prueba"


# =============================================================================== carga del modelo
@dataclass(frozen=True)
class Cargado:
    """Modelo listo para puntuar (``modelo.red`` en modo evaluación) y lo que se leyó: ``inter`` NO trae prueba."""

    modelo: red_m3.RedDosTorres
    meta: dict
    inter: pd.DataFrame
    destinos: pd.DataFrame
    usuarios: pd.DataFrame


def cargar_modelo(carpeta_modelo: str | Path = MODELO_DIR, carpeta_datos: str | Path = DATOS_DIR) -> Cargado:
    """Carga ``red.pt`` + ``red.json`` sin reentrenar. Descarta las interacciones de PRUEBA nada más leerlas (D9) y comprueba
    que los índices de id recalculados con train coinciden con los de ``red.json`` (``ValueError`` si no)."""
    carpeta_modelo, carpeta_datos = Path(carpeta_modelo), Path(carpeta_datos)
    meta = json.loads((carpeta_modelo / "red.json").read_text(encoding="utf-8"))
    inter = pd.read_parquet(carpeta_datos / "interacciones.parquet",
                            columns=["usuario_id", "destino_id", "origen", "calificacion", "split"])
    inter = inter[inter["split"] != SPLIT_PRUEBA].reset_index(drop=True)          # lo primero: la prueba no se usa
    destinos = pd.read_parquet(carpeta_datos / "destinos.parquet")
    usuarios = pd.read_parquet(carpeta_datos / "usuarios.parquet")
    cu = contenido_m3.contenido_usuarios(usuarios, usar_demografia=bool(meta["hiperparametros"]["modelo.usar_demografia"]))
    cd = contenido_m3.contenido_destinos(destinos)
    if list(cu.columnas) != meta["columnas_usuario"] or list(cd.columnas) != meta["columnas_destino"]:
        raise ValueError("el modelo no corresponde a los datos: las columnas de contenido de red.json "
                         f"({meta['columnas_usuario']}, {meta['columnas_destino']}) no son las de los datos procesados "
                         f"({list(cu.columnas)}, {list(cd.columnas)})")
    modelo = red_m3.RedDosTorres(meta["hiperparametros"], cu, cd)
    catalogo = np.sort(destinos["destino_id"].to_numpy(dtype="int64"))
    modelo._preparar_train(inter, catalogo)                                          # índices de id solo con train
    usuarios_json = {str(u): k for u, k in modelo.mapa_usuarios.items()}
    destinos_json = {str(int(d)): int(k) for d, k in zip(modelo.catalogo, modelo.indice_destinos) if k > 0}
    if usuarios_json != meta["mapa_ids"]["usuario"] or destinos_json != meta["mapa_ids"]["destino"]:
        raise ValueError("el modelo no corresponde a la partición: los índices de id recalculados con train "
                         "(usuarios y destinos) no coinciden con red.json['mapa_ids']; reentrena el modelo o regenera la partición")
    with torch.random.fork_rng(devices=[]):              # construir inicializa pesos con el azar global: no se deja rastro
        modelo.red = modelo._construir(len(modelo.mapa_usuarios), int(modelo.indice_destinos.max(initial=0)))
    modelo.red.load_state_dict(torch.load(carpeta_modelo / "red.pt", map_location="cpu", weights_only=True))
    modelo.red.eval()
    return Cargado(modelo=modelo, meta=meta, inter=inter, destinos=destinos, usuarios=usuarios)


# =============================================================================== números y JSON
def corto32(x) -> float:
    """Valor float32 más corto que reproduce ``x`` al convertirlo a float32 (≤ 9 cifras significativas). ``json.dumps`` de
    ``float(np.float32(x))`` daría 17 cifras."""
    return float(str(np.float32(x)))


def _escribir(ruta: Path, objeto: dict) -> int:
    """JSON compacto, UTF-8, LF y salto final. Devuelve el tamaño en bytes."""
    texto = json.dumps(objeto, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = texto.encode("utf-8")
    ruta.write_bytes(datos)
    return len(datos)


# =============================================================================== réplica en float64 de app/lib/recomendar.ts
def codificar(n_opciones: int, elegidas: set[int]) -> list[float]:
    return [1.0 if j in elegidas else 0.0 for j in range(n_opciones)]


def torre(x: list[float], capas: list[dict]) -> list[float]:
    """``h = W·h + b`` con suma secuencial (igual que ``torreUsuario`` de la app) y ReLU si la capa lo pide."""
    h = x
    for capa in capas:
        if len(capa["W"][0]) != len(h):
            raise ValueError(f"la capa espera {len(capa['W'][0])} entradas y recibió {len(h)}")
        nueva = []
        for fila, b in zip(capa["W"], capa["b"]):
            s = 0.0
            for w, v in zip(fila, h):
                s += w * v
            s += b
            nueva.append(max(s, 0.0) if capa["activacion"] == "relu" else s)
        h = nueva
    return h


def puntuar(u: list[float], destinos: list[dict], k: int, vistos: set[str]) -> list[dict]:
    """Top-K por ⟨u, v_d⟩ + sesgo_d (suma secuencial), sin ``vistos``; empate: ``id`` ascendente como texto."""
    filas = []
    for d in destinos:
        if d["id"] in vistos:
            continue
        if len(d["embedding"]) != len(u):
            raise ValueError(f"el destino {d['id']} tiene embedding de dimensión {len(d['embedding'])}; u tiene {len(u)}")
        s = 0.0
        for a, b in zip(u, d["embedding"]):
            s += a * b
        filas.append({"destino_id": d["id"], "puntaje": s + d.get("sesgo", 0.0)})
    filas.sort(key=lambda f: (-f["puntaje"], f["destino_id"]))
    return filas[:k]


# =============================================================================== construcción de los archivos
def _opciones(cargado: Cargado) -> list[dict]:
    """Las 5 opciones en el orden de ``columnas_usuario`` (D21); su descripción cita el valor original de ``Preferences``."""
    opciones = []
    for col in cargado.meta["columnas_usuario"]:
        if not col.startswith(PREFIJO_PREFERENCIA) or col.removeprefix(PREFIJO_PREFERENCIA) not in ETIQUETAS_OPCIONES:
            raise ValueError(f"columna de preferencia desconocida: {col}; no hay etiqueta definida para ella")
        valor = col.removeprefix(PREFIJO_PREFERENCIA)
        original = valor.capitalize()          # «Preferences» de Kaggle: Adventure, Beaches, City, Historical, Nature
        opciones.append({"id": valor, "etiqueta": ETIQUETAS_OPCIONES[valor],
                         "descripcion": f"Preferences = {original} en el conjunto de Kaggle"})
    originales = {t.strip() for f in cargado.usuarios["preferencias"] for t in f.split(",")}
    if originales != {o["id"].capitalize() for o in opciones}:
        raise ValueError(f"los valores de Preferences en los datos ({sorted(originales)}) no coinciden con las columnas pref_*")
    return opciones


def _capas_perfil(cargado: Cargado) -> list[dict]:
    """La MLP de usuario como capas del contrato (representación float32 más corta)."""
    capas = red_m3.capas_de_mlp(cargado.modelo.red.torre_usuario.mlp)
    if [c["activacion"] for c in capas] != ["relu", "ninguna"]:
        raise ValueError("la torre de usuario exportable debe ser Linear → ReLU → Linear (1 capa oculta); "
                         f"hay {[c['activacion'] for c in capas]}")
    return [{"W": [[corto32(w) for w in fila] for fila in c["linear"].weight.detach().numpy().tolist()],
             "b": [corto32(b) for b in c["linear"].bias.detach().numpy().tolist()], "activacion": c["activacion"]}
            for c in capas]


def _destinos(cargado: Cargado) -> list[dict]:
    """v_i, b_i de cada destino (orden ascendente de ``destino_id``) con su torre y su índice de id (0 si no tiene train)."""
    red = cargado.modelo
    with torch.no_grad():
        V, b = red.red.torre_destino(red._Xi, red._indices_tensor(red.indice_destinos))
    V, b = V.numpy(), b.numpy()
    filas = cargado.destinos.set_index("destino_id")
    destinos = []
    for j, dest in enumerate(red.catalogo):
        f = filas.loc[int(dest)]
        destinos.append({"id": str(int(dest)), "nombre": f["nombre"], "embedding": [corto32(v) for v in V[j]],
                         "sesgo": corto32(b[j]), "embedding_2d": [], "atributos": {"tipo": f["tipo"], "lugar": f["lugar"]}})
    return destinos


def _tsne(destinos: list[dict]) -> np.ndarray:
    """Proyección 2D de los v_i ESCRITOS (sin el sesgo) con ``PARAMETROS_TSNE`` (sin redondear)."""
    from sklearn.manifold import TSNE

    X = np.asarray([d["embedding"] for d in destinos], dtype=np.float64)
    return TSNE(**PARAMETROS_TSNE).fit_transform(X)


def _selecciones(n: int) -> list[list[int]]:
    """Las 2^n − 1 selecciones no vacías como listas de índices de opción (máscara binaria: el bit 0 es la primera opción)."""
    return [[b for b in range(n) if m >> b & 1] for m in range(1, 2 ** n)]


def _combinaciones_reales(cargado: Cargado, ids_opciones: list[str]) -> list[list[int]]:
    """Combinaciones de preferencias que SÍ existen en los usuarios, por orden de aparición (ascendente de ``usuario_id``)."""
    cols = [PREFIJO_PREFERENCIA + o for o in ids_opciones]
    tabla = cargado.usuarios.sort_values("usuario_id")[cols].to_numpy(dtype=bool)
    vistas: list[list[int]] = []
    for fila in tabla.tolist():
        comb = [j for j, c in enumerate(fila) if c]
        if comb and comb not in vistas:
            vistas.append(comb)
    return vistas


def _casos(perfil: dict, destinos: list[dict], reales: list[list[int]]) -> list[dict]:
    """D25: 3 combinaciones reales, cada opción sola, las cinco juntas, 2 no reales (la primera de 2 y la primera de 3
    opciones por orden de máscara) y 3 casos con vistos (los 3 primeros del top de la misma selección)."""
    ops = [o["id"] for o in perfil["preferencias"][0]["opciones"]]
    n = len(ops)
    todas = _selecciones(n)
    no_reales = [next(s for s in todas if len(s) == tam and s not in reales) for tam in (2, 3)]
    base = reales + [[j] for j in range(n)] + [list(range(n))] + no_reales
    pedidos = [(s, K_CASOS[i % len(K_CASOS)], False) for i, s in enumerate(base)]
    pedidos += [(s, k, True) for s, k in zip(reales[:N_VISTOS], K_CASOS_CON_VISTOS)]
    casos = []
    for s, k, con_vistos in pedidos:
        u = torre(codificar(n, set(s)), perfil["torre_usuario"])
        vistos = [f["destino_id"] for f in puntuar(u, destinos, N_VISTOS, set())] if con_vistos else []
        casos.append({"seleccion": {ID_PREFERENCIA: [ops[j] for j in s]}, "vistos": vistos, "k": k,
                      "vector_usuario": u, "top_k": puntuar(u, destinos, k, set(vistos))})
    return casos


def _usuarios(cargado: Cargado, destinos: list[dict]) -> list[dict]:
    """Los 999 usuarios en orden ascendente: historial (train ∪ validación) y top-``K_MAX`` de la red sin su historial."""
    red = cargado.modelo
    ids_u = sorted(int(u) for u in cargado.usuarios["usuario_id"])
    S = red.puntuar(ids_u)                                    # (n_usuarios, n_catálogo) float64; índice 0 si no tiene train
    ids_txt = [d["id"] for d in destinos]                     # mismo orden que el catálogo (ascendente por id numérico)
    rango_txt = np.argsort(np.argsort(np.asarray(ids_txt)))   # posición de cada id en el orden de texto (desempate)
    nombre = {d["id"]: d["nombre"] for d in destinos}
    conocido = cargado.inter.sort_values(["usuario_id", "destino_id"], kind="stable")
    if conocido.duplicated(["usuario_id", "destino_id"]).any():
        raise ValueError("hay pares (usuario, destino) repetidos en train ∪ validación")
    por_usuario = {int(u): f for u, f in conocido.groupby("usuario_id")}
    posicion = {i: j for j, i in enumerate(ids_txt)}
    usuarios = []
    for fila, u in zip(S, ids_u):
        f = por_usuario.get(u)
        historial = [] if f is None else [
            {"destino_id": str(int(r.destino_id)), "calificacion": int(r.calificacion), "origen": r.origen,
             "nombre": nombre[str(int(r.destino_id))]} for r in f.itertuples()]
        puntajes = fila.copy()
        for h in historial:
            puntajes[posicion[h["destino_id"]]] = -np.inf     # excluido: queda al final y no entra al top-K
        orden = np.lexsort((rango_txt, -puntajes))[:K_MAX]    # (−puntaje, id como texto)
        top = [{"destino_id": ids_txt[j], "puntaje": round(float(fila[j]), DECIMALES_PUNTAJE_USUARIOS)} for j in orden]
        usuarios.append({"id": str(u), "nombre": f"Usuario {u}", "historial": historial, "top_k": top})
    return usuarios


@dataclass(frozen=True)
class Resultado:
    archivos: dict[str, Path]
    tamanos: dict[str, int]
    semilla: int
    n_top5_distintos: int
    n_selecciones: int


def exportar(carpeta_modelo: str | Path = MODELO_DIR, carpeta_datos: str | Path = DATOS_DIR,
             carpeta_app: str | Path = APP_DIR, ruta_embeddings_2d: str | Path = EMBEDDINGS_2D) -> Resultado:
    """Escribe los 4 JSON de la app en ``carpeta_app`` y ``embeddings_2d.json``. Determinista."""
    carpeta_app, ruta_embeddings_2d = Path(carpeta_app), Path(ruta_embeddings_2d)
    cargado = cargar_modelo(carpeta_modelo, carpeta_datos)
    meta = cargado.meta
    semilla, d_emb = int(meta["semilla"]), int(meta["dim_embedding"])
    n_u = cargado.modelo.contenido_usuarios.X.shape[1]
    unidades = int(meta["hiperparametros"]["modelo.unidades_usuario"])

    opciones = _opciones(cargado)
    capas = _capas_perfil(cargado)
    destinos = _destinos(cargado)
    xy = _tsne(destinos)
    for d, (x, y) in zip(destinos, xy.tolist()):
        d["embedding_2d"] = [round(x, DECIMALES_2D), round(y, DECIMALES_2D)]   # round de Python: el más corto que reproduce el redondeo

    reales = _combinaciones_reales(cargado, [o["id"] for o in opciones])
    nombres_reales = ["{" + ", ".join(opciones[j]["etiqueta"] for j in s) + "}" for s in reales]
    modelo_txt = (f"Red de dos torres de JJ-5 (semilla {semilla}, d = {d_emb}). Un perfil nuevo usa la torre de usuario sin id "
                  f"(índice de id 0, el «dropout de id» de entrenamiento): es la MLP de las {n_u} preferencias "
                  f"({n_u}→{unidades}→{d_emb}, ReLU en la capa oculta). Cada destino trae v_i y b_i precalculados con su torre "
                  "(MLP de su tipo más el embedding de su id si tuvo interacciones en train).")
    datos_txt = (f"Los datos son generados según la fuente (Kaggle: «{FUENTE}»), no registros reales de viajeros.")
    advertencia = (f"En los datos solo existen {len(reales)} combinaciones de preferencias ({', '.join(nombres_reales)}): "
                   "cualquier otra combinación es una extrapolación de la red.")
    perfil = {
        "version": VERSION_ESQUEMA, "juguete": False,
        "aviso": (f"Red de dos torres de JJ-5 (semilla {semilla}, d = {d_emb}) entrenada solo con train. {datos_txt} "
                  f"{advertencia}"),
        "modelo": f"{modelo_txt} {datos_txt} {advertencia}",
        "preferencias": [{"id": ID_PREFERENCIA, "etiqueta": ETIQUETA_PREFERENCIA, "opciones": opciones}],
        "codificacion": {
            "tipo": "one_hot_por_opcion", "dimension": len(opciones),
            "descripcion": "Un 1 por cada tipo de destino elegido y un 0 por los demás, en el orden de la lista: "
                           + ", ".join(f"{o['etiqueta']} ({o['id']})" for o in opciones) + ". Se pueden elegir varios."},
        "torre_usuario": capas,
        "puntaje": {"tipo": "producto_punto_mas_sesgo", "excluir_vistos": True,
                    "descripcion": "puntaje = <u, v_d> + sesgo_d, con u la salida de la torre de usuario y v_d el embedding del "
                                   "destino; el top-K excluye los destinos ya vistos y, en empate de puntaje, ordena por id "
                                   "ascendente comparado como texto (igual que la app: «10» va antes que «9»)."},
        "k_defecto": K_DEFECTO, "k_max": K_MAX}

    n_opc = len(opciones)
    top5 = {tuple(f["destino_id"] for f in puntuar(torre(codificar(n_opc, set(s)), capas), destinos, 5, set()))
            for s in _selecciones(n_opc)}
    casos = _casos(perfil, destinos, reales)
    usuarios = _usuarios(cargado, destinos)

    destinos_json = {
        "version": VERSION_ESQUEMA, "juguete": False,
        "aviso": (f"Los {len(destinos)} destinos del conjunto de Kaggle con v_i y b_i de la torre de destino de la red de "
                  f"JJ-5 (semilla {semilla}); los destinos sin interacciones en train usan el índice de id 0 (solo su tipo). "
                  f"{datos_txt} Coordenadas 2D: t-SNE de scikit-learn con {json.dumps(PARAMETROS_TSNE)} sobre los v_i "
                  "(sin el sesgo): solo para dibujar, las distancias entre grupos no son cuantitativas."),
        "destinos": destinos}
    usuarios_json = {
        "version": VERSION_ESQUEMA, "juguete": False,
        "aviso": (f"{datos_txt} Los usuarios se llaman «Usuario <id>»: el conjunto de origen trae nombres y correos y no pasan "
                  "a la app. El historial es train ∪ validación (las interacciones de prueba no se usan). Cada entrada trae "
                  "además `origen` (resena o historial) y `nombre` del destino."),
        "modelo": (f"Red de dos torres de JJ-5 (semilla {semilla}, d = {d_emb}) con el índice de id del usuario (0 si no tuvo "
                   f"interacciones en train); top-{K_MAX} sin los destinos de su historial (train ∪ validación), de mayor a "
                   "menor puntaje <u, v_d> + sesgo_d y, en empate, por id ascendente como texto. Los 141 usuarios sin "
                   "interacciones salen con historial vacío y el top-K de su perfil de preferencias."),
        "k_max": K_MAX, "usuarios": usuarios}
    casos_json = {
        "version": VERSION_ESQUEMA, "juguete": False,
        "aviso": ("Casos selección → vector de usuario → top-K calculados en float64 con Python a partir de los números "
                  "escritos en perfil_nuevo.json y destinos.json (núcleo §5.8); la app los reproduce con 9 decimales."),
        "casos": casos}

    archivos = {"destinos.json": carpeta_app / "destinos.json", "usuarios.json": carpeta_app / "usuarios.json",
                "perfil_nuevo.json": carpeta_app / "perfil_nuevo.json", "casos_paridad.json": carpeta_app / "casos_paridad.json",
                "embeddings_2d.json": ruta_embeddings_2d}
    contenido = {"destinos.json": destinos_json, "usuarios.json": usuarios_json, "perfil_nuevo.json": perfil,
                 "casos_paridad.json": casos_json, "embeddings_2d.json": _embeddings_2d(cargado, destinos, semilla)}
    tamanos = {nombre: _escribir(ruta, contenido[nombre]) for nombre, ruta in archivos.items()}
    return Resultado(archivos=archivos, tamanos=tamanos, semilla=semilla, n_top5_distintos=len(top5),
                     n_selecciones=len(_selecciones(n_opc)))


def _embeddings_2d(cargado: Cargado, destinos: list[dict], semilla: int) -> dict:
    import sklearn

    modelo = cargado.modelo
    return {
        "descripcion": ("Proyección 2D de los embeddings v_i de la torre de destino de la red de dos torres de JJ-5, la misma "
                        "que sirve la app en destinos.json (embedding_2d)."),
        "tsne": dict(PARAMETROS_TSNE), "version_sklearn": sklearn.__version__, "semilla_modelo": semilla,
        "proyectado": f"los v_i ({len(destinos[0]['embedding'])} dimensiones, sin el sesgo b_i), escritos con su representación float32 más corta",
        "destinos": [{"destino_id": int(d["id"]), "x": d["embedding_2d"][0], "y": d["embedding_2d"][1],
                      "tipo": d["atributos"]["tipo"], "lugar": d["atributos"]["lugar"], "con_train": bool(k > 0)}
                     for d, k in zip(destinos, modelo.indice_destinos)],
        "evidencia": cargado.meta["evidencia"]}


# =============================================================================== línea de comandos
def _mostrar(ruta: Path) -> str:
    try:
        return ruta.resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return str(ruta)


def main(argv: list[str] | None = None) -> int:
    """``run.py export`` llama ``main(None)``: rutas por defecto, sin leer ``sys.argv``. Con una lista (``python -m
    src.m3_recomendacion.exportar --app <carpeta> ...``) las opciones cambian las rutas de entrada y salida."""
    p = argparse.ArgumentParser(description="Exporta el recomendador de M3 a la app (JJ-7).")
    p.add_argument("--modelo", type=Path, default=MODELO_DIR, help="carpeta con red.pt y red.json")
    p.add_argument("--datos", type=Path, default=DATOS_DIR, help="carpeta con los parquet procesados de M3")
    p.add_argument("--app", type=Path, default=APP_DIR, help="carpeta de salida de los 4 JSON de la app")
    p.add_argument("--embeddings-2d", type=Path, default=EMBEDDINGS_2D, dest="embeddings_2d", help="ruta de embeddings_2d.json")
    a = p.parse_args([] if argv is None else argv)      # ``run.py export`` llama main(None): no leer sys.argv
    r = exportar(a.modelo, a.datos, a.app, a.embeddings_2d)
    print(f"export M3 (JJ-7): red de dos torres, semilla del modelo exportado = {r.semilla}")
    for nombre, ruta in r.archivos.items():
        print(f"  {_mostrar(ruta)}  {r.tamanos[nombre]} bytes")
    print(f"  perfil nuevo: {r.n_top5_distintos} top-5 distintos en las {r.n_selecciones} selecciones no vacías")
    return 0


if __name__ == "__main__":
    # ``python -m src.m3_recomendacion.exportar --app <carpeta>``: aquí SÍ se leen las opciones (main(None) las ignora a
    # propósito, porque ``run.py export`` la llama así y su sys.argv es el de run.py).
    import sys

    raise SystemExit(main(sys.argv[1:]))
