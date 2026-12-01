"""AN-3: redes de M1 — módulos, pérdida, `RedM1`, curva de aprendizaje y `main` (R1–R12, B1–B7). Sin internet."""

from __future__ import annotations

import copy
import json
import math
import socket
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
from scipy import stats
from test_ventanas_m1 import calendario_juguete  # módulo de pruebas vecino (tests/ está en sys.path)

from src.comun.config import apply_overrides, load_config
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import redes as rd
from src.m1_demanda import ventanas as ve

ROOT = Path(__file__).resolve().parents[1]
RUTA_BASE = ROOT / "configs" / "m1" / "base.yaml"
BASE = load_config(RUTA_BASE)
PARTICION = ev.construir_particion(BASE)
CUANTILES = list(ev.CUANTILES)
GRU_POR_DEFECTO = ["modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=32"]
DIMINUTA = ["modelo.unidades=8", "modelo.ventana=14", "entrenamiento.tam_lote=512"]
FIN = PARTICION.fin_busqueda


def config(*overrides: str) -> dict:
    return apply_overrides(BASE, list(overrides))


def diminuta(*overrides: str) -> dict:
    return config(*DIMINUTA, *overrides)


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


@pytest.fixture(scope="module")
def serie() -> pd.DataFrame:
    """Sintéticos desde 2021 (4 rutas, con días sin registro), tal como el arnés entrega la serie cruda."""
    s = pd.read_parquet(ROOT / "data" / "sintetico" / "m1" / "demanda_diaria.parquet")
    return s[(s["fecha"] >= date(2021, 1, 1)) & (s["fecha"] <= date(2023, 12, 31))].reset_index(drop=True)


@pytest.fixture(scope="module")
def limpia(serie) -> pd.DataFrame:
    return ev._entrada_de_ajustar(ev.mascara_observada(serie))


@pytest.fixture(scope="module")
def calendario() -> pd.DataFrame:
    return calendario_juguete()


def red_suelta(*overrides, n_rutas=3, semilla=0) -> rd.RedDemanda:
    torch.manual_seed(semilla)
    cfg = config(*overrides)
    return rd.RedDemanda(cfg["modelo"], cfg["regularizacion"]["dropout"], [50.0] * n_rutas, 5.0, 1.0)


def entradas(lote, ventana=28, n_rutas=3, semilla=0):
    g = torch.Generator().manual_seed(semilla)
    return (torch.rand(lote, ventana, 4, generator=g), torch.rand(lote, 30, 13, generator=g),
            torch.randint(0, n_rutas, (lote,), generator=g), 100 + 900 * torch.rand(lote, generator=g))


# ================================================================================================= módulos

@pytest.mark.parametrize("lote", [1, 7])
@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
def test_formas_de_salida(tipo, lote):
    red = red_suelta(f"modelo.tipo={tipo}")
    salida = red(*entradas(lote))
    assert salida["mu"].shape == (lote, 30) and salida["k"].shape == (lote,) and salida["cuantiles"].shape == (lote, 30, 4)
    assert red.codificador(entradas(lote)[0]).shape == (lote, 64)


@pytest.mark.parametrize("magnitud", [0.1, 10.0, 1e3])
@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
@pytest.mark.parametrize("semilla", range(3))
def test_cuantiles_sin_cruce_y_mu_y_k_positivas_con_pesos_extremos(tipo, magnitud, semilla):
    red = red_suelta(f"modelo.tipo={tipo}", semilla=semilla).eval()
    with torch.no_grad():
        for p in red.parameters():
            p.copy_(torch.randn_like(p) * magnitud)
        red.theta_ruta.fill_(-1e4)  # softplus da 0 exacto en float32: lo salva el piso
        salida = red(*entradas(7))
    assert (salida["cuantiles"].diff(dim=-1) >= 0).all()
    assert (salida["mu"] > 0).all() and (salida["k"] > 0).all()


def test_la_cabeza_de_cuantiles_y_la_media_siguen_la_ecuacion():
    """μ = e·softplus(z₀); q = e·(z₁, z₁ + softplus(z₂), …): con z constante, a mano."""
    red = red_suelta().eval()
    with torch.no_grad():
        red.decodificador.salida.weight.zero_()
        red.decodificador.salida.bias.copy_(torch.tensor([0.0, 0.5, 0.0, 1.0, -1.0]))
        salida = red(*entradas(1)[:3], torch.tensor([200.0]))
    sp = lambda x: math.log1p(math.exp(x))  # noqa: E731
    q = 200 * np.cumsum([0.5, sp(0), sp(1), sp(-1)])
    np.testing.assert_allclose(salida["cuantiles"][0, 11], q, rtol=1e-5)
    np.testing.assert_allclose(salida["mu"][0], 200 * math.log(2), rtol=1e-5)
    np.testing.assert_allclose(salida["k"], 50.0, rtol=1e-5)


def test_cada_horizonte_solo_ve_su_calendario():
    """El decodificador es compartido por h: cambiar el calendario del día 5 solo cambia la salida del día 5."""
    red = red_suelta().eval()
    pasado, cal, ruta, escala = entradas(2)
    otro = cal.clone()
    otro[:, 4] += 1.0
    with torch.no_grad():
        iguales = (red(pasado, cal, ruta, escala)["mu"] == red(pasado, otro, ruta, escala)["mu"]).all(dim=0)
    assert iguales.tolist() == [h != 4 for h in range(30)]


def test_el_horizonte_y_la_ruta_entran_en_la_prediccion():
    red = red_suelta().eval()
    pasado, _, _, escala = entradas(1)
    with torch.no_grad():
        mu = [red(pasado, torch.zeros(1, 30, 13), torch.tensor([r]), escala)["mu"] for r in (0, 1)]
    assert len(set(mu[0][0].tolist())) > 25 and (mu[0] != mu[1]).any()


def test_log_escala_entra_estandarizada():
    cfg = config()
    capturadas = []
    red = rd.RedDemanda(cfg["modelo"], 0.0, [50.0], 2.0, 4.0).eval()
    red.decodificador.register_forward_hook(lambda m, e, s: capturadas.append(e[0].detach()))
    red(*entradas(1, n_rutas=1)[:3], torch.tensor([math.exp(10.0)]))
    posicion = cfg["modelo"]["unidades"] + cfg["modelo"]["dim_embedding"]
    np.testing.assert_allclose(capturadas[0][0, :, posicion], (10 - 2) / 4, rtol=1e-6)
    np.testing.assert_allclose(capturadas[0][0, :, -1], np.arange(1, 31) / 30, rtol=1e-6)


def _sigma(x):
    return 1 / (1 + np.exp(-x))


def _pesos(capa):
    """Pesos de PyTorch por compuerta: (W_i, W_h, b_i, b_h) partidos en el orden en que los guarda."""
    n = 3 if isinstance(capa, torch.nn.GRU) else 4
    return [[b.detach().double().numpy() for b in p.chunk(n)] for p in
            (capa.weight_ih_l0, capa.weight_hh_l0, capa.bias_ih_l0, capa.bias_hh_l0)]


def test_ecuaciones_de_la_gru_del_docstring_contra_pytorch():
    red = red_suelta("modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=5", "modelo.ventana=6").eval()
    pasado = entradas(1, ventana=6)[0]
    (Wr, Wz, Wn), (Ur, Uz, Un), (br, bz, bn), (cr, cz, cn) = _pesos(red.codificador.recurrente)
    h = np.zeros(5)
    for x in pasado[0].double().numpy():
        r = _sigma(Wr @ x + br + Ur @ h + cr)
        z = _sigma(Wz @ x + bz + Uz @ h + cz)
        n = np.tanh(Wn @ x + bn + r * (Un @ h + cn))
        h = (1 - z) * n + z * h
    np.testing.assert_allclose(red.codificador(pasado)[0].detach(), h, atol=1e-6)


def test_ecuaciones_de_la_lstm_del_docstring_contra_pytorch():
    red = red_suelta("modelo.tipo=lstm", "modelo.capas=1", "modelo.unidades=5", "modelo.ventana=6").eval()
    pasado = entradas(1, ventana=6)[0]
    (Wi, Wf, Wg, Wo), (Ui, Uf, Ug, Uo), (bi, bf, bg, bo), (ci, cf, cg, co) = _pesos(red.codificador.recurrente)
    h, c = np.zeros(5), np.zeros(5)
    for x in pasado[0].double().numpy():
        i, f, o = (_sigma(W @ x + b + U @ h + d) for W, b, U, d in ((Wi, bi, Ui, ci), (Wf, bf, Uf, cf), (Wo, bo, Uo, co)))
        c = f * c + i * np.tanh(Wg @ x + bg + Ug @ h + cg)
        h = o * np.tanh(c)
    np.testing.assert_allclose(red.codificador(pasado)[0].detach(), h, atol=1e-6)


# ================================================================================================= parámetros

@pytest.mark.parametrize("extra", [["modelo.capas=1", "modelo.unidades=32"],
                                   ["modelo.capas=3", "modelo.unidades=10", "modelo.ventana=9", "modelo.dim_embedding=2",
                                    "modelo.unidades_decodificador=7"]])
@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
def test_n_parametros_es_la_formula_a_mano(tipo, extra):
    red = red_suelta(f"modelo.tipo={tipo}", *extra, n_rutas=6)
    assert rd.n_parametros(red) == rd.parametros_teoricos(config(f"modelo.tipo={tipo}", *extra)["modelo"], 6)


@pytest.mark.parametrize("overrides, esperado", [([], 14237), (GRU_POR_DEFECTO, 5469)])
def test_parametros_de_las_redes_por_defecto(overrides, esperado):
    """Cuenta independiente del orquestador con 6 rutas."""
    assert rd.n_parametros(red_suelta(*overrides, n_rutas=6)) == esperado


def test_n_parametros_solo_cuenta_los_entrenables():
    red = red_suelta()
    total = rd.n_parametros(red)
    red.theta_ruta.requires_grad_(False)
    assert rd.n_parametros(red) == total - 3


@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
def test_arquitectura_cuenta_todo_y_es_json(tipo):
    cfg = config(f"modelo.tipo={tipo}")
    red = red_suelta(f"modelo.tipo={tipo}", n_rutas=6)
    d = json.loads(json.dumps(rd.arquitectura(red, cfg)))
    assert d["nombre"] == f"red_{tipo}" and d["n_parametros"] == rd.n_parametros(red)
    assert sum(c["parametros"] for c in d["capas"]) == d["n_parametros"]
    assert d["formas"]["entrada"]["pasado"] == ["lote", 28, 4] and d["formas"]["salida"]["cuantiles"] == ["lote", 30, 4]
    assert d["activaciones"] and all({"nombre", "tipo", "forma_salida", "parametros"} <= set(c) for c in d["capas"])
    assert red.training  # no cambia el modo de la red


# ================================================================================================= softplus inversa y k (B1)

@pytest.mark.parametrize("k", [1e-3, 1e-2, 0.5, 1.0, 20.5, 83.0, 1e3])
def test_softplus_inversa_ida_y_vuelta(k):
    theta = rd.softplus_inversa(torch.tensor([k], dtype=torch.float64))
    assert torch.nn.functional.softplus(theta).item() == pytest.approx(k, rel=1e-9)
    en_float32 = torch.nn.functional.softplus(theta.float()).item()
    assert en_float32 == pytest.approx(k, rel=1e-5)


def test_la_red_arranca_en_el_k_inicial_de_cada_ruta():
    """Con k pequeña softplus(k) ≠ k: si faltara la inversa, aquí se notaría (con k > 20 no)."""
    red = rd.RedDemanda(BASE["modelo"], 0.0, [0.05, 0.7, 900.0], 5.0, 1.0)
    pasado, cal, _, escala = entradas(3)
    np.testing.assert_allclose(red(pasado, cal, torch.tensor([2, 0, 1]), escala)["k"].detach(), [900.0, 0.05, 0.7], rtol=1e-4)


def test_los_errores_dicen_como_arreglarlo(mlp):
    with pytest.raises(ValueError, match="k_inicial_maximo|dispersion_inicial"):
        rd.softplus_inversa(torch.tensor([0.0]))
    with pytest.raises(ValueError, match=f"Usa un origen >= {FIN}"):
        mlp.pronosticar(FIN - timedelta(days=1), 30, CUANTILES)


@pytest.mark.parametrize("k", [0.0, -1.0, math.nan, math.inf])
def test_softplus_inversa_exige_k_positiva(k):
    with pytest.raises(ValueError, match="positiv"):
        rd.softplus_inversa(torch.tensor([k]))


# ================================================================================================= pérdida (R7)

def salida_a_mano(k=4.0):
    return {"mu": torch.tensor([[100.0, 999.0, 110.0]]), "k": torch.tensor([k]),
            "cuantiles": torch.tensor([[[90.0, 100, 120, 130], [1, 2, 3, 4], [100, 110, 115, 120]]])}


Y_A_MANO = torch.tensor([[105.0, math.nan, 120.0]])


def pinball_a_mano(escala):
    total = 0.0
    for y, qs in ((105, (90, 100, 120, 130)), (120, (100, 110, 115, 120))):
        for q, qhat in zip(CUANTILES, qs):
            e = (y - qhat) / escala
            total += max(q * e, (q - 1) * e)
    return total / 8  # 2 días observados × 4 cuantiles


@pytest.mark.parametrize("familia", rd.FAMILIAS)
@pytest.mark.parametrize("peso", [0.0, 1.0, 2.5])
def test_perdida_total_a_mano_con_un_dia_enmascarado(familia, peso):
    if familia == "poisson":
        nll = -np.mean(stats.poisson.logpmf([105, 120], [100, 110]))
    else:
        mu = np.array([100.0, 110.0])
        nll = -np.mean(stats.nbinom.logpmf([105, 120], 4, 4 / (4 + mu)))
    perdida = rd.perdida_total(salida_a_mano(), Y_A_MANO, torch.tensor([50.0]), familia, CUANTILES, peso)
    assert perdida.item() == pytest.approx(nll + peso * pinball_a_mano(50.0), rel=1e-6)


def test_perdida_total_cada_ejemplo_con_su_escala_y_su_k():
    """Dos ejemplos de escala distinta: la media es la de los dos por separado (mismo número de observados)."""
    s = salida_a_mano()
    doble = {"mu": torch.cat([s["mu"], s["mu"]]), "k": torch.tensor([4.0, 40.0]), "cuantiles": torch.cat([s["cuantiles"]] * 2)}
    junta = rd.perdida_total(doble, torch.cat([Y_A_MANO] * 2), torch.tensor([50.0, 200.0]), "binomial_negativa", CUANTILES, 1.0)
    una = [rd.perdida_total(salida_a_mano(k), Y_A_MANO, torch.tensor([e]), "binomial_negativa", CUANTILES, 1.0)
           for k, e in ((4.0, 50.0), (40.0, 200.0))]
    assert junta.item() == pytest.approx((una[0] + una[1]).item() / 2, rel=1e-6)


def test_un_dia_enmascarado_no_aporta_gradiente():
    s = {c: v.requires_grad_() for c, v in salida_a_mano().items()}
    rd.perdida_total(s, Y_A_MANO, torch.tensor([50.0]), "binomial_negativa", CUANTILES, 1.0).backward()
    assert s["mu"].grad[0, 1] == 0 and (s["cuantiles"].grad[0, 1] == 0).all()
    assert (s["mu"].grad[0, [0, 2]] != 0).all() and s["k"].grad.item() != 0
    assert all(torch.isfinite(v.grad).all() for v in s.values())


def test_la_perdida_no_depende_del_calendario_de_un_dia_enmascarado():
    red = red_suelta("regularizacion.dropout=0.0")
    pasado, cal, ruta, escala = entradas(4)
    y = torch.full((4, 30), 300.0)
    y[:, 20:] = math.nan
    otro = cal.clone()
    otro[:, 20:] = 99.0
    grads = []
    for c in (cal, otro):
        red.zero_grad()
        rd.perdida_total(red(pasado, c, ruta, escala), y, escala, "binomial_negativa", CUANTILES, 1.0).backward()
        grads.append([p.grad.clone() for p in red.parameters()])
    assert all(torch.allclose(a, b, atol=1e-7) for a, b in zip(*grads))


@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
@pytest.mark.parametrize("familia", rd.FAMILIAS)
def test_gradiente_contra_diferencias_finitas(tipo, familia):
    red = red_suelta(f"modelo.tipo={tipo}", "modelo.unidades=4", "modelo.unidades_decodificador=4").double().eval()
    pasado, cal, ruta, escala = (t.double() if t.is_floating_point() else t for t in entradas(5))
    y = torch.poisson(escala[:, None].expand(5, 30), generator=torch.Generator().manual_seed(3))
    y[:, ::4] = math.nan

    def perdida():
        return rd.perdida_total(red(pasado, cal, ruta, escala), y, escala, familia, CUANTILES, 1.0)

    perdida().backward()
    eps = 1e-5
    for nombre, p in red.named_parameters():
        plano = p.data.view(-1)
        for i in {0, plano.numel() // 2, plano.numel() - 1}:
            original = plano[i].item()
            valores = []
            for signo in (1, -1):
                plano[i] = original + signo * eps
                valores.append(perdida().item())
            plano[i] = original
            analitico = 0.0 if p.grad is None else p.grad.view(-1)[i].item()
            assert analitico == pytest.approx((valores[0] - valores[1]) / (2 * eps), abs=2e-6, rel=1e-4), (nombre, i)


def test_perdida_total_familia_desconocida():
    with pytest.raises(ValueError, match="familia"):
        rd.perdida_total(salida_a_mano(), Y_A_MANO, torch.tensor([50.0]), "normal", CUANTILES, 1.0)


@pytest.mark.parametrize("overrides", [[], GRU_POR_DEFECTO, ["modelo.tipo=lstm", "modelo.capas=1", "modelo.unidades=32"]])
def test_sobreajuste_de_un_lote_pequeno(overrides, limpia, calendario):
    """B6: en 200 pasos el MAE del punto y la pinball bajan >= 50 % y la pérdida total baja (la NLL tiene un piso)."""
    cfg = config(*overrides, "regularizacion.dropout=0.0", "entrenamiento.lr=0.01", "entrenamiento.tam_lote=8")
    ej = ve.construir_ejemplos(limpia, calendario, 28, PARTICION.inicio_entrenamiento, FIN)
    ej = {c: v[::200][:8] for c, v in ej.items()}
    torch.manual_seed(0)
    red = rd.RedDemanda(cfg["modelo"], 0.0, [50.0] * 4, float(np.log(ej["escala"]).mean()), float(np.log(ej["escala"]).std()))
    entrenador = rd.Entrenador(red, rd.a_tensores(ej, "cpu"), cfg, semilla=0)

    def medir():
        t = entrenador.ejemplos
        with torch.no_grad():
            s = red(*(t[c] for c in rd.CLAVES_ENTRADA))
        visto = ~torch.isnan(t["y"])
        pinball = rd.perdidas.pinball_multiple(s["cuantiles"], t["y"], CUANTILES, visto).item()
        return (s["mu"] - t["y"])[visto].abs().mean().item(), pinball, rd.perdida_de(red, t, cfg).item()

    antes = medir()
    for _ in range(200):
        entrenador.epoca()  # un lote de 8 = un paso
    mae, pinball, total = medir()
    assert mae <= antes[0] / 2 and pinball <= antes[1] / 2 and total < antes[2]


# ================================================================================================= config

@pytest.mark.parametrize("override, mensaje", [
    ("modelo.tipo=cnn", "modelo.tipo"), ("modelo.ventana=0", "modelo.ventana"), ("modelo.capas=0", "modelo.capas"),
    ("modelo.unidades=2.5", "modelo.unidades"), ("modelo.dim_embedding=0", "modelo.dim_embedding"),
    ("modelo.k_inicial_maximo=0", "k_inicial_maximo"), ("perdida.familia=normal", "perdida.familia"),
    ("perdida.peso_cuantiles=-1", "peso_cuantiles"), ("regularizacion.dropout=1", "dropout"),
    ("regularizacion.weight_decay=-1", "weight_decay"), ("entrenamiento.optimizador=rmsprop", "optimizador"),
    ("entrenamiento.lr=0", "lr"), ("entrenamiento.lr=alto", "lr"), ("entrenamiento.tam_lote=0", "tam_lote"),
    ("entrenamiento.epocas=0", "epocas"), ("entrenamiento.max_epocas=0", "max_epocas"),
    ("entrenamiento.paciencia=-1", "paciencia"), ("entrenamiento.recorte_gradiente=0", "recorte_gradiente"),
    ("hilos=0", "hilos"), ("hilos=1.5", "hilos"), ("hilos=true", "hilos"), ("semillas.base_seed=-1", "base_seed"), ("semillas.n=0", "semillas.n"), ("device=tpu", "device"),
    ("cuantiles=[0.5, 0.9]", "cuantiles"), ("cuantiles=[0.9, 0.5, 0.75, 0.95]", "cuantiles"),
    ("particion.horizonte=14", "horizonte")])
def test_config_invalida(override, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        rd.validar_config(config(override))


def test_config_sin_una_clave():
    cfg = config()
    del cfg["modelo"]["capas"]
    with pytest.raises(ValueError, match="modelo.capas"):
        rd.validar_config(cfg)


@pytest.mark.parametrize("archivo", ["base.yaml", "demo.yaml"])
def test_configs_del_repositorio_validas_y_con_una_sola_particion(archivo):
    cfg = load_config(ROOT / "configs" / "m1" / archivo)
    rd.validar_config(cfg)
    assert ev.construir_particion(cfg) == ev.construir_particion(load_config(ROOT / "configs" / "m1" / "evaluacion.yaml"))


def test_demo_es_la_mlp_final_sin_redefinir_nada_y_no_pisa_resultados():
    """AN-8: la demo ya no es una red diminuta: hereda `red_mlp.yaml` (la garantía por clave está en `test_demo_m1.py`)."""
    demo = load_config(ROOT / "configs" / "m1" / "demo.yaml")
    final = load_config(ROOT / "configs" / "m1" / "red_mlp.yaml")
    assert all(demo[b] == final[b] for b in ("modelo", "perdida", "regularizacion", "entrenamiento"))
    assert demo["entrenamiento"]["epocas"] is None
    assert demo["salida"]["carpeta"] == "results/data/m1_demo/redes" != final["salida"]["carpeta"]


# ================================================================================================= RedM1

def ajustada(serie, calendario, *overrides, epocas=2, semilla=2026, fin=FIN) -> rd.RedM1:
    red = rd.fabrica_red(diminuta(*overrides), fin, epocas, semilla)
    red.ajustar(serie, calendario)
    return red


@pytest.fixture(scope="module")
def mlp(limpia, calendario):
    return ajustada(limpia, calendario)


@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
@pytest.mark.parametrize("familia", rd.FAMILIAS)
def test_cumple_el_contrato_del_arnes_sobre_sinteticos(tipo, familia, serie, calendario):
    red = rd.fabrica_red(diminuta(f"modelo.tipo={tipo}", f"perdida.familia={familia}"), FIN, 1)
    pred = ev.evaluar_origen_rodante(red, serie, calendario, PARTICION.origenes_validacion, particion=PARTICION)
    assert red.nombre == f"red_{tipo}" and len(pred) == 9 * 4 * 30
    assert ev.cuantiles_cruzados(pred) == 0 and (pred["punto"] > 0).all() and (pred["q0.5"] >= 0).all()
    assert pred["y"].isna().any()  # los sintéticos tienen días sin registro y llegan enmascarados
    ev.metricas(pred, serie, PARTICION, fin_escala=FIN)


def test_mismo_cfg_y_semilla_da_lo_mismo_bit_a_bit_y_otra_semilla_no(limpia, calendario, mlp):
    o = PARTICION.origenes_validacion[0]
    base = mlp.pronosticar(o, 30, CUANTILES)
    assert base.equals(ajustada(limpia, calendario).pronosticar(o, 30, CUANTILES))
    assert not base.equals(ajustada(limpia, calendario, semilla=2027).pronosticar(o, 30, CUANTILES))


def test_no_depende_del_estado_aleatorio_previo_ni_del_orden_de_las_filas(limpia, calendario, mlp):
    torch.rand(17)
    np.random.seed(5)
    otra = ajustada(limpia.sample(frac=1, random_state=3), calendario)
    o = PARTICION.origenes_validacion[3]
    assert mlp.pronosticar(o, 30, CUANTILES).equals(otra.pronosticar(o, 30, CUANTILES))


def test_la_serie_cruda_y_la_limpia_dan_el_mismo_modelo(serie, calendario, mlp):
    o = PARTICION.origenes_validacion[0]
    assert mlp.pronosticar(o, 30, CUANTILES).equals(ajustada(serie, calendario).pronosticar(o, 30, CUANTILES))


def test_ajustar_no_altera_sus_entradas_ni_guarda_referencias_mutables(limpia, calendario):
    s, c = limpia.copy(deep=True), calendario.copy(deep=True)
    red = ajustada(s, c)
    pd.testing.assert_frame_equal(s, limpia)
    antes = red.pronosticar(PARTICION.origenes_validacion[0], 30, CUANTILES)
    s["pasajeros"] = 1e9
    c["festivo"] = True
    assert antes.equals(red.pronosticar(PARTICION.origenes_validacion[0], 30, CUANTILES))


def test_pronosticar_dos_veces_da_lo_mismo_porque_el_dropout_esta_apagado(mlp):
    o = PARTICION.origenes_validacion[0]
    mlp.red.train()  # aunque alguien la deje en modo de entrenamiento
    assert mlp.pronosticar(o, 30, CUANTILES).equals(mlp.pronosticar(o, 30, CUANTILES))
    assert not mlp.red.training


@pytest.mark.parametrize("horizonte", [1, 7, 30])
def test_un_horizonte_menor_son_las_primeras_filas(mlp, horizonte):
    o = PARTICION.origenes_validacion[0]
    completo, corto = mlp.pronosticar(o, 30, CUANTILES), mlp.pronosticar(o, horizonte, CUANTILES)
    pd.testing.assert_frame_equal(corto, completo[completo["h"] <= horizonte].reset_index(drop=True))
    assert corto["fecha"].iloc[0] == o + timedelta(days=1) and type(corto["fecha"].iloc[0]) is date


def test_tipos_y_columnas_del_pronostico(mlp):
    p = mlp.pronosticar(PARTICION.origenes_validacion[0], 30, CUANTILES)
    assert list(p.columns) == ["ruta_id", "fecha", "h", "punto", "q0.5", "q0.75", "q0.9", "q0.95"]
    assert (p[["punto", "q0.5", "q0.95"]].dtypes == np.float64).all() and len(p) == 4 * 30


def test_los_cuantiles_negativos_se_recortan_solo_al_pronosticar(limpia, calendario):
    red = ajustada(limpia, calendario)
    with torch.no_grad():
        red.red.decodificador.salida.bias[1] = -50.0  # base muy negativa
    o = PARTICION.origenes_validacion[0]
    p = red.pronosticar(o, 30, CUANTILES)
    assert (p["q0.5"] == 0).all() and ev.cuantiles_cruzados(p) == 0
    ej = rd.a_tensores(ve.ejemplo_de_origen(limpia, calendario, 14, PARTICION.inicio_entrenamiento, o), "cpu")
    assert (red.red(*(ej[c] for c in rd.CLAVES_ENTRADA))["cuantiles"][..., 0] < 0).all()  # la red no recorta


def test_errores_de_pronosticar(limpia, calendario, mlp):
    nueva, o = rd.fabrica_red(diminuta(), FIN, 1), PARTICION.origenes_validacion[0]
    with pytest.raises(RuntimeError, match="ajustar"):
        nueva.pronosticar(o, 30, CUANTILES)
    for h in (0, 31):
        with pytest.raises(ValueError, match="horizonte"):
            mlp.pronosticar(o, h, CUANTILES)
    for q in ([0.5], [0.5, 0.75, 0.9, 0.99], CUANTILES[::-1]):
        with pytest.raises(ValueError, match="cuantiles"):
            mlp.pronosticar(o, 30, q)
    with pytest.raises(ValueError, match="anterior a fin"):
        mlp.pronosticar(FIN - timedelta(days=1), 30, CUANTILES)
    with pytest.raises(ValueError, match="posterior al último día"):
        mlp.pronosticar(date(2024, 1, 1), 30, CUANTILES)


def test_errores_de_ajustar(limpia, calendario):
    with pytest.raises(ValueError, match="hueco"):
        ajustada(limpia[limpia["fecha"] != date(2022, 3, 1)], calendario)
    with pytest.raises(ValueError, match="hueco"):
        ajustada(limpia[limpia["fecha"] < FIN], calendario)
    with pytest.raises(ValueError, match="no cubre"):
        ajustada(limpia, calendario[calendario["fecha"] < date(2022, 5, 1)])
    sin_vacaciones = calendario.drop(columns="vacaciones_escolares_00002")
    with pytest.raises(KeyError, match="00002"):
        ajustada(limpia, sin_vacaciones)
    with pytest.raises(ValueError, match="ventana"):
        ajustada(limpia, calendario, "modelo.ventana=600")


def test_un_hueco_de_fecha_posterior_a_fin_falla_solo_si_el_pronostico_lo_necesita(limpia, calendario):
    red = ajustada(limpia[limpia["fecha"] != date(2022, 11, 10)], calendario)
    red.pronosticar(date(2022, 11, 9), 30, CUANTILES)
    with pytest.raises(ValueError, match="hueco"):
        red.pronosticar(date(2022, 11, 12), 30, CUANTILES)


def test_una_ruta_que_no_estaba_en_train_es_un_error(limpia, calendario):
    nueva = limpia[limpia["ruta_id"] == "00001-00002"].assign(ruta_id="00001-00009")
    red = ajustada(pd.concat([limpia, nueva[nueva["fecha"] > FIN]]), calendario)
    with pytest.raises(ValueError, match="hueco|rutas"):
        red.pronosticar(PARTICION.origenes_validacion[0], 30, CUANTILES)


def test_un_ajuste_fallido_deja_el_modelo_sin_ajustar(limpia, calendario):
    red = ajustada(limpia, calendario)
    with pytest.raises(KeyError):
        red.ajustar(limpia, calendario.drop(columns="puente"))
    with pytest.raises(RuntimeError, match="ajustar"):
        red.pronosticar(PARTICION.origenes_validacion[0], 30, CUANTILES)


def test_fin_es_de_solo_lectura_y_date(mlp):
    assert mlp.fin == FIN and type(mlp.fin) is date
    assert type(rd.RedM1(diminuta(), pd.Timestamp(FIN), 1, 0).fin) is date
    with pytest.raises(AttributeError):
        mlp.fin = date(2023, 1, 1)


def test_cambiar_la_config_despues_no_cambia_el_modelo(limpia, calendario):
    cfg = diminuta()
    red = rd.fabrica_red(cfg, FIN, 1)
    cfg["modelo"]["unidades"] = 99
    red.ajustar(limpia, calendario)
    assert red.n_parametros() == rd.parametros_teoricos(diminuta()["modelo"], 4)


@pytest.mark.parametrize("override", ["modelo.unidades=12", "modelo.capas=3", "modelo.ventana=10", "modelo.dim_embedding=5",
                                      "modelo.unidades_decodificador=9", "modelo.tipo=gru"])
def test_los_parametros_salen_de_la_config(override, limpia, calendario, mlp):
    assert ajustada(limpia, calendario, override, epocas=1).n_parametros() != mlp.n_parametros()


@pytest.mark.parametrize("override", ["entrenamiento.lr=0.01", "entrenamiento.optimizador=sgd", "regularizacion.dropout=0.5",
                                      "regularizacion.weight_decay=1.0", "entrenamiento.recorte_gradiente=0.01",
                                      "entrenamiento.tam_lote=300", "perdida.peso_cuantiles=3.0", "perdida.familia=poisson"])
def test_cada_hiperparametro_de_entrenamiento_cambia_el_ajuste(override, limpia, calendario, mlp):
    otra = ajustada(limpia, calendario, override)
    o = PARTICION.origenes_validacion[0]
    assert not mlp.pronosticar(o, 30, CUANTILES).equals(otra.pronosticar(o, 30, CUANTILES))


def test_fabrica_red_toma_epocas_y_semilla_de_la_config():
    red = rd.fabrica_red(diminuta("entrenamiento.epocas=4"), FIN)
    assert (red.epocas, red.semilla) == (4, 2026) and rd.fabrica_red(diminuta(), FIN, 3, 5).epocas == 3
    with pytest.raises(ValueError, match="epocas"):
        rd.fabrica_red(diminuta(), FIN)
    for malas in (0, 1.5, True):
        with pytest.raises((ValueError, TypeError), match="epocas"):
            rd.fabrica_red(diminuta(), FIN, malas)


def test_k_inicial_y_estandarizacion_salen_solo_de_train(limpia, calendario):
    """Caja blanca: con lr ≈ 0 la red conserva su inicio. θ y los estadísticos coinciden con los de train <= fin."""
    red = ajustada(limpia, calendario, "entrenamiento.lr=1e-12", epocas=1)
    k0 = ve.dispersion_por_ruta(limpia, PARTICION.inicio_entrenamiento, FIN, 1000)
    np.testing.assert_allclose(torch.nn.functional.softplus(red.red.theta_ruta.detach()), list(k0.values()), rtol=1e-5)
    log_escala = np.log(ve.construir_ejemplos(limpia, calendario, 14, PARTICION.inicio_entrenamiento, FIN)["escala"])
    assert red.red.media_log_escala.item() == pytest.approx(log_escala.mean(), rel=1e-6)
    assert red.red.desviacion_log_escala.item() == pytest.approx(log_escala.std(), rel=1e-6)


def test_el_respaldo_de_una_ventana_vacia_es_la_media_de_train(limpia, calendario):
    """B2: con 20 días vacíos antes del origen, alterar lo que está entre fin y el hueco no cambia nada; train sí."""
    o = date(2022, 12, 1)
    vacia = limpia.copy()
    vacia.loc[vacia["fecha"].between(o - timedelta(days=19), o), "pasajeros"] = np.nan
    red = ajustada(vacia, calendario)
    medias = ve.media_por_ruta(limpia, PARTICION.inicio_entrenamiento, FIN)
    assert red._respaldo == medias
    p = red.pronosticar(o, 30, CUANTILES)
    otra = vacia.copy()
    otra.loc[(otra["fecha"] > FIN), "pasajeros"] *= 3
    assert p.equals(ajustada(otra, calendario).pronosticar(o, 30, CUANTILES))


# ================================================================================================= curva (R9, B4)

@pytest.mark.parametrize("paciencia, perdidas, mejor, parada", [
    (0, [3, 2, 2.5, 1], 2, 3),       # primera época sin mejora
    (1, [3, 2, 2.5, 1], 2, 3),       # una época seguida sin mejora
    (2, [3, 2, 2.5, 1, 4, 4, 0], 4, 6),
    (2, [3, 3, 3, 1], 1, 3),         # un empate no es mejora
    (5, [3, 2, 1], 3, 3)])           # se acaban las épocas
def test_parada_temprana_a_mano(paciencia, perdidas, mejor, parada):
    p = rd.ParadaTemprana(paciencia)
    corridas = 0
    for v in perdidas:
        corridas += 1
        if p.debe_parar_tras(v):
            break
    assert (p.mejor_epoca, corridas) == (mejor, parada)


@pytest.mark.parametrize("mala", [math.nan, math.inf])
def test_parada_temprana_perdida_no_finita(mala):
    with pytest.raises(ValueError, match="finita"):
        rd.ParadaTemprana(3).debe_parar_tras(mala)


@pytest.fixture(scope="module")
def curva(limpia, calendario):
    return rd.curva_de_aprendizaje(diminuta("entrenamiento.max_epocas=6", "entrenamiento.paciencia=0",
                                            "entrenamiento.lr=0.05"), limpia, calendario, PARTICION, 2026)


def test_curva_campos_y_longitudes(curva):
    n = curva["epoca_parada"]
    assert len(curva["perdida_train"]) == len(curva["perdida_val"]) == n <= curva["max_epocas"] == 6
    assert curva["mejor_epoca"] == 1 + int(np.argmin(curva["perdida_val"])) and curva["paciencia"] == 0
    val = curva["perdida_val"]
    sin_mejora = [i + 1 for i in range(1, n) if val[i] >= min(val[:i])]
    assert sin_mejora == [n] and n == curva["mejor_epoca"] + 1 < 6  # paciencia 0: la PRIMERA época sin mejora, antes del tope
    json.dumps(curva, allow_nan=False)


@pytest.mark.parametrize("tipo", ["mlp", "gru", "lstm"])
def test_reentrenar_con_la_mejor_epoca_reproduce_la_curva_exactamente(tipo, limpia, calendario):
    """R10: igualdad EXACTA de la pérdida de train época a época, con dropout y con validación intercalada."""
    cfg = diminuta(f"modelo.tipo={tipo}", "entrenamiento.max_epocas=4")
    c = rd.curva_de_aprendizaje(cfg, limpia, calendario, PARTICION, 2026)
    red = rd.fabrica_red(cfg, FIN, c["mejor_epoca"], 2026)
    red.ajustar(limpia, calendario)
    assert red.perdida_train == c["perdida_train"][: c["mejor_epoca"]]
    validacion = rd.a_tensores(rd.ejemplos_de_validacion(cfg, limpia, calendario, PARTICION), "cpu")
    val = rd.perdida_de(red.red, validacion, cfg)
    assert val.item() == c["perdida_val"][c["mejor_epoca"] - 1]  # los PESOS también son los de esa época


def test_la_curva_no_usa_nada_posterior_a_fin_entrenamiento(limpia, calendario, curva):
    """Ni valores ni largo: la prueba (> fin_entrenamiento) alterada, o truncada, da la misma curva."""
    f = limpia["fecha"]
    alterada = limpia.assign(pasajeros=limpia["pasajeros"].where(f <= PARTICION.fin_entrenamiento, 9e5))
    for s in (alterada, limpia[f <= PARTICION.fin_entrenamiento]):
        otra = rd.curva_de_aprendizaje(diminuta("entrenamiento.max_epocas=6", "entrenamiento.paciencia=0",
                                                "entrenamiento.lr=0.05"), s, calendario, PARTICION, 2026)
        assert {k: v for k, v in otra.items() if k != "tiempo_s"} == {k: v for k, v in curva.items() if k != "tiempo_s"}


def test_la_curva_entrena_solo_hasta_fin_busqueda_y_si_mira_la_validacion(limpia, calendario, curva):
    f = limpia["fecha"]
    alterada = limpia.assign(pasajeros=limpia["pasajeros"].where(f <= FIN, limpia["pasajeros"] * 2 + 1))
    otra = rd.curva_de_aprendizaje(diminuta("entrenamiento.max_epocas=6", "entrenamiento.paciencia=0",
                                            "entrenamiento.lr=0.05"), alterada, calendario, PARTICION, 2026)
    n = min(otra["epoca_parada"], curva["epoca_parada"])
    assert otra["perdida_train"][:n] == curva["perdida_train"][:n]
    assert otra["perdida_val"][0] != curva["perdida_val"][0]


def test_ejemplos_de_validacion_reales():
    carpeta = ROOT / "data" / "processed" / "m1"
    s = pd.read_parquet(carpeta / "demanda_diaria.parquet")
    c = pd.read_parquet(carpeta / "calendario.parquet")
    ej = rd.ejemplos_de_validacion(BASE, s, c, PARTICION)
    assert len(ej["ruta"]) == 63 * 6 == 378
    assert ej["origen"].min() == np.datetime64(FIN) and ej["origen"].max() == np.datetime64("2022-12-01")
    objetivo_maximo = ej["origen"].max() + np.timedelta64(30, "D")
    assert objetivo_maximo <= np.datetime64(PARTICION.fin_entrenamiento)
    assert np.isfinite(ej["y"]).all()


def test_los_objetivos_de_validacion_se_enmascaran_si_pasan_de_fin_entrenamiento(limpia, calendario):
    """Aunque alguien moviera el último origen de validación, ningún objetivo de prueba entra."""
    p = replace(PARTICION, origenes_validacion=(date(2022, 12, 20),))
    ej = rd.ejemplos_de_validacion(diminuta(), limpia, calendario, p)
    objetivos = ej["origen"][:, None] + np.arange(1, 31).astype("timedelta64[D]")
    assert np.isnan(ej["y"][objetivos > np.datetime64(PARTICION.fin_entrenamiento)]).all()


def test_curva_perdida_no_finita_es_error(limpia, calendario, monkeypatch):
    monkeypatch.setattr(rd, "perdida_de", lambda *a: torch.tensor(math.nan))
    with pytest.raises(ValueError, match="finita"):
        rd.curva_de_aprendizaje(diminuta(), limpia, calendario, PARTICION, 2026)


def test_la_perdida_de_train_pondera_por_dias_observados(limpia, calendario):
    """Con lr ≈ 0 y sin dropout, la media de la época es la pérdida de TODO train de una vez (lotes desiguales)."""
    cfg = diminuta("entrenamiento.lr=1e-12", "regularizacion.dropout=0.0", "entrenamiento.tam_lote=500",
                   "regularizacion.weight_decay=0")
    red = rd.fabrica_red(cfg, FIN, 1)
    red.ajustar(limpia, calendario)
    ej = rd.a_tensores(ve.construir_ejemplos(limpia, calendario, 14, PARTICION.inicio_entrenamiento, FIN), "cpu")
    assert red.perdida_train[0] == pytest.approx(rd.perdida_de(red.red, ej, cfg).item(), rel=1e-5)


# ================================================================================================= hilos (R10)

@pytest.fixture
def cambiar_hilos():
    """Cambia los hilos de torch y los restaura al terminar la prueba."""
    antes = torch.get_num_threads()
    yield torch.set_num_threads
    torch.set_num_threads(antes)


RECURRENTES = [GRU_POR_DEFECTO, ["modelo.tipo=lstm", "modelo.capas=2", "modelo.unidades=32"]]


@pytest.mark.parametrize("overrides", RECURRENTES)
def test_el_resultado_no_depende_de_los_hilos_de_fuera(overrides, limpia, calendario, cambiar_hilos):
    """R10: con 1 y con 8 hilos puestos por fuera, lo mismo bit a bit (pesos, pronóstico y curva). Lote y ventana por defecto."""
    cfg = config(*overrides, "entrenamiento.max_epocas=2", "entrenamiento.epocas=2")
    resultados = []
    for hilos in (1, 8):
        cambiar_hilos(hilos)
        curva = rd.curva_de_aprendizaje(cfg, limpia, calendario, PARTICION, 2026)
        red = rd.fabrica_red(cfg, FIN)
        red.ajustar(limpia, calendario)
        pronosticos = [red.pronosticar(o, 30, CUANTILES) for o in PARTICION.origenes_validacion]
        assert torch.get_num_threads() == hilos  # no deja cambiado el proceso (otros módulos, otras pruebas)
        resultados.append((curva, red, pd.concat(pronosticos)))
    (c1, r1, p1), (c8, r8, p8) = resultados
    assert {k: v for k, v in c1.items() if k != "tiempo_s"} == {k: v for k, v in c8.items() if k != "tiempo_s"}
    assert r1.perdida_train == r8.perdida_train and p1.equals(p8)
    assert all(torch.equal(r1.red.state_dict()[k], r8.red.state_dict()[k]) for k in r1.red.state_dict())


def test_los_hilos_de_la_config_se_usan_al_entrenar_y_al_pronosticar(limpia, calendario, cambiar_hilos, monkeypatch):
    cambiar_hilos(4)
    vistos = []
    original = rd._perdida_lote
    monkeypatch.setattr(rd, "_perdida_lote", lambda *a: vistos.append(torch.get_num_threads()) or original(*a))
    cfg = diminuta("hilos=2", "entrenamiento.max_epocas=1")
    curva = rd.curva_de_aprendizaje(cfg, limpia, calendario, PARTICION, 2026)
    red = rd.fabrica_red(cfg, FIN, 1)
    red.ajustar(limpia, calendario)
    red.red.decodificador.register_forward_hook(lambda *a: vistos.append(torch.get_num_threads()))
    red.pronosticar(FIN, 30, CUANTILES)
    assert set(vistos) == {2} and curva["hilos"] == 2 and curva["version_torch"] == torch.__version__


def test_los_hilos_se_restauran_aunque_haya_un_error(cambiar_hilos):
    cambiar_hilos(4)
    with pytest.raises(RuntimeError):
        with rd.hilos_fijos(diminuta("hilos=2")):
            assert torch.get_num_threads() == 2
            raise RuntimeError
    assert torch.get_num_threads() == 4


def test_todo_forward_de_la_red_usa_los_hilos_de_la_config(limpia, calendario, cambiar_hilos):
    """Docstring de `hilos_fijos`: entrenar, medir la pérdida, pronosticar y describir la arquitectura, llamados directamente."""
    cambiar_hilos(4)
    cfg, vistos = diminuta("hilos=2"), []
    red = ajustada(limpia, calendario, "hilos=2", epocas=1)
    red.red.decodificador.register_forward_hook(lambda *a: vistos.append(torch.get_num_threads()))
    ejemplos = rd.a_tensores(rd.ejemplos_de_validacion(cfg, limpia, calendario, PARTICION), "cpu")
    rd.perdida_de(red.red, ejemplos, cfg)
    rd.arquitectura(red.red, cfg)
    rd.Entrenador(red.red, ejemplos, cfg, 0).epoca()
    assert len(vistos) >= 3 and set(vistos) == {2} and torch.get_num_threads() == 4


# ================================================================================================= weight decay (B8)

@pytest.mark.parametrize("optimizador", rd.OPTIMIZADORES)
def test_weight_decay_no_toca_a_theta_y_si_a_los_demas_pesos(optimizador):
    """Con Poisson la pérdida no depende de θ. Se suma 0·k para que su gradiente sea 0 y no None: con None el optimizador lo
    saltaría y la prueba pasaría aunque θ llevara weight decay."""
    cfg = config("perdida.familia=poisson", f"entrenamiento.optimizador={optimizador}", "regularizacion.weight_decay=1000")
    red = red_suelta()
    pasado, cal, ruta, escala = entradas(8)
    entrenador = rd.Entrenador(red, {}, cfg, 0)
    antes = {n: p.detach().clone() for n, p in red.named_parameters()}
    salida = red(pasado, cal, ruta, escala)
    perdida = rd.perdida_total(salida, torch.full((8, 30), 300.0), escala, "poisson", CUANTILES, 1.0)
    entrenador._paso(perdida + 0.0 * salida["k"].sum())
    assert (red.theta_ruta.grad == 0).all()
    assert torch.equal(red.theta_ruta, antes["theta_ruta"])
    assert not torch.equal(red.decodificador.oculta.weight, antes["decodificador.oculta.weight"])


@pytest.mark.parametrize("tipo", rd.TIPOS)
@pytest.mark.parametrize("optimizador", rd.OPTIMIZADORES)
def test_los_grupos_del_optimizador_cubren_todos_los_parametros_sin_repetir(optimizador, tipo):
    red = red_suelta(f"modelo.tipo={tipo}")
    cfg = config(f"modelo.tipo={tipo}", f"entrenamiento.optimizador={optimizador}", "regularizacion.weight_decay=0.5")
    con, sin = rd._crear_optimizador(red, cfg).param_groups
    ids = [id(p) for g in (con, sin) for p in g["params"]]
    assert len(ids) == len(set(ids)) and set(ids) == {id(p) for p in red.parameters()}
    assert [id(p) for p in sin["params"]] == [id(red.theta_ruta)]
    assert (con["weight_decay"], sin["weight_decay"]) == (0.5, 0.0)


# ================================================================================================= estandarización y lotes

def test_serie_constante_desviacion_uno_y_log_escala_cero(limpia, calendario):
    ej = ve.construir_ejemplos(limpia.assign(pasajeros=123.7), calendario, 14, PARTICION.inicio_entrenamiento, FIN)
    media, desviacion = rd._estandarizacion(ej["escala"])
    assert desviacion == 1.0
    np.testing.assert_allclose((np.log(ej["escala"]) - media) / desviacion, 0.0, atol=1e-12)


def test_escalas_que_difieren_en_el_ultimo_bit_cuentan_como_constantes():
    """El redondeo deja una desviación minúscula pero > 0: dividir por ella amplificaría ruido."""
    escala = np.array([123.7, np.nextafter(123.7, np.inf)] * 50)
    assert 0 < np.log(escala).std() < rd.DESVIACION_MINIMA
    assert rd._estandarizacion(escala)[1] == 1.0


def test_la_desviacion_de_datos_que_varian_es_la_muestral():
    escala = np.array([100.0, 200.0, 400.0])
    assert rd._estandarizacion(escala) == (pytest.approx(math.log(200)), pytest.approx(np.log(escala).std()))


def test_el_orden_de_los_lotes_no_es_el_flujo_del_generador_global():
    red = red_suelta()
    entrenador = rd.Entrenador(red, {"ruta": torch.zeros(50, dtype=torch.long)}, config(), semilla=2026)
    propio = torch.randperm(50, generator=entrenador.generador)
    mismo_flujo = torch.randperm(50, generator=torch.Generator().manual_seed(2026))
    esperado = torch.randperm(50, generator=torch.Generator().manual_seed(2026 + rd.DESFASE_SEMILLA_LOTES))
    assert not torch.equal(propio, mismo_flujo) and torch.equal(propio, esperado)


# ================================================================================================= una sola partición

@pytest.mark.parametrize("cambio", [
    {"fin_entrenamiento": date(2023, 12, 31)}, {"fin_busqueda": date(2022, 11, 30)}, {"horizonte": 14},
    {"inicio_entrenamiento": date(2021, 1, 1)}, {"origenes_validacion": PARTICION.origenes_validacion[:3]},
    {"origenes_prueba": PARTICION.origenes_prueba[:1]}])
def test_la_curva_rechaza_una_particion_que_no_es_la_de_la_config(cambio, limpia, calendario):
    with pytest.raises(ValueError, match=next(iter(cambio))):
        rd.curva_de_aprendizaje(diminuta(), limpia, calendario, replace(PARTICION, **cambio), 2026)


COORDINADAS = ["datos.fin_entrenamiento='2023-12-01'", "datos.fin_busqueda='2023-06-30'",
               "particion.validacion.ultimo_origen='2023-11-01'", "particion.prueba.n_origenes=1"]


@pytest.mark.parametrize("overrides", [
    COORDINADAS, *[[c] for c in COORDINADAS], ["datos.inicio_entrenamiento='2021-01-01'"],
    ["particion.validacion.paso_dias=1"], ["particion.prueba.paso_dias=1"],
    ["datos.fin_busqueda='2022-12-01'"],
    ["datos.fin_entrenamiento='2023-03-03'", "particion.validacion.ultimo_origen='2023-02-01'"],
    ["datos.fin_busqueda=2022-09-29"], ["datos.fin_busqueda=2022-09-30"]])  # sin comillas: YAML la vuelve `date`
def test_main_rechaza_otra_particion_antes_de_entrenar_y_sin_escribir(overrides, tmp_path, serie, calendario, monkeypatch):
    entrenamientos = []
    monkeypatch.setattr(rd, "_preparar_entrenador", lambda *a: entrenamientos.append(a))
    with pytest.raises(ValueError, match="AN-3 no admite --set de fechas"):
        correr_main(tmp_path, serie, calendario, *overrides)
    assert not entrenamientos and not (tmp_path / "salida").exists()


def test_el_error_de_particion_dice_que_campo_difiere():
    with pytest.raises(ValueError, match="fin_busqueda.*2022-09-30.*2022-12-01"):
        rd.particion_oficial(config("datos.fin_busqueda='2022-12-01'"))
    assert rd.particion_oficial(config()) == PARTICION


def test_main_no_deja_archivos_a_medias_si_algo_no_se_puede_escribir(tmp_path, serie, calendario, monkeypatch):
    monkeypatch.setattr(rd, "_totales", lambda tabla: {"TODAS": {"mase": math.nan}, "por_ruta": {}})
    with pytest.raises(ValueError):
        correr_main(tmp_path, serie, calendario)
    assert not (tmp_path / "salida").exists()


# ================================================================================================= main

def correr_main(tmp_path, serie, calendario, *overrides):
    serie.to_parquet(tmp_path / "serie.parquet", index=False)
    calendario.to_parquet(tmp_path / "calendario.parquet", index=False)
    salida = tmp_path / "salida"
    cfg = diminuta("entrenamiento.max_epocas=2", f"datos.diaria={tmp_path / 'serie.parquet'}",
                   f"datos.calendario={tmp_path / 'calendario.parquet'}", f"salida.carpeta={salida}", *overrides)
    assert rd.main(cfg) == 0
    return salida


def test_main_escribe_los_tres_archivos_y_nunca_la_prueba(tmp_path, serie, calendario, capsys, monkeypatch):
    evaluados = []
    original = ev.evaluar_origen_rodante

    def espia(modelo, s, c, origenes, *a, **k):
        evaluados.append((modelo.fin, tuple(origenes)))
        return original(modelo, s, c, origenes, *a, **k)

    monkeypatch.setattr(ev, "evaluar_origen_rodante", espia)
    salida = correr_main(tmp_path, serie, calendario, "modelo.tipo=gru")
    assert evaluados == [(FIN, PARTICION.origenes_validacion)]
    archivos = sorted(p.relative_to(salida).as_posix() for p in salida.rglob("*") if p.is_file())
    assert archivos == ["arquitectura/red_gru.json", "curvas/red_gru.json", "validacion_red_gru.json"]
    v = json.loads((salida / "validacion_red_gru.json").read_text(encoding="utf-8"))
    curva = json.loads((salida / "curvas" / "red_gru.json").read_text(encoding="utf-8"))
    assert v["epocas"] == v["mejor_epoca"] == curva["mejor_epoca"] and v["epoca_parada"] == curva["epoca_parada"]
    assert v["n_parametros"] == rd.parametros_teoricos(v["config"]["modelo"], 4)
    assert {"mae", "rmse", "mase", "mase_12m", "pinball_q0.9", "cobertura_q0.9"} <= set(v["metricas"]["TODAS"])
    assert len(v["metricas"]["por_ruta"]) == 4
    assert (v["evidencia"]["hilos"], v["evidencia"]["version_torch"]) == (1, torch.__version__)
    assert curva["hilos"] == 1
    assert "tipo: gru" in capsys.readouterr().out  # imprime la config resuelta


def test_main_con_epocas_en_la_config_usa_esas(tmp_path, serie, calendario):
    v = json.loads((correr_main(tmp_path, serie, calendario, "entrenamiento.epocas=1") / "validacion_red_mlp.json").read_text())
    assert v["epocas"] == 1


def test_cli_lee_config_y_set(tmp_path, monkeypatch):
    recibida = {}
    monkeypatch.setattr(rd, "main", lambda cfg: recibida.update(copy.deepcopy(cfg)) or 0)
    assert rd._cli(["--config", str(RUTA_BASE), "--set", "modelo.tipo=gru", "--set", "modelo.capas=1"]) == 0
    assert recibida["modelo"]["tipo"] == "gru" and recibida["modelo"]["capas"] == 1
