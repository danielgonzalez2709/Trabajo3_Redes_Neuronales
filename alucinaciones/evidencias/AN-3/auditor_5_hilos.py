"""Auditor AN-3, ataque 5: ¿cuánto cambia el resultado con el número de hilos? main COMPLETO con configs/m1/base.yaml (solo validación), salida en carpeta temporal.
Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_5_hilos.py"""
import contextlib, io, json, os, subprocess, sys, tempfile, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ)); os.chdir(RAIZ)
if len(sys.argv) > 1:
    import torch
    from src.comun.config import apply_overrides, load_config
    from src.m1_demanda import redes as rd
    n, hilos, d = sys.argv[1], int(sys.argv[2]), sys.argv[3]; torch.set_num_threads(hilos)
    extra = {"mlp": [], "gru": ["modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=32"]}[n]
    t = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        rd.main(apply_overrides(load_config("configs/m1/base.yaml"), [*extra, "entrenamiento.max_epocas=60", f"salida.carpeta={d}"]))
    v = json.loads(Path(d, f"validacion_red_{n}.json").read_text())
    print(f"{n} {hilos} hilo(s): mejor_epoca={v['mejor_epoca']} parada={v['epoca_parada']} MASE val={v['metricas']['TODAS']['mase']:.6f} MAE={v['metricas']['TODAS']['mae']:.4f} ({time.time() - t:.0f} s)")
    sys.exit()
for n in ("mlp", "gru"):
    for h in (1, 4, 8, 8):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, __file__, n, str(h), d], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            print(r.stdout.strip() or r.stderr[-300:], flush=True)
