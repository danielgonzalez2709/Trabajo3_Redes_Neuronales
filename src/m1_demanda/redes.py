"""M1 — redes neuronales: MLP, GRU y LSTM globales con decodificador por horizonte (AN-3; spec de Andrés §3.3, R1–R12 y B1–B7).

Formulación (r = ruta, t = origen, h = 1..30; e = escala de la ventana; las entradas las arma `ventanas.py`):

    Contexto      c = Codificador(x)                                   x: (L, 4) → c: (unidades,)
    Decodificador z_h = Dec([c, embedding_r, (log e − m)/s, calendario_h, h/30])   → 5 números; la MISMA red para todo h
    Media         μ_h = e·softplus(z_h[0]) + EPSILON_TASA                            [pasajeros/día]   `punto` = μ
    Cuantiles     (q̂_0.5, q̂_0.75, q̂_0.9, q̂_0.95) = e·cuantiles_monotonos(z_h[1], z_h[2..4])            nunca se cruzan
    Dispersión    k_r = softplus(θ_r) + EPSILON_TASA;   θ_r inicial = softplus⁻¹(k₀_r), así que k_r inicial = k₀_r + EPSILON_TASA
                  (B1; k₀: `ventanas.dispersion_inicial`)
    Pérdida       L = NLL(y; μ, k) + peso_cuantiles · pinball_multiple(q̂/e, y/e)   sobre los objetivos observados
    Época         se elige FUERA de `ajustar()`: mejor_epoca = argmin de la pérdida de validación (`curva_de_aprendizaje`)

`punto` es la MEDIA de la distribución de conteo y `q0.5` la mediana de la cabeza de cuantiles: no son el mismo número, y ninguna
restricción los ordena. Supuestos: días condicionalmente independientes dada la entrada; una k por ruta para todo h.

Puntos donde podría haber fuga y qué prueba los descarta (`test_redes_m1.py`, `test_fuga_m1.py`):
- `ajustar()` recibe la serie completa → lo primero es cortarla en `fin`; perturbación con origen = fin en las dos fases.
- Parada temprana dentro de `ajustar()` → no existe: recibe un número FIJO de épocas. El tramposo `RedQueValidaEnAjustar` la
  tiene y la perturbación lo detecta.
- Normalización o k₀ con datos de validación → salen de los ejemplos <= fin; prueba de caja blanca con lr ≈ 0.
- La curva podría mirar la prueba → corta en `fin_entrenamiento`; prueba que altera y trunca lo posterior. Moviendo las fechas
  también se podría: la curva exige la partición de su config y `main`, además, la oficial (`particion_oficial`).
- `pronosticar(o)` guarda la historia completa → `ejemplo_de_origen` corta en o; perturbación y truncado.
- Validación optimista: la época se elige con los mismos días con que `main` reporta la validación. Por eso la MASE de validación
  de las redes no es comparable con la de las referencias; la comparación válida es la de prueba (AN-5), que aquí no se toca.

Reproducibilidad (R10): mismo cfg, misma serie y mismo `hilos` ⇒ resultado bit a bit en la misma máquina y versión
de torch. El número de hilos cambia el redondeo de las sumas y con él los pesos (y hasta la mejor época): por eso
lo fija `hilos_fijos`.

Solo `main` lee y escribe archivos. Sin red. Ideas: DeepAR, Salinas et al. (2020) y MQ-RNN, Wen et al. (2017), TODO(cita).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import fields
from datetime import date
from numbers import Real
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml
from torch import Tensor, nn

from src.comun.config import apply_overrides, load_config
from src.comun.results import save_json, to_jsonable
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
COMPUERTAS_GRU = 3  # r, z y n: bloques de pesos de la GRU de PyTorch
COMPUERTAS_LSTM = 4  # i, f, g y o
DESVIACION_MINIMA = 1e-6  # de log(escala): por debajo es redondeo (una escala constante da ~1e-15) y se usa 1
DESFASE_SEMILLA_LOTES = 1_000_000  # semilla de los lotes = semilla + esto: otro flujo que el global (pesos y dropout)
CONFIG_OFICIAL = Path(__file__).resolve().parents[2] / "configs" / "m1" / "evaluacion.yaml"  # la única partición de M1
CLAVES_ENTRADA = ("pasado", "calendario", "ruta", "escala")  # orden de los argumentos de RedDemanda.forward


# ================================================================================================= configuración

def _es_entero(v: object, minimo: int) -> bool:
    """True si v es un entero (no booleano) >= minimo."""
    return isinstance(v, int) and not isinstance(v, bool) and v >= minimo


def _es_entero_positivo(v: object) -> bool:
    """Entero >= 1."""
    return _es_entero(v, 1)


def _es_entero_no_negativo(v: object) -> bool:
    """Entero >= 0."""
    return _es_entero(v, 0)


def _es_nulo_o_entero_positivo(v: object) -> bool:
    """None (YAML null) o entero >= 1."""
    return v is None or _es_entero_positivo(v)


def _es_real(v: object) -> bool:
    """Número finito (no booleano)."""
    return isinstance(v, Real) and not isinstance(v, bool) and math.isfinite(v)


def _es_positivo(v: object) -> bool:
    """Número finito > 0."""
    return _es_real(v) and v > 0


def _es_no_negativo(v: object) -> bool:
    """Número finito >= 0."""
    return _es_real(v) and v >= 0


def _es_dropout(v: object) -> bool:
    """Número en [0, 1)."""
    return _es_real(v) and 0 <= v < 1


def _son_cuantiles(v: object) -> bool:
    """Lista de N_CUANTILES números estrictamente crecientes en (0, 1)."""
    return (isinstance(v, list) and len(v) == N_CUANTILES and all(_es_real(q) and 0 < q < 1 for q in v)
            and v == sorted(set(v)))


def _uno_de(opciones: tuple) -> Callable[[object], bool]:
    """Condición «v está en `opciones`»."""
    def pertenece(v: object) -> bool:
        """v es una de las opciones."""
        return v in opciones

    return pertenece


_REGLAS: dict[str, tuple[Callable[[object], bool], str]] = {  # clave de la config → (condición, texto del error)
    "modelo.tipo": (_uno_de(TIPOS), f"uno de {TIPOS}"),
    **{f"modelo.{c}": (_es_entero_positivo, "un entero >= 1")
       for c in ("ventana", "capas", "unidades", "dim_embedding", "unidades_decodificador")},
    "modelo.k_inicial_maximo": (_es_positivo, "un número > 0"),
    "perdida.familia": (_uno_de(FAMILIAS), f"una de {FAMILIAS}"),
    "perdida.peso_cuantiles": (_es_no_negativo, "un número >= 0"),
    "regularizacion.dropout": (_es_dropout, "un número en [0, 1)"),
    "regularizacion.weight_decay": (_es_no_negativo, "un número >= 0"),
    "entrenamiento.optimizador": (_uno_de(OPTIMIZADORES), f"uno de {OPTIMIZADORES}"),
    "entrenamiento.lr": (_es_positivo, "un número > 0"),
    "entrenamiento.tam_lote": (_es_entero_positivo, "un entero >= 1"),
    "entrenamiento.epocas": (_es_nulo_o_entero_positivo, "null o un entero >= 1"),
    "entrenamiento.max_epocas": (_es_entero_positivo, "un entero >= 1"),
    "entrenamiento.paciencia": (_es_entero_no_negativo, "un entero >= 0"),
    "entrenamiento.recorte_gradiente": (_es_positivo, "un número > 0"),
    "semillas.base_seed": (_es_entero_no_negativo, "un entero >= 0"),
    "semillas.n": (_es_entero_positivo, "un entero >= 1"),
    "device": (_uno_de(DEVICES_VALIDOS), f"uno de {DEVICES_VALIDOS}"),
    "hilos": (_es_entero_positivo, "un entero >= 1"),
    "cuantiles": (_son_cuantiles, f"{N_CUANTILES} números crecientes en (0, 1)"),
    "particion.horizonte": (_uno_de((ve.HORIZONTE,)), f"{ve.HORIZONTE} (contrato del núcleo §5.3)"),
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


@contextmanager
def hilos_fijos(cfg: dict) -> Iterator[None]:
    """ÚNICO sitio donde se fija `torch.set_num_threads(cfg["hilos"])`; al salir restaura el número anterior (R10).

    Envuelve toda pasada por la red de este módulo (épocas, pérdida de validación, pronóstico y arquitectura). Se puede
    anidar. El redondeo de las operaciones en paralelo depende del número de hilos
    (`alucinaciones/evidencias/AN-3/auditor_salida_5.txt`): sin fijarlo, el resultado dependería de cómo se lanzó el proceso.
    """
    anteriores = torch.get_num_threads()
    torch.set_num_threads(cfg["hilos"])
    try:
        yield
    finally:
        torch.set_num_threads(anteriores)


def entorno(cfg: dict) -> dict:
    """Lo que hay que igualar para reproducir bit a bit en la misma máquina: hilos y versión de torch."""
    return {"hilos": cfg["hilos"], "version_torch": str(torch.__version__)}


# ================================================================================================= partición

def _exigir_misma_particion(recibida: ev.Particion, esperada: ev.Particion, que_hacer: str) -> None:
    """ValueError con los campos en que difieren las dos particiones y `que_hacer` para arreglarlo."""
    diferencias = [f"{c.name} (esperado {getattr(esperada, c.name)}, recibido {getattr(recibida, c.name)})"
                   for c in fields(ev.Particion) if getattr(recibida, c.name) != getattr(esperada, c.name)]
    if diferencias:
        raise ValueError(f"La partición difiere en {'; '.join(diferencias)}. {que_hacer}")


SIN_FECHAS = f"AN-3 no admite --set de fechas, orígenes ni horizonte: usa los de configs/m1/{CONFIG_OFICIAL.name}"


def particion_oficial(cfg: dict) -> ev.Particion:
    """Partición de `cfg`, que debe ser la de `configs/m1/evaluacion.yaml`. ValueError si no, o si una fecha no es texto.

    Una fecha sin comillas en `--set` llega como `date` (YAML) y no se puede guardar en el JSON: se rechaza aquí, antes
    de entrenar.
    """
    try:
        json.dumps(to_jsonable(cfg), allow_nan=False)
        recibida = ev.construir_particion(cfg)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{error}. {SIN_FECHAS}") from error
    _exigir_misma_particion(recibida, ev.construir_particion(load_config(CONFIG_OFICIAL)), SIN_FECHAS)
    return recibida

# ================================================================================================= módulos (R6)

class CodificadorMLP(nn.Module):
    """Aplana la ventana y aplica `capas` × [a = ReLU(W a + b) → Dropout]: (lote, L, 4) → (lote, unidades)."""

    def __init__(self, ventana: int, capas: int, unidades: int, dropout: float) -> None:
        super().__init__()
        tamanos = [ventana * ve.N_VARIABLES_PASADO] + [unidades] * capas
        bloques = [nn.Sequential(nn.Linear(a, b), nn.ReLU(), nn.Dropout(dropout)) for a, b in zip(tamanos, tamanos[1:])]
        self.red = nn.Sequential(nn.Flatten(), *bloques)

    def forward(self, pasado: Tensor) -> Tensor:
        """Contexto c de cada ventana del lote."""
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
        """Contexto c = h_L de la última capa."""
        estados, _ = self.recurrente(pasado)  # (lote, L, unidades): h_t de la última capa en cada día
        return estados[:, -1]


class Decodificador(nn.Module):
    """z_h = W₂·Dropout(ReLU(W₁ u_h + b₁)) + b₂, los MISMOS pesos para todo h: (lote, 30, entradas) → (lote, 30, 5)."""

    def __init__(self, entradas: int, unidades: int, dropout: float) -> None:
        super().__init__()
        self.oculta, self.activacion, self.dropout = nn.Linear(entradas, unidades), nn.ReLU(), nn.Dropout(dropout)
        self.salida = nn.Linear(unidades, N_SALIDAS)

    def forward(self, u: Tensor) -> Tensor:
        """Las 5 salidas z_h de cada horizonte."""
        return self.salida(self.dropout(self.activacion(self.oculta(u))))


def softplus_inversa(k: Tensor) -> Tensor:
    """θ = log(e^k − 1) = k + log(1 − e^{−k}) = k + log(−expm1(−k)), de modo que softplus(θ) = k (B1).

    La última forma es estable: e^k desborda con k grande y e^k − 1 pierde cifras con k pequeña. ValueError si k <= 0
    o no es finita.
    """
    if not (torch.isfinite(k) & (k > 0)).all():
        raise ValueError(f"k debe ser positiva y finita y es {k.tolist()}: usa ventanas.dispersion_inicial y un "
                         "modelo.k_inicial_maximo > 0")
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
    d, compuertas = ve.N_VARIABLES_PASADO, {"gru": COMPUERTAS_GRU, "lstm": COMPUERTAS_LSTM}[cfg_modelo["tipo"]]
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

    def anotar(nombre: str) -> Callable[[nn.Module, tuple, Tensor | tuple], None]:
        """Gancho que agrega la fila de la capa `nombre` cuando se ejecuta."""
        def gancho(m: nn.Module, _: tuple, salida: Tensor | tuple) -> None:
            """Anota nombre, tipo, forma de salida y parámetros de la capa."""
            filas.append({"nombre": nombre, "tipo": type(m).__name__, "forma_salida": _forma_con_lote(salida),
                          "parametros": n_parametros(m)})

        return gancho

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
    with hilos_fijos(cfg):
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
    (lote,). La NLL va en pasajeros (la pmf es de conteos) y la pinball en unidades de escala para que las rutas sean
    comparables: en pasajeros, el error de cada OBSERVACIÓN pesa 1/e. No pesan igual: una ruta más variable respecto a
    su escala aporta más. Poisson con log y! (`completa`) para poder comparar familias. k se expande a la forma de μ.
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
    with hilos_fijos(cfg), torch.no_grad():
        return _perdida_lote(red, ejemplos, cfg)


# ================================================================================================= entrenamiento (R8, R10)

def _grupos_de_parametros(red: RedDemanda, weight_decay: float) -> list[dict]:
    """Dos grupos que cubren todos los parámetros: los pesos con `weight_decay` y θ_ruta sin él (B8).

    k = softplus(θ) mide el ruido de los datos, no es un peso de la red: L2 sobre θ la empujaría hacia softplus(0) = 0,69.
    """
    pesos = [p for p in red.parameters() if p is not red.theta_ruta]
    return [{"params": pesos, "weight_decay": weight_decay}, {"params": [red.theta_ruta], "weight_decay": 0.0}]


def _crear_optimizador(red: RedDemanda, cfg: dict) -> torch.optim.Optimizer:
    """Adam o SGD con momento 0,9 (R8); weight_decay es L2 sumada al gradiente de todos los parámetros menos θ_ruta (B8)."""
    grupos = _grupos_de_parametros(red, cfg["regularizacion"]["weight_decay"])
    if cfg["entrenamiento"]["optimizador"] == "adam":
        return torch.optim.Adam(grupos, lr=cfg["entrenamiento"]["lr"])
    return torch.optim.SGD(grupos, lr=cfg["entrenamiento"]["lr"], momentum=MOMENTO_SGD)


class Entrenador:
    """Red, optimizador y orden de los lotes (generador propio; los pesos y el dropout usan el global).

    La comparten `RedM1.ajustar` y `curva_de_aprendizaje`, sin código duplicado.
    """

    def __init__(self, red: RedDemanda, ejemplos: dict[str, Tensor], cfg: dict, semilla: int) -> None:
        self.red, self.ejemplos, self.cfg = red, ejemplos, cfg
        self.optimizador = _crear_optimizador(red, cfg)
        self.generador = torch.Generator().manual_seed(semilla + DESFASE_SEMILLA_LOTES)  # solo baraja los lotes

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
            with hilos_fijos(self.cfg):
                perdida = _perdida_lote(self.red, lote, self.cfg)
                self._paso(perdida)
            n = int((~torch.isnan(lote["y"])).sum())
            suma, n_observados = suma + perdida.item() * n, n_observados + n
        return suma / n_observados


def _estandarizacion(escala: np.ndarray) -> tuple[float, float]:
    """Media y desviación de log(escala) en las ventanas de TRAIN (única normalización ajustada, R2).

    Desviación < DESVIACION_MINIMA (escala constante salvo redondeo) → 1: la log-escala estandarizada queda en 0.
    """
    log_escala = np.log(escala)
    desviacion = float(log_escala.std())
    return float(log_escala.mean()), desviacion if desviacion >= DESVIACION_MINIMA else 1.0


def _preparar_entrenador(cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame | ve.TablaCalendario, fin: date,
                         semilla: int) -> Entrenador:
    """Red nueva y ejemplos de train, todo con datos <= fin. Fija las semillas ANTES de crear los pesos (R10).

    Quien la llama lo hace dentro de `hilos_fijos` (crear los pesos también queda con esos hilos).
    """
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

    Sin parada temprana aquí (R9). Mismo cfg (incluido `hilos`), serie y semilla ⇒ mismo pronóstico bit a bit en la misma
    máquina y versión de torch, en CPU (R10). `perdida_train` guarda la pérdida de cada época. ValueError si la config, las
    épocas o la semilla no son válidas.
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
        self._respaldo: dict[str, float] = {}  # media de train <= fin por ruta (B2)
        self._historia: pd.DataFrame | None = None  # serie completa; `pronosticar` la corta en el origen
        self._tabla: ve.TablaCalendario | None = None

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
        with hilos_fijos(self.cfg):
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
            raise ValueError(f"El origen {origen} es anterior a fin = {self._fin}: sus objetivos se usaron para entrenar. "
                             f"Usa un origen >= {self._fin} o entrena con un fin anterior")

    def _predecir(self, ejemplo: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
        """μ (rutas, 30) y cuantiles (rutas, 30, 4) en float64; cuantiles = max(0, q̂) (B7). Sin dropout ni gradiente.

        max(0, ·) y el paso de float32 a float64 son no decrecientes: no pueden cruzar cuantiles.
        """
        self.red.eval()
        tensores = a_tensores(ejemplo, self.red.theta_ruta.device)
        with hilos_fijos(self.cfg), torch.no_grad():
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

    def debe_parar_tras(self, perdida: float) -> bool:
        """Anota la pérdida de validación de la época que acaba de terminar y dice si hay que parar.

        ValueError si no es finita.
        """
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


def _entrenar_con_parada(entrenador: Entrenador, validacion: dict[str, Tensor],
                         cfg: dict) -> tuple[list[float], list[float], int]:
    """Épocas hasta `max_epocas` o hasta la parada temprana: pérdidas de train y de validación por época y mejor época."""
    parada, perdida_train, perdida_val = ParadaTemprana(cfg["entrenamiento"]["paciencia"]), [], []
    for _ in range(cfg["entrenamiento"]["max_epocas"]):
        perdida_train.append(entrenador.epoca())
        perdida_val.append(perdida_de(entrenador.red, validacion, cfg).item())
        if parada.debe_parar_tras(perdida_val[-1]):
            break
    return perdida_train, perdida_val, parada.mejor_epoca


def curva_de_aprendizaje(cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame, particion: ev.Particion,
                         semilla: int) -> dict:
    """Curvas de train y validación por época con `fin` = `fin_busqueda` (R9, B4); formato de `curvas/<modelo>.json`.

    `mejor_epoca` = argmin de `perdida_val` (con ella se reentrena); `epoca_parada` = última época corrida. `perdida_train` es
    la media DURANTE la época (con dropout y pesos cambiando) y `perdida_val` se mide al final de la época, sin dropout: no son
    directamente comparables. Nada posterior a `fin_entrenamiento` entra. ValueError si una pérdida no es
    finita o si `particion` no es la de `cfg`.
    """
    comienzo = time.perf_counter()
    validar_config(cfg)
    _exigir_misma_particion(particion, ev.construir_particion(cfg), "Usa construir_particion(cfg): hay una sola partición")
    serie, tabla = ve.leer_serie(serie), ve.tabla_calendario(calendario)
    serie = serie[serie["fecha"] <= pd.Timestamp(particion.fin_entrenamiento)]  # la prueba no pasa de aquí
    with hilos_fijos(cfg):
        entrenador = _preparar_entrenador(cfg, serie, tabla, particion.fin_busqueda, semilla)
        validacion = a_tensores(ejemplos_de_validacion(cfg, serie, tabla, particion), resolver_device(cfg["device"]))
        perdida_train, perdida_val, mejor_epoca = _entrenar_con_parada(entrenador, validacion, cfg)
    return {"modelo": f"red_{cfg['modelo']['tipo']}", "semilla": semilla, "fin": str(particion.fin_busqueda),
            "perdida_train": perdida_train, "perdida_val": perdida_val, "mejor_epoca": mejor_epoca,
            "epoca_parada": len(perdida_val), "paciencia": cfg["entrenamiento"]["paciencia"],
            "max_epocas": cfg["entrenamiento"]["max_epocas"], "n_train": len(entrenador.ejemplos["ruta"]),
            "n_val": len(validacion["ruta"]), **entorno(cfg), "tiempo_s": time.perf_counter() - comienzo}


# ================================================================================================= main

def _totales(tabla: pd.DataFrame) -> dict:
    """{"TODAS": {métrica: valor}, "por_ruta": {ruta: …}} de la agrupación total de `evaluacion.metricas`."""
    total = tabla[tabla["agrupacion"] == ev.TOTAL]
    por_ruta = {r: dict(zip(g["metrica"], g["valor"])) for r, g in total.groupby("ruta_id", sort=False)}
    return {ev.TODAS: por_ruta.pop(ev.TODAS), "por_ruta": por_ruta}


def sha256(ruta: str) -> str:
    """SHA-256 de un archivo de datos, para el bloque `evidencia` (núcleo §5.9); lo usan `main` y `hpo.py`."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def evaluar_en_validacion(red: RedM1, cfg: dict, serie: pd.DataFrame, calendario: pd.DataFrame,
                          particion: ev.Particion) -> dict:
    """Ajusta `red` y la mide en los 9 orígenes de VALIDACIÓN, con la escala de MASE hasta `fin_busqueda` (A2)."""
    pred = ev.evaluar_origen_rodante(red, serie, calendario, particion.origenes_validacion, particion.horizonte,
                                     cfg["cuantiles"], particion=particion)
    return _totales(ev.metricas(pred, serie, particion, fin_escala=particion.fin_busqueda,
                                tramos=cfg["horizontes"]["tramos"]))


def _escribir_todos(carpeta: Path, contenidos: dict[str, dict]) -> None:
    """Escribe los JSON {nombre: contenido} solo si TODOS se pueden convertir: nunca queda una salida a medias por eso."""
    for contenido in contenidos.values():
        json.dumps(to_jsonable(contenido), allow_nan=False)  # TypeError/ValueError antes de tocar el disco
    for nombre, contenido in contenidos.items():
        save_json(carpeta / nombre, contenido)


def main(cfg: dict) -> int:
    """Curva (semilla base) → red nueva con `mejor_epoca` (o `entrenamiento.epocas`) → métricas de VALIDACIÓN.

    Escribe `curvas/`, `arquitectura/` y `validacion_<modelo>.json` en `salida.carpeta`, al final y los tres juntos. Nunca evalúa
    la prueba y solo admite la partición oficial (ValueError antes de entrenar).
    """
    print(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True, explicit_start=True, explicit_end=True), end="")
    validar_config(cfg)
    particion, semilla = particion_oficial(cfg), cfg["semillas"]["base_seed"]
    serie, calendario = pd.read_parquet(cfg["datos"]["diaria"]), pd.read_parquet(cfg["datos"]["calendario"])
    curva = curva_de_aprendizaje(cfg, serie, calendario, particion, semilla)
    red = fabrica_red(cfg, particion.fin_busqueda, cfg["entrenamiento"]["epocas"] or curva["mejor_epoca"], semilla)
    comienzo = time.perf_counter()
    metricas = evaluar_en_validacion(red, cfg, serie, calendario, particion)
    tiempos = {"curva_s": curva["tiempo_s"], "ajuste_y_evaluacion_s": time.perf_counter() - comienzo}
    resumen = {
        "modelo": red.nombre, "fase": "validación", "n_parametros": red.n_parametros(), "epocas": red.epocas,
        "mejor_epoca": curva["mejor_epoca"], "epoca_parada": curva["epoca_parada"], "semilla": semilla, "device": cfg["device"],
        "metricas": metricas, "tiempos": tiempos,
        "nota": "la época se eligió con estos mismos días de validación: las métricas son optimistas",
        "evidencia": {"particion_sha256": particion.huella(), "demanda_diaria_sha256": sha256(cfg["datos"]["diaria"]),
                      "calendario_sha256": sha256(cfg["datos"]["calendario"]), **entorno(cfg)},
        "config": cfg,
    }
    _escribir_todos(Path(cfg["salida"]["carpeta"]), {f"curvas/{red.nombre}.json": curva,
                                                     f"arquitectura/{red.nombre}.json": arquitectura(red.red, red.cfg),
                                                     f"validacion_{red.nombre}.json": resumen})
    print(pd.Series(metricas[ev.TODAS]).to_string())
    print(f"{red.nombre}: {resumen['n_parametros']} parámetros, {red.epocas} épocas (la curva paró en {curva['epoca_parada']}), "
          f"tiempo total: {sum(tiempos.values()):.1f} s")
    return 0


def _cli(argv: list[str] | None = None) -> int:
    """Línea de comandos: `--config` y `--set clave.subclave=valor` (repetible)."""
    analizador = argparse.ArgumentParser(description="M1: redes neuronales, curva de aprendizaje y validación (AN-3)")
    analizador.add_argument("--config", required=True)
    analizador.add_argument("--set", dest="overrides", action="append", default=[], metavar="CLAVE.SUBCLAVE=VALOR")
    argumentos = analizador.parse_args(argv)
    return main(apply_overrides(load_config(argumentos.config), argumentos.overrides))


if __name__ == "__main__":
    raise SystemExit(_cli())
