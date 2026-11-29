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
    assert {r.name for r in rutas} == {"m1_flota_conductores_30d.png"}
    assert all(r.exists() for r in rutas)


def test_titulo_del_ejemplo_dice_ejemplo(tmp_path):
    _ejemplo(tmp_path / "op")
    d = f._cargar_flota(tmp_path / "op", tmp_path / "neg")
    assert "EJEMPLO" in d[1]


def test_con_negocio_escribe_ambas(tmp_path):
    _negocio(tmp_path / "neg")
    rutas = f.generar(carpeta_operacion=tmp_path / "op", carpeta_negocio=tmp_path / "neg", salida=tmp_path / "fig")
    assert {r.name for r in rutas} == {"m1_flota_conductores_30d.png", "m1_sensibilidad_flota.png"}
    assert "EJEMPLO" not in f._cargar_flota(tmp_path / "op", tmp_path / "neg")[1]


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
