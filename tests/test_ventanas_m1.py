"""AN-3: ventanas, escala, calendario y ejemplos de las redes de M1 (R2–R5, B1, B2, B5). Sin internet."""

from __future__ import annotations

import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.comun.config import load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import referencia as ref
from src.m1_demanda import ventanas as ve

ROOT = Path(__file__).resolve().parents[1]
PARTICION = ev.construir_particion(load_config(ROOT / "configs" / "m1" / "evaluacion.yaml"))
NAN = np.nan
FESTIVO = date(2021, 6, 10)  # festivo puesto a mano en el calendario de juguete
LUNES, DOMINGO = date(2021, 6, 7), date(2021, 6, 13)


def calendario_juguete(municipios=("00001", "00002", "00003"), desde="2019-01-01", hasta="2025-03-31") -> pd.DataFrame:
    """Día de la semana real, lo demás en 0 y un festivo a mano (los sintéticos no tienen calendario)."""
    fechas = pd.date_range(desde, hasta, freq="D")
    cal = pd.DataFrame({"fecha": fechas.date, "dia_semana": fechas.day_of_week})
    for c in ref.COLUMNAS_CALENDARIO:
        cal[c] = False
    cal.loc[cal["fecha"] == FESTIVO, "festivo"] = True
    for m in municipios:
        cal[f"vacaciones_escolares_{m}"] = pd.array([False] * len(cal), dtype="boolean")
    return cal


def serie_juguete(n_dias=60, rutas=("00001-00002", "00002-00001"), desde=date(2021, 6, 1)) -> pd.DataFrame:
    """y = 100·(número de ruta) + día, para poder calcular todo a mano."""
    filas = [(r, desde + timedelta(days=d), 100.0 * (i + 1) + d) for i, r in enumerate(rutas) for d in range(n_dias)]
    return pd.DataFrame(filas, columns=["ruta_id", "fecha", "pasajeros"])


def fechas(desde, n):
    return [desde + timedelta(days=i) for i in range(n)]


@pytest.fixture(scope="module")
def real():
    carpeta = ROOT / "data" / "processed" / "m1"
    serie = pd.read_parquet(carpeta / "demanda_diaria.parquet")
    return ev._entrada_de_ajustar(ev.mascara_observada(serie)), pd.read_parquet(carpeta / "calendario.parquet")


def test_ventanas_no_importa_torch():
    codigo = "import sys, src.m1_demanda.ventanas; sys.exit('torch' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", codigo], cwd=ROOT, stdin=subprocess.DEVNULL).returncode == 0


# ================================================================================================= escala (R2)

@pytest.mark.parametrize("y, esperada", [
    ([10, 20, 30], 20.0), ([10, NAN, 30], 20.0), ([0, 0, 0], 1.0), ([0.2, 0.4], 1.0), ([NAN, 7], 7.0), ([5], 5.0)])
def test_escala_a_mano(y, esperada):
    assert ve.escala_ventana(np.array(y, dtype=float)) == esperada


def test_escala_sin_observados_es_error():
    with pytest.raises(ValueError, match="observado"):
        ve.escala_ventana(np.full(5, NAN))


# ================================================================================================= relleno (R3)

@pytest.mark.parametrize("y, esperado", [
    ([1, 2, 3], [1, 2, 3]), ([1, NAN, NAN, 4], [1, 1, 1, 4]), ([NAN, NAN, 4, NAN], [9, 9, 4, 4]),
    ([NAN, NAN], [9, 9]), ([0, NAN], [0, 0])])
def test_relleno_a_mano(y, esperado):
    np.testing.assert_array_equal(ve.rellenar_con_pasado(np.array(y, dtype=float), 9.0), esperado)


def test_relleno_un_valor_futuro_distinto_no_cambia_lo_anterior():
    a = ve.rellenar_con_pasado(np.array([NAN, 2, NAN, NAN, 5.0]), 9.0)
    b = ve.rellenar_con_pasado(np.array([NAN, 2, NAN, NAN, 5000.0]), 9.0)
    np.testing.assert_array_equal(a[:4], b[:4])


def test_relleno_no_altera_la_entrada():
    y = np.array([1, NAN])
    ve.rellenar_con_pasado(y, 1.0)
    assert np.isnan(y[1])


# ================================================================================================= variables del pasado (R3)

def test_variables_pasado_lunes_y_domingo_a_mano():
    x = ve.variables_pasado(np.array([2.0, 4, 6, 8, 10, 12, 14]), fechas(LUNES, 7), calendario_juguete())
    assert x.shape == (7, ve.N_VARIABLES_PASADO)
    np.testing.assert_allclose(x[:, 0], np.array([2, 4, 6, 8, 10, 12, 14]) / 8)
    np.testing.assert_allclose(x[0, 1:3], [0.0, 1.0], atol=1e-12)  # lunes: sin 0, cos 0
    np.testing.assert_allclose(x[6, 1:3], [-0.7818314824680298, 0.6234898018587336])  # domingo: sin, cos de 12π/7
    np.testing.assert_array_equal(x[:, 3], [0, 0, 0, 1, 0, 0, 0])  # 2021-06-10 es el festivo


@pytest.mark.parametrize("columna, especial", [
    ("festivo", 1), ("puente", 1), ("semana_santa", 1), ("fin_de_anio", 1), ("jueves_viernes_santo", 0)])
def test_especial_es_el_o_de_cuatro_columnas(columna, especial):
    cal = calendario_juguete()
    cal.loc[cal["fecha"] == LUNES, columna] = True
    assert ve.variables_pasado(np.array([1.0]), [LUNES], cal)[0, 3] == especial


def test_variables_pasado_sin_observados_exige_la_escala_de_respaldo():
    with pytest.raises(ValueError, match="observado"):
        ve.variables_pasado(np.full(3, NAN), fechas(LUNES, 3), calendario_juguete())
    x = ve.variables_pasado(np.full(3, NAN), fechas(LUNES, 3), calendario_juguete(), escala=50.0)
    np.testing.assert_array_equal(x[:, 0], 1.0)


# ================================================================================================= calendario objetivo (R5)

def objetivo(cal, origen, municipio="00001"):
    return ve.variables_calendario_objetivo(fechas(origen + timedelta(days=1), 30), origen, municipio, cal)


def test_calendario_objetivo_orden_de_las_columnas():
    cal = calendario_juguete()
    cal.loc[cal["fecha"] == LUNES, ["puente", "fin_de_anio"]] = True
    x = objetivo(cal, LUNES - timedelta(days=1))
    assert x.shape == (ve.HORIZONTE, ve.N_VARIABLES_CALENDARIO)
    np.testing.assert_array_equal(x[0], [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0])
    np.testing.assert_array_equal(x[6, :7], [0, 0, 0, 0, 0, 0, 1])  # domingo
    np.testing.assert_array_equal(x[:, :7].sum(axis=1), 1)
    assert x[:, 7].sum() == 1 and x[3, 7] == 1  # el festivo del 10


@pytest.mark.parametrize("conocible, valor", [
    ("2021-06-06", 1), ("2021-06-05", 1), ("2021-06-07", 0), ("2030-01-01", 0), (None, 1)])
def test_vacacion_anulada_si_se_fija_despues_del_origen(conocible, valor):
    cal = calendario_juguete()
    cal["vacaciones_escolares_00001"] = True
    cal["vacaciones_escolares_00001_conocible_desde"] = pd.Timestamp(conocible) if conocible else pd.NaT
    np.testing.assert_array_equal(objetivo(cal, date(2021, 6, 6))[:, 12], valor)


def test_vacacion_solo_del_municipio_de_origen_y_sin_columna_conocible_no_se_anula():
    cal = calendario_juguete()
    cal["vacaciones_escolares_00002"] = True
    assert objetivo(cal, LUNES, "00001")[:, 12].sum() == 0 and objetivo(cal, LUNES, "00002")[:, 12].sum() == 30


def test_vacacion_nula_vale_cero():
    cal = calendario_juguete()
    cal["vacaciones_escolares_00001"] = pd.array([pd.NA] * len(cal), dtype="boolean")
    assert objetivo(cal, LUNES)[:, 12].sum() == 0


def test_errores_del_calendario():
    with pytest.raises(ValueError, match="no cubre.*2021-07-01"):
        objetivo(calendario_juguete(hasta="2021-06-30"), LUNES)
    with pytest.raises(KeyError, match="vacaciones_escolares_99999"):
        objetivo(calendario_juguete(), LUNES, "99999")
    with pytest.raises(KeyError, match="puente"):
        objetivo(calendario_juguete().drop(columns="puente"), LUNES)
    repetido = pd.concat([calendario_juguete()] * 2)
    with pytest.raises(ValueError, match="repetida"):
        objetivo(repetido, LUNES)
    nulo = calendario_juguete()
    nulo["festivo"] = pd.array([pd.NA] * len(nulo), dtype="boolean")
    with pytest.raises(ValueError, match="festivo"):
        objetivo(nulo, LUNES)


@pytest.mark.parametrize("origen", [date(2021, 8, 1), date(2021, 12, 10), date(2021, 12, 30), date(2022, 4, 1)])
def test_mismo_calendario_que_la_regresion_de_referencia(origen, real):
    """R5: mismos datos que la referencia (que omite la columna del lunes)."""
    serie, cal = real
    modelo = ref.RegresionCalendario(PARTICION.inicio_entrenamiento, PARTICION.fin_entrenamiento, ev.TRAMOS, 1.0, 7, 28, 4)
    modelo._leer(serie, cal)
    h = np.arange(1, 31)
    t0 = np.full(30, (origen - PARTICION.inicio_entrenamiento).days)
    for ruta in serie["ruta_id"].unique():
        suya = np.nan_to_num(modelo._variables_calendario(ruta, t0, h))
        np.testing.assert_array_equal(objetivo(cal, origen, ruta.split("-")[0])[:, 1:], suya)


# ================================================================================================= objetivos (R4)

def test_objetivos_enmascara_lo_posterior_a_fin_y_conserva_los_huecos():
    y = np.array([1.0, NAN, 3, 4])
    out = ve.objetivos(y, fechas(LUNES, 4), LUNES + timedelta(days=2))
    np.testing.assert_array_equal(out, [1, NAN, 3, NAN])
    np.testing.assert_array_equal(y, [1, NAN, 3, 4])  # no altera la entrada


@pytest.mark.parametrize("dias, n", [(-1, 0), (0, 1), (2, 3), (3, 4), (50, 4)])
def test_objetivos_numero_de_visibles(dias, n):
    out = ve.objetivos(np.ones(4), fechas(LUNES, 4), LUNES + timedelta(days=dias))
    assert np.isfinite(out).sum() == n


# ================================================================================================= ejemplos (R4, B2, B5)

def test_numero_de_ejemplos_a_mano():
    ej = ve.construir_ejemplos(serie_juguete(60), calendario_juguete(), 28, date(2021, 6, 1), date(2021, 7, 30))
    assert len(ej["ruta"]) == 2 * (60 - 28)  # días de train − L por ruta
    assert ej["pasado"].shape == (64, 28, 4) and ej["calendario"].shape == (64, 30, 13) and ej["y"].shape == (64, 30)
    assert ej["origen"].min() == np.datetime64("2021-06-28") and ej["origen"].max() == np.datetime64("2021-07-29")


def test_numero_de_ejemplos_reales_de_la_busqueda(real):
    ej = ve.construir_ejemplos(*real, 28, PARTICION.inicio_entrenamiento, PARTICION.fin_busqueda)
    assert np.bincount(ej["ruta"]).tolist() == [459] * 6 and len(ej["y"]) == 2754
    assert ej["origen"].max() == np.datetime64(PARTICION.fin_busqueda - timedelta(days=1))
    assert ej["origen"].min() == np.datetime64("2021-06-28")


def test_primer_ejemplo_a_mano():
    ej = ve.construir_ejemplos(serie_juguete(60), calendario_juguete(), 7, date(2021, 6, 1), date(2021, 7, 30))
    assert ej["escala"][0] == 103.0 and ej["ruta"][0] == 0  # media de 100..106
    np.testing.assert_allclose(ej["pasado"][0, :, 0], np.arange(100, 107) / 103)
    np.testing.assert_array_equal(ej["y"][0], np.arange(107, 137))
    assert ej["pasado"][0, 6, 3] == 0 and ej["calendario"][0, 2, 7] == 1  # el 10-jun es h = 3 del origen 7-jun


def test_caja_blanca_ninguna_fecha_posterior_a_fin(real):
    """y = número del día: cada valor delata su fecha. Ni entradas ni objetivos no enmascarados pasan de `fin`."""
    serie, cal = real
    serie = serie.assign(pasajeros=[(f - date(2021, 1, 1)).days + 1.0 for f in serie["fecha"]])
    fin, inicio = PARTICION.fin_busqueda, PARTICION.inicio_entrenamiento
    ej = ve.construir_ejemplos(serie, cal, 28, inicio, fin)
    tope = (fin - date(2021, 1, 1)).days + 1
    dia_origen = (ej["origen"] - np.datetime64("2021-01-01")).astype(int) + 1
    dias_entrada = np.rint(ej["pasado"][:, :, 0] * ej["escala"][:, None])
    assert dias_entrada.min() == (inicio - date(2021, 1, 1)).days + 1  # regla 3
    np.testing.assert_array_equal(dias_entrada.max(axis=1), dia_origen)  # nunca posterior a SU origen
    assert np.nanmax(ej["y"]) == tope
    esperado = dia_origen[:, None] + np.arange(1, 31)
    np.testing.assert_array_equal(ej["y"], np.where(esperado <= tope, esperado, NAN))


def test_perturbar_lo_posterior_a_fin_o_anterior_al_inicio_no_cambia_ningun_arreglo(real):
    serie, cal = real
    fin, inicio = PARTICION.fin_busqueda, PARTICION.inicio_entrenamiento
    f = serie["fecha"]
    alterada = serie.assign(pasajeros=serie["pasajeros"].where((f <= fin) & (f >= inicio), serie["pasajeros"] * 1000 + 1))
    a, b = (ve.construir_ejemplos(s, cal, 28, inicio, fin) for s in (serie, alterada))
    for clave in a:
        np.testing.assert_array_equal(a[clave], b[clave])


@pytest.mark.parametrize("t0", [60, 300, 480])
def test_las_entradas_de_un_origen_de_train_no_usan_dias_posteriores_al_origen(t0, real):
    """Fuga DENTRO de train (media centrada, rezago < h): la perturbación de caja negra no la ve."""
    serie, cal = real
    inicio, fin = PARTICION.inicio_entrenamiento, PARTICION.fin_busqueda
    origen = inicio + timedelta(days=t0)
    alterada = serie.assign(pasajeros=serie["pasajeros"].where(serie["fecha"] <= origen, serie["pasajeros"] * 1000 + 1))
    a, b = (ve.construir_ejemplos(s, cal, 28, inicio, fin) for s in (serie, alterada))
    filas = a["origen"] == np.datetime64(origen)
    assert filas.sum() == 6
    for clave in ("pasado", "calendario", "escala"):
        np.testing.assert_array_equal(a[clave][filas], b[clave][filas])
    assert (a["y"][filas] != b["y"][filas]).any()


def test_se_descartan_ventanas_y_objetivos_sin_observados():
    s = serie_juguete(60, rutas=("00001-00002",))
    s.loc[10:24, "pasajeros"] = NAN  # 15 días: las ventanas de 7 con origen en 16..24 quedan vacías
    ej = ve.construir_ejemplos(s, calendario_juguete(), 7, date(2021, 6, 1), date(2021, 7, 30))
    indice = (ej["origen"] - np.datetime64("2021-06-01")).astype(int)
    assert indice.tolist() == [*range(6, 16), *range(25, 59)]
    s.loc[40:, "pasajeros"] = NAN  # sin objetivos desde el origen 39
    ej = ve.construir_ejemplos(s, calendario_juguete(), 7, date(2021, 6, 1), date(2021, 7, 30))
    assert (ej["origen"].max() - np.datetime64("2021-06-01")).astype(int) == 38
    assert np.isfinite(ej["y"]).any(axis=1).all()
    with pytest.raises(ValueError, match="ejemplo"):
        ve.construir_ejemplos(s.assign(pasajeros=NAN), calendario_juguete(), 7, date(2021, 6, 1), date(2021, 7, 30))


def test_sin_registro_en_la_serie_cruda_se_enmascara():
    """Un día sin registro vale 0 en la serie cruda: no debe entrar como demanda aunque alguien la pase sin limpiar."""
    s = serie_juguete(60)
    cruda = s.assign(sin_registro=False)
    cruda.loc[12, ["pasajeros", "sin_registro"]] = [0.0, True]
    limpia = s.copy()
    limpia.loc[12, "pasajeros"] = NAN
    a, b = (ve.construir_ejemplos(x, calendario_juguete(), 7, date(2021, 6, 1), date(2021, 7, 30)) for x in (cruda, limpia))
    for clave in a:
        np.testing.assert_array_equal(a[clave], b[clave])


def test_errores_de_la_serie():
    cal, args = calendario_juguete(), (7, date(2021, 6, 1), date(2021, 7, 30))
    s = serie_juguete(60)
    with pytest.raises(ValueError, match="hueco.*2021-06-21"):
        ve.construir_ejemplos(s.drop(index=20), cal, *args)
    with pytest.raises(ValueError, match="duplicad"):
        ve.construir_ejemplos(pd.concat([s, s.iloc[:1]]), cal, *args)
    with pytest.raises(ValueError, match="hueco"):  # la serie no llega a fin
        ve.construir_ejemplos(s, cal, 7, date(2021, 6, 1), date(2021, 8, 30))
    with pytest.raises(ValueError, match="negativ"):
        ve.construir_ejemplos(s.assign(pasajeros=-1.0), cal, *args)
    with pytest.raises(KeyError, match="pasajeros"):
        ve.construir_ejemplos(s.drop(columns="pasajeros"), cal, *args)
    with pytest.raises(ValueError, match="ventana"):
        ve.construir_ejemplos(s, cal, 0, *args[1:])
    with pytest.raises(ValueError, match="ventana"):  # no cabe ningún ejemplo
        ve.construir_ejemplos(s, cal, 60, *args[1:])


# ================================================================================================= ejemplo al pronosticar

def test_ejemplo_de_origen_coincide_con_el_de_entrenamiento():
    s, cal, inicio = serie_juguete(60), calendario_juguete(), date(2021, 6, 1)
    ej = ve.construir_ejemplos(s, cal, 7, inicio, date(2021, 7, 30))
    uno = ve.ejemplo_de_origen(s, cal, 7, inicio, date(2021, 7, 10))
    filas = ej["origen"] == np.datetime64("2021-07-10")
    assert "y" not in uno and uno["ruta"].tolist() == [0, 1]
    for clave in uno:
        np.testing.assert_array_equal(uno[clave], ej[clave][filas])


def test_ejemplo_de_origen_respaldo_solo_si_no_hay_observados():
    s, inicio, origen = serie_juguete(60), date(2021, 6, 1), date(2021, 7, 30)
    s.loc[s["fecha"].between(date(2021, 7, 20), origen) & (s["ruta_id"] == "00001-00002"), "pasajeros"] = NAN
    with pytest.raises(ValueError, match="observado"):
        ve.ejemplo_de_origen(s, calendario_juguete(), 7, inicio, origen)
    ej = ve.ejemplo_de_origen(s, calendario_juguete(), 7, inicio, origen, respaldo={"00001-00002": 42.0, "00002-00001": 1e6})
    assert ej["escala"].tolist() == [42.0, 256.0]  # la segunda ruta tiene datos: media de 253..259
    np.testing.assert_array_equal(ej["pasado"][0, :, 0], 1.0)
    cero = ve.ejemplo_de_origen(s, calendario_juguete(), 7, inicio, origen, respaldo={"00001-00002": 0.0, "00002-00001": 1.0})
    assert cero["escala"][0] == 1.0


def test_ejemplo_de_origen_errores_de_fecha():
    s, cal, inicio = serie_juguete(60), calendario_juguete(), date(2021, 6, 1)
    with pytest.raises(ValueError, match="ventana"):
        ve.ejemplo_de_origen(s, cal, 7, inicio, date(2021, 6, 6))
    ve.ejemplo_de_origen(s, cal, 7, inicio, date(2021, 6, 7))  # + L − 1 (B5)
    with pytest.raises(ValueError, match="posterior"):
        ve.ejemplo_de_origen(s, cal, 7, inicio, date(2021, 7, 31))


def test_ejemplo_de_origen_no_mira_despues():
    s, cal, inicio, origen = serie_juguete(60), calendario_juguete(), date(2021, 6, 1), date(2021, 7, 10)
    otra = s.assign(pasajeros=s["pasajeros"].where(s["fecha"] <= origen, 9e6))
    a, b, c = (ve.ejemplo_de_origen(x, cal, 7, inicio, origen) for x in (s, otra, s[s["fecha"] <= origen]))
    for clave in a:
        np.testing.assert_array_equal(a[clave], b[clave])
        np.testing.assert_array_equal(a[clave], c[clave])


@pytest.mark.parametrize("ruta", ["11001", "11001-", "-11001", "1-2-3", ""])
def test_municipio_de_ruta(ruta):
    assert ve.municipio_de_ruta("11001-76001") == "11001"
    with pytest.raises(ValueError, match="origen.*destino"):
        ve.municipio_de_ruta(ruta)


def test_media_de_train_por_ruta():
    s = serie_juguete(10)
    s.loc[0, "pasajeros"] = NAN
    assert ve.media_por_ruta(s, date(2021, 6, 1), date(2021, 6, 5)) == {"00001-00002": 102.5, "00002-00001": 202.0}


# ================================================================================================= dispersión inicial (B1)

def test_dispersion_a_mano():
    """7 ceros y 7 saltos: diferencias = [0, 20]·… Var(d) y m a mano."""
    y = np.array([100.0] * 7 + [80.0, 120.0, 80.0, 120.0, 100.0, 100.0, 100.0])
    d = np.array([-20.0, 20, -20, 20, 0, 0, 0])
    m, var = 100.0, (4 * 400) / 6  # media de d = 0, ddof = 1
    assert d.var(ddof=1) == pytest.approx(var)
    assert ve.dispersion_inicial(y, 1000) == pytest.approx(m**2 / (var / 2 - m))


def test_dispersion_denominador_no_positivo_o_enorme_da_el_tope():
    assert ve.dispersion_inicial(np.full(20, 50.0), 1000) == 1000  # sin variación
    y = np.array([100.0] * 7 + [80.0, 120.0, 80.0, 120.0, 100.0, 100.0, 100.0])
    assert ve.dispersion_inicial(y, 10) == 10  # también recorta por arriba


def test_dispersion_usa_solo_pares_observados():
    y = np.array([100.0] * 7 + [80.0, 120.0, 80.0, 120.0, 100.0, 100.0, 100.0])
    con_hueco = np.concatenate([[NAN], y[1:]])  # quita y_0 y el par (7, 0)
    m, d = np.nanmean(con_hueco), np.array([20.0, -20, 20, 0, 0, 0])
    assert ve.dispersion_inicial(con_hueco, 1e6) == pytest.approx(m**2 / (d.var(ddof=1) / 2 - m))


@pytest.mark.parametrize("y", [np.full(8, 5.0), np.full(20, NAN), np.zeros(20), np.full(3, 4.0)])
def test_dispersion_errores(y):
    with pytest.raises(ValueError):
        ve.dispersion_inicial(y, 1000)


def test_dispersion_recupera_k_en_una_binomial_negativa_simulada():
    rng, k, mu = np.random.default_rng(1), 25.0, 800.0
    y = rng.negative_binomial(k, k / (k + mu), 40_000).astype(float)
    assert ve.dispersion_inicial(y, 1000) == pytest.approx(k, rel=0.05)


@pytest.mark.parametrize("cv", [0.3, 0.8])
def test_dispersion_con_estacionalidad_semanal_queda_en_k_sobre_uno_mas_cv2(cv):
    """Docstring: la media debe ser la misma TODOS los días. Igual en t y t−7 no basta: k₀ → k/(1 + CV²)."""
    patron = np.array([-1, -1, -1, 0, 1, 1, 1.0])
    mu = 800 * (1 + cv * patron / patron.std())
    y = np.random.default_rng(2).poisson(np.random.default_rng(1).gamma(25.0, np.resize(mu, 70_000) / 25.0))
    assert ve.dispersion_inicial(y.astype(float), 1000) == pytest.approx(25 / (1 + cv**2), rel=0.05)


def test_dispersion_en_datos_reales_esta_en_el_rango_esperado(real):
    ks = ve.dispersion_por_ruta(real[0], PARTICION.inicio_entrenamiento, PARTICION.fin_busqueda, 1000)
    assert len(ks) == 6 and all(15 < k < 95 for k in ks.values())
