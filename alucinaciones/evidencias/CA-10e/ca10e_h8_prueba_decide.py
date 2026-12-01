"""CA-10e: ¿el MASE de PRUEBA cambia el veredicto de H-M1-8? Contrafactual: se sube el MASE de otra ruta en summary.json (en memoria)."""
import copy, json, sys
from pathlib import Path
R = Path("/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales"); sys.path.insert(0, str(R))
from src.m1_demanda.veredictos import b_regimen, combinar
s = json.load(open(R / "results/data/m1/summary.json")); n = json.load(open(R / "results/data/m1/negocio/resumen.json"))
b = b_regimen(s, n, "11001-15759"); print("real:", b["estado"], "->", combinar("cumple", b["estado"]))
s2 = copy.deepcopy(s); s2["modelos"]["red_gru"]["por_ruta"]["52001-52356"]["mase"]["media"] = 9.9
b2 = b_regimen(s2, n, "11001-15759"); print("contrafactual (solo cambia un MASE de prueba):", b2["estado"], "->", combinar("cumple", b2["estado"]))
