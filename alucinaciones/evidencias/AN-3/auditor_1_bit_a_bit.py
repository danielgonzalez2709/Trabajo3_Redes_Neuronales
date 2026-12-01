"""Auditor AN-3, ataque 1: reproducibilidad bit a bit (punto 5). Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_1_bit_a_bit.py
Datos reales, configs por defecto (ventana 28), 3 épocas, fin_busqueda; cada hilo/proceso se lanza aparte."""
import hashlib, os, subprocess, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(RAIZ)); os.chdir(RAIZ)
CONFIGS = {"mlp": [], "gru": ["modelo.tipo=gru", "modelo.capas=1", "modelo.unidades=32"],
           "lstm2": ["modelo.tipo=lstm", "modelo.capas=2", "modelo.unidades=32", "perdida.familia=poisson"]}


def preparar(nombre, desorden=False, epocas=3):
    import pandas as pd
    from src.comun.config import apply_overrides, load_config
    from src.m1_demanda import evaluacion as ev, redes as rd
    cfg = apply_overrides(load_config("configs/m1/base.yaml"), CONFIGS[nombre])
    s = ev._entrada_de_ajustar(ev.mascara_observada(pd.read_parquet("data/processed/m1/demanda_diaria.parquet")))
    c = pd.read_parquet("data/processed/m1/calendario.parquet")
    if desorden:
        s, c = s.sample(frac=1, random_state=1), c.sample(frac=1, random_state=2)
    p = ev.construir_particion(cfg)
    red = rd.fabrica_red(cfg, p.fin_busqueda, epocas)
    red.ajustar(s, c)
    return red, p, cfg, s, c


def huella(red, origenes, orden=None):
    import pandas as pd
    ps = {o: red.pronosticar(o, 30, [0.5, .75, .9, .95]) for o in (orden or origenes)}
    b = b"".join(ps[o].drop(columns=["ruta_id", "fecha"]).to_numpy(float).tobytes() for o in origenes)
    return hashlib.sha256(b).hexdigest()[:16]


def pesos(red):
    return hashlib.sha256(b"".join(v.numpy().tobytes() for v in red.red.state_dict().values())).hexdigest()[:16]


if len(sys.argv) > 1:  # hijo: nombre hilos
    import torch
    torch.set_num_threads(int(sys.argv[2]))
    red, p, *_ = preparar(sys.argv[1])
    print(pesos(red), huella(red, p.origenes_validacion))
    sys.exit()

for n in CONFIGS:
    for hilos in (1, 1, 4, 8):
        r = subprocess.run([sys.executable, __file__, n, str(hilos)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        print(f"{n:6s} proceso nuevo, {hilos} hilo(s): pesos y pronóstico {r.stdout.strip()} {r.stderr[-200:]}")
    import numpy as np, random, torch
    torch.set_num_threads(1)
    red, p, *_ = preparar(n); o = p.origenes_validacion; base = huella(red, o)
    torch.manual_seed(99); torch.rand(50); np.random.seed(3); random.seed(4)
    print(f"{n:6s} repetido={huella(red, o) == base} otro_orden_de_origenes={huella(red, o, list(o)[::-1]) == base} "
          f"tras_alterar_RNG={huella(red, o) == base}", end=" ")
    red.red.train(); print(f"dejada_en_train={huella(red, o) == base}", end=" ")
    otra, *_ = preparar(n, desorden=True)
    print(f"filas_desordenadas(serie y calendario)={huella(otra, o) == base}")
    e1 = torch.random.get_rng_state(); red.pronosticar(o[0], 30, [0.5, .75, .9, .95])
    print(f"{n:6s} pronosticar no consume RNG: {torch.equal(e1, torch.random.get_rng_state())}")
    # diferencia numérica 1 vs 4 hilos
    a = red.pronosticar(o[0], 30, [0.5, .75, .9, .95])["punto"].to_numpy()
    torch.set_num_threads(4); r4, *_ = preparar(n); b = r4.pronosticar(o[0], 30, [0.5, .75, .9, .95])["punto"].to_numpy(); torch.set_num_threads(1)
    print(f"{n:6s} 1 vs 4 hilos: dif. relativa máxima del punto = {np.abs(a / b - 1).max():.2e}")
