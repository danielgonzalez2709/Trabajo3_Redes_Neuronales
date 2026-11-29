"""JJ-7 — exportación del recomendador de dos torres de M3 a la app (núcleo §5.8) con casos de paridad.

Contrato ejecutable: ``app/lib/contratos.ts`` (``validarDestinos``, ``validarUsuarios``, ``validarPerfilNuevo``,
``validarCasosM3``, ``validarCoherenciaM3``) y la lógica de ``app/lib/recomendar.ts``. No se pueden llamar desde Python: aquí
están replicados (el chequeo real lo hace ``npm --prefix app test``). Se prueba tanto una exportación hecha en una carpeta
temporal como los archivos versionados en ``app/public/model/m3/``.

Cifras de la identidad del modelo (D20): salen de ``results/data/m3/semillas/red_seed0.json`` → ``diagnosticos`` (la
exportación no lee esa carpeta; solo esta prueba).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import generar_juguetes_app as g  # scripts/ está en sys.path (conftest): réplica de codificar/torre/puntuar de la app
from src.m3_recomendacion import exportar as ex
from src.m3_recomendacion import particion, red as red_m3

RAIZ = Path(__file__).resolve().parents[1]
APP_M3 = RAIZ / "app" / "public" / "model" / "m3"
EMBEDDINGS_2D = RAIZ / "results" / "data" / "m3" / "embeddings_2d.json"
PROCESADOS = RAIZ / "data" / "processed" / "m3"
CRUDO_USUARIOS = RAIZ / "data" / "raw" / "m3" / "Final_Updated_Expanded_Users.csv"
ARCHIVOS = ("destinos.json", "usuarios.json", "perfil_nuevo.json", "casos_paridad.json")

FALTANTES = [r.relative_to(RAIZ).as_posix() for r in (RAIZ / "models" / "m3" / "red.pt", RAIZ / "models" / "m3" / "red.json",
                                                      PROCESADOS / "interacciones.parquet", PROCESADOS / "usuarios.parquet",
                                                      PROCESADOS / "destinos.parquet") if not r.exists()]
pytestmark = pytest.mark.skipif(bool(FALTANTES), reason=f"faltan el modelo o los datos procesados de M3: {FALTANTES}")

# D20: diagnósticos guardados de la semilla 0 (results/data/m3/semillas/red_seed0.json → diagnosticos).
DIAGNOSTICOS_SEMILLA_0 = {"listas_top10_distintas": 133, "fraccion_mismo_top1": 0.34355828220858897,
                          "rango_max_por_usuario": 0.3991152048110962, "personalizacion": 0.03976550565466625}
TOLERANCIA_DEGENERADO = 1.0e-6          # configs/m3/base.yaml → red.tolerancia_degenerado (solo afecta los indicadores)
TOL_TORRE = 1e-6                        # |Δ| exigido: torre exportada (float64 desde el JSON) frente a la red cargada
TOL_PARIDAD = 1e-9                      # lo que exige app/tests/servido.test.ts (toBeCloseTo(…, 9))
TOL_CASI_EMPATE = 1e-6                  # dos destinos cuyos puntajes de la red difieren menos que esto se pueden intercambiar
MAX_TAMANO = 3 * 1024 * 1024            # los 4 JSON servidos pesan a lo sumo 3 MB


# =============================================================================== fixtures
@pytest.fixture(scope="module")
def cargado():
    return ex.cargar_modelo()


@pytest.fixture(scope="module")
def exportado(tmp_path_factory):
    """Una exportación completa (la única del conjunto rápido); las demás pruebas la reutilizan."""
    base = tmp_path_factory.mktemp("export_m3")
    app = base / "app" / "m3"
    ruta_2d = base / "res" / "embeddings_2d.json"
    resultado = ex.exportar(carpeta_app=app, ruta_embeddings_2d=ruta_2d)
    return {"app": app, "dos_d": ruta_2d, "resultado": resultado}


@pytest.fixture(params=["exportada", "versionada"])
def carpetas(request, exportado):
    if request.param == "exportada":
        return exportado["app"], exportado["dos_d"]
    if not all((APP_M3 / a).exists() for a in ARCHIVOS):
        pytest.skip("los archivos versionados de app/public/model/m3 no existen")
    return APP_M3, EMBEDDINGS_2D


def _leer(carpeta: Path, nombre: str) -> dict:
    return json.loads((carpeta / nombre).read_text(encoding="utf-8"))


@pytest.fixture
def cuatro(carpetas):
    carpeta, _ = carpetas
    return {a.removesuffix(".json"): _leer(carpeta, a) for a in ARCHIVOS}


# =============================================================================== réplica de los validadores de contratos.ts
def _texto(x, ruta):
    assert isinstance(x, str) and x, f"{ruta}: debe ser un texto no vacío"
    return x


def _numero(x, ruta):
    assert isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x), f"{ruta}: debe ser un número finito"
    return x


def _entero(x, ruta, minimo=-math.inf):
    n = _numero(x, ruta)
    assert float(n).is_integer() and n >= minimo, f"{ruta}: debe ser un entero >= {minimo}"
    return n


def _numeros(x, ruta, largo=None):
    assert isinstance(x, list), f"{ruta}: debe ser una lista"
    assert largo is None or len(x) == largo, f"{ruta}: debe tener {largo} elementos (tiene {len(x)})"
    for i, v in enumerate(x):
        _numero(v, f"{ruta}[{i}]")
    return x


def _base(o):
    assert isinstance(o, dict)
    _entero(o.get("version"), "version", 1)
    assert isinstance(o.get("juguete"), bool), "juguete: debe ser verdadero o falso"
    assert o["juguete"] is False, "los archivos reales llevan juguete: false"
    if "aviso" in o:
        _texto(o["aviso"], "aviso")


def _top_k(x, ruta):
    assert isinstance(x, list), ruta
    for i, f in enumerate(x):
        _texto(f["destino_id"], f"{ruta}[{i}].destino_id")
        _numero(f["puntaje"], f"{ruta}[{i}].puntaje")
        assert i == 0 or f["puntaje"] <= x[i - 1]["puntaje"], f"{ruta}[{i}]: el top-K debe venir de mayor a menor puntaje"


def validar_destinos(o):
    _base(o)
    ids, dimension = set(), -1
    assert isinstance(o["destinos"], list) and o["destinos"]
    for i, d in enumerate(o["destinos"]):
        p = f"destinos[{i}]"
        _texto(d["id"], f"{p}.id")
        assert d["id"] not in ids, f"{p}.id: destino repetido"
        ids.add(d["id"])
        _numeros(d["embedding"], f"{p}.embedding")
        assert d["embedding"], f"{p}.embedding: no puede estar vacío"
        dimension = len(d["embedding"]) if dimension < 0 else dimension
        assert len(d["embedding"]) == dimension
        _texto(d["nombre"], f"{p}.nombre")
        if "sesgo" in d:
            _numero(d["sesgo"], f"{p}.sesgo")
        _numeros(d["embedding_2d"], f"{p}.embedding_2d", 2)


def validar_usuarios(o):
    _base(o)
    k_max = _entero(o["k_max"], "k_max", 1)
    _texto(o["modelo"], "modelo")
    ids = set()
    assert isinstance(o["usuarios"], list) and o["usuarios"]
    for i, u in enumerate(o["usuarios"]):
        p = f"usuarios[{i}]"
        _texto(u["id"], f"{p}.id")
        assert u["id"] not in ids, f"{p}.id: usuario repetido"
        ids.add(u["id"])
        for j, h in enumerate(u["historial"]):
            c = _entero(h["calificacion"], f"{p}.historial[{j}].calificacion", 1)
            assert c <= 5, f"{p}.historial[{j}].calificacion: debe estar entre 1 y 5"
            _texto(h["destino_id"], f"{p}.historial[{j}].destino_id")
        _top_k(u["top_k"], f"{p}.top_k")
        assert len(u["top_k"]) >= k_max, f"{p}.top_k: debe tener al menos k_max"
        vistos = {h["destino_id"] for h in u["historial"]}
        assert not vistos & {f["destino_id"] for f in u["top_k"]}, f"{p}.top_k: recomienda un destino del historial"
        _texto(u["nombre"], f"{p}.nombre")


def validar_perfil(o):
    _base(o)
    ids, total = set(), 0
    assert isinstance(o["preferencias"], list) and o["preferencias"]
    for i, e in enumerate(o["preferencias"]):
        _texto(e["id"], f"preferencias[{i}].id")
        assert e["id"] not in ids
        ids.add(e["id"])
        _texto(e["etiqueta"], f"preferencias[{i}].etiqueta")
        assert e["opciones"], "cada preferencia tiene al menos una opción"
        op_ids = set()
        for j, q in enumerate(e["opciones"]):
            _texto(q["id"], f"preferencias[{i}].opciones[{j}].id")
            assert q["id"] not in op_ids
            op_ids.add(q["id"])
            _texto(q["etiqueta"], f"preferencias[{i}].opciones[{j}].etiqueta")
            if "descripcion" in q:
                _texto(q["descripcion"], "descripcion")
        total += len(e["opciones"])
    cod = o["codificacion"]
    assert cod["tipo"] == "one_hot_por_opcion"
    assert _entero(cod["dimension"], "codificacion.dimension", 1) == total
    _texto(cod["descripcion"], "codificacion.descripcion")
    entradas = total
    assert o["torre_usuario"]
    for i, c in enumerate(o["torre_usuario"]):
        assert c["W"] and all(len(f) == entradas for f in c["W"]), f"torre_usuario[{i}].W: debe ser salida × {entradas}"
        for f in c["W"]:
            _numeros(f, "W")
        _numeros(c["b"], f"torre_usuario[{i}].b", len(c["W"]))
        assert c["activacion"] in ("relu", "ninguna")
        entradas = len(c["W"])
    assert o["puntaje"]["tipo"] == "producto_punto_mas_sesgo"
    assert isinstance(o["puntaje"]["excluir_vistos"], bool)
    _texto(o["puntaje"]["descripcion"], "puntaje.descripcion")
    _texto(o["modelo"], "modelo")
    assert 1 <= _entero(o["k_defecto"], "k_defecto", 1) <= _entero(o["k_max"], "k_max", 1)


def validar_casos(o, perfil):
    _base(o)
    salida = len(perfil["torre_usuario"][-1]["W"])
    assert o["casos"]
    for i, c in enumerate(o["casos"]):
        p = f"casos[{i}]"
        for pref_id, ops in c["seleccion"].items():
            pref = next((q for q in perfil["preferencias"] if q["id"] == pref_id), None)
            assert pref is not None, f"{p}.seleccion.{pref_id}: no es una preferencia de perfil_nuevo.json"
            assert all(op in {q["id"] for q in pref["opciones"]} for op in ops), f"{p}.seleccion.{pref_id}: opción desconocida"
        assert any(c["seleccion"].values()), f"{p}.seleccion: debe elegir al menos una opción"
        k = _entero(c["k"], f"{p}.k", 1)
        _top_k(c["top_k"], f"{p}.top_k")
        assert len(c["top_k"]) == k, f"{p}.top_k: debe tener k elementos"
        assert not set(c["vistos"]) & {f["destino_id"] for f in c["top_k"]}, f"{p}.top_k: recomienda un destino de vistos"
        _numeros(c["vector_usuario"], f"{p}.vector_usuario", salida)


def validar_coherencia(d, u, p, c):
    ids = {x["id"] for x in d["destinos"]}
    salida = len(p["torre_usuario"][-1]["W"])
    assert all(len(x["embedding"]) == salida for x in d["destinos"])
    for x in u["usuarios"]:
        assert {h["destino_id"] for h in x["historial"]} <= ids and {f["destino_id"] for f in x["top_k"]} <= ids
    for x in c["casos"]:
        assert set(x["vistos"]) | {f["destino_id"] for f in x["top_k"]} <= ids
    assert p["k_max"] <= len(d["destinos"])


def test_los_cuatro_archivos_cumplen_el_contrato_y_son_coherentes(cuatro):
    validar_destinos(cuatro["destinos"])
    validar_usuarios(cuatro["usuarios"])
    validar_perfil(cuatro["perfil_nuevo"])
    validar_casos(cuatro["casos_paridad"], cuatro["perfil_nuevo"])
    validar_coherencia(cuatro["destinos"], cuatro["usuarios"], cuatro["perfil_nuevo"], cuatro["casos_paridad"])
    assert {cuatro[k]["juguete"] for k in cuatro} == {False}
    assert {cuatro[k]["version"] for k in cuatro} == {2}


def test_el_perfil_nuevo_describe_las_cinco_preferencias_y_la_advertencia(cuatro):
    perfil = cuatro["perfil_nuevo"]
    assert len(perfil["preferencias"]) == 1 and perfil["preferencias"][0]["id"] == "tipos_destino"
    ops = perfil["preferencias"][0]["opciones"]
    assert [o["id"] for o in ops] == ["adventure", "beaches", "city", "historical", "nature"]
    assert [o["etiqueta"] for o in ops] == ["Aventura", "Playas", "Ciudad", "Historia", "Naturaleza"]
    assert [o["descripcion"] for o in ops] == [f"Preferences = {n} en el conjunto de Kaggle"
                                              for n in ("Adventure", "Beaches", "City", "Historical", "Nature")]
    assert perfil["codificacion"]["tipo"] == "one_hot_por_opcion" and perfil["codificacion"]["dimension"] == 5
    assert [c["activacion"] for c in perfil["torre_usuario"]] == ["relu", "ninguna"]
    assert (perfil["k_defecto"], perfil["k_max"]) == (5, 10)
    assert perfil["puntaje"]["tipo"] == "producto_punto_mas_sesgo" and perfil["puntaje"]["excluir_vistos"] is True
    texto = (perfil["modelo"] + " " + perfil["aviso"]).lower()
    for frase in ("semilla 0", "d = 32", "generated for educational and research purposes", "extrapolación",
                  "3 combinaciones", "dropout de id"):
        assert frase in texto, f"falta «{frase}» en el modelo/aviso del perfil nuevo"


# =============================================================================== paridad: lo que hace la app, desde los JSON escritos
def _selecciones(perfil) -> list[dict]:
    """Las 31 selecciones no vacías de las 5 opciones (máscara binaria sobre el orden de la lista)."""
    ops = [o["id"] for o in perfil["preferencias"][0]["opciones"]]
    return [{perfil["preferencias"][0]["id"]: [o for b, o in enumerate(ops) if m >> b & 1]} for m in range(1, 2 ** len(ops))]


def test_hay_31_selecciones_no_vacias(cuatro):
    assert len(_selecciones(cuatro["perfil_nuevo"])) == 31


def test_la_app_reproduce_cada_caso_de_paridad_desde_los_json(cuatro):
    """Lo mismo que hace servido.test.ts: recalcular vector y top-K con los números escritos (|Δ| ≤ 1e-9, mismos ids)."""
    perfil, destinos, casos = cuatro["perfil_nuevo"], cuatro["destinos"]["destinos"], cuatro["casos_paridad"]["casos"]
    for c in casos:
        u = g.torre_usuario(g.codificar_seleccion(c["seleccion"], perfil["preferencias"]), perfil["torre_usuario"])
        assert np.max(np.abs(u - np.asarray(c["vector_usuario"]))) <= TOL_PARIDAD, c["seleccion"]
        r = g.puntuar(u, destinos, c["k"], set(c["vistos"]))
        assert [f["destino_id"] for f in r] == [f["destino_id"] for f in c["top_k"]], c["seleccion"]
        assert max(abs(a["puntaje"] - b["puntaje"]) for a, b in zip(r, c["top_k"])) <= TOL_PARIDAD


def test_los_casos_de_paridad_cubren_lo_pedido(cuatro):
    perfil, destinos, casos = cuatro["perfil_nuevo"], cuatro["destinos"]["destinos"], cuatro["casos_paridad"]["casos"]
    usuarios = pd.read_parquet(PROCESADOS / "usuarios.parquet")
    cols = ["pref_adventure", "pref_beaches", "pref_city", "pref_historical", "pref_nature"]
    ids_op = [o["id"] for o in perfil["preferencias"][0]["opciones"]]
    reales = {frozenset(o for o, c in zip(ids_op, fila) if c) for fila in usuarios[cols].to_numpy(dtype=bool).tolist()}
    assert len(reales) == 3
    elegidas = [frozenset(c["seleccion"]["tipos_destino"]) for c in casos]
    assert len(casos) >= 14
    assert reales <= set(elegidas), "faltan las 3 combinaciones reales"
    assert all(frozenset([o]) in elegidas for o in ids_op), "falta alguna preferencia sola"
    assert frozenset(ids_op) in elegidas, "faltan las cinco juntas"
    no_reales = [s for s in set(elegidas) if s not in reales and len(s) in (2, 3)]
    assert len(no_reales) >= 2, "faltan 2 combinaciones no reales de 2 o 3 opciones"
    con_vistos = [c for c in casos if c["vistos"]]
    assert len(con_vistos) >= 3
    for c in con_vistos:  # los vistos son del top de esa misma selección: excluirlos cambia el resultado
        u = g.torre_usuario(g.codificar_seleccion(c["seleccion"], perfil["preferencias"]), perfil["torre_usuario"])
        sin_excluir = {f["destino_id"] for f in g.puntuar(u, destinos, c["k"], set())}
        assert set(c["vistos"]) & sin_excluir, f"excluir los vistos no cambia el caso {c['seleccion']}"
    assert {1, 5, 10} <= {c["k"] for c in casos}
    assert all(any(c["seleccion"].values()) for c in casos), "no hay caso con la selección vacía"


# =============================================================================== frente al modelo cargado (red.pt)
def _x(perfil, seleccion) -> np.ndarray:
    return g.codificar_seleccion(seleccion, perfil["preferencias"])


def test_la_torre_exportada_reproduce_vector_usuario_sin_id(cuatro, cargado):
    perfil = cuatro["perfil_nuevo"]
    maximo = 0.0
    for sel in _selecciones(perfil):
        x = _x(perfil, sel)
        dif = np.max(np.abs(g.torre_usuario(x, perfil["torre_usuario"]) - cargado.modelo.vector_usuario_sin_id(x)))
        maximo = max(maximo, float(dif))
        assert dif <= TOL_TORRE, f"{sel}: |Δ| = {dif:.2e}"
    for c in cuatro["casos_paridad"]["casos"]:
        dif = np.max(np.abs(np.asarray(c["vector_usuario"]) - cargado.modelo.vector_usuario_sin_id(_x(perfil, c["seleccion"]))))
        assert dif <= TOL_TORRE, f"{c['seleccion']}: |Δ| = {dif:.2e}"
    print(f"max |dif| torre vs vector_usuario_sin_id: {maximo:.3e}")


def _matriz_x(red, x_u: np.ndarray, idx_u: int) -> np.ndarray:
    """Puntajes (float32 → float64) de DosTorres para un perfil x_u con el índice de id ``idx_u``, en el orden del catálogo."""
    import torch
    with torch.no_grad():
        S = red.red.puntuar_matriz(red._t(np.asarray(x_u, dtype=np.float32).reshape(1, -1)), red._indices_tensor([idx_u]),
                                   red._Xi, red._indices_tensor(red.indice_destinos))
    return S.double().numpy()[0]


def _top_de_la_red(cargado, scores: np.ndarray, k: int, vistos: set[str]) -> list[str]:
    ids = [str(int(d)) for d in cargado.modelo.catalogo]
    filas = sorted(((-float(s), i) for s, i in zip(scores, ids) if i not in vistos))
    return [i for _, i in filas[:k]]


def _comparar_con_la_red(esperado: list[str], de_la_red: list[str], scores_por_id: dict[str, float], contexto: str) -> int:
    """Mismos ids en el mismo orden; si no, solo se acepta un casi empate (puntajes de la red < 1e-6). Devuelve cuántos hubo."""
    assert len(esperado) == len(de_la_red), contexto
    casi_empates = 0
    for a, b in zip(esperado, de_la_red):
        if a != b:
            dif = abs(scores_por_id[a] - scores_por_id[b])
            assert dif < TOL_CASI_EMPATE, (f"{contexto}: el exportado pone {a} donde la red pone {b} y sus puntajes de la red "
                                           f"difieren {dif:.2e} (> {TOL_CASI_EMPATE})")
            casi_empates += 1
    return casi_empates


def test_el_top_k_de_cada_caso_es_el_de_la_red_de_python(cuatro, cargado):
    perfil = cuatro["perfil_nuevo"]
    ids = [str(int(d)) for d in cargado.modelo.catalogo]
    casi = 0
    for c in cuatro["casos_paridad"]["casos"]:
        s = _matriz_x(cargado.modelo, _x(perfil, c["seleccion"]), 0)
        por_id = dict(zip(ids, s.tolist()))
        casi += _comparar_con_la_red([f["destino_id"] for f in c["top_k"]], _top_de_la_red(cargado, s, c["k"], set(c["vistos"])),
                                     por_id, f"caso {c['seleccion']} vistos={c['vistos']}")
    print(f"posiciones con casi empate (|dif de puntaje de la red| < 1e-6) en los casos de paridad: {casi}")


def test_el_top_k_de_los_usuarios_es_el_de_la_red_y_excluye_su_historial(cuatro, cargado):
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    conocido = inter[inter["split"] != "prueba"]
    vistos = {int(u): {str(int(d)) for d in g_["destino_id"]} for u, g_ in conocido.groupby("usuario_id")}
    usuarios = cuatro["usuarios"]["usuarios"]
    ids_u = [int(u["id"]) for u in usuarios]
    S = cargado.modelo.puntuar(ids_u)
    ids = [str(int(d)) for d in cargado.modelo.catalogo]
    casi = 0
    for fila, u in zip(S, usuarios):
        v = vistos.get(int(u["id"]), set())
        assert not v & {f["destino_id"] for f in u["top_k"]}
        casi += _comparar_con_la_red([f["destino_id"] for f in u["top_k"]], _top_de_la_red(cargado, fila, len(u["top_k"]), v),
                                     dict(zip(ids, fila.tolist())), f"usuario {u['id']}")
        assert all(abs(f["puntaje"] - fila[ids.index(f["destino_id"])]) < 1e-5 for f in u["top_k"])
    print(f"posiciones con casi empate en el top-K de usuarios: {casi}")


def test_historial_es_train_mas_validacion_y_nunca_prueba(cuatro):
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    destinos = pd.read_parquet(PROCESADOS / "destinos.parquet").set_index("destino_id")["nombre"]
    usuarios = pd.read_parquet(PROCESADOS / "usuarios.parquet")["usuario_id"]
    esperado = {int(u): sorted((int(r.destino_id), int(r.calificacion), r.origen) for r in f.itertuples())
                for u, f in inter[inter["split"] != "prueba"].groupby("usuario_id")}
    prueba = {(int(r.usuario_id), str(int(r.destino_id))) for r in inter[inter["split"] == "prueba"].itertuples()}
    lista = cuatro["usuarios"]["usuarios"]
    assert [u["id"] for u in lista] == [str(int(u)) for u in sorted(usuarios)], "999 usuarios en orden ascendente de usuario_id"
    for u in lista:
        h = u["historial"]
        assert [x["destino_id"] for x in h] == [str(d) for d in sorted(int(x["destino_id"]) for x in h)], "ordenado por destino_id"
        assert sorted((int(x["destino_id"]), x["calificacion"], x["origen"]) for x in h) == esperado.get(int(u["id"]), [])
        for x in h:
            assert x["origen"] in ("resena", "historial") and isinstance(x["calificacion"], int)
            assert x["nombre"] == destinos[int(x["destino_id"])]
            assert (int(u["id"]), x["destino_id"]) not in prueba, "una interacción de prueba entró al historial"
        assert u["nombre"] == f"Usuario {u['id']}"
        assert len(u["top_k"]) == cuatro["usuarios"]["k_max"] == 10


def test_los_usuarios_sin_interacciones_tienen_historial_vacio_y_el_top_del_perfil_nuevo(cuatro, cargado):
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    usuarios = pd.read_parquet(PROCESADOS / "usuarios.parquet").set_index("usuario_id")
    cols = ["pref_adventure", "pref_beaches", "pref_city", "pref_historical", "pref_nature"]
    sin = sorted(set(usuarios.index) - set(inter["usuario_id"]))
    assert len(sin) == 141
    por_id = {u["id"]: u for u in cuatro["usuarios"]["usuarios"]}
    perfil = cuatro["perfil_nuevo"]
    ids_op = [o["id"] for o in perfil["preferencias"][0]["opciones"]]
    ids = [str(int(d)) for d in cargado.modelo.catalogo]
    casi = 0
    for u in sin:
        e = por_id[str(int(u))]
        assert e["historial"] == []
        sel = {"tipos_destino": [o for o, c in zip(ids_op, usuarios.loc[u, cols].to_numpy(dtype=bool)) if c]}
        s = _matriz_x(cargado.modelo, _x(perfil, sel), 0)
        casi += _comparar_con_la_red([f["destino_id"] for f in e["top_k"]], _top_de_la_red(cargado, s, len(e["top_k"]), set()),
                                     dict(zip(ids, s.tolist())), f"usuario sin interacciones {u}")
    print(f"posiciones con casi empate (141 usuarios sin interacciones): {casi}")


# =============================================================================== destinos y embeddings 2D
def test_destinos_en_orden_de_id_con_nombre_tipo_y_lugar(cuatro, cargado):
    destinos = pd.read_parquet(PROCESADOS / "destinos.parquet").sort_values("destino_id")
    lista = cuatro["destinos"]["destinos"]
    assert [d["id"] for d in lista] == [str(int(i)) for i in destinos["destino_id"]] and len(lista) == 1000
    for d, (_, f) in zip(lista, destinos.iterrows()):
        assert d["nombre"] == f["nombre"] and d["atributos"] == {"tipo": f["tipo"], "lugar": f["lugar"]}
        assert len(d["embedding"]) == 32 and all(round(v, 4) == v for v in d["embedding_2d"]), d["embedding_2d"]


def test_los_embeddings_y_sesgos_son_los_de_la_torre_de_destino(cuatro, cargado):
    import torch
    red = cargado.modelo
    with torch.no_grad():
        V, b = red.red.torre_destino(red._Xi, red._indices_tensor(red.indice_destinos))
    por_id = {d["id"]: d for d in cuatro["destinos"]["destinos"]}
    for j, dest in enumerate(red.catalogo):
        d = por_id[str(int(dest))]
        assert np.max(np.abs(np.asarray(d["embedding"]) - V[j].double().numpy())) < 1e-6
        assert abs(d["sesgo"] - float(b[j])) < 1e-6


def test_embeddings_2d_json_coincide_con_destinos_y_declara_su_procedencia(carpetas, cuatro, cargado):
    _, ruta = carpetas
    e = json.loads(ruta.read_text(encoding="utf-8"))
    assert e["tsne"] == ex.PARAMETROS_TSNE and e["version_sklearn"] == __import__("sklearn").__version__
    assert e["semilla_modelo"] == cargado.meta["semilla"] == 0
    assert "v_i" in e["proyectado"] and "sin el sesgo" in e["proyectado"]
    assert e["evidencia"] == cargado.meta["evidencia"]
    con_train = set(cargado.meta["mapa_ids"]["destino"])
    destinos = {d["id"]: d for d in cuatro["destinos"]["destinos"]}
    assert len(e["destinos"]) == 1000
    tabla = pd.read_parquet(PROCESADOS / "destinos.parquet").set_index("destino_id")
    for f in e["destinos"]:
        d = destinos[str(f["destino_id"])]
        assert isinstance(f["destino_id"], int) and [f["x"], f["y"]] == d["embedding_2d"]
        assert f["tipo"] == tabla.loc[f["destino_id"], "tipo"] and f["lugar"] == tabla.loc[f["destino_id"], "lugar"]
        assert f["con_train"] is (str(f["destino_id"]) in con_train)


# =============================================================================== privacidad, tamaño, determinismo, identidad
def _hojas(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _hojas(v)
    elif isinstance(o, list):
        for v in o:
            yield from _hojas(v)
    elif isinstance(o, str):
        yield o


def test_sin_nombres_ni_correos(carpetas, cuatro):
    carpeta, ruta_2d = carpetas
    textos = [(a, (carpeta / a).read_text(encoding="utf-8")) for a in ARCHIVOS] + [("embeddings_2d.json", ruta_2d.read_text(encoding="utf-8"))]
    for nombre, texto in textos:
        assert "@" not in texto, f"{nombre} contiene una arroba"
        for clave in ("email", "correo", "Name", "Email"):
            assert not any(k == clave for k in _hojas(json.loads(texto)) if isinstance(k, str)), f"{nombre} trae la clave/valor {clave}"
    if not CRUDO_USUARIOS.exists():
        pytest.skip(f"no existe {CRUDO_USUARIOS.relative_to(RAIZ).as_posix()} (los datos crudos no se versionan): sin la comparación con la fuente")
    crudo = pd.read_csv(CRUDO_USUARIOS)
    prohibidos = set(crudo["Name"].astype(str)) | set(crudo["Email"].astype(str))
    for nombre, texto in textos:
        halladas = prohibidos & {h for h in _hojas(json.loads(texto)) if isinstance(h, str)}
        assert not halladas, f"{nombre} contiene nombres o correos de la fuente: {sorted(halladas)[:5]}"


def test_los_cuatro_archivos_pesan_a_lo_sumo_3_mb(carpetas):
    carpeta, _ = carpetas
    total = sum((carpeta / a).stat().st_size for a in ARCHIVOS)
    print(f"tamano total de los 4 JSON: {total} bytes ({total / 1024 / 1024:.2f} MB)")
    assert total <= MAX_TAMANO


def test_formato_json_compacto_utf8_lf_con_salto_final(carpetas):
    carpeta, ruta_2d = carpetas
    for ruta in [carpeta / a for a in ARCHIVOS] + [ruta_2d]:
        b = ruta.read_bytes()
        assert b.endswith(b"}\n") and b"\r" not in b and b"\n" not in b[:-1], f"{ruta.name}: debe ser compacto, LF y con salto final"
        assert not b.startswith(b"\xef\xbb\xbf")
        json.loads(b.decode("utf-8"), parse_constant=lambda c: pytest.fail(f"{ruta.name} trae {c}"))


def test_dos_exportaciones_dan_los_mismos_bytes(exportado, tmp_path, capsys):
    """También ejercita ``main`` con rutas explícitas: devuelve 0 e imprime archivos, semilla y top-5 distintos."""
    app, ruta_2d = tmp_path / "otra" / "m3", tmp_path / "otra_res" / "embeddings_2d.json"
    capsys.readouterr()
    codigo = ex.main(["--app", str(app), "--embeddings-2d", str(ruta_2d)])
    salida = capsys.readouterr().out
    assert codigo == 0
    for a in ARCHIVOS:
        assert a in salida and f"{(app / a).stat().st_size}" in salida
    assert "semilla" in salida and "top-5 distintos" in salida
    for a in ARCHIVOS:
        assert (app / a).read_bytes() == (exportado["app"] / a).read_bytes(), f"{a} no es determinista"
    assert ruta_2d.read_bytes() == exportado["dos_d"].read_bytes(), "embeddings_2d.json no es determinista"


# Conteos exactos sobre puntajes float32 (el hueco mínimo entre el 10.º y el 11.º puntaje es ~2,9e-6, revisor-calidad de
# JJ-7): en otra plataforma un casi empate podría cambiar una lista. `lento`: se corre a mano en la máquina que exporta.
@pytest.mark.lento
def test_identidad_del_modelo_exportado_d20(cargado):
    """D20: con el modelo cargado, los diagnósticos sobre los usuarios de validación reproducen los de la semilla 0."""
    import torch
    red, inter = cargado.modelo, cargado.inter
    usuarios = sorted(particion.candidatos(inter, red.catalogo, "validacion"))
    filas = red.contenido_usuarios.filas(usuarios)
    S = red._matriz(filas, red._idx_u_contenido[filas])
    with torch.no_grad():
        U = red.red.torre_usuario(red._Xu[red._indices_tensor(filas)], red._indices_tensor(red._idx_u_contenido[filas]))
        V, _ = red.red.torre_destino(red._Xi, red._indices_tensor(red.indice_destinos))
    d = red_m3.diagnostico_degeneracion(S, U.norm(dim=1).double().numpy(), V.norm(dim=1).double().numpy(), TOLERANCIA_DEGENERADO)
    d.update(red_m3.medidas_personalizacion(S))
    assert d["degenerado"] is False
    assert d["listas_top10_distintas"] == DIAGNOSTICOS_SEMILLA_0["listas_top10_distintas"] == 133
    for clave in ("fraccion_mismo_top1", "rango_max_por_usuario", "personalizacion"):
        assert d[clave] == pytest.approx(DIAGNOSTICOS_SEMILLA_0[clave], rel=1e-6), clave
    assert cargado.meta["semilla"] == 0


def test_el_modelo_cargado_corresponde_a_la_particion(cargado):
    """Los índices de id recalculados con TRAIN son exactamente los de red.json (si no, ``cargar_modelo`` falla)."""
    mapa, indice = red_m3.indices_de_id(cargado.inter, cargado.modelo.catalogo)
    assert {str(u): k for u, k in mapa.items()} == cargado.meta["mapa_ids"]["usuario"]
    assert {str(int(d)): int(k) for d, k in zip(cargado.modelo.catalogo, indice) if k > 0} == cargado.meta["mapa_ids"]["destino"]


def test_cargar_modelo_falla_con_un_mensaje_claro_si_no_corresponde_a_la_particion(cargado, tmp_path):
    carpeta = tmp_path / "modelo"
    carpeta.mkdir()
    meta = json.loads(json.dumps(cargado.meta))
    meta["mapa_ids"]["usuario"].pop(next(iter(meta["mapa_ids"]["usuario"])))
    (carpeta / "red.json").write_text(json.dumps(meta), encoding="utf-8")
    (carpeta / "red.pt").write_bytes((RAIZ / "models" / "m3" / "red.pt").read_bytes())
    with pytest.raises(ValueError, match="no corresponde a la partición"):
        ex.cargar_modelo(carpeta_modelo=carpeta)


def test_la_interaccion_de_prueba_no_entra_al_modelo_cargado(cargado):
    assert "prueba" not in set(cargado.inter["split"])
    assert len(cargado.inter) == 1066 + 326


def test_exportar_no_toca_el_estado_global_del_azar(tmp_path):
    """El estado global de numpy, random y torch queda igual (estado COMPLETO, incluida la posición), y la prueba lo deja
    como lo encontró para no afectar a las demás."""
    import random

    import torch
    guardado = (np.random.get_state(), random.getstate(), torch.get_rng_state())
    try:
        np.random.seed(123)
        random.seed(123)
        torch.manual_seed(123)
        np.random.random(5)                    # posición distinta de la inicial: así un sorteo extra también se nota
        antes = (np.random.get_state(), random.getstate(), torch.get_rng_state().clone())
        ex.exportar(carpeta_app=tmp_path / "a", ruta_embeddings_2d=tmp_path / "b" / "e.json")
        despues = (np.random.get_state(), random.getstate(), torch.get_rng_state())
        assert antes[0][0] == despues[0][0] and np.array_equal(antes[0][1], despues[0][1])
        assert antes[0][2:] == despues[0][2:], "cambió la posición del generador global de numpy"
        assert antes[1] == despues[1] and torch.equal(antes[2], despues[2])
    finally:
        np.random.set_state(guardado[0])
        random.setstate(guardado[1])
        torch.set_rng_state(guardado[2])


def test_torre_y_puntuar_rechazan_dimensiones_que_no_coinciden():
    """Como ``torreUsuario`` de la app (recomendar.ts), una entrada o un embedding de otra dimensión es error, no un
    truncamiento silencioso de ``zip``."""
    capas = [{"W": [[1.0, 2.0]], "b": [0.0], "activacion": "ninguna"}]
    assert ex.torre([1.0, 1.0], capas) == [3.0]
    with pytest.raises(ValueError, match="espera 2 entradas"):
        ex.torre([1.0, 1.0, 1.0], capas)
    with pytest.raises(ValueError, match="dimensión"):
        ex.puntuar([1.0, 2.0], [{"id": "1", "embedding": [1.0], "sesgo": 0.0}], 1, set())


# =============================================================================== auditoría de fuga (auditor-fugas, JJ-7)
# Lo que se prueba aquí: (1) los 5 archivos no cambian ni un byte si se alteran o se eliminan las interacciones de PRUEBA,
# con un mutante de control que demuestra que la prueba lo detectaría; (2) red.pt se reproduce EXACTAMENTE reentrenando con
# train ∪ validación (semilla 0) y sigue igual con prueba alterada o eliminada; (3) exportar solo abre red.{json,pt} y los 3
# parquet; (4) no hay entrenamiento en la exportación; (5) historial = train ∪ validación también por (origen, id_origen);
# (6) el acierto del top-K exportado es el de la semilla 0 (ni mejor ni peor); (7) privacidad por subcadenas de la fuente.
import importlib.util  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402

PARQUETS = ("interacciones.parquet", "destinos.parquet", "usuarios.parquet")
SALIDAS = (*ARCHIVOS, "embeddings_2d.json")


def _guardas_de_fuga():
    """Las tuplas de ``tests/test_fuga_m3.py`` (sin duplicarlas aquí: si crecen, esta guarda crece con ellas)."""
    spec = importlib.util.spec_from_file_location("_fuga_m3_para_export", RAIZ / "tests" / "test_fuga_m3.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.PROHIBIDAS_PARA_MODELOS, mod.SALIDAS_DE_EVALUACION_M3


def _datos_con(carpeta: Path, inter: pd.DataFrame) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    inter.to_parquet(carpeta / "interacciones.parquet", index=False)
    for nombre in ("destinos.parquet", "usuarios.parquet"):
        shutil.copyfile(PROCESADOS / nombre, carpeta / nombre)
    return carpeta


def _alterar_prueba(inter: pd.DataFrame) -> pd.DataFrame:
    """Cambia TODO lo de las filas de prueba: destino (otro del catálogo), calificación, origen, id_origen y fecha."""
    cat = np.sort(pd.read_parquet(PROCESADOS / "destinos.parquet")["destino_id"].to_numpy("int64"))
    alt, p = inter.copy(), inter["split"] == "prueba"
    rng = np.random.default_rng(12345)
    alt.loc[p, "destino_id"] = rng.choice(cat, int(p.sum())).astype(alt["destino_id"].dtype)
    alt.loc[p, "calificacion"] = (6 - alt.loc[p, "calificacion"]).astype(alt["calificacion"].dtype)
    alt.loc[p, "origen"] = np.where(alt.loc[p, "origen"] == "resena", "historial", "resena")
    alt.loc[p, "id_origen"] = alt.loc[p, "id_origen"] + 100_000
    alt.loc[p, "fecha_visita"] = alt.loc[p, "fecha_visita"].iloc[::-1].to_numpy()
    assert (alt.loc[p, "destino_id"] != inter.loc[p, "destino_id"]).mean() > 0.9
    return alt


def _exportar_en(base: Path, carpeta_datos: Path) -> dict[str, bytes]:
    r = ex.exportar(carpeta_datos=carpeta_datos, carpeta_app=base / "app", ruta_embeddings_2d=base / "res" / "embeddings_2d.json")
    return {n: r.archivos[n].read_bytes() for n in SALIDAS}


def _bytes_base(exportado) -> dict[str, bytes]:
    return {**{a: (exportado["app"] / a).read_bytes() for a in ARCHIVOS}, "embeddings_2d.json": exportado["dos_d"].read_bytes()}


@pytest.mark.parametrize("variante", ["prueba_alterada", "prueba_eliminada"])
def test_fuga_los_5_archivos_son_invariantes_a_prueba_byte_a_byte(variante, exportado, tmp_path):
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    otra = _alterar_prueba(inter) if variante == "prueba_alterada" else inter[inter["split"] != "prueba"]
    nuevos = _exportar_en(tmp_path / "out", _datos_con(tmp_path / "datos", otra))
    base = _bytes_base(exportado)
    distintos = [n for n in SALIDAS if nuevos[n] != base[n]]
    print(f"{variante}: archivos distintos = {distintos}")
    assert not distintos, f"con {variante} cambian {distintos}: lo exportado depende de prueba"


# Exactitud de bits: los archivos versionados y red.pt se produjeron en Windows (máquina de Juan José); t-SNE y torch
# pueden diferir en los últimos bits en la CI (ubuntu-latest). Por eso esta prueba es `lento`: se corre a mano en la
# máquina que exporta (`pytest -m lento tests/test_export_m3.py`), no en la CI.
@pytest.mark.lento
def test_fuga_los_archivos_versionados_son_los_de_una_exportacion_nueva(exportado):
    """La invariancia de arriba se prueba sobre exportaciones nuevas; esto la traslada a lo que sirve la app (mismos bytes)."""
    if not all((APP_M3 / a).exists() for a in ARCHIVOS) or not EMBEDDINGS_2D.exists():
        pytest.skip("faltan los archivos versionados de M3")
    versionados = {**{a: (APP_M3 / a).read_bytes() for a in ARCHIVOS}, "embeddings_2d.json": EMBEDDINGS_2D.read_bytes()}
    distintos = [n for n in SALIDAS if versionados[n] != _bytes_base(exportado)[n]]
    assert not distintos, f"los versionados no son la exportación actual: {distintos} (corre `run.py export`)"


def test_fuga_control_el_mutante_que_no_descarta_prueba_se_detecta(exportado, tmp_path, monkeypatch):
    """Control de sensibilidad: si ``exportar`` NO descartara prueba (mutante), la invariancia de arriba fallaría."""
    monkeypatch.setattr(ex, "SPLIT_PRUEBA", "__ninguno__")
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    nuevos = _exportar_en(tmp_path / "out", _datos_con(tmp_path / "datos", inter))   # datos reales: prueba al historial
    distintos = [n for n in SALIDAS if nuevos[n] != _bytes_base(exportado)[n]]
    print(f"mutante sin descartar prueba: archivos distintos = {distintos}")
    assert "usuarios.json" in distintos


def test_fuga_control_alterar_validacion_si_cambia_usuarios_json(exportado, tmp_path):
    """Control positivo: validación ES historial conocido (D10); alterarla debe cambiar usuarios.json (no es una prueba vacía)."""
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    alt, v = inter.copy(), inter["split"] == "validacion"
    alt.loc[v, "calificacion"] = (6 - alt.loc[v, "calificacion"]).astype(alt["calificacion"].dtype)
    nuevos = _exportar_en(tmp_path / "out", _datos_con(tmp_path / "datos", alt))
    distintos = [n for n in SALIDAS if nuevos[n] != _bytes_base(exportado)[n]]
    print(f"validación alterada: archivos distintos = {distintos}")
    assert distintos == ["usuarios.json"]


# Exactitud de bits: los archivos versionados y red.pt se produjeron en Windows (máquina de Juan José); t-SNE y torch
# pueden diferir en los últimos bits en la CI (ubuntu-latest). Por eso esta prueba es `lento`: se corre a mano en la
# máquina que exporta (`pytest -m lento tests/test_export_m3.py`), no en la CI.
@pytest.mark.lento
def test_fuga_red_pt_se_reproduce_con_train_y_validacion_e_ignora_prueba():
    """red.pt (de donde salen v_i, b_i, la torre del perfil nuevo y los top-K) es EXACTAMENTE lo que da reentrenar la semilla
    0 sin prueba, y con prueba alterada: ningún peso exportado depende de prueba. Solo en la prueba; exportar no entrena."""
    import torch

    from src.comun.config import load_config
    from src.comun.seeds import make_rng
    cfg = load_config(RAIZ / "configs" / "m3" / "base.yaml")
    meta = json.loads((RAIZ / "models" / "m3" / "red.json").read_text(encoding="utf-8"))
    assert meta["semilla"] == cfg["semillas"]["base_seed"] + 0
    ref = torch.load(RAIZ / "models" / "m3" / "red.pt", map_location="cpu", weights_only=True)
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    cat = np.sort(pd.read_parquet(PROCESADOS / "destinos.parquet")["destino_id"].to_numpy("int64"))
    for nombre, datos in (("sin prueba", inter[inter["split"] != "prueba"]), ("prueba alterada", _alterar_prueba(inter))):
        m = red_m3.fabrica_red(cfg)
        assert m.hiperparametros == meta["hiperparametros"]
        m.ajustar(datos, cat, make_rng(cfg["semillas"]["base_seed"], 0))
        sd = m.red.state_dict()
        assert set(sd) == set(ref) and all(torch.equal(sd[k], ref[k]) for k in ref), f"red.pt no se reproduce ({nombre})"


def test_fuga_exportar_solo_lee_el_modelo_y_los_tres_parquet(tmp_path, monkeypatch):
    """Guarda dinámica: se registran las lecturas (``open`` vía audit hook, ``pd.read_parquet`` y ``pyarrow.parquet``) durante
    una exportación completa; dentro del repositorio solo valen red.json, red.pt y los 3 parquet de M3."""
    import pyarrow.parquet as pq
    leidos: list[str] = []
    activo = {"si": True}

    def gancho(evento, args):
        if activo["si"] and evento == "open" and args and isinstance(args[0], (str, bytes, Path)):
            modo = args[1] if len(args) > 1 and isinstance(args[1], str) else "r"
            if "r" in modo and not any(c in modo for c in "wax+"):
                leidos.append(args[0].decode() if isinstance(args[0], bytes) else str(args[0]))
    sys.addaudithook(gancho)       # no se puede quitar: se apaga con ``activo``
    for mod, nombre in ((pd, "read_parquet"), (pq, "read_table"), (pq, "ParquetFile")):
        original = getattr(mod, nombre)
        monkeypatch.setattr(mod, nombre, lambda ruta, *a, _o=original, **k: (leidos.append(str(ruta)), _o(ruta, *a, **k))[1])
    try:
        ex.exportar(carpeta_app=tmp_path / "a", ruta_embeddings_2d=tmp_path / "b" / "e.json")
    finally:
        activo["si"] = False
    permitidos = ({(RAIZ / "models" / "m3" / n).resolve() for n in ("red.json", "red.pt")}
                  | {(PROCESADOS / n).resolve() for n in PARQUETS})
    en_repo = set()
    for r in leidos:
        p = Path(r).resolve()
        if p.is_relative_to(RAIZ) and not p.is_relative_to(RAIZ / ".venv") and p.suffix not in (".py", ".pyc"):
            en_repo.add(p)
    print("lecturas en el repositorio:", sorted(x.relative_to(RAIZ).as_posix() for x in en_repo))
    assert en_repo <= permitidos, f"exportar lee además: {sorted(x.relative_to(RAIZ).as_posix() for x in en_repo - permitidos)}"
    assert {(PROCESADOS / "interacciones.parquet").resolve(), (RAIZ / "models" / "m3" / "red.pt").resolve()} <= en_repo


def test_fuga_exportar_py_no_nombra_salidas_prohibidas_ni_entrena():
    prohibidas, evaluacion = _guardas_de_fuga()
    texto = (RAIZ / "src" / "m3_recomendacion" / "exportar.py").read_text(encoding="utf-8")
    assert not [p for p in (*prohibidas, *evaluacion) if p in texto]
    for patron in (".ajustar(", "optim", ".backward(", "zero_grad", ".step(", ".train(", "requires_grad_(True)"):
        assert patron not in texto, f"exportar.py contiene {patron!r}"
    assert texto.count(".fit(") == 0 and texto.count("fit_transform(") == 1   # el único ajuste: t-SNE sobre los v_i


def test_fuga_los_pesos_cargados_son_red_pt_sin_gradiente(cargado, exportado):
    import torch
    ref = torch.load(RAIZ / "models" / "m3" / "red.pt", map_location="cpu", weights_only=True)
    sd = cargado.modelo.red.state_dict()
    assert set(sd) == set(ref) and all(torch.equal(sd[k], ref[k]) for k in ref)
    assert all(p.grad is None for p in cargado.modelo.red.parameters()) and not cargado.modelo.red.training


def test_fuga_historial_por_clave_origen_id_origen_es_train_mas_validacion(cuatro):
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    clave = {(int(r.usuario_id), int(r.destino_id)): (r.origen, int(r.id_origen), r.split) for r in inter.itertuples()}
    exportadas = set()
    for u in cuatro["usuarios"]["usuarios"]:
        for h in u["historial"]:
            origen, id_origen, split = clave[(int(u["id"]), int(h["destino_id"]))]
            assert split != "prueba" and h["origen"] == origen
            exportadas.add((origen, id_origen))
    conocidas = {(r.origen, int(r.id_origen)) for r in inter[inter["split"] != "prueba"].itertuples()}
    de_prueba = {(r.origen, int(r.id_origen)) for r in inter[inter["split"] == "prueba"].itertuples()}
    assert exportadas == conocidas and not exportadas & de_prueba and len(exportadas) == 1066 + 326


def test_fuga_el_acierto_del_top_k_exportado_es_el_de_la_semilla_0(cuatro):
    """Ni demasiado bueno ni excluyendo prueba: los aciertos del top-K exportado frente al destino de prueba coinciden con el
    acierto@K guardado de la semilla 0 (606 usuarios). Lee results/…/semillas/ SOLO aquí, nunca exportar.py."""
    inter = pd.read_parquet(PROCESADOS / "interacciones.parquet")
    prueba = inter[inter["split"] == "prueba"]
    assert prueba["usuario_id"].is_unique
    objetivo = {int(r.usuario_id): str(int(r.destino_id)) for r in prueba.itertuples()}
    top = {int(u["id"]): [f["destino_id"] for f in u["top_k"]] for u in cuatro["usuarios"]["usuarios"]}
    guardado = json.loads((RAIZ / "results" / "data" / "m3" / "semillas" / "red_seed0.json").read_text(encoding="utf-8"))
    for k in (1, 3, 5, 10):
        aciertos = sum(objetivo[u] in top[u][:k] for u in objetivo)
        print(f"K={k}: {aciertos}/{len(objetivo)} aciertos en el top-K exportado")
        assert aciertos == round(guardado["metricas"]["global"][f"acierto@{k}"] * len(objetivo))


def test_fuga_privacidad_ninguna_subcadena_de_nombres_correos_ni_resenas(carpetas):
    carpeta, ruta_2d = carpetas
    crudo_u, crudo_r = CRUDO_USUARIOS, RAIZ / "data" / "raw" / "m3" / "Final_Updated_Expanded_Reviews.csv"
    if not (crudo_u.exists() and crudo_r.exists()):
        pytest.skip("los CSV crudos de M3 no están (no se versionan)")
    u, r = pd.read_csv(crudo_u), pd.read_csv(crudo_r)
    prohibidas = set(u["Name"].astype(str)) | set(u["Email"].astype(str)) | set(r["ReviewText"].astype(str))
    for ruta in [carpeta / a for a in ARCHIVOS] + [ruta_2d]:
        texto = ruta.read_text(encoding="utf-8")
        halladas = sorted(p for p in prohibidas if p in texto)
        assert not halladas, f"{ruta.name} contiene texto de la fuente: {halladas[:5]}"
