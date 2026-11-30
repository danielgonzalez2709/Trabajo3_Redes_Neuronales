# Prompt CA-8 — implementador (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/implementador.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Python `.venv/bin/python`. Prueba primero.
**Prohibido `git add`, `git commit`, `git push`, `git stash`, `git checkout`, `git merge`** (hay un merge de `main` pendiente en el
índice: no lo toques). En paralelo otro agente crea `src/viz/figs_m1_operacion.py`: no lo toques.

## Tarea (spec de Camila, CA-8): exportación de parámetros y casos de paridad de `dimensionar()` para la app
Lee: núcleo `docs/spec/SPEC.md` §4.1 (`run.py export`), §5.4 (operación y «Exportación a la app [DECIDIDO, Daniel, 24-nov, DA-5]»);
`docs/spec/partes/camila.md` §2 y §4 (CA-8); el validador ejecutable `app/lib/contratos.ts` (`OperacionJson`, `validarOperacion`,
`validarCoherenciaM1`, tipos `CasoOperacion`); el archivo de juguete actual `app/public/model/m1/operacion.json` (formato
de referencia, es provisional); `src/m1_demanda/operacion.py` (la `dimensionar()` real y `parametros_desde_config`) y
`configs/m1/operacion.yaml`; como ejemplo de exportador, `src/m3_recomendacion/exportar.py`; cómo lo llama la CLI:
`src/comun/cli.py` (`_export` llama `src.m1_demanda.exportar:main(None)`).

Archivos tuyos: `src/m1_demanda/exportar.py` (nuevo), `tests/test_export_m1.py` (nuevo) y `app/public/model/m1/operacion.json`
(generado). **No toques** `app/lib/`, `app/tests/`, `src/comun/`, `run.py` ni `app/public/model/m1/pronosticos.json` (lo exporta
Andrés en AN-8; deja en `exportar.py` un punto claro donde él agregará los pronósticos, sin implementarlo).

1. `operacion.json` desde el YAML calibrado (los mismos valores que usa `dimensionar`, incluidos los calibrados al ejecutar
   como `fraccion_demanda_en_origen`, capacidades efectivas, `multiplicador_ocupacion` por ruta y la composición por clase solo
   con train): cada parámetro `{valor, unidad, fuente | supuesto: true, nota?}` (una de las dos), agrupados en `globales`,
   `por_ruta[ruta_id]`, `por_clase[clase]`, `composicion_clases[ruta_id][clase]` (suma 1). `funcion` = nombre de la función
   real. Sin `juguete: true`. **Obligatorios** `globales.ocupacion_objetivo` y `globales.cuantil` como parámetro y como
   control. Controles útiles para la demo en vivo (ocupación, cuantil, ausentismo, días de descanso, jornada efectiva, horas
   de operación), con `ayuda` en español claro.
2. `casos_paridad[]` = `{entrada: {ruta_id, fecha, demanda, parametros (planos {ref: valor})}, salida: {despachos, vehiculos,
   conductores, pasos?}}` calculados con la `dimensionar()` de Python. Ojo: `dimensionar` necesita la ruta de regreso (flota del
   corredor, piernas): decide cómo representarlo dentro del contrato vigente (p. ej. demanda del regreso en `parametros` o
   casos por pares) y explícalo; si el contrato de `contratos.ts` no permite expresarlo, **no lo cambies**: repórtalo como
   decisión para Camila y Daniel. Cubre: las 6 rutas, demanda 0, un sentido vacío, ρ·m_r con tope 1 (p. ej. ρ = 0,8 en Pasto–
   Ipiales), ausentismo y días de descanso distintos, valores en el borde del redondeo (ε = 1e-9).
3. Pruebas en `tests/test_export_m1.py`: el JSON pasa las mismas reglas que `validarOperacion` que puedas comprobar en Python
   (fuente XOR supuesto, composición suma 1, obligatorios presentes, refs de controles existen); cada caso de paridad se
   reproduce llamando a `dimensionar()`; el archivo versionado es igual a una exportación nueva; `main(None)` corre sin red.
4. Si hay node disponible (`app/node_modules`), corre `npm test` en `app/` y reporta el resultado. **Esperado:** la prueba de
   paridad de la app puede fallar porque `app/lib/dimensionar.ts` todavía es la fórmula de juguete (DA-6 de Daniel). En ese
   caso **no edites la app**: reporta qué pruebas fallan y por qué, para que Camila decida con Daniel.
5. Corre `.venv/bin/python run.py export` y `.venv/bin/python -m pytest -q` (hay 2 fallos preexistentes en
   `tests/test_export_m3.py`, ajenos a esta tarea).

Prohibido inventar valores: todo sale del YAML o de la calibración. Reporta: estructura del JSON (resumen), cómo resolviste el
regreso en la paridad, salida real de pytest, `run.py export` y `npm test`, decisiones para Camila.
