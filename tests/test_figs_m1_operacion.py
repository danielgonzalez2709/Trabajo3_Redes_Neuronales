"""Pruebas de las figuras de operación de M1 (CA-7): flota/conductores por día y sensibilidad."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from src.viz import figs_m1_operacion as f  # noqa: E402

COR = "11001-76001 | 76001-11001"


def _flota(con_variante: bool = False) -> pd.DataFrame:
    filas = []
    for ruta in ("11001-76001", "76001-11001"):
        for h, fecha in enumerate(pd.date_range("2023-12-01", periods=3), start=1):
            filas.append({"corredor": COR, "ruta_id": ruta, "fecha": fecha.strftime("%Y-%m-%d"), "h": h,
                          "demanda": 100 * h, "despachos": 5 + h, "vehiculos": 8 + h,
                          "conductores_servicio": 30 + h, "conductores": 40 + h})
    df = pd.DataFrame(filas)
    if con_variante:
        df["variante"] = "q0.9"
    return df


def _sens() -> pd.DataFrame:
    filas = [{"parametro": "base", "variacion": 0.0, "vehiculos_total": 100, "conductores_total": 400}]
    for p, dv, dc in [("demanda", 8, 9), ("ocupacion_objetivo", 12, 5), ("ausentismo", 0, 3)]:
        filas.append({"parametro": p, "variacion": -0.1, "vehiculos_total": 100 - dv, "conductores_total": 400 - dc})
        filas.append({"parametro": p, "variacion": 0.1, "vehiculos_total": 100 + dv, "conductores_total": 400 + dc})
    return pd.DataFrame(filas)


def _ejemplo(carpeta):
    carpeta.mkdir(parents=True)
    d = _flota()
    d["tipo_demanda"] = "EJEMPLO: observada en train, no es pronóstico"
    d.to_csv(carpeta / "dimensionamiento_ejemplo.csv", index=False)


def _negocio(carpeta, sens=True):
    carpeta.mkdir(parents=True)
    _flota(True).to_csv(carpeta / "flota_30d.csv", index=False)
    if sens:
        _sens().to_csv(carpeta / "sensibilidad.csv", index=False)


def test_solo_ejemplo_escribe_a_y_no_b(tmp_path):
    _ejemplo(tmp_path / "op")
    rutas = f.generar(carpeta_operacion=tmp_path / "op", carpeta_negocio=tmp_path / "neg", salida=tmp_path / "fig")
    assert {r.name for r in rutas} == {"m1_flota_conductores_ejemplo.png"}
    assert all(r.exists() for r in rutas)


def _capturar(monkeypatch) -> list:
    """Intercepta `guardar_figura` para inspeccionar la figura renderizada (título y pie)."""
    figuras = []

    def falso(fig, ruta, cerrar=True):
        figuras.append((fig, ruta))
        return ruta

    monkeypatch.setattr(f, "guardar_figura", falso)
    return figuras


def test_titulo_del_ejemplo_dice_ejemplo(tmp_path, monkeypatch):
    _ejemplo(tmp_path / "op")
    figuras = _capturar(monkeypatch)
    f.generar(carpeta_operacion=tmp_path / "op", carpeta_negocio=tmp_path / "neg", salida=tmp_path / "fig")
    fig, ruta = figuras[0]
    assert "EJEMPLO" in fig._suptitle.get_text() and ruta.name == "m1_flota_conductores_ejemplo.png"
    assert any("eh75-8ah6" in t.get_text() for t in fig.texts)


def test_titulo_de_negocio_no_dice_ejemplo_y_cita_la_fuente(tmp_path, monkeypatch):
    _negocio(tmp_path / "neg", sens=False)
    figuras = _capturar(monkeypatch)
    f.generar(carpeta_operacion=tmp_path / "op", carpeta_negocio=tmp_path / "neg", salida=tmp_path / "fig")
    fig, ruta = figuras[0]
    assert "EJEMPLO" not in fig._suptitle.get_text() and ruta.name == "m1_flota_conductores_30d.png"
    pies = " ".join(t.get_text() for t in fig.texts)
    assert "eh75-8ah6" in pies and "Supertransporte" in pies and "`" not in pies


def test_pies_sin_comillas_invertidas():
    assert "`" not in f.FUENTE_NEGOCIO and "`" not in f.FUENTE_EJEMPLO
    assert "eh75-8ah6" in f.FUENTE_NEGOCIO


def test_subtitulo_de_sensibilidad_usa_la_variacion_del_csv(tmp_path, monkeypatch):
    s = _sens()
    s["variacion"] = s["variacion"] * 2          # ±0,2
    figuras = _capturar(monkeypatch)
    f.fig_sensibilidad(s, tmp_path)
    titulo = figuras[0][0]._suptitle.get_text()
    assert "20 %" in titulo and "10 %" not in titulo


def test_variante_vacia_falla(tmp_path):
    _negocio(tmp_path / "neg", sens=False)
    d = pd.read_csv(tmp_path / "neg" / "flota_30d.csv")
    d["variante"] = None
    d.to_csv(tmp_path / "neg" / "flota_30d.csv", index=False)
    with pytest.raises(ValueError, match="variante"):
        f._cargar_flota(tmp_path / "op", tmp_path / "neg")


def test_flota_sin_columna_obligatoria_falla(tmp_path):
    _negocio(tmp_path / "neg", sens=False)
    d = pd.read_csv(tmp_path / "neg" / "flota_30d.csv").drop(columns=["conductores"])
    d.to_csv(tmp_path / "neg" / "flota_30d.csv", index=False)
    with pytest.raises(ValueError, match="conductores"):
        f._cargar_flota(tmp_path / "op", tmp_path / "neg")


def test_nomina_sin_semana_completa_falla(tmp_path):
    (tmp_path / "nomina_semanal.csv").write_text("corredor,nomina_semanal\nA,5\n", encoding="utf-8")
    with pytest.raises(ValueError, match="semana_completa"):
        f._nomina_maxima(tmp_path)


def test_base_nula_falla_con_mensaje():
    s = _sens()
    s.loc[s["parametro"] == "base", "vehiculos_total"] = 0
    with pytest.raises(ValueError, match="base"):
        f.cambios_porcentuales(s, "vehiculos_total")


def test_falta_un_escenario_falla():
    s = _sens()
    s = s[~((s["parametro"] == "ocupacion_objetivo") & (s["variacion"] > 0))]
    with pytest.raises(ValueError, match="ocupacion_objetivo"):
        f.cambios_porcentuales(s, "vehiculos_total")


def test_escenario_duplicado_falla():
    s = _sens()
    s = pd.concat([s, s[(s["parametro"] == "ausentismo") & (s["variacion"] > 0)]])
    with pytest.raises(ValueError, match="ausentismo"):
        f.cambios_porcentuales(s, "vehiculos_total")


def test_con_negocio_escribe_ambas(tmp_path):
    _negocio(tmp_path / "neg")
    rutas = f.generar(carpeta_operacion=tmp_path / "op", carpeta_negocio=tmp_path / "neg", salida=tmp_path / "fig")
    assert {r.name for r in rutas} == {"m1_flota_conductores_30d.png", "m1_sensibilidad_flota.png"}
    assert f._cargar_flota(tmp_path / "op", tmp_path / "neg")[3] is False


def test_sin_nada_devuelve_vacio(tmp_path):
    assert f.generar(carpeta_operacion=tmp_path / "a", carpeta_negocio=tmp_path / "b", salida=tmp_path / "c") == []


def test_cambio_porcentual_ordenado_por_influencia():
    t = f.cambios_porcentuales(_sens(), "vehiculos_total")
    assert list(t["parametro"])[0] == "ocupacion_objetivo"
    fila = t[t["parametro"] == "ocupacion_objetivo"].iloc[0]
    assert fila["bajo"] == pytest.approx(-12.0) and fila["alto"] == pytest.approx(12.0)


def test_sensibilidad_sin_base_falla():
    with pytest.raises(ValueError, match="base"):
        f.cambios_porcentuales(_sens().iloc[1:], "vehiculos_total")


def test_corredor_no_se_cuenta_dos_veces():
    d = f._por_corredor(_flota())
    assert len(d) == 3 and d["vehiculos"].tolist() == [9, 10, 11]


def _sens_con_aviso() -> pd.DataFrame:
    s = _sens()
    s["aviso"] = None
    fila = (s["parametro"] == "ocupacion_objetivo") & (s["variacion"] > 0)
    s.loc[fila, ["vehiculos_total", "conductores_total"]] = float("nan")
    s.loc[fila, "aviso"] = "fuera de rango"
    return s


def test_escenario_fuera_de_rango_queda_nan_y_no_cuenta_como_cero():
    t = f.cambios_porcentuales(_sens_con_aviso(), "vehiculos_total")
    fila = t[t["parametro"] == "ocupacion_objetivo"].iloc[0]
    assert pd.isna(fila["alto"]) and fila["bajo"] == pytest.approx(-12.0)
    assert fila["influencia"] == pytest.approx(12.0)
    assert list(t["parametro"])[0] == "ocupacion_objetivo"


def test_figura_marca_el_escenario_fuera_de_rango(tmp_path):
    textos = []
    import matplotlib.axes
    original = matplotlib.axes.Axes.text

    def espia(self, *a, **k):
        textos.append(str(a[2]) if len(a) > 2 else "")
        return original(self, *a, **k)

    matplotlib.axes.Axes.text = espia
    try:
        f.fig_sensibilidad(_sens_con_aviso(), tmp_path)
    finally:
        matplotlib.axes.Axes.text = original
    assert sum("fuera de rango" in t for t in textos) == 2  # un panel de vehículos y otro de conductores


def test_etiquetas_de_todos_los_parametros_de_operacion():
    for p in ("capacidad_pasajeros", "umbral_segundo_conductor_h"):
        assert "_" not in f.PARAMETROS_ETIQUETA[p]
