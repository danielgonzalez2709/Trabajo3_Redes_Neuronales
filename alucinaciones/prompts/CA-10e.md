# Prompt CA-10e — analista-experimentos (Sonnet) — 2026-12-01 — orquesta: Camila

Actúa como `.claude/agents/analista-experimentos.md` (léelo). Repo /Users/softwaresolenium/CoursesExercises/Trabajo3_Redes_Neuronales, rama dev/camila, `.venv/bin/python`.
**Prohibido `git add/commit/push/stash/checkout`.** No corras `run.py export`, `run.py figures`, `run.py m1`, `run.py m1-eda`,
`run.py m2*`, `run.py m3*` ni la suite completa (regeneran artefactos de otros). Otras dos sesiones editan en paralelo otros
archivos de Camila: toca SOLO los archivos que se te asignan. No edites `docs/`, `alucinaciones/registro.md`, `run.py`, `src/comun/`.
No inventes datos: todo número sale de un archivo del repo, citado.

## Tarea: cerrar los veredictos de H-M1-1 … H-M1-10 (plantilla común, núcleo §5.12 sección 7; Anexo, M1: «digan qué hipótesis se confirmaron»)
Hoy las 10 están en `pendiente` en `results/data/m1/eda/hipotesis.json` y en la tabla de la sección 7 del blog
`blog/secciones/03-m1-datos-descriptivo.md` (líneas ~580–612, con dos marcadores «pendiente: Camila (cerrar con AN-5/CA-6)»).
Lee: núcleo `docs/spec/SPEC.md` §5.12; `docs/spec/partes/camila.md` §3.0 y §3.4; `src/m1_demanda/eda_hipotesis.py` y `eda.py`
(cómo se escribe `hipotesis.json`); `src/m1_demanda/referencia.py` (`RegresionCalendario`: variables de calendario y `parametros()`);
`configs/m1/` (config de la referencia); `results/data/m1/summary.json` (métricas de prueba por ruta de GRU, MLP y referencias);
`results/data/m1/pred_test_red_gru.parquet`; `results/data/m1/negocio/resumen.json` (`contraste_observado`); `data/processed/m1/calendario.parquet`.

## Regla de veredicto [PROPUESTO por la orquestadora; Camila la revisa — escríbela tal cual en el docstring y en el blog]
- Cada hipótesis se juzga con (a) su `evidencia_esperada` ya escrita frente a su `resultado` descriptivo (no cambies umbrales ni
  enunciados), y (b) cuando aplique, evidencia de modelado:
  - H-M1-1 a H-M1-5 (calendario): signo del coeficiente de la variable de calendario correspondiente en la `regresion_calendario`
    ajustada SOLO con train (≤ `fin_entrenamiento`), por ruta; y, como contexto, el sesgo relativo medio de la GRU en prueba
    (punto − y)/y en días con y sin la marca. Si la variable no existe en la regresión, dilo y usa solo (a).
  - H-M1-8 (régimen): MASE de prueba por ruta de la GRU y de las referencias (`summary.json`) y el contraste de CA-6 en Bogotá–Sogamoso.
  - H-M1-10 (escala): se confirma o no con (a); como evidencia de modelado basta citar que los modelos normalizan por ruta (cítalo del código).
  - H-M1-6, 7, 9: solo (a) (son de datos).
- `confirmada` si (a) se cumple en lo que dice el enunciado y (b) no lo contradice; `refutada` si (a) no se cumple (p. ej., el
  enunciado dice «en todas las rutas» y falla en alguna); `no concluyente` si (a) es mixta o (a) y (b) discrepan. Nada de prueba
  entra en (b) salvo como contraste rotulado.

## Entregar
1. Prueba primero: `tests/test_veredictos_m1.py`.
2. `src/m1_demanda/veredictos.py` (funciones puras + `main(argv)` con `--config --set`, ejecutable con
   `.venv/bin/python -m src.m1_demanda.veredictos --config configs/m1/veredictos.yaml`) y `configs/m1/veredictos.yaml`. Escribe
   `results/data/m1/eda/veredictos.json` (detalle por hipótesis: (a), (b), regla aplicada) y actualiza SOLO `veredicto` y `evidencia`
   de cada entrada de `hipotesis.json` (los demás campos byte a byte iguales; compruébalo en la prueba). Avisa en el docstring que
   volver a correr `run.py m1-eda` devuelve los veredictos a `pendiente` hasta correr este módulo.
3. Blog 03, sección 7: tabla con el veredicto y la evidencia corta de cada una, párrafo de cierre (qué se confirmó, qué no y qué
   implica), quitar los dos marcadores «pendiente: Camila (cerrar…)» y el texto «todas pendientes». Mantén el formato `::: tabla`.
   Corre `.venv/bin/mkdocs build --strict -f blog/mkdocs.yml` y `.venv/bin/python -m pytest -q tests/test_veredictos_m1.py tests/test_eda_m1.py tests/test_blog.py`.
Archivos permitidos: los nuevos de arriba, `results/data/m1/eda/hipotesis.json`, `results/data/m1/eda/veredictos.json`, el blog 03.
Reporta: tabla id | (a) | (b) | veredicto; coeficientes usados; salida de pytest y build; dudas para Camila.
