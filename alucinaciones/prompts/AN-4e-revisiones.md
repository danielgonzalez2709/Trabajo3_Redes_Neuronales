# AN-4e — prompts literales del orquestador (Opus 5.5), 2026-11-29 (segunda vuelta, sobre el commit de las correcciones AN-4d)

## Al `revisor-calidad` (2.ª vuelta)
Segunda vuelta de calidad de **AN-4**, rama `dev/andres`, último commit. Lee `alucinaciones/prompts/AN-4c-revisor-calidad.md` (mismas reglas: solo lectura, ejecutar antes de
afirmar, sin heredocs) y `alucinaciones/prompts/AN-4d.md` (qué se corrigió y qué decidió el orquestador no aplicar, con motivo). Comprueba punto por punto las 12
correcciones de AN-4d y busca problemas NUEVOS en el código cambiado (`candado`, `escribir_familia`, la prueba de dos procesos, que ahora usa `spawn` y `Barrier`).
No repitas los hallazgos que el orquestador decidió no aplicar, salvo que tengas evidencia nueva de que causan un error. Entrega: APROBADO o RECHAZADO; bloqueantes
y menores con archivo:línea y la salida que los demuestra.

## Al `auditor-fugas`
Audita **AN-4** (búsqueda de hiperparámetros de M1), rama `dev/andres`, último commit, solo S8/S9, la prueba de perturbación y C1/C2. Fuentes:
`alucinaciones/prompts/AN-4.md` (S1–S12, §4, C1–C3), `docs/spec/partes/andres.md` §3.1 (lista del auditor para AN-3/AN-4), §3.3 y §3.4; `docs/spec/SPEC.md` §5.3 y §6. Código:
`src/m1_demanda/{hpo,redes,evaluacion,ventanas}.py`, `configs/m1/hpo.yaml`, `tests/test_hpo_m1.py`. Python `.venv/bin/python`. No edites el repositorio ni hagas commits; trabaja con
copias en `mktemp -d` (excluye `app/`, `video/`, M2) y NO corras la búsqueda real ni la suite completa. Deja tus guiones y salidas en
`alucinaciones/evidencias/AN-4/` (única carpeta donde puedes escribir), con rutas relativas y sin modificar archivos versionados.
Preguntas: (1) ¿algún valor de `hpo_ensayos.json` (ensayos, épocas, orden, ganadora) depende de datos > `fin_entrenamiento` o de la escala hasta
`fin_entrenamiento`? (2) ¿algo del ENTRENAMIENTO (no de la elección) usa objetivos > `fin_busqueda`? (3) ¿hay un camino por `--set` o por la config para mover
fechas, orígenes, tramos, cuantiles, datos o `epocas` y que la búsqueda corra igual? (4) ¿hay estado que pase de un ensayo a otro (semillas globales, hilos, cachés, config
mutada)? El resultado del ensayo n debe ser el mismo corrido solo o después de otros. (5) ¿la ganadora se elige solo con validación y queda congelada? ¿C1 (cada
semilla de AN-5 corre su curva en validación) abre una fuga hacia la prueba? (6) ¿la huella S9 y C2 detectan cambios de datos, calendario, espacio, hilos y versiones, y
hay alguna vía para mezclar familias de corridas distintas? (7) Planta mutaciones (al menos: orígenes de prueba, escala a `fin_entrenamiento`, entrenar hasta
`fin_entrenamiento`, elegir por pérdida, caché entre ensayos, curva que mira la prueba, ganadora por mejor ensayo) y di cuáles sobreviven a `tests/test_hpo_m1.py`.
(8) Optimismo: ¿qué debe declararse (época, configuración, top-3 y semillas comunes con AN-5 elegidas con los mismos 9 orígenes)? Entrega: SIN FUGA o FUGA, tabla de mutaciones,
hallazgos bloqueantes y no bloqueantes con evidencia ejecutada, y la lista para AN-5. Si el informe es largo, escríbelo en `alucinaciones/evidencias/AN-4/auditor_informe.md`.
