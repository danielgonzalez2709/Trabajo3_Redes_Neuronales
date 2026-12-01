"""AN-8 (X11d): garantía de la demo de M1 — `demo.yaml` es la MLP ganadora, `demo_gru.yaml` la GRU, y TODO se puede cambiar con `--set`.

(1) Las configs resueltas son las de `red_*.yaml` (la GRU, salvo las claves declaradas) y lo fijo es lo oficial.
(2) Para CADA hiperparámetro de la lista de X11d, un `--set` en texto (como lo escribe el profe, por `apply_overrides`) con otro valor
    llega a lo que de verdad se usa al entrenar: se mira la red construida, el optimizador, la pérdida, las ventanas, el lote, el
    recorte, las épocas, la parada y la semilla (espías que solo observan; el entrenamiento es real, diminuto, con sintéticos).
(3) Una clave mal escrita o un valor inválido dan error con el nombre de la clave ANTES de entrenar.
(4) Mutaciones plantadas: si el recorrido ignora una clave, el caso de esa clave falla.
Nunca se lee `data/processed/m1/` ni se escribe fuera de carpetas temporales. Sin internet.
"""

from __future__ import annotations

import copy
import socket
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
import torch
import yaml
from test_experimento_m1 import REGRESION, INGENUO, referencias  # módulo de pruebas vecino (tests/ está en sys.path)
from test_ventanas_m1 import calendario_juguete

from src.comun.config import apply_overrides, cargar_yaml, load_config
from src.comun.results import load_json
from src.m1_demanda import experimento as ex
from src.m1_demanda import redes as rd

ROOT = Path(__file__).resolve().parents[1]
CARPETA = ROOT / "configs" / "m1"
DEMO_MLP, DEMO_GRU = CARPETA / "demo.yaml", CARPETA / "demo_gru.yaml"
RED_MLP, RED_GRU = CARPETA / "red_mlp.yaml", CARPETA / "red_secuencial.yaml"
EXPERIMENTO = load_config(CARPETA / "experimento.yaml")
BLOQUES_DE_RED = ("modelo", "perdida", "regularizacion", "entrenamiento")
BLOQUES_FIJOS = ("datos", "particion", "horizontes", "cuantiles", "hilos", "device")
CLAVES_DECLARADAS_GRU = {"entrenamiento.max_epocas"}  # el único cambio por tiempo (X11b)
# Red y entrenamiento diminutos para que cada caso tarde segundos; el `--set` bajo prueba va DESPUÉS y gana.
DIMINUTA = ("modelo.ventana=14", "modelo.capas=1", "modelo.unidades=8", "modelo.unidades_decodificador=8",
            "entrenamiento.tam_lote=512", "entrenamiento.max_epocas=2")
CUANTILES_PRUEBA = 4


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("las pruebas no usan internet")

    monkeypatch.setattr(socket.socket, "connect", prohibido)


@pytest.fixture(autouse=True)
def desde_la_raiz(monkeypatch):
    monkeypatch.chdir(ROOT)


# ================================================================================================= (1) configs

def aplanar(cfg: dict) -> dict:
    return ex._aplanar(cfg)


@pytest.mark.parametrize("demo, red", [(DEMO_MLP, RED_MLP), (DEMO_GRU, RED_GRU)], ids=["mlp", "gru"])
def test_la_demo_hereda_de_la_red_final_y_no_redefine_hiperparametros(demo, red):
    d, r = load_config(demo), load_config(red)
    assert yaml.safe_load(demo.read_text(encoding="utf-8"))["hereda"] == red.name
    diferencias = {c for c in aplanar({b: d[b] for b in BLOQUES_DE_RED}) | aplanar({b: r[b] for b in BLOQUES_DE_RED})
                   if aplanar({b: d[b] for b in BLOQUES_DE_RED}).get(c) != aplanar({b: r[b] for b in BLOQUES_DE_RED}).get(c)}
    assert diferencias == (CLAVES_DECLARADAS_GRU if demo == DEMO_GRU else set())


def test_la_demo_de_la_mlp_no_declara_ni_un_hiperparametro():
    """Ni una sola clave de los bloques de red en el YAML de la demo: todo viene de `red_mlp.yaml`."""
    crudo = yaml.safe_load(DEMO_MLP.read_text(encoding="utf-8"))
    assert not set(crudo) & set(BLOQUES_DE_RED)
    assert set(crudo) == {"hereda", "salida", "semillas", "experimento"}
    assert crudo["semillas"] == {"n": 1}


def test_la_demo_de_la_gru_solo_declara_max_epocas_como_cambio_de_red():
    crudo = yaml.safe_load(DEMO_GRU.read_text(encoding="utf-8"))
    assert not set(crudo) & {"modelo", "perdida", "regularizacion"}
    assert set(crudo["entrenamiento"]) == {"max_epocas"}
    assert crudo["semillas"] == {"n": 1}
    assert "no reproduce su resultado" in DEMO_GRU.read_text(encoding="utf-8")


@pytest.mark.parametrize("demo", [DEMO_MLP, DEMO_GRU], ids=["mlp", "gru"])
def test_lo_fijo_de_la_demo_es_lo_oficial(demo):
    d = load_config(demo)
    for bloque in BLOQUES_FIJOS:
        assert d[bloque] == EXPERIMENTO[bloque], bloque
    assert d["semillas"]["base_seed"] == EXPERIMENTO["semillas"]["base_seed"]


@pytest.mark.parametrize("demo", [DEMO_MLP, DEMO_GRU], ids=["mlp", "gru"])
def test_la_demo_escribe_solo_en_carpetas_demo_y_no_en_la_oficial(demo):
    d = load_config(demo)
    oficial = load_config(CARPETA / "base.yaml")["salida"]["carpeta"]
    assert d["salida"]["carpeta"] != oficial and d["salida"]["carpeta"] == "results/data/m1_demo/redes"
    assert d["experimento"]["carpeta"] != EXPERIMENTO["experimento"]["carpeta"]
    assert d["experimento"]["modelos"] != EXPERIMENTO["experimento"]["modelos"]
    assert d["experimento"]["redes"] is None and d["experimento"]["n_semillas"] is None
    for clave in ("carpeta", "modelos"):
        assert ex._es_carpeta_demo(d["experimento"][clave])
    ex.exigir_carpetas_demo(d)
    assert ex._es_carpeta_demo(d["salida"]["carpeta"])


@pytest.mark.parametrize("demo", [DEMO_MLP, DEMO_GRU], ids=["mlp", "gru"])
def test_la_demo_carga_y_valida(demo):
    cfg = load_config(demo)
    rd.validar_config(cfg)
    ex.validar_experimento(cfg)
    assert cfg["semillas"]["n"] == 1 and ex.numero_de_semillas(cfg) == 1


def test_las_dos_demos_comparten_el_bloque_experimento():
    assert load_config(DEMO_MLP)["experimento"] == load_config(DEMO_GRU)["experimento"]


# ================================================================================================= mesa diminuta (sintéticos)

@pytest.fixture(scope="module")
def serie() -> pd.DataFrame:
    s = pd.read_parquet(ROOT / "data" / "sintetico" / "m1" / "demanda_diaria.parquet")
    return s[(s["fecha"] >= date(2021, 1, 1)) & (s["fecha"] <= date(2023, 12, 31))].reset_index(drop=True)


@pytest.fixture(scope="module")
def mesa(tmp_path_factory, serie) -> Path:
    """Serie, calendario y referencias de juguete (las referencias son las del módulo vecino); NUNCA se modifica."""
    raiz = tmp_path_factory.mktemp("mesa_demo")
    serie.to_parquet(raiz / "serie.parquet", index=False)
    calendario = calendario_juguete()
    calendario.to_parquet(raiz / "calendario.parquet", index=False)
    referencias(raiz, serie, calendario)
    return raiz


def cfg_diminuta(mesa: Path, salida: Path, demo: Path, *overrides: str) -> dict:
    """La config de la demo apuntando a la mesa y con la red diminuta; los `overrides` (el `--set` bajo prueba) van al final."""
    return apply_overrides(load_config(demo), [
        *DIMINUTA, f"datos.diaria={mesa / 'serie.parquet'}", f"datos.calendario={mesa / 'calendario.parquet'}",
        f"experimento.referencias=[{mesa / f'pred_test_{INGENUO}.parquet'}, {mesa / f'pred_test_{REGRESION}.parquet'}]",
        f"experimento.presupuesto_referencias={mesa / 'presupuesto.json'}",
        f"experimento.carpeta={salida / 'res_demo'}", f"experimento.modelos={salida / 'mod_demo'}", *overrides])


# ================================================================================================= espías que solo observan

@dataclass
class Observado:
    """Lo que de verdad se usó al entrenar, recogido por espías (nada se sustituye: el entrenamiento es el real)."""

    optimizadores: list = field(default_factory=list)   # (clase, lr, weight_decay) de cada optimizador creado
    familias: list = field(default_factory=list)        # familia de cada llamada a `perdida_total`
    lotes: list = field(default_factory=list)           # tamaño de cada lote visto por la pérdida de entrenamiento
    ventanas: list = field(default_factory=list)        # longitud de la ventana de entrada de cada entrenador
    recortes: list = field(default_factory=list)        # `max_norm` de cada recorte de gradiente
    semillas: list = field(default_factory=list)        # semilla con la que se fijó cada entrenamiento
    curvas: list = field(default_factory=list)          # (épocas de la curva, época parada)
    redes: list = field(default_factory=list)           # las RedM1 finales
    paradas: list = field(default_factory=list)         # `limite` de cada ParadaTemprana
    resultado: dict = field(default_factory=dict)       # lo escrito en `semillas/`
    carpeta: str = ""                                   # carpeta de salida de la demo

    @property
    def red(self) -> rd.RedM1:
        return self.redes[0]


def instalar_espias(monkeypatch, observado: Observado) -> None:
    original_optimizador = rd._crear_optimizador
    original_perdida_total = rd.perdida_total
    original_lote = rd._perdida_lote
    original_fijar = rd.fijar_semillas
    original_clip = torch.nn.utils.clip_grad_norm_
    original_curva = rd.curva_de_aprendizaje
    original_fabrica = rd.fabrica_red
    original_entrenador = rd.Entrenador.__init__
    original_parada = rd.ParadaTemprana.__init__

    def optimizador(red, cfg):
        opt = original_optimizador(red, cfg)
        observado.optimizadores.append((type(opt).__name__, opt.param_groups[0]["lr"], opt.param_groups[0]["weight_decay"]))
        return opt

    def perdida_total(salida, y, escala, familia, cuantiles, peso_cuantiles):
        observado.familias.append(familia)
        return original_perdida_total(salida, y, escala, familia, cuantiles, peso_cuantiles)

    def lote(red, lote_, cfg):
        if red.training:
            observado.lotes.append(len(lote_["ruta"]))
        return original_lote(red, lote_, cfg)

    def fijar(semilla, *a, **k):
        observado.semillas.append(semilla)
        return original_fijar(semilla, *a, **k)

    def clip(parametros, max_norm, *a, **k):
        observado.recortes.append(max_norm)
        return original_clip(parametros, max_norm, *a, **k)

    def curva(*a, **k):
        res = original_curva(*a, **k)
        observado.curvas.append((len(res["perdida_val"]), res["epoca_parada"]))
        return res

    def fabrica(*a, **k):
        red = original_fabrica(*a, **k)
        observado.redes.append(red)
        return red

    def entrenador(self, red, ejemplos, cfg, semilla):
        observado.ventanas.append(ejemplos["pasado"].shape[1])
        original_entrenador(self, red, ejemplos, cfg, semilla)

    def parada(self, paciencia):
        original_parada(self, paciencia)
        observado.paradas.append(self.limite)

    monkeypatch.setattr(rd, "_crear_optimizador", optimizador)
    monkeypatch.setattr(rd, "perdida_total", perdida_total)
    monkeypatch.setattr(rd, "_perdida_lote", lote)
    monkeypatch.setattr(rd, "fijar_semillas", fijar)
    monkeypatch.setattr(torch.nn.utils, "clip_grad_norm_", clip)
    monkeypatch.setattr(rd, "curva_de_aprendizaje", curva)
    monkeypatch.setattr(rd, "fabrica_red", fabrica)
    monkeypatch.setattr(rd.Entrenador, "__init__", entrenador)
    monkeypatch.setattr(rd.ParadaTemprana, "__init__", parada)


def recorrer(cfg: dict, carpeta: Path, monkeypatch, *, ignorar: str | None = None, sin_mejora: bool = False,
             resumen: bool = False) -> Observado:
    """`experimento.main` de verdad con espías. `ignorar`: mutación plantada, el recorrido pierde esa clave (vuelve a su valor
    de antes del `--set`). `sin_mejora`: la pérdida de validación es constante, así la paciencia decide cuándo se para.
    `resumen`: si es False no se arma `summary.json` (las métricas de las referencias son casi la mitad del tiempo y no hay
    ninguna clave que dependa de ellas); la base y la GRU sí lo arman."""
    observado = Observado()
    if not resumen:
        monkeypatch.setattr(ex, "cerrar", lambda plan, serie: 0)
    instalar_espias(monkeypatch, observado)
    if sin_mejora:
        monkeypatch.setattr(rd, "perdida_de", lambda red, ejemplos, cfg_: torch.tensor(1.0))
    if ignorar is not None:
        antes, original = VALORES_ANTES[ignorar], ex.preparar

        def preparar_ignorando(c):
            return original(poner(c, ignorar, antes))

        monkeypatch.setattr(ex, "preparar", preparar_ignorando)
    assert ex.main(cfg) == 0
    observado.carpeta = cfg["experimento"]["carpeta"]
    carpeta_res = Path(observado.carpeta)
    observado.resultado = {p.name: load_json(p) for p in sorted((carpeta_res / "semillas").glob("red_*_seed*.json"))}
    return observado


def poner(cfg: dict, clave: str, valor) -> dict:
    nuevo = copy.deepcopy(cfg)
    *padres, hoja = clave.split(".")
    nodo = nuevo
    for p in padres:
        nodo = nodo[p]
    nodo[hoja] = valor
    return nuevo


def leer(cfg: dict, clave: str):
    for p in clave.split("."):
        cfg = cfg[p]
    return cfg


# ================================================================================================= (2) cada clave llega

def linear_del_codificador(red: rd.RedM1) -> list[torch.nn.Linear]:
    return [m for m in red.red.codificador.modules() if isinstance(m, torch.nn.Linear)]


def dropouts(red: rd.RedM1) -> set[float]:
    return {m.p for m in red.red.modules() if isinstance(m, torch.nn.Dropout)}


def n_rutas(red: rd.RedM1) -> int:
    return red.red.embedding.num_embeddings


def coincide_con_la_fórmula(o: Observado) -> bool:
    return o.red.n_parametros() == rd.parametros_teoricos(o.red.cfg["modelo"], n_rutas(o.red))


# clave → (valor del --set en texto, mirada a lo realmente usado: o -> valor observado, valor esperado)
CASOS: dict[str, tuple[str, object, object]] = {
    "modelo.tipo": ("gru", lambda o: type(o.red.red.codificador).__name__, "CodificadorRecurrente"),
    "modelo.ventana": ("10", lambda o: set(o.ventanas), {10}),
    "modelo.capas": ("2", lambda o: len(linear_del_codificador(o.red)), 2),
    "modelo.unidades": ("12", lambda o: linear_del_codificador(o.red)[-1].out_features, 12),
    "modelo.dim_embedding": ("5", lambda o: o.red.red.embedding.embedding_dim, 5),
    "modelo.unidades_decodificador": ("6", lambda o: o.red.red.decodificador.oculta.out_features, 6),
    "perdida.familia": ("poisson", lambda o: set(o.familias), {"poisson"}),
    "regularizacion.dropout": ("0.3", lambda o: dropouts(o.red), {0.3}),
    "regularizacion.weight_decay": ("0.01", lambda o: {w for _, _, w in o.optimizadores}, {0.01}),
    "entrenamiento.optimizador": ("adam", lambda o: {c for c, _, _ in o.optimizadores}, {"Adam"}),
    "entrenamiento.lr": ("0.05", lambda o: {lr for _, lr, _ in o.optimizadores}, {0.05}),
    "entrenamiento.tam_lote": ("100", lambda o: max(o.lotes), 100),
    "entrenamiento.epocas": ("3", lambda o: (o.red.epocas, len(o.red.perdida_train)), (3, 3)),
    "entrenamiento.max_epocas": ("3", lambda o: o.curvas[0][0], 3),
    "entrenamiento.paciencia": ("2", lambda o: (o.paradas[0], o.curvas[0][1]), (2, 3)),  # constante: mejor = época 1, para en 1 + 2
    "entrenamiento.recorte_gradiente": ("0.05", lambda o: set(o.recortes), {0.05}),
    "semillas.base_seed": ("7", lambda o: (o.semillas[0], o.redes[0].semilla, o.resultado["red_mlp_seed0.json"]["semilla"]),
                           (7, 7, 7)),
    "semillas.n": ("2", lambda o: (sorted(o.resultado), o.semillas), (["red_mlp_seed0.json", "red_mlp_seed1.json"], None)),
}
# Cada caso arranca de la demo con estos cambios más (los de la clave van después). La paciencia necesita más épocas posibles.
EXTRAS = {"entrenamiento.paciencia": ("entrenamiento.max_epocas=6",)}
SIN_MEJORA = {"entrenamiento.paciencia"}
CLAVES_X11D = ("modelo.tipo", "modelo.ventana", "modelo.capas", "modelo.unidades", "modelo.dim_embedding",
               "modelo.unidades_decodificador", "perdida.familia", "regularizacion.dropout", "regularizacion.weight_decay",
               "entrenamiento.optimizador", "entrenamiento.lr", "entrenamiento.tam_lote", "entrenamiento.epocas",
               "entrenamiento.max_epocas", "entrenamiento.paciencia", "entrenamiento.recorte_gradiente", "semillas.base_seed",
               "semillas.n")
# Valor de la clave en la demo diminuta ANTES del --set (con el que la mutación «ignora» la clave).
VALORES_ANTES: dict[str, object] = {}


def _cfg_del_caso(mesa, tmp_path, clave, valor) -> dict:
    return cfg_diminuta(mesa, tmp_path, DEMO_MLP, *EXTRAS.get(clave, ()), f"{clave}={valor}")


def _antes(mesa, tmp_path, clave):
    return leer(cfg_diminuta(mesa, tmp_path, DEMO_MLP, *EXTRAS.get(clave, ())), clave)


def comprobar(clave: str, o: Observado) -> None:
    """Lo observado al entrenar es lo que pidió el `--set` (AssertionError si no)."""
    _, mirar, esperado = CASOS[clave]
    visto = mirar(o)
    if clave == "semillas.n":
        assert visto[0] == esperado[0], f"{clave}: se escribieron {visto[0]}"
        assert o.semillas.count(2026) >= 1 and 2027 in o.semillas, f"{clave}: semillas efectivas {o.semillas}"
    else:
        assert visto == esperado, f"{clave}: se usó {visto!r} y se pidió {esperado!r}"
    if clave.startswith("modelo."):
        assert coincide_con_la_fórmula(o), f"{clave}: n_parametros no coincide con la fórmula de la red pedida"


def test_los_casos_cubren_exactamente_la_lista_de_x11d():
    assert set(CASOS) == set(CLAVES_X11D) and len(CLAVES_X11D) == 18


@pytest.fixture(scope="module")
def base_observada(mesa, tmp_path_factory) -> Observado:
    """La demo diminuta SIN `--set`: referencia para comprobar que cada mirada distingue el valor pedido del de la demo."""
    mp = pytest.MonkeyPatch()
    try:
        mp.chdir(ROOT)
        salida = tmp_path_factory.mktemp("base")
        return recorrer(cfg_diminuta(mesa, salida, DEMO_MLP), salida, mp, resumen=True)
    finally:
        mp.undo()


def test_la_base_observada_es_la_mlp_ganadora_diminuta(base_observada):
    assert base_observada.red.cfg["modelo"]["tipo"] == "mlp" and base_observada.red.cfg["entrenamiento"]["optimizador"] == "sgd"
    assert sorted(base_observada.resultado) == ["red_mlp_seed0.json"]
    resumen = load_json(Path(base_observada.carpeta) / "summary.json")
    assert resumen["oficial"] is False and resumen["n_semillas"] == 1 and "red_mlp" in resumen["modelos"]


@pytest.mark.parametrize("clave", CLAVES_X11D)
def test_un_set_de_cada_hiperparametro_llega_a_lo_que_se_entrena(clave, mesa, tmp_path, monkeypatch, base_observada):
    valor = CASOS[clave][0]
    cfg = _cfg_del_caso(mesa, tmp_path, clave, valor)
    assert leer(cfg, clave) == cargar_yaml(valor) != _antes(mesa, tmp_path, clave)
    observado = recorrer(cfg, tmp_path, monkeypatch, sin_mejora=clave in SIN_MEJORA)
    comprobar(clave, observado)


@pytest.mark.parametrize("clave", CLAVES_X11D)
def test_lo_observado_distingue_el_valor_pedido_del_de_la_demo(clave, mesa, tmp_path, monkeypatch, base_observada):
    """Control: la mirada de cada caso, aplicada a la demo sin `--set`, NO da lo pedido (si diera igual, no probaría nada)."""
    if clave in SIN_MEJORA:
        base = recorrer(cfg_diminuta(mesa, tmp_path, DEMO_MLP, *EXTRAS[clave]), tmp_path, monkeypatch, sin_mejora=True)
    else:
        base = base_observada
    with pytest.raises(AssertionError):
        comprobar(clave, base)


def test_la_gru_llega_a_la_red_con_su_demo(mesa, tmp_path, monkeypatch):
    """`demo_gru.yaml` entrena una GRU con la pérdida y el optimizador de `red_secuencial.yaml` (Poisson y Adam)."""
    o = recorrer(cfg_diminuta(mesa, tmp_path, DEMO_GRU), tmp_path, monkeypatch, resumen=True)
    assert type(o.red.red.codificador.recurrente).__name__ == "GRU"
    assert set(o.familias) == {"poisson"} and {c for c, _, _ in o.optimizadores} == {"Adam"}
    assert sorted(o.resultado) == ["red_gru_seed0.json"]


# ================================================================================================= (4) mutaciones plantadas

@pytest.mark.parametrize("clave", CLAVES_X11D)
def test_si_el_recorrido_ignora_una_clave_su_caso_falla(clave, mesa, tmp_path, monkeypatch):
    """Planto el error: el recorrido pierde la clave (vuelve al valor de la demo) y la comprobación de ESA clave debe fallar."""
    VALORES_ANTES[clave] = _antes(mesa, tmp_path, clave)
    cfg = _cfg_del_caso(mesa, tmp_path, clave, CASOS[clave][0])
    observado = recorrer(cfg, tmp_path, monkeypatch, ignorar=clave, sin_mejora=clave in SIN_MEJORA)
    with pytest.raises(AssertionError):
        comprobar(clave, observado)


# ================================================================================================= (3) errores claros

INVALIDOS = {
    "modelo.tipo": "xyz", "modelo.ventana": "0", "modelo.capas": "0", "modelo.unidades": "-1", "modelo.dim_embedding": "0",
    "modelo.unidades_decodificador": "0", "perdida.familia": "xyz", "regularizacion.dropout": "1.5",
    "regularizacion.weight_decay": "-1", "entrenamiento.optimizador": "rmsprop", "entrenamiento.lr": "0",
    "entrenamiento.tam_lote": "0", "entrenamiento.epocas": "0", "entrenamiento.max_epocas": "0",
    "entrenamiento.paciencia": "-1", "entrenamiento.recorte_gradiente": "0", "semillas.base_seed": "-1", "semillas.n": "0",
}


@pytest.fixture
def sin_entrenar(monkeypatch):
    """Espía: si se llega a entrenar la curva, la prueba falla."""
    llamadas = []

    def prohibido(*a, **k):
        llamadas.append(1)
        raise AssertionError("se llegó a entrenar con una config inválida")

    monkeypatch.setattr(rd, "curva_de_aprendizaje", prohibido)
    return llamadas


def test_los_invalidos_cubren_la_lista_de_x11d():
    assert set(INVALIDOS) == set(CLAVES_X11D)


@pytest.mark.parametrize("clave", CLAVES_X11D)
def test_un_valor_invalido_da_error_con_la_clave_antes_de_entrenar(clave, mesa, tmp_path, sin_entrenar):
    cfg = cfg_diminuta(mesa, tmp_path, DEMO_MLP, f"{clave}={INVALIDOS[clave]}")
    with pytest.raises(ValueError, match=clave.replace(".", r"\.")):
        ex.main(cfg)
    assert sin_entrenar == [] and not (tmp_path / "res_demo").exists() and not (tmp_path / "mod_demo").exists()


@pytest.mark.parametrize("clave", CLAVES_X11D)
def test_una_clave_mal_escrita_da_error_con_la_clave(clave, mesa, tmp_path):
    mala = clave + "x"  # `modelo.tipox`, `semillas.nx`, …
    with pytest.raises(ValueError, match=mala.replace(".", r"\.")) as error:
        cfg_diminuta(mesa, tmp_path, DEMO_MLP, f"{mala}=1")
    assert "inexistente" in str(error.value)


def test_un_bloque_no_se_reemplaza_por_un_valor(mesa, tmp_path):
    with pytest.raises(ValueError, match="bloque"):
        cfg_diminuta(mesa, tmp_path, DEMO_MLP, "modelo=gru")
