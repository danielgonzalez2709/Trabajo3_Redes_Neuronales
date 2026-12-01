# AN-5d — prompt literal del orquestador (Opus 5.5) al `implementador-experto`, 2026-11-30 (tras revisor-spec APROBADO, revisor-calidad RECHAZADO y auditor-fugas SIN FUGA)

Mismas prohibiciones de AN-5a (sin commits, sin prueba real, lista prohibida). Prueba primero. Evidencia del auditor: `alucinaciones/evidencias/AN-5/auditor_{1,4,7}*` y sus salidas (no las edites).
## Guardas y evidencia (auditor)
1. **J5** CPU: si `platform.processor()` está vacío, lee `model name` de `/proc/cpuinfo` (Linux); si tampoco, queda la arquitectura. Nunca nombre de equipo ni usuario. Docstring exacto.
2. **J3b** `experimento_sha256` se calcula al IMPORTAR el módulo, no al escribir. **J3** `summary.json` lista los `experimento_sha256` distintos de las semillas.
3. **V5** la corrida oficial rechaza carpetas `*_demo`. **V4** `limpiar_demo` resuelve también las subcarpetas y los archivos: nada fuera de la carpeta `_demo` resuelta se borra (enlace simbólico → error).
4. **N1** `oficial: true` solo con EXACTAMENTE 30 semillas; una corrida oficial con otro `n` es un error antes de empezar (si no, se podrían agregar semillas tras ver el resultado). Con eso `_exigir_no_perder_semillas` sobra: quítala.
5. **R1** oficial: las `referencias`, `presupuesto_referencias` y `hpo` deben ser los de `configs/m1/experimento.yaml`; `summary.json` guarda el SHA-256 de cada parquet de referencia. Permite solo cambiar `redes`, `run_ids`, `solo_*`, `carpeta` y `modelos`
   (las pruebas con sintéticos necesitan otra vía: pásala por argumento interno o monkeypatch de la constante, no por config).
6. **J2** una `fallida` con cualquiera de sus acompañantes en disco es un error. **T3 (H1–H3, H5):** exige que la ganadora sea un ensayo existente con esos `params`, que `mase_media` sea la media de sus semillas, que sea la mínima entre candidatos completados y que el control tenga `semillas_reevaluar` semillas (las de la búsqueda).
## Pruebas (mutantes que sobrevivían)
7. Cierra los mutantes 6, 14, 30, 32, 33, 38, 40, 41, 47, 50, 57 y 58 de `auditor_1_*`. Córrelos y pega la salida: los 12 deben detectarse. Los mensajes de error (fallidas, divergencias, summary incompleto) no llevan métricas de prueba.
## Calidad y spec
8. Una sola función para las huellas comunes (datos, partición, búsqueda, código, versiones, hilos, device): la usan `evidencia_de_red`, la comparación con la búsqueda y la de las referencias. Un solo significado de `device` (el resuelto) o dos nombres.
9. Comentario en los marcadores de `RedGuardada.__init__`; `comprobar_semillas` sin `return` de None; docstring de `_semillas_que_se_conservan` igual al código; mensajes útiles en vez de `KeyError` con un presupuesto incompleto; `assert impresos` en la prueba del flush;
   docstring de `cargar_modelo`: lo consumirán AN-8 (app) y AN-6/AN-7; docstring del módulo más corto (lo esencial arriba; la lista de fuga, compacta).
10. **Cambio en vivo `entrenamiento.max_epocas`:** con `epocas: 3` en `demo.yaml` la red final lo ignora. Pon `epocas: null` en `demo.yaml` (la curva decide; `max_epocas: 3` mantiene la demo corta) y comprueba que `redes.py --config demo.yaml` (espía o sintéticos) siga funcionando y que `--set entrenamiento.max_epocas=6` llegue a la red final.
11. Se documenta en `NOTAS` de `summary.json`: las referencias ya tenían resultados de prueba conocidos antes de las redes; las semillas 2026–2030 eligieron a la ganadora (y la 2026 el top-3); además de las 30, el resumen trae por red la MASE media y desviación de las 25 semillas restantes
    (`sin_semillas_de_busqueda`, solo sensibilidad); pocas fechas distintas y muchas repeticiones por origen, así que la desviación entre semillas no mide la de los datos; las épocas vienen de una curva con 3 meses menos.
No se aplican: partir el módulo en tres archivos, mover el helper de `test_ventanas_m1` ni marcar pruebas como lentas (decisión del orquestador), quitar `cargar_modelo` (T6/T10).
Entrega: qué cambió por número, salida real de `pytest tests/test_experimento_m1.py tests/test_redes_m1.py -k "not zzz"` con tiempos, y las mutaciones con su salida.
