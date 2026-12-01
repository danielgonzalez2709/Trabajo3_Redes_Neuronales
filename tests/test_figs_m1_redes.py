"""Pruebas de las figuras de las redes de M1 (AN-6, bloque A, Andrés).

Primero con archivos falsos pequeños (misma estructura que los reales, valores distinguibles) y después con los archivos reales de
`results/data/m1/`. Los textos se examinan interceptando `guardar_figura` (la `Figure` sigue viva) y cada comprobación está
pensada para poder fallar ante una mutación: cifra fija, otro origen, otra semilla, media en vez de mínimo-máximo, `h` como texto,
ensayo fallido borrado.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import matplotlib
import matplotlib.text

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from matplotlib.collections import PathCollection  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from src.comun.config import load_config  # noqa: E402
from src.m1_demanda import evaluacion as ev  # noqa: E402
from src.viz import figs_m1_redes as f  # noqa: E402
from src.viz.figs_m1_valor import ETIQUETA_MODELO  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
REAL = RAIZ / "results" / "data" / "m1"
DATOS_REALES = RAIZ / "data" / "processed" / "m1"
RUTAS = ["11001-15759", "11001-76001"]   # en orden de ruta_id (el que deben usar las figuras)
ORIGENES = ["2023-03-03", "2023-03-10", "2023-03-17"]
H = 30
N_SEM = 3
REDES = ["red_gru", "red_mlp"]
REFS = ["regresion_calendario", "ingenuo_estacional"]
BASE_MASE = {"red_gru": 1.10, "red_mlp": 1.20, "regresion_calendario": 1.30, "ingenuo_estacional": 1.50}
BASE_PIN90 = {"red_gru": 150.0, "red_mlp": 160.0, "regresion_calendario": 110.0, "ingenuo_estacional": 140.0}
SESGO = {"red_gru": 1.0, "red_mlp": 2.0, "regresion_calendario": 1.5, "ingenuo_estacional": 3.0}
PNGS_FALSOS = {"pronostico_vs_real", "error_horizonte", "arquitectura_gru", "arquitectura_mlp", "curvas_gru", "curvas_mlp",
               "busqueda", "cajas_semillas", "predichos_vs_observados", "peores_pronosticos", "sensibilidad_calendario",
               "prueba_completa", "mase_por_ruta"}


# ------------------------------------------------------------------------------------------------ archivos falsos
def _json(ruta: Path, obj) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj), encoding="utf-8")


def _pred(modelo: str) -> pd.DataFrame:
    filas = []
    for io, origen in enumerate(ORIGENES):
        for ir, ruta in enumerate(RUTAS):
            error = SESGO[modelo] * (1 + io + 3 * ir)
            for h in range(1, H + 1):
                y = 1000.0 + 40 * ir + 3 * h + 7 * io + (h % 5) * 11
                punto = y + error + (h % 3)
                fecha = (pd.Timestamp(origen) + pd.Timedelta(days=h)).date()  # como los parquet reales: datetime.date
                filas.append({"origen": pd.Timestamp(origen).date(), "ruta_id": ruta, "fecha": fecha,
                              "h": h, "y": y, "punto": punto,
                              "q0.5": punto - 5, "q0.75": punto + 10, "q0.9": punto + 30, "q0.95": punto + 50})
    return pd.DataFrame(filas)


def _pred_txt(modelo: str) -> pd.DataFrame:
    """Lo mismo que `_pred` con `origen` y `fecha` como texto ISO (para armar lo esperado)."""
    d = _pred(modelo)
    return d.assign(origen=d["origen"].astype(str), fecha=d["fecha"].astype(str))


def _metricas_ref(modelo: str) -> pd.DataFrame:
    filas = [(modelo, "TODAS", "h", str(h), "mase", BASE_MASE[modelo] + 0.002 * h, 40) for h in range(1, H + 1)]
    filas += [(modelo, "TODAS", "tramo", t, "mase", BASE_MASE[modelo], 40) for t in ("1-7", "8-14", "15-30")]
    filas += [(modelo, "TODAS", "total", "total", "mase", BASE_MASE[modelo], 40)]
    # una fila de h de otra ruta y de otra métrica, que la figura no debe usar
    filas += [(modelo, RUTAS[0], "h", "1", "mase", 99.0, 4), (modelo, "TODAS", "h", "1", "mae", 77.0, 40)]
    return pd.DataFrame(filas, columns=["modelo", "ruta_id", "agrupacion", "valor_agrupacion", "metrica", "valor", "n_dias"])


def _semilla(modelo: str, k: int) -> dict:
    por_ruta = {r: {"mase": BASE_MASE[modelo] + 0.1 * i + 0.02 * k, "cobertura_q0.9": 0.70 + 0.05 * i + 0.001 * k}
                for i, r in enumerate(RUTAS)}
    todas = {"mase": BASE_MASE[modelo] + 0.02 * k, "pinball_q0.9": BASE_PIN90[modelo] + 2 * k,
             "cobertura_q0.9": 0.95 + 0.001 * k, "cobertura_q0.95": 0.99 - 0.002 * k}
    dia = {"mase": [BASE_MASE[modelo] + 0.001 * h + 0.01 * k for h in range(1, H + 1)]}
    return {"modelo": modelo, "run_id": k, "semilla": 2026 + k, "estado": "completada", "mejor_epoca": 8 + 2 * k,
            "metricas": {"TODAS": todas, "por_ruta": por_ruta, "por_dia": {"TODAS": dia}}}


def _curva(modelo: str, k: int) -> dict:
    mejor = 8 + 2 * k
    parada = mejor + 5
    ep = np.arange(1, parada + 1)
    return {"modelo": modelo, "semilla": 2026 + k, "fin": "2022-09-30", "perdida_train": (50 - ep * 0.5 + k).tolist(),
            "perdida_val": (40 + 0.05 * (ep - mejor) ** 2 + k).tolist(), "mejor_epoca": mejor, "epoca_parada": parada,
            "paciencia": 5, "max_epocas": 200, "n_train": 100, "n_val": 378}


def _resumen_modelo(modelo: str, es_red: bool) -> dict:
    ks = range(N_SEM) if es_red else [0]
    semillas = [_semilla(modelo, k) for k in ks] if es_red else None

    def media(g):
        if not es_red:
            return g(_semilla(modelo, 0))
        return float(np.mean([g(s) for s in semillas]))

    def celda(g):
        return {"media": media(g)}

    todas = {m: celda(lambda s, m=m: s["metricas"]["TODAS"][m]) for m in ("mase", "pinball_q0.9", "cobertura_q0.9",
                                                                            "cobertura_q0.95")}
    por_ruta = {r: {"mase": celda(lambda s, r=r: s["metricas"]["por_ruta"][r]["mase"])} for r in RUTAS}
    return {"TODAS": todas, "por_ruta": por_ruta, "n_validas": len(list(ks)), "n_semillas": len(list(ks))}


def _ensayos(tipos, familia, n, fallido=False):
    ens = [{"numero": i, "params": {"modelo.tipo": tipos[i % len(tipos)], "perdida.familia": familia}, "estado": "completado",
            "valor": 1.30 - 0.01 * i} for i in range(n)]
    if fallido:
        ens.append({"numero": n, "params": {"modelo.tipo": tipos[0], "perdida.familia": familia}, "estado": "fallido",
                    "valor": None})
    return ens


def _hpo() -> dict:
    def fam(tipos, familia, n, ganadora, fallido):
        return {"ensayos": _ensayos(tipos, familia, n, fallido),
                "top3_reevaluacion": [{"numero": g, "estado": "completado", "mase_media": 1.2 - 0.01 * g,
                                       "desviacion": 0.03 + 0.001 * g,
                                       "semillas": [{}] * 5} for g in (ganadora, ganadora - 1, ganadora - 2)],
                "ganadora": {"numero": ganadora, "params": {"perdida.familia": familia, "modelo.tipo": tipos[0]},
                             "mase_media": 1.2 - 0.01 * ganadora, "desviacion": 0.03 + 0.001 * ganadora}}
    return {"presupuesto": {"mlp": {"n_configuraciones": 6, "tiempo_total_s": 600.0},
                            "secuencial": {"n_configuraciones": 7, "tiempo_total_s": 1800.0}},
            "familias": {"mlp": fam(["mlp"], "binomial_negativa", 6, 5, False),
                         "secuencial": fam(["gru", "lstm"], "poisson", 7, 6, True)}}


def _arquitectura(modelo: str) -> dict:
    cod = ([("codificador.recurrente", "GRU", ["lote", 56, 32], 100)] if modelo == "red_gru" else
           [("codificador.red.1.0", "Linear", ["lote", 32], 300), ("codificador.red.2.0", "Linear", ["lote", 32], 200)])
    otras = [("embedding", "Embedding", ["lote", 4], 24), ("decodificador.oculta", "Linear", ["lote", 30, 16], 50),
             ("decodificador.salida", "Linear", ["lote", 30, 5], 85), ("theta_ruta", "Parameter", ["lote"], 6)]
    capas = [{"nombre": n, "tipo": t, "forma_salida": f, "parametros": p} for n, t, f, p in [*cod, *otras]]
    return {"nombre": modelo, "n_parametros": sum(c["parametros"] for c in capas), "capas": capas,
            "formas": {"entrada": {"pasado": ["lote", 56, 4], "calendario": ["lote", 30, 13], "ruta": ["lote"],
                                   "escala": ["lote"]},
                       "salida": {"mu": ["lote", 30], "k": ["lote"], "cuantiles": ["lote", 30, 4]}},
            "activaciones": {"codificador": "ReLU", "salida": "softplus"},
            "config_modelo": {"tipo": modelo[4:], "capas": 2, "ventana": 56}, "dropout": 0.25}


def _sensibilidad() -> dict:
    fechas = [(pd.Timestamp(ORIGENES[-1]) + pd.Timedelta(days=h)).strftime("%Y-%m-%d") for h in range(1, H + 1)]
    base = {"punto": [1000.0 + h for h in range(H)], "q0.9": [1100.0 + h for h in range(H)]}
    alt = {"punto": [1000.0 + h - 5 for h in range(H)], "q0.9": [1100.0 + h for h in range(H)]}
    return {"modelo": "red_gru", "run_id": 0, "semilla": 2026, "origen": ORIGENES[-1], "horizonte": H, "cuantil": "q0.9",
            "alcance": "Se apagan las entradas de calendario solo en los 30 días futuros.", "fechas": fechas,
            "escenarios": [{"id": "sin_festivo", "etiqueta": "sin festivos", "columnas": ["festivo"],
                            "dias_activos": {RUTAS[0]: 3, RUTAS[1]: 0}, "dias_fuera_de_train": {RUTAS[0]: 0, RUTAS[1]: 0}},
                           {"id": "sin_fin_de_anio", "etiqueta": "sin fin de año", "columnas": ["fin_de_anio"],
                            "dias_activos": {RUTAS[0]: 0, RUTAS[1]: 0}, "dias_fuera_de_train": {RUTAS[0]: 0, RUTAS[1]: 0}},
                           {"id": "sin_vacaciones", "etiqueta": "sin vacaciones escolares", "columnas": ["vacaciones"],
                            "dias_activos": {RUTAS[0]: 4, RUTAS[1]: 2}, "dias_fuera_de_train": {RUTAS[0]: 3, RUTAS[1]: 1}}],
            "pronosticos": {RUTAS[0]: {"base": base, "sin_festivo": alt, "sin_vacaciones": alt},
                            RUTAS[1]: {"base": base, "sin_vacaciones": alt}},
            "diferencia_total_punto": {RUTAS[0]: {"sin_festivo": -123.0, "sin_fin_de_anio": 0.0, "sin_vacaciones": -50.0},
                                       RUTAS[1]: {"sin_festivo": 0.0, "sin_fin_de_anio": 0.0, "sin_vacaciones": -20.0}},
            "reproduccion_base": {}, "evidencia": {}}


def _escribir_demanda(datos: Path) -> None:
    datos.mkdir(parents=True, exist_ok=True)
    dias = pd.date_range("2023-01-01", "2023-04-30")
    filas = []
    for r in RUTAS:
        for i, d in enumerate(dias):
            falta = r == RUTAS[0] and d == pd.Timestamp("2023-03-10")
            filas.append({"ruta_id": r, "fecha": d.date(), "pasajeros": 0 if falta else 500 + i,
                          "sin_registro": bool(falta), "anomalo": False})
    pd.DataFrame(filas).to_parquet(datos / "demanda_diaria.parquet", index=False)
    cal = pd.DataFrame({"fecha": [d.date() for d in dias],
                        "fin_de_anio": [pd.Timestamp("2023-04-01") <= d <= pd.Timestamp("2023-04-05") for d in dias]})
    cal.to_parquet(datos / "calendario.parquet", index=False)


@pytest.fixture
def falsos(tmp_path):
    """(resultados, datos) falsos; además una carpeta `redes/` con trampas que ninguna figura debe leer."""
    res, datos = tmp_path / "res", tmp_path / "datos"
    _escribir_demanda(datos)
    res.mkdir(parents=True)
    todos = {m: True for m in REDES} | {m: False for m in REFS}
    for m in REDES + REFS:
        _pred(m).to_parquet(res / f"pred_test_{m}.parquet", index=False)
    for m in REFS:
        (res / "evaluacion").mkdir(parents=True, exist_ok=True)
        _metricas_ref(m).to_parquet(res / "evaluacion" / f"metricas_{m}.parquet", index=False)
    for m in REDES:
        for k in range(N_SEM):
            _json(res / "semillas" / f"{m}_seed{k}.json", _semilla(m, k))
            _json(res / "curvas" / f"{m}_seed{k}.json", _curva(m, k))
        _json(res / "arquitectura" / f"{m}.json", _arquitectura(m))
    _json(res / "summary.json", {"n_semillas": N_SEM, "modelos": {m: _resumen_modelo(m, es) for m, es in todos.items()},
                                 "comparacion": {"referencia": "regresion_calendario"}})
    _json(res / "mejor_red.json", {"modelo": "red_gru", "familia": "secuencial"})
    _json(res / "evaluacion" / "particion.json",
          {"fin_busqueda": "2022-09-30", "fin_entrenamiento": "2022-12-31", "horizonte": H,
           "origenes_validacion": ["2022-10-06", "2022-12-01"], "origenes_prueba": ORIGENES})
    _json(res / "hpo_ensayos.json", _hpo())
    _json(res / "sensibilidad_red.json", _sensibilidad())
    _json(res / "redes" / "validacion_red_gru.json", {"trampa": "no se debe leer"})
    (res / "redes" / "curvas.parquet").write_bytes(b"basura")
    return res, datos


# ------------------------------------------------------------------------------------------------ utilidades
@pytest.fixture
def capturar(monkeypatch):
    """Intercepta `guardar_figura`: devuelve la lista de (Figure, ruta) con las figuras aún vivas."""
    figuras = []

    def falso(fig, ruta, cerrar=True):
        figuras.append((fig, Path(ruta)))
        return Path(ruta)

    monkeypatch.setattr(f, "guardar_figura", falso)
    yield figuras
    plt.close("all")


def _todo(fig) -> str:
    """Todos los textos de la figura (títulos, ejes, leyendas, anotaciones, pie) con los espacios normalizados."""
    t = [x.get_text() for x in fig.texts] + [x.get_text() for x in fig.legends for x in x.get_texts()]
    if fig._suptitle is not None:
        t.append(fig._suptitle.get_text())
    for ax in fig.axes:
        t += [ax.get_title(), ax.get_title(loc="left"), ax.get_xlabel(), ax.get_ylabel()] + [x.get_text() for x in ax.texts]
        if ax.get_legend() is not None:
            t += [x.get_text() for x in ax.get_legend().get_texts()]
        t += [lab.get_text() for lab in ax.get_xticklabels()]
    return " ".join(" ".join(t).split())


def _titulo(ax) -> str:
    """Título (izquierdo o central) del eje con los espacios normalizados."""
    return " ".join((ax.get_title(loc="left") + " " + ax.get_title()).split())


def _dispersiones(ax) -> list:
    """Solo los `scatter` (PathCollection) de un eje, sin barras de error ni bandas."""
    return [c for c in ax.collections if isinstance(c, PathCollection)]


def _coma(x: float, dec: int) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def _llamar(nombre: str, res: Path, datos: Path, out: Path):
    """Llama a la función de la figura `nombre` con la firma que le corresponde."""
    tabla = {
        "pronostico_vs_real": lambda: f.fig_pronostico_vs_real(res, out, datos),
        "prueba_completa": lambda: f.fig_prueba_completa(res, out),
        "error_horizonte": lambda: f.fig_error_horizonte(res, out),
        "arquitectura_gru": lambda: f.fig_arquitectura(res, out, "red_gru"),
        "arquitectura_mlp": lambda: f.fig_arquitectura(res, out, "red_mlp"),
        "curvas_gru": lambda: f.fig_curvas(res, out, "red_gru"),
        "curvas_mlp": lambda: f.fig_curvas(res, out, "red_mlp"),
        "busqueda": lambda: f.fig_busqueda(res, out),
        "cajas_semillas": lambda: f.fig_cajas_semillas(res, out),
        "mase_por_ruta": lambda: f.fig_mase_por_ruta(res, out),
        "predichos_vs_observados": lambda: f.fig_predichos_vs_observados(res, out),
        "peores_pronosticos": lambda: f.fig_peores_pronosticos(res, out),
        "sensibilidad_calendario": lambda: f.fig_sensibilidad_calendario(res, out),
    }
    return tabla[nombre]()


def _figura(nombre, falsos_, tmp_path, capturar_):
    res, datos = falsos_
    capturar_.clear()
    ruta = _llamar(nombre, res, datos, tmp_path / "fig")
    assert len(capturar_) == 1
    return capturar_[0][0], ruta


# ------------------------------------------------------------------------------------------------ generales
@pytest.mark.parametrize("nombre", sorted(PNGS_FALSOS))
def test_cada_funcion_genera_su_png(nombre, falsos, tmp_path):
    res, datos = falsos
    ruta = _llamar(nombre, res, datos, tmp_path / "fig")
    assert ruta == tmp_path / "fig" / f"m1_redes_{nombre}.png"
    assert ruta.is_file() and ruta.stat().st_size > 5_000


def test_generar_devuelve_todas_las_figuras_en_orden(falsos, tmp_path):
    res, datos = falsos
    rutas = f.generar(res, tmp_path / "fig", datos)
    nombres = [r.name for r in rutas]
    assert set(nombres) == {f"m1_redes_{n}.png" for n in PNGS_FALSOS}
    assert len(nombres) == len(set(nombres))
    orden = [n.removeprefix("m1_redes_").removesuffix(".png") for n in nombres]
    assert orden.index("pronostico_vs_real") < orden.index("error_horizonte") < orden.index("arquitectura_gru")
    assert orden.index("cajas_semillas") < orden.index("predichos_vs_observados") < orden.index("peores_pronosticos")
    assert orden.index("sensibilidad_calendario") < orden.index("prueba_completa") < orden.index("mase_por_ruta")
    assert all(r.is_file() for r in rutas)


def test_el_modulo_no_importa_torch():
    codigo = "import sys, src.viz.figs_m1_redes; assert 'torch' not in sys.modules, 'importa torch'"
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, capture_output=True, text=True, check=False,
                       env={"PYTHONPATH": str(RAIZ), "PATH": ""})
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("borrar, comando", [
    ("summary.json", "run.py m1 --config configs/m1/experimento.yaml"),
    ("mejor_red.json", "run.py m1 --config configs/m1/experimento.yaml"),
    ("evaluacion/particion.json", "src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml"),
    ("hpo_ensayos.json", "run.py m1-hpo --config configs/m1/hpo.yaml"),
    ("sensibilidad_red.json", "src.m1_demanda.sensibilidad_red"),
    ("pred_test_red_gru.parquet", "run.py m1 --config configs/m1/experimento.yaml"),
    ("evaluacion/metricas_ingenuo_estacional.parquet", "src.m1_demanda.evaluacion --config configs/m1/evaluacion.yaml"),
])
def test_si_falta_un_archivo_el_error_dice_el_comando(borrar, comando, falsos, tmp_path):
    res, datos = falsos
    (res / borrar).unlink()
    with pytest.raises(FileNotFoundError, match=comando.replace(".", r"\.")):
        f.generar(res, tmp_path / "fig", datos)


def test_si_falta_un_dato_procesado_el_error_dice_el_comando(falsos, tmp_path):
    res, datos = falsos
    (datos / "calendario.parquet").unlink()
    with pytest.raises(FileNotFoundError, match="src.m1_demanda.calendario"):
        f.fig_pronostico_vs_real(res, tmp_path / "fig", datos)
    (datos / "demanda_diaria.parquet").unlink()
    with pytest.raises(FileNotFoundError, match="run.py m1-datos"):
        f.fig_pronostico_vs_real(res, tmp_path / "fig", datos)


def test_faltan_archivos_de_semillas_es_valueerror(falsos, tmp_path):
    res, datos = falsos
    (res / "semillas" / "red_mlp_seed2.json").unlink()
    with pytest.raises(ValueError, match="red_mlp"):
        f.fig_cajas_semillas(res, tmp_path / "fig")


def test_faltan_curvas_de_semillas_es_valueerror(falsos, tmp_path):
    res, datos = falsos
    (res / "curvas" / "red_gru_seed1.json").unlink()
    with pytest.raises(ValueError, match="red_gru"):
        f.fig_curvas(res, tmp_path / "fig", "red_gru")


def test_nunca_se_lee_la_carpeta_redes(falsos, tmp_path, monkeypatch):
    res, datos = falsos
    leidas: list[Path] = []
    json_original, parquet_original = f._leer_json, f._leer_parquet

    def espia_json(ruta, comando):
        leidas.append(Path(ruta))
        return json_original(ruta, comando)

    def espia_parquet(ruta, comando):
        leidas.append(Path(ruta))
        return parquet_original(ruta, comando)

    monkeypatch.setattr(f, "_leer_json", espia_json)
    monkeypatch.setattr(f, "_leer_parquet", espia_parquet)
    f.generar(res, tmp_path / "fig", datos)
    assert len(leidas) > 50  # el espía sí está viendo las lecturas
    assert not [p for p in leidas if p.is_relative_to(res) and "redes" in p.relative_to(res).parts]
    # y la carpeta falsa con basura no rompió nada: si se leyera, el parquet de basura lanzaría un error


# ------------------------------------------------------------------------------------------------ orden y artículos
def _rutas_de_titulos(fig) -> list[str]:
    return [_titulo(ax) for ax in fig.axes if _titulo(ax)]


def test_las_rutas_van_en_orden_de_ruta_id_en_todas_las_figuras(falsos, tmp_path, capturar):
    res, datos = falsos
    # se escriben al revés: ni el orden del archivo ni uno fijo en el código sirven
    pred = pd.read_parquet(res / "pred_test_red_gru.parquet").iloc[::-1]
    pred.to_parquet(res / "pred_test_red_gru.parquet", index=False)
    s = _sensibilidad()
    s["pronosticos"] = dict(reversed(list(s["pronosticos"].items())))
    _json(res / "sensibilidad_red.json", s)
    esperado = [f.NOMBRES[r] for r in sorted(RUTAS)]
    assert esperado == ["Bogotá a Sogamoso", "Bogotá a Cali"]
    for nombre in ("pronostico_vs_real", "prueba_completa", "sensibilidad_calendario"):
        fig, _ = _figura(nombre, falsos, tmp_path, capturar)
        assert _rutas_de_titulos(fig)[:2] == esperado, nombre
    fig, _ = _figura("mase_por_ruta", falsos, tmp_path, capturar)
    assert [t.get_text().replace("\n", " ") for t in fig.axes[0].get_xticklabels()] == esperado
    fig, _ = _figura("predichos_vs_observados", falsos, tmp_path, capturar)
    assert [t.get_text() for t in fig.legends[0].get_texts()] == esperado


def test_titulos_con_articulo_la_gru_la_mlp(falsos, tmp_path, capturar):
    res, _ = falsos
    for nombre, red, art in (("pronostico_vs_real", "red_gru", "de la GRU"), ("prueba_completa", "red_gru", "de la GRU"),
                             ("curvas_mlp", "red_mlp", "de la MLP"), ("arquitectura_mlp", "red_mlp", "de la MLP"),
                             ("peores_pronosticos", "red_gru", "de la GRU"), ("sensibilidad_calendario", "red_gru", "de la GRU")):
        fig, _ = _figura(nombre, falsos, tmp_path, capturar)
        titulo = " ".join(fig._suptitle.get_text().split())
        assert art in titulo and f"de {f._etiqueta(red)}" not in titulo, (nombre, titulo)
    assert f._con_art("red_xyz") == "red_xyz"   # un modelo sin artículo conocido va con su rótulo


# ------------------------------------------------------------------------------------------------ F1
def test_f1_la_mejor_red_sale_de_mejor_red_json(falsos, tmp_path, capturar):
    res, datos = falsos
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert "GRU" in _todo(fig) and "MLP" not in _todo(fig)
    _json(res / "mejor_red.json", {"modelo": "red_mlp"})
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert "MLP" in _todo(fig) and "GRU" not in _todo(fig)


def test_f1_los_puntos_son_los_de_la_red_elegida(falsos, tmp_path, capturar):
    res, _ = falsos
    for modelo in REDES:
        _json(res / "mejor_red.json", {"modelo": modelo})
        fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
        ax = fig.axes[0]
        d = _pred_txt(modelo).query("origen == @ORIGENES[-1] and ruta_id == @RUTAS[0]")
        esperado = d.sort_values("h")["punto"].to_numpy()
        series = [linea.get_ydata() for linea in ax.lines if len(linea.get_ydata()) == H]
        assert any(np.allclose(s, esperado) for s in series), modelo


def test_f1_el_origen_sale_de_particion_json(falsos, tmp_path, capturar):
    res, _ = falsos
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert ORIGENES[-1] in _todo(fig)
    _json(res / "evaluacion" / "particion.json",
          {"fin_busqueda": "2022-09-30", "fin_entrenamiento": "2022-12-31", "horizonte": H, "origenes_validacion": ["2022-12-01"],
           "origenes_prueba": ORIGENES[:-1]})
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert ORIGENES[-2] in _todo(fig) and ORIGENES[-1] not in _todo(fig)


def test_f1_historia_60_dias_sin_los_dias_sin_registro(falsos, tmp_path, capturar):
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    ax = fig.axes[0]  # primera ruta: 2023-03-10 es sin_registro
    historia = [linea for linea in ax.lines if len(linea.get_xdata()) == 59][0]  # 60 días menos el día sin registro
    fechas = pd.to_datetime(historia.get_xdata())
    assert pd.Timestamp("2023-03-10") not in set(fechas)
    assert fechas.min() == pd.Timestamp(ORIGENES[-1]) - pd.Timedelta(days=59) and fechas.max() == pd.Timestamp(ORIGENES[-1])
    otra = fig.axes[1]  # la segunda ruta no tiene huecos: 60 puntos
    assert any(len(linea.get_xdata()) == 60 for linea in otra.lines)


def test_f1_sombrea_fin_de_anio_solo_donde_hay(falsos, tmp_path, capturar):
    res, datos = falsos
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert all(len(ax.patches) == 1 for ax in fig.axes[:2])
    cal = pd.read_parquet(datos / "calendario.parquet")
    cal["fin_de_anio"] = False
    cal.to_parquet(datos / "calendario.parquet", index=False)
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert all(len(ax.patches) == 0 for ax in fig.axes[:2])


def test_f1_pie_usa_las_cifras_de_los_archivos(falsos, tmp_path, capturar):
    res, _ = falsos
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    texto = _todo(fig)
    seed0 = _semilla("red_gru", 0)["metricas"]["TODAS"]["mase"]
    media = np.mean([_semilla("red_gru", k)["metricas"]["TODAS"]["mase"] for k in range(N_SEM)])
    for cifra in (_coma(seed0, 3), _coma(media, 3), _coma(BASE_MASE["regresion_calendario"], 3)):
        assert cifra in texto
    assert "semilla 0" in texto
    assert "semilla 0: 0,950 y 0,990" in texto and "media de 3 semillas: 0,951 y 0,988" in texto
    assert "menor cobertura del P90 en la semilla 0 es Bogotá a Sogamoso (0,700)" in texto
    assert "pero no en todas las rutas" in texto
    nuevo = _semilla("red_gru", 0)
    nuevo["metricas"]["TODAS"]["mase"] = 1.2346
    _json(res / "semillas" / "red_gru_seed0.json", nuevo)
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert "1,235" in _todo(fig) and _coma(seed0, 3) not in _todo(fig)


@pytest.mark.parametrize("archivo, cambio, esperado", [
    ("seed0", lambda d: d["metricas"]["TODAS"].__setitem__("cobertura_q0.9", 0.9123), "0,912 y 0,990"),
    ("seed0", lambda d: d["metricas"]["TODAS"].__setitem__("cobertura_q0.95", 0.9777), "0,950 y 0,978"),
    ("seed0", lambda d: d["metricas"]["por_ruta"][RUTAS[1]].__setitem__("cobertura_q0.9", 0.5512),
     "Bogotá a Cali (0,551)"),
    ("summary", lambda d: d["modelos"]["red_gru"]["TODAS"]["cobertura_q0.9"].__setitem__("media", 0.9321), "0,932 y 0,988"),
    ("summary", lambda d: d["modelos"]["red_gru"]["TODAS"]["cobertura_q0.95"].__setitem__("media", 0.9444), "0,951 y 0,944"),
])
def test_f1_cada_cifra_de_cobertura_sale_de_su_archivo(archivo, cambio, esperado, falsos, tmp_path, capturar):
    res, _ = falsos
    ruta = res / "semillas" / "red_gru_seed0.json" if archivo == "seed0" else res / "summary.json"
    d = json.loads(ruta.read_text())
    cambio(d)
    _json(ruta, d)
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert esperado in _todo(fig)


def test_f1_sobrecubren_se_calcula_de_las_coberturas(falsos, tmp_path, capturar):
    res, _ = falsos
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert "sobrecubren" in _todo(fig)
    d = json.loads((res / "semillas" / "red_gru_seed0.json").read_text())
    d["metricas"]["TODAS"]["cobertura_q0.9"] = 0.80
    _json(res / "semillas" / "red_gru_seed0.json", d)
    fig, _ = _figura("pronostico_vs_real", falsos, tmp_path, capturar)
    assert "sobrecubren" not in _todo(fig)


# ------------------------------------------------------------------------------------------------ F1b
def test_f1b_pega_los_primeros_siete_dias_de_cada_origen(falsos, tmp_path, capturar):
    fig, _ = _figura("prueba_completa", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    longitudes = {len(linea.get_xdata()) for linea in ax.lines}
    assert len(ORIGENES) * 7 in longitudes
    real = [linea for linea in ax.lines if len(linea.get_xdata()) == len(ORIGENES) * 7]
    esperado = _pred_txt("red_gru").query("ruta_id == @RUTAS[0] and h <= 7").sort_values("fecha")["y"].to_numpy()
    assert any(np.allclose(linea.get_ydata(), esperado) for linea in real)


def test_f1b_con_un_hueco_en_los_dias_es_valueerror(falsos, tmp_path):
    res, _ = falsos
    pred = pd.read_parquet(res / "pred_test_red_gru.parquet")
    quitar = (pred["origen"].astype(str) == ORIGENES[1]) & (pred["ruta_id"] == RUTAS[0]) & (pred["h"] == 3)
    pred[~quitar].to_parquet(res / "pred_test_red_gru.parquet", index=False)
    with pytest.raises(ValueError, match="hueco"):
        f.fig_prueba_completa(res, tmp_path / "fig")


def test_f1b_con_origenes_no_semanales_es_valueerror(falsos, tmp_path):
    res, _ = falsos
    pred = pd.read_parquet(res / "pred_test_red_gru.parquet")
    pred["origen"] = pred["origen"].map(lambda o: pd.Timestamp("2023-03-11").date() if str(o) == ORIGENES[1] else o)
    pred.to_parquet(res / "pred_test_red_gru.parquet", index=False)
    with pytest.raises(ValueError):
        f.fig_prueba_completa(res, tmp_path / "fig")


# ------------------------------------------------------------------------------------------------ F2
def _linea(ax, empieza_con: str):
    return [linea for linea in ax.lines if linea.get_label().startswith(empieza_con)][0]


def test_f2_h_se_ordena_como_numero_y_toma_el_valor_de_su_fila(falsos, tmp_path, capturar):
    fig, _ = _figura("error_horizonte", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    for ref in REFS:
        linea = _linea(ax, ETIQUETA_MODELO[ref])
        assert list(linea.get_xdata()) == list(range(1, H + 1))
        esperado = [BASE_MASE[ref] + 0.002 * h for h in range(1, H + 1)]
        assert np.allclose(linea.get_ydata(), esperado)  # no toma la fila de otra ruta (99) ni de otra métrica (77)


def test_f2_redes_media_de_semillas_y_banda_minimo_maximo(falsos, tmp_path, capturar):
    fig, _ = _figura("error_horizonte", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    for red in REDES:
        todas = np.array([_semilla(red, k)["metricas"]["por_dia"]["TODAS"]["mase"] for k in range(N_SEM)])
        assert np.allclose(_linea(ax, ETIQUETA_MODELO[red]).get_ydata(), todas.mean(axis=0))
        # la banda de la red: su vértice más bajo es el mínimo y el más alto el máximo entre semillas (no la media)
        assert any(np.isclose(c.get_paths()[0].vertices[:, 1].min(), todas.min())
                   and np.isclose(c.get_paths()[0].vertices[:, 1].max(), todas.max()) for c in ax.collections), red


def test_f2_cortes_de_tramo_en_7_y_14_leidos_de_los_archivos(falsos, tmp_path, capturar):
    fig, _ = _figura("error_horizonte", falsos, tmp_path, capturar)
    xs = sorted(linea.get_xdata()[0] for linea in fig.axes[0].lines if len(set(linea.get_xdata())) == 1)
    assert xs == [7.5, 14.5]


def test_f2_dice_el_dia_de_la_semana_solo_si_es_el_mismo(falsos, tmp_path, capturar):
    res, _ = falsos
    fig, _ = _figura("error_horizonte", falsos, tmp_path, capturar)
    texto = _todo(fig)
    assert "caen en viernes" in texto and "van juntos" in texto and "no es efecto del horizonte por sí solo" in texto
    part = json.loads((res / "evaluacion" / "particion.json").read_text())
    part["origenes_prueba"] = [*ORIGENES[:-1], "2023-03-18"]
    _json(res / "evaluacion" / "particion.json", part)
    fig, _ = _figura("error_horizonte", falsos, tmp_path, capturar)
    assert "van juntos" not in _todo(fig) and "caen en" not in _todo(fig)


def test_f2_titulo_y_pie_con_numero_de_semillas_leido(falsos, tmp_path, capturar):
    fig, _ = _figura("error_horizonte", falsos, tmp_path, capturar)
    assert f"media de {N_SEM} semillas" in _todo(fig)
    assert "Fuente" in _todo(fig)


# ------------------------------------------------------------------------------------------------ F3
def _cajas(ax) -> dict[str, tuple[float, float, float, float]]:
    """{primera línea del texto (sin « · tipo»): (x0, x1, y0, y1)}: cada texto del diagrama con la caja que lo contiene."""
    parches = [p for p in ax.patches if isinstance(p, FancyBboxPatch)]
    cajas = {}
    for texto in ax.texts:
        if isinstance(texto, matplotlib.text.Annotation) or not texto.get_text():
            continue
        x, y = texto.get_position()
        for p in parches:
            if p.get_x() <= x <= p.get_x() + p.get_width() and p.get_y() <= y <= p.get_y() + p.get_height():
                cajas[texto.get_text().split("\n")[0].split(" · ")[0]] = (p.get_x(), p.get_x() + p.get_width(), p.get_y(),
                                                                         p.get_y() + p.get_height())
                break
    return cajas


def _dentro(punto, caja, tol: float = 1e-6) -> bool:
    x, y = punto
    return caja[0] - tol <= x <= caja[1] + tol and caja[2] - tol <= y <= caja[3] + tol


def _hay_flecha(ax, origen: str, destino: str) -> bool:
    """¿Hay una flecha cuya cola está en la caja `origen` y cuya punta está en la caja `destino`?"""
    cajas = _cajas(ax)
    flechas = [a for a in ax.texts if isinstance(a, matplotlib.text.Annotation)]
    return any(_dentro(a.xyann, cajas[origen]) and _dentro(a.xy, cajas[destino]) for a in flechas)


def _flechas(ax) -> list:
    return [a for a in ax.texts if isinstance(a, matplotlib.text.Annotation)]


UNION = f.UNION


def test_f3_el_pie_dice_que_la_escala_multiplica_las_salidas(falsos, tmp_path, capturar):
    fig, _ = _figura("arquitectura_gru", falsos, tmp_path, capturar)
    assert "mu y cuantiles se multiplican por la escala" in " ".join(" ".join(x.get_text() for x in fig.texts).split())


def test_f3_flechas_entre_capas_consecutivas_y_por_la_primera_y_ultima_del_grupo(falsos, tmp_path, capturar):
    fig, _ = _figura("arquitectura_mlp", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    assert _hay_flecha(ax, "codificador.red.1.0", "codificador.red.2.0")        # capas consecutivas del codificador
    assert _hay_flecha(ax, "decodificador.oculta", "decodificador.salida")      # y del decodificador
    assert not _hay_flecha(ax, "decodificador.salida", "decodificador.oculta")  # en el sentido del JSON
    assert _hay_flecha(ax, "pasado", "codificador.red.1.0")                     # pasado entra por la primera
    assert _hay_flecha(ax, "codificador.red.2.0", UNION)                        # el contexto sale de la última
    assert not _hay_flecha(ax, "codificador.red.1.0", UNION)
    assert _hay_flecha(ax, UNION, "decodificador.oculta")                       # la unión entra por la PRIMERA del decodificador
    assert not _hay_flecha(ax, UNION, "decodificador.salida")
    for salida in ("mu", "cuantiles"):                                          # y mu/cuantiles salen de la ÚLTIMA
        assert _hay_flecha(ax, "decodificador.salida", salida)
        assert not _hay_flecha(ax, "decodificador.oculta", salida)
    assert _hay_flecha(ax, "theta_ruta", "k") and _hay_flecha(ax, "ruta", "embedding") and _hay_flecha(ax, "embedding", UNION)
    assert _hay_flecha(ax, "escala", UNION) and _hay_flecha(ax, "calendario", UNION)
    # total: 11 de las conexiones entre grupos + una por cada par de capas consecutivas de cada grupo (1 + 1 en el falso)
    assert len(_flechas(ax)) == 11 + 1 + 1


def test_f3_el_contexto_dice_estado_del_ultimo_dia_solo_si_el_codificador_es_recurrente(falsos, tmp_path, capturar):
    fig, _ = _figura("arquitectura_gru", falsos, tmp_path, capturar)
    assert "contexto: estado del último día" in _todo(fig)
    fig, _ = _figura("arquitectura_mlp", falsos, tmp_path, capturar)
    assert "estado del último día" not in _todo(fig)


def test_f3_es_un_diagrama_con_flechas_formas_capas_y_total(falsos, tmp_path, capturar):
    fig, _ = _figura("arquitectura_mlp", falsos, tmp_path, capturar)
    texto = _todo(fig)
    arq = _arquitectura("red_mlp")
    assert all(c["nombre"] in texto and c["tipo"] in texto for c in arq["capas"])
    pos = [texto.index(n) for n in ("codificador.red.1.0", "codificador.red.2.0")]
    assert pos == sorted(pos)  # dentro de un grupo se conserva el orden del JSON
    for forma in ("(lote, 30, 5)", "(lote, 56, 4)", "(lote, 30, 13)", "(lote, 30, 4)", "(lote, 56, 4)", "(lote, 32)"):
        assert forma in texto
    assert f"{arq['n_parametros']} parámetros entrenables" in texto and "parámetros: 300" in texto  # sin separador de miles
    assert "ReLU" in texto and "softplus" in texto and "0,250" in texto and "(MLP, 2 capas)" in texto
    assert "no es un diagrama" not in texto and "RedDemanda._entradas_decodificador" in texto


@pytest.mark.parametrize("nombre", ["raro.capa", "decoder.x"])
def test_f3_un_prefijo_desconocido_es_valueerror_y_no_desaparece(nombre, falsos, tmp_path):
    res, _ = falsos
    arq = _arquitectura("red_gru")
    arq["capas"].append({"nombre": nombre, "tipo": "Linear", "forma_salida": ["lote", 1], "parametros": 0})
    _json(res / "arquitectura" / "red_gru.json", arq)
    with pytest.raises(ValueError, match="prefijo desconocido"):
        f.fig_arquitectura(res, tmp_path / "fig", "red_gru")


def test_f3_una_entrada_sin_conexion_conocida_es_valueerror(falsos, tmp_path):
    res, _ = falsos
    arq = _arquitectura("red_gru")
    arq["formas"]["entrada"]["otra"] = ["lote", 1]
    _json(res / "arquitectura" / "red_gru.json", arq)
    with pytest.raises(ValueError, match="otra"):
        f.fig_arquitectura(res, tmp_path / "fig", "red_gru")


def test_f3_el_total_del_titulo_es_el_del_archivo_con_miles(falsos, tmp_path, capturar):
    res, _ = falsos
    arq = _arquitectura("red_gru")
    arq["capas"][0]["parametros"] = 12_345
    arq["n_parametros"] = 12_345 + sum(c["parametros"] for c in arq["capas"][1:])
    _json(res / "arquitectura" / "red_gru.json", arq)
    fig, _ = _figura("arquitectura_gru", falsos, tmp_path, capturar)
    assert "12 510 parámetros" in _todo(fig) and "parámetros: 12 345" in _todo(fig)


def test_f3_si_la_suma_no_cuadra_es_valueerror(falsos, tmp_path):
    res, _ = falsos
    arq = _arquitectura("red_gru")
    arq["n_parametros"] += 1
    _json(res / "arquitectura" / "red_gru.json", arq)
    with pytest.raises(ValueError, match="n_parametros"):
        f.fig_arquitectura(res, tmp_path / "fig", "red_gru")


# ------------------------------------------------------------------------------------------------ F4
def test_f4_panel1_semilla0_con_mejor_epoca_parada_y_paciencia(falsos, tmp_path, capturar):
    fig, _ = _figura("curvas_gru", falsos, tmp_path, capturar)
    ax1, ax2 = fig.axes[:2]
    c0 = _curva("red_gru", 0)
    verticales = {linea.get_xdata()[0]: linea for linea in ax1.lines if len(set(linea.get_xdata())) == 1}
    assert c0["mejor_epoca"] in verticales and c0["epoca_parada"] in verticales
    assert verticales[c0["mejor_epoca"]].get_linestyle() == "--" and verticales[c0["epoca_parada"]].get_linestyle() == ":"
    leyenda = " ".join(t.get_text() for t in ax1.get_legend().get_texts())
    assert f"paciencia {c0['paciencia']}" in leyenda.lower()
    curvas = [linea for linea in ax1.lines if len(linea.get_xdata()) == len(c0["perdida_train"])]
    assert any(np.allclose(linea.get_ydata(), c0["perdida_train"]) for linea in curvas)
    assert any(np.allclose(linea.get_ydata(), c0["perdida_val"]) for linea in curvas)


def test_f4_panel2_tiene_una_curva_y_un_punto_por_semilla_y_el_rango(falsos, tmp_path, capturar):
    fig, _ = _figura("curvas_gru", falsos, tmp_path, capturar)
    ax2 = fig.axes[1]
    finas = [linea for linea in ax2.lines if len(linea.get_xdata()) > 5]
    assert len(finas) == N_SEM
    puntos = [c for c in _dispersiones(ax2) if len(c.get_offsets()) == N_SEM]
    assert puntos
    xs = sorted(puntos[0].get_offsets()[:, 0])
    assert xs == [_curva("red_gru", k)["mejor_epoca"] for k in range(N_SEM)]
    assert "entre 8 y 12" in _titulo(ax2)


def test_f4_eje_y_con_la_familia_de_la_red_de_hpo_y_sin_peso_inventado(falsos, tmp_path, capturar):
    res, _ = falsos
    fig, _ = _figura("curvas_gru", falsos, tmp_path, capturar)
    etiqueta = fig.axes[0].get_ylabel()
    assert "Poisson" in etiqueta and "pinball" in etiqueta and "binomial" not in etiqueta
    fig, _ = _figura("curvas_mlp", falsos, tmp_path, capturar)
    assert "binomial negativa" in fig.axes[0].get_ylabel()
    hpo = _hpo()
    hpo["familias"]["secuencial"]["ganadora"]["params"]["perdida.familia"] = "binomial_negativa"
    _json(res / "hpo_ensayos.json", hpo)
    fig, _ = _figura("curvas_gru", falsos, tmp_path, capturar)
    assert "binomial negativa" in fig.axes[0].get_ylabel()
    assert "ponderada" in fig.axes[0].get_ylabel()  # el peso no está en los JSON: no se inventa


def test_f4_el_peso_del_pinball_no_se_busca_en_los_json_el_rotulo_es_fijo(falsos, tmp_path, capturar):
    """El peso no está en los JSON oficiales: aunque aparezca uno en `arquitectura/`, el rótulo no lo toma (sin búsqueda)."""
    res, _ = falsos
    arq = _arquitectura("red_gru")
    arq["config_modelo"]["peso_cuantiles"] = 0.25
    _json(res / "arquitectura" / "red_gru.json", arq)
    fig, _ = _figura("curvas_gru", falsos, tmp_path, capturar)
    assert "pinball ponderada" in fig.axes[0].get_ylabel() and "0,25" not in fig.axes[0].get_ylabel()


def test_f4_si_hpo_no_tiene_la_red_es_valueerror(falsos, tmp_path):
    res, _ = falsos
    hpo = _hpo()
    hpo["familias"]["secuencial"]["ganadora"]["params"]["modelo.tipo"] = "lstm"
    _json(res / "hpo_ensayos.json", hpo)
    with pytest.raises(ValueError, match="gru"):
        f.fig_curvas(res, tmp_path / "fig", "red_gru")


def test_f4_pie_con_fechas_n_val_y_aclaraciones(falsos, tmp_path, capturar):
    fig, _ = _figura("curvas_gru", falsos, tmp_path, capturar)
    texto = _todo(fig)
    assert "2022-09-30" in texto and "2022-12-01" in texto and "2022-12-31" in texto
    assert "378" in texto and "diarios" in texto
    assert "no son directamente comparables" in texto and f"{_curva('red_gru', 0)['mejor_epoca']} épocas" in texto


def test_f4_el_n_val_del_pie_sale_del_archivo(falsos, tmp_path, capturar):
    res, _ = falsos
    curva = _curva("red_gru", 0)
    curva["n_val"] = 411
    _json(res / "curvas" / "red_gru_seed0.json", curva)
    texto = _todo(_figura("curvas_gru", falsos, tmp_path, capturar)[0])
    assert "411 ejemplos" in texto and "378" not in texto


# ------------------------------------------------------------------------------------------------ F5
def test_f5_un_panel_por_familia_con_presupuesto_leido(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    a1, a2 = fig.axes[:2]
    assert _titulo(a1).startswith("Familia MLP:") and "6 configuraciones" in _titulo(a1) and "10 min" in _titulo(a1)
    assert _titulo(a2).startswith("Familia secuencial (GRU y LSTM):")
    assert "7 configuraciones" in _titulo(a2) and "30 min" in _titulo(a2)


def test_f5_ganadora_en_su_numero_y_mase_media(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    for ax, (numero, mase) in zip(fig.axes[:2], [(5, 1.2 - 0.05), (6, 1.2 - 0.06)]):
        estrellas = [linea for linea in ax.lines if linea.get_marker() == "*"]
        assert len(estrellas) == 1
        assert list(estrellas[0].get_xdata()) == [numero] and np.allclose(estrellas[0].get_ydata(), [mase])


def test_f5_top3_con_barras_de_desviacion_y_leyenda_con_el_numero_de_semillas(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    ax = fig.axes[1]
    assert len(ax.containers) == 3
    leyenda = " ".join(t.get_text() for t in ax.get_legend().get_texts())
    assert "5 semillas" in leyenda and "desviación" in leyenda


def test_f5_gru_y_lstm_con_color_distinto_y_el_ensayo_fallido_se_marca_aparte(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    ax = fig.axes[1]
    etiquetas = [t.get_text() for t in ax.get_legend().get_texts()]
    assert any("GRU" in e for e in etiquetas) and any("LSTM" in e for e in etiquetas)
    assert any("no completado" in e for e in etiquetas)
    colores = {tuple(np.round(c.get_facecolor()[0], 3)) for c in _dispersiones(ax) if len(c.get_offsets()) > 0}
    assert len(colores) == 3  # gru, lstm y el marcador del ensayo no completado
    assert any(c.get_paths()[0] is not None and len(c.get_offsets()) == 1 for c in _dispersiones(ax))  # el fallido
    assert not any("no completado" in t.get_text() for t in fig.axes[0].get_legend().get_texts())  # mlp no tiene


def _puntos(ax) -> int:
    return sum(len(c.get_offsets()) for c in _dispersiones(ax))


def test_f5_dibuja_un_punto_por_ensayo_tambien_los_no_completados(falsos, tmp_path, capturar):
    res, _ = falsos
    hpo = _hpo()
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    assert [_puntos(ax) for ax in fig.axes[:2]] == [len(fam["ensayos"]) for fam in hpo["familias"].values()] == [6, 8]
    # la medida distingue: sin el ensayo fallido (la mutación «ensayo no completado borrado») la cuenta baja
    ensayos = hpo["familias"]["secuencial"]["ensayos"]
    hpo["familias"]["secuencial"]["ensayos"] = [e for e in ensayos if e["estado"] == "completado"]
    _json(res / "hpo_ensayos.json", hpo)
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    assert [_puntos(ax) for ax in fig.axes[:2]] == [6, 7]


def test_f5_un_ensayo_sin_valor_no_inventa_un_numero_en_el_eje(falsos, tmp_path, capturar):
    """El no completado SIN valor va en el borde inferior (transform mezclado): su y no entra en el eje de datos."""
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    ax = fig.axes[1]
    sin_valor = [c for c in _dispersiones(ax) if len(c.get_offsets()) == 1 and c.get_offsets()[0, 1] == f.BORDE_INFERIOR]
    assert len(sin_valor) == 1
    assert ax.get_ylim()[0] > 1.0                          # un 0,02 inventado habría arrastrado el eje hasta ahí
    assert any("sin valor" in t.get_text() for t in ax.get_legend().get_texts())


def test_f5_un_ensayo_no_completado_con_valor_va_en_su_valor_y_aparte(falsos, tmp_path, capturar):
    res, _ = falsos
    hpo = _hpo()
    hpo["familias"]["mlp"]["ensayos"].append({"numero": 6, "params": {"modelo.tipo": "mlp", "perdida.familia": "poisson"},
                                              "estado": "fallido", "valor": 1.31})
    _json(res / "hpo_ensayos.json", hpo)
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    marcas = [c for c in _dispersiones(ax) if len(c.get_offsets()) == 1 and tuple(c.get_offsets()[0]) == (6, 1.31)]
    assert len(marcas) == 1 and _puntos(ax) == 7
    assert any("no completado" in t.get_text() and "sin valor" not in t.get_text() for t in ax.get_legend().get_texts())


def test_f5_el_cuadrado_del_top3_queda_sobre_la_estrella(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    for ax in fig.axes[:2]:
        estrella = [linea for linea in ax.lines if linea.get_marker() == "*"][0]
        cuadrados = [c.lines[0] for c in ax.containers]
        assert max(c.get_zorder() for c in cuadrados) > estrella.get_zorder()
        assert max(c.get_markersize() for c in cuadrados) > estrella.get_markersize()


def test_f5_el_pie_dice_que_la_mase_de_validacion_es_optimista(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    assert "optimista" in _todo(fig) and "no se compara con la prueba" in _todo(fig)


def test_f5_escalon_del_mejor_hasta_este_ensayo(falsos, tmp_path, capturar):
    fig, _ = _figura("busqueda", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    escalon = [linea for linea in ax.lines if linea.get_drawstyle().startswith("steps")]
    assert len(escalon) == 1
    y = list(escalon[0].get_ydata())
    assert y == sorted(y, reverse=True) and np.isclose(y[-1], 1.30 - 0.05)


# ------------------------------------------------------------------------------------------------ F6
def test_f6_dos_paneles_con_los_30_puntos_y_las_referencias(falsos, tmp_path, capturar):
    fig, _ = _figura("cajas_semillas", falsos, tmp_path, capturar)
    a1, a2 = fig.axes[:2]
    for ax in (a1, a2):
        puntos = [c for c in _dispersiones(ax) if len(c.get_offsets()) == N_SEM]
        assert len(puntos) == 2
    horizontales = {round(float(linea.get_ydata()[0]), 6) for linea in a1.lines if len(set(linea.get_ydata())) == 1}
    assert BASE_MASE["regresion_calendario"] in horizontales and BASE_MASE["ingenuo_estacional"] in horizontales
    horizontales2 = {round(float(linea.get_ydata()[0]), 6) for linea in a2.lines if len(set(linea.get_ydata())) == 1}
    assert BASE_PIN90["regresion_calendario"] in horizontales2


def test_f6_titulo_del_p90_dice_media_y_cuantas_semillas_quedan_por_encima(falsos, tmp_path, capturar):
    res, _ = falsos
    fig, _ = _figura("cajas_semillas", falsos, tmp_path, capturar)
    titulo = _titulo(fig.axes[1])
    assert "media" in titulo and "por encima, peor" in titulo
    assert titulo.count("3 de 3 semillas por encima") == 2
    media_gru = np.mean([_semilla("red_gru", k)["metricas"]["TODAS"]["pinball_q0.9"] for k in range(N_SEM)])
    assert _coma(media_gru, 1) in titulo and _coma(BASE_PIN90["regresion_calendario"], 1) in titulo
    # una semilla de la MLP por debajo de la regresión: la media sube/baja y la cuenta cambia (2 de 3)
    d = _semilla("red_mlp", 0)
    d["metricas"]["TODAS"]["pinball_q0.9"] = 50.0
    _json(res / "semillas" / "red_mlp_seed0.json", d)
    resumen = json.loads((res / "summary.json").read_text())
    resumen["modelos"]["red_mlp"]["TODAS"]["pinball_q0.9"]["media"] = float(np.mean([
        50.0, *[_semilla("red_mlp", k)["metricas"]["TODAS"]["pinball_q0.9"] for k in (1, 2)]]))
    _json(res / "summary.json", resumen)
    fig, _ = _figura("cajas_semillas", falsos, tmp_path, capturar)
    titulo = _titulo(fig.axes[1])
    assert "MLP: media" in titulo and "2 de 3 semillas por encima" in titulo and "3 de 3 semillas por encima" in titulo
    # la media de una red por debajo de la regresión cambia el texto
    resumen["modelos"]["regresion_calendario"]["TODAS"]["pinball_q0.9"]["media"] = 500.0
    _json(res / "summary.json", resumen)
    fig, _ = _figura("cajas_semillas", falsos, tmp_path, capturar)
    titulo = _titulo(fig.axes[1])
    assert "por encima" not in titulo.replace("semillas por encima", "") and "por debajo, mejor" in titulo
    assert "0 de 3 semillas por encima" in titulo and "500,0" in titulo


def test_f6_si_la_media_no_es_la_del_summary_es_valueerror(falsos, tmp_path):
    res, _ = falsos
    resumen = json.loads((res / "summary.json").read_text())
    resumen["modelos"]["red_gru"]["TODAS"]["mase"]["media"] += 1e-6
    _json(res / "summary.json", resumen)
    with pytest.raises(ValueError, match="media"):
        f.fig_cajas_semillas(res, tmp_path / "fig")


def test_f6_toma_la_cifra_de_cada_semilla_no_la_media(falsos, tmp_path, capturar):
    fig, _ = _figura("cajas_semillas", falsos, tmp_path, capturar)
    puntos = [c for c in _dispersiones(fig.axes[0]) if len(c.get_offsets()) == N_SEM]
    ys = sorted(np.concatenate([p.get_offsets()[:, 1] for p in puntos]))
    esperado = sorted([BASE_MASE[m] + 0.02 * k for m in REDES for k in range(N_SEM)])
    assert np.allclose(ys, esperado)


# ------------------------------------------------------------------------------------------------ F7
def test_f7_cajas_por_ruta_con_la_regresion_como_marca(falsos, tmp_path, capturar):
    fig, _ = _figura("mase_por_ruta", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    esperado = [BASE_MASE["regresion_calendario"] + 0.1 * i for i in range(len(RUTAS))]
    marcas = [c for c in _dispersiones(ax) if len(c.get_offsets()) == len(RUTAS)]
    assert len(marcas) == 1 and np.allclose(marcas[0].get_offsets()[:, 1], esperado)
    assert len(ax.patches) == len(RUTAS) * len(REDES)  # una caja por ruta y red
    assert "Bogotá a Cali" in _todo(fig) and "Bogotá a Sogamoso" in _todo(fig)
    leyenda = ax.get_legend()
    marca = [h for h in leyenda.legend_handles if getattr(h, "get_marker", lambda: None)() == "_"]
    assert len(marca) == 1 and marca[0].get_markersize() < 20  # la marca de la leyenda es chica y no pisa su texto
    assert "caja" in _todo(fig) and "bigotes" in _todo(fig) and "rango intercuartílico" in _todo(fig)


# ------------------------------------------------------------------------------------------------ F11
def test_f11_pearson_y_mae_de_las_mismas_filas(falsos, tmp_path, capturar):
    fig, _ = _figura("predichos_vs_observados", falsos, tmp_path, capturar)
    for ax, modelo in zip(fig.axes[:2], ("red_gru", "regresion_calendario")):
        d = _pred(modelo)
        r = np.corrcoef(d["punto"], d["y"])[0, 1]
        mae = (d["y"] - d["punto"]).abs().mean()
        titulo = _titulo(ax)
        assert _coma(r, 3) in titulo and _coma(mae, 1) in titulo, (modelo, titulo)
        puntos = _dispersiones(ax)
        assert sum(len(c.get_offsets()) for c in puntos) == len(d)
        assert any(linea.get_xdata()[0] == linea.get_ydata()[0] and linea.get_xdata()[-1] == linea.get_ydata()[-1]
                   for linea in ax.lines)


def test_f11_color_por_ruta(falsos, tmp_path, capturar):
    fig, _ = _figura("predichos_vs_observados", falsos, tmp_path, capturar)
    ax = fig.axes[0]
    colores = {tuple(np.round(c.get_facecolor()[0], 3)) for c in _dispersiones(ax)}
    assert len(colores) == len(RUTAS)
    assert f.color_ruta(RUTAS[0]) is not None


# ------------------------------------------------------------------------------------------------ F13
def test_f13_los_tres_peores_pares_con_su_mae(falsos, tmp_path, capturar):
    fig, _ = _figura("peores_pronosticos", falsos, tmp_path, capturar)
    d = _pred_txt("red_gru")
    d["e"] = (d["y"] - d["punto"]).abs()
    mae = d.groupby(["origen", "ruta_id"])["e"].mean().sort_values(ascending=False).head(3)
    assert len(fig.axes) == 3
    for ax, ((origen, ruta), valor) in zip(fig.axes, mae.items()):
        titulo = _titulo(ax)
        assert origen in titulo and _coma(valor, 1) in titulo and "MAE" in titulo
        assert f.NOMBRES[ruta] in titulo


def test_f13_los_miles_van_con_espacio(falsos, tmp_path, capturar):
    res, _ = falsos
    pred = pd.read_parquet(res / "pred_test_red_gru.parquet")
    fila = (pred["origen"].astype(str) == ORIGENES[2]) & (pred["ruta_id"] == RUTAS[1])
    pred.loc[fila, "punto"] += 2000
    pred.to_parquet(res / "pred_test_red_gru.parquet", index=False)
    fig, _ = _figura("peores_pronosticos", falsos, tmp_path, capturar)
    assert re.search(r"MAE = 2 0\d\d,\d pasajeros", _titulo(fig.axes[0]))


def test_f13_el_pie_dice_el_traslape_solo_si_los_datos_lo_muestran(falsos, tmp_path, capturar):
    fig, _ = _figura("peores_pronosticos", falsos, tmp_path, capturar)
    assert "se traslapan" in _todo(fig) and "23 días" in _todo(fig)  # orígenes semanales de la misma ruta, horizonte 30


def test_traslapes_calcula_los_dias_de_cruce():
    assert f._traslapes([("a", "2023-03-03"), ("a", "2023-03-10")], 30) == [("a", "2023-03-03", "2023-03-10", 23)]
    assert f._traslapes([("a", "2023-03-03"), ("a", "2023-05-10")], 30) == []
    assert f._traslapes([("a", "2023-03-03"), ("b", "2023-03-04")], 30) == []
    assert f._traslapes([("a", "2023-03-03"), ("a", "2023-04-02")], 30) == []  # justo 30 días: se tocan pero no se cruzan


# ------------------------------------------------------------------------------------------------ F12
def test_f12_solo_las_rutas_con_dias_activos_dibujan_el_escenario(falsos, tmp_path, capturar):
    fig, _ = _figura("sensibilidad_calendario", falsos, tmp_path, capturar)
    assert len(fig.axes) == 2
    leyenda0 = " ".join(t.get_text() for t in fig.axes[0].get_legend().get_texts())
    leyenda1 = " ".join(t.get_text() for t in fig.axes[1].get_legend().get_texts())
    assert "sin festivos" in leyenda0 and "−123" in leyenda0 and "-123" not in leyenda0
    assert "sin festivos" not in leyenda1
    assert "sin fin de año" not in leyenda0 + leyenda1


def test_f12_pie_nombra_los_inactivos_y_dice_que_no_es_causal(falsos, tmp_path, capturar):
    fig, _ = _figura("sensibilidad_calendario", falsos, tmp_path, capturar)
    texto = _todo(fig)
    assert "sin fin de año" in texto and "sin efecto posible: 0 días en el horizonte" in texto
    assert "no es un efecto causal" in texto
    assert "muestra lo que la red aprendió del calendario" in texto.lower()


def _pie_f12(falsos, tmp_path, capturar) -> str:
    fig, _ = _figura("sensibilidad_calendario", falsos, tmp_path, capturar)
    return " ".join(_todo(fig).split())


def test_f12_pie_declara_los_dias_fuera_de_train_solo_de_escenarios_activos_con_alguno(falsos, tmp_path, capturar):
    texto = _pie_f12(falsos, tmp_path, capturar)
    assert ("sin vacaciones escolares: en 1 de 2 o 3 de 4 días (según la ruta) la combinación no existe en el "
            "entrenamiento: ahí la red extrapola") in texto.lower()
    assert "sin festivos: en" not in texto.lower() and "sin fin de año: en" not in texto.lower()


def test_f12_pie_dias_fuera_de_train_salen_del_json_y_sin_ninguno_no_hay_frase(falsos, tmp_path, capturar):
    res, _ = falsos
    datos = _sensibilidad()
    datos["escenarios"][2]["dias_fuera_de_train"] = {RUTAS[0]: 4, RUTAS[1]: 4}
    datos["escenarios"][2]["dias_activos"] = {RUTAS[0]: 4, RUTAS[1]: 5}
    _json(res / "sensibilidad_red.json", datos)
    assert "en 4 de 4 o 4 de 5 días (según la ruta)" in _pie_f12(falsos, tmp_path, capturar)
    datos["escenarios"][2]["dias_fuera_de_train"] = {RUTAS[0]: 0, RUTAS[1]: 0}
    _json(res / "sensibilidad_red.json", datos)
    assert "ahí la red extrapola" not in _pie_f12(falsos, tmp_path, capturar)


def test_f12_la_diferencia_sale_del_json(falsos, tmp_path, capturar):
    res, _ = falsos
    datos = _sensibilidad()
    datos["diferencia_total_punto"][RUTAS[0]]["sin_festivo"] = 4567.4
    _json(res / "sensibilidad_red.json", datos)
    fig, _ = _figura("sensibilidad_calendario", falsos, tmp_path, capturar)
    leyenda0 = " ".join(t.get_text() for t in fig.axes[0].get_legend().get_texts())
    assert "+4 567" in leyenda0
    datos["diferencia_total_punto"][RUTAS[0]]["sin_festivo"] = -4567.5   # la mitad se aleja de cero
    _json(res / "sensibilidad_red.json", datos)
    fig, _ = _figura("sensibilidad_calendario", falsos, tmp_path, capturar)
    assert "−4 568" in " ".join(t.get_text() for t in fig.axes[0].get_legend().get_texts())


def test_formatos_numericos():
    assert f._con_signo(-15835.46) == "−15 835" and f._con_signo(1479.1) == "+1 479" and f._con_signo(0.2) == "+0"
    assert f._n_miles(1228.56, 1) == "1 228,6" and f._n_miles(63.04, 1) == "63,0"


# ------------------------------------------------------------------------------------------------ archivos reales
def _faltan_reales() -> list[str]:
    """Archivos reales que las pruebas de esta sección necesitan y no están en el repositorio (sin ellos se saltan)."""
    necesarios = [REAL / "summary.json", REAL / "mejor_red.json", REAL / "sensibilidad_red.json",
                  DATOS_REALES / "calendario.parquet", DATOS_REALES / "demanda_diaria.parquet"]
    return [str(r.relative_to(RAIZ)) for r in necesarios if not r.is_file()]


pytestmark_real = pytest.mark.skipif(bool(_faltan_reales()),
                                     reason=f"faltan archivos reales (se generan con run.py m1 y m1-datos): {_faltan_reales()}")


@pytest.fixture(scope="module")
def serie_y_particion():
    cfg = load_config(RAIZ / "configs" / "m1" / "evaluacion.yaml")
    return pd.read_parquet(DATOS_REALES / "demanda_diaria.parquet"), ev.construir_particion(cfg)


@pytestmark_real
@pytest.mark.parametrize("ref", REFS)
def test_real_f2_las_cifras_por_dia_de_las_referencias_son_coherentes(ref, serie_y_particion):
    """Antes de dibujar: las filas por día de `metricas_<ref>.parquet` son las que da `evaluacion` desde `pred_test`, y su
    media es la MASE de prueba de `summary.json` (que a su vez es la de `metricas_resumen.json`)."""
    serie, particion = serie_y_particion
    recalculada = ev.metricas_desde_archivo(REAL / f"pred_test_{ref}.parquet", serie, particion)
    por_h = recalculada.query("agrupacion == 'h' and ruta_id == 'TODAS' and metrica == 'mase'")
    por_h = por_h.assign(h=por_h["valor_agrupacion"].astype(int)).sort_values("h")
    archivo = pd.read_parquet(REAL / "evaluacion" / f"metricas_{ref}.parquet")
    archivo = archivo.query("agrupacion == 'h' and ruta_id == 'TODAS' and metrica == 'mase'")
    archivo = archivo.assign(h=archivo["valor_agrupacion"].astype(int)).sort_values("h")
    assert list(archivo["h"]) == list(range(1, particion.horizonte + 1))
    assert np.allclose(archivo["valor"].to_numpy(), por_h["valor"].to_numpy(), rtol=0, atol=1e-9)
    resumen = json.loads((REAL / "summary.json").read_text())
    total = resumen["modelos"][ref]["TODAS"]["mase"]["media"]
    assert abs(float(archivo["valor"].mean()) - total) < 1e-9
    en_resumen = json.loads((REAL / "evaluacion" / "metricas_resumen.json").read_text())["modelos"][ref]["TODAS"]["mase"]
    assert abs(en_resumen - total) < 1e-9
    for tramo, valor in resumen["modelos"][ref]["por_tramo"].items():
        a, b = (int(x) for x in tramo.split("-"))
        media = archivo[(archivo["h"] >= a) & (archivo["h"] <= b)]["valor"].mean()
        mase = valor["TODAS"]["mase"]
        assert abs(media - (mase["media"] if isinstance(mase, dict) else mase)) < 1e-9, tramo


@pytestmark_real
def test_real_f2_la_figura_dibuja_esas_cifras(tmp_path, capturar):
    f.fig_error_horizonte(REAL, tmp_path)
    ax = capturar[0][0].axes[0]
    for ref in REFS:
        archivo = pd.read_parquet(REAL / "evaluacion" / f"metricas_{ref}.parquet")
        archivo = archivo.query("agrupacion == 'h' and ruta_id == 'TODAS' and metrica == 'mase'")
        esperado = archivo.assign(h=archivo["valor_agrupacion"].astype(int)).sort_values("h")["valor"].to_numpy()
        assert np.allclose(_linea(ax, ETIQUETA_MODELO[ref]).get_ydata(), esperado)


@pytestmark_real
@pytest.mark.parametrize("red", REDES)
def test_real_f3_la_suma_de_parametros_es_n_parametros(red, tmp_path, capturar):
    a = json.loads((REAL / "arquitectura" / f"{red}.json").read_text())
    assert sum(c["parametros"] for c in a["capas"]) == a["n_parametros"]
    f.fig_arquitectura(REAL, tmp_path, red)
    texto = _todo(capturar[0][0])
    assert f"{a['n_parametros']:,}".replace(",", " ") in texto
    assert all(c["nombre"] in texto for c in a["capas"])


@pytestmark_real
def test_real_f6_la_media_de_los_30_valores_es_la_del_summary(tmp_path):
    resumen = json.loads((REAL / "summary.json").read_text())
    n = resumen["n_semillas"]
    for red in [m for m in resumen["modelos"] if m.startswith("red_")]:
        datos = [json.loads((REAL / "semillas" / f"{red}_seed{k}.json").read_text()) for k in range(n)]
        for metrica in ("mase", "pinball_q0.9"):
            valores = [d["metricas"]["TODAS"][metrica] for d in datos]
            assert len(valores) == 30
            assert abs(float(np.mean(valores)) - resumen["modelos"][red]["TODAS"][metrica]["media"]) < 1e-9
    f.fig_cajas_semillas(REAL, tmp_path)  # y la propia figura lo comprueba


@pytestmark_real
def test_real_generar_devuelve_todas_las_rutas_esperadas(tmp_path):
    rutas = f.generar(REAL, tmp_path, DATOS_REALES)
    assert {r.name for r in rutas} == {f"m1_redes_{n}.png" for n in PNGS_FALSOS}
    assert all(r.is_file() and r.parent == tmp_path for r in rutas)


@pytestmark_real
def test_real_f1_usa_la_mejor_red_y_el_ultimo_origen(tmp_path, capturar):
    mejor = json.loads((REAL / "mejor_red.json").read_text())["modelo"]
    origen = max(json.loads((REAL / "evaluacion" / "particion.json").read_text())["origenes_prueba"])
    f.fig_pronostico_vs_real(REAL, tmp_path, DATOS_REALES)
    texto = _todo(capturar[0][0])
    assert ETIQUETA_MODELO[mejor] in texto and origen in texto
    assert len(capturar[0][0].axes) == 6


@pytestmark_real
def test_real_f1b_los_origenes_son_semanales_y_los_bloques_no_se_traslapan(tmp_path):
    mejor = json.loads((REAL / "mejor_red.json").read_text())["modelo"]
    origenes = pd.to_datetime(json.loads((REAL / "evaluacion" / "particion.json").read_text())["origenes_prueba"])
    pasos = set(origenes.to_series().diff().dropna().dt.days)
    assert len(pasos) == 1
    paso = pasos.pop()
    pred = pd.read_parquet(REAL / f"pred_test_{mejor}.parquet")
    for ruta, g in pred[pred["h"] <= paso].groupby("ruta_id"):
        fechas = pd.to_datetime(g["fecha"]).sort_values().reset_index(drop=True)
        assert fechas.is_unique and len(fechas) == len(origenes) * paso
        assert set(fechas.diff().dropna().dt.days) == {1}, ruta
    f.fig_prueba_completa(REAL, tmp_path)


@pytestmark_real
def test_real_con_29_de_30_semillas_es_valueerror(tmp_path):
    """Copia de lo real sin la última semilla de la mejor red: ni F6 ni F2 ni F7 dibujan con una semilla de menos."""
    import shutil

    mejor = json.loads((REAL / "mejor_red.json").read_text())["modelo"]
    n = json.loads((REAL / "summary.json").read_text())["n_semillas"]
    copia = tmp_path / "res"
    shutil.copytree(REAL / "semillas", copia / "semillas", ignore=shutil.ignore_patterns("pred"))
    for nombre in ("summary.json", "mejor_red.json"):
        shutil.copy(REAL / nombre, copia / nombre)
    shutil.copytree(REAL / "evaluacion", copia / "evaluacion")
    assert len(list((copia / "semillas").glob(f"{mejor}_seed*.json"))) == n
    (copia / "semillas" / f"{mejor}_seed{n - 1}.json").unlink()
    for funcion in (f.fig_cajas_semillas, f.fig_error_horizonte, f.fig_mase_por_ruta):
        with pytest.raises(ValueError, match=f"Faltan 1 de {n}"):
            funcion(copia, tmp_path / "fig")
