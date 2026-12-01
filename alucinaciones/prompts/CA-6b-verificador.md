# Prompt CA-6b — verificador-matematico (Opus) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/verificador-matematico.md`. Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales,
rama dev/camila, `.venv/bin/python`. No edites el repo ni uses git; trabaja en un directorio temporal propio fuera del repo.
No corras `run.py` ni la suite completa.

Verifica de forma independiente los números de CA-6 en `results/data/m1/negocio/` (`flota_30d.csv`, `nomina_semanal.csv`,
`sensibilidad.csv`, `temporada_alta.csv`, `resumen.json`), producidos por `src/m1_demanda/negocio.py` con las ecuaciones
(1)–(5b) de `src/m1_demanda/operacion.py` (encabezado) y `docs/spec/partes/camila.md` §3.3. Definiciones en
`alucinaciones/prompts/CA-6b.md` (D2, D4–D7). Haz esto SIN importar `negocio.py`: recalcula desde
`results/data/m1/pred_test_red_gru.parquet` (origen 2023-12-01; q0.9 y punto; semana normal 2023-11-20…26 desde el
origen 2023-11-17) y los parámetros resueltos (puedes usar `operacion.calibrar`/`parametros_desde_config` solo para obtener
los parámetros, y luego aplicar tú mismo las fórmulas):
1. Para 3 corredores × 2 variantes: máximos de vehículos y nómina diaria; comprobar a mano 2 días concretos completos
   (despachos ida/regreso, vueltas, k, L, C_serv, nómina).
2. N\* de las semanas completas de la alta (12-11, 12-18, 12-25) y de la semana normal; adicionales = diferencia de
   máximos; que el TOTAL sea la suma de corredores.
3. Sensibilidad: base y 3 filas (demanda +10 %, ocupacion_objetivo −10 %, ausentismo +10 %). Explica analíticamente el
   empate exacto de ocupacion_objetivo, horas_operacion_h y capacidad_pasajeros en vehículos, y por qué
   jornada_efectiva_h, umbral_segundo_conductor_h y tiempo_recorrido_h dan 0 % (escalones); confirma que las dos filas
   con aviso (jornada_efectiva_h +10 %, tiempo_ciclo_h −10 %) violan de verdad una validación del modelo.
4. Que el contraste con lo observado use `y` del mismo horizonte.
Reporta discrepancias con valor esperado vs. obtenido. Veredicto CORRECTO / CON ERRORES.
