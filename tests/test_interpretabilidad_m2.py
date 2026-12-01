"""JO-7 (M2): evaluación, galerías y Grad-CAM (docs/spec/partes/jose.md §3.4, D1-D6; §3.0, condición (6)).

Cubre:
  (a) métricas propias (desde la matriz de confusión) contra sklearn, con una clase nunca predicha (división por cero);
  (b) ranking de pares de confusión con empates resueltos a mano;
  (c) selección de galerías: conteos, a lo sumo una imagen por ``grupo_duplicado``, determinismo con la semilla, solo split prueba,
      relleno cuando un par se queda sin candidatos y error claro cuando no alcanzan;
  (d) Grad-CAM general contra un caso hecho a mano con gradiente NO constante (cabeza no lineal) y contra diferencias finitas;
  (e) D4: con los dos modelos REALES, en float64, H·W·Grad-CAM = ReLU(CAM) para todas las clases de varias imágenes, gradiente
      constante = W/(H·W), logits = W·GAP(mapas) + b, y un control negativo (con la probabilidad en vez del logit la identidad
      NO vale, así que la prueba distingue el error del punto caliente §5);
  (f) reproducción de las predicciones de JO-6 en CPU (subconjunto) y la regla de verificación;
  (g) esquema e invariantes de las salidas versionadas en ``results/data/m2/interpretabilidad/``;
  (h) el despacho de la etapa.
Rápidas en CPU (las de modelos reales se saltan con un mensaje si faltan los ``.pt`` o los pesos de ImageNet).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from src.comun import config
from src.m2_conduccion import entrenamiento, experimento
from src.m2_conduccion import interpretabilidad as it

RAIZ = Path(__file__).resolve().parents[1]
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
CFG_INTERP = RAIZ / "configs" / "m2" / "interpretabilidad.yaml"
SALIDAS = RAIZ / "results" / "data" / "m2" / "interpretabilidad"


# --------------------------------------------------------------------------- (a) métricas contra sklearn
@pytest.mark.parametrize("semilla", [0, 1, 2])
def test_metricas_coinciden_con_sklearn(semilla):
    rng = np.random.default_rng(semilla)
    y = rng.integers(0, 5, size=300)
    pred = rng.integers(0, 4, size=300)          # la clase 4 nunca se predice → precisión 0/0 = 0 (zero_division=0)
    m = it.metricas(y, pred, CLASES)
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=range(5), zero_division=0)
    assert m["exactitud"] == pytest.approx(accuracy_score(y, pred), abs=1e-12)
    assert m["f1_macro"] == pytest.approx(f.mean(), abs=1e-12)
    assert m["precision_macro"] == pytest.approx(p.mean(), abs=1e-12)
    assert m["sensibilidad_macro"] == pytest.approx(r.mean(), abs=1e-12)
    for i, c in enumerate(CLASES):
        assert m["por_clase"][c]["precision"] == pytest.approx(p[i], abs=1e-12)
        assert m["por_clase"][c]["sensibilidad"] == pytest.approx(r[i], abs=1e-12)
        assert m["por_clase"][c]["f1"] == pytest.approx(f[i], abs=1e-12)
        assert m["por_clase"][c]["n"] == int(n[i])
    np.testing.assert_array_equal(np.array(m["matriz_confusion"]), confusion_matrix(y, pred, labels=range(5)))
    normal = np.array(m["matriz_confusion_normalizada"])
    np.testing.assert_allclose(normal.sum(axis=1), 1.0, atol=1e-12)
    assert m["por_clase"]["turning"]["precision"] == 0.0


def test_metricas_clase_sin_muestras_verdaderas():
    # La clase c nunca es verdadera: sensibilidad 0/0 = 0 y su fila normalizada es 0/0 = 0 (suma 0, no 1).
    m = it.metricas(np.array([0, 0, 1, 1]), np.array([0, 2, 1, 1]), ["a", "b", "c"])
    assert m["por_clase"]["c"]["sensibilidad"] == 0.0 and m["por_clase"]["c"]["n"] == 0
    assert m["por_clase"]["c"]["precision"] == 0.0 and m["por_clase"]["c"]["f1"] == 0.0
    assert m["matriz_confusion_normalizada"][2] == [0.0, 0.0, 0.0]
    _, r, _, _ = precision_recall_fscore_support([0, 0, 1, 1], [0, 2, 1, 1], labels=range(3), zero_division=0)
    assert m["sensibilidad_macro"] == pytest.approx(r.mean())


def test_metricas_caso_a_mano():
    # y = [0,0,1,1,1], pred = [0,1,1,1,0]: C = [[1,1],[1,2]]; P0 = 1/2, R0 = 1/2; P1 = 2/3, R1 = 2/3; exactitud 3/5.
    m = it.metricas(np.array([0, 0, 1, 1, 1]), np.array([0, 1, 1, 1, 0]), ["a", "b"])
    assert m["matriz_confusion"] == [[1, 1], [1, 2]]
    assert m["exactitud"] == pytest.approx(0.6)
    assert m["por_clase"]["a"]["f1"] == pytest.approx(0.5)
    assert m["por_clase"]["b"]["f1"] == pytest.approx(2 / 3)
    assert m["f1_macro"] == pytest.approx((0.5 + 2 / 3) / 2)


# --------------------------------------------------------------------------- (b) pares de confusión
def test_pares_confusion_orden_y_empates():
    matriz = np.array([[9, 3, 0], [5, 9, 3], [1, 0, 9]])
    pares = it.pares_confusion(matriz, ["a", "b", "c"])
    # 5 (b→a); empate en 3: (a→b) antes que (b→c) por (verdadera, predicha) en el orden de las clases; luego 1 (c→a). Sin ceros ni diagonal.
    assert [(q["verdadera"], q["predicha"], q["n"]) for q in pares] == [("b", "a", 5), ("a", "b", 3), ("b", "c", 3), ("c", "a", 1)]
    assert [q["rango"] for q in pares] == [1, 2, 3, 4]


# --------------------------------------------------------------------------- (c) selección de galerías
def _tabla(n_por_celda: dict[tuple[int, int], int], grupos_por_imagen: int = 1, split: str = "prueba") -> pd.DataFrame:
    """Predicciones sintéticas: ``n_por_celda[(verdadera, predicha)]`` imágenes; cada ``grupos_por_imagen`` imágenes comparten grupo."""
    filas, k = [], 0
    for (i, j), n in sorted(n_por_celda.items()):
        for _ in range(n):
            prob = np.full(5, 0.05)
            prob[j] = 0.8
            filas.append({"id": f"m2_{k:05d}", "clase": CLASES[i], "prediccion": CLASES[j],
                          "grupo_duplicado": f"g_{k // grupos_por_imagen:05d}", "split": split,
                          **{f"p_{c}": prob[q] for q, c in enumerate(CLASES)}})
            k += 1
    return pd.DataFrame(filas)


def _celdas_reales() -> dict:
    celdas = {(i, i): 12 for i in range(5)}
    celdas.update({(1, 0): 9, (3, 0): 6, (0, 1): 4, (1, 4): 4, (0, 4): 3, (4, 0): 1})
    return celdas


def _seleccion(tabla, semilla=2026, **kw):
    y = tabla["clase"].map(CLASES.index).to_numpy()
    pred = tabla["prediccion"].map(CLASES.index).to_numpy()
    matriz = confusion_matrix(y, pred, labels=range(5))
    args = {"aciertos_por_clase": 2, "n_errores": 10, "errores_por_par": 2}
    args.update(kw)
    return it.seleccionar_galeria(tabla, CLASES, matriz, semilla, **args)


def test_galeria_conteos_y_pares():
    g = _seleccion(_tabla(_celdas_reales()))
    aciertos, errores = g[g["tipo"] == "acierto"], g[g["tipo"] == "error"]
    assert len(aciertos) == 10 and len(errores) == 10
    assert (aciertos["clase"] == aciertos["prediccion"]).all()
    assert aciertos["clase"].value_counts().to_dict() == {c: 2 for c in CLASES}
    assert (errores["clase"] != errores["prediccion"]).all()
    # Los 5 pares más frecuentes, 2 por par: (1→0) 9, (3→0) 6, (0→1) 4, (1→4) 4, (0→4) 3; (4→0) con 1 no entra.
    pares = errores["par_confusion"].value_counts().to_dict()
    assert pares == {"safe_driving→other_activities": 2, "texting_phone→other_activities": 2, "other_activities→safe_driving": 2,
                     "safe_driving→turning": 2, "other_activities→turning": 2}
    assert aciertos["par_confusion"].eq("").all()
    assert g["grupo_duplicado"].is_unique


def test_galeria_una_por_grupo_aunque_compartan():
    # Cada 3 imágenes comparten grupo: la regla debe saltar a las del mismo grupo, nunca repetir.
    g = _seleccion(_tabla(_celdas_reales(), grupos_por_imagen=3))
    assert len(g) == 20
    assert g["grupo_duplicado"].is_unique


def test_galeria_determinista_y_sensible_a_la_semilla():
    tabla = _tabla(_celdas_reales())
    a, b = _seleccion(tabla, 2026), _seleccion(tabla, 2026)
    pd.testing.assert_frame_equal(a, b)
    # El orden de las filas de entrada no cambia el resultado (se ordena por id antes de sortear).
    c = _seleccion(tabla.sample(frac=1.0, random_state=3).reset_index(drop=True), 2026)
    pd.testing.assert_frame_equal(a, c)
    assert set(_seleccion(tabla, 7)["id"]) != set(a["id"])


def test_galeria_solo_prueba():
    tabla = _tabla(_celdas_reales())
    tabla.loc[0, "split"] = "train"
    with pytest.raises(ValueError, match="prueba"):
        _seleccion(tabla)


def test_galeria_rellena_desde_el_siguiente_par():
    celdas = {(i, i): 12 for i in range(5)}
    celdas.update({(1, 0): 9, (3, 0): 1, (0, 1): 1, (1, 4): 1, (0, 4): 1, (4, 0): 1, (2, 3): 1})
    g = _seleccion(_tabla(celdas))
    errores = g[g["tipo"] == "error"]
    assert len(errores) == 10
    # Primera pasada: 2 de (1→0) + 1 de cada uno de los otros 6 pares = 8; segunda pasada: 2 más de (1→0), el de mayor rango.
    assert errores["par_confusion"].value_counts()["safe_driving→other_activities"] == 4


def test_galeria_falla_si_no_alcanzan_los_errores():
    celdas = {(i, i): 12 for i in range(5)}
    celdas.update({(1, 0): 3})                       # solo 3 errores en total y se piden 10
    with pytest.raises(ValueError, match="errores"):
        _seleccion(_tabla(celdas))


def test_galeria_etiqueta_de_prueba_configurable():
    # Si el índice llama «test» al split de prueba, se pasa como argumento (sin renombrar la columna).
    tabla = _tabla(_celdas_reales(), split="test")
    with pytest.raises(ValueError, match="prueba"):
        _seleccion(tabla)
    a = _seleccion(tabla, etiqueta_prueba="test")
    b = _seleccion(_tabla(_celdas_reales()))
    pd.testing.assert_frame_equal(a, b)


def test_galeria_falla_si_no_alcanzan():
    celdas = {(i, i): 1 for i in range(5)}
    celdas.update({(1, 0): 20})
    with pytest.raises(ValueError, match="aciertos"):
        _seleccion(_tabla(celdas))


# --------------------------------------------------------------------------- (d) Grad-CAM general: a mano y diferencias finitas
class _CabezaCuadratica(torch.nn.Module):
    """A = x (mapas = la entrada); y_c = Σ_k u_{c,k} Σ_ij A_k(i,j)^2: gradiente 2·u_{c,k}·A_k(i,j), NO constante en el espacio."""

    def __init__(self, u: torch.Tensor):
        super().__init__()
        self.u = u

    def con_mapas(self, x):
        a = x * 1.0
        return (self.u[None] * (a ** 2).sum(dim=(2, 3))[:, None, :]).sum(-1), a


def test_grad_cam_caso_a_mano():
    # A_0 = [[1, 2], [0, -1]], A_1 = [[0, 1], [1, 1]]; u_0 = (1, -1).
    # ∂y_0/∂A_k = 2·u_{0,k}·A_k → α_0 = 2·1·mean(A_0) = 2·0,5 = 1; α_1 = 2·(-1)·mean(A_1) = -2·0,75 = -1,5.
    # Σ α_k A_k = [[1, 2], [0, -1]] − 1,5·[[0, 1], [1, 1]] = [[1, 0,5], [-1,5, -2,5]] → ReLU = [[1, 0,5], [0, 0]].
    x = torch.tensor([[[[1.0, 2.0], [0.0, -1.0]], [[0.0, 1.0], [1.0, 1.0]]]], dtype=torch.float64)
    red = _CabezaCuadratica(torch.tensor([[1.0, -1.0], [0.5, 0.5]], dtype=torch.float64))
    r = it.grad_cam(red, x, clase=0)
    np.testing.assert_allclose(r["grad_cam"], [[1.0, 0.5], [0.0, 0.0]], atol=1e-12)
    np.testing.assert_allclose(r["alfa"], [1.0, -1.5], atol=1e-12)
    # El logit (antes del softmax): y_0 = 1·(1+4+0+1) − 1·(0+1+1+1) = 3.
    assert r["logits"][0] == pytest.approx(3.0)


class _Contador(_CabezaCuadratica):
    def __init__(self, u):
        super().__init__(u)
        self.llamadas = 0

    def con_mapas(self, x):
        self.llamadas += 1
        return super().con_mapas(x)


def test_grad_cam_rechaza_lotes_antes_del_paso_hacia_adelante():
    red = _Contador(torch.ones(2, 2, dtype=torch.float64))
    with pytest.raises(ValueError, match="una sola imagen"):
        it.grad_cam(red, torch.zeros(2, 2, 3, 3, dtype=torch.float64), clase=0)
    assert red.llamadas == 0


def test_grad_cam_no_cambia_el_estado_global_de_autograd():
    red = _CabezaCuadratica(torch.ones(2, 2, dtype=torch.float64))
    with torch.no_grad():
        it.grad_cam(red, torch.ones(1, 2, 2, 2, dtype=torch.float64), clase=0)
        assert not torch.is_grad_enabled()


def test_grad_cam_gradiente_contra_diferencias_finitas():
    torch.manual_seed(0)
    x = torch.randn(1, 3, 4, 5, dtype=torch.float64)
    u = torch.randn(4, 3, dtype=torch.float64)
    red = _CabezaCuadratica(u)
    r = it.grad_cam(red, x, clase=2)
    h, eps = 1e-6, np.zeros(3)
    for k in range(3):
        # α_k = (1/hw) Σ_ij ∂y/∂A_k(ij) = derivada direccional de y en la dirección «sumar t/hw a todo el canal k».
        d = torch.zeros_like(x)
        d[0, k] = 1.0 / (4 * 5)
        mas = red.con_mapas(x + h * d)[0][0, 2].item()
        menos = red.con_mapas(x - h * d)[0][0, 2].item()
        eps[k] = (mas - menos) / (2 * h)
    np.testing.assert_allclose(r["alfa"], eps, rtol=1e-6, atol=1e-9)


# --------------------------------------------------------------------------- (e) D4 con los modelos REALES
def _red_real(familia: str, monkeypatch):
    monkeypatch.chdir(RAIZ)
    cfg = config.load_config(RAIZ / "configs" / "m2" / f"semillas_{familia}.yaml")
    pt = RAIZ / cfg["salida"]["modelo"]
    if not pt.is_file():
        pytest.skip(f"falta {pt} (modelo final de JO-6); se genera con python run.py m2 --config configs/m2/semillas_{familia}.yaml")
    if familia == "ajuste_fino" and not (RAIZ / cfg["modelo"]["pesos"]).is_file():
        pytest.skip(f"faltan los pesos de ImageNet {cfg['modelo']['pesos']}: .venv/bin/python scripts/descargar_pesos_m2.py")
    return it.cargar_red(cfg, pt), cfg


def _imagenes_prueba(cfg: dict, n: int) -> tuple[list[str], torch.Tensor]:
    """Las ``n`` primeras imágenes de prueba por id, una de cada clase en turno (deterministas)."""
    indice = pd.read_csv(RAIZ / cfg["entrada"]["carpeta"] / cfg["entrada"]["indice"], dtype=str, keep_default_na=False)
    prueba = indice[indice["split"] == "prueba"].sort_values("id")
    filas = prueba.groupby("clase", sort=True).head(1).head(n)
    x = entrenamiento.cargar_uint8(RAIZ / cfg["entrada"]["carpeta"], filas["archivo"].tolist(), int(cfg["entrada"]["tamano"]))
    return filas["id"].tolist(), x


@pytest.mark.parametrize("familia", ["ajuste_fino", "cnn_propia"])
def test_cam_equivale_a_grad_cam_modelos_reales(familia, monkeypatch):
    """Condición (6) de §3.0 y D4: ∂y_c/∂A_k(i,j) = w_{c,k}/(H·W) ⇒ H·W·Grad-CAM_c = ReLU(CAM_c), todas las clases, float64."""
    red, cfg = _red_real(familia, monkeypatch)
    red = red.double().eval()
    W, b = (t.detach().numpy() for t in red.pesos_cabeza())
    _, x8 = _imagenes_prueba(cfg, 3)
    hubo_negativos = False
    for n in range(len(x8)):
        x = it.preparar(x8[n:n + 1], cfg).double()
        for c in range(len(CLASES)):
            r = it.grad_cam(red, x, c)
            A, cam = r["mapas"], it.cam(r["mapas"], W, c)
            h, w = A.shape[1:]
            # La cabeza es GAP + lineal (y la salida de ``mapas()`` es exactamente lo que se promedia).
            np.testing.assert_allclose(r["logits"], W @ A.mean(axis=(1, 2)) + b, atol=1e-10)
            # El gradiente es constante en el espacio e igual a w_{c,k}/(H·W).
            np.testing.assert_allclose(r["gradiente"], np.broadcast_to((W[c] / (h * w))[:, None, None], A.shape), rtol=1e-9, atol=1e-15)
            np.testing.assert_allclose(h * w * r["grad_cam"], np.maximum(cam, 0.0), rtol=1e-5, atol=1e-5 * max(np.abs(cam).max(), 1e-12))
            hubo_negativos |= bool((cam < 0).any())
    # Sin valores negativos del CAM la ReLU no se estaría probando.
    assert hubo_negativos


@pytest.mark.parametrize("familia", ["ajuste_fino"])
def test_control_negativo_probabilidad_en_vez_de_logit(familia, monkeypatch):
    """Si se derivara la PROBABILIDAD (tras softmax), α ≠ w/(H·W) y la identidad se rompe: la prueba anterior sí detecta ese error."""
    red, cfg = _red_real(familia, monkeypatch)
    red = red.double().eval()
    W = red.pesos_cabeza()[0].detach().numpy()
    _, x8 = _imagenes_prueba(cfg, 1)
    x = it.preparar(x8[:1], cfg).double()
    logits, A = red.con_mapas(x.clone().requires_grad_(True))
    c = int(logits.argmax())
    (g,) = torch.autograd.grad(torch.softmax(logits, dim=1)[0, c], A)
    alfa = g[0].mean(dim=(1, 2)).numpy()
    h, w = A.shape[2:]
    assert not np.allclose(h * w * alfa, W[c], rtol=1e-3)


# --------------------------------------------------------------------------- (f) reproducción de JO-6
def test_verificacion_reproduccion_reglas():
    csv = np.array([[0.6, 0.4], [0.505, 0.495], [0.9, 0.1]])
    ok = it.verificar_reproduccion(csv + 0.002, csv, ["a", "b", "c"], atol=0.01, exigir_misma_clase=True)
    assert ok["n_cambios_de_clase"] == 0 and ok["max_dif_probabilidad"] == pytest.approx(0.002)
    with pytest.raises(ValueError, match="atol"):
        it.verificar_reproduccion(csv + np.array([[0.05, -0.05], [0, 0], [0, 0]]), csv, ["a", "b", "c"], atol=0.01, exigir_misma_clase=False)
    volteo = csv.copy()
    volteo[1] = [0.495, 0.505]
    with pytest.raises(ValueError, match="clase"):
        it.verificar_reproduccion(volteo, csv, ["a", "b", "c"], atol=0.02, exigir_misma_clase=True)
    r = it.verificar_reproduccion(volteo, csv, ["a", "b", "c"], atol=0.02, exigir_misma_clase=False)
    assert r["n_cambios_de_clase"] == 1 and r["cambios_de_clase"][0]["id"] == "b"


@pytest.mark.parametrize("familia", ["ajuste_fino", "cnn_propia"])
def test_predicciones_cpu_reproducen_jo6(familia, monkeypatch):
    red, cfg = _red_real(familia, monkeypatch)
    csv = pd.read_csv(RAIZ / cfg["salida"]["carpeta"] / "semillas" / f"{familia}_predicciones_prueba.csv").set_index("id")
    indice = pd.read_csv(RAIZ / cfg["entrada"]["carpeta"] / cfg["entrada"]["indice"], dtype=str, keep_default_na=False)
    filas = indice[indice["split"] == "prueba"].sort_values("id").head(24)
    x8 = entrenamiento.cargar_uint8(RAIZ / cfg["entrada"]["carpeta"], filas["archivo"].tolist(), 224)
    prob = it.probabilidades(red, x8, cfg)
    esperado = csv.loc[filas["id"], [f"p_{c}" for c in CLASES]].to_numpy()
    r = it.verificar_reproduccion(prob, esperado, filas["id"].tolist(), atol=0.01, exigir_misma_clase=False)
    assert r["max_dif_probabilidad"] < 0.01


# --------------------------------------------------------------------------- (f2) criterio de mejor_modelo (D1, JO-8 D12)
def _cfg_criterio(tmp_path, f1_val: dict, f1_log: float) -> dict:
    """Config sintética: 2 semillas por familia con el F1 de validación dado; logística con C elegido 0,1."""
    sem = tmp_path / "semillas"
    sem.mkdir()
    for fam, v in f1_val.items():
        for i in range(2):
            (sem / f"{fam}_seed{i}.json").write_text(json.dumps({"metricas_validacion": {"f1_macro": v + (0.01 if i else -0.01)}}))
    bus = tmp_path / "busqueda.json"
    bus.write_text(json.dumps({"c_elegido": 0.1, "configuraciones": [{"c": 1.0, "f1_macro_validacion": 0.99},
                                                                      {"c": 0.1, "f1_macro_validacion": f1_log}]}))
    return {"modelos": {n: {} for n in f1_val}, "mejor_modelo": "ajuste_fino", "carpeta_semillas": str(sem), "n_semillas": 2,
            "busqueda_referencia": str(bus), "nombre_referencia": "logistica"}


def test_mejor_modelo_se_elige_por_validacion_incluida_la_logistica(tmp_path, monkeypatch):
    monkeypatch.setattr(it, "_cargar_modelo", lambda *a, **k: {"cfg": {"entrada": {"clases": ["a"]}}})
    # La logística gana en validación: mejor_modelo = ajuste_fino debe fallar.
    cfg = _cfg_criterio(tmp_path, {"ajuste_fino": 0.8, "cnn_propia": 0.5}, 0.9)
    with pytest.raises(ValueError, match="VALIDACIÓN"):
        it._cargar_modelos(cfg)


def test_mejor_modelo_validacion_carga_las_redes_y_calcula_las_medias(tmp_path, monkeypatch):
    monkeypatch.setattr(it, "_cargar_modelo", lambda *a, **k: {"cfg": {"entrada": {"clases": ["a"]}}})
    cfg = _cfg_criterio(tmp_path, {"ajuste_fino": 0.8, "cnn_propia": 0.5}, 0.6)
    modelos, _ = it._cargar_modelos(cfg)
    assert set(modelos) == {"ajuste_fino", "cnn_propia"}
    medias = it.medias_validacion(cfg)
    assert medias == pytest.approx({"ajuste_fino": 0.8, "cnn_propia": 0.5, "logistica": 0.6})


def test_medias_validacion_exige_n_semillas(tmp_path):
    cfg = _cfg_criterio(tmp_path, {"ajuste_fino": 0.8, "cnn_propia": 0.5}, 0.6)
    cfg["n_semillas"] = 3
    with pytest.raises(ValueError, match="semillas"):
        it.medias_validacion(cfg)


# --------------------------------------------------------------------------- (g) salidas versionadas
def _salidas_o_saltar():
    if not (SALIDAS / "resumen.json").is_file():
        pytest.skip(f"faltan las salidas de JO-7; genéralas con: python run.py m2 --config {CFG_INTERP.relative_to(RAIZ).as_posix()}")


def test_salidas_respetan_esquema():
    _salidas_o_saltar()
    it.validar_salidas(SALIDAS)


def test_salidas_invariantes():
    _salidas_o_saltar()
    galeria = pd.read_csv(SALIDAS / "galeria.csv", dtype=str, keep_default_na=False)
    resumen = json.loads((SALIDAS / "resumen.json").read_text(encoding="utf-8"))
    indice = pd.read_csv(RAIZ / "data" / "processed" / "m2" / "indice.csv", dtype=str, keep_default_na=False).set_index("id")
    # Solo prueba, una por grupo (el grupo se relee del índice, no se confía en el CSV).
    assert (indice.loc[galeria["id"], "split"] == "prueba").all()
    assert indice.loc[galeria["id"], "grupo_duplicado"].is_unique
    assert (galeria["tipo"] == "acierto").sum() == 10 and (galeria["tipo"] == "error").sum() == 10
    # La clase y la predicción del mejor modelo son las del CSV oficial de JO-6.
    mejor = resumen["mejor_modelo"]
    csv = pd.read_csv(RAIZ / "results" / "data" / "m2" / "semillas" / f"{mejor}_predicciones_prueba.csv", dtype=str).set_index("id")
    assert (csv.loc[galeria["id"], "clase"].to_numpy() == galeria["clase"].to_numpy()).all()
    assert (csv.loc[galeria["id"], "prediccion"].to_numpy() == galeria["prediccion"].to_numpy()).all()
    # Mapas guardados: H·W·Grad-CAM = ReLU(CAM) también en el archivo (float64).
    with np.load(SALIDAS / "mapas.npz", allow_pickle=False) as z:
        assert list(z["ids"]) == galeria["id"].tolist()
        for red in resumen["modelos"]:
            gc, cam = z[f"{red}__grad_cam"], z[f"{red}__cam"]
            hw = gc.shape[1] * gc.shape[2]
            np.testing.assert_allclose(hw * gc, np.maximum(cam, 0.0), rtol=1e-5, atol=1e-5 * np.abs(cam).max())
    for red in resumen["modelos"]:
        assert resumen["cam_vs_grad_cam"][red]["max_dif_relativa"] < 1e-5


def test_figuras_jo7(tmp_path):
    _salidas_o_saltar()
    from src.viz import figs_m2
    rutas = figs_m2.generar_interpretabilidad(SALIDAS, tmp_path, RAIZ / "data" / "processed" / "m2")
    assert sorted(r.name for r in rutas) == ["galeria_aciertos.png", "galeria_errores.png", "gradcam_aciertos.png",
                                             "gradcam_errores.png", "matriz_confusion_ajuste_fino.png"]
    assert all(r.stat().st_size > 0 for r in rutas)
    with pytest.raises(FileNotFoundError, match="interpretabilidad.yaml"):
        figs_m2.generar_interpretabilidad(tmp_path / "no_existe", tmp_path, RAIZ / "data" / "processed" / "m2")


def test_reescalado_para_pintar():
    m = np.array([[0.0, 2.0], [1.0, 4.0]])
    r = it.reescalar_para_pintar(m, 4)
    assert r.shape == (4, 4) and r.min() >= 0.0 and r.max() <= 1.0
    # align_corners=False: la esquina (0, 0) de salida cae en u = -0,25 → recortada a 0 → valor del píxel (0, 0) = 0.
    assert r[0, 0] == pytest.approx(0.0) and r[-1, -1] == pytest.approx(1.0)
    np.testing.assert_array_equal(it.reescalar_para_pintar(np.zeros((2, 2)), 3), np.zeros((3, 3)))
    # Todo negativo → tras la ReLU el máximo es 0 → todo cero; máximo no finito → todo cero (nunca NaN).
    np.testing.assert_array_equal(it.reescalar_para_pintar(-np.ones((2, 2)), 3), np.zeros((3, 3)))
    np.testing.assert_array_equal(it.reescalar_para_pintar(np.array([[np.inf, 1.0], [0.0, 2.0]]), 3), np.zeros((3, 3)))


# --------------------------------------------------------------------------- (h) despacho
def test_etapa_registrada():
    assert experimento.ETAPAS["interpretabilidad"] == "src.m2_conduccion.interpretabilidad"
    cfg = config.load_config(CFG_INTERP)
    assert cfg["etapa"] == "interpretabilidad" and cfg["device"] == "cpu"
    assert cfg["semilla"] == 2026
    assert cfg["galeria"] == {"aciertos_por_clase": 2, "n_errores": 10, "errores_por_par": 2}
    assert cfg["verificacion"]["atol_metricas"] == pytest.approx(1e-9)
