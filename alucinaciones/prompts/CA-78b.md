# Prompt CA-78b — implementador (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/implementador.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Python `.venv/bin/python`. Prueba primero
(cada corrección con una prueba que falle antes). **Prohibido `git add`, `git commit`, `git push`, `git stash`, `git checkout`,
`git merge`** (merge de `main` pendiente en el índice). Archivos: `src/viz/figs_m1_operacion.py`, `tests/test_figs_m1_operacion.py`,
`src/m1_demanda/exportar.py`, `tests/test_export_m1.py` y la figura en `results/figures/m1/`. Nada más. **No corras `run.py export`
ni `run.py figures`** (reescriben archivos ajenos de M2/M3): genera solo la figura de M1 con
`.venv/bin/python -c "from src.viz import figs_m1_operacion as f; print(f.generar())"`.

Contexto: encargos `alucinaciones/prompts/CA-7.md` y `CA-8.md`; revisiones `CA-78-revision-spec.md` y `CA-78-revision-calidad.md`
(los hallazgos están abajo). Decisiones vigentes de Camila: el `operacion.json` servido sigue de juguete hasta AN-8 (`--forzar`),
convención `regreso.*`, esquema de los CSV de CA-6 aprobado (`docs/spec/partes/camila.md` §3.6).

## CA-7 (`figs_m1_operacion.py`)
1. (BLOQUEANTE) `cambios_porcentuales` (~148-150): exigir por parámetro ambos escenarios (variación negativa y positiva) y fallar
   con mensaje claro si falta uno o si hay duplicados; hoy, sin el +10 %, `alto` copia el −10 % en silencio. Prueba.
2. (BLOQUEANTE) Nombre del PNG: el de ejemplo se llama `m1_flota_conductores_ejemplo.png`; el de negocio,
   `m1_flota_conductores_30d.png`. Borra el `m1_flota_conductores_30d.png` actual (es el ejemplo con nombre engañoso; no está en
   git). Prueba de ambos nombres.
3. Base nula en sensibilidad (`base == 0`): error explícito en lugar de ZeroDivisionError. Prueba.
4. Pasar un booleano `es_ejemplo` en vez de buscar la subcadena «EJEMPLO»; la prueba comprueba el título renderizado
   (`fig._suptitle` antes de guardar o devolviendo la figura).
5. Columna `variante` presente pero vacía, y faltar `semana_completa` en la nómina: validar columnas al leer, con error claro.
6. Pies de figura sin comillas invertidas de markdown; `FUENTE_NEGOCIO` debe citar el conjunto (Supertransporte, datos.gov.co
   eh75-8ah6) igual que `FUENTE_EJEMPLO`, más los pronósticos de la red (AN-5).
7. Subtítulo de sensibilidad: la variación sale del CSV, no «±10 %» fijo.

## CA-8 (`exportar.py`)
A. (BLOQUEANTE) Texto de ayuda del control `dias_descanso_semana` (~68-69, ~186): «la ley garantiza al menos uno» es una
   afirmación normativa sin cita. Toma la cita del parámetro `dias_descanso_semana` en `configs/m1/operacion.yaml` (su `fuente`,
   verificada en CA-2) y escríbela de forma breve en la ayuda; si el YAML no la trae, quita la afirmación. No inventes normas.
B. `exportar_pronosticos`: no llamarlo desde `exportar`; deja el punto para AN-8 como función documentada con su TODO.
C. `parametros_calibrados`: devolver `(params, calibracion)` por separado en lugar de meter `_calibracion` en el dict.
D. `FACTOR_BORDE` / `FACTOR_SOBRE_BORDE`: derivarlos de `op.EPS` (importado) para que no diverjan.
E. `test_cada_caso_se_reproduce_con_dimensionar`: el docstring dice que es una prueba de ida y vuelta de la representación
   plana; agrega un caso de borde calculado a mano (el de Pasto–Ipiales con tope ρ_r = 1), con la cuenta en el comentario.
F/G. Documenta en el docstring del módulo el alcance de la prueba sin red y que hay demandas fraccionarias en los casos de borde.

Al final: `.venv/bin/python -m pytest -q tests/test_figs_m1_operacion.py tests/test_export_m1.py tests/test_juguetes_app.py` y la
suite completa (`-q`; hay 1 fallo preexistente en `tests/test_export_m3.py`, ajeno). Reporta salida real, qué cambiaste por punto y
la cita usada en A.
