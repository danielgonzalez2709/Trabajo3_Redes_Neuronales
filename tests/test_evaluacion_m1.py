"""AN-1: partición, origen rodante y métricas de M1 (núcleo §5.3; spec de Andrés §3.1, D1–D6 y A1–A4).

Fixtures pequeños y deterministas con números a mano; al final, los datos reales y los `pred_test` de Camila. Sin internet.
Las pruebas de fuga (perturbación, espía, escala) están en `test_fuga_m1.py`.
"""

from __future__ import annotations

import ast
import json
import re
import socket
from dataclasses import FrozenInstanceError, replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from sklearn.metrics import mean_absolute_error, mean_pinball_loss, root_mean_squared_error

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import referencia as ref

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "m1" / "evaluacion.yaml"
CONFIG_REFERENCIA = ROOT / "configs" / "m1" / "referencia.yaml"
PRESUPUESTO = ROOT / "results" / "data" / "m1" / "referencia" / "presupuesto.json"
CARPETA_PRED = ROOT / "results" / "data" / "m1"
MODELOS_CAMILA = ["ingenuo_estacional", "regresion_calendario"]

A, B = "00001-00002", "00002-00001"
PASO = {A: 10, B: 20}  # cuánto sube la serie de juguete cada semana: |y_t − y_{t−7}| = PASO siempre
INICIO = date(2022, 1, 1)
TRAMOS = ((1, 1), (2, 3))
PARTICION = ev.Particion(
    inicio_entrenamiento=INICIO,
    fin_busqueda=date(2023, 1, 31),
    fin_entrenamiento=date(2023, 3, 31),
    origenes_validacion=(date(2023, 2, 10), date(2023, 2, 17)),
    origenes_prueba=(date(2023, 4, 7), date(2023, 4, 14)),
    horizonte=3,
)

# Los 40 orígenes de Camila, copiados de results/data/m1/referencia/presupuesto.json (lista literal).
ORIGENES_CAMILA = [
    "2023-03-03", "2023-03-10", "2023-03-17", "2023-03-24", "2023-03-31", "2023-04-07", "2023-04-14", "2023-04-21",
    "2023-04-28", "2023-05-05", "2023-05-12", "2023-05-19", "2023-05-26", "2023-06-02", "2023-06-09", "2023-06-16",
    "2023-06-23", "2023-06-30", "2023-07-07", "2023-07-14", "2023-07-21", "2023-07-28", "2023-08-04", "2023-08-11",
    "2023-08-18", "2023-08-25", "2023-09-01", "2023-09-08", "2023-09-15", "2023-09-22", "2023-09-29", "2023-10-06",
    "2023-10-13", "2023-10-20", "2023-10-27", "2023-11-03", "2023-11-10", "2023-11-17", "2023-11-24", "2023-12-01",
]
ORIGENES_VALIDACION = [
    "2022-10-06", "2022-10-13", "2022-10-20", "2022-10-27", "2022-11-03", "2022-11-10", "2022-11-17", "2022-11-24",
    "2022-12-01",
]


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


# ================================================================================================= ayudas

def hacer_serie(inicio="2021-12-01", fin="2023-06-30") -> pd.DataFrame:
    """y_t = 100 + PASO·(semanas completas desde INICIO): diferencia de 7 días constante e igual a PASO."""
    f = pd.date_range(inicio, fin, freq="D")
    semana = np.floor((f - pd.Timestamp(INICIO)).days / 7).astype(int)
    partes = [pd.DataFrame({"ruta_id": r, "origen_divipola": r[:5], "destino_divipola": r[6:], "fecha": f.date,
                            "pasajeros": 100 + PASO[r] * semana.to_numpy(), "despachos": 5, "sin_registro": False,
                            "anomalo": False}) for r in (A, B)]
    return pd.concat(partes, ignore_index=True)


def hacer_calendario() -> pd.DataFrame:
    f = pd.date_range("2021-12-01", "2023-12-31", freq="D")
    return pd.DataFrame({"fecha": f.date, "dia_semana": f.day_of_week})


def marcar_sin_registro(serie: pd.DataFrame, ruta: str, dias: list[date]) -> pd.DataFrame:
    s = serie.copy()
    s.loc[(s["ruta_id"] == ruta) & s["fecha"].isin(dias), ["sin_registro", "pasajeros"]] = [True, 0]
    return s


ERRORES = {A: {1: 1.0, 2: -2.0, 3: 3.0}, B: {1: 10.0, 2: -20.0, 3: 30.0}}  # punto − y, por ruta y horizonte


def hacer_pred(serie=None, origenes=PARTICION.origenes_prueba) -> pd.DataFrame:
    """Pronóstico con errores conocidos: punto = q0.5 = y + ERRORES; q0.9 = punto + 2."""
    s = hacer_serie() if serie is None else serie
    y = s.set_index(["ruta_id", "fecha"])["pasajeros"]
    filas = []
    for o in origenes:
        for r in (A, B):
            for h in (1, 2, 3):
                f = o + timedelta(days=h)
                p = y[(r, f)] + ERRORES[r][h]
                filas.append({"origen": o, "ruta_id": r, "fecha": f, "h": h, "y": float(y[(r, f)]), "punto": p,
                              "q0.5": p, "q0.9": p + 2})
    return pd.DataFrame(filas)


def valor(tabla, ruta, metrica, agrupacion="total", valor_agrupacion="total", columna="valor"):
    t = tabla[(tabla.ruta_id == ruta) & (tabla.metrica == metrica) & (tabla.agrupacion == agrupacion)
              & (tabla.valor_agrupacion == valor_agrupacion)]
    assert len(t) == 1, f"se esperaba una fila y hay {len(t)}"
    return t[columna].iloc[0]


def error_exacto(mensaje: str) -> str:
    """Patrón de `match=` que exige el mensaje COMPLETO (una letra suelta coincidiría con cualquier error)."""
    return f"^{re.escape(mensaje)}$"


class Constante:
    """Modelo de juguete: punto = c y cuantil q = c + 100·q, en todas las rutas y horizontes."""

    nombre = "constante"

    def __init__(self, c: float = 50.0, fin=PARTICION.fin_entrenamiento) -> None:
        self.c = c
        self.fin = fin

    def ajustar(self, serie, calendario) -> None:
        self.rutas = sorted(serie["ruta_id"].unique())

    def pronosticar(self, origen, horizonte, cuantiles) -> pd.DataFrame:
        filas = [{"ruta_id": r, "fecha": origen + timedelta(days=h), "h": h, "punto": self.c,
                  **{f"q{q:g}": self.c + 100 * q for q in cuantiles}}
                 for r in self.rutas for h in range(1, horizonte + 1)]
        return pd.DataFrame(filas)


class Danado(Constante):
    """Como `Constante`, pero aplica `dano` a la salida (para probar las validaciones del arnés)."""

    def __init__(self, dano) -> None:
        super().__init__()
        self.dano = dano

    def pronosticar(self, origen, horizonte, cuantiles):
        return self.dano(super().pronosticar(origen, horizonte, cuantiles))


def evaluar(modelo=None, serie=None, origenes=PARTICION.origenes_prueba, horizonte=3, **kw) -> pd.DataFrame:
    return ev.evaluar_origen_rodante(modelo or Constante(), hacer_serie() if serie is None else serie,
                                     hacer_calendario(), origenes, horizonte, **{"particion": PARTICION} | kw)


def evaluar_metricas(pred=None, serie=None, particion=PARTICION, **kw) -> pd.DataFrame:
    s = hacer_serie() if serie is None else serie
    return ev.metricas(hacer_pred() if pred is None else pred, s, particion, tramos=TRAMOS, **kw)


# ================================================================================================= MAE y RMSE

def test_mae_caso_a_mano():
    # |10−12| = 2, |20−17| = 3, |30−30| = 0, |40−47| = 7 → 12/4 = 3
    assert ev.mae([10, 20, 30, 40], [12, 17, 30, 47]) == pytest.approx(3.0)


def test_rmse_caso_a_mano():
    # (4 + 9 + 0 + 49)/4 = 15.5
    assert ev.rmse([10, 20, 30, 40], [12, 17, 30, 47]) == pytest.approx(15.5**0.5)


@pytest.mark.parametrize("f", [ev.mae, ev.rmse])
def test_pronostico_perfecto_da_cero(f):
    y = np.array([0.0, 5.0, 8000.0])
    assert f(y, y) == 0.0


@pytest.mark.parametrize("f", [ev.mae, ev.rmse])
@pytest.mark.parametrize("c", [-7.5, 3.0])
def test_desplazamiento_constante_da_su_valor_absoluto(f, c):
    y = np.arange(20.0)
    assert f(y, y + c) == pytest.approx(abs(c))


@pytest.mark.parametrize("semilla", range(5))
def test_rmse_es_mayor_o_igual_que_mae(semilla):
    rng = np.random.default_rng(semilla)
    y, p = rng.poisson(50, 40), rng.poisson(50, 40)
    assert ev.rmse(y, p) >= ev.mae(y, p)


@pytest.mark.parametrize("semilla", range(3))
def test_mae_y_rmse_coinciden_con_sklearn(semilla):
    rng = np.random.default_rng(semilla)
    y, p = rng.poisson(50, 40).astype(float), rng.normal(50, 9, 40)
    assert ev.mae(y, p) == pytest.approx(mean_absolute_error(y, p))
    assert ev.rmse(y, p) == pytest.approx(root_mean_squared_error(y, p))


@pytest.mark.parametrize("y, yhat, esperado", [
    ([0, 0, 0], [5, 0, 1], 2.0),  # un cero real es un dato: (5 + 0 + 1)/3
    ([10, 10], [0, 20], 10.0),  # los errores de signo contrario no se cancelan (con signo daría 0)
    ([0, 0, 0, 0], [0, 0, 0, 100], 25.0),  # peso lineal: 100/4 (el RMSE sería 50)
    ([np.nan, 8, np.nan, 2], [9, 5, 9, 3], 2.0),  # (3 + 1)/2: los enmascarados tampoco cuentan en el denominador
    ([8000, 1], [8001.5, 0.5], 1.0),  # escalas muy distintas: (1,5 + 0,5)/2
    ([1, 2, 3], [-1, -2, -3], 4.0),  # pronóstico negativo: (2 + 4 + 6)/3
])
def test_mae_casos_a_mano(y, yhat, esperado):
    assert ev.mae(y, yhat) == pytest.approx(esperado)


def test_mae_es_simetrica_y_no_depende_del_orden():
    rng = np.random.default_rng(4)
    y, p, orden = rng.poisson(50, 30), rng.poisson(50, 30), rng.permutation(30)
    assert ev.mae(y, p) == pytest.approx(ev.mae(p, y)) == pytest.approx(ev.mae(y[orden], p[orden]))


def test_un_solo_dia_y_enteros():
    assert ev.mae(np.array([3]), np.array([5])) == 2.0 and ev.rmse(np.array([3]), np.array([5])) == 2.0


ELEMENTALES = {
    "mae": ev.mae,
    "rmse": ev.rmse,
    "mase": lambda y, p: ev.mase(y, p, 2.0),
    "pinball": lambda y, p: ev.pinball(y, p, 0.9),
    "cobertura": ev.cobertura,
}


@pytest.mark.parametrize("f", ELEMENTALES.values(), ids=ELEMENTALES.keys())
class TestNaNYErroresDeLasElementales:
    def test_el_dia_enmascarado_se_ignora(self, f):
        y, p = np.array([10.0, np.nan, 30.0]), np.array([12.0, 1e9, 29.0])
        assert f(y, p) == pytest.approx(f(y[[0, 2]], p[[0, 2]]))

    def test_nan_del_pronostico_en_dia_enmascarado_se_tolera(self, f):
        assert np.isfinite(f(np.array([10.0, np.nan]), np.array([12.0, np.nan])))

    def test_todo_nan_es_error(self, f):
        with pytest.raises(ValueError, match="observad"):
            f(np.array([np.nan, np.nan]), np.array([1.0, 2.0]))

    def test_vacio_es_error(self, f):
        with pytest.raises(ValueError, match="observad"):
            f(np.array([]), np.array([]))

    def test_longitudes_distintas_es_error(self, f):
        with pytest.raises(ValueError, match="longitud"):
            f(np.array([1.0, 2.0, 3.0]), np.array([1.0, 2.0]))

    def test_no_hay_difusion_de_un_escalar(self, f):
        with pytest.raises(ValueError, match="longitud"):
            f(np.array([1.0, 2.0]), np.array(1.0))

    @pytest.mark.parametrize("malo", [np.nan, np.inf, -np.inf])
    def test_pronostico_no_finito_en_dia_observado_es_error(self, f, malo):
        with pytest.raises(ValueError, match="finito"):
            f(np.array([1.0, 2.0]), np.array([1.0, malo]))

    def test_no_modifica_sus_entradas(self, f):
        y, p = np.array([1.0, np.nan]), np.array([2.0, 3.0])
        f(y, p)
        np.testing.assert_array_equal(y, [1.0, np.nan])
        np.testing.assert_array_equal(p, [2.0, 3.0])


# ================================================================================================= escala y MASE

def test_escala_mase_caso_a_mano():
    # m = 7, 10 días: pares (7,0) (8,1) (9,2): |8−1| = 7, |1−2| = 1, |10−3| = 7 → 15/3 = 5
    assert ev.escala_mase(np.array([1, 2, 3, 4, 5, 6, 7, 8, 1, 10.0])) == pytest.approx(5.0)


def test_escala_mase_usa_el_rezago_pedido():
    y = np.array([1.0, 4.0, 9.0, 16.0])
    assert ev.escala_mase(y, m=1) == pytest.approx((3 + 5 + 7) / 3)
    assert ev.escala_mase(y, m=2) == pytest.approx((8 + 12) / 2)


def test_escala_mase_descarta_todo_par_con_un_nan():
    # Los pares con algún NaN salen: quedan (7,0): |8−1| = 7 y (9,2): |10−3| = 7
    y = np.array([1, np.nan, 3, 4, 5, 6, 7, 8, 1, 10.0])
    assert ev.escala_mase(y) == pytest.approx(7.0)


def test_escala_mase_no_usa_el_valor_absoluto_de_la_media():
    y = np.array([0.0, 10.0, 0.0, 10.0, 0.0])  # diferencias +10, −10, ...: la media con signo sería 0
    assert ev.escala_mase(y, m=1) == pytest.approx(10.0)


def test_escala_mase_serie_constante_es_error():
    with pytest.raises(ValueError, match="escala"):
        ev.escala_mase(np.full(30, 5.0))


def test_escala_mase_de_una_serie_exactamente_semanal_es_error():
    with pytest.raises(ValueError, match="escala"):
        ev.escala_mase(np.tile(np.arange(7.0), 5))


@pytest.mark.parametrize("y", [np.arange(7.0), np.array([]), np.full(30, np.nan),
                               np.r_[np.arange(7.0), np.full(7, np.nan)]])
def test_escala_mase_sin_pares_es_error(y):
    with pytest.raises(ValueError, match="pares"):
        ev.escala_mase(y)


@pytest.mark.parametrize("m", [0, -7])
def test_escala_mase_rezago_no_positivo_es_error(m):
    with pytest.raises(ValueError, match=error_exacto(f"m debe ser >= 1 y es {m}")):
        ev.escala_mase(np.arange(20.0), m=m)


def test_mase_caso_a_mano():
    assert ev.mase([10, 20], [13, 15], escala=8.0) == pytest.approx(0.5)  # MAE = 4


@pytest.mark.parametrize("semilla", range(3))
def test_mase_del_ingenuo_en_train_es_uno(semilla):
    y = np.random.default_rng(semilla).poisson(200, 120).astype(float)
    y[[20, 60]] = np.nan
    ingenuo = np.where(np.isnan(y[:-7]), 0.0, y[:-7])
    y_obj = np.where(np.isnan(y[:-7]), np.nan, y[7:])  # el par sin base tampoco cuenta en la escala
    assert ev.mase(y_obj, ingenuo, ev.escala_mase(y)) == pytest.approx(1.0)


def test_mase_no_depende_de_las_unidades():
    rng = np.random.default_rng(0)
    tr, y, p = rng.poisson(50, 60) + 0.0, rng.poisson(50, 10) + 0.0, rng.poisson(50, 10) + 0.0
    assert ev.mase(1000 * y, 1000 * p, ev.escala_mase(1000 * tr)) == pytest.approx(ev.mase(y, p, ev.escala_mase(tr)))


@pytest.mark.parametrize("escala", [0.0, -1.0, np.nan, np.inf])
def test_mase_con_escala_invalida_es_error(escala):
    with pytest.raises(ValueError, match="escala"):
        ev.mase([1, 2], [1, 3], escala)


# ================================================================================================= pinball y cobertura

def test_pinball_caso_a_mano():
    # q = 0,9: e = y − q̂ = +10 → 9; e = −10 → (0,9 − 1)(−10) = 1; e = 0 → 0. Media = 10/3
    assert ev.pinball([110, 90, 100], [100, 100, 100], 0.9) == pytest.approx(10 / 3)


def test_pinball_mediana_es_medio_mae():
    rng = np.random.default_rng(1)
    y, p = rng.poisson(30, 50), rng.normal(30, 5, 50)
    assert ev.pinball(y, p, 0.5) == pytest.approx(ev.mae(y, p) / 2)


def test_pinball_quedarse_corto_con_p90_pesa_nueve_veces_mas():
    corto, pasado = ev.pinball([10], [9], 0.9), ev.pinball([10], [11], 0.9)
    assert corto == pytest.approx(0.9) and pasado == pytest.approx(0.1)
    assert corto / pasado == pytest.approx(9.0)


@pytest.mark.parametrize("q", [0.5, 0.75, 0.9, 0.95])
def test_pinball_se_minimiza_en_el_cuantil_empirico(q):
    y = np.random.default_rng(7).permutation(np.arange(1.0, 102.0))  # 1..101: el cuantil q es 1 + 100q
    rejilla = np.arange(0.0, 110.0, 0.5)
    perdidas = [ev.pinball(y, np.full(y.shape, c), q) for c in rejilla]
    assert rejilla[int(np.argmin(perdidas))] == pytest.approx(np.quantile(y, q), abs=0.5)


@pytest.mark.parametrize("q", [0.05, 0.5, 0.9, 0.95])
def test_pinball_no_negativa_y_coincide_con_sklearn(q):
    rng = np.random.default_rng(3)
    y, p = rng.poisson(30, 60).astype(float), rng.normal(30, 9, 60)
    assert ev.pinball(y, p, q) >= 0
    assert ev.pinball(y, p, q) == pytest.approx(mean_pinball_loss(y, p, alpha=q))


@pytest.mark.parametrize("q", [0.0, 1.0, -0.1, 90])
def test_pinball_con_q_fuera_de_0_1_es_error(q):
    with pytest.raises(ValueError, match=error_exacto(f"q debe estar en (0, 1) y es {q}")):
        ev.pinball([1], [1], q)


def test_cobertura_caso_a_mano():
    assert ev.cobertura([1, 2, 3, 4], [2, 1, 5, 3]) == pytest.approx(0.5)


def test_cobertura_extremos_cero_y_uno():
    y = np.arange(5.0)
    assert ev.cobertura(y, y - 0.1) == 0.0 and ev.cobertura(y, y + 0.1) == 1.0


def test_cobertura_los_empates_cuentan_como_cubiertos():
    assert ev.cobertura([0, 5], [0, 5]) == 1.0


def test_cobertura_no_cuenta_los_nan_en_el_denominador():
    assert ev.cobertura([1, np.nan, 3, np.nan], [2, 9, 2, 0]) == pytest.approx(0.5)


def test_cobertura_del_cuantil_verdadero_tiende_a_q():
    y = np.random.default_rng(0).normal(size=20000)
    assert ev.cobertura(y, np.full(y.shape, 1.2815515655446004)) == pytest.approx(0.9, abs=0.01)  # z_0,9 de la normal


# ================================================================================================= cuantiles cruzados

def _q(**cols):
    return pd.DataFrame({k.replace("_", "."): v for k, v in cols.items()})


def test_cuantiles_ordenados_no_cruzan_y_los_empates_valen():
    assert ev.cuantiles_cruzados(_q(q0_5=[1, 2], q0_75=[1, 3], q0_9=[4, 3])) == 0


def test_cuantiles_cruzados_cuenta_filas_no_pares():
    assert ev.cuantiles_cruzados(_q(q0_5=[9, 1, 5], q0_75=[5, 2, 5], q0_9=[1, 3, 4])) == 2


def test_cuantiles_cruzados_no_depende_del_orden_de_las_columnas():
    assert ev.cuantiles_cruzados(_q(q0_95=[5.0], q0_5=[1.0], q0_9=[4.0])) == 0
    assert ev.cuantiles_cruzados(_q(q0_95=[3.0], q0_5=[1.0], q0_9=[4.0])) == 1


def test_cuantiles_cruzados_ve_pares_no_contiguos_aunque_el_medio_sea_nan():
    assert ev.cuantiles_cruzados(_q(q0_5=[5.0], q0_75=[np.nan], q0_9=[4.0])) == 1


def test_cuantiles_cruzados_con_un_solo_cuantil_o_sin_filas_es_cero():
    assert ev.cuantiles_cruzados(_q(q0_9=[4.0])) == 0
    assert ev.cuantiles_cruzados(_q(q0_5=[], q0_9=[])) == 0


# ================================================================================================= partición

@pytest.fixture(scope="module")
def cfg_real() -> dict:
    return load_config(CONFIG)


@pytest.fixture(scope="module")
def particion_real(cfg_real) -> ev.Particion:
    return ev.construir_particion(cfg_real)


def test_particion_fechas_de_d1(particion_real):
    assert particion_real.inicio_entrenamiento == date(2021, 6, 1)
    assert particion_real.fin_busqueda == date(2022, 9, 30)
    assert particion_real.fin_entrenamiento == date(2022, 12, 31)
    assert particion_real.horizonte == 30


def test_particion_origenes_de_prueba_son_los_40_de_camila(particion_real):
    assert [str(o) for o in particion_real.origenes_prueba] == ORIGENES_CAMILA
    assert len(ORIGENES_CAMILA) == 40


def test_particion_huella_igual_a_la_de_presupuesto(particion_real):
    modelos = json.loads(PRESUPUESTO.read_text(encoding="utf-8"))["modelos"]
    assert {m["evidencia"]["particion_sha256"] for m in modelos.values()} == {particion_real.huella()}


def test_particion_huella_cambia_si_cambia_algo(particion_real):
    otra = replace(particion_real, origenes_prueba=particion_real.origenes_prueba[1:])
    assert otra.huella() != particion_real.huella()


def test_particion_origenes_de_validacion(particion_real):
    assert [str(o) for o in particion_real.origenes_validacion] == ORIGENES_VALIDACION


def test_particion_el_numero_de_origenes_de_validacion_se_deriva(cfg_real):
    cfg = apply_overrides(cfg_real, ["datos.fin_busqueda=2022-11-18"])  # 13 días antes del último: caben 2
    assert len(ev.construir_particion(cfg).origenes_validacion) == 2
    cfg = apply_overrides(cfg_real, ["datos.fin_busqueda=2022-11-17"])  # 14 días: el primero == fin_busqueda, caben 3
    p = ev.construir_particion(cfg)
    assert len(p.origenes_validacion) == 3 and p.origenes_validacion[0] == p.fin_busqueda


def test_particion_origenes_cada_7_dias(particion_real):
    for orig in (particion_real.origenes_validacion, particion_real.origenes_prueba):
        assert {(b - a).days for a, b in zip(orig, orig[1:])} == {7}


def test_particion_los_objetivos_de_busqueda_validacion_y_prueba_son_disjuntos(particion_real):
    """Objetivos de búsqueda: ≤ fin_busqueda. Validación: (fin_busqueda, fin_entrenamiento]. Prueba: > fin_entrenamiento."""
    p = particion_real

    def objetivos(origenes):
        return {o + timedelta(days=h) for o in origenes for h in range(1, p.horizonte + 1)}

    val, pru = objetivos(p.origenes_validacion), objetivos(p.origenes_prueba)
    assert p.fin_busqueda < min(val) and max(val) == date(2022, 12, 31) <= p.fin_entrenamiento
    assert p.fin_entrenamiento < min(pru) and max(pru) == date(2023, 12, 31)
    assert not val & pru


@pytest.mark.parametrize("ultimo, paso, fin, esperados", [
    ("2022-01-01", 7, "2022-01-01", ["2022-01-01"]),  # último == fin_busqueda: un solo origen
    ("2022-01-07", 7, "2022-01-01", ["2022-01-07"]),  # 6 días: no cabe otro
    ("2022-01-08", 7, "2022-01-01", ["2022-01-01", "2022-01-08"]),  # 7 días justos: el primero == fin_busqueda
    ("2022-01-14", 7, "2022-01-01", ["2022-01-07", "2022-01-14"]),  # 13 días: 2
    ("2022-01-03", 1, "2022-01-01", ["2022-01-01", "2022-01-02", "2022-01-03"]),
    ("2022-03-01", 30, "2022-01-01", ["2022-01-30", "2022-03-01"]),  # cruza de mes
])
def test_origenes_validacion_casos_a_mano(ultimo, paso, fin, esperados):
    calculados = ev._origenes_validacion(date.fromisoformat(ultimo), paso, date.fromisoformat(fin))
    assert calculados == tuple(date.fromisoformat(o) for o in esperados)


def test_origenes_validacion_con_el_ultimo_antes_de_fin_busqueda_es_error():
    mensaje = "El último origen de validación (2022-01-01) es anterior a fin_busqueda (2022-01-02)"
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        ev._origenes_validacion(date(2022, 1, 1), 7, date(2022, 1, 2))


@pytest.mark.parametrize("override", [
    "particion.validacion.ultimo_origen=2022-12-02",  # su último objetivo caería en 2023-01-01, fuera de validación
    "particion.validacion.ultimo_origen=2022-09-01",  # antes de fin_busqueda: no cabe ningún origen
    "datos.fin_busqueda=2022-12-31",  # no antes de fin_entrenamiento
    "datos.fin_busqueda=2021-05-31",  # antes de inicio_entrenamiento
    "particion.prueba.n_origenes=49",  # el primero quedaría antes de fin_entrenamiento
    "particion.prueba.n_origenes=0",
    "particion.validacion.paso_dias=0",
    "particion.horizonte=0",
])
def test_particion_config_incoherente_es_error(cfg_real, override):
    with pytest.raises(ValueError):
        ev.construir_particion(apply_overrides(cfg_real, [override]))


def test_particion_es_inmutable_y_acepta_fechas_yaml_sin_comillas(cfg_real, particion_real):
    with pytest.raises(FrozenInstanceError):
        particion_real.horizonte = 7
    cfg = apply_overrides(cfg_real, ["datos.fin_busqueda=2022-09-30"])  # YAML la lee como date, no como texto
    assert ev.construir_particion(cfg) == particion_real


# ================================================================================================= máscara

def test_mascara_columnas_y_nan_solo_en_sin_registro():
    s = marcar_sin_registro(hacer_serie(), A, [date(2022, 5, 1)])
    m = ev.mascara_observada(s)
    assert list(m.columns) == ["ruta_id", "fecha", "y"] and len(m) == len(s) and m["y"].dtype == float
    nulos = m[m["y"].isna()]
    assert nulos[["ruta_id", "fecha"]].values.tolist() == [[A, date(2022, 5, 1)]]


def test_mascara_el_valor_del_dia_sin_registro_da_igual():
    s1 = marcar_sin_registro(hacer_serie(), A, [date(2022, 5, 1)])
    s2 = s1.copy()
    s2.loc[s2["sin_registro"], "pasajeros"] = 10**6
    pd.testing.assert_frame_equal(ev.mascara_observada(s1), ev.mascara_observada(s2))


def test_mascara_los_anomalos_y_los_ceros_reales_si_se_evaluan():
    s = hacer_serie()
    s.loc[0, ["anomalo", "pasajeros"]] = [True, 0]
    m = ev.mascara_observada(s)
    assert m["y"].notna().all() and m.loc[0, "y"] == 0.0


def test_mascara_no_modifica_la_serie_y_normaliza_fechas():
    s = hacer_serie()
    s_ts = s.assign(fecha=pd.to_datetime(s["fecha"]))
    copia = s_ts.copy(deep=True)
    pd.testing.assert_frame_equal(ev.mascara_observada(s_ts), ev.mascara_observada(s))
    pd.testing.assert_frame_equal(s_ts, copia)
    assert type(ev.mascara_observada(s_ts)["fecha"].iloc[0]) is date


def test_mascara_duplicados_es_error():
    s = hacer_serie()
    with pytest.raises(ValueError, match="duplicad"):
        ev.mascara_observada(pd.concat([s, s.iloc[[0]]]))


@pytest.mark.parametrize("col", ["ruta_id", "fecha", "pasajeros", "sin_registro"])
def test_mascara_sin_una_columna_es_error(col):
    with pytest.raises(KeyError, match=col):
        ev.mascara_observada(hacer_serie().drop(columns=col))


def test_mascara_pasajeros_nulos_sin_marca_es_error():
    s = hacer_serie().astype({"pasajeros": float})
    s.loc[3, "pasajeros"] = np.nan
    with pytest.raises(ValueError, match="sin_registro"):
        ev.mascara_observada(s)


# ================================================================================================= escalas por ruta

def test_escalas_por_ruta_caso_a_mano():
    assert ev.escalas_por_ruta(hacer_serie(), PARTICION) == {
        A: {"mase": pytest.approx(10.0), "mase_12m": pytest.approx(10.0)},
        B: {"mase": pytest.approx(20.0), "mase_12m": pytest.approx(20.0)}}


def test_escala_12m_es_una_ventana_cerrada_de_358_pares():
    """A4: los dos valores del par dentro de los últimos 365 días de train. Se altera el día 366 hacia atrás (el último
    fuera de la ventana): forma par con un día de adentro (359 pares si la ventana fuera abierta) y no debe influir."""
    s = hacer_serie()
    fuera = PARTICION.fin_entrenamiento - timedelta(days=365)
    s.loc[(s.ruta_id == A) & (s.fecha == fuera), "pasajeros"] = 10**6
    e = ev.escalas_por_ruta(s, PARTICION)[A]
    assert e["mase_12m"] == pytest.approx(10.0) and e["mase"] > 1000
    dentro = fuera + timedelta(days=1)  # primer día de la ventana: solo entra en el par (dentro, dentro + 7)
    s2 = hacer_serie()
    y7 = s2.loc[(s2.ruta_id == A) & (s2.fecha == dentro + timedelta(days=7)), "pasajeros"].iloc[0]
    s2.loc[(s2.ruta_id == A) & (s2.fecha == dentro), "pasajeros"] = y7 - 10 - 358  # su par pasa de 10 a 368
    assert ev.escalas_por_ruta(s2, PARTICION)[A]["mase_12m"] == pytest.approx(10.0 + 358 / 358)


def test_escala_empieza_en_inicio_entrenamiento():
    s = hacer_serie()
    s.loc[s.fecha < INICIO, "pasajeros"] = 10**6
    assert ev.escalas_por_ruta(s, PARTICION) == ev.escalas_por_ruta(hacer_serie(), PARTICION)


def test_escala_excluye_los_dias_sin_registro():
    s = marcar_sin_registro(hacer_serie(), A, [date(2022, 5, 1), date(2022, 5, 2)])
    assert ev.escalas_por_ruta(s, PARTICION)[A]["mase"] == pytest.approx(10.0)


def test_escala_no_depende_del_orden_de_las_filas():
    s = hacer_serie()
    s["pasajeros"] = np.random.default_rng(0).poisson(100, len(s))
    assert ev.escalas_por_ruta(s.sample(frac=1, random_state=1), PARTICION) == ev.escalas_por_ruta(s, PARTICION)


def test_escala_con_un_hueco_de_fecha_es_error_y_no_un_desfase():
    s = hacer_serie()
    with pytest.raises(ValueError, match="hueco"):
        ev.escalas_por_ruta(s[s.fecha != date(2022, 5, 1)], PARTICION)


def test_escala_con_fin_posterior_al_entrenamiento_es_error():
    with pytest.raises(ValueError, match="fin_escala"):
        ev.escalas_por_ruta(hacer_serie(), PARTICION, fin_escala=PARTICION.fin_entrenamiento + timedelta(days=1))


def test_escala_12m_con_menos_de_365_dias_de_train_es_error():
    corta = replace(PARTICION, inicio_entrenamiento=date(2022, 9, 1))
    with pytest.raises(ValueError, match="365"):
        ev.escalas_por_ruta(hacer_serie(), corta)


# ================================================================================================= origen rodante

def test_origen_rodante_columnas_y_numero_de_filas():
    p = evaluar()
    assert list(p.columns) == ["origen", "ruta_id", "fecha", "h", "y", "punto", "q0.5", "q0.75", "q0.9", "q0.95"]
    assert len(p) == 2 * 2 * 3  # orígenes × rutas × horizonte
    assert type(p["origen"].iloc[0]) is date and type(p["fecha"].iloc[0]) is date


def test_origen_rodante_fecha_es_origen_mas_h():
    p = evaluar()
    assert all(f == o + timedelta(days=int(h)) for o, f, h in zip(p.origen, p.fecha, p.h))


def test_origen_rodante_y_es_el_observado():
    p = evaluar()
    s = hacer_serie().set_index(["ruta_id", "fecha"])["pasajeros"]
    assert all(s[(r, f)] == y for r, f, y in zip(p.ruta_id, p.fecha, p.y))


def test_origen_rodante_y_es_nan_donde_hay_sin_registro():
    s = marcar_sin_registro(hacer_serie(), B, [date(2023, 4, 8)])
    p = evaluar(serie=s)
    assert p.loc[p.y.isna(), ["origen", "ruta_id", "h"]].values.tolist() == [[date(2023, 4, 7), B, 1]]


def test_origen_rodante_horizonte_y_cuantiles_a_pedido():
    p = evaluar(horizonte=2, cuantiles=(0.9,))
    assert list(p.columns)[-2:] == ["punto", "q0.9"] and set(p.h) == {1, 2}


def test_origen_rodante_ignora_una_y_que_ponga_el_modelo():
    p = evaluar(Danado(lambda d: d.assign(y=-1.0, extra="x")))
    assert (p.y > 0).all() and "extra" not in p.columns


def test_origen_rodante_no_depende_del_orden_de_filas_del_modelo():
    pd.testing.assert_frame_equal(evaluar(Danado(lambda d: d.sample(frac=1, random_state=0))), evaluar())


def test_origen_rodante_modelo_constante_da_las_metricas_a_mano():
    p = evaluar()
    t = evaluar_metricas(p)
    # semanas desde 2022-01-01: 2023-04-08..10 → 66 (462 = 66·7 días); 2023-04-15..17 → 67
    # A: 100 + 10·66 = 760 y 100 + 10·67 = 770 → |y − 50| = 710 y 720 → MAE 715; MASE = 715/10
    assert valor(t, A, "mae") == pytest.approx(715.0) and valor(t, A, "mase") == pytest.approx(71.5)
    # B: 100 + 20·66 = 1420 y 1440 → MAE = (1370 + 1390)/2 = 1380; MASE = 69; TODAS = (71,5 + 69)/2
    assert valor(t, B, "mae") == pytest.approx(1380.0)
    assert valor(t, "TODAS", "mase") == pytest.approx((71.5 + 69.0) / 2)
    assert valor(t, A, "cobertura_q0.9") == 0.0


DANOS = {
    "cuantiles cruzados": (lambda d: d.assign(**{"q0.9": 0.0}), "cruzad"),
    "fecha corrida un día": (lambda d: d.assign(fecha=[f + timedelta(days=1) for f in d.fecha]), "origen \\+ h"),
    "h desde 0": (lambda d: d.assign(h=d.h - 1, fecha=[f - timedelta(days=1) for f in d.fecha]), "horizonte"),
    "h de más": (lambda d: d.assign(h=d.h + 1, fecha=[f + timedelta(days=1) for f in d.fecha]), "horizonte"),
    "filas duplicadas": (lambda d: pd.concat([d, d.iloc[[0]]]), "duplicad"),
    "falta una fila": (lambda d: d.iloc[1:], "[Ff]altan"),
    "falta una ruta": (lambda d: d[d.ruta_id != B], "[Ff]altan"),
    "ruta desconocida": (lambda d: d.assign(ruta_id=d.ruta_id.replace(B, "99999-99999")), "99999-99999"),
    "falta columna": (lambda d: d.drop(columns="q0.9"), "q0.9"),
    "punto NaN": (lambda d: d.assign(punto=np.nan), "finito"),
    "cuantil infinito": (lambda d: d.assign(**{"q0.95": np.inf}), "finito"),
}


@pytest.mark.parametrize("dano, mensaje", DANOS.values(), ids=DANOS.keys())
def test_origen_rodante_rechaza_salidas_que_rompen_el_contrato(dano, mensaje):
    with pytest.raises((ValueError, KeyError), match=mensaje):
        evaluar(Danado(dano))


def test_origen_rodante_objetivo_fuera_de_la_serie_es_error():
    mensaje = f"2 objetivo(s) no están en la serie; el primero: {A}, 2023-07-01"
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(origenes=(date(2023, 6, 28),))  # 28 + 3 = 1 de julio; la serie acaba el 30 de junio


@pytest.mark.parametrize("origenes", [(), (date(2023, 4, 7), date(2023, 4, 7))])
def test_origen_rodante_sin_origenes_o_repetidos_es_error(origenes):
    with pytest.raises(ValueError, match="orígenes"):
        evaluar(origenes=origenes)


# ================================================================================================= modelo.fin (regla 6, A6)

FIN_VAL, FIN_PRU = PARTICION.fin_busqueda, PARTICION.fin_entrenamiento  # 2023-01-31 y 2023-03-31


def mensaje_fin(momento: str, fin: date, fase: str, atributo: str, exigido: date) -> str:
    return (f"constante: {momento} de ajustar() declara fin = {fin}, pero los orígenes son de {fase} y exigen fin = {exigido} "
            f"(particion.{atributo}). Entrena con objetivos <= {exigido} o evalúa los orígenes de la fase de este modelo")


class SinAjustar(Constante):
    """Falla si el arnés llega a ajustarlo: el rechazo debe ocurrir ANTES."""

    def ajustar(self, serie, calendario):
        raise AssertionError("no se debía llamar a ajustar()")


class CambiaFinAlAjustar(Constante):
    """Se declara bien y cambia `fin` dentro de `ajustar()`."""

    def __init__(self, nuevo) -> None:
        super().__init__()
        self.nuevo = nuevo

    def ajustar(self, serie, calendario):
        super().ajustar(serie, calendario)
        if self.nuevo is None:
            del self.fin
        else:
            self.fin = self.nuevo


def test_la_particion_es_obligatoria_y_solo_por_nombre():
    argumentos = (Constante(), hacer_serie(), hacer_calendario(), PARTICION.origenes_prueba, 3, (0.5,))
    with pytest.raises(TypeError, match="particion"):
        ev.evaluar_origen_rodante(*argumentos)
    with pytest.raises(TypeError, match="positional"):
        ev.evaluar_origen_rodante(*argumentos, PARTICION)


@pytest.mark.parametrize("quitar", ["sin atributo", None, pd.NaT])
def test_fin_ausente_es_error_antes_de_ajustar(quitar):
    modelo = SinAjustar(fin=quitar)
    if quitar == "sin atributo":
        del modelo.fin
    mensaje = ("constante: falta `fin`, el último día objetivo usado para estimar sus parámetros. "
               f"Declara modelo.fin = {FIN_PRU} (date o Timestamp) y entrena hasta ahí")
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(modelo)


@pytest.mark.parametrize("fin", ["2023-03-31", 20230331, np.datetime64("2023-03-31")])
def test_fin_que_no_es_date_ni_timestamp_es_error(fin):
    """Un entero se leería como nanosegundos desde 1970: no se adivina."""
    mensaje = f"constante: `fin` debe ser date o Timestamp y es {fin!r}. Declara modelo.fin = {FIN_PRU}"
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(SinAjustar(fin=fin))


@pytest.mark.parametrize("fin", [FIN_PRU, pd.Timestamp(FIN_PRU)])
def test_fin_de_prueba_acepta_date_y_timestamp(fin):
    pd.testing.assert_frame_equal(evaluar(Constante(fin=fin)), evaluar())


@pytest.mark.parametrize("fin", [FIN_VAL, pd.Timestamp(FIN_VAL)])
def test_fin_de_busqueda_en_validacion_acepta_date_y_timestamp(fin):
    assert len(evaluar(Constante(fin=fin), origenes=PARTICION.origenes_validacion)) == 2 * 2 * 3


@pytest.mark.parametrize("fin", [FIN_PRU + timedelta(days=1), FIN_PRU - timedelta(days=1), date(2023, 12, 31)])
def test_fin_posterior_o_anterior_al_de_la_prueba_es_error(fin):
    mensaje = mensaje_fin("antes", fin, "prueba", "fin_entrenamiento", FIN_PRU)
    for declarado in (fin, pd.Timestamp(fin)):
        with pytest.raises(ValueError, match=error_exacto(mensaje)):
            evaluar(SinAjustar(fin=declarado))


def test_modelo_de_busqueda_evaluado_en_prueba_es_error():
    mensaje = mensaje_fin("antes", FIN_VAL, "prueba", "fin_entrenamiento", FIN_PRU)
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(SinAjustar(fin=FIN_VAL))


def test_modelo_final_evaluado_en_validacion_es_error():
    """El caso grave: el modelo final ya vio los objetivos de la validación."""
    mensaje = mensaje_fin("antes", FIN_PRU, "validación", "fin_busqueda", FIN_VAL)
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(SinAjustar(fin=FIN_PRU), origenes=PARTICION.origenes_validacion)


@pytest.mark.parametrize("fin", [FIN_VAL, FIN_PRU])
def test_fases_mezcladas_es_error_con_cualquier_fin(fin):
    mensaje = (f"Los orígenes mezclan fases: 2 de validación (< {FIN_PRU}) y 2 de prueba (>= {FIN_PRU}). "
               "Evalúa cada fase por separado, con el modelo entrenado para ella")
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(SinAjustar(fin=fin), origenes=(*PARTICION.origenes_prueba, *PARTICION.origenes_validacion))


def test_origen_anterior_a_fin_es_error():
    origen = FIN_VAL - timedelta(days=1)
    mensaje = (f"El origen {origen} es anterior a fin = {FIN_VAL} (particion.fin_busqueda): parte de sus objetivos se usó para "
               f"entrenar. Usa orígenes >= {FIN_VAL}")
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(SinAjustar(fin=FIN_VAL), origenes=(origen, *PARTICION.origenes_validacion))


@pytest.mark.parametrize("origen, fin", [(FIN_VAL, FIN_VAL), (FIN_PRU - timedelta(days=1), FIN_VAL), (FIN_PRU, FIN_PRU)],
                         ids=["origen = fin_busqueda", "un día antes de fin_entrenamiento", "origen = fin_entrenamiento"])
def test_fronteras_de_las_fases(origen, fin):
    assert set(evaluar(Constante(fin=fin), origenes=(origen,))["origen"]) == {origen}
    otro = FIN_PRU if fin == FIN_VAL else FIN_VAL
    with pytest.raises(ValueError, match="exigen fin"):
        evaluar(SinAjustar(fin=otro), origenes=(origen,))


def test_fin_cambiado_dentro_de_ajustar_es_error():
    mensaje = mensaje_fin("después", date(2023, 12, 31), "prueba", "fin_entrenamiento", FIN_PRU)
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar(CambiaFinAlAjustar(date(2023, 12, 31)))
    with pytest.raises(ValueError, match="falta `fin`"):
        evaluar(CambiaFinAlAjustar(None))


def test_cambiar_fin_de_date_al_mismo_dia_en_timestamp_no_es_error():
    pd.testing.assert_frame_equal(evaluar(CambiaFinAlAjustar(pd.Timestamp(FIN_PRU))), evaluar())


# ================================================================================================= metricas

def test_metricas_mae_y_rmse_a_mano():
    t = evaluar_metricas()
    assert valor(t, A, "mae") == pytest.approx((1 + 2 + 3) / 3)
    assert valor(t, B, "mae") == pytest.approx((10 + 20 + 30) / 3)
    assert valor(t, "TODAS", "mae") == pytest.approx(66 / 6)
    assert valor(t, A, "rmse") == pytest.approx((14 / 3) ** 0.5)
    # filas juntas (D5): NO es el promedio de los RMSE por ruta
    assert valor(t, "TODAS", "rmse") == pytest.approx(((14 + 1400) / 6) ** 0.5)


@pytest.mark.parametrize("m", ["mase", "mase_12m"])
def test_metricas_mase_agregada_es_promedio_simple_por_ruta(m):
    t = evaluar_metricas()
    assert valor(t, A, m) == pytest.approx(2 / 10) and valor(t, B, m) == pytest.approx(20 / 20)
    assert valor(t, "TODAS", m) == pytest.approx((0.2 + 1.0) / 2)  # 0,6; no 11/15 (MAE junta / escala media)
    # también por tramo y por h: h = 2–3 → A 2,5/10, B 25/20
    assert valor(t, "TODAS", m, "tramo", "2-3") == pytest.approx((0.25 + 1.25) / 2)
    assert valor(t, "TODAS", m, "h", "1") == pytest.approx((0.1 + 0.5) / 2)


def test_metricas_mase_y_mase_12m_usan_escalas_distintas():
    s = hacer_serie()
    # antes de los últimos 365 días de train, A salta de semana en semana: |dif| grande solo en la parte vieja
    vieja = (s.ruta_id == A) & (s.fecha < date(2022, 2, 1))
    s.loc[vieja, "pasajeros"] += 1000 * ((pd.to_datetime(s.loc[vieja, "fecha"]).dt.day // 8) % 2)
    t = evaluar_metricas(serie=s)
    assert valor(t, A, "mase_12m") == pytest.approx(0.2) and valor(t, A, "mase") < 0.2


def test_metricas_cobertura_y_pinball_a_mano():
    t = evaluar_metricas()
    # q0.9 − y = (3, 0, 5) en A (el 0 es empate: cubierto) y (12, −18, 32) en B
    assert valor(t, A, "cobertura_q0.9") == pytest.approx(1.0)
    assert valor(t, B, "cobertura_q0.9") == pytest.approx(2 / 3)
    assert valor(t, "TODAS", "cobertura_q0.9") == pytest.approx(5 / 6)
    assert valor(t, A, "cobertura_q0.5") == pytest.approx(2 / 3)
    # pinball 0,9: A = (0,3 + 0 + 0,5)/3; B = (1,2 + 0,9·18 + 3,2)/3 = 20,6/3
    assert valor(t, A, "pinball_q0.9") == pytest.approx(0.8 / 3)
    assert valor(t, B, "pinball_q0.9") == pytest.approx(20.6 / 3)
    assert valor(t, "TODAS", "pinball_q0.9") == pytest.approx(21.4 / 6)


def test_metricas_por_tramo_y_por_h():
    t = evaluar_metricas()
    assert valor(t, A, "mae", "tramo", "1-1") == pytest.approx(1.0)
    assert valor(t, A, "mae", "tramo", "2-3") == pytest.approx(2.5)
    assert [valor(t, A, "mae", "h", str(h)) for h in (1, 2, 3)] == pytest.approx([1, 2, 3])


def test_metricas_n_dias_cuenta_pares_origen_fecha():
    t = evaluar_metricas()
    assert valor(t, A, "mae", columna="n_dias") == 2 * 3 and valor(t, "TODAS", "mae", columna="n_dias") == 2 * 2 * 3
    assert valor(t, "TODAS", "mase", "h", "2", "n_dias") == 4


def test_metricas_tabla_completa_y_ordenada():
    t = evaluar_metricas()
    assert list(t.columns) == ["ruta_id", "agrupacion", "valor_agrupacion", "metrica", "valor", "n_dias"]
    assert len(t) == 3 * (1 + 2 + 3) * 8  # (A, B, TODAS) × (total + 2 tramos + 3 h) × (4 + 2 cuantiles × 2)
    assert not t.duplicated(["ruta_id", "agrupacion", "valor_agrupacion", "metrica"]).any()
    assert list(dict.fromkeys(t.ruta_id)) == [A, B, "TODAS"]
    assert list(dict.fromkeys(zip(t.agrupacion, t.valor_agrupacion))) == [
        ("total", "total"), ("tramo", "1-1"), ("tramo", "2-3"), ("h", "1"), ("h", "2"), ("h", "3")]
    assert list(dict.fromkeys(t.metrica)) == ["mae", "rmse", "mase", "mase_12m", "pinball_q0.5", "pinball_q0.9",
                                              "cobertura_q0.5", "cobertura_q0.9"]


def test_metricas_la_mascara_sale_de_la_serie_aunque_pred_traiga_y():
    """Los `pred_test` de Camila traen el 0 del día sin registro: no debe contar."""
    s = marcar_sin_registro(hacer_serie(), A, [date(2023, 4, 10)])  # h = 3 del primer origen
    p = hacer_pred()
    p.loc[(p.ruta_id == A) & (p.fecha == date(2023, 4, 10)), "y"] = 0.0
    t = evaluar_metricas(p, s)
    assert valor(t, A, "mae") == pytest.approx((1 + 2 + 3 + 1 + 2) / 5) and valor(t, A, "mae", columna="n_dias") == 5
    assert valor(t, "TODAS", "mae", columna="n_dias") == 11


def test_metricas_grupo_sin_observados_da_nan_y_cero_dias():
    s = marcar_sin_registro(hacer_serie(), A, [date(2023, 4, 8), date(2023, 4, 15)])  # h = 1 de los dos orígenes
    t = evaluar_metricas(serie=s)
    for m in ("mae", "rmse", "mase", "mase_12m", "pinball_q0.9", "cobertura_q0.9"):
        assert np.isnan(valor(t, A, m, "h", "1")) and valor(t, A, m, "h", "1", "n_dias") == 0
    assert valor(t, "TODAS", "mae", "h", "1") == pytest.approx(10.0)  # solo quedan las filas de B
    assert np.isnan(valor(t, "TODAS", "mase", "h", "1"))  # el promedio simple exige todas las rutas


def test_metricas_y_distinta_de_la_serie_es_error():
    p = hacer_pred()
    p.loc[4, "y"] += 1
    with pytest.raises(ValueError, match="no coincide"):
        evaluar_metricas(p)
    p.loc[4, "y"] = np.nan  # un NaN que la serie no tiene escondería un día del error
    with pytest.raises(ValueError, match="no coincide"):
        evaluar_metricas(p)


def test_metricas_objetivo_que_no_esta_en_la_serie_es_error():
    s = hacer_serie()
    mensaje = f"2 objetivo(s) no están en la serie; el primero: {A}, 2023-04-08"
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar_metricas(hacer_pred(), s[s.fecha != date(2023, 4, 8)])


def test_metricas_objetivo_dentro_del_train_es_error():
    """Evaluar la validación con la escala de la prueba (A2) es un error, no un número raro."""
    pred_val = hacer_pred(origenes=PARTICION.origenes_validacion)
    with pytest.raises(ValueError, match="fin_escala"):
        evaluar_metricas(pred_val)
    t = evaluar_metricas(pred_val, fin_escala=PARTICION.fin_busqueda)
    assert valor(t, A, "mase") == pytest.approx(0.2)


def test_metricas_validacion_acepta_origen_igual_a_fin_busqueda():
    """Frontera: el primer objetivo es fin_busqueda + 1; un día antes, ya no."""
    fin = PARTICION.fin_busqueda
    justa, antes = (replace(PARTICION, origenes_validacion=(o,)) for o in (fin, fin - timedelta(days=1)))
    evaluar_metricas(hacer_pred(origenes=justa.origenes_validacion), particion=justa, fin_escala=fin)
    with pytest.raises(ValueError, match="<= fin_escala"):
        evaluar_metricas(hacer_pred(origenes=antes.origenes_validacion), particion=antes, fin_escala=fin)


@pytest.mark.parametrize("fin", [
    date(2023, 1, 30), date(2023, 2, 1), date(2023, 2, 28), date(2023, 3, 30), date(2023, 4, 1), date(2022, 1, 1)])
def test_metricas_fin_escala_solo_admite_los_dos_cortes_de_la_particion(fin):
    """A2: ningún corte intermedio. 2023-02-28 está dentro de (fin_busqueda, fin_entrenamiento) y antes se aceptaba."""
    mensaje = f"fin_escala debe ser fin_entrenamiento (2023-03-31) o fin_busqueda (2023-01-31) y es {fin}"
    for origenes in (PARTICION.origenes_prueba, PARTICION.origenes_validacion):
        with pytest.raises(ValueError, match=error_exacto(mensaje)):
            evaluar_metricas(hacer_pred(origenes=origenes), fin_escala=fin)


def test_metricas_fin_escala_acepta_texto_y_timestamp_de_un_corte():
    pred = hacer_pred(origenes=PARTICION.origenes_validacion)
    esperada = evaluar_metricas(pred, fin_escala=PARTICION.fin_busqueda)
    for fin in ("2023-01-31", pd.Timestamp("2023-01-31")):
        pd.testing.assert_frame_equal(evaluar_metricas(pred, fin_escala=fin), esperada)


def test_metricas_prueba_con_la_escala_de_la_validacion_es_error():
    """A2: antes se aceptaba y daba una MASE con la escala equivocada."""
    with pytest.raises(ValueError, match="orígenes de validación"):
        evaluar_metricas(fin_escala=PARTICION.fin_busqueda)


O1, O2 = PARTICION.origenes_prueba
V1, V2 = PARTICION.origenes_validacion
EXTRA = date(2023, 4, 21)


@pytest.mark.parametrize("origenes, sobran, faltan", [
    ((O1,), [], [O2]), ((O1, O2, EXTRA), [EXTRA], []), ((O1, EXTRA), [EXTRA], [O2])], ids=["falta", "sobra", "otro"])
def test_metricas_exige_exactamente_los_origenes_de_prueba(origenes, sobran, faltan):
    mensaje = (f"Los orígenes del pronóstico no son exactamente los 2 orígenes de prueba de la partición: "
               f"sobran {[str(o) for o in sobran]} y faltan {[str(o) for o in faltan]}")
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar_metricas(hacer_pred(origenes=origenes))


@pytest.mark.parametrize("origenes, sobran, faltan", [
    ((V2,), [], [V1]), ((V1, V2, O1), [O1], []), ((V1, date(2023, 2, 18)), [date(2023, 2, 18)], [V2])],
    ids=["falta", "sobra uno de prueba", "otro"])
def test_metricas_exige_exactamente_los_origenes_de_validacion(origenes, sobran, faltan):
    mensaje = (f"Los orígenes del pronóstico no son exactamente los 2 orígenes de validación de la partición: "
               f"sobran {[str(o) for o in sobran]} y faltan {[str(o) for o in faltan]}")
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        evaluar_metricas(hacer_pred(origenes=origenes), fin_escala=PARTICION.fin_busqueda)


def test_evaluar_origen_rodante_si_admite_origenes_fuera_de_la_particion():
    """El arnés no exige la lista exacta de orígenes, solo una fase coherente con `fin`; la lista la exige `metricas`."""
    assert set(evaluar(origenes=(EXTRA,))["origen"]) == {EXTRA}


@pytest.mark.parametrize("dano, mensaje", [(d, m) for k, (d, m) in DANOS.items() if k != "falta columna"],
                         ids=[k for k in DANOS if k != "falta columna"])
def test_metricas_rechaza_predicciones_que_rompen_el_contrato(dano, mensaje):
    with pytest.raises((ValueError, KeyError), match=mensaje):
        evaluar_metricas(dano(hacer_pred()))


@pytest.mark.parametrize("tramos", [((1, 2),), ((1, 1), (3, 3)), ((2, 3),), ((1, 2), (2, 3)), ((1, 4),), ()])
def test_metricas_tramos_que_no_cubren_el_horizonte_es_error(tramos):
    with pytest.raises(ValueError, match="tramos"):
        ev.metricas(hacer_pred(), hacer_serie(), PARTICION, tramos=tramos)


def test_metricas_acepta_fechas_timestamp_y_no_modifica_entradas():
    p, s = hacer_pred(), hacer_serie()
    p_ts = p.assign(origen=pd.to_datetime(p.origen), fecha=pd.to_datetime(p.fecha))
    cp, cs = p_ts.copy(deep=True), s.copy(deep=True)
    pd.testing.assert_frame_equal(evaluar_metricas(p_ts, s), evaluar_metricas(p, s))
    pd.testing.assert_frame_equal(p_ts, cp)
    pd.testing.assert_frame_equal(s, cs)


# ================================================================================================= desde archivo

def test_metricas_desde_archivo_agrega_el_modelo(tmp_path):
    ruta = tmp_path / "pred_test_mi_modelo.parquet"
    hacer_pred().to_parquet(ruta, index=False)
    t = ev.metricas_desde_archivo(ruta, hacer_serie(), PARTICION, tramos=TRAMOS)
    assert set(t["modelo"]) == {"mi_modelo"} and list(t.columns)[0] == "modelo"
    pd.testing.assert_frame_equal(t.drop(columns="modelo"), evaluar_metricas())


def test_metricas_desde_archivo_inexistente_es_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        ev.metricas_desde_archivo(tmp_path / "pred_test_x.parquet", hacer_serie(), PARTICION, tramos=TRAMOS)


def test_metricas_desde_archivo_con_otro_nombre_es_error(tmp_path):
    hacer_pred().to_parquet(tmp_path / "otro.parquet", index=False)
    with pytest.raises(ValueError, match="pred_test_"):
        ev.metricas_desde_archivo(tmp_path / "otro.parquet", hacer_serie(), PARTICION, tramos=TRAMOS)


@pytest.mark.parametrize("origenes", [
    PARTICION.origenes_prueba[:1], (*PARTICION.origenes_prueba, date(2023, 4, 21)), (date(2023, 4, 8), date(2023, 4, 14))])
def test_metricas_desde_archivo_exige_exactamente_los_origenes_de_prueba(tmp_path, origenes):
    """Comparación justa (núcleo §6): no se comparan modelos evaluados sobre orígenes distintos."""
    ruta = tmp_path / "pred_test_m.parquet"
    hacer_pred(origenes=origenes).to_parquet(ruta, index=False)
    with pytest.raises(ValueError, match="orígenes de prueba"):
        ev.metricas_desde_archivo(ruta, hacer_serie(), PARTICION, tramos=TRAMOS)


# ================================================================================================= dispersión

def _serie_una_ruta(y, inicio=INICIO) -> tuple[pd.DataFrame, ev.Particion]:
    f = pd.date_range(inicio, periods=len(y), freq="D")
    s = pd.DataFrame({"ruta_id": A, "fecha": f.date, "pasajeros": y, "sin_registro": False})
    return s, replace(PARTICION, inicio_entrenamiento=f[0].date(), fin_entrenamiento=f[-1].date())


POCOS_DATOS = f"{A}: se necesitan al menos 2 días y 2 pares (t, t − 7) observados en train"


@pytest.mark.parametrize("observados", [[], [3], [3, 10], list(range(8))],
                         ids=["ninguno", "un día", "un par", "ocho días y un solo par"])
def test_dispersion_con_menos_de_2_dias_o_2_pares_es_error(observados):
    """20 días de train, pero solo tienen registro los de `observados` (posiciones)."""
    s, p = _serie_una_ruta(np.arange(1, 21))
    s.loc[~s.index.isin(observados), ["sin_registro", "pasajeros"]] = [True, 0]
    with pytest.raises(ValueError, match=error_exacto(POCOS_DATOS)):
        ev.diagnostico_dispersion(s, p)


def test_dispersion_frontera_con_exactamente_2_pares_esta_definida():
    s, p = _serie_una_ruta(np.arange(1, 21))
    s.loc[~s.index.isin([0, 1, 7, 8]), ["sin_registro", "pasajeros"]] = [True, 0]
    s.loc[8, "pasajeros"] = 12  # pares: 8 − 1 = 7 y 12 − 2 = 10; var(ddof=1) = 4,5; media = (1 + 2 + 8 + 12)/4 = 5,75
    d = ev.diagnostico_dispersion(s, p).iloc[0]
    assert d["n_dias"] == 4 and d["n_pares"] == 2
    assert d["razon_residuos"] == pytest.approx(4.5 / 11.5)


def test_dispersion_caso_a_mano():
    # y: 8 días; media = (1+2+3+4+5+6+7+12)/8 = 5; var(ddof=1) = (16+9+4+1+0+1+4+49)/7 = 12 → 12/5 = 2,4
    s, p = _serie_una_ruta([1, 2, 3, 4, 5, 6, 7, 12, 4])  # el noveno día añade el segundo par
    p = replace(p, fin_entrenamiento=p.inicio_entrenamiento + timedelta(days=7))
    with pytest.raises(ValueError, match=error_exacto(POCOS_DATOS)):  # un solo par: no hay varianza
        ev.diagnostico_dispersion(s, p)
    s, p = _serie_una_ruta([1, 2, 3, 4, 5, 6, 7, 12, 5])
    d = ev.diagnostico_dispersion(s, p).iloc[0]
    # media = 45/9 = 5; var = (84)/8 = 10,5 → 2,1. Pares: 12−1 = 11 y 5−2 = 3; var(ddof=1) = 32 → 32/(2·5) = 3,2
    assert d["media"] == pytest.approx(5.0) and d["varianza"] == pytest.approx(10.5)
    assert d["razon_cruda"] == pytest.approx(2.1)
    assert d["varianza_residuos"] == pytest.approx(32.0) and d["razon_residuos"] == pytest.approx(3.2)
    assert d["n_dias"] == 9 and d["n_pares"] == 2


def test_dispersion_poisson_iid_da_uno_en_ambas():
    s, p = _serie_una_ruta(np.random.default_rng(0).poisson(200, 6000))
    d = ev.diagnostico_dispersion(s, p).iloc[0]
    assert d["razon_cruda"] == pytest.approx(1.0, abs=0.06) and d["razon_residuos"] == pytest.approx(1.0, abs=0.06)


def test_dispersion_la_estacionalidad_infla_la_cruda_pero_no_la_de_residuos():
    media = np.tile([100, 100, 100, 100, 300, 300, 300], 800)
    s, p = _serie_una_ruta(np.random.default_rng(1).poisson(media))
    d = ev.diagnostico_dispersion(s, p).iloc[0]
    assert d["razon_cruda"] > 20 and d["razon_residuos"] == pytest.approx(1.0, abs=0.07)


def test_dispersion_binomial_negativa_es_mayor_que_uno():
    # media 100, k = 5 → Var/media = 1 + 100/5 = 21
    s, p = _serie_una_ruta(np.random.default_rng(2).negative_binomial(5, 5 / 105, 8000))
    d = ev.diagnostico_dispersion(s, p).iloc[0]
    assert d["razon_cruda"] == pytest.approx(21, rel=0.08) and d["razon_residuos"] == pytest.approx(21, rel=0.08)


def test_dispersion_solo_usa_train_y_dias_observados():
    s = hacer_serie()
    s["pasajeros"] = np.random.default_rng(0).poisson(100, len(s))
    s = marcar_sin_registro(s, A, [date(2022, 5, 1)])
    s2 = s.copy()
    fuera = (s2.fecha > PARTICION.fin_entrenamiento) | (s2.fecha < INICIO) | s2.sin_registro
    s2.loc[fuera, "pasajeros"] = 10**6
    d = ev.diagnostico_dispersion(s, PARTICION)
    pd.testing.assert_frame_equal(d, ev.diagnostico_dispersion(s2, PARTICION))
    n = (PARTICION.fin_entrenamiento - INICIO).days + 1
    assert d.n_dias.tolist() == [n - 1, n] and d.n_pares.tolist() == [n - 7 - 2, n - 7]


def test_dispersion_media_cero_es_error():
    s, p = _serie_una_ruta(np.zeros(30, dtype=int))
    mensaje = f"{A}: la media de train es 0.0; la razón varianza/media no está definida"
    with pytest.raises(ValueError, match=error_exacto(mensaje)):
        ev.diagnostico_dispersion(s, p)


# ================================================================================================= datos reales

@pytest.fixture(scope="module")
def serie_real() -> pd.DataFrame:
    return pd.read_parquet(ROOT / "data" / "processed" / "m1" / "demanda_diaria.parquet")


@pytest.fixture(scope="module")
def calendario_real() -> pd.DataFrame:
    return pd.read_parquet(ROOT / "data" / "processed" / "m1" / "calendario.parquet")


@pytest.mark.parametrize("nombre", MODELOS_CAMILA)
def test_el_arnes_reproduce_los_pred_test_de_camila(nombre, serie_real, calendario_real, particion_real):
    modelo = {m.nombre: m for m in ref.construir_modelos(load_config(CONFIG_REFERENCIA))}[nombre]
    nuevo = ev.evaluar_origen_rodante(modelo, serie_real, calendario_real, particion_real.origenes_prueba,
                                      particion_real.horizonte, particion=particion_real)
    guardado = pd.read_parquet(CARPETA_PRED / f"pred_test_{nombre}.parquet")
    clave = ["origen", "ruta_id", "h"]
    guardado = guardado.sort_values(clave).reset_index(drop=True).astype({"y": float})
    nuevo = nuevo.sort_values(clave).reset_index(drop=True)
    assert list(nuevo.columns) == list(guardado.columns) and len(nuevo) == 40 * 6 * 30
    pd.testing.assert_frame_equal(nuevo, guardado, rtol=1e-6, check_dtype=False)


@pytest.mark.parametrize("nombre", MODELOS_CAMILA)
def test_metricas_reales_por_un_camino_independiente(nombre, serie_real, particion_real):
    """Se recalcula con pandas/sklearn desde los archivos, sin ninguna función de `evaluacion`."""
    t = ev.metricas_desde_archivo(CARPETA_PRED / f"pred_test_{nombre}.parquet", serie_real, particion_real)
    p = pd.read_parquet(CARPETA_PRED / f"pred_test_{nombre}.parquet")
    s = serie_real.assign(fecha=pd.to_datetime(serie_real["fecha"])).sort_values(["ruta_id", "fecha"])
    s = s[s["fecha"].between("2021-06-01", "2022-12-31")]
    assert not s["sin_registro"].any()
    s["dif"] = s.groupby("ruta_id")["pasajeros"].diff(7).abs()
    escala = s.groupby("ruta_id")["dif"].mean()
    s12 = s[s["fecha"] >= "2022-01-01"].copy()
    s12["dif"] = s12.groupby("ruta_id")["pasajeros"].diff(7).abs()
    assert set(s12.groupby("ruta_id")["dif"].count()) == {358}  # A4
    escala12 = s12.groupby("ruta_id")["dif"].mean()
    p["e"] = p["y"] - p["punto"]
    mae_ruta = p["e"].abs().groupby(p["ruta_id"]).mean()
    for r in mae_ruta.index:
        assert valor(t, r, "mae") == pytest.approx(mae_ruta[r], rel=1e-12)
        assert valor(t, r, "mase") == pytest.approx(mae_ruta[r] / escala[r], rel=1e-12)
        assert valor(t, r, "mase_12m") == pytest.approx(mae_ruta[r] / escala12[r], rel=1e-12)
    assert valor(t, "TODAS", "mase") == pytest.approx((mae_ruta / escala).mean(), rel=1e-12)
    assert valor(t, "TODAS", "rmse") == pytest.approx((p["e"] ** 2).mean() ** 0.5, rel=1e-12)
    largo = p[p["h"].between(15, 30)]
    assert valor(t, "TODAS", "mae", "tramo", "15-30") == pytest.approx(largo["e"].abs().mean(), rel=1e-12)
    assert valor(t, "TODAS", "mae", "tramo", "15-30", "n_dias") == 40 * 6 * 16
    for q in (0.5, 0.75, 0.9, 0.95):
        assert valor(t, "TODAS", f"pinball_q{q:g}") == pytest.approx(mean_pinball_loss(p["y"], p[f"q{q:g}"], alpha=q))
        assert valor(t, "TODAS", f"cobertura_q{q:g}") == pytest.approx((p["y"] <= p[f"q{q:g}"]).mean(), rel=1e-12)


# ================================================================================================= main y CLI

def cfg_pequena(tmp_path: Path) -> dict:
    s = hacer_serie()
    s["pasajeros"] = np.random.default_rng(0).poisson(100, len(s))
    s.to_parquet(tmp_path / "serie.parquet", index=False)
    cfg = apply_overrides(load_config(CONFIG), [
        f"datos.diaria={tmp_path / 'serie.parquet'}", "datos.inicio_entrenamiento=2022-01-01",
        "datos.fin_busqueda=2023-01-31", "datos.fin_entrenamiento=2023-03-31",
        "particion.validacion.ultimo_origen=2023-02-17", "particion.prueba.ultimo_origen=2023-04-14",
        "particion.prueba.n_origenes=2", "particion.horizonte=3", "horizontes.tramos=[[1, 1], [2, 3]]",
        "cuantiles=[0.5, 0.9]", f"predicciones=[{tmp_path / 'pred_test_m.parquet'}]",
        f"salida.carpeta={tmp_path / 'salida'}"])
    pred = ev.evaluar_origen_rodante(Constante(), s, hacer_calendario(), PARTICION.origenes_prueba, 3, (0.5, 0.9),
                                     particion=PARTICION)
    pred.to_parquet(tmp_path / "pred_test_m.parquet", index=False)
    return cfg


def test_main_escribe_las_cuatro_salidas_e_imprime_config_y_tiempo(tmp_path, capsys, config_impresa):
    cfg = cfg_pequena(tmp_path)
    assert ev.main(cfg) == 0
    impreso = capsys.readouterr().out
    assert config_impresa(impreso)["cuantiles"] == [0.5, 0.9] and "Tiempo total" in impreso
    salida = tmp_path / "salida"
    assert sorted(p.name for p in salida.iterdir()) == ["dispersion.json", "metricas_m.parquet", "metricas_resumen.json",
                                                        "particion.json"]
    tabla = pd.read_parquet(salida / "metricas_m.parquet")
    resumen = json.loads((salida / "metricas_resumen.json").read_text(encoding="utf-8"))["modelos"]["m"]
    assert set(resumen) == {"TODAS", "por_ruta"} and set(resumen["por_ruta"]) == {A, B}
    assert set(resumen["TODAS"]) == set(tabla["metrica"])
    assert resumen["por_ruta"][A]["mase"] == pytest.approx(valor(tabla, A, "mase"))
    particion = json.loads((salida / "particion.json").read_text(encoding="utf-8"))
    assert particion["origenes_prueba"] == ["2023-04-07", "2023-04-14"] and len(particion["huella"]) == 64
    assert {d["ruta_id"] for d in json.loads((salida / "dispersion.json").read_text(encoding="utf-8"))["rutas"]} == {A, B}


def test_main_es_determinista_y_no_toca_las_predicciones(tmp_path):
    cfg = cfg_pequena(tmp_path)
    antes = (tmp_path / "pred_test_m.parquet").read_bytes()
    ev.main(cfg)
    uno = {p.name: p.read_bytes() for p in (tmp_path / "salida").iterdir()}
    ev.main(cfg)
    assert uno == {p.name: p.read_bytes() for p in (tmp_path / "salida").iterdir()}
    assert (tmp_path / "pred_test_m.parquet").read_bytes() == antes


def test_main_escribe_null_donde_no_hay_dias_observados(tmp_path):
    cfg = cfg_pequena(tmp_path)
    s = pd.read_parquet(tmp_path / "serie.parquet")
    todos = [o + timedelta(days=h) for o in PARTICION.origenes_prueba for h in (1, 2, 3)]
    marcar_sin_registro(s, A, todos).to_parquet(tmp_path / "serie.parquet", index=False)
    ev.main(cfg)
    r = json.loads((tmp_path / "salida" / "metricas_resumen.json").read_text(encoding="utf-8"))["modelos"]["m"]
    assert r["por_ruta"][A]["mae"] is None and r["por_ruta"][B]["mae"] is not None


def test_main_cuantiles_del_archivo_distintos_de_la_config_es_error(tmp_path):
    cfg = apply_overrides(cfg_pequena(tmp_path), ["cuantiles=[0.5, 0.75, 0.9]"])
    with pytest.raises(ValueError, match="cuantiles"):
        ev.main(cfg)


def test_main_dos_archivos_del_mismo_modelo_es_error(tmp_path):
    cfg = cfg_pequena(tmp_path)
    cfg["predicciones"] = cfg["predicciones"] * 2
    with pytest.raises(ValueError, match="repetid"):
        ev.main(cfg)


def test_cli_con_set(tmp_path, capsys):
    (tmp_path / "c.yaml").write_text(yaml.safe_dump(cfg_pequena(tmp_path)), encoding="utf-8")
    destino = tmp_path / "otra"
    assert ev._cli(["--config", str(tmp_path / "c.yaml"), "--set", f"salida.carpeta={destino}"]) == 0
    assert (destino / "metricas_m.parquet").is_file()
    with pytest.raises(ValueError, match="inexistente"):
        ev._cli(["--config", str(tmp_path / "c.yaml"), "--set", "no.existe=1"])


def test_los_resultados_versionados_son_los_que_da_el_codigo(serie_real, particion_real):
    """`results/data/m1/evaluacion/` no está desactualizado respecto de los `pred_test` y del código."""
    carpeta = CARPETA_PRED / "evaluacion"
    for nombre in MODELOS_CAMILA:
        t = ev.metricas_desde_archivo(CARPETA_PRED / f"pred_test_{nombre}.parquet", serie_real, particion_real)
        pd.testing.assert_frame_equal(pd.read_parquet(carpeta / f"metricas_{nombre}.parquet"), t, rtol=1e-9)
    huella = json.loads((carpeta / "particion.json").read_text(encoding="utf-8"))["huella"]
    assert huella == particion_real.huella()


# ================================================================================================= calidad del código

FUNCIONES = [n for n in ast.walk(ast.parse(Path(ev.__file__).read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef)]


@pytest.mark.parametrize("f", FUNCIONES, ids=[f.name for f in FUNCIONES])
def test_toda_firma_tiene_tipos_y_toda_funcion_docstring(f):
    a = f.args
    todos = [*a.posonlyargs, *a.args, *a.kwonlyargs, *(x for x in (a.vararg, a.kwarg) if x)]
    assert [x.arg for x in todos if x.annotation is None and x.arg != "self"] == []
    assert f.returns is not None, "falta el tipo de retorno"
    assert ast.get_docstring(f), "falta el docstring"


def test_las_constantes_compartidas_salen_de_referencia():
    assert ev.COLUMNAS_SERIE is ref.COLUMNAS_SERIE and ev.COLUMNA_MASCARA is ref.COLUMNA_MASCARA
    assert ev.PERIODO_ESTACIONAL == ref.DIAS_SEMANA == 7
    assert ref.COLUMNAS_SERIE == ("ruta_id", "fecha", "pasajeros")  # lista blanca literal (núcleo §5.3, regla 1)
