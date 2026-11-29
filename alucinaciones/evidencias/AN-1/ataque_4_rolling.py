"""Auditor AN-1: ¿por qué cambia regresion_calendario si se alteran datos en (fin, 2023-06-30] con origen 2023-12-01?"""
import sys; sys.path.insert(0, "alucinaciones/evidencias/AN-1")
from ataque_1_perturbacion_exhaustiva import *
from datetime import date
o, fin = P.origenes_prueba[-1], P.fin_entrenamiento
fil = F.between("2023-01-01", "2023-06-30")
a = ajusta("regresion_calendario", fin, S); pa = a.pronosticar(o, 30, Q)
for k in (1.0001, 10, 1000):
    b = ajusta("regresion_calendario", fin, con(S, fil, lambda x: x * k + 1)); pb = b.pronosticar(o, 30, Q)
    print(f"x{k}: dif. máx. punto {np.abs(pa.punto - pb.punto).max():.3e} pasajeros; parámetros iguales:",
          all(np.array_equal(a.parametros()[r][c], b.parametros()[r][c]) for r in a.parametros() for c in a.parametros()[r]))
h = np.arange(1, 31); r = "11001-76001"; t0 = np.full(30, (o - P.inicio_entrenamiento).days)
xa, xb = (m._resumenes_historia(m._v[r][:t0[0] + 1], t0, h) for m in (a, b))
print("dif. por variable [m_corta, m_larga, m_dia]:", np.abs(xa - xb).max(axis=0))
