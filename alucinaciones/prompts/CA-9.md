# Prompt CA-9 — implementador (Sonnet) — 2026-11-29 — orquesta: Camila

Actúa como el agente definido en `.claude/agents/implementador.md` (léelo primero). Repo
/Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila. Python `.venv/bin/python`. Prueba primero.
**Prohibido `git add`, `git commit`, `git push`, `git stash`, `git checkout`, `git merge`.** No corras `run.py notebooks`,
`run.py export`, `run.py figures` ni la suite completa (reescriben archivos ajenos de M2/M3 o ejecutan el notebook 00 de Daniel).

## Tarea (spec de Camila, CA-9): notebooks 01 (secciones 3–7) y 03 de M1
Aceptación (`docs/spec/partes/camila.md` §4): cada notebook corre en < 2 min en CPU; primera celda de parámetros.

Lee: núcleo `docs/spec/SPEC.md` §4.1 (comandos), §5.10 (notebooks: formato *percent*, primera celda `CONFIG`/`SET`, segunda celda
imprime la config con `config_notebook`, celda markdown «Predicción antes de ejecutar», ejecución que compara contra la corrida de
referencia guardada, **cero lógica en el notebook**) y §5.12 (plantilla común del descriptivo: qué son las secciones 3–7);
`src/comun/notebooks.py` (`config_notebook`, `correr_demo`, `ejecutar`); `notebooks/00_sustentacion.py` y su config
`configs/notebooks/00_sustentacion.yaml` (ejemplo del estilo); `docs/spec/partes/camila.md` §3.3–§3.6; `src/m1_demanda/eda.py`,
`src/m1_demanda/eda_hipotesis.py`, `src/m1_demanda/operacion.py`, `configs/m1/datos.yaml`, `configs/m1/operacion.yaml`; salidas de
referencia en `results/data/m1/eda/` y `results/data/m1/operacion/`.

Archivos tuyos: `notebooks/01_m1_datos.py`, `notebooks/03_m1_operacion.py`, sus `.ipynb` ejecutados, sus configs en
`configs/notebooks/` si hacen falta (sigue el patrón del 00) y `tests/test_notebooks_m1.py`. Si un notebook necesita una función
que hoy no existe, va en `src/m1_demanda/` (tuyo), nunca en `src/comun/` (compartido, solo por PR de Daniel).

1. **01_m1_datos** — el archivo es compartido: las secciones 1–2 de la plantilla son de Daniel (aún no escritas). Crea el notebook con
   un encabezado y, para 1–2, solo celdas markdown con el título de cada sección y «pendiente: Daniel (DA-11)», sin contenido.
   Secciones 3–7 (Camila): primera celda de parámetros (`CONFIG = "configs/m1/datos.yaml"` o la que use `run.py m1-eda`, `SET = {}`),
   config impresa, «Predicción antes de ejecutar», ejecución del descriptivo con salida a un directorio temporal (no reescribas
   `results/` versionado), y celdas que muestran, por sección, las tablas y figuras que ya genera `src/` y la comparación contra
   las salidas versionadas de `results/data/m1/eda/` (p. ej. `hipotesis.json`: mismas hipótesis y resultados). Solo llamadas a
   `src/`, nada de cálculo en el notebook.
2. **03_m1_operacion** — dimensionamiento de flota y conductores. Parámetros: `CONFIG = "configs/m1/operacion.yaml"` y
   `SET = {"operacion.ocupacion_objetivo": 0.8}` como ejemplo de cambio en vivo (mismas claves que `--set`). Config impresa;
   «Predicción antes de ejecutar» con guía (p. ej. «si sube la ocupación objetivo, bajan despachos, vehículos y conductores»);
   ejecución de `run.py m1-operacion` (o su `main`) con salida temporal; comparación contra `results/data/m1/operacion/resumen.json`
   (máximo diario por corredor, N\* de semanas completas, multiplicadores) mostrando cuánto cambió con el `SET`; figura de flota
   y conductores del ejemplo. Una celda markdown dice que la parte de los 30 días pronosticados y la sensibilidad se agrega con CA-6.
3. Genera y ejecuta **solo tus dos notebooks** con `src.comun.notebooks.ejecutar(Path("notebooks/01_m1_datos.py"))` y lo mismo con
   el 03; mide el tiempo de cada uno (< 2 min) y repórtalo. Comprueba con `git status` que no quedaron reescritos archivos de
   `results/`, `app/` ni `blog/`; si alguno cambió por tu ejecución, dilo (no lo reviertas con git).
4. `tests/test_notebooks_m1.py`: la primera celda de código de cada fuente define `CONFIG` y `SET`; la segunda llama a
   `config_notebook`; existe la celda «Predicción antes de ejecutar»; las claves de `SET` existen en la config (usa el mismo
   cargador; clave inexistente = error); no hay `def`/bucles de cálculo en las celdas (cero lógica, verificación simple).
5. Corre `.venv/bin/python -m pytest -q tests/test_notebooks_m1.py tests/test_operacion_m1.py tests/test_eda_m1.py`.

Reporta: estructura de cada notebook (celdas), tiempos medidos, salida real de pytest, `git status` final y cualquier función nueva
en `src/`.
