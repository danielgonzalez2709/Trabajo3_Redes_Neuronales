"""Auditor AN-5: (a) experimento_sha256 se calcula al ESCRIBIR, no al importar (copia temporal); (b) solapamiento de los objetivos."""
import shutil, subprocess, sys, tempfile
from collections import Counter
from datetime import timedelta
from auditor_comun import *

d = Path(tempfile.mkdtemp(prefix="an5ext_")); shutil.copytree(RAIZ / "src", d / "src", ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree(RAIZ / "configs", d / "configs")
codigo = '''
from types import SimpleNamespace as N
from src.m1_demanda import experimento as ex
red = N(evidencia={})
a = ex._documento(red, {}, {})["experimento_sha256"]
open(ex.__file__, "a").write("\\n# edicion durante la corrida\\n")
b = ex._documento(red, {}, {})["experimento_sha256"]
print("mismo proceso y mismo código cargado; huella antes", a[:8], "después de editar el archivo", b[:8], "iguales =", a == b)
'''
r = subprocess.run([sys.executable, "-c", codigo], cwd=d, capture_output=True, text=True); print("(a)", r.stdout.strip() or r.stderr[-300:])
obj = Counter(o + timedelta(days=h) for o in P.origenes_prueba for h in range(1, 31))
print(f"(b) pares (origen, h) por ruta: {sum(obj.values())}; fechas distintas: {len(obj)}; orígenes que pronostican una misma fecha: de {min(obj.values())} a {max(obj.values())}")
n1 = (P.fin_busqueda - P.inicio_entrenamiento).days + 1; n2 = (P.fin_entrenamiento - P.inicio_entrenamiento).days + 1
print(f"    días hasta fin_busqueda {n1}, hasta fin_entrenamiento {n2} (+{100*(n2/n1-1):.1f} %); orígenes de validación {len(P.origenes_validacion)}")
shutil.rmtree(d)
