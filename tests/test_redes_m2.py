"""Pruebas de JO-5 (docs/spec/partes/jose.md §3.3, D1–D9): CNN propia, ajuste fino de ResNet-18 y búsqueda Optuna.

Todo corre en CPU con imágenes sintéticas de 32×32 escritas en ``tmp_path`` y con unos pesos de ResNet-18 de inicialización
aleatoria (guardados en ``tmp_path`` con su SHA-256): no se necesita la GPU, los datos reales ni los pesos de ImageNet.

Dónde podría colarse una fuga y qué prueba la descarta:
  F1 la prueba se carga o se usa en la búsqueda      -> test_la_prueba_no_se_carga, test_ningun_id_de_prueba_llega_a_train_ni_validacion
  F2 el aumento se aplica en validación               -> test_el_aumento_no_se_aplica_en_validacion
  F3 los pesos de ImageNet distintos a los declarados -> test_sha256_de_pesos_incorrecto_falla_claro
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import pytest
import torch
import torchvision
import yaml
from PIL import Image

from src.comun import seeds
from src.m2_conduccion import aumentos, busqueda, entrenamiento, experimento, particion, redes

RAIZ = Path(__file__).resolve().parents[1]
CFG_CNN = RAIZ / "configs" / "m2" / "cnn_propia.yaml"
CFG_AJUSTE = RAIZ / "configs" / "m2" / "ajuste_fino.yaml"
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
LADO = 32


def _leer(ruta: Path) -> dict:
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def _proyecto(tmp_path: Path, ruta_config: Path, n_por_clase: int = 12) -> dict:
    """Config de la familia lista para correr en ``tmp_path``: imágenes de 32×32, índice con split, pesos aleatorios con SHA-256."""
    rng = np.random.default_rng(0)
    cfg = _leer(ruta_config)
    carpeta = tmp_path / "procesado"
    filas, n = [], 0
    for c, clase in enumerate(CLASES):
        for i in range(n_por_clase):
            n += 1
            archivo = f"imagenes/{clase}/m2_{n:05d}.jpg"
            (carpeta / archivo).parent.mkdir(parents=True, exist_ok=True)
            pix = np.clip(rng.normal(60 + 35 * c, 25, size=(LADO, LADO, 3)), 0, 255).astype(np.uint8)
            Image.fromarray(pix).save(carpeta / archivo, quality=90)
            split = "train" if i < 8 else ("validacion" if i < 10 else "prueba")
            filas.append({"id": f"m2_{n:05d}", "archivo": archivo, "clase": clase, "grupo_duplicado": f"g_{n:05d}",
                          "split": split, "ancho": LADO, "alto": LADO})
    pd.DataFrame(filas).to_csv(carpeta / "indice.csv", index=False)
    cfg["entrada"].update(carpeta=str(carpeta), procesado=None, resumen_particion=None, tamano=LADO)
    cfg["device"] = "cpu"
    cfg["entrenamiento"].update(epocas_max=2, paciencia=1, amp=False)
    cfg["busqueda"]["n_ensayos"] = 2
    cfg["salida"]["carpeta"] = str(tmp_path / "resultados")
    destino = tmp_path / ruta_config.name
    destino.write_text(ruta_config.read_text(encoding="utf-8"), encoding="utf-8")
    cfg["salida"]["config_destino"] = str(destino)
    if "pesos" in cfg.get("modelo", {}):
        pesos = tmp_path / "pesos.pth"
        torch.manual_seed(0)
        torch.save(torchvision.models.resnet18(weights=None).state_dict(), pesos)
        cfg["modelo"]["pesos"] = str(pesos)
        cfg["modelo"]["sha256_pesos"] = hashlib.sha256(pesos.read_bytes()).hexdigest()
    return cfg


@pytest.fixture
def cfg_cnn(tmp_path):
    return _proyecto(tmp_path, CFG_CNN)


@pytest.fixture
def cfg_ajuste(tmp_path):
    return _proyecto(tmp_path, CFG_AJUSTE)


def _red_ajuste(cfg: dict, descongelar: str = "layer4", dropout: float = 0.0) -> redes.ResNet18Ajuste:
    base = redes.cargar_base(cfg["modelo"]["pesos"], cfg["modelo"]["sha256_pesos"])
    return redes.ResNet18Ajuste(base, n_clases=5, dropout=dropout, descongelar=descongelar)


# ------------------------------------------------------------------------ redes: formas y GAP + lineal (D2, D3, §5.6)
def test_cnn_propia_formas_y_gap_mas_lineal():
    red = redes.CNNPropia(n_clases=5, bloques=3, ancho_base=16, dropout=0.3).eval()
    x = torch.randn(4, 3, LADO, LADO)
    logits, mapas = red.con_mapas(x)
    assert logits.shape == (4, 5)
    assert mapas.shape == (4, 16 * 2 ** 2, LADO // 8, LADO // 8)          # ancho se duplica por bloque; 3 maxpool 2×2
    w, b = red.pesos_cabeza()
    assert torch.allclose(logits, mapas.mean(dim=(2, 3)) @ w.T + b, atol=1e-5)    # logits == lineal(GAP(mapas))
    assert torch.equal(red(x), logits)


def test_resnet18_ajuste_formas_y_gap_mas_lineal(cfg_ajuste):
    red = _red_ajuste(cfg_ajuste).eval()
    x = torch.randn(3, 3, LADO, LADO)
    logits, mapas = red.con_mapas(x)
    assert logits.shape == (3, 5) and mapas.shape == (3, 512, 1, 1)
    w, b = red.pesos_cabeza()
    assert torch.allclose(logits, mapas.mean(dim=(2, 3)) @ w.T + b, atol=1e-5)


def test_cnn_propia_n_parametros_y_descripcion():
    red = redes.CNNPropia(n_clases=5, bloques=3, ancho_base=16, dropout=0.0)
    n = red.n_parametros()
    esperado = sum(p.numel() for p in red.parameters())
    assert n == {"entrenables": esperado, "totales": esperado}
    d = red.describir((3, LADO, LADO))
    assert d["entrada"] == [3, LADO, LADO] and d["salida"] == [5]
    assert d["n_parametros"] == n
    assert sum(c["parametros"] for c in d["capas"]) == esperado               # las capas suman todos los parámetros
    assert {"nombre", "tipo", "forma_salida", "activacion", "parametros"} <= set(d["capas"][0])
    assert d["capas"][-1]["forma_salida"] == [5]


def test_resnet18_descripcion_y_conteo(cfg_ajuste):
    red = _red_ajuste(cfg_ajuste, descongelar="layer4")
    n = red.n_parametros()
    assert n["totales"] > n["entrenables"] > 0
    d = red.describir((3, LADO, LADO))
    assert sum(c["parametros"] for c in d["capas"]) == n["totales"]


# ------------------------------------------------------------------------ D3: qué se descongela
@pytest.mark.parametrize("opcion,prefijos", [("layer4", ("base.layer4.",)),
                                             ("layer3+layer4", ("base.layer3.", "base.layer4.")),
                                             ("todo", ("base.",))])
def test_congelado_deja_entrenables_exactamente_lo_indicado(cfg_ajuste, opcion, prefijos):
    red = _red_ajuste(cfg_ajuste, descongelar=opcion)
    for nombre, p in red.named_parameters():
        esperado = nombre.startswith("lineal.") or any(nombre.startswith(pre) for pre in prefijos)
        assert p.requires_grad == esperado, nombre


def test_las_capas_congeladas_quedan_en_modo_evaluacion(cfg_ajuste):
    red = _red_ajuste(cfg_ajuste, descongelar="layer4")
    red.train()
    assert red.base.layer4.training and not red.base.layer1.training and not red.base.bn1.training


def test_opcion_de_descongelar_desconocida(cfg_ajuste):
    with pytest.raises(ValueError, match="descongelar"):
        _red_ajuste(cfg_ajuste, descongelar="layer2")


def test_sha256_de_pesos_incorrecto_falla_claro(cfg_ajuste):
    with pytest.raises(ValueError, match="SHA-256"):
        redes.cargar_base(cfg_ajuste["modelo"]["pesos"], "0" * 64)


# ------------------------------------------------------------------------ D4: aumentos solo en train
def test_normalizacion_usa_media_y_desviacion_de_la_config(cfg_cnn):
    media, desv = cfg_cnn["entrada"]["media"], cfg_cnn["entrada"]["desviacion"]
    x = torch.randint(0, 256, (2, 3, 8, 8), dtype=torch.uint8)
    salida = aumentos.preparar_lote(x, media, desv, None)
    mu = torch.tensor(media).view(1, 3, 1, 1)
    sd = torch.tensor(desv).view(1, 3, 1, 1)
    assert torch.allclose(salida, (x.float() / 255 - mu) / sd, atol=1e-6)


def test_el_aumento_no_aplica_si_es_ninguno(cfg_cnn):
    assert aumentos.resolver("ninguno", cfg_cnn["aumentos"]) is None
    assert aumentos.resolver("suave", cfg_cnn["aumentos"]) == cfg_cnn["aumentos"]["suave"]
    with pytest.raises(ValueError, match="aumento"):
        aumentos.resolver("extremo", cfg_cnn["aumentos"])


def test_aumentar_conserva_forma_y_rango_y_cambia_la_imagen(cfg_cnn):
    seeds.fijar_semillas(1)
    x = torch.rand(16, 3, 16, 16)
    for nombre in ("suave", "fuerte"):
        y = aumentos.aumentar(x, cfg_cnn["aumentos"][nombre])
        assert y.shape == x.shape and float(y.min()) >= 0.0 and float(y.max()) <= 1.0
        assert not torch.allclose(y, x)


def test_los_parametros_afines_respetan_los_rangos_de_d4(cfg_cnn):
    seeds.fijar_semillas(2)
    for nombre in ("suave", "fuerte"):
        a = cfg_cnn["aumentos"][nombre]
        theta, brillo, contraste = aumentos.parametros_afines(4000, a, torch.device("cpu"))
        escala_lineal = torch.sqrt(theta[:, 0, 0] ** 2 + theta[:, 1, 0] ** 2)          # = lado del recorte (fracción)
        assert float(escala_lineal.min()) >= a["escala_min"] ** 0.5 - 1e-5 and float(escala_lineal.max()) <= 1.0 + 1e-5
        assert float(brillo.min()) >= 1 - a["brillo"] - 1e-6 and float(brillo.max()) <= 1 + a["brillo"] + 1e-6
        assert float(contraste.min()) >= 1 - a["contraste"] - 1e-6 and float(contraste.max()) <= 1 + a["contraste"] + 1e-6
        angulo = torch.atan2(theta[:, 1, 0], theta[:, 0, 0].abs())                    # ángulo de rotación (módulo el volteo)
        assert float(angulo.abs().max()) <= torch.deg2rad(torch.tensor(float(a["rotacion_grados"]))) + 1e-5
        assert float(angulo.abs().max()) > 0.5 * float(torch.deg2rad(torch.tensor(float(a["rotacion_grados"]))))


def test_el_volteo_horizontal_aparece_en_suave_y_fuerte(cfg_cnn):
    seeds.fijar_semillas(3)
    x = torch.zeros(1, 3, 8, 8)
    x[..., :, :4] = 1.0                                                              # mitad izquierda blanca
    for nombre in ("suave", "fuerte"):
        a = {**cfg_cnn["aumentos"][nombre], "rotacion_grados": 0.0, "escala_min": 1.0, "brillo": 0.0, "contraste": 0.0}
        izquierda = derecha = 0
        for _ in range(60):
            y = aumentos.aumentar(x, a)
            izquierda += int(y[0, 0, 0, 0] > 0.5)
            derecha += int(y[0, 0, 0, -1] > 0.5)
        assert izquierda > 5 and derecha > 5, nombre                                 # a veces voltea y a veces no


def test_el_aumento_no_se_aplica_en_validacion(cfg_cnn, monkeypatch):
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    red = redes.CNNPropia(5, 3, 16, 0.0)
    llamadas = []
    original = aumentos.aumentar
    monkeypatch.setattr(aumentos, "aumentar", lambda x, a, *r: (llamadas.append(1), original(x, a, *r))[1])
    entrenamiento.evaluar(red, imagenes.x_val, imagenes.y_val, cfg_cnn, torch.device("cpu"))
    assert llamadas == []
    seeds.fijar_semillas(0)
    hp = {"bloques": 3, "ancho_base": 16, "aumento": "fuerte", "optimizador": "adamw", "lr": 1e-3, "weight_decay": 1e-5,
          "dropout": 0.0, "lote": 32}
    cfg_cnn["entrenamiento"]["epocas_max"] = 1
    entrenamiento.entrenar(red, imagenes, hp, cfg_cnn, torch.device("cpu"))
    assert llamadas                                                                  # en train sí


# ------------------------------------------------------------------------ D1 y D7: la prueba no se toca
def test_la_prueba_no_se_carga(cfg_cnn, monkeypatch):
    indice = pd.read_csv(Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv", dtype=str)
    de_prueba = {Path(cfg_cnn["entrada"]["carpeta"]) / a for a in indice.loc[indice["split"] == "prueba", "archivo"]}
    abiertos = []
    original = Image.open
    monkeypatch.setattr(Image, "open", lambda f, *a, **k: (abiertos.append(Path(f)), original(f, *a, **k))[1])
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    assert abiertos and not (set(abiertos) & de_prueba)
    assert len(imagenes.x_train) == 40 and len(imagenes.x_val) == 10
    assert imagenes.x_train.dtype == torch.uint8 and tuple(imagenes.x_train.shape[1:]) == (3, LADO, LADO)


def test_ningun_id_de_prueba_llega_a_train_ni_validacion(cfg_cnn):
    indice = pd.read_csv(Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv", dtype=str)
    prueba = set(indice.loc[indice["split"] == "prueba", "id"])
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    assert not (prueba & set(imagenes.ids_train)) and not (prueba & set(imagenes.ids_val))
    assert not (set(imagenes.ids_train) & set(imagenes.ids_val))


def test_la_busqueda_sigue_igual_si_se_borran_las_imagenes_de_prueba(cfg_cnn):
    carpeta = Path(cfg_cnn["entrada"]["carpeta"])
    indice = pd.read_csv(carpeta / "indice.csv", dtype=str)
    for a in indice.loc[indice["split"] == "prueba", "archivo"]:
        (carpeta / a).unlink()
    assert busqueda.main(cfg_cnn) == 0


def test_una_etiqueta_de_split_inesperada_falla(cfg_cnn):
    ruta = Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv"
    indice = pd.read_csv(ruta, dtype=str)
    indice.loc[0, "split"] = "otro"
    indice.to_csv(ruta, index=False)
    with pytest.raises(ValueError, match="split"):
        entrenamiento.cargar_imagenes(cfg_cnn)


# ------------------------------------------------------------------------ D5: pérdida sobre logits
def test_crossentropy_recibe_logits_sin_softmax(cfg_cnn, monkeypatch):
    vistos = []

    class Espia(torch.nn.CrossEntropyLoss):
        def forward(self, entrada, objetivo):
            vistos.append(entrada.detach().clone())
            return super().forward(entrada, objetivo)

    monkeypatch.setattr(entrenamiento, "crear_perdida", lambda: Espia())
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    seeds.fijar_semillas(0)
    red = redes.CNNPropia(5, 3, 16, 0.0)
    hp = {"bloques": 3, "ancho_base": 16, "aumento": "ninguno", "optimizador": "sgd", "lr": 1e-2, "weight_decay": 0.0,
          "dropout": 0.0, "lote": 32}
    cfg_cnn["entrenamiento"]["epocas_max"] = 1
    entrenamiento.entrenar(red, imagenes, hp, cfg_cnn, torch.device("cpu"))
    assert vistos
    sumas = torch.cat(vistos).sum(dim=1)
    assert not torch.allclose(sumas, torch.ones_like(sumas), atol=1e-3)               # no son probabilidades
    assert isinstance(entrenamiento.crear_perdida(), torch.nn.CrossEntropyLoss)


def test_perdida_sin_pesos_por_clase():
    assert entrenamiento.crear_perdida().weight is None


# ------------------------------------------------------------------------ optimizador y parada temprana
def test_lr_de_la_cabeza_es_factor_por_lr_de_la_base(cfg_ajuste):
    red = _red_ajuste(cfg_ajuste, descongelar="layer4")
    hp = {"descongelar": "layer4", "aumento": "ninguno", "optimizador": "adamw", "lr": 1e-4, "factor_lr_cabeza": 5.0,
          "weight_decay": 1e-5, "dropout": 0.0, "lote": 32}
    opt = entrenamiento.crear_optimizador(red, hp, cfg_ajuste)
    lrs = sorted(g["lr"] for g in opt.param_groups)
    assert lrs == pytest.approx([1e-4, 5e-4])
    cabeza = [g for g in opt.param_groups if g["lr"] > 2e-4][0]
    assert {id(p) for p in cabeza["params"]} == {id(p) for p in red.lineal.parameters()}
    assert all(g["weight_decay"] == 1e-5 for g in opt.param_groups)


def test_sgd_usa_el_momento_de_la_config(cfg_cnn):
    red = redes.CNNPropia(5, 3, 16, 0.0)
    hp = {"optimizador": "sgd", "lr": 1e-2, "weight_decay": 1e-5}
    opt = entrenamiento.crear_optimizador(red, hp, cfg_cnn)
    assert isinstance(opt, torch.optim.SGD) and opt.param_groups[0]["momentum"] == cfg_cnn["entrenamiento"]["momento_sgd"] == 0.9
    assert isinstance(entrenamiento.crear_optimizador(red, {**hp, "optimizador": "adamw"}, cfg_cnn), torch.optim.AdamW)
    with pytest.raises(ValueError, match="optimizador"):
        entrenamiento.crear_optimizador(red, {**hp, "optimizador": "rmsprop"}, cfg_cnn)


def test_entrenar_devuelve_curvas_y_epoca_de_parada(cfg_cnn):
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    seeds.fijar_semillas(0)
    hp = {"bloques": 3, "ancho_base": 16, "aumento": "suave", "optimizador": "adamw", "lr": 1e-3, "weight_decay": 1e-5,
          "dropout": 0.1, "lote": 32}
    r = entrenamiento.entrenar(redes.CNNPropia(5, 3, 16, 0.1), imagenes, hp, cfg_cnn, torch.device("cpu"))
    n = len(r["curvas"]["perdida_train"])
    assert 1 <= n <= cfg_cnn["entrenamiento"]["epocas_max"]
    assert len(r["curvas"]["perdida_val"]) == len(r["curvas"]["f1_macro_val"]) == n
    assert 1 <= r["epoca_parada"] <= n
    assert r["f1_macro_validacion"] == pytest.approx(r["curvas"]["f1_macro_val"][r["epoca_parada"] - 1])
    assert 0.0 <= r["f1_macro_validacion"] <= 1.0 and 0.0 <= r["exactitud_validacion"] <= 1.0
    assert r["tiempo_por_epoca_s"] > 0


def test_la_parada_temprana_corta_con_la_paciencia(cfg_cnn):
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    cfg_cnn["entrenamiento"].update(epocas_max=40, paciencia=1)
    seeds.fijar_semillas(0)
    hp = {"bloques": 3, "ancho_base": 16, "aumento": "ninguno", "optimizador": "sgd", "lr": 1e-6, "weight_decay": 0.0,
          "dropout": 0.0, "lote": 32}
    r = entrenamiento.entrenar(redes.CNNPropia(5, 3, 16, 0.0), imagenes, hp, cfg_cnn, torch.device("cpu"))
    assert len(r["curvas"]["perdida_train"]) < 40
    assert len(r["curvas"]["perdida_train"]) - r["epoca_parada"] == cfg_cnn["entrenamiento"]["paciencia"]


# ------------------------------------------------------------------------ D6: espacio de búsqueda
def _muestrear(cfg: dict, n: int = 60) -> list[dict]:
    estudio = optuna.create_study(sampler=optuna.samplers.RandomSampler(seed=0))
    salida = []
    estudio.optimize(lambda t: (salida.append(busqueda.sugerir_hiperparametros(t, cfg["familia"], cfg["espacio"])), 0.0)[1],
                     n_trials=n)
    return salida


def test_rangos_de_lr_condicionados_al_optimizador_cnn(cfg_cnn):
    hps = _muestrear(cfg_cnn, 120)
    for hp in hps:
        lo, hi = {"adamw": (1e-4, 3e-3), "sgd": (1e-3, 3e-2)}[hp["optimizador"]]
        assert lo <= hp["lr"] <= hi
        assert hp["bloques"] in (3, 4, 5) and hp["ancho_base"] in (16, 32) and hp["lote"] in (32, 64)
        assert hp["aumento"] in ("ninguno", "suave", "fuerte")
        assert 1e-6 <= hp["weight_decay"] <= 1e-3 and 0.0 <= hp["dropout"] <= 0.5
    assert {h["optimizador"] for h in hps} == {"adamw", "sgd"}


def test_rangos_de_lr_condicionados_al_optimizador_ajuste_fino(cfg_ajuste):
    hps = _muestrear(cfg_ajuste, 120)
    for hp in hps:
        lo, hi = {"adamw": (1e-5, 1e-3), "sgd": (1e-4, 1e-2)}[hp["optimizador"]]
        assert lo <= hp["lr"] <= hi
        assert hp["descongelar"] in ("layer4", "layer3+layer4", "todo") and "factor_lr_cabeza" in hp
        assert "lr_adamw" not in hp and "lr_sgd" not in hp


def test_configs_reales_cumplen_d6():
    c, a = _leer(CFG_CNN), _leer(CFG_AJUSTE)
    for cfg, ensayos, epocas in ((c, 15, 30), (a, 10, 15)):
        assert cfg["etapa"] == "busqueda" and cfg["device"] == "auto" and cfg["entrenamiento"]["amp"] is True
        assert cfg["busqueda"]["n_ensayos"] == ensayos and cfg["busqueda"]["semilla_sampler"] == 2026
        assert cfg["entrenamiento"]["epocas_max"] == epocas and cfg["entrenamiento"]["paciencia"] == 5
        assert cfg["busqueda"]["criterio"] == "f1_macro" and cfg["hiperparametros_desde"] == "config"
        assert cfg["espacio"]["weight_decay"]["min"] == 1e-6 and cfg["espacio"]["weight_decay"]["max"] == 1e-3
        assert cfg["espacio"]["dropout"]["min"] == 0.0 and cfg["espacio"]["dropout"]["max"] == 0.5
        assert cfg["espacio"]["lote"]["valores"] == [32, 64]
        assert cfg["espacio"]["aumento"]["valores"] == ["ninguno", "suave", "fuerte"]
        assert cfg["entrada"]["tamano"] == 224 and cfg["entrada"]["media"] == [0.485, 0.456, 0.406]
    assert c["espacio"]["lr"] == {"adamw": {"min": 1e-4, "max": 3e-3, "log": True}, "sgd": {"min": 1e-3, "max": 3e-2, "log": True}}
    assert a["espacio"]["lr"] == {"adamw": {"min": 1e-5, "max": 1e-3, "log": True}, "sgd": {"min": 1e-4, "max": 1e-2, "log": True}}
    assert c["espacio"]["bloques"]["valores"] == [3, 4, 5] and c["espacio"]["ancho_base"]["valores"] == [16, 32]
    assert a["espacio"]["descongelar"]["valores"] == ["layer4", "layer3+layer4", "todo"]
    assert c["aumentos"] == a["aumentos"]
    assert c["aumentos"]["suave"]["escala_min"] == 0.8 and c["aumentos"]["suave"]["rotacion_grados"] == 10
    assert c["aumentos"]["suave"]["brillo"] == c["aumentos"]["suave"]["contraste"] == 0.2
    assert c["aumentos"]["fuerte"]["escala_min"] == 0.6 and c["aumentos"]["fuerte"]["rotacion_grados"] == 20
    assert c["aumentos"]["fuerte"]["brillo"] == c["aumentos"]["fuerte"]["contraste"] == 0.4
    assert a["modelo"]["sha256_pesos"] == "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"


def test_en_borde_marca_el_10_por_ciento_extremo_en_log():
    spec = {"min": 1e-6, "max": 1e-3, "log": True}                       # 3 décadas: borde = 0,3 décadas en cada extremo
    assert busqueda.en_borde(1.1e-6, spec, 0.10) == "inferior"
    assert busqueda.en_borde(9.5e-4, spec, 0.10) == "superior"
    assert busqueda.en_borde(3e-5, spec, 0.10) is None
    lineal = {"min": 0.0, "max": 0.5, "log": False}
    assert busqueda.en_borde(0.0, lineal, 0.10) == "inferior" and busqueda.en_borde(0.49, lineal, 0.10) == "superior"
    assert busqueda.en_borde(0.25, lineal, 0.10) is None


# ------------------------------------------------------------------------ D6/D8/D9: la búsqueda
def test_misma_semilla_mismos_ensayos_en_cpu(tmp_path):
    corridas = []
    for k in range(2):
        cfg = _proyecto(tmp_path / f"c{k}", CFG_CNN)
        busqueda.main(cfg)
        corridas.append(json.loads((Path(cfg["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))["cnn_propia"])
    a, b = corridas
    assert [e["hiperparametros"] for e in a["ensayos"]] == [e["hiperparametros"] for e in b["ensayos"]]
    assert [e["f1_macro_validacion"] for e in a["ensayos"]] == [e["f1_macro_validacion"] for e in b["ensayos"]]
    assert [e["epoca_parada"] for e in a["ensayos"]] == [e["epoca_parada"] for e in b["ensayos"]]
    assert a["mejor"] == b["mejor"]


def test_hpo_ensayos_tiene_las_claves_del_5_9_y_una_familia_no_borra_la_otra(tmp_path):
    cfg_c = _proyecto(tmp_path, CFG_CNN)
    cfg_a = _proyecto(tmp_path, CFG_AJUSTE)
    cfg_a["salida"]["carpeta"] = cfg_c["salida"]["carpeta"]                               # misma carpeta de resultados
    busqueda.main(cfg_c)
    primera = json.loads((Path(cfg_c["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))
    assert set(primera) == {"cnn_propia"}
    busqueda.main(cfg_a)
    hpo = json.loads((Path(cfg_c["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))
    assert set(hpo) == {"cnn_propia", "ajuste_fino"}
    assert hpo["cnn_propia"] == primera["cnn_propia"]                                     # la otra familia queda intacta
    for fam in hpo.values():
        assert fam["n_configuraciones_busqueda"] == len(fam["ensayos"]) == 2
        assert fam["tiempo_total_s"] > 0 and fam["device"] == "cpu" and fam["criterio"] == "f1_macro"
        assert set(fam["evidencia"]) >= {"huella_particion", "sha256_imagenes", "sha256_indice"}
        assert fam["semilla_sampler"] == 2026 and fam["sampler"] == "TPESampler"
        for e in fam["ensayos"]:
            assert {"numero", "hiperparametros", "f1_macro_validacion", "exactitud_validacion", "epoca_parada", "epocas_corridas",
                    "tiempo_s", "tiempo_por_epoca_s", "device"} <= set(e)
        mejor = max(fam["ensayos"], key=lambda e: (e["f1_macro_validacion"], -e["numero"]))
        assert fam["mejor"]["numero"] == mejor["numero"] and fam["mejor"]["hiperparametros"] == mejor["hiperparametros"]
        assert set(fam["en_borde"]) <= set(fam["mejor"]["hiperparametros"])
    assert hpo["ajuste_fino"]["tiempo_total_s"] != hpo["cnn_propia"]["tiempo_total_s"]
    # segunda corrida de la misma familia: reemplaza solo su clave
    busqueda.main(cfg_c)
    de_nuevo = json.loads((Path(cfg_c["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))
    assert de_nuevo["ajuste_fino"] == hpo["ajuste_fino"]


def test_arquitectura_y_curvas_del_mejor_ensayo(cfg_cnn):
    busqueda.main(cfg_cnn)
    carpeta = Path(cfg_cnn["salida"]["carpeta"])
    hpo = json.loads((carpeta / "hpo_ensayos.json").read_text(encoding="utf-8"))["cnn_propia"]
    arq = json.loads((carpeta / "arquitectura" / "cnn_propia.json").read_text(encoding="utf-8"))
    cur = json.loads((carpeta / "curvas" / "cnn_propia.json").read_text(encoding="utf-8"))
    mejor = next(e for e in hpo["ensayos"] if e["numero"] == hpo["mejor"]["numero"])
    assert arq["entrada"] == [3, LADO, LADO] and arq["salida"] == [5] and arq["capas"]
    assert arq["n_parametros"]["totales"] == sum(c["parametros"] for c in arq["capas"])
    assert len(cur["perdida_train"]) == len(cur["perdida_val"]) == mejor["epocas_corridas"]
    assert cur["epoca_parada"] == mejor["epoca_parada"] and cur["numero_ensayo"] == mejor["numero"]


def test_el_mejor_se_copia_a_la_config_y_solo_cambia_el_bloque(tmp_path):
    cfg = _proyecto(tmp_path, CFG_CNN)
    destino = Path(cfg["salida"]["config_destino"])
    antes = destino.read_text(encoding="utf-8")
    busqueda.main(cfg)
    despues = destino.read_text(encoding="utf-8")
    hpo = json.loads((Path(cfg["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))["cnn_propia"]
    copiada = yaml.safe_load(despues)
    assert copiada["hiperparametros"] == hpo["mejor"]["hiperparametros"]
    assert all(v is not None for v in copiada["hiperparametros"].values())
    assert copiada["hiperparametros_desde"] == "config"
    sin_bloque = lambda t: t.split(busqueda.MARCA_INICIO)[0] + t.split(busqueda.MARCA_FIN)[-1]
    assert sin_bloque(antes) == sin_bloque(despues)                                       # nada más del archivo cambió
    from src.comun.config import load_config
    assert load_config(destino)["hiperparametros"] == hpo["mejor"]["hiperparametros"]       # también con el cargador del proyecto
    busqueda.main(cfg)                                                                    # idempotente
    assert yaml.safe_load(destino.read_text(encoding="utf-8"))["hiperparametros"] == hpo["mejor"]["hiperparametros"]


def test_la_evidencia_ata_la_particion_y_el_preprocesamiento(cfg_cnn, tmp_path):
    indice = pd.read_csv(Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv", dtype=str, keep_default_na=False)
    huella = particion.huella_particion(indice)
    sha_indice = entrenamiento.sha256_archivo(Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv")
    (tmp_path / "resumen.json").write_text(json.dumps({"huella_particion": huella}), encoding="utf-8")
    (tmp_path / "procesado.json").write_text(json.dumps({"sha256_imagenes": "ab" * 32, "sha256_indice": sha_indice}), encoding="utf-8")
    cfg_cnn["entrada"].update(resumen_particion=str(tmp_path / "resumen.json"), procesado=str(tmp_path / "procesado.json"))
    busqueda.main(cfg_cnn)
    ev = json.loads((Path(cfg_cnn["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))["cnn_propia"]["evidencia"]
    assert ev["huella_particion"] == huella and ev["sha256_imagenes"] == "ab" * 32 and ev["sha256_indice"] == sha_indice
    (tmp_path / "resumen.json").write_text(json.dumps({"huella_particion": "otra"}), encoding="utf-8")
    with pytest.raises(ValueError, match="huella"):
        busqueda.main(cfg_cnn)


def test_ajuste_fino_corre_de_punta_a_punta(cfg_ajuste):
    assert busqueda.main(cfg_ajuste) == 0
    fam = json.loads((Path(cfg_ajuste["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))["ajuste_fino"]
    assert fam["mejor"]["hiperparametros"]["descongelar"] in ("layer4", "layer3+layer4", "todo")
    assert "evidencia" in fam and fam["evidencia"]["sha256_pesos"] == cfg_ajuste["modelo"]["sha256_pesos"]


def test_el_determinismo_global_se_restaura(cfg_cnn):
    antes = torch.are_deterministic_algorithms_enabled()
    busqueda.main(cfg_cnn)
    assert torch.are_deterministic_algorithms_enabled() == antes


def test_la_etapa_busqueda_se_despacha_y_referencia_sigue(cfg_cnn):
    assert experimento.ETAPAS["busqueda"] == "src.m2_conduccion.busqueda"
    assert experimento.ETAPAS["referencia"] == "src.m2_conduccion.referencia"
    assert experimento.main(cfg_cnn) == 0


def test_criterio_no_soportado_falla(cfg_cnn):
    cfg = copy.deepcopy(cfg_cnn)
    cfg["busqueda"]["criterio"] = "exactitud"
    with pytest.raises(ValueError, match="criterio"):
        busqueda.main(cfg)
