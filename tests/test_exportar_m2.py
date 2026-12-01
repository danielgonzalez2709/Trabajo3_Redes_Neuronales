"""JO-9 (M2): exportación del ajuste fino a ONNX + ``meta.json`` + casos de paridad para la app
(docs/spec/partes/jose.md §3.0 y §3.4; núcleo §5.6; contrato ejecutable ``app/lib/contratos.ts``).

Cubre:
  (a) ``meta.json`` pasa ``validarMetaM2`` (el validador TypeScript real, ejecutado con Node) y cada ``entrada_archivo`` pasa
      ``validarEntradaCaso``;
  (b) formas del ONNX: entrada [1, 3, 224, 224], salidas ``logits`` [1, 5] y ``mapas`` [1, C, H, W] con C = columnas de ``pesos_cabeza``;
  (c) paridad ONNX Runtime (CPU) frente a PyTorch (CPU, ``eval()``): probabilidades y mapas, atol 1e-4, en cada caso de paridad;
  (d) logits ≈ W·mean(mapas) + b (atol 1e-4) y ``pesos_cabeza`` / ``sesgo_cabeza`` = ``lineal.weight`` / ``lineal.bias``;
  (e) CAM ≡ Grad-CAM con el modelo real (condición (6) de §3.0): gradiente constante w/(H·W) y H·W·Grad-CAM = ReLU(CAM);
  (f) ``mapas`` es exactamente el tensor al que se aplica el GAP (salida de ``layer4`` tras su ReLU final);
  (g) el preprocesado de Python para los casos coincide con el de la app (``app/lib/imagen.ts``, ±1 nivel por píxel);
  (h) la etapa escribe solo en ``salida.*``, borra solo lo obsoleto de ``casos/`` y ``ejemplos/`` (listándolo antes) y una demo
      redirigida no toca lo versionado;
  (i) la config y el despacho de la etapa; los valores de ``meta.json`` salen de ``results/`` y de las configs.
Todo en CPU. Las pruebas con el modelo real se saltan si faltan los pesos, los datos o el resultado de JO-8.
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from src.comun import config
from src.m2_conduccion import exportar, experimento

RAIZ = Path(__file__).resolve().parents[1]
CFG_EXPORTAR = RAIZ / "configs" / "m2" / "exportar.yaml"
CLASES = ["other_activities", "safe_driving", "talking_phone", "texting_phone", "turning"]
ATOL = 1e-4
NODE = shutil.which("node")

_requisitos = [RAIZ / "models/m2/ajuste_fino.pt", RAIZ / "data/raw/m2/pesos/resnet18-f37072fd.pth",
               RAIZ / "data/processed/m2/indice.csv", RAIZ / "results/data/m2/alertas/resumen.json",
               RAIZ / "results/data/m2/interpretabilidad/resumen.json", RAIZ / "results/data/m2/semillas/ajuste_fino_seed0.json",
               RAIZ / "data/raw/m2/Multi-Class Driver Behavior Image Dataset.zip", RAIZ / "data/processed/m2/origen.csv"]
requiere_real = pytest.mark.skipif(not all(p.is_file() for p in _requisitos), reason="faltan los pesos, los datos, el zip crudo o los resultados de JO-7/JO-8")
requiere_node = pytest.mark.skipif(NODE is None, reason="Node no está instalado")


def _cfg() -> dict:
    return config.load_config(CFG_EXPORTAR)


def _con_zip_de_relleno(cfg: dict, tmp: Path) -> dict:
    """Las pruebas que fallan ANTES de leer imágenes no necesitan el zip crudo (no versionado): basta un archivo que exista."""
    relleno = tmp / "relleno.zip"
    relleno.write_bytes(b"")
    cfg["originales"]["zip"] = str(relleno)
    return cfg


def _cfg_en(tmp: Path) -> dict:
    cfg = _cfg()
    cfg["salida"]["carpeta_app"] = str(tmp / "app_m2")
    cfg["salida"]["resumen"] = str(tmp / "resultados" / "resumen.json")
    return cfg


@pytest.fixture(scope="module")
def exportacion(tmp_path_factory):
    """Corre la etapa REAL una vez (redirigida a una carpeta temporal) y devuelve rutas y contenido."""
    tmp = tmp_path_factory.mktemp("exportar_m2")
    cfg = _cfg_en(tmp)
    assert exportar.main(cfg) == 0
    carpeta = Path(cfg["salida"]["carpeta_app"])
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    return {"cfg": cfg, "carpeta": carpeta, "meta": meta, "resumen": json.loads(Path(cfg["salida"]["resumen"]).read_text(encoding="utf-8"))}


def _entrada(carpeta: Path, caso: dict) -> np.ndarray:
    crudo = caso["entrada_rgb"] if "entrada_rgb" in caso else json.loads((carpeta / caso["entrada_archivo"]).read_text(encoding="utf-8"))["entrada_rgb"]
    return np.array(crudo, dtype=np.uint8)


def _tensor(meta: dict, rgb: np.ndarray) -> np.ndarray:
    alto, ancho = meta["tamano_entrada"]["alto"], meta["tamano_entrada"]["ancho"]
    x = rgb.reshape(alto, ancho, 3).astype(np.float32).transpose(2, 0, 1) / 255.0
    media = np.array(meta["media"], dtype=np.float32)[:, None, None]
    desv = np.array(meta["desviacion"], dtype=np.float32)[:, None, None]
    return ((x - media) / desv)[None].astype(np.float32)


def _red_real(cfg: dict):
    from src.m2_conduccion import interpretabilidad

    cfg_m = config.load_config(cfg["modelo"]["config"])
    return interpretabilidad.cargar_red(cfg_m, cfg["modelo"]["pesos"]), cfg_m


# --------------------------------------------------------------------------- (i) config y despacho
def test_la_config_es_de_la_etapa_exportar_y_se_despacha():
    cfg = _cfg()
    assert cfg["etapa"] == "exportar" and cfg["device"] == "cpu"
    assert experimento.ETAPAS["exportar"] == "src.m2_conduccion.exportar"
    assert cfg["modelo"]["nombre"] == "ajuste_fino"
    assert cfg["casos"]["n"] <= 3                                    # contrato §5.6: máximo 3 casos de paridad
    assert set(cfg["meta"]["etiquetas"]) == set(CLASES)              # una etiqueta en español por clase


def test_main_sin_config_usa_la_config_por_defecto_de_run_py_export():
    assert exportar.CONFIG_POR_DEFECTO == Path("configs/m2/exportar.yaml") and (RAIZ / exportar.CONFIG_POR_DEFECTO).is_file()
    import inspect
    assert inspect.signature(exportar.main).parameters["cfg"].default is None


def test_validar_rechaza_gpu_y_mas_de_tres_casos_y_las_etiquetas_incompletas_se_rechazan():
    base = _cfg()
    for mutar, texto in [(lambda c: c.update(device="cuda"), "CPU"), (lambda c: c["casos"].update(n=4), "3")]:
        cfg = copy.deepcopy(base)
        mutar(cfg)
        with pytest.raises(ValueError, match=texto):
            exportar.validar(cfg)
    etiquetas = dict(base["meta"]["etiquetas"])
    etiquetas.pop("turning")
    with pytest.raises(ValueError, match="etiqueta"):
        exportar.verificar_etiquetas(etiquetas, CLASES)


def test_solo_se_exporta_el_mejor_modelo(tmp_path):
    cfg = _con_zip_de_relleno(_cfg_en(tmp_path), tmp_path)
    resumen_falso = tmp_path / "interp.json"
    resumen_falso.write_text(json.dumps({"mejor_modelo": "cnn_propia", "medias_validacion_f1_macro": {"ajuste_fino": 0.8, "cnn_propia": 0.9}}))
    cfg["modelo"]["mejor_modelo_desde"] = str(resumen_falso)
    with pytest.raises(ValueError, match="mejor_modelo"):
        exportar.main(cfg)


# --------------------------------------------------------------------------- unidades sin datos ni pesos reales
def _red_pequena():
    import torch

    from src.m2_conduccion import redes

    torch.manual_seed(0)
    return redes.CNNPropia(n_clases=5, bloques=2, ancho_base=4, dropout=0.3).eval()


def test_envoltorio_devuelve_logits_y_los_mapas_del_gap_en_eval():
    import torch

    red = _red_pequena()
    x = torch.randn(1, 3, 32, 32)
    logits, mapas = exportar.EnvoltorioONNX(red)(x)
    esperados, m = red.con_mapas(x)
    assert torch.equal(logits, esperados) and torch.equal(mapas, m)
    assert not exportar.EnvoltorioONNX(red).training                       # exportado en eval()
    torch.testing.assert_close(logits, red.lineal(m.mean(dim=(2, 3))))


def test_exportar_onnx_un_solo_archivo_con_formas_fijas_y_paridad_con_una_red_pequena(tmp_path):
    import onnx
    import onnxruntime as ort
    import torch

    red = _red_pequena()
    ruta = tmp_path / "modelo.onnx"
    exportar.exportar_onnx(red, ruta, tamano=32, opset=17, nombres={"entrada": "entrada", "logits": "logits", "mapas": "mapas"}, dynamo=False, lote=1)
    assert ruta.is_file() and not list(tmp_path.glob("*.data")) and [p.name for p in tmp_path.iterdir()] == ["modelo.onnx"]
    onnx.checker.check_model(onnx.load(str(ruta)))
    s = ort.InferenceSession(str(ruta), providers=["CPUExecutionProvider"])
    assert s.get_inputs()[0].shape == [1, 3, 32, 32]
    assert [o.name for o in s.get_outputs()] == ["logits", "mapas"] and s.get_outputs()[0].shape == [1, 5]
    x = torch.randn(1, 3, 32, 32)
    lo, ma = s.run(["logits", "mapas"], {"entrada": x.numpy()})
    with torch.no_grad():
        lt, mt = red.con_mapas(x)
    np.testing.assert_allclose(lo, lt.numpy(), atol=ATOL)
    np.testing.assert_allclose(ma, mt.numpy(), atol=ATOL)


def test_exportar_onnx_rechaza_un_archivo_con_datos_externos(tmp_path, monkeypatch):
    """Si el exportador dejara un ``.data`` junto al ``.onnx`` la app no podría cargarlo: la etapa debe fallar."""
    (tmp_path / "modelo.onnx.data").write_bytes(b"x")
    with pytest.raises(ValueError, match="externos"):
        exportar.exportar_onnx(_red_pequena(), tmp_path / "modelo.onnx", tamano=32, opset=17,
                               nombres={"entrada": "entrada", "logits": "logits", "mapas": "mapas"}, dynamo=False, lote=1)


def test_normalizar_es_la_formula_de_la_app():
    rgb = np.arange(2 * 2 * 3, dtype=np.uint8) * 20
    x = exportar.normalizar(rgb, 2, [0.5, 0.4, 0.3], [0.25, 0.2, 0.1])
    assert x.shape == (1, 3, 2, 2) and x.dtype == np.float32
    for c in range(3):                                                  # app/lib/clasificar.ts: (v/255 − media[c]) / desviacion[c]
        esperado = (rgb.reshape(4, 3)[:, c] / 255 - [0.5, 0.4, 0.3][c]) / [0.25, 0.2, 0.1][c]
        np.testing.assert_allclose(x[0, c].reshape(-1), esperado, atol=1e-6)


# --------------------------------------------------------------------------- (a) contrato ejecutable de la app
@requiere_real
@requiere_node
def test_meta_pasa_validarMetaM2_y_los_casos_de_archivo_pasan_validarEntradaCaso(exportacion):
    guion = """
    const [ruta, carpeta] = process.argv.slice(1);
    const fs = await import("node:fs");
    const c = await import(process.cwd() + "/app/lib/contratos.ts");
    const meta = c.validarMetaM2(JSON.parse(fs.readFileSync(ruta, "utf8")));
    for (const caso of meta.casos_paridad) {
      if (caso.entrada_archivo) c.validarEntradaCaso(JSON.parse(fs.readFileSync(carpeta + "/" + caso.entrada_archivo, "utf8")), meta.tamano_entrada, caso.entrada_archivo);
    }
    console.log(JSON.stringify({ casos: meta.casos_paridad.length, clases: meta.clases.length }));
    """
    r = subprocess.run([NODE, "--experimental-transform-types", "--no-warnings", "--input-type=module", "-e", guion,
                        str(exportacion["carpeta"] / "meta.json"), str(exportacion["carpeta"])], cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout.strip().splitlines()[-1]) == {"casos": len(exportacion["meta"]["casos_paridad"]), "clases": 5}


@requiere_real
def test_meta_sin_juguete_con_ids_del_conjunto_y_agrupacion_de_jo8(exportacion):
    meta, cfg = exportacion["meta"], exportacion["cfg"]
    assert meta["juguete"] is False and meta["version"] == 2
    assert [c["id"] for c in meta["clases"]] == CLASES == list(config.load_config(cfg["modelo"]["config"])["entrada"]["clases"])
    assert {c["id"]: c["nombre"] for c in meta["clases"]} == cfg["meta"]["etiquetas"]
    agr = config.load_config(RAIZ / "configs/m2/alertas.yaml")["agrupacion"]          # D8, no copiada a mano
    assert meta["grupo_alerta"] == {**{c: "sin_alerta" for c in agr["sin_alerta"]}, **{c: "con_alerta" for c in agr["con_alerta"]}}
    assert meta["grupo_alerta_provisional"] is False                                    # el contrato exige el campo; JO-8 cerró el agrupamiento
    resumen_jo8 = json.loads((RAIZ / "results/data/m2/alertas/resumen.json").read_text(encoding="utf-8"))
    assert meta["umbral_por_defecto"] == resumen_jo8["costo_principal"]["umbral"] == resumen_jo8["umbral_por_costo"]["5"]["umbral"]
    ent = config.load_config(cfg["modelo"]["config"])["entrada"]
    assert meta["media"] == ent["media"] and meta["desviacion"] == ent["desviacion"]
    assert meta["tamano_entrada"] == {"alto": ent["tamano"], "ancho": ent["tamano"]}
    assert meta["preprocesado"] == {"redimensionado": "estirar", "interpolacion": "bilineal", "canales": "RGB", "escala": "0-1",
                                    "normalizacion": "media_desviacion"}
    assert meta["entrada_onnx"] == "entrada" and meta["salidas_onnx"] == {"logits": "logits", "mapas": "mapas"}
    assert meta["archivo_modelo"] == "modelo.onnx"


@requiere_real
def test_aviso_y_modelo_usan_cifras_de_results(exportacion):
    meta = exportacion["meta"]
    f1 = json.loads((RAIZ / "results/data/m2/semillas/ajuste_fino_seed0.json").read_text(encoding="utf-8"))["metricas_prueba"]["f1_macro"]
    assert f"{f1:.3f}".replace(".", ",") in meta["aviso"]
    assert "ResNet-18" in meta["modelo"] and "juguete" not in (meta["aviso"] + meta["modelo"]).lower()


# --------------------------------------------------------------------------- (b) formas del ONNX
@requiere_real
def test_onnx_tiene_entrada_fija_y_las_salidas_del_contrato(exportacion):
    import onnx
    import onnxruntime as ort

    carpeta, meta = exportacion["carpeta"], exportacion["meta"]
    onnx.checker.check_model(onnx.load(str(carpeta / "modelo.onnx")))
    assert [p.name for p in carpeta.iterdir() if p.suffix in {".onnx", ".data"}] == ["modelo.onnx"]      # un solo archivo, sin datos externos
    s = ort.InferenceSession(str(carpeta / "modelo.onnx"), providers=["CPUExecutionProvider"])
    canales = len(meta["pesos_cabeza"][0])
    assert s.get_inputs()[0].name == "entrada" and s.get_inputs()[0].shape == [1, 3, 224, 224]
    nombres = [o.name for o in s.get_outputs()]
    assert nombres == ["logits", "mapas"]
    assert s.get_outputs()[0].shape == [1, 5]
    assert s.get_outputs()[1].shape[:2] == [1, canales] and len(s.get_outputs()[1].shape) == 4
    for caso in meta["casos_paridad"]:
        assert caso["forma_mapas"][0] == canales


# --------------------------------------------------------------------------- (c) paridad ONNX Runtime vs. PyTorch
@requiere_real
def test_paridad_onnx_pytorch_probabilidades_y_mapas_en_cada_caso(exportacion):
    import onnxruntime as ort
    import torch

    carpeta, meta = exportacion["carpeta"], exportacion["meta"]
    red, _ = _red_real(exportacion["cfg"])
    s = ort.InferenceSession(str(carpeta / "modelo.onnx"), providers=["CPUExecutionProvider"])
    assert 1 <= len(meta["casos_paridad"]) <= 3
    for caso in meta["casos_paridad"]:
        x = _tensor(meta, _entrada(carpeta, caso))
        lo, ma = s.run(["logits", "mapas"], {"entrada": x})
        with torch.no_grad():
            lt, mt = red.con_mapas(torch.from_numpy(x))
        pt = torch.softmax(lt, dim=1).numpy()[0]
        e = np.exp(lo[0] - lo[0].max())
        np.testing.assert_allclose(e / e.sum(), pt, atol=ATOL)
        np.testing.assert_allclose(ma, mt.numpy(), atol=ATOL)
        # y lo que declara el meta es lo de PyTorch
        np.testing.assert_allclose(caso["probabilidades"], pt, atol=ATOL)
        np.testing.assert_allclose(np.array(caso["mapas"]).reshape(caso["forma_mapas"]), mt.numpy()[0], atol=ATOL)
        assert caso["clase_predicha"] == int(pt.argmax())
        assert exportacion["resumen"]["paridad"][caso["id"]]["max_dif_probabilidad"] <= ATOL


@requiere_real
def test_casos_de_prueba_con_clases_distintas_y_con_su_imagen_en_ejemplos(exportacion):
    carpeta, meta = exportacion["carpeta"], exportacion["meta"]
    import pandas as pd

    indice = pd.read_csv(RAIZ / "data/processed/m2/indice.csv", dtype=str).set_index("id")
    resumen = exportacion["resumen"]["casos"]
    clases = [resumen[c["id"]]["clase_real"] for c in meta["casos_paridad"]]
    assert len(set(clases)) == len(clases)                                  # una clase distinta por caso
    for c in meta["casos_paridad"]:
        origen = indice.loc[resumen[c["id"]]["id_imagen"]]
        assert origen["split"] == "prueba"                                   # solo imágenes de prueba
        assert (carpeta / "ejemplos" / c["imagen"]).is_file() and c["entrada_archivo"] == f"casos/{c['id']}.json"
    assert {e["archivo"] for e in meta["ejemplos"]} == {p.name for p in (carpeta / "ejemplos").iterdir()}
    assert {p.name for p in (carpeta / "casos").iterdir()} == {Path(c["entrada_archivo"]).name for c in meta["casos_paridad"]}


# --------------------------------------------------------------------------- (d) cabeza y CAM
@requiere_real
def test_pesos_cabeza_son_los_de_la_lineal_y_los_logits_son_W_media_mapas_mas_b(exportacion):
    meta = exportacion["meta"]
    red, _ = _red_real(exportacion["cfg"])
    W, b = red.lineal.weight.detach().numpy(), red.lineal.bias.detach().numpy()
    np.testing.assert_allclose(np.array(meta["pesos_cabeza"]), W, atol=1e-7)          # redondeo de 8 decimales
    np.testing.assert_allclose(np.array(meta["sesgo_cabeza"]), b, atol=1e-7)
    assert W.shape == (5, len(meta["casos_paridad"][0]["mapas"]) // int(np.prod(meta["casos_paridad"][0]["forma_mapas"][1:])))
    for caso in meta["casos_paridad"]:
        mapas = np.array(caso["mapas"], dtype=np.float64).reshape(caso["forma_mapas"])
        np.testing.assert_allclose(np.array(meta["pesos_cabeza"]) @ mapas.mean(axis=(1, 2)) + np.array(meta["sesgo_cabeza"]), caso["logits"], atol=ATOL)
        cam = np.tensordot(np.array(meta["pesos_cabeza"])[caso["clase_predicha"]], mapas, axes=(0, 0))
        np.testing.assert_allclose(cam.reshape(-1), caso["cam_clase_predicha"], atol=ATOL * 10)


@requiere_real
def test_cabeza_es_solo_gap_mas_una_lineal_en_eval():
    """Condición (2) de §3.0: entre ``mapas`` y los logits solo hay media espacial y UNA ``nn.Linear`` (el dropout es identidad en eval)."""
    import torch

    cfg = _cfg()
    red, _ = _red_real(cfg)
    assert not red.training and isinstance(red.lineal, torch.nn.Linear)
    x = torch.randn(1, 3, 224, 224)
    with torch.no_grad():
        logits, mapas = red.con_mapas(x)
        torch.testing.assert_close(logits, red.lineal(mapas.mean(dim=(2, 3))))
        torch.testing.assert_close(red.dropout(mapas.mean(dim=(2, 3))), mapas.mean(dim=(2, 3)))


@requiere_real
def test_cam_coincide_con_grad_cam_con_el_modelo_real(exportacion):
    """Réplica de ``test_m2_cam_coincide_con_grad_cam`` (tests/test_juguetes_app.py) con el ajuste fino real, en float64: para cada clase de
    cada caso, el gradiente de y_c respecto de ``mapas`` es constante e igual a w_c / (H·W) y H·W·Grad-CAM = ReLU(CAM)."""
    import torch

    carpeta, meta = exportacion["carpeta"], exportacion["meta"]
    red, _ = _red_real(exportacion["cfg"])
    red = red.double()
    pesos = np.array(meta["pesos_cabeza"], dtype=np.float64)
    np.testing.assert_allclose(red.lineal.weight.detach().numpy(), pesos, atol=1e-7)
    pesos = red.lineal.weight.detach().numpy().astype(np.float64)               # los del modelo, sin el redondeo de 8 decimales
    comprobados = 0
    for caso in meta["casos_paridad"]:
        x = torch.from_numpy(_tensor(meta, _entrada(carpeta, caso)).astype(np.float64))
        for c in range(len(meta["clases"])):
            logits, mapas = red.con_mapas(x)
            mapas.retain_grad()
            logits[0, c].backward()
            A, grad = mapas.detach().numpy()[0], mapas.grad.numpy()[0]
            h, w = A.shape[1:]
            alfa = grad.mean(axis=(1, 2))
            grad_cam = np.maximum(np.tensordot(alfa, A, axes=(0, 0)), 0.0)
            cam = np.tensordot(pesos[c], A, axes=(0, 0))
            np.testing.assert_allclose(h * w * grad_cam, np.maximum(cam, 0.0), rtol=1e-5, atol=1e-5 * max(np.abs(cam).max(), 1e-12))
            np.testing.assert_allclose(grad, np.broadcast_to((pesos[c] / (h * w))[:, None, None], grad.shape), rtol=1e-9, atol=1e-12)
            red.zero_grad()
            comprobados += 1
    assert comprobados == len(meta["casos_paridad"]) * len(meta["clases"])


# --------------------------------------------------------------------------- (f) mapas = entrada del GAP = layer4 tras su ReLU
@requiere_real
def test_mapas_es_la_salida_de_layer4_y_es_el_tensor_al_que_se_aplica_el_gap(exportacion):
    import torch

    carpeta, meta = exportacion["carpeta"], exportacion["meta"]
    red, _ = _red_real(exportacion["cfg"])
    capturado = {}
    gancho = red.base.layer4.register_forward_hook(lambda m, i, o: capturado.update(layer4=o.detach()))
    x = torch.from_numpy(_tensor(meta, _entrada(carpeta, meta["casos_paridad"][0])))
    with torch.no_grad():
        logits, mapas = exportar.EnvoltorioONNX(red)(x)
    gancho.remove()
    assert torch.equal(mapas, capturado["layer4"])                            # layer4 termina en un BasicBlock: ReLU(out + identidad)
    assert float(mapas.min()) >= 0.0                                          # la ReLU final está aplicada
    assert tuple(mapas.shape) == (1, 512, 7, 7)
    torch.testing.assert_close(logits, red.lineal(mapas.mean(dim=(2, 3))))   # y es lo que entra al GAP


# --------------------------------------------------------------------------- (g) el preprocesado de Python es el de la app
def test_preprocesar_imagen_estira_bilineal_rgb_como_pil():
    from PIL import Image

    rng = np.random.default_rng(0)
    img = Image.fromarray(rng.integers(0, 256, (90, 160, 4), dtype=np.uint8), "RGBA")      # ni cuadrada ni RGB
    sal = exportar.preprocesar_imagen(img, 32)
    esperado = np.asarray(img.convert("RGB").resize((32, 32), Image.Resampling.BILINEAR), dtype=np.uint8)
    assert sal.shape == (32, 32, 3) and sal.dtype == np.uint8 and np.array_equal(sal, esperado)


@requiere_node
def test_preprocesado_de_python_coincide_con_el_de_la_app_con_un_nivel_de_tolerancia(tmp_path):
    from PIL import Image

    rng = np.random.default_rng(1)
    grande = rng.integers(0, 256, (300, 400, 3), dtype=np.uint8)
    guion = """
    const [entrada, salida] = process.argv.slice(1);
    const fs = await import("node:fs");
    const { pathToFileURL } = await import("node:url");  // en Windows, import() exige file:// (no «C:\…»)
    const { redimensionarBilineal } = await import(pathToFileURL(process.cwd() + "/app/lib/imagen.ts").href);
    const crudo = JSON.parse(fs.readFileSync(entrada, "utf8"));
    const rgb = Uint8ClampedArray.from(crudo.rgb);
    const sal = redimensionarBilineal({ rgb, alto: crudo.alto, ancho: crudo.ancho }, 224, 224);
    fs.writeFileSync(salida, JSON.stringify(Array.from(sal)));
    """
    (tmp_path / "in.json").write_text(json.dumps({"rgb": grande.reshape(-1).tolist(), "alto": 300, "ancho": 400}))
    r = subprocess.run([NODE, "--experimental-transform-types", "--no-warnings", "--input-type=module", "-e", guion,
                        str(tmp_path / "in.json"), str(tmp_path / "out.json")], cwd=RAIZ, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    app = np.array(json.loads((tmp_path / "out.json").read_text()), dtype=np.int16).reshape(224, 224, 3)
    py = exportar.preprocesar_imagen(Image.fromarray(grande), 224).astype(np.int16)
    assert np.abs(app - py).max() <= 1                                          # app/lib/imagen.ts: «±1 nivel por píxel»


# --------------------------------------------------------------------------- resumen
@requiere_real
def test_resumen_registra_hashes_opset_tamanos_paridad_y_tiempos(exportacion):
    res, cfg, carpeta = exportacion["resumen"], exportacion["cfg"], exportacion["carpeta"]
    assert res["tarea"] == "JO-9" and res["modelo"] == "ajuste_fino" and res["precision"] == "float32" and res["device"] == "cpu"
    assert res["sha256_pesos"] == hashlib.sha256(Path(cfg["modelo"]["pesos"]).read_bytes()).hexdigest()
    assert res["sha256_onnx"] == hashlib.sha256((carpeta / "modelo.onnx").read_bytes()).hexdigest()
    assert res["opset"] == cfg["onnx"]["opset"] and res["onnx_bytes"] == (carpeta / "modelo.onnx").stat().st_size
    assert res["meta_bytes"] == (carpeta / "meta.json").stat().st_size
    assert set(res["paridad"]) == {c["id"] for c in exportacion["meta"]["casos_paridad"]}
    for p in res["paridad"].values():
        assert p["max_dif_probabilidad"] <= ATOL and p["max_dif_mapas"] <= ATOL and p["max_dif_logits_cabeza"] <= ATOL
    assert set(res["tiempo_s"]) >= {"exportacion_onnx", "paridad", "total"} and res["tiempo_total_s"] > 0
    assert res["borrados"] == []                                                # carpeta temporal vacía: nada que borrar


# --------------------------------------------------------------------------- (h) escritura y borrado
@requiere_real
def test_la_etapa_solo_escribe_en_la_salida_y_no_toca_lo_versionado(tmp_path):
    def huellas():
        return {p: (p.stat().st_mtime_ns, p.stat().st_size) for c in ("app/public/model", "results", "models") for p in (RAIZ / c).rglob("*") if p.is_file()}

    antes = huellas()
    cfg = _cfg_en(tmp_path)
    assert exportar.main(cfg) == 0
    assert huellas() == antes                                                   # nada nuevo ni cambiado fuera de tmp_path
    escritos = {p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()}
    assert "resultados/resumen.json" in escritos and "app_m2/modelo.onnx" in escritos and "app_m2/meta.json" in escritos
    assert all(r.startswith(("app_m2/", "resultados/")) for r in escritos)


@requiere_real
def test_borra_solo_lo_obsoleto_de_casos_y_ejemplos_y_lo_lista_antes(tmp_path, capsys):
    cfg = _cfg_en(tmp_path)
    app = Path(cfg["salida"]["carpeta_app"])
    (app / "casos").mkdir(parents=True)
    (app / "ejemplos").mkdir()
    (app / "casos" / "caso_9.json").write_text("{}")
    (app / "ejemplos" / "ejemplo_9.png").write_bytes(b"x")
    (app / "LEEME_ajeno.txt").write_text("no es de la etapa")                  # fuera de casos/ y ejemplos/: no se toca
    assert exportar.main(cfg) == 0
    salida = capsys.readouterr().out
    assert not (app / "casos" / "caso_9.json").exists() and not (app / "ejemplos" / "ejemplo_9.png").exists()
    assert (app / "LEEME_ajeno.txt").read_text() == "no es de la etapa"
    res = json.loads(Path(cfg["salida"]["resumen"]).read_text(encoding="utf-8"))
    assert sorted(res["borrados"]) == ["casos/caso_9.json", "ejemplos/ejemplo_9.png"]
    assert "se borrarán" in salida.lower() and "casos/caso_9.json" in salida and "ejemplos/ejemplo_9.png" in salida   # lista impresa


@requiere_real
def test_misma_semilla_misma_exportacion(tmp_path_factory, exportacion):
    otra = tmp_path_factory.mktemp("exportar_m2_repetida")
    cfg = _cfg_en(otra)
    assert exportar.main(cfg) == 0
    a, b = exportacion["carpeta"], Path(cfg["salida"]["carpeta_app"])
    assert (a / "meta.json").read_bytes() == (b / "meta.json").read_bytes()
    assert sorted(p.name for p in (a / "casos").iterdir()) == sorted(p.name for p in (b / "casos").iterdir())
    for p in (a / "ejemplos").iterdir():
        assert p.read_bytes() == (b / "ejemplos" / p.name).read_bytes()


# --------------------------------------------------------------------------- servido (versionado)
def test_lo_versionado_en_la_app_si_es_el_modelo_real_es_coherente_con_su_resumen():
    meta_ruta = RAIZ / "app/public/model/m2/meta.json"
    res_ruta = RAIZ / "results/data/m2/exportar/resumen.json"
    if not res_ruta.is_file():
        pytest.skip("todavía no se corrió run.py m2 --config configs/m2/exportar.yaml")
    meta = json.loads(meta_ruta.read_text(encoding="utf-8"))
    res = json.loads(res_ruta.read_text(encoding="utf-8"))
    assert meta["juguete"] is False
    assert hashlib.sha256((RAIZ / "app/public/model/m2/modelo.onnx").read_bytes()).hexdigest() == res["sha256_onnx"]
    assert len(meta["casos_paridad"]) <= 3


# --------------------------------------------------------------------------- segunda vuelta: ejemplos y casos desde las ORIGINALES del zip
def _zip_png(tmp: Path, nombre: str, imagen, **guardar) -> tuple[Path, str, str]:
    """Zip mínimo con una imagen; devuelve (zip, miembro, sha256 de los bytes de la imagen)."""
    import io
    import zipfile

    buf = io.BytesIO()
    imagen.save(buf, **guardar)
    datos = buf.getvalue()
    ruta = tmp / "mini.zip"
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr(nombre, datos)
    return ruta, nombre, hashlib.sha256(datos).hexdigest()


def _receta() -> dict:
    from src.m2_conduccion import datos

    return datos.validar_preprocesado(config.load_config(RAIZ / "configs/m2/datos.yaml")["preprocesado"])


def test_leer_original_devuelve_rgb_sin_redimensionar_y_verifica_el_sha256(tmp_path):
    from PIL import Image

    img = Image.fromarray(np.random.default_rng(0).integers(0, 256, (30, 50, 3), dtype=np.uint8))
    ruta, miembro, sha = _zip_png(tmp_path, "d/c/a.png", img, format="PNG")
    sal = exportar.leer_original(ruta, miembro, sha, _receta())
    assert sal.mode == "RGB" and sal.size == (50, 30) and np.array_equal(np.asarray(sal), np.asarray(img))
    with pytest.raises(ValueError, match="SHA-256"):
        exportar.leer_original(ruta, miembro, "0" * 64, _receta())


def test_leer_original_aplica_la_orientacion_exif(tmp_path):
    from PIL import Image

    img = Image.fromarray(np.random.default_rng(1).integers(0, 256, (30, 50, 3), dtype=np.uint8))
    exif = Image.Exif()
    exif[0x0112] = 6                                                 # rotar 90°: ancho y alto se intercambian
    ruta, miembro, sha = _zip_png(tmp_path, "d/c/a.jpg", img, format="JPEG", exif=exif)
    assert exportar.leer_original(ruta, miembro, sha, _receta()).size == (30, 50)


def test_leer_original_sin_zip_dice_como_obtenerlo(tmp_path):
    with pytest.raises(FileNotFoundError, match="descargar_m2.py"):
        exportar.leer_original(tmp_path / "no_existe.zip", "x", "0" * 64, _receta())


@requiere_real
def test_ejemplos_y_casos_salen_de_las_originales_del_zip(exportacion):
    import zipfile

    import pandas as pd
    from PIL import Image, ImageOps

    carpeta, meta, cfg = exportacion["carpeta"], exportacion["meta"], exportacion["cfg"]
    origen = pd.read_csv(RAIZ / "data/processed/m2/origen.csv", dtype=str, keep_default_na=False).set_index("id")
    indice = pd.read_csv(RAIZ / "data/processed/m2/indice.csv", dtype=str).set_index("id")
    ejemplos = exportacion["resumen"]["ejemplos"]
    assert len(ejemplos) == len(meta["ejemplos"]) == 5
    with zipfile.ZipFile(cfg["originales"]["zip"]) as z:
        for e in meta["ejemplos"]:
            r = ejemplos[e["archivo"]]
            fila = origen.loc[r["id_imagen"]]
            assert r["archivo_original"] == fila["archivo_original"] and r["sha256_original"] == fila["sha256_original"]
            crudo = z.read(fila["archivo_original"])
            assert hashlib.sha256(crudo).hexdigest() == fila["sha256_original"]
            import io
            esperada = ImageOps.exif_transpose(Image.open(io.BytesIO(crudo))).convert("RGB")
            png = Image.open(carpeta / "ejemplos" / e["archivo"])
            assert png.mode == "RGB" and png.size == esperada.size == tuple(r["tamano_original"])      # sin redimensionar
            assert np.array_equal(np.asarray(png), np.asarray(esperada))
            assert max(png.size) > meta["tamano_entrada"]["alto"]                                         # mayor que la entrada
            assert str(indice.loc[r["id_imagen"], "split"]) == "prueba"
    for c in meta["casos_paridad"]:
        png = Image.open(carpeta / "ejemplos" / c["imagen"])
        esperado = np.asarray(png.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1)
        assert np.array_equal(_entrada(carpeta, c), esperado)                                             # la entrada es el preprocesado del PNG
        procesada = np.asarray(Image.open(RAIZ / "data/processed/m2" / indice.loc[exportacion["resumen"]["casos"][c["id"]]["id_imagen"], "archivo"]).convert("RGB"))
        assert not np.array_equal(esperado.reshape(224, 224, 3), procesada)                              # y no la imagen de data/processed/


# --------------------------------------------------------------------------- tercera vuelta: solo originales de 640 × 480
def _indice_sintetico(anchos_altos: dict) -> "pd.DataFrame":
    import pandas as pd

    filas = []
    for clase, lista in anchos_altos.items():
        for k, (a, h) in enumerate(lista):
            filas.append({"id": f"{clase[:2]}_{k:03d}", "archivo": f"{clase}/{k}.jpg", "clase": clase, "grupo_duplicado": f"g_{clase}_{k}",
                          "split": "prueba", "ancho": str(a), "alto": str(h)})
    return pd.DataFrame(filas)


def test_el_filtro_de_tamano_se_aplica_antes_del_sorteo():
    """Con 200 candidatas por clase y solo una de 640×480, el sorteo sin filtro casi nunca la elige; con filtro es la única."""
    import pandas as pd

    clases = ["aa", "bb"]
    datos = {c: [(100, 100)] * 200 + [(640, 480)] for c in clases}
    indice = _indice_sintetico(datos)
    sin, _ = exportar.elegir_imagenes(indice, clases, "prueba", 2026, 1, 1)
    assert any(e["id"] != f"{e['clase'][:2]}_200" for e in sin)          # sin filtro sale (casi seguro) otra
    con, _ = exportar.elegir_imagenes(indice, clases, "prueba", 2026, 1, 1, tamano_permitido={"ancho": 640, "alto": 480})
    assert [e["id"] for e in con] == ["aa_200", "bb_200"]
    mismo, _ = exportar.elegir_imagenes(indice, clases, "prueba", 2026, 1, 1, tamano_permitido={"ancho": 640, "alto": 480})
    assert mismo == con                                                  # determinista


def test_una_clase_sin_candidatas_del_tamano_permitido_falla_con_mensaje_claro():
    indice = _indice_sintetico({"aa": [(640, 480)], "bb": [(100, 100)] * 3})
    with pytest.raises(ValueError, match=r"bb.*640.*480"):
        exportar.elegir_imagenes(indice, ["aa", "bb"], "prueba", 2026, 1, 1, tamano_permitido={"ancho": 640, "alto": 480})


def test_la_config_declara_el_tamano_permitido():
    assert _cfg()["originales"]["tamano_permitido"] == {"ancho": 640, "alto": 480}


@requiere_real
def test_todo_ejemplo_y_caso_mide_640x480_y_viene_de_una_fila_que_pasa_el_filtro(exportacion):
    import pandas as pd
    from PIL import Image

    carpeta, meta = exportacion["carpeta"], exportacion["meta"]
    indice = pd.read_csv(RAIZ / "data/processed/m2/indice.csv", dtype=str).set_index("id")
    for e in meta["ejemplos"]:
        r = exportacion["resumen"]["ejemplos"][e["archivo"]]
        assert Image.open(carpeta / "ejemplos" / e["archivo"]).size == (640, 480) == tuple(r["tamano_original"])
        assert (indice.loc[r["id_imagen"], "ancho"], indice.loc[r["id_imagen"], "alto"]) == ("640", "480")
    for c in meta["casos_paridad"]:
        assert Image.open(carpeta / "ejemplos" / c["imagen"]).size == (640, 480)


# --------------------------------------------------------------------------- cuarta vuelta: nada se escribe si algo falla antes
def test_con_el_zip_ausente_la_etapa_falla_antes_de_escribir_en_la_app(tmp_path):
    cfg = _cfg_en(tmp_path)
    cfg["originales"]["zip"] = str(tmp_path / "no_existe.zip")
    with pytest.raises(FileNotFoundError, match="descargar_m2.py"):
        exportar.main(cfg)
    assert not Path(cfg["salida"]["carpeta_app"]).exists() and not Path(cfg["salida"]["resumen"]).exists()


def test_run_py_export_sin_el_zip_conserva_lo_servido(tmp_path, monkeypatch, capsys):
    """`run.py export` (main(None)) en un clon limpio, sin el zip crudo (no versionado): no falla ni toca la app; avisa cómo
    regenerar. Con una config explícita (`run.py m2 --config configs/m2/exportar.yaml`) sí falla (prueba de arriba)."""
    cfg = _cfg_en(tmp_path)
    cfg["originales"]["zip"] = str(tmp_path / "no_existe.zip")
    monkeypatch.setattr(exportar.config_mod, "load_config", lambda _ruta: cfg)
    assert exportar.main(None) == 0
    assert "se conservan" in capsys.readouterr().out
    assert not Path(cfg["salida"]["carpeta_app"]).exists() and not Path(cfg["salida"]["resumen"]).exists()


def test_validar_rechaza_origen_ausente_y_mas_casos_que_clases(tmp_path, monkeypatch):
    cfg = _cfg_en(tmp_path)
    cfg["originales"]["origen"] = str(tmp_path / "no_existe.csv")
    with pytest.raises(FileNotFoundError, match="descargar_m2.py"):
        exportar.validar(cfg)
    cfg = _con_zip_de_relleno(_cfg(), tmp_path)
    cfg["modelo"]["config"] = str(RAIZ / "configs/m2/semillas_ajuste_fino.yaml")
    cfg["casos"]["n"] = 3
    exportar.validar(cfg)                                                     # 3 casos <= 5 clases: válido
    # Con el tope del contrato (3) la rama «más casos que clases» no se alcanza; se sube el tope solo para probarla.
    monkeypatch.setattr(exportar, "MAX_CASOS", 10)
    cfg["casos"]["n"] = 6
    with pytest.raises(ValueError, match="supera las 5 clases"):
        exportar.validar(cfg)


@requiere_real
def test_un_sha256_de_original_incorrecto_falla_sin_escribir_ni_el_onnx(tmp_path):
    import pandas as pd

    cfg = _cfg_en(tmp_path)
    origen = pd.read_csv(cfg["originales"]["origen"], dtype=str, keep_default_na=False)
    origen["sha256_original"] = "0" * 64
    falso = tmp_path / "origen_falso.csv"
    origen.to_csv(falso, index=False)
    cfg["originales"]["origen"] = str(falso)
    with pytest.raises(ValueError, match="SHA-256"):
        exportar.main(cfg)
    assert not Path(cfg["salida"]["carpeta_app"]).exists()                    # ni el ONNX: los originales se verifican antes de escribir
