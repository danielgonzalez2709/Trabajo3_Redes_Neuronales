# AN-5c — prompts literales del orquestador (Opus 5.5), 2026-11-30 (sobre el commit de las correcciones AN-5b)

Reglas comunes: **AN-5** de M1, rama `dev/andres`, último commit. Solo lectura del repositorio: no edites, no hagas commits, checkout, stash, reset ni merge. Python `.venv/bin/python`. Temporales con `mktemp -d`, sin heredocs hacia `/tmp`. **Nunca evalúes la prueba
real** (no corras `run.py m1` con datos de `data/processed/m1/`, ni métricas de orígenes de 2023): solo sintéticos y copias. No corras la suite completa. No afirmes nada (sobre todo «la prueba X falla») sin ejecutarlo y pegar la salida.
Fuentes: `alucinaciones/prompts/AN-5.md` (§2 T1–T10, §3, §4, respuestas E1–E3), `AN-5a.md` y `AN-5b.md` (precisiones, ganan), `docs/spec/partes/andres.md` §3.1, §3.3–§3.5, `docs/spec/SPEC.md` §4.1, §5.3, §5.9, §6; Anexo M1 tareas 6–8 y comparación justa. Código:
`src/m1_demanda/experimento.py`, `tests/test_experimento_m1.py`, `configs/m1/{experimento,demo}.yaml`.

## Al `revisor-spec`
Comprueba T1–T10, E1–E3, la interfaz §3, cada prueba de §4 y cada precisión de AN-5a/AN-5b: cumple / no cumple → archivo:línea. Además: la lista prohibida no cambió (`git diff 003d862 HEAD --stat`); `demo.yaml` sigue sirviendo a `redes.py`; núcleo §5.3 (contrato de
`pred_test_*`: columnas, tipos frente a los `pred_test_*` de Camila, que sí puedes abrir solo para ver su esquema) y §5.9 (formato de `summary.json`, `semillas/`, `curvas/`, `arquitectura/`); cambios en vivo del núcleo §4.1 con `run.py m1 --config configs/m1/demo.yaml --set …`.
Entrega: APROBADO o RECHAZADO, bloqueantes y menores.

## Al `revisor-calidad`
Claridad para explicarlo y modificarlo en la sustentación (Andrés es principiante), tamaño (1 000+ líneas: ¿sobra algo?), una función = un paso, duplicación, docstrings ciertos, errores útiles, pruebas frágiles o que no pueden fallar, tiempo de las pruebas, riesgos del borrado en
`limpiar_demo`, candados y concurrencia. No propongas cambiar decisiones [DECIDIDO]. Ejecuta `pytest tests/test_experimento_m1.py`. Entrega: APROBADO o RECHAZADO, bloqueantes y menores con archivo:línea y el cambio mínimo.

## Al `auditor-fugas`
Audita T1, T3, T5, T9 y E1–E2 con sintéticos (puedes usar los datos reales SOLO recortados a <= 2022-12-31 y solo para curvas de validación). Puedes escribir únicamente en `alucinaciones/evidencias/AN-5/` (guiones y salidas, rutas relativas). Preguntas: (1) ¿algo de la prueba influye en épocas, pesos,
respaldo, estandarización, k, elección de `mejor_red` o en qué semillas entran al resumen? (2) ¿la red final usa objetivos > `fin_entrenamiento` o pronostica con datos > origen, también la `RedGuardada` cargada del `.pt`? (3) ¿la escala de MASE y `mase_12m` son las de A2/A4 en cada nivel (TODAS, ruta, tramo, día)?
(4) ¿las guardas T3 y la evidencia T9 se pueden eludir con `--set`, rutas, run_ids, n_semillas, carpetas, archivos editados a mano, JSON de otra máquina o el modo en vivo? ¿una corrida en vivo puede hacerse pasar por oficial o pisarla? (5) ¿hay estado entre semillas o procesos (orden, RNG global, hilos)? La semilla k debe dar lo mismo sola, después de otras, en otro
proceso y tras reanudar. (6) ¿el avance, los errores o los archivos intermedios muestran métricas de prueba antes de tiempo? (7) Planta ≥ 25 mutaciones propias (no las de los informes) y di cuáles sobreviven a `tests/test_experimento_m1.py`. (8) ¿qué debe declararse sobre la comparación con las referencias (presupuesto, semillas 2026–2030,
época con 3 meses menos, `mejor_red` elegida en validación, dependencia entre orígenes)? Entrega: SIN FUGA o FUGA, tabla de mutaciones, bloqueantes y no bloqueantes con evidencia ejecutada, y lista de comprobaciones para después de la corrida real.
