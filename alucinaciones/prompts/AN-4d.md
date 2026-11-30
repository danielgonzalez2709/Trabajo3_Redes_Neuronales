# AN-4d — prompt literal del orquestador (Opus 5.5) al `implementador`, 2026-11-29 (correcciones tras revisor-spec y revisor-calidad)

revisor-spec APROBÓ; revisor-calidad RECHAZÓ. Corrige esto (prueba primero donde cambie el comportamiento), sin commits ni push, y sin cambiar decisiones:
1. **Podado.** `hpo.py` (docstring del módulo y `crear_estudio`) y la prueba: el motivo actual es impreciso. Sin `trial.report()` el `MedianPruner` por defecto
   nunca podaría. Escribe: no se poda (S1) porque comparar pérdidas por época entre ensayos no es válido (la NLL de Poisson y la de la binomial negativa
   no están en la misma escala); `NopPruner` lo deja explícito y evita que se active si alguien agregara `trial.report`.
2. **Dos procesos.** La lectura-modificación-escritura de `escribir_familia` no es atómica entre procesos y el uso previsto son dos terminales. Agrega un
   candado de archivo (`os.open` con `O_CREAT | O_EXCL` sobre `hpo_ensayos.json.lock`, portable Linux/Windows, sin dependencias) como context manager:
   espera con reintentos hasta un máximo razonable y con nombre de constante; si no lo consigue, error que diga qué archivo borrar y que el parcial
   sigue ahí; siempre se libera. Pruebas: (a) dos procesos REALES (multiprocessing o subprocess) que escriben familias distintas a la vez terminan con
   las dos; (b) candado abandonado → error claro, parcial intacto; (c) se libera aunque falle la escritura. Agrega el `.lock` a `results/data/m1/.gitignore`.
3. Falta `busqueda.espacio` → `ValueError` útil, no `KeyError`.
4. La prueba llamada `..._n_jobs_1` no comprueba `n_jobs`: compruébalo de verdad (espía de `optimize`) o renómbrala.
5. `_huella_config`/`evidencia`: explica en el docstring que `hpo_yaml_sha256` es el hash canónico de la config RESUELTA, no del archivo (el nombre es de la spec).
6. `escribir_parcial`: di que sirve para no perder lo corrido si la máquina se apaga, pero que nada lo reanuda.
7. `redes.py`: alinea la continuación de la firma de `evaluar_en_validacion`. El docstring de `sha256` ya no es «ayuda de main»: ajústalo.
8. `configs/m1/hpo.yaml`: «SGD … necesita un lr mayor que Adam» es una afirmación sin fuente: escríbela como elección de diseño nuestra (S6).
9. Cita funciones de Optuna (`TPESampler.__init__`, `TPESampler._is_multivariate`), no números de línea.
10. `correr_ensayos`: separa la asignación triple y llama `semilla_base` a la semilla.
11. Pruebas: quita la de `"---"`; nombra los sumandos de `2 + 2`; `test_info_del_sampler` que compare con 10 literal y la versión fijada, no con la misma
    expresión del código (si cambia Optuna, debe avisar); en la de los YAML, di en el docstring cuándo y por qué se salta.
12. Agrega una prueba que falle si `evaluar_ensayo` usara la escala hasta `fin_entrenamiento` o los orígenes de prueba (mutación no probada en tu entrega), si
    la espía actual no basta; demuéstralo plantando la mutación en una copia temporal.
No se aplican (decisión del orquestador): excepción propia de divergencia (tocaría AN-1/AN-2), partir `hpo.py`, quitar `busqueda.objetivo` o renombrar `top3_*`
(spec), dependencia de privados de Optuna (la versión está fijada en requirements y hay prueba).
Entrega: qué cambiaste por número, salida real de `pytest tests/test_hpo_m1.py tests/test_redes_m1.py`, y las mutaciones plantadas con su salida.
