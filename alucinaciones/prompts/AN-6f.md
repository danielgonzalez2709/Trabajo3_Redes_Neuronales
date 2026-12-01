# AN-6f — prompt al documentador (2026-12-01)

Cierra AN-6 en `docs/MEMORIA.md` (≤ 150 líneas EXACTAMENTE como máximo; hoy tiene las que diga `wc -l`: junta o acorta líneas de Andrés si hace falta, nunca
borres información de otros) y marca AN-6 ✅ (1-dic) en `docs/spec/PLAN.md` y en la tabla §4 de `docs/spec/partes/andres.md` (hoy 🟨). No toques nada más.
Datos (no inventes otros; detalle en `andres.md` §3.7):
- Estado, M1 (Andrés, AN-6 ✅, 1-dic): `src/viz/figs_m1_redes.py` → 13 PNG `blog/docs/figures/m1/m1_redes_*.png` (solo lee `results/`, sin torch) y
  `python -m src.m1_demanda.sensibilidad_red` → `results/data/m1/sensibilidad_red.json` (≈ 5 s; el base reproduce `pred_test` con diferencia 0). Pies para AN-9:
  `docs/aportes/figuras_m1_redes.md`. Quita AN-6 de «pendientes» donde aparezca (quedan AN-9 y AN-10, y el PR del núcleo: `perdida.cuantil`, antes de AN-10).
- Decisión: [DECIDIDO, Andrés, 1-dic; `andres.md` §3.7, F1–F13 y G1–G3].
- Aviso: `figs_m1_redes.generar()` solo; `run.py figures` reescribe las de otros (y también genera estas).
- Aviso para AN-9: la curva de validación usa 378 ejemplos con orígenes diarios, no los 9 orígenes (la nota de `hpo_ensayos.json` es inexacta en eso); los 40 orígenes de
  prueba son viernes, así que h y día de la semana van juntos.
- Cacería, candidatos M1: AN-6 (1 Datos y 3 Código, menores; `alucinaciones/evidencias/AN-6/`). Andrés decide todos en AN-10.
- Bitácora (arriba): 2026-12-01 · Andrés · AN-6 ✅: una línea.
Comprueba `wc -l` al final y devuelve el diff resumido.
