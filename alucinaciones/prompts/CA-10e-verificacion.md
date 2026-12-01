# Prompt CA-10e — cazador-alucinaciones (Opus) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/cazador-alucinaciones.md`. Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales,
rama dev/camila, `.venv/bin/python`. Solo lectura del repo (no edites nada, tampoco el registro), sin git, sin `run.py`.
Scripts en el scratchpad del sistema; si encuentras errores, deja tu script y su salida allí y da las rutas.

Verifica de forma independiente el cierre de las hipótesis H-M1-1…10 (CA-10e). Prompt literal: `alucinaciones/prompts/CA-10e.md`
(regla de veredicto) y decisiones de Camila del 1-dic: H-M1-1 «no cumple» solo con perfil plano (razón ≤ 1), «mixta» si todas > 1
y alguna < 1,2; umbrales 1,2 / ±0,10 / MICROBUS < 0,05 % [DECIDIDO]. Archivos: `src/m1_demanda/veredictos.py`,
`configs/m1/veredictos.yaml`, `results/data/m1/eda/{veredictos.json,hipotesis.json}` y la sección 7 de
`blog/secciones/03-m1-datos-descriptivo.md` (ver `git diff`).
1. Recalcula SIN importar `veredictos.py`: los coeficientes de calendario de `RegresionCalendario` (ajustada solo con fechas ≤
   `fin_entrenamiento`, `configs/m1/referencia.yaml`) para festivo, puente, vacaciones, semana_santa, fin_de_anio y día de la semana,
   por ruta; sus signos; y que la evidencia (a) de cada hipótesis coincida con `hipotesis.json` (`resultado`) y la evidencia esperada.
2. Comprueba que el veredicto de cada una sale de la regla escrita (no de otra), y que no entra información de prueba en (b) salvo
   como contraste rotulado (H-M1-8: MASE de prueba por ruta de `results/data/m1/summary.json`).
3. Interpretación de coeficientes: ¿la regresión es sobre log1p y los coeficientes son comparables al «efecto» del enunciado?
   ¿Hay colinealidad evidente (p. ej., puente y festivo, fin_de_anio y vacaciones) que haga engañoso leer signos aislados? Si sí,
   dilo con evidencia (correlación de las columnas en train).
4. Contrasta cada número y afirmación del texto nuevo del blog 03 con los archivos; que en `hipotesis.json` solo cambien `veredicto`
   y `evidencia` frente a `git show HEAD:results/data/m1/eda/hipotesis.json`.
Entrega tabla línea | afirmación | estado | evidencia | corrección, y candidatos a alucinación (categoría, gravedad, origen).
