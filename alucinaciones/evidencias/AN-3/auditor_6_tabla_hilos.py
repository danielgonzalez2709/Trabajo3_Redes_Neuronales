"""Auditor AN-3, 2.ª vuelta: tabla de hilos (1, 4 y 8 por OMP_NUM_THREADS y por set_num_threads), main completo, config por defecto (tope 60 épocas).
Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_6_tabla_hilos.py"""
import contextlib, hashlib, io, json, os, subprocess, sys, tempfile, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ)); os.chdir(RAIZ)
X = {"mlp": [], "gru": ["modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=32"], "lstm": ["modelo.tipo=lstm", "modelo.capas=2", "modelo.unidades=32"]}
if len(sys.argv) > 1:
    import torch
    from src.comun.config import apply_overrides, load_config
    from src.m1_demanda import redes as rd
    n, h = sys.argv[1], int(sys.argv[2])
    if sys.argv[3] == "set": torch.set_num_threads(h)
    fuera = torch.get_num_threads(); guardada = []; f = rd.fabrica_red
    rd.fabrica_red = lambda *a, **k: guardada.append(f(*a, **k)) or guardada[-1]
    t = time.time()
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        rd.main(apply_overrides(load_config("configs/m1/base.yaml"), [*X[n], "entrenamiento.max_epocas=60", f"salida.carpeta={d}"]))
        v, c = json.loads(Path(d, f"validacion_red_{n}.json").read_text()), json.loads(Path(d, f"curvas/red_{n}.json").read_text())
    p = hashlib.sha256(b"".join(x.numpy().tobytes() for x in guardada[0].red.state_dict().values())).hexdigest()[:12]
    print(f"{n:4s} hilos por fuera={fuera} ({sys.argv[3]}): época={v['mejor_epoca']} parada={v['epoca_parada']} MASE={v['metricas']['TODAS']['mase']!r} pesos={p} curva={hashlib.sha256(json.dumps([c['perdida_train'], c['perdida_val']]).encode()).hexdigest()[:12]} ({time.time() - t:.0f} s)"); sys.exit()
for n in sys.argv[1:] or X:
    for h, via in ((1, "omp"), (4, "omp"), (8, "omp"), (8, "set")):
        r = subprocess.run([sys.executable, __file__, n, str(h), via], capture_output=True, text=True, stdin=subprocess.DEVNULL, env={**os.environ, **({"OMP_NUM_THREADS": str(h)} if via == "omp" else {})})
        print(r.stdout.strip() or r.stderr[-300:], flush=True)
