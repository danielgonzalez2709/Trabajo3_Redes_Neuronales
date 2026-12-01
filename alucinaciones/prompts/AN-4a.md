# AN-4a — prompt literal del orquestador (Opus 5.5) al `implementador`, 2026-11-29

Eres el implementador de **AN-4** (búsqueda de hiperparámetros de M1 con Optuna). Dirige Andrés, rama `dev/andres` (ya activa). Responde en
español. Python: `.venv/bin/python` (torch CPU, Optuna 5.1.0, pandas 3). Sin internet. **No hagas commits, push ni cambies de rama.** Si algo
contradice el Spec o el código de AN-1/AN-2/AN-3, detente en ese punto y repórtalo; no lo resuelvas. No inventes citas, valores por
defecto ni resultados: lo que afirmes sobre Optuna o PyTorch, léelo en `.venv/lib/python3.12/site-packages/`. Para temporales usa `mktemp -d`
o la herramienta Write; no escribas con `cat > /tmp/...`.

## Contexto que debes leer (nada de M2; de M3 solo lo que se dice)
- `docs/spec/SPEC.md`: §0, §3, §4.1, §5.3, §5.9, §6; del Anexo, Módulo 1 tarea 6, regla de comparación justa y figura de la búsqueda.
- `docs/spec/partes/andres.md` §3.1, §3.3 y §3.4: S1–S12 y C1–C3 son [DECIDIDO]; impleméntalas tal cual.
- `alucinaciones/prompts/AN-4.md`: **§2 (S1–S12), §3 (interfaz) y §4 (pruebas) son tu especificación literal.** Donde choquen con C1–C3 o con
  las precisiones de abajo, ganan estas.
- `src/m1_demanda/{redes,evaluacion,perdidas,ventanas}.py`, `src/m1_demanda/README_redes.md`, `configs/m1/{evaluacion,base,demo}.yaml`,
  `tests/test_{redes,fuga}_m1.py`, `src/comun/{seeds,config,results,cli}.py`.
- Patrón (no importes nada de M3): `src/m3_recomendacion/hpo.py`, solo `_sugerir` y `_correr_ensayos`.

## Archivos
Crear: `src/m1_demanda/hpo.py`, `configs/m1/hpo.yaml`, `configs/m1/hpo_demo.yaml`, `tests/test_hpo_m1.py`, `results/data/m1/.gitignore` (dos líneas:
`*.log` y `hpo_ensayos.parcial_*.json`). Editar: `src/m1_demanda/redes.py` (C3: SOLO quitar el guion bajo a las ayudas que uses y a sus llamadas;
ningún cálculo) y, si hace falta por ese cambio de nombre, `tests/test_redes_m1.py` y `tests/test_fuga_m1.py`. Nada más: ni núcleo, ni
`run.py`, ni `src/comun/`, ni `.gitignore` raíz, ni `evaluacion.py`, `perdidas.py`, `ventanas.py`. `red_mlp.yaml` y `red_secuencial.yaml`
los escribe el orquestador después de la búsqueda; NO corras la búsqueda real ni escribas `results/data/m1/hpo_ensayos.json`. No corras la
suite completa: solo las pruebas de M1 de esta tarea.

## Precisiones
1. **Espacio en YAML** (`busqueda.espacio.{comun, mlp, secuencial}`): clave con punto → especificación. Tipos: `categorico` (`valores`), `real` (`min`,
   `max`, `log`), `fijo` (`valor`; para `modelo.tipo` de la MLP) y `condicional` (`segun: entrenamiento.optimizador`,
   `casos: {adam: {...}, sgd: {...}}`). El espacio de una familia = comun + el suyo, con orden fijo; una clave repetida, desconocida en
   `base.yaml` o un tipo desconocido es un error claro antes de empezar. El condicional se sugiere después de la clave de la que depende.
2. **lr condicional:** si los dos optimizadores compartieran el nombre de parámetro con rangos distintos, Optuna mezclaría valores de uno en el
   otro. Usa dos nombres internos, `entrenamiento.lr[adam]` y `entrenamiento.lr[sgd]`; el dict que devuelve `sugerir`, `params` y `overrides`
   llevan siempre `entrenamiento.lr`. Pruébalo con `FixedTrial` y con un estudio real de muestreo rápido (objetivo simulado).
3. **Optuna:** `create_study(direction="minimize", sampler=TPESampler(seed=…), pruner=NopPruner())` (por defecto `create_study` usa `MedianPruner`:
   compruébalo en el código), `optimize(..., n_trials=…, n_jobs=1)`. Los demás argumentos del sampler, por defecto. Guarda en la familia
   `sampler: {nombre, semilla, version_optuna, multivariate, n_ensayos_arranque, pruner}` y además `n_ensayos_arranque` en el nivel de la
   familia (S10). `n_ensayos_arranque` se obtiene con `inspect.signature(TPESampler.__init__)`, NO con `hyperopt_parameters()`, que da otro número.
   `multivariate`: lee en `TPESampler._is_multivariate` qué pasa con `None` y un objetivo, y guarda el valor EFECTIVO. Documenta que el lr, por ser
   condicional, se muestrea aparte del resto; si Optuna avisa por ello, no lo silencies a ciegas: explica el aviso.
4. **`evaluar_ensayo`** = curva → `fabrica_red(cfg, fin_busqueda, mejor_epoca, semilla)` → `_evaluar_en_validacion` (la que hagas pública). No la
   reescribas. Cada salida trae `valor`, `metricas` (TODAS y por_ruta, con todas las de `evaluacion.metricas`, incluidas pinball y cobertura de
   los 4 cuantiles), `mejor_epoca`, `epoca_parada`, `n_parametros`, `tiempo_s`. `valor` = MASE TODAS. `valor` no finito → divergencia.
5. **Fallidos (S7):** la divergencia llega como `ValueError` por varias vías (`perdidas`: no finitos; `ParadaTemprana`: no finita; arnés: pronóstico no
   finito). Reconócela con una función `es_divergencia(error)` sobre los mensajes REALES (léelos), con una prueba por cada vía que provoque el
   error de verdad (así, si alguien cambia el mensaje, la prueba falla). Un `ValueError` por datos (p. ej. `y` no finita) o por config NO es divergencia
   y detiene la búsqueda. `sugerir` y `cfg_del_ensayo` quedan fuera del `try`. Un fallido se registra con `estado: "fallido"`, `mensaje`,
   `valor: null`, sus `params` y su tiempo, cuenta en el presupuesto y se marca con `optuna.TrialPruned()`. Todos fallidos → error claro.
6. **Reevaluación (S5):** semillas con `seeds_for_runs(base_seed, semillas_reevaluar)`. `run_id = 0` se vuelve a entrenar y, si su valor no es
   EXACTAMENTE el del ensayo, se lanza un error (no uses `assert`: se apaga con `python -O`). Un candidato con alguna semilla fallida se registra y no puede
   ganar; si todos quedan así, error. Desviación muestral (ddof=1; con 1 semilla, 0.0). Empates: el ensayo de menor `numero`, tanto en el top como
   en la ganadora. Con menos de `top_reevaluar` válidos se reevalúan los que haya. `semillas: [{run_id, semilla, valor, mejor_epoca,
   epoca_parada, n_parametros, tiempo_s, metricas}]` por candidato, y `mase_media, desviacion, mejor, peor, mejores_epocas`.
7. **C1:** `ganadora = {numero, params, overrides, mase_media, desviacion, regla_epocas}` con `regla_epocas` = texto: cada semilla de AN-5 corre su
   propia curva con `fin_busqueda` y usa su `mejor_epoca`. `overrides` = `["clave=valor", …]` que pasados a `apply_overrides` reproducen EXACTAMENTE los
   params (prueba de ida y vuelta, con reales en notación científica).
8. **Presupuesto:** `n_configuraciones` = ensayos; `n_entrenamientos` = ensayos + reevaluaciones realmente corridas (cada uno es un recorrido
   curva + reajuste; dilo en la `nota`); `tiempo_total_s` de toda la familia.
9. **S9:** `huella_busqueda(particion, cfg)` sin nada de la prueba. `hpo_yaml_sha256` = SHA-256 canónico de la config resuelta SIN `busqueda.familias` ni
   `salida` (para que las dos terminales coincidan). Evidencia: `busqueda_sha256, particion_sha256, demanda_diaria_sha256, calendario_sha256,
   hpo_yaml_sha256, version_torch, version_optuna, hilos, device`.
10. **S10 y C2:** al inicio de `main`, antes de entrenar, si `<salida>/hpo_ensayos.json` existe con la misma `busqueda_sha256` pero otra
    evidencia en cualquier campo, `ValueError` que liste lo que difiere y diga cómo arreglarlo (borrar el archivo o cambiar `salida.carpeta`). Con otra
    `busqueda_sha256` se reemplaza. Al escribir: releer, volver a comprobar, conservar la otra familia y escribir de forma atómica (`save_json`);
    si en ese momento la evidencia ya no coincide, error SIN borrar el parcial. El parcial `hpo_ensayos.parcial_<familia>.json` se escribe tras cada ensayo y
    tras cada reevaluación (incluye evidencia) y se borra solo tras releer el archivo final y ver la familia en él. Orden de familias estable.
    `nota`: la MASE de validación es optimista y no se compara con las referencias; las semillas de reevaluación son parte de las 30 de AN-5; el lr se
    muestrea aparte; qué es un entrenamiento.
11. **`main(cfg)`**: `run.py` ya imprime la config resuelta; no la repitas. Imprime el avance de cada ensayo en una línea con `flush=True` (numero,
    estado, MASE, épocas, tiempo, params) para el log, y al final un resumen. Valida la config de `busqueda` (familias conocidas y sin repetir, enteros ≥ 1,
    `objetivo: mase`) antes de leer datos. `cfg["entrenamiento"]["epocas"]` debe ser null (cada ensayo usa su curva): si no, error.
12. `configs/m1/hpo.yaml` hereda `base.yaml` y cambia `salida.carpeta: results/data/m1`. `hpo_demo.yaml` hereda `hpo.yaml`: 2 ensayos por familia,
    `top_reevaluar: 1`, `semillas_reevaluar: 2`, `max_epocas: 3`, listas de unidades pequeñas, `salida.carpeta: results/data/m1_demo`; < 2 min.
13. **Fuga (S8):** la prueba de perturbación compara lo que devuelve `buscar_familia` (sin tiempos) con la serie original, con todo lo posterior a
    `fin_entrenamiento` ×10, y con esas filas borradas: idéntico. Control: alterar un día de validación (2022-10-07…2022-12-31) sí lo cambia. Agrega el calendario
    alterado después de `fin_entrenamiento` si aplica. Una prueba espía confirma que los orígenes evaluados son exactamente los 9 de validación y
    que `fin_escala` es `fin_busqueda`.
14. La prueba de los YAML ganadores va parametrizada por familia: compara TODAS las claves de `ganadora.params` con `configs/m1/red_<familia>.yaml` y
    exige `entrenamiento.epocas` null; `skip` solo si no existe `hpo_ensayos.json` versionado (si existe y falta el YAML, falla).
15. Pruebas en segundos: simula `evaluar_ensayo` (monkeypatch) para la lógica de búsqueda y reevaluación, y usa el entrenamiento real diminuto solo donde
    hace falta (fuga, igualdad exacta, divergencia). Sin números mágicos; sin código muerto; funciones ≤ ~40 líneas con docstring en español; errores
    que digan cómo arreglarlo. Código claro para explicarlo y modificarlo en la sustentación.

## Entrega
Archivos, salida real de `pytest tests/test_hpo_m1.py tests/test_redes_m1.py` con tiempos y de la demo (`.venv/bin/python run.py m1-hpo --config
configs/m1/hpo_demo.yaml`) con su tiempo y dos corridas iguales salvo tiempos; qué leíste en Optuna y dónde (archivo:línea); riesgos residuales y todo
lo que hayas decidido tú. No afirmes nada que no hayas corrido.
