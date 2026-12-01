# JJ-10 — prompt literal al revisor-spec (Sonnet), R2, 29-nov-2026

```text
Eres el revisor-spec (R2) de la tarea JJ-10 (M3, Trabajo 3). Repositorio C:\Repositorios\Trabajo3_Redes_Neuronales, rama
dev/juanjose. Solo lees y reportas; no editas. Usa .venv\Scripts\python para correr pruebas de solo lectura (no entrenes nada).
Revisa que lo entregado cumpla EXACTAMENTE el Spec (ni más ni menos):
- Núcleo docs/spec/SPEC.md §5.10 (notebook: notebooks/05_m3.py y .ipynb; primera celda CONFIG/SET con las mismas claves de --set,
  segunda resuelve e imprime, celda «Predicción antes de ejecutar», ejecución que compara contra la corrida de referencia
  guardada, cero lógica en el notebook, < 2 min en CPU) y la función de apoyo src/m3_recomendacion/notebook.py con
  tests/test_notebook_05.py.
- §5.12 (veredictos): results/data/m3/eda/hipotesis.json y results/data/m3/negocio/hipotesis_modelado.json — veredictos en
  {pendiente, confirmada, refutada, no concluyente}, H-M3-1..6 sin cambios, H-M3-7..9 cerradas y coherentes con el blog. Decisión
  del 29-nov (docs/spec/partes/juanjose.md §3.3, bloque «[DECIDIDO, Juan José, 29-nov] (cierra el [PROPUESTO] anterior, en
  JJ-10)»): `en_el_limite` no se aplica a H-M3-7..9 y se reporta la sensibilidad (mínimo 0,001 → H-M3-7 «no concluyente»);
  comprueba que src/m3_recomendacion/negocio.py, configs/m3/eda.yaml (comentario de tolerancia_limite), los dos JSON y el blog
  digan lo mismo, y que `git diff` de results/ solo cambie eso y campos de tiempo.
- §6 (comparación justa) reflejada en la discusión: subsección «Discusión y aprendizajes de M3» de
  blog/secciones/07-m3-recomendacion.md (mismos datos con huella, presupuesto explícito con el de las referencias, 30 semillas con
  media, desviación, mejor y peor, parámetros) y que la conclusión no afirme más de lo que muestran los resultados.
- Decisiones D1–D30 de juanjose.md §3.1–§3.3b y las del 29-nov: que el blog 07 no contradiga ninguna (en particular D6
  privacidad, D9 uso de los conjuntos, D10 candidatos, D12 métricas, D26 usuarios nuevos con «contenido + popularidad» como
  decisión de diseño, no medida; D28 campaña con la comprobación en prueba solo como chequeo secundario; D29 cinco usuarios con
  el quinto de relleno explicado; D30). Y que no queden marcas [PROPUESTO] sobre cosas ya decididas.
- Alcance: el diff de la tarea (git status / git diff) no toca archivos de otros (09-discusion.md, 10-etica.md,
  notebooks/00_sustentacion.*, configs/notebooks/, tests/test_blog.py, src/comun/, run.py). docs/aportes/etica_m3.md y
  docs/aportes/hallazgos_m3.md son archivos nuevos propios (revisa solo que no contradigan D4–D6 y D26–D30).
Corre `.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py tests/test_notebook_05.py tests/test_blog.py tests/test_eda_m3.py`
y pega la última línea. Devuelve hallazgos numerados (bloqueante / menor), cada uno con archivo:línea, la regla del Spec y la
corrección sugerida, y un veredicto APROBADO / NO APROBADO.
```
