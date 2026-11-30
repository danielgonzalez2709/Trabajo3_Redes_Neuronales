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
from src.m2_conduccion.datos import sha256_archivo
from src.comun import results
from src.m2_conduccion import aumentos, busqueda, duplicados, entrenamiento, experimento, particion, redes, referencia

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
        assert a["prob_volteo"] == 0.5
        izquierda = derecha = 0
        for _ in range(60):
            y = aumentos.aumentar(x, a)
            izquierda += int(y[0, 0, 0, 0] > 0.5)
            derecha += int(y[0, 0, 0, -1] > 0.5)
        assert izquierda > 5 and derecha > 5, nombre                                 # a veces voltea y a veces no


def test_la_probabilidad_de_volteo_viene_de_la_config(cfg_cnn):
    seeds.fijar_semillas(4)
    base = {**cfg_cnn["aumentos"]["suave"], "rotacion_grados": 0.0, "escala_min": 1.0, "brillo": 0.0, "contraste": 0.0}
    theta0, _, _ = aumentos.parametros_afines(200, {**base, "prob_volteo": 0.0}, torch.device("cpu"))
    theta1, _, _ = aumentos.parametros_afines(200, {**base, "prob_volteo": 1.0}, torch.device("cpu"))
    assert bool((theta0[:, 0, 0] > 0).all()) and bool((theta1[:, 0, 0] < 0).all())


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


def _hpo_sin_tiempos(cfg: dict) -> dict:
    fam = json.loads((Path(cfg["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))[cfg["familia"]]
    claves = ("numero", "hiperparametros", "semilla", "f1_macro_validacion", "exactitud_validacion", "epoca_parada", "epocas_corridas")
    ensayos = [{k: e[k] for k in claves} for e in fam["ensayos"]]
    return {"ensayos": ensayos, "mejor": fam["mejor"], "en_borde": fam["en_borde"], "evidencia": fam["evidencia"]}


def test_la_busqueda_da_lo_mismo_con_y_sin_los_archivos_de_prueba(tmp_path):
    con, sin = _proyecto(tmp_path / "con", CFG_CNN), _proyecto(tmp_path / "sin", CFG_CNN)
    carpeta = Path(sin["entrada"]["carpeta"])
    indice = pd.read_csv(carpeta / "indice.csv", dtype=str)
    for archivo in indice.loc[indice["split"] == "prueba", "archivo"]:
        (carpeta / archivo).unlink()
    busqueda.main(con)
    busqueda.main(sin)
    a, b = _hpo_sin_tiempos(con), _hpo_sin_tiempos(sin)
    assert a["ensayos"] == b["ensayos"] and a["mejor"] == b["mejor"]
    assert a["evidencia"]["sha256_imagenes_train_validacion"] == b["evidencia"]["sha256_imagenes_train_validacion"]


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
        lo, hi = {"adamw": (1e-4, 3e-3), "sgd": (1e-3, 1e-1)}[hp["optimizador"]]   # D10: techo de SGD en 1e-1
        assert lo <= hp["lr"] <= hi
        assert hp["bloques"] in (3, 4, 5) and hp["ancho_base"] in (16, 32, 64) and hp["lote"] in (32, 64)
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
    for cfg, ensayos, epocas in ((c, 15, 40), (a, 10, 15)):   # D10: la CNN pasa a 40 épocas en la ronda 2
        assert cfg["etapa"] == "busqueda" and cfg["device"] == "auto" and cfg["entrenamiento"]["amp"] is True
        assert cfg["busqueda"]["n_ensayos"] == ensayos and cfg["busqueda"]["semilla_sampler"] == 2026
        assert cfg["entrenamiento"]["epocas_max"] == epocas and cfg["entrenamiento"]["paciencia"] == 5
        assert cfg["busqueda"]["criterio"] == "f1_macro" and cfg["hiperparametros_desde"] == "config"
        assert cfg["espacio"]["weight_decay"]["min"] == 1e-6 and cfg["espacio"]["weight_decay"]["max"] == 1e-3
        assert cfg["espacio"]["dropout"]["min"] == 0.0 and cfg["espacio"]["dropout"]["max"] == 0.5
        assert cfg["espacio"]["lote"]["valores"] == [32, 64]
        assert cfg["espacio"]["aumento"]["valores"] == ["ninguno", "suave", "fuerte"]
        assert cfg["entrada"]["max_por_clase"] is None                         # el submuestreo solo es de la demo en CPU
        assert cfg["aumentos"]["suave"]["prob_volteo"] == cfg["aumentos"]["fuerte"]["prob_volteo"] == 0.5
        assert cfg["entrada"]["tamano"] == 224 and cfg["entrada"]["media"] == [0.485, 0.456, 0.406]
    assert c["espacio"]["lr"] == {"adamw": {"min": 1e-4, "max": 3e-3, "log": True}, "sgd": {"min": 1e-3, "max": 1e-1, "log": True}}
    assert a["espacio"]["lr"] == {"adamw": {"min": 1e-5, "max": 1e-3, "log": True}, "sgd": {"min": 1e-4, "max": 1e-2, "log": True}}
    assert c["espacio"]["bloques"]["valores"] == [3, 4, 5] and c["espacio"]["ancho_base"]["valores"] == [16, 32, 64]
    assert a["espacio"]["descongelar"]["valores"] == ["layer4", "layer3+layer4", "todo"]
    assert c["aumentos"] == a["aumentos"]
    assert a["espacio"]["factor_lr_cabeza"] == {"tipo": "real", "min": 1.0, "max": 10.0, "log": True}
    assert c["aumentos"]["suave"]["escala_min"] == 0.8 and c["aumentos"]["suave"]["rotacion_grados"] == 10
    assert c["aumentos"]["suave"]["brillo"] == c["aumentos"]["suave"]["contraste"] == 0.2
    assert c["aumentos"]["fuerte"]["escala_min"] == 0.6 and c["aumentos"]["fuerte"]["rotacion_grados"] == 20
    assert c["aumentos"]["fuerte"]["brillo"] == c["aumentos"]["fuerte"]["contraste"] == 0.4
    assert a["modelo"]["sha256_pesos"] == "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec"


def test_posicion_en_borde_marca_el_10_por_ciento_extremo_en_log():
    spec = {"min": 1e-6, "max": 1e-3, "log": True}                       # 3 décadas: borde = 0,3 décadas en cada extremo
    assert busqueda.posicion_en_borde(1.1e-6, spec, 0.10) == "inferior"
    assert busqueda.posicion_en_borde(9.5e-4, spec, 0.10) == "superior"
    assert busqueda.posicion_en_borde(3e-5, spec, 0.10) is None
    lineal = {"min": 0.0, "max": 0.5, "log": False}
    assert busqueda.posicion_en_borde(0.0, lineal, 0.10) == "inferior" and busqueda.posicion_en_borde(0.49, lineal, 0.10) == "superior"
    assert busqueda.posicion_en_borde(0.25, lineal, 0.10) is None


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
        assert set(fam["evidencia"]) >= {"huella_particion", "sha256_imagenes_declarado", "sha256_imagenes_train_validacion", "sha256_indice"}
        assert fam["semilla_sampler"] == 2026 and fam["sampler"] == "TPESampler"
        for e in fam["ensayos"]:
            assert {"numero", "hiperparametros", "f1_macro_validacion", "exactitud_validacion", "epoca_parada", "epocas_corridas",
                    "tiempo_s", "tiempo_por_epoca_s", "device"} <= set(e)
        esperado = min((e for e in fam["ensayos"] if e["f1_macro_validacion"] == max(x["f1_macro_validacion"] for x in fam["ensayos"])),
                       key=lambda e: e["numero"])                                            # mayor F1; empate → menor número
        assert fam["mejor"]["numero"] == esperado["numero"] and fam["mejor"]["hiperparametros"] == esperado["hiperparametros"]
        assert fam["mejor"]["f1_macro_validacion"] == esperado["f1_macro_validacion"]
        assert set(fam["en_borde"]) <= set(fam["mejor"]["hiperparametros"])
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
    def sin_bloque(texto: str) -> str:
        return texto.split(busqueda.MARCA_INICIO)[0] + texto.split(busqueda.MARCA_FIN)[-1]

    assert sin_bloque(antes) == sin_bloque(despues)                                       # nada más del archivo cambió
    from src.comun.config import load_config
    assert load_config(destino)["hiperparametros"] == hpo["mejor"]["hiperparametros"]       # también con el cargador del proyecto
    busqueda.main(cfg)                                                                    # idempotente
    assert yaml.safe_load(destino.read_text(encoding="utf-8"))["hiperparametros"] == hpo["mejor"]["hiperparametros"]


def test_la_evidencia_ata_la_particion_y_el_preprocesamiento(cfg_cnn, tmp_path):
    indice = pd.read_csv(Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv", dtype=str, keep_default_na=False)
    huella = particion.huella_particion(indice)
    sha_indice = sha256_archivo(Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv")
    (tmp_path / "resumen.json").write_text(json.dumps({"huella_particion": huella}), encoding="utf-8")
    (tmp_path / "procesado.json").write_text(json.dumps({"sha256_imagenes": "ab" * 32, "sha256_indice": sha_indice}), encoding="utf-8")
    cfg_cnn["entrada"].update(resumen_particion=str(tmp_path / "resumen.json"), procesado=str(tmp_path / "procesado.json"))
    busqueda.main(cfg_cnn)
    ev = json.loads((Path(cfg_cnn["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))["cnn_propia"]["evidencia"]
    assert ev["huella_particion"] == huella and ev["sha256_imagenes_declarado"] == "ab" * 32 and ev["sha256_indice"] == sha_indice
    carpeta = Path(cfg_cnn["entrada"]["carpeta"])
    cargados = [a for s in ("train", "validacion") for a in indice.loc[indice["split"] == s, "archivo"]]
    assert ev["sha256_imagenes_train_validacion"] == duplicados.huella_imagenes(carpeta, cargados)       # lo realmente cargado
    assert ev["sha256_imagenes_train_validacion"] != ev["sha256_imagenes_declarado"]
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


# ------------------------------------------------------------------------ correcciones de la segunda revisión
def _hp_cnn(**cambios) -> dict:
    return {"bloques": 3, "ancho_base": 16, "aumento": "ninguno", "optimizador": "adamw", "lr": 1e-3, "weight_decay": 0.0,
            "dropout": 0.0, "lote": 32, **cambios}


def test_el_determinismo_de_cudnn_tambien_se_restaura(cfg_cnn):
    antes = (torch.backends.cudnn.deterministic, torch.backends.cudnn.benchmark)
    torch.backends.cudnn.deterministic, torch.backends.cudnn.benchmark = False, True
    try:
        busqueda.main(cfg_cnn)
        assert (torch.backends.cudnn.deterministic, torch.backends.cudnn.benchmark) == (False, True)
    finally:
        torch.backends.cudnn.deterministic, torch.backends.cudnn.benchmark = antes


def test_las_capas_congeladas_no_cambian_al_entrenar(cfg_ajuste):
    imagenes = entrenamiento.cargar_imagenes(cfg_ajuste)
    red = _red_ajuste(cfg_ajuste, descongelar="layer4", dropout=0.1)
    estado = red.base.state_dict()
    previo = {n: t.detach().clone() for n, t in estado.items() if n.split(".")[0] in red.congelados}
    entrenable = {n: t.detach().clone() for n, t in estado.items() if n.startswith("layer4.") and "num_batches" not in n}
    hp = {"descongelar": "layer4", "aumento": "suave", "optimizador": "sgd", "lr": 1e-2, "factor_lr_cabeza": 2.0,
          "weight_decay": 0.0, "dropout": 0.1, "lote": 32}
    seeds.fijar_semillas(0)
    entrenamiento.entrenar(red, imagenes, hp, cfg_ajuste, torch.device("cpu"))
    despues = red.base.state_dict()
    assert previo and all(torch.equal(previo[n], despues[n]) for n in previo)      # pesos y estadísticas de BatchNorm
    assert any(not torch.equal(entrenable[n], despues[n]) for n in entrenable)     # lo descongelado sí cambia


def test_un_lote_de_una_sola_imagen_se_omite(cfg_cnn, monkeypatch):
    tamanos = []

    class Espia(torch.nn.CrossEntropyLoss):
        def forward(self, entrada, objetivo):
            tamanos.append(len(objetivo))
            return super().forward(entrada, objetivo)

    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    assert len(imagenes.x_train) == 40
    monkeypatch.setattr(entrenamiento, "crear_perdida", Espia)
    cfg_cnn["entrenamiento"]["epocas_max"] = 1
    seeds.fijar_semillas(0)
    entrenamiento.entrenar(redes.CNNPropia(5, 3, 16, 0.0), imagenes, _hp_cnn(lote=13), cfg_cnn, torch.device("cpu"))
    assert tamanos[:3] == [13, 13, 13]                    # 40 = 3·13 + 1: la imagen sobrante no entrena
    assert tamanos[3:] == [len(imagenes.x_val)]           # lo siguiente es la validación (un lote de 10)


def test_una_clase_ausente_en_train_falla(cfg_cnn):
    ruta = Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv"
    indice = pd.read_csv(ruta, dtype=str)
    indice.loc[(indice["clase"] == "turning") & (indice["split"] == "train"), "split"] = "validacion"
    indice.to_csv(ruta, index=False)
    with pytest.raises(ValueError, match="train no contiene"):
        entrenamiento.cargar_imagenes(cfg_cnn)


def test_un_tamano_de_imagen_distinto_al_de_la_config_falla(cfg_cnn):
    cfg_cnn["entrada"]["tamano"] = LADO // 2
    with pytest.raises(ValueError, match="entrada.tamano"):
        entrenamiento.cargar_imagenes(cfg_cnn)


def test_sin_marcas_en_la_config_destino_falla_antes_de_buscar(cfg_cnn):
    Path(cfg_cnn["salida"]["config_destino"]).write_text("etapa: busqueda\n", encoding="utf-8")
    with pytest.raises(ValueError, match="marcas"):
        busqueda.main(cfg_cnn)
    assert not (Path(cfg_cnn["salida"]["carpeta"]) / "hpo_ensayos.json").exists()    # no se buscó ni se escribió nada


def test_la_config_destino_se_escribe_al_final_tras_los_json(cfg_cnn, monkeypatch):
    orden = []
    guardar, escribir = busqueda.save_json, busqueda.escribir_hiperparametros_en_config

    def guardar_anotando(ruta, objeto, *args, **kwargs):
        orden.append(Path(ruta).name)
        return guardar(ruta, objeto, *args, **kwargs)

    def escribir_anotando(*args, **kwargs):
        orden.append("config")
        return escribir(*args, **kwargs)

    monkeypatch.setattr(busqueda, "save_json", guardar_anotando)
    monkeypatch.setattr(busqueda, "escribir_hiperparametros_en_config", escribir_anotando)
    busqueda.main(cfg_cnn)
    assert orden[-1] == "config" and set(orden[:-1]) == {"hpo_ensayos.json", "cnn_propia.json"}


def _sin_lr(espacio):
    espacio.pop("lr")


def _con_extra(espacio):
    espacio["extra"] = {"tipo": "real", "min": 0, "max": 1}


def _lr_lista(espacio):
    espacio["lr"] = [1, 2]


def _lr_sin_sgd(espacio):
    espacio["lr"].pop("sgd")


def _lr_adamw_sin_max(espacio):
    espacio["lr"]["adamw"].pop("max")


def _optimizador_extra(espacio):
    espacio["optimizador"]["valores"] = ["adamw", "rmsprop"]


@pytest.mark.parametrize("cambio,mensaje", [(_sin_lr, "faltan"), (_con_extra, "sobran"), (_lr_lista, "lr"), (_lr_sin_sgd, "sgd"),
                                            (_lr_adamw_sin_max, "adamw"), (_optimizador_extra, "rmsprop")])
def test_validar_espacio_errores_claros(cfg_cnn, cambio, mensaje):
    espacio = copy.deepcopy(cfg_cnn["espacio"])
    cambio(espacio)
    with pytest.raises(ValueError, match=mensaje):
        busqueda.validar_espacio("cnn_propia", espacio)


def test_validar_espacio_familia_desconocida(cfg_cnn):
    with pytest.raises(ValueError, match="familia"):
        busqueda.validar_espacio("otra", cfg_cnn["espacio"])


def test_max_por_clase_submuestrea_de_forma_determinista_antes_de_cargar(cfg_cnn, monkeypatch):
    cfg_cnn["entrada"]["max_por_clase"] = 3
    abiertos = []
    original = Image.open

    def abrir_anotando(archivo, *args, **kwargs):
        abiertos.append(Path(archivo))
        return original(archivo, *args, **kwargs)

    monkeypatch.setattr(Image, "open", abrir_anotando)
    a, b = entrenamiento.cargar_imagenes(cfg_cnn), entrenamiento.cargar_imagenes(cfg_cnn)
    assert a.ids_train == b.ids_train and a.ids_val == b.ids_val
    assert len(a.x_train) == 5 * 3 and len(a.x_val) == 5 * 2                  # 3 por clase en train; en validación hay 2 por clase
    assert len(abiertos) == 2 * (len(a.ids_train) + len(a.ids_val))            # solo se abrieron las elegidas (2 cargas)
    indice = a.indice.set_index("id")
    assert set(indice.loc[a.ids_train, "split"]) == {"train"} and set(indice.loc[a.ids_val, "split"]) == {"validacion"}
    assert set(indice.loc[a.ids_train, "clase"]) == set(CLASES)
    cfg_cnn["semillas"]["base_seed"] += 1
    assert entrenamiento.cargar_imagenes(cfg_cnn).ids_train != a.ids_train     # la semilla es la de la config


def test_max_por_clase_invalido_falla(cfg_cnn):
    cfg_cnn["entrada"]["max_por_clase"] = 0
    with pytest.raises(ValueError, match="max_por_clase"):
        entrenamiento.cargar_imagenes(cfg_cnn)


def test_restaurar_mejor_reproduce_el_f1_de_la_mejor_epoca(cfg_cnn):
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    cfg_cnn["entrenamiento"].update(epocas_max=6, paciencia=6)
    cpu = torch.device("cpu")
    for semilla in range(10):                                  # una semilla cuya mejor época NO es la última: así restaurar importa
        seeds.fijar_semillas(semilla)
        red = redes.CNNPropia(5, 3, 16, 0.2)
        r = entrenamiento.entrenar(red, imagenes, _hp_cnn(aumento="suave", dropout=0.2), cfg_cnn, cpu, restaurar_mejor=True)
        if r["epoca_parada"] < r["epocas_corridas"]:
            break
    assert r["epoca_parada"] < r["epocas_corridas"]
    assert all(t.device.type == "cpu" for t in r["estado_mejor"].values())
    val = entrenamiento.evaluar(red, imagenes.x_val, imagenes.y_val, cfg_cnn, cpu)
    assert val["f1_macro"] == pytest.approx(r["f1_macro_validacion"]) and val["exactitud"] == pytest.approx(r["exactitud_validacion"])
    otra = redes.CNNPropia(5, 3, 16, 0.2)
    otra.load_state_dict(r["estado_mejor"])
    assert entrenamiento.evaluar(otra, imagenes.x_val, imagenes.y_val, cfg_cnn, cpu)["f1_macro"] == pytest.approx(r["f1_macro_validacion"])


def test_la_busqueda_no_guarda_los_pesos(cfg_cnn):
    busqueda.main(cfg_cnn)
    assert not [p for p in Path(cfg_cnn["salida"]["carpeta"]).rglob("*") if p.suffix in (".pt", ".pth", ".npz", ".onnx")]
    fam = json.loads((Path(cfg_cnn["salida"]["carpeta"]) / "hpo_ensayos.json").read_text(encoding="utf-8"))["cnn_propia"]
    assert all("estado_mejor" not in e for e in fam["ensayos"])


def test_amp_solo_con_cuda_y_si_la_config_lo_pide(cfg_cnn):
    cfg_cnn["entrenamiento"]["amp"] = True
    assert entrenamiento.amp_activo(cfg_cnn, torch.device("cpu")) is False        # amp: true, pero en CPU
    assert entrenamiento.amp_activo(cfg_cnn, torch.device("cuda")) is True        # amp: true y CUDA (basta el tipo; no hace falta GPU)
    cfg_cnn["entrenamiento"]["amp"] = False
    assert entrenamiento.amp_activo(cfg_cnn, torch.device("cuda")) is False


def test_familia_elige_el_mejor_f1_y_en_empate_el_primero(cfg_cnn):
    base = {"bloques": 3, "ancho_base": 16, "aumento": "ninguno", "optimizador": "adamw", "lr": 1e-3, "weight_decay": 1e-4,
            "dropout": 0.25, "lote": 32}

    def ensayo(numero, f1, **cambios):
        return {"numero": numero, "hiperparametros": {**base, **cambios}, "f1_macro_validacion": f1, "memoria_max_cuda_mb": None}

    ensayos = [ensayo(0, 0.5), ensayo(1, 0.7, lr=1.1e-4), ensayo(2, 0.7, lr=2e-3), ensayo(3, 0.6)]
    fam = busqueda._familia(cfg_cnn, ensayos, {}, 12.0, torch.device("cpu"))
    assert fam["mejor"] == {"numero": 1, "hiperparametros": ensayos[1]["hiperparametros"], "f1_macro_validacion": 0.7}
    assert fam["en_borde"] == {"lr": "inferior"}          # 1,1e-4 está en el 10 % inferior de [1e-4, 3e-3]
    assert fam["n_configuraciones_busqueda"] == 4 and fam["tiempo_total_s"] == 12.0


def test_la_config_destino_se_escribe_de_forma_atomica(cfg_cnn, monkeypatch):
    destino = Path(cfg_cnn["salida"]["config_destino"])
    antes = destino.read_text(encoding="utf-8")

    def falla(origen, objetivo):
        raise OSError("disco lleno (simulado)")

    monkeypatch.setattr(results.os, "replace", falla)
    with pytest.raises(OSError, match="simulado"):
        busqueda.escribir_hiperparametros_en_config(destino, {"bloques": 3}, "prueba")
    assert destino.read_text(encoding="utf-8") == antes                                       # el archivo anterior queda intacto
    assert not list(destino.parent.glob("*.tmp"))                                              # y no sobra el temporal
    monkeypatch.undo()
    busqueda.escribir_hiperparametros_en_config(destino, {"bloques": 3}, "prueba")
    assert yaml.safe_load(destino.read_text(encoding="utf-8"))["hiperparametros"] == {"bloques": 3}


def test_un_split_vacio_falla_con_la_validacion_compartida(cfg_cnn):
    ruta = Path(cfg_cnn["entrada"]["carpeta"]) / "indice.csv"
    indice = pd.read_csv(ruta, dtype=str)
    indice.loc[indice["split"] == "validacion", "split"] = "train"
    indice.to_csv(ruta, index=False)
    with pytest.raises(ValueError, match="está vacío"):
        entrenamiento.cargar_imagenes(cfg_cnn)


def test_la_evidencia_comun_es_la_misma_en_jo4_y_jo5(cfg_cnn):
    ent = cfg_cnn["entrada"]
    indice = referencia.leer_indice(ent)
    comun = referencia.evidencia_particion(ent, indice)
    assert set(comun) == {"huella_particion", "sha256_indice"}
    assert comun["huella_particion"] == particion.huella_particion(indice)
    imagenes = entrenamiento.cargar_imagenes(cfg_cnn)
    assert {k: busqueda.evidencia(cfg_cnn, imagenes)[k] for k in comun} == comun
