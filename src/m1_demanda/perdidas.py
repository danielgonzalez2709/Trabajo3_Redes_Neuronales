"""M1 — pérdidas de conteo y cuantílicas de las redes (AN-2; spec de Andrés §3.2, D7).

Formulación (y = pasajeros observados en un día; media = promedio sobre los días observados):

    Poisson              NLL = λ − y·log λ + log y!                                           Var = λ
    Binomial negativa    NLL = −log [ Γ(y+k)/(Γ(k)·y!) · p^k · (1−p)^y ],  p = k/(k+μ)        Var = μ + μ²/k
    Pinball              ρ_q(e) = max(q·e, (q − 1)·e),  e = y − q̂
    Cuantiles sin cruce  q̂_1 = base;  q̂_{i+1} = q̂_i + softplus(incremento_i)
    Tasa positiva        λ = escala·softplus(z) + EPSILON_TASA

Supuestos: los días son condicionalmente independientes dada la predicción, así que la log-verosimilitud conjunta es una suma
y minimizar la media de la NLL es máxima verosimilitud. Las predicciones y la `y` van en PASAJEROS, sin normalizar.

Máscara: booleana, True = día observado; None = todo observado. Los días no observados (`sin_registro`) se QUITAN antes de
aplicar la fórmula. Multiplicar por cero después no serviría: 0·NaN = NaN, en la pérdida y en el gradiente.

Fuga: estas funciones no leen fechas ni archivos. El único riesgo es que un día enmascarado influya en el entrenamiento; lo
descartan las pruebas de máscara (misma pérdida que el subconjunto y gradiente exactamente 0 en lo enmascarado). Que los
objetivos sean de train lo garantizan la partición y el arnés (AN-1), no este módulo.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import torch
import torch.nn.functional as F
from torch import Tensor

EPSILON_TASA = 1e-6  # pasajeros/día: piso de la tasa para que log(tasa) nunca sea −inf
UMBRAL_STIRLING = 1e4  # dispersión desde la que lgamma(k+y) − lgamma(k) se calcula con la serie de Stirling


# ==================================================================================================== máscara y validaciones

def _exigir_misma_forma(forma: torch.Size, esperada: torch.Size, nombre: str) -> None:
    """ValueError si las formas difieren, aunque PyTorch pudiera difundirlas: (N,) con (N, 1) daría una matriz N×N."""
    if forma != esperada:
        raise ValueError(f"{nombre} tiene forma {tuple(forma)} y se esperaba {tuple(esperada)}")


def _mascara_valida(y: Tensor, mascara: Tensor | None) -> Tensor:
    """Máscara booleana con la forma de y (None = todo observado). ValueError si no lo es o si no hay días observados."""
    if mascara is None:
        mascara = torch.ones_like(y, dtype=torch.bool)
    if mascara.dtype != torch.bool:
        raise ValueError(f"La máscara debe ser booleana (True = observado) y es {mascara.dtype}")
    _exigir_misma_forma(mascara.shape, y.shape, "La máscara")
    if not mascara.any():
        raise ValueError("No hay ningún día observado: la media de la pérdida no está definida")
    return mascara


def _observados(nombre: str, valores: Tensor, mascara: Tensor) -> Tensor:
    """Valores de los días observados, sin los demás (su gradiente queda en 0). ValueError si alguno es NaN o infinito."""
    seleccion = valores[mascara]
    if not torch.isfinite(seleccion).all():
        raise ValueError(f"{nombre} tiene valores no finitos (NaN o infinito) en días observados")
    return seleccion


def _conteo_observado(y: Tensor, mascara: Tensor) -> Tensor:
    """Conteos observados en doble precisión. ValueError si alguno es negativo o no finito."""
    conteos = _observados("y", y, mascara).double()
    if (conteos < 0).any():
        raise ValueError("y es un conteo y tiene valores negativos en días observados")
    return conteos


def _parametro_positivo(nombre: str, valores: Tensor, mascara: Tensor) -> Tensor:
    """Parámetro observado (tasa, media o dispersión) en doble precisión. ValueError si alguno es <= 0 o no finito."""
    _exigir_misma_forma(valores.shape, mascara.shape, nombre)
    valores = _observados(nombre, valores, mascara)
    if (valores <= 0).any():
        raise ValueError(f"{nombre} debe ser positiva en los días observados; use tasa_positiva(z)")
    return valores.double()


def _exigir_cuantil(q: float) -> None:
    """ValueError si q no está en (0, 1)."""
    if not 0 < q < 1:
        raise ValueError(f"q debe estar en (0, 1) y es {q}")


# ======================================================================================================== pérdidas de conteo

def nll_poisson(tasa: Tensor, y: Tensor, mascara: Tensor | None = None, completa: bool = False) -> Tensor:
    """NLL = media de [λ − y·log λ], más lgamma(y + 1) si `completa` (nats por día).

    Derivación desde la pmf de Y ~ Poisson(λ):
        P(Y = y) = e^{−λ}·λ^y / y!   ⇒   −log P = λ − y·log λ + log y!,   con log y! = lgamma(y + 1).
    log y! no depende de λ: sin ella no cambian ni el gradiente (1 − y/λ) ni el mínimo (λ = media de y). Aun así el entrenamiento la incluye
    (`completa=True`, `redes.perdida_total`), y COMPARAR la Poisson con la binomial negativa exige `completa=True`: esta última siempre
    lleva su constante.

    tasa = λ > 0 e y >= 0, en pasajeros/día y con la misma forma. NaN: se ignora donde `mascara` es False (docstring del
    módulo). Se calcula en doble precisión y devuelve un escalar del tipo de `tasa`.
    ValueError: formas distintas, máscara no booleana, sin observados, o en un día observado NaN/infinito, tasa <= 0 o y < 0.
    Referencia: TODO(cita).
    """
    mascara = _mascara_valida(y, mascara)
    tasa_obs = _parametro_positivo("tasa", tasa, mascara)
    y_obs = _conteo_observado(y, mascara)
    nll = tasa_obs - y_obs * torch.log(tasa_obs)  # λ − y·log λ
    if completa:
        nll = nll + torch.lgamma(y_obs + 1)  # + log y!
    return nll.mean().to(tasa.dtype)


def _resto_stirling(x: Tensor) -> Tensor:
    """S(x) = 1/(12x) − 1/(360x³): primeros términos del resto de la serie de Stirling de lgamma. Referencia: TODO(cita)."""
    return 1 / (12 * x) - 1 / (360 * x**3)


def _log_cociente_gamma(y: Tensor, k: Tensor) -> Tensor:
    """G(y, k) = log[ Γ(k+y) / (Γ(k)·k^y) ], sin unidades; para y entero es Σ_{j<y} log(1 + j/k), así que G → 0 si k → ∞.

    - k < UMBRAL_STIRLING: lgamma(k+y) − lgamma(k) − y·log k.
    - k >= UMBRAL_STIRLING: esa resta cancela números enormes (k·log k) y pierde cifras al crecer k (error relativo de G
      en float64 con y = 60: 8e-12 en k = 1e4, 4e-7 en k = 1e6 y mayor que 1 en k = 1e9). Con Stirling,
      lgamma(x) = (x − ½)·log x − x + ½·log 2π + S(x), los términos grandes se cancelan a mano y queda
          G = (k + y − ½)·log1p(y/k) − y + S(k+y) − S(k).
    La rama no usada de `where` se evalúa igual, y un infinito en ella daría gradiente 0·inf = NaN: por eso Stirling recibe
    UMBRAL_STIRLING donde no se usa. Esa entrada segura se elige con la MISMA condición que el resultado, y no con
    `clamp(min=UMBRAL_STIRLING)`, cuya derivada en el empate k = UMBRAL_STIRLING es 0 y anulaba la de G.
    Supone y >= 0 y k > 0 finitos en float64 (lo valida quien llama); no recibe NaN.
    """
    directo = torch.lgamma(k + y) - torch.lgamma(k) - y * torch.log(k)
    usa_stirling = k >= UMBRAL_STIRLING
    k_grande = torch.where(usa_stirling, k, torch.full_like(k, UMBRAL_STIRLING))
    resto = _resto_stirling(k_grande + y) - _resto_stirling(k_grande)
    stirling = (k_grande + y - 0.5) * torch.log1p(y / k_grande) - y + resto
    return torch.where(usa_stirling, stirling, directo)


def nll_binomial_negativa(media: Tensor, dispersion: Tensor, y: Tensor, mascara: Tensor | None = None) -> Tensor:
    """NLL = media de [lgamma(y+1) − G(y, k) − y·log μ + (k + y)·log1p(μ/k)] (nats por día), siempre completa.

    Derivación: Y | Λ ~ Poisson(Λ) con Λ ~ Gamma(forma k, media μ) da, al integrar Λ, Y ~ BN(k, p) con p = k/(k + μ):
        P(Y = y) = Γ(y+k) / (Γ(k)·y!) · p^k · (1 − p)^y,    E[Y] = μ,    Var[Y] = E[Λ] + Var[Λ] = μ + μ²/k.
        −log P = lgamma(y+1) − lgamma(y+k) + lgamma(k) − k·log p − y·log(1 − p).
    Se sustituyen dos identidades de p = k/(k + μ):
        −log p = log1p(μ/k);
        −log(1 − p) = log1p(μ/k) − log μ + log k.
    Al agrupar el término y·log k con las gammas en G(y, k) = log[Γ(k+y)/(Γ(k)·k^y)] resulta la ecuación de arriba.
    Si k → ∞: G → 0 y (k + y)·log1p(μ/k) → μ, o sea la NLL Poisson COMPLETA. ∂/∂μ = (k + y)/(k + μ) − y/μ.

    media = μ > 0 e y >= 0 en pasajeros/día; dispersion = k > 0 (k pequeño = más varianza; mismas unidades que μ). Las tres con
    la misma forma: una k común o por ruta se expande antes (`k.expand_as(media)`). NaN: se ignora donde `mascara` es False.
    Se calcula en float64 y se devuelve en el tipo de `media`. Error relativo máximo MEDIDO (no es una cota demostrada) para y
    de 0 a 8000, μ de 0,3 a 8000 y k de 1e-6 a 1e12, contra alta precisión: 5,9e-8 con entradas float32 (el redondeo final) y
    1,4e-11 con float64 (y = 1, μ = 1, k ≈ 9438, poco antes de la rama de Stirling).
    Por qué no todo en float32: con μ = 50, y = 60 y k = 1e9, la variante −[lgamma(y+k) − lgamma(k) − lgamma(y+1)
    + k·(log k − log(k+μ)) + y·(log μ − log(k+μ))] da −850,7 en vez de 3,9068.
    ValueError: los de `nll_poisson`, aplicados también a `dispersion`. Referencia: TODO(cita).
    """
    mascara = _mascara_valida(y, mascara)
    mu = _parametro_positivo("media", media, mascara)
    k = _parametro_positivo("dispersion", dispersion, mascara)
    y_obs = _conteo_observado(y, mascara)
    log_pmf = (_log_cociente_gamma(y_obs, k) - torch.lgamma(y_obs + 1)
               + y_obs * torch.log(mu) - (k + y_obs) * torch.log1p(mu / k))
    return -log_pmf.mean().to(media.dtype)


# ====================================================================================================== pérdidas cuantílicas

def _pinball_por_dia(qhat: Tensor, y: Tensor, q: float) -> Tensor:
    """ρ_q(e) = max(q·e, (q − 1)·e) con e = y − q̂, sin reducir (pasajeros). ValueError si q no está en (0, 1)."""
    _exigir_cuantil(q)
    e = y - qhat  # e > 0: el pronóstico se quedó corto
    return torch.maximum(q * e, (q - 1) * e)


def pinball(qhat: Tensor, y: Tensor, q: float, mascara: Tensor | None = None) -> Tensor:
    """pinball_q = media de max(q·e, (q − 1)·e), con e = y − q̂ (pasajeros).

    Derivación: si Y sigue una Laplace asimétrica con localización q̂, escala σ > 0 y asimetría q,
        f(y) = q(1 − q)/σ · exp(−ρ_q((y − q̂)/σ)),    P(Y <= q̂) = q   (q̂ ES el cuantil q),
        −log f = log σ − log(q(1 − q)) + ρ_q(y − q̂)/σ.
    Con σ fija, los dos primeros términos no dependen de q̂: minimizar la NLL en q̂ es minimizar la pinball. Derivada respecto
    a q̂: −q si y > q̂ (quedarse corto) y 1 − q si y < q̂; con q = 0,9, quedarse corto pesa 9 veces más. En el quiebre y = q̂ no es
    derivable: PyTorch reparte el empate y da (1 − 2q)/2, que es un subgradiente válido (está en [−q, 1 − q]).

    qhat e y: pasajeros/día, misma forma. NaN: se ignora donde `mascara` es False. Devuelve un escalar del tipo de `qhat`.
    ValueError: q fuera de (0, 1), formas distintas, máscara no booleana, sin observados o NaN/infinito en un día observado.
    Misma fórmula que `evaluacion.pinball`. ORDEN: aquí (qhat, y); allí es (y, qhat). Intercambiarlos no da error: equivale a
    usar 1 − q. Ante la duda, pasa los argumentos por nombre. Referencia: TODO(cita).
    """
    mascara = _mascara_valida(y, mascara)
    _exigir_misma_forma(qhat.shape, y.shape, "qhat")
    qhat_obs = _observados("qhat", qhat, mascara)
    y_obs = _observados("y", y, mascara).to(qhat.dtype)
    return _pinball_por_dia(qhat_obs, y_obs, q).mean()


def pinball_multiple(qhats: Tensor, y: Tensor, cuantiles: Sequence[float], mascara: Tensor | None = None) -> Tensor:
    """L = (1/n) Σ_i pinball_{q_i}: MEDIA sobre los n cuantiles y sobre los días observados (pasajeros).

    Derivación: suma de las NLL de n Laplace asimétricas (una por cuantil, la misma σ fija; ver `pinball`), dividida entre n
    para que el valor no crezca con el número de cuantiles. No es la NLL de una sola distribución conjunta.

    qhats: forma (*forma de y, n), con `qhats[..., i]` = pronóstico del cuantil `cuantiles[i]`; pasajeros/día. NaN: se ignora
    todo el día donde `mascara` es False.
    ValueError: sin cuantiles, cuantiles no estrictamente crecientes o fuera de (0, 1), y los de `pinball`.
    Referencia: TODO(cita).
    """
    if not cuantiles:
        raise ValueError("Se necesita al menos un cuantil")
    if list(cuantiles) != sorted(set(cuantiles)):
        raise ValueError(f"Los cuantiles deben ser estrictamente crecientes y son {tuple(cuantiles)}")
    mascara = _mascara_valida(y, mascara)
    _exigir_misma_forma(qhats.shape, torch.Size((*y.shape, len(cuantiles))), "qhats")
    qhats_obs = _observados("qhats", qhats, mascara)  # (días observados, n)
    y_obs = _observados("y", y, mascara).to(qhats.dtype)
    por_cuantil = [_pinball_por_dia(qhats_obs[:, i], y_obs, q).mean() for i, q in enumerate(cuantiles)]
    return torch.stack(por_cuantil).mean()


# =========================================================================================== transformaciones de la salida

def cuantiles_monotonos(base: Tensor, incrementos: Tensor) -> Tensor:
    """q̂_1 = base;  q̂_{i+1} = q̂_i + softplus(incremento_i), con softplus(x) = log(1 + e^x) >= 0 (pasajeros/día).

    Derivación: un cuantil es no decreciente en q; como softplus >= 0, q̂_{i+1} >= q̂_i por construcción y no hay cruces. En
    coma flotante se conserva: si s >= 0, x + s redondeado es >= x. Además softplus puede hacerse 0 o perderse al sumarse a
    una base grande: entonces q̂_{i+1} = q̂_i, un empate, que es válido.

    base: forma (...), el cuantil más bajo (q0.5 en D7), sin restricción de signo. incrementos: forma (..., n − 1). Devuelve
    (..., n). NaN: se propaga (aquí no hay máscara; la aplica la pérdida). ValueError si las formas no casan.
    Referencia: TODO(cita).
    """
    if incrementos.ndim != base.ndim + 1 or incrementos.shape[:-1] != base.shape:
        raise ValueError(
            f"incrementos tiene forma {tuple(incrementos.shape)} y se esperaba {tuple(base.shape)} + (n − 1,)")
    cuantiles = [base]
    for incremento in incrementos.unbind(dim=-1):
        cuantiles.append(cuantiles[-1] + F.softplus(incremento))  # anterior + softplus
    return torch.stack(cuantiles, dim=-1)


def tasa_positiva(z: Tensor, escala: float | Tensor = 1.0) -> Tensor:
    """λ = escala·softplus(z) + EPSILON_TASA, con softplus(z) = log(1 + e^z) (pasajeros/día).

    Derivación: λ (o μ, o k) debe ser > 0 y z es cualquier real; softplus lleva los reales a (0, ∞), crece de forma lineal y
    no exponencial, y su derivada es la sigmoide σ(z) <= 1, así que dλ/dz = escala·σ(z) está acotada.
    DESVIACIÓN NUMÉRICA de la fórmula literal (escala·softplus(z)): en float32 softplus(−200) = 0
    exacto y log(0) = −inf; sumar EPSILON_TASA = 1e-6 pasajeros/día lo evita. Con z muy negativo el gradiente tiende a 0.

    z = salida de la red, sin unidades; escala > 0 en pasajeros/día: número o tensor difundible a la forma de z (p. ej. por
    ruta, calculado SOLO con train). NaN en z se propaga (la máscara la aplica la pérdida).
    ValueError: escala <= 0 o no finita, o que cambie la forma de z. Referencia: TODO(cita).
    """
    if isinstance(escala, Tensor):
        valida = bool((torch.isfinite(escala) & (escala > 0)).all())
    else:
        valida = math.isfinite(escala) and escala > 0
    if not valida:
        raise ValueError("La escala debe ser finita y positiva")
    tasa = escala * F.softplus(z) + EPSILON_TASA
    _exigir_misma_forma(tasa.shape, z.shape, "escala·softplus(z)")
    return tasa
