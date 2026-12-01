# AN-6d — prompts de revisión (2026-12-01). Solo lectura: no editar, no commits, temporales fuera del repo y borrados al terminar.

Contexto común: rama `dev/andres-an6`, carpeta actual, Python `.venv/bin/python` (`PYTHONPATH=.`). Especificación: `alucinaciones/prompts/AN-6.md` (F1–F13 y
aclaraciones G1–G3, que mandan; el núcleo NO se toca), `AN-6a.md`, `AN-6b.md` y `AN-6c.md`. Archivos: `src/viz/figs_m1_redes.py`,
`tests/test_figs_m1_redes.py`, `src/m1_demanda/sensibilidad_red.py`, `tests/test_sensibilidad_red_m1.py`, `results/data/m1/sensibilidad_red.json`,
`blog/docs/figures/m1/m1_redes_*.png`, `docs/aportes/figuras_m1_redes.md`. No corras `run.py figures` ni la suite completa; nada de bucles con `pgrep -f`
(se encuentran a sí mismos). Si generas figuras, a una carpeta temporal con `generar(carpeta_figuras=…)`. Antes de afirmar qué hace un código, léelo
(p. ej. `src/comun/cli.py:_figures` recorre TODOS los `src/viz/figs_*.py`).

## 1. revisor-spec
Comprueba, punto por punto, F1–F13, F8, F9, F10, las reglas de §1 y las aclaraciones; el Anexo (figuras mínimas de M1 que son de Andrés y las cuatro comunes por
cada red final); y que no haya ni más ni menos. Verifica `git diff main --stat`: nada fuera de lo permitido. Mira TODAS las PNG con Read. Comprueba con tus
propias mutaciones (en una copia temporal fuera del repo) que las pruebas de F2, F3, F4, F5, F6, F12 y «mejor red / origen leídos» fallan cuando deben.
Veredicto APROBADO / NO APROBADO con hallazgos bloqueantes y menores (archivo:línea).

## 2. revisor-calidad
Legibilidad, estructura, duplicación, funciones largas, nombres, pruebas que no pueden fallar, facilidad para explicarlo y modificarlo en la sustentación. Considera
los 844+ renglones de `figs_m1_redes.py`. Veredicto con bloqueantes y recomendados (archivo:línea y cambio mínimo).

## 3. auditor-entregables
Recorre el Anexo (SPEC, líneas 600–650 y 785–830). Para CADA red final (GRU y MLP): diagrama de arquitectura, curvas de aprendizaje, búsqueda, comparación entre
modelos; y del módulo: pronóstico vs. real con banda por ruta, error por horizonte para cada modelo. Di archivo y si cumple cada palabra de la exigencia
(«capas, dimensiones de entrada y salida, funciones de activación y número de parámetros entrenables», «señalando dónde actuó la parada temprana», …). Luego
recalcula TÚ, desde `results/`, cada cifra de títulos, ejes, leyendas, pies y de `docs/aportes/figuras_m1_redes.md`, y da una tabla cifra → archivo:clave → coincide o no.
Comprueba también cada frase cualitativa («por encima», «mayor dispersión», «se traslapan»). Comprueba que los bloques `::: figura` cumplen `blog/hooks/reporte.py`.

## 4. Segunda vuelta (tras AN-6e; contexto común igual)
- **revisor-spec:** comprueba que tu bloqueante (F3) y tus menores están resueltos (lee el código y mira las dos PNG de arquitectura contra
  `redes.RedDemanda.forward`), que nada de lo aprobado se rompió (compara las otras 11 PNG) y lee `docs/spec/partes/andres.md` §3.7 y el bloque AN-6 de
  `alucinaciones/registro.md`: cada afirmación contra el código y los datos. Veredicto.
- **revisor-calidad:** comprueba los 3 bloqueantes y los recomendados que AN-6e aplicó, y que el refactor no dejó código muerto ni pruebas que no pueden
  fallar (plántales mutaciones en una copia temporal fuera del repo). Veredicto.

## 5. Comprobación final (tras AN-6g; contexto común igual). Solo el cambio `git diff 63e8a05..HEAD`
- **revisor-spec:** `dias_fuera_de_train` (definición, cifras contra `alucinaciones/evidencias/AN-6/combinaciones_calendario_salida.txt` y recalculadas por ti), el resto del JSON igual al de 63e8a05,
  los pies de F3 y F12, la frase de lectura de F12 en docs/aportes, `andres.md` §3.7, `MEMORIA.md` y `PLAN.md` en lo de AN-6 (cada afirmación). Veredicto.
- **revisor-calidad:** tu bloqueante (prueba de la guarda de rutas; planta el mutante), los recomendados 2–6 y el código de AN-6g. Veredicto.
