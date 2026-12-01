"""AN-1: pruebas contra fuga de información de M1 (núcleo §5.3, reglas 1–6; spec de Andrés §3.1).

1. Perturbación: alterar TODO lo posterior al origen no cambia `pronosticar(origen)`. Corre con las dos referencias de Camila
   y los datos reales, y con un modelo de juguete. Tres modelos tramposos demuestran que la prueba detecta, y un control
   (alterar lo ANTERIOR sí cambia) que no pasa por trivial.
   Detecta: que el VALOR de algún dato > origen influya en el pronóstico de ese origen (mirar el objetivo, un rezago dentro
   del horizonte o un parámetro estimado con toda la serie). Con origen = fin de train, también un parámetro fijo que use
   fechas posteriores al fin de train.
   NO detecta: un parámetro reestimado en cada origen con todo lo <= origen (rompe D2: en origen = fin de train solo ve train
   y en los demás no ve nada posterior), datos anteriores a `inicio_entrenamiento`, el largo de la serie, rellenar huecos
   hacia atrás, vacaciones aún no fijadas, estado entre ajustes, leer el disco ni una variable que mire hacia adelante
   DENTRO de train. Cada uno tiene su propia comprobación en la sección 4, con su tramposo salvo la última. La lista
   no es exhaustiva y solo se prueban las parejas de `CASOS` (`alucinaciones/evidencias/AN-1/salida_2.txt`: lo que escapa).
2. Lista blanca: un espía registra lo que llega a `ajustar()`.
3. Escala de MASE: alterar datos posteriores al corte no la cambia.
4. Comprobaciones del auditor-fugas y regla 6: el arnés impone el `fin` que el modelo DECLARA; que sea verdad lo buscan las
   perturbaciones.
Sin internet.
"""

from __future__ import annotations

import socket
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest
import torch._dynamo  # noqa: F401 — torch lo importa al crear el primer optimizador: sin esto, con `-k` fallan las pruebas que prohíben leer

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import redes as rd
from src.m1_demanda import referencia as ref
from src.m1_demanda import ventanas as ve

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

    def __init__(self, fin: date = PARTICION.fin_entrenamiento) -> None:
        self.fin = fin  # no estima nada, así que cualquier fin es verdad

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
        super().__init__()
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


# AN-3: redes diminutas (lote grande y 2 épocas) para que cada ajuste tarde décimas de segundo; mismas rutas de código.
CFG_RED = apply_overrides(load_config(ROOT / "configs" / "m1" / "base.yaml"), [
    "modelo.unidades=8", "modelo.ventana=14", "modelo.capas=1", "modelo.unidades_decodificador=8", "entrenamiento.epocas=2",
    "entrenamiento.tam_lote=1024"])


def _red(tipo: str, fin: date) -> rd.RedM1:
    return rd.fabrica_red(apply_overrides(CFG_RED, [f"modelo.tipo={tipo}"]), fin)


# AN-4 (S11): las ganadoras con su ventana, celda, capas y unidades reales; solo 2 épocas y lote grande para que tarden poco.
CFG_GANADORAS = {archivo: apply_overrides(load_config(ROOT / "configs" / "m1" / f"{archivo}.yaml"),
                                          ["entrenamiento.epocas=2", "entrenamiento.tam_lote=1024"])
                 for archivo in ("red_mlp", "red_secuencial")}


FABRICAS = {
    "ingenuo_estacional": lambda fin: _de_camila("ingenuo_estacional", fin),
    "regresion_calendario": lambda fin: _de_camila("regresion_calendario", fin),
    "ultimo_valor": UltimoValor,
    "red_mlp": lambda fin: _red("mlp", fin),
    "red_gru": lambda fin: _red("gru", fin),
    "red_mlp_ganadora": lambda fin: rd.fabrica_red(CFG_GANADORAS["red_mlp"], fin),
    "red_secuencial_ganadora": lambda fin: rd.fabrica_red(CFG_GANADORAS["red_secuencial"], fin),
}
TRAMPOSOS = {c.__name__: c for c in (
    TramposoMiraElObjetivo, TramposoRezagoDentroDelHorizonte, TramposoNormalizaConTodaLaSerie)}

# (fin de train del modelo, origen): el origen nunca es anterior al fin de train. La primera pareja de cada fase es
# origen = fin de train: todo lo perturbado es posterior a train (qué detecta y qué no: docstring del módulo, punto 1).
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
    return ev.evaluar_origen_rodante(fabrica(fin), serie, calendario, [origen], PARTICION.horizonte,
                                     particion=PARTICION)[COLUMNAS_PRONOSTICO]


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
    varios = ev.evaluar_origen_rodante(fabrica(fin), serie, calendario, [o[-1], o[0], o[5]], PARTICION.horizonte,
                                       particion=PARTICION)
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
    pred = ev.evaluar_origen_rodante(espia, s, c, PARTICION.origenes_prueba[:3], PARTICION.horizonte,
                                     particion=PARTICION)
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
    # partición propia con los dos primeros orígenes de cada fase: `metricas` exige exactamente los de su partición
    particion = replace(PARTICION, origenes_validacion=PARTICION.origenes_validacion[:2],
                        origenes_prueba=PARTICION.origenes_prueba[:2])

    def mae_y_escala(s):
        pred = ev.evaluar_origen_rodante(UltimoValor(fin), s, calendario, list(origenes)[:2], PARTICION.horizonte,
                                         particion=particion)
        t = ev.metricas(pred, s, particion, fin)
        t = t[(t["agrupacion"] == "total") & (t["ruta_id"] != "TODAS")].pivot(index="ruta_id", columns="metrica",
                                                                             values="valor")
        return t["mae"], t["mae"] / t["mase"], t["mae"] / t["mase_12m"]

    (mae1, *esc1), (mae2, *esc2) = mae_y_escala(serie), mae_y_escala(alterada)
    assert (mae2 > 100 * mae1).all()
    for a, b in zip(esc1, esc2):
        pd.testing.assert_series_equal(a, b, rtol=1e-9)


@pytest.mark.parametrize("corte, origenes, fin", [
    ("fin_busqueda", PARTICION.origenes_prueba, PARTICION.fin_entrenamiento),
    ("fin_entrenamiento", PARTICION.origenes_validacion, PARTICION.fin_busqueda)])
def test_metricas_no_mezcla_el_corte_de_una_fase_con_los_origenes_de_la_otra(corte, origenes, fin, serie, calendario):
    """D1 y A2 con la partición real: prueba con la escala de la validación, o validación con la escala de la prueba."""
    pred = ev.evaluar_origen_rodante(UltimoValor(fin), serie, calendario, origenes, PARTICION.horizonte,
                                     particion=PARTICION)
    with pytest.raises(ValueError, match="orígenes de validación|fin_escala"):
        ev.metricas(pred, serie, PARTICION, getattr(PARTICION, corte))


def test_el_diagnostico_de_dispersion_no_usa_datos_de_prueba(serie):
    alterada = por_mil(serie, pd.to_datetime(serie["fecha"]) > pd.Timestamp(PARTICION.fin_entrenamiento))
    pd.testing.assert_frame_equal(ev.diagnostico_dispersion(alterada, PARTICION),
                                  ev.diagnostico_dispersion(serie, PARTICION))


def test_la_escala_no_se_puede_pedir_con_datos_de_prueba(serie):
    with pytest.raises(ValueError, match="fin_escala"):
        ev.escalas_por_ruta(serie, PARTICION, date(2023, 6, 30))
    with pytest.raises(ValueError, match="fin_escala"):  # ni estirando la partición a medias
        ev.escalas_por_ruta(serie, replace(PARTICION, inicio_entrenamiento=date(2023, 1, 1)))


# ================================================================================================= 4. auditor-fugas (AN-1)
# Cada comprobación va con un tramposo que la batería de arriba NO detectaba (alucinaciones/evidencias/AN-1/salida_2.txt).

class TramposoLongitudDeLaSerie(UltimoValor):
    """Usa cuántos datos hay (días hasta el final de la serie): solo lo descubre truncar o alargar la serie."""

    def _punto(self, ruta, origen, h):
        return super()._punto(ruta, origen, h) + len(self.y[ruta])


class TramposoRellenaHaciaAtras(UltimoValor):
    """Rellena los NaN con el valor futuro: solo se nota si el origen es un día sin registro."""

    def _punto(self, ruta, origen, h):
        return float(self.y[ruta].bfill().loc[:origen].iloc[-1])


class TramposoUsaDatosAnterioresAlInicio(UltimoValor):
    """Rompe la regla 3: un parámetro sale de fechas < inicio_entrenamiento."""

    def _punto(self, ruta, origen, h):
        y = self.y[ruta]
        return super()._punto(ruta, origen, h) + float(y[y.index < PARTICION.inicio_entrenamiento].mean())


class TramposoReentrenaEnCadaOrigen(UltimoValor):
    """Rompe D2: un parámetro se estima con todo lo ≤ origen, es decir, con objetivos posteriores al fin de train."""

    def _punto(self, ruta, origen, h):
        y = self.y[ruta]
        return super()._punto(ruta, origen, h) + float(y[y.index <= origen].mean())


class TramposoVacacionesAunNoFijadas(UltimoValor):
    """Rompe la regla 0.9: usa las vacaciones del objetivo sin mirar `conocible_desde`."""

    def ajustar(self, serie, calendario):
        super().ajustar(serie, calendario)
        self.vacaciones = calendario.set_index("fecha")["vacaciones_escolares_11001"].astype("boolean").fillna(False)

    def _punto(self, ruta, origen, h):
        return super()._punto(ruta, origen, h) + 100 * float(self.vacaciones[origen + timedelta(days=h)])


class TramposoArrancaEnCaliente(UltimoValor):
    """El segundo `ajustar()` del mismo objeto conserva algo del primero (p. ej. los pesos de otro reparto)."""

    media = None

    def ajustar(self, serie, calendario):
        super().ajustar(serie, calendario)
        self.media = float(serie["pasajeros"].mean()) if self.media is None else self.media

    def _punto(self, ruta, origen, h):
        return super()._punto(ruta, origen, h) + self.media


class TramposoLeeElDisco(UltimoValor):
    """Se salta el arnés: lee la serie completa del disco, que ninguna perturbación en memoria altera."""

    def ajustar(self, serie, calendario):
        super().ajustar(serie, calendario)
        d = pd.read_parquet(ROOT / "data" / "processed" / "m1" / "demanda_diaria.parquet")
        self.media = d.groupby("ruta_id")["pasajeros"].mean()

    def _punto(self, ruta, origen, h):
        return super()._punto(ruta, origen, h) + float(self.media[ruta])


def directo(modelo, serie, calendario, origen) -> pd.DataFrame:
    """Como `pronostico`, pero sin exigir que el objetivo esté en la serie (para poder truncarla)."""
    modelo.ajustar(ev._entrada_de_ajustar(ev.mascara_observada(serie)), calendario.copy(deep=True))
    return modelo.pronosticar(origen, PARTICION.horizonte, list(ev.CUANTILES)).reset_index(drop=True)


def truncada(s, origen):
    return s[s["fecha"] <= origen]


def alargada(s, origen):
    extra = s.assign(fecha=[f + timedelta(days=1095) for f in s["fecha"]])
    return pd.concat([s, extra], ignore_index=True)


def depende_del_largo(fabrica, fin, origen, forma, serie, calendario) -> bool:
    return not directo(fabrica(fin), serie, calendario, origen).equals(
        directo(fabrica(fin), forma(serie, origen), calendario, origen))


@pytest.mark.parametrize("forma", [truncada, alargada])
@pytest.mark.parametrize("fin, origen", [CASOS[0], CASOS[1], CASOS[3], CASOS[-1]],
                         ids=[IDS_CASOS[i] for i in (0, 1, 3, 6)])
@pytest.mark.parametrize("nombre", FABRICAS)
def test_truncar_o_alargar_la_serie_no_cambia_el_pronostico(nombre, fin, origen, forma, serie, calendario):
    assert not depende_del_largo(FABRICAS[nombre], fin, origen, forma, serie, calendario)


@pytest.mark.parametrize("forma", [truncada, alargada])
def test_truncar_o_alargar_detecta_al_tramposo(forma, serie, calendario):
    assert depende_del_largo(lambda fin: TramposoLongitudDeLaSerie(), None, PARTICION.origenes_prueba[0], forma, serie,
                             calendario)


def cambia_con_huecos_en_el_origen(fabrica, serie, calendario, dias: int) -> bool:
    """Los últimos `dias` ≤ origen sin registro: la serie real no tiene ninguno desde 2021-06-01 y ocultaría el relleno. Con 35
    no queda nada en las ventanas de las referencias y entra su valor de respaldo (media), que también debe salir de train."""
    fin = origen = PARTICION.fin_entrenamiento
    huecos = serie.copy()
    huecos.loc[pd.to_datetime(serie["fecha"]).between(pd.Timestamp(origen - timedelta(days=dias - 1)), pd.Timestamp(origen)),
               ["pasajeros", "sin_registro"]] = [0, True]
    return cambia(fabrica, fin, huecos, calendario, origen, por_mil)


@pytest.mark.parametrize("dias", [3, 35, 70])  # 70 > 56, la ventana más larga de las redes: queda vacía y entra el respaldo (B2)
@pytest.mark.parametrize("nombre", FABRICAS)
def test_con_dias_sin_registro_junto_al_origen_tampoco_entra_el_futuro(nombre, dias, serie, calendario):
    assert not cambia_con_huecos_en_el_origen(FABRICAS[nombre], serie, calendario, dias)


def test_los_huecos_en_el_origen_detectan_al_tramposo(serie, calendario):
    assert cambia_con_huecos_en_el_origen(lambda fin: TramposoRellenaHaciaAtras(), serie, calendario, 3)


def cambia_si_se_altera(fabrica, filas, serie, calendario) -> bool:
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[-1]
    base, otra = (pronostico(fabrica, fin, s, calendario, origen)[COLUMNAS_PRONOSTICO[4:]]
                  for s in (serie, por_mil(serie, filas)))
    # rolling() de pandas arrastra el redondeo de días que ya salieron de la ventana (~4e-12 pasajeros): no es fuga
    return not np.allclose(base, otra, rtol=1e-9, atol=0)


def antes_del_inicio(serie) -> pd.Series:
    return pd.to_datetime(serie["fecha"]) < pd.Timestamp(PARTICION.inicio_entrenamiento)


def entre_train_y_la_ventana(serie) -> pd.Series:
    """(fin de train, 2023-06-30], con origen 2023-12-01: ni objetivo de train ni ventana de entrada (< 154 días)."""
    return pd.to_datetime(serie["fecha"]).between(pd.Timestamp(PARTICION.fin_entrenamiento + timedelta(days=1)),
                                                  pd.Timestamp("2023-06-30"))


@pytest.mark.parametrize("filas", [antes_del_inicio, entre_train_y_la_ventana])
@pytest.mark.parametrize("nombre", FABRICAS)
def test_ni_lo_anterior_al_inicio_ni_lo_posterior_al_train_entran_en_los_parametros(nombre, filas, serie, calendario):
    """Regla 3 y D2. Si AN-3 usa una ventana de 154 días o más, hay que mover la fecha de `entre_train_y_la_ventana`."""
    assert not cambia_si_se_altera(FABRICAS[nombre], filas(serie), serie, calendario)


@pytest.mark.parametrize("tramposo, filas", [(TramposoUsaDatosAnterioresAlInicio, antes_del_inicio),
                                             (TramposoReentrenaEnCadaOrigen, entre_train_y_la_ventana)])
def test_regla_3_y_d2_detectan_a_los_tramposos(tramposo, filas, serie, calendario):
    assert cambia_si_se_altera(lambda fin: tramposo(), filas(serie), serie, calendario)


def cambia_con_vacaciones_no_conocibles(fabrica, serie, calendario) -> bool:
    """Con todo `conocible_desde` en el futuro lejano, invertir las vacaciones no puede cambiar nada (ni en train)."""
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[-1]
    lejano = calendario.copy()
    vacaciones = [c for c in lejano if c.startswith("vacaciones_escolares") and not c.endswith("_conocible_desde")]
    for c in vacaciones:
        assert f"{c}_conocible_desde" in lejano  # sin ella, la regla 0.9 no se podría aplicar
        lejano[f"{c}_conocible_desde"] = pd.Timestamp("2100-01-01")
    invertido = lejano.assign(**{c: ~lejano[c] for c in vacaciones})
    return not pronostico(fabrica, fin, serie, lejano, origen).equals(pronostico(fabrica, fin, serie, invertido, origen))


@pytest.mark.parametrize("nombre", FABRICAS)
def test_regla_0_9_las_vacaciones_aun_no_fijadas_no_cambian_el_pronostico(nombre, serie, calendario):
    assert not cambia_con_vacaciones_no_conocibles(FABRICAS[nombre], serie, calendario)


def test_regla_0_9_detecta_al_tramposo(serie, calendario):
    assert cambia_con_vacaciones_no_conocibles(lambda fin: TramposoVacacionesAunNoFijadas(), serie, calendario)


def cambia_al_reajustar(fabrica, serie, calendario) -> bool:
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[0]
    usado = fabrica(fin)
    directo(usado, por_mil(serie, pd.Series(True, index=serie.index)), calendario, origen)
    return not directo(usado, serie, calendario, origen).equals(directo(fabrica(fin), serie, calendario, origen))


@pytest.mark.parametrize("nombre", FABRICAS)
def test_reajustar_el_mismo_objeto_equivale_a_uno_nuevo(nombre, serie, calendario):
    assert not cambia_al_reajustar(FABRICAS[nombre], serie, calendario)


def test_reajustar_detecta_al_tramposo(serie, calendario):
    assert cambia_al_reajustar(lambda fin: TramposoArrancaEnCaliente(), serie, calendario)


@pytest.fixture
def sin_lectura_de_datos(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("un modelo solo usa lo que recibe ajustar(): no lee datos del disco")

    for funcion in ("read_parquet", "read_csv"):
        monkeypatch.setattr(pd, funcion, prohibido)
    monkeypatch.setattr("builtins.open", prohibido)


@pytest.mark.parametrize("nombre", FABRICAS)
def test_los_modelos_no_leen_datos_del_disco(nombre, serie, calendario, sin_lectura_de_datos):
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[0]
    modelo = FABRICAS[nombre](fin)
    assert len(directo(modelo, serie, calendario, origen)) == 6 * PARTICION.horizonte


def test_la_lectura_del_disco_detecta_al_tramposo(serie, calendario, sin_lectura_de_datos):
    with pytest.raises(AssertionError, match="disco"):
        directo(TramposoLeeElDisco(), serie, calendario, PARTICION.origenes_prueba[0])


def test_el_calendario_real_no_trae_columnas_fuera_de_la_lista_conocida(calendario):
    """El arnés entrega el calendario sin filtrar: una columna nueva (p. ej. derivada de la demanda) llegaría a los modelos."""
    vacaciones = ["vacaciones_escolares", *(f"vacaciones_escolares_{d}" for d in (11001, 76001, 15759, 52001, 52356))]
    conocidas = {"fecha", "dia_semana", "festivo", "festivo_nombre", "festivo_trasladado", "puente", "semana_santa",
                 "jueves_viernes_santo", "fin_de_anio", *vacaciones, *(f"{v}_conocible_desde" for v in vacaciones)}
    assert set(calendario.columns) <= conocidas
    assert not calendario["fecha"].duplicated().any()


def test_toda_vacacion_de_validacion_y_prueba_es_conocible_en_su_origen(calendario):
    cal = calendario.set_index("fecha")
    for columna in (c for c in cal if c.endswith("_conocible_desde")):
        for o in (*PARTICION.origenes_validacion, *PARTICION.origenes_prueba):
            objetivos = [o + timedelta(days=h) for h in range(1, PARTICION.horizonte + 1)]
            assert (cal.loc[objetivos, columna] <= pd.Timestamp(o)).all(), (columna, o)


def test_la_prueba_y_la_validacion_contienen_temporada_alta(calendario):
    alta = set(calendario.loc[calendario["fin_de_anio"], "fecha"])

    def objetivos(origenes):
        return {o + timedelta(days=h) for o in origenes for h in range(1, PARTICION.horizonte + 1)}

    assert {date(2023, 12, d) for d in range(10, 32)} <= objetivos(PARTICION.origenes_prueba) & alta
    assert {date(2022, 12, d) for d in range(10, 32)} <= objetivos(PARTICION.origenes_validacion) & alta


@pytest.mark.parametrize("origenes, fin_malo", [
    (PARTICION.origenes_prueba, date(2023, 12, 31)),  # caso real del auditor: evaluaba sin avisar (MASE 1,10 → 0,99)
    (PARTICION.origenes_prueba, PARTICION.fin_busqueda),
    (PARTICION.origenes_validacion, PARTICION.fin_entrenamiento)])
@pytest.mark.parametrize("nombre", ["ingenuo_estacional", "regresion_calendario"])
def test_el_arnes_rechaza_a_las_referencias_entrenadas_hasta_otro_fin(nombre, origenes, fin_malo, serie, calendario):
    """Núcleo §5.3, regla 6, con los modelos y los datos reales (`fin` es Timestamp) y las listas completas de orígenes."""
    modelo = _de_camila(nombre, fin_malo)
    with pytest.raises(ValueError, match=f"^{nombre}: antes de ajustar\\(\\) declara fin = {fin_malo}, pero"):
        ev.evaluar_origen_rodante(modelo, serie, calendario, origenes, PARTICION.horizonte, particion=PARTICION)


def test_un_fin_mentiroso_pasa_el_arnes_pero_no_la_perturbacion(serie, calendario):
    """El arnés impone lo DECLARADO, no que sea verdad: este tramposo declara fin_entrenamiento y usa toda la serie."""
    fin, origen = PARTICION.fin_entrenamiento, PARTICION.fin_entrenamiento
    assert len(pronostico(TramposoNormalizaConTodaLaSerie, fin, serie, calendario, origen)) == 6 * PARTICION.horizonte
    assert cambia(TramposoNormalizaConTodaLaSerie, fin, serie, calendario, origen, por_mil)


def test_la_config_de_las_referencias_entrena_hasta_el_fin_de_la_particion():
    """El arnés comprueba el `fin` declarado al evaluar; esto lo vigila antes, en la config con la que se generan los
    `pred_test` (que Camila escribe sin pasar por el arnés)."""
    d = CFG_REF["datos"]
    assert ev._fecha(d["fin_entrenamiento"]) == PARTICION.fin_entrenamiento
    assert ev._fecha(d["inicio_entrenamiento"]) == PARTICION.inicio_entrenamiento


@pytest.mark.parametrize("t0", [60, 300, 520])
def test_las_variables_de_un_origen_de_train_no_usan_dias_posteriores(t0, serie, calendario):
    """Dentro de train la perturbación de caja negra no ve una media centrada o un rezago < h (todo es ≤ fin): se mira la
    matriz de variables. AN-3 necesita la misma prueba sobre sus ventanas."""
    modelo = _de_camila("regresion_calendario", PARTICION.fin_entrenamiento)
    directo(modelo, serie, calendario, PARTICION.origenes_prueba[0])
    h = np.arange(1, PARTICION.horizonte + 1)
    for ruta, v in modelo._v.items():
        alterada = np.concatenate([v[:t0 + 1], v[t0 + 1:] * 1000 + 1])
        np.testing.assert_array_equal(modelo._matriz(ruta, alterada, np.full(h.shape, t0), h),
                                      modelo._matriz(ruta, v, np.full(h.shape, t0), h))


# ================================================================================================= 5. redes (AN-3; R9)

CFG_RED_CURVA = apply_overrides(CFG_RED, ["entrenamiento.max_epocas=4", "entrenamiento.paciencia=4", "entrenamiento.lr=0.01"])
# Solo para la tramposa de R9: con pocas épocas la elegida puede coincidir por azar y la prueba no delataría nada. Con estas,
# se delató en 19–20 de 20 semillas antes de B8 (`alucinaciones/evidencias/AN-3/auditor_6_salida_r9_20semillas.txt`) y en 8 de 8 después.
CFG_RED_R9 = apply_overrides(CFG_RED, ["entrenamiento.max_epocas=25", "entrenamiento.paciencia=25", "entrenamiento.lr=0.03"])
SEPARACION_MINIMA_EPOCAS = 2  # avisa antes de que la prueba se vuelva frágil
FIN_PARADA = PARTICION.fin_busqueda


class RedQueValidaEnAjustar(rd.RedM1):
    """Rompe R9: parada temprana dentro de `ajustar()`. Los pesos salen de datos <= fin, pero el NÚMERO de épocas mira > fin."""

    def ajustar(self, serie, calendario):
        self.epocas = rd.curva_de_aprendizaje(self.cfg, serie, calendario, PARTICION, self.semilla)["mejor_epoca"]
        super().ajustar(serie, calendario)


class RedConFinMentiroso(rd.RedM1):
    """Declara `fin` y entrena 60 días más: el arnés no lo ve, la perturbación con origen = fin sí."""

    def ajustar(self, serie, calendario):
        declarado, self._fin = self._fin, self._fin + timedelta(days=60)
        super().ajustar(serie, calendario)
        self._fin = declarado


class RedQueEstandarizaConTodaLaSerie(rd.RedM1):
    """Entrena bien, pero estandariza log(escala) con las ventanas de toda la serie."""

    def ajustar(self, serie, calendario):
        super().ajustar(serie, calendario)
        self.red.media_log_escala.fill_(float(np.log(serie["pasajeros"].mean())))


@pytest.mark.parametrize("perturbar", [por_mil, aleatoria])
@pytest.mark.parametrize("tramposa", [RedConFinMentiroso, RedQueEstandarizaConTodaLaSerie])
def test_la_perturbacion_detecta_a_las_redes_tramposas(tramposa, perturbar, serie, calendario):
    assert cambia(lambda fin: tramposa(CFG_RED_CURVA, fin, 2, 2026), FIN_PARADA, serie, calendario, FIN_PARADA, perturbar)


@pytest.fixture(scope="module")
def que_valida_en_ajustar(serie, calendario) -> dict[str, tuple[int, pd.DataFrame]]:
    """Tramposa de R9 ajustada con la serie real y con cada perturbación de lo > fin: {nombre: (épocas, pronóstico)}."""
    filas = pd.to_datetime(serie["fecha"]) > pd.Timestamp(FIN_PARADA)
    series = {"real": serie, "por_mil": por_mil(serie, filas), "aleatoria": aleatoria(serie, filas)}
    resultado = {}
    for nombre, s in series.items():
        red = RedQueValidaEnAjustar(CFG_RED_R9, FIN_PARADA, 1, 2026)
        pred = pronostico(lambda fin: red, FIN_PARADA, s, calendario, FIN_PARADA)  # se llama aquí mismo
        resultado[nombre] = (red.epocas, pred)
    return resultado


@pytest.mark.parametrize("perturbada", ["por_mil", "aleatoria"])
def test_la_perturbacion_detecta_a_la_red_que_valida_en_ajustar(perturbada, que_valida_en_ajustar):
    """Evidencia de R9: alterar lo > fin cambia la época elegida (con margen) y con ella el pronóstico."""
    (epocas, pred), (otras_epocas, otro_pred) = que_valida_en_ajustar["real"], que_valida_en_ajustar[perturbada]
    assert abs(epocas - otras_epocas) >= SEPARACION_MINIMA_EPOCAS
    assert not pred.equals(otro_pred)


@pytest.mark.parametrize("cfg", [CFG_RED_CURVA, CFG_RED_R9], ids=["curva", "r9"])
@pytest.mark.parametrize("perturbar", [por_mil, aleatoria])
def test_la_red_honesta_con_la_misma_config_no_cambia(perturbar, cfg, serie, calendario):
    """Control de las pruebas anteriores: lo que delata a la tramposa es validar dentro de `ajustar()`, no la config."""
    assert not cambia(lambda fin: rd.RedM1(cfg, fin, 2, 2026), FIN_PARADA, serie, calendario, FIN_PARADA, perturbar)


def test_la_curva_no_cambia_si_se_altera_la_prueba(serie, calendario):
    """La búsqueda y la elección de la época no ven nada > fin_entrenamiento (datos reales)."""
    alterada = por_mil(serie, pd.to_datetime(serie["fecha"]) > pd.Timestamp(PARTICION.fin_entrenamiento))
    a, b = (rd.curva_de_aprendizaje(CFG_RED_CURVA, s, calendario, PARTICION, 2026) for s in (serie, alterada))
    assert (a.pop("tiempo_s"), b.pop("tiempo_s")) and a == b


def test_la_huella_de_la_particion_de_las_redes_es_la_de_las_referencias():
    assert ev.construir_particion(CFG_RED) == PARTICION


# ================================================================================================= 6. auditor-fugas (AN-3)
# Cada comprobación caza un tramposo o un mutante que las secciones 1–5 dejaban pasar (`alucinaciones/evidencias/AN-3/`,
# `auditor_salida_3.txt` y `auditor_salida_4.txt`). Las redes nuevas (AN-4, AN-5) se agregan a `REDES`.

REDES = [n for n in FABRICAS if n.startswith("red_")]


def _pronosticos(modelo, serie, calendario, origenes) -> list[pd.DataFrame]:
    modelo.ajustar(ev._entrada_de_ajustar(ev.mascara_observada(serie)), calendario.copy(deep=True))
    return [modelo.pronosticar(o, PARTICION.horizonte, list(ev.CUANTILES)) for o in origenes]


class RedConCacheGlobal(rd.RedM1):
    """Entrena 60 días más allá de `fin`, pero una vez por proceso: la perturbación compara la caché consigo misma."""

    cache: dict = {}

    def ajustar(self, serie, calendario):
        if self._fin not in self.cache:
            declarado, self._fin = self._fin, self._fin + timedelta(days=60)
            super().ajustar(serie, calendario)
            self._fin = declarado
            self.cache[self._fin] = (self.red, self._respaldo)
        self.red, self._respaldo = self.cache[self._fin]
        self._historia, self._tabla = ve.leer_serie(serie), ve.tabla_calendario(calendario)


def aprende_de_train(fabrica, serie, calendario) -> bool:
    """Alterar SOLO train, lejos de la ventana del origen, cambia el pronóstico de un objeto nuevo en el mismo proceso."""
    train = pd.to_datetime(serie["fecha"]).between(pd.Timestamp(PARTICION.inicio_entrenamiento),
                                                   pd.Timestamp(PARTICION.fin_entrenamiento))
    return cambia_si_se_altera(fabrica, train, serie, calendario)


@pytest.mark.parametrize("nombre", REDES)
def test_dos_redes_del_mismo_proceso_no_comparten_cache(nombre, serie, calendario):
    """Una caché de pesos haría trivial toda la perturbación: cada `ajustar()` debe aprender de SU serie."""
    assert aprende_de_train(FABRICAS[nombre], serie, calendario)


def test_la_cache_global_detecta_al_tramposo(serie, calendario):
    assert not aprende_de_train(lambda fin: RedConCacheGlobal(CFG_RED, fin, 2, 2026), serie, calendario)


class RedQueSeAdaptaEnCadaOrigen(rd.RedM1):
    """Rompe D2 sin mirar el futuro: en cada origen > fin reestima la normalización con los últimos 60 días."""

    def pronosticar(self, origen, horizonte, cuantiles):
        h = self._historia
        if origen > self._fin:
            reciente = h[(h["fecha"] <= pd.Timestamp(origen)) & (h["fecha"] > pd.Timestamp(origen - timedelta(days=60)))]
            self.red.media_log_escala.fill_(float(np.log(reciente["pasajeros"].mean())))
        return super().pronosticar(origen, horizonte, cuantiles)


def cambia_con_lo_que_ya_salio_de_la_ventana(fabrica, serie, calendario) -> bool:
    """`entre_train_y_la_ventana` deja 154 días libres; una red solo puede mirar los L de su ventana: (fin, o − L] es intocable."""
    fin, o = PARTICION.fin_entrenamiento, PARTICION.origenes_prueba[-1]
    f = pd.to_datetime(serie["fecha"])
    ventana = fabrica(fin).cfg["modelo"]["ventana"]  # la de ESTA red (las ganadoras de AN-4 no usan la de CFG_RED)
    filas = f.between(pd.Timestamp(fin + timedelta(days=1)), pd.Timestamp(o - timedelta(days=ventana)))
    return not pronostico(fabrica, fin, serie, calendario, o).equals(
        pronostico(fabrica, fin, por_mil(serie, filas), calendario, o))


@pytest.mark.parametrize("nombre", REDES)
def test_d2_la_red_solo_ve_su_ventana_despues_de_fin(nombre, serie, calendario):
    assert not cambia_con_lo_que_ya_salio_de_la_ventana(FABRICAS[nombre], serie, calendario)


def test_d2_detecta_a_la_red_que_se_adapta(serie, calendario):
    assert cambia_con_lo_que_ya_salio_de_la_ventana(
        lambda fin: RedQueSeAdaptaEnCadaOrigen(CFG_RED, fin, 2, 2026), serie, calendario)


class RedQueMiraEnPocosOrigenes(rd.RedM1):
    """Usa el valor futuro solo en orígenes que no están en `CASOS`."""

    def pronosticar(self, origen, horizonte, cuantiles):
        p = super().pronosticar(origen, horizonte, cuantiles)
        if date(2023, 4, 10) < origen < date(2023, 5, 10):
            y = self._historia.set_index(["ruta_id", "fecha"])["pasajeros"]
            p["punto"] = [y[(r, pd.Timestamp(f))] for r, f in zip(p["ruta_id"], p["fecha"])]
        return p


def origenes_que_miran_despues(red, serie, calendario, origenes) -> list[date]:
    """Con los pesos fijos, altera en la historia guardada todo lo > origen; una sola red ajustada basta para todos."""
    base = _pronosticos(red, serie, calendario, origenes)
    historia, malos = red._historia, []
    for o, antes in zip(origenes, base):
        red._historia = por_mil(historia, historia["fecha"] > pd.Timestamp(o))
        if not antes.equals(red.pronosticar(o, PARTICION.horizonte, list(ev.CUANTILES))):
            malos.append(o)
    return malos


@pytest.mark.parametrize("fin, origenes", [(PARTICION.fin_busqueda, PARTICION.origenes_validacion),
                                           (PARTICION.fin_entrenamiento, PARTICION.origenes_prueba)])
@pytest.mark.parametrize("nombre", REDES)
def test_ninguno_de_los_49_origenes_mira_despues(nombre, fin, origenes, serie, calendario):
    assert origenes_que_miran_despues(FABRICAS[nombre](fin), serie, calendario, origenes) == []


def test_los_49_origenes_detectan_a_la_red_que_mira_en_pocos(serie, calendario):
    red = RedQueMiraEnPocosOrigenes(CFG_RED, PARTICION.fin_entrenamiento, 2, 2026)
    assert len(origenes_que_miran_despues(red, serie, calendario, PARTICION.origenes_prueba)) == 4


class RedQueLeeElDiscoPorOtraVia(rd.RedM1):
    """Lee la serie con pyarrow o pathlib: ni `pd.read_parquet` ni `builtins.open`."""

    via = "pyarrow"

    def ajustar(self, serie, calendario):
        ruta = ROOT / "data" / "processed" / "m1" / "demanda_diaria.parquet"
        pq.read_table(ruta) if self.via == "pyarrow" else ruta.read_bytes()
        super().ajustar(serie, calendario)


class RedQueLeeElDiscoConPathlib(RedQueLeeElDiscoPorOtraVia):
    via = "pathlib"


@pytest.fixture
def sin_lectura_por_otras_vias(monkeypatch, sin_lectura_de_datos):
    def prohibido(*a, **k):
        raise AssertionError("un modelo solo usa lo que recibe ajustar(): no lee datos del disco")

    for objetivo in ("io.open", "os.open", "pyarrow.parquet.read_table", "pyarrow.parquet.ParquetFile", "numpy.load",
                     "numpy.fromfile", "torch.load", "pandas.read_pickle", "pandas.read_json", "pandas.read_feather"):
        monkeypatch.setattr(objetivo, prohibido)


@pytest.mark.parametrize("nombre", REDES)
def test_las_redes_no_leen_el_disco_por_ninguna_via(nombre, serie, calendario, sin_lectura_por_otras_vias):
    assert len(directo(FABRICAS[nombre](PARTICION.fin_entrenamiento), serie, calendario, PARTICION.origenes_prueba[0])) == 180


@pytest.mark.parametrize("tramposa", [RedQueLeeElDiscoPorOtraVia, RedQueLeeElDiscoConPathlib])
def test_las_otras_vias_detectan_a_la_tramposa(tramposa, serie, calendario, sin_lectura_por_otras_vias):
    with pytest.raises(AssertionError, match="disco"):
        directo(tramposa(CFG_RED, PARTICION.fin_entrenamiento, 2, 2026), serie, calendario, PARTICION.origenes_prueba[0])


def test_regla_0_9_en_train_cada_origen_anula_lo_que_aun_no_conocia(serie, calendario):
    """`test_regla_0_9_*` pone todo `conocible_desde` en 2100: no ve una red que compare con `fin` en vez de con CADA origen.
    Datos reales, otro cálculo (pandas) y el único caso que muerde: 52001, 3 a 5 de enero de 2022 (A7)."""
    ruta = "52001-52356"
    ej = ve.ejemplos_entre(serie[serie["ruta_id"] == ruta], calendario, CFG_RED["modelo"]["ventana"], PARTICION.inicio_entrenamiento,
                           date(2021, 12, 1), date(2022, 1, 31), PARTICION.fin_entrenamiento)
    cal = calendario.assign(fecha=pd.to_datetime(calendario["fecha"])).set_index("fecha")
    anuladas = 0
    for o, entrada in zip(ej["origen"], ej["calendario"]):
        dias = pd.Timestamp(o) + pd.to_timedelta(np.arange(1, 31), "D")
        v = cal["vacaciones_escolares_52001"].reindex(dias).astype(float).to_numpy()
        esperada = np.where(cal["vacaciones_escolares_52001_conocible_desde"].reindex(dias) > pd.Timestamp(o), 0.0, v)
        np.testing.assert_array_equal(entrada[:, -1], esperada)
        anuladas += int((v != esperada).sum())
    assert anuladas > 0  # si el calendario cambia y ya no muerde, la prueba sería trivial


@pytest.mark.parametrize("nombre", REDES)
def test_el_calendario_posterior_a_fin_no_entra_en_los_pesos(nombre, serie, calendario):
    """Los objetivos > fin van enmascarados, pero su calendario sí pasa por la red: no puede dejar rastro (bit a bit)."""
    fin, otro = PARTICION.fin_busqueda, calendario.copy()
    filas = pd.to_datetime(otro["fecha"]) > pd.Timestamp(fin)
    for c in ("festivo", "puente", "semana_santa", "jueves_viernes_santo", "fin_de_anio"):
        otro.loc[filas, c] = ~otro.loc[filas, c].astype(bool)
    pesos = []
    for c in (calendario, otro):
        red = FABRICAS[nombre](fin)
        _pronosticos(red, serie, c, [fin])
        pesos.append(red.red.state_dict())
    assert all(bool((pesos[0][k] == pesos[1][k]).all()) for k in pesos[0])
