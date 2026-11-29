"""AN-1: pruebas contra fuga de información de M1 (núcleo §5.3, reglas 1–5; spec de Andrés §3.1).

1. Perturbación: alterar TODO lo posterior al origen no cambia `pronosticar(origen)`. Corre con las dos referencias de Camila
   y los datos reales, y con un modelo de juguete. Incluye el origen = último día de train: ahí la perturbación cubre también
   los parámetros (un modelo que los estime con fechas > fin_entrenamiento queda descubierto). Tres modelos tramposos
   demuestran que la prueba detecta, y un control (alterar lo ANTERIOR sí cambia) que no pasa por trivial.
2. Lista blanca: un espía registra lo que llega a `ajustar()`.
3. Escala de MASE: alterar datos posteriores al corte no la cambia.
Sin internet.
"""

from __future__ import annotations

import socket
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import referencia as ref

ROOT = Path(__file__).resolve().parents[1]
CFG_REF = load_config(ROOT / "configs" / "m1" / "referencia.yaml")
PARTICION = ev.construir_particion(load_config(ROOT / "configs" / "m1" / "evaluacion.yaml"))
COLUMNAS_PRONOSTICO = ["origen", "ruta_id", "fecha", "h", "punto", "q0.5", "q0.75", "q0.9", "q0.95"]


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


@pytest.fixture(scope="module")
def serie() -> pd.DataFrame:
    return pd.read_parquet(ROOT / "data" / "processed" / "m1" / "demanda_diaria.parquet")


@pytest.fixture(scope="module")
def calendario() -> pd.DataFrame:
    return pd.read_parquet(ROOT / "data" / "processed" / "m1" / "calendario.parquet")


# ================================================================================================= modelos de juguete

class UltimoValor:
    """Honesto: repite el último valor observado con fecha ≤ origen. Los cuantiles suman un margen fijo."""

    nombre = "ultimo_valor"

    def ajustar(self, serie, calendario) -> None:
        self.y = {r: g.set_index("fecha")["pasajeros"].astype(float) for r, g in serie.groupby("ruta_id")}

    def _punto(self, ruta, origen, h) -> float:
        y = self.y[ruta]
        return float(y[y.index <= origen].dropna().iloc[-1])

    def pronosticar(self, origen, horizonte, cuantiles) -> pd.DataFrame:
        filas = []
        for r in self.y:
            for h in range(1, horizonte + 1):
                p = self._punto(r, origen, h)
                filas.append({"ruta_id": r, "fecha": origen + timedelta(days=h), "h": h, "punto": p,
                              **{f"q{q:g}": p + 100 * q for q in cuantiles}})
        return pd.DataFrame(filas)


class TramposoMiraElObjetivo(UltimoValor):
    """Fuga burda: devuelve el valor real del día objetivo."""

    def _punto(self, ruta, origen, h):
        return float(self.y[ruta][origen + timedelta(days=h)])


class TramposoRezagoDentroDelHorizonte(UltimoValor):
    """Fuga sutil: usa siempre el rezago de 7 días, que para h > 7 cae DESPUÉS del origen."""

    def _punto(self, ruta, origen, h):
        return float(self.y[ruta][origen + timedelta(days=h - 7)])


class TramposoNormalizaConTodaLaSerie(UltimoValor):
    """Fuga sutil: un parámetro (la media) se estima con toda la serie y no solo con train."""

    def _punto(self, ruta, origen, h):
        return super()._punto(ruta, origen, h) + float(np.nanmean(self.y[ruta].to_numpy(dtype=float)))


class Espia(UltimoValor):
    """Anota qué recibe `ajustar()` y cuántas veces, e intenta estropear lo que recibe."""

    nombre = "espia"

    def __init__(self) -> None:
        self.llamadas: list[tuple[pd.DataFrame, pd.DataFrame]] = []
        self.origenes: list[date] = []

    def ajustar(self, serie, calendario):
        self.llamadas.append((serie.copy(deep=True), calendario.copy(deep=True)))
        super().ajustar(serie.copy(), calendario)
        serie["pasajeros"] = -1.0
        serie["basura"] = 0
        calendario["festivo"] = None

    def pronosticar(self, origen, horizonte, cuantiles):
        self.origenes.append(origen)
        return super().pronosticar(origen, horizonte, cuantiles)


def _de_camila(nombre: str, fin: date):
    cfg = apply_overrides(CFG_REF, [f"datos.fin_entrenamiento={fin}", f"modelos=[{nombre}]"])
    return ref.construir_modelos(cfg)[0]


FABRICAS = {
    "ingenuo_estacional": lambda fin: _de_camila("ingenuo_estacional", fin),
    "regresion_calendario": lambda fin: _de_camila("regresion_calendario", fin),
    "ultimo_valor": lambda fin: UltimoValor(),
}
TRAMPOSOS = {c.__name__: (lambda fin, c=c: c()) for c in (
    TramposoMiraElObjetivo, TramposoRezagoDentroDelHorizonte, TramposoNormalizaConTodaLaSerie)}

# (fin de train del modelo, origen): el origen nunca es anterior al fin de train. La primera pareja de cada fase es
# origen = fin de train, la que también audita los parámetros.
CASOS = [
    (PARTICION.fin_busqueda, PARTICION.fin_busqueda),
    (PARTICION.fin_busqueda, PARTICION.origenes_validacion[0]),
    (PARTICION.fin_busqueda, PARTICION.origenes_validacion[-1]),
    (PARTICION.fin_entrenamiento, PARTICION.fin_entrenamiento),
    (PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[0]),
    (PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[20]),
    (PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[-1]),
]
IDS_CASOS = [f"train_hasta_{f}-origen_{o}" for f, o in CASOS]


def por_mil(s: pd.DataFrame, filas: pd.Series) -> pd.DataFrame:
    s = s.copy()
    s.loc[filas, "pasajeros"] = s.loc[filas, "pasajeros"] * 1000 + 1  # + 1: que un 0 también cambie
    return s


def aleatoria(s: pd.DataFrame, filas: pd.Series) -> pd.DataFrame:
    s = s.copy()
    s.loc[filas, "pasajeros"] = np.random.default_rng(2026).integers(0, 20_000, int(filas.sum()))
    return s


def borrada(s: pd.DataFrame, filas: pd.Series) -> pd.DataFrame:
    """Marcar el futuro como sin registro tampoco puede influir (la máscara de un día solo depende de ese día)."""
    s = s.copy()
    s.loc[filas, ["pasajeros", "sin_registro"]] = [0, True]
    return s


def pronostico(fabrica, fin, serie, calendario, origen) -> pd.DataFrame:
    """Solo las columnas del pronóstico: `y` sí cambia al alterar el futuro, y es correcto."""
    return ev.evaluar_origen_rodante(fabrica(fin), serie, calendario, [origen], PARTICION.horizonte)[COLUMNAS_PRONOSTICO]


def cambia(fabrica, fin, serie, calendario, origen, perturbar, posteriores: bool = True) -> bool:
    fechas = pd.to_datetime(serie["fecha"])
    filas = (fechas > pd.Timestamp(origen)) == posteriores
    base = pronostico(fabrica, fin, serie, calendario, origen)
    return not base.equals(pronostico(fabrica, fin, perturbar(serie, filas), calendario, origen))


# ================================================================================================= 1. perturbación

@pytest.mark.parametrize("perturbar", [por_mil, aleatoria, borrada])
@pytest.mark.parametrize("fin, origen", CASOS, ids=IDS_CASOS)
@pytest.mark.parametrize("nombre", FABRICAS)
def test_alterar_datos_posteriores_al_origen_no_cambia_el_pronostico(nombre, fin, origen, perturbar, serie, calendario):
    assert fin <= origen
    assert not cambia(FABRICAS[nombre], fin, serie, calendario, origen, perturbar)


@pytest.mark.parametrize("perturbar", [por_mil, aleatoria])
@pytest.mark.parametrize("nombre", TRAMPOSOS)
def test_la_perturbacion_detecta_a_los_modelos_tramposos(nombre, perturbar, serie, calendario):
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[0]
    assert cambia(TRAMPOSOS[nombre], fin, serie, calendario, origen, perturbar)


@pytest.mark.parametrize("nombre", FABRICAS)
def test_control_alterar_datos_anteriores_al_origen_si_cambia_el_pronostico(nombre, serie, calendario):
    """Sin este control, «no cambia» podría ser trivial (p. ej. un arnés que no pasara la historia)."""
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[0]
    assert cambia(FABRICAS[nombre], fin, serie, calendario, origen, por_mil, posteriores=False)


@pytest.mark.parametrize("nombre", FABRICAS)
def test_el_pronostico_de_un_origen_no_depende_de_los_demas_origenes(nombre, serie, calendario):
    """D2: en cada origen entra solo la historia ≤ origen; haber pronosticado antes otros orígenes no deja rastro."""
    o = PARTICION.origenes_prueba
    fabrica, fin = FABRICAS[nombre], PARTICION.fin_entrenamiento
    varios = ev.evaluar_origen_rodante(fabrica(fin), serie, calendario, [o[-1], o[0], o[5]], PARTICION.horizonte)
    solo = varios.loc[varios["origen"] == o[0], COLUMNAS_PRONOSTICO].reset_index(drop=True)
    pd.testing.assert_frame_equal(solo, pronostico(fabrica, fin, serie, calendario, o[0]))


# ================================================================================================= 2. lista blanca

@pytest.fixture(scope="module")
def espiado(serie, calendario):
    s, c = serie.copy(deep=True), calendario.copy(deep=True)
    s.loc[(s["fecha"] == date(2022, 5, 1)) & (s["ruta_id"] == s["ruta_id"].iloc[0]), ["sin_registro", "pasajeros"]] = [
        True, 777]
    s["columna_extra"] = 1.0
    s_antes, c_antes = s.copy(deep=True), c.copy(deep=True)
    espia = Espia()
    pred = ev.evaluar_origen_rodante(espia, s, c, PARTICION.origenes_prueba[:3], PARTICION.horizonte)
    return espia, pred, (s, s_antes), (c, c_antes)


def test_a_ajustar_solo_llegan_las_tres_columnas(espiado):
    recibida, _ = espiado[0].llamadas[0]
    assert list(recibida.columns) == ["ruta_id", "fecha", "pasajeros"]
    assert recibida.index.names == [None] and not recibida.attrs  # nada viaja escondido en el índice ni en attrs


def test_ajustar_se_llama_una_sola_vez_y_pronosticar_una_por_origen(espiado):
    assert len(espiado[0].llamadas) == 1
    assert espiado[0].origenes == list(PARTICION.origenes_prueba[:3])


def test_los_dias_sin_registro_llegan_como_nan_en_pasajeros(espiado):
    recibida, _ = espiado[0].llamadas[0]
    _, _, (s, _), _ = espiado
    assert recibida["pasajeros"].isna().sum() == s["sin_registro"].sum() > 0
    fila = recibida[(recibida["fecha"] == date(2022, 5, 1)) & (recibida["ruta_id"] == s["ruta_id"].iloc[0])]
    assert fila["pasajeros"].isna().all() and len(fila) == 1


def test_ajustar_no_puede_alterar_los_datos_del_llamador(espiado):
    _, _, (s, s_antes), (c, c_antes) = espiado
    pd.testing.assert_frame_equal(s, s_antes)
    pd.testing.assert_frame_equal(c, c_antes)


def test_un_modelo_que_estropea_su_copia_no_contamina_la_y_evaluada(espiado):
    _, pred, (s, _), _ = espiado
    y = s.set_index(["ruta_id", "fecha"])["pasajeros"]
    assert all(y[(r, f)] == v for r, f, v in zip(pred["ruta_id"], pred["fecha"], pred["y"]))


def test_el_calendario_llega_completo(espiado, calendario):
    pd.testing.assert_frame_equal(espiado[0].llamadas[0][1], calendario)


@pytest.mark.parametrize("columna", ["anomalo", "despachos"])
def test_las_columnas_prohibidas_no_influyen(columna, serie, calendario):
    s = serie.copy()
    s[columna] = np.random.default_rng(0).integers(0, 2, len(s)).astype(s[columna].dtype)
    for fabrica in FABRICAS.values():
        fin, o = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[0]
        pd.testing.assert_frame_equal(pronostico(fabrica, fin, s, calendario, o),
                                      pronostico(fabrica, fin, serie, calendario, o))


# ================================================================================================= 3. escala de MASE

@pytest.mark.parametrize("perturbar", [por_mil, aleatoria, borrada])
@pytest.mark.parametrize("corte", ["fin_busqueda", "fin_entrenamiento"])
def test_la_escala_no_cambia_si_se_alteran_datos_posteriores_al_corte(corte, perturbar, serie):
    """A2: validación → fin_busqueda; prueba → fin_entrenamiento."""
    fin = getattr(PARTICION, corte)
    alterada = perturbar(serie, pd.to_datetime(serie["fecha"]) > pd.Timestamp(fin))
    assert ev.escalas_por_ruta(alterada, PARTICION, fin) == ev.escalas_por_ruta(serie, PARTICION, fin)


@pytest.mark.parametrize("corte", ["fin_busqueda", "fin_entrenamiento"])
def test_control_la_escala_si_cambia_con_el_ultimo_dia_de_train(corte, serie):
    fin = getattr(PARTICION, corte)
    alterada = por_mil(serie, pd.to_datetime(serie["fecha"]) == pd.Timestamp(fin))
    a, b = ev.escalas_por_ruta(serie, PARTICION, fin), ev.escalas_por_ruta(alterada, PARTICION, fin)
    assert all(a[r][m] != b[r][m] for r in a for m in ("mase", "mase_12m"))


def test_la_escala_de_prueba_por_defecto_es_la_de_fin_entrenamiento(serie):
    assert ev.escalas_por_ruta(serie, PARTICION) == ev.escalas_por_ruta(serie, PARTICION, PARTICION.fin_entrenamiento)
    assert ev.escalas_por_ruta(serie, PARTICION) != ev.escalas_por_ruta(serie, PARTICION, PARTICION.fin_busqueda)


@pytest.mark.parametrize("corte, origenes", [("fin_busqueda", PARTICION.origenes_validacion),
                                             ("fin_entrenamiento", PARTICION.origenes_prueba)])
def test_metricas_la_razon_mae_sobre_mase_no_depende_de_los_datos_evaluados(corte, origenes, serie, calendario):
    """De extremo a extremo: con la prueba ×1000, MAE cambia pero MAE/MASE (la escala usada) es la misma."""
    fin = getattr(PARTICION, corte)
    alterada = por_mil(serie, pd.to_datetime(serie["fecha"]) > pd.Timestamp(fin))

    def mae_y_escala(s):
        pred = ev.evaluar_origen_rodante(UltimoValor(), s, calendario, list(origenes)[:2], PARTICION.horizonte)
        t = ev.metricas(pred, s, PARTICION, fin)
        t = t[(t["agrupacion"] == "total") & (t["ruta_id"] != "TODAS")].pivot(index="ruta_id", columns="metrica",
                                                                             values="valor")
        return t["mae"], t["mae"] / t["mase"], t["mae"] / t["mase_12m"]

    (mae1, *esc1), (mae2, *esc2) = mae_y_escala(serie), mae_y_escala(alterada)
    assert (mae2 > 100 * mae1).all()
    for a, b in zip(esc1, esc2):
        pd.testing.assert_series_equal(a, b, rtol=1e-9)


def test_el_diagnostico_de_dispersion_no_usa_datos_de_prueba(serie):
    alterada = por_mil(serie, pd.to_datetime(serie["fecha"]) > pd.Timestamp(PARTICION.fin_entrenamiento))
    pd.testing.assert_frame_equal(ev.diagnostico_dispersion(alterada, PARTICION),
                                  ev.diagnostico_dispersion(serie, PARTICION))


def test_la_escala_no_se_puede_pedir_con_datos_de_prueba(serie):
    with pytest.raises(ValueError, match="fin_escala"):
        ev.escalas_por_ruta(serie, PARTICION, date(2023, 6, 30))
    with pytest.raises(ValueError, match="fin_escala"):  # ni estirando la partición a medias
        ev.escalas_por_ruta(serie, replace(PARTICION, inicio_entrenamiento=date(2023, 1, 1)))
