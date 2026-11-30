# JJ-6 — 3.er prompt literal del orquestador (Opus 5.5) al analista-experimentos (Sonnet), 2026-11-29

Correcciones de calidad de JJ-6 (revisor-calidad: APROBADO CON OBSERVACIONES). Mismas reglas de los encargos anteriores (sin
commits; `.venv\Scripts\python`; un solo proceso con torch a la vez y nada en paralelo; prueba primero; sin tocar `run.py`,
`src/comun/`, `app/`, `exportar.py`, el blog —lo está editando otro agente— ni `docs/`). NINGUNA cifra de los JSON puede cambiar
(solo textos generados que hoy dicen lo mismo). Aplica SOLO esto:

1. **(alta) Validación temprana de K y fracciones.** `negocio.main` debe validar al inicio, antes de leer o escribir nada, que los K y
   fracciones que el código necesita (p. ej. K = 5 y 10 de `_imprimir`, `ndcg@5` de las hipótesis, K de `usuarios_ejemplo`, las
   fracciones que imprime) están en la config resuelta, y si no, `ValueError` claro que diga qué clave falta. Mejor aún: que
   `_imprimir` y las partes que puedan usen los K/fracciones de la config (`evaluacion.k`, `negocio.concentracion.fracciones_top`,
   `negocio.usuarios_ejemplo.k`, un `negocio.k_principal`/`k_referencia` si hace falta) en lugar de literales. Que nunca queden JSON
   escritos a medias por un `KeyError` al imprimir. Prueba: un `--set` (config modificada en la prueba) con
   `fracciones_top=[0.05]` o `evaluacion.k=[1, 3]` da el error claro antes de escribir (o funciona, si lo generalizas).
2. **(alta) Cifras a mano en textos publicados.** En `negocio.py` («606 usuarios», «999 usuarios», «1 000 ids», «N = 200», «326»,
   «1 066 interacciones de train», «5 clases frente a 1 000») y en `figs_m3.py` («/ 1 000», «606 usuarios de prueba», «1 000
   destinos»): genera esas cifras desde los datos (ctx / el JSON que se lee) o quítalas del texto fijo. Los textos resultantes con los
   datos reales deben decir lo mismo que hoy.
3. **(alta) Casos borde con prueba:** `wilson` con n = 0, `sobrecarga` con cuota observada 0, `elegir_lugar` con demanda de train 0
   (hoy da `inf` en silencio: decide y declara el comportamiento —p. ej. ese lugar se excluye o error claro—), `tasa_en_grupo_objetivo`
   con n = 0, `prueba_pareada` con diferencias todas 0 y con un solo usuario, `pertenencia_top` con todo empatado, `_explicar` sin
   historial. Una prueba por caso (`pytest.raises` con mensaje claro, o resultado esperado documentado).
4. **(media) `elegir_cinco`:** `ValueError` con el nombre del rol si un rol no tiene candidatos (hoy `IndexError`).
5. **(media) Literales:** usa `experimento.GRUPOS` en vez de `"pocas"`/`"muchas"`, y `evaluacion.umbral_pocas_max` en vez de `<= 2` y de
   las etiquetas «1–2» / «3 o más» fijas (genéralas con el umbral).
6. **(media) Nombres y código muerto:** `_resumen_conc` → usa `metricas.resumir_semillas` (o renómbralo) para lo que no es Gini/HHI
   (comprueba que las cifras no cambian: si `resumir_concentracion` y `resumir_semillas` dan claves distintas, conserva las claves que
   hoy tienen los JSON y dilo); `predictivos_campana` debe usar `intervalo_predictivo` (sin duplicar el cálculo; mismas cifras con la
   misma semilla); elimina la clave `k_destacados` de `base.yaml` si nadie la lee (o úsala en el punto 1).
7. **(baja)** `experimento.main`: quita el `if codigo == 0` inútil o haz que tenga sentido; `_escribir` no debe modificar el diccionario
   de entrada (`pop("tiempo_s")` sobre una copia); `hipotesis_modelado` recibe `eda_cfg` en vez de releer `eda.yaml`.

NO apliques las refactorizaciones grandes (partir `negocio.py`, dataclasses, mover `PreferenciasPopularidad`, despacho en `run.py`):
quedan como pendientes no bloqueantes.

Luego, en serie: pruebas nuevas en rojo → código → verde; `.venv\Scripts\python run.py m3 --config configs/m3/negocio.yaml` y
compara los 5 JSON de `results/data/m3/negocio/` y `eda/hipotesis.json` con una copia previa (solo pueden cambiar `tiempo_s`; si
cambia otra cosa, explícalo); `.venv\Scripts\python run.py figures` (revierte con `git checkout` las figuras ajenas que cambien solo
por el entorno); `.venv\Scripts\python -m pytest -q tests/test_negocio_m3.py tests/test_fuga_m3.py -m "not lento"`; y la prueba
lenta de determinismo de `test_negocio_m3.py`. Informe: cambios por punto, salidas reales y el resultado de la comparación.
