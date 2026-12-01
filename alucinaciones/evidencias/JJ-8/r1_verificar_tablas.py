"""JJ-8 R1 (verificador-matematico): cifras y afirmaciones de las tablas de blog/secciones/02-fundamentos-comunes.md frente al
codigo y las configs reales. M1 se lee de origin/dev/andres (git show, local, sin red); M2 y M3 del arbol de trabajo.

Uso (desde la raiz del repo): .venv/Scripts/python alucinaciones/evidencias/JJ-8/r1_verificar_tablas.py
"""
import json
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, ".")
RAMA = "origin/dev/andres"
BLOG = Path("blog/secciones/02-fundamentos-comunes.md").read_text(encoding="utf-8")
DOL = chr(36)
BS = chr(92)  # barra invertida (el LaTeX del blog)
fallas = []


def ok(cond, msg):
    print(("OK    " if cond else "FALLA ") + msg)
    if not cond:
        fallas.append(msg)


def git_show(ruta):
    return subprocess.run(["git", "show", RAMA + ":" + ruta], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def sci4(v):
    m, e = format(v, ".3e").split("e")
    return m.replace(".", "{,}") + BS + "times10^{" + str(int(e)) + "}"


def dec3(v):
    return format(v, ".3f").replace(".", "{,}")


commit = subprocess.run(["git", "rev-parse", "--short", RAMA], capture_output=True, text=True).stdout.strip()
print("M1 desde", RAMA, commit)
m1_base = yaml.safe_load(git_show("configs/m1/base.yaml"))
m1_gru = yaml.safe_load(git_show("configs/m1/red_secuencial.yaml"))
m1_mlp = yaml.safe_load(git_show("configs/m1/red_mlp.yaml"))
m1_exp = yaml.safe_load(git_show("configs/m1/experimento.yaml"))
redes_m1 = git_show("src/m1_demanda/redes.py")
m2_cnn = yaml.safe_load(Path("configs/m2/cnn_propia.yaml").read_text(encoding="utf-8"))
m2_af = yaml.safe_load(Path("configs/m2/ajuste_fino.yaml").read_text(encoding="utf-8"))
m3 = yaml.safe_load(Path("configs/m3/base.yaml").read_text(encoding="utf-8"))

print("\n== Redes finales")
ok(m1_exp["experimento"]["redes"] == ["configs/m1/red_mlp.yaml", "configs/m1/red_secuencial.yaml"], "M1 finales: " + str(m1_exp["experimento"]["redes"]))
ok(m1_gru["modelo"]["tipo"] == "gru" and m1_gru["modelo"]["capas"] == 2 and m1_mlp["modelo"]["tipo"] == "mlp", "M1: red_secuencial = GRU de 2 capas; red_mlp = MLP")

print("\n== Tabla fc-optimizadores (valor real -> forma del blog -> aparece en el blog)")
filas = [
    ("M1 red_gru lr", m1_gru["entrenamiento"]["lr"]), ("M1 red_gru lambda", m1_gru["regularizacion"]["weight_decay"]),
    ("M1 red_mlp lr", m1_mlp["entrenamiento"]["lr"]), ("M1 red_mlp lambda", m1_mlp["regularizacion"]["weight_decay"]),
    ("M2 CNN lr", m2_cnn["hiperparametros"]["lr"]), ("M2 CNN lambda", m2_cnn["hiperparametros"]["weight_decay"]),
    ("M2 AF lr cuerpo", m2_af["hiperparametros"]["lr"]),
    ("M2 AF lr cabeza", m2_af["hiperparametros"]["lr"] * m2_af["hiperparametros"]["factor_lr_cabeza"]),
    ("M2 AF lambda", m2_af["hiperparametros"]["weight_decay"]),
    ("M3 lr", m3["entrenamiento"]["lr"]), ("M3 lambda", m3["regularizacion"]["weight_decay"]),
    ("M3 MF lambda", m3["mf_als"]["hiperparametros"]["regularizacion"]),
]
for nombre, v in filas:
    s = sci4(float(v))
    ok(s in BLOG, nombre + ": " + repr(v) + " -> " + s)
fac = m2_af["hiperparametros"]["factor_lr_cabeza"]
ok(dec3(fac) + " " + BS + "times" in BLOG, "factor lr cabeza " + repr(fac) + " -> 4,602")
ok(m1_gru["entrenamiento"]["optimizador"] == "adam" and m1_mlp["entrenamiento"]["optimizador"] == "sgd", "M1: GRU con adam, MLP con sgd")
ok(m2_cnn["hiperparametros"]["optimizador"] == "adamw" and m2_af["hiperparametros"]["optimizador"] == "adamw", "M2: adamw en las dos")
ok("MOMENTO_SGD = 0.9" in redes_m1 and "momentum=MOMENTO_SGD)" in redes_m1, "M1: momento 0,9 fijo en el codigo, sin nesterov ni dampening")
ok("torch.optim.Adam(grupos, lr=cfg" in redes_m1, "M1: Adam sin betas/eps explicitos (por defecto)")
ok("[red.theta_ruta], " in redes_m1 and "weight_decay\": 0.0}" in redes_m1, "M1: theta_ruta en un grupo con weight_decay 0")
ok("nn.utils.clip_grad_norm_(self.red.parameters(), " in redes_m1, "M1: recorte sobre red.parameters() (incluye theta_ruta)")

print("\n== Tabla fc-regularizacion: dropout y parada temprana")
for nombre, v in [("M1 MLP", m1_mlp["regularizacion"]["dropout"]), ("M1 GRU", m1_gru["regularizacion"]["dropout"]),
                  ("M2 CNN", m2_cnn["hiperparametros"]["dropout"]), ("M2 AF", m2_af["hiperparametros"]["dropout"]),
                  ("M3", m3["regularizacion"]["dropout"])]:
    ok(DOL + "p = " + dec3(v) + DOL in BLOG or DOL + dec3(v) + DOL in BLOG, "dropout " + nombre + ": " + repr(v) + " -> " + dec3(v))
e = m1_base["entrenamiento"]
ok((e["paciencia"], e["max_epocas"], e["recorte_gradiente"]) == (15, 200, 1.0) and m1_gru["entrenamiento"]["epocas"] is None
   and m1_mlp["entrenamiento"]["epocas"] is None, "M1: paciencia, max, recorte = " + str((e["paciencia"], e["max_epocas"], e["recorte_gradiente"])) + "; epocas null")
ok("recorte_gradiente" not in m1_gru.get("entrenamiento", {}) and "recorte_gradiente" not in m1_mlp.get("entrenamiento", {}),
   "M1: las dos finales heredan recorte 1,0 (no lo pisan)")
ok((m2_cnn["entrenamiento"]["paciencia"], m2_cnn["entrenamiento"]["epocas_max"], m2_af["entrenamiento"]["paciencia"],
    m2_af["entrenamiento"]["epocas_max"]) == (5, 40, 5, 15), "M2: P=5, max 40 (CNN) y 15 (ajuste fino)")
for f in ("configs/m2/semillas_cnn_propia.yaml", "configs/m2/semillas_ajuste_fino.yaml"):
    cfg = yaml.safe_load(Path(f).read_text(encoding="utf-8"))
    ok("entrenamiento" not in cfg and "hiperparametros" not in cfg, f + ": no pisa entrenamiento ni hiperparametros (los hereda)")
ok((m3["entrenamiento"]["paciencia"], m3["entrenamiento"]["max_epocas"]) == (10, 100), "M3: P=10, max 100")
ok(m3["modelo"]["dropout_id"] == 0.2, "M3: dropout de id 0,2")
ok(m2_cnn["hiperparametros"]["aumento"] == "ninguno" and m2_af["hiperparametros"]["aumento"] == "fuerte", "M2: CNN sin aumento; AF fuerte")
fuerte = {"prob_volteo": 0.5, "escala_min": 0.6, "rotacion_grados": 20, "brillo": 0.4, "contraste": 0.4}
ok(m2_af["aumentos"]["fuerte"] == fuerte and m2_af["aumentos"]["relleno"] == "reflection",
   "M2 fuerte: " + str(m2_af["aumentos"]["fuerte"]) + ", relleno " + m2_af["aumentos"]["relleno"])
ok(m2_af["hiperparametros"]["descongelar"] == "todo", "M2 AF: descongelar todo")
ok(m2_af["entrenamiento"]["amp"] and m2_cnn["entrenamiento"]["amp"], "M2: amp true")
busq = json.loads(Path("results/data/m2/referencia/busqueda.json").read_text(encoding="utf-8"))
ok(busq["c_elegido"] == 1e-4, "M2 logistica: C* = " + repr(busq["c_elegido"]))
txt = Path("results/data/m2/summary.json").read_text(encoding="utf-8")
print("   M2 summary: la cadena cuda aparece", txt.count("cuda"), "veces")

print("\n== M3: Adam sobre TODOS los parametros (densas y embeddings)")
import torch  # noqa: E402
from src.m3_recomendacion import red as r3  # noqa: E402
src3 = Path("src/m3_recomendacion/red.py").read_text(encoding="utf-8")
ok("torch.optim.Adam(self.red.parameters(), lr=hp" in src3, "M3: Adam(self.red.parameters(), ...) un solo grupo")
hp = m3["modelo"]
tu = r3.TorreUsuario(5, hp["capas_usuario"], hp["unidades_usuario"], hp["dim_embedding"], 0.25, 10, True)
td = r3.TorreDestino(6, hp["capas_destino"], hp["unidades_destino"], hp["dim_embedding"], 0.25, 10, True)
modelo = r3.DosTorres(tu, td)
nombres = [n for n, _ in modelo.named_parameters()]
print("   parametros:", nombres)
ok(any("embedding" in n for n in nombres) and any("mlp" in n for n in nombres), "parameters() incluye embeddings y capas densas")
opt = torch.optim.Adam(modelo.parameters(), lr=1e-3, weight_decay=3.59e-4)
ok(len(opt.param_groups) == 1 and len(opt.param_groups[0]["params"]) == len(nombres), "un solo grupo con el mismo lambda para todo")
ok(not any(isinstance(m, (torch.nn.BatchNorm1d, torch.nn.LayerNorm)) for m in modelo.modules()), "M3: sin BN ni LayerNorm")
print("   capas M3:", [type(m).__name__ for m in tu.mlp], [type(m).__name__ for m in td.mlp])

print("\nRESUMEN:", "TODO OK" if not fallas else str(len(fallas)) + " FALLAS: " + str(fallas))
