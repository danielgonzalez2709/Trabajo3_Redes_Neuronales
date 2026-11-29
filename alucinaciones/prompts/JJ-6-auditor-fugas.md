# JJ-6 — prompt literal del orquestador (Opus 5.5) al auditor-fugas (Opus), 2026-11-29

Eres el auditor-fugas de la tarea JJ-6 (M3, evaluación de negocio). Rama `dev/juanjose`. Español. NO hagas commits ni push.
`.venv\Scripts\python` (en Bash `.venv/Scripts/python`, con `export PYTHONIOENCODING=utf-8`). Sin internet. La máquina tiene
~0,8 GB libres: UN solo proceso con torch a la vez; no corras la suite completa (ya está en verde: 1210 pasadas); corre solo
pruebas puntuales o scripts tuyos.

## Qué auditar (adversarial)
Código: `src/m3_recomendacion/negocio.py` (nuevo), `src/m3_recomendacion/experimento.py::main`, `configs/m3/{base,negocio,demo}.yaml`
(bloques `experimento` y `negocio`), `tests/test_negocio_m3.py`. Spec: `docs/spec/partes/juanjose.md` §3.1 (D9, D10), §3.3 (D26–D30)
y núcleo `docs/spec/SPEC.md` §0 y Anexo «Módulo 3» (tarea 3: ninguna interacción de prueba para entrenar; preguntas de negocio).
1. **D26, usuarios nuevos:** que NADA de los 100 usuarios simulados como nuevos quede en lo que ven los modelos: ni filas de train
   ni de validación en el `inter` que reciben popularidad, contenido y red; ni en la popularidad que usa la regla de contenido; ni
   en los índices de id de la red (`mapa_usuarios`), ni en la parada temprana (validación), ni en negativos. Que la popularidad y el
   contenido se recalculen con el train REDUCIDO (no con el completo). Que ninguna estadística calculada con prueba entre a una
   estrategia. Que candidatos = todo el catálogo y que la relevante sea su interacción de prueba.
2. **D28, campaña:** que la tasa de conversión y su intervalo salgan SOLO de validación (nunca de prueba); que el criterio de
   elección del lugar no use resultados de validación ni de prueba (dice usar el top-5 de la red en prueba —las listas, no los
   aciertos— y la demanda de train: juzga si eso es aceptable y si la lista de prueba depende de etiquetas de prueba); que la
   «comprobación en prueba» esté separada y no alimente la estimación; que el puntaje de los usuarios de validación excluya solo
   train (D10) y no lo vea el modelo de otra forma. El modelo es `models/m3/red.pt` (entrenado con train y parada temprana en
   validación): di si eso sesga la tasa en validación y si el JSON lo declara.
3. **D27/D29/D30:** que lean resultados de prueba solo para EVALUAR (no para ajustar nada); que la guarda
   `test_ningun_modelo_de_m3_lee_estadisticas_calculadas_con_todas_las_interacciones` de `tests/test_fuga_m3.py` siga vigilando
   `negocio.py` (no se agregó a excepciones; los nombres de archivo viven en la config): comprueba que no se esquivó con trucos.
4. Escribe la(s) prueba(s) que demuestren la ausencia (o presencia) de fuga, de preferencia en `tests/test_fuga_m3.py` o
   `tests/test_negocio_m3.py`: p. ej. mutación (cambiar o borrar las interacciones de train/validación de los nuevos en el `inter`
   original no cambia ninguna métrica de D26; cambiar las de prueba no cambia la tasa de D28 ni la elección del lugar). Si ya existen
   en `test_negocio_m3.py`, verifica que de verdad prueban lo que dicen (prueba de mutantes: rompe a propósito el código en una
   copia temporal o con monkeypatch y comprueba que la prueba falla; no dejes el código roto).

## Entrega
Veredicto: SIN FUGA / FUGA (con la línea exacta y un ejemplo reproducible) / RIESGO (no explotado). Lista de hallazgos con
severidad, archivos y líneas; pruebas agregadas y su salida real; mutantes probados y cuántos detectan las pruebas. No cambies
`negocio.py` salvo que sea imprescindible para una prueba (y entonces dímelo explícitamente).
