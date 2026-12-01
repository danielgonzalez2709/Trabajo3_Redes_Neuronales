"""CA-8: exportación de `operacion.json` y casos de paridad de `dimensionar()` para la app (núcleo §5.4).

Reglas de `validarOperacion` (app/lib/contratos.ts) que se pueden comprobar en Python: fuente XOR supuesto, composición
que suma 1 con exactamente las clases de `por_clase`, mismas claves en todas las rutas, controles cuyo `ref` existe en las
seis rutas y cuyo valor cae en su rango u opciones, obligatorios `globales.ocupacion_objetivo` y `globales.cuantil`.

Regreso en la paridad: `dimensionar` necesita los dos sentidos del corredor, y el contrato `CasoOperacion` solo trae la
ruta, la demanda y `parametros` planos. Cada caso lleva los del sentido elegido con las referencias del contrato y los del
regreso con el prefijo `regreso.` (demanda, f, m y composición). Aquí se reconstruye `dimensionar` SOLO desde esas
entradas planas (sin usar la calibración), así que el caso es autosuficiente.

Alcance: `test_main_none_corre_sin_red` solo prueba que `main(None)` no abre sockets (la exportación no usa internet); no
prueba la app ni el navegador. Los casos de borde usan demandas FRACCIONARIAS (D = despachos·cap_ef·ρ_r / f), porque el
borde del techo con ε solo se alcanza con la demanda exacta, que en general no es entera; la demanda real es entera, pero
la función se evalúa también ahí. `test_cada_caso_se_reproduce_con_dimensionar` es de ida y vuelta (valida la
representación plana); la verificación independiente son los casos a mano (`test_caso_a_mano_*`).
"""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pandas as pd
import pytest

from src.comun.config import load_config
from src.m1_demanda import exportar as ex
from src.m1_demanda import operacion as op

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "app" / "public" / "model" / "m1" / "operacion.json"
RUTAS = ROOT / "data" / "processed" / "m1" / "rutas.yaml"
RUTAS_6 = ["11001-76001", "76001-11001", "11001-15759", "15759-11001", "52001-52356", "52356-52001"]


@pytest.fixture(scope="module")
def nuevo(tmp_path_factory) -> dict:
    carpeta = tmp_path_factory.mktemp("app_m1")
    ex.main(["--app", str(carpeta)])
    return json.loads((carpeta / "operacion.json").read_text(encoding="utf-8"))


def _parametros(d: dict):
    p = d["parametros"]
    yield from ((f"globales.{k}", v) for k, v in p["globales"].items())
    for r, g in p["por_ruta"].items():
        yield from ((f"por_ruta.{r}.{k}", v) for k, v in g.items())
    for c, g in p["por_clase"].items():
        yield from ((f"por_clase.{c}.{k}", v) for k, v in g.items())
    for r, g in p["composicion_clases"].items():
        yield from ((f"composicion_clases.{r}.{c}", v) for c, v in g.items())


def test_estructura_y_reglas_del_validador(nuevo):
    assert nuevo["juguete"] is False and nuevo["funcion"] == "dimensionar" and nuevo["version"] >= 1
    p = nuevo["parametros"]
    assert sorted(p["por_ruta"]) == sorted(RUTAS_6) == sorted(p["composicion_clases"])
    for ref, par in _parametros(nuevo):
        assert isinstance(par["valor"], (int, float)) and not isinstance(par["valor"], bool), ref
        assert isinstance(par["unidad"], str), ref
        assert ("fuente" in par) != (par.get("supuesto") is True), f"{ref}: fuente XOR supuesto"
        assert "fuente" not in par or par["fuente"], ref
    clases = set(p["por_clase"])
    claves = {frozenset(g) for g in p["por_ruta"].values()}
    assert len(claves) == 1
    for r, comp in p["composicion_clases"].items():
        assert set(comp) == clases, r
        assert abs(sum(v["valor"] for v in comp.values()) - 1) < 1e-6, r
        assert all(0 <= v["valor"] <= 1 for v in comp.values())
    assert all("." not in k for k in list(p["por_clase"]) + list(p["globales"]))
    for obligatorio in ("ocupacion_objetivo", "cuantil"):
        assert obligatorio in p["globales"]


def _resolver(d: dict, ref: str, ruta: str):
    p = d["parametros"]
    g, *resto = ref.split(".")
    if g == "globales":
        return p["globales"][resto[0]]
    if g == "por_ruta":
        return p["por_ruta"][ruta][resto[0]]
    if g == "por_clase":
        return p["por_clase"][resto[0]][resto[1]]
    if g == "composicion_clases":
        return p["composicion_clases"][ruta][resto[0]]
    raise KeyError(ref)


def test_controles(nuevo):
    refs = [c["ref"] for c in nuevo["controles"]]
    assert len(refs) == len(set(refs))
    assert {"globales.ocupacion_objetivo", "globales.cuantil"} <= set(refs)
    quiero = {"ocupacion_objetivo", "cuantil", "ausentismo", "dias_descanso_semana", "jornada_efectiva_h",
              "horas_operacion_h"}
    assert quiero <= {r.split(".")[1] for r in refs}
    for c in nuevo["controles"]:
        assert c["etiqueta"] and c["ayuda"]
        for ruta in RUTAS_6:
            v = _resolver(nuevo, c["ref"], ruta)["valor"]
            if c["tipo"] == "numero":
                assert c["minimo"] < c["maximo"] and c["paso"] > 0 and c["minimo"] <= v <= c["maximo"], c["ref"]
            else:
                assert c["tipo"] == "opciones" and v in c["opciones"], c["ref"]
    cuantil = next(c for c in nuevo["controles"] if c["ref"] == "globales.cuantil")
    assert cuantil["opciones"] == list(op.CUANTILES_ARNES)


def test_valores_son_los_de_dimensionar(nuevo):
    """Los valores exportados son los de `parametros_desde_config` (YAML + calibración con train)."""
    cfg = load_config(ex.CONFIG)
    params, calibracion = ex.parametros_calibrados(cfg)
    assert "_calibracion" not in params and calibracion
    p = nuevo["parametros"]
    for k, v in params["globales"].items():
        assert p["globales"][k]["valor"] == v
    for r, d in params["por_ruta"].items():
        for k, v in d.items():
            assert p["por_ruta"][r][k]["valor"] == v
    for r, d in params["composicion_clases"].items():
        for c, v in d.items():
            assert p["composicion_clases"][r][c]["valor"] == v
    assert p["por_ruta"]["52001-52356"]["multiplicador_ocupacion"]["valor"] > 0


# ------------------------------------------------------------------------------------------------- paridad

def _reconstruir(d: dict, entrada: dict) -> pd.DataFrame:
    """`dimensionar` desde las entradas planas del caso (sin calibración)."""
    regresos = op.leer_regresos(RUTAS)
    r = entrada["ruta_id"]
    r2 = regresos[r]
    pl = entrada["parametros"]
    base = d["parametros"]
    clases = list(base["por_clase"])
    globales = {k: pl[f"globales.{k}"] for k in base["globales"]}
    clave_ruta = list(base["por_ruta"][r])
    por_ruta_r = {k: pl[f"por_ruta.{k}"] for k in clave_ruta}
    por_ruta_r2 = {**{k: pl[f"por_ruta.{k}"] for k in ("tiempo_ciclo_h", "tiempo_recorrido_h")},
                   "fraccion_demanda_en_origen": pl["regreso.por_ruta.fraccion_demanda_en_origen"],
                   "multiplicador_ocupacion": pl["regreso.por_ruta.multiplicador_ocupacion"]}
    params = {
        "globales": globales,
        "por_ruta": {r: por_ruta_r, r2: por_ruta_r2},
        "por_clase": {c: {"capacidad_pasajeros": pl[f"por_clase.{c}.capacidad_pasajeros"]} for c in clases},
        "composicion_clases": {r: {c: pl[f"composicion_clases.{c}"] for c in clases},
                               r2: {c: pl[f"regreso.composicion_clases.{c}"] for c in clases}},
        "ruta_regreso": {r: r2, r2: r},
    }
    demanda = pd.DataFrame({"ruta_id": [r, r2], "fecha": pd.to_datetime([entrada["fecha"]] * 2),
                            "demanda": [entrada["demanda"], pl["regreso.demanda"]]})
    return op.dimensionar(demanda, params).iloc[[0]]


def test_casos_cubren_lo_pedido(nuevo):
    casos = nuevo["casos_paridad"]
    assert {c["entrada"]["ruta_id"] for c in casos} == set(RUTAS_6)
    dem = [(c["entrada"]["demanda"], c["entrada"]["parametros"]["regreso.demanda"]) for c in casos]
    assert (0, 0) in [(float(a), float(b)) for a, b in dem]                     # demanda 0
    assert any(a == 0 and b > 0 for a, b in dem) and any(a > 0 and b == 0 for a, b in dem)   # un sentido vacío
    assert len({c["entrada"]["parametros"]["globales.ausentismo"] for c in casos}) > 1
    assert len({c["entrada"]["parametros"]["globales.dias_descanso_semana"] for c in casos}) > 1
    # ρ·m_r con tope 1 activo en algún caso (ρ = 0,8 en Pasto–Ipiales)
    topes = [c for c in casos
             if c["entrada"]["parametros"]["globales.ocupacion_objetivo"]
             * c["entrada"]["parametros"]["por_ruta.multiplicador_ocupacion"] > 1]
    assert topes
    assert any("52001-52356" == c["entrada"]["ruta_id"] for c in topes)
    # borde del redondeo: algún caso con f·D/(cap_ef·ρ_r) a menos de 1e-6 (relativo) de un entero
    bordes = 0
    for c in casos:
        sal = _reconstruir(nuevo, c["entrada"]).iloc[0]
        x = (sal["fraccion_origen"] * c["entrada"]["demanda"]
             / (sal["capacidad_efectiva"] * min(1.0, c["entrada"]["parametros"]["globales.ocupacion_objetivo"]
                                                * c["entrada"]["parametros"]["por_ruta.multiplicador_ocupacion"])))
        if x > 0 and abs(x - round(x)) < 1e-6 * max(1.0, x):
            bordes += 1
    assert bordes >= 3


def test_cada_caso_se_reproduce_con_dimensionar(nuevo):
    """Ida y vuelta de la representación plana: reconstruir `dimensionar` desde `entrada.parametros` da la `salida`."""
    assert len(nuevo["casos_paridad"]) >= 12
    for c in nuevo["casos_paridad"]:
        sal = _reconstruir(nuevo, c["entrada"]).iloc[0]
        s = c["salida"]
        assert (s["despachos"], s["vehiculos"], s["conductores"]) == (
            int(sal["despachos"]), int(sal["vehiculos"]), int(sal["conductores"])), c["entrada"]
        assert s["pasos"]["despachos_regreso"] == int(sal["despachos_regreso"])
        # las claves planas de la ruta elegida son referencias del contrato que existen en parametros/controles
        for ref in c["entrada"]["parametros"]:
            if ref.startswith("regreso."):
                continue
            assert _resolver(nuevo, ref, c["entrada"]["ruta_id"]) is not None, ref


def test_caso_a_mano_bogota_cali_base(nuevo):
    """Un caso con la cuenta a mano: Bogotá–Cali con ρ = 0,6, m = 1, f = 0,5, cap_ef = 20 → desp = ⌈0,5·D/(20·0,6)⌉."""
    p = {"globales": {**{k: v["valor"] for k, v in nuevo["parametros"]["globales"].items()}, "ocupacion_objetivo": 0.6},
         "por_ruta": {r: {"tiempo_ciclo_h": 22, "tiempo_recorrido_h": 10, "fraccion_demanda_en_origen": 0.5,
                          "multiplicador_ocupacion": 1.0} for r in ("11001-76001", "76001-11001")},
         "por_clase": {"BUS": {"capacidad_pasajeros": 20}},
         "composicion_clases": {r: {"BUS": 1.0} for r in ("11001-76001", "76001-11001")},
         "ruta_regreso": {"11001-76001": "76001-11001", "76001-11001": "11001-76001"}}
    dem = pd.DataFrame({"ruta_id": ["11001-76001", "76001-11001"], "fecha": pd.to_datetime(["2022-12-23"] * 2),
                        "demanda": [240.0, 120.0]})
    out = op.dimensionar(dem, p).iloc[0]
    assert (out["despachos"], out["despachos_regreso"]) == (10, 5)     # 0,5·240/12 = 10 ; 0,5·120/12 = 5


def test_caso_a_mano_pasto_ipiales_con_tope_rho_1(nuevo):
    """Borde calculado a mano (Pasto–Ipiales): ρ = 0,8 y m_r = 1,3 → ρ·m_r = 1,04 > 1, tope ρ_r = 1; f = 1; cap_ef = 20.
    D = 104: despachos = ⌈1·104/(20·1)⌉ = ⌈5,2⌉ = 6 (sin el tope serían 104/(20·1,04) = 5 exactos → 5).
    H = 18, T_ciclo = 3,5 → v = 18/3,5 = 5,142857…; veh = ⌈6/5,142857⌉ = ⌈1,1667⌉ = 2.
    t = 1,5 h, J_ef = 7: k = 1; P = 2·6 = 12; L = ⌊7/1,5⌋ = 4; C_serv = ⌈1·12/4⌉ = 3;
    nómina = ⌈3/(1−0,09) · 7/(7−1)⌉ = ⌈3,846⌉ = 4. Regreso sin demanda: 0 despachos."""
    ida, vuelta = "52001-52356", "52356-52001"
    g = {**{k: v["valor"] for k, v in nuevo["parametros"]["globales"].items()}, "ocupacion_objetivo": 0.8,
         "ausentismo": 0.09, "dias_descanso_semana": 1, "jornada_efectiva_h": 7, "horas_operacion_h": 18}
    p = {"globales": g,
         "por_ruta": {r: {"tiempo_ciclo_h": 3.5, "tiempo_recorrido_h": 1.5, "fraccion_demanda_en_origen": 1.0,
                          "multiplicador_ocupacion": 1.3} for r in (ida, vuelta)},
         "por_clase": {"BUS": {"capacidad_pasajeros": 20}},
         "composicion_clases": {r: {"BUS": 1.0} for r in (ida, vuelta)},
         "ruta_regreso": {ida: vuelta, vuelta: ida}}
    dem = pd.DataFrame({"ruta_id": [ida, vuelta], "fecha": pd.to_datetime(["2022-12-23"] * 2), "demanda": [104.0, 0.0]})
    o = op.dimensionar(dem, p).iloc[0]
    assert (o["despachos"], o["despachos_regreso"], o["vehiculos"], o["conductores_servicio"], o["conductores"]) == (
        6, 0, 2, 3, 4)


def test_ayuda_del_descanso_cita_la_norma_del_yaml_y_no_afirma_sin_cita():
    ayuda = next(c["ayuda"] for c in ex.CONTROLES if c["ref"] == "globales.dias_descanso_semana")
    assert "la ley garantiza" not in ayuda
    assert "Ley 2466 de 2025" in ayuda
    fuente = load_config(ex.CONFIG)["meta"]["globales"]["dias_descanso_semana"]["fuente"]
    assert "Ley 2466 de 2025" in fuente and "art. 11" in ayuda      # la cita de la ayuda sale del YAML


def test_factores_de_borde_derivan_de_eps():
    assert ex.FACTOR_BORDE < op.EPS < ex.FACTOR_SOBRE_BORDE
    assert ex.FACTOR_BORDE == op.EPS / 10 and ex.FACTOR_SOBRE_BORDE == op.EPS * 1000


def test_main_llama_exportar_pronosticos_antes_que_exportar_y_exportar_no_la_llama(monkeypatch, tmp_path):
    """AN-8: `main` escribe primero `pronosticos.json` y después `operacion.json`; `exportar` sigue sin llamarla."""
    orden = []
    real = ex.exportar
    monkeypatch.setattr(ex, "exportar_pronosticos", lambda cfg, carpeta: orden.append("pronosticos"))
    monkeypatch.setattr(ex, "exportar", lambda cfg, carpeta: (orden.append("operacion"), real(cfg, carpeta))[1])
    ex.main(["--app", str(tmp_path)])
    assert orden == ["pronosticos", "operacion"]
    solo = tmp_path / "solo_exportar"
    orden.clear()
    real(load_config(ex.CONFIG), solo)
    assert orden == [] and (solo / "operacion.json").exists() and not (solo / "pronosticos.json").exists()


def _es_juguete(archivo: Path) -> bool:
    return archivo.exists() and json.loads(archivo.read_text(encoding="utf-8")).get("juguete") is True


# Decisión de Camila (29-nov): mientras `pronosticos.json` servido sea de juguete (AN-8 de Andrés), la app sigue sirviendo
# el `operacion.json` de juguete, porque tests/test_juguetes_app.py prohíbe mezclar juguete y real dentro de M1.
@pytest.mark.skipif(_es_juguete(ARCHIVO.parent / "pronosticos.json"),
                    reason="pronosticos.json servido es de juguete (AN-8): operacion.json servido sigue de juguete")
def test_archivo_versionado_igual_a_exportacion_nueva(tmp_path):
    ex.main(["--app", str(tmp_path)])
    assert (tmp_path / "operacion.json").read_text(encoding="utf-8") == ARCHIVO.read_text(encoding="utf-8")


def test_main_none_corre_sin_red(monkeypatch, tmp_path):
    def sin_red(*a, **k):
        raise AssertionError("la exportación no debe usar la red")

    monkeypatch.setattr(socket.socket, "connect", sin_red)
    monkeypatch.setattr(ex, "APP_DIR", tmp_path)
    assert ex.main(None) == 0
    assert (tmp_path / "operacion.json").exists()
    assert json.loads((tmp_path / "pronosticos.json").read_text(encoding="utf-8"))["juguete"] is False   # AN-8 (Andrés)


def test_no_sobrescribe_si_pronosticos_servido_es_juguete(monkeypatch, tmp_path):
    # Con pronosticos.json de juguete en la carpeta, escribir el operacion.json real mezclaría juguete y real en M1. Desde AN-8
    # `main` reemplaza ese juguete por el real, así que aquí `exportar_pronosticos` no hace nada para que el juguete siga.
    monkeypatch.setattr(ex, "exportar_pronosticos", lambda cfg, carpeta: None)
    (tmp_path / "pronosticos.json").write_text('{"juguete": true}', encoding="utf-8")
    (tmp_path / "operacion.json").write_text('{"juguete": true}', encoding="utf-8")
    assert ex.main(["--app", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "operacion.json").read_text(encoding="utf-8")) == {"juguete": True}


def test_forzar_escribe_aunque_pronosticos_sea_juguete(tmp_path):
    (tmp_path / "pronosticos.json").write_text('{"juguete": true}', encoding="utf-8")
    assert ex.main(["--app", str(tmp_path), "--forzar"]) == 0
    assert json.loads((tmp_path / "operacion.json").read_text(encoding="utf-8"))["juguete"] is False
