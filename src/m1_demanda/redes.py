"""M1 — redes neuronales: MLP, GRU y LSTM globales con decodificador por horizonte (AN-3; spec de Andrés §3.3, R1–R12 y B1–B7).

Formulación (r = ruta, t = origen, h = 1..30; e = escala de la ventana; las entradas las arma `ventanas.py`):

    Contexto      c = Codificador(x)                                   x: (L, 4) → c: (unidades,)
    Decodificador z_h = Dec([c, embedding_r, (log e − m)/s, calendario_h, h/30])   → 5 números; la MISMA red para todo h
    Media         μ_h = e·softplus(z_h[0]) + EPSILON_TASA                            [pasajeros/día]   `punto` = μ
    Cuantiles     (q̂_0.5, q̂_0.75, q̂_0.9, q̂_0.95) = e·cuantiles_monotonos(z_h[1], z_h[2..4])            nunca se cruzan
    Dispersión    k_r = softplus(θ_r) + EPSILON_TASA;   θ_r inicial = softplus⁻¹(k₀_r)   (B1: `ventanas.dispersion_inicial`)
    Pérdida       L = NLL(y; μ, k) + peso_cuantiles · pinball_multiple(q̂/e, y/e)   sobre los objetivos observados
    Época         se elige FUERA de `ajustar()`: mejor_epoca = argmin de la pérdida de validación (`curva_de_aprendizaje`)

`punto` es la MEDIA de la distribución de conteo y `q0.5` la mediana de la cabeza de cuantiles: no son el mismo número, y ninguna
restricción los ordena. Supuestos: días condicionalmente independientes dada la entrada; una k por ruta para todo h.

Puntos donde podría haber fuga y qué prueba los descarta (`test_redes_m1.py`, `test_fuga_m1.py`):
- `ajustar()` recibe la serie completa → lo primero es cortarla en `fin`; perturbación con origen = fin en las dos fases.
- Parada temprana dentro de `ajustar()` → no existe: recibe un número FIJO de épocas. El tramposo `RedQueValidaEnAjustar` la tiene y
  la perturbación lo detecta.
- Normalización o k₀ con datos de validación → salen de los ejemplos <= fin; prueba de caja blanca con lr ≈ 0.
- La curva podría mirar la prueba → corta en `fin_entrenamiento`; prueba que altera y trunca lo posterior.
- `pronosticar(o)` guarda la historia completa → `ejemplo_de_origen` corta en o; perturbación y truncado.
- Validación optimista: la época se elige con los mismos días con que `main` reporta la validación. Por eso la MASE de validación
  de las redes no es comparable con la de las referencias; la comparación válida es la de prueba (AN-5), que aquí no se toca.

Solo `main` lee y escribe archivos. Sin red. Ideas: DeepAR, Salinas et al. (2020) y MQ-RNN, Wen et al. (2017), TODO(cita).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import math
import time
from collections.abc import Sequence
from datetime import date
from numbers import Real
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml
from torch import Tensor, nn

from src.comun.config import apply_overrides, load_config
from src.comun.results import save_json
from src.comun.seeds import fijar_semillas, validar_entero
from src.comun.torch_utils import DEVICES_VALIDOS, activar_determinismo, resolver_device
from src.m1_demanda import evaluacion as ev
from src.m1_demanda import perdidas
from src.m1_demanda import ventanas as ve
from src.m1_demanda.referencia import nombre_cuantil

TIPOS = ("mlp", "gru", "lstm")
FAMILIAS = ("binomial_negativa", "poisson")
OPTIMIZADORES = ("adam", "sgd")
MOMENTO_SGD = 0.9  # R8
N_CUANTILES = len(ev.CUANTILES)  # contrato del núcleo §5.3
N_SALIDAS = 1 + N_CUANTILES  # z_μ, z_base y N_CUANTILES − 1 incrementos
CLAVES_ENTRADA = ("pasado", "calendario", "ruta", "escala")  # orden de los argumentos de RedDemanda.forward


# ================================================================================================= configuración

def _entero_desde(minimo: int):
    return lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= minimo


def _real(condicion):
    return lambda v: isinstance(v, Real) and not isinstance(v, bool) and math.isfinite(v) and condicion(v)


def _cuantiles_validos(v: object) -> bool:
    return (isinstance(v, list) and len(v) == N_CUANTILES and all(_real(lambda q: 0 < q < 1)(q) for q in v)
            and v == sorted(set(v)))


_POSITIVO, _NO_NEGATIVO = _real(lambda v: v > 0), _real(lambda v: v >= 0)
_ENTERO_POSITIVO, _ENTERO_NO_NEGATIVO = _entero_desde(1), _entero_desde(0)
_REGLAS = {  # clave de la config → (condición, texto del error)
    "modelo.tipo": (lambda v: v in TIPOS, f"uno de {TIPOS}"),
    **{f"modelo.{c}": (_ENTERO_POSITIVO, "un entero >= 1")
       for c in ("ventana", "capas", "unidades", "dim_embedding", "unidades_decodificador")},
    "modelo.k_inicial_maximo": (_POSITIVO, "un número > 0"),
    "perdida.familia": (lambda v: v in FAMILIAS, f"una de {FAMILIAS}"),
    "perdida.peso_cuantiles": (_NO_NEGATIVO, "un número >= 0"),
    "regularizacion.dropout": (_real(lambda v: 0 <= v < 1), "un número en [0, 1)"),
    "regularizacion.weight_decay": (_NO_NEGATIVO, "un número >= 0"),
    "entrenamiento.optimizador": (lambda v: v in OPTIMIZADORES, f"uno de {OPTIMIZADORES}"),
    "entrenamiento.lr": (_POSITIVO, "un número > 0"),
    "entrenamiento.tam_lote": (_ENTERO_POSITIVO, "un entero >= 1"),
    "entrenamiento.epocas": (lambda v: v is None or _ENTERO_POSITIVO(v), "null o un entero >= 1"),
    "entrenamiento.max_epocas": (_ENTERO_POSITIVO, "un entero >= 1"),
    "entrenamiento.paciencia": (_ENTERO_NO_NEGATIVO, "un entero >= 0"),
    "entrenamiento.recorte_gradiente": (_POSITIVO, "un número > 0"),
    "semillas.base_seed": (_ENTERO_NO_NEGATIVO, "un entero >= 0"),
    "semillas.n": (_ENTERO_POSITIVO, "un entero >= 1"),
    "device": (lambda v: v in DEVICES_VALIDOS, f"uno de {DEVICES_VALIDOS}"),
    "cuantiles": (_cuantiles_validos, f"{N_CUANTILES} números crecientes en (0, 1)"),
    "particion.horizonte": (lambda v: v == ve.HORIZONTE, f"{ve.HORIZONTE} (contrato del núcleo §5.3)"),
}


def validar_config(cfg: dict) -> None:
    """ValueError con la clave, lo esperado y lo recibido si falta un parámetro de las redes o no es válido."""
    for clave, (es_valido, esperado) in _REGLAS.items():
        valor = cfg
        for parte in clave.split("."):
            if not isinstance(valor, dict) or parte not in valor:
                raise ValueError(f"Falta la clave {clave} en la config: debe ser {esperado} (ver configs/m1/base.yaml)")
            valor = valor[parte]
        if not es_valido(valor):
            raise ValueError(f"{clave} debe ser {esperado} y es {valor!r}")


# ================================================================================================= módulos (R6)

class CodificadorMLP(nn.Module):
    """Aplana la ventana y aplica `capas` × [a = ReLU(W a + b) → Dropout]: (lote, L, 4) → (lote, unidades)."""

    def __init__(self, ventana: int, capas: int, unidades: int, dropout: float) -> None:
        super().__init__()
        tamanos = [ventana * ve.N_VARIABLES_PASADO] + [unidades] * capas
        bloques = [nn.Sequential(nn.Linear(a, b), nn.ReLU(), nn.Dropout(dropout)) for a, b in zip(tamanos, tamanos[1:])]
        self.red = nn.Sequential(nn.Flatten(), *bloques)

    def forward(self, pasado: Tensor) -> Tensor:
        return self.red(pasado)


class CodificadorRecurrente(nn.Module):
    """GRU o LSTM sobre los L días; c = último estado oculto h_t de la última capa: (lote, L, 4) → (lote, unidades).

    Ecuaciones en la convención de PyTorch (σ = sigmoide, ⊙ = producto elemento a elemento, h_0 = c_0 = 0):
        GRU    r_t = σ(W_ir x_t + b_ir + W_hr h_{t−1} + b_hr)                      reinicio
               z_t = σ(W_iz x_t + b_iz + W_hz h_{t−1} + b_hz)                      actualización
               n_t = tanh(W_in x_t + b_in + r_t ⊙ (W_hn h_{t−1} + b_hn))           candidato
               h_t = (1 − z_t) ⊙ n_t + z_t ⊙ h_{t−1}
        LSTM   i_t = σ(W_ii x_t + b_ii + W_hi h_{t−1} + b_hi)                      entrada
               f_t = σ(W_if x_t + b_if + W_hf h_{t−1} + b_hf)                      olvido
               g_t = tanh(W_ig x_t + b_ig + W_hg h_{t−1} + b_hg)                   candidato
               o_t = σ(W_io x_t + b_io + W_ho h_{t−1} + b_ho)                      salida
               c_t = f_t ⊙ c_{t−1} + i_t ⊙ g_t,     h_t = o_t ⊙ tanh(c_t)
    Cada compuerta lleva DOS sesgos (b_i• y b_h•). Con varias capas, la entrada de la capa l es h_t de la l − 1 con dropout (solo
    entre capas). Las pruebas recalculan ambas a mano contra `nn.GRU` y `nn.LSTM`. Referencias: TODO(cita).
    """

    def __init__(self, tipo: str, capas: int, unidades: int, dropout: float) -> None:
        super().__init__()
        celda = {"gru": nn.GRU, "lstm": nn.LSTM}[tipo]
        self.recurrente = celda(ve.N_VARIABLES_PASADO, unidades, num_layers=capas, batch_first=True,
                                dropout=dropout if capas > 1 else 0.0)

    def forward(self, pasado: Tensor) -> Tensor:
        estados, _ = self.recurrente(pasado)  # (lote, L, unidades): h_t de la última capa en cada día
        return estados[:, -1]


class Decodificador(nn.Module):
    """z_h = W₂·Dropout(ReLU(W₁ u_h + b₁)) + b₂, los MISMOS pesos para todo h: (lote, 30, entradas) → (lote, 30, 5)."""

    def __init__(self, entradas: int, unidades: int, dropout: float) -> None:
        super().__init__()
        self.oculta, self.activacion, self.dropout = nn.Linear(entradas, unidades), nn.ReLU(), nn.Dropout(dropout)
        self.salida = nn.Linear(unidades, N_SALIDAS)

    def forward(self, u: Tensor) -> Tensor:
        return self.salida(self.dropout(self.activacion(self.oculta(u))))


def softplus_inversa(k: Tensor) -> Tensor:
    """θ = log(e^k − 1) = k + log(1 − e^{−k}) = k + log(−expm1(−k)), de modo que softplus(θ) = k (B1).

    La segunda forma es estable: e^k desborda con k grande y e^k − 1 pierde cifras con k pequeña. ValueError si k <= 0 o no es finita.
    """
    if not (torch.isfinite(k) & (k > 0)).all():
        raise ValueError("k debe ser positiva y finita")
    return k + torch.log(-torch.expm1(-k))


def _tamano_decodificador(cfg_modelo: dict) -> int:
    """Entradas del decodificador: contexto + embedding + log-escala + calendario_h + h/30."""
    return cfg_modelo["unidades"] + cfg_modelo["dim_embedding"] + 1 + ve.N_VARIABLES_CALENDARIO + 1


def _crear_codificador(cfg_modelo: dict, dropout: float) -> nn.Module:
    """Lo único que cambia entre familias de red (R6)."""
    capas, unidades = cfg_modelo["capas"], cfg_modelo["unidades"]
    if cfg_modelo["tipo"] == "mlp":
        return CodificadorMLP(cfg_modelo["ventana"], capas, unidades, dropout)
    return CodificadorRecurrente(cfg_modelo["tipo"], capas, unidades, dropout)


class RedDemanda(nn.Module):
    """Codificador + embedding de ruta + decodificador + θ_ruta (ecuaciones en el docstring del módulo).

    k_inicial: un k₀ por ruta, en el orden de los índices de ruta; media y desviación de log(escala): de las ventanas de TRAIN.
    Se guardan en `state_dict` (buffers) pero no son parámetros entrenables.
    """

    def __init__(self, cfg_modelo: dict, dropout: float, k_inicial: Sequence[float], media_log_escala: float,
                 desviacion_log_escala: float) -> None:
        super().__init__()
        self.codificador = _crear_codificador(cfg_modelo, dropout)
        self.embedding = nn.Embedding(len(k_inicial), cfg_modelo["dim_embedding"])
        self.decodificador = Decodificador(_tamano_decodificador(cfg_modelo), cfg_modelo["unidades_decodificador"], dropout)
        self.theta_ruta = nn.Parameter(softplus_inversa(torch.tensor(list(k_inicial), dtype=torch.float64)).float())
        self.register_buffer("media_log_escala", torch.tensor(media_log_escala, dtype=torch.float32))
        self.register_buffer("desviacion_log_escala", torch.tensor(desviacion_log_escala, dtype=torch.float32))
        self.register_buffer("fraccion_h", torch.arange(1, ve.HORIZONTE + 1, dtype=torch.float32) / ve.HORIZONTE)

    def _entradas_decodificador(self, pasado: Tensor, calendario: Tensor, ruta: Tensor, escala: Tensor) -> Tensor:
        """u_h = [c, embedding_r, (log e − m)/s, calendario_h, h/30]: (lote, 30, entradas)."""
        log_escala = (torch.log(escala) - self.media_log_escala) / self.desviacion_log_escala
        fijo = torch.cat([self.codificador(pasado), self.embedding(ruta), log_escala[:, None]], dim=-1)
        por_h = fijo[:, None].expand(-1, ve.HORIZONTE, -1)  # lo que no depende de h se repite
        h = self.fraccion_h[None, :, None].expand(len(ruta), -1, 1)
        return torch.cat([por_h, calendario, h], dim=-1)

    def forward(self, pasado: Tensor, calendario: Tensor, ruta: Tensor, escala: Tensor) -> dict[str, Tensor]:
        """(lote, L, 4), (lote, 30, 13), (lote,), (lote,) → mu (lote, 30), k (lote,) y cuantiles (lote, 30, 4) en pasajeros."""
        z = self.decodificador(self._entradas_decodificador(pasado, calendario, ruta, escala))
        e = escala[:, None]
        cuantiles = e[..., None] * perdidas.cuantiles_monotonos(z[..., 1], z[..., 2:])
        return {"mu": perdidas.tasa_positiva(z[..., 0], e), "k": perdidas.tasa_positiva(self.theta_ruta[ruta]),
                "cuantiles": cuantiles}


# ================================================================================================= complejidad (§5.9 y §6)

def n_parametros(modelo: nn.Module) -> int:
    """Número de parámetros ENTRENABLES (incluye embedding y θ_ruta; con Poisson θ_ruta existe pero no se usa)."""
    return sum(p.numel() for p in modelo.parameters() if p.requires_grad)


def _parametros_codificador(cfg_modelo: dict) -> int:
    """Suma por capa (d entradas, u unidades): Linear (d + 1)·u; GRU 3·(u·d + u² + 2u); LSTM 4·(u·d + u² + 2u)."""
    capas, u = cfg_modelo["capas"], cfg_modelo["unidades"]
    if cfg_modelo["tipo"] == "mlp":
        d = cfg_modelo["ventana"] * ve.N_VARIABLES_PASADO
        return (d + 1) * u + (capas - 1) * (u + 1) * u
    d, compuertas = ve.N_VARIABLES_PASADO, {"gru": 3, "lstm": 4}[cfg_modelo["tipo"]]
    return compuertas * (u * d + u * u + 2 * u + (capas - 1) * (u * u + u * u + 2 * u))


def parametros_teoricos(cfg_modelo: dict, n_rutas: int) -> int:
    """Fórmula a mano del número de parámetros, para comprobar `n_parametros`:

        codificador + decodificador [(entradas + 1)·u_dec + (u_dec + 1)·5] + embedding [rutas·dim] + θ [rutas]

    Linear(d, u): (d + 1)·u. GRU(d, u): 3·(u·d + u² + 2u), donde 2u son los DOS vectores de sesgo de PyTorch (b_i y b_h) por
    compuerta; LSTM: 4·(u·d + u² + 2u). La segunda capa recurrente recibe d = u.
    """
    u_dec = cfg_modelo["unidades_decodificador"]
    decodificador = (_tamano_decodificador(cfg_modelo) + 1) * u_dec + (u_dec + 1) * N_SALIDAS
    return _parametros_codificador(cfg_modelo) + decodificador + n_rutas * cfg_modelo["dim_embedding"] + n_rutas


def _forma_con_lote(salida: Tensor | tuple) -> list:
    """Forma de la salida de una capa con la primera dimensión como "lote" (una celda recurrente devuelve una tupla)."""
    tensor = salida[0] if isinstance(salida, tuple) else salida
    return ["lote", *tensor.shape[1:]]


def _capas(modelo: RedDemanda, entradas: Sequence[Tensor]) -> list[dict]:
    """Una fila por capa hoja (nombre, tipo, forma de salida, parámetros), en el orden en que se ejecutan, más θ_ruta."""
    filas: list[dict] = []

    def anotar(nombre: str):
        return lambda m, _, salida: filas.append({"nombre": nombre, "tipo": type(m).__name__,
                                                  "forma_salida": _forma_con_lote(salida), "parametros": n_parametros(m)})

    hojas = [(n, m) for n, m in modelo.named_modules() if not list(m.children())]
    ganchos = [m.register_forward_hook(anotar(n)) for n, m in hojas]
    with torch.no_grad():
        modelo(*entradas)
    for gancho in ganchos:
        gancho.remove()
    theta = modelo.theta_ruta
    return [*filas, {"nombre": "theta_ruta", "tipo": "Parameter", "forma_salida": ["lote"], "parametros": theta.numel()}]


def arquitectura(modelo: RedDemanda, cfg: dict) -> dict:
    """Contenido de `arquitectura/<modelo>.json` (núcleo §5.9): capas, formas de entrada y salida, activaciones y parámetros."""
    ventana, tipo = cfg["modelo"]["ventana"], cfg["modelo"]["tipo"]
    formas = {"pasado": [ventana, ve.N_VARIABLES_PASADO], "calendario": [ve.HORIZONTE, ve.N_VARIABLES_CALENDARIO],
              "ruta": [], "escala": []}
    d = modelo.theta_ruta.device
    ejemplo = [torch.zeros(1, dtype=torch.long, device=d) if c == "ruta" else torch.ones(1, *formas[c], device=d)
               for c in CLAVES_ENTRADA]
    entrenando = modelo.training
    capas = _capas(modelo.eval(), ejemplo)
    modelo.train(entrenando)
    return {
        "nombre": f"red_{tipo}", "n_parametros": n_parametros(modelo), "n_rutas": modelo.theta_ruta.numel(),
        "capas": capas,
        "formas": {"entrada": {c: ["lote", *f] for c, f in formas.items()},
                   "salida": {"mu": ["lote", ve.HORIZONTE], "k": ["lote"],
                              "cuantiles": ["lote", ve.HORIZONTE, N_CUANTILES]}},
        "activaciones": {"codificador": "ReLU" if tipo == "mlp" else "tanh y sigmoide (internas de la celda)",
                         "decodificador": "ReLU", "salida": "softplus en μ, k e incrementos de cuantiles; base lineal"},
        "config_modelo": cfg["modelo"], "dropout": cfg["regularizacion"]["dropout"],
    }


# ================================================================================================= pérdida (R7)

def perdida_total(salida: dict[str, Tensor], y: Tensor, escala: Tensor, familia: str, cuantiles: Sequence[float],
                  peso_cuantiles: float) -> Tensor:
    """L = NLL(familia; μ, k, y) + peso_cuantiles · pinball_multiple(q̂/e, y/e), media sobre los objetivos observados.

    salida: `RedDemanda.forward`; y: (lote, 30) en pasajeros, NaN = enmascarado (no aporta pérdida ni gradiente); escala:
    (lote,). La NLL va en pasajeros (la pmf es de conteos) y la pinball en unidades de escala para que todas las rutas pesen
    igual. Poisson con log y! (`completa`) para poder comparar familias. k se expande a la forma de μ.
    ORDEN: `perdidas.pinball_multiple(qhats, y, …)`. ValueError si la familia es desconocida o no hay observados.
    """
    if familia not in FAMILIAS:
        raise ValueError(f"La familia debe ser una de {FAMILIAS} y es {familia!r}")
    observado, e = ~torch.isnan(y), escala[:, None]
    if familia == "poisson":
        nll = perdidas.nll_poisson(salida["mu"], y, observado, completa=True)
    else:
        nll = perdidas.nll_binomial_negativa(salida["mu"], salida["k"][:, None].expand_as(salida["mu"]), y, observado)
    pinball = perdidas.pinball_multiple(qhats=salida["cuantiles"] / e[..., None], y=y / e, cuantiles=cuantiles,
                                        mascara=observado)
    return nll + peso_cuantiles * pinball


def a_tensores(ejemplos: dict[str, np.ndarray], device: str | torch.device) -> dict[str, Tensor]:
    """Arreglos de `ventanas` → tensores en `device` (float32; ruta en int64). El origen no entra en la red y se descarta."""
    return {c: torch.as_tensor(v, dtype=torch.long if c == "ruta" else torch.float32, device=device)
            for c, v in ejemplos.items() if c != "origen"}


def _perdida_lote(red: RedDemanda, lote: dict[str, Tensor], cfg: dict) -> Tensor:
    """`perdida_total` de un lote, en el modo (train o eval) en que esté la red."""
    salida = red(*(lote[c] for c in CLAVES_ENTRADA))
    return perdida_total(salida, lote["y"], lote["escala"], cfg["perdida"]["familia"], cfg["cuantiles"],
                         cfg["perdida"]["peso_cuantiles"])


def perdida_de(red: RedDemanda, ejemplos: dict[str, Tensor], cfg: dict) -> Tensor:
    """Pérdida de todos los `ejemplos` de una vez con dropout apagado y sin gradiente. No consume números aleatorios (R10)."""
    red.eval()
    with torch.no_grad():
        return _perdida_lote(red, ejemplos, cfg)


# ================================================================================================= entrenamiento (R8, R10)

def _crear_optimizador(red: nn.Module, cfg: dict) -> torch.optim.Optimizer:
    """Adam o SGD con momento 0,9 (R8); weight_decay es L2 sumada al gradiente de todos los parámetros."""
    comunes = {"lr": cfg["entrenamiento"]["lr"], "weight_decay": cfg["regularizacion"]["weight_decay"]}
    if cfg["entrenamiento"]["optimizador"] == "adam":
        return torch.optim.Adam(red.parameters(), **comunes)
    return torch.optim.SGD(red.parameters(), momentum=MOMENTO_SGD, **comunes)


class Entrenador:
    """Red, optimizador y orden de los lotes. La comparten `RedM1.ajustar` y `curva_de_aprendizaje`, sin código duplicado."""

    def __init__(self, red: RedDemanda, ejemplos: dict[str, Tensor], cfg: dict, semilla: int) -> None:
        self.red, self.ejemplos, self.cfg = red, ejemplos, cfg
        self.optimizador = _crear_optimizador(red, cfg)
        self.generador = torch.Generator().manual_seed(semilla)  # solo baraja: el dropout usa el generador global

    def _paso(self, perdida: Tensor) -> None:
        """Gradiente, recorte por norma y actualización."""
        self.optimizador.zero_grad()
        perdida.backward()
        nn.utils.clip_grad_norm_(self.red.parameters(), self.cfg["entrenamiento"]["recorte_gradiente"])
        self.optimizador.step()

    def epoca(self) -> float:
        """Una pasada por los ejemplos barajados. Devuelve la pérdida media (con dropout) ponderada por objetivos observados."""
        self.red.train()
        suma, n_observados = 0.0, 0
        orden = torch.randperm(len(self.ejemplos["ruta"]), generator=self.generador)
        for indices in orden.to(self.ejemplos["ruta"].device).split(self.cfg["entrenamiento"]["tam_lote"]):
            lote = {c: t[indices] for c, t in self.ejemplos.items()}
            perdida = _perdida_lote(self.red, lote, self.cfg)
            self._paso(perdida)
            n = int((~torch.isnan(lote["y"])).sum())
            suma, n_observados = suma + perdida.item() * n, n_observados + n
        return suma / n_observados


def _estandarizacion(escala: np.ndarray) -> tuple[float, float]:
    """Media y desviación de log(escala) en las ventanas de TRAIN (única normalización ajustada, R2); desviación 0 → 1."""
    log_escala = np.log(escala)
    return float(log_escala.mean()), float(log_escala.std()) or 1.0


def _preparar_entrenador(cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame | ve.TablaCalendario, fin: date,
                         semilla: int) -> Entrenador:
    """Red nueva y ejemplos de train, todo con datos <= fin. Fija las semillas ANTES de crear los pesos (R10)."""
    device = resolver_device(cfg["device"])
    fijar_semillas(semilla)
    activar_determinismo(device)
    inicio, modelo = cfg["datos"]["inicio_entrenamiento"], cfg["modelo"]
    serie = serie[serie["fecha"] <= pd.Timestamp(fin)]  # nada posterior a fin pasa de aquí
    ejemplos = ve.construir_ejemplos(serie, calendario, modelo["ventana"], inicio, fin)
    k0 = ve.dispersion_por_ruta(serie, inicio, fin, modelo["k_inicial_maximo"])
    red = RedDemanda(modelo, cfg["regularizacion"]["dropout"], list(k0.values()), *_estandarizacion(ejemplos["escala"]))
    return Entrenador(red.to(device), a_tensores(ejemplos, device), cfg, semilla)


class RedM1:
    """Red que cumple `Pronosticador` (núcleo §5.3): `ajustar()` entrena `epocas` épocas con datos <= `fin`.

    Sin parada temprana aquí (R9). Mismo cfg, serie y semilla ⇒ mismo pronóstico bit a bit en CPU (R10). `perdida_train`
    guarda la pérdida de cada época. ValueError si la config, las épocas o la semilla no son válidas.
    """

    def __init__(self, cfg: dict, fin: date, epocas: int, semilla: int) -> None:
        validar_config(cfg)
        self.cfg = copy.deepcopy(cfg)
        self.nombre = f"red_{cfg['modelo']['tipo']}"
        self.epocas = validar_entero(epocas, "epocas", minimo=1)
        self.semilla = validar_entero(semilla, "semilla")
        self._fin = pd.Timestamp(fin).date()
        self.red: RedDemanda | None = None
        self.perdida_train: list[float] = []

    @property
    def fin(self) -> date:
        """Último día objetivo usado al entrenar (núcleo §5.3, regla 6). Solo lectura."""
        return self._fin

    def ajustar(self, serie: pd.DataFrame, calendario: pd.DataFrame) -> None:
        """Entrena desde cero con `serie[fecha <= fin]`. La historia completa se guarda solo para `pronosticar`.

        ValueError/KeyError si la serie o el calendario no cubren lo necesario; en ese caso el modelo queda sin ajustar.
        """
        self.red, self.perdida_train = None, []
        historia, tabla = ve.leer_serie(serie), ve.tabla_calendario(calendario)
        hasta_fin = historia[historia["fecha"] <= pd.Timestamp(self._fin)]  # todo lo AJUSTADO sale de aquí
        entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)
        self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]
        self._respaldo = ve.media_por_ruta(hasta_fin, self.cfg["datos"]["inicio_entrenamiento"], self._fin)  # B2
        self._historia, self._tabla = historia, tabla
        self.red = entrenador.red.eval()

    def _exigir_peticion_valida(self, origen: date, horizonte: int, cuantiles: Sequence[float]) -> None:
        """Errores de `pronosticar` que no dependen de los datos (los demás los da `ventanas.ejemplo_de_origen`)."""
        if self.red is None:
            raise RuntimeError(f"{self.nombre}: llama a ajustar() antes de pronosticar()")
        if not 1 <= horizonte <= ve.HORIZONTE:
            raise ValueError(f"horizonte debe estar en 1..{ve.HORIZONTE} y es {horizonte}")
        if list(cuantiles) != self.cfg["cuantiles"]:
            raise ValueError(f"Los cuantiles pedidos {list(cuantiles)} no son los entrenados {self.cfg['cuantiles']}")
        if pd.Timestamp(origen).date() < self._fin:
            raise ValueError(f"El origen {origen} es anterior a fin = {self._fin}: sus objetivos se usaron para entrenar")

    def _predecir(self, ejemplo: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
        """μ (rutas, 30) y cuantiles (rutas, 30, 4) en float64; cuantiles = max(0, q̂) (B7). Sin dropout ni gradiente.

        max(0, ·) y el paso de float32 a float64 son no decrecientes: no pueden cruzar cuantiles.
        """
        self.red.eval()
        tensores = a_tensores(ejemplo, self.red.theta_ruta.device)
        with torch.no_grad():
            salida = self.red(*(tensores[c] for c in CLAVES_ENTRADA))
        mu, cuantiles = (salida[c].cpu().double().numpy() for c in ("mu", "cuantiles"))
        return mu, np.maximum(0.0, cuantiles)

    def pronosticar(self, origen: date, horizonte: int, cuantiles: list[float]) -> pd.DataFrame:
        """Pronóstico de todas las rutas con datos <= `origen`: `ruta_id, fecha, h, punto (= μ), q…` en pasajeros/día.

        RuntimeError sin `ajustar()`. ValueError: horizonte fuera de 1..30, cuantiles distintos de los entrenados, origen < fin,
        sin ventana completa o posterior al último día de la serie, hueco de fecha o calendario que no cubre el horizonte.
        """
        self._exigir_peticion_valida(origen, horizonte, cuantiles)
        ejemplo = ve.ejemplo_de_origen(self._historia, self._tabla, self.cfg["modelo"]["ventana"],
                                       self.cfg["datos"]["inicio_entrenamiento"], origen, self._respaldo)
        mu, q = self._predecir(ejemplo)
        rutas = sorted(self._respaldo)  # mismo orden que los índices de ruta
        h = np.arange(1, horizonte + 1)
        fechas = [(pd.Timestamp(origen) + pd.Timedelta(days=int(d))).date() for d in h]
        columnas = {"ruta_id": np.repeat(rutas, horizonte), "fecha": fechas * len(rutas), "h": np.tile(h, len(rutas)),
                    "punto": mu[:, :horizonte].ravel()}
        columnas |= {nombre_cuantil(c): q[:, :horizonte, i].ravel() for i, c in enumerate(cuantiles)}
        return pd.DataFrame(columnas)

    def n_parametros(self) -> int:
        """Parámetros entrenables de la red ajustada. RuntimeError si no se ha ajustado."""
        if self.red is None:
            raise RuntimeError(f"{self.nombre}: llama a ajustar() antes de n_parametros()")
        return n_parametros(self.red)


def fabrica_red(cfg: dict, fin: date, epocas: int | None = None, semilla: int | None = None) -> RedM1:
    """`RedM1` nueva. `epocas` None → `entrenamiento.epocas`; `semilla` None → `semillas.base_seed`.

    ValueError si no hay épocas en ninguno de los dos: se obtienen de `curva_de_aprendizaje(...)["mejor_epoca"]`.
    """
    validar_config(cfg)
    epocas = cfg["entrenamiento"]["epocas"] if epocas is None else epocas
    if epocas is None:
        raise ValueError("Faltan las epocas: pásalas (mejor_epoca de curva_de_aprendizaje) o fija entrenamiento.epocas")
    return RedM1(cfg, fin, epocas, cfg["semillas"]["base_seed"] if semilla is None else semilla)


# ================================================================================================= curva (R9, B4)

class ParadaTemprana:
    """Mejor época = la de pérdida de validación ESTRICTAMENTE menor que todas las anteriores (un empate no mejora).

    Para tras max(paciencia, 1) épocas seguidas sin mejorar: con paciencia 0 o 1, en la primera.
    """

    def __init__(self, paciencia: int) -> None:
        self.limite = max(paciencia, 1)
        self.mejor, self.mejor_epoca, self.epoca = math.inf, 0, 0

    def registrar(self, perdida: float) -> bool:
        """Anota la pérdida de una época y dice si hay que parar. ValueError si no es finita."""
        if not math.isfinite(perdida):
            raise ValueError(f"La pérdida de validación no es finita ({perdida}) en la época {self.epoca + 1}: baja el lr")
        self.epoca += 1
        if perdida < self.mejor:
            self.mejor, self.mejor_epoca = perdida, self.epoca
        return self.epoca - self.mejor_epoca >= self.limite


def ejemplos_de_validacion(cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame | ve.TablaCalendario,
                           particion: ev.Particion) -> dict[str, np.ndarray]:
    """Orígenes DIARIOS de `fin_busqueda` al último de validación; entradas <= origen y objetivos <= `fin_entrenamiento` (R9)."""
    return ve.ejemplos_entre(serie, calendario, cfg["modelo"]["ventana"], particion.inicio_entrenamiento,
                             particion.fin_busqueda, particion.origenes_validacion[-1], particion.fin_entrenamiento)


def _exigir_una_particion(cfg: dict, particion: ev.Particion) -> None:
    """ValueError si la config y la partición no tienen el mismo `inicio_entrenamiento` (los demás cortes salen de la partición)."""
    if pd.Timestamp(cfg["datos"]["inicio_entrenamiento"]).date() != particion.inicio_entrenamiento:
        raise ValueError("datos.inicio_entrenamiento de la config no es el de la partición: usa construir_particion(cfg)")


def curva_de_aprendizaje(cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion,
                         semilla: int) -> dict:
    """Curvas de train y validación por época con `fin` = `fin_busqueda` (R9, B4); formato de `curvas/<modelo>.json`.

    `mejor_epoca` = argmin de `perdida_val` (con ella se reentrena); `epoca_parada` = última época corrida. `perdida_train` es
    la media DURANTE la época (con dropout y pesos cambiando) y `perdida_val` se mide al final de la época, sin dropout: no son
    directamente comparables. Nada posterior a `fin_entrenamiento` entra. ValueError si una pérdida no es finita.
    """
    comienzo = time.perf_counter()
    validar_config(cfg)
    _exigir_una_particion(cfg, particion)
    serie, tabla = ve.leer_serie(serie), ve.tabla_calendario(calendario)
    serie = serie[serie["fecha"] <= pd.Timestamp(particion.fin_entrenamiento)]  # la prueba no pasa de aquí
    entrenador = _preparar_entrenador(cfg, serie, tabla, particion.fin_busqueda, semilla)
    validacion = a_tensores(ejemplos_de_validacion(cfg, serie, tabla, particion), resolver_device(cfg["device"]))
    parada, perdida_train, perdida_val = ParadaTemprana(cfg["entrenamiento"]["paciencia"]), [], []
    for _ in range(cfg["entrenamiento"]["max_epocas"]):
        perdida_train.append(entrenador.epoca())
        perdida_val.append(perdida_de(entrenador.red, validacion, cfg).item())
        if parada.registrar(perdida_val[-1]):
            break
    return {"modelo": f"red_{cfg['modelo']['tipo']}", "semilla": semilla, "fin": str(particion.fin_busqueda),
            "perdida_train": perdida_train, "perdida_val": perdida_val, "mejor_epoca": parada.mejor_epoca,
            "epoca_parada": len(perdida_val), "paciencia": cfg["entrenamiento"]["paciencia"],
            "max_epocas": cfg["entrenamiento"]["max_epocas"], "n_train": len(entrenador.ejemplos["ruta"]),
            "n_val": len(validacion["ruta"]), "tiempo_s": time.perf_counter() - comienzo}


# ================================================================================================= main

def _totales(tabla: pd.DataFrame) -> dict:
    """{"TODAS": {métrica: valor}, "por_ruta": {ruta: …}} de la agrupación total de `evaluacion.metricas`."""
    total = tabla[tabla["agrupacion"] == ev.TOTAL]
    por_ruta = {r: dict(zip(g["metrica"], g["valor"])) for r, g in total.groupby("ruta_id", sort=False)}
    return {ev.TODAS: por_ruta.pop(ev.TODAS), "por_ruta": por_ruta}


def _sha256(ruta: str) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def _evaluar_en_validacion(red: RedM1, cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame,
                           particion: ev.Particion) -> dict:
    """Ajusta `red` y la mide en los 9 orígenes de VALIDACIÓN, con la escala de MASE hasta `fin_busqueda` (A2)."""
    pred = ev.evaluar_origen_rodante(red, serie, calendario, particion.origenes_validacion, particion.horizonte,
                                     cfg["cuantiles"], particion=particion)
    return _totales(ev.metricas(pred, serie, particion, fin_escala=particion.fin_busqueda,
                                tramos=cfg["horizontes"]["tramos"]))


def main(cfg: dict) -> int:
    """Curva (semilla base) → red nueva con `mejor_epoca` (o `entrenamiento.epocas`) → métricas de VALIDACIÓN.

    Escribe `curvas/`, `arquitectura/` y `validacion_<modelo>.json` en `salida.carpeta`. Nunca evalúa la prueba.
    """
    print(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True, explicit_start=True, explicit_end=True), end="")
    validar_config(cfg)
    serie, calendario = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
    particion, semilla = ev.construir_particion(cfg), cfg["semillas"]["base_seed"]
    curva = curva_de_aprendizaje(cfg, serie, calendario, particion, semilla)
    red = fabrica_red(cfg, particion.fin_busqueda, cfg["entrenamiento"]["epocas"] or curva["mejor_epoca"], semilla)
    comienzo = time.perf_counter()
    metricas = _evaluar_en_validacion(red, cfg, serie, calendario, particion)
    tiempos = {"curva_s": curva["tiempo_s"], "ajuste_y_evaluacion_s": time.perf_counter() - comienzo}
    resumen = {
        "modelo": red.nombre, "fase": "validación", "n_parametros": red.n_parametros(), "epocas": red.epocas,
        "mejor_epoca": curva["mejor_epoca"], "epoca_parada": curva["epoca_parada"], "semilla": semilla, "device": cfg["device"],
        "metricas": metricas, "tiempos": tiempos,
        "nota": "la época se eligió con estos mismos días de validación: las métricas son optimistas",
        "evidencia": {"particion_sha256": particion.huella(), "demanda_diaria_sha256": _sha256(cfg["datos"]["diaria"]),
                      "calendario_sha256": _sha256(cfg["datos"]["calendario"])},
        "config": cfg,
    }
    carpeta = Path(cfg["salida"]["carpeta"])
    save_json(carpeta / "curvas" / f"{red.nombre}.json", curva)
    save_json(carpeta / "arquitectura" / f"{red.nombre}.json", arquitectura(red.red, red.cfg))
    save_json(carpeta / f"validacion_{red.nombre}.json", resumen)
    print(pd.Series(metricas[ev.TODAS]).to_string())
    print(f"{red.nombre}: {resumen['n_parametros']} parámetros, {red.epocas} épocas (la curva paró en {curva['epoca_parada']}), "
          f"tiempo total: {sum(tiempos.values()):.1f} s")
    return 0


def _cli(argv: list[str] | None = None) -> int:
    """Línea de comandos: `--config` y `--set clave.subclave=valor` (repetible)."""
    ap = argparse.ArgumentParser(description="M1: redes neuronales, curva de aprendizaje y validación (AN-3)")
    ap.add_argument("--config", required=True)
    ap.add_argument("--set", dest="overrides", action="append", default=[], metavar="CLAVE.SUBCLAVE=VALOR")
    a = ap.parse_args(argv)
    return main(apply_overrides(load_config(a.config), a.overrides))


if __name__ == "__main__":
    raise SystemExit(_cli())
