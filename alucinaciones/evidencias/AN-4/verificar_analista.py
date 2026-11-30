"""Recalcula desde results/data/m1/hpo_ensayos.json tres afirmaciones del analista-experimentos (AN-4g). Uso: python alucinaciones/evidencias/AN-4/verificar_analista.py"""
import json
from pathlib import Path

F = json.loads((Path(__file__).resolve().parents[3] / "results/data/m1/hpo_ensayos.json").read_text(encoding="utf-8"))["familias"]
for f, fam in F.items():
    p90 = [(round(e["metricas"]["por_ruta"]["11001-15759"]["cobertura_q0.9"], 4), e["numero"]) for e in fam["ensayos"]]
    print(f, "(a) P90 máximo en 11001-15759 (valor, ensayo):", max(p90))
    print(f, "(b) mejor época <= 5 (ensayo, optimizador, lr):",
          [(e["numero"], e["params"]["entrenamiento.optimizador"], e["params"]["entrenamiento.lr"]) for e in fam["ensayos"] if e["mejor_epoca"] <= 5])
adam = sorted((e for e in F["secuencial"]["ensayos"] if e["params"]["entrenamiento.optimizador"] == "adam"), key=lambda e: e["valor"])
print("(c) cinco mejores secuenciales con Adam (ensayo, lr):", [(e["numero"], round(e["params"]["entrenamiento.lr"], 5)) for e in adam[:5]])
