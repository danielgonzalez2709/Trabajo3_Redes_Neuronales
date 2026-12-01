"""Auditor AN-3, 2.ª vuelta: mutaciones 12, 21, 33 y 36 sobre el código corregido (reusa auditor_3_mutaciones.py; la 33 se reajusta a `with hilos_fijos`).
Desde la raíz: .venv/bin/python alucinaciones/evidencias/AN-3/auditor_6_mutaciones.py"""
import sys
from pathlib import Path
t = Path(__file__).with_name("auditor_3_mutaciones.py").read_text(encoding="utf-8")
viejo = t[t.index(' ("caché global por'):t.index(' ("main evalúa la prueba"')]
nuevo = ''' ("caché global por (cfg, fin, semilla) de la red entrenada", [(R, "            entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)\\n            self.perdida_train = [entrenador.epoca() for _ in range(self.epocas)]\\n", "            clave = (str(self.cfg), self._fin, self.semilla, self.epocas)\\n            if clave not in _CACHE:\\n                entrenador = _preparar_entrenador(self.cfg, hasta_fin, tabla, self._fin, self.semilla)\\n                _CACHE[clave] = (entrenador, [entrenador.epoca() for _ in range(self.epocas)])\\n            entrenador, self.perdida_train = _CACHE[clave]\\n"), (R, "class RedM1:", "_CACHE = {}\\n\\n\\nclass RedM1:")]),
'''
assert len(viejo) > 100
t = t.replace(viejo, nuevo)
t = t.replace('"-k", "red_ or', '"-k", "cache or d2_ or en_train_cada or red_ or') if False else t
t = t.replace('"red_ or redes or curva or red_honesta or la_tramposa or sin_red or auditor or caja or en_train_cada or cache or d2_"', '"no_comparten_cache or d2_la_red or en_train_cada"')  # directas: ¿las matan las pruebas nuevas y no las laterales?
sys.argv = [sys.argv[0], *(sys.argv[1:] or ["12", "21", "33", "36"])]
exec(compile(t, __file__, "exec"))
