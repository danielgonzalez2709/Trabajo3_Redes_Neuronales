"""AN-2: pérdidas de M1 (spec de Andrés §3.2, D7): contra scipy, casos a mano, gradientes e invariantes. Sin internet.

Los generadores usan semilla fija; los gradientes se contrastan con diferencias finitas (`gradcheck`, float64).
"""

from __future__ import annotations

import ast
import math
from collections.abc import Callable
from pathlib import Path

import mpmath
import numpy as np
import pytest
import torch
from scipy.integrate import quad
from scipy.stats import nbinom, poisson
from torch.autograd import gradcheck

from src.m1_demanda import evaluacion as ev
from src.m1_demanda import perdidas as pe

CUANTILES = (0.5, 0.75, 0.9, 0.95)
SEMILLA = 2026
INF, NAN = float("inf"), float("nan")


def tensor(valores, dtype: torch.dtype = torch.float64, grad: bool = False) -> torch.Tensor:
    return torch.tensor(valores, dtype=dtype, requires_grad=grad)


def nll_nb_por_suma(mu: float, k: float, y: int) -> float:
    """Referencia independiente de lgamma y Stirling: Γ(k+y)/Γ(k) = Π_{j<y} (k + j), sumado con fsum."""
    producto = math.fsum(math.log1p(j / k) for j in range(y))
    return math.fsum([math.lgamma(y + 1), -producto, -y * math.log(mu), (k + y) * math.log1p(mu / k)])


def qhats_de(qhat: torch.Tensor) -> torch.Tensor:
    return torch.stack([qhat] * len(CUANTILES), dim=-1)


# Las cuatro pérdidas con la misma firma (pred, y, mascara), para las pruebas comunes de máscara y errores.
PERDIDAS: dict[str, Callable] = {
    "poisson": lambda pred, y, mascara=None: pe.nll_poisson(pred, y, mascara),
    "poisson_completa": lambda pred, y, mascara=None: pe.nll_poisson(pred, y, mascara, completa=True),
    "nb_media": lambda pred, y, mascara=None: pe.nll_binomial_negativa(pred, torch.full_like(pred, 4.0), y, mascara),
    "nb_dispersion": lambda pred, y, mascara=None: pe.nll_binomial_negativa(torch.full_like(pred, 4.0), pred, y, mascara),
    "pinball": lambda pred, y, mascara=None: pe.pinball(pred, y, 0.9, mascara),
    "pinball_multiple": lambda pred, y, mascara=None: pe.pinball_multiple(qhats_de(pred), y, CUANTILES, mascara),
}
TODAS = pytest.mark.parametrize("perdida", PERDIDAS.values(), ids=PERDIDAS.keys())


# ===================================================================================== máscara, formas y errores (comunes)

@TODAS
def test_mascara_da_lo_mismo_que_el_subconjunto(perdida):
    p, y, m = tensor([3.0, 5.0, 7.0, 9.0]), tensor([2.0, 8.0, 1.0, 9.0]), torch.tensor([True, False, True, False])
    esperado = perdida(p[[0, 2]], y[[0, 2]])
    assert perdida(p, y, m).item() == pytest.approx(esperado.item(), rel=1e-12)
    assert perdida(p, y, m).item() != pytest.approx(perdida(p, y).item())


@TODAS
def test_mascara_none_es_todo_observado_y_la_reduccion_es_la_media(perdida):
    p, y = tensor([3.0, 5.0, 7.0]), tensor([2.0, 8.0, 1.0])
    media = np.mean([perdida(p[[i]], y[[i]]).item() for i in range(3)])
    assert perdida(p, y).item() == pytest.approx(media, rel=1e-12)
    assert perdida(p, y, torch.ones(3, dtype=torch.bool)).item() == perdida(p, y).item()


@TODAS
@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_y_nan_enmascarado_no_contamina_perdida_ni_gradiente(perdida, dtype):
    p, y = tensor([3.0, 5.0, 7.0], dtype, grad=True), tensor([2.0, NAN, 1.0], dtype)
    valor = perdida(p, y, torch.tensor([True, False, True]))
    valor.backward()
    assert math.isfinite(valor.item()) and torch.isfinite(p.grad).all()
    assert p.grad[1].item() == 0 and (p.grad[[0, 2]] != 0).all()


@TODAS
@pytest.mark.parametrize("mala", [NAN, INF, -1.0, 0.0])
def test_prediccion_mala_enmascarada_no_contamina(perdida, mala):
    p = tensor([3.0, mala, 7.0], grad=True)
    m = torch.tensor([True, False, True])
    valor = perdida(p, tensor([2.0, 8.0, 1.0]), m)
    valor.backward()
    assert math.isfinite(valor.item()) and torch.isfinite(p.grad).all() and p.grad[1].item() == 0


@TODAS
@pytest.mark.parametrize("malo", [NAN, INF])
def test_no_finito_observado_es_error(perdida, malo):
    with pytest.raises(ValueError, match="finit"):
        perdida(tensor([3.0, 5.0]), tensor([2.0, malo]))
    with pytest.raises(ValueError, match="finit"):
        perdida(tensor([3.0, malo]), tensor([2.0, 1.0]))


@TODAS
def test_sin_observados_es_error(perdida):
    with pytest.raises(ValueError, match="observad"):
        perdida(tensor([3.0, 5.0]), tensor([2.0, 1.0]), torch.zeros(2, dtype=torch.bool))
    with pytest.raises(ValueError, match="observad"):
        perdida(tensor([]), tensor([]))


@TODAS
def test_formas_distintas_son_error_aunque_se_puedan_difundir(perdida):
    with pytest.raises(ValueError, match="forma"):
        perdida(tensor([3.0, 5.0]), tensor([[2.0], [1.0]]))  # (2,) con (2, 1) se difundiría a (2, 2)
    with pytest.raises(ValueError, match="forma"):
        perdida(tensor([3.0, 5.0]), tensor([2.0, 1.0]), torch.tensor([True]))


@TODAS
def test_mascara_no_booleana_es_error(perdida):
    with pytest.raises(ValueError, match="boolean"):
        perdida(tensor([3.0, 5.0]), tensor([2.0, 1.0]), torch.tensor([1, 0]))  # como índice elegiría otras filas


@TODAS
@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_escalar_con_el_tipo_de_la_prediccion_y_acepta_y_entero_y_2d(perdida, dtype):
    p, y = tensor([[3.0, 5.0], [7.0, 9.0]], dtype), torch.tensor([[2, 8], [1, 9]])
    valor = perdida(p, y)
    assert valor.shape == () and valor.dtype == dtype
    assert valor.item() == pytest.approx(perdida(p.flatten(), y.flatten()).item(), rel=1e-6)


@pytest.mark.parametrize("nombre", ["poisson", "poisson_completa", "nb_media", "nb_dispersion"])
@pytest.mark.parametrize("malo", [0.0, -1.0])
def test_parametro_no_positivo_observado_es_error(nombre, malo):
    with pytest.raises(ValueError, match="positiv"):
        PERDIDAS[nombre](tensor([3.0, malo]), tensor([2.0, 1.0]))


@pytest.mark.parametrize("nombre", ["poisson", "poisson_completa", "nb_media", "nb_dispersion"])
def test_conteo_negativo_observado_es_error(nombre):
    with pytest.raises(ValueError, match="negativ"):
        PERDIDAS[nombre](tensor([3.0, 5.0]), tensor([2.0, -1.0]))


@TODAS
def test_gradcheck_de_las_perdidas_con_y_sin_mascara(perdida):
    y = tensor([2.0, 8.0, 0.0, 9.0])
    assert gradcheck(lambda p: perdida(p, y), (tensor([3.0, 5.0, 7.0, 11.0], grad=True),))
    m = torch.tensor([True, False, True, True])
    assert gradcheck(lambda p: perdida(p, y, m), (tensor([3.0, 5.0, 7.0, 11.0], grad=True),))


# ================================================================================================================ Poisson

@pytest.mark.parametrize("lam, y", [(0.3, 0), (2.0, 3), (50.0, 60), (5000.0, 8000), (8000.0, 8000), (1e-6, 0), (8000.0, 0)])
@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_poisson_completa_es_menos_logpmf_de_scipy(lam, y, dtype):
    valor = pe.nll_poisson(tensor([lam], dtype), tensor([y], dtype), completa=True).item()
    lam_representado = tensor(lam, dtype).item()
    assert valor == pytest.approx(-poisson.logpmf(y, lam_representado), rel=1e-6 if dtype == torch.float32 else 1e-10)


def test_poisson_a_mano_y_la_constante_es_lgamma():
    # λ = 2, y = 3: 2 − 3·ln 2 = −0,07944; completa suma ln(3!) = ln 6
    incompleta = pe.nll_poisson(tensor([2.0]), tensor([3.0])).item()
    assert incompleta == pytest.approx(2 - 3 * math.log(2))
    assert pe.nll_poisson(tensor([2.0]), tensor([3.0]), completa=True).item() == pytest.approx(incompleta + math.log(6))


def test_poisson_gradiente_es_uno_menos_y_sobre_lambda_con_o_sin_constante():
    for completa in (False, True):
        lam = tensor([2.0], grad=True)
        pe.nll_poisson(lam, tensor([3.0]), completa=completa).backward()
        assert lam.grad.item() == pytest.approx(1 - 3 / 2)


def test_poisson_el_minimo_en_lambda_es_la_media_de_y():
    y = tensor([0.0, 3.0, 5.0, 12.0])  # media 5
    rejilla = np.round(np.arange(0.5, 12, 0.05), 2)
    valores = [pe.nll_poisson(torch.full_like(y, lam), y).item() for lam in rejilla]
    assert rejilla[int(np.argmin(valores))] == pytest.approx(5.0)
    lam = tensor(5.0, grad=True)
    pe.nll_poisson(lam.expand(4), y).backward()
    assert lam.grad.item() == pytest.approx(0, abs=1e-12)


def test_poisson_la_pmf_suma_uno():
    lam = 7.3
    total = sum(math.exp(-pe.nll_poisson(tensor([lam]), tensor([y]), completa=True).item()) for y in range(100))
    assert total == pytest.approx(1, abs=1e-12)


@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_poisson_extremos_sin_nan_ni_inf(dtype):
    lam = tensor([1e-6, 1e-6, 8000.0, 8000.0], dtype, grad=True)
    valor = pe.nll_poisson(lam, tensor([0.0, 8000.0, 0.0, 8000.0], dtype))
    valor.backward()
    assert math.isfinite(valor.item()) and torch.isfinite(lam.grad).all()


# ====================================================================================================== binomial negativa

@pytest.mark.parametrize("mu, y", [(0.5, 0), (2.0, 3), (50.0, 60), (100.0, 0), (5000.0, 8000), (8000.0, 8000)])
@pytest.mark.parametrize("k", [1e-3, 0.5, 1.0, 10.0, 300.0, 9_999.0, 10_001.0, 1e5])
def test_nb_es_menos_logpmf_de_scipy(mu, k, y):
    valor = pe.nll_binomial_negativa(tensor([mu]), tensor([k]), tensor([y])).item()
    assert valor == pytest.approx(-nbinom.logpmf(y, k, k / (k + mu)), rel=1e-7)


def test_nb_a_mano_geometrica():
    # k = 1, μ = 1: p = k/(k+μ) = 1/2 y P(Y = y) = (1/2)^(y+1); y = 2: 1/8. Con μ = 3: p = 1/4, P(Y = 2) = 1/4·(3/4)²
    assert pe.nll_binomial_negativa(tensor([1.0]), tensor([1.0]), tensor([2.0])).item() == pytest.approx(math.log(8))
    assert pe.nll_binomial_negativa(tensor([3.0]), tensor([1.0]), tensor([2.0])).item() == pytest.approx(-math.log(9 / 64))


@pytest.mark.parametrize("mu, k", [(6.0, 0.7), (6.0, 3.0), (20.0, 50.0), (6.0, 2e4)])
def test_nb_la_pmf_suma_uno_con_media_mu_y_varianza_mu_mas_mu2_sobre_k(mu, k):
    y = torch.arange(0, 600, dtype=torch.float64)
    pmf = np.exp([-pe.nll_binomial_negativa(tensor([mu]), tensor([k]), v.reshape(1)).item() for v in y])
    media = (pmf * y.numpy()).sum()
    assert pmf.sum() == pytest.approx(1, abs=1e-9)
    assert media == pytest.approx(mu, rel=1e-8)
    assert (pmf * (y.numpy() - media) ** 2).sum() == pytest.approx(mu + mu**2 / k, rel=1e-7)


@pytest.mark.parametrize("y, mu", [(0, 100.0), (8000, 5000.0), (8000, 8000.0), (60, 50.0)])
@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_nb_tiende_a_poisson_completa_cuando_k_crece(y, mu, dtype):
    mu_t, y_t = tensor([mu], dtype), tensor([y], dtype)
    lim = pe.nll_poisson(mu_t, y_t, completa=True).item()
    distancias = [abs(pe.nll_binomial_negativa(mu_t, tensor([k], dtype), y_t).item() - lim) for k in (1e3, 1e5, 1e7, 1e9)]
    # Primer orden en 1/k: NLL_BN − NLL_Poisson ≈ [y − (y − μ)²]/(2k); se suma el redondeo del valor devuelto
    redondeo = 2 * abs(lim) * torch.finfo(dtype).eps + 1e-9
    assert distancias == sorted(distancias, reverse=True)
    assert distancias[-1] <= 1.01 * abs(y - (y - mu) ** 2) / (2 * 1e9) + redondeo
    for k in (1e12, 1e15, 1e20, 1e30):  # lejos del dominio de la resta de lgamma
        assert pe.nll_binomial_negativa(mu_t, tensor([k], dtype), y_t).item() == pytest.approx(lim, rel=1e-6)


@pytest.mark.parametrize("mu, y", [(50.0, 60), (5000.0, 8000), (8000.0, 8000), (100.0, 0), (8000.0, 1)])
@pytest.mark.parametrize("k", [1e-6, 1e-3, 1.0, 1e3, 1e4, 1e5, 1e7, 1e9, 1e12])
@pytest.mark.parametrize("dtype, rel", [(torch.float32, 2e-7), (torch.float64, 1e-9)])
def test_nb_precision_contra_la_suma_exacta(mu, y, k, dtype, rel):
    k_representado = tensor(k, dtype).item()
    valor = pe.nll_binomial_negativa(tensor([mu], dtype), tensor([k], dtype), tensor([y], dtype)).item()
    assert valor == pytest.approx(nll_nb_por_suma(mu, k_representado, y), rel=rel, abs=1e-9)


@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
@pytest.mark.parametrize("k", [1e-30, 1e-6, 1.0, 1e4, 1e9, 1e30])
def test_nb_extremos_sin_nan_ni_inf(k, dtype):
    mu = tensor([1e-6, 1e-6, 8000.0, 8000.0], dtype, grad=True)
    disp = torch.full((4,), k, dtype=dtype, requires_grad=True)
    valor = pe.nll_binomial_negativa(mu, disp, tensor([0.0, 8000.0, 0.0, 8000.0], dtype))
    valor.backward()
    assert math.isfinite(valor.item()) and torch.isfinite(mu.grad).all() and torch.isfinite(disp.grad).all()


def test_nb_la_rama_de_stirling_no_usada_no_da_gradiente_nan():
    # sin `clamp`, 1/k³ es inf con k = 1e-120 y la rama no usada de `where` daría 0·inf = NaN
    mu, disp = tensor([50.0], grad=True), tensor([1e-120], grad=True)
    pe.nll_binomial_negativa(mu, disp, tensor([60.0])).backward()
    assert torch.isfinite(mu.grad).all() and torch.isfinite(disp.grad).all()


def test_nb_gradiente_en_la_media_es_el_cerrado():
    # ∂NLL/∂μ = (k + y)/(k + μ) − y/μ: μ = 4, k = 2, y = 7 → 9/6 − 7/4 = −0,25
    mu = tensor([4.0], grad=True)
    pe.nll_binomial_negativa(mu, tensor([2.0]), tensor([7.0])).backward()
    assert mu.grad.item() == pytest.approx(-0.25)


@pytest.mark.parametrize("k", [1e2, 9.9e3, 1.01e4, 1e6, 1e8])
def test_nb_gradiente_en_la_dispersion_sigue_exacto_con_k_grande(k):
    # ∂NLL/∂k = log1p(μ/k) − (k+y)·μ/(k(k+μ)) + y/k − Σ_{j<y} 1/(k+j); exacto agrupando la suma con fsum
    mu, y = 5000.0, 8000
    terminos = [math.log1p(mu / k), -(k + y) * mu / (k * (k + mu)), *(j / (k * (k + j)) for j in range(y))]
    disp = tensor([k], grad=True)
    pe.nll_binomial_negativa(tensor([mu]), disp, tensor([y])).backward()
    assert disp.grad.item() == pytest.approx(math.fsum(terminos), rel=1e-5)


def derivada_exacta_en_k(mu: float, k: float, y: int) -> float:
    """∂NLL/∂k = −[ψ(y+k) − ψ(k) + log(k/(k+μ)) + 1 − (y+k)/(k+μ)] con 50 cifras, independiente del código."""
    with mpmath.workdps(50):
        mu, k = mpmath.mpf(mu), mpmath.mpf(k)
        return float(-(mpmath.digamma(y + k) - mpmath.digamma(k) + mpmath.log(k / (k + mu)) + 1 - (y + k) / (k + mu)))


@pytest.mark.parametrize("y, mu", [(0, 50.0), (1, 1.0), (60, 50.0), (2500, 2500.0), (8000, 5000.0)])
@pytest.mark.parametrize("hacia", [0.0, None, INF], ids=["vecino_menor", "umbral_exacto", "vecino_mayor"])
@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_nb_gradiente_en_la_dispersion_en_el_umbral_y_sus_vecinos(y, mu, hacia, dtype):
    k = tensor([pe.UMBRAL_STIRLING], dtype)
    if hacia is not None:
        k = torch.nextafter(k, tensor([hacia], dtype))
    k.requires_grad_()
    pe.nll_binomial_negativa(tensor([mu], dtype), k, tensor([y], dtype)).backward()
    assert k.grad.item() == pytest.approx(derivada_exacta_en_k(mu, k.item(), y), rel=1e-6, abs=0)


def test_nb_gradcheck_conjunto_y_a_ambos_lados_del_umbral():
    y = tensor([7.0, 0.0, 80.0])
    for k in (0.5, 30.0):
        medias, dispersiones = tensor([4.0, 2.0, 90.0], grad=True), tensor([k] * 3, grad=True)
        assert gradcheck(lambda media, dispersion: pe.nll_binomial_negativa(media, dispersion, y), (medias, dispersiones))
    # Con k grande las diferencias finitas en k pierden precisión; se deriva respecto a log k
    for k in (9_000.0, 12_000.0, 1e6):
        grande = tensor([8000.0, 7000.0], grad=True)
        assert gradcheck(lambda m, u: pe.nll_binomial_negativa(m, u.exp(), tensor([8000.0, 7900.0])),
                         (grande, tensor([math.log(k)] * 2, grad=True)), eps=1e-4, atol=1e-3, rtol=1e-3)


def test_nb_continua_en_el_umbral_de_stirling():
    izquierda, derecha = (math.nextafter(pe.UMBRAL_STIRLING, s) for s in (0.0, INF))
    for y in (0.0, 1.0, 60.0, 8000.0):
        a, b = (pe.nll_binomial_negativa(tensor([5000.0]), tensor([k]), tensor([y])).item() for k in (izquierda, derecha))
        assert a == pytest.approx(b, rel=1e-9)


def test_nb_dispersion_de_otra_forma_es_error():
    with pytest.raises(ValueError, match="forma"):
        pe.nll_binomial_negativa(tensor([3.0, 5.0]), tensor([4.0]), tensor([2.0, 1.0]))


def test_nb_enmascara_tambien_la_dispersion():
    m = torch.tensor([True, False])
    valor = pe.nll_binomial_negativa(tensor([3.0, 5.0]), tensor([4.0, NAN]), tensor([2.0, 1.0]), m)
    assert valor.item() == pytest.approx(pe.nll_binomial_negativa(tensor([3.0]), tensor([4.0]), tensor([2.0])).item())


def test_nb_penaliza_menos_que_poisson_los_datos_sobredispersos():
    # y con varianza/media ≫ 1: la comparación válida usa la Poisson COMPLETA
    y = tensor([100.0, 300.0, 20.0, 400.0])
    mu = torch.full_like(y, 205.0)
    nb = pe.nll_binomial_negativa(mu, torch.full_like(y, 1.7), y)
    assert nb.item() < pe.nll_poisson(mu, y, completa=True).item()
    assert nb.item() > pe.nll_poisson(mu, y).item()  # sin la constante, la comparación engaña


# ================================================================================================================ pinball

def test_pinball_a_mano_y_asimetria():
    # q = 0,9: corto (y = 10, q̂ = 8): 0,9·2 = 1,8; pasado (y = 8, q̂ = 10): 0,1·2 = 0,2 → 9 veces
    assert pe.pinball(tensor([8.0]), tensor([10.0]), 0.9).item() == pytest.approx(1.8)
    assert pe.pinball(tensor([10.0]), tensor([8.0]), 0.9).item() == pytest.approx(0.2)
    assert pe.pinball(tensor([8.0, 10.0]), tensor([10.0, 8.0]), 0.9).item() == pytest.approx(1.0)


@pytest.mark.parametrize("q", CUANTILES)
def test_pinball_es_igual_a_la_de_evaluacion_numpy(q):
    rng = np.random.default_rng(SEMILLA)
    y, qhat = rng.poisson(900, 500).astype(float), rng.normal(900, 60, 500)
    y[rng.random(500) < 0.1] = np.nan
    valor = pe.pinball(torch.from_numpy(qhat), torch.from_numpy(y), q, torch.from_numpy(~np.isnan(y))).item()
    assert valor == pytest.approx(ev.pinball(y, qhat, q), rel=1e-12)


def test_pinball_mediana_es_medio_mae_y_pronostico_perfecto_es_cero():
    y, qhat = tensor([1.0, 5.0, 9.0]), tensor([2.0, 5.0, 4.0])  # MAE = (1 + 0 + 5)/3 = 2
    assert pe.pinball(qhat, y, 0.5).item() == pytest.approx(1.0)
    assert pe.pinball(y, y, 0.9).item() == 0


@pytest.mark.parametrize("q, esperado", [(0.5, 50), (0.75, 75), (0.9, 90), (0.95, 95)])
def test_pinball_su_minimo_es_el_cuantil_empirico(q, esperado):
    y = torch.arange(1, 101, dtype=torch.float64)  # 1..100: el mínimo es el intervalo [100q, 100q + 1]
    valores = [pe.pinball(torch.full_like(y, c), y, q).item() for c in range(1, 101)]
    assert min(valores) == pytest.approx(valores[esperado - 1])
    assert int(np.argmin(np.round(valores, 9))) + 1 in (esperado, esperado + 1)


@pytest.mark.parametrize("q", CUANTILES)
@pytest.mark.parametrize("qhat, y", [(8.0, 10.0), (10.0, 8.0)])
def test_pinball_signo_del_gradiente_y_diferencias_finitas(q, qhat, y):
    # corto (y > q̂): ∂/∂q̂ = −q (subir q̂ baja la pérdida); pasado: ∂/∂q̂ = 1 − q
    pred = tensor([qhat], grad=True)
    pe.pinball(pred, tensor([y]), q).backward()
    paso = 1e-6
    arriba, abajo = (pe.pinball(tensor([qhat + delta]), tensor([y]), q).item() for delta in (paso, -paso))
    numerico = (arriba - abajo) / (2 * paso)
    assert pred.grad.item() == pytest.approx(-q if y > qhat else 1 - q)
    assert pred.grad.item() == pytest.approx(numerico, abs=1e-6)


@pytest.mark.parametrize("q", CUANTILES)
def test_pinball_en_el_quiebre_da_un_subgradiente_valido(q):
    pred = tensor([5.0], grad=True)
    pe.pinball(pred, tensor([5.0]), q).backward()
    assert -q <= pred.grad.item() <= 1 - q


@pytest.mark.parametrize("q", [0.0, 1.0, -0.1, 1.1, NAN])
def test_pinball_q_fuera_de_rango_es_error(q):
    with pytest.raises(ValueError, match="q debe"):
        pe.pinball(tensor([1.0]), tensor([1.0]), q)
    with pytest.raises(ValueError, match="q debe"):
        pe.pinball_multiple(tensor([[1.0]]), tensor([1.0]), [q])


@pytest.mark.parametrize("q", CUANTILES)
def test_pinball_es_la_nll_de_la_laplace_asimetrica(q):
    # f(y) = q(1 − q)·exp(−ρ_q(y − q̂)) (σ = 1) integra 1 y deja probabilidad q por debajo de q̂
    def densidad(y: float) -> float:
        return q * (1 - q) * math.exp(-pe.pinball(tensor([3.0]), tensor([y]), q).item())

    abajo, arriba = quad(densidad, 3 - 500, 3, limit=300)[0], quad(densidad, 3, 3 + 500, limit=300)[0]
    assert abajo == pytest.approx(q, abs=1e-6) and abajo + arriba == pytest.approx(1, abs=1e-6)


# ======================================================================================================= pinball_multiple

def test_pinball_multiple_es_la_media_de_las_pinball():
    rng = np.random.default_rng(SEMILLA)
    qhats, y = torch.from_numpy(rng.normal(100, 9, (6, 5, 4))), torch.from_numpy(rng.poisson(100, (6, 5)).astype(float))
    m = torch.from_numpy(rng.random((6, 5)) < 0.7)
    esperado = np.mean([pe.pinball(qhats[..., i], y, q, m).item() for i, q in enumerate(CUANTILES)])
    assert pe.pinball_multiple(qhats, y, CUANTILES, m).item() == pytest.approx(esperado, rel=1e-12)


def test_pinball_multiple_a_mano():
    # y = 10, q̂ = (8, 12), q = (0.5, 0.9): 0,5·2 = 1 y 0,1·2 = 0,2 → media 0,6
    assert pe.pinball_multiple(tensor([[8.0, 12.0]]), tensor([10.0]), (0.5, 0.9)).item() == pytest.approx(0.6)


def test_pinball_multiple_de_un_cuantil_es_pinball():
    qhat, y = tensor([8.0, 10.0]), tensor([10.0, 8.0])
    assert pe.pinball_multiple(qhat[:, None], y, [0.9]).item() == pe.pinball(qhat, y, 0.9).item()


@pytest.mark.parametrize("qhats, cuantiles, mensaje", [
    ([[1.0, 2.0]], (0.5, 0.75, 0.9), "forma"),
    ([[1.0, 2.0]], (0.9, 0.5), "crecientes"),
    ([[1.0, 2.0]], (0.5, 0.5), "crecientes"),
    ([[]], (), "al menos un"),
    ([1.0, 2.0], (0.5, 0.9), "forma"),
])
def test_pinball_multiple_errores(qhats, cuantiles, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        pe.pinball_multiple(tensor(qhats), tensor([1.0]), cuantiles)


def test_pinball_multiple_gradcheck_por_todos_los_cuantiles():
    y = tensor([10.0, 20.0])
    qhats = tensor([[8.0, 9.0, 11.0, 12.0], [19.0, 21.0, 22.0, 25.0]], grad=True)
    assert gradcheck(lambda x: pe.pinball_multiple(x, y, CUANTILES), (qhats,))


def test_pinball_multiple_gradiente_por_cuantil_lleva_su_propio_peso():
    # todos cortos: ∂/∂q̂_i = −q_i / 4 (media de 4 cuantiles); un cuantil emparejado con otra columna lo rompe
    qhats = tensor([[1.0, 2.0, 3.0, 4.0]], grad=True)
    pe.pinball_multiple(qhats, tensor([10.0]), CUANTILES).backward()
    assert qhats.grad[0].tolist() == pytest.approx([-q / 4 for q in CUANTILES])


# ==================================================================================================== cuantiles_monotonos

def test_cuantiles_monotonos_a_mano():
    # softplus(0) = ln 2; softplus(ln(e − 1)) = 1
    q = pe.cuantiles_monotonos(tensor([10.0]), tensor([[0.0, math.log(math.e - 1)]]))
    assert q[0].tolist() == pytest.approx([10.0, 10 + math.log(2), 11 + math.log(2)])


@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
@pytest.mark.parametrize("escala", [1.0, 50.0, 1e4])
def test_cuantiles_monotonos_nunca_cruzan(dtype, escala):
    g = torch.Generator().manual_seed(SEMILLA)
    base = torch.randn(20_000, generator=g, dtype=dtype) * 8000
    q = pe.cuantiles_monotonos(base, torch.randn(20_000, 3, generator=g, dtype=dtype) * escala)
    assert (q.diff(dim=-1) >= 0).all() and torch.isfinite(q).all()


@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
def test_cuantiles_monotonos_con_incrementos_muy_negativos(dtype):
    base, inc = tensor([8000.0, 0.0], dtype, grad=True), torch.full((2, 3), -200.0, dtype=dtype, requires_grad=True)
    q = pe.cuantiles_monotonos(base, inc)
    q.sum().backward()
    assert (q.diff(dim=-1) >= 0).all() and torch.isfinite(base.grad).all() and torch.isfinite(inc.grad).all()
    assert base.grad.tolist() == [4.0, 4.0]


@pytest.mark.parametrize("forma", [(), (3,), (6, 30)])
def test_cuantiles_monotonos_forma_y_primer_cuantil_es_la_base(forma):
    base = torch.zeros(forma, dtype=torch.float64) + 7
    q = pe.cuantiles_monotonos(base, torch.zeros((*forma, 3), dtype=torch.float64))
    assert q.shape == (*forma, 4) and torch.equal(q[..., 0], base)


def test_cuantiles_monotonos_acumulan_sobre_el_anterior():
    # cada incremento mueve su cuantil y TODOS los siguientes
    base, inc = tensor([0.0]), tensor([[0.0, 0.0, 0.0]])
    movido = pe.cuantiles_monotonos(base, tensor([[5.0, 0.0, 0.0]])) - pe.cuantiles_monotonos(base, inc)
    delta = math.log1p(math.exp(5)) - math.log(2)
    assert movido[0].tolist() == pytest.approx([0, delta, delta, delta])


def test_cuantiles_monotonos_gradcheck():
    args = (tensor([10.0, -3.0], grad=True), tensor([[0.3, -2.0, 1.0], [-4.0, 0.0, 2.0]], grad=True))
    assert gradcheck(pe.cuantiles_monotonos, args)


@pytest.mark.parametrize("base, inc", [([1.0, 2.0], [[0.0]]), ([1.0], [0.0]), ([[1.0]], [[0.0]])])
def test_cuantiles_monotonos_formas_incompatibles_son_error(base, inc):
    with pytest.raises(ValueError, match="forma"):
        pe.cuantiles_monotonos(tensor(base), tensor(inc))


# ========================================================================================================== tasa_positiva

def test_tasa_positiva_a_mano():
    z = tensor([0.0, math.log(math.e - 1)])
    esperado = [math.log(2) + pe.EPSILON_TASA, 1 + pe.EPSILON_TASA]
    assert pe.tasa_positiva(z).tolist() == pytest.approx(esperado, rel=1e-12)
    assert pe.tasa_positiva(z, 500.0)[1].item() == pytest.approx(500 + pe.EPSILON_TASA, rel=1e-12)


@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
@pytest.mark.parametrize("z", [-1e30, -200.0, -20.0, 0.0, 200.0])
@pytest.mark.parametrize("escala", [1e-3, 1.0, 1000.0])
def test_tasa_positiva_nunca_es_cero_y_su_log_y_gradiente_son_finitos(z, escala, dtype):
    z_t = tensor([z], dtype, grad=True)
    tasa = pe.tasa_positiva(z_t, escala)
    tasa.log().sum().backward()
    assert tasa.item() >= pe.EPSILON_TASA * 0.999 and torch.isfinite(tasa.log()).all() and torch.isfinite(z_t.grad).all()


def test_tasa_positiva_escala_por_ruta_como_tensor():
    tasa = pe.tasa_positiva(torch.zeros(2, 3, dtype=torch.float64), tensor([[10.0], [1000.0]]))
    assert tasa.shape == (2, 3) and (tasa[1] / tasa[0]).tolist() == pytest.approx([100] * 3, rel=1e-5)


@pytest.mark.parametrize("escala", [0.0, -1.0, NAN, INF, torch.tensor([1.0, 0.0])])
def test_tasa_positiva_escala_invalida_es_error(escala):
    with pytest.raises(ValueError, match="escala"):
        pe.tasa_positiva(tensor([1.0, 2.0]), escala)


def test_tasa_positiva_escala_que_agranda_la_forma_es_error():
    with pytest.raises(ValueError, match="forma"):
        pe.tasa_positiva(tensor([1.0, 2.0]), tensor([[10.0], [20.0]]))  # (2,) × (2, 1) se difundiría a (2, 2)


def test_tasa_positiva_gradcheck_y_creciente():
    assert gradcheck(lambda z: pe.tasa_positiva(z, 37.0), (tensor([-3.0, 0.0, 2.5], grad=True),))
    assert (pe.tasa_positiva(torch.linspace(-12, 12, 100, dtype=torch.float64)).diff() > 0).all()


@pytest.mark.parametrize("dtype", [torch.float32, torch.float64])
@pytest.mark.parametrize("perdida", ["poisson", "nb_media"])
def test_cadena_red_tasa_perdida_gradiente_finito_con_z_extremo(perdida, dtype):
    z = tensor([-200.0, -10.0, 0.0, 200.0], dtype, grad=True)
    valor = PERDIDAS[perdida](pe.tasa_positiva(z, 1000.0), tensor([8000.0, 8000.0, 0.0, NAN], dtype),
                              torch.tensor([True, True, True, False]))
    valor.backward()
    assert math.isfinite(valor.item()) and torch.isfinite(z.grad).all() and z.grad[3].item() == 0


# =========================================================================================================== código limpio

def test_funciones_cortas_tipadas_y_con_docstring():
    funciones = [n for n in ast.walk(ast.parse(Path(pe.__file__).read_text(encoding="utf-8")))
                 if isinstance(n, ast.FunctionDef)]
    for f in funciones:
        assert f.end_lineno - f.lineno + 1 <= 40, f.name
        assert ast.get_docstring(f) and f.returns is not None, f.name
        assert all(a.annotation is not None for a in (*f.args.args, *f.args.kwonlyargs)), f.name
