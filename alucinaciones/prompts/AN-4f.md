# AN-4f — prompt literal del orquestador (Opus 5.5) al `implementador`, 2026-11-29 (correcciones tras auditor-fugas y 2.ª vuelta de calidad)

auditor-fugas: SIN FUGA, con condiciones; revisor-calidad: APROBADO con recomendados. Corrige esto (prueba primero), sin commits ni push, sin cambiar decisiones. Evidencia
del auditor: `alucinaciones/evidencias/AN-4/auditor_{1,5}*.py` y sus salidas (no las edites). Código en el commit `fd73d33`.
1. **N1.** Copia (adaptando estilo y nombres) las 3 pruebas de `auditor_5_pruebas_propuestas.py` a `tests/test_hpo_m1.py`. Planta en una copia temporal las 6 mutaciones de
   entrenamiento y elección que sobrevivían (`auditor_1_mutaciones.py`) y pega la salida: las 6 deben fallar.
2. `hpo.main` recorta la serie a `fecha <= fin_entrenamiento` antes de buscar: la prueba nunca está en memoria durante la búsqueda. Pruébalo con un espía.
3. **N2.** Amplía la prueba S11 (salta solo si no existe `hpo_ensayos.json`): evidencia igual a la recalculada con `load_config("configs/m1/hpo.yaml")` y los archivos
   versionados (`busqueda_sha256`, `particion_sha256`, sha de datos y calendario, `hpo_yaml_sha256`); 25 ensayos con números 0..24 por familia; top = los
   `top_reevaluar` válidos de menor `valor`; semillas base_seed + 0..4; `mase_media` = media de los valores; `run_id` 0 == valor del ensayo; ganadora = argmin de media
   entre completados; `overrides` reproducen `params`. NO compares versiones de torch ni hilos con la máquina donde corre la prueba (otro integrante puede tener
   otra). Escribe la lógica como una función que recibe el documento, y pruébala YA con documentos construidos: uno bueno pasa y cada uno de los falsos del
   auditor (evidencia falsa, 1 configuración, ganadora que no es argmin…) falla.
4. **N3.** El espacio solo admite claves de S6: lista blanca `modelo.*` (las de S6), `perdida.familia`, `regularizacion.{dropout, weight_decay}`,
   `entrenamiento.{optimizador, lr}`; otra → `ValueError` claro. Y `validar_busqueda` exige `cfg["cuantiles"] == list(ev.CUANTILES)`.
5. **N4.** Agrega a `evidencia` `codigo_sha256` (hash canónico del contenido de `src/m1_demanda/{hpo,redes,ventanas,perdidas,evaluacion}.py`, con saltos de línea normalizados a `\n`),
   `version_numpy` y `version_pandas`; entran en C2 como los demás campos (no en la prueba del punto 3).
6. **N5.** `REGLA_EPOCAS`: precisa que la red nueva de AN-5 se reentrena con fin = `fin_entrenamiento` (D1) y las épocas de la curva con `fin_busqueda`.
7. **N6.** Pruebas de S9: cada sha corresponde a SU archivo (comparado con `hashlib`), y `_huella_config` cambia con cada bloque (modelo, perdida, regularizacion, entrenamiento,
   semillas, hilos, espacio). Las 5 mutaciones de S9 que sobrevivían deben fallar (pega la salida).
8. Cada candidato guarda además `media_sin_run_id_0` (media de los `run_id` ≥ 1; null si solo hay una semilla): informa del sesgo de selección, NO elige. Agrégalo a `NOTA`: la media
   de 5 incluye la semilla que eligió el top; hay cuatro elecciones sobre los mismos 9 orígenes (época, configuración, top y ganadora).
9. Calidad: docstring de `escribir_familia` («conserva la otra familia si es la misma búsqueda; si no, reemplaza el archivo»); `match="Falta busqueda.espacio"`; quita `espera_s`
   de `candado`; separa `cfg_ensayo` e `inicio`; deja la explicación del podado una sola vez (en `crear_estudio`). En la prueba de dos procesos, termina a los hijos si
   algo falla.
10. El docstring del módulo y la spec dicen que la prueba de perturbación cubre la búsqueda: deja el texto exacto a lo que ahora cubren las pruebas.
Entrega: qué cambiaste por número, salida real de `pytest tests/test_hpo_m1.py tests/test_redes_m1.py`, la demo (tiempo) y la tabla de mutaciones con su salida real.
